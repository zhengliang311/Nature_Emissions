#!/usr/bin/env python3
"""Stage 7 (Wave 4.1B) — Multi-Seed (n=5) Zero-Leakage Single-Plan Cross-City Dual-Channel
MATSim Experiment (Leipzig v1.3 vs Los Angeles WSC v1.1) + ASC Sensitivity + Empirical Eq. (2)
Elasticity Estimation (eta_R, eta_M, gamma_ext).

Closes V2 audit defects D4 (n=1 seed, no Eq. 2 elasticity fit) and newly logged ASC transparency:
- Runs isolated seeds under `stage7_ns_hardcore_20261208/w4_1b_crosscity_5seed/{city}/{asc_tag}/seed_{s}/`
  WITHOUT ever touching archived V2 `stage4_breakthrough_20261204/cross_city_dual_channel/`.
- Reuses exact patched zero-leakage single-plan `GenericCrossCityMATSimRunner.class` (prunes all
  non-selected warmup plans whenever D == 0 || M == 0).
- Evaluates ell in {0.15, 0.25, 0.45} across F, R (single-plan), A to fit empirical route-detour
  elasticity eta_R = d ln(VKT_city) / d ln(T_corridor) and mode elasticity eta_M = d ln(D_car) / d ln(T_corridor).
- Supports explicit `pt_asc` sensitivity on Los Angeles (`-3.0` car-dep baseline vs `-1.5` vs `-0.5` EU-like!).
- Reports BOTH legacy w_sg and empirically calibrated InTAS w_sg(c) outside emissions!
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

# Prevent MATSim XML parser from fetching remote http://www.matsim.org DTDs through
# offline HPC campus captive portals (which return GBK HTML and trigger UTF-8 0xcf errors);
# instant loopback ConnectionRefused makes MatsimXmlParser fall back to JAR-bundled DTDs.
os.environ.setdefault(
    "JAVA_TOOL_OPTIONS",
    "-Dhttp.proxyHost=127.0.0.1 -Dhttp.proxyPort=9 -Dhttps.proxyHost=127.0.0.1 -Dhttps.proxyPort=9",
)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--java-bin", required=True)
    ap.add_argument("--matsim-jar", required=True)
    ap.add_argument("--city", required=True, choices=["leipzig", "los_angeles"])
    ap.add_argument("--seed", type=int, default=1001)
    ap.add_argument("--ells", default="0.15,0.25,0.45")
    ap.add_argument("--pt-asc", type=float, default=None, help="Override PT alternative-specific constant")
    ap.add_argument("--car-asc", type=float, default=None, help="Override Car ASC")
    ap.add_argument("--asc-tag", default="default_asc")
    ap.add_argument("--warmup-iters", type=int, default=15)
    ap.add_argument("--eval-iters", type=int, default=15)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--xmx-gb", type=int, default=8)
    ap.add_argument("--output-dir", default="05_experiment_runs/stage7_ns_hardcore_20261208/w4_1b_crosscity_5seed")
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    sys.path.insert(0, str(repo / "scripts" / "stage1_breakthrough"))
    sys.path.insert(0, str(repo / "scripts" / "stage2_breakthrough"))
    sys.path.insert(0, str(repo / "scripts" / "stage4_breakthrough"))
    import stage1_2_physics_optimal_controllers as s12
    import stage2_1_berlin_outer_loop_coupler as s21
    import stage4_4_cross_city_dual_channel as s44

    java_bin = Path(args.java_bin)
    matsim_jar = Path(args.matsim_jar)
    classes_dir = repo / "scripts" / "stage2_breakthrough" / "classes"
    hbefa_map = repo / "04_simulation_assets" / "emissions" / "hbefa42_exact_emissions_map.json"
    out_root = (repo / args.output_dir / args.city / args.asc_tag / f"seed_{args.seed}").resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    sp = out_root / "crosscity_seed_summary.json"

    if args.city == "leipzig":
        in_dir = repo / "04_simulation_assets/matsim/leipzig_v1p3/input"
        net_f = in_dir / "leipzig-v1.3-network-with-pt.xml.gz"
        plans_init = in_dir / "leipzig-v1.3-1pct.plans-initial.xml.gz"
        ts_f = in_dir / "leipzig-v1.3-transitSchedule.xml.gz"
        tv_f = in_dir / "leipzig-v1.3-transitVehicles.xml.gz"
        use_pt = True
        pt_asc = -0.3 if args.pt_asc is None else args.pt_asc
        car_asc = -0.5 if args.car_asc is None else args.car_asc
        crs = "EPSG:25832"
    else:
        in_dir = repo / "04_simulation_assets/matsim/los_angeles_v1/input"
        net_f = in_dir / "WSC-reduced-v1.1-network_2020-05-07.xml.gz"
        plans_init = in_dir / "WSC-reduced-v1.1-population-1pct_2020-05-07.xml.gz"
        ts_f = tv_f = None
        use_pt = False
        pt_asc = -3.0 if args.pt_asc is None else args.pt_asc
        car_asc = 0.5 if args.car_asc is None else args.car_asc
        crs = "EPSG:3310"

    t0 = time.monotonic()
    warm_dir = out_root / "baseline_warmup"
    print(f"[{args.city} {args.asc_tag} s={args.seed}] warmup ({args.warmup_iters}it, pt_asc={pt_asc}, car_asc={car_asc})...", flush=True)
    w_res = s44.run_generic_matsim(
        run_dir=warm_dir, java_bin=java_bin, classes_dir=classes_dir, matsim_jar=matsim_jar,
        net_file=net_f, plans_file=plans_init, veh_file=None, ts_file=ts_f, tv_file=tv_f,
        change_events=None, combo="R1D1M1", iterations=args.warmup_iters, seed=args.seed,
        threads=args.threads, xmx_gb=args.xmx_gb, use_pt=use_pt, save_plans=True,
        pt_asc=pt_asc, car_asc=car_asc, crs=crs,
    )
    if w_res.get("status") not in ("ok", "cached"):
        raise RuntimeError(f"Warmup failed: {w_res}")
    warm_plans = warm_dir / "simulation" / "output_plans.xml.gz"
    if not warm_plans.exists():
        warm_plans = warm_dir / "simulation" / "ITERS" / f"it.{args.warmup_iters}" / f"{args.warmup_iters}.plans.xml.gz"
    if not warm_plans.exists():
        cands = sorted((warm_dir / "simulation").rglob("*plans.xml.gz"))
        warm_plans = cands[-1]

    # Select top 35 peak congested arterial links strictly from baseline warmup (outcome-independent)
    target_links = s44.select_top_congested_arterial_links(
        warm_dir / "simulation" / "final_link_hourly_car.csv.gz", n_links=35, peak_hour=7
    )
    acc = s21.HBEFA42StateAccountant(hbefa_map, "berlin_2022_official", s12.FLEET_PROFILES)
    target_set = set(target_links)

    # Load empirically calibrated InTAS w_sg(c) parameters (fallback to locked W1.5B CV fit)
    wsg_a, wsg_b = -0.02396, 3.94323
    wsg_cal_p = repo / "05_experiment_runs/stage7_ns_hardcore_20261208/w1_5b_wsg_calibration/wsg_empirical_calibration_summary.json"
    if wsg_cal_p.exists():
        try:
            wc = json.loads(wsg_cal_p.read_text(encoding="utf-8"))
            gp = wc.get("global_linear", wc.get("cv_global_linear", {}))
            if "a" in gp and "b" in gp:
                wsg_a, wsg_b = float(gp["a"]), float(gp["b"])
        except Exception:
            pass

    def link_co2_cal_kg(cnt: float, ln: float, stt: float, vf: float, scale: float) -> float:
        if cnt <= 0.0 or stt <= 0.0 or ln <= 0.0:
            return 0.0
        vm = max(0.5, min(36.0, (cnt * ln) / stt))
        vfr = max(vm, min(36.0, vf))
        cong = max(0.0, min(1.0, 1.0 - vm / max(vfr, 1.0)))
        w_sg = max(0.0, min(1.0, wsg_a + wsg_b * cong))
        denom = max(0.35, 1.0 - 0.45 * cong)
        v_move = min(vfr, vm / denom)
        rate_cr = acc._lin(acc.c_cr_co2, vm)
        rate_sg = 0.40 * acc.c_idle_co2 + acc._lin(acc.c_sg_dyn_co2, v_move)
        return (stt * scale * ((1.0 - w_sg) * rate_cr + w_sg * rate_sg)) / 1e6

    def eval_run(sim_dir: Path) -> dict:
        m = json.loads((sim_dir / "final_system_metrics.json").read_text(encoding="utf-8"))
        pk_co2 = day_co2 = pk_cal = day_cal = pk_const = day_const = vkt_day = vkt_pk = 0.0
        tgt_trav = tgt_tt = tgt_len = 0.0
        with gzip.open(sim_dir / "final_link_hourly_car.csv.gz", "rt", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                lid = row.get("link_id") or row.get("linkId")
                hr = int(float(row.get("hour", -1)))
                cnt = float(row.get("count", row.get("traversals", 0)))
                ln = float(row.get("length_m", row.get("length", 0)))
                stt = float(row.get("sum_tt_s", row.get("sum_travel_time_s", 0)))
                vf = float(row.get("freespeed_mps", row.get("freespeed", 13.89)))
                if cnt <= 0 or stt <= 0:
                    continue
                c_sd, c_const, _ = acc.link_emissions(cnt, ln, stt, vf, 100.0)
                c_cal = link_co2_cal_kg(cnt, ln, stt, vf, 100.0)
                day_co2 += c_sd
                day_cal += c_cal
                day_const += c_const
                vkt_day += cnt * ln * 100.0 / 1000.0
                if hr == 7:
                    pk_co2 += c_sd
                    pk_cal += c_cal
                    pk_const += c_const
                    vkt_pk += cnt * ln * 100.0 / 1000.0
                    if lid in target_set:
                        tgt_trav += cnt
                        tgt_tt += stt
                        tgt_len += cnt * ln
        pt_pkm = float(m.get("pt_total_distance_m", m.get("pt_distance_m", 0.0))) * 100.0 / 1000.0
        pt_co2 = pt_pkm * 0.065  # UBA 65 g/pkm
        mode_map = m.get("mode_legs") if isinstance(m.get("mode_legs"), dict) else {}
        return {
            "peak_co2_kg": round(pk_co2, 2),
            "day_co2_kg": round(day_co2, 2),
            "day_co2_plus_pt_kg": round(day_co2 + pt_co2, 2),
            "peak_co2_cal_kg": round(pk_cal, 2),
            "day_co2_cal_kg": round(day_cal, 2),
            "day_co2_cal_plus_pt_kg": round(day_cal + pt_co2, 2),
            "peak_co2_const_kg": round(pk_const, 2),
            "day_co2_const_kg": round(day_const, 2),
            "car_vkt_day_km": round(vkt_day, 2),
            "car_vkt_peak_km": round(vkt_pk, 2),
            "pt_pkm": round(pt_pkm, 2),
            "car_legs": int(m.get("car_legs", mode_map.get("car", 0))),
            "pt_legs": int(m.get("pt_legs", mode_map.get("pt", 0))),
            "target_peak_traversals": round(tgt_trav, 2),
            "target_mean_tt_s": round(tgt_tt / max(tgt_trav, 1.0), 4),
            "raw_metrics": m,
        }

    ells = [float(x.strip()) for x in args.ells.split(",") if x.strip()]
    rows = []
    for beh, combo in (("F", "R0D0M0"), ("R", "R1D0M0"), ("A", "R1D1M1")):
        iters = 0 if beh == "F" else args.eval_iters
        bdir = out_root / beh / "ell_000"
        br = s44.run_generic_matsim(
            run_dir=bdir, java_bin=java_bin, classes_dir=classes_dir, matsim_jar=matsim_jar,
            net_file=net_f, plans_file=warm_plans, veh_file=None, ts_file=ts_f, tv_file=tv_f,
            change_events=None, combo=combo, iterations=iters, seed=args.seed,
            threads=args.threads, xmx_gb=args.xmx_gb, use_pt=use_pt, save_plans=False,
            pt_asc=pt_asc, car_asc=car_asc, crs=crs,
        )
        if br.get("status") not in ("ok", "cached"):
            raise RuntimeError(f"Base {beh} failed: {br}")
        bv = eval_run(bdir / "simulation")
        for ell in ells:
            tdir = out_root / beh / f"ell_{int(round(ell*100)):03d}"
            tdir.mkdir(parents=True, exist_ok=True)
            ce = tdir / "networkChangeEvents.xml"
            s21.write_network_change_events(ce, [(sorted(target_links), 1.0 - ell, 1.0)])
            tr = s44.run_generic_matsim(
                run_dir=tdir, java_bin=java_bin, classes_dir=classes_dir, matsim_jar=matsim_jar,
                net_file=net_f, plans_file=warm_plans, veh_file=None, ts_file=ts_f, tv_file=tv_f,
                change_events=ce, combo=combo, iterations=iters, seed=args.seed,
                threads=args.threads, xmx_gb=args.xmx_gb, use_pt=use_pt, save_plans=False,
                pt_asc=pt_asc, car_asc=car_asc, crs=crs,
            )
            if tr.get("status") not in ("ok", "cached"):
                raise RuntimeError(f"Treat {beh} ell={ell} failed: {tr}")
            tv = eval_run(tdir / "simulation")
            dln_T = math.log(max(tv["target_mean_tt_s"], 1e-6) / max(bv["target_mean_tt_s"], 1e-6))
            dln_X = math.log(max(tv["car_vkt_peak_km"], 1e-6) / max(bv["car_vkt_peak_km"], 1e-6))
            dln_X_day = math.log(max(tv["car_vkt_day_km"], 1e-6) / max(bv["car_vkt_day_km"], 1e-6))
            dln_D = math.log(max(tv["car_legs"], 1) / max(bv["car_legs"], 1))
            rec = {
                "city": args.city, "asc_tag": args.asc_tag, "pt_asc": pt_asc, "car_asc": car_asc,
                "seed": args.seed, "behavior": beh, "ell": ell,
                "d_peak_co2_kg": round(tv["peak_co2_kg"] - bv["peak_co2_kg"], 2),
                "d_day_co2_kg": round(tv["day_co2_kg"] - bv["day_co2_kg"], 2),
                "d_day_co2_pt_kg": round(tv["day_co2_plus_pt_kg"] - bv["day_co2_plus_pt_kg"], 2),
                "d_peak_co2_cal_kg": round(tv["peak_co2_cal_kg"] - bv["peak_co2_cal_kg"], 2),
                "d_day_co2_cal_kg": round(tv["day_co2_cal_kg"] - bv["day_co2_cal_kg"], 2),
                "d_day_co2_cal_pt_kg": round(tv["day_co2_cal_plus_pt_kg"] - bv["day_co2_cal_plus_pt_kg"], 2),
                "d_peak_co2_const_kg": round(tv["peak_co2_const_kg"] - bv["peak_co2_const_kg"], 2),
                "d_day_co2_const_kg": round(tv["day_co2_const_kg"] - bv["day_co2_const_kg"], 2),
                "d_vkt_day_km": round(tv["car_vkt_day_km"] - bv["car_vkt_day_km"], 2),
                "d_vkt_peak_km": round(tv["car_vkt_peak_km"] - bv["car_vkt_peak_km"], 2),
                "d_car_legs": tv["car_legs"] - bv["car_legs"],
                "d_pt_legs": tv["pt_legs"] - bv["pt_legs"],
                "base_car_legs": bv["car_legs"], "base_pt_legs": bv["pt_legs"],
                "d_target_trav_pct": round(100.0 * (tv["target_peak_traversals"] - bv["target_peak_traversals"]) / max(bv["target_peak_traversals"], 1.0), 2),
                "dln_T_corridor": round(dln_T, 5),
                "dln_X_peak_vkt": round(dln_X, 5),
                "dln_X_day_vkt": round(dln_X_day, 5),
                "dln_D_car_legs": round(dln_D, 5),
                "eta_implied_vkt": round(dln_X / dln_T, 4) if abs(dln_T) > 0.005 else None,
                "eta_implied_mode": round(dln_D / dln_T, 4) if abs(dln_T) > 0.005 else None,
            }
            rows.append(rec)
            print(f"  [{args.city} {args.asc_tag} {beh} ell={ell:.2f} s={args.seed}] dPk={rec['d_peak_co2_kg']:+9.1f} (cal={rec['d_peak_co2_cal_kg']:+9.1f}) dDay={rec['d_day_co2_kg']:+10.1f} dCar/PT={rec['d_car_legs']:+d}/{rec['d_pt_legs']:+d} dlnT={dln_T:+.3f}", flush=True)

    out = {
        "stage": "stage7_w4_1b_crosscity_multiseed",
        "city": args.city, "asc_tag": args.asc_tag, "pt_asc": pt_asc, "car_asc": car_asc,
        "seed": args.seed, "n_target_links": len(target_links),
        "wsg_cal_params": {"a": wsg_a, "b": wsg_b},
        "elapsed_s": round(time.monotonic() - t0, 2), "rows": rows,
    }
    sp.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"DONE wrote {sp}", flush=True)


if __name__ == "__main__":
    main()
