# Supplementary Information: When eco-driving increases urban carbon emissions

**Authors:** [Author list — see submission metadata]  
**Journal:** *Nature Sustainability* (Analysis)

---

## Contents

- **Supplementary Note 1** | Multi-Zone Clearance-Inclusive Accounting and Cohort Conservation
- **Supplementary Note 2** | Longitudinal Advisory Controllers and Hysteresis-Guarded Red Gliding (GRG-H)
- **Supplementary Note 3** | Causal Factorial Design, Single-Cycle Counterfactuals and Car-Following Replication
- **Supplementary Note 4** | Synthetic Arterial Chains, Hysteresis Ramps and Zero-Exposure External Transfer
- **Supplementary Note 5** | Hybrid Metropolitan Berlin-Mitte Coupling and Duplicate-Identity Sham Calibration
- **Supplementary Note 6** | Formal Algebraic Verification in Lean 4 and NREL FASTSim 3.1.0 Powertrain Cross-Check
- **Supplementary Note 7** | Empirical Open-Data Processing and 2025–2050 Operational Climate Pathways
- **Supplementary Tables 1–9** | Complete Quantitative Ledgers

---

## Supplementary Note 1 | Multi-Zone Clearance-Inclusive Accounting and Cohort Conservation

### Spatial partitioning and city-specific simulation clocks

Evaluating longitudinal speed advisories solely on equipped vehicles or inside a single signalized approach overlooks two systematic externalities: slowed vehicles reshape arriving platoons and discharging queues on adjacent approaches, and spillback queues displace idling emissions into upstream cross-streets beyond the advised corridor. For every corridor $j$ in Berlin (13 catchments), Munich (24 catchments) and Bologna (12 catchments), we freeze a deterministic directed-lane partition prior to any treatment run:

1. **Controlled core** ($\Omega_{\mathrm{core},j}$): all advised approach lanes together with internal junction lanes belonging to the controlled signalized intersection(s);
2. **Directed two-cycle propagation catchment ring** ($\Omega_{\mathrm{ring},j}$): upstream lanes within a two-cycle propagation distance (nominally $2 \times 90\,\mathrm{s} \times 4\,\mathrm{m\,s^{-1}} = 720\,\mathrm{m}$) subject to an upstream signal condition, together with downstream receiving links, excluding the core (network-boundary truncation occurs at 21/24 Munich and 12/12 Bologna catchments);
3. **Exterior network** ($\Omega_{\mathrm{ext},j}$): all remaining directed lanes of the urban street network.

Catchment emissions equal the sum over $\Omega_{\mathrm{core},j} \cup \Omega_{\mathrm{ring},j}$, while total system emissions sum across all three disjoint zones ($\Omega_{\mathrm{sys}} = \Omega_{\mathrm{core},j} \cup \Omega_{\mathrm{ring},j} \cup \Omega_{\mathrm{ext},j}$). Including internal junction lanes inside $\Omega_{\mathrm{core},j}$ eliminates boundary-omission bias caused by vehicles accelerating across intersections.

Simulation clocks match each city's calibrated network scenario: Berlin corridor and cordon experiments use 0.5 s time steps, 1,800 s warm-up and a half-open [25,200, 28,800) s advisory hour (07:00–08:00; cordon clearance cap 36,000 s); Munich uses 1.0 s steps, 1,800 s warm-up, [25,200, 28,800) s advisory hour and a 30,600 s clearance cap; Bologna uses 1.0 s steps, 600 s warm-up, [600, 3,600) s advisory window and a 4,800 s clearance cap; synthetic arterial chains use 360 s warm-up and half-open [360, 2,160) s (or [360, 8,460) s for 90-cycle hysteresis ramps).

### Cohort conservation, reconciliation procedures and unfinished demand

Every simulation tracks a conserved scored cohort $N_{\mathrm{due}}$ comprising all scheduled vehicles due through the end of the advisory window—including vehicles already running at the end of warm-up (for example, 1,566, 1,548 and 1,545 vehicles running at 07:00 across the three fixed-route Berlin-Mitte seeds)—minus pre-window arrivals and removals ($N_{\mathrm{due}} = N_{\mathrm{sched}} - N_{\mathrm{arr,pre}} - N_{\mathrm{rem,pre}}$). Speed advice switches off at the end of the advisory window and the cohort is tracked until exit or the clearance cap $t_{\mathrm{end}}$. Every scored vehicle occupies exactly one state at $t_{\mathrm{end}}$:

$$
N_{\mathrm{due}} = N_{\mathrm{arr}}(t_{\mathrm{end}}) + N_{\mathrm{run}}(t_{\mathrm{end}}) + N_{\mathrm{wait}}(t_{\mathrm{end}}) + N_{\mathrm{rem}}(t_{\mathrm{end}}),
$$

with completed demand ratio $\mathrm{CDR} = N_{\mathrm{arr}}(t_{\mathrm{end}}) / N_{\mathrm{due}}$. Waiting-time teleportation is disabled throughout all simulations, whereas collision-triggered teleports remain explicitly logged and retained (occurring in six of 1,235 Berlin tournament runs and five scaled metropolitan baseline arms, plus three warm-up events); $N_{\mathrm{rem}} = 0$ in all non-reservoir experiments.

To verify emissions accounting against SUMO's internal XML outputs, we compare live per-step summed vehicle emissions against lane-level and trip-level aggregates. Under the original reconciliation procedure, 1,146 of 1,235 Berlin tournament runs pass the 0.2% relative discrepancy tolerance on the fixed window, 1,147 pass on the clearance window and 1,143 pass jointly. Under the corrected active-boundary reconciliation procedure—which properly accounts for active boundary vehicles traversing lanes at window transitions—all **1,235 of 1,235** Berlin tournament runs reconcile within **0.2%** on both the fixed window and the clearance window, verified directly from raw simulation outputs across all 1,235 distinct runs and 1,170 paired treatment–baseline comparisons. Exactly 176 of 1,235 runs retain unfinished demand ($\mathrm{CDR} < 1$) at the clearance cap, affecting 240 of 1,170 paired comparisons (106 both sides, 74 baseline-only, 60 treatment-only). Because unfinished demand can appear on either side of a paired contrast, we quantify its impact via symmetric residual-demand bounds (shifting the GRG-H catchment point bound to +7.66 kg and upper mean CI to +82.52 kg) rather than treating paired contrasts as one-sided lower bounds.

### Pollutant and battery-electric energy conventions

Tailpipe and non-exhaust emissions are evaluated using HBEFA 4.2 factors calibrated to the official 2022 Berlin passenger fleet composition alongside non-passenger commercial and transit vehicles. HBEFA 4.2 particulate mass is reported strictly as total $\mathrm{PM}_{10}$ (combining exhaust and non-exhaust components) and is never equated with ambient $\mathrm{PM}_{2.5}$. For battery-electric vehicles (BEVs), instantaneous terminal battery power is integrated separately as non-negative gross battery electrical draw (including auxiliary loads, $E_{\mathrm{gross}} \ge 0$) and non-negative regenerative recovery ($E_{\mathrm{regen}} \ge 0$), ensuring exact signed net electricity balance $E_{\mathrm{net}} = E_{\mathrm{gross}} - E_{\mathrm{regen}}$.

---

## Supplementary Note 2 | Longitudinal Advisory Controllers and Hysteresis-Guarded Red Gliding (GRG-H)

