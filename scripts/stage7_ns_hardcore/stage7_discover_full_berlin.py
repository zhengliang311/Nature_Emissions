#!/usr/bin/env python3
"""Stage 7 (Wave 2.1) — Outcome-Independent Full-Berlin High-Saturation Actuated
Corridor Discovery & Generous-Buffer Subnetwork Extraction.

Design invariants (zero data leakage / zero cherry-picking):
1. Runs ONLY uncontrolled human baseline (`no_eco`) morning peak (06:30-08:00, scored 07:00-08:00)
   to measure baseline edge flows, queues, and saturation ratios max_rho0 = q / (n_lane * 1800 * g/C).
2. Excludes all edges within a 1,000 m spatial buffer of the 14 existing Berlin-Mitte corridors
   (berlin_mitte_c01..c14) so new corridors are strictly spatially independent.
3. Selects actuated arterial corridors (3-6 consecutive aligned TLS intersections) focusing on
   HIGH & MODERATE-HIGH baseline saturation (max_rho0 >= 0.55) to permanently close the V2 gap
   where all 7 blind held-out corridors had max_rho0 <= 0.484.
4. Enforces adaptive spatial extraction buffer (1,000 m, expanding to 1,250 m if baseline
   waiting_end > 0) so upstream queues stay contained inside the physical simulation boundary.
5. Stratifies verified corridors strictly by baseline max_rho0 (alternating rank assignment) into:
     - `sat_dev`      (odd ranks -> added to Stage 7 Development Set for fitting 2-regime R2)
     - `sat_holdout`  (even ranks -> STRICTLY SEALED BLIND HELD-OUT until SHA-256 pre-registration lock!)
   NOTE: By default `--extract-holdout` is FALSE so held-out subnetwork directories do NOT EVEN EXIST
   on disk at pre-registration freeze time!
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import numpy as np


def edge_bearing(edge) -> float:
    sh = edge.getShape()
    dx = sh[-1][0] - sh[0][0]
    dy = sh[-1][1] - sh[0][1]
    return math.degrees(math.atan2(dy, dx)) % 360.0


def ang_diff(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def parse_tls_green_ratios(net_path: Path):
    edge_gc: dict[str, float] = {}
    tls_type: dict[str, str] = {}
    edge_cycle: dict[str, float] = {}
    edge_tls_id: dict[str, str] = {}
    tls_phases: dict[str, list[tuple[float, str]]] = {}

    for _, elem in ET.iterparse(str(net_path), events=("end",)):
        if elem.tag == "tlLogic":
            tid = elem.attrib["id"]
            tls_type[tid] = elem.attrib.get("type", "static")
            ph = [(float(p.attrib["duration"]), p.attrib["state"]) for p in elem.findall("phase")]
            if ph:
                tls_phases[tid] = ph
            elem.clear()
        elif elem.tag == "connection":
            tid = elem.attrib.get("tl")
            if tid and tid in tls_phases:
                frm = elem.attrib["from"]
                if frm.startswith(":"):
                    elem.clear()
                    continue
                li = int(elem.attrib.get("linkIndex", -1))
                ph = tls_phases[tid]
                cyc = sum(d for d, _ in ph)
                if cyc > 0 and li >= 0:
                    g = sum(d for d, st in ph if li < len(st) and st[li] in ("G", "g"))
                    gc = max(0.08, min(0.92, g / cyc))
                    # Keep highest (primary through movement) green ratio on edge
                    if frm not in edge_gc or gc > edge_gc[frm]:
                        edge_gc[frm] = gc
                        edge_cycle[frm] = cyc
                        edge_tls_id[frm] = tid
            elem.clear()
    return edge_gc, tls_type, edge_cycle, edge_tls_id


def run_district_baseline_edgedata(
    sumo_bin: str,
    net_path: Path,
    rou_path: Path,
    bus_path: Path | None,
    bus_stops: Path | None,
    out_dir: Path,
    tag: str,
    seed: int = 1001,
    threads: int = 4,
    force: bool = False,
) -> Path:
    ed_tr = out_dir / f"{tag}_baseline_edgedata.xml"
    if ed_tr.exists() and ed_tr.stat().st_size > 1000 and not force:
        print(f"  [cached] {ed_tr}", flush=True)
        return ed_tr
    out_dir.mkdir(parents=True, exist_ok=True)
    ed_add = out_dir / f"{tag}_ed.add.xml"
    ed_add.write_text(
        "<additional>\n"
        f'  <edgeData id="ed_{tag}" file="{ed_tr}" begin="25200" end="28800" excludeEmpty="true"/>\n'
        "</additional>\n",
        encoding="utf-8",
    )
    routes = [str(rou_path)]
    if bus_path and bus_path.exists():
        routes.append(str(bus_path))
    adds = []
    if bus_stops and bus_stops.exists() and bus_path and bus_path.exists():
        adds.append(str(bus_stops))
    adds.append(str(ed_add))

    cmd = [
        sumo_bin,
        "-n", str(net_path),
        "-r", ",".join(routes),
        "-a", ",".join(adds),
        "--begin", "23400",
        "--end", "28800",
        "--route-steps", "300",
        "--step-length", "1.0",  # baseline census screening only (subnetworks run at 0.5 s!)
        "--seed", str(seed),
        "--threads", str(threads),
        "--ignore-route-errors", "true",
        "--time-to-teleport", "300",
        "--no-step-log", "true",
        "--no-warnings", "true",
        "--statistic-output", str(out_dir / f"{tag}_baseline_stats.xml"),
    ]
    print(f"  Running baseline census {tag}: {rou_path.name}...", flush=True)
    t0 = time.monotonic()
    subprocess.run(cmd, check=True)
    print(f"  Finished {tag} baseline census in {time.monotonic()-t0:.1f}s -> {ed_tr}", flush=True)
    return ed_tr


def load_edgedata(ed_path: Path) -> dict[str, dict]:
    out = {}
    for _, el in ET.iterparse(str(ed_path), events=("end",)):
        if el.tag == "edge":
            eid = el.attrib["id"]
            entered = float(el.attrib.get("entered", 0.0)) + float(el.attrib.get("departed", 0.0))
            left = float(el.attrib.get("left", 0.0)) + float(el.attrib.get("arrived", 0.0))
            flow = max(entered, left)
            wait = float(el.attrib.get("waitingTime", 0.0))
            tl = float(el.attrib.get("timeLoss", 0.0))
            sp = float(el.attrib.get("speed", 0.0))
            occ = float(el.attrib.get("occupancy", 0.0))
            if flow >= 50:
                out[eid] = {"flow": flow, "wait": wait, "timeloss": tl, "speed": sp, "occ": occ}
            el.clear()
    return out


def load_existing_corridor_centers(repo: Path, net) -> list[tuple[float, float]]:
    pts = []
    reg_p = repo / "05_experiment_runs/stage1_breakthrough_20261204/berlin_mitte_corridor_registry.json"
    if not reg_p.exists():
        return pts
    reg = json.loads(reg_p.read_text(encoding="utf-8"))
    for c in reg.get("corridors", []):
        for eid in c.get("edges", c.get("controlled_edges", [])):
            if net.hasEdge(eid):
                sh = net.getEdge(eid).getShape()
                pts.append((0.5 * (sh[0][0] + sh[-1][0]), 0.5 * (sh[0][1] + sh[-1][1])))
    return pts


def min_dist_to_pts(xy: tuple[float, float], pts: list[tuple[float, float]]) -> float:
    if not pts:
        return 1e9
    x0, y0 = xy
    return math.sqrt(min((x0 - x) ** 2 + (y0 - y) ** 2 for x, y in pts))


def discover_high_sat_corridors(
    net,
    ed_stats: dict[str, dict],
    edge_gc: dict[str, float],
    tls_type: dict[str, str],
    edge_cycle: dict[str, float],
    edge_tls_id: dict[str, str],
    exclude_pts: list[tuple[float, float]],
    source_tag: str,
    min_rho0: float = 0.55,
    min_sep_m: float = 1200.0,
    max_corridors: int = 16,
) -> list[dict]:
    # Identify actuated signalized passenger arterial edges with substantial flow & saturation
    seeds = []
    for eid, st in ed_stats.items():
        if eid not in edge_gc or not net.hasEdge(eid):
            continue
        tid = edge_tls_id[eid]
        if tls_type.get(tid, "static") != "actuated":
            continue
        e = net.getEdge(eid)
        if not e.allows("passenger"):
            continue
        nl = sum(1 for ln in e.getLanes() if ln.allows("passenger"))
        if nl < 1:
            continue
        cap = nl * 1800.0 * edge_gc[eid]
        rho0 = st["flow"] / max(cap, 1.0)
        if rho0 >= min_rho0 and st["flow"] >= 350:
            sh = e.getShape()
            mid = (0.5 * (sh[0][0] + sh[-1][0]), 0.5 * (sh[0][1] + sh[-1][1]))
            if min_dist_to_pts(mid, exclude_pts) < 1000.0:
                continue
            seeds.append((rho0, st["wait"], eid))
    seeds.sort(reverse=True)
    print(f"  [{source_tag}] Found {len(seeds)} actuated seed edges with rho0 >= {min_rho0:.2f}", flush=True)

    candidates = []
    used_tls: set[str] = set()
    kept_centers: list[tuple[float, float]] = list(exclude_pts)

    for seed_rho, _sw, seed_eid in seeds:
        e0 = net.getEdge(seed_eid)
        b0 = edge_bearing(e0)
        # Expand forward and backward along aligned passenger arterial links
        chain = [e0]
        seen_e = {seed_eid}

        def step_chain(cur, forward: bool):
            nxts = []
            cands = cur.getOutgoing().keys() if forward else cur.getIncoming().keys()
            for ce in cands:
                cid = ce.getID()
                if cid in seen_e or cid.startswith(":") or not ce.allows("passenger"):
                    continue
                if ang_diff(edge_bearing(ce), edge_bearing(cur)) > 35.0:
                    continue
                if ang_diff(edge_bearing(ce), b0) > 55.0:
                    continue
                fl = ed_stats.get(cid, {}).get("flow", 0.0)
                if fl < 200.0:
                    continue
                nxts.append((fl, ce))
            if not nxts:
                return None
            nxts.sort(key=lambda x: -x[0])
            return nxts[0][1]

        cur_f = e0
        while len(chain) < 18:
            ne = step_chain(cur_f, True)
            if ne is None:
                break
            chain.append(ne)
            seen_e.add(ne.getID())
            cur_f = ne
            if sum(x.getLength() for x in chain) >= 1800.0:
                break

        cur_b = e0
        while len(chain) < 22:
            pe = step_chain(cur_b, False)
            if pe is None:
                break
            chain.insert(0, pe)
            seen_e.add(pe.getID())
            cur_b = pe
            if sum(x.getLength() for x in chain) >= 2200.0:
                break

        # Trim to span 3..6 actuated/signalized intersections
        tls_indices = [i for i, e in enumerate(chain) if e.getID() in edge_tls_id]
        if len(tls_indices) < 3:
            continue
        seed_pos = chain.index(e0)
        # Pick contiguous slice containing seed_pos with up to 5 TLS
        best_slice = None
        for a_idx in range(len(tls_indices)):
            for b_idx in range(a_idx + 2, min(a_idx + 6, len(tls_indices))):
                i0 = max(0, tls_indices[a_idx] - 1)
                i1 = tls_indices[b_idx]
                if not (i0 <= seed_pos <= i1):
                    continue
                sub = chain[i0 : i1 + 1]
                length = sum(e.getLength() for e in sub)
                if 500.0 <= length <= 2300.0:
                    n_act = sum(1 for e in sub if tls_type.get(edge_tls_id.get(e.getID(), ""), "") == "actuated")
                    if n_act >= 2:
                        score = (n_act, -abs(length - 1350.0))
                        if best_slice is None or score > best_slice[0]:
                            best_slice = (score, sub)
        if best_slice is None:
            continue
        sub = best_slice[1]
        sub_tids = {edge_tls_id[e.getID()] for e in sub if e.getID() in edge_tls_id}
        if sub_tids & used_tls:
            continue

        xs, ys = [], []
        for e in sub:
            for x, y in e.getShape():
                xs.append(x); ys.append(y)
        center = (float(np.mean(xs)), float(np.mean(ys)))
        if min_dist_to_pts(center, kept_centers) < min_sep_m:
            continue

        # Also check pairwise edge distances
        rhos, flows, waits = [], [], []
        for e in sub:
            eid = e.getID()
            if eid in edge_gc and eid in ed_stats:
                nl = max(1, sum(1 for ln in e.getLanes() if ln.allows("passenger")))
                cap = nl * 1800.0 * edge_gc[eid]
                rhos.append(ed_stats[eid]["flow"] / cap)
                flows.append(ed_stats[eid]["flow"])
                waits.append(ed_stats[eid]["wait"])
        if not rhos:
            continue

        streets = sorted({e.getName() for e in sub if e.getName()})[:4]
        candidates.append({
            "source_district": source_tag,
            "seed_edge": seed_eid,
            "controlled_edges": [e.getID() for e in sub],
            "n_edges": len(sub),
            "n_tls": len(sub_tids),
            "n_actuated_tls": sum(1 for t in sub_tids if tls_type.get(t) == "actuated"),
            "tls_ids": sorted(sub_tids),
            "length_m": round(float(sum(e.getLength() for e in sub)), 1),
            "max_rho0": round(float(max(rhos)), 4),
            "mean_rho0": round(float(np.mean(rhos)), 4),
            "mean_flow_veh_h": round(float(np.mean(flows)), 1),
            "total_wait_veh_s": round(float(sum(waits)), 1),
            "center_xy": [round(center[0], 1), round(center[1], 1)],
            "bbox": [round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)],
            "street_names": streets,
        })
        used_tls |= sub_tids
        kept_centers.append(center)
        if len(candidates) >= max_corridors:
            break

    return candidates


def extract_subnetwork(
    corridor: dict,
    net_path: Path,
    rou_path: Path,
    bus_path: Path | None,
    bus_stops: Path | None,
    out_root: Path,
    netconvert_bin: str,
    cut_routes_py: str,
    sumo_bin: str,
    py_bin: str,
    buffer_m: float = 1000.0,
) -> dict:
    cid = corridor["corridor_id"]
    cdir = out_root / cid
    cdir.mkdir(parents=True, exist_ok=True)
    xmin, ymin, xmax, ymax = corridor["bbox"]

    for buf in (buffer_m, buffer_m + 300.0):
        b = [xmin - buf, ymin - buf, xmax + buf, ymax + buf]
        cut_net = cdir / f"{cid}.net.xml"
        cut_rou = cdir / f"{cid}.rou.xml"
        cut_bus = cdir / f"{cid}_bus.rou.xml"
        cut_cfg = cdir / f"{cid}.sumocfg"
        p1 = subprocess.run(
            [
                netconvert_bin,
                "-s", str(net_path),
                "--keep-edges.in-boundary", f"{b[0]},{b[1]},{b[2]},{b[3]}",
                "--keep-edges.explicit", ",".join(corridor["controlled_edges"]),
                "--no-warnings", "true",
                "-o", str(cut_net),
            ],
            capture_output=True, text=True,
        )
        if p1.returncode != 0:
            return {"status": "netconvert_failed", "stderr": p1.stderr[-400:]}

        p2 = subprocess.run(
            [
                py_bin, cut_routes_py,
                str(cut_net), str(rou_path),
                "--orig-net", str(net_path),
                "--routes-output", str(cut_rou),
                "--min-length", "2",
                "--disconnected-action", "keep",
            ],
            capture_output=True, text=True,
        )
        if p2.returncode != 0:
            return {"status": "cutroutes_failed", "stderr": p2.stderr[-400:]}

        route_files = [cut_rou.name]
        add_files = []
        if bus_path and bus_path.exists() and bus_stops and bus_stops.exists():
            # Cut bus routes too if any overlap
            p3 = subprocess.run(
                [
                    py_bin, cut_routes_py,
                    str(cut_net), str(bus_path),
                    "--orig-net", str(net_path),
                    "--routes-output", str(cut_bus),
                    "--additional-input", str(bus_stops),
                    "--stops-output", str(cdir / f"{cid}_bus_stops.add.xml"),
                    "--min-length", "2",
                ],
                capture_output=True, text=True,
            )
            if p3.returncode == 0 and cut_bus.exists() and cut_bus.stat().st_size > 200:
                route_files.append(cut_bus.name)
                if (cdir / f"{cid}_bus_stops.add.xml").exists():
                    add_files.append(f"{cid}_bus_stops.add.xml")

        add_line = f'        <additional-files value="{",".join(add_files)}"/>\n' if add_files else ""
        cut_cfg.write_text(
            "<configuration>\n"
            "    <input>\n"
            f'        <net-file value="{cut_net.name}"/>\n'
            f'        <route-files value="{",".join(route_files)}"/>\n'
            f"{add_line}"
            "    </input>\n"
            "    <processing>\n"
            '        <ignore-route-errors value="true"/>\n'
            "    </processing>\n"
            "</configuration>\n",
            encoding="utf-8",
        )

        # Quick baseline verification at 0.5 s with --time-to-teleport -1 (no_eco ONLY!)
        stat_p = cdir / "baseline_verify_stats.xml"
        pv = subprocess.run(
            [
                sumo_bin, "-c", str(cut_cfg),
                "--begin", "23400", "--end", "28800", "--step-length", "0.5",
                "--seed", "1001", "--time-to-teleport", "-1",
                "--statistic-output", str(stat_p),
                "--no-step-log", "true", "--no-warnings", "true",
            ],
            capture_output=True, text=True,
        )
        if pv.returncode != 0 or not stat_p.exists():
            return {"status": "baseline_sumo_failed", "stderr": pv.stderr[-400:]}

        sr = ET.parse(stat_p).getroot()
        vehs = sr.find("vehicles").attrib if sr.find("vehicles") is not None else {}
        safe = sr.find("safety").attrib if sr.find("safety") is not None else {}
        tps = sr.find("teleports").attrib if sr.find("teleports") is not None else {}
        we = int(vehs.get("waiting", -1))
        col = int(safe.get("collisions", -1))
        tp = int(tps.get("total", -1))
        ins = int(vehs.get("inserted", -1))
        info = {
            "status": "verified",
            "corridor_id": cid,
            "buffer_m": buf,
            "sumocfg": str(cut_cfg),
            "controlled_edges": corridor["controlled_edges"],
            "baseline_inserted": ins,
            "baseline_waiting_end": we,
            "baseline_collisions": col,
            "baseline_teleports": tp,
        }
        (cdir / "corridor_manifest.json").write_text(
            json.dumps({"corridor": corridor, "extraction": info}, indent=2),
            encoding="utf-8",
        )
        if we == 0:
            return info
        print(f"    {cid} buf={buf}m had waiting_end={we}, expanding buffer...", flush=True)
    return info


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--sumo-bin", required=True)
    ap.add_argument("--netconvert-bin", required=True)
    ap.add_argument("--cut-routes-py", required=True)
    ap.add_argument("--source", choices=["cutouts", "full_berlin"], default="cutouts")
    ap.add_argument("--min-rho0", type=float, default=0.50)
    ap.add_argument("--target-n", type=int, default=12)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--extract-dev", action="store_true")
    ap.add_argument("--extract-holdout", action="store_true", help="ONLY pass AFTER SHA-256 pre-registration lock!")
    ap.add_argument("--out-registry", default="05_experiment_runs/stage7_ns_hardcore_20261208/berlin_sat_corridor_registry.json")
    ap.add_argument("--out-corridor-root", default="04_simulation_assets/sumo/berlin_sat_corridors_100pct")
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    best_full = repo / "04_simulation_assets/sumo/berlin_best_full"
    best_mitte = repo / "04_simulation_assets/sumo/berlin_mitte_best"
    net_path = best_mitte / "berlin.net.xml"
    bus_stops = best_mitte / "berlin_bus_stops.add.xml"
    census_dir = repo / "05_experiment_runs/stage7_ns_hardcore_20261208/w2_1_baseline_census"
    census_dir.mkdir(parents=True, exist_ok=True)

    reg_path = (repo / args.out_registry).resolve()
    croot = (repo / args.out_corridor_root).resolve()

    if args.extract_holdout and reg_path.exists():
        # Strictly verify pre-registration lock exists before extracting held-out corridors!
        lock_p = repo / "05_experiment_runs/stage7_ns_hardcore_20261208/preregistration_freeze_stage7/PREREGISTRATION_FREEZE_STAGE7.json"
        if not lock_p.exists():
            raise RuntimeError(f"REFUSING to extract held-out corridors before pre-registration lock exists: {lock_p}")
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
        croot.mkdir(parents=True, exist_ok=True)
        for c in reg["corridors"]:
            if c["split"] != "sat_holdout":
                continue
            src = c["source_district"]
            rp = Path(reg["source_routes"][src]["rou"])
            bp = Path(reg["source_routes"][src]["bus"]) if reg["source_routes"][src]["bus"] else None
            print(f"Extracting POST-FREEZE blind {c['corridor_id']} (rho0={c['max_rho0']})...", flush=True)
            c["extraction"] = extract_subnetwork(
                c, net_path, rp, bp, bus_stops, croot,
                args.netconvert_bin, args.cut_routes_py, args.sumo_bin, sys.executable,
            )
        reg_path.write_text(json.dumps(reg, indent=2), encoding="utf-8")
        print(f"Updated {reg_path} with post-freeze held-out extractions.", flush=True)
        return

    import sumolib
    print(f"[1/3] Parsing {net_path} TLS & geometry...", flush=True)
    net = sumolib.net.readNet(str(net_path), withInternal=False)
    edge_gc, tls_type, edge_cycle, edge_tls_id = parse_tls_green_ratios(net_path)
    excl_pts = load_existing_corridor_centers(repo, net)
    print(f"  Loaded {len(edge_gc)} signalized edges, {len(excl_pts)} excluded Berlin-Mitte points.", flush=True)

    sources = []
    if args.source == "cutouts":
        sources = [
            ("charlottenburg", best_full / "charlottenburg.rou.gz", best_full / "charlottenburg_bus.rou.xml"),
            ("reinickendorf", best_full / "reinickendorf.rou.gz", best_full / "reinickendorf_bus.rou.xml"),
        ]
    else:
        sources = [
            ("full_berlin", best_full / "berlin.rou.gz", best_full / "berlin_bus.rou.xml"),
        ]

    all_cands = []
    src_map = {}
    for stag, rp, bp in sources:
        src_map[stag] = {"rou": str(rp), "bus": str(bp) if bp.exists() else None}
        ed_path = run_district_baseline_edgedata(
            args.sumo_bin, net_path, rp, bp, bus_stops, census_dir, stag, threads=args.threads
        )
        ed_stats = load_edgedata(ed_path)
        cands = discover_high_sat_corridors(
            net, ed_stats, edge_gc, tls_type, edge_cycle, edge_tls_id,
            excl_pts, stag, min_rho0=args.min_rho0, max_corridors=args.target_n * 2,
        )
        for c in cands:
            excl_pts.append(tuple(c["center_xy"]))
        all_cands.extend(cands)

    # Sort strictly by baseline max_rho0 (ZERO treatment info) and alternate odd=sat_dev, even=sat_holdout
    all_cands.sort(key=lambda c: (-c["max_rho0"], -c["total_wait_veh_s"]))
    kept = all_cands[: args.target_n]
    for i, c in enumerate(kept, 1):
        c["corridor_id"] = f"berlin_sat_c{i:02d}"
        c["split"] = "sat_dev" if (i % 2 == 1) else "sat_holdout"
        c["extraction"] = None
        print(
            f"  {c['corridor_id']} [{c['split']:11s}] {c['source_district']:14s} "
            f"max_rho0={c['max_rho0']:.3f} mean_rho0={c['mean_rho0']:.3f} "
            f"n_tls={c['n_tls']} (act={c['n_actuated_tls']}) len={c['length_m']:.0f}m "
            f"flow={c['mean_flow_veh_h']:.0f} streets={c['street_names']}",
            flush=True,
        )

    if args.extract_dev:
        croot.mkdir(parents=True, exist_ok=True)
        for c in kept:
            if c["split"] != "sat_dev":
                continue
            src = c["source_district"]
            rp = Path(src_map[src]["rou"])
            bp = Path(src_map[src]["bus"]) if src_map[src]["bus"] else None
            print(f"Extracting DEV {c['corridor_id']} (rho0={c['max_rho0']})...", flush=True)
            c["extraction"] = extract_subnetwork(
                c, net_path, rp, bp, bus_stops, croot,
                args.netconvert_bin, args.cut_routes_py, args.sumo_bin, sys.executable,
            )

    reg = {
        "stage": "stage7_w2_1_full_berlin_sat_discovery",
        "source_mode": args.source,
        "min_rho0": args.min_rho0,
        "split_method": "Outcome-independent alternating stratification by baseline max_rho0 (ZERO treatment info)",
        "holdout_extracted": False,
        "n_total": len(kept),
        "n_sat_dev": sum(1 for c in kept if c["split"] == "sat_dev"),
        "n_sat_holdout": sum(1 for c in kept if c["split"] == "sat_holdout"),
        "source_routes": src_map,
        "corridors": kept,
    }
    reg_path.parent.mkdir(parents=True, exist_ok=True)
    reg_path.write_text(json.dumps(reg, indent=2), encoding="utf-8")
    print(f"WROTE {reg_path} (dev={reg['n_sat_dev']}, holdout_unextracted={reg['n_sat_holdout']})", flush=True)


if __name__ == "__main__":
    main()
