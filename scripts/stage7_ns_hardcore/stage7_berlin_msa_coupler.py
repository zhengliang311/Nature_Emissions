#!/usr/bin/env python3
"""Stage 7 (Wave 3) — Hardcore Converged Multi-Seed MSA Outer-Loop Coupler
(100%-scale SUMO <-> Calibrated Open Berlin MATSim, Zero-Leakage Single-Plan).

Directly resolves V2 audit defects C3 (10% outer convergence), D2 (n=1 MATSim seed),
D5 (uncalibrated heuristic w_sg), and enables coupling for ALL Stage 7 strategies
(incl. eco_2ch_pure_red, eco_glosa_opt, Kamal 2013 eco_mpc_kamal) and new full-Berlin
high-saturation blind held-out corridors (`berlin_sat_c*`).

Anti-cheat convergence reporting:
  At every outer iteration k = 0..max_outer_iters-1, logs BOTH:
    - raw_fp_residual  = max_c |alpha_raw^(k)[c] - alpha^(k)[c]|   (TRUE fixed-point gap!)
    - damped_step      = max_c |alpha^(k+1)[c]   - alpha^(k)[c]|   (MSA step size)
  Declares `strict_fp_converged = (raw_fp_residual < tol_raw)` separately from
  `msa_step_converged = (damped_step < tol_step)` so shrinking lambda_k can NEVER
  masquerade as fixed-point convergence!
"""
from __future__ import annotations

import argparse
import gzip
import csv
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np


class CalibratedHBEFA42Accountant:
    """Wraps exact stage2_1 HBEFA42StateAccountant with pluggable calibrated w_sg(c) parameters."""

    def __init__(self, base_acc, a_glob: float, b_glob: float, w_max: float = 1.0, rc_params: dict | None = None):
        self.base = base_acc
        self.a_glob = float(a_glob)
        self.b_glob = float(b_glob)
        self.w_max = float(w_max)
        self.rc_params = rc_params or {}

    def link_co2_kg(self, count: float, length_m: float, sum_tt_s: float, freespeed_mps: float, scale_factor: float) -> float:
        if count <= 0.0 or sum_tt_s <= 0.0 or length_m <= 0.0:
            return 0.0
        v_mean = max(0.5, min(36.0, (count * length_m) / sum_tt_s))
        v_free = max(v_mean, min(36.0, freespeed_mps))
        cong = max(0.0, min(1.0, 1.0 - v_mean / max(v_free, 1.0)))
        if self.rc_params:
            bk = "local_le_36kmh" if v_free <= 10.0 else ("arterial_36_58kmh" if v_free <= 16.0 else "highway_gt_58kmh")
            p = self.rc_params.get(bk)
            a, b = (float(p["a"]), float(p["b"])) if p else (self.a_glob, self.b_glob)
        else:
            a, b = self.a_glob, self.b_glob
        w_sg = max(0.0, min(self.w_max, a + b * cong))
        w_cr = 1.0 - w_sg
        denom = max(0.35, 1.0 - 0.45 * cong)
        v_move = min(v_free, v_mean / denom)
        v_dyn = max(2.0, 0.55 * v_move)
        rate_mg_s = w_cr * self.base._lin(self.base.c_cr_co2, v_move) + w_sg * (
            0.40 * self.base.c_idle_co2 + self.base._lin(self.base.c_sg_dyn_co2, v_dyn)
        )
        return (sum_tt_s * scale_factor * rate_mg_s) / 1e6


