#!/usr/bin/env python3
"""Build the standalone SI tables from the ledgers and build_canonical_metrics.py output."""
from __future__ import annotations

import csv
import json
import statistics
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
B3 = ROOT / "workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution"
OUT = Path(__file__).resolve().parent / "SI_TABLES_GENERATED.md"

ARM_LABELS = {
    "no_eco": "Untreated baseline",
    "grg_h_v8": "GRG-H (hysteresis-guarded red gliding)",
    "grg_v8": "GRG (unlatched guarded red gliding)",
    "pure_red_storage_v8": "Solid-red gliding + storage guard",
    "pure_red_v8": "Solid-red gliding (plain)",
    "pure_red_v7": "Solid-red gliding (legacy)",
    "grg_withholding_v8": "Random withholding (calibrated to GRG)",
    "glosa_std_v8": "SPaT-GLOSA (standard)",
    "glosa_di_v7": "SPaT-GLOSA (DI, legacy)",
    "glosa_di_v8": "SPaT-GLOSA (DI, updated)",
    "glidepath_ead_v8": "GlidePath-inspired EAD",
    "glidepath_di_v7": "GlidePath (DI, legacy)",
    "glidepath_di_v8": "GlidePath (DI, updated)",
    "queue_ead_v8": "Queue-EAD (standard)",
    "queue_di_v7": "Queue-EAD (DI, legacy)",
    "queue_di_v8": "Queue-EAD (DI, updated)",
    "eco_mpc_v8": "Eco-MPC (nonlinear)",
    "eco_mpc_di_v7": "Eco-MPC (DI, legacy)",
    "eco_mpc_di_v8": "Eco-MPC (DI, updated)",
    "tvn_id1_sham": "Duplicate-identity sham",
}

SITE_LABELS = {
    "berlin_mitte_c01": "Berlin Mitte 1 (adverse)",
    "berlin_sat_c02": "Berlin Arterial 2 (adverse)",
    "berlin_mitte_c02": "Berlin Mitte 2 (adverse)",
    "berlin_sat_c04": "Berlin Arterial 4 (comparison)",
    "berlin_sat_c06": "Berlin Arterial 6 (comparison)",
    "berlin_sat_c03": "Berlin Arterial 3 (comparison)",
}

GRID_LABELS = {
    "STEPS_baseline": "STEPS",
    "APS_announced": "APS",
    "NZE_rapid_decarb": "NZE",
}

EV_LABELS = {
    "low_ev": "Low EV",
    "central_ev": "Central EV",
    "rapid_ev": "Rapid EV",
}


