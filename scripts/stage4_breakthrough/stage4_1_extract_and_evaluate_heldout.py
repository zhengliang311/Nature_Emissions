#!/usr/bin/env python3
"""Stage 4.1 (Gate 4): Firewall-Enforced Blind Extraction of the 7 Untouched Berlin Held-Out Corridors
(c02, c04, c06, c08, c10, c12, c14) + Blind 3-Seed SUMO Evaluation.

HARD PRE-REGISTRATION GUARD:
  Refuses to execute unless PREREGISTRATION_FREEZE_STAGE3.json exists AND
  PREDICTIONS_BEFORE_EVALUATION.csv matches its frozen SHA-256 digest!
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default="/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
    ap.add_argument("--freeze-json", required=True, help="Path to Stage 3.3 PREREGISTRATION_FREEZE_STAGE3.json")
    ap.add_argument("--seeds", default="1001,1002,1003")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--extract-only", action="store_true")
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    freeze_path = Path(args.freeze_json).resolve()
    if not freeze_path.exists():
        raise RuntimeError(f"PRE-REGISTRATION FIREWALL BLOCKED: missing freeze file {freeze_path}")
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    pred_csv = Path(freeze["predictions_csv"])
    if not pred_csv.exists():
        raise RuntimeError(f"PRE-REGISTRATION FIREWALL BLOCKED: missing predictions CSV {pred_csv}")
    actual_sha = sha256_file(pred_csv)
    if actual_sha != freeze["predictions_csv_sha256"]:
        raise RuntimeError(f"PRE-REGISTRATION FIREWALL VIOLATION: SHA-256 mismatch on {pred_csv}!")
    print(f"FIREWALL VERIFIED: freeze={freeze['frozen_utc']} sha256={actual_sha[:16]}...", flush=True)

    sys.path.insert(0, str(repo / "scripts" / "stage1_breakthrough"))
    import stage1_0_discover_and_extract_berlin_corridors as s10
    import stage1_2_physics_optimal_controllers as s12

    reg = json.loads((repo / "05_experiment_runs" / "stage1_breakthrough_20261204" / "berlin_mitte_corridor_registry.json").read_text(encoding="utf-8"))
    ho_corridors = [c for c in reg["corridors"] if c.get("evidence_role") == "held_out_independent"]
    print(f"Extracting {len(ho_corridors)} untouched Berlin-Mitte HELD-OUT corridors...", flush=True)

    corridors_dir = repo / "04_simulation_assets" / "sumo" / "berlin_mitte_corridors_100pct"
    extracted = []
    for c in ho_corridors:
        cid = c["corridor_id"]
        cdir = corridors_dir / cid
        mpath = cdir / "corridor_manifest.json"
        if mpath.exists():
            m = json.loads(mpath.read_text(encoding="utf-8"))
            ex = m.get("extraction", {})
            if ex.get("status") == "verified":
                print(f"  [CACHED] {cid}: wall={ex.get('preflight_sim_wall_s')}s col={ex.get('collisions')} tp={ex.get('teleports')}", flush=True)
                extracted.append(m)
                continue
        print(f"  [EXTRACT] {cid} (n_tls={c['n_tls']}, len={c['total_length_m']}m, max_rho0={c['max_rho0']})...", flush=True)
        ex = s10.extract_corridor_subnetwork(c, buffer_m=750.0)
        manifest = {"corridor": c, "extraction": ex}
        print(f"    -> status={ex.get('status')} wall={ex.get('preflight_sim_wall_s')}s col={ex.get('collisions')} tp={ex.get('teleports')} ins={ex.get('inserted')} waitEnd={ex.get('waiting_end')}", flush=True)
        extracted.append(manifest)

    out_root = repo / "05_experiment_runs" / "stage4_breakthrough_20261204"
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / "berlin_heldout7_extraction_manifest.json").write_text(
        json.dumps({"stage": "stage4_1_berlin_heldout7_extraction", "freeze_sha256": actual_sha, "n_corridors": len(extracted), "corridors": extracted}, indent=2),
        encoding="utf-8",
    )
    if args.extract_only:
        print("EXTRACT_ONLY_DONE", flush=True)
        return

    seeds = [int(x.strip()) for x in args.seeds.split(",") if x.strip()]
    jobs = []
    for m in extracted:
        cid = m["corridor"]["corridor_id"]
        ex = m["extraction"]
        for st in ("no_eco", "eco_ead", "eco_2ch_only", "eco_3ch_protected"):
            for sd in seeds:
                jobs.append({
                    "sentinel": cid, "corridor_id": cid, "demand_scale": 1.0,
                    "fleet_profile": "berlin_2022_official", "strategy": st, "seed": sd,
                    "penetration": 1.0, "begin": 23400.0, "eval_begin": 25200.0, "end": 28800.0,
                    "step_length": 0.5, "sumocfg": ex["sumocfg"], "controlled_edges": ex["controlled_edges"],
                    "output_dir": str(out_root / "berlin_heldout7_sumo_panel" / cid / st / f"seed_{sd}"),
                })

    print(f"Launching {len(jobs)} BLIND HELD-OUT SUMO runs with workers={args.workers}...", flush=True)
    t0 = time.monotonic()
    results = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex_pool:
        futs = {ex_pool.submit(s12.run_single, j): j for j in jobs}
        for i, fut in enumerate(as_completed(futs), 1):
            r = fut.result()["result"]
            results.append(r)
            p, tc = r["partition"], r["three_channel"]
            print(
                f"[{i:03d}/{len(jobs):03d}] HO {r['corridor_id']:15s} {r['strategy']:17s} s={r['seed']} | "
                f"wall={r['wall_s']:5.1f}s micro={p['co2_micro_kg']:6.2f}kg whole={p['co2_whole_kg']:7.2f}kg "
                f"G={tc['G_s']} Qx={tc['Qx']} col={r['collisions']} tp={r['teleports']} leak={r['leakage']}",
                flush=True,
            )

    summary_path = out_root / "berlin_heldout7_sumo_panel_summary.json"
    summary_path.write_text(json.dumps({
        "stage": "stage4_1_berlin_heldout7_blind_sumo_panel",
        "freeze_sha256": actual_sha,
        "elapsed_s": round(time.monotonic() - t0, 2),
        "n_runs": len(results),
        "total_collisions": sum(r["collisions"] for r in results),
        "total_teleports": sum(r["teleports"] for r in results),
        "total_leakage": sum(r["leakage"] for r in results),
        "runs": results,
    }, indent=2), encoding="utf-8")
    print(f"WROTE {summary_path}", flush=True)


if __name__ == "__main__":
    main()

