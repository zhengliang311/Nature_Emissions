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
    "glosa_di_v7": "SPaT-GLOSA (discharge-invariant, legacy)",
    "glosa_di_v8": "SPaT-GLOSA (discharge-invariant, updated)",
    "glidepath_ead_v8": "GlidePath EAD (standard)",
    "glidepath_di_v7": "GlidePath EAD (discharge-invariant, legacy)",
    "glidepath_di_v8": "GlidePath EAD (discharge-invariant, updated)",
    "queue_ead_v8": "Queue-EAD (standard)",
    "queue_di_v7": "Queue-EAD (discharge-invariant, legacy)",
    "queue_di_v8": "Queue-EAD (discharge-invariant, updated)",
    "eco_mpc_v8": "Eco-MPC (nonlinear)",
    "eco_mpc_di_v7": "Eco-MPC (discharge-invariant, legacy)",
    "eco_mpc_di_v8": "Eco-MPC (discharge-invariant, updated)",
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
        "Clearance-window contrasts weight catchments equally. "
        f"{counts['n_unfinished_runs']:,} runs retained unfinished demand at the cap.",
        "",
        f"| Control strategy | Catchment mean CO₂ (kg) | Catchment 95% CI (kg) | Catchment median (kg) | System mean CO₂ (kg) | Worst pair (kg) | Tails >{tail:g} kg / pairs | Mean CDR ratio | Advisory rate (%) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for arm, pw in rows:
        nb = pw["no_eco"]
        cc = nb["catchment_complete"]
        sc = nb["system_complete"]
        ci = cc["mean_ci95"]
        lines.append(
            f"| {ARM_LABELS.get(arm, arm)} | {fmt(cc['equal_corridor_mean'], 1)} | "
            f"[{fmt(ci[0], 1)}, {fmt(ci[1], 1)}] | {fmt(cc['equal_corridor_median'], 1)} | "
            f"{fmt(sc['equal_corridor_mean'], 1)} | {fmt(nb['max_paired_delta_kg'], 1)} | "
            f"{nb['adverse_tails_gt_150kg']}/{nb['n_pairs']} | {nb['mean_cdr_ratio']:.4f} | "
            f"{100.0 * adv[arm]:.2f} |"
        )
    return "\n".join(lines)


def build_table2(counts) -> str:
    s1c = rjson(B3 / "stage1c_results/STAGE1C_CAUSAL_SUMMARY.json")
    adverse = s1c["per_stratum"]["adverse_3"]
    overall = s1c["overall"]
    n_adv, n_sites = adverse["n_sites"], overall["n_sites"]
    lines = [
        "### Supplementary Table 2 | Two-by-two causal factorial decomposition and car-following replication",
        "",
        f"Paired GlidePath EAD catchment CO₂ changes across {n_sites} Berlin catchments "
        f"({overall['n_pairs']} site–seed pairs). The {counts['n_runs']} runs comprise "
        f"{counts['n_factorial_cells']} factorial and intervention runs plus {counts['n_idm_runs']} "
        "Intelligent Driver Model (IDM) runs. The absorbing reservoir removes overflowing vehicles, "
        "truncating their trajectories in this sensitivity test.",
        "",
        "| Catchment / stratum | Total effect (kg) | Direct smoothing (kg) | Signal feedback (kg) | Storage spillback (kg) | Signal × storage (kg) | Signal precedes queue |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    sites = [(SITE_LABELS[sid], d) for sid, d in s1c["per_site"].items()]
    for label, d in [
        *sites,
        (f"**Adverse {n_adv}-site mean**", adverse),
        (f"**All {n_sites}-site equal-weight mean**", overall),
    ]:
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
        "**Single-cycle interventions and car-following sensitivity**",
        "",
        f"| Counterfactual / car-following test | Metric | Adverse {n_adv} sites | All {n_sites} sites / eligible set |",
        "|---|---|---:|---:|",
    ])
    rg = s1c["rescue_gate"]["mechanisms"]["signal_gap_out"]
    rg_adv = adverse["rescue_gate"]["mechanisms"]["signal_gap_out"]
    ov_q = overall["metrics"]["queue_veh_s"]
    adv_c = adverse["metrics"]["catchment_complete_co2_kg"]
    adv_q = adverse["metrics"]["queue_veh_s"]
    lines.append(
        f"| Extend first implicated green phase (conditional eligible pairs) | Queue rescue (%) | "
        f"{fmt(100 * rg_adv['rho_m'], 1, False)} (n={rg_adv['eligible_count']}) | "
        f"{fmt(100 * rg['rho_m'], 1, False)} [95% CI {fmt(100 * rg['paired_bootstrap_ci95'][0], 1, False)}, {fmt(100 * rg['paired_bootstrap_ci95'][1], 1, False)}] (n={rg['eligible_count']}) |"
    )
    lines.append(
        f"| Matched no-op control (original advisory window; identical to treatment across "
        f"{counts['sham_identical_pairs']}/{overall['n_pairs']} pairs) | Conditional queue rescue (%) | "
        f"{fmt(100 * rg_adv['rho_sham'], 1, False)} | {fmt(100 * rg['rho_sham'], 1, False)} |"
    )
    lines.append(
        f"| Extend first implicated green phase (unrestricted equal-site) | Queue rescue (%) | "
        f"{fmt(100 * adv_q['phase_extension_rescue_fraction'], 1)} | {fmt(100 * ov_q['phase_extension_rescue_fraction'], 1)} |"
    )
    lines.append(
        "| Remove advice for the earlier of the gap-out and slot-loss cycles | CO₂ / queue rescue (%) | "
        f"{fmt(100 * adv_c['remove_cycle_rescue_fraction'], 1, False)} / {fmt(100 * adv_q['remove_cycle_rescue_fraction'], 1, False)} | "
        f"{fmt(100 * overall['metrics']['catchment_complete_co2_kg']['remove_cycle_rescue_fraction'], 1)} / {fmt(100 * ov_q['remove_cycle_rescue_fraction'], 1)} |"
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
        f"Conditional queue rescue pools {counts['cond_phase_ext_pooled_num']:,.0f} vehicle-seconds saved "
        f"over {counts['cond_phase_ext_pooled_den']:,.1f} excess vehicle-seconds. "
        f"Queue time decreased in {counts['cond_phase_ext_n_improved']}/{rg['eligible_count']} eligible pairs.",
    ])
    return "\n".join(lines)


