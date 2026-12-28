#!/usr/bin/env python3
"""Stage 1.1 (Gate 1): Execute 5-Strategy x 3-Seed Paired Controller Benchmark on
100%-Scale Real Berlin-Mitte Signalized Corridors + Three-Channel Capacity Decomposition
+ Electrification (BEV Regen) Sensitivity Probe."""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

REPO = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
RT_BIN = Path("/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/bin")
PY_BIN = RT_BIN / "python"
SUMO_BIN = RT_BIN / "sumo"
BENCH_SCRIPT = REPO / "scripts" / "stage1_breakthrough" / "stage1_corridor_controller_benchmark_v2.py"
STAGE1_OUT = REPO / "05_experiment_runs" / "stage1_breakthrough_20261204"
REGISTRY_PATH = STAGE1_OUT / "berlin_mitte_corridor_registry.json"


def run_one(job: dict) -> dict:
    out_dir = Path(job["output_dir"])
    summary_path = out_dir / "stage1_run_summary.json"
    if summary_path.exists() and not job.get("force", False):
        data = json.loads(summary_path.read_text(encoding="utf-8"))
        return {"job": job, "status": "cached", "result": data}

    cmd = [
        str(PY_BIN), "-u", str(BENCH_SCRIPT),
        "--sumo-binary", str(SUMO_BIN),
        "--sumocfg", job["sumocfg"],
        "--controlled-edges", ",".join(job["controlled_edges"]),
        "--output-dir", str(out_dir),
        "--strategy", job["strategy"],
        "--fleet-profile", job["fleet_profile"],
        "--begin", str(job["begin"]),
        "--eval-begin", str(job["eval_begin"]),
        "--end", str(job["end"]),
        "--step-length", str(job["step_length"]),
        "--seed", str(job["seed"]),
        "--penetration", str(job["penetration"]),
        "--demand-scale", str(job["demand_scale"]),
        "--mpc-steps", str(job.get("mpc_steps", 30)),
        "--mpc-control-dt", str(job.get("mpc_control_dt", 1.0)),
        "--disable-teleport",
    ]
    t0 = time.monotonic()
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    wall = round(time.monotonic() - t0, 2)
    if p.returncode != 0 or not summary_path.exists():
        return {
            "job": job,
            "status": "failed",
            "rc": p.returncode,
            "wall_s": wall,
            "stderr_tail": p.stderr[-800:],
            "stdout_tail": p.stdout[-400:],
        }
    data = json.loads(summary_path.read_text(encoding="utf-8"))
    return {"job": job, "status": "ok", "wall_s": wall, "result": data}


