# Supplementary Information: When eco-driving increases urban carbon emissions

**Authors:** [Author list — see submission metadata]  
**Journal:** *Nature Sustainability* (Analysis)

---

## Contents

- **Supplementary Note 1** | Multi-Zone Accounting, City Clocks and Cohort Conservation
- **Supplementary Note 2** | Development Chronology, Benchmark Controllers and GRG-H Formulation
- **Supplementary Note 3** | Physical Signal-Replay Contrasts, Single-Cycle Interventions and Detector Filtering
- **Supplementary Note 4** | Synthetic Arterial Chains, Hysteresis Ramps and Prospective External Transfer
- **Supplementary Note 5** | Hybrid Metropolitan Berlin-Mitte Coupling and Duplicate-Identity Sham Calibration
- **Supplementary Note 6** | Formal Algebraic Verification in Lean 4 and NREL FASTSim 3.1.0 Cross-Check
- **Supplementary Note 7** | Empirical Sensor Archives and Boundary-Dependent 2025–2050 Climate Scenarios
- **Supplementary Tables 1–10** | Complete Quantitative Ledgers and Controller Correspondence

---

## Supplementary Note 1 | Multi-Zone Accounting, City Clocks and Cohort Conservation

### Spatial partitioning and city-specific simulation clocks

Evaluating longitudinal speed advisories solely on equipped vehicles or inside a single signalised approach overlooks two externalities: slowed vehicles reshape arriving platoons on adjacent approaches, and spillback queues displace idling emissions into upstream streets. For every corridor $j$ in Berlin (13 catchments), Munich (24 catchments) and Bologna (12 catchments), we freeze a deterministic directed-lane partition prior to any treatment run:

1. **Controlled core** ($\Omega_{\mathrm{core},j}$): all advised approach lanes together with internal junction lanes belonging to the controlled signalised intersection(s);
2. **Directed two-cycle propagation catchment ring** ($\Omega_{\mathrm{ring},j}$): upstream lanes within a two-cycle propagation distance (nominally $2 \times 90\,\mathrm{s} \times 4\,\mathrm{m\,s^{-1}} = 720\,\mathrm{m}$) subject to an upstream signal condition, together with downstream receiving links, excluding the core (network-boundary truncation occurs at 21/24 Munich and 12/12 Bologna catchments);
3. **Exterior network** ($\Omega_{\mathrm{ext},j}$): all remaining directed lanes of the urban street network.

Catchment emissions equal the sum over $\Omega_{\mathrm{core},j} \cup \Omega_{\mathrm{ring},j}$, while total system emissions sum across all three disjoint zones ($\Omega_{\mathrm{sys}} = \Omega_{\mathrm{core},j} \cup \Omega_{\mathrm{ring},j} \cup \Omega_{\mathrm{ext},j}$).

Simulation clocks follow each city's calibrated network scenario: Berlin corridor and cordon experiments use 0.5 s steps, 1,800 s warm-up and a half-open [25,200, 28,800) s advisory hour (07:00–08:00; cordon cap 36,000 s; tournament corridor follow-up cap 30,600 s / 08:30); Munich uses 1.0 s steps, 1,800 s warm-up, [25,200, 28,800) s advice and a 30,600 s cap; Bologna uses 1.0 s steps, 600 s warm-up, [600, 3,600) s advice and a 4,800 s cap; synthetic arterial chains use 360 s warm-up and [360, 2,160) s (or [360, 8,460) s for 90-cycle ramps).

### Cohort conservation, reconciliation procedures and residual-demand stress scenarios

Every simulation tracks a conserved scored cohort $N_{\mathrm{due}}$ comprising departures scheduled during the advisory window plus vehicles still outstanding from warm-up (for example, 1,566, 1,548 and 1,545 running vehicles at 07:00 across the three fixed-route Berlin-Mitte seeds)—equivalently, total scheduled departures through advisory end minus pre-window arrivals and removals ($N_{\mathrm{due}} = N_{\mathrm{sched}} - N_{\mathrm{arr,pre}} - N_{\mathrm{rem,pre}}$). Speed advice switches off at the end of the advisory window and the cohort is followed until exit or the cap $t_{\mathrm{end}}$. Every scored vehicle occupies exactly one state at $t_{\mathrm{end}}$:

$$
N_{\mathrm{due}} = N_{\mathrm{arr}}(t_{\mathrm{end}}) + N_{\mathrm{run}}(t_{\mathrm{end}}) + N_{\mathrm{wait}}(t_{\mathrm{end}}) + N_{\mathrm{rem}}(t_{\mathrm{end}}),
$$

with completed demand ratio $\mathrm{CDR} = N_{\mathrm{arr}}(t_{\mathrm{end}}) / N_{\mathrm{due}}$. Waiting-time teleportation is disabled throughout, while collision-triggered teleports remain explicitly logged and retained (six of 1,235 Berlin tournament runs and five of 24 required metropolitan scaled-baseline arms, plus three warm-up events); $N_{\mathrm{rem}} = 0$ in all non-reservoir runs.

Under the original reconciliation procedure, 1,146 of 1,235 Berlin tournament runs pass the 0.2% relative discrepancy tolerance on the fixed window, 1,147 pass on the follow-up window and 1,143 pass jointly. Under the corrected active-boundary reconciliation procedure, all **1,235 of 1,235** Berlin tournament runs reconcile within **0.2%** on both windows, verified directly against raw simulation outputs across all 1,235 runs and 1,170 paired comparisons. Exactly 176 of 1,235 runs retain unfinished demand ($\mathrm{CDR} < 1$) at the cap, spanning 240 of 1,170 pairs (106 both sides, 74 baseline-only, 60 treatment-only). We evaluate unfinished demand via a symmetric emissions-price stress scenario, $\Delta E_{\mathrm{stress}} = \Delta E_{\mathrm{catch}} + (U_T + U_B)\,(E_{B,\mathrm{sys}} / N_{B,\mathrm{arr}})$, which shifts GRG-H's upper catchment point estimate to +7.66 kg (upper mean CI +82.52 kg). This stress scenario prices unfinished vehicles at mean untreated per-arrival system emissions and does not constitute a mathematical upper bound on future gridlock emissions.

### Pollutant and battery-electric energy conventions

Emissions use HBEFA 4.2 factors calibrated to the official 2022 Berlin passenger fleet plus non-passenger commercial and transit classes. HBEFA 4.2 particulate mass represents total $\mathrm{PM}_{10}$ (exhaust plus non-exhaust components) and is never equated with ambient $\mathrm{PM}_{2.5}$. Battery-electric terminal power is integrated separately as non-negative gross battery electrical draw (including auxiliary loads, $E_{\mathrm{gross}} \ge 0$) and non-negative regenerative recovery ($E_{\mathrm{regen}} \ge 0$), maintaining $E_{\mathrm{net}} = E_{\mathrm{gross}} - E_{\mathrm{regen}}$.

---

## Supplementary Note 2 | Development Chronology, Benchmark Controllers and GRG-H Formulation

### Exact development chronology and qualification

The controller benchmark evolved in four documented stages separating Berlin development from prospectively frozen external evaluation:

1. The original eighteen-arm benchmark (untreated baseline plus seventeen active arms across SPaT-GLOSA, GlidePath-inspired EAD, Queue-EAD, nonlinear Eco-MPC, plain red gliding, random withholding and unlatched GRG) passed **648 deterministic qualification checks** (36 cases per arm);
2. A **195-run Berlin development experiment** revealed residual oversaturation failures under unlatched GRG;
3. **Hysteresis-guarded red gliding (GRG-H)** was introduced to address those failures;
4. The expanded nineteen-arm benchmark passed **684 deterministic qualification checks** (36 per arm verifying cohort conservation, absence of prohibited commands, signal-timing compliance, detector coverage and zero collisions or teleports) prior to the definitive 1,235-run Berlin tournament.

Because GRG-H was designed using insights from the Berlin development environment, its Berlin ranking is treated as development-informed, whereas Munich and Bologna evaluations used prospectively frozen rules sealed prior to treatment runs. Supplementary Table 10 documents how each implemented literature family compares with its published prototype (notably, our GlidePath-inspired EAD uses receding speed targets, bounded deceleration heuristics and fixed acceleration increments, distinct from the fixed-signal piecewise trigonometric-linear prototype of Altan et al.).

### Implemented mathematical formulation of GRG and GRG-H

