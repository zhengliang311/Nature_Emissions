#!/usr/bin/env python3
"""Deterministically extract every manuscript & SI quantitative metric from archived canonical ledgers.
Zero hand-typed numbers. Relative paths only.
"""
from __future__ import annotations

import csv
import gzip
import itertools
import json
import math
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
from v8_6_stage2c_prospective import POLICIES
from v8_8_stage4_sustainability_and_figures import detector_observations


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


def berlin_follow_up(summary, runs):
    """Compare the two recorded horizons on identical site–seed pairs."""
    gp = "glidepath_ead_v8"
    paired = {(r["strategy"], r["corridor_id"], r["seed"]): r for r in runs}
    result = {"leave_one_corridor_out": {}}
    for boundary, label in (("catchment", "catch"), ("system", "sys")):
        def by_corridor(arm, window):
            col = f"{window}_{boundary}_total_co2_kg"
            return {cid: statistics.fmean(
                float(paired[arm, cid, str(seed)][col]) - float(paired["no_eco", cid, str(seed)][col])
                for seed in summary["seeds"]
            ) for cid in summary["corridors"]}

        capped = {}
        for arm, comparisons in summary["pairwise"].items():
            means = by_corridor(arm, "complete_clearance")
            if not math.isclose(statistics.fmean(means.values()),
                                comparisons["no_eco"][boundary + "_complete"]["equal_corridor_mean"]):
                raise ValueError(f"Berlin {arm} {boundary} contrasts do not match the paired ledger")
            capped[arm] = means
            result["leave_one_corridor_out"].setdefault(arm, {})[label + "_kg"] = {
                omitted: statistics.fmean(v for cid, v in means.items() if cid != omitted)
                for omitted in means
            }
        advisory = statistics.fmean(by_corridor(gp, "fixed_window").values())
        total = statistics.fmean(capped[gp].values())
        result[f"gp_advisory_{label}_kg"] = advisory
        result[f"gp_capped_{label}_kg"] = total
        result[f"gp_capped_{label}_by_corridor_kg"] = capped[gp]
        result[f"gp_late_{label}_share"] = (total - advisory) / total
        result[f"gp_negative_{label}_corridors"] = sum(v < 0 for v in capped[gp].values())
        result[f"gp_without_mitte1_{label}_kg"] = result["leave_one_corridor_out"][gp][label + "_kg"]["berlin_mitte_c01"]
    return result


def pooled_phase_rescue(cells):
    saved = sum(c["cell05_adv_native_finite"]["queue_veh_s"] -
                c["cell11_phase_extension_rescue"]["queue_veh_s"] for c in cells)
    excess = sum(c["cell05_adv_native_finite"]["queue_veh_s"] -
                 c["cell01_no_eco_native_finite"]["queue_veh_s"] for c in cells)
    return saved / excess


def finite_timing(summary, adverse_sites):
    """Difference of paired advice effects, keeping physical storage finite."""
    key = "catchment_complete_co2_kg"
    results = {}
    for cid, site in summary["per_site"].items():
        native, replay = [], []
        for c in site["cells_by_seed"].values():
            native.append(c["cell05_adv_native_finite"][key] - c["cell01_no_eco_native_finite"][key])
            replay.append(c["cell07_adv_replay_finite"][key] - c["cell03_no_eco_replay_finite"][key])
        diffs = [a - b for a, b in zip(native, replay)]
        results[cid] = dict(native_kg=statistics.fmean(native), replay_kg=statistics.fmean(replay),
                            native_minus_replay_kg=statistics.fmean(diffs), median_kg=statistics.median(diffs),
                            n_positive=sum(d > 0 for d in diffs), n_pairs=len(diffs))

    # Use the development-selected stratum, with one vote per site regardless of seed count.
    for name, sites, group in (("adverse_3", adverse_sites, summary["per_stratum"]["adverse_3"]),
                               ("overall", summary["per_site"], summary["overall"])):
        row = {field: statistics.fmean(results[s][field] for s in sites)
               for field in ("native_kg", "replay_kg", "native_minus_replay_kg")}
        row["n_pairs"] = sum(results[s]["n_pairs"] for s in sites)
        if row["n_pairs"] != group["n_pairs"] or not math.isclose(
                row["native_kg"], group["metrics"][key]["total_adverse_effect"]):
            raise ValueError(f"Finite-storage sites disagree with the archived {name} stratum")
        results[name] = row
    return results


