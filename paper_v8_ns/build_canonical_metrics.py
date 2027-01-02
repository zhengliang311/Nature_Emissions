#!/usr/bin/env python3
"""Deterministically extract every manuscript & SI quantitative metric from archived canonical ledgers.
Zero hand-typed numbers. Relative paths only.
"""
from __future__ import annotations

import csv
import gzip
import itertools
import json
import re
import statistics
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
B3 = ROOT / "workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution"
S0 = ROOT / "05_experiment_runs/stage11_v8_route_d"
SCRIPTS = ROOT / "scripts/stage11_v8_route_d"
OUT = Path(__file__).resolve().parent / "CANONICAL_MANUSCRIPT_METRICS.json"
sys.path.insert(0, str(SCRIPTS))
import v8_0_empirical_open_data as empirical


def rjson(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def rcsv(p: Path):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def weekday_hazard(hbg: dict, directory: Path) -> dict:
    """Reconstruct movement-day risk sets offline, without bridging daily gaps."""
    cache, = directory.glob("cache_*")
    frames = []
    for thing, movement in hbg["movements"].items():
        for day in movement["risk_days"]:
            if date.fromisoformat(day).weekday() >= 5:
                continue
            data = {}
            for role, stream in movement["streams"].items():
                if role not in ("signal", "car", "program", "pt"):
                    continue
                with gzip.open(cache / day / f"{stream['id']}.jsonl.gz", "rt", encoding="utf-8") as f:
                    rows = itertools.islice(map(json.loads, f), hbg["limit"])
                    data[role], _ = empirical.parse_frost_observations(rows)
            frames.append(pd.DataFrame(empirical.green_risk_rows(
                thing, data["signal"], data["car"], data.get("program", ()), data.get("pt", ())
            )))
    risk = pd.concat(frames, ignore_index=True)
    return dict(empirical.fit_green_hazard(risk), n_days=int(risk.day.nunique()))


def threshold_odds(panel: dict) -> dict:
    fit = panel["threshold_ge_3s_controller_day"]
    return {"odds_ratio": fit["odds_ratio"], "ci95": fit["odds_ratio_ci95"], "p": fit["p"]}


def protocol_number(pattern: str, source: str) -> float:
    """Extract a single declared threshold from a ledger or its generating code."""
    value, = re.findall(pattern, source, flags=re.MULTILINE)
    return float(value)


def main() -> None:
    metrics: dict = {}
    s4 = rjson(B3 / "stage4_results/STAGE4_SUSTAINABILITY_LEDGER.json")

    # 1. Stage 0B Empirical
    exp = rjson(S0 / "stage0b_empirical/V8_0_MULTICITY_EXPOSURE.json")
    h_dir = S0 / "stage0b_empirical/hamburg_frost_14d_ampeak"
    hbg = rjson(h_dir / "hamburg_summary.json")
    h_panel = hbg["hazard_sensitivity"]
    h_full = h_panel["full_movement_day"]
    h_controller = h_panel["full_controller_day"]
    h_no_delay = h_panel["no_delayed_reporting"]
    ngsim = rcsv(S0 / "stage0b_empirical/ngsim/V8_0_NGSIM_250_AUDIT_VERIFIED.csv")
    clean = Counter(r["stratum"] for r in ngsim if r["eligible"] == "True")
    paris_threshold = protocol_number(r">= ([\d.]+)%", s4["exposure_vertices"]["paris"]["basis"])
    paris_n = exp["paris"]["arc_median_occupancy_pct"]["n"]
    paris_share = exp["paris"]["arc_share"][f"ge_{paris_threshold:g}_pct"]
    nyc = [u for u in exp["nyc"]["units"] if u["q90_over_q995"] is not None]
    metrics["stage0b"] = {
        "hamburg_days": hbg["covered_days"],
        "hamburg_dates": sorted({d for m in hbg["movements"].values() for d in m["risk_days"]}),
        "hamburg_movements": len(hbg["movements"]),
        "hamburg_risk_s": h_full["n_risk"],
        "hamburg_events": h_full["n_events"],
        "hamburg_clusters": h_full["n_clusters"],
        "hamburg_beta": h_full["beta"],
        "hamburg_se": h_full["se"],
        "hamburg_p": h_full["p"],
        "hamburg_informative": h_full["n_informative"],
        "hamburg_controller_day_p": h_controller["p"],
        "hamburg_controller_day_clusters": h_controller["n_clusters"],
        "hamburg_no_delayed_p": h_no_delay["full_controller_day"]["p"],
        "hamburg_no_delayed_risk_s": h_no_delay["full_controller_day"]["n_risk"],
        "hamburg_threshold_3s": threshold_odds(h_panel),
        "hamburg_no_delayed_threshold_3s": threshold_odds(h_no_delay),
        "hamburg_weekday": weekday_hazard(hbg, h_dir),
        "hamburg_or_3s": h_full["or_3s"],
        "ngsim_n_rows": len(ngsim),
        "ngsim_n_verified": sum(r["all_checks_passed"] == "True" for r in ngsim),
        "ngsim_eligible_clean": sum(clean.values()),
        "ngsim_eligible_headways": sum(r["eligible_headway"] == "True" for r in ngsim),
        "ngsim_saturated": clean["saturated"],
        "ngsim_startup": clean["startup"],
        "ngsim_lane_change": sum(r["lane_change"] == "True" for r in ngsim),
        "ngsim_blocked": sum(r["blocked"] == "True" for r in ngsim),
        "ngsim_censored": sum(r["censored"] == "True" for r in ngsim),
        "zurich_units": len([u for u in exp["zurich"]["units"] if u["q90_over_q995"] is not None]),
        "berlin_units": len([u for u in exp["berlin"]["units"] if u["q90_over_q995"] is not None]),
        "paris_arcs": paris_n,
        "paris_high_pressure": round(paris_share * paris_n),
        "nyc_units": len(nyc),
        "nyc_one_hour_units": sum(u["hours"] == 1 for u in nyc),
    }

    # 2. Stage 1A & 1B Berlin tournament
    q684 = rjson(S0 / "stage1a_qualification/V8_1_QUALIFICATION_684.json")
    s1b = rjson(B3 / "STAGE1B_V4_FINAL_1235_SUMMARY.json")
    s1b_runs = rcsv(B3 / "STAGE1B_V4_FINAL_1235_RUNS.csv")
    tolerance_key, = (k for k in s1b_runs[0] if k.startswith("within_") and k.endswith("_percent"))
    recon = {}
    for version in ("v1", "v2"):
        fixed = f"fixed_window_{tolerance_key}_{version}"
        clearance = f"complete_clearance_{tolerance_key}_{version}"
        recon[f"{version}_fixed_pass"] = sum(r[fixed] == "True" for r in s1b_runs)
        recon[f"{version}_clearance_pass"] = sum(r[clearance] == "True" for r in s1b_runs)
        recon[f"{version}_joint_pass"] = sum(r[fixed] == r[clearance] == "True" for r in s1b_runs)
    n_unfinished = sum(int(r["residual_unfinished_veh"]) > 0 for r in s1b_runs)
    arms_table = {}
    for arm, pw in s1b["pairwise"].items():
        nb = pw["no_eco"]
        arms_table[arm] = {
            "catch_mean_kg": nb["catchment_complete"]["equal_corridor_mean"],
            "catch_ci025_kg": nb["catchment_complete"]["mean_ci95"][0],
            "catch_ci975_kg": nb["catchment_complete"]["mean_ci95"][1],
            "sys_mean_kg": nb["system_complete"]["equal_corridor_mean"],
            "max_pair_kg": nb["max_paired_delta_kg"],
            "n_pairs": nb["n_pairs"],
        }
    grgh_cand = s1b["candidates"]["grg_h_v8"]
    grgh_pair = s1b["pairwise"]["grg_h_v8"]["no_eco"]
    residual = grgh_pair["residual_demand_bounds"]
    adv_rates = s1b["pooled_empirical_advisory_rate"]
    base_s1b = {(r["corridor_id"], r["seed"]): float(r["complete_clearance_catchment_total_co2_kg"])
                for r in s1b_runs if r["strategy"] == "no_eco"}
    all_s1b_deltas = [float(r["complete_clearance_catchment_total_co2_kg"]) - base_s1b[(r["corridor_id"], r["seed"])]
                      for r in s1b_runs if r["strategy"] != "no_eco"]
    strategies = {r["strategy"] for r in s1b_runs}
    metrics["stage1b"] = {
        "qualification_cases": q684["cases_run"],
        "n_runs": len(s1b_runs),
        "n_arms": len(strategies),
        "n_active_arms": len(strategies - {"no_eco"}),
        "n_pairs_total": len(all_s1b_deltas),
        "n_corridors": len({r["corridor_id"] for r in s1b_runs}),
        "n_seeds": len({r["seed"] for r in s1b_runs}),
        **recon,
        "n_v1_pass": recon["v1_joint_pass"],
        "n_v2_pass": recon["v2_joint_pass"],
        "n_unfinished_runs": n_unfinished,
        "min_pair_catch_kg": min(all_s1b_deltas),
        "max_pair_catch_kg": max(all_s1b_deltas),
        "arms": arms_table,
        "grgh_vs_withholding_catch_kg": arms_table["grg_h_v8"]["catch_mean_kg"] - arms_table["grg_withholding_v8"]["catch_mean_kg"],
        "grgh_vs_withholding_sys_kg": arms_table["grg_h_v8"]["sys_mean_kg"] - arms_table["grg_withholding_v8"]["sys_mean_kg"],
        "grgh_vs_grg_catch_kg": arms_table["grg_h_v8"]["catch_mean_kg"] - arms_table["grg_v8"]["catch_mean_kg"],
        "grgh_vs_grg_sys_kg": arms_table["grg_h_v8"]["sys_mean_kg"] - arms_table["grg_v8"]["sys_mean_kg"],
        "grgh_advisory_rate": adv_rates["grg_h_v8"],
        "withholding_advisory_rate": adv_rates["grg_withholding_v8"],
        "grgh_residual_sensitivity_kg": residual["symmetric_delta_upper_kg"],
        "grgh_residual_sensitivity_ci975_kg": residual["upper_bound_mean_ci95_high"],
        "grgh_candidate_gate": grgh_cand,
    }

    # 3. Stage 1C Causal Factorial & IDM
    s1c = rjson(B3 / "stage1c_results/STAGE1C_CAUSAL_SUMMARY.json")
    rg = s1c["rescue_gate"]["mechanisms"]["signal_gap_out"]
    ov = s1c["overall"]
    adv = s1c["per_stratum"]["adverse_3"]
    sat_c02 = s1c["per_site"]["berlin_sat_c02"]
    def cell_by_num(row, idx):
        return next(val for k, val in row.items() if k.startswith(f"cell{idx:02d}_"))

    c02_native = statistics.fmean(
        cell_by_num(v, 5)["catchment_complete_co2_kg"] - cell_by_num(v, 1)["catchment_complete_co2_kg"]
        for v in sat_c02["cells_by_seed"].values()
    )
    c02_replay = statistics.fmean(
        cell_by_num(v, 7)["catchment_complete_co2_kg"] - cell_by_num(v, 3)["catchment_complete_co2_kg"]
        for v in sat_c02["cells_by_seed"].values()
    )
    with gzip.open(B3 / "stage1c_results/berlin_mitte_c01_adv_seed1003.events.json.gz", "rt", encoding="utf-8") as f:
        ev = json.load(f)
    phases = ev.get("detector_telemetry", ev)["phases"]
    n_gap_phases = sum(1 for p in phases if p["termination"] == "GAP_OUT_CONFIRMED")
    n_gap_rows = sum(1 for p in phases if p["termination"] == "GAP_OUT_CONFIRMED"
                     for d in p["termination_evidence"].values() if d["time_since_last_detection"] is not None)
    # Remove-cycle descriptive rescue on adverse_3
    adv_co2 = adv["metrics"]["catchment_complete_co2_kg"]
    adv_q = adv["metrics"]["queue_veh_s"]
    grgh_idm = adv["idm_vs_krauss"]["grg_h_v8"]
    eligible = rg["eligible_pairs"]
    cells = [c for site in s1c["per_site"].values() for c in site["cells_by_seed"].values()]
    factorial = sum(len(c) for c in cells)
    metrics["stage1c"] = {
        "n_runs": s1c["n_runs"],
        "n_factorial_cells": factorial,
        "n_idm_runs": s1c["n_runs"] - factorial,
        "sham_identical_pairs": sum(c["cell05_adv_native_finite"] == c["cell13_sham_neutral_window"] for c in cells),
        "n_adverse_sites": adv["n_sites"],
        "idm_adverse_grgh_krauss_kg": grgh_idm["krauss_delta_kg"],
        "idm_adverse_grgh_idm_kg": grgh_idm["idm_delta_kg"],
        "precedence_adverse": adv["temporal_counts"]["precedence_signal_before_queue"],
        "n_pairs_adverse": adv["n_pairs"],
        "precedence_overall": ov["temporal_counts"]["precedence_signal_before_queue"],
        "n_pairs_overall": ov["n_pairs"],
        "cond_phase_ext_rescue": rg["rho_m"],
        "cond_phase_ext_ci025": rg["paired_bootstrap_ci95"][0],
        "cond_phase_ext_ci975": rg["paired_bootstrap_ci95"][1],
        "cond_phase_ext_n_eligible": rg["eligible_count"],
        "cond_phase_ext_n_improved": sum(p["saved"] > 0 for p in eligible),
        "cond_phase_ext_pooled_num": sum(p["saved"] for p in eligible),
        "cond_phase_ext_pooled_den": sum(p["excess"] for p in eligible),
        "cond_phase_ext_adverse": adv["rescue_gate"]["mechanisms"]["signal_gap_out"]["rho_m"],
        "cond_phase_ext_adverse_n": adv["rescue_gate"]["mechanisms"]["signal_gap_out"]["eligible_count"],
        "cond_sham_rescue": rg["rho_sham"],
        "unrestricted_phase_ext_rescue": ov["metrics"]["queue_veh_s"]["phase_extension_rescue_fraction"],
        "adverse_remove_cycle_co2_rescue": adv_co2["remove_cycle_rescue_fraction"],
        "adverse_remove_cycle_queue_rescue": adv_q["remove_cycle_rescue_fraction"],
        "sat_c02_native_finite_kg": c02_native,
        "sat_c02_replay_finite_kg": c02_replay,
        "adverse_total_kg": adv_co2["total_adverse_effect"],
        "adverse_direct_kg": adv_co2["direct_smoothing_only"],
        "adverse_signal_kg": adv_co2["signal_feedback_marginal"],
        "adverse_storage_kg": adv_co2["storage_spillback_marginal"],
        "adverse_interaction_kg": adv_co2["signal_x_storage_interaction"],
        "detector_phases_total": len(phases),
        "detector_gap_out_phases": n_gap_phases,
        "detector_gap_out_rows": n_gap_rows,
        "idm_site_same_sign": {
            arm: sum(
                1 for d in s1c["per_site"].values()
                if "idm_vs_krauss" in d and arm in d["idm_vs_krauss"] and d["idm_vs_krauss"][arm].get("same_sign")
            )
            for arm in ("glidepath_ead_v8", "grg_v8", "grg_h_v8")
        },
        "idm_summary": ov["idm_vs_krauss"],
    }

    # 4. Stage 2A/2B Phase Diagram & Hysteresis
    s2ab = rjson(B3 / "stage2ab_results/stage2a_only_v4/STAGE2AB_PHASE_SUMMARY.json")
    hyst = s2ab["hysteresis"]
    slices = s2ab["boundary_gate"]["slices"]
    cycle_s = protocol_number(r"^CYCLE\s*=\s*([\d.]+)", (SCRIPTS / "v8_5_stage2_phase_diagram.py").read_text(encoding="utf-8"))
    metrics["stage2ab"] = {
        "surface_runs": s2ab["surface_runs"],
        "hysteresis_runs": hyst["runs"],
        "n_slices": len(slices),
        "n_supported_onset": s2ab["boundary_gate"]["supported"],
        "n_d_zero_slices": sum(1 for sl in slices if sl.get("d_zero_CO2") is not None),
        "hysteresis_queue_mean": hyst["queue"]["mean"],
        "hysteresis_queue_veh_s_cycle": hyst["queue"]["mean"] * cycle_s,
        "hysteresis_queue_ci025": hyst["queue"]["ci95"][0],
        "hysteresis_queue_ci975": hyst["queue"]["ci95"][1],
        "hysteresis_queue_p": hyst["queue"]["p"],
        "hysteresis_co2_mean_kg": hyst["co2_kg"]["mean"],
        "hysteresis_co2_ci025_kg": hyst["co2_kg"]["ci95"][0],
        "hysteresis_co2_ci975_kg": hyst["co2_kg"]["ci95"][1],
        "hysteresis_co2_p": hyst["co2_kg"]["p"],
        "recovery_fraction": hyst["recovery_fraction"],
        "terminology": hyst["terminology_recommendation"],
    }

    # 5. Stage 2C Munich & Bologna Zero-Exposure Prospective
    mun = rjson(B3 / "stage2c_results/STAGE2C_MUNICH_SUMMARY.json")
    mun_tbl = rcsv(B3 / "stage2c_results/STAGE2C_MUNICH_TABLE.csv")
    bol = rjson(B3 / "stage2c_results/STAGE2C_BOLOGNA_SUMMARY.json")
    mun_lock = rjson(B3 / "stage2c_locked_predictions/STAGE2C_MUNICH_PREDICTIONS_LOCKED.json")
    bol_lock = rjson(B3 / "stage2c_locked_predictions/STAGE2C_BOLOGNA_PREDICTIONS_LOCKED.json")
    r_star, = {lock["R_star"] for lock in (mun_lock, bol_lock)}
    # The locks store seed CDRs and baseline_clears. The numeric cutoff lives in certify().
    min_cdr = protocol_number(r"upper < LIMIT and min\(cdrs\) >= ([\d.]+)",
                              (SCRIPTS / "v8_6_stage2c_prospective.py").read_text(encoding="utf-8"))
    for lock in (mun_lock, bol_lock):
        for arm, predictions in lock["arms"].items():
            for site, pred in predictions["predictions"].items():
                clears = min(s["cdr"] for s in pred["seeds"]) >= min_cdr
                upper = pred["R_upper95"]
                certified = clears and pred["supported"] and upper is not None and upper < r_star
                if clears != pred["baseline_clears"] or certified != pred["certified"]:
                    raise ValueError(f"Certification rule disagrees with locked prediction for {arm}, {site}")
    # Each isolated arm-site row shares its untreated comparator with the other arms.
    n_mun_sites = len({r["corridor_id"] for r in mun_tbl})
    isolated_runs = (len(mun_tbl) + n_mun_sites) * len(mun_lock["seeds"])
    native = rjson(B3 / "stage4_results/STAGE4_HPC_NATIVE_VERIFICATION_RECEIPT.json")
    if isolated_runs != native["stage2c_munich_isolated"]["n_distinct_native_runs"]:
        raise ValueError("Munich isolated design does not match the native run receipt")
    gp_mun_sys = [float(r["system_complete"]) for r in mun_tbl if r["strategy"] == "glidepath_ead_v8"]
    gp_mun_catch = [float(r["catchment_complete"]) for r in mun_tbl if r["strategy"] == "glidepath_ead_v8"]
    grgh_mun_rows = [r for r in mun_tbl if r["strategy"] == "grg_h_v8"]
    grgh_sys_vals = [float(r["system_complete"]) for r in grgh_mun_rows]
    # Enumerate masks with the same number of active corridors as the locked policy.
    n_active = mun_lock["arms"]["grg_h_v8"]["K_cert"]
    cert_grgh = mun["policies"]["certified_grg_h_v8"]["system_co2_delta_kg"]
    n_le = 0
    n_tot = 0
    for comb in itertools.combinations(grgh_sys_vals, n_active):
        n_tot += 1
        if sum(comb) / n_mun_sites <= cert_grgh + 1e-12:
            n_le += 1
    gp_ev = mun["policies"]["glidepath_ead_v8_everywhere"]["system_co2_delta_kg"]
    grgh_ev = mun["policies"]["grg_h_v8_everywhere"]["system_co2_delta_kg"]
    rand_grgh = mun["policies"]["random_withheld_grg_h_v8"]["system_co2_delta_kg"]
    scal_grgh = mun["policies"]["scalar_certified_grg_h_v8"]["system_co2_delta_kg"]
    gp_gate = mun["prediction_gates"]["glidepath_ead_v8"]["catchment_complete"]
    sim_gp = mun["simultaneous"]["glidepath_ead_v8"]["unconditional_all"]
    sim_ci = sim_gp["paired_seed_ci95"]
    # Zero and scalar MAE from table
    zero_mae = statistics.fmean(abs(float(r["catchment_complete"]) - float(r["catchment_complete_zero"])) for r in mun_tbl if r["strategy"] == "glidepath_ead_v8")
    scal_mae = statistics.fmean(abs(float(r["catchment_complete"]) - float(r["catchment_complete_scalar"])) for r in mun_tbl if r["strategy"] == "glidepath_ead_v8")
    pooled_zero_mae = statistics.fmean(abs(float(r["catchment_complete"]) - float(r["catchment_complete_zero"])) for r in mun_tbl)
    pooled_scal_mae = statistics.fmean(abs(float(r["catchment_complete"]) - float(r["catchment_complete_scalar"])) for r in mun_tbl)
    pooled_phys_mae = statistics.fmean(abs(float(r["catchment_complete"]) - float(r["catchment_complete_physical"])) for r in mun_tbl)
    gp_rows_mun = [r for r in mun_tbl if r["strategy"] == "glidepath_ead_v8"]
    gp_collapse_sum = sum(float(r["system_complete"]) for r in gp_rows_mun if int(float(r.get("collapse_events", 0))) > 0)
    gp_noncollapse_sum = sum(float(r["system_complete"]) for r in gp_rows_mun if int(float(r.get("collapse_events", 0))) == 0)
    phase = (SCRIPTS / "v8_5_stage2_phase_diagram.py").read_text(encoding="utf-8")
    metrics["stage2c"] = {
        "munich_n_runs": mun["n_runs"],
        "munich_n_sites": n_mun_sites,
        "munich_n_seeds": len(mun_lock["seeds"]),
        "munich_cert_active": n_active,
        "munich_isolated_native_runs": isolated_runs,
        "munich_simultaneous_runs": mun["n_runs"] - isolated_runs,
        "bologna_n_runs": bol["n_runs"],
        "bologna_n_sites": len(bol_lock["catchments_meta"]["catchments"]),
        "bologna_n_seeds": len(bol_lock["seeds"]),
        "r_star_threshold": r_star,
        "min_cdr_threshold": min_cdr,
        "collapse_storage_pct": 100 * protocol_number(r"if fraction >= ([\d.]+) else", phase),
        "collapse_cycles": int(protocol_number(r"if streak >= (\d+):", phase)),
        "collapse_cdr": protocol_number(r'completed_demand_ratio"\] < ([\d.]+) and backlog', phase),
        "munich_gp_catch_mean_kg": statistics.fmean(gp_mun_catch),
        "munich_gp_sys_mean_kg": gp_ev,
        "munich_gp_sys_median_kg": statistics.median(gp_mun_sys),
        "munich_gp_collapses": gp_gate["n_collapse"],
        "munich_gp_collapse_sum_kg": gp_collapse_sum,
        "munich_gp_noncollapse_sum_kg": gp_noncollapse_sum,
        "munich_pooled_zero_mae_kg": pooled_zero_mae,
        "munich_pooled_scalar_mae_kg": pooled_scal_mae,
        "munich_pooled_phys_mae_kg": pooled_phys_mae,
        "munich_grgh_collapses": mun["prediction_gates"]["grg_h_v8"]["catchment_complete"]["n_collapse"],
        "munich_grgh_everywhere_sys_kg": grgh_ev,
        "munich_cert_grgh_sys_kg": cert_grgh,
        "munich_rand_grgh_sys_kg": rand_grgh,
        "munich_scalar_grgh_sys_kg": scal_grgh,
        "munich_controller_replacement_kg": grgh_ev - gp_ev,
        "munich_controller_replacement_share": (gp_ev - grgh_ev) / (gp_ev - cert_grgh),
        "munich_cert_vs_gp_delta_kg": gp_ev - cert_grgh,
        "munich_cert_incremental_kg": cert_grgh - grgh_ev,
        "munich_cert_vs_rand_kg": cert_grgh - rand_grgh,
        "munich_cert_perm_le": n_le,
        "munich_cert_perm_total": n_tot,
        "munich_cert_perm_p": n_le / n_tot,
        "munich_cert_vkt_share": mun["policies"]["certified_grg_h_v8"]["covered_vkt_share"],
        "munich_gp_phys_mae_kg": gp_gate["mae_kg"],
        "munich_gp_zero_mae_kg": zero_mae,
        "munich_gp_scalar_mae_kg": scal_mae,
        "munich_gp_auroc": gp_gate["collapse_auroc"],
        "munich_gp_spearman": gp_gate["spearman"],
        "munich_sim_gp_sys_kg": sim_gp["system_co2_delta_kg"],
        "munich_sim_gp_ci025_kg": sim_ci["system_co2_delta_kg"][0],
        "munich_sim_gp_ci975_kg": sim_ci["system_co2_delta_kg"][1],
        "munich_sim_gp_sum_isol_kg": sim_gp["sum_isolated_deltas_kg"],
        "munich_sim_gp_gap_kg": sim_gp["non_additivity_gap_kg"],
        "munich_sim_gp_gap_ci025_kg": sim_ci["non_additivity_gap_kg"][0],
        "munich_sim_gp_gap_ci975_kg": sim_ci["non_additivity_gap_kg"][1],
        "munich_sim_reversal_t": sim_gp["non_additivity_gap_kg"] / 1000.0,
        "munich_sim_grgh_sys_kg": mun["simultaneous"]["grg_h_v8"]["unconditional_all"]["system_co2_delta_kg"],
        "munich_sim_cert_grgh_sys_kg": mun["simultaneous"]["grg_h_v8"]["certified_simultaneous"]["system_co2_delta_kg"],
        "bologna_gp_auroc": bol["prediction_gates"]["glidepath_ead_v8"]["catchment_complete"]["collapse_auroc"],
        "bologna_gp_collapses": bol["prediction_gates"]["glidepath_ead_v8"]["catchment_complete"]["n_collapse"],
        "bologna_grgh_collapses": bol["prediction_gates"]["grg_h_v8"]["catchment_complete"]["n_collapse"],
        "bologna_static_gap_outs": bol["static_negative_control"]["actuated_gap_out_events"],
    }

    # 6. Stage 3A Berlin-Mitte Cordon-in-MATSim
    s3a = rjson(B3 / "stage3a_results/STAGE3A_CORDON_MATSIM_SUMMARY.json")
    s3a_rows = rcsv(B3 / "stage3a_results/STAGE3A_CROSS_SCALE_DECOMPOSITION.csv")

    def s3a_vals(mode, arm, beh, hor, col):
        return [float(r[col]) for r in s3a_rows if r["coupling_mode"] == mode and r["strategy"] == arm
                and r["behavior"] == beh and r["horizon"] == hor and r["pt_g_pkm"] == "0"]

    f_gp_08 = s3a_vals("two_way_closed_loop", "glidepath_ead_v8", "F", "peak", "delta_micro_cordon_co2_kg")
    f_gp_10 = s3a_vals("two_way_closed_loop", "glidepath_ead_v8", "F", "peak_complete_clearance", "delta_micro_cordon_co2_kg")
    f_gp_iso = s3a_vals("two_way_closed_loop", "glidepath_ead_v8", "F", "peak_complete_clearance", "delta_i_kg")
    f_grgh_10 = s3a_vals("two_way_closed_loop", "grg_h_v8", "F", "peak_complete_clearance", "delta_micro_cordon_co2_kg")
    r_gp_10 = s3a_vals("two_way_closed_loop", "glidepath_ead_v8", "R", "peak_complete_clearance", "delta_micro_cordon_co2_kg")
    r_grgh_10 = s3a_vals("two_way_closed_loop", "grg_h_v8", "R", "peak_complete_clearance", "delta_micro_cordon_co2_kg")
    a_gp_10 = s3a_vals("two_way_closed_loop", "glidepath_ead_v8", "A", "peak_complete_clearance", "delta_micro_cordon_co2_kg")
    a_grgh_10 = s3a_vals("two_way_closed_loop", "grg_h_v8", "A", "peak_complete_clearance", "delta_micro_cordon_co2_kg")
    post_08_shares = [(b - a) / b for a, b in zip(f_gp_08, f_gp_10)]
    mean_08, mean_10 = statistics.fmean(f_gp_08), statistics.fmean(f_gp_10)
    # Each run occurs once per horizon and transit factor. Select a single slice for counts.
    full_day = [r for r in s3a_rows if r["horizon"] == "full_day" and r["pt_g_pkm"] == "0"]
    mode_counts = Counter(r["coupling_mode"] for r in full_day)
    with (B3 / "stage3a_results/STAGE3A_15MIN_TRAJECTORIES.csv").open(encoding="utf-8-sig", newline="") as f:
        bins = {r["bin_15m"] for r in csv.DictReader(f) if r["pt_g_pkm"] == "0"}

    def contrasts(horizon):
        return [r for r in s3a_rows if r["coupling_mode"] == "two_way_closed_loop"
                and r["strategy"] in s3a["strategies"] and r["horizon"] == horizon and r["pt_g_pkm"] == "0"]

    def sham_limits(horizon):
        return {
            r["behavior"]: {"max_abs_t": float(r["max_abs_sham_kg"]) / 1000,
                            "limit_t": float(r["sham_limit_kg"]) / 1000}
            for r in s3a_rows if r["strategy"] == "tvn_id1_sham"
            and r["horizon"] == horizon and r["pt_g_pkm"] == "0"
        }

    fd_36 = contrasts("full_day")
    day_24h = contrasts("day_24h")
    req_loops = [r for r in s3a["service"] if r["convergence_required"]]
    conv_loops = [r for r in req_loops if r["converged_strict"]]
    f_gp_unf = [r["treatment_unfinished_veh"] for r in s3a["service"] if r["coupling_mode"] == "two_way_closed_loop" and r["strategy"] == "glidepath_ead_v8" and r["behavior"] == "F"]
    grgh_req = [r for r in req_loops if r["strategy"] == "grg_h_v8"]
    grgh_conv = [r for r in grgh_req if r["converged_strict"]]
    grgh_r = [r for r in s3a["service"] if r["coupling_mode"] == "two_way_closed_loop" and r["strategy"] == "grg_h_v8" and r["behavior"] == "R"]
    grgh_r_cleared = [r for r in grgh_r if r["sumo_cleared"]]
    f_gp_seed_map_08 = {r["seed"]: float(r["delta_micro_cordon_co2_kg"]) for r in s3a_rows
                        if r["coupling_mode"] == "two_way_closed_loop" and r["strategy"] == "glidepath_ead_v8"
                        and r["behavior"] == "F" and r["horizon"] == "peak" and r["pt_g_pkm"] == "0"}
    f_gp_seed_map_10 = {r["seed"]: float(r["delta_micro_cordon_co2_kg"]) for r in s3a_rows
                        if r["coupling_mode"] == "two_way_closed_loop" and r["strategy"] == "glidepath_ead_v8"
                        and r["behavior"] == "F" and r["horizon"] == "peak_complete_clearance" and r["pt_g_pkm"] == "0"}
    disc = s3a["coupling_scope_disclosure"]["untreated_F_substitution"]
    metrics["stage3a"] = {
        "n_runs": len(full_day),
        "mode_counts": mode_counts,
        "two_way_treatment": len(fd_36),
        "two_way_untreated": sum(r["coupling_mode"] == "two_way_closed_loop" and r["strategy"] == "no_eco"
                                 for r in full_day),
        "full_day_quarter_hours": len(bins),
        "f_gp_isolated_mean_kg": statistics.fmean(f_gp_iso),
        "f_gp_07_08_mean_kg": mean_08,
        "f_gp_07_10_mean_kg": mean_10,
        "f_gp_post_08_excess_kg": mean_10 - mean_08,
        "f_gp_post_08_share": (mean_10 - mean_08) / mean_10,
        "f_gp_post_08_seed_shares": post_08_shares,
        "f_gp_seed1002_total_kg": f_gp_seed_map_10["1002"],
        "f_gp_seed1003_total_kg": f_gp_seed_map_10["1003"],
        "f_gp_seed1002_post08_kg": f_gp_seed_map_10["1002"] - f_gp_seed_map_08["1002"],
        "f_gp_seed1003_post08_kg": f_gp_seed_map_10["1003"] - f_gp_seed_map_08["1003"],
        "f_gp_unfinished_min": min(f_gp_unf),
        "f_gp_unfinished_max": max(f_gp_unf),
        "f_grgh_07_10_mean_kg": statistics.fmean(f_grgh_10),
        "r_gp_07_10_mean_kg": statistics.fmean(r_gp_10),
        "r_grgh_07_10_mean_kg": statistics.fmean(r_grgh_10),
        "a_gp_07_10_mean_kg": statistics.fmean(a_gp_10),
        "a_grgh_07_10_mean_kg": statistics.fmean(a_grgh_10),
        "closed_loop_converged": len(conv_loops),
        "closed_loop_required": len(req_loops),
        "grgh_closed_loop_converged": len(grgh_conv),
        "grgh_closed_loop_required": len(grgh_req),
        "grgh_r_cleared": len(grgh_r_cleared),
        "grgh_r_total": len(grgh_r),
        "raw_exceeds_limit_36": sum(1 for r in fd_36 if r["raw_exceeds_sham_limit"] == "True"),
        "raw_exceeds_max_abs_36": sum(1 for r in fd_36 if r["raw_exceeds_max_abs_sham"] == "True"),
        "qualified_decisions_36": sum(r["sham_comparison_eligible"] == "True" and r["sham_decision"] == "True"
                                      for r in fd_36),
        "sham_full_day_t": sham_limits("full_day"),
        "sham_24h_t": sham_limits("day_24h"),
        "raw_exceeds_max_abs_24h_36": sum(r["raw_exceeds_max_abs_sham"] == "True" for r in day_24h),
        "sub_ratio_07_08": disc["peak"]["macro_over_micro_ratio"],
        "sub_ratio_07_10": disc["peak_complete_clearance"]["macro_over_micro_ratio"],
        "sub_macro_07_10_t": disc["peak_complete_clearance"]["macro_cordon_mean_kg"] / 1000.0,
        "sub_micro_07_10_t": disc["peak_complete_clearance"]["micro_cordon_mean_kg"] / 1000.0,
        "collapse_by_arm": s3a["cordon_collapse_by_arm"],
        "scaled_base_collapse_by_arm": s3a["scaled_base_cordon_collapse_by_arm"],
    }

    # 7. Stage 3B compliance and electrification panels
    s3b_dir = B3 / "stage3b_berlin_clean_results"
    s3b = rjson(s3b_dir / "STAGE3B_FLEET_AND_COMPLIANCE_SUMMARY.json")
    compliance = rcsv(s3b_dir / "STAGE3B_COMPLIANCE_TABLE.csv")
    electric = rcsv(s3b_dir / "STAGE3B_ELECTRIFICATION_TABLE.csv")

    def run_ids(rows):
        fields = ("corridor_id", "strategy", "seed", "fleet_profile", "compliance", "cmd_latency_s", "speed_noise_std")
        return {tuple(r[k] for k in fields) for r in rows}

    shared = run_ids(compliance) & run_ids(electric)
    if len(compliance) + len(electric) - len(shared) != s3b["n_jobs"]:
        raise ValueError("Union of fleet panels differs from the clean-panel ledger")
    metrics["stage3b"] = {
        "n_jobs": s3b["n_jobs"],
        "compliance_runs": len(compliance),
        "electrification_runs": len(electric),
        "overlap_runs": len(shared),
        "compliance_unfinished": sum(int(r["residual_unfinished_veh"]) > 0 for r in compliance),
        "electrification_unfinished": sum(int(r["residual_unfinished_veh"]) > 0 for r in electric),
    }
    hold_path = B3 / "stage3b_results/STAGE3B_FLEET_AND_COMPLIANCE_SUMMARY.json"
    if hold_path.exists():
        hold = rjson(hold_path)
        metrics["stage3b"]["censored_hold"] = {
            "n_jobs": hold["n_jobs"],
            "ambiguous_pairs": len(hold["ambiguous_pairs"]),
            "glidepath_unsafe": hold["safety_events_by_arm"]["glidepath_ead_v8"]["n_unsafe_runs"],
            "pure_red_unsafe": hold["safety_events_by_arm"]["pure_red_v8"]["n_unsafe_runs"],
        }

    # 8. Stage 4 sustainability, FASTSim and Lean public theorem declarations
    pws = rcsv(B3 / "stage4_results/STAGE4_2025_2050_PATHWAYS.csv")
    fs = rjson(B3 / "stage4_results/STAGE4_FASTSIM_VERIFICATION.json")
    fs_pairs = [value for c in fs["comparisons"] for value in c.values()
                if isinstance(value, dict) and "sign_concordant" in value]
    lean = (SCRIPTS / "lean4/FormalV8RouteDLaws.lean").read_text(encoding="utf-8")

    def cum2050(arm, grid="APS_announced", ev="central_ev"):
        r = next(x for x in pws if x["strategy"] == arm and x["grid"] == grid and x["ev"] == ev and x["year"] == "2050")
        return {
            "cum_kt": float(r["cumulative_mt"]) * 1000.0,
            "ci025_kt": float(r["cumulative_ci025_mt"]) * 1000.0,
            "ci975_kt": float(r["cumulative_ci975_mt"]) * 1000.0,
            "grid_gwh_2050": float(r["grid_twh"]) * 1000.0,
        }

    pc_aps = next(c for c in s4["paired_contrasts"] if c["treatment"] == "grg_h_v8" and c["grid"] == "APS_announced" and c["ev"] == "central_ev")
    n_fav = sum(1 for c in s4["paired_contrasts"] if c["treatment"] == "grg_h_v8" and c["favorable_point_and_ci"])
    br_grgh = next(b for b in s4["breakeven"] if b["strategy"] == "grg_h_v8" and b["exposure"] == "berlin")
    br_grg = next(b for b in s4["breakeven"] if b["strategy"] == "grg_v8" and b["exposure"] == "berlin")
    ev_shares = {k: v["omega_obs"] for k, v in s4["exposure_vertices"].items()}
    activated = {a["exposure"]: a["vkt_km"] * a["activation"] for a in s4["activity"]}
    metrics["stage4"] = {
        "stage3b_runs": s3b["n_jobs"],
        "stage3b_no_eco_unsafe": s3b["safety_events_by_arm"]["no_eco"]["n_unsafe_runs"],
        "stage3b_treatment_unsafe_total": sum(v["n_unsafe_runs"] for k, v in s3b["safety_events_by_arm"].items() if k != "no_eco"),
        "n_draws": s4["n_draws"],
        "fastsim_version": fs["fastsim_version"],
        "fastsim_concordant_pairs": sum(p["sign_concordant"] for p in fs_pairs),
        "fastsim_total_pairs": len(fs_pairs),
        "lean4_theorems": len(re.findall(r"^theorem\s+", lean, re.MULTILINE)),
        "lean4_private_helpers": len(re.findall(r"^private theorem\s+", lean, re.MULTILINE)),
        "effective_vulnerable_weight": sum(ev_shares[k] * v for k, v in activated.items()) / sum(activated.values()),
        "glidepath_aps_central": cum2050("glidepath_ead_v8"),
        "glidepath_aps_low_ev": cum2050("glidepath_ead_v8", "APS_announced", "low_ev"),
        "glidepath_aps_rapid_ev": cum2050("glidepath_ead_v8", "APS_announced", "rapid_ev"),
        "grgh_aps_central": cum2050("grg_h_v8"),
        "grgh_minus_glidepath_aps_central_kt": pc_aps["delta_cumulative_2050_mt"] * 1000.0,
        "grgh_minus_glidepath_ci025_kt": pc_aps["ci025_mt"] * 1000.0,
        "grgh_minus_glidepath_ci975_kt": pc_aps["ci975_mt"] * 1000.0,
        "grgh_minus_glidepath_prob_fav": pc_aps["prob_favorable"],
        "grgh_minus_glidepath_fav_scenarios": n_fav,
        "grgh_stable_ice_g_km": s4["effects"]["grg_h_v8"]["stable"]["ice_g_km"],
        "grgh_vuln_ice_g_km": s4["effects"]["grg_h_v8"]["vulnerable"]["ice_g_km"],
        "gp_stable_ice_g_km": s4["effects"]["glidepath_ead_v8"]["stable"]["ice_g_km"],
        "gp_vuln_ice_g_km": s4["effects"]["glidepath_ead_v8"]["vulnerable"]["ice_g_km"],
        "grgh_omega_plug_in": br_grgh["plug_in_omega_star"],
        "grgh_omega_median": br_grgh["omega_star_median"],
        "grgh_omega_ci025": br_grgh["omega_star_ci025"],
        "grgh_omega_ci975": br_grgh["omega_star_ci975"],
        "grgh_omega_identified_frac": br_grgh["identified_fraction"],
        "grgh_omega_n_identified": br_grgh["n_identified"],
        "grg_omega_identified_frac": br_grg["identified_fraction"],
        "exposure_min": min(ev_shares.values()),
        "exposure_max": max(ev_shares.values()),
        "nyc_min_exposure": min(v for k, v in ev_shares.items() if k.startswith("nyc/")),
        "berlin_exposure": ev_shares["berlin"],
        "zurich_exposure": ev_shares["zurich"],
        "exposure_vertices": ev_shares,
        "stage3b_min_bev_share": min(s3b["nominal_passenger_bev_shares"].values()),
        "stage3b_max_bev_share": max(s3b["nominal_passenger_bev_shares"].values()),
        "eu_2025_g_co2e_kwh": s4["parameters"]["eu_2025_g_co2e_kwh"],
    }

    matsim = (SCRIPTS / "v8_7_stage3_matsim_and_bev.py").read_text(encoding="utf-8")
    rescue = (SCRIPTS / "v8_4_stage1c_causal_factorial.py").read_text(encoding="utf-8")
    compliance_levels = {float(r["compliance"]) for r in compliance}
    metrics["protocol"] = {
        "ci_level_pct": protocol_number(r"([\d.]+)% intervals", s1b["bootstrap"]),
        "reconciliation_tol_pct": float(tolerance_key.removeprefix("within_").removesuffix("_percent").replace("_", ".")),
        "matsim_sample_pct": 100 / protocol_number(r"^MATSIM_SCALE = ([\d.]+)", matsim),
        "rescue_gate_pct": 100 * protocol_number(r"rho >= ([\d.]+) and sham_ok", rescue),
        "adverse_tail_kg": protocol_number(r"adverse_tails_gt_([\d.]+)kg", " ".join(grgh_pair)),
        "compliance_min_pct": 100 * min(compliance_levels),
        "compliance_max_pct": 100 * max(compliance_levels),
        "paris_occ_thresh_pct": paris_threshold,
    }

    OUT.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print("WROTE", OUT)
    print(json.dumps({
        "f_post08_pct": round(100 * metrics["stage3a"]["f_gp_post_08_share"], 2),
        "munich_ctrl_share_pct": round(100 * metrics["stage2c"]["munich_controller_replacement_share"], 2),
        "munich_perm_p": round(metrics["stage2c"]["munich_cert_perm_p"], 5),
        "munich_sim_gp": round(metrics["stage2c"]["munich_sim_gp_sys_kg"], 2),
        "stage4_paired_kt": round(metrics["stage4"]["grgh_minus_glidepath_aps_central_kt"], 2),
        "stage4_favorable": metrics["stage4"]["grgh_minus_glidepath_fav_scenarios"],
        "stage1b_adv_rates": (metrics["stage1b"]["grgh_advisory_rate"], metrics["stage1b"]["withholding_advisory_rate"]),
    }, indent=2))


if __name__ == "__main__":
    main()