def build_table3() -> str:
    base = B3 / "stage2ab_results"
    s2 = rjson(base / "stage2a_only_v4/STAGE2AB_PHASE_SUMMARY.json")
    h = s2["hysteresis"]
    slices = s2["boundary_gate"]["slices"]
    n_dz = sum(1 for sl in slices if sl.get("d_zero_CO2") is not None)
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
        f"Separate sweeps comprised {axes['baseline']} baseline + {axes['penetration']} penetration + "
        f"{axes['epsilon']} headway = {len(slices)} synthetic slices.",
        "",
        "| Diagnostic quantity | Value | 95% CI / test statistic | Interpretation |",
        "|---|---:|---:|---|",
        f"| Synthetic surface simulations | {s2['surface_runs']:,} | {len(slices)} slices | Penetration and headway varied separately |",
        f"| Supported service-collapse onset | {s2['boundary_gate']['supported']}/{len(slices)} | — | No onset boundary identified in the tested range |",
        f"| Interpolated CO₂ sign reversal | {n_dz}/{len(slices)} | — | Crossings within the tested range |",
        f"| Hysteresis ramp simulations | {h['runs']} | {h['seeds']} paired seeds | {n_cycles} cycles per ramp, free or pre-congested initial conditions |",
        f"| Mean queue separation (queued vehicles) | {fmt(h['queue']['mean'], 2)} | [{fmt(h['queue']['ci95'][0], 2)}, {fmt(h['queue']['ci95'][1], 2)}], Wilcoxon p = {h['queue']['p']:.4f} | Unloading minus loading, cycle-average queue |",
        f"| Mean CO₂ separation (kg) | {fmt(h['co2_kg']['mean'], 2)} | [{fmt(h['co2_kg']['ci95'][0], 2)}, {fmt(h['co2_kg']['ci95'][1], 2)}], Wilcoxon p = {h['co2_kg']['p']:.4f} | Unloading minus loading, emissions per cycle |",
        f"| Post-unload recovery fraction (%) | {100.0 * h['recovery_fraction']:.1f} | — | Classified conservatively as finite-network nonlinear crossover |",
        "",
        f"The analysis excluded {len(excluded)} Berlin surface slices ({len(berlin)} runs, {invalid} invalid pairs). "
        f"These runs included {incidents} collision or teleport records and {collapses} collapse flags.",
    ]
    return "\n".join(lines)