### Benchmark architecture and qualification

All nineteen arms (untreated baseline plus eighteen active strategies) operate strictly on the vehicle side under fixed signal plans, fixed road geometry and fixed origin–destination demand, receiving only local signal phase-and-timing (SPaT) status, queue state and adjacent link occupancy. Before any city-scale experiment, all nineteen arms passed **684 deterministic qualification checks** (36 cases per arm) verifying cohort conservation, absence of prohibited speed commands, signal-timing compliance, detector coverage and zero collisions or teleports.

The eighteen active arms span four peer-reviewed longitudinal eco-driving families—standard SPaT-GLOSA, FHWA GlidePath EAD, queue-aware EAD and nonlinear Eco-MPC—together with legacy and updated discharge-invariant adaptations, plain solid-red gliding, storage-guarded solid-red gliding, random withholding calibrated toward unlatched GRG, unlatched guarded red gliding (GRG) and hysteresis-guarded red gliding (GRG-H). Our Eco-MPC implementation solves a discrete nonlinear fuel-optimal longitudinal trajectory problem via sequential quadratic programming over the approach horizon rather than a linear-quadratic approximation.

### Implemented mathematical formulation of GRG and GRG-H

Consider an equipped vehicle $i$ at time step $t$ (step size $\Delta t$) travelling at speed $v_i(t)$ on an approach lane with statutory speed limit $v_{\lim}$ at distance $x_i(t) > 0$ upstream of a controlled stop-line. Let $t_{\mathrm{green},i}(t)$ denote the earliest green onset for the vehicle's movement, $t_{\mathrm{start}} \ge 0$ the startup lost time, $n_{\mathrm{q},i}(t)$ the number of queued vehicles ahead on the same lane, $h_{\mathrm{sat}} > 0$ the saturation headway, and $b_{\mathrm{c}} = 1.5\,\mathrm{m\,s^{-2}}$ the comfortable braking bound. The earliest feasible discharge slot and corresponding target gliding speed are

$$
t_{\mathrm{slot},i}(t) = t_{\mathrm{green},i}(t) + t_{\mathrm{start}} + n_{\mathrm{q},i}(t)\,h_{\mathrm{sat}}, \qquad v_i^*(t) = \frac{x_i(t)}{t_{\mathrm{slot},i}(t)}.
$$

Advice is considered only when $0 < v_i^*(t) < v_i(t)$, yielding the strictly non-accelerating commanded speed

$$
v_i^{\mathrm{cmd}}(t) = \min\!\Big(v_i(t),\; v_{\lim},\; \max\!\big(v_i^*(t),\; v_i(t) - b_{\mathrm{c}}\Delta t\big)\Big).
$$

This guarantees $v_i^{\mathrm{cmd}}(t) \le v_i(t)$ and $v_i^{\mathrm{cmd}}(t) \le v_{\lim}$, formally verified in Lean 4 (Supplementary Note 6). Under unlatched GRG, the binary eligibility indicator $g_i(t) \in \{0, 1\}$ equals 1 if and only if sensing is valid, safety checks pass ($v_i^{\mathrm{cmd}} \ge 1.5\,\mathrm{m\,s^{-1}}$ when $x_i > 15\,\mathrm{m}$, and leader gap at least 8.0 m), and four conjunctive physical guards hold simultaneously:

1. **Solid-red exclusivity**: the target movement currently displays solid red (no advice is issued during green or yellow phases);
2. **Storage capacity guard**: upstream approach occupancy and downstream receiving-link occupancy remain below protective thresholds so slowing does not lock upstream junctions or starve downstream clearance;
3. **Queue and follower discharge guard**: decelerating vehicle $i$ preserves stop-line discharge timing for both itself and any closely following vehicle;
4. **Actuated detector-margin guard**: decelerating vehicle $i$ does not enlarge the expected inter-arrival gap across inductive-loop detectors beyond the signal's extension threshold on actuated approaches.

Under **hysteresis-guarded red gliding (GRG-H)**, we augment GRG with movement-specific **upstream and receiving-link peak-occupancy forecasts** and a movement-level binary **dual-cycle non-clearance hysteresis latch** $\ell_m(t) \in \{0, 1\}$. Let $s_m(t)$ denote the minimum spare vehicle slots across current and forecast peak upstream and receiving-link occupancies for movement $m$, and let $s_m^{\min}$ track the minimum spare slots observed over a signal cycle:

$$
\ell_m(t) =
\begin{cases}
1, & \text{if } s_m(t) < 1 \text{ at any step, or a pre-green queued vehicle fails to clear green}, \\
0, & \text{if } \ell_m = 1 \text{ and two consecutive green phases clear with zero residual queue and } s_m^{\min} \ge 2, \\
\ell_m(t - \Delta t), & \text{otherwise}.
\end{cases}
$$

Effective GRG-H eligibility is $g_i^{\mathrm{H}}(t) = g_i(t)\,\big(1 - \ell_m(t)\big) \le g_i(t)$, ensuring GRG-H is a strict withholding refinement of GRG.

### Tournament gate outcomes and honest non-dominance disclosure

Across all eighteen active controllers in Berlin (Supplementary Table 1), GRG-H achieves the lowest equal-corridor mean emissions in both the local catchment (−81.5 kg CO₂, 95% CI [−177.5, −3.5] kg) and full system (−119.5 kg CO₂), outperforming unlatched GRG (+40.4 kg catchment / +154.9 kg system) by −121.9 kg catchment and −274.4 kg system through the combined storage-forecast and dual-cycle hysteresis-latch modification. However, GRG-H **fails** four of seven preregistered strict dominance criteria: (1) pairwise 95% confidence intervals against four comparator arms do not exclude zero; (2) symmetric residual-demand sensitivity shifts the upper catchment bound positive (+7.66 kg; upper mean CI +82.52 kg); (3) pooled empirical advisory activation differs from the random-withholding arm calibrated toward unlatched GRG (13.18% versus 17.78%, absolute gap 4.60 percentage points exceeding the 2.5-point matching tolerance); and (4) two of 65 paired trials in a deeply saturated Berlin corridor retain adverse tails above 150 kg (+208.5 and +851.0 kg). Accordingly, we report GRG-H strictly as the best-performing local safeguard rather than a universally dominant controller.

---

## Supplementary Note 3 | Causal Factorial Design, Single-Cycle Counterfactuals and Car-Following Replication

### Two-by-two factorial identity

To separate direct longitudinal smoothing from actuated signal feedback and finite road-storage spillback across six Berlin catchments (three primary adverse sites and three comparison sites; 40 paired seeds, 520 factorial cells plus 72 IDM runs = 592 archived runs), we cross two experimental factors for GlidePath EAD versus untreated traffic:

- **Signal timing**: native actuated inductive-loop timing ($S = 1$) versus exact cycle-by-cycle replay of the paired untreated signal phase sequence ($S = 0$);
- **Road storage**: physical finite link storage ($K = 1$) versus an artificial diagnostic absorbing reservoir removing overflowing queued vehicles ($K = 0$).

Let $\Delta E_{S,K} = E^{\mathrm{treat}}_{S,K} - E^{\mathrm{base}}_{S,K}$ denote paired catchment complete-clearance CO₂ change in cell $(S,K)$. Total adverse effect $\Delta E_{1,1}$ decomposes identically into four terms:

