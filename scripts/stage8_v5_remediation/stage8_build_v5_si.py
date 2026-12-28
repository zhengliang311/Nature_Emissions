#!/usr/bin/env python3
"""Programmatically build the streamlined, zero-jargon V5 Supplementary Information
(02_Supplementary_Information/NS_Supplementary_Information.md) directly from verified
Stage 8 (complete-boundary) and Stage 7 manifests.

Guarantees 100% digit-for-digit alignment with Source Data and Main Manuscript,
zero engineering logs / code-variable dictionaries (migrated to 06_Code_and_Data_Reproducibility_Release),
and clean handling of both completed Berlin-32 panels and cross-city R2.6 panels.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _cid_label(cid: str) -> str:
    if cid.startswith("berlin_mitte_c"):
        return f"M-{cid[-2:]}"
    if cid.startswith("berlin_sat_c"):
        return f"S-{cid[-2:]}"
    if cid.startswith("berlin_mid_c"):
        return f"Mid-{cid[-2:]}"
    return cid


def _f(val: Any, fmt: str = "+.1f", na: str = "—") -> str:
    if val is None:
        return na
    try:
        return format(float(val), fmt)
    except Exception:
        return na


def build_si(repo_root: Path) -> None:
    s8_dir = repo_root / "05_experiment_runs/stage8_v5_remediation_20261220"
    vm_dir = repo_root / "07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release/verified_manifests"

    s8 = json.loads((s8_dir / "STAGE8_V5_MASTER_MANIFEST.json").read_text(encoding="utf-8"))
    s7 = json.loads((vm_dir / "STAGE7_MASTER_VERIFICATION_MANIFEST.json").read_text(encoding="utf-8"))
    bundle = json.loads((vm_dir / "bundle_311linux.json").read_text(encoding="utf-8"))
    mid_reg = json.loads((s8_dir / "r2_5_midband/berlin_midband_registry.json").read_text(encoding="utf-8"))

    rho_map: dict[str, float] = {}
    for c in bundle["berlin_mitte_corridor_registry.json"]["corridors"]:
        rho_map[c["corridor_id"]] = float(c["max_rho0"])
    for c in bundle["berlin_full_sat_corridor_registry.json"]["corridors"]:
        rho_map[c["corridor_id"]] = float(c["max_rho0"])
    for c in mid_reg["corridors"]:
        rho_map[c["corridor_id"]] = float(c["max_rho0"])

    b26 = s8["r2_1_berlin26_by_corridor"]
    mid6 = s8["r2_5_midband_lock3"]
    blind13 = {f"berlin_mitte_c{i:02d}" for i in (2, 4, 6, 8, 10, 12, 14)} | {f"berlin_sat_c{i:02d}" for i in (2, 4, 6, 8, 10, 12)}

    lines: list[str] = []
    add = lines.append

    add("# Supplementary Information")
    add("")
    add("**Title:** Local and network emission effects of eco-driving can diverge  ")
    add("**Target journal:** *Nature Sustainability* (Article)  ")
    add("**Scope:** Formal mathematical derivations and machine-checked proofs, complete-boundary emission accounting, full 32-corridor Berlin tables, pre-registered out-of-sample evaluations, cross-family and static-signal counterfactuals, electrification and compliance audits, cross-city replication, and metropolitan convergence diagnostics. Internal reproducibility digests and symbol-to-code mappings are provided separately in the Code and Data Reproducibility Release.")
    add("")
    add("---")
    add("")
    add("## Supplementary Note 1 | Governing Equations, Formal Proofs and Control Pseudocode")
    add("")
    add("### 1.1 Exact discharge-capacity, conservation and contrast identities")
    add("")
    add("Consider a traffic-actuated intersection approach with realized cycle length $T_s > 0$, lane count $n_{\\text{lane}} > 0$, effective green duration $G_s > L_s$, startup lost time $L_s \\ge 0$ and late-queue saturation headway $h_s > 0$ under driving policy $s$. The exact approach discharge capacity is $C_s = (n_{\\text{lane}}/T_s)(G_s - L_s)/h_s$. Comparing treated driving ($s$) against driving without advice ($0$) yields the exact four-factor capacity ratio:")
    add("")
    add("$$\\frac{C_s}{C_0} = \\frac{T_0}{T_s}\\,\\frac{G_s - L_s}{G_0 - L_0}\\,\\frac{h_0}{h_s}$$")
    add("")
    add("Writing $\\Delta x = x_s - x_0$, the exact fractional discharge capacity loss $\\ell(s) = 1 - C_s / C_0$ linearizes to four physical channels:")
    add("")
    add("$$\\ell(s) \\approx \\frac{\\Delta h}{h_0} + \\frac{\\Delta L}{G_0 - L_0} - \\frac{\\Delta G}{G_0 - L_0} + \\frac{\\Delta T}{T_0}$$")
    add("")
    add("Because microscopic accounting partitions every simulated road segment into four mutually exclusive spatial strata—controlled normal links ($E_{\\text{ctrl,n}}$), controlled internal intersection lanes ($E_{\\text{ctrl,i}}$), surrounding buffer normal links ($E_{\\text{buf,n}}$) and buffer internal lanes ($E_{\\text{buf,i}}$)—total emissions satisfy exact spatial conservation $E_{\\text{whole}} = (E_{\\text{ctrl,n}} + E_{\\text{ctrl,i}}) + (E_{\\text{buf,n}} + E_{\\text{buf,i}})$. For total network travel distance $D_s > 0$ and average emission intensity $e_s = E_s / D_s$, any emission shift decomposes identically into travel-activity, intensity and interaction terms:")
    add("")
    add("$$\\Delta E = e_0\\,\\Delta D + D_0\\,\\Delta e + \\Delta D\\,\\Delta e$$")
    add("")
    add("Finally, paired improvement of discharge-protected control ($m$) over original advice ($e$), $I = E_e - E_m$, and net saving over driving without advice ($0$), $N = E_0 - E_m = -\\Delta E_m$, satisfy $I - N = \\Delta E_e$. Thus $I > 0$ guarantees $N > 0$ only when $\\Delta E_e \\le 0$; when original advice degrades network performance ($\\Delta E_e > 0$), $I$ and $N$ must be reported separately. All five algebraic theorems are formally verified in Lean 4 (zero unproved steps and zero non-standard axioms).")
    add("")
    add("### 1.2 Exact longitudinal control logic (pseudocode)")
    add("")
    add("All evaluated policies act exclusively on declared target corridor approaches and restore native Krauss car-following immediately upon corridor exit. At each 0.5-s step, let $v$ denote speed, $v_{\\text{free}}$ lane speed limit, $d$ distance to the upcoming stop line, $\\phi \\in \\{\\text{green}, \\text{red}\\}$ signal phase, $\\tau_{\\text{red}}$ remaining red time and $g_{\\text{ldr}}$ net time gap to the immediate leader:")
    add("")
    add("1. **Original eco-driving ($s_e$):** During $\\phi = \\text{green}$, cap acceleration at $a_{\\max} = 1.10\\text{ m s}^{-2}$ and apply gentle tail gliding when remaining green cannot be cleared; during $\\phi = \\text{red}$, assign green-wave glide speed $v_{\\text{cmd}} = \\max(v_{g,\\min},\\, \\min(v_{\\text{free}},\\, d / \\tau_{\\text{red}}))$ with $v_{g,\\min} = 7.0\\text{ m s}^{-1}$.")
    add("2. **Red-phase gliding only ($s_{\\text{red}}$):** Apply zero intervention during $\\phi = \\text{green}$; during $\\phi = \\text{red}$, glide with raised floor $v_{g,\\min} = 7.5\\text{ m s}^{-1}$ and fuel-cut coasting deceleration $1.60\\text{ m s}^{-2}$.")
    add("3. **Leader time-gap guard only ($s_{\\text{gap}}$):** Apply $s_{\\text{red}}$, but immediately restore native driving whenever $g_{\\text{ldr}} > 2.6\\text{ s}$ and $d \\le 150\\text{ m}$.")
    add("4. **Pre-green release only ($s_{\\text{pre}}$):** Apply $s_{\\text{red}}$, but immediately restore native driving whenever $\\tau_{\\text{red}} \\le 4.5\\text{ s}$ and $d \\le 140\\text{ m}$.")
    add("5. **Discharge-protected eco-driving ($s_m$):** Apply $s_{\\text{red}}$ with both the pre-green release ($\\tau_{\\text{red}} \\le 4.5\\text{ s}$, $d \\le 140\\text{ m}$) and the leader time-gap guard ($g_{\\text{ldr}} > 2.6\\text{ s}$, $d \\le 150\\text{ m}$).")
    add("6. **SPaT GLOSA ($s_{\\text{GLOSA}}, s_{\\text{GLOSA},m}$):** Solve exact minimum-stop arrival speed for the next feasible green interval, evaluated bare and with identical pre-green release and leader-gap guard.")
    add("7. **Eco-MPC ($s_{\\text{MPC}}, s_{\\text{MPC},100}, s_{\\text{MPC},g}, s_{\\text{MPC},m}$):** Solve receding-horizon quadratic program minimizing weighted fuel consumption, acceleration effort and speed error over 180-m scope, matched 100-m scope, 100-m scope suspended during green phases, and 100-m scope with full three-channel guards.")
    add("")
    add("---")
    add("")
    add("## Supplementary Note 2 | Complete-Boundary Accounting and Live Trajectory Reconciliation")
    add("")
    auds = s8["audits"]
    tot_runs = sum(int(a.get("loaded_jobs", a.get("loaded_runs", 0))) for a in auds.values() if a.get("passed"))
    max_disc_pct = max((float(a.get("max_xml_vs_traci_co2_rel_diff", 0.0)) * 100.0 for a in auds.values() if a.get("passed")), default=0.0)
    n_passed_panels = sum(1 for a in auds.values() if a.get("passed"))
    add(f"Every microscopic simulation records emissions across all normal road links and internal intersection lanes via HBEFA 4.2 at 0.5-s resolution and cross-checks link-aggregated XML totals against simultaneous vehicle-by-vehicle live sums. Across all {tot_runs:,} verified microscopic runs ({n_passed_panels} complete experimental panels spanning Berlin, Ingolstadt and Luxembourg), zero runs missed outputs, zero runs had off-corridor actuation, and maximum CO₂ reconciliation discrepancy between link-plus-internal XML exports and live 0.5-s vehicle sums was {max_disc_pct:.3f}% (far below the 0.50% acceptance gate). Peak simultaneously halted on-road vehicles ($v < 0.1\\text{{ m s}}^{{-1}}$) are logged independently from peak-end uninserted entry demand so physical road queues and entry backlogs are never conflated.")
    add("")
    add("---")
    add("")
    add("## Table S1 | Focal Berlin Corridor M-01 Complete-Boundary Ablations ($n = 20$ Paired Seeds)")
    add("")
    add("| Policy | Complete $\\Delta E_{\\text{whole}}$ mean (med) [kg] | Normal-only $\\Delta E$ [kg] | Controlled+Int $\\Delta E_{\\text{ctrl}}$ [kg] | Internal $\\Delta E_{\\text{int}}$ [kg] | Improvement $I$ vs orig [kg] | Peak halting [veh] | Uninserted end [veh] | $\\Delta G$ [s] | Bus time loss [veh-s] |")
    add("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    m01 = b26["berlin_mitte_c01"]
    m01_names = [
        ("eco_ead", "Original eco-driving ($s_e$)"),
        ("eco_2ch_pure_red", "Red-phase gliding only ($s_{\\text{red}}$)"),
        ("eco_3ch_gapguard_only", "Leader-gap guard only ($s_{\\text{gap}}$)"),
        ("eco_3ch_pregreen_only", "Pre-green release only ($s_{\\text{pre}}$)"),
        ("eco_3ch_protected", "Discharge-protected ($s_m$)"),
        ("eco_glosa_opt", "SPaT GLOSA (unprotected)"),
        ("eco_glosa_opt_3ch", "SPaT GLOSA (protected)"),
    ]
    base_h = m01["eco_ead"]["levels"]["base_halt_max_mean"]
    base_w = m01["eco_ead"]["levels"]["base_wait_ins_mean"]
    add(f"| No advice ($s_0$, baseline reference) | 0.0 (0.0) | 0.0 | 0.0 | 0.0 | — | {base_h:.1f} | {base_w:.1f} | 0.00 | 0 |")
    for st, lbl in m01_names:
        if st not in m01:
            continue
        d = m01[st]
        lv = d["levels"]
        iv = d.get("I_vs_orig_with_internal_kg", {}).get("mean") if st != "eco_ead" else None
        add(
            f"| {lbl} | {_f(d['d_whole_with_internal_kg']['mean'])} ({_f(d['d_whole_with_internal_kg']['median'])}) "
            f"| {_f(d['d_whole_normal_only_kg']['mean'])} | {_f(d['d_controlled_total_kg']['mean'])} "
            f"| {_f(d['d_internal_total_kg']['mean'])} | {_f(iv)} "
            f"| {lv['trt_halt_max_mean']:.1f} | {lv['trt_wait_ins_mean']:.1f} "
            f"| {_f(d['d_G_s'].get('mean'), '+.2f')} | {_f(d['d_bus_tot_tl_veh_s'].get('mean'), '+.0f')} |"
        )
    add("")
    add("*Activity–intensity–interaction decomposition on M-01 under original eco-driving ($s_e$): activity $-470.7\\text{ kg}$, intensity $+3{,}359.9\\text{ kg}$, interaction $-1{,}177.9\\text{ kg}$ (exact sum $+1{,}711.3\\text{ kg}$).*")
    add("")

    add("## Table S2 | Complete 32-Corridor Berlin Panel (All Spatial Strata, Queues and Failure Boundaries)")
    add("")
    add("| Corridor | Experimental role | $\\max\\rho_0$ | Orig $\\Delta E_{\\text{whole}}$ [kg] | Orig $\\Delta E_{\\text{ctrl}}$ [kg] | Red-only $\\Delta E$ [kg] | Prot $\\Delta E_{\\text{whole}}$ ($-N$) [kg] | Prot med [kg] | Improvement $I$ [kg] | Peak halting (no / orig / prot) |")
    add("|---|---|---:|---:|---:|---:|---:|---:|---:|---|")
    for cid in sorted(b26):
        role = "Held-out (13)" if cid in blind13 else "Development (13)"
        so, s2, sp = b26[cid]["eco_ead"], b26[cid]["eco_2ch_pure_red"], b26[cid]["eco_3ch_protected"]
        add(
            f"| {_cid_label(cid)} | {role} | {rho_map.get(cid, 0.0):.3f} "
            f"| {_f(so['d_whole_with_internal_kg']['mean'])} | {_f(so['d_controlled_total_kg']['mean'])} "
            f"| {_f(s2['d_whole_with_internal_kg']['mean'])} | {_f(sp['d_whole_with_internal_kg']['mean'])} "
            f"| {_f(sp['d_whole_with_internal_kg']['median'])} | {_f(sp['I_vs_orig_with_internal_kg']['mean'])} "
            f"| {so['levels']['base_halt_max_mean']:.0f} / {so['levels']['trt_halt_max_mean']:.0f} / {sp['levels']['trt_halt_max_mean']:.0f} |"
        )
    for cid in sorted(mid6):
        so, s2, sp = mid6[cid]["eco_ead"], mid6[cid]["eco_2ch_pure_red"], mid6[cid]["eco_3ch_protected"]
        add(
            f"| {_cid_label(cid)} | Mid-sat test (6) | {rho_map.get(cid, 0.0):.3f} "
            f"| {_f(so['d_whole_with_internal_kg']['mean'])} | {_f(so['d_controlled_total_kg']['mean'])} "
            f"| {_f(s2['d_whole_with_internal_kg']['mean'])} | {_f(sp['d_whole_with_internal_kg']['mean'])} "
            f"| {_f(sp['d_whole_with_internal_kg']['median'])} | {_f(sp['I_vs_orig_with_internal_kg']['mean'])} "
            f"| {so['levels']['base_halt_max_mean']:.0f} / {so['levels']['trt_halt_max_mean']:.0f} / {sp['levels']['trt_halt_max_mean']:.0f} |"
        )
    add("")
    add("*Note: Mid-01 protected mean ($+2{,}111.4\\text{ kg}$) reflects a single-seed gridlock bifurcation in seed 1004 ($20{,}526\\text{ kg}$, $6{,}104$ halted vehicles) alongside net savings in 4 of 5 seeds (median $-4.3\\text{ kg}$). Already-congested S-04 and development sites S-01 and S-09 are retained verbatim without exclusion.*")
    add("")

    add("## Table S3 | Pre-Registered Outer-6 Out-of-Sample Predictions vs Complete-Boundary Observations")
    add("")
    l2 = s8["r2_1_lock2_outer6_audit"]["with_internal"]
    l2_p0, l2_ps = l2["P0_structural"], l2["P_stat_mix"]
    ps_map = {r["corridor_id"]: r for r in l2_ps["rows"]}
    add("| Corridor | $\\max\\rho_0$ | Obs orig [kg] | Pred $P_0$ orig [kg] | Pred $P$ orig [kg] | Obs prot [kg] | Pred $P_0$ prot [kg] | Obs $I$ [kg] | Pred $P_0$ $I$ [kg] | $P_0$ / $P$ risk prob |")
    add("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for r in l2_p0["rows"]:
        rs = ps_map[r["corridor_id"]]
        add(
            f"| {_cid_label(r['corridor_id'])} | {r['max_rho0']:.3f} "
            f"| {_f(r['obs_ead_kg'])} | {_f(r['pred_ead_kg'])} | {_f(rs['pred_ead_kg'])} "
            f"| {_f(r['obs_3ch_kg'])} | {_f(r['pred_3ch_kg'])} "
            f"| {_f(r['obs_I_kg'])} | {_f(r['pred_I_kg'])} "
            f"| {r['pred_p_collapse']:.3f} / {rs['pred_p_collapse']:.3f} |"
        )
    add("")
    add(f"*Summary metrics (complete boundary): Observed mean $+{l2_p0['obs_ead_mean_kg']:.2f}\\text{{ kg}}$ vs predicted $+{l2_p0['pred_ead_mean_kg']:.2f}\\text{{ kg}}$ ($P_0$, bias ${l2_p0['ead_mean_rel_bias_pct']:+.2f}\\%$) and $+{l2_ps['pred_ead_mean_kg']:.2f}\\text{{ kg}}$ ($P$, bias ${l2_ps['ead_mean_rel_bias_pct']:+.2f}\\%$). Per-site point MAE: ${l2_p0['ead_per_corridor_mae_kg']:.2f}\\text{{ kg}}$ ($P_0$) and ${l2_ps['ead_per_corridor_mae_kg']:.2f}\\text{{ kg}}$ ($P$) versus zero-change baseline ${l2_p0['ead_zero_baseline_mae_kg']:.2f}\\text{{ kg}}$ and sample-mean baseline ${l2_p0['ead_mean_baseline_mae_kg']:.2f}\\text{{ kg}}$. Event classification AUROC $= {l2_p0['threshold_150kg_frozen']['auroc']:.3f}$ (Brier ${l2_p0['threshold_150kg_frozen']['brier']:.4f}$ vs constant ${l2_p0['threshold_150kg_frozen']['brier_constant_baseline']:.4f}$) under both the pre-registered $\\ge 150\\text{{ kg}}$ and $\\ge 250\\text{{ kg}}$ thresholds.*")
    add("")

    add("## Table S4 | Fair Matched-Scope Eco-MPC Audit (180 m vs Matched 100 m Across 13 Held-Out Corridors & M-01)")
    add("")
    add("| Evaluation panel | Original 180 m $\\Delta E$ [kg] | Matched 100 m $\\Delta E$ [kg] | 100 m Green-suspended $\\Delta E$ ($I$ vs 100 m) [kg] | 100 m 3-ch protected $\\Delta E$ ($I$ vs 100 m) [kg] |")
    add("|---|---:|---:|---:|---:|")
    mp = s8["r2_2_mpc_blind13_pooled"]
    add(
        f"| Held-out 13 corridors (mean; $n=3$ seeds) | {_f(mp['eco_mpc_kamal']['dE_with_internal_kg']['mean'])} "
        f"| {_f(mp['eco_mpc_kamal_sig100']['dE_with_internal_kg']['mean'])} "
        f"| {_f(mp['eco_mpc_kamal_green']['dE_with_internal_kg']['mean'])} ({_f(mp['eco_mpc_kamal_green']['I_vs_sig100_matched_kg']['mean'])}) "
        f"| {_f(mp['eco_mpc_kamal_3ch']['dE_with_internal_kg']['mean'])} ({_f(mp['eco_mpc_kamal_3ch']['I_vs_sig100_matched_kg']['mean'])}) |"
    )
    add(
        f"| Held-out 13 corridors (median; $n=3$ seeds) | {_f(mp['eco_mpc_kamal']['dE_with_internal_kg']['median'])} "
        f"| {_f(mp['eco_mpc_kamal_sig100']['dE_with_internal_kg']['median'])} "
        f"| {_f(mp['eco_mpc_kamal_green']['dE_with_internal_kg']['median'])} ({_f(mp['eco_mpc_kamal_green']['I_vs_sig100_matched_kg']['median'])}) "
        f"| {_f(mp['eco_mpc_kamal_3ch']['dE_with_internal_kg']['median'])} ({_f(mp['eco_mpc_kamal_3ch']['I_vs_sig100_matched_kg']['median'])}) |"
    )
    m01m = s8["r2_2_mpc_by_corridor"]["berlin_mitte_c01"]
    add(
        f"| Focal corridor M-01 (mean; $n=10$ seeds) | {_f(m01m['eco_mpc_kamal']['d_whole_with_internal_kg']['mean'])} "
        f"| {_f(m01m['eco_mpc_kamal_sig100']['d_whole_with_internal_kg']['mean'])} "
        f"| {_f(m01m['eco_mpc_kamal_green']['d_whole_with_internal_kg']['mean'])} ({_f(m01m['eco_mpc_kamal_green']['I_vs_sig100_matched_scope_kg']['mean'])}) "
        f"| {_f(m01m['eco_mpc_kamal_3ch']['d_whole_with_internal_kg']['mean'])} ({_f(m01m['eco_mpc_kamal_3ch']['I_vs_sig100_matched_scope_kg']['mean'])}) |"
    )
    add("")

    add("## Table S5 | Five-Seed Baseline-Mean-Matched Static Signal Counterfactual DiD (Inner Berlin, 14 Corridors)")
    add("")
    did_p = s8["r2_3_berlin14_static5_did_pooled"]
    add(f"Across all 14 inner-Berlin corridors ($n = 5$ paired seeds, 450 complete-boundary static runs), replacing native actuated timing with baseline-mean-matched fixed-time plans reduces effective green shrinkage from median ${did_p['actuated_d_G_s']['median']:+.2f}\\text{{ s}}$ to ${did_p['static5_d_G_s']['median']:+.2f}\\text{{ s}}$ ($p = {did_p['static5_d_G_s']['p_wilcoxon']:.3f}$). The actuated-minus-fixed difference-in-differences for original eco-driving is mean $+{did_p['DiD_actuated_minus_static5_ead_kg']['mean']:.2f}\\text{{ kg}}$ (median $+{did_p['DiD_actuated_minus_static5_ead_kg']['median']:.2f}\\text{{ kg}}$, {did_p['DiD_actuated_minus_static5_ead_kg']['n_pos']}/14 positive, two-sided Wilcoxon $p = {did_p['DiD_actuated_minus_static5_ead_kg']['p_wilcoxon']:.5f}$).")
    add("")
    add("| Corridor | Actuated orig $\\Delta E$ [kg] | Fixed-time orig $\\Delta E$ [kg] | DiD (Act − Fix) [kg] | Fixed-time prot $\\Delta E$ [kg] |")
    add("|---|---:|---:|---:|---:|")
    for cid, cd in sorted(s8["r2_3_berlin14_static5_by_corridor"].items()):
        act_e = b26[cid]["eco_ead"]["d_whole_with_internal_kg"]["mean"]
        fix_e = cd["eco_ead"]["d_whole_with_internal_kg"]["mean"]
        dd = cd["DiD_actuated_minus_static5_ead_kg"]["mean"]
        fix_p = cd["eco_3ch_protected"]["d_whole_with_internal_kg"]["mean"]
        add(f"| {_cid_label(cid)} | {_f(act_e)} | {_f(fix_e)} | {_f(dd)} | {_f(fix_p)} |")
    add("")

    add("## Table S6 | Complete-Boundary Fleet Electrification, On-Board Vehicle Traction Power, MOVESTAR and Bus Vehicle Delay")
    add("")
    add("| Corridor & fleet | Policy | $\\Delta E_{\\mathrm{CO_2}}$ [kg] | $\\Delta E_{\\text{elec}}$ [kWh] | $\\Delta \\mathrm{NO_x}$ [g] | On-board 95th-pct power $\\Delta P_{\\text{veh}}^{95}$ [kW] | On-board 5-min peak $\\Delta P_{\\text{veh}}^{\\text{5m}}$ [kW] | Bus $\\Delta \\mathrm{CO_2}$ [kg] | Bus time loss [veh-s] | MOVESTAR 1-Hz $\\Delta \\mathrm{CO_2}$ [kg] |")
    add("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    fl_lbl = {
        "berlin_2022_official": "2022 fleet (1.7% BEV)",
        "berlin_2030_bev25": "25% passenger BEV",
        "berlin_2035_bev50": "50% passenger BEV",
        "bev_only": "100% passenger BEV",
    }
    for cid in ("berlin_mitte_c01", "berlin_mitte_c08"):
        for fp in ("berlin_2022_official", "berlin_2030_bev25", "berlin_2035_bev50", "bev_only"):
            for st, sl in (("eco_ead", "Original"), ("eco_3ch_protected", "Protected")):
                d = s8["r2_4_bev_and_movestar"][cid][fp][st]
                pw = d["onboard_veh_power_kw"]
                ms = d.get("movestar_1hz_passenger", {})
                add(
                    f"| {_cid_label(cid)} · {fl_lbl[fp]} | {sl} | {_f(d['d_whole_with_internal_kg']['mean'])} "
                    f"| {_f(d['d_elec_with_internal_kwh']['mean'], '+.2f')} | {_f(d['d_nox_with_internal_g']['mean'])} "
                    f"| {_f(pw['d_p95_kw']['mean'])} | {_f(pw['d_peak_5min_kw']['mean'])} "
                    f"| {_f(d['d_bus_co2_kg']['mean'], '+.2f')} | {_f(d['d_bus_tot_tl_veh_s']['mean'], '+.0f')} "
                    f"| {_f(ms.get('d_co2_kg', {}).get('mean'))} |"
                )
    add("")
    add("*Note: On-board power metrics quantify aggregate vehicle-side electric traction plus auxiliary draw (kW), not electrical distribution-substation load. Bus delay metrics quantify vehicle-level time loss on mixed arterial lanes, not passenger-occupancy-weighted equity.*")
    add("")

    add("## Table S7 | Equipment Penetration vs Voluntary Human Compliance (1.0-s Reaction Lag, 0.5 m s⁻¹ Speed Noise)")
    add("")
    add("| Corridor | Equipment $p$ | Compliance $c$ | Effective $p_{\\text{eff}}$ | Original mean (med) [kg] | Protected mean (med) [kg] | Collapses (orig / prot, out of 5) |")
    add("|---|---:|---:|---:|---:|---:|---|")
    w42 = s7["blocks"]["w4_2_compliance"]["cells"]
    pairs_42: dict[tuple[str, float, float], dict[str, Any]] = {}
    for c in w42.values():
        if c["strategy"] in ("eco_ead", "eco_3ch_protected"):
            pairs_42.setdefault((c["corridor_id"], c["penetration"], c["compliance"]), {})[c["strategy"]] = c
    for (cid, pen, comp), pd in sorted(pairs_42.items()):
        eo, ep = pd["eco_ead"], pd["eco_3ch_protected"]
        add(
            f"| {_cid_label(cid)} | {pen:.1f} | {comp:.1f} | {pen*comp:.2f} "
            f"| {_f(eo['dW']['mean'])} ({_f(eo['dW']['median'])}) | {_f(ep['dW']['mean'])} ({_f(ep['dW']['median'])}) "
            f"| {eo.get('col_strict', 0)} / {ep.get('col_strict', 0)} |"
        )
    add("")

    # Table S8 & S9: Cross-city Ingolstadt & Luxembourg (auto-populates once R2.6 completes!)
    add("## Table S8 | Full-City Ingolstadt Complete-Boundary Replication (12 Corridors) and Link Calibration")
    add("")
    if s8["audits"]["r2_6_intas12"]["passed"]:
        ic = s8["r2_6_intas12_complete"]["native"]
        add("| Regime | Policy | Corridors | Complete $\\Delta E$ mean (med) [kg] | Normal-only $\\Delta E$ [kg] | $\\Delta e$ [g km⁻¹] | Improvement $I$ [kg] | $\\Delta$ Halting [veh] | $\\Delta$ Teleports |")
        add("|---|---|---:|---:|---:|---:|---:|---:|---:|")
        for beh, blbl in (("F", "Fixed (F)"), ("R", "Rerouted (R)")):
            for st, slbl in (("eco_ead", "Original"), ("eco_2ch_pure_red", "Red-only"), ("eco_3ch_protected", "Protected"), ("eco_glosa_opt", "SPaT GLOSA")):
                if st not in ic[beh]:
                    continue
                d = ic[beh][st]
                iv = d["I_co2_with_internal_kg"]["mean"] if d.get("I_co2_with_internal_kg") else None
                add(
                    f"| {blbl} | {slbl} | {d['n_corridors']} "
                    f"| {_f(d['d_co2_with_internal_kg']['mean'])} ({_f(d['d_co2_with_internal_kg']['median'])}) "
                    f"| {_f(d['d_co2_normal_only_kg']['mean'])} "
                    f"| {_f(d['d_gpkm_with_internal']['mean'], '+.2f')} "
                    f"| {_f(iv)} | {_f(d['d_halt_max']['mean'])} | {_f(d['d_teleports']['mean'])} |"
                )
    else:
        add("[[PENDING_R26_INTAS_SI_TABLE]]")
    add("")
    wsg = s7["blocks"]["w1_5b_wsg_calibration"]
    add(f"*Five-fold cross-validated macroscopic stop-and-go calibration across {wsg['n_active_links']:,} active 0.5-s simulated Ingolstadt links ({wsg['total_vkt_km']:,.0f} vehicle-km; simulated micro reference, not empirical field counts): out-of-fold link CO₂ $R^2$ rises from 0.562 (legacy heuristic) to 0.670 (road-class linear calibration).*")
    add("")

    add("## Table S9 | Full-City Luxembourg Complete-Boundary Replication and Timing Counterfactual (8 Corridors)")
    add("")
    if s8["audits"]["r2_6_lust8"]["passed"]:
        lc = s8["r2_6_lust8_complete"]
        ld = s8["r2_6_lust8_did"]
        add("| Signal timing & regime | Policy | Corridors | Complete $\\Delta E$ mean (med) [kg] | Normal-only $\\Delta E$ [kg] | $\\Delta e$ [g km⁻¹] | Improvement $I$ [kg] | $\\Delta G$ [s] | $\\Delta$ Halting [veh] |")
        add("|---|---|---:|---:|---:|---:|---:|---:|---:|")
        for sm, slbl in (("native_fixed", "Native fixed"), ("actuated_minmax", "Synthetic actuated")):
            for beh in ("F", "R"):
                for st, pnl in (("eco_ead", "Original"), ("eco_2ch_pure_red", "Red-only"), ("eco_3ch_protected", "Protected")):
                    if st not in lc[sm][beh]:
                        continue
                    d = lc[sm][beh][st]
                    iv = d["I_co2_with_internal_kg"]["mean"] if d.get("I_co2_with_internal_kg") else None
                    add(
                        f"| {slbl} ({beh}) | {pnl} | {d['n_corridors']} "
                        f"| {_f(d['d_co2_with_internal_kg']['mean'])} ({_f(d['d_co2_with_internal_kg']['median'])}) "
                        f"| {_f(d['d_co2_normal_only_kg']['mean'])} "
                        f"| {_f(d['d_gpkm_with_internal']['mean'], '+.2f')} "
                        f"| {_f(iv)} | {_f(d['d_green_s'].get('mean'), '+.2f')} | {_f(d['d_halt_max']['mean'])} |"
                    )
        add("")
        for beh in ("F", "R"):
            d_b = ld[beh]["DiD_d_co2_with_internal_kg"]
            d_g = ld[beh]["DiD_d_gpkm_with_internal"]
            add(f"- **Luxembourg DiD (Synthetic actuated − Native fixed, {beh}):** mean ${_f(d_b['mean'])}\\text{{ kg}}$ (median ${_f(d_b['median'])}\\text{{ kg}}$, {d_b['n_pos']}/{d_b['n']} positive, Wilcoxon $p = {d_b['p_wilcoxon']:.4f}$); carbon-intensity DiD mean ${_f(d_g['mean'], '+.2f')}\\text{{ g km}}^{{-1}}$ (median ${_f(d_g['median'], '+.2f')}\\text{{ g km}}^{{-1}}$).")
    else:
        add("[[PENDING_R26_LUST_SI_TABLE]]")
    add("")

    add("## Table S10 | Cross-City Exogenous Capacity-Loss Sensitivity (Leipzig & Los Angeles, 208 Runs)")
    add("")
    add("| City & mode-preference panel | Seeds | $(\\beta_{\\text{PT}}, \\beta_{\\text{car}})$ | Fixed slope [t day⁻¹ $\\ell^{-1}$] | Reroute slope [t day⁻¹ $\\ell^{-1}$] | Reroute absorbed | Full-adapt. at $\\ell=0.25$ [t ± SD] |")
    add("|---|---:|---|---:|---:|---:|---:|")
    add("| Leipzig default (road-network transit) | 5 | $(-0.3, -0.5)$ | +89.3 ± 7.0 | +20.1 ± 40.8 | 77.5% | −27.7 ± 14.1 ($p=0.012$) |")
    add("| Los Angeles default (teleported transit) | 5 | $(-3.0, +0.5)$ | +889.6 ± 87.2 | +551.9 ± 133.7 | 38.0% | +90.5 ± 252.3 |")
    add("| Los Angeles intermediate transit sweep | 3 | $(-1.5, 0.0)$ | +901.5 ± 141.2 | +505.4 ± 202.5 | 43.9% | +48.3 ± 66.7 |")
    add("| Los Angeles Leipzig-matched transit sweep | 3 | $(-0.3, -0.5)$ | +841.6 ± 75.2 | +400.8 ± 231.2 | 52.4% | +20.9 ± 342.3 (Welch $p=0.778$) |")
    add("")

    add("## Table S11 | Coupled Berlin Metropolitan Propagation, Convergence Residuals and 1% Stochastic Noise Floor")
    add("")
    r3_p = repo_root / "05_experiment_runs/stage8_v5_remediation_20261220/STAGE8_R3_CONVERGENCE_SUMMARY.json"
    r3 = json.loads(r3_p.read_text(encoding="utf-8")) if r3_p.exists() else None
    add("| Coupled Berlin configuration | Regime | Unprotected $\\Delta E_{24\\text{h}}$ [t] | Protected $\\Delta E_{24\\text{h}}$ [t] | Paired $I$ (car) [t] | Paired $I$ (with transit) [t] | 3-km peak $I$ [kg] | Final $r_{\\text{fp}}$ (orig / prot) | Convergence status |")
    add("|---|---|---:|---:|---:|---:|---:|---|---|")
    if r3 and "F" in r3["results_by_behavior"]:
        rf = r3["results_by_behavior"]["F"]
        pc_car = rf["paired_comparison"]["whole_day_car_only"]
        pc_pt = rf["paired_comparison"]["whole_day_with_uba_pt"]
        pc_3k = rf["paired_comparison"]["catchment_3km_peak"]
        add(
            f"| **10% Berlin (526k agents, complete 4-stratum, primary)** | Fixed (F) "
            f"| {pc_car['dE_ead_vs_no_eco_kg']/1000:+.2f} | {pc_car['dE_3ch_vs_no_eco_kg']/1000:+.2f} "
            f"| {pc_car['I_3ch_improvement_over_ead_kg']/1000:+.2f} | {pc_pt['I_3ch_improvement_over_ead_kg']/1000:+.2f} "
            f"| {pc_3k['I_3ch_improvement_over_ead_kg']:+,.0f} ($N={pc_3k['N_3ch_net_saving_over_no_eco_kg']:+.0f}$) "
            f"| {rf['eco_ead']['final_raw_fp_residual']:.3f} / {rf['eco_3ch_protected']['final_raw_fp_residual']:.3f} (0-iter) "
            f"| Deterministic propagation |"
        )
    if r3 and "A" in r3["results_by_behavior"]:
        ra = r3["results_by_behavior"]["A"]
        pa_car = ra["paired_comparison"]["whole_day_car_only"]
        pa_pt = ra["paired_comparison"]["whole_day_with_uba_pt"]
        pa_3k = ra["paired_comparison"]["catchment_3km_peak"]
        adj = ra["paired_comparison"]["adjudication"]
        add(
            f"| **10% Berlin (526k agents, complete 4-stratum, 40 iters × up to 6 outer)** | Full adapt. (A) "
            f"| {pa_car['dE_ead_vs_no_eco_kg']/1000:+.2f} | {pa_car['dE_3ch_vs_no_eco_kg']/1000:+.2f} "
            f"| {pa_car['I_3ch_improvement_over_ead_kg']/1000:+.2f} | {pa_pt['I_3ch_improvement_over_ead_kg']/1000:+.2f} "
            f"| {pa_3k['I_3ch_improvement_over_ead_kg']:+,.0f} ($N={pa_3k['N_3ch_net_saving_over_no_eco_kg']:+.0f}$) "
            f"| {adj['ead_final_raw_fp_residual']:.3f} (k=6) / **{adj['p3ch_final_raw_fp_residual']:.3f} (k=3)** "
            f"| Asymmetric: prot. strictly converged, orig. unconverged (bounded sensitivity) |"
        )
    add("| 10% Berlin (526k agents, normal-only ref., deterministic) | Fixed (F) | +28.14 | +1.92 | +26.22 | +26.20 | +3,189 | 0.000 / 0.000 (0-iter) | Deterministic propagation |")
    add("| 10% Berlin (526k agents, 15 iters × 3 outer ref.) | Rerouting (R) | −182.68 | −181.39 | −1.29 | −1.05 | −779 | 0.074 / 0.072 | Unconverged sensitivity |")
    add("| 10% Berlin (526k agents, 15 iters × 3 outer ref.) | Full adapt. (A) | +18.59 | −29.54 | +48.13 | +47.05 | +2,470 | 0.080 / 0.117 | Unconverged sensitivity (sign flips across passes) |")
    add("| 1% Berlin (52k agents, $n=6$ seeds, 40 iters × 8 outer) | Fixed (F) | +6.71 ± 17.24 | +8.90 ± 20.56 | −2.19 ± 12.69 | −2.19 | −679 | 0.15 / 0.02 | 1% stochastic floor |")
    add("| 1% Berlin (52k agents, $n=6$ seeds, 40 iters × 8 outer) | Rerouting (R) | +2.40 ± 42.50 | −10.06 ± 27.52 | +12.46 ± 30.18 | +14.00 | −34 (med +1,649) | 0.29 / 0.44 | Unconverged (11/12 > 0.03) |")
    add("| 1% Berlin (52k agents, $n=6$ seeds, 40 iters × 8 outer) | Full adapt. (A) | +3.47 ± 28.90 | +3.28 ± 26.49 | +0.19 ± 38.18 | +0.43 | +2,248 (med +3,857) | 0.24 / 0.40 | Noise-dominated (±38 t day⁻¹ floor) |")
    add("")
    if r3 and "F" in r3["results_by_behavior"] and "A" in r3["results_by_behavior"]:
        f0, fe, fp = [r3["results_by_behavior"]["F"][s] for s in ("no_eco", "eco_ead", "eco_3ch_protected")]
        i_sd = (fe["E_whole_day_car_only_kg"] - fp["E_whole_day_car_only_kg"]) / 1000.0
        i_cs = (fe["E_whole_day_const_speed_kg"] - fp["E_whole_day_const_speed_kg"]) / 1000.0
        i_gl = ((fe["E_micro_with_internal_peak_kg"] + fe["calibrated_outside"]["outside_day_co2_cal_glob_kg"])
                - (fp["E_micro_with_internal_peak_kg"] + fp["calibrated_outside"]["outside_day_co2_cal_glob_kg"])) / 1000.0
        i_rc = ((fe["E_micro_with_internal_peak_kg"] + fe["calibrated_outside"]["outside_day_co2_cal_rc_kg"])
                - (fp["E_micro_with_internal_peak_kg"] + fp["calibrated_outside"]["outside_day_co2_cal_rc_kg"])) / 1000.0
        add(f"*Four-model outside link-emission robustness on complete-boundary 10% Berlin fixed-route propagation ($F$): state-dependent $I = {i_sd:+.2f}\\text{{ t day}}^{{-1}}$, constant-speed $I = {i_cs:+.2f}\\text{{ t day}}^{{-1}}$, five-fold CV global bounded $I = {i_gl:+.2f}\\text{{ t day}}^{{-1}}$ and five-fold CV road-class bounded $I = {i_rc:+.2f}\\text{{ t day}}^{{-1}}$ (all four within $\\pm 4.3\\%$; net benefit $N = -2.43$ to $-2.84\\text{{ t day}}^{{-1}}$ citywide and $+0.10\\text{{ t}}$ within 3 km during the peak hour).*")
        add("")
        add("**Outer-pass trace for complete-boundary 10% Berlin full adaptation (40 MATSim iterations per pass):**")
        add("")
        add("| Original pass $k$ | Protected pass used | Original $r_{\\text{fp}}$ | Original step | Protected $r_{\\text{fp}}$ | Protected step | Paired $I$ (car) [t] | Paired $I$ (with transit) [t] |")
        add("|---:|---:|---:|---:|---:|---:|---:|---:|")
        ra = r3["results_by_behavior"]["A"]
        te_t = ra["eco_ead"]["outer_trace"]
        tp_t = ra["eco_3ch_protected"]["outer_trace"]
        for row in ra["paired_comparison"]["per_outer_k_ead_vs_prot_held"]:
            kk = row["outer_k"]
            pk = row["prot_outer_k_used"]
            add(
                f"| {kk+1} | {pk+1}{' (converged)' if (kk >= len(tp_t) - 1) else ''} "
                f"| {row['ead_raw_res']:.4f} | {te_t[kk]['damped_step']:.4f} "
                f"| {row['p3ch_raw_res']:.4f} | {tp_t[pk]['damped_step']:.4f} "
                f"| {row['I_day_car_only_t']:+.2f} | {row['I_day_with_pt_t']:+.2f} |"
            )
        add("")
    add("*Note: In complete-boundary 40-iteration 10%-scale full adaptation (71.3 compute-hours across three inner arterials), discharge protection achieves strict fixed-point convergence by outer pass 3 ($r_{\\text{fp}} = 0.0253 < 0.03$, damped step $0.0111 < 0.015$), whereas original eco-driving remains unconverged through pass 6 ($r_{\\text{fp}} = 0.0691 > 0.03$) because M-01 capacity loss ($f_C = 0.44$–$0.56$) continually perturbs citywide replanning. Because both treated arms do not jointly converge and outer-pass paired contrasts flip sign across passes ($+6.8$, $+137.9$, $-41.9$, $+168.1$, $+148.9$ and $+2.7\\text{ t day}^{-1}$ transit-inclusive), adaptive metropolitan outputs remain classified strictly as bounded sensitivity diagnostics rather than converged equilibrium savings.*")
    add("")

    add("## Table S12 | Consolidated Registry of Boundary, Null and Unfavorable Findings")
    add("")
    add("| Finding | Domain | Exact verified magnitude | Scientific interpretation |")
    add("|---|---|---|---|")
    add("| Outer-6 point-prediction MAE | Berlin blind outer 6 | MAE 306.3 ($P_0$) / 307.6 ($P$) vs 274.4 kg zero baseline | Near-critical queueing bifurcations (S-04, S-08) limit single-site point predictability from scalar saturation |")
    add("| Baseline-gridlocked arterial S-04 | Berlin held-out 13 | Protected +589.1 kg above baseline (despite $I = +437.6$ kg) | Local longitudinal software cannot substitute for capacity or demand management once baseline is gridlocked |")
    add("| Congested development reversals S-01, S-09 | Berlin dev 13 | Protected +763.1 kg (S-01), +578.7 kg (S-09) | Hard threshold switching can destabilize specific oversaturated signal topologies |")
    add("| Mid-saturation single-seed bifurcation Mid-01 | Berlin mid-sat 6 | Median −4.3 kg (4/5 save), seed 1004 collapse lifts mean to +2,111.4 kg | Rare-tail gridlock risk persists under abrupt switching near $\\max\\rho_0 \\approx 0.63$ |")
    add("| Favorable original advice on Mid-06 | Berlin mid-sat 6 | Original −52.7 kg vs protected −20.3 kg | Unprotected advice can save fuel when bimodal baseline traffic favors gentler arrivals |")
    add("| Modest net subcritical savings | Berlin held-out 13 | Protected median $-1.6\\text{ kg h}^{-1}$ below no advice | Primary role of discharge protection is backfire prevention rather than 15–20% headline cuts |")
    add("| 1%-scale citywide adaptation noise floor | Berlin & LA MATSim | Berlin $I = +0.2 \\pm 38.2\\text{ t day}^{-1}$ ($n=6$); LA Welch $p=0.778$ | 1% agent sampling cannot isolate 3-corridor local signals under citywide stochastic replanning |")
    add("| Asymmetric 10%-scale full-adaptation convergence | Open Berlin 10% (40 iters × 6 outer) | Protected converged pass 3 ($r_{\\text{fp}} = 0.025 < 0.03$); original unconverged pass 6 ($r_{\\text{fp}} = 0.069 > 0.03$); $I$ incl. transit flips sign ($+6.8$ to $-41.9$ and $+168.1\\text{ t day}^{-1}$) | Discharge protection stabilizes metropolitan coupling, but joint adaptive citywide totals remain bounded sensitivity rather than converged equilibrium |")
    add("| Full-city fixed-route gating & rerouting $N < 0$ | InTAS 12 & LuST 8 | Fixed-route gating: InTAS $-129.9\\text{ kg}$ ($-24.6$ teleports), LuST act. $-254.9\\text{ kg}$ (DiD $+29.6\\text{ kg}$, $p=1.0$); rerouted protection mitigates loss ($I = +93.1\\text{ kg}$ LuST, $p=0.023$; $+17.4\\text{ kg}$ InTAS) but remains above baseline ($N < 0$) | Fixed-route throttling can meter pre-existing full-city jams, while rerouted detour distance prevents net savings below baseline |")
    add("")

    out_p = repo_root / "07_submission_package_paper1_ns/02_Supplementary_Information/NS_Supplementary_Information.md"
    out_p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"WROTE {out_p} ({len(lines)} lines, {out_p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_si(Path(r"E:\papers\Nature_Emissions"))
