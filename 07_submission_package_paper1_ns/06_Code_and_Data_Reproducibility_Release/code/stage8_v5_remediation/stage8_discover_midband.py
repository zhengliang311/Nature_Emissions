#!/usr/bin/env python3
"""Stage 8 (R2.5) — Outcome-Independent Discovery of Untouched Mid-Saturation Berlin
Actuated Corridors in max_rho0 in [0.48, 0.64] (Closing the V4 [0.484, 0.644] Gap).

Strict anti-leakage protocol:
1. Reads ONLY uncontrolled baseline `full_berlin_baseline_edgedata.xml` (zero treatment runs).
2. Excludes all edges within 1,000 m of ALL 26 existing Berlin corridors (14 Mitte + 12 Outer Sat).
3. Selects up to 6 clean actuated corridors strictly inside `0.485 <= max_rho0 <= 0.640` with
   >= 3 aligned actuated TLS intersections.
4. By default (`--extract` omitted), ONLY writes the registry JSON & pre-registered Lock 3.0
   predictions BEFORE any corridor subnetwork is extracted on disk!
"""
from __future__ import annotations

import argparse
import datetime as dt_mod
import hashlib
import json
import math
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--sumo-bin", required=True)
    ap.add_argument("--rho-lo", type=float, default=0.485)
    ap.add_argument("--rho-hi", type=float, default=0.640)
    ap.add_argument("--max-corridors", type=int, default=6)
    ap.add_argument("--out-dir", default="05_experiment_runs/stage8_v5_remediation_20261220/r2_5_midband")
    ap.add_argument("--corridor-out-root", default="04_simulation_assets/sumo/berlin_midband_corridors_100pct")
    ap.add_argument("--extract", action="store_true", help="Only set AFTER Lock 3.0 is frozen!")
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    sys.path.insert(0, str(repo / "scripts" / "stage7_ns_hardcore"))
    import stage7_discover_full_berlin as d7

    # Locate sumolib from sumo_bin or SUMO_HOME
    sumo_home = Path(os.environ.get("SUMO_HOME", ""))
    if not (sumo_home / "tools" / "sumolib").exists():
        # Try relative to python site-packages or sumo_bin
        import sumolib as _sl  # noqa: F401
        import sumolib
    else:
        sys.path.insert(0, str(sumo_home / "tools"))
        import sumolib

    best_full = repo / "04_simulation_assets/sumo/berlin_best_full"
    best_mitte = repo / "04_simulation_assets/sumo/berlin_mitte_best"
    net_path = best_mitte / "berlin.net.xml"
    bus_stops = best_mitte / "berlin_bus_stops.add.xml"
    ed_path = repo / "05_experiment_runs/stage7_ns_hardcore_20261208/w2_1_baseline_census/full_berlin_baseline_edgedata.xml"
    if not ed_path.exists():
        raise FileNotFoundError(f"Missing baseline census {ed_path}")

    out_dir = (repo / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    reg_path = out_dir / "berlin_midband_registry.json"
    lock_path = out_dir / "PREREGISTRATION_FREEZE_MIDBAND_LOCK3.json"
    c_out_root = (repo / args.corridor_out_root).resolve()

    if not args.extract:
        print(f"[MidBand] Loading full Berlin network {net_path.name} ({net_path.stat().st_size/1e6:.1f} MB)...", flush=True)
        net = sumolib.net.readNet(str(net_path), withInternal=False)
        edge_gc, tls_type, edge_cycle, edge_tls_id = d7.parse_tls_green_ratios(net_path)
        ed_stats = d7.load_edgedata(ed_path)

        # Collect exclusion points from ALL 26 existing corridors (14 Mitte + 12 Outer Sat)
        excl_pts = d7.load_existing_corridor_centers(repo, net)
        sat_reg_p = repo / "05_experiment_runs/stage7_ns_hardcore_20261208/berlin_full_sat_corridor_registry.json"
        if sat_reg_p.exists():
            sr = json.loads(sat_reg_p.read_text(encoding="utf-8"))
            for c in sr.get("corridors", []):
                for eid in c.get("controlled_edges", []):
                    if net.hasEdge(eid):
                        sh = net.getEdge(eid).getShape()
                        excl_pts.append((0.5 * (sh[0][0] + sh[-1][0]), 0.5 * (sh[0][1] + sh[-1][1])))
        print(f"  Exclusion anchor points from existing 26 corridors: {len(excl_pts)}", flush=True)

        # Find seed edges strictly inside [rho_lo, rho_hi]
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
            if args.rho_lo <= rho0 <= args.rho_hi and st["flow"] >= 300:
                sh = e.getShape()
                mid = (0.5 * (sh[0][0] + sh[-1][0]), 0.5 * (sh[0][1] + sh[-1][1]))
                if d7.min_dist_to_pts(mid, excl_pts) < 1000.0:
                    continue
                seeds.append((rho0, st["flow"], eid))
        seeds.sort(key=lambda x: (-x[0], -x[1]))
        print(f"  Actuated seed edges strictly in [{args.rho_lo:.3f}, {args.rho_hi:.3f}]: {len(seeds)}", flush=True)

        # Build aligned multi-TLS corridors whose ENTIRE max_rho0 stays strictly in [rho_lo, rho_hi]!
        candidates = []
        used_tls: set[str] = set()
        kept_centers = list(excl_pts)
        for seed_rho, _fl, seed_eid in seeds:
            e0 = net.getEdge(seed_eid)
            b0 = d7.edge_bearing(e0)
            chain = [e0]
            seen_e = {seed_eid}

            def step_chain(cur, forward: bool):
                nxts = []
                cands = cur.getOutgoing().keys() if forward else cur.getIncoming().keys()
                for ce in cands:
                    cid = ce.getID()
                    if cid in seen_e or cid.startswith(":") or not ce.allows("passenger"):
                        continue
                    if d7.ang_diff(d7.edge_bearing(ce), d7.edge_bearing(cur)) > 35.0:
                        continue
                    if d7.ang_diff(d7.edge_bearing(ce), b0) > 55.0:
                        continue
                    fl = ed_stats.get(cid, {}).get("flow", 0.0)
                    if fl < 200.0:
                        continue
                    # Reject edge if it exceeds rho_hi!
                    if cid in edge_gc:
                        nl_c = max(1, sum(1 for ln in ce.getLanes() if ln.allows("passenger")))
                        rc = fl / max(nl_c * 1800.0 * edge_gc[cid], 1.0)
                        if rc > args.rho_hi:
                            continue
                    nxts.append((fl, ce))
                if not nxts:
                    return None
                nxts.sort(key=lambda x: -x[0])
                return nxts[0][1]

            cur_f = e0
            for _ in range(12):
                nx = step_chain(cur_f, True)
                if nx is None:
                    break
                chain.append(nx)
                seen_e.add(nx.getID())
                cur_f = nx
                if len({edge_tls_id[x.getID()] for x in chain if x.getID() in edge_tls_id}) >= 5:
                    break
            cur_b = e0
            for _ in range(12):
                pv = step_chain(cur_b, False)
                if pv is None:
                    break
                chain.insert(0, pv)
                seen_e.add(pv.getID())
                cur_b = pv
                if len({edge_tls_id[x.getID()] for x in chain if x.getID() in edge_tls_id}) >= 6:
                    break

            c_eids = [x.getID() for x in chain]
            c_tls = sorted({edge_tls_id[eid] for eid in c_eids if eid in edge_tls_id})
            c_act = [t for t in c_tls if tls_type.get(t) == "actuated"]
            if len(c_tls) < 3 or len(c_act) < 3:
                continue
            if any(t in used_tls for t in c_tls):
                continue
            pts = [(0.5 * (x.getShape()[0][0] + x.getShape()[-1][0]), 0.5 * (x.getShape()[0][1] + x.getShape()[-1][1])) for x in chain]
            cx = float(np.mean([p[0] for p in pts]))
            cy = float(np.mean([p[1] for p in pts]))
            if d7.min_dist_to_pts((cx, cy), kept_centers) < 1200.0:
                continue
            rhos = []
            flows = []
            for x in chain:
                eid = x.getID()
                fl = ed_stats.get(eid, {}).get("flow", 0.0)
                flows.append(fl)
                if eid in edge_gc:
                    nl_x = max(1, sum(1 for ln in x.getLanes() if ln.allows("passenger")))
                    rhos.append(fl / max(nl_x * 1800.0 * edge_gc[eid], 1.0))
            if not rhos:
                continue
            mx_r = float(max(rhos))
            if not (args.rho_lo <= mx_r <= args.rho_hi):
                continue
            tot_len = float(sum(x.getLength() for x in chain))
            if tot_len < 450.0 or tot_len > 3000.0:
                continue
            xs = [pt[0] for x in chain for pt in x.getShape()]
            ys = [pt[1] for x in chain for pt in x.getShape()]
            candidates.append({
                "seed_edge": seed_eid,
                "controlled_edges": c_eids,
                "n_edges": len(c_eids),
                "n_tls": len(c_tls),
                "n_actuated_tls": len(c_act),
                "tls_ids": c_tls,
                "length_m": round(tot_len, 2),
                "max_rho0": round(mx_r, 4),
                "mean_rho0": round(float(np.mean(rhos)), 4),
                "mean_flow_veh_h": round(float(np.mean(flows)), 1),
                "center_xy": [round(cx, 1), round(cy, 1)],
                "bbox": [round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)],
                "street_names": sorted({x.getName() for x in chain if x.getName()})[:4],
            })
            used_tls.update(c_tls)
            kept_centers.extend(pts)
            if len(candidates) >= args.max_corridors * 2:
                break

        # Spread evenly across [rho_lo, rho_hi] up to max_corridors
        candidates.sort(key=lambda x: -x["max_rho0"])
        if len(candidates) > args.max_corridors:
            idxs = np.linspace(0, len(candidates) - 1, args.max_corridors, dtype=int)
            selected = [candidates[i] for i in idxs]
        else:
            selected = candidates
        for i, c in enumerate(selected, start=1):
            c["corridor_id"] = f"berlin_mid_c{i:02d}"

        reg = {
            "stage": "stage8_r2_5_midband_registry",
            "created_utc": dt_mod.datetime.now(dt_mod.timezone.utc).isoformat(),
            "rho_band": [args.rho_lo, args.rho_hi],
            "source_baseline_edgedata": str(ed_path),
            "source_baseline_edgedata_sha256": sha256_file(ed_path),
            "extracted": False,
            "n_corridors": len(selected),
            "corridors": selected,
        }
        reg_path.write_text(json.dumps(reg, indent=2), encoding="utf-8")
        print(f"WROTE {reg_path}: {len(selected)} mid-band corridors:")
        for c in selected:
            print(f"  {c['corridor_id']}: max_rho0={c['max_rho0']:.4f} mean_rho0={c['mean_rho0']:.4f} n_tls={c['n_tls']} len={c['length_m']:.0f}m flow={c['mean_flow_veh_h']:.0f}")

        # Freeze Lock 3.0 strictly BEFORE extraction!
        if c_out_root.exists() and any(c_out_root.glob("berlin_mid_c*")):
            raise RuntimeError(f"ANTI-LEAKAGE ABORT: midband corridors already exist in {c_out_root}")
        lock2 = json.loads((repo / "05_experiment_runs/stage7_ns_hardcore_20261208/PREREGISTRATION_FREEZE_STAGE7.json").read_text(encoding="utf-8"))
        fm = lock2["fitted_models"]
        mu = np.array(fm["scaler_mu"], dtype=np.float64)
        sd = np.array(fm["scaler_sd"], dtype=np.float64)
        rho_mu = float(fm["rho_mu"])
        rho_sd = float(fm["rho_sd"])
        w0_e, b0_e = np.array(fm["P0_2R"]["w_ead"]), float(fm["P0_2R"]["b_ead"])
        w0_3, b0_3 = np.array(fm["P0_2R"]["w_3ch"]), float(fm["P0_2R"]["b_3ch"])
        cm = fm["conditional_medians_kg"]
        sigm = lambda z: float(1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z)))))
        preds = []
        for c in selected:
            rz = (c["max_rho0"] - rho_mu) / rho_sd
            p0e = sigm(float(w0_e[0] * rz + b0_e))
            p03 = sigm(float(w0_3[0] * rz + b0_3))
            preds.append({
                "corridor_id": c["corridor_id"],
                "max_rho0": c["max_rho0"],
                "P0_pcol_ead": round(p0e, 4),
                "P0_pcol_3ch": round(p03, 4),
                "pred_I_positive": 1,
                "pred_3ch_backlog_le_ead": 1,
            })
        lock3 = {
            "schema": "stage8_preregistration_midband_lock3",
            "frozen_utc": dt_mod.datetime.now(dt_mod.timezone.utc).isoformat(),
            "registry_sha256": sha256_file(reg_path),
            "corridor_out_root_existed_count": 0,
            "prospective_hypotheses": {
                "M1_transition": "Evaluate empirically whether eco_ead penalty and insertion-backlog incidence undergo a sharp jump or smooth increase across max_rho0 in [0.485, 0.640].",
                "M2_improvement_I": "eco_3ch_protected reduces complete-boundary (withInternal='true') whole-corridor CO2 relative to eco_ead (I > 0) across mid-band corridors.",
                "M3_net_N": "Report complete-boundary net CO2 vs no_eco (N = -dW_3ch) honestly across all mid-band corridors without suppressing adverse signs.",
            },
            "predictions": preds,
        }
        lock_path.write_text(json.dumps(lock3, indent=2), encoding="utf-8")
        print(f"FROZEN LOCK 3.0 -> {lock_path} (SHA256={sha256_file(lock_path)})")
        return

    # Extraction phase (ONLY after Lock 3.0 exists!)
    if not lock_path.exists():
        raise RuntimeError("REFUSING --extract before PREREGISTRATION_FREEZE_MIDBAND_LOCK3.json exists!")
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    rou_path = best_full / "berlin.rou.gz"
    bus_path = best_full / "berlin_bus.rou.xml"
    if not bus_path.exists():
        bus_path = None
    netconvert_bin = str(Path(args.sumo_bin).parent / "netconvert")
    # Locate cutRoutes.py in sumolib/sumo tools
    import sumolib as _sl2
    cut_cands = [
        Path(_sl2.__file__).resolve().parent.parent / "sumo" / "tools" / "route" / "cutRoutes.py",
        Path(_sl2.__file__).resolve().parent.parent / "route" / "cutRoutes.py",
        Path(args.sumo_bin).resolve().parent.parent / "share" / "sumo" / "tools" / "route" / "cutRoutes.py",
        Path(os.environ.get("SUMO_HOME", "/usr/share/sumo")) / "tools" / "route" / "cutRoutes.py",
    ]
    cut_routes_py = next((str(p) for p in cut_cands if p.exists()), None)
    if not cut_routes_py:
        # Fallback glob inside runtime prefix
        rt_root = Path(args.sumo_bin).resolve().parent.parent
        hits = list(rt_root.rglob("cutRoutes.py"))
        cut_routes_py = str(hits[0]) if hits else None
    if not cut_routes_py:
        raise FileNotFoundError(f"cutRoutes.py not found in {cut_cands}")
    # Ensure SUMO_HOME is set for cutRoutes.py subprocesses!
    sumo_home_dir = Path(cut_routes_py).resolve().parent.parent.parent
    os.environ["SUMO_HOME"] = str(sumo_home_dir)
    print(f"[MidBand Extract] net={net_path.name} rou={rou_path.name} cutRoutes={cut_routes_py} SUMO_HOME={sumo_home_dir}", flush=True)

    c_out_root.mkdir(parents=True, exist_ok=True)
    for c in reg["corridors"]:
        cid = c["corridor_id"]
        cdir = c_out_root / cid
        if (cdir / f"{cid}.sumocfg").exists() and (cdir / "corridor_manifest.json").exists():
            print(f"  [cached] {cid}")
            continue
        print(f"  Extracting {cid} (max_rho0={c['max_rho0']})...", flush=True)
        info = d7.extract_subnetwork(
            corridor=c,
            net_path=net_path,
            rou_path=rou_path,
            bus_path=bus_path,
            bus_stops=bus_stops if bus_stops.exists() else None,
            out_root=c_out_root,
            netconvert_bin=netconvert_bin,
            cut_routes_py=cut_routes_py,
            sumo_bin=args.sumo_bin,
            py_bin=sys.executable,
            buffer_m=1000.0,
        )
        if info.get("status") != "verified":
            raise RuntimeError(f"Extraction failed for {cid}: {info}")
        c["extraction"] = info
        c["sumocfg"] = info.get("sumocfg")
        (cdir / "corridor_manifest.json").write_text(json.dumps(c, indent=2), encoding="utf-8")
    reg["extracted"] = True
    reg_path.write_text(json.dumps(reg, indent=2), encoding="utf-8")
    print(f"DONE extracting {len(reg['corridors'])} mid-band corridors -> {c_out_root}")


if __name__ == "__main__":
    main()