def build_table4(counts) -> str:
    mun = rjson(B3 / "stage2c_results/STAGE2C_MUNICH_SUMMARY.json")
    bol = rjson(B3 / "stage2c_results/STAGE2C_BOLOGNA_SUMMARY.json")
    n_sites = counts["munich_n_sites"]
    lines = [
        "### Supplementary Table 4 | Prospective transfer to Munich and Bologna",
        "",
        "**Part A — Catchment CO₂ prediction and service collapse**",
        "",
        "Predictions followed untreated characterization and preceded treatment evaluation. "
        f"Munich included {n_sites} actuated catchments and {mun['n_runs']} runs "
        f"({counts['munich_isolated_native_runs']} isolated, {counts['munich_simultaneous_runs']} simultaneous). "
        f"Bologna included {counts['bologna_n_sites']} fixed-time catchments and {bol['n_runs']} runs "
        f"with {bol['static_negative_control']['actuated_gap_out_events']} actuated gap-outs. "
        "Collapse counts use site–seed observations for each controller. "
        f"Collapse requires storage occupancy ≥{counts['collapse_storage_pct']:g}% on the same lane for "
        f"{counts['collapse_cycles']} consecutive cycles or a completed demand ratio below "
        f"{counts['collapse_cdr']:g} with residual backlog.",
        "",
        "| City | Strategy | Physical MAE (kg) | Zero-prediction MAE (kg) | Scalar MAE (kg) | Spearman correlation | Collapse AUROC | Observed collapses |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for city in (mun, bol):
        for arm, label in (("glidepath_ead_v8", "GlidePath EAD"), ("grg_h_v8", "GRG-H")):
            c = city["prediction_gates"][arm]["catchment_complete"]
            n = c["n_collapse"] + c["n_non_collapse"]
            auc = f"{c['collapse_auroc']:.3f}" if c["n_collapse"] and c["n_non_collapse"] else "—"
            lines.append(
                f"| {city['city'].title()} | {label} | {c['mae_kg']:.1f} | {c['mae_zero_kg']:.1f} | "
                f"{c['mae_scalar_kg']:.1f} | {fmt(c['spearman'], 3)} | {auc} | {c['n_collapse']}/{n} |"
            )
    lines.extend([
        "",
        f"**Part B — Munich system CO₂, isolated versus simultaneous deployment across {n_sites} corridors**",
        "",
        f"Certification requires model support, a one-sided 95% upper bound below {counts['r_star_threshold']:.1f} "
        f"and an untreated completed demand ratio of at least {counts['min_cdr_threshold']:.2f} in every seed. "
        "Inactive sites contribute zero to isolated totals and equal-site means. The signed non-additivity gap "
        f"is the simultaneous total minus the sum of isolated changes. Intervals use {counts['munich_n_seeds']} paired seeds.",
        "",
        "| Deployment policy | Active sites | Covered VKT (%) | Isolated mean (kg) | Isolated sum (kg) | Simultaneous total [95% CI] (kg) | Signed gap [95% CI] (kg) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    policies = [
        ("GlidePath EAD (unconditional)", "glidepath_ead_v8_everywhere", "glidepath_ead_v8", "unconditional_all"),
        ("Solid-red gliding (unconditional)", "pure_red_v8_everywhere", "pure_red_v8", "unconditional_all"),
        ("GRG (unconditional)", "grg_v8_everywhere", "grg_v8", "unconditional_all"),
        ("GRG-H (unconditional)", "grg_h_v8_everywhere", "grg_h_v8", "unconditional_all"),
        ("GRG-H (regime-certified)", "certified_grg_h_v8", "grg_h_v8", "certified_simultaneous"),
        ("GRG-H (random mask)", "random_withheld_grg_h_v8", "grg_h_v8", "random_withheld_simultaneous"),
        ("GRG-H (scalar saturation mask)", "scalar_certified_grg_h_v8", "grg_h_v8", "scalar_certified_simultaneous"),
    ]
    for label, pkey, arm, mode in policies:
        p = mun["policies"][pkey]
        sim = mun["simultaneous"][arm][mode]
        ci = sim["paired_seed_ci95"]["system_co2_delta_kg"]
        gap_ci = sim["paired_seed_ci95"]["non_additivity_gap_kg"]
        lines.append(
            f"| {label} | {p['n_deployed']}/{p['n_eligible']} | {100 * p['covered_vkt_share']:.1f} | "
            f"{fmt(p['system_co2_delta_kg'])} | {fmt(sim['sum_isolated_deltas_kg'])} | "
            f"{fmt(sim['system_co2_delta_kg'])} [{fmt(ci[0])}, {fmt(ci[1])}] | "
            f"{fmt(sim['non_additivity_gap_kg'])} [{fmt(gap_ci[0])}, {fmt(gap_ci[1])}] |"
        )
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
        "uses a demand-matched untreated run.",
        "",
        f"The {hours:g}-h operational horizon ({quarters} quarter-hours, zero added transit factor) "
        f"yielded {counts['qualified_decisions_36']}/{treatments} qualified directional decisions. "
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
        "| Control arm | Passenger BEV share (%) | Mean ΔCO₂ (kg) | Mean ΔNet electricity (kWh) | Mean Δ HBEFA4 PM₁₀ (exhaust + non-exhaust) (g) | Mean ΔNOₓ (g) | Unsafe runs (condition / panel) |",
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
    pws = rcsv(B3 / "stage4_results/STAGE4_2025_2050_PATHWAYS.csv")
    years = sorted({int(r["year"]) for r in pws})
    span = f"{years[0]}–{years[-1]}"
    grids = s4["parameters"]["world_g_co2_kwh"]
    fleets = s4["parameters"]["bev_fraction"]

    def cum(arm, grid, ev):
        r = next(x for x in pws if x["strategy"] == arm and x["grid"] == grid and x["ev"] == ev and int(x["year"]) == years[-1])
        return float(r["cumulative_mt"]) * 1000.0, float(r["cumulative_ci025_mt"]) * 1000.0, float(r["cumulative_ci975_mt"]) * 1000.0

    lines = [
        f"### Supplementary Table 7 | Cumulative {span} operational greenhouse-gas pathways and paired GRG-H versus GlidePath EAD contrasts",
        "",
        f"Operational emissions (kt CO₂e per billion activated vehicle-kilometres per year) summed across "
        f"{len(years)} years. Estimates use {s4['n_draws']:,} hierarchical paired bootstrap draws across "
        f"{len(grids) * len(fleets)} combinations of EU grid intensities indexed to IEA WEO 2024 pathways "
        "and passenger electrification scenarios.",
        "",
        "| Grid pathway | Fleet EV pathway | GlidePath EAD cumulative (kt CO₂e) | GRG-H cumulative (kt CO₂e) | Paired contrast GRG-H − GlidePath (kt CO₂e) | Paired 95% CI (kt CO₂e) | Favorable draws (%) |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for grid in grids:
        for ev in fleets:
            gp_m, gp_lo, gp_hi = cum("glidepath_ead_v8", grid, ev)
            gh_m, gh_lo, gh_hi = cum("grg_h_v8", grid, ev)
            pc = next(c for c in s4["paired_contrasts"] if c["treatment"] == "grg_h_v8" and c["grid"] == grid and c["ev"] == ev)
            lines.append(
                f"| {GRID_LABELS[grid]} | {EV_LABELS[ev]} | {fmt(gp_m, 2)} [{fmt(gp_lo, 2)}, {fmt(gp_hi, 2)}] | "
                f"{fmt(gh_m, 2)} [{fmt(gh_lo, 2)}, {fmt(gh_hi, 2)}] | "
                f"{fmt(pc['delta_cumulative_2050_mt'] * 1000.0, 2)} | "
                f"[{fmt(pc['ci025_mt'] * 1000.0, 2)}, {fmt(pc['ci975_mt'] * 1000.0, 2)}] | "
                f"{100.0 * pc['prob_favorable']:.2f} |"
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
        "|---|---|---:|---|",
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
        "|---|---|---:|---:|",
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


def main() -> None:
    metrics = rjson(OUT.with_name("CANONICAL_MANUSCRIPT_METRICS.json"))
    sections = [
        build_table1(metrics["stage1b"], metrics["protocol"]),
        build_table2(metrics["stage1c"]),
        build_table3(),
        build_table4(metrics["stage2c"]),
        build_table5(metrics["stage3a"]),
        build_table6(metrics["stage3b"]),
        build_table7(),
        build_table8(),
        build_table9(metrics["stage0b"]),
    ]
    body = "\n\n---\n\n".join(sections) + "\n"
    OUT.write_text(body, encoding="utf-8")
    print(f"WROTE {OUT} ({len(sections)} tables, {OUT.stat().st_size} bytes)")
    import sys
    if "--splice-si" in sys.argv:
        si_path = OUT.with_name("SUPPLEMENTARY_INFORMATION.md")
        si_txt = si_path.read_text(encoding="utf-8")
        b_tag = "<!-- BEGIN_GENERATED_SI_TABLES -->"
        e_tag = "<!-- END_GENERATED_SI_TABLES -->"
        pre, rest = si_txt.split(b_tag, 1)
        _, post = rest.split(e_tag, 1)
        si_path.write_text(f"{pre}{b_tag}\n\n{body}\n{e_tag}{post}", encoding="utf-8")
        print(f"SPLICED {si_path}")


if __name__ == "__main__":
    main()