def rescore_outside_calibrated(
    sim_dir: Path,
    excised_links: set[str],
    catchment_links: set[str],
    cal_glob: CalibratedHBEFA42Accountant | None,
    cal_rc: CalibratedHBEFA42Accountant | None,
    scale_factor: float,
) -> dict[str, float]:
    """Read final_link_hourly_car.csv.gz once and compute empirically calibrated outside CO2."""
    out: dict[str, float] = {}
    if cal_glob is None and cal_rc is None:
        return out
    csv_gz = sim_dir / "final_link_hourly_car.csv.gz"
    if not csv_gz.exists():
        return out
    g_pk = g_day = g_c3 = 0.0
    r_pk = r_day = r_c3 = 0.0
    with gzip.open(csv_gz, "rt", encoding="utf-8") as fh:
        rdr = csv.DictReader(fh)
        for row in rdr:
            lid = row.get("link_id") or row.get("linkId")
            hr = int(float(row.get("hour", -1)))
            if hr == 7 and lid in excised_links:
                continue
            cnt = float(row.get("count", row.get("traversals", 0.0)))
            ln = float(row.get("length_m", row.get("length", 0.0)))
            stt = float(row.get("sum_tt_s", row.get("sum_travel_time_s", 0.0)))
            vf = float(row.get("freespeed_mps", row.get("freespeed", 13.89)))
            if cnt <= 0 or stt <= 0:
                continue
            if cal_glob is not None:
                c = cal_glob.link_co2_kg(cnt, ln, stt, vf, scale_factor)
                g_day += c
                if hr == 7:
                    g_pk += c
                    if lid in catchment_links:
                        g_c3 += c
            if cal_rc is not None:
                c = cal_rc.link_co2_kg(cnt, ln, stt, vf, scale_factor)
                r_day += c
                if hr == 7:
                    r_pk += c
                    if lid in catchment_links:
                        r_c3 += c
    if cal_glob is not None:
        out["outside_peak_co2_cal_glob_kg"] = round(g_pk, 4)
        out["outside_day_co2_cal_glob_kg"] = round(g_day, 4)
        out["catchment_3km_peak_co2_cal_glob_kg"] = round(g_c3, 4)
    if cal_rc is not None:
        out["outside_peak_co2_cal_rc_kg"] = round(r_pk, 4)
        out["outside_day_co2_cal_rc_kg"] = round(r_day, 4)
        out["catchment_3km_peak_co2_cal_rc_kg"] = round(r_c3, 4)
    return out


