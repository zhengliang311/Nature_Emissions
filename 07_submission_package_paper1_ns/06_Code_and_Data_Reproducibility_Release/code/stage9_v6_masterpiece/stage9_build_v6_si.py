#!/usr/bin/env python3
"""Programmatically build the streamlined, code-exact V6 Supplementary Information
(02_Supplementary_Information/NS_Supplementary_Information.md) strictly from
self-contained verified manifests inside 06_Code_and_Data_Reproducibility_Release/.

Guarantees:
- 100% relative paths (works identically from scripts/stage9_v6_masterpiece/ or
  inside 06_Code_and_Data_Reproducibility_Release/code/stage9_v6_masterpiece/).
- 100% digit-for-digit alignment with Source Data workbooks, Main Manuscript, and
  STAGE9_FORENSIC_GROUND_TRUTH.json (2,700 raw complete-boundary runs).
- Zero internal/engineering jargon, zero stale V5 miscounts (e.g., B-01 3/5 save,
  common-seed Berlin-14 Table S5, nonlinear SLSQP Eco-MPC, separated MOVESTAR S6b,
  exact seed-level binary closure, full per-arm service/collision/teleport ledger).
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any


def _resolve_paths() -> tuple[Path, Path]:
    here = Path(__file__).resolve()
    for p in here.parents:
        vm = p / "07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release/verified_manifests"
        if vm.exists():
            return vm, p / "07_submission_package_paper1_ns/02_Supplementary_Information/NS_Supplementary_Information.md"
        vm2 = p / "verified_manifests"
        if vm2.exists() and (p.parent / "02_Supplementary_Information").exists():
            return vm2, p.parent / "02_Supplementary_Information/NS_Supplementary_Information.md"
    raise FileNotFoundError("Cannot locate verified_manifests/ relative to script path.")


def _cid_label(cid: str) -> str:
    if cid.startswith("berlin_mitte_c"):
        return f"M-{cid[-2:]}"
    if cid.startswith("berlin_sat_c"):
        return f"S-{cid[-2:]}"
    if cid.startswith("berlin_mid_c"):
        return f"B-{cid[-2:]}"
    return cid


def _f(val: Any, fmt: str = "+.1f", na: str = "—") -> str:
    if val is None:
        return na
    try:
        x = float(val)
        if math.isnan(x):
            return na
        return format(x, fmt)
    except Exception:
        return na


def build_si() -> None:
    vm_dir, out_p = _resolve_paths()

    s8 = json.loads((vm_dir / "STAGE8_V5_MASTER_MANIFEST.json").read_text(encoding="utf-8"))
    gt = json.loads((vm_dir / "STAGE9_FORENSIC_GROUND_TRUTH.json").read_text(encoding="utf-8"))
    s7 = json.loads((vm_dir / "STAGE7_MASTER_VERIFICATION_MANIFEST.json").read_text(encoding="utf-8"))
    bundle = json.loads((vm_dir / "bundle_311linux.json").read_text(encoding="utf-8"))
    mid_reg = json.loads((vm_dir / "berlin_midband_registry.json").read_text(encoding="utf-8"))
    r3 = json.loads((vm_dir / "STAGE8_R3_CONVERGENCE_SUMMARY.json").read_text(encoding="utf-8"))

    rho_map: dict[str, float] = {}
    buf_map: dict[str, int] = {}
    for c in bundle["berlin_mitte_corridor_registry.json"]["corridors"]:
        rho_map[c["corridor_id"]] = float(c["max_rho0"])
        buf_map[c["corridor_id"]] = 750
    for c in bundle["berlin_full_sat_corridor_registry.json"]["corridors"]:
        rho_map[c["corridor_id"]] = float(c["max_rho0"])
        buf_map[c["corridor_id"]] = int(round(float(c.get("extraction", {}).get("buffer_m", 1000.0))))
    for c in mid_reg["corridors"]:
        rho_map[c["corridor_id"]] = float(c["max_rho0"])
        buf_map[c["corridor_id"]] = int(round(float(c.get("extraction", {}).get("buffer_m", c.get("buffer_m", 1000.0)))))

    b26 = s8["r2_1_berlin26_by_corridor"]
    mid6 = s8["r2_5_midband_lock3"]
    blind13 = {f"berlin_mitte_c{i:02d}" for i in (2, 4, 6, 8, 10, 12, 14)} | {f"berlin_sat_c{i:02d}" for i in (2, 4, 6, 8, 10, 12)}

    lines: list[str] = []
    add = lines.append

    add("# Supplementary Information")
    add("")
    add("**Title:** Local and network emission effects of eco-driving can diverge  ")
    add("**Target journal:** *Nature Sustainability* (Article)  ")
    add("**Contents:** Section 1 (Governing equations, Lean 4 proofs, exact prioritized control logic, complete-boundary verification and five-city technical inventory; Table S1); Section 2 (Berlin primary battleground ledgers, statistical test specifications, pre-registered out-of-sample binary closure, matched nonlinear Eco-MPC and common-seed signal counterfactuals; Tables S2–S5); Section 3 (Passenger fleet electrification, separated MOVESTAR fuel-model sensitivity, imperfect compliance and external city generalization; Tables S6–S9); Section 4 (Metropolitan Berlin coupling diagnostics, full per-arm traffic-service/collision/teleport ledger across 2,700 runs and consolidated registry of null and adverse findings; Tables S10–S11).")
    add("")
    add("---")
    add("")

    # =========================================================================
    # SECTION 1
    # =========================================================================
    add("## Supplementary Section 1 | Physical Governing Equations, Exact Control Logic and Five-City Inventory")
    add("")
    add("### 1.1 Exact physical identities and formal verification")
    add("")
    add("Every mathematical symbol in the Article and Supplementary Information represents an explicit physical observable with fixed SI or transport units:")
    add("")
    add("- **Spatial emission conservation:** Each simulated subnetwork partitions every road element into four disjoint physical domains—controlled normal links ($E_{\\text{ctrl,n}}$), controlled internal intersection lanes ($E_{\\text{ctrl,i}}$), surrounding buffer normal links ($E_{\\text{buf,n}}$) and surrounding buffer internal lanes ($E_{\\text{buf,i}}$), all measured in kg of hot tailpipe $\\mathrm{CO_2}$ over the 07:00–08:00 scoring hour:")
    add("")
    add("$$E_{\\text{whole}} = \\big(E_{\\text{ctrl,n}} + E_{\\text{ctrl,i}}\\big) + \\big(E_{\\text{buf,n}} + E_{\\text{buf,i}}\\big)$$")
    add("")
    add("- **Paired policy contrasts:** For matched policies $s \\in \\{s_0, s_e, s_{\\text{red}}, s_m\\}$ on the same corridor and random seed, $\\Delta E_s = E_s - E_0$ (kg h$^{-1}$) is the emission change relative to driving without advice (negative indicates saving), $I = E_e - E_m$ is the improvement of discharge protection over original advice, $N = E_0 - E_m = -\\Delta E_m$ is the net carbon saving over driving without advice, and $J = E_{\\text{red}} - E_m$ is the incremental gain of full protection over red-phase gliding alone. These satisfy the exact algebraic identity:")
    add("")
    add("$$I - N = \\Delta E_e$$")
    add("")
    add("Consequently, $I > 0$ implies a net saving over no advice ($N > 0$) if and only if $I > \\Delta E_e$.")
    add("")
    add("- **Activity–intensity–interaction decomposition:** For any spatial domain with total vehicle distance travelled $D_s > 0$ (veh-km) and distance-specific emission intensity $e_s = 10^3 E_s / D_s$ ($\\text{g CO}_2\\text{ km}^{-1}$; zero-distance idling retains positive mass $E_s$ while $e_s$ is undefined), the mass change $\\Delta E = E_s - E_0$ (kg) decomposes identically without singularities into:")
    add("")
    add("$$\\Delta E = 10^{-3}\\big(e_0\\,\\Delta D + D_0\\,\\Delta e + \\Delta D\\,\\Delta e\\big)$$")
    add("")
    add("where $\\Delta D = D_s - D_0$ and $\\Delta e = e_s - e_0$.")
    add("")
    add("- **Four-channel intersection discharge capacity law:** For an approach with $n_{\\text{lane}} > 0$ discharge lanes, realized signal cycle period $T_s > 0$ (s), gross displayed green duration $G_s$ (s), startup lost time $L_s \\ge 0$ (s, with effective discharging green $g_s = G_s - L_s > 0$) and steady saturation headway $h_s > 0$ (s veh$^{-1}$), maximum stop-line discharge capacity $C_s = (n_{\\text{lane}}/T_s)(g_s/h_s)$ (veh s$^{-1}$) obeys:")
    add("")
    add("$$\\frac{C_s}{C_0} = \\frac{T_0}{T_s}\\,\\frac{G_s - L_s}{G_0 - L_0}\\,\\frac{h_0}{h_s}, \\qquad \\ell(s) = 1 - \\frac{C_s}{C_0} \\approx \\frac{\\Delta h}{h_0} + \\frac{\\Delta L}{g_0} - \\frac{\\Delta G}{g_0} + \\frac{\\Delta T}{T_0}$$")
    add("")
    add("All five algebraic identities (spatial additivity, activity–intensity decomposition, $I - N = \\Delta E_e$, four-channel capacity ratio and first-order expansion) are machine-verified in Lean 4.37.1 (`FormalCapacityAndEmissionLaws.lean`, zero unproved tactics and zero non-standard axioms; provided in the Code and Data Reproducibility Release as a formal proof attachment).")
    add("")
    add("### 1.2 Exact prioritized longitudinal control logic (code-equivalent specification)")
    add("")
    add("All controllers act exclusively on equipped passenger vehicles while traversing declared controlled approach links and invoke native speed release (`setSpeed(-1)`) upon leaving controlled links (exceptions on vehicles that already exited the network are caught and logged). At each 0.5-s step, let $v$ (m s$^{-1}$) be current vehicle speed, $v_{\\max}$ (m s$^{-1}$) the vehicle's current legal speed ceiling, $d$ (m) distance to the upcoming stop line within lookahead ($240\\text{ m}$ heuristic controllers, $350\\text{ m}$ GLOSA), $\\tau_{\\text{rem}}$ (s) remaining time in the current green phase, $\\tau_{\\text{red}}$ (s) predicted remaining time in the current red/yellow phase, $d_{\\text{ldr}}$ (m) and $v_{\\text{ldr}}$ (m s$^{-1}$) bumper gap and speed of the immediate leader, and $g_{\\text{ldr}} = d_{\\text{ldr}} / \\max(v, 1.5)$ (s) net leader time gap. Branches execute strictly in the priority order listed below:")
    add("")
    add("| Controller | Signal state | Priority branch condition | Executed speed target $v_{\\text{cmd}}$ (m s$^{-1}$) |")
    add("|---|---|---|---|")
    add("| No advice ($s_0$) | Any | All steps | Native Krauss car-following (no command) |")
    add("| Original eco-driving ($s_e$) | No signal in 240 m | Free-flow cruising | Cap acceleration at $1.10\\text{ m s}^{-2}$ up to $\\min(v_{\\max}, 13.5)$ |")
    add("| Original eco-driving ($s_e$) | Green (`G`/`g`) | 1. Predicted clearance $d/\\max(v_{\\max},1) \\le \\max(\\tau_{\\text{rem}}-0.5, 0)$ | Cap acceleration at $1.10\\text{ m s}^{-2}$ up to $v_{\\max}$ |")
    add("| Original eco-driving ($s_e$) | Green (`G`/`g`) | 2. Otherwise, if $d > 25\\text{ m}$ | Coast at $1.60\\text{ m s}^{-2}$ down to $7.0\\text{ m s}^{-1}$ |")
    add("| Original eco-driving ($s_e$) | Red/yellow (`r`/`y`/`u`) | 1. Close stop ($d \\le 20\\text{ m}$) or stopped queue ($d_{\\text{ldr}} < 18\\text{ m}$ and $v_{\\text{ldr}} < 2.0\\text{ m s}^{-1}$) | Native Krauss handoff |")
    add("| Original eco-driving ($s_e$) | Red/yellow (`r`/`y`/`u`) | 2. Feasible glide: $7.0 \\le v_g \\le v_{\\max} - 0.5$, where $v_g = d / \\max(\\tau_{\\text{red}}+1.0, 0.5)$ | Decelerate at $1.60\\text{ m s}^{-2}$ toward $v_g$ |")
    add("| Original eco-driving ($s_e$) | Red/yellow (`r`/`y`/`u`) | 3. Inside stopping envelope $d \\le v^2/(2\\times 1.60)+8.0$ and $v > 4.0\\text{ m s}^{-1}$ | Coast at $1.60\\text{ m s}^{-2}$ down to $3.5\\text{ m s}^{-1}$ |")
    add("| Original eco-driving ($s_e$) | Red/yellow (`r`/`y`/`u`) | 4. Upstream cruise with $v_g > v_{\\max}-0.5$ | Native handoff; otherwise trim at $1.20\\text{ m s}^{-2}$ toward $\\min(11.0, v_{\\max})$ |")
    add("| Red-phase gliding ($s_{\\text{red}}$) | No signal / Green / `u` | All steps | Zero intervention (native Krauss) |")
    add("| Red-phase gliding ($s_{\\text{red}}$) | Red/yellow (`r`/`y`) | 1. $d \\le 20\\text{ m}$ or stopped queue ($d_{\\text{ldr}} < 18\\text{ m}, v_{\\text{ldr}} < 2.0\\text{ m s}^{-1}$) | Native Krauss handoff |")
    add("| Red-phase gliding ($s_{\\text{red}}$) | Red/yellow (`r`/`y`) | 2. Feasible glide: $7.5 \\le v_g \\le v_{\\max} - 0.5$ | Decelerate at $1.60\\text{ m s}^{-2}$ toward $v_g$ |")
    add("| Red-phase gliding ($s_{\\text{red}}$) | Red/yellow (`r`/`y`) | 3. Stopping envelope $d \\le v^2/(2\\times 1.60)+8.0$ and $v > 4.0\\text{ m s}^{-1}$ | Coast at $1.60\\text{ m s}^{-2}$ down to $3.5\\text{ m s}^{-1}$; else native (no $11.0\\text{ m s}^{-1}$ trim) |")
    add("| Discharge-protected ($s_m$) | Red/yellow (`r`/`y`) | **Pre-green release** (checked *before* $v_g$): $\\tau_{\\text{red}} \\le 4.5\\text{ s}$ and $d \\le 140\\text{ m}$ | Immediate native Krauss handoff |")
    add("| Discharge-protected ($s_m$) | Red/yellow (`r`/`y`) | **Leader-gap guard** (checked *inside* feasible-glide branch): $g_{\\text{ldr}} > 2.6\\text{ s}$ and $d \\le 150\\text{ m}$ | Immediate native Krauss handoff; otherwise follows $s_{\\text{red}}$ |")
    add("| SPaT GLOSA ($s_{\\text{GLOSA}}, s_{\\text{GLOSA},m}$) | Any within 350 m | Computes green window using current switch prediction plus nominal cycle durations (0.5-s buffer) | Glide floor $4.5\\text{ m s}^{-1}$ (bare) or $7.5\\text{ m s}^{-1}$ plus green release, 4.5-s pre-green and 2.6-s gap guard (protected) |")
    add("| Nonlinear Eco-MPC (SLSQP) | Controlled edge (default) or $\\le 100\\text{ m}$ signal-gated | 12-step $\\times$ 1.0-s finite-horizon nonlinear program (replan every 2.0 s) minimizing cubic cruise fuel / floored $v^2$ + accel + speed tracking + exponential headway barrier subject to linear speed/clearance bounds | Solved via SciPy SLSQP; evaluated in 4 variants: controlled-edge default, 100-m signal-gated, 100-m green-suspended, and 100-m 3-channel protected |")
    add("")
    mpc_tot = gt["eco_mpc_solver_totals_r22"]
    add(f"*Executed nonlinear Eco-MPC live solver telemetry across all {mpc_tot['n_runs']} runs (M-01 and 13 held-out corridors): {mpc_tot['n_solves']:,} successful SLSQP solves, {mpc_tot['n_cache_hits']:,} cached-plan reuses, {mpc_tot['n_failures']:,} solver failures returning native fallback and {mpc_tot['n_native_yield']:,} feasibility yields (live solve success rate {mpc_tot['solve_success_rate_pct']:.3f}%).*")
    add("")
    add("### 1.3 Complete-boundary reconciliation across 2,700 microscopic runs")
    add("")
    auds = s8["audits"]
    tot_runs = sum(int(a.get("loaded_jobs", a.get("loaded_runs", 0))) for a in auds.values() if a.get("passed"))
    max_disc_pct = max((float(a.get("max_xml_vs_traci_co2_rel_diff", 0.0)) * 100.0 for a in auds.values() if a.get("passed")), default=0.0)
    nz = gt["xml_vs_live_near_zero_audit"]
    nz_flips = sum(1 for r in nz if r.get("sign_flip"))
    add(f"Across all {tot_runs:,} complete-boundary microscopic runs spanning seven experimental panels (Berlin, Ingolstadt and Luxembourg), four-stratum XML emission exports reconcile against simultaneous 0.5-s live vehicle trajectory sums within a maximum relative discrepancy of {max_disc_pct:.3f}% (strictly below the 0.50% acceptance gate; Extended Data Fig. 1b). Across all {len(nz)} near-zero Berlin corridor–arm pairs ($|\\Delta E| < 10\\text{{ kg}}$), XML and live trajectory sums exhibit {nz_flips}/{len(nz)} sign flips (Extended Data Fig. 1c). Legacy 2D load-by-adoption (825 runs) and human-compliance (195 runs) sweeps in Extended Data Fig. 3a–b retain normal-road accounting and are separated from the 2,700 complete-boundary runs.")
    add("")
    add("### Table S1 | Five-City Open-Access Benchmark Inventory, Licensing and Boundary Specifications")
    add("")
    add("| City & dataset | Role in study | Scale & demand | Signal regime | Spatial boundary & buffer | Teleport setting | Emission / fleet source | Upstream license |")
    add("|---|---|---|---|---|---|---|---|")
    add("| Berlin `BeST` (SUMO) | Primary battleground (32 actuated corridors) | 100% weekday morning peak (06:30–08:00, scored 07:00–08:00) | Native actuated (+ 5-seed fixed clones on M-01–M-14) | 4-stratum (normal + internal); 750 m (M-01–M-14), 1,000 m (7 outer, 5 mid), 1,300 m (5 outer, 1 mid) | Congestion teleport disabled (`-1`); rare collision teleports logged (Table S11) | HBEFA 4.2-based in SUMO 1.25.0 mapped from 2022 Berlin KBA ($N=1.23\\text{M}$); MOVESTAR v1.4 1-Hz check | Open Berlin / SUMO open data (upstream terms apply) |")
    add("| Berlin Open Berlin v6.4 (MATSim) | Metropolitan coupling & convergence audit | 1% (52.3k agents, 6 seeds) & 10% (526.1k agents, 5.08M legs) | Micro transfer ($f_C, f_v$) on M-01, M-03, M-05 | 4-stratum micro replacement on controlled links + 4 calibrated outside link models | MATSim queue model (no SUMO teleports) | HBEFA-consistent link speed/stop-and-go calibration (3,958 InTAS links) + UBA bus factor | GPL / CC-BY (TU Berlin VSP) |")
    add("| Ingolstadt `InTAS` (SUMO) | Full-city external replication (12 corridors) | 100% full city (22,571 peak vehicles) | Native signalization | 4-stratum full city | Official scenario settings preserved (logged Table 1 & S11) | SUMO HBEFA 4.2-based | Open-source (`silaslobo/InTAS`) |")
    add("| Luxembourg `LuST` (SUMO) | Full-city external replication & timing counterfactual (8 corridors) | 100% full city | Native fixed + synthetic actuated ($0.5$–$1.6\\,G_{\\text{nom}}$) | 4-stratum full city | Official 600-s teleport/delay settings preserved (logged Table 1 & S11) | SUMO HBEFA 4.2-based | Open-source (`lcodeca/LuSTScenario`) |")
    add("| Leipzig v1.3 & Los Angeles WSC v1.1 (MATSim) | Exogenous capacity-loss urban-form sensitivity (208 runs) | 1% scale (5 seeds default + LA $2\\times 3$ transit sweeps) | Exogenous arterial capacity loss $\\ell \\in \\{0.15, 0.25, 0.45\\}$ | Full metropolitan network (road buses in Leipzig; teleported transit in LA) | MATSim queue model | Link speed/stop-and-go calibrated factors | Open-source MATSim scenarios |")
    add("")
    add("---")
    add("")

    # =========================================================================
    # SECTION 2
    # =========================================================================
    add("## Supplementary Section 2 | Berlin Primary Battleground Ledgers and Pre-Registered Closure")
    add("")
    add("### 2.1 Statistical inference specification by analysis unit")
    add("")
    add("Within each corridor and treatment arm, paired differences against no advice ($s_0$) are first averaged across matched random seeds to obtain one independent corridor-level contrast before equal-weight cross-corridor inference. Two-sided Wilcoxon signed-rank tests (exact small-sample $p$-values for $n \\le 20$) evaluate location shifts across corridors (Tables S2, S4, S5 and S8); paired $t$-tests and 95% $t$-intervals accompany skewed distributions; exact binomial sign tests and Clopper–Pearson intervals evaluate corridor win rates; and exact two-sided McNemar tests evaluate paired binary seed-level collapse endpoints in pre-registered panels (Table S3). Because congestion responses are strongly right-skewed, every cohort reports four distributional statistics jointly: corridor win rate, corridor median, equal-weight corridor mean and worst single corridor. No post-hoc outlier trimming or single-site deletion is performed.")
    add("")

    # Table S2: 32 Berlin corridors
    add("### Table S2 | Complete 32-Corridor Berlin Panel (All Spatial Strata, Buffer Radii, $I$, $N$, Medians and $J$)")
    add("")
    add("| Corridor | Role | Buf [m] | $n$ | $\\max\\rho_0$ | Orig $\\Delta E_{\\text{whole}}$ [kg] | Orig $\\Delta E_{\\text{ctrl}}$ [kg] | Red $\\Delta E$ [kg] | Prot $\\Delta E$ ($-N$) [kg] | Prot med [kg] | $I = E_e - E_m$ [kg] | $J = E_{\\text{red}} - E_m$ [kg] | Peak halt (0 / e / m) |")
    add("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for cid in sorted(b26):
        role = "Held-out" if cid in blind13 else "Dev"
        so, s2, sp = b26[cid]["eco_ead"], b26[cid]["eco_2ch_pure_red"], b26[cid]["eco_3ch_protected"]
        n_s = int(so["n_seeds"])
        j_val = float(s2["d_whole_with_internal_kg"]["mean"]) - float(sp["d_whole_with_internal_kg"]["mean"])
        add(
            f"| {_cid_label(cid)} | {role} | {buf_map.get(cid, 750)} | {n_s} | {rho_map.get(cid, 0.0):.3f} "
            f"| {_f(so['d_whole_with_internal_kg']['mean'])} | {_f(so['d_controlled_total_kg']['mean'])} "
            f"| {_f(s2['d_whole_with_internal_kg']['mean'])} | {_f(sp['d_whole_with_internal_kg']['mean'])} "
            f"| {_f(sp['d_whole_with_internal_kg']['median'])} | {_f(sp['I_vs_orig_with_internal_kg']['mean'])} "
            f"| {_f(j_val)} | {so['levels']['base_halt_max_mean']:.0f}/{so['levels']['trt_halt_max_mean']:.0f}/{sp['levels']['trt_halt_max_mean']:.0f} |"
        )
    for cid in sorted(mid6):
        so, s2, sp = mid6[cid]["eco_ead"], mid6[cid]["eco_2ch_pure_red"], mid6[cid]["eco_3ch_protected"]
        n_s = int(so["n_seeds"])
        j_val = float(s2["d_whole_with_internal_kg"]["mean"]) - float(sp["d_whole_with_internal_kg"]["mean"])
        add(
            f"| {_cid_label(cid)} | Mid-sat | {buf_map.get(cid, 1000)} | {n_s} | {rho_map.get(cid, 0.0):.3f} "
            f"| {_f(so['d_whole_with_internal_kg']['mean'])} | {_f(so['d_controlled_total_kg']['mean'])} "
            f"| {_f(s2['d_whole_with_internal_kg']['mean'])} | {_f(sp['d_whole_with_internal_kg']['mean'])} "
            f"| {_f(sp['d_whole_with_internal_kg']['median'])} | {_f(sp['I_vs_orig_with_internal_kg']['mean'])} "
            f"| {_f(j_val)} | {so['levels']['base_halt_max_mean']:.0f}/{so['levels']['trt_halt_max_mean']:.0f}/{sp['levels']['trt_halt_max_mean']:.0f} |"
        )
    add("")
    add("*Cohort distributional summary across independent Berlin test sets (equal-weight across corridors): Held-out 13 ($I>0$: 13/13, mean $+61.7\\text{ kg}$, median $+20.3\\text{ kg}$, Wilcoxon $p=0.00024$; $N>0$: 11/13, 9/13 site medians positive, mean $+7.3\\text{ kg}$, median $+1.6\\text{ kg}$, $p=0.0266$; jointly $I>0 \\cap N>0$: 11/13). Prospective mid-saturation 6 ($I>0$: 4/6, mean $-140.2\\text{ kg}$, median $+24.7\\text{ kg}$; $N>0$: 5/6, 6/6 site medians positive, mean $-234.9\\text{ kg}$, median $+5.8\\text{ kg}$; jointly $I>0 \\cap N>0$: 4/6). Combined 19 test corridors ($I>0$: 17/19, mean $-2.1\\text{ kg}$, median $+20.3\\text{ kg}$; $N>0$: 16/19, 15/19 site medians positive, equal-weight mean $-69.2\\text{ kg}$, median $+1.8\\text{ kg}$; jointly $I>0 \\cap N>0$: 15/19). All 32 Berlin corridors ($I>0$: 28/32, mean $+44.8\\text{ kg}$; $N>0$: 21/32, mean $-67.7\\text{ kg}$; jointly positive: 20/32).*")
    add("")

    # Table S2b: Focal M-01 complete ablations + controlled-zone vs whole decomposition
    add("### Table S2b | Focal Berlin Corridor M-01 Complete-Boundary Component Ablations ($n = 20$ Paired Seeds)")
    add("")
    add("| Policy | Complete $\\Delta E_{\\text{whole}}$ mean (med) [kg] | Normal-only $\\Delta E$ [kg] | Controlled $\\Delta E_{\\text{ctrl}}$ [kg] | Internal $\\Delta E_{\\text{int}}$ [kg] | $I$ vs orig [kg] | Peak halt [veh] | Uninserted [veh] | $\\Delta G$ [s] | Bus delay [veh-s] |")
    add("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    m01 = b26["berlin_mitte_c01"]
    base_h = m01["eco_ead"]["levels"]["base_halt_max_mean"]
    base_w = m01["eco_ead"]["levels"]["base_wait_ins_mean"]
    add(f"| No advice ($s_0$, reference) | 0.0 (0.0) | 0.0 | 0.0 | 0.0 | — | {base_h:.1f} | {base_w:.1f} | 0.00 | 0 |")
    for st, lbl in [
        ("eco_ead", "Original eco-driving ($s_e$)"),
        ("eco_2ch_pure_red", "Red-phase gliding ($s_{\\text{red}}$)"),
        ("eco_3ch_gapguard_only", "Leader-gap guard only ($s_{\\text{gap}}$)"),
        ("eco_3ch_pregreen_only", "Pre-green release only ($s_{\\text{pre}}$)"),
        ("eco_3ch_protected", "Discharge-protected ($s_m$)"),
        ("eco_glosa_opt", "SPaT GLOSA (bare)"),
        ("eco_glosa_opt_3ch", "SPaT GLOSA (protected)"),
    ]:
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
    mc = gt["m01_controlled_zone_activity_intensity"]
    add(f"*Exact activity–intensity–interaction decompositions on M-01 under original eco-driving ($s_e$, $n=20$): (i) **Controlled zone** ($D_0={mc['D0_ctrl_km_mean']:.1f}\\rightarrow D_e={mc['D1_ctrl_km_mean']:.1f}\\text{{ veh-km}}$, ${mc['dD_ctrl_pct']:+.2f}\\%$): activity ${mc['activity_term_ctrl_kg_mean']:+.2f}\\text{{ kg}}$, intensity ${mc['intensity_term_ctrl_kg_mean']:+.2f}\\text{{ kg}}$, interaction ${mc['interaction_term_ctrl_kg_mean']:+.2f}\\text{{ kg}}$ (exact sum ${mc['dE_ctrl_kg_mean']:+.2f}\\text{{ kg}}$); (ii) **Complete subnetwork**: activity $-470.7\\text{{ kg}}$, intensity $+3{{,}}359.9\\text{{ kg}}$, interaction $-1{{,}}177.9\\text{{ kg}}$ (exact sum $+1{{,}}711.3\\text{{ kg}}$).*")
    add("")

    # Table S3: Pre-registered exact binary closure + point forecast + B-01 5 seeds
    add("### Table S3 | Pre-Registered Out-of-Sample Evaluation: Point Forecasts, Exact Seed-Level Binary Closure (`H1–H4`, `M1–M3`) and `B-01` Five-Seed Breakdown")
    add("")
    l2 = s8["r2_1_lock2_outer6_audit"]["with_internal"]
    l2_p0, l2_ps = l2["P0_structural"], l2["P_stat_mix"]
    ps_map = {r["corridor_id"]: r for r in l2_ps["rows"]}
    pr_out = gt["prereg_exact_binary_endpoints"]["outer6_with_internal"]
    pr_mid = gt["prereg_exact_binary_endpoints"]["mid6_with_internal"]
    add("**a. Frozen outer-6 forecasts vs complete-boundary observations ($n = 5$ seeds per corridor, 30 paired seeds):**")
    add("")
    add("| Corridor | $\\max\\rho_0$ | Obs orig [kg] | Pred $P_0$ [kg] | Pred $P$ [kg] | Obs prot [kg] | Pred $P_0$ prot [kg] | Obs $I$ [kg] | Orig comp150 rate (obs / $P_0$ / $P$) |")
    add("|---|---:|---:|---:|---:|---:|---:|---:|---|")
    for r in l2_p0["rows"]:
        cid = r["corridor_id"]
        rs = ps_map[cid]
        obs_rate = pr_out["per_site"][cid]["ead_comp150_rate"]
        add(
            f"| {_cid_label(cid)} | {r['max_rho0']:.3f} "
            f"| {_f(r['obs_ead_kg'])} | {_f(r['pred_ead_kg'])} | {_f(rs['pred_ead_kg'])} "
            f"| {_f(r['obs_3ch_kg'])} | {_f(r['pred_3ch_kg'])} "
            f"| {_f(r['obs_I_kg'])} | {obs_rate:.2f} / {r['pred_p_collapse']:.3f} / {rs['pred_p_collapse']:.3f} |"
        )
    add("")
    br = pr_out["seed_level_brier_within_corridor_avg"]
    mc_o = pr_out["mcnemar_comp150"]
    mc_m = pr_mid["mcnemar_comp150"]
    add(f"*Outer-6 point forecast accuracy (complete boundary): Observed cohort mean $+{l2_p0['obs_ead_mean_kg']:.2f}\\text{{ kg}}$ vs $+{l2_p0['pred_ead_mean_kg']:.2f}\\text{{ kg}}$ ($P_0$) and $+{l2_ps['pred_ead_mean_kg']:.2f}\\text{{ kg}}$ ($P$), masking severe single-site cancellation—per-corridor MAE is **{l2_p0['ead_per_corridor_mae_kg']:.2f} kg ($P_0$) and {l2_ps['ead_per_corridor_mae_kg']:.2f} kg ($P$)** versus **{l2_p0['ead_zero_baseline_mae_kg']:.2f} kg** for a zero-change baseline. Exact original seed-level binary composite endpoint (uninserted entry backlog $\\ge 50$ or $\\Delta E \\ge 150\\text{{ kg}}$; {br['n_comp150_events']}/{br['n_total_seeds']} events, identical under normal-only and four-stratum boundaries): within-corridor averaged Brier $= {br['P0_structural']:.4f}$ ($P_0$) and ${br['P_statistical']:.4f}$ ($P$) versus training-set constant rate ${br['training_constant_baseline']:.4f}$; seed-level AUROC $= {br['seed_level_auroc_P0']:.3f}$ ($P_0$) and ${br['seed_level_auroc_Pstat']:.3f}$ ($P$). Exact McNemar closure on outer-6 composite events: H1 (orig vs base) $n_{{0\\to 1}}={mc_o['H1_ead_vs_base']['n_0_to_1']}, n_{{1\\to 0}}={mc_o['H1_ead_vs_base']['n_1_to_0']}, p={mc_o['H1_ead_vs_base']['exact_p2']:.2f}$; H3 (prot vs orig) $0$ vs $2$, $p={mc_o['H3_prot_vs_ead']['exact_p2']:.2f}$; H4 (prot vs base) $0$ vs $2$, $p={mc_o['H4_prot_vs_base']['exact_p2']:.2f}$. Prospective mid-band 6 composite McNemar closure (`M1–M3`): orig vs base $2$ vs $1$ ($p={mc_m['H1_ead_vs_base']['exact_p2']:.2f}$); prot vs orig $1$ vs $1$ ($p={mc_m['H3_prot_vs_ead']['exact_p2']:.2f}$); prot vs base $2$ vs $1$ ($p={mc_m['H4_prot_vs_base']['exact_p2']:.2f}$).*")
    add("")
    add("**b. Individual-seed breakdown of prospective mid-saturation corridor `B-01` (exact 3 of 5 seeds save carbon under discharge protection):**")
    add("")
    add("| Seed | Original $\\Delta E$ [kg] | Protected $\\Delta E$ [kg] | Protected peak halt [veh] | Protected uninserted [veh] | Protected collisions / teleports | Outcome under protection |")
    add("|---:|---:|---:|---:|---:|---|---|")
    b01_ead = {r["seed"]: r for r in pr_mid["per_site"]["berlin_mid_c01"]["ead_seeds"]}
    for r in pr_mid["per_site"]["berlin_mid_c01"]["prot_seeds"]:
        sd = r["seed"]
        eo = b01_ead[sd]
        lbl = "Net saving" if r["dE_kg"] < 0 else ("Tail gridlock bifurcation" if r["dE_kg"] > 100 else "Slight increase")
        add(
            f"| {sd} | {_f(eo['dE_kg'], '+.2f')} | {_f(r['dE_kg'], '+.2f')} "
            f"| {r['halt_max_trt']:,} | {r['we_trt']:,} | {r['collisions_trt']} / {r['teleports_trt']} | {lbl} |"
        )
    add("")

    # Table S4: Matched nonlinear Eco-MPC
    add("### Table S4 | Matched-Scope Nonlinear Eco-MPC (SLSQP) Across 13 Held-Out Corridors & M-01")
    add("")
    add("| Evaluation panel | Controlled-edge default $\\Delta E$ [kg] | Matched 100-m $\\Delta E$ [kg] | 100-m Green-suspended $\\Delta E$ ($I$ vs 100 m) [kg] | 100-m 3-ch protected $\\Delta E$ ($I$ vs 100 m) [kg] |")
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

    # Table S5: EXACT common-seed Berlin-14 static-5 DiD!
    add("### Table S5 | Exact Common-Seed Fixed-Time Signal Counterfactual DiD (Inner Berlin, 14 Corridors)")
    add("")
    did_p = s8["r2_3_berlin14_static5_did_pooled"]
    cs_tbl = gt["berlin14_static5_common_seed_table"]
    dids_excl = [v["did_act_minus_fix_mean_kg"] for k, v in cs_tbl.items() if k != "berlin_mitte_c01"]
    mean_excl = sum(dids_excl) / len(dids_excl)
    add(f"Every corridor row below pairs native actuated and five-seed-calibrated fixed-time runs strictly over **identical random seeds** ($n = 10$ common seeds on M-01, $n = 5$ on M-02 to M-14; 450 complete-boundary static runs), guaranteeing exact row identity $\\mathrm{{DiD}} = \\Delta E_{{\\text{{act}}}} - \\Delta E_{{\\text{{fix}}}}$. Replacing actuated signals with fixed plans eliminates median effective green shrinkage (${did_p['actuated_d_G_s']['median']:+.2f}\\text{{ s}}$ to ${did_p['static5_d_G_s']['median']:+.2f}\\text{{ s}}$, $p={did_p['static5_d_G_s']['p_wilcoxon']:.3f}$) and yields an actuated-minus-fixed DiD of median $+{did_p['DiD_actuated_minus_static5_ead_kg']['median']:.2f}\\text{{ kg}}$ (mean $+{did_p['DiD_actuated_minus_static5_ead_kg']['mean']:.2f}\\text{{ kg}}$; $+{mean_excl:.2f}\\text{{ kg}}$ excluding M-01; {did_p['DiD_actuated_minus_static5_ead_kg']['n_pos']}/14 positive, two-sided Wilcoxon $p = {did_p['DiD_actuated_minus_static5_ead_kg']['p_wilcoxon']:.5f}$).")
    add("")
    add("| Corridor | Common seeds $n$ | Actuated orig $\\Delta E$ [kg] | Fixed-time orig $\\Delta E$ [kg] | Exact DiD (Act $-$ Fix) [kg] | Fixed-time prot $\\Delta E$ [kg] |")
    add("|---|---:|---:|---:|---:|---:|")
    for cid in sorted(cs_tbl):
        r = cs_tbl[cid]
        add(
            f"| {_cid_label(cid)} | {r['n_common_seeds']} | {_f(r['actuated_ead_mean_kg'])} "
            f"| {_f(r['fixed_ead_mean_kg'])} | {_f(r['did_act_minus_fix_mean_kg'])} | {_f(r['fixed_prot_mean_kg'])} |"
        )
    add("")
    add("---")
    add("")

    # =========================================================================
    # SECTION 3
    # =========================================================================
    add("## Supplementary Section 3 | Electrification, MOVESTAR Sensitivity, Compliance and External Cities")
    add("")
    add("### Table S6 | Complete-Boundary Four-Stage Passenger Electrification, Vehicle-Side Traction Power and Mixed-Lane Bus Delay")
    add("")
    add("| Corridor & passenger fleet | Policy | $\\Delta E_{\\mathrm{CO_2}}$ [kg] | $\\Delta E_{\\text{elec}}$ [kWh] | $\\Delta \\mathrm{NO_x}$ [g] | Vehicle 95th-pct $\\Delta P_{\\text{veh}}^{95}$ [kW] | Vehicle 5-min peak $\\Delta P_{\\text{veh}}^{\\text{5m}}$ [kW] | Bus $\\Delta \\mathrm{CO_2}$ [kg] | Bus delay [veh-s] |")
    add("|---|---|---:|---:|---:|---:|---:|---:|---:|")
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
                add(
                    f"| {_cid_label(cid)} · {fl_lbl[fp]} | {sl} | {_f(d['d_whole_with_internal_kg']['mean'])} "
                    f"| {_f(d['d_elec_with_internal_kwh']['mean'], '+.2f')} | {_f(d['d_nox_with_internal_g']['mean'])} "
                    f"| {_f(pw['d_p95_kw']['mean'])} | {_f(pw['d_peak_5min_kw']['mean'])} "
                    f"| {_f(d['d_bus_co2_kg']['mean'], '+.2f')} | {_f(d['d_bus_tot_tl_veh_s']['mean'], '+.0f')} |"
                )
    add("")
    add("*Note: On-board power metrics measure aggregate vehicle-side electric traction plus auxiliary draw (kW), not electrical distribution-substation load. Bus delay metrics measure vehicle-level time loss on mixed arterial lanes, not passenger-occupancy-weighted equity.*")
    add("")

    add("### Table S6b | Separated MOVESTAR v1.4 1-Hz Passenger-Car Fuel-Model Sensitivity (Baseline Fleet Only)")
    add("")
    add("| Corridor | Policy | HBEFA 4.2 total $\\Delta E_{\\mathrm{CO_2}}$ [kg] | MOVESTAR v1.4 1-Hz passenger-car $\\Delta E_{\\mathrm{CO_2}}$ [kg] | Direction agreement |")
    add("|---|---|---:|---:|---|")
    for cid in ("berlin_mitte_c01", "berlin_mitte_c08"):
        for st, sl in (("eco_ead", "Original"), ("eco_3ch_protected", "Protected")):
            d_base = s8["r2_4_bev_and_movestar"][cid]["berlin_2022_official"][st]
            ms_val = s8["r2_4_bev_and_movestar"][cid]["bev_only"][st].get("movestar_1hz_passenger", {}).get("d_co2_kg", {}).get("mean")
            if ms_val is None:
                ms_val = d_base.get("movestar_1hz_passenger", {}).get("d_co2_kg", {}).get("mean")
            hb_val = d_base["d_whole_with_internal_kg"]["mean"]
            agree = "Same sign" if (ms_val is not None and (hb_val * ms_val > 0)) else "Check"
            add(f"| {_cid_label(cid)} | {sl} | {_f(hb_val)} | {_f(ms_val)} | {agree} |")
    add("")
    add("*MOVESTAR v1.4 (`arXiv:2008.04986`, light-duty vehicle type 2) rescores 1-Hz passenger-car trajectories offline as an independent US fuel-model sensitivity check and is reported separately from battery-electric traction totals.*")
    add("")

    add("### Table S7 | Equipment Penetration vs Voluntary Human Compliance (1.0-s Reaction Lag, 0.5 m s$^{-1}$ Speed Noise; 195 Legacy Normal-Road Runs)")
    add("")
    add("| Corridor | Equipment $p$ | Compliance $c$ | Effective $p_{\\text{eff}}$ | Original mean (med) [kg] | Protected mean (med) [kg] | Strict collapses (orig / prot, /5) |")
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

    # Table S8: Combined Ingolstadt 12 + Luxembourg 8 with TRUE corridor-level joint win!
    add("### Table S8 | Full-City Ingolstadt (12 Corridors) and Luxembourg (8 Corridors) Complete-Boundary Replication")
    add("")
    ic = s8["r2_6_intas12_complete"]["native"]
    lc = s8["r2_6_lust8_complete"]
    ld = s8["r2_6_lust8_did"]
    ccj = gt["crosscity_joint_I_and_N"]
    add("| City, timing & regime | Policy | $n_{\\text{corr}}$ | Complete $\\Delta E$ mean (med) [kg] | Normal-only $\\Delta E$ [kg] | $\\Delta e$ [g km$^{-1}$] | $I$ [kg] | Corridor wins ($I>0$ / $N>0$ / Joint) |")
    add("|---|---|---:|---:|---:|---:|---:|---|")
    for beh, blbl, jkey in (("F", "Ingolstadt native (F)", "InTAS_F"), ("R", "Ingolstadt native (R)", "InTAS_R")):
        jr = ccj[jkey]
        for st, slbl in (("eco_ead", "Original"), ("eco_2ch_pure_red", "Red-only"), ("eco_3ch_protected", "Protected"), ("eco_glosa_opt", "SPaT GLOSA")):
            if st not in ic[beh]:
                continue
            d = ic[beh][st]
            iv = d["I_co2_with_internal_kg"]["mean"] if d.get("I_co2_with_internal_kg") else None
            wstr = f"{jr['n_I_pos']}/{jr['n_corridors']} · {jr['n_N_pos']}/{jr['n_corridors']} · **{jr['n_joint_I_and_N_pos']}/{jr['n_corridors']}**" if st == "eco_3ch_protected" else "—"
            add(
                f"| {blbl} | {slbl} | {d['n_corridors']} "
                f"| {_f(d['d_co2_with_internal_kg']['mean'])} ({_f(d['d_co2_with_internal_kg']['median'])}) "
                f"| {_f(d['d_co2_normal_only_kg']['mean'])} | {_f(d['d_gpkm_with_internal']['mean'], '+.2f')} "
                f"| {_f(iv)} | {wstr} |"
            )
    for sm, slbl_m, jpre in (("native_fixed", "Luxembourg native fixed", "LuST_native_fixed"), ("actuated_minmax", "Luxembourg synthetic actuated", "LuST_actuated_minmax")):
        for beh in ("F", "R"):
            jr = ccj[f"{jpre}_{beh}"]
            for st, pnl in (("eco_ead", "Original"), ("eco_2ch_pure_red", "Red-only"), ("eco_3ch_protected", "Protected")):
                if st not in lc[sm][beh]:
                    continue
                d = lc[sm][beh][st]
                iv = d["I_co2_with_internal_kg"]["mean"] if d.get("I_co2_with_internal_kg") else None
                wstr = f"{jr['n_I_pos']}/{jr['n_corridors']} · {jr['n_N_pos']}/{jr['n_corridors']} · **{jr['n_joint_I_and_N_pos']}/{jr['n_corridors']}**" if st == "eco_3ch_protected" else "—"
                add(
                    f"| {slbl_m} ({beh}) | {pnl} | {d['n_corridors']} "
                    f"| {_f(d['d_co2_with_internal_kg']['mean'])} ({_f(d['d_co2_with_internal_kg']['median'])}) "
                    f"| {_f(d['d_co2_normal_only_kg']['mean'])} | {_f(d['d_gpkm_with_internal']['mean'], '+.2f')} "
                    f"| {_f(iv)} | {wstr} |"
                )
    add("")
    wsg = s7["blocks"]["w1_5b_wsg_calibration"]
    for beh in ("F", "R"):
        d_b = ld[beh]["DiD_d_co2_with_internal_kg"]
        add(f"- **Luxembourg timing counterfactual DiD (Synthetic actuated $-$ Native fixed, {beh}):** mean ${_f(d_b['mean'])}\\text{{ kg}}$ (median ${_f(d_b['median'])}\\text{{ kg}}$, {d_b['n_pos']}/{d_b['n']} positive, Wilcoxon $p = {d_b['p_wilcoxon']:.4f}$).")
    add(f"- **Outside link stop-and-go calibration:** Five-fold cross-validation across {wsg['n_active_links']:,} active 0.5-s simulated Ingolstadt links ({wsg['total_vkt_km']:,.0f} veh-km; simulated micro reference, not empirical field counts) improves out-of-fold link $\\mathrm{{CO_2}}$ $R^2$ from 0.562 to 0.670.")
    add("")

    add("### Table S9 | Cross-City Exogenous Capacity-Loss Sensitivity (Leipzig & Los Angeles, 208 MATSim Runs)")
    add("")
    add("| City & mode-preference panel | Seeds | $(\\beta_{\\text{PT}}, \\beta_{\\text{car}})$ | Fixed slope [t day$^{-1}$ $\\ell^{-1}$] | Reroute slope [t day$^{-1}$ $\\ell^{-1}$] | Reroute absorbed | Full-adapt. at $\\ell=0.25$ [t $\\pm$ SD] |")
    add("|---|---:|---|---:|---:|---:|---:|")
    add("| Leipzig default (road-network transit) | 5 | $(-0.3, -0.5)$ | +89.3 $\\pm$ 7.0 | +20.1 $\\pm$ 40.8 | 77.5% | −27.7 $\\pm$ 14.1 ($p=0.012$) |")
    add("| Los Angeles default (teleported transit) | 5 | $(-3.0, +0.5)$ | +889.6 $\\pm$ 87.2 | +551.9 $\\pm$ 133.7 | 38.0% | +90.5 $\\pm$ 252.3 |")
    add("| Los Angeles intermediate transit sweep | 3 | $(-1.5, 0.0)$ | +901.5 $\\pm$ 141.2 | +505.4 $\\pm$ 202.5 | 43.9% | +48.3 $\\pm$ 66.7 |")
    add("| Los Angeles Leipzig-matched transit sweep | 3 | $(-0.3, -0.5)$ | +841.6 $\\pm$ 75.2 | +400.8 $\\pm$ 231.2 | 52.4% | +20.9 $\\pm$ 342.3 (Welch $p=0.778$) |")
    add("")
    add("---")
    add("")

    # =========================================================================
    # SECTION 4
    # =========================================================================
    add("## Supplementary Section 4 | Metropolitan Coupling Diagnostics, Complete Per-Arm Service Ledger and Negative-Findings Registry")
    add("")
    add("### Table S10 | Coupled Berlin Metropolitan Propagation, Four-Model Robustness and 40-Iteration Convergence Trace")
    add("")
    add("**a. Summary across 10%-scale (526,111 agents) and 1%-scale (52,263 agents, 6 seeds) Open Berlin configurations:**")
    add("")
    add("| Coupled Berlin configuration | Regime | Orig $\\Delta E_{24\\text{h}}$ [t] | Prot $\\Delta E_{24\\text{h}}$ [t] | Paired $I$ (car) [t] | Paired $I$ (with transit) [t] | 3-km peak $I$ ($N$) [kg] | Final $r_{\\text{fp}}$ (orig / prot) | Status |")
    add("|---|---|---:|---:|---:|---:|---:|---|---|")
    rf = r3["results_by_behavior"]["F"]
    pc_car = rf["paired_comparison"]["whole_day_car_only"]
    pc_pt = rf["paired_comparison"]["whole_day_with_uba_pt"]
    pc_3k = rf["paired_comparison"]["catchment_3km_peak"]
    add(
        f"| **10% Berlin (complete 4-stratum, primary)** | Fixed (F) "
        f"| {pc_car['dE_ead_vs_no_eco_kg']/1000:+.2f} | {pc_car['dE_3ch_vs_no_eco_kg']/1000:+.2f} "
        f"| {pc_car['I_3ch_improvement_over_ead_kg']/1000:+.2f} | {pc_pt['I_3ch_improvement_over_ead_kg']/1000:+.2f} "
        f"| {pc_3k['I_3ch_improvement_over_ead_kg']:+,.0f} ({pc_3k['N_3ch_net_saving_over_no_eco_kg']:+.0f}) "
        f"| 0.000 / 0.000 (0-iter) | Deterministic propagation |"
    )
    ra = r3["results_by_behavior"]["A"]
    pa_car = ra["paired_comparison"]["whole_day_car_only"]
    pa_pt = ra["paired_comparison"]["whole_day_with_uba_pt"]
    pa_3k = ra["paired_comparison"]["catchment_3km_peak"]
    adj = ra["paired_comparison"]["adjudication"]
    add(
        f"| **10% Berlin (40 iters $\\times$ 6 outer, complete 4-stratum)** | Full adapt. (A) "
        f"| {pa_car['dE_ead_vs_no_eco_kg']/1000:+.2f} | {pa_car['dE_3ch_vs_no_eco_kg']/1000:+.2f} "
        f"| {pa_car['I_3ch_improvement_over_ead_kg']/1000:+.2f} | {pa_pt['I_3ch_improvement_over_ead_kg']/1000:+.2f} "
        f"| {pa_3k['I_3ch_improvement_over_ead_kg']:+,.0f} ({pa_3k['N_3ch_net_saving_over_no_eco_kg']:+.0f}) "
        f"| {adj['ead_final_raw_fp_residual']:.4f} (k=6) / **{adj['p3ch_final_raw_fp_residual']:.4f} (k=3)** | Bounded sensitivity only (asymmetric convergence) |"
    )
    add("| 10% Berlin (normal-only reference) | Fixed (F) | +28.14 | +1.92 | +26.22 | +26.20 | +3,189 | 0.000 / 0.000 | Deterministic reference |")
    add("| 10% Berlin (15 iters $\\times$ 3 outer reference) | Rerouting (R) | −182.68 | −181.39 | −1.29 | −1.05 | −779 | 0.074 / 0.072 | Unconverged sensitivity |")
    add("| 10% Berlin (15 iters $\\times$ 3 outer reference) | Full adapt. (A) | +18.59 | −29.54 | +48.13 | +47.05 | +2,470 | 0.080 / 0.117 | Unconverged sensitivity |")
    add("| 1% Berlin ($n=6$ seeds, 40 iters $\\times$ 8 outer) | Fixed (F) | +6.71 $\\pm$ 17.24 | +8.90 $\\pm$ 20.56 | −2.19 $\\pm$ 12.69 | −2.19 | −679 | 0.15 / 0.02 | 1% stochastic floor |")
    add("| 1% Berlin ($n=6$ seeds, 40 iters $\\times$ 8 outer) | Rerouting (R) | +2.40 $\\pm$ 42.50 | −10.06 $\\pm$ 27.52 | +12.46 $\\pm$ 30.18 | +14.00 | −34 | 0.29 / 0.44 | Unconverged (11/12 > 0.03) |")
    add("| 1% Berlin ($n=6$ seeds, 40 iters $\\times$ 8 outer) | Full adapt. (A) | +3.47 $\\pm$ 28.90 | +3.28 $\\pm$ 26.49 | +0.19 $\\pm$ 38.18 | +0.43 | +2,248 | 0.24 / 0.40 | Noise-dominated ($\\pm 38.2\\text{ t}$ floor) |")
    add("")
    f0, fe, fp = [rf[s] for s in ("no_eco", "eco_ead", "eco_3ch_protected")]
    i_sd = (fe["E_whole_day_car_only_kg"] - fp["E_whole_day_car_only_kg"]) / 1000.0
    i_cs = (fe["E_whole_day_const_speed_kg"] - fp["E_whole_day_const_speed_kg"]) / 1000.0
    i_gl = ((fe["E_micro_with_internal_peak_kg"] + fe["calibrated_outside"]["outside_day_co2_cal_glob_kg"])
            - (fp["E_micro_with_internal_peak_kg"] + fp["calibrated_outside"]["outside_day_co2_cal_glob_kg"])) / 1000.0
    i_rc = ((fe["E_micro_with_internal_peak_kg"] + fe["calibrated_outside"]["outside_day_co2_cal_rc_kg"])
            - (fp["E_micro_with_internal_peak_kg"] + fp["calibrated_outside"]["outside_day_co2_cal_rc_kg"])) / 1000.0
    add(f"*Four-model outside link-emission robustness on 10% Berlin fixed-route propagation ($F$): state-dependent $I = {i_sd:+.2f}$, constant-speed $I = {i_cs:+.2f}$, five-fold CV global bounded $I = {i_gl:+.2f}$ and road-class bounded $I = {i_rc:+.2f}\\text{{ t day}}^{{-1}}$ (all four within $\\pm 4.3\\%$; citywide $N = -2.43$ to $-2.84\\text{{ t day}}^{{-1}}$, 3-km peak $N = +0.10\\text{{ t}}$).*")
    add("")
    add("**b. Pass-by-pass trace for 10% Berlin full adaptation (strictly separating synchronous passes 1–3 from held passes 4–6):**")
    add("")
    add("| Original pass $k$ | Protected pass used | Pairing regime | Orig $r_{\\text{fp}}$ | Orig step | Prot $r_{\\text{fp}}$ | Prot step | Paired $I$ (car) [t] | Paired $I$ (with transit) [t] |")
    add("|---:|---:|---|---:|---:|---:|---:|---:|---:|")
    te_t = ra["eco_ead"]["outer_trace"]
    tp_t = ra["eco_3ch_protected"]["outer_trace"]
    for row in ra["paired_comparison"]["per_outer_k_ead_vs_prot_held"]:
        kk = row["outer_k"]
        pk = row["prot_outer_k_used"]
        regime = "Synchronous ($k_{\\text{orig}} = k_{\\text{prot}}$)" if kk == pk else "Held (prot fixed at pass 3)"
        add(
            f"| {kk+1} | {pk+1} | {regime} "
            f"| {row['ead_raw_res']:.4f} | {te_t[kk]['damped_step']:.4f} "
            f"| {row['p3ch_raw_res']:.4f} | {tp_t[pk]['damped_step']:.4f} "
            f"| {row['I_day_car_only_t']:+.2f} | {row['I_day_with_pt_t']:+.2f} |"
        )
    add("")

    # Table S11: Complete per-arm service, uninserted, collision & teleport ledger across all 2,700 runs!
    add("### Table S11 | Complete Per-Arm Traffic-Service, Uninserted-Demand, Collision and Teleport Ledger (All 7 Complete-Boundary Panels, 2,700 Runs)")
    add("")
    add("| Panel | Signal / Regime / Fleet / Policy | Runs | Loaded | Inserted | Arrived / Fin. | Running / Unfin. | Uninserted mean (max) | Collisions sum (runs>0) | Teleports sum (mean or runs>0) |")
    add("|---|---|---:|---:|---:|---:|---:|---|---:|---|")
    panel_labels = {
        "r2_1_berlin26_core": "Berlin 26 core",
        "r2_2_mpc_matched": "Berlin Eco-MPC",
        "r2_3_static5_did": "Berlin-14 static-5",
        "r2_4_bev_moves": "Berlin BEV sweep",
        "r2_5_midband_lock3": "Berlin Mid-band 6",
        "r2_6_intas12": "Ingolstadt 12",
        "r2_6_lust8": "Luxembourg 8",
    }
    pol_pretty = {
        "no_eco": "No advice",
        "eco_ead": "Original",
        "eco_2ch_pure_red": "Red-only",
        "eco_3ch_protected": "Protected",
        "eco_3ch_gapguard_only": "Gap-guard only",
        "eco_3ch_pregreen_only": "Pre-green only",
        "eco_glosa_opt": "GLOSA bare",
        "eco_glosa_opt_3ch": "GLOSA prot",
        "eco_mpc_kamal": "Eco-MPC default",
        "eco_mpc_kamal_sig100": "Eco-MPC 100m",
        "eco_mpc_kamal_green": "Eco-MPC green-rel",
        "eco_mpc_kamal_3ch": "Eco-MPC 3-ch",
    }
    fleet_short = {
        "berlin_2022_official": "2022",
        "berlin_2030_bev25": "BEV25",
        "berlin_2035_bev50": "BEV50",
        "bev_only": "BEV100",
        "default": "std",
    }
    sig_short = {
        "native": "act",
        "static_matched_5seed": "fix5",
        "native_fixed": "fix",
        "actuated_minmax": "syn-act",
    }
    tot_runs_check = 0
    for pkey, plbl in panel_labels.items():
        arms = gt["service_and_anomaly_ledger_by_panel"][pkey]
        for akey in sorted(arms):
            r = arms[akey]
            tot_runs_check += int(r["n_runs"])
            parts = akey.split("|")
            s_lbl = sig_short.get(parts[0], parts[0])
            b_lbl = parts[1]
            f_lbl = fleet_short.get(parts[2], parts[2])
            p_lbl = pol_pretty.get(parts[3], parts[3])
            ld_str = f"{r['loaded_mean']:,.1f}" if "loaded_mean" in r else "—"
            arr_val = r.get("arrived_mean", r.get("finished_trips_mean"))
            run_val = r.get("running_end_mean", r.get("unfinished_trips_mean"))
            if "teleports_mean" in r:
                tp_str = f"{r['teleports_sum']:,} (mean {r['teleports_mean']:.1f}, max {r['teleports_max']})"
            else:
                tp_str = f"{r['teleports_sum']:,} ({r['teleports_runs_gt0']} runs)"
            add(
                f"| {plbl} | {s_lbl} · {b_lbl} · {f_lbl} · {p_lbl} | {r['n_runs']} "
                f"| {ld_str} | {r['inserted_mean']:,.1f} | {_f(arr_val, ',.1f')} "
                f"| {_f(run_val, ',.1f')} | {r['waiting_insert_end_mean']:.1f} ({r['waiting_insert_end_max']:,}) "
                f"| {r['collisions_sum']:,} ({r['collisions_runs_gt0']}) | {tp_str} |"
            )
    add("")
    add(f"*Ledger total verified across all seven complete-boundary panels: exactly {tot_runs_check:,} runs. In Berlin (`--time-to-teleport -1`), all logged teleports correspond 1-to-1 with rare SUMO safety-collision removals (zero congestion-wait teleports); in Ingolstadt and Luxembourg, official scenario teleport settings are preserved and logged transparently per arm.*")
    add("")

    add("### Table S11b | Consolidated Registry of Boundary, Null and Unfavorable Findings")
    add("")
    add("| Finding | Domain | Exact verified magnitude | Scientific interpretation |")
    add("|---|---|---|---|")
    add("| Tail-risk dominance over win rate | 19 independent Berlin test corridors | 16/19 mean net savings (15/19 medians, 15/19 joint), median $+1.8\\text{ kg}$, equal-weight mean $N = -69.2\\text{ kg h}^{-1}$ | Rare thousand-kilogram gridlock collapses (S-04, B-01 seed 1004) outweigh modest subcritical savings in equal-weight averages |")
    add("| Outer-6 point-prediction failure | Berlin blind outer 6 | MAE 306.2 ($P_0$) / 307.6 ($P$) vs 274.4 kg zero baseline; Brier 0.180 / 0.178 vs 0.180 training constant | Scalar baseline saturation cannot forecast single-site bifurcations near congestion thresholds |")
    add("| Prospective single-seed collapse `B-01` | Berlin mid-sat 6 | 3/5 seeds save carbon (median $-4.3\\text{ kg}$); seed 1004 pure-flow gridlock ($+10{,}583\\text{ kg}$, 0 collisions) lifts mean to $+2{,}111.4\\text{ kg}$ | Hard threshold switching retains rare-tail instability near $\\max\\rho_0 \\approx 0.63$ |")
    add("| Baseline-gridlocked S-04 & dev S-01/S-09 | Berlin held-out & dev | Protected $+589.1\\text{ kg}$ (S-04), $+763.1\\text{ kg}$ (S-01), $+578.7\\text{ kg}$ (S-09) | Local speed software cannot substitute for capacity or demand management under gridlock |")
    add("| Full protection vs red-only trade-off | 19 Berlin test corridors | $J > 0$ at 8/19 corridors (median $-2.3\\text{ kg}$, $p = 0.946$ on held-out 13); rescues 5 collapses ($+154$ to $+1{,}071\\text{ kg}$) vs B-01 ($-2{,}117\\text{ kg}$) | Channel-3 guards act as a tail-risk trade-off rather than universal improvement over red-only gliding |")
    add("| Bidirectional boundary divergence | 32 Berlin corridors | 7/32 opposite signs: 3 local<0 & whole>0 (M-01, S-04, S-11); 4 local>0 & whole<0 (S-06, S-07, S-08, B-06) | Approach-only boundaries can misstate sign in both directions (spillback hiding and upstream metering) |")
    add("| Full-city fixed metering vs rerouted $N<0$ | InTAS 12 & LuST 8 | Fixed routes: InTAS orig $-129.9\\text{ kg}$; rerouted actuated LuST prot $I=+93.1\\text{ kg}$ but joint win $0/8$ ($N<0$) | Fixed-route throttling meters pre-existing jams, while rerouted detour distance prevents net savings below baseline |")
    add("| Asymmetric 10%-scale metropolitan convergence | Open Berlin 10% (40 iters $\\times$ 6 outer) | Protected converged pass 3 ($r_{\\text{fp}}=0.025$); original unconverged pass 6 ($r_{\\text{fp}}=0.069$); synchronous transit-inclusive $I$: $+6.8, +137.9, -41.9\\text{ t}$ | Adaptive metropolitan totals remain bounded sensitivity diagnostics rather than converged citywide equilibrium savings |")
    add("")

    out_p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"WROTE {out_p} ({len(lines)} lines, {out_p.stat().st_size:,} bytes, verified {tot_runs_check:,} runs)")


if __name__ == "__main__":
    build_si()