Consider equipped passenger vehicle $i$ (100% passenger-car equipment in primary Berlin, Munich and Bologna comparisons; compliance swept across 50%–100% in Supplementary Table 6) at time step $t$ (step $\Delta t$) travelling at speed $v_i(t)$ on an approach lane with speed limit $v_{\lim}$ at distance $x_i(t) > 0$ upstream of a controlled stop-line. Let $\tau_{\mathrm{green},i}(t) \ge 0$ denote the **remaining seconds until earliest green onset** (not absolute clock time), $t_{\mathrm{start}} = 2.0\,\mathrm{s}$ start-up lost time, $n_{\mathrm{q},i}(t)$ queued vehicles ahead on the same lane, $h_{\mathrm{sat}} = 2.0\,\mathrm{s}$ saturation headway, and $b_{\mathrm{c}} = 1.5\,\mathrm{m\,s^{-2}}$ comfortable deceleration. The remaining time to earliest feasible discharge and target gliding speed are

$$
\tau_{\mathrm{slot},i}(t) = \tau_{\mathrm{green},i}(t) + t_{\mathrm{start}} + n_{\mathrm{q},i}(t)\,h_{\mathrm{sat}}, \qquad v_i^*(t) = \frac{x_i(t)}{\tau_{\mathrm{slot},i}(t)}.
$$

Advice is considered strictly when $0 < v_i^*(t) < v_i(t)$, producing the non-accelerating commanded speed

$$
v_i^{\mathrm{cmd}}(t) = \min\!\Big(v_i(t),\; v_{\lim},\; \max\!\big(v_i^*(t),\; v_i(t) - b_{\mathrm{c}}\Delta t\big)\Big).
$$

Safety overrides enforce $v_i^{\mathrm{cmd}} \ge 1.5\,\mathrm{m\,s^{-1}}$ whenever $x_i > 15\,\mathrm{m}$ and leader gap at least 8.0 m. Unlatched GRG activates ($g_i(t) = 1$) only when sensing is valid, safety passes, and four conjunctive guards hold: solid-red exclusivity, upstream/receiving storage capacity margin, queue and follower discharge preservation, and actuated detector extension margin.

Under **GRG-H**, we add movement-specific **upstream and receiving-link peak-occupancy forecasts** over the remaining red horizon $\tau_{\mathrm{green},i}(t)$ (projecting approaching upstream arrivals plus receiving-link discharge during usable green at $2\,\mathrm{s}$ per vehicle) and a movement-level binary **dual-cycle non-clearance latch** $\ell_m(t) \in \{0, 1\}$ (initialised at $\ell_m(0) = 0$). Let $s_m(t)$ denote minimum spare vehicle slots across current and forecast peak upstream and receiving-link occupancies for movement $m$ (requiring at least one spare slot relative to physical lane capacity), and let $s_m^{\min}$ track the cycle minimum spare slots:

$$
\ell_m(t) =
\begin{cases}
1, & \text{if } s_m(t) < 1 \text{ at any step, or a pre-green queued vehicle fails to clear green}, \\
0, & \text{if } \ell_m(t - \Delta t) = 1 \text{ and two consecutive green phases clear with zero residual queue and } s_m^{\min} \ge 2, \\
\ell_m(t - \Delta t), & \text{otherwise}.
\end{cases}
$$

Effective GRG-H eligibility is $g_i^{\mathrm{H}}(t) = g_i(t)\,\big(1 - \ell_m(t)\big) \le g_i(t)$ on identical state inputs.

### Tournament outcomes, site influence and non-dominance disclosure

Across thirteen Berlin catchments (Supplementary Table 1), GRG-H records the lowest equal-corridor means in catchment (−81.5 kg, 95% CI [−177.5, −3.5] kg; median −3.8 kg) and system (−119.5 kg, 95% CI [−249.8, −17.2] kg), lowering emissions relative to unlatched GRG by −121.9 kg catchment and −274.4 kg system through the combined forecast-and-latch modification. Site leverage is substantial: GlidePath-inspired EAD lowers catchment means in 9/13 corridors, and omitting Berlin Mitte 1 diagnostically changes its thirteen-corridor mean of +71.3 kg to −21.9 kg across the remaining twelve corridors (−30.8 kg system); across all 18 active controllers, omitting a single corridor changes the sign of 12/18 catchment means and 8/18 system means, whereas GRG-H lowers 12/13 corridor means and retains a negative mean under every single-corridor omission (catchment range −89.0 to −50.1 kg; system range −129.8 to −78.6 kg). GRG-H fails four of seven prespecified strict-dominance criteria in the Berlin comparison: pairwise CIs cross zero against four comparators (mean CI beats GlidePath-inspired EAD while median CI does not), the symmetric residual-demand stress scenario shifts its upper catchment bound to +7.66 kg (upper mean CI +82.52 kg), empirical advisory activation (eligible red vehicle-steps) differs from random withholding calibrated toward unlatched GRG (13.18% versus 17.78%), and two of 65 trials in a deeply saturated corridor exceed 150 kg (+208.5 and +851.0 kg).

---

## Supplementary Note 3 | Physical Signal-Replay Contrasts, Single-Cycle Interventions and Detector Filtering

### Primary physical finite-storage contrasts versus diagnostic reservoir deletion

Across six Berlin catchments (three adverse and three comparison corridors selected alongside the focal comparator from Berlin development results; 40 site–seed pairs across ten distinct seed identifiers, 30 of which reuse Berlin development seeds; 320 factorial runs, 200 single-cycle intervention and sham runs, plus 72 passenger-IDM runs across 18 matched site–seed comparisons = 592 archived runs), we crossed native actuated timing ($S = 1$) against exact cycle-by-cycle replay of untreated signal phases ($S = 0$) and physical finite links ($K = 1$) against an artificial absorbing reservoir ($K = 0$).

Because reservoir deletion removes overflowing vehicles and changes exposure, **primary physical attribution relies strictly on the finite-storage timing contrast** $\Delta_{1,1} - \Delta_{0,1}$ (native minus replayed timing on identical physical streets; Supplementary Table 2A). Native timing acts in **both directions**: it raises GlidePath-inspired CO₂ by **+485.1 kg** at Berlin Mitte 1 and **+223.8 kg** at Arterial 2 (reversing −100.8 kg to +123.0 kg, though concentrated in 2/10 extreme seeds with seed median −17.0 kg), yet *reduces* CO₂ by **−637.8 kg** at Arterial 4 (from +267.3 kg under replay to −370.6 kg under native timing). The adverse three-site mean timing contrast is **+233.8 kg**, while the six-site equal-weight mean is only **+13.9 kg**. The exact four-term reservoir identity ($\Delta_{1,1} = \Delta_{0,0} + (\Delta_{1,0}-\Delta_{0,0}) + (\Delta_{0,1}-\Delta_{0,0}) + \text{interaction}$; all residuals $< 5 \times 10^{-13}$ kg) is retained solely as a diagnostic sensitivity (Supplementary Table 2B).

### Detector record filtering and single-cycle interventions

Examination of the illustrated Berlin-Mitte detector records (4,081 signal phases; 371 confirmed gap-out endings) revealed **217 of 3,830 detector rows** (including 34 under confirmed gap-out endings) satisfying $t_{\mathrm{gap}} = t_{\mathrm{phase\,end}} + 3{,}600\,\mathrm{s}$—SUMO 1.25.0's `MSInductLoop` initialisation record for detectors that had yet to register a vehicle. In this trace, **0 of 371** confirmed gap-out endings relied solely on initialisation-valued detectors; Fig. 2g excludes all 217 records and plots only the **3,613 physically observed detector durations**. Across the full 40-pair causal panel, actuated phase matching uses a $\pm 5\,\mathrm{s}$ onset tolerance and independent queue divergence requires at least five additional halted vehicles across two consecutive 30-s intervals; shortened green phases preceded queue divergence in all **38 pairs exhibiting divergence** (38/40 overall: 25/25 adverse pairs and 13/15 comparison pairs; the remaining two comparison pairs showed no queue divergence).

Four single-cycle counterfactuals intervened at the first confirmed gap-out or persistent $\ge 2$-slot discharge deficit: injecting advice for one cycle, removing advice for one cycle, extending the implicated green phase **toward** its untreated duration, and **attempted movement-level discharge recovery** via allowed-speed commands during green (which met eligibility in only 1 pair), paired with a matched no-op control (identical across 40/40 pairs). Strict rescue eligibility requires joint positive excess in queue exposure, cumulative-flow exposure and total travel time alongside temporal precedence, trajectory matching and restoration. Conditional pooled excess queue-time rescue for phase extension is **37.5%** ($7{,}274{,}383 / 19{,}383{,}777.5$ veh-s; 95% CI [3.7%, 73.4%], $n = 20$ eligible pairs; 13 improved, 7 fully offset excess, 6 worsened, 1 unchanged; Mitte 1 supplies 81.3% of the denominator; excluding Mitte 1 yields 70.2%). Dropping positive-excess restoration conditioning shifts pooled rescue across all 40 pairs to **−26.5%** and equal-site rescue across six corridors to **−89.1%**. One-cycle advice removal yields **49.2%** CO₂ and **58.6%** queue rescue descriptively at adverse sites, and under the strict removal gate yields **57.7%** across 6 eligible adverse pairs (**31.5%** across 9 eligible pairs overall). Six-site passenger-IDM sensitivity (18 matched site–seed comparisons across three seeds per corridor) preserves the aggregate sign hierarchy (GlidePath-inspired +151.7 kg, GRG +46.1 kg, GRG-H −160.0 kg), while site-level sign agreement is 4/6 (GlidePath-inspired), 5/6 (GRG) and 2/6 (GRG-H), with GRG-H shifting from −201.2 kg (Krauss) to +2.6 kg (IDM) across the three adverse sites; under IDM event-recurrence verification (permitting target recurrence in any of three same-site IDM seeds), 10/20 eligible phase-extension targets exhibited at least one qualifying recurrence.