def extract_multiseed_transfer(base_runs: list[dict], trt_runs: list[dict]) -> dict[str, Any]:
    """Robust multi-seed dimensionless service transfer (eliminates single-seed deadlock toggling)."""
    b_qx = [r["three_channel"]["Qx"] for r in base_runs if r["three_channel"].get("Qx") and r["three_channel"].get("n_queued_open", 0) >= 3]
    t_qx = [r["three_channel"]["Qx"] for r in trt_runs if r["three_channel"].get("Qx") and r["three_channel"].get("n_queued_open", 0) >= 3]
    b_left = float(np.median([r["partition"]["micro_left_veh"] for r in base_runs]))
    t_left = float(np.median([r["partition"]["micro_left_veh"] for r in trt_runs]))
    b_spd = float(np.median([
        r["partition"]["vkt_micro_km"] * 1000.0 / max(r["partition"]["vkt_micro_km"] * 1000.0 / 10.0 + r["partition"]["timeloss_micro_veh_s"], 1.0)
        for r in base_runs
    ]))
    # Compute direct corridor speed ratio via exact micro sampled speed proxy (vkt / (wait + tl + free))
    b_vkt = float(np.median([r["partition"]["vkt_micro_km"] for r in base_runs]))
    t_vkt = float(np.median([r["partition"]["vkt_micro_km"] for r in trt_runs]))
    b_tl = float(np.median([r["partition"]["timeloss_micro_veh_s"] for r in base_runs]))
    t_tl = float(np.median([r["partition"]["timeloss_micro_veh_s"] for r in trt_runs]))
    left_ratio = t_left / max(b_left, 1.0)
    n_col_base = sum(int(r.get("waiting_end", 0)) >= 25 for r in base_runs)
    n_col_trt = sum(int(r.get("waiting_end", 0)) >= 25 for r in trt_runs)

    if len(b_qx) >= max(1, len(base_runs) // 2) and np.median(b_qx) > 0.5:
        b_q_med = float(np.median(b_qx))
        if t_qx:
            t_q_med = float(np.median(t_qx))
            raw_fc = t_q_med / b_q_med
            # Smoothly blend with left_ratio if treatment experienced majority collapse
            if n_col_trt > len(trt_runs) / 2 and left_ratio < raw_fc:
                raw_fc = 0.5 * (raw_fc + left_ratio)
            fc = float(np.clip(raw_fc, 0.35, 1.10))
            mode = "multiseed_median_Qx_ratio"
        else:
            t_q_med = None
            fc = float(np.clip(left_ratio, 0.35, 1.00))
            mode = "multiseed_collapse_left_ratio"
        fv = 1.0
    else:
        b_q_med = float(np.median(b_qx)) if b_qx else None
        t_q_med = float(np.median(t_qx)) if t_qx else None
        # Uncongested free-speed transfer via delay difference
        fc = 1.0
        b_tt_est = max(b_vkt * 1000.0 / 12.0 + b_tl, 1.0)
        t_tt_est = max(t_vkt * 1000.0 / 12.0 + t_tl, 1.0)
        fv = float(np.clip((t_vkt / max(b_vkt, 1e-3)) * (b_tt_est / t_tt_est), 0.70, 1.10))
        mode = "multiseed_uncongested_speed"

    return {
        "transfer_mode": mode,
        "flow_cap_factor_raw": round(fc, 5),
        "freespeed_factor_raw": round(fv, 5),
        "base_Qx_median": round(b_q_med, 4) if b_q_med is not None else None,
        "trt_Qx_median": round(t_q_med, 4) if t_q_med is not None else None,
        "left_ratio_median": round(left_ratio, 4),
        "n_seeds": len(trt_runs),
        "n_collapsed_base": n_col_base,
        "n_collapsed_trt": n_col_trt,
        "co2_micro_mean_kg": round(float(np.mean([r["partition"]["co2_micro_kg"] for r in trt_runs])), 4),
        "co2_whole_mean_kg": round(float(np.mean([r["partition"]["co2_whole_kg"] for r in trt_runs])), 4),
        "co2_whole_sd_kg": round(float(np.std([r["partition"]["co2_whole_kg"] for r in trt_runs], ddof=1)), 4) if len(trt_runs) > 1 else 0.0,
        "bus_co2_mean_kg": round(float(np.mean([(r.get("by_vclass") or {}).get("bus", {}).get("co2_kg", 0.0) for r in trt_runs])), 4),
    }


def run_sumo_batch(
    s7, repo: Path, sumo_bin: str, cid: str, cman: dict, strategy: str,
    alpha: float, sumo_seeds: list[int], fleet_profile: str, penetration: float,
    out_base: Path, workers: int,
) -> list[dict]:
    jobs = []
    for sd in sumo_seeds:
        jobs.append({
            "repo_root": str(repo),
            "sumo_bin": sumo_bin,
            "corridor_id": cid,
            "demand_scale": round(float(alpha), 4),
            "fleet_profile": fleet_profile,
            "strategy": strategy,
            "seed": sd,
            "penetration": 1.0 if strategy == "no_eco" else penetration,
            "compliance": 1.0,
            "sumocfg": cman["sumocfg"],
            "controlled_edges": cman["controlled_edges"],
            "output_dir": str(out_base / cid / strategy / f"a{int(round(alpha*1000)):04d}" / f"seed_{sd}"),
            "track_vclass_live": True,
            "track_grid_kw": False,
            "score_movestar": False,
            "cleanup_xml": True,
        })
    if workers > 1 and len(jobs) > 1:
        with ProcessPoolExecutor(max_workers=min(workers, len(jobs))) as ex:
            res = [x["result"] for x in ex.map(s7.run_single_stage7, jobs)]
    else:
        res = [s7.run_single_stage7(j)["result"] for j in jobs]
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--java-bin", required=True)
    ap.add_argument("--sumo-bin", required=True)
    ap.add_argument("--matsim-jar", default=None)
    ap.add_argument("--corridor-root", default="04_simulation_assets/sumo/berlin_mitte_corridors_100pct")
    ap.add_argument("--corridor-map", default="05_experiment_runs/stage2_breakthrough_20261204/berlin_sumo_to_matsim_corridor_map.json")
    ap.add_argument("--corridor-ids", required=True)
    ap.add_argument("--strategies", default="no_eco,eco_ead,eco_3ch_protected")
    ap.add_argument("--behaviors", default="F,R,A")
    ap.add_argument("--matsim-sample", choices=["1pct", "10pct"], default="1pct")
    ap.add_argument("--matsim-iterations", type=int, default=40)
    ap.add_argument("--max-outer-iters", type=int, default=8)
    ap.add_argument("--msa-gamma", type=float, default=0.75, help="Robbins-Monro step lambda_k = (k+1)^(-gamma)")
    ap.add_argument("--tol-raw", type=float, default=0.03, help="Strict raw fixed-point residual tolerance")
    ap.add_argument("--tol-step", type=float, default=0.015, help="MSA damped step tolerance")
    ap.add_argument("--matsim-seed", type=int, default=1001)
    ap.add_argument("--sumo-seeds", default="1001,1002,1003")
    ap.add_argument("--sumo-workers", type=int, default=3)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--xmx-gb", type=int, default=10)
    ap.add_argument("--fleet-profile", default="berlin_2022_official")
    ap.add_argument("--penetration", type=float, default=1.0)
    ap.add_argument("--wsg-calib-json", default=None, help="Path to W1.5B wsg_empirical_calibration_summary.json")
    ap.add_argument("--output-dir", default="05_experiment_runs/stage7_ns_hardcore_20261208/w3_msa_coupled")
    ap.add_argument("--unit-name", default=None)
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    os.environ["NATURE_EMISSIONS_REPO"] = str(repo)
    os.environ["SUMO_BIN"] = str(args.sumo_bin)

    sys.path.insert(0, str(repo / "scripts" / "stage7_ns_hardcore"))
    sys.path.insert(0, str(repo / "scripts" / "stage2_breakthrough"))
    sys.path.insert(0, str(repo / "scripts" / "stage1_breakthrough"))
    sys.path.insert(0, str(repo / "scripts" / "real_road_mapping"))

    import stage7_controllers as s7
    if args.matsim_sample == "10pct" and (repo / "scripts" / "stage5_breakthrough" / "stage2_1_berlin_outer_loop_coupler_10pct.py").exists():
        sys.path.insert(0, str(repo / "scripts" / "stage5_breakthrough"))
        import stage2_1_berlin_outer_loop_coupler_10pct as s21
    else:
        import stage2_1_berlin_outer_loop_coupler as s21
    import run_open_berlin_b123_primary_correction as berlin_helper

    s12 = s7.load_frozen_stage1_2(repo)
    cids = [x.strip() for x in args.corridor_ids.split(",") if x.strip()]
    strats = [x.strip() for x in args.strategies.split(",") if x.strip()]
    behs = [x.strip() for x in args.behaviors.split(",") if x.strip()]
    sumo_seeds = [int(x.strip()) for x in args.sumo_seeds.split(",") if x.strip()]
    unit_name = args.unit_name or (cids[0] if len(cids) == 1 else "joint_" + "_".join(c.replace("berlin_mitte_", "").replace("berlin_sat_", "s") for c in cids))

    out_root = Path(args.output_dir)
    if not out_root.is_absolute():
        out_root = (repo / out_root).resolve()
    run_root = out_root / f"{args.matsim_sample}_it{args.matsim_iterations}_k{args.max_outer_iters}" / unit_name / f"mseed_{args.matsim_seed}"
    run_root.mkdir(parents=True, exist_ok=True)

    cmap_p = Path(args.corridor_map)
    if not cmap_p.is_absolute():
        cmap_p = (repo / cmap_p).resolve()
    cmap = json.loads(cmap_p.read_text(encoding="utf-8"))

    croot = Path(args.corridor_root)
    if not croot.is_absolute():
        croot = (repo / croot).resolve()
    c_manifests, corr_links = {}, {}
    for cid in cids:
        mdata = json.loads((croot / cid / "corridor_manifest.json").read_text(encoding="utf-8"))
        c_manifests[cid] = mdata.get("extraction", mdata)
        lids = cmap["corridors"][cid]["matsim_link_ids"]
        if not lids:
            raise RuntimeError(f"No mapped MATSim links for {cid}")
        corr_links[cid] = set(lids)

    java_bin = Path(args.java_bin)
    matsim_jar = Path(args.matsim_jar) if args.matsim_jar else (
        repo / "04_simulation_assets/matsim/open_berlin/repo/matsim-berlin-6.4-v6.0-350-g04d23cd.jar"
    )
    classes_dir = repo / "scripts/stage2_breakthrough/classes"
    hbefa_map = repo / "04_simulation_assets/emissions/hbefa42_exact_emissions_map.json"
    cache_dir = out_root / f"offline_matsim_cache_{args.matsim_sample}"
    src_cfg, offline_inputs, scale_factor, net_file = s21.prepare_shared_offline_matsim_inputs(
        repo, args.matsim_sample, cache_dir, berlin_helper
    )
    # Guard offline HPC nodes against campus firewall GBK redirects when reading DTDs!
    os.environ.setdefault(
        "JAVA_TOOL_OPTIONS",
        "-Dhttp.proxyHost=127.0.0.1 -Dhttp.proxyPort=9 -Dhttps.proxyHost=127.0.0.1 -Dhttps.proxyPort=9",
    )
    dtd_dir = cache_dir / "local_xml_overrides" / "dtd"
    dtd_dir.mkdir(parents=True, exist_ok=True)
    cfg_dtd = dtd_dir / "config_v2.dtd"
    if not cfg_dtd.exists():
        import zipfile as _zf
        with _zf.ZipFile(matsim_jar, "r") as _z:
            for _nm in _z.namelist():
                if _nm.endswith("/config_v2.dtd") or _nm == "dtd/config_v2.dtd" or _nm == "config_v2.dtd":
                    cfg_dtd.write_bytes(_z.read(_nm))
                    break
    if cfg_dtd.exists():
        cfg_txt = Path(src_cfg).read_text(encoding="utf-8")
        new_txt = cfg_txt.replace(
            "http://www.matsim.org/files/dtd/config_v2.dtd", cfg_dtd.resolve().as_uri()
        ).replace(
            "https://www.matsim.org/files/dtd/config_v2.dtd", cfg_dtd.resolve().as_uri()
        )
        src_cfg_off = cache_dir / f"{Path(src_cfg).stem}.offline.xml"
        src_cfg_off.write_text(new_txt, encoding="utf-8")
        src_cfg = src_cfg_off
    all_links = set().union(*corr_links.values())
    catch_links = s21.build_catchment_links(net_file, all_links, radius_m=3000.0)
    accountants = {fp: s21.HBEFA42StateAccountant(hbefa_map, fp, s12.FLEET_PROFILES) for fp in s21.MULTI_FLEET_PROFILES}

    cal_glob = cal_rc = None
    if args.wsg_calib_json and Path(args.wsg_calib_json).exists():
        wcd = json.loads(Path(args.wsg_calib_json).read_text(encoding="utf-8"))
        fg = wcd["fitted_global_linear"]
        cal_glob = CalibratedHBEFA42Accountant(accountants[args.fleet_profile], fg["a"], fg["b"], w_max=1.0)
        if wcd.get("fitted_roadclass_linear"):
            cal_rc = CalibratedHBEFA42Accountant(
                accountants[args.fleet_profile], fg["a"], fg["b"], w_max=1.0, rc_params=wcd["fitted_roadclass_linear"]
            )
        print(f"Loaded empirical w_sg calibration: global a={fg['a']}, b={fg['b']}", flush=True)

    # Shared SUMO cache per (corridor, strategy, alpha) across MATSim seeds!
    sumo_cache_root = out_root / "_shared_sumo_multiseed_cache"
    t0 = time.monotonic()

    print(f"=== Stage 7 MSA Coupler: unit={unit_name} sample={args.matsim_sample} mseed={args.matsim_seed} sumo_seeds={sumo_seeds} iters={args.matsim_iterations} max_k={args.max_outer_iters} gamma={args.msa_gamma} ===", flush=True)
    sumo_init: dict[str, dict[str, list[dict]]] = {st: {} for st in strats}
    for st in strats:
        for cid in cids:
            sumo_init[st][cid] = run_sumo_batch(
                s7, repo, args.sumo_bin, cid, c_manifests[cid], st, 1.0,
                sumo_seeds, args.fleet_profile, args.penetration, sumo_cache_root, args.sumo_workers,
            )

    shared_base_root = out_root / f"_shared_no_eco_{args.matsim_sample}_it{args.matsim_iterations}_ms{args.matsim_seed}"
    results_by_beh: dict[str, Any] = {}
    for beh in behs:
        combo = s21.BEHAVIOR_ALIASES.get(beh, beh)
        iters = 0 if combo == "R0D0M0" else args.matsim_iterations
        base_dir = shared_base_root / combo
        bm = s21.run_matsim_step(
            base_dir, java_bin, classes_dir, matsim_jar, src_cfg, offline_inputs,
            combo, iters, args.matsim_seed, args.threads, args.xmx_gb, None,
        )
        if bm["status"] not in ("ok", "cached"):
            raise RuntimeError(f"Base MATSim failed for {beh}: {bm.get('log_tail','')[-400:]}")
        beval = s21.evaluate_matsim_emissions_and_corridor_demand(
            Path(bm["sim_dir"]), corr_links, catch_links, accountants, args.fleet_profile, scale_factor
        )
        bcal = rescore_outside_calibrated(Path(bm["sim_dir"]), all_links, catch_links, cal_glob, cal_rc, scale_factor)
        d0 = {cid: max(1.0, float(beval["per_corridor_peak"][cid]["peak_traversals"])) for cid in cids}
        e_mic_0 = float(sum(np.mean([r["partition"]["co2_micro_kg"] for r in sumo_init["no_eco"][cid]]) for cid in cids))
        e_sumo_w_0 = float(sum(np.mean([r["partition"]["co2_whole_kg"] for r in sumo_init["no_eco"][cid]]) for cid in cids))

        beh_res: dict[str, Any] = {
            "no_eco": {
                "d0_per_corridor": d0,
                "E_micro_peak_kg": round(e_mic_0, 4),
                "E_sumo_whole_peak_kg": round(e_sumo_w_0, 4),
                "E_catchment_3km_peak_kg": round(e_mic_0 + beval["catchment_3km_peak_co2_state_kg"], 4),
                "E_whole_peak_kg": round(e_mic_0 + beval["outside_peak_co2_state_kg"], 4),
                "E_whole_day_kg": round(e_mic_0 + beval["outside_day_co2_state_kg"], 4),
                "E_whole_day_with_uba_pt_kg": round(e_mic_0 + beval["outside_day_co2_state_kg"] + beval["pt_day_co2_uba_longrun_kg"], 4),
                "E_whole_day_const_speed_kg": round(e_mic_0 + beval.get("outside_day_co2_const_kg", 0.0), 4),
                "calibrated_outside": bcal,
                "matsim_metrics": bm["metrics"],
                "matsim_eval": beval,
            }
        }

        for st in strats:
            if st == "no_eco":
                continue
            alphas = {cid: 1.0 for cid in cids}
            fc_smooth = {cid: 1.0 for cid in cids}
            fv_smooth = {cid: 1.0 for cid in cids}
            cur_sumo = {cid: list(sumo_init[st][cid]) for cid in cids}
            max_k = 1 if combo == "R0D0M0" else args.max_outer_iters
            trace = []
            strict_conv = False
            step_conv = False
            last_eval = None
            last_cal = {}
            last_metrics = None

            for k in range(max_k):
                lam = 1.0 if k == 0 else float((k + 1) ** (-args.msa_gamma))
                xfers_raw = {cid: extract_multiseed_transfer(sumo_init["no_eco"][cid], cur_sumo[cid]) for cid in cids}
                for cid in cids:
                    if k == 0:
                        fc_smooth[cid] = xfers_raw[cid]["flow_cap_factor_raw"]
                        fv_smooth[cid] = xfers_raw[cid]["freespeed_factor_raw"]
                    else:
                        fc_smooth[cid] = (1.0 - lam) * fc_smooth[cid] + lam * xfers_raw[cid]["flow_cap_factor_raw"]
                        fv_smooth[cid] = (1.0 - lam) * fv_smooth[cid] + lam * xfers_raw[cid]["freespeed_factor_raw"]

                od = run_root / beh / st / f"outer_{k}"
                od.mkdir(parents=True, exist_ok=True)
                ce_xml = od / "networkChangeEvents.xml"
                s21.write_network_change_events(
                    ce_xml,
                    [(sorted(corr_links[cid]), fc_smooth[cid], fv_smooth[cid]) for cid in cids],
                )
                no_chg = all(abs(fc_smooth[cid] - 1.0) <= 1e-4 and abs(fv_smooth[cid] - 1.0) <= 1e-4 for cid in cids)
                if no_chg:
                    mr = {"status": "cached", "wall_s": 0.0, "sim_dir": bm["sim_dir"], "metrics": bm["metrics"]}
                else:
                    mr = s21.run_matsim_step(
                        od, java_bin, classes_dir, matsim_jar, src_cfg, offline_inputs,
                        combo, iters, args.matsim_seed, args.threads, args.xmx_gb, ce_xml,
                    )
                if mr["status"] not in ("ok", "cached"):
                    raise RuntimeError(f"MATSim failed {beh} {st} k={k}: {mr.get('log_tail','')[-400:]}")
                me = s21.evaluate_matsim_emissions_and_corridor_demand(
                    Path(mr["sim_dir"]), corr_links, catch_links, accountants, args.fleet_profile, scale_factor
                )
                mc = rescore_outside_calibrated(Path(mr["sim_dir"]), all_links, catch_links, cal_glob, cal_rc, scale_factor)
                alpha_raw = {
                    cid: float(np.clip(me["per_corridor_peak"][cid]["peak_traversals"] / d0[cid], 0.45, 1.55))
                    for cid in cids
                }
                lam_a = float((k + 1) ** (-args.msa_gamma))
                alpha_next = {cid: (1.0 - lam_a) * alphas[cid] + lam_a * alpha_raw[cid] for cid in cids}
                raw_res = max(abs(alpha_raw[cid] - alphas[cid]) for cid in cids)
                d_step = max(abs(alpha_next[cid] - alphas[cid]) for cid in cids)

                trace.append({
                    "outer_k": k,
                    "lambda_k": round(lam_a, 5),
                    "alphas_in": {c: round(v, 5) for c, v in alphas.items()},
                    "alphas_raw_out": {c: round(v, 5) for c, v in alpha_raw.items()},
                    "alphas_damped_next": {c: round(v, 5) for c, v in alpha_next.items()},
                    "raw_fp_residual": round(raw_res, 5),
                    "damped_step": round(d_step, 5),
                    "fc_applied": {c: round(v, 5) for c, v in fc_smooth.items()},
                    "fv_applied": {c: round(v, 5) for c, v in fv_smooth.items()},
                    "transfers_raw": xfers_raw,
                    "E_day_pt_kg": round(
                        sum(xfers_raw[c]["co2_micro_mean_kg"] for c in cids)
                        + me["outside_day_co2_state_kg"] + me["pt_day_co2_uba_longrun_kg"], 2
                    ),
                    "matsim_wall_s": mr.get("wall_s"),
                })
                last_eval, last_cal, last_metrics = me, mc, mr["metrics"]
                print(
                    f"  [{beh} {st:17s} k={k}] lam={lam_a:.3f} raw_res={raw_res:.4f} step={d_step:.4f} "
                    f"fc={ {c:round(v,3) for c,v in fc_smooth.items()} } a_raw={ {c:round(v,3) for c,v in alpha_raw.items()} }",
                    flush=True,
                )

                if combo == "R0D0M0":
                    strict_conv = step_conv = True
                    break
                if raw_res < args.tol_raw:
                    strict_conv = True
                    step_conv = (d_step < args.tol_step)
                    alphas = alpha_raw
                    break
                if d_step < args.tol_step:
                    step_conv = True
                alphas = alpha_next
                if k + 1 < max_k:
                    for cid in cids:
                        cur_sumo[cid] = run_sumo_batch(
                            s7, repo, args.sumo_bin, cid, c_manifests[cid], st, alphas[cid],
                            sumo_seeds, args.fleet_profile, args.penetration, sumo_cache_root, args.sumo_workers,
                        )

            e_mic = float(sum(np.mean([r["partition"]["co2_micro_kg"] for r in cur_sumo[cid]]) for cid in cids))
            e_sw = float(sum(np.mean([r["partition"]["co2_whole_kg"] for r in cur_sumo[cid]]) for cid in cids))
            beh_res[st] = {
                "outer_iters_executed": len(trace),
                "strict_fp_converged": strict_conv,
                "msa_step_converged": step_conv,
                "final_raw_fp_residual": trace[-1]["raw_fp_residual"],
                "final_damped_step": trace[-1]["damped_step"],
                "alphas_final": {c: round(v, 5) for c, v in alphas.items()},
                "E_micro_peak_kg": round(e_mic, 4),
                "E_sumo_whole_peak_kg": round(e_sw, 4),
                "E_catchment_3km_peak_kg": round(e_mic + last_eval["catchment_3km_peak_co2_state_kg"], 4),
                "E_whole_peak_kg": round(e_mic + last_eval["outside_peak_co2_state_kg"], 4),
                "E_whole_day_kg": round(e_mic + last_eval["outside_day_co2_state_kg"], 4),
                "E_whole_day_with_uba_pt_kg": round(e_mic + last_eval["outside_day_co2_state_kg"] + last_eval["pt_day_co2_uba_longrun_kg"], 4),
                "E_whole_day_const_speed_kg": round(e_mic + last_eval.get("outside_day_co2_const_kg", 0.0), 4),
                "calibrated_outside": last_cal,
                "outer_trace": trace,
                "matsim_metrics": last_metrics,
                "matsim_eval": last_eval,
            }
        results_by_beh[beh] = beh_res

    summary = {
        "stage": "stage7_w3_msa_coupled",
        "unit_name": unit_name,
        "corridor_ids": cids,
        "matsim_sample": args.matsim_sample,
        "matsim_iterations": args.matsim_iterations,
        "max_outer_iters": args.max_outer_iters,
        "msa_gamma": args.msa_gamma,
        "tol_raw": args.tol_raw,
        "tol_step": args.tol_step,
        "matsim_seed": args.matsim_seed,
        "sumo_seeds": sumo_seeds,
        "elapsed_s": round(time.monotonic() - t0, 2),
        "results_by_behavior": results_by_beh,
    }
    sp = run_root / "stage7_msa_coupled_summary.json"
    tmp = run_root / "stage7_msa_coupled_summary.json.tmp"
    tmp.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    os.replace(tmp, sp)
    print(f"DONE wrote {sp} (elapsed={summary['elapsed_s']}s)", flush=True)


if __name__ == "__main__":
    main()