$$
\Delta E_{1,1} = \underbrace{\Delta E_{0,0}}_{\text{direct smoothing}}
+ \underbrace{(\Delta E_{1,0} - \Delta E_{0,0})}_{\text{marginal signal feedback}}
+ \underbrace{(\Delta E_{0,1} - \Delta E_{0,0})}_{\text{marginal storage spillback}}
+ \underbrace{(\Delta E_{1,1} - \Delta E_{1,0} - \Delta E_{0,1} + \Delta E_{0,0})}_{\text{signal }\times\text{ storage interaction}}.
$$

Because absorbing-reservoir removal deletes vehicles and artificially truncates emissions in $K=0$ cells, we treat the finite-storage contrast ($\Delta E_{1,1}$ versus $\Delta E_{0,1}$) as the primary physical mechanism test. At the heavily loaded adverse arterial (Berlin Arterial 2 in Supplementary Table 2), holding finite storage constant and replaying untreated timing flips paired mean CO₂ from **+123.0 kg** to **−100.8 kg**. Across all four terms, aggregate residuals are below $10^{-13}$ kg and every site and pair residual is below $5 \times 10^{-13}$ kg.

### Temporal precedence, single-cycle counterfactuals and the repeat-cycle nucleation hypothesis

Detector telemetry from the audited Berlin-Mitte trace records 4,081 signal phases, including 371 confirmed gap-out endings (889 detector-level observations) and 3,710 non-gap-out phases (2,941 detector observations across 1,483 represented phase endings), with paired phase shortening establishing prematurity. Paired premature green termination precedes queue divergence in **25/25** adverse-site pairs and **38/40** pairs overall, with zero fallback windows.

Four targeted single-cycle counterfactuals intervene at the first confirmed premature gap-out or lost discharge slot preceding divergence: injecting speed advice for one cycle into untreated traffic, removing advice for one cycle from treated traffic, extending the single implicated green phase back to its untreated duration, and restoring a single lost discharge slot—paired with a **matched no-op control** that preserves the original advisory window (reproducing treatment identically across all 40/40 pairs, yielding 0.0% rescue as a pipeline-integrity baseline rather than an unaffected-phase perturbation test). Extending the first implicated green phase recovers a pooled excess queue-time fraction of **37.5%** ($7{,}274{,}383 / 19{,}383{,}777.5$ veh-s; 95% CI [3.7%, 73.4%], $n=20$ eligible positive-excess pairs, of which 13 improved, 7 fully offset excess and 10 matched under IDM; **28.6%** across $n=16$ adverse-site pairs). This conditional pooled rescue falls below our preregistered 50% sufficiency threshold, turns sharply negative (**−89.1%**) across the unrestricted equal-site six-corridor panel, and fails exact phase-identity consistency under IDM. We advance **repeat-cycle nucleation** as a falsifiable physical hypothesis for future multi-cycle intervention studies: when equipped vehicles continue arriving throughout the hour, rescuing a single early green termination prevents the first queue seed without preventing subsequent cycles or neighboring approaches from re-triggering spillback.

### Structural replication under IDM car-following

Replacing SUMO's default Krauss car-following law with the continuous Intelligent Driver Model (IDM) across all six Berlin causal catchments preserves the six-site aggregate sign hierarchy of all three tested controllers (Supplementary Table 2): GlidePath EAD remains strongly carbon-increasing (**+151.7 kg** under IDM versus **+186.2 kg** under Krauss), unlatched GRG remains adverse (**+46.1 kg** versus **+57.1 kg**), and GRG-H remains strongly carbon-reducing (**−160.0 kg** versus **−277.4 kg**). At the individual catchment level, however, sign agreement is 4/6 for GlidePath EAD, 5/6 for GRG and 2/6 for GRG-H, with GRG-H shifting slightly positive across the three adverse sites (**−201.2 kg** under Krauss versus **+2.6 kg** under IDM).

---

## Supplementary Note 4 | Synthetic Arterial Chains, Hysteresis Ramps and Zero-Exposure External Transfer

### Synthetic one-dimensional chains and conservative hysteresis classification

To map carbon sign reversal without urban network confounding, we simulated 6,534 clean one-dimensional chains of 3, 6 and 12 intersections across static and actuated signal modes across 6 baseline, 144 penetration and 48 headway slices over demand multiplier $d \in [0.70, 1.30]$ (step 0.06, 11 demand levels × 3 seeds), alongside 384 loading–unloading hysteresis ramps (90 cycles, 8 paired seeds; Supplementary Table 3). Across all 198 synthetic slices up to $d = 1.30$, **0/198** slices reached sustained service collapse, whereas interpolated carbon sign reversal ($d_{\mathrm{zero}}$) occurred in **134/198** slices. Sixteen additional Berlin surface slices (480 runs containing 67 invalid pairs, 24 collision/teleport records and 148 collapse flags) were excluded from boundary estimation because of invalid pairs. Loading–unloading ramps exhibited statistically detectable loop separation of **+91.95 queued vehicles** (cycle-average queue; 95% CI [75.53, 107.77] vehicles; equivalent to 8,275.8 veh-s per 90-s cycle) and **+13.39 kg** CO₂ (Wilcoxon $p = 0.0078$ across eight paired seeds) with **72.9%** (280/384) post-unload recovery. Because no service-collapse onset boundary was identified in the tested synthetic range and substantial recovery occurred on unloading, we classify this behavior conservatively as a **finite-network nonlinear crossover** rather than a validated critical phase transition.

### Sealed preregistered transfer protocol and index sensitivity

After characterizing untreated baselines (120 Munich and 60 Bologna site-seed runs) and prior to executing any treatment simulation in Munich (24 actuated catchments, 600 isolated runs + 130 simultaneous runs) or Bologna (12 fixed-time catchments, 415 runs), we publicly archived all ridge regression weights and site eligibility masks in the project repository. Four dimensionless predictors combine untreated baseline metrics with controller-conditioned shadow quantities: approach service load $\Pi_1$, upstream storage ratio $\Pi_2$, downstream receiving-storage ratio $\Pi_3$ and shadow-executed gap-out exposure $\Pi_4$ ($\Pi_4 \equiv 0$ on fixed-time signals). The analytical load model defines $\mathcal{R}_{\mathrm{2A}} = \max\{\Pi_1/(1-\Pi_4), \Pi_2, \Pi_3\}$, whereas the sealed prospective screening index uses $\mathcal{R}_{\mathrm{2C}} = \max\{\Pi_1, \Pi_2, \Pi_3, \Pi_4\}$. Eligibility requires the **one-sided upper 95% seed bound on $\mathcal{R}_{\mathrm{2C}}$ strictly below 1.0** ($R^* = 1.0$), empirical baseline support and minimum untreated seed $\mathrm{CDR} \ge 0.99$ (the tighter 0.85 threshold applies solely to the separate scalar analytical sensitivity). Post-hoc audit confirmed that replacing $\mathcal{R}_{\mathrm{2C}}$ with $\mathcal{R}_{\mathrm{2A}}$ changes **zero** site eligibility decisions in either Munich or Bologna.