---

## Supplementary Note 4 | Synthetic Arterial Chains, Hysteresis Ramps and Prospective External Transfer

### Synthetic chains and analytical boundary failure

We simulated 6,534 clean one-dimensional chains of 3, 6 and 12 intersections across 6 baseline, 144 penetration and 48 headway slices over demand multiplier $d \in [0.70, 1.30]$ (step 0.06, 11 levels × 3 seeds), plus 384 loading–unloading hysteresis ramps (90 cycles, 8 paired seeds; Supplementary Table 3). All 198 synthetic slices already exceeded unit analytical load at $d = 0.70$ (minimum initial load **1.136**), bracketing zero analytical thresholds, while **0/198** slices reached sustained service collapse (16 separate Berlin surface slices containing 67 invalid pairs were excluded). Carbon sign crossings (interpolated linearly between adjacent three-seed demand means) occurred in **134/198** slices (115 negative-to-positive, 19 positive-to-negative; Fig. 3c displays the 32 penetration-slice crossings under GlidePath-inspired EAD across the six chain-length × signal-mode reference configurations). Ramps matched loading and unloading phases across the 28 interior load levels and showed loop separation of **+91.95 queued vehicles** (95% CI [75.53, 107.77]; 8,275.8 veh-s per 90-s cycle) and **+13.39 kg** CO₂ (Wilcoxon $P = 0.0078$, 280/384 = 72.9% recovery), which already appeared on untreated ramps alone (**+76.87 vehicles**, **+12.66 kg**, $P = 0.0078$), confirming conservative classification as a finite-network nonlinear crossover.

### Sealed chronology, full 16-test external transfer and deployment non-additivity

The 1,145 external-city runs comprise **180 pre-lock untreated baselines** (120 Munich, 60 Bologna) followed by **965 post-seal runs** (610 Munich, 355 Bologna; 880 active treatments plus 85 matched controls; seal commit `4964d7b5` unchanged through final audit; the held-back mixed Berlin–Munich compliance panel described in Note 7 was executed independently after Berlin development and never informed the sealed external weights). Five-input ridge regression (unit $\ell_2$ penalty on standardised predictors $\Pi_1$–$\Pi_4$ and $\mathcal{R}_{\mathrm{2C}}$ with unpenalised intercept, fitted on the 13-corridor Berlin development sample) and eligibility masks (one-sided upper 95% bound on $\mathcal{R}_{\mathrm{2C}} < 1.0$, empirical support and minimum baseline seed $\mathrm{CDR} \ge 0.99$; 0.85 reserved for scalar sensitivity) were sealed before treatment execution; substituting the analytical composite $\mathcal{R}_{\mathrm{2A}} = \max\{\Pi_1 / (1 - \Pi_4),\, \Pi_2,\, \Pi_3\}$ changes zero site decisions.

