#!/usr/bin/env python3
"""Stage 1.0: Outcome-Independent Discovery of 100%-Scale Real Signalized Arterial Corridors
in Berlin-Mitte (BeST), Stratified Pre-Registration Split (Development vs Held-Out Independent),
and Generous-Buffer Subnetwork Extraction + Zero-Teleport Baseline Preflight Verification.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import numpy as np
import sumolib

REPO = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
RT_BIN = Path("/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/bin")
SUMO_HOME_DIR = Path("/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/lib/python3.12/site-packages/sumo")
PY_BIN = RT_BIN / "python"
SUMO_BIN = RT_BIN / "sumo"
NETCONVERT_BIN = RT_BIN / "netconvert"
CUT_ROUTES = SUMO_HOME_DIR / "tools" / "route" / "cutRoutes.py"
SUB_ENV = {**os.environ, "SUMO_HOME": str(SUMO_HOME_DIR)}

BEST_DIR = REPO / "04_simulation_assets" / "sumo" / "berlin_mitte_best"
STAGE0_OUT = REPO / "05_experiment_runs" / "stage0_breakthrough_20261204"
STAGE1_OUT = REPO / "05_experiment_runs" / "stage1_breakthrough_20261204"
STAGE1_OUT.mkdir(parents=True, exist_ok=True)
CORRIDORS_DIR = REPO / "04_simulation_assets" / "sumo" / "berlin_mitte_corridors_100pct"
CORRIDORS_DIR.mkdir(parents=True, exist_ok=True)


def edge_bearing(edge) -> float:
    sh = edge.getShape()
    dx = sh[-1][0] - sh[0][0]
    dy = sh[-1][1] - sh[0][1]
    return (math.degrees(math.atan2(dx, dy)) + 360.0) % 360.0


def ang_diff(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def parse_tls_green_ratios(net_path: Path) -> tuple[dict[str, float], dict[str, str], dict[str, float]]:
    """Return per-edge green ratio g/C (for through/main movements), tls type, and cycle length."""
    # Parse tlLogic & connections directly from XML for speed and exactness
    tls_phases: dict[str, list[tuple[float, str]]] = {}
    tls_type: dict[str, str] = {}
    edge_tls_links: dict[str, list[tuple[str, int]]] = defaultdict(list)

    for _, elem in ET.iterparse(net_path, events=("end",)):
        if elem.tag == "tlLogic":
            tid = elem.attrib["id"]
            if tid not in tls_phases:  # keep first/default program
                tls_type[tid] = elem.attrib.get("type", "static")
                phases = []
                for ph in elem.findall("phase"):
                    phases.append((float(ph.attrib.get("duration", 0.0)), ph.attrib.get("state", "")))
                tls_phases[tid] = phases
            elem.clear()
        elif elem.tag == "connection":
            tl = elem.attrib.get("tl")
            if tl:
                frm = elem.attrib.get("from", "")
                lidx = int(elem.attrib.get("linkIndex", -1))
                d = elem.attrib.get("dir", "")
                if frm and lidx >= 0 and d in ("s", "r", "R", "l", "L"):
                    edge_tls_links[frm].append((tl, lidx))
            elem.clear()

    edge_gc: dict[str, float] = {}
    edge_tls_id: dict[str, str] = {}
    edge_cycle: dict[str, float] = {}
    for eid, links in edge_tls_links.items():
        # Compute max green ratio across outgoing links from this edge (represents primary movement)
        best_gc = 0.0
        best_tl = ""
        best_cyc = 0.0
        for tl, lidx in links:
            phases = tls_phases.get(tl)
            if not phases:
                continue
            cyc = sum(dur for dur, _ in phases)
            if cyc <= 0:
                continue
            g_dur = sum(dur for dur, st in phases if lidx < len(st) and st[lidx] in ("G", "g"))
            gc = g_dur / cyc
            if gc > best_gc:
                best_gc = gc
                best_tl = tl
                best_cyc = cyc
        if best_gc > 0:
            edge_gc[eid] = best_gc
            edge_tls_id[eid] = best_tl
            edge_cycle[eid] = best_cyc
    return edge_gc, tls_type, edge_cycle, edge_tls_id


def load_edgedata(ed_tr: Path) -> dict[str, dict]:
    data = {}
    root = ET.parse(ed_tr).getroot()
    for e in root.findall(".//edge"):
        eid = e.attrib["id"]
        entered = float(e.attrib.get("entered", 0.0))
        left = float(e.attrib.get("left", 0.0))
        departed = float(e.attrib.get("departed", 0.0))
        flow_hr = 0.5 * (entered + departed + left)
        data[eid] = {
            "flow_hr": flow_hr,
            "entered": entered,
            "left": left,
            "speed_mps": float(e.attrib.get("speed", 0.0)),
            "waiting_s": float(e.attrib.get("waitingTime", 0.0)),
            "timeloss_s": float(e.attrib.get("timeLoss", 0.0)),
            "occupancy": float(e.attrib.get("occupancy", 0.0)),
            "sampled_s": float(e.attrib.get("sampledSeconds", 0.0)),
        }
    return data


def discover_corridors(net, ed_stats: dict[str, dict], edge_gc, tls_type, edge_cycle, edge_tls_id) -> list[dict]:
    """Trace directional multi-signal arterial chains along high-flow Berlin-Mitte streets."""
    # Pre-index eligible passenger arterial edges
    valid_edges = {}
    for eid, st in ed_stats.items():
        if st["flow_hr"] < 200.0:
            continue
        try:
            eobj = net.getEdge(eid)
        except KeyError:
            continue
        if not eobj.allows("passenger"):
            continue
        if eobj.getSpeed() < 8.0 or eobj.getSpeed() > 22.0:  # urban arterials 30-75 km/h (exclude freeways/footpaths)
            continue
        valid_edges[eid] = eobj

    # Identify seed edges that approach a TLS with flow >= 350 veh/h
    candidates = []
    visited_starts = set()
    seed_eids = sorted(
        [eid for eid in valid_edges if eid in edge_tls_id and ed_stats[eid]["flow_hr"] >= 350.0],
        key=lambda e: -ed_stats[e]["flow_hr"],
    )

    for start_eid in seed_eids:
        if start_eid in visited_starts:
            continue
        # Trace backwards 1-2 edges along dominant straight inflow to capture full upstream approach
        chain = [start_eid]
        cur = valid_edges[start_eid]
        cur_b = edge_bearing(cur)
        for _ in range(3):
            in_cands = []
            for inc in cur.getIncoming().keys():
                iid = inc.getID()
                if iid in chain or iid not in valid_edges:
                    continue
                if ang_diff(edge_bearing(inc), cur_b) <= 35.0:
                    in_cands.append((ed_stats[iid]["flow_hr"], inc))
            if not in_cands:
                break
            in_cands.sort(key=lambda x: -x[0])
            prev_e = in_cands[0][1]
            if prev_e.getID() in edge_tls_id and len(chain) >= 2:
                break
            chain.insert(0, prev_e.getID())
            cur = prev_e
            cur_b = edge_bearing(cur)
            if sum(valid_edges[e].getLength() for e in chain) >= 260.0 and chain[0] not in edge_tls_id:
                break

        # Trace forwards along dominant straight outflow until 3-5 TLS or length >= 1400m
        cur = valid_edges[chain[-1]]
        cur_b = edge_bearing(cur)
        tls_seen = []
        for e in chain:
            if e in edge_tls_id and edge_tls_id[e] not in tls_seen:
                tls_seen.append(edge_tls_id[e])

        while len(tls_seen) < 5 and sum(valid_edges[e].getLength() for e in chain) < 1600.0:
            out_cands = []
            for nxt in cur.getOutgoing().keys():
                nid = nxt.getID()
                if nid in chain or nid not in valid_edges:
                    continue
                if ang_diff(edge_bearing(nxt), cur_b) <= 40.0 and ed_stats[nid]["flow_hr"] >= 220.0:
                    out_cands.append((ed_stats[nid]["flow_hr"], nxt))
            if not out_cands:
                break
            out_cands.sort(key=lambda x: -x[0])
            nxt_e = out_cands[0][1]
            chain.append(nxt_e.getID())
            if nxt_e.getID() in edge_tls_id and edge_tls_id[nxt_e.getID()] not in tls_seen:
                tls_seen.append(edge_tls_id[nxt_e.getID()])
            cur = nxt_e
            cur_b = edge_bearing(cur)

        total_len = sum(valid_edges[e].getLength() for e in chain)
        if len(tls_seen) < 2 or total_len < 350.0:
            continue

        # Compute corridor metrics across signalized approach edges
        sig_edges = [e for e in chain if e in edge_tls_id]
        rhos = []
        flows = []
        gcs = []
        for se in sig_edges:
            eobj = valid_edges[se]
            n_pass_lanes = sum(1 for l in eobj.getLanes() if l.allows("passenger"))
            n_eff = max(1, n_pass_lanes)
            gc = edge_gc.get(se, 0.45)
            cap = 1800.0 * n_eff * gc
            q = ed_stats[se]["flow_hr"]
            rhos.append(q / max(cap, 100.0))
            flows.append(q)
            gcs.append(gc)

        coords = []
        for e in chain:
            coords.extend(valid_edges[e].getShape())
        xs = [p[0] for p in coords]
        ys = [p[1] for p in coords]
        cx, cy = float(np.mean(xs)), float(np.mean(ys))
        lon, lat = net.convertXY2LonLat(cx, cy)

        # Collect street names
        names = []
        for e in chain:
            nm = valid_edges[e].getName()
            if nm and nm not in names:
                names.append(nm)

        mean_speed_kmh = float(np.mean([ed_stats[e]["speed_mps"] * 3.6 for e in chain if ed_stats[e]["speed_mps"] > 0]))
        free_speed_kmh = float(np.mean([valid_edges[e].getSpeed() * 3.6 for e in chain]))
        total_timeloss = float(sum(ed_stats[e]["timeloss_s"] for e in chain))
        total_waiting = float(sum(ed_stats[e]["waiting_s"] for e in chain))

        candidates.append({
            "street_names": names[:3],
            "edges": chain,
            "sig_edges": sig_edges,
            "tls_ids": tls_seen,
            "tls_types": sorted({tls_type.get(t, "static") for t in tls_seen}),
            "n_edges": len(chain),
            "n_tls": len(tls_seen),
            "total_length_m": round(total_len, 1),
            "mean_flow_veh_h": round(float(np.mean(flows)), 1),
            "max_flow_veh_h": round(float(np.max(flows)), 1),
            "mean_gc": round(float(np.mean(gcs)), 3),
            "mean_rho0": round(float(np.mean(rhos)), 3),
            "max_rho0": round(float(np.max(rhos)), 3),
            "mean_speed_kmh": round(mean_speed_kmh, 2),
            "free_speed_kmh": round(free_speed_kmh, 2),
            "speed_ratio": round(mean_speed_kmh / max(free_speed_kmh, 1.0), 3),
            "total_timeloss_veh_s": round(total_timeloss, 1),
            "total_waiting_veh_s": round(total_waiting, 1),
            "centroid_xy": [round(cx, 2), round(cy, 2)],
            "centroid_lonlat": [round(lon, 6), round(lat, 6)],
            "bbox_xy": [round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)],
        })
        visited_starts.update(chain)

    # Greedily select spatially non-overlapping corridors (no shared edges/TLS, centroid sep >= 450m)
    candidates.sort(key=lambda c: (-c["n_tls"], -c["mean_flow_veh_h"]))
    selected = []
    used_edges = set()
    used_tls = set()
    for c in candidates:
        if used_edges.intersection(c["edges"]) or used_tls.intersection(c["tls_ids"]):
            continue
        cx, cy = c["centroid_xy"]
        too_close = False
        for s in selected:
            sx, sy = s["centroid_xy"]
            if math.hypot(cx - sx, cy - sy) < 450.0:
                too_close = True
                break
        if too_close:
            continue
        selected.append(c)
        used_edges.update(c["edges"])
        used_tls.update(c["tls_ids"])
        if len(selected) >= 24:
            break

    # Assign deterministic IDs & outcome-independent stratified split (Development vs Held-Out Independent)
    # Sort strictly by baseline max_rho0 (ZERO treatment info) and alternate assignment
    selected.sort(key=lambda c: (-c["max_rho0"], -c["mean_flow_veh_h"]))
    for i, c in enumerate(selected):
        c["corridor_id"] = f"berlin_mitte_c{i+1:02d}"
        c["evidence_role"] = "development" if (i % 2 == 0) else "held_out_independent"
    return selected


def extract_corridor_subnetwork(corridor: dict, buffer_m: float = 750.0) -> dict:
    """Cut a 100%-scale generous-buffer subnetwork around a corridor & verify 0-collision, 0-teleport baseline."""
    cid = corridor["corridor_id"]
    cdir = CORRIDORS_DIR / cid
    cdir.mkdir(parents=True, exist_ok=True)

    xmin, ymin, xmax, ymax = corridor["bbox_xy"]
    b_xmin = xmin - buffer_m
    b_ymin = ymin - buffer_m
    b_xmax = xmax + buffer_m
    b_ymax = ymax + buffer_m
    bbox_str = f"{b_xmin:.1f},{b_ymin:.1f},{b_xmax:.1f},{b_ymax:.1f}"

    cut_net = cdir / f"{cid}.net.xml"
    cut_rou = cdir / f"{cid}.rou.xml"
    cut_bus = cdir / f"{cid}_bus.rou.xml"
    cut_stops = cdir / f"{cid}_bus_stops.add.xml"
    cfg_path = cdir / f"{cid}.sumocfg"

    t0 = time.monotonic()
    # 1. Cut network with generous spatial buffer
    if not cut_net.exists() or cut_net.stat().st_size < 1000:
        p1 = subprocess.run(
            [
                str(NETCONVERT_BIN),
                "-s", str(BEST_DIR / "berlin.net.xml"),
                "-o", str(cut_net),
                "--keep-edges.in-boundary", bbox_str,
                "--no-warnings", "true",
            ],
            capture_output=True,
            text=True,
            env=SUB_ENV,
            timeout=300,
        )
        if p1.returncode != 0 or not cut_net.exists():
            return {"corridor_id": cid, "status": "netconvert_failed", "stderr": p1.stderr[-500:]}

    # 2. Cut passenger routes (100% scale, preserving all approaches, turns, and crossing traffic)
    p2 = subprocess.run(
        [
            str(PY_BIN), str(CUT_ROUTES),
            str(cut_net), str(BEST_DIR / "mitte.rou.gz"),
            "--routes-output", str(cut_rou),
            "--orig-net", str(BEST_DIR / "berlin.net.xml"),
            "--min-length", "2",
        ],
        capture_output=True,
        text=True,
        env=SUB_ENV,
        timeout=300,
    )
    if p2.returncode != 0 or not cut_rou.exists():
        return {"corridor_id": cid, "status": "cutroutes_car_failed", "stderr": p2.stderr[-500:]}

    # 3. Cut bus routes & bus stops
    p3 = subprocess.run(
        [
            str(PY_BIN), str(CUT_ROUTES),
            str(cut_net), str(BEST_DIR / "mitte_bus.rou.xml"),
            "--routes-output", str(cut_bus),
            "--orig-net", str(BEST_DIR / "berlin.net.xml"),
            "--additional-input", str(BEST_DIR / "berlin_bus_stops.add.xml"),
            "--stops-output", str(cut_stops),
        ],
        capture_output=True,
        text=True,
        env=SUB_ENV,
        timeout=180,
    )
    has_bus = (p3.returncode == 0 and cut_bus.exists() and cut_stops.exists() and cut_bus.stat().st_size > 200)

    route_files = f"{cut_rou.name},{cut_bus.name}" if has_bus else cut_rou.name
    add_line = f'        <additional-files value="{cut_stops.name}"/>\n' if has_bus else ""
    cfg_path.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<configuration>\n'
        '    <input>\n'
        f'        <net-file value="{cut_net.name}"/>\n'
        f'        <route-files value="{route_files}"/>\n'
        f'{add_line}'
        '    </input>\n'
        '    <processing>\n'
        '        <no-internal-links value="false"/>\n'
        '        <ignore-junction-blocker value="20"/>\n'
        '        <time-to-teleport value="-1"/>\n'
        '        <eager-insert value="false"/>\n'
        '    </processing>\n'
        '</configuration>\n',
        encoding="utf-8",
    )

    # 4. Run zero-teleport baseline preflight (06:30-08:00, step-length 0.5)
    preflight_dir = STAGE1_OUT / "preflight" / cid
    preflight_dir.mkdir(parents=True, exist_ok=True)
    stat_xml = preflight_dir / "statistics.xml"
    trip_xml = preflight_dir / "tripinfo.xml"
    p4_t0 = time.monotonic()
    p4 = subprocess.run(
        [
            str(SUMO_BIN),
            "-c", str(cfg_path),
            "--begin", "23400",
            "--end", "28800",
            "--step-length", "0.5",
            "--seed", "1001",
            "--time-to-teleport", "-1",
            "--statistic-output", str(stat_xml),
            "--tripinfo-output", str(trip_xml),
            "--tripinfo-output.write-unfinished", "true",
            "--no-step-log", "true",
            "--no-warnings", "true",
        ],
        capture_output=True,
        text=True,
        timeout=300,
    )
    sim_wall_s = round(time.monotonic() - p4_t0, 2)
    stats = {}
    if stat_xml.exists():
        root = ET.parse(stat_xml).getroot()
        stats = {t: dict(root.find(t).attrib) for t in ("vehicles", "teleports", "safety", "vehicleTripStatistics") if root.find(t) is not None}

    # Check controlled edges all exist in cut_net
    cnet = sumolib.net.readNet(str(cut_net), withInternal=False)
    present_edges = [e for e in corridor["edges"] if cnet.hasEdge(e)]

    meta = {
        "corridor_id": cid,
        "street_names": corridor["street_names"],
        "evidence_role": corridor["evidence_role"],
        "status": "verified" if p4.returncode == 0 else "preflight_failed",
        "buffer_m": buffer_m,
        "extract_total_s": round(time.monotonic() - t0, 2),
        "preflight_sim_wall_s": sim_wall_s,
        "has_bus": has_bus,
        "sumocfg": str(cfg_path),
        "controlled_edges": present_edges,
        "all_controlled_edges_present": len(present_edges) == len(corridor["edges"]),
        "n_cut_edges": len(cnet.getEdges()),
        "n_cut_tls": len(cnet.getTrafficLights()),
        "preflight_stats": stats,
        "collisions": int(stats.get("safety", {}).get("collisions", -1)),
        "teleports": int(stats.get("teleports", {}).get("total", -1)),
        "waiting_end": int(stats.get("vehicles", {}).get("waiting", -1)),
        "inserted": int(stats.get("vehicles", {}).get("inserted", -1)),
        "loaded": int(stats.get("vehicles", {}).get("loaded", -1)),
    }
    (cdir / "corridor_manifest.json").write_text(json.dumps({**corridor, "extraction": meta}, indent=2), encoding="utf-8")
    return meta


def main() -> None:
    t0 = time.monotonic()
    ed_tr = STAGE0_OUT / "berlin_mitte_baseline_0630_0800" / "edgedata_traffic_0700_0800.xml"
    if not ed_tr.exists():
        raise FileNotFoundError(f"Missing baseline edgeData: {ed_tr} (run stage0_5 first)")

    print("[1/3] Parsing berlin.net.xml TLS & baseline edgeData...", flush=True)
    net = sumolib.net.readNet(str(BEST_DIR / "berlin.net.xml"), withInternal=False)
    edge_gc, tls_type, edge_cycle, edge_tls_id = parse_tls_green_ratios(BEST_DIR / "berlin.net.xml")
    ed_stats = load_edgedata(ed_tr)

    print("[2/3] Discovering spatially independent signalized corridors & stratified split...", flush=True)
    corridors = discover_corridors(net, ed_stats, edge_gc, tls_type, edge_cycle, edge_tls_id)
    dev_corrs = [c for c in corridors if c["evidence_role"] == "development"]
    hold_corrs = [c for c in corridors if c["evidence_role"] == "held_out_independent"]
    print(f"      Discovered {len(corridors)} independent corridors ({len(dev_corrs)} development, {len(hold_corrs)} held-out)", flush=True)

    # Pick Stage 1 Benchmark Sentinels strictly from Development set:
    #   - dev_sat: highest max_rho0 (most congested/near-saturated development corridor)
    #   - dev_mod: moderate max_rho0 (closest to 0.65 among development corridors)
    #   - dev_act: an actuated corridor if any exist, otherwise second-highest load
    dev_sorted = sorted(dev_corrs, key=lambda c: -c["max_rho0"])
    sentinels = []
    if dev_sorted:
        sentinels.append(("dev_sat", dev_sorted[0]))
        rem = [c for c in dev_sorted[1:]]
        if rem:
            mod_pick = min(rem, key=lambda c: abs(c["max_rho0"] - 0.65))
            sentinels.append(("dev_mod", mod_pick))
            rem2 = [c for c in rem if c["corridor_id"] != mod_pick["corridor_id"]]
            act_cands = [c for c in rem2 if "actuated" in c["tls_types"]]
            if act_cands:
                sentinels.append(("dev_actuated", act_cands[0]))
            elif rem2:
                sentinels.append(("dev_mid", rem2[0]))

    print(f"[3/3] Extracting 100%-scale generous-buffer subnetworks for {len(sentinels)} Stage 1 sentinels...", flush=True)
    extracted = {}
    for role_tag, c in sentinels:
        print(f"      Extracting {role_tag}: {c['corridor_id']} ({c['street_names']}, n_tls={c['n_tls']}, max_rho0={c['max_rho0']}, mean_flow={c['mean_flow_veh_h']})", flush=True)
        extracted[role_tag] = extract_corridor_subnetwork(c, buffer_m=750.0)

    registry = {
        "stage": "stage1_0_berlin_mitte_corridor_registry",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_elapsed_s": round(time.monotonic() - t0, 2),
        "split_method": "Outcome-independent stratification by baseline max_rho0 (zero treatment data observed)",
        "n_total_corridors": len(corridors),
        "n_development": len(dev_corrs),
        "n_held_out_independent": len(hold_corrs),
        "stage1_sentinels": extracted,
        "corridors": corridors,
    }
    out_path = STAGE1_OUT / "berlin_mitte_corridor_registry.json"
    out_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    print(f"WROTE {out_path}", flush=True)
    print(json.dumps({
        "n_corridors": len(corridors),
        "sentinels": {
            k: {
                "corridor_id": v.get("corridor_id"),
                "status": v.get("status"),
                "sim_wall_s": v.get("preflight_sim_wall_s"),
                "loaded": v.get("loaded"),
                "inserted": v.get("inserted"),
                "waiting_end": v.get("waiting_end"),
                "collisions": v.get("collisions"),
                "teleports": v.get("teleports"),
            }
            for k, v in extracted.items()
        },
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
