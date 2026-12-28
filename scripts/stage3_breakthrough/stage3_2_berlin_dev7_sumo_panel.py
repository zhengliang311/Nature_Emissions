#!/usr/bin/env python3
"""Stage 3.2A: Full 7-Corridor Berlin Development SUMO Panel (3 paired seeds x 4 strategies)
+ Penetration x Advisory-Compliance Applicability Sweep on Sentinels.
Runs cleanly on 311linux or gpu1 via portable env vars.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corridors", default="berlin_mitte_c01,berlin_mitte_c03,berlin_mitte_c05,berlin_mitte_c07,berlin_mitte_c09,berlin_mitte_c11,berlin_mitte_c13")
    ap.add_argument("--strategies", default="no_eco,eco_ead,eco_2ch_only,eco_3ch_protected")
    ap.add_argument("--seeds", default="1001,1002,1003")
    ap.add_argument("--penetrations", default="1.0")
    ap.add_argument("--fleet-profile", default="berlin_2022_official")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--output-tag", default="berlin_dev7_sumo_panel_v1")
    ap.add_argument("--repo-root", default=os.environ.get("NATURE_EMISSIONS_REPO", "/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions"))
    ap.add_argument("--sumo-bin", default=os.environ.get("SUMO_BIN", "/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/bin/sumo"))
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    os.environ["NATURE_EMISSIONS_REPO"] = str(repo)
    os.environ["SUMO_BIN"] = str(args.sumo_bin)
    sys.path.insert(0, str(repo / "scripts" / "stage1_breakthrough"))
    import stage1_2_physics_optimal_controllers as s12

    cids = [x.strip() for x in args.corridors.split(",") if x.strip()]
    strats = [x.strip() for x in args.strategies.split(",") if x.strip()]
    seeds = [int(x.strip()) for x in args.seeds.split(",") if x.strip()]
    pens = [float(x.strip()) for x in args.penetrations.split(",") if x.strip()]

    out_root = repo / "05_experiment_runs" / "stage3_breakthrough_20261204" / args.output_tag
    out_root.mkdir(parents=True, exist_ok=True)

    jobs = []
    for cid in cids:
        mp = repo / "04_simulation_assets" / "sumo" / "berlin_mitte_corridors_100pct" / cid / "corridor_manifest.json"
        cman = json.loads(mp.read_text(encoding="utf-8"))["extraction"]
        for p in pens:
            for st in strats:
                if st == "no_eco" and p != pens[0]:
                    continue
                for sd in seeds:
                    jobs.append({
                        "sentinel": cid,
                        "corridor_id": cid,
                        "demand_scale": 1.0,
                        "fleet_profile": args.fleet_profile,
                        "strategy": st,
                        "seed": sd,
                        "penetration": p if st != "no_eco" else 1.0,
                        "begin": 23400.0,
                        "eval_begin": 25200.0,
                        "end": 28800.0,
                        "step_length": 0.5,
                        "sumocfg": cman["sumocfg"],
                        "controlled_edges": cman["controlled_edges"],
                        "output_dir": str(out_root / cid / f"p{int(round((p if st != 'no_eco' else 1.0)*100)):03d}" / st / f"seed_{sd}"),
                    })

    print(f"Launching {len(jobs)} Stage 3.2A SUMO runs with workers={args.workers}...", flush=True)
    t0 = time.monotonic()
    results = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(s12.run_single, j): j for j in jobs}
        for i, fut in enumerate(as_completed(futs), 1):
            rec = fut.result()
            r = rec["result"]
            results.append(r)
            p = r["partition"]
            tc = r["three_channel"]
            print(
                f"[{i:03d}/{len(jobs):03d}] {r['corridor_id']:15s} p={r['penetration']:.2f} {r['strategy']:17s} s={r['seed']} | "
                f"wall={r['wall_s']:5.1f}s micro={p['co2_micro_kg']:6.2f}kg whole={p['co2_whole_kg']:7.2f}kg "
                f"G={tc['G_s']} h={tc['h_late_s']} Qx={tc['Qx']} col={r['collisions']} tp={r['teleports']} leak={r['leakage']}",
                flush=True,
            )

    # Paired summary per corridor x penetration x strategy
    by_key = {(r["corridor_id"], round(r["penetration"], 2), r["strategy"], r["seed"]): r for r in results}
    paired_table = []
    for cid in cids:
        for p in pens:
            for st in strats:
                if st == "no_eco":
                    continue
                d_mic, d_who, d_who_pct, d_qx, d_g = [], [], [], [], []
                imp_cnt = 0
                for sd in seeds:
                    r0 = by_key.get((cid, 1.0, "no_eco", sd))
                    rs = by_key.get((cid, round(p, 2), st, sd))
                    if not r0 or not rs:
                        continue
                    dm = rs["partition"]["co2_micro_kg"] - r0["partition"]["co2_micro_kg"]
                    dw = rs["partition"]["co2_whole_kg"] - r0["partition"]["co2_whole_kg"]
                    d_mic.append(dm)
                    d_who.append(dw)
                    d_who_pct.append(100.0 * dw / max(r0["partition"]["co2_whole_kg"], 1e-6))
                    if dw < 0:
                        imp_cnt += 1
                    if r0["three_channel"]["Qx"] and rs["three_channel"]["Qx"]:
                        d_qx.append(rs["three_channel"]["Qx"] - r0["three_channel"]["Qx"])
                    if r0["three_channel"]["G_s"] and rs["three_channel"]["G_s"]:
                        d_g.append(rs["three_channel"]["G_s"] - r0["three_channel"]["G_s"])
                paired_table.append({
                    "corridor_id": cid,
                    "penetration": p,
                    "strategy": st,
                    "n_seeds": len(d_who),
                    "n_improved": imp_cnt,
                    "d_micro_mean_kg": round(float(np.mean(d_mic)), 4) if d_mic else None,
                    "d_whole_mean_kg": round(float(np.mean(d_who)), 4) if d_who else None,
                    "d_whole_sd_kg": round(float(np.std(d_who, ddof=1)), 4) if len(d_who) > 1 else 0.0,
                    "d_whole_mean_pct": round(float(np.mean(d_who_pct)), 3) if d_who_pct else None,
                    "d_Qx_mean": round(float(np.mean(d_qx)), 4) if d_qx else None,
                    "d_G_mean_s": round(float(np.mean(d_g)), 4) if d_g else None,
                })

    summary = {
        "stage": "stage3_2a_berlin_sumo_panel",
        "output_tag": args.output_tag,
        "elapsed_s": round(time.monotonic() - t0, 2),
        "n_runs": len(results),
        "total_collisions": sum(r["collisions"] for r in results),
        "total_teleports": sum(r["teleports"] for r in results),
        "total_leakage": sum(r["leakage"] for r in results),
        "paired_summary": paired_table,
        "runs": results,
    }
    out_json = out_root / "sumo_panel_summary.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"WROTE {out_json}", flush=True)


if __name__ == "__main__":
    main()
