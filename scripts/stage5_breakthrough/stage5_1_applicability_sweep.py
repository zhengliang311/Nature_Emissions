#!/usr/bin/env python3
"""Stage 5.1: R3 Applicability Boundary Phase Diagram Sweep:
  - Effective Participation / Voluntary Activation & Compliance: p_eff in {0.10, 0.25, 0.50, 0.75, 1.00}
  - Demand Load Sweep (rho_0 axis): demand_scale in {0.75, 0.90, 1.00, 1.15, 1.30}
  - Strategies: no_eco, eco_ead, eco_3ch_protected
Maps the exact (rho_0, p_eff) regime boundary for R3 contrasts I = E(e) - E(m) and N = E(0) - E(m).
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
    ap.add_argument("--corridor-id", default="berlin_mitte_c01")
    ap.add_argument("--penetrations", default="0.10,0.25,0.50,0.75,1.00")
    ap.add_argument("--scales", default="0.75,0.90,1.00,1.15,1.30")
    ap.add_argument("--seeds", default="1001,1002")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--repo-root", default=os.environ.get("NATURE_EMISSIONS_REPO", "/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions"))
    ap.add_argument("--sumo-bin", default=os.environ.get("SUMO_BIN", "/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/bin/sumo"))
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    os.environ["NATURE_EMISSIONS_REPO"] = str(repo)
    os.environ["SUMO_BIN"] = str(args.sumo_bin)
    sys.path.insert(0, str(repo / "scripts" / "stage1_breakthrough"))
    import stage1_2_physics_optimal_controllers as s12

    pens = [float(x) for x in args.penetrations.split(",") if x.strip()]
    scales = [float(x) for x in args.scales.split(",") if x.strip()]
    seeds = [int(x) for x in args.seeds.split(",") if x.strip()]

    mp = repo / "04_simulation_assets" / "sumo" / "berlin_mitte_corridors_100pct" / args.corridor_id / "corridor_manifest.json"
    cman = json.loads(mp.read_text(encoding="utf-8"))["extraction"]

    out_root = repo / "05_experiment_runs" / "stage5_breakthrough_20261204" / "applicability_phase_diagram" / args.corridor_id
    out_root.mkdir(parents=True, exist_ok=True)

    jobs = []
    # 1. Baseline no_eco for each demand_scale x seed
    for sc in scales:
        for sd in seeds:
            jobs.append({
                "sentinel": args.corridor_id, "corridor_id": args.corridor_id, "demand_scale": sc,
                "fleet_profile": "berlin_2022_official", "strategy": "no_eco", "seed": sd,
                "penetration": 1.0, "begin": 23400.0, "eval_begin": 25200.0, "end": 28800.0,
                "step_length": 0.5, "sumocfg": cman["sumocfg"], "controlled_edges": cman["controlled_edges"],
                "output_dir": str(out_root / f"sc{int(round(sc*100)):03d}" / "p100" / "no_eco" / f"seed_{sd}"),
            })
            # 2. Full (scale x penetration) grid for eco_ead & eco_3ch_protected
            for p in pens:
                # Keep full 2D grid for seed 1001, and 1.0/0.50/0.25 for seed 1002 to stay crisp & fast
                if sd != seeds[0] and p not in (0.25, 0.50, 1.0):
                    continue
                for st in ("eco_ead", "eco_3ch_protected"):
                    jobs.append({
                        "sentinel": args.corridor_id, "corridor_id": args.corridor_id, "demand_scale": sc,
                        "fleet_profile": "berlin_2022_official", "strategy": st, "seed": sd,
                        "penetration": p, "begin": 23400.0, "eval_begin": 25200.0, "end": 28800.0,
                        "step_length": 0.5, "sumocfg": cman["sumocfg"], "controlled_edges": cman["controlled_edges"],
                        "output_dir": str(out_root / f"sc{int(round(sc*100)):03d}" / f"p{int(round(p*100)):03d}" / st / f"seed_{sd}"),
                    })

    print(f"Launching {len(jobs)} Stage 5.1 applicability phase-diagram runs ({args.corridor_id}) with workers={args.workers}...", flush=True)
    t0 = time.monotonic()
    results = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(s12.run_single, j): j for j in jobs}
        for i, fut in enumerate(as_completed(futs), 1):
            r = fut.result()["result"]
            results.append(r)
            p = r["partition"]
            print(
                f"[{i:03d}/{len(jobs):03d}] sc={r['demand_scale']:.2f} p={r['penetration']:.2f} {r['strategy']:17s} s={r['seed']} | "
                f"micro={p['co2_micro_kg']:6.2f}kg whole={p['co2_whole_kg']:7.2f}kg col={r['collisions']} tp={r['teleports']}",
                flush=True,
            )

    by_k = {(round(r["demand_scale"], 2), round(r["penetration"], 2), r["strategy"], r["seed"]): r for r in results}
    grid = []
    for sc in scales:
        for p in pens:
            i_list, n_list, e_vs_0_list = [], [], []
            for sd in seeds:
                r0 = by_k.get((round(sc, 2), 1.0, "no_eco", sd))
                re = by_k.get((round(sc, 2), round(p, 2), "eco_ead", sd))
                rm = by_k.get((round(sc, 2), round(p, 2), "eco_3ch_protected", sd))
                if r0 and re and rm:
                    i_list.append(re["partition"]["co2_whole_kg"] - rm["partition"]["co2_whole_kg"])
                    n_list.append(r0["partition"]["co2_whole_kg"] - rm["partition"]["co2_whole_kg"])
                    e_vs_0_list.append(re["partition"]["co2_whole_kg"] - r0["partition"]["co2_whole_kg"])
            if i_list:
                grid.append({
                    "demand_scale": sc, "penetration_eff": p, "n_seeds": len(i_list),
                    "dE_eco_ead_vs_0_kg": round(float(np.mean(e_vs_0_list)), 3),
                    "R3_I_Ee_minus_Em_kg": round(float(np.mean(i_list)), 3),
                    "R3_N_E0_minus_Em_kg": round(float(np.mean(n_list)), 3),
                })

    out_json = out_root / "applicability_phase_diagram_summary.json"
    out_json.write_text(json.dumps({
        "stage": "stage5_1_applicability_phase_diagram",
        "corridor_id": args.corridor_id,
        "elapsed_s": round(time.monotonic() - t0, 2),
        "n_runs": len(results),
        "total_collisions": sum(r["collisions"] for r in results),
        "total_teleports": sum(r["teleports"] for r in results),
        "phase_grid": grid,
        "runs": results,
    }, indent=2), encoding="utf-8")
    print(f"WROTE {out_json}", flush=True)


if __name__ == "__main__":
    main()