Across all **16 controller–city–outcome combinations** (Supplementary Table 4A), physical regression MAE exceeded both zero and scalar benchmarks, while overlap-cluster rank intervals were unevaluable (16/16) because each city forms one connected overlap cluster. Positive point metrics occurred on selected rows (Munich GRG-H system Spearman +0.502; Bologna plain-red collapse AUROC 0.869), yet fixed-time Bologna suffered frequent collapses under both GlidePath-inspired EAD (21/60) and GRG-H (20/60). In isolated Munich deployment (Supplementary Table 4B), controller replacement accounts for **95.6%** of the drop from unconditional GlidePath-inspired EAD (+275.6 kg) to certified GRG-H (+22.5 kg across 18/24 sites, 66.5% VKT) when changing controllers first, and **91.3%** under the reverse order, while exact enumeration across all 134,596 equal-size subsets gives $P = 0.4165$ (6/7 Munich GlidePath collapse corridors passed that controller's own screen). Under joint 24-corridor deployment, GlidePath-inspired EAD reverses from **+6,615.2 kg** (isolated sum; 95% CI [−3,665.3, +20,308.8]) to **−120.8 kg** [−328.8, +11.8] (signed gap **−6,736.1 kg** [−20,287.0, +3,336.5]), and joint GRG-H (−76.8 kg) lies **+44.1 kg** above joint GlidePath-inspired EAD—reversing their isolated-sum contrast (−5,808.0 kg) with wide five-seed intervals spanning zero.

---

## Supplementary Note 5 | Hybrid Metropolitan Berlin-Mitte Coupling and Duplicate-Identity Sham Calibration

The 135-run metropolitan design maps Berlin-Mitte onto the 10% Open Berlin v6.4 MATSim network across 45 two-way closed-loop runs (36 treatment + 9 untreated), 45 feedback-disabled ablations, 36 one-way ablations and 9 duplicate-identity sham runs spanning fixed routes (F, zero replanning iterations), rerouting (R) and full departure-time/mode adaptation (A). Capacity and speed ratios ($f_c, f_v$) over 07:00–08:00 are restored at 08:00; closed-loop passes damp transfers after pass 1 (0.5 averaging) and require two consecutive raw residuals below 0.01 aggregate and 0.02 zone, capacity and travel-time tolerances plus SUMO clearance. Equal-demand controls supply transfer ratios while reported effects contrast against the unscaled untreated arm (iterative cohorts differ by −679 to +159 vehicles).

Because untreated fixed-route (F) MATSim cordon emissions removed over 07:00–10:00 (122.3 t) exceed inserted SUMO cordon emissions (6.2 t) by **19.8×** (7.7× during 07:00–08:00), coupled totals constitute strictly a hybrid metropolitan sensitivity analysis. Only **5/24** required closed-loop runs converged strictly (GRG-H 3/6; 3/3 cleared R runs, 2/3 converged, 1/3 both converged and safety-clean on both sides; Supplementary Table 5). Across all 24 required R/A comparisons, matched scaled baselines recorded **5 scored and 3 warm-up** collision-triggered teleport records, of which **1 scored and 2 warm-up** occurred inside the 14 scaled-baseline clearance failures (and 4 scored, 1 warm-up in the remaining 10). Duplicate-identity shams ($f_c = f_v = 1$, MATSim seed offset 1,000,000) over the 36-hour operational horizon (144 quarter-hours, zero added transit factor) yield max-abs deviations of 15.8 t (F), 95.1 t (R) and 293.6 t (A) and screening limits of 30.8, 240.8 and 644.0 t (24-hour limits: 28.7, 228.3 and 550.7 t). While 17/36 pairs exceed observed maximum sham (18/36 over 24 hours) and 2/36 exceed the 36-hour limit, **0/36 pairs satisfy directional eligibility** (failure of either required closed-loop feedback run disqualifies that strategy–seed combination across all behaviour tiers, including F), leaving net metropolitan direction unresolved.

---

## Supplementary Note 6 | Formal Algebraic Verification in Lean 4 and NREL FASTSim 3.1.0 Cross-Check

### Machine-checked algebraic identities in Lean 4

Eight public algebraic identities were compiled under Lean 4.37.1 with zero `sorry`, zero `admit` and zero extra axioms beyond Lean's standard library (verifying algebraic consequences under their stated premises):

| # | Formalized identity (Lean 4 theorem) | Exact hypotheses and proved statement | Role in manuscript |
|---|---|---|---|
| 1 | `exact_cross_scale_additive_decomposition` | For any $\Delta_I,\Delta_F,\Delta_R,\Delta_A \in F$: $\Delta_A = \Delta_I + (\Delta_F - \Delta_I) + (\Delta_R - \Delta_F) + (\Delta_A - \Delta_R)$ | Exact metropolitan scale decomposition (Fig. 5a) |
| 2 | `amf_exact_scaling` | Given $\Delta_I \ne 0$ and $\mathrm{AMF} = \Delta_A / \Delta_I$: $\mathrm{AMF}\cdot\Delta_I = \Delta_A$ | Exact amplification-factor identity |
| 3 | `exact_cordon_substitution_identity` | Given $M_{\mathrm{all}} = M_{\mathrm{out}} + M_{\mathrm{cor}}$: $M_{\mathrm{all}} - M_{\mathrm{cor}} + \mu_{\mathrm{cor}} = M_{\mathrm{out}} + \mu_{\mathrm{cor}}$ | Exact cordon substitution bookkeeping (Methods) |
| 4 | `exact_critical_demand_boundary` | Given $X_0 \ne 0$, $1 + p\varepsilon \ne 0$ and $1 - \Pi_4 \ne 0$: $X_0 d (1 + p\varepsilon)/(1 - \Pi_4) = 1 \iff d = (1 - \Pi_4)/[X_0(1 + p\varepsilon)]$ | Analytical unit-load boundary |
| 5 | `grg_non_acceleration_and_grgh_refinement` | Given $v^{\mathrm{cmd}} = \min(v, \min(v_{\lim}, \max(v^*, v - b_{\mathrm{c}}\Delta t)))$ and $g,\ell \in \{0,1\}$: $v^{\mathrm{cmd}} \le v \land v^{\mathrm{cmd}} \le v_{\lim} \land g(1 - \ell) \le g$ | Strict non-acceleration & GRG-H withholding refinement |
| 6 | `exact_breakeven_vulnerable_share` | Given $b > 0$, $l > 0$ and $\omega^* = b/(b+l)$: $\Delta E(\omega^*) = 0$, $\Delta E(\omega) = (b+l)(\omega - \omega^*)$, $\omega < \omega^* \implies \Delta E(\omega) < 0$ and $\omega > \omega^* \implies \Delta E(\omega) > 0$ | Exact ICE-regime break-even law (Fig. 5f) |
| 7 | `exact_signed_net_electricity_conservation` | Given $G \ge 0$, $R \ge 0$ and $N = G - R$: $-(G + R) \le N \le G + R$ | Two-sided signed BEV net energy conservation |
| 8 | `exact_scored_cohort_conservation` | Given $D = N_{\mathrm{sched}} - (A_{\mathrm{pre}} + M_{\mathrm{pre}})$, $D = A + R + W + M$ and $D \ne 0$: $D - (A + R + W + M) = 0 \land A/D + (R + W + M)/D = 1$ | Exact vehicle-cohort conservation and CDR identity |

### Independent NREL FASTSim 3.1.0 powertrain cross-check

Identical 720 m, 94 s level synthetic arterial velocity profiles (smooth red-phase gliding and congested double-stop contrasted against untreated stop-and-go) were evaluated with NREL FASTSim 3.1.0 alongside HBEFA 4.2 (Supplementary Table 8; Fig. 6a). All **10/10** cycle-by-metric pairs agree in sign (noting that fuel/CO₂ and gross/regenerative/net BEV energy are physically linked metrics that provide dependent checks, and double-stop CO₂ magnitudes differ between +11.74 g in HBEFA 4.2 and +22.47 g in FASTSim).

---

## Supplementary Note 7 | Empirical Sensor Archives and Boundary-Dependent 2025–2050 Climate Scenarios

### Open-data empirical grounding

Six public traffic archives ground empirical mechanisms and exposure weights (Supplementary Table 9):

- **Hamburg live traffic-signal stream**: Eight consecutive December mornings (21–28 December, spanning Saturday, Sunday and the Christmas holiday week; 25 movements, 6 controllers; 588,574 green risk-seconds, 188,544 informative observations across 1,644 fixed-intercept strata, 12,001 observed green endings; internal termination causes and eco-driving exposure unobserved). Movement-day linear slope yields $\beta = +0.000641$ (SE $0.000198$, $P = 0.0014$, 3-s OR $1.0019$); statistical support weakens under controller-day clustering (identical fitted $\beta$, $P = 0.0771$), delayed-report exclusion ($P = 0.2542$) and weekday-only restriction (6 weekdays, 439,484 risk-seconds, $P = 0.2985$). Threshold-coded associations remain strongly positive under controller-day clustering: $\ge 2$ s OR $1.96$, $\ge 3$ s OR $1.82$ ($P = 1.0 \times 10^{-5}$; OR $1.46$, $P = 0.0007$ excluding delayed reports) and 2–3 s bin OR $1.49$ [1.14, 1.95]—supporting nonlinear association without proving a physical discontinuity at exactly 3 s.
- **U.S. DOT NGSIM arterial trajectories**: Programmatic audit of 250 queued stop-line crossings (250/250 classifications verified; 57 lane-change, 10 blocked and 83 censored flags overlapping across 126 excluded crossings) isolates **124 clean eligible crossings** (76 startup, 48 saturated), plotted as 248 position–time bracket points in Fig. 1g; **92 eligible discharge headways** are archived as metadata in `Source_Data_Fig1.xlsx` (not plotted as simulated-versus-observed curves).
- **Multi-city arterial pressure proxies**: Peak-hour $q_{90}$ divided by all-hour $q_{99.5}$ ($\ge 0.85$) from Zurich (205 loops: 51.2%), Berlin (224 loops: 43.3%) and NYC (196 units, including four 1-hour units: 26.9%–52.9% across boroughs; omitting the four sparse units shifts the equal-city average only from 34.40% to 34.09%, while excluding Paris shifts the three-city flow-ratio mean to 44.94%), alongside Paris (48/1,737 arcs with median occupancy $\ge 25\%$: 2.8%). These proxies define an illustrative scenario weight with no demonstrated calibration to simulated regime probabilities.

### Boundary-dependent 2025–2050 climate pathways and paired bootstrap

An earlier 960-run mixed Berlin–Munich panel recorded 332 ambiguous pairs and 20 unsafe treatment runs (16 GlidePath-inspired, 4 plain red) and was held back. The replacement four-corridor Berlin panel (960 runs = 720 compliance + 300 cleared electrification − 60 shared; three compliance runs retained 1,077, 1,285 and 212 unfinished vehicles; Supplementary Table 6) supplies per-untreated-catchment-kilometre contrasts estimated from the 120 endpoint runs (1.65% and 100% passenger BEV, full compliance, 0.5 s latency, zero noise) under **both catchment and system spatial boundaries**. Annual operational greenhouse-gas changes per billion annual untreated catchment vehicle-kilometres over 26 years (2025–2050) combine EU BEV stock assumptions (2.9% in 2025 to 33% low [earlier EU baseline], 83% central [overall EU ZEV stock proxy] and 98% rapid [corporate EU ZEV stock proxy]), IEA WEO 2024 grid intensities indexed to 2025 EU baseline ($178.5\,\mathrm{g\,CO_2e\,kWh^{-1}}$), and charging efficiency $\eta \in [0.85, 0.95]$ (central 0.90).

Corridor-and-seed sampling uncertainty uses 10,000 stratified hierarchical paired bootstrap draws resampling stable corridors and matched seeds identically across arms while conditioning on the sole vulnerable corridor (thus conditioning intervals on that single site, fixed proxy weights and assumed pathways). Under APS/central EV, catchment-boundary paired contrast GRG-H − GlidePath-inspired EAD equals **−11.18 kt CO₂e** [−21.58, −1.85] (99.39% favourable in the central scenario, 99.13%–99.55% across all **9/9** catchment scenarios excluding zero; GRG-H alone spans zero at −0.61 [−6.35, +5.20] kt), whereas substituting archived **system-wide** emissions on the exact same denominator and draws preserves the point reduction (**−11.38 kt CO₂e**, spanning −15.90 to −8.29 kt across scenarios) while widening every two-sided 95% interval across zero (**[−22.18, +2.49] kt**; 94.85% favourable; **0/9** exclude zero; Supplementary Table 7). In the combustion-only regime, GRG-H's stable mean (−0.0121 g/km) combines a positive passenger term (+0.1356 g/km) with negative non-passenger spillovers (−0.1477 g/km), leaving $\omega^*$ identified in only 37.3% of draws (plug-in 10.7%, conditional median 45.3% [3.4%, 90.3%]).

---

## Supplementary Tables 1–10

<!-- BEGIN_GENERATED_SI_TABLES -->

### Supplementary Table 1 | Berlin arterial benchmark relative to untreated traffic

18 active controllers + 1 untreated baseline (1,170 paired comparisons across 1,235 runs). The design crossed 13 Berlin catchments with 5 seeds. At 0.2% tolerance, 1,235/1,235 runs passed both fixed and clearance windows under corrected active-boundary reconciliation, versus 1,143/1,235 jointly under original reconciliation (1,146 fixed, 1,147 clearance). Contrasts through the follow-up cap weight catchments equally. 176 runs retained unfinished demand at the cap.

CO₂ changes are in kg. Intervals resample corridors with all seeds. The median, worst pair and tails refer to catchment emissions. The CDR ratio averages paired treatment-to-control completion ratios. Advisory rates count commands per eligible red-phase vehicle step. DI denotes discharge-invariant. GlidePath denotes the GlidePath-inspired implementation.

| Control strategy | Catchment mean | Catchment 95% CI | Median | System mean | System 95% CI | Worst pair | Tails >150 | Mean CDR ratio | Advisory rate (%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GRG-H (hysteresis-guarded red gliding) | −81.5 | [−177.5, −3.5] | −3.8 | −119.5 | [−249.8, −17.2] | +851.0 | 2/65 | 1.0068 | 13.18 |
| Queue-EAD (DI, updated) | −58.7 | [−136.1, −5.2] | −3.0 | −76.6 | [−185.7, −0.6] | +838.3 | 2/65 | 1.0053 | 11.06 |
| Queue-EAD (DI, legacy) | −26.7 | [−112.7, +38.4] | +0.5 | −49.2 | [−158.8, +26.2] | +1,584.4 | 2/65 | 1.0050 | 7.72 |
| Solid-red gliding + storage guard | −25.4 | [−111.2, +42.0] | −4.8 | −54.2 | [−167.5, +37.7] | +1,774.4 | 3/65 | 1.0047 | 18.69 |
| SPaT-GLOSA (DI, legacy) | −21.6 | [−61.8, +7.0] | +0.5 | −40.8 | [−104.9, +9.3] | +736.6 | 3/65 | 1.0037 | 5.20 |
| SPaT-GLOSA (standard) | −19.2 | [−119.2, +79.3] | +1.4 | −47.4 | [−174.5, +68.4] | +2,125.8 | 3/65 | 1.0039 | 22.84 |
| Eco-MPC (DI, updated) | −17.3 | [−112.1, +66.5] | −3.9 | −63.7 | [−175.3, +20.3] | +2,005.8 | 4/65 | 1.0052 | 24.80 |
| Random withholding (calibrated to GRG) | +7.3 | [−91.6, +99.1] | −1.9 | −21.7 | [−138.9, +65.5] | +2,678.9 | 4/65 | 1.0039 | 17.78 |
| GlidePath (DI, legacy) | +17.0 | [−94.0, +136.6] | +1.6 | +5.2 | [−128.4, +128.0] | +1,509.6 | 5/65 | 1.0024 | 5.40 |
| Queue-EAD (standard) | +23.7 | [−28.2, +85.5] | +3.9 | +18.4 | [−47.7, +94.9] | +1,618.7 | 4/65 | 1.0012 | 24.18 |
| GRG (unlatched guarded red gliding) | +40.4 | [−92.1, +208.2] | −3.7 | +154.9 | [−113.5, +559.5] | +3,794.2 | 4/65 | 1.0004 | 16.86 |
| SPaT-GLOSA (DI, updated) | +45.7 | [−107.7, +263.6] | −2.0 | +16.8 | [−154.4, +223.4] | +1,883.3 | 4/65 | 1.0029 | 9.66 |
| Eco-MPC (nonlinear) | +47.7 | [−45.5, +186.4] | +16.2 | +45.3 | [−90.4, +240.4] | +1,744.8 | 5/65 | 0.9963 | 52.24 |
| Solid-red gliding (legacy) | +53.6 | [−0.7, +130.8] | 0.0 | +51.6 | [+4.1, +123.9] | +2,713.3 | 5/65 | 0.9978 | 8.16 |
| GlidePath-inspired EAD | +71.3 | [−73.9, +286.0] | −3.9 | +116.0 | [−107.6, +457.8] | +2,095.5 | 9/65 | 0.9903 | 20.21 |
| Eco-MPC (DI, legacy) | +82.8 | [−77.1, +297.2] | +1.2 | +82.5 | [−96.8, +280.3] | +2,791.6 | 6/65 | 1.0007 | 17.39 |
| Solid-red gliding (plain) | +94.3 | [−41.8, +318.2] | −8.0 | +86.2 | [−60.7, +294.6] | +4,006.1 | 6/65 | 1.0000 | 22.65 |
| GlidePath (DI, updated) | +94.8 | [−63.3, +273.7] | −2.9 | +70.8 | [−95.4, +235.9] | +2,457.1 | 6/65 | 1.0004 | 11.13 |

GlidePath-inspired EAD reduced mean catchment CO₂ in 9/13 corridors. Omitting Mitte 1 changed the means to −21.9 kg in the catchment and −30.8 kg system-wide.

---

### Supplementary Table 2 | Signal timing, finite storage and car-following sensitivity

Paired catchment CO₂ changes with GlidePath-inspired EAD across 6 Berlin sites (40 site–seed pairs). The 592 runs comprise 520 factorial and intervention runs plus 72 Intelligent Driver Model (IDM) runs. Group means weight sites equally.

**Part A — Physical finite-storage signal-timing contrasts**

Each Δ compares advice with untreated traffic under native actuated timing or replay of the untreated signal sequence. Both retain finite road storage.

| Catchment / stratum | Native Δ (kg) | Replay Δ (kg) | Native − Replay (kg) |
|---|---:|---:|---:|
| Berlin Mitte 1 (adverse) | +1,275.7 | +790.6 | +485.1 |
| Berlin Arterial 2 (adverse) | +123.0 | −100.8 | +223.8 |
| Berlin Mitte 2 (adverse) | +1.1 | +8.6 | −7.5 |
| Berlin Arterial 4 (comparison) | −370.6 | +267.3 | −637.8 |
| Berlin Arterial 6 (comparison) | −70.1 | −116.1 | +45.9 |
| Berlin Arterial 3 (comparison) | −31.1 | −4.8 | −26.3 |
| **Adverse 3-site mean** | +466.6 | +232.8 | +233.8 |
| **All 6-site mean** | +154.7 | +140.8 | +13.9 |

At Arterial 2 the median native minus replay contrast was −17.0 kg. Only 2/10 seed contrasts were positive.

**Part B — Diagnostic decomposition with an absorbing reservoir**

The reservoir removes overflow vehicles and truncates their trajectories. The finite-storage timing contrast in Part A equals the signal term plus the interaction.

| Catchment / stratum | Native Δ (kg) | Replay, reservoir (kg) | Signal term (kg) | Storage term (kg) | Signal × storage (kg) | Signal precedes queue |
|---|---:|---:|---:|---:|---:|---:|
| Berlin Mitte 1 (adverse) | +1,275.7 | +739.6 | +515.3 | +51.0 | −30.2 | 10/10 |
| Berlin Arterial 2 (adverse) | +123.0 | −40.2 | +57.2 | −60.5 | +166.6 | 10/10 |
| Berlin Mitte 2 (adverse) | +1.1 | −3.6 | −1.7 | +12.2 | −5.8 | 5/5 |
| Berlin Arterial 4 (comparison) | −370.6 | −461.7 | +110.9 | +728.9 | −748.7 | 5/5 |
| Berlin Arterial 6 (comparison) | −70.1 | −185.6 | +123.4 | +69.5 | −77.5 | 3/5 |
| Berlin Arterial 3 (comparison) | −31.1 | −28.2 | +20.2 | +23.4 | −46.5 | 5/5 |
| **Adverse 3-site mean** | +466.6 | +231.9 | +190.3 | +0.9 | +43.5 | 25/25 |
| **All 6-site mean** | +154.7 | +3.4 | +137.6 | +137.4 | −123.7 | 38/40 |

**Part C — Single-cycle interventions and car-following sensitivity**

| Counterfactual / car-following test | Metric | Adverse 3 sites | All 6 sites / eligible set |
|---|---|---:|---:|
| Extend green, eligible pairs | Queue rescue (%) | 28.6 (n=16) | 37.5 [95% CI 3.7, 73.4] (n=20) |
| Sham intervention (identical in 40/40 pairs) | Conditional queue rescue (%) | 0.0 | 0.0 |
| Extend green, unrestricted equal-site | Queue rescue (%) | +12.2 | −89.1 |
| Extend green, unrestricted pooled | Queue rescue (%) | +12.2 (n=25) | −26.5 (n=40) |
| Inject one cycle of advice | Share of queue change (%) | +11.2 | +6.6 |
| Remove one cycle of advice, equal-site | CO₂ / queue rescue (%) | 49.2 / 58.6 | −0.2 / +23.1 |
| Remove one cycle of advice, strict eligibility | Queue rescue (%) | 57.7 (n=6) | 31.5 (n=9) |
| Attempt discharge-slot recovery | Eligible pairs | n=1 | n=1 |
| GlidePath-inspired EAD | Krauss / IDM mean ΔCO₂ (kg) | +621.1 / +529.6 | +186.2 / +151.7 (signs agree at 4/6 sites) |
| GRG (unlatched guarded red gliding) | Krauss / IDM mean ΔCO₂ (kg) | −201.6 / −3.4 | +57.1 / +46.1 (signs agree at 5/6 sites) |
| GRG-H (hysteresis-guarded red gliding) | Krauss / IDM mean ΔCO₂ (kg) | −201.2 / +2.6 (sign reversal) | −277.4 / −160.0 (signs agree at 2/6 sites) |

Among eligible pairs, extending green saved 7,274,383 vehicle-seconds over 19,383,777.5 excess vehicle-seconds. Mitte 1 contributed 81.28% of the denominator. Queue time decreased in 13/20 eligible pairs. Eligibility requires excess queuing, event precedence, matching prior trajectories and restoration of the targeted event. The sham matched the prior trajectory in 20/20 eligible pairs. Unrestricted estimates include all pairs. Equal-site estimates divide site-averaged changes, whereas pooled estimates divide sums across pairs.

---

### Supplementary Table 3 | Synthetic one-dimensional chain surface and loading–unloading hysteresis summary

Synthetic arterial chains with 3, 6, 12 intersections used fixed or actuated timing. Demand multiplier d ∈ [0.70, 1.30] (step 0.06) was evaluated at 11 levels with 3 seeds per level. The 198 settings comprised 6 reference cases, 144 varying uptake and 48 varying headway.

| Diagnostic quantity | Value | 95% CI / test statistic | Interpretation |
|---|---:|---|---|
| Synthetic surface simulations | 6,534 | 198 slices | Penetration and headway varied separately |
| Minimum analytical load at d = 0.70 | 1.136 | — | The tested range bracketed analytical onset in 0/198 settings |
| Supported service-collapse onset | 0/198 | — | No onset boundary identified in the tested range |
| Interpolated CO₂ sign reversal | 134/198 | 115 negative to positive, 19 positive to negative | First crossing as demand increases |
| Hysteresis ramp simulations | 384 | 8 paired seeds | 90 cycles per ramp, free or pre-congested initial conditions |
| Queue (vehicles), all strategies | +91.95 | [+75.53, +107.77], Wilcoxon p = 0.0078 | Unloading minus loading per cycle (384 ramps) |
| CO₂ (kg), all strategies | +13.39 | [+11.69, +15.03], Wilcoxon p = 0.0078 | Unloading minus loading per cycle (384 ramps) |
| Queue (vehicles), untreated only | +76.87 | [+62.20, +90.90], Wilcoxon p = 0.0078 | Unloading minus loading per cycle (96 ramps) |
| CO₂ (kg), untreated only | +12.66 | [+10.87, +14.33], Wilcoxon p = 0.0078 | Unloading minus loading per cycle (96 ramps) |
| Post-unload recovery (%) | 72.9 | 280/384 ramps | Final three-cycle mean queue at or below the maximum over the first three free-start cycles |

The analysis excluded 16 Berlin surface slices (480 runs, 67 invalid pairs). Among these runs, 24 recorded collisions or teleports and 148 met the collapse criterion.

---

### Supplementary Table 4 | Prospective transfer to Munich and Bologna

**Part A — Prediction of catchment and system CO₂ changes and service collapse**

Before prediction, 180 untreated runs characterized 24 actuated Munich sites (120 runs) and 12 fixed-time Bologna sites (60 runs). The subsequent 965 runs (610 Munich, 355 Bologna) comprised 880 treatments and 85 matched controls. Bologna had 0 actuated gap-outs.

Mean absolute errors (MAE, kg) and Spearman correlations compare site means. The physical model uses ridge regression on four traffic indicators and their maximum. The benchmarks predict zero change or use only untreated service load. A separate logistic model predicts collapse. The same site–seed counts and AUROC apply to both CO₂ outcomes. Collapse requires storage occupancy ≥85% on the same lane for 3 consecutive cycles or a completed demand ratio below 0.95 with residual backlog.

| City | Strategy | Outcome | Physical MAE | Zero MAE | Scalar MAE | Spearman | Collapse AUROC | Collapses |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Munich | GlidePath | Catchment | 449.5 | 10.7 | 49.1 | −0.253 | 0.465 | 7/120 |
| Munich | GlidePath | System | 962.8 | 410.9 | 436.3 | −0.185 | 0.465 | 7/120 |
| Munich | Plain red | Catchment | 165.8 | 13.9 | 74.8 | −0.003 | — | 1/120 |
| Munich | Plain red | System | 303.0 | 197.6 | 227.1 | +0.001 | — | 1/120 |
| Munich | GRG | Catchment | 170.9 | 46.5 | 64.8 | +0.121 | 0.607 | 3/120 |
| Munich | GRG | System | 554.3 | 235.3 | 266.8 | −0.005 | 0.607 | 3/120 |
| Munich | GRG-H | Catchment | 129.4 | 11.5 | 59.3 | −0.265 | — | 0/120 |
| Munich | GRG-H | System | 159.1 | 131.3 | 133.3 | +0.502 | — | 0/120 |
| Bologna | GlidePath | Catchment | 708.8 | 17.2 | 132.1 | −0.098 | 0.283 | 21/60 |
| Bologna | GlidePath | System | 1,168.3 | 17.2 | 227.6 | +0.217 | 0.283 | 21/60 |
| Bologna | Plain red | Catchment | 260.5 | 9.4 | 129.8 | +0.270 | 0.869 | 20/60 |
| Bologna | Plain red | System | 274.4 | 13.4 | 86.7 | +0.277 | 0.869 | 20/60 |
| Bologna | GRG | Catchment | 329.1 | 8.8 | 56.4 | −0.155 | 0.259 | 21/60 |
| Bologna | GRG | System | 760.0 | 16.2 | 198.8 | −0.338 | 0.259 | 21/60 |
| Bologna | GRG-H | Catchment | 212.1 | 4.5 | 135.8 | +0.235 | 0.212 | 20/60 |
| Bologna | GRG-H | System | 298.1 | 16.0 | 200.9 | −0.057 | 0.212 | 20/60 |

Physical MAE exceeded both benchmarks in 16/16 tests. Each city formed a single connected cluster of overlapping catchments, so overlap-cluster rank confidence intervals were unavailable. Dashes indicate insufficient events for AUROC. Of Munich sites with at least one GlidePath collapse, 6/7 passed the GlidePath screen.

**Part B — Munich system CO₂, isolated versus simultaneous deployment across 24 corridors**

The regime screen requires model support, a one-sided 95% upper bound below 1.0 and an untreated completed demand ratio of at least 0.99 in every seed. Coverage uses untreated vehicle-kilometres travelled (VKT) on eligible approach edges. Inactive sites contribute zero to isolated totals and equal-site means. The signed non-additivity gap is the simultaneous total minus the sum of isolated changes. Changes are in kg. Intervals use 5 paired seeds.

| Deployment policy | Active sites | Covered VKT (%) | Isolated mean | Isolated sum [95% CI] | Simultaneous total [95% CI] | Signed gap [95% CI] |
|---|---:|---:|---:|---:|---:|---:|
| GlidePath (all sites) | 24/24 | 100.0 | +275.6 | +6,615.2 [−3,665.3, +20,308.8] | −120.8 [−328.8, +11.8] | −6,736.1 [−20,287.0, +3,336.5] |
| Plain red (all sites) | 24/24 | 100.0 | +92.3 | +2,216.0 [−4,030.5, +5,977.4] | −131.5 [−331.3, −13.2] | −2,347.4 [−6,006.8, +3,709.8] |
| GRG (all sites) | 24/24 | 100.0 | +174.6 | +4,189.8 [−2,450.5, +10,897.7] | +368.1 [−309.1, +1,420.6] | −3,821.7 [−10,458.0, +2,803.3] |
| GRG-H (all sites) | 24/24 | 100.0 | +33.6 | +807.2 [−3,636.4, +3,849.3] | −76.8 [−310.2, +120.8] | −884.0 [−3,767.1, +3,360.5] |
| GRG-H (regime screen) | 18/24 | 66.5 | +22.5 | +541.2 [−2,852.7, +2,958.1] | −71.0 [−335.1, +181.2] | −612.2 [−2,956.9, +2,598.9] |
| GRG-H (random mask) | 18/24 | 77.9 | +24.0 | +575.6 [−3,313.2, +3,270.8] | −35.1 [−302.8, +231.0] | −610.8 [−3,043.8, +2,991.5] |
| GRG-H (scalar saturation mask) | 18/24 | 68.1 | +55.8 | +1,338.3 [−2,353.4, +4,045.3] | −130.5 [−322.9, −4.8] | −1,468.8 [−4,112.3, +2,053.5] |

Across all sites, GRG-H − GlidePath was −5,808.0 kg for summed isolated changes and +44.1 kg for simultaneous deployment.

**Additional screened comparisons in Fig. 6c**

| Strategy | Active sites | Isolated sum [95% CI] | Simultaneous total [95% CI] | Signed gap [95% CI] |
|---|---:|---:|---:|---:|
| GlidePath | 16/24 | +4,690.6 [−1,948.0, +12,803.8] | −138.7 [−346.3, −11.0] | −4,829.2 [−12,816.5, +1,604.0] |
| Plain red | 20/24 | +874.3 [−4,024.2, +4,586.1] | −122.6 [−312.1, −7.8] | −996.9 [−4,620.6, +3,698.7] |
| GRG | 18/24 | +1,646.7 [−2,543.1, +6,020.6] | −144.6 [−359.4, −6.5] | −1,791.3 [−6,050.1, +2,182.4] |

---

### Supplementary Table 5 | Hybrid metropolitan Berlin-Mitte cordon coupling, convergence and duplicate-identity sham calibration

135 total runs = 45 two-way closed-loop (36 treatment + 9 untreated) + 45 feedback-disabled + 36 one-way + 9 sham. The table summarizes the 36 two-way treatment runs for fixed routes (F), rerouting (R) and departure-time and mode adaptation (A). Reported emissions changes use the unscaled untreated reference. Paired clearance under R and A uses a demand-matched untreated run. Parentheses give cleared pairs. Fixed routes require no convergence test.

The 36-h operational horizon (144 quarter-hours, zero added transit factor) yielded 0/36 eligible directional decisions. The decision limit is the largest absolute value among the sham observations and both endpoints of the 95% confidence interval for the sham mean. The 24-h sensitivity limits were 28.7 / 228.3 / 550.7 t (F / R / A), with 18/36 raw changes exceeding observed sham maxima.

| Control arm | Behavior | Strictly converged | Treatment / pair cleared | 07:00–08:00 cordon ΔCO₂ (kg) | 07:00–10:00 cordon ΔCO₂ (kg) | 36-h hybrid ΔCO₂ (t) | Sham max abs / decision limit (t) |
|---|---|---:|---:|---:|---:|---:|---:|
| GlidePath-inspired EAD | F | N/A | 0/3 (0/3) | +207.2 | +4,142.5 | +6.0 | 15.8 / 30.8 |
| GlidePath-inspired EAD | R | 0/3 | 0/3 (0/3) | +167.6 | +3,198.0 | −91.5 | 95.1 / 240.8 |
| GlidePath-inspired EAD | A | 0/3 | 0/3 (0/3) | +197.8 | +5,262.1 | −157.2 | 293.6 / 644.0 |
| Solid-red gliding (plain) | F | N/A | 3/3 (3/3) | −3.2 | −1.9 | +25.8 | 15.8 / 30.8 |
| Solid-red gliding (plain) | R | 0/3 | 1/3 (1/3) | +379.7 | +4,932.6 | −17.2 | 95.1 / 240.8 |
| Solid-red gliding (plain) | A | 1/3 | 3/3 (2/3) | +8.1 | +9.0 | −99.7 | 293.6 / 644.0 |
| GRG (unlatched guarded red gliding) | F | N/A | 3/3 (3/3) | −1.6 | −1.1 | +11.1 | 15.8 / 30.8 |
| GRG (unlatched guarded red gliding) | R | 0/3 | 3/3 (0/3) | −11.3 | −14.5 | −77.4 | 95.1 / 240.8 |
| GRG (unlatched guarded red gliding) | A | 1/3 | 3/3 (1/3) | +35.7 | +37.3 | −101.6 | 293.6 / 644.0 |
| GRG-H (hysteresis-guarded red gliding) | F | N/A | 3/3 (3/3) | −1.4 | +0.9 | +4.5 | 15.8 / 30.8 |
| GRG-H (hysteresis-guarded red gliding) | R | 2/3 | 3/3 (3/3) | −23.5 | −23.9 | −77.9 | 95.1 / 240.8 |
| GRG-H (hysteresis-guarded red gliding) | A | 1/3 | 2/3 (1/3) | +240.4 | +3,114.2 | −162.0 | 293.6 / 644.0 |

Across 24 required R and A comparisons, demand-matched untreated runs recorded 5 scored and 3 warm-up collision-triggered teleports. The subset of 14 untreated runs that failed to clear accounted for 1 scored and 2 warm-up records. Counts aggregate coupling passes. In 1/3 GRG-H rerouting comparisons, the model converged strictly and both runs were free of recorded collisions and teleports.

---

### Supplementary Table 6 | Passenger fleet electrification and human compliance in 4 Berlin catchments

960 = 720 compliance + 300 electrification − 60 shared runs. All 300 electrification runs cleared. 3 compliance runs retained unfinished demand (1,077 vehicles under GlidePath-inspired EAD, 1,285 vehicles under Solid-red gliding, 212 vehicles under GRG-H). Paired changes compare electrification runs with untreated traffic. Unsafe counts refer to the displayed electrification condition and the entire Berlin panel for that strategy, respectively.

| Control arm | Passenger BEV share (%) | Mean ΔCO₂ (kg) | Mean change in net battery energy (kWh) | Mean ΔPM₁₀ (exhaust + non-exhaust) (g) | Mean ΔNOₓ (g) | Unsafe runs (condition / panel) |
|---|---:|---:|---:|---:|---:|---:|
| GlidePath-inspired EAD | 1.65 | +5.4 | +0.03 | −0.7 | +3.8 | 0 / 1 |
| GlidePath-inspired EAD | 25.00 | +4.2 | +0.14 | −0.6 | +3.6 | 0 / 1 |
| GlidePath-inspired EAD | 50.00 | +2.2 | +0.54 | −0.5 | +2.7 | 0 / 1 |
| GlidePath-inspired EAD | 75.00 | +0.9 | +0.67 | −0.4 | −0.4 | 0 / 1 |
| GlidePath-inspired EAD | 100.00 | −0.7 | +1.06 | −0.3 | −0.8 | 0 / 1 |
| Solid-red gliding (plain) | 1.65 | +0.1 | +0.04 | −0.3 | −2.4 | 0 / 0 |
| Solid-red gliding (plain) | 25.00 | +0.6 | −0.48 | −0.3 | −1.7 | 0 / 0 |
| Solid-red gliding (plain) | 50.00 | +0.1 | −0.46 | −0.2 | +2.7 | 0 / 0 |
| Solid-red gliding (plain) | 75.00 | +0.1 | −0.52 | −0.1 | −0.5 | 0 / 0 |
| Solid-red gliding (plain) | 100.00 | 0.0 | −0.49 | −0.1 | −0.2 | 0 / 0 |
| GRG (unlatched guarded red gliding) | 1.65 | −0.7 | +0.09 | −0.4 | −0.3 | 0 / 1 |
| GRG (unlatched guarded red gliding) | 25.00 | −0.2 | −0.23 | −0.3 | −2.6 | 0 / 1 |
| GRG (unlatched guarded red gliding) | 50.00 | −0.4 | −0.20 | −0.2 | +1.0 | 0 / 1 |
| GRG (unlatched guarded red gliding) | 75.00 | −0.2 | −0.46 | −0.2 | −1.5 | 0 / 1 |
| GRG (unlatched guarded red gliding) | 100.00 | −0.5 | −0.21 | −0.2 | −0.7 | 0 / 1 |
| GRG-H (hysteresis-guarded red gliding) | 1.65 | +0.1 | +0.03 | −0.3 | +0.4 | 0 / 1 |
| GRG-H (hysteresis-guarded red gliding) | 25.00 | −0.2 | −0.06 | −0.3 | −0.8 | 0 / 1 |
| GRG-H (hysteresis-guarded red gliding) | 50.00 | −0.4 | +0.17 | −0.2 | +1.5 | 0 / 1 |
| GRG-H (hysteresis-guarded red gliding) | 75.00 | −0.2 | +0.12 | −0.2 | −1.6 | 0 / 1 |
| GRG-H (hysteresis-guarded red gliding) | 100.00 | −0.4 | +0.41 | −0.1 | −0.4 | 0 / 1 |

The separate Berlin–Munich panel of 960 runs was excluded because 332 comparisons were ambiguous. It included 16 unsafe GlidePath EAD runs and 4 unsafe plain solid-red runs.

---

### Supplementary Table 7 | Cumulative 2025–2050 operational emissions by accounting boundary

Cumulative changes in operational emissions (kt CO₂e) assume one billion untreated catchment vehicle-kilometres in each of 26 years. Estimates use 10,000 hierarchical paired bootstrap draws across 9 combinations of EU grid intensities indexed to IEA WEO 2024 pathways and passenger electrification scenarios. Both boundaries use the same untreated catchment distance, exposure weights and paired draws. The system boundary includes traffic changes outside the catchment.

Individual catchment estimates compare each strategy with untreated traffic. Paired contrasts are GRG-H − GlidePath. Favourable draws give a negative paired contrast. Brackets enclose 95% confidence intervals.

| Grid | EV pathway | GlidePath catchment | GRG-H catchment | Paired catchment [95% CI] | Favourable (%) | Paired system [95% CI] | Favourable (%) |
|---|---|---:|---:|---:|---:|---:|---:|
| STEPS | Low EV | +15.15 [+7.19, +24.18] | +0.09 [−6.99, +6.89] | −15.06 [−28.69, −2.85] | 99.55 | −15.90 [−30.32, +2.38] | 95.76 |
| STEPS | Central EV | +10.61 [+4.68, +17.24] | −0.60 [−6.38, +5.24] | −11.21 [−21.70, −1.85] | 99.40 | −11.45 [−22.38, +2.52] | 94.84 |
| STEPS | Rapid EV | +7.57 [+2.89, +12.67] | −1.06 [−6.10, +4.19] | −8.63 [−17.01, −1.13] | 99.13 | −8.47 [−17.17, +2.64] | 93.76 |
| APS | Low EV | +15.13 [+7.17, +24.12] | +0.08 [−6.97, +6.86] | −15.04 [−28.65, −2.85] | 99.55 | −15.87 [−30.24, +2.36] | 95.76 |
| APS | Central EV | +10.57 [+4.67, +17.14] | −0.61 [−6.35, +5.20] | −11.18 [−21.58, −1.85] | 99.39 | −11.38 [−22.18, +2.49] | 94.85 |
| APS | Rapid EV | +7.52 [+2.90, +12.54] | −1.07 [−6.04, +4.14] | −8.59 [−16.90, −1.13] | 99.16 | −8.37 [−16.92, +2.56] | 93.87 |
| NZE | Low EV | +15.11 [+7.16, +24.10] | +0.08 [−6.96, +6.83] | −15.03 [−28.63, −2.87] | 99.55 | −15.84 [−30.17, +2.35] | 95.78 |
| NZE | Central EV | +10.54 [+4.69, +17.07] | −0.62 [−6.32, +5.16] | −11.16 [−21.50, −1.85] | 99.40 | −11.32 [−22.04, +2.44] | 94.87 |
| NZE | Rapid EV | +7.48 [+2.90, +12.42] | −1.08 [−6.03, +4.12] | −8.56 [−16.82, −1.12] | 99.15 | −8.29 [−16.75, +2.50] | 93.87 |

---

### Supplementary Table 8 | Independent vehicle powertrain cross-check (SUMO HBEFA4 versus NREL FASTSim 3.1.0)

Paired drive-cycle energy and emissions contrasts on level synthetic arterial approaches (10/10 cycle-by-metric comparisons agreed in sign).

| Synthetic approach contrast | Powertrain metric | SUMO HBEFA4 Δ | NREL FASTSim 3.1.0 Δ | Absolute spread | Sign concordant |
|---|---|---:|---:|---:|:---:|
| Smooth red-phase gliding vs untreated stop-and-go | ICE fuel burn (g) | −1.21 | −1.53 | 0.32 | Yes |
| Smooth red-phase gliding vs untreated stop-and-go | ICE tailpipe CO₂ (g) | −3.74 | −4.58 | 0.84 | Yes |
| Smooth red-phase gliding vs untreated stop-and-go | BEV gross battery draw, incl. auxiliaries (Wh) | −6.19 | −6.90 | 0.71 | Yes |
| Smooth red-phase gliding vs untreated stop-and-go | BEV regenerative energy (Wh) | −2.34 | −2.54 | 0.20 | Yes |
| Smooth red-phase gliding vs untreated stop-and-go | BEV net electrical energy (Wh) | −3.84 | −4.35 | 0.51 | Yes |
| Congested double-stop vs untreated stop-and-go | ICE fuel burn (g) | +3.81 | +7.50 | 3.70 | Yes |
| Congested double-stop vs untreated stop-and-go | ICE tailpipe CO₂ (g) | +11.74 | +22.47 | 10.72 | Yes |
| Congested double-stop vs untreated stop-and-go | BEV gross battery draw, incl. auxiliaries (Wh) | +24.40 | +34.04 | 9.64 | Yes |
| Congested double-stop vs untreated stop-and-go | BEV regenerative energy (Wh) | +18.44 | +23.48 | 5.04 | Yes |
| Congested double-stop vs untreated stop-and-go | BEV net electrical energy (Wh) | +5.96 | +10.56 | 4.60 | Yes |

---

### Supplementary Table 9 | Empirical observations and arterial pressure indicators

Hamburg observations in 2026 cover 8 consecutive winter mornings (21–28 Dec, incl. 2 weekend days). Discrete-time logistic regressions estimate the association between observed green endings and elapsed time since positive detector occupancy. Intercepts vary by movement, elapsed green second, program and transit request. Linear coefficients are per second.

| Hamburg sample | Exposure and clustering | Observations | Estimate |
|---|---|---|---|
| All mornings | Linear, movement-day | 588,574 risk-seconds (12,001 endings, 188,544 informative observations) | β = +0.000641 (SE 0.000198), p = 0.0014 |
| All mornings | Linear, controller-day | 48 clusters | p = 0.0771 |
| Delayed reports excluded | Linear, controller-day | 480,534 risk-seconds | p = 0.2542 |
| 6-weekday refit | Linear, movement-day | 439,484 risk-seconds (9,164 endings, 150 clusters) | β = +0.000486 (SE 0.000466), p = 0.2985 |
| All mornings | ≥3 s detector threshold, controller-day | 588,574 risk-seconds | OR = 1.82 [95% CI 1.43, 2.32], p = 1.0×10⁻⁵ |
| Delayed reports excluded | ≥3 s detector threshold, controller-day | 480,534 risk-seconds | OR = 1.46 [95% CI 1.19, 1.80], p = 0.0007 |

NGSIM (Lankershim and Peachtree) yielded 250/250 audited classifications and 124 eligible clean crossings (76 startup, 48 saturated), with 92 eligible headways. Overlapping flags included 57 lane-change, 10 blocked and 83 censored observations.

The flow ratio uses peak-hour q90 (07:00–08:59 local time) divided by all-hour q99.5 for each unit. Of 196 usable New York City units, 4 had only one observed hour each. Paris uses arc occupancy.

| City | High-pressure definition | Observed units | High-pressure share |
|---|---|---|---:|
| Zurich | Flow ratio ≥ 0.85 | 205 inductive loops | 51.2% |
| Berlin | Flow ratio ≥ 0.85 | 224 inductive loops | 43.3% |
| New York City — Bronx | Flow ratio ≥ 0.85 | 42 directional units | 47.6% |
| New York City — Brooklyn | Flow ratio ≥ 0.85 | 39 directional units | 38.5% |
| New York City — Manhattan | Flow ratio ≥ 0.85 | 52 directional units | 26.9% |
| New York City — Queens | Flow ratio ≥ 0.85 | 29 directional units | 41.4% |
| New York City — Staten Island | Flow ratio ≥ 0.85 | 34 directional units | 52.9% |
| Paris | Arc median occupancy ≥ 25% | 48/1,737 high-pressure arcs | 2.8% |

---

### Supplementary Table 10 | Implemented speed advisories and their published counterparts

All strategies use vehicle speed, the speed limit, distance to the stop line and movement-specific signal phase and timing (SPaT). Fixed-time predictions follow the signal programme. Actuated predictions use the current switch estimate and phase duration limits to estimate the earliest green window.

| Family | Additional inputs | Signal prediction | Longitudinal control | Relation to published prototype |
|---|---|---|---|---|
| SPaT-GLOSA | Leader gap and speed | Check whether the current green is reachable, then target the next green if needed | Divide distance by time to arrival, with bounded slowing and a coasting rule | [Katsaros et al.](https://doi.org/10.1109/IWCMC.2011.5982524) assess the phase at arrival, including acceleration on yellow. Here advice is confined to red and green. |
| GlidePath-inspired EAD | Leader gap and speed | Target an attainable green or the next opening | Update the speed target each step with bounded slowing and fixed acceleration increments | [Altan et al.](https://doi.org/10.1109/TIV.2017.2767289) construct jerk-limited trigonometric and linear profiles. The implementation approximates that motion with local speed updates. |
| Queue-EAD | Same-lane queue count, leader gap and speed | Allow for start-up and queue discharge at green | Divide distance to the estimated queue tail by time to its release, with bounded slowing | [Yang et al.](https://doi.org/10.1109/TITS.2016.2613740) predict a queue wave and optimise fuel use. Here fixed vehicle spacing and headway translate the observed queue into a target. |
| Nonlinear Eco-MPC | Leader gap and speed, acceleration limits | Green timing sets a speed reference or a stopping constraint | Sequential quadratic programming balances fuel per distance, speed, acceleration and following gap | [Kamal et al.](https://doi.org/10.1109/TCST.2012.2198478) model driving torque and predict leader motion. Here acceleration is bounded and the leader retains its current speed in the forecast. |
| GRG | Queue count, nearby traffic, detector timing and lane storage | On red, add start-up loss and discharge headways to time until green | Reduce speed towards the first available slot, subject to braking and traffic constraints | This study adds storage, discharge and detector checks to red-phase gliding. |
| GRG-H | GRG inputs plus residual queues and storage history | Same red-phase slot estimate as GRG | Withhold GRG advice after a residual queue or storage shortfall | This study adds movement-level memory. Advice resumes after successive cycles with spare storage and no residual queue. |

<!-- END_GENERATED_SI_TABLES -->