def rjson(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def rcsv(p: Path):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def fmt(val, dec=1, plus=True):
    if val is None:
        return "—"
    v = float(val)
    if abs(v) < 0.5 * (10 ** (-dec)):
        v = 0.0
    sign = "+" if (plus and v > 0) else ""
    s = f"{sign}{v:,.{dec}f}"
    return s.replace("-", "−")


def interval(bounds, dec=1):
    lo, hi = bounds
    return f"[{fmt(lo, dec)}, {fmt(hi, dec)}]"


def build_table1(counts, protocol) -> str:
    s1b = rjson(B3 / "STAGE1B_V4_FINAL_1235_SUMMARY.json")
    adv = s1b["pooled_empirical_advisory_rate"]
    rows = sorted(
        s1b["pairwise"].items(),
        key=lambda kv: kv[1]["no_eco"]["catchment_complete"]["equal_corridor_mean"],
    )
    n = counts["n_runs"]
    n_active = counts["n_active_arms"]
    n_base = counts["n_arms"] - n_active
    tail = protocol["adverse_tail_kg"]
    lines = [
        "### Supplementary Table 1 | Berlin arterial benchmark relative to untreated traffic",
        "",
        f"{n_active} active controllers + {n_base} untreated baseline "
        f"({counts['n_pairs_total']:,} paired comparisons across {n:,} runs). "
        f"The design crossed {counts['n_corridors']} Berlin catchments with {counts['n_seeds']} seeds. "
        f"At {protocol['reconciliation_tol_pct']:g}% tolerance, {counts['v2_joint_pass']:,}/{n:,} runs "
        f"passed both fixed and clearance windows under corrected active-boundary reconciliation, "
        f"versus {counts['v1_joint_pass']:,}/{n:,} jointly under original reconciliation "
        f"({counts['v1_fixed_pass']:,} fixed, {counts['v1_clearance_pass']:,} clearance). "
        "Contrasts through the follow-up cap weight catchments equally. "
        f"{counts['n_unfinished_runs']:,} runs retained unfinished demand at the cap.",
        "",
        "CO₂ changes are in kg. Intervals resample corridors with all seeds. The median, worst pair and tails "
        "refer to catchment emissions. The CDR ratio averages paired treatment-to-control completion ratios. "
        "Advisory rates count commands per eligible red-phase vehicle step. DI denotes discharge-invariant. "
        "GlidePath denotes the GlidePath-inspired implementation.",
        "",
        f"| Control strategy | Catchment mean | Catchment 95% CI | Median | System mean | System 95% CI | Worst pair | Tails >{tail:g} | Mean CDR ratio | Advisory rate (%) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for arm, pw in rows:
        nb = pw["no_eco"]
        cc = nb["catchment_complete"]
        sc = nb["system_complete"]
        lines.append(
            f"| {ARM_LABELS.get(arm, arm)} | {fmt(cc['equal_corridor_mean'], 1)} | "
            f"{interval(cc['mean_ci95'])} | {fmt(cc['equal_corridor_median'])} | "
            f"{fmt(sc['equal_corridor_mean'])} | {interval(sc['mean_ci95'])} | {fmt(nb['max_paired_delta_kg'])} | "
            f"{nb['adverse_tails_gt_150kg']}/{nb['n_pairs']} | {nb['mean_cdr_ratio']:.4f} | "
            f"{100.0 * adv[arm]:.2f} |"
        )
    lines.extend([
        "",
        f"GlidePath-inspired EAD reduced mean catchment CO₂ in {counts['gp_negative_catch_corridors']}/{counts['n_corridors']} corridors. "
        f"Omitting Mitte 1 changed the means to {fmt(counts['gp_without_mitte1_catch_kg'])} kg in the catchment "
        f"and {fmt(counts['gp_without_mitte1_sys_kg'])} kg system-wide.",
    ])
    return "\n".join(lines)


def build_table2(counts) -> str:
    s1c = rjson(B3 / "stage1c_results/STAGE1C_CAUSAL_SUMMARY.json")
    adverse = s1c["per_stratum"]["adverse_3"]
    overall = s1c["overall"]
    n_adv, n_sites = adverse["n_sites"], overall["n_sites"]
    timing = counts["finite_timing"]
    arterial = timing["berlin_sat_c02"]
    labels = {
        **SITE_LABELS,
        "adverse_3": f"**Adverse {n_adv}-site mean**",
        "overall": f"**All {n_sites}-site mean**",
    }
    lines = [
        "### Supplementary Table 2 | Signal timing, finite storage and car-following sensitivity",
        "",
        f"Paired catchment CO₂ changes with GlidePath-inspired EAD across {n_sites} Berlin sites "
        f"({overall['n_pairs']} site–seed pairs). The {counts['n_runs']} runs comprise "
        f"{counts['n_factorial_cells']} factorial and intervention runs plus {counts['n_idm_runs']} "
        "Intelligent Driver Model (IDM) runs. Group means weight sites equally.",
        "",
        "**Part A — Physical finite-storage signal-timing contrasts**",
        "",
        "Each Δ compares advice with untreated traffic under native actuated timing or replay of the untreated signal sequence. "
        "Both retain finite road storage.",
        "",
        "| Catchment / stratum | Native Δ (kg) | Replay Δ (kg) | Native − Replay (kg) |",
        "|---|---:|---:|---:|",
    ]
    for key, label in labels.items():
        t = timing[key]
        lines.append(
            f"| {label} | {fmt(t['native_kg'])} | {fmt(t['replay_kg'])} | {fmt(t['native_minus_replay_kg'])} |"
        )
    lines.extend([
        "",
        f"At Arterial 2 the median native minus replay contrast was {fmt(arterial['median_kg'])} kg. "
        f"Only {arterial['n_positive']}/{arterial['n_pairs']} seed contrasts were positive.",
        "",
        "**Part B — Diagnostic decomposition with an absorbing reservoir**",
        "",
        "The reservoir removes overflow vehicles and truncates their trajectories. "
        "The finite-storage timing contrast in Part A equals the signal term plus the interaction.",
        "",
        "| Catchment / stratum | Native Δ (kg) | Replay, reservoir (kg) | Signal term (kg) | Storage term (kg) | Signal × storage (kg) | Signal precedes queue |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    groups = {**s1c["per_site"], "adverse_3": adverse, "overall": overall}
    for key, label in labels.items():
        d = groups[key]
        m = d["metrics"]["catchment_complete_co2_kg"]
        tc = d["temporal_counts"]
        lines.append(
            f"| {label} | {fmt(m['total_adverse_effect'], 1)} | "
            f"{fmt(m['direct_smoothing_only'], 1)} | {fmt(m['signal_feedback_marginal'], 1)} | "
            f"{fmt(m['storage_spillback_marginal'], 1)} | {fmt(m['signal_x_storage_interaction'], 1)} | "
            f"{tc['precedence_signal_before_queue']}/{d['n_pairs']} |"
        )
    lines.extend([
        "",
        "**Part C — Single-cycle interventions and car-following sensitivity**",
        "",
        f"| Counterfactual / car-following test | Metric | Adverse {n_adv} sites | All {n_sites} sites / eligible set |",
        "|---|---|---:|---:|",
    ])
    mechanisms = adverse["rescue_gate"]["mechanisms"]
    rg = s1c["rescue_gate"]["mechanisms"]["signal_gap_out"]
    rg_adv = mechanisms["signal_gap_out"]
    removal_adv = mechanisms["single_cycle_removal"]
    ov_q = overall["metrics"]["queue_veh_s"]
    adv_c = adverse["metrics"]["catchment_complete_co2_kg"]
    adv_q = adverse["metrics"]["queue_veh_s"]
    lines.append(
        f"| Extend green, eligible pairs | Queue rescue (%) | "
        f"{fmt(100 * rg_adv['rho_m'], 1, False)} (n={rg_adv['eligible_count']}) | "
        f"{fmt(100 * rg['rho_m'], 1, False)} [95% CI {fmt(100 * rg['paired_bootstrap_ci95'][0], 1, False)}, {fmt(100 * rg['paired_bootstrap_ci95'][1], 1, False)}] (n={rg['eligible_count']}) |"
    )
    lines.append(
        f"| Sham intervention (identical in {counts['sham_identical_pairs']}/{overall['n_pairs']} pairs) | Conditional queue rescue (%) | "
        f"{fmt(100 * rg_adv['rho_sham'], 1, False)} | {fmt(100 * rg['rho_sham'], 1, False)} |"
    )
    lines.append(
        f"| Extend green, unrestricted equal-site | Queue rescue (%) | "
        f"{fmt(100 * adv_q['phase_extension_rescue_fraction'], 1)} | {fmt(100 * ov_q['phase_extension_rescue_fraction'], 1)} |"
    )
    lines.append(
        "| Extend green, unrestricted pooled | Queue rescue (%) | "
        f"{fmt(100 * counts['unrestricted_pooled_phase_ext_rescue_adverse'])} (n={adverse['n_pairs']}) | "
        f"{fmt(100 * counts['unrestricted_pooled_phase_ext_rescue'])} (n={overall['n_pairs']}) |"
    )
    lines.append(
        "| Inject one cycle of advice | Share of queue change (%) | "
        f"{fmt(100 * adv_q['single_cycle_injection_fraction'])} | {fmt(100 * ov_q['single_cycle_injection_fraction'])} |"
    )
    lines.append(
        "| Remove one cycle of advice, equal-site | CO₂ / queue rescue (%) | "
        f"{fmt(100 * adv_c['remove_cycle_rescue_fraction'], 1, False)} / {fmt(100 * adv_q['remove_cycle_rescue_fraction'], 1, False)} | "
        f"{fmt(100 * overall['metrics']['catchment_complete_co2_kg']['remove_cycle_rescue_fraction'], 1)} / {fmt(100 * ov_q['remove_cycle_rescue_fraction'], 1)} |"
    )
    lines.append(
        "| Remove one cycle of advice, strict eligibility | Queue rescue (%) | "
        f"{fmt(100 * removal_adv['rho_m'], 1, False)} (n={removal_adv['eligible_count']}) | "
        f"{fmt(100 * counts['strict_removal_rescue'], 1, False)} (n={counts['strict_removal_n_eligible']}) |"
    )
    lines.append(
        "| Attempt discharge-slot recovery | Eligible pairs | "
        f"n={mechanisms['discharge_slot']['eligible_count']} | n={counts['slot_recovery_n_eligible']} |"
    )
    for arm, v in overall["idm_vs_krauss"].items():
        adv = adverse["idm_vs_krauss"][arm]
        agree = sum(d["idm_vs_krauss"][arm]["same_sign"] for d in s1c["per_site"].values())
        lines.append(
            f"| {ARM_LABELS[arm]} | Krauss / IDM mean ΔCO₂ (kg) | "
            f"{fmt(adv['krauss_delta_kg'])} / {fmt(adv['idm_delta_kg'])}"
            f"{'' if adv['same_sign'] else ' (sign reversal)'} | "
            f"{fmt(v['krauss_delta_kg'])} / {fmt(v['idm_delta_kg'])} (signs agree at {agree}/{n_sites} sites) |"
        )
    lines.extend([
        "",
        f"Among eligible pairs, extending green saved {counts['cond_phase_ext_pooled_num']:,.0f} vehicle-seconds "
        f"over {counts['cond_phase_ext_pooled_den']:,.1f} excess vehicle-seconds. "
        f"Mitte 1 contributed {100 * counts['mitte1_eligible_den_share']:.2f}% of the denominator. "
        f"Queue time decreased in {counts['cond_phase_ext_n_improved']}/{rg['eligible_count']} eligible pairs. "
        "Eligibility requires excess queuing, event precedence, matching prior trajectories and restoration of the targeted event. "
        f"The sham matched the prior trajectory in {sum(r['sham_matched'] for r in rg['eligible_pairs'])}/{rg['eligible_count']} eligible pairs. "
        "Unrestricted estimates include all pairs. Equal-site estimates divide site-averaged changes, "
        "whereas pooled estimates divide sums across pairs.",
    ])
    return "\n".join(lines)


def build_table3(counts) -> str:
    base = B3 / "stage2ab_results"
    s2 = rjson(base / "stage2a_only_v4/STAGE2AB_PHASE_SUMMARY.json")
    h = s2["hysteresis"]
    untreated = counts["untreated_hysteresis"]
    slices = s2["boundary_gate"]["slices"]
    n_dz = sum(1 for sl in slices if sl.get("d_zero_CO2") is not None)
    n_analytical = sum(sl["d_crit_anal"] is not None for sl in slices)
    axes = Counter(sl["axis"] for sl in slices)
    lengths = sorted({int(sl["corridor_id"].split("_")[0].removeprefix("chain")) for sl in slices})
    demand, = {tuple(sl["demand"]) for sl in slices}
    seeds, = {sl["seeds"] for sl in slices}
    ramps = rcsv(base / "stage2a_only_v4/STAGE2A_HYSTERESIS.csv")
    n_cycles = len({r["cycle"] for r in ramps})
    parent = rjson(base / "STAGE2AB_PHASE_SUMMARY.json")
    excluded = [x for x in parent["boundary_gate"]["slices"] if x["axis"] == "berlin"]
    berlin = [r for r in rcsv(base / "STAGE2A_SURFACE_GRID.csv") if r["axis"] == "berlin"]
    invalid = sum(r["valid_pair"] == "False" for r in berlin)
    incidents = sum(bool(int(r["collisions"]) or int(r["teleports"])) for r in berlin)
    collapses = sum(r["collapse"] == "True" for r in berlin)
    lines = [
        "### Supplementary Table 3 | Synthetic one-dimensional chain surface and loading–unloading hysteresis summary",
        "",
        f"Synthetic arterial chains with {', '.join(map(str, lengths))} intersections used fixed or actuated timing. "
        f"Demand multiplier d ∈ [{demand[0]:.2f}, {demand[-1]:.2f}] (step {demand[1] - demand[0]:.2f}) "
        f"was evaluated at {len(demand)} levels with {seeds} seeds per level. "
        f"The {len(slices)} settings comprised {axes['baseline']} reference cases, {axes['penetration']} varying uptake "
        f"and {axes['epsilon']} varying headway.",
        "",
        "| Diagnostic quantity | Value | 95% CI / test statistic | Interpretation |",
        "|---|---:|---|---|",
        f"| Synthetic surface simulations | {s2['surface_runs']:,} | {len(slices)} slices | Penetration and headway varied separately |",
        f"| Minimum analytical load at d = {counts['min_demand']:.2f} | {counts['min_load']:.3f} | — | The tested range bracketed analytical onset in {n_analytical}/{len(slices)} settings |",
        f"| Supported service-collapse onset | {s2['boundary_gate']['supported']}/{len(slices)} | — | No onset boundary identified in the tested range |",
        f"| Interpolated CO₂ sign reversal | {n_dz}/{len(slices)} | {counts['n_neg_to_pos']} negative to positive, {counts['n_pos_to_neg']} positive to negative | First crossing as demand increases |",
        f"| Hysteresis ramp simulations | {h['runs']} | {h['seeds']} paired seeds | {n_cycles} cycles per ramp, free or pre-congested initial conditions |",
    ]
    for label, sample in (("All strategies", h), ("Untreated only", untreated)):
        for variable, metric in (("Queue (vehicles)", "queue"), ("CO₂ (kg)", "co2_kg")):
            v = sample[metric]
            lines.append(
                f"| {variable}, {label.lower()} | {fmt(v['mean'], 2)} | {interval(v['ci95'], 2)}, "
                f"Wilcoxon p = {v['p']:.4f} | Unloading minus loading per cycle ({sample['runs']} ramps) |"
            )
    lines.extend([
        f"| Post-unload recovery (%) | {100 * h['recovery_fraction']:.1f} | {round(h['runs'] * h['recovery_fraction'])}/{h['runs']} ramps | "
        "Final three-cycle mean queue at or below the maximum over the first three free-start cycles |",
        "",
        f"The analysis excluded {len(excluded)} Berlin surface slices ({len(berlin)} runs, {invalid} invalid pairs). "
        f"Among these runs, {incidents} recorded collisions or teleports and {collapses} met the collapse criterion.",
    ])
    return "\n".join(lines)


def build_table4(counts) -> str:
    mun = rjson(B3 / "stage2c_results/STAGE2C_MUNICH_SUMMARY.json")
    bol = rjson(B3 / "stage2c_results/STAGE2C_BOLOGNA_SUMMARY.json")
    n_sites = counts["munich_n_sites"]
    runs = counts["runs_by_phase"]
    total = runs["total"]
    strategies = {
        "glidepath_ead_v8": "GlidePath",
        "pure_red_v8": "Plain red",
        "grg_v8": "GRG",
        "grg_h_v8": "GRG-H",
    }
    outcomes = {"catchment_complete": "Catchment", "system_complete": "System"}
    lines = [
        "### Supplementary Table 4 | Prospective transfer to Munich and Bologna",
        "",
        "**Part A — Prediction of catchment and system CO₂ changes and service collapse**",
        "",
        f"Before prediction, {total['pre_lock']} untreated runs characterized {n_sites} actuated Munich sites "
        f"({runs['munich']['pre_lock']} runs) and {counts['bologna_n_sites']} fixed-time Bologna sites "
        f"({runs['bologna']['pre_lock']} runs). The subsequent {total['post_seal']} runs "
        f"({runs['munich']['post_seal']} Munich, {runs['bologna']['post_seal']} Bologna) comprised "
        f"{total['active']} treatments and {total['controls']} matched controls. "
        f"Bologna had {bol['static_negative_control']['actuated_gap_out_events']} actuated gap-outs.",
        "",
        "Mean absolute errors (MAE, kg) and Spearman correlations compare site means. "
        "The physical model uses ridge regression on four traffic indicators and their maximum. "
        "The benchmarks predict zero change or use only untreated service load. "
        "A separate logistic model predicts collapse. The same site–seed counts and AUROC apply to both CO₂ outcomes. "
        f"Collapse requires storage occupancy ≥{counts['collapse_storage_pct']:g}% on the same lane for "
        f"{counts['collapse_cycles']} consecutive cycles or a completed demand ratio below "
        f"{counts['collapse_cdr']:g} with residual backlog.",
        "",
        "| City | Strategy | Outcome | Physical MAE | Zero MAE | Scalar MAE | Spearman | Collapse AUROC | Collapses |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    tests = []
    for city in (mun, bol):
        for arm, label in strategies.items():
            for target, outcome in outcomes.items():
                c = city["prediction_gates"][arm][target]
                tests.append(c)
                n = c["n_collapse"] + c["n_non_collapse"]
                auc = c["collapse_auroc"]
                auc_text = "—" if auc == "insufficient_events_not_identified" else f"{auc:.3f}"
                lines.append(
                    f"| {city['city'].title()} | {label} | {outcome} | {c['mae_kg']:,.1f} | {c['mae_zero_kg']:,.1f} | "
                    f"{c['mae_scalar_kg']:,.1f} | {fmt(c['spearman'], 3)} | {auc_text} | {c['n_collapse']}/{n} |"
                )
    if any(c["supported_clusters"] != 1 or c["overlap_cluster_bootstrap"]["spearman_ci95"] != [None, None]
           for c in tests):
        raise ValueError("Overlap clusters changed. Report rank intervals for the supported tests.")
    higher = sum(c["mae_kg"] > max(c["mae_zero_kg"], c["mae_scalar_kg"]) for c in tests)
    lines.extend([
        "",
        f"Physical MAE exceeded both benchmarks in {higher}/{len(tests)} tests. "
        "Each city formed a single connected cluster of overlapping catchments, so overlap-cluster rank "
        "confidence intervals were unavailable. Dashes indicate insufficient events for AUROC. "
        f"Of Munich sites with at least one GlidePath collapse, {counts['munich_gp_collapse_sites_passing']}/"
        f"{counts['munich_gp_collapse_sites']} passed the GlidePath screen.",
        "",
        f"**Part B — Munich system CO₂, isolated versus simultaneous deployment across {n_sites} corridors**",
        "",
        f"The regime screen requires model support, a one-sided 95% upper bound below {counts['r_star_threshold']:.1f} "
        f"and an untreated completed demand ratio of at least {counts['min_cdr_threshold']:.2f} in every seed. "
        "Coverage uses untreated vehicle-kilometres travelled (VKT) on eligible approach edges. "
        "Inactive sites contribute zero to isolated totals and equal-site means. The signed non-additivity gap "
        f"is the simultaneous total minus the sum of isolated changes. Changes are in kg. "
        f"Intervals use {counts['munich_n_seeds']} paired seeds.",
        "",
        "| Deployment policy | Active sites | Covered VKT (%) | Isolated mean | Isolated sum [95% CI] | Simultaneous total [95% CI] | Signed gap [95% CI] |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    policies = [
        ("GlidePath (all sites)", "glidepath_ead_v8_everywhere", "glidepath_ead_v8", "unconditional_all"),
        ("Plain red (all sites)", "pure_red_v8_everywhere", "pure_red_v8", "unconditional_all"),
        ("GRG (all sites)", "grg_v8_everywhere", "grg_v8", "unconditional_all"),
        ("GRG-H (all sites)", "grg_h_v8_everywhere", "grg_h_v8", "unconditional_all"),
        ("GRG-H (regime screen)", "certified_grg_h_v8", "grg_h_v8", "certified_simultaneous"),
        ("GRG-H (random mask)", "random_withheld_grg_h_v8", "grg_h_v8", "random_withheld_simultaneous"),
        ("GRG-H (scalar saturation mask)", "scalar_certified_grg_h_v8", "grg_h_v8", "scalar_certified_simultaneous"),
    ]
    def estimates(sim):
        return " | ".join(
            f"{fmt(sim[k])} {interval(sim['paired_seed_ci95'][k])}"
            for k in ("sum_isolated_deltas_kg", "system_co2_delta_kg", "non_additivity_gap_kg")
        )

    for label, pkey, arm, mode in policies:
        p = mun["policies"][pkey]
        sim = mun["simultaneous"][arm][mode]
        lines.append(
            f"| {label} | {p['n_deployed']}/{p['n_eligible']} | {100 * p['covered_vkt_share']:.1f} | "
            f"{fmt(p['system_co2_delta_kg'])} | {estimates(sim)} |"
        )
    lines.extend([
        "",
        f"Across all sites, GRG-H − GlidePath was {fmt(counts['munich_isol_grgh_minus_gp_kg'])} kg "
        f"for summed isolated changes and {fmt(counts['munich_sim_grgh_minus_gp_kg'])} kg "
        "for simultaneous deployment.",
        "",
        "**Additional screened comparisons in Fig. 6c**",
        "",
        "| Strategy | Active sites | Isolated sum [95% CI] | Simultaneous total [95% CI] | Signed gap [95% CI] |",
        "|---|---:|---:|---:|---:|",
    ])
    for arm, label in strategies.items():
        if arm != "grg_h_v8":
            sim = mun["simultaneous"][arm]["certified_simultaneous"]
            lines.append(f"| {label} | {sim['n_deployed']}/{n_sites} | {estimates(sim)} |")
    return "\n".join(lines)


def build_table5(counts) -> str:
    s3a = rjson(B3 / "stage3a_results/STAGE3A_CORDON_MATSIM_SUMMARY.json")
    rows = rcsv(B3 / "stage3a_results/STAGE3A_CROSS_SCALE_DECOMPOSITION.csv")
    modes = counts["mode_counts"]
    treatments = counts["two_way_treatment"]
    quarters = counts["full_day_quarter_hours"]
    hours = quarters / 4
    behaviors = ("F", "R", "A")
    limits = " / ".join(f"{counts['sham_24h_t'][b]['limit_t']:.1f}" for b in behaviors)
    lines = [
        "### Supplementary Table 5 | Hybrid metropolitan Berlin-Mitte cordon coupling, convergence and duplicate-identity sham calibration",
        "",
        f"{counts['n_runs']} total runs = {modes['two_way_closed_loop']} two-way closed-loop "
        f"({treatments} treatment + {counts['two_way_untreated']} untreated) + "
        f"{modes['feedback_disabled_ablation']} feedback-disabled + {modes['one_way_ablation']} one-way + "
        f"{modes['tvn_id1_sham']} sham. The table summarizes the {treatments} two-way treatment runs "
        "for fixed routes (F), rerouting (R) and departure-time and mode adaptation (A). "
        "Reported emissions changes use the unscaled untreated reference. Paired clearance under R and A "
        "uses a demand-matched untreated run. Parentheses give cleared pairs. Fixed routes require no convergence test.",
        "",
        f"The {hours:g}-h operational horizon ({quarters} quarter-hours, zero added transit factor) "
        f"yielded {counts['eligible_decisions_36']}/{treatments} eligible directional decisions. "
        "The decision limit is the largest absolute value among the sham observations and both endpoints "
        "of the 95% confidence interval for the sham mean. "
        f"The 24-h sensitivity limits were {limits} t (F / R / A), with "
        f"{counts['raw_exceeds_max_abs_24h_36']}/{treatments} raw changes exceeding observed sham maxima.",
        "",
        f"| Control arm | Behavior | Strictly converged | Treatment / pair cleared | 07:00–08:00 cordon ΔCO₂ (kg) | 07:00–10:00 cordon ΔCO₂ (kg) | {hours:g}-h hybrid ΔCO₂ (t) | Sham max abs / decision limit (t) |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for arm in s3a["strategies"]:
        for beh in behaviors:
            svcs = [s for s in s3a["service"] if s["coupling_mode"] == "two_way_closed_loop"
                    and s["strategy"] == arm and s["behavior"] == beh]
            n = len(svcs)
            n_conv = sum(s["converged_strict"] for s in svcs)
            n_tclr = sum(s["treatment_cleared"] for s in svcs)
            n_clr = sum(s["sumo_cleared"] for s in svcs)
            conv_str = f"{n_conv}/{n}" if any(s["convergence_required"] for s in svcs) else "N/A"
            group = [r for r in rows if r["coupling_mode"] == "two_way_closed_loop"
                     and r["strategy"] == arm and r["behavior"] == beh and r["pt_g_pkm"] == "0"]
            v08 = statistics.fmean(float(r["delta_micro_cordon_co2_kg"]) for r in group if r["horizon"] == "peak")
            v10 = statistics.fmean(float(r["delta_micro_cordon_co2_kg"]) for r in group if r["horizon"] == "peak_complete_clearance")
            vfd = statistics.fmean(float(r["delta_kg"]) for r in group if r["horizon"] == "full_day") / 1000
            sham = counts["sham_full_day_t"][beh]
            lines.append(
                f"| {ARM_LABELS[arm]} | {beh} | {conv_str} | {n_tclr}/{n} ({n_clr}/{n}) | "
                f"{fmt(v08)} | {fmt(v10)} | {fmt(vfd)} | {sham['max_abs_t']:.1f} / {sham['limit_t']:.1f} |"
            )
    lines.extend([
        "",
        f"Across {counts['closed_loop_required']} required R and A comparisons, demand-matched untreated runs "
        f"recorded {counts['scaled_base_all_scored']} scored and {counts['scaled_base_all_warmup']} warm-up "
        f"collision-triggered teleports. The subset of {counts['scaled_base_failures']} untreated runs that failed "
        f"to clear accounted for {counts['scaled_base_failures_scored']} scored and "
        f"{counts['scaled_base_failures_warmup']} warm-up records. Counts aggregate coupling passes. "
        f"In {counts['grgh_r_converged_safe']}/{counts['grgh_r_total']} GRG-H rerouting comparisons, "
        "the model converged strictly and both runs were free of recorded collisions and teleports.",
    ])
    return "\n".join(lines)


def build_table6(counts) -> str:
    base = B3 / "stage3b_berlin_clean_results"
    s3b = rjson(base / "STAGE3B_FLEET_AND_COMPLIANCE_SUMMARY.json")
    electrification = rcsv(base / "STAGE3B_ELECTRIFICATION_TABLE.csv")
    compliance = rcsv(base / "STAGE3B_COMPLIANCE_TABLE.csv")
    unfinished = [r for r in compliance if int(r["residual_unfinished_veh"])]
    residuals = ", ".join(
        f"{int(r['residual_unfinished_veh']):,} vehicles under {ARM_LABELS[r['strategy']].split(' (')[0]}"
        for r in unfinished
    )
    n_sites = len({r["corridor_id"] for r in electrification})
    n_cleared = counts["electrification_runs"] - counts["electrification_unfinished"]
    fleet_conditions = {
        (r["fleet_profile"], float(r["compliance"]), float(r["cmd_latency_s"]), float(r["speed_noise_std"]))
        for r in electrification
    }
    lines = [
        f"### Supplementary Table 6 | Passenger fleet electrification and human compliance in {n_sites} Berlin catchments",
        "",
        f"{counts['n_jobs']} = {counts['compliance_runs']} compliance + "
        f"{counts['electrification_runs']} electrification − {counts['overlap_runs']} shared runs. "
        f"{'All ' if n_cleared == counts['electrification_runs'] else ''}{n_cleared} electrification runs cleared. "
        f"{counts['compliance_unfinished']} compliance runs retained unfinished demand ({residuals}). "
        "Paired changes compare electrification runs with untreated traffic. Unsafe counts refer to the "
        "displayed electrification condition and the entire Berlin panel for that strategy, respectively.",
        "",
        "| Control arm | Passenger BEV share (%) | Mean ΔCO₂ (kg) | Mean change in net battery energy (kWh) | Mean ΔPM₁₀ (exhaust + non-exhaust) (g) | Mean ΔNOₓ (g) | Unsafe runs (condition / panel) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for arm in ("glidepath_ead_v8", "pure_red_v8", "grg_v8", "grg_h_v8"):
        safe_tot = s3b["safety_events_by_arm"][arm]["n_unsafe_runs"]
        fleet = [c for c in s3b["conditions"] if c["strategy"] == arm and (
            c["fleet_profile"], c["compliance"], c["cmd_latency_s"], c["speed_noise_std"]
        ) in fleet_conditions]
        for c in sorted(fleet, key=lambda x: x["bev_share"]):
            lines.append(
                f"| {ARM_LABELS[arm]} | {100 * c['bev_share']:.2f} | {fmt(c['mean_delta_co2_kg'])} | "
                f"{fmt(c['mean_delta_net_elec_kwh'], 2)} | {fmt(c['mean_delta_pm10_g'])} | "
                f"{fmt(c['mean_delta_nox_g'])} | {c['n_unsafe_pairs']} / {safe_tot} |"
            )
    if "censored_hold" in counts:
        other = counts["censored_hold"]
        lines.extend([
            "",
            f"The separate Berlin–Munich panel of {other['n_jobs']} runs was excluded because {other['ambiguous_pairs']} comparisons "
            f"were ambiguous. It included {other['glidepath_unsafe']} unsafe GlidePath EAD runs "
            f"and {other['pure_red_unsafe']} unsafe plain solid-red runs.",
        ])
    return "\n".join(lines)


def build_table7() -> str:
    s4 = rjson(B3 / "stage4_results/STAGE4_SUSTAINABILITY_LEDGER.json")
    pws = [r for r in rcsv(B3 / "stage4_results/STAGE4_2025_2050_PATHWAYS.csv")
           if r["boundary"] == "catchment"]
    years = sorted({int(r["year"]) for r in pws})
    span = f"{years[0]}–{years[-1]}"
    grids = s4["parameters"]["world_g_co2_kwh"]
    fleets = s4["parameters"]["bev_fraction"]

    def kilotonnes(r, keys):
        mean, lo, hi = [float(r[key]) * 1000.0 for key in keys]
        return f"{fmt(mean, 2)} {interval((lo, hi), 2)}"

    def cum(arm, grid, ev):
        r, = (x for x in pws if x["strategy"] == arm and x["grid"] == grid and x["ev"] == ev
              and int(x["year"]) == years[-1])
        return kilotonnes(r, ("cumulative_mt", "cumulative_ci025_mt", "cumulative_ci975_mt"))

    def paired(ledger, grid, ev):
        c, = (v for v in ledger["paired_contrasts"] if v["treatment"] == "grg_h_v8"
              and v["comparator"] == "glidepath_ead_v8" and v["grid"] == grid and v["ev"] == ev)
        change = kilotonnes(c, ("delta_cumulative_2050_mt", "ci025_mt", "ci975_mt"))
        return f"{change} | {100 * c['prob_favorable']:.2f}"

    lines = [
        f"### Supplementary Table 7 | Cumulative {span} operational emissions by accounting boundary",
        "",
        f"Cumulative changes in operational emissions (kt CO₂e) assume one billion untreated catchment vehicle-kilometres "
        f"in each of {len(years)} years. Estimates use {s4['n_draws']:,} hierarchical paired bootstrap draws across "
        f"{len(grids) * len(fleets)} combinations of EU grid intensities indexed to IEA WEO 2024 pathways "
        "and passenger electrification scenarios. Both boundaries use the same untreated catchment distance, "
        "exposure weights and paired draws. The system boundary includes traffic changes outside the catchment.",
        "",
        "Individual catchment estimates compare each strategy with untreated traffic. "
        "Paired contrasts are GRG-H − GlidePath. Favourable draws give a negative paired contrast. "
        "Brackets enclose 95% confidence intervals.",
        "",
        "| Grid | EV pathway | GlidePath catchment | GRG-H catchment | Paired catchment [95% CI] | Favourable (%) | Paired system [95% CI] | Favourable (%) |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for grid in grids:
        for ev in fleets:
            lines.append(
                f"| {GRID_LABELS[grid]} | {EV_LABELS[ev]} | {cum('glidepath_ead_v8', grid, ev)} | "
                f"{cum('grg_h_v8', grid, ev)} | {paired(s4, grid, ev)} | "
                f"{paired(s4['system_boundary_sensitivity'], grid, ev)} |"
            )
    return "\n".join(lines)


def build_table8() -> str:
    fs = rjson(B3 / "stage4_results/STAGE4_FASTSIM_VERIFICATION.json")
    cycle_labels = {
        "smooth_gliding": "Smooth red-phase gliding vs untreated stop-and-go",
        "congested_double_stop": "Congested double-stop vs untreated stop-and-go",
    }
    metric_labels = [
        ("ice_fuel_g", "ICE fuel burn (g)"),
        ("ice_co2_g", "ICE tailpipe CO₂ (g)"),
        ("bev_gross_wh", "BEV gross battery draw, incl. auxiliaries (Wh)"),
        ("bev_regen_wh", "BEV regenerative energy (Wh)"),
        ("bev_net_wh", "BEV net electrical energy (Wh)"),
    ]
    concordant = [comp[key]["sign_concordant"] for comp in fs["comparisons"] for key, _ in metric_labels]
    lines = [
        f"### Supplementary Table 8 | Independent vehicle powertrain cross-check (SUMO HBEFA4 versus NREL FASTSim {fs['fastsim_version']})",
        "",
        f"Paired drive-cycle energy and emissions contrasts on level synthetic arterial approaches "
        f"({sum(concordant)}/{len(concordant)} cycle-by-metric comparisons agreed in sign).",
        "",
        f"| Synthetic approach contrast | Powertrain metric | SUMO HBEFA4 Δ | NREL FASTSim {fs['fastsim_version']} Δ | Absolute spread | Sign concordant |",
        "|---|---|---:|---:|---:|:---:|",
    ]
    for comp in fs["comparisons"]:
        clab = cycle_labels.get(comp["cycle"], comp["cycle"])
        for mkey, mlab in metric_labels:
            m = comp[mkey]
            lines.append(
                f"| {clab} | {mlab} | {fmt(m['sumo_delta'], 2)} | {fmt(m['fastsim_delta'], 2)} | "
                f"{m['spread']:.2f} | {'Yes' if m['sign_concordant'] else 'No'} |"
            )
    return "\n".join(lines)


def build_table9(m) -> str:
    s4 = rjson(B3 / "stage4_results/STAGE4_SUSTAINABILITY_LEDGER.json")
    days = sorted(date.fromisoformat(d) for d in m["hamburg_dates"])
    weekend = sum(d.weekday() >= 5 for d in days)
    weekday = m["hamburg_weekday"]
    lines = [
        "### Supplementary Table 9 | Empirical observations and arterial pressure indicators",
        "",
        f"Hamburg observations in {days[0].year} cover {len(days)} consecutive winter mornings "
        f"({days[0].day}–{days[-1].day} Dec, incl. {weekend} weekend days). "
        "Discrete-time logistic regressions estimate the association between observed green endings "
        "and elapsed time since positive detector occupancy. Intercepts vary by movement, elapsed green "
        "second, program and transit request. Linear coefficients are per second.",
        "",
        "| Hamburg sample | Exposure and clustering | Observations | Estimate |",
        "|---|---|---|---|",
        f"| All mornings | Linear, movement-day | {m['hamburg_risk_s']:,} risk-seconds "
        f"({m['hamburg_events']:,} endings, {m['hamburg_informative']:,} informative observations) | "
        f"β = {fmt(m['hamburg_beta'], 6)} (SE {m['hamburg_se']:.6f}), p = {m['hamburg_p']:.4f} |",
        f"| All mornings | Linear, controller-day | {m['hamburg_controller_day_clusters']} clusters | "
        f"p = {m['hamburg_controller_day_p']:.4f} |",
        f"| Delayed reports excluded | Linear, controller-day | {m['hamburg_no_delayed_risk_s']:,} risk-seconds | "
        f"p = {m['hamburg_no_delayed_p']:.4f} |",
        f"| {weekday['n_days']}-weekday refit | Linear, movement-day | {weekday['n_risk']:,} risk-seconds "
        f"({weekday['n_events']:,} endings, {weekday['n_clusters']} clusters) | "
        f"β = {fmt(weekday['beta'], 6)} (SE {weekday['se']:.6f}), p = {weekday['p']:.4f} |",
    ]
    for label, risk, model in (
        ("All mornings", m["hamburg_risk_s"], m["hamburg_threshold_3s"]),
        ("Delayed reports excluded", m["hamburg_no_delayed_risk_s"], m["hamburg_no_delayed_threshold_3s"]),
    ):
        lo, hi = model["ci95"]
        p = model["p"]
        if p < 0.0001:
            mantissa, exponent = f"{p:.1e}".split("e")
            power = str(int(exponent)).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))
            p_str = f"{mantissa}×10{power}"
        else:
            p_str = f"{p:.4f}"
        lines.append(
            f"| {label} | ≥3 s detector threshold, controller-day | {risk:,} risk-seconds | "
            f"OR = {model['odds_ratio']:.2f} [95% CI {lo:.2f}, {hi:.2f}], p = {p_str} |"
        )

    lines.extend([
        "",
        f"NGSIM (Lankershim and Peachtree) yielded {m['ngsim_n_verified']}/{m['ngsim_n_rows']} audited classifications "
        f"and {m['ngsim_eligible_clean']} eligible clean crossings ({m['ngsim_startup']} startup, "
        f"{m['ngsim_saturated']} saturated), with {m['ngsim_eligible_headways']} eligible headways. "
        f"Overlapping flags included {m['ngsim_lane_change']} lane-change, "
        f"{m['ngsim_blocked']} blocked and {m['ngsim_censored']} censored observations.",
        "",
        "The flow ratio uses peak-hour q90 (07:00–08:59 local time) divided by all-hour q99.5 for each unit. "
        f"Of {m['nyc_units']} usable New York City units, {m['nyc_one_hour_units']} had only one observed hour each. "
        "Paris uses arc occupancy.",
        "",
        "| City | High-pressure definition | Observed units | High-pressure share |",
        "|---|---|---|---:|",
    ])
    for key, vertex in s4["exposure_vertices"].items():
        city = key.replace("nyc/", "New York City — ") if key.startswith("nyc/") else key.title()
        if key == "paris":
            criterion = vertex["basis"].replace(">=", "≥").capitalize()
            units = f"{m['paris_high_pressure']}/{m['paris_arcs']:,} high-pressure arcs"
        else:
            criterion = "Flow ratio ≥ " + vertex["basis"].split(">= ")[1]
            kind = "directional units" if key.startswith("nyc/") else "inductive loops"
            units = f"{vertex['n']} {kind}"
        lines.append(f"| {city} | {criterion} | {units} | {100 * vertex['omega_obs']:.1f}% |")
    return "\n".join(lines)


def build_table10() -> str:
    # Controller definitions: _base_eco_target in stage10_v7_rebirth and
    # _literature_command, _CheckedMPC, compute_grg_command and _MovementLatch
    # in stage11_v8_route_d/v8_1_controllers_and_qualification.py.
    lines = [
        "### Supplementary Table 10 | Implemented speed advisories and their published counterparts",
        "",
        "All strategies use vehicle speed, the speed limit, distance to the stop line and movement-specific "
        "signal phase and timing (SPaT). Fixed-time predictions follow the signal programme. Actuated predictions "
        "use the current switch estimate and phase duration limits to estimate the earliest green window.",
        "",
        "| Family | Additional inputs | Signal prediction | Longitudinal control | Relation to published prototype |",
        "|---|---|---|---|---|",
        "| SPaT-GLOSA | Leader gap and speed | Check whether the current green is reachable, then target the next green if needed | Divide distance by time to arrival, with bounded slowing and a coasting rule | [Katsaros et al.](https://doi.org/10.1109/IWCMC.2011.5982524) assess the phase at arrival, including acceleration on yellow. Here advice is confined to red and green. |",
        "| GlidePath-inspired EAD | Leader gap and speed | Target an attainable green or the next opening | Update the speed target each step with bounded slowing and fixed acceleration increments | [Altan et al.](https://doi.org/10.1109/TIV.2017.2767289) construct jerk-limited trigonometric and linear profiles. The implementation approximates that motion with local speed updates. |",
        "| Queue-EAD | Same-lane queue count, leader gap and speed | Allow for start-up and queue discharge at green | Divide distance to the estimated queue tail by time to its release, with bounded slowing | [Yang et al.](https://doi.org/10.1109/TITS.2016.2613740) predict a queue wave and optimise fuel use. Here fixed vehicle spacing and headway translate the observed queue into a target. |",
        "| Nonlinear Eco-MPC | Leader gap and speed, acceleration limits | Green timing sets a speed reference or a stopping constraint | Sequential quadratic programming balances fuel per distance, speed, acceleration and following gap | [Kamal et al.](https://doi.org/10.1109/TCST.2012.2198478) model driving torque and predict leader motion. Here acceleration is bounded and the leader retains its current speed in the forecast. |",
        "| GRG | Queue count, nearby traffic, detector timing and lane storage | On red, add start-up loss and discharge headways to time until green | Reduce speed towards the first available slot, subject to braking and traffic constraints | This study adds storage, discharge and detector checks to red-phase gliding. |",
        "| GRG-H | GRG inputs plus residual queues and storage history | Same red-phase slot estimate as GRG | Withhold GRG advice after a residual queue or storage shortfall | This study adds movement-level memory. Advice resumes after successive cycles with spare storage and no residual queue. |",
    ]
    return "\n".join(lines)


def main() -> None:
    metrics = rjson(OUT.with_name("CANONICAL_MANUSCRIPT_METRICS.json"))
    sections = [
        build_table1(metrics["stage1b"], metrics["protocol"]),
        build_table2(metrics["stage1c"]),
        build_table3(metrics["stage2ab"]),
        build_table4(metrics["stage2c"]),
        build_table5(metrics["stage3a"]),
        build_table6(metrics["stage3b"]),
        build_table7(),
        build_table8(),
        build_table9(metrics["stage0b"]),
        build_table10(),
    ]
    body = "\n\n---\n\n".join(sections) + "\n"
    OUT.write_text(body, encoding="utf-8")
    print(f"WROTE {OUT} ({len(sections)} tables, {OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