Continuous prospective transfer failed all preregistered error and ranking gates across all 16 controller–city–outcome combinations (Supplementary Table 4A). Collapse is defined by a composite indicator (sustained storage occupancy $\ge 85\%$ for three consecutive cycles or $\mathrm{CDR} < 0.95$ with residual backlog): in Munich, GlidePath EAD records 7/120 collapses (those seven sites sum to +6,772.6 kg versus −157.4 kg across the other seventeen), whereas in Bologna's congested fixed-time network both GlidePath EAD (21/60) and GRG-H (20/60) experience frequent collapses. In Munich isolated deployment, moving from unconditional GlidePath EAD (+275.6 kg system) to regime-certified GRG-H (+22.5 kg across 18/24 sites, 66.5% VKT) cuts excess by 253.1 kg, of which **95.6%** (−242.0 kg) comes solely from controller replacement to unconditional GRG-H (+33.6 kg, 0/120 collapses). Selective certification removes only −11.1 kg—merely −1.4 kg ahead of a frozen random 18/24 mask (+24.0 kg)—and exact exhaustive enumeration over all $\binom{24}{18} = 134{,}596$ equal-count subsets yields 56,058 subsets at or below +22.55 kg ($p = 0.4165$). Under simultaneous 24-corridor deployment in Munich (Supplementary Table 4B), GlidePath EAD shifts from +6,615.2 kg (sum of 24 isolated runs) to −120.8 kg (five-seed 95% CI [−328.8, +11.8] kg), a signed non-additivity gap of **−6,736.1 kg** (paired 95% CI [−20,287.0, +3,336.5] kg)—a striking point-estimate sign reversal whose five-seed confidence interval still spans zero.

---

## Supplementary Note 5 | Hybrid Metropolitan Berlin-Mitte Coupling and Duplicate-Identity Sham Calibration

### Coupling interface, population-support boundary and convergence audit

The Berlin-Mitte microscopic cordon was projected onto the 10% Open Berlin v6.4 MATSim network using directional geometric link matching. The 135-run metropolitan design comprises **45 two-way closed-loop runs** (36 treatment plus 9 untreated), **45 feedback-disabled ablations**, **36 one-way ablations** and **9 duplicate-identity sham runs**, spanning fixed routes (F, zero replanning iterations), dynamic rerouting (R) and full departure-time/mode adaptation (A). Microscopic 07:00–08:00 capacity and free-speed ratios ($f_c, f_v$) were applied via MATSim time-variant network change events restored at 08:00. Closed-loop coupling iterated up to eight outer passes, damping transfers after pass 1 by averaging previous and current factors, and requiring two consecutive raw residual passes below 1% aggregate and 2% zone, capacity and travel-time thresholds plus complete SUMO clearance by 10:00. Equal-demand controls supply transfer ratios, whereas reported emissions contrasts compare against the unscaled untreated arm (iterative treatment cohorts differ from that baseline by −679 to +159 vehicles).

Because microscopic SUMO simulates a conserved 07:00–08:00 cohort through 10:00 while MATSim injects metropolitan demand continuously through 10:00, untreated MATSim cordon emissions removed over 07:00–10:00 (122.3 t) exceed inserted SUMO cordon emissions (6.2 t) by **19.8×** (7.7× over 07:00–08:00). Accordingly, coupled metropolitan totals are reported strictly as a **hybrid metropolitan sensitivity analysis** rather than a population-conserved citywide inventory.

Across 24 required closed-loop treatment arms (R and A across four active arms and three seeds), only **5/24** converged strictly (Supplementary Table 5). GRG-H achieved the highest strict convergence (3/6, clearing 3/3 rerouting arms with −23.9 kg mean cordon change), whereas GlidePath EAD failed to clear by 10:00 across all 18 active two-way and one-way records (retaining 251–1,181 unfinished vehicles—including 1, 11 and 79 waiting vehicles—in fixed-route F, with one collision/teleport in one seed and safety-clean total 07:00–10:00 excesses of +4,128.5 and +6,208.8 kg in the remaining two seeds, of which +3,858.6 and +5,950.5 kg accumulated after 08:00). During perturbed demand passes ($\alpha \neq 1$), 14 matched untreated baseline arms also failed to clear by 10:00 (five recorded scored collision-triggered teleports and three recorded warm-up events; zero failures occurred at unscaled demand $\alpha = 1$).

### Duplicate-identity sham noise floor and split exceedance logic

To isolate baseline metropolitan stochastic variability from physical intervention effects, we executed a three-seed duplicate-identity sham applying unity network change events ($f_c = f_v = 1$) across the **36-hour operational horizon** (144 quarter-hours, zero added transit factor). Even fixed-route F (zero replanning iterations) exhibits nonzero stochastic baseline variation. Observed 36-hour maximum absolute sham deviations reach 15.8 t (F), 95.1 t (R) and 293.6 t (A), yielding constructed decision limits—defined as the maximum of observed maximum absolute sham and both absolute endpoints of the 95% Student-$t$ interval—of 30.8 t (F), 240.8 t (R) and 644.0 t (A) (over a 24-hour horizon, the corresponding limits are 28.7 t, 228.3 t and 550.7 t, with 18/36 treatment pairs exceeding observed maximum sham). Auditing raw threshold exceedance separately from convergence/clearance/safety eligibility reveals that **2/36** full-horizon treatment pairs exceed the 36-hour decision limit (**17/36** exceed observed maximum sham), all 12 three-seed arm means remain within the decision limits, and **0/36** pairs qualify for a directional decision. Net metropolitan direction is therefore unresolved within current activity-based model noise.

---

## Supplementary Note 6 | Formal Algebraic Verification in Lean 4 and NREL FASTSim 3.1.0 Powertrain Cross-Check

### Machine-checked algebraic identities in Lean 4