def safe_diff(a: float | None, b: float | None) -> float | None:
    if a is None or b is None:
        return None
    return round(a - b, 5)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seeds", default="1001,1002,1003")
    ap.add_argument("--strategies", default="no_eco,spat_glosa,spat_glosa_protected,causal_mpc,causal_mpc_protected")
    ap.add_argument("--sentinels", default="dev_sat,dev_mod")
    ap.add_argument("--demand-scales", default="1.0,1.4")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    t0 = time.monotonic()
    reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    seeds = [int(x) for x in args.seeds.split(",") if x.strip()]
    strategies = [x.strip() for x in args.strategies.split(",") if x.strip()]
    sentinel_keys = [x.strip() for x in args.sentinels.split(",") if x.strip()]
    scales = [float(x) for x in args.demand_scales.split(",") if x.strip()]

    jobs: list[dict] = []
    # Core Gate 1 matrix: sentinels x demand_scales x strategies x seeds (official Berlin 2022 fleet)
    for sk in sentinel_keys:
        meta = reg["stage1_sentinels"].get(sk)
        if not meta or meta.get("status") != "verified":
            print(f"SKIPPING unverified sentinel {sk}: {meta}", flush=True)
            continue
        cid = meta["corridor_id"]
        for sc in scales:
            sc_tag = f"sc{int(round(sc * 100)):03d}"
            for st in strategies:
                for seed in seeds:
                    jobs.append({
                        "group": "core_gate1",
                        "sentinel": sk,
                        "corridor_id": cid,
                        "demand_scale": sc,
                        "fleet_profile": "berlin_2022_official",
                        "strategy": st,
                        "seed": seed,
                        "penetration": 1.0,
                        "begin": 23400.0,
                        "eval_begin": 25200.0,
                        "end": 28800.0,
                        "step_length": 0.5,
                        "sumocfg": meta["sumocfg"],
                        "controlled_edges": meta["controlled_edges"],
                        "output_dir": str(STAGE1_OUT / "benchmark_v2" / cid / sc_tag / "berlin_2022_official" / st / f"seed_{seed}"),
                        "force": args.force,
                    })

    # Quick BEV Electrification sensitivity probe on dev_sat (scale=1.0, seed=1001, 50% & 100% BEV)
    if "dev_sat" in reg["stage1_sentinels"] and reg["stage1_sentinels"]["dev_sat"].get("status") == "verified":
        meta = reg["stage1_sentinels"]["dev_sat"]
        cid = meta["corridor_id"]
        for fp in ("berlin_2035_bev50", "bev_only"):
            for st in ("no_eco", "spat_glosa", "spat_glosa_protected"):
                jobs.append({
                    "group": "bev_probe",
                    "sentinel": "dev_sat",
                    "corridor_id": cid,
                    "demand_scale": 1.0,
                    "fleet_profile": fp,
                    "strategy": st,
                    "seed": 1001,
                    "penetration": 1.0,
                    "begin": 23400.0,
                    "eval_begin": 25200.0,
                    "end": 28800.0,
                    "step_length": 0.5,
                    "sumocfg": meta["sumocfg"],
                    "controlled_edges": meta["controlled_edges"],
                    "output_dir": str(STAGE1_OUT / "benchmark_v2" / cid / "sc100" / fp / st / "seed_1001"),
                    "force": args.force,
                })

    print(f"Launching {len(jobs)} Stage 1 runs with workers={args.workers}...", flush=True)
    completed: list[dict] = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(run_one, j): j for j in jobs}
        done_n = 0
        for fut in as_completed(futs):
            rec = fut.result()
            completed.append(rec)
            done_n += 1
            j = rec["job"]
            if rec["status"] in ("ok", "cached"):
                r = rec["result"]
                p = r["partitioned_eval_accounting"]
                print(
                    f"[{done_n}/{len(jobs)}] {j['sentinel']} sc={j['demand_scale']} {j['fleet_profile'][:10]} "
                    f"{j['strategy']:21s} s={j['seed']} -> wall={r['wall_s']}s "
                    f"micro={p['co2_micro_kg']:.2f}kg whole={p['co2_whole_kg']:.2f}kg "
                    f"col={r['sumo_stats'].get('safety', {}).get('collisions')} "
                    f"tp={r['sumo_stats'].get('teleports', {}).get('total')} "
                    f"leak={r['leakage_violations']}",
                    flush=True,
                )
            else:
                print(f"[{done_n}/{len(jobs)}] FAILED {j['sentinel']} {j['strategy']} s={j['seed']}: {rec.get('stderr_tail', '')[:200]}", flush=True)

    # Index results for paired comparisons
    by_key = {}
    for rec in completed:
        if rec["status"] in ("ok", "cached"):
            j = rec["job"]
            key = (j["sentinel"], j["demand_scale"], j["fleet_profile"], j["strategy"], j["seed"])
            by_key[key] = rec["result"]

    paired_rows = []
    for (sk, sc, fp, st, seed), res in sorted(by_key.items()):
        if st == "no_eco":
            continue
        base = by_key.get((sk, sc, fp, "no_eco", seed))
        if base is None:
            continue
        bp = base["partitioned_eval_accounting"]
        rp = res["partitioned_eval_accounting"]
        bt = base["tripinfo_summary"]
        rt = res["tripinfo_summary"]
        bc = base["three_channel_capacity_diagnostics"]
        rc = res["three_channel_capacity_diagnostics"]

        d_micro_kg = rp["co2_micro_kg"] - bp["co2_micro_kg"]
        d_micro_pct = 100.0 * d_micro_kg / max(bp["co2_micro_kg"], 1e-9) if bp["co2_micro_kg"] > 0 else 0.0
        d_whole_kg = rp["co2_whole_kg"] - bp["co2_whole_kg"]
        d_whole_pct = 100.0 * d_whole_kg / max(bp["co2_whole_kg"], 1e-9) if bp["co2_whole_kg"] > 0 else 0.0
        d_elec_kwh = rp["electricity_whole_kwh"] - bp["electricity_whole_kwh"]
        d_elec_pct = 100.0 * d_elec_kwh / max(bp["electricity_whole_kwh"], 1e-9) if bp["electricity_whole_kwh"] > 0 else 0.0

        # Three-Channel capacity perturbation estimate ell_obs vs ell_pred
        c0 = bc["mean_queued_green_crossings_veh"]
        cs = rc["mean_queued_green_crossings_veh"]
        ell_obs = ((c0 - cs) / c0) if (c0 and cs and c0 > 0) else None
        h0, hs = bc["mean_late_headway_s"], rc["mean_late_headway_s"]
        l0, ls = bc["mean_startup_lost_L4_s"], rc["mean_startup_lost_L4_s"]
        g0, gs = bc["mean_green_duration_s"], rc["mean_green_duration_s"]
        ell_pred = None
        if all(x is not None for x in (h0, hs, l0, ls, g0, gs)) and h0 > 0 and (g0 - l0) > 1.0:
            ell_pred = (hs - h0) / h0 + (ls - l0) / (g0 - l0) - (gs - g0) / (g0 - l0)

        paired_rows.append({
            "sentinel": sk,
            "demand_scale": sc,
            "fleet_profile": fp,
            "strategy": st,
            "seed": seed,
            "collisions": int(res["sumo_stats"].get("safety", {}).get("collisions", -1)),
            "teleports": int(res["sumo_stats"].get("teleports", {}).get("total", -1)),
            "leakage_violations": res["leakage_violations"],
            "base_co2_micro_kg": bp["co2_micro_kg"],
            "d_co2_micro_kg": round(d_micro_kg, 4),
            "d_co2_micro_pct": round(d_micro_pct, 3),
            "base_co2_whole_kg": bp["co2_whole_kg"],
            "d_co2_whole_kg": round(d_whole_kg, 4),
            "d_co2_whole_pct": round(d_whole_pct, 3),
            "d_elec_whole_kwh": round(d_elec_kwh, 4),
            "d_elec_whole_pct": round(d_elec_pct, 3),
            "d_duration_veh_s": round(rt["duration_veh_s"] - bt["duration_veh_s"], 2),
            "d_waiting_veh_s": round(rt["waiting_veh_s"] - bt["waiting_veh_s"], 2),
            "d_depart_delay_veh_s": round(rt["depart_delay_veh_s"] - bt["depart_delay_veh_s"], 2),
            "d_unfinished_trips": rt["n_unfinished"] - bt["n_unfinished"],
            "d_h_late_s": safe_diff(hs, h0),
            "d_t4_startup_s": safe_diff(rc["mean_t_4th_startup_s"], bc["mean_t_4th_startup_s"]),
            "d_L4_s": safe_diff(ls, l0),
            "d_green_dur_s": safe_diff(gs, g0),
            "d_queued_crossings": safe_diff(cs, c0),
            "ell_obs": round(ell_obs, 4) if ell_obs is not None else None,
            "ell_pred": round(ell_pred, 4) if ell_pred is not None else None,
            "mpc_ms_per_call": res["mpc_ms_per_call"],
            "wall_s": res["wall_s"],
        })

    # Write CSV
    csv_path = STAGE1_OUT / "stage1_1_paired_results.csv"
    if paired_rows:
        with open(csv_path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(paired_rows[0].keys()))
            w.writeheader()
            w.writerows(paired_rows)

    # Aggregate mean across paired seeds per (sentinel, scale, fleet, strategy)
    agg = {}
    groups = sorted({(r["sentinel"], r["demand_scale"], r["fleet_profile"], r["strategy"]) for r in paired_rows})
    for g in groups:
        sub = [r for r in paired_rows if (r["sentinel"], r["demand_scale"], r["fleet_profile"], r["strategy"]) == g]
        g_key = f"{g[0]}|sc={g[1]}|{g[2]}|{g[3]}"
        def m_or_none(field):
            vals = [r[field] for r in sub if r[field] is not None]
            return round(float(np.mean(vals)), 4) if vals else None
        agg[g_key] = {
            "n_seeds": len(sub),
            "max_collisions": max(r["collisions"] for r in sub),
            "max_teleports": max(r["teleports"] for r in sub),
            "max_leakage": max(r["leakage_violations"] for r in sub),
            "mean_d_co2_micro_pct": m_or_none("d_co2_micro_pct"),
            "mean_d_co2_micro_kg": m_or_none("d_co2_micro_kg"),
            "mean_d_co2_whole_pct": m_or_none("d_co2_whole_pct"),
            "mean_d_co2_whole_kg": m_or_none("d_co2_whole_kg"),
            "mean_d_elec_whole_pct": m_or_none("d_elec_whole_pct"),
            "mean_d_duration_veh_s": m_or_none("d_duration_veh_s"),
            "mean_d_waiting_veh_s": m_or_none("d_waiting_veh_s"),
            "mean_d_h_late_s": m_or_none("d_h_late_s"),
            "mean_d_t4_startup_s": m_or_none("d_t4_startup_s"),
            "mean_d_green_dur_s": m_or_none("d_green_dur_s"),
            "mean_d_queued_crossings": m_or_none("d_queued_crossings"),
            "mean_ell_obs": m_or_none("ell_obs"),
            "mean_ell_pred": m_or_none("ell_pred"),
            "mean_mpc_ms": m_or_none("mpc_ms_per_call"),
        }

    summary = {
        "stage": "stage1_1_sentinel_benchmark",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_elapsed_s": round(time.monotonic() - t0, 2),
        "n_jobs_total": len(jobs),
        "n_jobs_ok": sum(1 for r in completed if r["status"] in ("ok", "cached")),
        "n_jobs_failed": sum(1 for r in completed if r["status"] not in ("ok", "cached")),
        "paired_csv": str(csv_path),
        "aggregated_contrasts": agg,
    }
    out_json = STAGE1_OUT / "stage1_1_sentinel_benchmark_summary.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"WROTE {out_json}", flush=True)
    print(json.dumps(agg, indent=2), flush=True)


if __name__ == "__main__":
    main()