def prospective_counts(lock, summary):
    """Reconstruct active deployments and unique untreated edge unions from sealed assignments."""
    sites = lock["catchments_meta"]["catchments"]
    seeds = len(lock["seeds"])
    unions = []
    for arm in lock["arms"].values():
        for key in POLICIES.values():
            edges = frozenset(edge for site in sites
                              if not key or arm["predictions"][site["corridor_id"]][key]
                              for edge in site["controlled_edges"])
            if edges:
                unions.append(edges)
    pre_lock = len(sites) * seeds
    isolated = pre_lock * len(lock["arms"])
    simultaneous = len(unions) * seeds
    controls = len(set(unions)) * seeds
    post_seal = isolated + simultaneous + controls
    if pre_lock + post_seal != summary["n_runs"]:
        raise ValueError(f"Unmatched prospective run counts for {summary['city']}")
    return dict(pre_lock=pre_lock, isolated_active=isolated, simultaneous_active=simultaneous,
                active=isolated + simultaneous, controls=controls, post_seal=post_seal)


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
            "catch_median_kg": nb["catchment_complete"]["equal_corridor_median"],
            "catch_ci025_kg": nb["catchment_complete"]["mean_ci95"][0],
            "catch_ci975_kg": nb["catchment_complete"]["mean_ci95"][1],
            "sys_mean_kg": nb["system_complete"]["equal_corridor_mean"],
            "sys_ci95_kg": nb["system_complete"]["mean_ci95"],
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
    base_unf = {(r["corridor_id"], r["seed"]): int(r["residual_unfinished_veh"])
                for r in s1b_runs if r["strategy"] == "no_eco"}
    gp_unf_pairs = sum(
        int(r["residual_unfinished_veh"]) > 0 or base_unf[(r["corridor_id"], r["seed"])] > 0
        for r in s1b_runs if r["strategy"] == "glidepath_ead_v8"
    )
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
        "gp_unfinished_pairs": gp_unf_pairs,
        "min_pair_catch_kg": min(all_s1b_deltas),
        "max_pair_catch_kg": max(all_s1b_deltas),
        "arms": arms_table,
        **berlin_follow_up(s1b, s1b_runs),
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
    # Reconstruct select_sites() using the original development means, before the extra seeds.
    development = metrics["stage1b"]["gp_capped_catch_by_corridor_kg"]
    adverse_sites = sorted((cid for cid, mean in development.items() if mean > 0),
                           key=lambda cid: (-development[cid], cid))[:adv["n_sites"]]
    timing = finite_timing(s1c, adverse_sites)
    removal = s1c["rescue_gate"]["mechanisms"]["single_cycle_removal"]
    slot = s1c["rescue_gate"]["mechanisms"]["discharge_slot"]
    with gzip.open(B3 / "stage1c_results/berlin_mitte_c01_adv_seed1003.events.json.gz", "rt", encoding="utf-8") as f:
        ev = json.load(f)
    phases = ev.get("detector_telemetry", ev)["phases"]
    detectors, detector_counts = detector_observations(ev)
    # Remove-cycle descriptive rescue on adverse_3
    adv_co2 = adv["metrics"]["catchment_complete_co2_kg"]
    adv_q = adv["metrics"]["queue_veh_s"]
    grgh_idm = adv["idm_vs_krauss"]["grg_h_v8"]
    eligible = rg["eligible_pairs"]
    other_eligible = [p for p in eligible if p["corridor_id"] != "berlin_mitte_c01"]
    cells = [c for site in s1c["per_site"].values() for c in site["cells_by_seed"].values()]
    adverse_cells = [c for cid in adverse_sites for c in s1c["per_site"][cid]["cells_by_seed"].values()]
    factorial = sum(len(c) for c in cells)
    eligible_excess = sum(p["excess"] for p in eligible)
    metrics["stage1c"] = {
        "n_runs": s1c["n_runs"],
        "n_factorial_cells": factorial,
        "n_idm_runs": s1c["n_runs"] - factorial,
        "sham_identical_pairs": sum(c["cell05_adv_native_finite"] == c["cell13_sham_neutral_window"] for c in cells),
        "n_adverse_sites": adv["n_sites"],
        "adverse_sites": adverse_sites,
        "idm_adverse_grgh_krauss_kg": grgh_idm["krauss_delta_kg"],
        "idm_adverse_grgh_idm_kg": grgh_idm["idm_delta_kg"],
        "precedence_adverse": adv["temporal_counts"]["precedence_signal_before_queue"],
        "n_pairs_adverse": adv["n_pairs"],
        "precedence_comparison": ov["temporal_counts"]["precedence_signal_before_queue"] - adv["temporal_counts"]["precedence_signal_before_queue"],
        "n_pairs_comparison": ov["n_pairs"] - adv["n_pairs"],
        "precedence_overall": ov["temporal_counts"]["precedence_signal_before_queue"],
        "precedence_equal_site_share": statistics.fmean(
            s["temporal_counts"]["precedence_signal_before_queue"] / s["n_pairs"]
            for s in s1c["per_site"].values()
        ),
        "n_pairs_overall": ov["n_pairs"],
        "cond_phase_ext_rescue": rg["rho_m"],
        "cond_phase_ext_ci025": rg["paired_bootstrap_ci95"][0],
        "cond_phase_ext_ci975": rg["paired_bootstrap_ci95"][1],
        "cond_phase_ext_n_eligible": rg["eligible_count"],
        "cond_phase_ext_n_improved": sum(p["saved"] > 0 for p in eligible),
        "cond_phase_ext_n_fully_offset": sum(p["saved"] >= p["excess"] for p in eligible),
        "cond_phase_ext_n_worsened": sum(p["saved"] < 0 for p in eligible),
        "cond_phase_ext_n_unchanged": sum(p["saved"] == 0 for p in eligible),
        "cond_phase_ext_without_mitte1": (sum(p["saved"] for p in other_eligible) /
                                          sum(p["excess"] for p in other_eligible)),
        "cond_phase_ext_pooled_num": sum(p["saved"] for p in eligible),
        "cond_phase_ext_pooled_den": eligible_excess,
        "mitte1_eligible_den_share": sum(p["excess"] for p in eligible
                                         if p["corridor_id"] == "berlin_mitte_c01") / eligible_excess,
        "cond_phase_ext_adverse": adv["rescue_gate"]["mechanisms"]["signal_gap_out"]["rho_m"],
        "cond_phase_ext_adverse_n": adv["rescue_gate"]["mechanisms"]["signal_gap_out"]["eligible_count"],
        "cond_sham_rescue": rg["rho_sham"],
        "unrestricted_phase_ext_rescue": ov["metrics"]["queue_veh_s"]["phase_extension_rescue_fraction"],
        "unrestricted_pooled_phase_ext_rescue": pooled_phase_rescue(cells),
        "unrestricted_pooled_phase_ext_rescue_adverse": pooled_phase_rescue(adverse_cells),
        "unrestricted_pooled_phase_ext_n": len(cells),
        "strict_removal_rescue": removal["rho_m"],
        "strict_removal_n_eligible": removal["eligible_count"],
        "slot_recovery_n_eligible": slot["eligible_count"],
        "adverse_remove_cycle_co2_rescue": adv_co2["remove_cycle_rescue_fraction"],
        "adverse_remove_cycle_queue_rescue": adv_q["remove_cycle_rescue_fraction"],
        "finite_timing": timing,
        "sat_c02_native_finite_kg": timing["berlin_sat_c02"]["native_kg"],
        "sat_c02_replay_finite_kg": timing["berlin_sat_c02"]["replay_kg"],
        "adverse_total_kg": adv_co2["total_adverse_effect"],
        "adverse_direct_kg": adv_co2["direct_smoothing_only"],
        "adverse_signal_kg": adv_co2["signal_feedback_marginal"],
        "adverse_storage_kg": adv_co2["storage_spillback_marginal"],
        "adverse_interaction_kg": adv_co2["signal_x_storage_interaction"],
        "detector_phases_total": len(phases),
        "detector_gap_out_phases": detector_counts["gap_out_endings"],
        "detector_gap_out_rows": sum(d["termination"] == "GAP_OUT_CONFIRMED" for d in detectors),
        **{f"detector_{k}": v for k, v in detector_counts.items()},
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
    min_demand, = {sl["demand"][0] for sl in slices}
    # The ledger records the first genuine sign change per slice. Skip leading zeroes.
    crossing_starts = [next(v for v in sl["delta_co2_kg"] if v)
                       for sl in slices if sl["d_zero_CO2"] is not None]
    cycle_s = protocol_number(r"^CYCLE\s*=\s*([\d.]+)", (SCRIPTS / "v8_5_stage2_phase_diagram.py").read_text(encoding="utf-8"))
    metrics["stage2ab"] = {
        "surface_runs": s2ab["surface_runs"],
        "hysteresis_runs": hyst["runs"],
        "n_slices": len(slices),
        "n_supported_onset": s2ab["boundary_gate"]["supported"],
        "min_demand": min_demand,
        "min_load": min(sl["R"][0] for sl in slices),
        "n_d_zero_slices": len(crossing_starts),
        "n_neg_to_pos": sum(v < 0 for v in crossing_starts),
        "n_pos_to_neg": sum(v > 0 for v in crossing_starts),
        "untreated_hysteresis": hyst["by_strategy"]["no_eco"],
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
    phases_by_city = {"munich": prospective_counts(mun_lock, mun),
                      "bologna": prospective_counts(bol_lock, bol)}
    phases_by_city["total"] = {k: v + phases_by_city["bologna"][k]
                               for k, v in phases_by_city["munich"].items()}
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
    sim_grgh = mun["simultaneous"]["grg_h_v8"]["unconditional_all"]
    sim_ci = sim_gp["paired_seed_ci95"]
    # Zero and scalar MAE from table
    zero_mae = statistics.fmean(abs(float(r["catchment_complete"]) - float(r["catchment_complete_zero"])) for r in mun_tbl if r["strategy"] == "glidepath_ead_v8")
    scal_mae = statistics.fmean(abs(float(r["catchment_complete"]) - float(r["catchment_complete_scalar"])) for r in mun_tbl if r["strategy"] == "glidepath_ead_v8")
    pooled_zero_mae = statistics.fmean(abs(float(r["catchment_complete"]) - float(r["catchment_complete_zero"])) for r in mun_tbl)
    pooled_scal_mae = statistics.fmean(abs(float(r["catchment_complete"]) - float(r["catchment_complete_scalar"])) for r in mun_tbl)
    pooled_phys_mae = statistics.fmean(abs(float(r["catchment_complete"]) - float(r["catchment_complete_physical"])) for r in mun_tbl)
    gp_rows_mun = [r for r in mun_tbl if r["strategy"] == "glidepath_ead_v8"]
    gp_collapse = [r for r in gp_rows_mun if int(r["collapse_events"]) > 0]
    gp_collapse_sum = sum(float(r["system_complete"]) for r in gp_collapse)
    gp_noncollapse_sum = sum(float(r["system_complete"]) for r in gp_rows_mun if int(r["collapse_events"]) == 0)
    # Apply the locked GRG-H mask to GlidePath first. Inactive sites contribute zero.
    mask = mun_lock["arms"]["grg_h_v8"]["predictions"]
    gp_masked = sum(float(r["system_complete"]) for r in gp_rows_mun
                    if mask[r["corridor_id"]]["certified"]) / n_mun_sites
    phase = (SCRIPTS / "v8_5_stage2_phase_diagram.py").read_text(encoding="utf-8")
    metrics["stage2c"] = {
        "runs_by_phase": phases_by_city,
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
        "munich_gp_exterior_mean_kg": mun["policies"]["glidepath_ead_v8_everywhere"]["outside_co2_delta_kg"],
        "munich_gp_sys_median_kg": statistics.median(gp_mun_sys),
        "munich_gp_collapses": gp_gate["n_collapse"],
        "munich_gp_collapse_sites": len(gp_collapse),
        "munich_gp_collapse_sites_passing": sum(r["certified"] == "True" for r in gp_collapse),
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
        "munich_gp_grgh_mask_kg": gp_masked,
        "munich_controller_replacement_share_reversed": (gp_masked - cert_grgh) / (gp_ev - cert_grgh),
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
        "munich_grgh_system_spearman": mun["prediction_gates"]["grg_h_v8"]["system_complete"]["spearman"],
        "munich_sim_gp_sys_kg": sim_gp["system_co2_delta_kg"],
        "munich_sim_gp_ci025_kg": sim_ci["system_co2_delta_kg"][0],
        "munich_sim_gp_ci975_kg": sim_ci["system_co2_delta_kg"][1],
        "munich_sim_gp_sum_isol_kg": sim_gp["sum_isolated_deltas_kg"],
        "munich_sim_gp_sum_isol_ci95_kg": sim_ci["sum_isolated_deltas_kg"],
        "munich_isol_grgh_minus_gp_kg": sim_grgh["sum_isolated_deltas_kg"] - sim_gp["sum_isolated_deltas_kg"],
        "munich_sim_grgh_minus_gp_kg": sim_grgh["system_co2_delta_kg"] - sim_gp["system_co2_delta_kg"],
        "munich_sim_gp_gap_kg": sim_gp["non_additivity_gap_kg"],
        "munich_sim_gp_gap_ci025_kg": sim_ci["non_additivity_gap_kg"][0],
        "munich_sim_gp_gap_ci975_kg": sim_ci["non_additivity_gap_kg"][1],
        "munich_sim_reversal_t": sim_gp["non_additivity_gap_kg"] / 1000.0,
        "munich_sim_grgh_sys_kg": sim_grgh["system_co2_delta_kg"],
        "munich_sim_cert_grgh_sys_kg": mun["simultaneous"]["grg_h_v8"]["certified_simultaneous"]["system_co2_delta_kg"],
        "bologna_gp_auroc": bol["prediction_gates"]["glidepath_ead_v8"]["catchment_complete"]["collapse_auroc"],
        "bologna_plain_red_auroc": bol["prediction_gates"]["pure_red_v8"]["catchment_complete"]["collapse_auroc"],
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
    mean_08, mean_10 = statistics.fmean(f_gp_08), statistics.fmean(f_gp_10)
    # Each run occurs once per horizon and transit factor. Select a single slice for counts.
    full_day = [r for r in s3a_rows if r["horizon"] == "full_day" and r["pt_g_pkm"] == "0"]
    mode_counts = Counter(r["coupling_mode"] for r in full_day)
    bins, final_quarter = set(), {}
    with (B3 / "stage3a_results/STAGE3A_15MIN_TRAJECTORIES.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r["pt_g_pkm"] != "0":
                continue
            bins.add(r["bin_15m"])
            if (r["coupling_mode"] == "two_way_closed_loop" and r["strategy"] == "glidepath_ead_v8"
                    and r["behavior"] == "F" and int(r["bin_15m"]) == s3a["clearance_bins"][-1]):
                final_quarter[r["seed"]] = float(r["delta_micro_cordon_co2_kg"])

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
    base_failures = [r for r in req_loops if r["base_cleared"] is False]

    def scaled_base_events(group, warmup=False):
        # Records are aggregated over coupling passes. Count the paired fields only once.
        prefix = "warmup_" if warmup else ""
        entries = [r[f"base_{prefix}safety_events"] for r in group]
        if any(e[prefix + "collisions_total"] != e[prefix + "teleports_total"] for e in entries):
            raise ValueError("Scaled-baseline collision and teleport counts differ")
        return sum(e[prefix + "teleports_total"] for e in entries)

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
    if not (f_gp_seed_map_08.keys() == f_gp_seed_map_10.keys() == final_quarter.keys()):
        raise ValueError("GlidePath fixed-route intervals do not cover the same seeds")
    post_08_shares = [(total - f_gp_seed_map_08[seed]) / total for seed, total in f_gp_seed_map_10.items()]
    f_safety = {(r["strategy"], str(r["seed"])): r["sumo_safety_ok"] for r in s3a["service"]
                if r["coupling_mode"] == "two_way_closed_loop" and r["behavior"] == "F"}
    clean_seeds = [s for s in f_gp_seed_map_10 if f_safety["glidepath_ead_v8", s] and f_safety["no_eco", s]]
    clean_total = sum(f_gp_seed_map_10[s] for s in clean_seeds)
    clean_late = clean_total - sum(f_gp_seed_map_08[s] for s in clean_seeds)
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
        "f_gp_clean_seeds": [int(s) for s in clean_seeds],
        "f_gp_clean_total_kg": clean_total,
        "f_gp_clean_post_08_kg": clean_late,
        "f_gp_clean_post_08_share": clean_late / clean_total,
        "f_gp_final_15min_mean_kg": statistics.fmean(final_quarter.values()),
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
        "scaled_base_all_scored": scaled_base_events(req_loops),
        "scaled_base_all_warmup": scaled_base_events(req_loops, warmup=True),
        "scaled_base_failures": len(base_failures),
        "scaled_base_failures_scored": scaled_base_events(base_failures),
        "scaled_base_failures_warmup": scaled_base_events(base_failures, warmup=True),
        "grgh_closed_loop_converged": len(grgh_conv),
        "grgh_closed_loop_required": len(grgh_req),
        "grgh_r_cleared": len(grgh_r_cleared),
        "grgh_r_converged": sum(r["converged_strict"] for r in grgh_r),
        "grgh_r_converged_safe": sum(r["converged_strict"] and r["sumo_safety_ok"] and r["base_safety_ok"]
                                     for r in grgh_r),
        "grgh_r_total": len(grgh_r),
        "raw_exceeds_limit_36": sum(1 for r in fd_36 if r["raw_exceeds_sham_limit"] == "True"),
        "raw_exceeds_max_abs_36": sum(1 for r in fd_36 if r["raw_exceeds_max_abs_sham"] == "True"),
        "eligible_decisions_36": sum(r["sham_comparison_eligible"] == "True" for r in fd_36),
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

    def cum2050(arm, grid="APS_announced", ev="central_ev", boundary="catchment"):
        r, = (x for x in pws if x["boundary"] == boundary and x["strategy"] == arm
              and x["grid"] == grid and x["ev"] == ev and x["year"] == "2050")
        return {
            "cum_kt": float(r["cumulative_mt"]) * 1000.0,
            "ci025_kt": float(r["cumulative_ci025_mt"]) * 1000.0,
            "ci975_kt": float(r["cumulative_ci975_mt"]) * 1000.0,
            "grid_gwh_2050": float(r["grid_twh"]) * 1000.0,
        }

    system = s4["system_boundary_sensitivity"]
    scenarios = {}
    for c in system["paired_contrasts"]:
        if c["treatment"] != "grg_h_v8" or c["comparator"] != "glidepath_ead_v8":
            continue
        grid, ev = c["grid"], c["ev"]
        glide = cum2050(c["comparator"], grid, ev, boundary="system")
        guard = cum2050(c["treatment"], grid, ev, boundary="system")
        delta = c["delta_cumulative_2050_mt"] * 1000
        if not math.isclose(delta, guard["cum_kt"] - glide["cum_kt"]):
            raise ValueError(f"System pathway and paired contrast disagree for {grid}, {ev}")
        scenarios.setdefault(grid, {})[ev] = dict(
            glidepath=glide, grgh=guard, grgh_minus_glidepath_kt=delta,
            ci025_kt=1000 * c["ci025_mt"], ci975_kt=1000 * c["ci975_mt"],
            prob_fav=c["prob_favorable"], favorable=c["favorable_point_and_ci"],
        )
    system_pairs = [scenarios[grid][ev] for grid in s4["parameters"]["world_g_co2_kwh"]
                    for ev in s4["parameters"]["bev_fraction"]]
    system_points = [c["grgh_minus_glidepath_kt"] for c in system_pairs]
    pc_aps = next(c for c in s4["paired_contrasts"] if c["treatment"] == "grg_h_v8" and c["grid"] == "APS_announced" and c["ev"] == "central_ev")
    grgh_probs = [c["prob_favorable"] for c in s4["paired_contrasts"] if c["treatment"] == "grg_h_v8"]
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
        "grgh_minus_glidepath_prob_fav_min": min(grgh_probs),
        "grgh_minus_glidepath_prob_fav_max": max(grgh_probs),
        "grgh_minus_glidepath_fav_scenarios": n_fav,
        "system_boundary_sensitivity": {
            "scenarios": scenarios,
            "n_scenarios": len(system_pairs),
            "fav_scenarios": sum(c["favorable"] for c in system_pairs),
            "point_range_kt": [min(system_points), max(system_points)],
            "endpoint_runs": system["endpoint_runs"],
            "n_draws": system["n_draws"],
            "seed": system["seed"],
        },
        "grgh_stable_ice_g_km": s4["effects"]["grg_h_v8"]["stable"]["ice_g_km"],
        "grgh_stable_ice_passenger_g_km": s4["effects"]["grg_h_v8"]["stable"]["ice_pc_g_km"],
        "grgh_stable_ice_non_passenger_g_km": s4["effects"]["grg_h_v8"]["stable"]["ice_nonpc_g_km"],
        "hamburg_threshold_2s_or": h_panel["threshold_ge_2s_controller_day"]["odds_ratio"],
        "hamburg_bin_2_3s_or": h_panel["nonlinear_bins_0_10s"]["bins"]["[2,3)"]["odds_ratio"],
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