Eight public algebraic accounting, decomposition, boundary and control-safety identities used throughout the manuscript were formalized and machine-checked in Lean 4 (compiled cleanly under Lean 4.37.1 with zero `sorry`, zero `admit`, and zero extra axioms beyond Lean's standard library). The proofs verify exact algebraic consequences under their stated premises (whether empirical simulations satisfy those premises is tested numerically in the archived ledgers):

| # | Formalized identity (Lean 4 theorem) | Exact hypotheses and proved statement | Role in manuscript |
|---|---|---|---|
| 1 | `exact_cross_scale_additive_decomposition` | For any $\Delta_I,\Delta_F,\Delta_R,\Delta_A \in F$: $\Delta_A = \Delta_I + (\Delta_F - \Delta_I) + (\Delta_R - \Delta_F) + (\Delta_A - \Delta_R)$ | Exact metropolitan scale decomposition (Fig. 5a) |
| 2 | `amf_exact_scaling` | Given $\Delta_I \ne 0$ and $\mathrm{AMF} = \Delta_A / \Delta_I$: $\mathrm{AMF}\cdot\Delta_I = \Delta_A$ | Exact amplification-factor identity |
| 3 | `exact_cordon_substitution_identity` | Given $M_{\mathrm{all}} = M_{\mathrm{out}} + M_{\mathrm{cor}}$: $M_{\mathrm{all}} - M_{\mathrm{cor}} + \mu_{\mathrm{cor}} = M_{\mathrm{out}} + \mu_{\mathrm{cor}}$ | Exact cordon substitution bookkeeping (Methods) |
| 4 | `exact_critical_demand_boundary` | Given $X_0 \ne 0$, $1 + p\varepsilon \ne 0$ and $1 - \Pi_4 \ne 0$: $X_0 d (1 + p\varepsilon)/(1 - \Pi_4) = 1 \iff d = (1 - \Pi_4)/[X_0(1 + p\varepsilon)]$ | Analytical unit-load boundary |
| 5 | `grg_non_acceleration_and_grgh_refinement` | Given $v^{\mathrm{cmd}} = \min(v, \min(v_{\lim}, \max(v^*, v - b_{\mathrm{c}}\Delta t)))$ and $g,\ell \in \{0,1\}$: $v^{\mathrm{cmd}} \le v \land v^{\mathrm{cmd}} \le v_{\lim} \land g(1 - \ell) \le g$ | Strict non-acceleration & GRG-H withholding refinement |
| 6 | `exact_breakeven_vulnerable_share` | Given $b > 0$, $l > 0$ and $\omega^* = b/(b+l)$: $\Delta E(\omega^*) = 0$, $\Delta E(\omega) = (b+l)(\omega - \omega^*)$, $\omega < \omega^* \implies \Delta E(\omega) < 0$ and $\omega > \omega^* \implies \Delta E(\omega) > 0$ | Exact ICE-regime break-even law (Fig. 5f) |
| 7 | `exact_signed_net_electricity_conservation` | Given $G \ge 0$, $R \ge 0$ and $N = G - R$: $-(G + R) \le N \le G + R$ | Two-sided signed BEV net energy conservation |
| 8 | `exact_scored_cohort_conservation` | Given $D = N_{\mathrm{due}} - (A_{\mathrm{pre}} + M_{\mathrm{pre}})$, $D = A + R + W + M$ and $D \ne 0$: $D - (A + R + W + M) = 0 \land A/D + (R + W + M)/D = 1$ | Exact vehicle-cohort conservation and CDR identity |

### Independent NREL FASTSim 3.1.0 powertrain cross-check

To verify that our sign conclusions are not artefacts of HBEFA 4.2 look-up tables, we re-evaluated identical synthetic 720 m, 94 s arterial velocity profiles—smooth red-phase gliding and congested double-stop trajectories contrasted against untreated stop-and-go—using NREL FASTSim 3.1.0 for representative ICE and BEV passenger powertrains. All **10/10** cycle-by-metric comparisons (ICE fuel burn, ICE CO₂, BEV gross battery draw including auxiliaries, BEV regeneration and BEV net electrical energy across both cycles) agree in sign (Supplementary Table 8; Fig. 6a).

---

## Supplementary Note 7 | Empirical Open-Data Processing and 2025–2050 Operational Climate Pathways

### Open-data empirical grounding

Six publicly accessible traffic-sensor archives ground our mechanism tests and urban exposure envelope without proprietary agreements (Supplementary Table 9):

- **Hamburg live traffic-signal stream**: Eight consecutive winter mornings (21–28 December, including Saturday and Sunday) collected from the Hamburg Traffic Light Data SensorThings API covering 25 movements across six signal controllers (588,574 green risk-seconds, 188,544 informative observations across 1,644 fixed-intercept strata, 12,001 observed green endings; internal controller termination causes are unobserved). Under movement-day clustering (200 clusters), the global continuous linear slope yields $\beta = +0.000641$ (SE $0.000198$, $p = 0.0014$, 3-s odds ratio $1.0019$), attenuating under controller-day clustering (48 clusters, $p = 0.0771$), delayed-report exclusion (480,534 risk-seconds, $p = 0.2542$) and weekday-only restriction (6 weekdays, 439,484 risk-seconds, 9,164 events, 150 clusters, $\beta = +0.000486$, SE $0.000466$, $p = 0.2985$). Conversely, the physical step indicator for arrival gaps $\ge 3$ s remains strongly positive under controller-day clustering (odds ratio $1.82$, 95% CI [1.43, 2.32], $p = 1.0 \times 10^{-5}$; odds ratio $1.46$, 95% CI [1.19, 1.80], $p = 0.0007$ excluding delayed reports).
- **U.S. DOT NGSIM arterial trajectories**: Programmatic raw-waveform audit of 250 queued stop-line crossings from Lankershim Boulevard and Peachtree Street verifying bracket validity, pre-release stop, forward motion and lane-change/blocking flags (250/250 classification audits verified; 57 lane-change, 10 blocked and 83 censored records flagged, isolating **124 clean eligible crossings**: 76 startup and 48 saturated, with 92 eligible discharge headways plotted in Fig. 1g).
- **Multi-city arterial pressure proxies**: Peak-hour $q_{90}$ divided by all-hour $q_{99.5}$ flow-ratio proxies ($\ge 0.85$) from Stadt Zürich MIV 2024 (205 inductive loops: 51.2%), Berlin VIZ TEU 2023 (224 loops: 43.3%) and NYC DOT traffic counts (196 usable units across five boroughs, including four sparse units with a single observed hour yielding a ratio of 1.0: Manhattan 26.9%, Brooklyn 38.5%, Queens 41.4%, Bronx 47.6%, Staten Island 52.9%), alongside Ville de Paris permanent traffic counters (48 of 1,737 arcs with median occupancy $\ge 25\%$: 2.8%). Because flow ratios and arc occupancy measure distinct proxies of saturation pressure rather than physical lane capacity, city comparisons are interpreted strictly as an empirical exposure envelope spanning 2.8%–52.9% (equal-city vulnerable weight 34.4%).

### Normalized 2025–2050 climate pathways and hierarchical paired bootstrap

An earlier mixed Berlin–Munich fleet-sensitivity panel (960 runs) recorded 332 ambiguous paired comparisons alongside 16 unsafe GlidePath runs and 4 unsafe plain-red runs and was held back from climate projection. Our clean four-corridor Berlin replacement panel (960 runs = 720 human-compliance runs + 300 electrification runs − 60 shared baseline runs; zero ambiguous comparisons; all 300 electrification runs cleared; three compliance runs retained 1,077, 1,285 and 212 unfinished vehicles; Supplementary Table 6) supplies per-untreated-catchment-kilometre passenger ICE, fixed non-passenger ICE and BEV electricity contrasts estimated from the 120 baseline/full-BEV endpoint runs (1.65% and 100% BEV at full compliance, 0.5 s latency and zero noise), with intermediate shares and tracking perturbations serving as sensitivity evidence.

Annual operational greenhouse-gas changes per billion activated vehicle-kilometres per year ($t \in \{2025,\dots,2050\}$, 26 years) combine three European passenger BEV stock trajectories (2.9% in 2025 reaching 33%, 83% and 98% by 2050 under low, central and rapid adoption), three IEA World Energy Outlook 2024 electricity grid-intensity pathways (STEPS, APS and NZE) indexed to the 2025 EU baseline ($178.5\,\mathrm{g\,CO_2e\,kWh^{-1}}$), and charging efficiency $\eta \in [0.85, 0.95]$ (central 0.90). Corridor-and-seed sampling uncertainty is quantified through 10,000 hierarchical paired bootstrap draws resampling corridors and matched random seeds identically across all arms and years. Independently of future grid and fleet mixes, the ICE-regime break-even vulnerable-exposure threshold $\omega^* = b / (b + l)$ for GRG-H (point effects −0.0121 g/km stable versus +0.1014 g/km vulnerable) is jointly identified ($b > 0, l > 0$) in only **37.3%** (3,729/10,000) of bootstrap draws (and 16.0% of unlatched GRG draws), giving a plug-in estimate of 10.7% versus a wide conditional median of 45.3% (95% CI [3.4%, 90.3%]). By contrast, the exact paired cumulative contrast $\Delta C_{\mathrm{GRG\text{-}H}} - \Delta C_{\mathrm{GlidePath}}$ remains favorable across **all 9/9** grid-by-EV scenarios (99.13%–99.55% favorable draws; Supplementary Table 7).

---

## Supplementary Tables 1–9

<!-- BEGIN_GENERATED_SI_TABLES -->

### Supplementary Table 1 | Berlin arterial benchmark relative to untreated traffic

18 active controllers + 1 untreated baseline (1,170 paired comparisons across 1,235 runs). The design crossed 13 Berlin catchments with 5 seeds. At 0.2% tolerance, 1,235/1,235 runs passed both fixed and clearance windows under corrected active-boundary reconciliation, versus 1,143/1,235 jointly under original reconciliation (1,146 fixed, 1,147 clearance). Clearance-window contrasts weight catchments equally. 176 runs retained unfinished demand at the cap.

| Control strategy | Catchment mean CO₂ (kg) | Catchment 95% CI (kg) | Catchment median (kg) | System mean CO₂ (kg) | Worst pair (kg) | Tails >150 kg / pairs | Mean CDR ratio | Advisory rate (%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GRG-H (hysteresis-guarded red gliding) | −81.5 | [−177.5, −3.5] | −3.8 | −119.5 | +851.0 | 2/65 | 1.0068 | 13.18 |
| Queue-EAD (discharge-invariant, updated) | −58.7 | [−136.1, −5.2] | −3.0 | −76.6 | +838.3 | 2/65 | 1.0053 | 11.06 |
| Queue-EAD (discharge-invariant, legacy) | −26.7 | [−112.7, +38.4] | +0.5 | −49.2 | +1,584.4 | 2/65 | 1.0050 | 7.72 |
| Solid-red gliding + storage guard | −25.4 | [−111.2, +42.0] | −4.8 | −54.2 | +1,774.4 | 3/65 | 1.0047 | 18.69 |
| SPaT-GLOSA (discharge-invariant, legacy) | −21.6 | [−61.8, +7.0] | +0.5 | −40.8 | +736.6 | 3/65 | 1.0037 | 5.20 |
| SPaT-GLOSA (standard) | −19.2 | [−119.2, +79.3] | +1.4 | −47.4 | +2,125.8 | 3/65 | 1.0039 | 22.84 |
| Eco-MPC (discharge-invariant, updated) | −17.3 | [−112.1, +66.5] | −3.9 | −63.7 | +2,005.8 | 4/65 | 1.0052 | 24.80 |
| Random withholding (calibrated to GRG) | +7.3 | [−91.6, +99.1] | −1.9 | −21.7 | +2,678.9 | 4/65 | 1.0039 | 17.78 |
| GlidePath EAD (discharge-invariant, legacy) | +17.0 | [−94.0, +136.6] | +1.6 | +5.2 | +1,509.6 | 5/65 | 1.0024 | 5.40 |
| Queue-EAD (standard) | +23.7 | [−28.2, +85.5] | +3.9 | +18.4 | +1,618.7 | 4/65 | 1.0012 | 24.18 |
| GRG (unlatched guarded red gliding) | +40.4 | [−92.1, +208.2] | −3.7 | +154.9 | +3,794.2 | 4/65 | 1.0004 | 16.86 |
| SPaT-GLOSA (discharge-invariant, updated) | +45.7 | [−107.7, +263.6] | −2.0 | +16.8 | +1,883.3 | 4/65 | 1.0029 | 9.66 |
| Eco-MPC (nonlinear) | +47.7 | [−45.5, +186.4] | +16.2 | +45.3 | +1,744.8 | 5/65 | 0.9963 | 52.24 |
| Solid-red gliding (legacy) | +53.6 | [−0.7, +130.8] | 0.0 | +51.6 | +2,713.3 | 5/65 | 0.9978 | 8.16 |
| GlidePath EAD (standard) | +71.3 | [−73.9, +286.0] | −3.9 | +116.0 | +2,095.5 | 9/65 | 0.9903 | 20.21 |
| Eco-MPC (discharge-invariant, legacy) | +82.8 | [−77.1, +297.2] | +1.2 | +82.5 | +2,791.6 | 6/65 | 1.0007 | 17.39 |
| Solid-red gliding (plain) | +94.3 | [−41.8, +318.2] | −8.0 | +86.2 | +4,006.1 | 6/65 | 1.0000 | 22.65 |
| GlidePath EAD (discharge-invariant, updated) | +94.8 | [−63.3, +273.7] | −2.9 | +70.8 | +2,457.1 | 6/65 | 1.0004 | 11.13 |

---

### Supplementary Table 2 | Two-by-two causal factorial decomposition and car-following replication

Paired GlidePath EAD catchment CO₂ changes across 6 Berlin catchments (40 site–seed pairs). The 592 runs comprise 520 factorial and intervention runs plus 72 Intelligent Driver Model (IDM) runs. The absorbing reservoir removes overflowing vehicles, truncating their trajectories in this sensitivity test.

| Catchment / stratum | Total effect (kg) | Direct smoothing (kg) | Signal feedback (kg) | Storage spillback (kg) | Signal × storage (kg) | Signal precedes queue |
|---|---:|---:|---:|---:|---:|---:|
| Berlin Mitte 1 (adverse) | +1,275.7 | +739.6 | +515.3 | +51.0 | −30.2 | 10/10 |
| Berlin Arterial 2 (adverse) | +123.0 | −40.2 | +57.2 | −60.5 | +166.6 | 10/10 |
| Berlin Mitte 2 (adverse) | +1.1 | −3.6 | −1.7 | +12.2 | −5.8 | 5/5 |
| Berlin Arterial 4 (comparison) | −370.6 | −461.7 | +110.9 | +728.9 | −748.7 | 5/5 |
| Berlin Arterial 6 (comparison) | −70.1 | −185.6 | +123.4 | +69.5 | −77.5 | 3/5 |
| Berlin Arterial 3 (comparison) | −31.1 | −28.2 | +20.2 | +23.4 | −46.5 | 5/5 |
| **Adverse 3-site mean** | +466.6 | +231.9 | +190.3 | +0.9 | +43.5 | 25/25 |
| **All 6-site equal-weight mean** | +154.7 | +3.4 | +137.6 | +137.4 | −123.7 | 38/40 |

**Single-cycle interventions and car-following sensitivity**

| Counterfactual / car-following test | Metric | Adverse 3 sites | All 6 sites / eligible set |
|---|---|---:|---:|
| Extend first implicated green phase (conditional eligible pairs) | Queue rescue (%) | 28.6 (n=16) | 37.5 [95% CI 3.7, 73.4] (n=20) |
| Matched no-op control (original advisory window; identical to treatment across 40/40 pairs) | Conditional queue rescue (%) | 0.0 | 0.0 |
| Extend first implicated green phase (unrestricted equal-site) | Queue rescue (%) | +12.2 | −89.1 |
| Remove advice for the earlier of the gap-out and slot-loss cycles | CO₂ / queue rescue (%) | 49.2 / 58.6 | −0.2 / +23.1 |
| GlidePath EAD (standard) | Krauss / IDM mean ΔCO₂ (kg) | +621.1 / +529.6 | +186.2 / +151.7 (signs agree at 4/6 sites) |
| GRG (unlatched guarded red gliding) | Krauss / IDM mean ΔCO₂ (kg) | −201.6 / −3.4 | +57.1 / +46.1 (signs agree at 5/6 sites) |
| GRG-H (hysteresis-guarded red gliding) | Krauss / IDM mean ΔCO₂ (kg) | −201.2 / +2.6 (sign reversal) | −277.4 / −160.0 (signs agree at 2/6 sites) |

Conditional queue rescue pools 7,274,383 vehicle-seconds saved over 19,383,777.5 excess vehicle-seconds. Queue time decreased in 13/20 eligible pairs.

---

### Supplementary Table 3 | Synthetic one-dimensional chain surface and loading–unloading hysteresis summary

Synthetic arterial chains with 3, 6, 12 intersections used fixed or actuated timing. Demand multiplier d ∈ [0.70, 1.30] (step 0.06) was evaluated at 11 levels with 3 seeds per level. Separate sweeps comprised 6 baseline + 144 penetration + 48 headway = 198 synthetic slices.

| Diagnostic quantity | Value | 95% CI / test statistic | Interpretation |
|---|---:|---:|---|
| Synthetic surface simulations | 6,534 | 198 slices | Penetration and headway varied separately |
| Supported service-collapse onset | 0/198 | — | No onset boundary identified in the tested range |
| Interpolated CO₂ sign reversal | 134/198 | — | Crossings within the tested range |
| Hysteresis ramp simulations | 384 | 8 paired seeds | 90 cycles per ramp, free or pre-congested initial conditions |
| Mean queue separation (queued vehicles) | +91.95 | [+75.53, +107.77], Wilcoxon p = 0.0078 | Unloading minus loading, cycle-average queue |
| Mean CO₂ separation (kg) | +13.39 | [+11.69, +15.03], Wilcoxon p = 0.0078 | Unloading minus loading, emissions per cycle |
| Post-unload recovery fraction (%) | 72.9 | — | Classified conservatively as finite-network nonlinear crossover |

The analysis excluded 16 Berlin surface slices (480 runs, 67 invalid pairs). These runs included 24 collision or teleport records and 148 collapse flags.

---

### Supplementary Table 4 | Prospective transfer to Munich and Bologna

**Part A — Catchment CO₂ prediction and service collapse**

Predictions followed untreated characterization and preceded treatment evaluation. Munich included 24 actuated catchments and 730 runs (600 isolated, 130 simultaneous). Bologna included 12 fixed-time catchments and 415 runs with 0 actuated gap-outs. Collapse counts use site–seed observations for each controller. Collapse requires storage occupancy ≥85% on the same lane for 3 consecutive cycles or a completed demand ratio below 0.95 with residual backlog.

| City | Strategy | Physical MAE (kg) | Zero-prediction MAE (kg) | Scalar MAE (kg) | Spearman correlation | Collapse AUROC | Observed collapses |
|---|---|---:|---:|---:|---:|---:|---:|
| Munich | GlidePath EAD | 449.5 | 10.7 | 49.1 | −0.253 | 0.465 | 7/120 |
| Munich | GRG-H | 129.4 | 11.5 | 59.3 | −0.265 | — | 0/120 |
| Bologna | GlidePath EAD | 708.8 | 17.2 | 132.1 | −0.098 | 0.283 | 21/60 |
| Bologna | GRG-H | 212.1 | 4.5 | 135.8 | +0.235 | 0.212 | 20/60 |

**Part B — Munich system CO₂, isolated versus simultaneous deployment across 24 corridors**

Certification requires model support, a one-sided 95% upper bound below 1.0 and an untreated completed demand ratio of at least 0.99 in every seed. Inactive sites contribute zero to isolated totals and equal-site means. The signed non-additivity gap is the simultaneous total minus the sum of isolated changes. Intervals use 5 paired seeds.

| Deployment policy | Active sites | Covered VKT (%) | Isolated mean (kg) | Isolated sum (kg) | Simultaneous total [95% CI] (kg) | Signed gap [95% CI] (kg) |
|---|---:|---:|---:|---:|---:|---:|
| GlidePath EAD (unconditional) | 24/24 | 100.0 | +275.6 | +6,615.2 | −120.8 [−328.8, +11.8] | −6,736.1 [−20,287.0, +3,336.5] |
| Solid-red gliding (unconditional) | 24/24 | 100.0 | +92.3 | +2,216.0 | −131.5 [−331.3, −13.2] | −2,347.4 [−6,006.8, +3,709.8] |
| GRG (unconditional) | 24/24 | 100.0 | +174.6 | +4,189.8 | +368.1 [−309.1, +1,420.6] | −3,821.7 [−10,458.0, +2,803.3] |
| GRG-H (unconditional) | 24/24 | 100.0 | +33.6 | +807.2 | −76.8 [−310.2, +120.8] | −884.0 [−3,767.1, +3,360.5] |
| GRG-H (regime-certified) | 18/24 | 66.5 | +22.5 | +541.2 | −71.0 [−335.1, +181.2] | −612.2 [−2,956.9, +2,598.9] |
| GRG-H (random mask) | 18/24 | 77.9 | +24.0 | +575.6 | −35.1 [−302.8, +231.0] | −610.8 [−3,043.8, +2,991.5] |
| GRG-H (scalar saturation mask) | 18/24 | 68.1 | +55.8 | +1,338.3 | −130.5 [−322.9, −4.8] | −1,468.8 [−4,112.3, +2,053.5] |

---

### Supplementary Table 5 | Hybrid metropolitan Berlin-Mitte cordon coupling, convergence and duplicate-identity sham calibration

135 total runs = 45 two-way closed-loop (36 treatment + 9 untreated) + 45 feedback-disabled + 36 one-way + 9 sham. The table summarizes the 36 two-way treatment runs for fixed routes (F), rerouting (R) and departure-time and mode adaptation (A). Reported emissions changes use the unscaled untreated reference. Paired clearance under R and A uses a demand-matched untreated run.

The 36-h operational horizon (144 quarter-hours, zero added transit factor) yielded 0/36 qualified directional decisions. The decision limit is the largest absolute value among the sham observations and both endpoints of the 95% confidence interval for the sham mean. The 24-h sensitivity limits were 28.7 / 228.3 / 550.7 t (F / R / A), with 18/36 raw changes exceeding observed sham maxima.

| Control arm | Behavior | Strictly converged | Treatment / pair cleared | 07:00–08:00 cordon ΔCO₂ (kg) | 07:00–10:00 cordon ΔCO₂ (kg) | 36-h hybrid ΔCO₂ (t) | Sham max abs / decision limit (t) |
|---|---|---:|---:|---:|---:|---:|---:|
| GlidePath EAD (standard) | F | N/A | 0/3 (0/3) | +207.2 | +4,142.5 | +6.0 | 15.8 / 30.8 |
| GlidePath EAD (standard) | R | 0/3 | 0/3 (0/3) | +167.6 | +3,198.0 | −91.5 | 95.1 / 240.8 |
| GlidePath EAD (standard) | A | 0/3 | 0/3 (0/3) | +197.8 | +5,262.1 | −157.2 | 293.6 / 644.0 |
| Solid-red gliding (plain) | F | N/A | 3/3 (3/3) | −3.2 | −1.9 | +25.8 | 15.8 / 30.8 |
| Solid-red gliding (plain) | R | 0/3 | 1/3 (1/3) | +379.7 | +4,932.6 | −17.2 | 95.1 / 240.8 |
| Solid-red gliding (plain) | A | 1/3 | 3/3 (2/3) | +8.1 | +9.0 | −99.7 | 293.6 / 644.0 |
| GRG (unlatched guarded red gliding) | F | N/A | 3/3 (3/3) | −1.6 | −1.1 | +11.1 | 15.8 / 30.8 |
| GRG (unlatched guarded red gliding) | R | 0/3 | 3/3 (0/3) | −11.3 | −14.5 | −77.4 | 95.1 / 240.8 |
| GRG (unlatched guarded red gliding) | A | 1/3 | 3/3 (1/3) | +35.7 | +37.3 | −101.6 | 293.6 / 644.0 |
| GRG-H (hysteresis-guarded red gliding) | F | N/A | 3/3 (3/3) | −1.4 | +0.9 | +4.5 | 15.8 / 30.8 |
| GRG-H (hysteresis-guarded red gliding) | R | 2/3 | 3/3 (3/3) | −23.5 | −23.9 | −77.9 | 95.1 / 240.8 |
| GRG-H (hysteresis-guarded red gliding) | A | 1/3 | 2/3 (1/3) | +240.4 | +3,114.2 | −162.0 | 293.6 / 644.0 |

---

### Supplementary Table 6 | Passenger fleet electrification and human compliance in 4 Berlin catchments

960 = 720 compliance + 300 electrification − 60 shared runs. All 300 electrification runs cleared. 3 compliance runs retained unfinished demand (1,077 vehicles under GlidePath EAD, 1,285 vehicles under Solid-red gliding, 212 vehicles under GRG-H). Paired changes compare electrification runs with untreated traffic. Unsafe counts refer to the displayed electrification condition and the entire Berlin panel for that strategy, respectively.

| Control arm | Passenger BEV share (%) | Mean ΔCO₂ (kg) | Mean ΔNet electricity (kWh) | Mean Δ HBEFA4 PM₁₀ (exhaust + non-exhaust) (g) | Mean ΔNOₓ (g) | Unsafe runs (condition / panel) |
|---|---:|---:|---:|---:|---:|---:|
| GlidePath EAD (standard) | 1.65 | +5.4 | +0.03 | −0.7 | +3.8 | 0 / 1 |
| GlidePath EAD (standard) | 25.00 | +4.2 | +0.14 | −0.6 | +3.6 | 0 / 1 |
| GlidePath EAD (standard) | 50.00 | +2.2 | +0.54 | −0.5 | +2.7 | 0 / 1 |
| GlidePath EAD (standard) | 75.00 | +0.9 | +0.67 | −0.4 | −0.4 | 0 / 1 |
| GlidePath EAD (standard) | 100.00 | −0.7 | +1.06 | −0.3 | −0.8 | 0 / 1 |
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

### Supplementary Table 7 | Cumulative 2025–2050 operational greenhouse-gas pathways and paired GRG-H versus GlidePath EAD contrasts

Operational emissions (kt CO₂e per billion activated vehicle-kilometres per year) summed across 26 years. Estimates use 10,000 hierarchical paired bootstrap draws across 9 combinations of EU grid intensities indexed to IEA WEO 2024 pathways and passenger electrification scenarios.

| Grid pathway | Fleet EV pathway | GlidePath EAD cumulative (kt CO₂e) | GRG-H cumulative (kt CO₂e) | Paired contrast GRG-H − GlidePath (kt CO₂e) | Paired 95% CI (kt CO₂e) | Favorable draws (%) |
|---|---|---:|---:|---:|---:|---:|
| STEPS | Low EV | +15.15 [+7.19, +24.18] | +0.09 [−6.99, +6.89] | −15.06 | [−28.69, −2.85] | 99.55 |
| STEPS | Central EV | +10.61 [+4.68, +17.24] | −0.60 [−6.38, +5.24] | −11.21 | [−21.70, −1.85] | 99.40 |
| STEPS | Rapid EV | +7.57 [+2.89, +12.67] | −1.06 [−6.10, +4.19] | −8.63 | [−17.01, −1.13] | 99.13 |
| APS | Low EV | +15.13 [+7.17, +24.12] | +0.08 [−6.97, +6.86] | −15.04 | [−28.65, −2.85] | 99.55 |
| APS | Central EV | +10.57 [+4.67, +17.14] | −0.61 [−6.35, +5.20] | −11.18 | [−21.58, −1.85] | 99.39 |
| APS | Rapid EV | +7.52 [+2.90, +12.54] | −1.07 [−6.04, +4.14] | −8.59 | [−16.90, −1.13] | 99.16 |
| NZE | Low EV | +15.11 [+7.16, +24.10] | +0.08 [−6.96, +6.83] | −15.03 | [−28.63, −2.87] | 99.55 |
| NZE | Central EV | +10.54 [+4.69, +17.07] | −0.62 [−6.32, +5.16] | −11.16 | [−21.50, −1.85] | 99.40 |
| NZE | Rapid EV | +7.48 [+2.90, +12.42] | −1.08 [−6.03, +4.12] | −8.56 | [−16.82, −1.12] | 99.15 |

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
|---|---|---:|---|
| All mornings | Linear, movement-day | 588,574 risk-seconds (12,001 endings, 188,544 informative observations) | β = +0.000641 (SE 0.000198), p = 0.0014 |
| All mornings | Linear, controller-day | 48 clusters | p = 0.0771 |
| Delayed reports excluded | Linear, controller-day | 480,534 risk-seconds | p = 0.2542 |
| 6-weekday refit | Linear, movement-day | 439,484 risk-seconds (9,164 endings, 150 clusters) | β = +0.000486 (SE 0.000466), p = 0.2985 |
| All mornings | ≥3 s detector threshold, controller-day | 588,574 risk-seconds | OR = 1.82 [95% CI 1.43, 2.32], p = 1.0×10⁻⁵ |
| Delayed reports excluded | ≥3 s detector threshold, controller-day | 480,534 risk-seconds | OR = 1.46 [95% CI 1.19, 1.80], p = 0.0007 |

NGSIM (Lankershim and Peachtree) yielded 250/250 audited classifications and 124 eligible clean crossings (76 startup, 48 saturated), with 92 eligible headways. Overlapping flags included 57 lane-change, 10 blocked and 83 censored observations.

The flow ratio uses peak-hour q90 (07:00–08:59 local time) divided by all-hour q99.5 for each unit. Of 196 usable New York City units, 4 had only one observed hour each. Paris uses arc occupancy.

| City | High-pressure definition | Observed units | High-pressure share |
|---|---|---:|---:|
| Zurich | Flow ratio ≥ 0.85 | 205 inductive loops | 51.2% |
| Berlin | Flow ratio ≥ 0.85 | 224 inductive loops | 43.3% |
| New York City — Bronx | Flow ratio ≥ 0.85 | 42 directional units | 47.6% |
| New York City — Brooklyn | Flow ratio ≥ 0.85 | 39 directional units | 38.5% |
| New York City — Manhattan | Flow ratio ≥ 0.85 | 52 directional units | 26.9% |
| New York City — Queens | Flow ratio ≥ 0.85 | 29 directional units | 41.4% |
| New York City — Staten Island | Flow ratio ≥ 0.85 | 34 directional units | 52.9% |
| Paris | Arc median occupancy ≥ 25% | 48/1,737 high-pressure arcs | 2.8% |

<!-- END_GENERATED_SI_TABLES -->
