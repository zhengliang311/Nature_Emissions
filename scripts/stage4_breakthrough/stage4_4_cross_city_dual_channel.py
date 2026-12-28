#!/usr/bin/env python3
"""Stage 4.4: Cross-City Dual-Channel Contrast (Leipzig v1.3 1pct & Los Angeles WSC v1.1 1pct vs Berlin).
Uses GenericCrossCityMATSimRunner with identical F (R0D0M0), R (R1D0M0), A (R1D1M1) switches
and unified HBEFA4.2 state-dependent accounting under identical dimensionless corridor
capacity perturbations ell in {0.00 (no_eco / eco_3ch_protected), 0.25 (moderate eco_ead), 0.45 (collapse)}.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import os
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np


def run_generic_matsim(
    run_dir: Path,
    java_bin: Path,
    classes_dir: Path,
    matsim_jar: Path,
    net_file: Path,
    plans_file: Path,
    veh_file: Path | None,
    ts_file: Path | None,
    tv_file: Path | None,
    change_events: Path | None,
    combo: str,
    iterations: int,
    seed: int,
    threads: int,
    xmx_gb: int,
    use_pt: bool,
    save_plans: bool,
    pt_asc: float,
    car_asc: float,
    crs: str = "EPSG:25832",
) -> dict:
    run_dir.mkdir(parents=True, exist_ok=True)
    sim_dir = run_dir / "simulation"
    metrics_json = sim_dir / "final_system_metrics.json"
    link_csv_gz = sim_dir / "final_link_hourly_car.csv.gz"
    if metrics_json.exists() and link_csv_gz.exists():
        return {"status": "cached", "sim_dir": str(sim_dir), "metrics": json.loads(metrics_json.read_text(encoding="utf-8"))}

    cmd = [
        str(java_bin), f"-Xmx{xmx_gb}g", "-Djava.awt.headless=true",
        "-cp", os.pathsep.join((str(classes_dir), str(matsim_jar))),
        "GenericCrossCityMATSimRunner",
        "--network", str(net_file),
        "--plans", str(plans_file),
        "--behavior-combination", combo,
        "--sample-factor", "0.01",
        "--iterations", str(iterations),
        "--seed", str(seed),
        "--threads", str(threads),
        "--output", str(sim_dir),
        "--use-pt", "true" if use_pt else "false",
        "--save-plans", "true" if save_plans else "false",
        "--pt-asc", str(pt_asc),
        "--car-asc", str(car_asc),
        "--crs", str(crs),
    ]
    if veh_file and veh_file.exists():
        cmd.extend(["--vehicles", str(veh_file)])
    if use_pt and ts_file and tv_file and ts_file.exists() and tv_file.exists():
        cmd.extend(["--transit-schedule", str(ts_file), "--transit-vehicles", str(tv_file)])
    if change_events is not None:
        cmd.extend(["--change-events", str(change_events)])

    t0 = time.monotonic()
    with (run_dir / "matsim.log").open("w", encoding="utf-8") as logf:
        p = subprocess.run(cmd, stdout=logf, stderr=subprocess.STDOUT, timeout=3600)
    wall = round(time.monotonic() - t0, 2)
    if p.returncode != 0 or not metrics_json.exists():
        tail = (run_dir / "matsim.log").read_text(encoding="utf-8", errors="ignore")[-1200:]
        return {"status": "failed", "rc": p.returncode, "wall_s": wall, "log_tail": tail}
    return {
        "status": "ok", "wall_s": wall, "sim_dir": str(sim_dir),
        "metrics": json.loads(metrics_json.read_text(encoding="utf-8")),
    }


def select_top_congested_arterial_links(link_csv_gz: Path, n_links: int = 35, peak_hour: int = 7) -> list[str]:
    """Select top congested peak-hour arterial links (urban speed 8-20 m/s, highest peak volume) outcome-independently."""
    cands = []
    with gzip.open(link_csv_gz, "rt", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if int(r["hour"]) != peak_hour:
                continue
            fs = float(r["freespeed_mps"])
            cnt = float(r["count"])
            length = float(r["length_m"])
            sum_tt = float(r["sum_tt_s"])
            if 8.0 <= fs <= 22.0 and length >= 40.0 and cnt >= 5.0:
                v_mean = (cnt * length) / max(sum_tt, 0.1)
                delay_ratio = 1.0 - min(1.0, v_mean / max(fs, 1.0))
                score = cnt * (1.0 + 2.0 * delay_ratio)
                cands.append((score, r["link_id"], cnt, fs, v_mean))
    cands.sort(reverse=True)
    return [c[1] for c in cands[:n_links]]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", required=True, choices=["leipzig", "los_angeles"])
    ap.add_argument("--repo-root", default=os.environ.get("NATURE_EMISSIONS_REPO", "/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions"))
    ap.add_argument("--java-bin", default=os.environ.get("JAVA_BIN", "/home/zhengliang/Nature_Emissions_Central/runtime/java21/zulu21.52.203-ca-jdk21.0.12.1-linux_x64/bin/java"))
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--xmx-gb", type=int, default=6)
    ap.add_argument("--warmup-iters", type=int, default=15)
    ap.add_argument("--eval-iters", type=int, default=15)
    ap.add_argument("--seed", type=int, default=1001)
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    sys.path.insert(0, str(repo / "scripts" / "stage1_breakthrough"))
    sys.path.insert(0, str(repo / "scripts" / "stage2_breakthrough"))
    import stage1_2_physics_optimal_controllers as s12
    import stage2_1_berlin_outer_loop_coupler as s21

    java_bin = Path(args.java_bin)
    matsim_jar = repo / "04_simulation_assets" / "matsim" / "open_berlin" / "repo" / "matsim-berlin-6.4-v6.0-350-g04d23cd.jar"
    classes_dir = repo / "scripts" / "stage2_breakthrough" / "classes"
    hbefa4_map = repo / "04_simulation_assets" / "emissions" / "hbefa42_exact_emissions_map.json"
    out_root = repo / "05_experiment_runs" / "stage4_breakthrough_20261204" / "cross_city_dual_channel" / args.city
    out_root.mkdir(parents=True, exist_ok=True)

    if args.city == "leipzig":
        in_dir = repo / "04_simulation_assets" / "matsim" / "leipzig_v1p3" / "input"
        net_f = in_dir / "leipzig-v1.3-network-with-pt.xml.gz"
        plans_init = in_dir / "leipzig-v1.3-1pct.plans-initial.xml.gz"
        veh_f = None  # defaultVehicle cleanly avoids vtype/id mismatch
        ts_f = in_dir / "leipzig-v1.3-transitSchedule.xml.gz"
        tv_f = in_dir / "leipzig-v1.3-transitVehicles.xml.gz"
        use_pt = True
        pt_asc, car_asc = -0.3, -0.5  # European urban transit-competitive city
        crs = "EPSG:25832"
    else:
        in_dir = repo / "04_simulation_assets" / "matsim" / "los_angeles_v1" / "input"
        net_f = in_dir / "WSC-reduced-v1.1-network_2020-05-07.xml.gz"
        plans_init = in_dir / "WSC-reduced-v1.1-population-1pct_2020-05-07.xml.gz"
        veh_f = None
        ts_f = None  # WSC-reduced uses car-dominant network + teleported LA bus speed
        tv_f = None
        use_pt = False
        pt_asc, car_asc = -3.0, 0.5   # Car-dependent US Westside Corridor (very low transit elasticity!)
        crs = "EPSG:3310"

    t0 = time.monotonic()
    # Step 1: Neutral equilibrium warm-up
    warm_dir = out_root / "baseline_warmup"
    print(f"[{args.city}] Running neutral equilibrium warmup ({args.warmup_iters} iters)...", flush=True)
    wres = run_generic_matsim(
        warm_dir, java_bin, classes_dir, matsim_jar, net_f, plans_init, veh_f, ts_f, tv_f,
        None, "R1D1M1", args.warmup_iters, args.seed, args.threads, args.xmx_gb,
        use_pt=use_pt, save_plans=True, pt_asc=pt_asc, car_asc=car_asc, crs=crs,
    )
    if wres["status"] not in ("ok", "cached"):
        raise RuntimeError(f"{args.city} warmup failed: {wres.get('log_tail', '')[-700:]}")
    eq_plans = Path(wres["sim_dir"]) / "output_plans.xml.gz"
    if not eq_plans.exists():
        # fallback to ITERS/it.N/N.plans.xml.gz
        cand = Path(wres["sim_dir"]) / "ITERS" / f"it.{args.warmup_iters}" / f"{args.warmup_iters}.plans.xml.gz"
        eq_plans = cand if cand.exists() else plans_init
    target_links = select_top_congested_arterial_links(Path(wres["sim_dir"]) / "final_link_hourly_car.csv.gz", n_links=35)
    print(f"[{args.city}] Selected {len(target_links)} congested peak arterial links; baseline modes={wres['metrics']['mode_legs']}", flush=True)

    accountant = s21.HBEFA42StateAccountant(hbefa4_map, "berlin_2022_official", s12.FLEET_PROFILES)
    accountants = {"berlin_2022_official": accountant}
    corr_map = {"target_arterials": set(target_links)}

    # Step 2: Run F (R0D0M0), R (R1D0M0), A (R1D1M1) across ell in {0.0, 0.25, 0.45}
    scenarios = [("ell_00_protected", 1.00), ("ell_25_eco_ead", 0.75), ("ell_45_collapse", 0.55)]
    results = {}
    for beh, combo in [("F", "R0D0M0"), ("R", "R1D0M0"), ("A", "R1D1M1")]:
        iters = 0 if combo == "R0D0M0" else args.eval_iters
        results[beh] = {}
        for sname, cap_f in scenarios:
            rdir = out_root / beh / sname
            ce = None
            if cap_f < 0.999:
                ce = rdir / "networkChangeEvents.xml"
                rdir.mkdir(parents=True, exist_ok=True)
                s21.write_network_change_events(ce, [(target_links, cap_f, 1.0)])
            print(f"[{args.city}] {beh} ({combo}, it={iters}) {sname} cap={cap_f}...", flush=True)
            mr = run_generic_matsim(
                rdir, java_bin, classes_dir, matsim_jar, net_f, eq_plans, veh_f, ts_f, tv_f,
                ce, combo, iters, args.seed, args.threads, args.xmx_gb,
                use_pt=use_pt, save_plans=False, pt_asc=pt_asc, car_asc=car_asc, crs=crs,
            )
            if mr["status"] not in ("ok", "cached"):
                raise RuntimeError(f"{args.city} {beh} {sname} failed: {mr.get('log_tail', '')[-700:]}")
            # Evaluate FULL city (do not exclude corridor links since no SUMO cutout here -> measure pure macro response!)
            ev = s21.evaluate_matsim_emissions_and_corridor_demand(
                Path(mr["sim_dir"]), {"__none__": set()}, set(target_links), accountants, "berlin_2022_official", 100.0
            )
            # Also track target-link peak traversals
            ev_tgt = s21.evaluate_matsim_emissions_and_corridor_demand(
                Path(mr["sim_dir"]), corr_map, set(), accountants, "berlin_2022_official", 100.0
            )
            ev["target_arterials_peak_traversals"] = ev_tgt["corridor_peak_car_traversals"]
            ev["target_arterials_peak_speed_kmh"] = ev_tgt["corridor_peak_mean_speed_kmh"]
            results[beh][sname] = ev

    # Compute Dual-Channel contrasts across F, R, A
    contrasts = {}
    for beh in ("F", "R", "A"):
        b0 = results[beh]["ell_00_protected"]
        contrasts[beh] = {}
        for sname in ("ell_25_eco_ead", "ell_45_collapse"):
            bs = results[beh][sname]
            m0 = b0["mode_legs"]
            ms = bs["mode_legs"]
            tot0 = max(sum(m0.values()), 1)
            contrasts[beh][sname] = {
                "d_target_traversals_pct": round(100.0 * (bs["target_arterials_peak_traversals"] - b0["target_arterials_peak_traversals"]) / max(b0["target_arterials_peak_traversals"], 1.0), 3),
                "d_peak_co2_kg": round(bs["outside_peak_co2_state_kg"] - b0["outside_peak_co2_state_kg"], 2),
                "d_day_co2_kg": round(bs["outside_day_co2_state_kg"] - b0["outside_day_co2_state_kg"], 2),
                "d_day_co2_with_uba_pt_kg": round((bs["outside_day_co2_state_kg"] + bs["pt_day_co2_uba_longrun_kg"]) - (b0["outside_day_co2_state_kg"] + b0["pt_day_co2_uba_longrun_kg"]), 2),
                "d_car_legs": int(ms.get("car", 0) - m0.get("car", 0)),
                "d_pt_legs": int(ms.get("pt", 0) - m0.get("pt", 0)),
                "baseline_pt_share_pct": round(100.0 * m0.get("pt", 0) / tot0, 2),
                "baseline_car_share_pct": round(100.0 * m0.get("car", 0) / tot0, 2),
                "d_city_vkt_km": round(bs["city_day_total_vkt_km"] - b0["city_day_total_vkt_km"], 2),
                "d_pt_pkm": round(bs["pt_day_pkm"] - b0["pt_day_pkm"], 2),
            }

    out_json = out_root / f"cross_city_{args.city}_summary.json"
    out_json.write_text(json.dumps({
        "stage": "stage4_4_cross_city_dual_channel",
        "city": args.city,
        "elapsed_s": round(time.monotonic() - t0, 2),
        "n_target_arterial_links": len(target_links),
        "contrasts": contrasts,
        "results": results,
    }, indent=2), encoding="utf-8")
    print(f"WROTE {out_json}", flush=True)
    print(json.dumps(contrasts, indent=2), flush=True)


if __name__ == "__main__":
    main()
