# Paper 1 V7 — Independent forensic audit for V8

**Verdict: V7 contains a credible cross-scale emissions finding and a promising control correction, but its central claims of discharge invariance, transferable prediction and universal sustainability benefits exceed the evidence.**

The most consequential discovery is that several apparent scientific failures combine genuine adverse outcomes with identifiable measurement or experimental-design defects. V8 should separate these before introducing another controller or predictive model.

I inspected the local source, canonical JSON ledgers, manuscript, supplementary information and release contents. I independently reconstructed the criticality regressions and metropolitan emissions arithmetic, and verified the bibliography against public records. **No project files were modified, no simulations were executed, and no server connections or jobs were initiated.**

## Evidence notation

All local paths are relative to `E:\papers\Nature_Emissions\`.

| Alias | Canonical evidence |
|---|---|
| **B** | [V7_2_MASTER_SUMMARY.json](E:/papers/Nature_Emissions/05_experiment_runs/stage10_v7_rebirth/V7_2_MASTER_SUMMARY.json) |
| **C** | [V7_3_CRITICALITY_LAW_RESULTS.json](E:/papers/Nature_Emissions/05_experiment_runs/stage10_v7_rebirth/V7_3_CRITICALITY_LAW_RESULTS.json) |
| **T** | [V7_5_CITYWIDE_MATSIM_SUMMARY.json](E:/papers/Nature_Emissions/05_experiment_runs/stage10_v7_rebirth/V7_5_CITYWIDE_MATSIM_SUMMARY.json) |
| **M** | [NS_Main_Manuscript_V7.md](E:/papers/Nature_Emissions/07_submission_package_paper1_ns_v7/01_Main_Manuscript/NS_Main_Manuscript_V7.md) |
| **P** | [PAPER1_V7_REBIRTH_MASTER_PLAN_AND_PIPELINE_20261225.md](E:/papers/Nature_Emissions/02_execution_plan/PAPER1_V7_REBIRTH_MASTER_PLAN_AND_PIPELINE_20261225.md) |
| **S** | `scripts/stage10_v7_rebirth/` |
| **D** | `05_experiment_runs/stage10_v7_rebirth/` |

Numbers following file aliases are actual one-based source lines.

---

# 1. Executive forensic verdict

| Priority | Defect | Decisive evidence |
|---|---|---|
| **P0-1** | Physical discharge invariance remains unproved. The controller can accelerate toward red, misinterpret phase transitions and overlook upstream storage constraints. | `S/v7_1_controllers_and_isolated_gate.py:596–629`, `S/FormalV7DischargeInvarianceLaws.lean:317–374` |
| **P0-2** | The external classification target is almost degenerate. Its sole negative observation receives the highest predicted risk. | C:942–955,1084–1095 |
| **P0-3** | External controlled-area accounting compares corridor treatment emissions against all signalized city approaches. Existing local percentage outcomes cannot support matched-catchment transfer. | `S/v7_2_build_manifests.py:185,221,243–307`, `S/v7_2_aggregate_and_verify.py:103–128,327–340` |
| **P0-4** | The metropolitan intervention lasts 150 minutes, while the manuscript and micro-emissions adjustment describe a 60-minute intervention. | M:109, `scripts/stage2_breakthrough/stage2_1_berlin_outer_loop_coupler.py:157–192` |
| **P0-5** | The 19 Berlin holdout corridors have historical response exposure. Fresh geographical independence is unestablished. | P:56,95–96, `S/v7_3_diagnose_weakest_link.py:15–67` |
| **P0-6** | The manuscript auditor reports success while omitting several expressly promised scientific checks. | `S/v7_6_forensic_manuscript_auditor.py:4–13,89–114`, `FORENSIC_AUDIT_REPORT_V7.json:12–25` |
| **P1-1** | Figures obscure material adverse observations, mix estimands and omit metropolitan arms. | `S/v7_6_build_all_ns_figures.py:206–221,422–433,538–547,587–594,621–636` |
| **P1-2** | PM₂.₅, electricity, empirical headway and saturation interpretations require correction. | `S/v7_2_complete_mfd_runner.py:481–496,534–572`, M:17,71,90 |
| **P1-3** | Four references require material bibliographic corrections. The Wang correction also affects the methodological precedent for entropy. | M:119–130 |

### V7 failed its own original scientific acceptance criteria

The governing plan is unusually explicit.

| Original requirement | Observed V7 result | Verdict |
|---|---|---|
| R2 AUROC ≥0.85 | Berlin holdout 0.8333, external 0.0000 | Failed |
| R2 MAE improvement ≥35% against both baselines | Berlin 22.35% and 8.81%, external −305.02% against zero | Failed |
| R3 significant net savings in median and equal-weight mean | All four DI mean confidence intervals include zero | Failed |
| R3 zero catastrophic tail collapses | 5–7 corridors per DI family contain adverse seeds above 150 kg | Failed |
| R3 superiority over simple red-only gliding | Pure-red performs better on both Berlin-Mitte district comparisons | Unestablished |
| Metropolitan residual below 0.01 with stable sign | Residual threshold reached, sign-stability requirement omitted | Partial |

**Sources:** P:95–97, B:718–732,1906–1920,3094–3108,4284–4298,5474–5525, C:218–232,942–955.

---

# 2. Wound-by-wound root-cause analysis

## Wound 1 — Why DI-Eco still backfires

### 1.1 The headline tail count has been misinterpreted

`n_corridors_backfire_gt150kg` counts corridors with **at least one paired seed** exceeding 150 kg. The requested corridor-mean threshold produces substantially smaller counts.

The aggregation implements this distinction correctly in `S/v7_2_aggregate_and_verify.py:167–203`.

| DI controller | Mean >50 kg | Mean >150 kg | Any seed >150 kg | Individual pairs >150 kg | Equal-weight mean kg | 95% CI kg |
|---|---:|---:|---:|---:|---:|---:|
| GLOSA | 3 | 3 | 6 | 9/165 | +51.100 | [−66.41, +214.34] |
| GlidePath | 4 | 3 | 5 | 9/165 | +7.359 | [−72.43, +86.44] |
| Queue | 5 | 1 | 7 | 9/165 | −0.340 | [−51.31, +62.37] |
| Eco-MPC | 3 | 2 | 7 | 12/160 | +20.209 | [−45.02, +106.87] |

Across the four families, **nine distinct corridors** have at least one DI mean above 50 kg. Five have at least one DI mean above 150 kg.

### 1.2 Complete adverse-corridor inventory

Every value below comes from `B.panels.panelA_berlin32_fast` or `B.panels.panelA_berlin32_mpc`.

Each cell containing two numbers reports **DI / original controller**. Original comparators are respectively `glosa_std`, `glidepath_ead`, `queue_ead` and `eco_mpc_opt`. All listed comparisons have five pairs in both arms.

- **μ, median** are whole-network CO₂ changes in kg.
- **Qx** is `mean_d_qx_exits`.
- **Gap** is `mean_d_gapout_frac`, expressed as a fraction.
- **Halt** is `mean_d_max_halting`, in vehicles.
- **Tail** is the number of paired seeds exceeding 150 kg.
- The final column gives the first JSON record line for each paired comparison.

| DI family | Exact corridor ID | Baseline kg | μ DI / original | Median DI / original | Tail | Qx | Gap | Halt | B lines |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| GLOSA | `berlin_mid_c01` | 9951.79 | **2015.494** / −3.364 | 4.544 / −3.524 | 1/0 | −.245 / .009 | −.0518 / .0026 | 1220.6 / 5.8 | 1923 / 2517 |
| GLOSA | `berlin_sat_c04` | 10173.34 | **890.896** / 455.486 | 277.340 / 133.876 | 3/2 | −.172 / −.292 | −.0302 / −.0512 | 758.6 / 378.0 | 2337 / 2931 |
| GLOSA | `berlin_sat_c09` | 9036.83 | **213.412** / 4.215 | −4.149 / 2.371 | 1/0 | .009 / .034 | .0003 / −.0137 | 125.8 / −.2 | 2427 / 3021 |
| GlidePath | `berlin_mid_c02` | 3967.26 | **680.494** / −.093 | −.517 / −1.975 | 2/0 | −.109 / .019 | −.0417 / −.0109 | 491.4 / −1.6 | 753 / 1347 |
| GlidePath | `berlin_sat_c04` | 10173.34 | **564.379** / 46.030 | 17.545 / 15.973 | 2/2 | −.046 / −.004 | −.0135 / −.0093 | 468.8 / 47.0 | 1149 / 1743 |
| GlidePath | `berlin_sat_c08` | 2599.03 | **228.694** / 1048.065 | −.983 / .106 | 1/2 | −.290 / −.580 | −.0732 / −.1704 | 85.0 / 495.6 | 1221 / 1815 |
| GlidePath | `berlin_sat_c12` | 3415.79 | 142.712 / 1.733 | 1.968 / −2.465 | 2/0 | −.023 / .019 | −.0016 / −.0042 | 119.6 / 1.4 | 1293 / 1887 |
| Queue | `berlin_mitte_c06` | 1629.17 | 108.676 / 112.879 | −.049 / 5.439 | 1/1 | −.002 / .010 | .0060 / −.0116 | 42.8 / 42.0 | 3309 / 3903 |
| Queue | `berlin_sat_c02` | 10139.46 | 71.724 / −3.075 | 5.715 / −3.617 | 1/0 | −.001 / .027 | −.0048 / −.0041 | 111.0 / .4 | 3489 / 4083 |
| Queue | `berlin_sat_c04` | 10173.34 | **700.206** / 864.349 | 44.405 / 777.111 | 2/4 | −.240 / −.357 | −.0445 / −.0597 | 517.8 / 611.8 | 3525 / 4119 |
| Queue | `berlin_sat_c06` | 2461.73 | 85.816 / −82.358 | −4.208 / −2.003 | 1/0 | −.012 / .021 | −.0039 / −.0033 | 77.0 / −49.8 | 3561 / 4155 |
| Queue | `berlin_sat_c12` | 3415.79 | 72.589 / 73.411 | 2.441 / 6.771 | 1/1 | −.020 / .005 | −.0034 / .0089 | 58.4 / 62.6 | 3669 / 4263 |
| MPC | `berlin_mid_c02` | 3967.26 | **448.892** / 241.275 | 6.881 / 28.567 | 2/2 | −.086 / .046 | −.0228 / −.0019 | 391.4 / 234.0 | 4319 / 4913 |
| MPC | `berlin_mitte_c06` | 1629.17 | 118.624 / 6.467 | −3.925 / 8.401 | 1/0 | .019 / .113 | .0226 / .0810 | 46.0 / −1.8 | 4499 / 5093 |
| MPC | `berlin_sat_c04` | 10173.34 | **1046.164** / 574.321 | 385.437 / 90.261 | 3/1 | −.323 / .131 | −.0481 / .0027 | 767.6 / 488.6 | 4715 / 5309 |

The remaining corridors with individual adverse seeds but means below 50 kg are:

| Controller | Additional corridor IDs |
|---|---|
| DI-GLOSA | `berlin_sat_c03`, `berlin_sat_c07`, `berlin_sat_c08` |
| DI-GlidePath | `berlin_mid_c05` |
| DI-Queue | `berlin_mid_c05`, `berlin_sat_c07` |
| DI-Eco-MPC | `berlin_mid_c05`, `berlin_sat_c06`, `berlin_sat_c07`, `berlin_sat_c08` |

### 1.3 Extreme observations dominate the means, but baseline chaos is an insufficient explanation

I recomputed the influence of the largest adverse corridor in each family.

| Controller | Original mean kg | DI mean kg | DI excluding largest | DI excluding largest two | DI improves original | DI improves original and saves against no-control |
|---|---:|---:|---:|---:|---:|---:|
| GLOSA | −4.733 | +51.100 | −12.268 | −42.373 | 20/32 | 12/32 |
| GlidePath | +96.158 | +7.359 | −14.355 | −33.646 | 23/32 | 17/32 |
| Queue | +25.637 | −.340 | −22.939 | −27.326 | 24/32 | 13/32 |
| MPC | +157.921 | +20.209 | −12.886 | −28.279 | 26/32 | 13/32 |

These exclusions are descriptive influence diagnostics. All adverse observations remain part of the scientific result.

Three cases distinguish the underlying phenomena.

**`berlin_mid_c01` — an extreme treatment-specific event.** DI-GLOSA has one adverse seed, a mean of +2,015.494 kg and median of +4.544 kg. The ordered five observations imply that the largest individual penalty is at least approximately **9,913.8 kg**. The uncontrolled baseline CO₂ coefficient of variation is only 0.10%.

**`berlin_mid_c02` — recurrent treatment sensitivity.** Both DI-GlidePath and DI-MPC have two adverse seeds. Baseline CO₂ variation is only 0.12%.

**`berlin_sat_c04` — the decisive mechanism case.** All four corrections have positive means above 500 kg. DI-GLOSA and DI-MPC each have three adverse seeds. DI-GLOSA reduces controlled-area CO₂ by 6.099% while increasing whole-network CO₂ by 8.765%.

The shortest controlled and upstream links here are 17.1 m and 15.6 m. Baseline controlled-area emission share is only 1.82%.

By comparison, `berlin_sat_c08` genuinely exhibits substantial baseline instability, with a CO₂ coefficient of variation of 44.55%.

**Sources:** `D/V7_3_BERLIN32_BASE_NOECO_TELEMETRY.json:2–26,393–409,461–477`, `D/V7_3_BERLIN32_EXANTE_PHYSICS.json:1627–1644`, B:2337–2352.

### 1.4 Controller implementation audit

Primary sources are [the controller](E:/papers/Nature_Emissions/scripts/stage10_v7_rebirth/v7_1_controllers_and_isolated_gate.py) and [the network runner](E:/papers/Nature_Emissions/scripts/stage10_v7_rebirth/v7_2_complete_mfd_runner.py).

| Implementation | Finding | Scientific consequence |
|---|---|---|
| Controller:437–445,467–478,501–509,517–525 | All four families process `y/Y` through red-state logic. | Advice can depend on an incorrect arrival window during yellow. |
| Controller:742–748,855–873 versus runner:365–376 | Isolated tests add 42 or 35 seconds during yellow. Network execution uses time to the next phase switch directly. | The isolated benchmark and urban deployment receive different timing information. |
| Runner:212–218,353–357,383–393 | Occupancy uses \(6.5N/\max(15,L_{\rm first}n_{\rm lanes})\), pooled over the current edge. Queue count also pools lanes. | A blocked turning lane can be obscured by empty parallel lanes. Upstream storage and downstream receiving space remain unobserved. |
| Controller:596–605 | Native green release and a conditional 2.5-second rolling release operate on the previously modified vehicle state. | Arrival position, speed, spacing and startup loss can already differ from baseline. |
| Controller:607–629 | A hard cutoff at \(w\le0.03\) returns native behavior. Positive speed increments bypass attenuation. | Smoothness of the cosine function does not establish smoothness of the complete control policy. |
| Controller:554,596–629 | `max_gap_s` is passed into the controller but unused. | The proposed discharge protection never directly enforces the detector extension condition. |
| Runner:350,396–413 | Delayed commands can persist across signal changes. Exit reset depends on the controlled-edge vehicle collection being nonempty. | The unconditional release claim does not cover every execution path. |
| Controller:195–212 | An unsuccessful SLSQP result with a populated `res.x` can be accepted as a solution. | The recorded MPC failure count can understate optimization failures. |

SUMO documents `getNextSwitch` as the scheduled transition into the next phase. A movement may remain red across multiple phases. Its speed commands also remain subject to native safety constraints. [Traffic-light API](https://sumo.dlr.de/pydoc/traci/_trafficlight.html) · [Vehicle-state API](https://sumo.dlr.de/docs/TraCI/Change_Vehicle_State.html)

#### A direct counterexample to manuscript line 57

Consider DI-GLOSA with a red signal, 100 m remaining, 10 seconds to the next switch, no queue, current speed 6 m/s, permitted speed 13.89 m/s and low occupancy.

The implementation gives

\[
v_{\mathrm{sync}}=10,\qquad
v_{\mathrm{base}}=\frac{100}{11}=9.091,
\]

\[
v_{\mathrm{DI}}=\max(9.091,0.95\times10)=9.5\ \mathrm{m/s}.
\]

The controller requests acceleration from 6 to 9.5 m/s while red. Native SUMO may constrain the executed acceleration.

The manuscript's categorical claim that the controller never commands acceleration toward red is false.

#### The detector measurements are proxies

`v7_1_controllers_and_isolated_gate.py:292–396` classifies intermediate phase durations as `GAP_OUT`, counts disappearances from pooled incoming-lane vehicle sets as exits and estimates termination headway from minimum distance divided by speed.

Consequently, these fields cannot independently establish detector-triggered termination, movement-specific saturation flow or stop-line crossing headway. The runner also selects up to 60 busy signals during warm-up while treatment is already operating (`:282–290,332–351`).

**Wound 1 conclusion:** V7 demonstrates substantial mitigation of several original-controller penalties. The strongest remaining scientific question is whether red-approach intervention changes subsequent discharge through inherited arrival states and finite storage. The local summaries cannot identify the initiating movement, exact failed seed or causal sequence.

---

## Wound 2 — Why the criticality law inverted externally

### 2.1 Exact target reconstruction

The continuous outcome is already dimensionless:

\[
y_i=\frac{1}{|S_i|}\sum_{s\in S_i}
\operatorname{mean}_{j}
\left[100\frac{E_{isj}-E_{i0j}}{E_{i0j}}\right].
\]

However, the implemented classification target is

\[
z_i=\mathbf1\{\exists s,j:\ E_{isj}-E_{i0j}>150\ \mathrm{kg}\}.
\]

Berlin uses four original families. External evaluations use three. Berlin generally has five seeds per family, while external corridor-modes have three.

The saved `backfire_thresh_pct = 0.5` does **not** govern the primary classification labels. The explicit collapse labels override it.

**Sources:** `S/v7_3_run_frozen_blind_evaluation.py:35–73,92–125`, `S/v7_3_universal_criticality_law.py:213–236,245–258,337–344`.

### 2.2 Reconstructed physical feature distributions

I reconstructed the feature vectors from the four raw V7-3 physics and uncontrolled telemetry JSONs using the actual extraction equations. The maximum discrepancy from the stored rounded feature values was \(5\times10^{-5}\).

Values below are mean ± population standard deviation.

| Dataset | n | \(M_{\rm cap}\) | \(\Phi_{\rm spill}\) | \(\Gamma_{\rm act}\) | SNE | \(\Psi_{\rm topo}\) | Actual ΔCO₂ % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Berlin development | 13 | .7514 ± .3508 | 1.0005 ± .2757 | .2212 ± .0231 | .9200 ± .0304 | −.1404 ± .2007 | +3.7637 ± 10.3420 |
| Berlin holdout | 19 | .6074 ± .2056 | .8925 ± .2188 | .2490 ± .0418 | .9379 ± .0294 | −.2031 ± .1577 | +1.7102 ± 3.7910 |
| InTAS | 12 | 1.0803 ± .0466 | 1.3498 ± .2164 | .2029 ± .0768 | .9819 ± 0 | −.3657 ± .2859 | −.0407 ± .1780 |
| LuST combined | 16 | 1.2840 ± .0319 | .9942 ± .2743 | .0942 ± .0942 | .9908 ± 0 | −.0380 ± .2132 | +.4958 ± .2610 |
| LuST actuated | 8 | 1.2840 ± .0319 | 1.0038 ± .2734 | .1885 ± 0 | .9908 ± 0 | −.0495 ± .2243 | +.5698 ± .3316 |
| LuST static | 8 | 1.2840 ± .0319 | .9846 ± .2748 | 0 ± 0 | .9908 ± 0 | −.0264 ± .2009 | +.4218 ± .1237 |

**Sources:** C:19–500,533–1350, `D/V7_3_BERLIN32_EXANTE_PHYSICS.json:2–2230`, `D/V7_3_CROSSCITY20_EXANTE_PHYSICS.json:2–1874`, and corresponding baseline telemetry JSONs.

### 2.3 Exact scalers and regression coefficients

The stored model uses standardized predictors and a sign-constrained Huber regression in transformed response space:

\[
\hat y=1.5\sinh\left[b+\sum_k w_k
\frac{x_k-\mu_k}{\sigma_k}\right].
\]

The JSON contains rounded coefficients. I reconstructed the missing intercepts and scaling parameters from the source inputs.

| Feature | Dev μ | Dev σ | Dev weight | Berlin32 μ | Berlin32 σ | Berlin32 weight |
|---|---:|---:|---:|---:|---:|---:|
| \(M_{\rm cap}\) | .751410 | .350777 | .266409 | .665872 | .282990 | .286955 |
| \(\Phi\) | 1.000524 | .275689 | 0 | .936368 | .249254 | .037802 |
| \(\Gamma\) | .221212 | .023137 | .138244 | .237735 | .037971 | .240991 |
| \(\Psi\) | −.140438 | .200738 | −.031022 | −.177632 | .179104 | −.093396 |
| SNE | .919985 | .030373 | 0 | .930638 | .031091 | 0 |
| Intercept | | | .544884 | | | .645717 |

The reconstructed predicted responses agree with the archived values within 0.0005 percentage points.

**The standardization code is correct.** There is no sign reversal in the response calculation. The problem is transportability of the physical quantities and target definitions.

### 2.4 Exact mathematical explanation of AUROC = 0

| Evaluation | Positive events | Physics AUROC | Scalar AUROC | Spearman | Physics MAE | Zero MAE |
|---|---:|---:|---:|---:|---:|---:|
| Berlin development | 6/13 | .6190 | .7381 | +.4945 | 3.8805 | 4.1037 |
| Berlin holdout | 10/19 | .8333 | .8222 | +.5596 | 1.7135 | 2.2067 |
| Berlin five-fold CV | 16/32 | .7109 | .7812 | +.3519 | 3.0532 | 2.9774 |
| External from development | 27/28 | **0** | .9259 | −.5249 | 1.0851 | .3442 |
| External from Berlin32 | 27/28 | **0** | .9259 | −.6015 | 1.3942 | .3442 |

**Sources:** C:19–32,218–232,501–509,533–546,942–955.

The sole external negative is `intas::intas_c10`.

| Quantity | Value |
|---|---:|
| Actual ΔCO₂ | −0.114% |
| Backfire label | 0 |
| Predicted ΔCO₂ | +3.098% |
| Criticality score | 1.4725 |
| \(M_{\rm cap}\) | 1.0358 |
| \(\Phi_{\rm spill}\) | 1.5341 |
| \(\Gamma_{\rm act}\) | .2585 |
| \(\Psi_{\rm topo}\) | −.6168 |

It receives the highest score among all 28 observations. All 27 positive-negative ranking comparisons therefore fail.

**Source:** C:1084–1095.

This explains AUROC exactly. Its general scientific interpretation is severely constrained by having only one negative observation.

The external continuous outcome remains a genuine failure independently of that classification pathology.

### 2.5 Physical causes of the continuous prediction inversion

#### A. Whole-city exposure and local intervention occupy different scales

| Evaluation domain | Baseline whole-network CO₂ |
|---|---:|
| Berlin development | 1.629–10.173 t/h |
| Berlin holdout | 1.036–11.387 t/h |
| InTAS | 24.983 t/h |
| LuST actuated | 48.331 t/h |
| LuST static | 47.767 t/h |

The same 150 kg event represents approximately 14.48% of the smallest Berlin baseline and 0.31% of actuated Luxembourg.

A whole-network percentage changes its physical interpretation when the controlled share of the network changes. This explains a substantial scale discrepancy, although denominator dilution alone cannot establish the cause of the rank inversion.

#### B. The supposed corridor bottleneck feature contains a citywide maximum

`S/v7_3_extract_physics_features.py:194–212` defines `buffer_all` as every non-controlled network edge. The law subsequently takes the maximum controlled or buffer occupancy.

All 12 InTAS rows share a buffer maximum of **51.40%**. All eight LuST actuated rows share **69.29%**, while all eight static rows share **67.02%**.

The resulting \(M_{\rm cap}\) intervals are disjoint:

- InTAS: 1.0197–1.1698.
- LuST: 1.2510–1.3431.

The scalar's impressive pooled correlation of +0.6127 falls to **+0.0245 within InTAS and −0.3018 within LuST**. Most of its apparent predictive success comes from distinguishing cities.

#### C. The actuated feature imposes a severe extrapolation

LuST actuated physics records report `act_tls_share = 1`, yet their baseline telemetry reports `base_n_act_phases = 0`.

The model therefore substitutes a fallback stress of 0.35. LuST static receives zero.

Under the Berlin32 scaler, static LuST is **6.26 standard deviations below the training mean** on this channel.

| Domain | \(w_Mz_M\) | \(w_\Phi z_\Phi\) | \(w_\Gamma z_\Gamma\) | \(w_\Psi z_\Psi\) | Mean prediction % | Actual mean % |
|---|---:|---:|---:|---:|---:|---:|
| InTAS | +.4202 | +.0627 | −.2211 | +.0981 | +1.895 | −.041 |
| LuST actuated | +.6268 | +.0102 | −.3127 | −.0668 | +1.561 | +.570 |
| LuST static | +.6268 | +.0073 | **−1.5088** | −.0788 | **−.473** | **+.422** |

Every static LuST prediction is negative, while every observed static outcome is positive.

This is a major mathematical source of the inversion. A rank-covariance decomposition attributes −0.5115 of the pooled −0.6015 correlation to the between-city component.

**Sources:** `S/v7_3_universal_criticality_law.py:75–103`, `D/V7_3_CROSSCITY28_BASE_NOECO_TELEMETRY.json:134–155`, `D/V7_3_CROSSCITY20_EXANTE_PHYSICS.json:806,845,1342,1381`.

#### D. Storage shifts are real, but their direct fitted contribution is small

The average raw cycle-storage ratios are .2468 in development Berlin, .2367 in holdout Berlin, .4683 in InTAS and .1314 in LuST.

Median controlled-edge lengths are respectively 95.4, 93.7, 40.75 and 96.35 m.

Nevertheless, the development model assigns \(\Phi\) exactly zero weight. Its Berlin32 weight is only .0378. The manuscript's attribution of transfer failure principally to inflated storage stress is incomplete.

#### E. External controlled-area outcomes have an accounting defect

The external treatment manifests specify individual corridor edge sets. Their corresponding no-control runs use `ALL_SIGNALIZED`.

The aggregator directly divides these differently scoped controlled emission totals.

| Panel | Controlled-area percentage range | Cells |
|---|---:|---:|
| InTAS corridors | −98.039% to −89.902% | 84 |
| LuST corridor-modes | −99.352% to −95.957% | 112 |

This explains the implausibly large local reductions. Detector differences also compare different observation sets.

The whole-network CO₂ outcome survives this particular defect.

**Sources:** B:6233–7872,8505–10648, `S/v7_2_build_manifests.py:185,221,243–307`, `S/v7_2_aggregate_and_verify.py:103–128,327–340`.

### 2.6 Independent, zero-held-out-fitting diagnostics performed

I conducted two bounded in-memory diagnostics using development Berlin's 13 labels exclusively for fitting. All settings followed the existing regression conventions. External responses were used only to evaluate the resulting predictions.

The second diagnostic uses the existing physically dimensionless storage ratio,

\[
\Pi_{\rm storage}=
\frac{q_{\rm lane}(0.55T)\,7.2}
{\max(25,L_{\rm ctrl,med})+L_{\rm up,min}},
\]

with flow expressed in vehicles per second. This is a model-derived storage approximation.

| Diagnostic | External Spearman | MAE, percentage points | AUROC for any >150 kg |
|---|---:|---:|---:|
| Archived Berlin32 model | −.6015 | 1.3942 | .0000 |
| Archived development model | −.5249 | 1.0851 | .0000 |
| Same three families in training and external evaluation | **+.0843** | .7665 | .4815 |
| Single dimensionless storage ratio, same three families | −.6338 | .3572 | .0000 |
| Zero forecast | — | **.3442** | — |

Additional diagnostic results:

- Changing the evaluated continuous outcome from percent to kg gives Spearman **−.6136** for the archived Berlin32 score.
- Changing the classification endpoint to consensus ΔCO₂ >0.5% gives AUROC **.2875**.
- Changing it to consensus ΔCO₂ >0 gives AUROC **.0944**.
- The manuscript's scalar AUROC **.8361** is reproducible under the last endpoint. Its primary ledger AUROC is .9259.

**Verdict:** Matching the controller family composition restores a weak positive rank correlation, with substantial remaining error. The tested dimensionless storage predictor also fails to outperform zero externally.

A genuinely matched-catchment target cannot be reconstructed from these local summaries. The controlled-area denominator defect prevents that experiment.

These diagnostics are exploratory because V7 outcomes have already been examined. They do not constitute a fresh independent validation.

### 2.7 Independence and phase-diagram integrity

Two additional findings materially affect V8.

1. `v7_3_diagnose_weakest_link.py:15–67` explicitly computes feature correlations against historical V5 EAD responses across the Berlin corridors. `v7_3_preview_physics_on_berlin32.py:15–32` similarly joins historical outcomes. I verified overlap for **all 13 development and all 19 holdout IDs** in `STAGE8_V5_MASTER_MANIFEST.json:9058,159125–159126`. The V7 fits respect their programmed split, but historical site-response exposure prevents an unrestricted claim of previously unseen sites.

2. M:49 claims that severe backfires concentrate strictly in the supercritical local-bottleneck quadrant. Using the archived primary event labels, **20 of 43 adverse corridor-modes lie outside that quadrant**. Figure 3a additionally combines Berlin development-scaled scores with externally evaluated Berlin32-scaled scores (`v7_6_build_all_ns_figures.py:394–409`).

---

## Wound 3 — MATSim daily penalties and coupling integrity

### 3.1 Reconstructed emissions accounting

The coupler computes

\[
E_{\rm day,coupled}
=
E_{\rm peak,macro}
+E_{\rm other,macro}
+R_{\rm micro,peak}
+E_{\rm PT,day}.
\]

The precise quantities can be recovered using

\[
\Delta E_{\rm other,car}
=
\Delta E_{\rm day,car,macro}
-\Delta E_{\rm peak,macro}.
\]

The PT component is a passenger-travel-time-derived emissions proxy.

I reconciled all 18 arms against their five original result shards and `TVN_ID1` baseline summaries. The residual is added once. Peak rounding introduces discrepancies below 0.53 kg.

**Sources:** `S/v7_5_citywide_matsim_coupler.py:143–204,418–432`, `S/v7_5_merge_unified_matsim_summary.py:15–74`.

### 3.2 Exact rerouting decomposition

All results are tonnes relative to the matched R identity baseline.

| R treatment | 07–08 macro | Micro residual | Coupled peak | Other-hour cars | Daily PT | Coupled day |
|---|---:|---:|---:|---:|---:|---:|
| GLOSA | +1.1154 | +9.0473 | +10.1627 | +48.5627 | −.0506 | +58.6748 |
| GlidePath | +.3708 | +2.1693 | +2.5401 | +15.1054 | +.0431 | +17.6886 |
| Queue | +1.1993 | +7.6895 | +8.8888 | +18.4158 | +.0296 | +27.3342 |
| DI-GLOSA | +1.5511 | −1.9433 | −.3921 | +3.8763 | +.0300 | +3.5142 |
| **DI-GlidePath** | +1.2607 | −3.7330 | −2.4723 | **+39.1637** | −.0206 | **+36.6708** |
| **DI-Queue** | +2.0458 | −1.3393 | +.7065 | **+52.5069** | +.0082 | **+53.2216** |

**Sources:** T:415–452,454–512,513–571,572–630,631–689,690–748,749–807.

Other-hour car emissions account for **106.80%** of the DI-GlidePath daily penalty and **98.66%** of the DI-Queue penalty.

Relative to their original controllers:

| DI minus original | GlidePath | Queue |
|---|---:|---:|
| Peak macro change | +.890 t | +.847 t |
| Coupled peak improvement | −5.012 t | −8.182 t |
| Other-hour car penalty | +24.058 t | +34.091 t |
| Daily PT change | −.064 t | −.021 t |
| **Net daily deterioration** | **+18.982 t** | **+25.887 t** |

The apparent peak benefit arises entirely from the imported microscopic residual in both cases. Their MATSim-generated peak macro emissions worsen.

The daily macro increase also comes predominantly from emissions intensity. Using baseline daily kg/km for the activity contribution, additional distance explains only 1.910 of 40.424 t for DI-GlidePath and 3.818 of 54.553 t for DI-Queue. Changes in aggregate intensity account for the remaining **95.3% and 93.0%**, respectively.

### 3.3 F/R/A comparison

| Treatment | F peak / day | R peak / day | A peak / day |
|---|---:|---:|---:|
| GLOSA | +9.59 / +36.33 | +10.16 / +58.67 | +13.46 / +32.24 |
| GlidePath | +4.95 / +51.28 | +2.54 / +17.69 | +4.69 / −4.44 |
| Queue | +9.98 / +54.56 | +8.89 / +27.33 | +2.47 / −10.89 |
| DI-GLOSA | −1.47 / +10.38 | −.39 / +3.51 | +2.79 / +12.34 |
| DI-GlidePath | −3.79 / −11.79 | −2.47 / +36.67 | −6.02 / −26.55 |
| DI-Queue | −.68 / +22.72 | +.71 / +53.22 | −6.75 / −42.36 |

Source: T:7–408,409–810,811–1234.

Seven of nine DI peak outcomes are favorable against no-control. **Only three of nine reported daily outcomes are favorable.**

### 3.4 The 23 unperturbed hours assumption is incorrect

The V7 coupler calls `write_network_change_events()` without specifying start or end times.

The inherited implementation uses:

```python
start_hms: str = "06:30:00"
end_hms: str = "09:00:00"
```

Capacity and free-speed changes therefore span **06:30–09:00**. The micro residual is applied only during hour 7.

The other-hour calculation includes 90 minutes of direct treatment, subsequent traffic propagation, altered departure or route choices and stochastic variation.

Furthermore, the Java collector assigns complete traversals to their entry hour and permits hour bins 0–35. The Python reducer sums every non-7 bin without enforcing a 24-hour cutoff.

**Sources:** `S/v7_5_citywide_matsim_coupler.py:143–180,364–372`, `scripts/stage2_breakthrough/stage2_1_berlin_outer_loop_coupler.py:157–192`, `scripts/real_road_mapping/java/CoupledOfficialRestrictedScenario.java:147–220`.

Even F, which has zero replanning iterations, produces other-hour changes of +46.327 t for GlidePath and +44.583 t for Queue.

The fraction attributable specifically to replanning noise remains unidentified.

### 3.5 Feedback and convergence defects

| Issue | Forensic finding |
|---|---|
| Identity baseline | Final emissions are rebased against `TVN_ID1`. The traversal denominators and initial link classification still use no-TVN results. |
| Baseline sensitivity | TVN identity versus no-TVN daily differences are −130.798 t F, −127.683 t R and −59.174 t A. The common R baseline cancels in DI-versus-original comparisons. |
| Identity execution | The inherited event writer suppresses unit multipliers. The exact identity-event generation procedure is absent from the inspected V7 scripts. |
| Outer convergence | 17/18 arms terminate after one outer pass. F is unconditionally accepted by its branch. |
| Remaining arm | A DI-GLOSA falls from .01392 to .00696 through damping with unchanged recorded raw ratios and emissions. |
| Sign stability | Explicitly promised by the coupler docstring, absent from the implemented stopping condition. |
| Feedback strength | Density response is a heuristic critical-regime capacity slope. Free-speed factors remain fixed. No repeated microscopic recalibration against realized MATSim travel times occurs. |
| Transfer coverage | DI-GlidePath and DI-Queue each use 11 + 7 + 13 = **31 corridors**, despite the declared 32-corridor panel. |
| Regime mapping | SUMO classification uses controlled occupancy and manifest saturation. MATSim uses volume/capacity and speed loss, without an explicit signalized-link filter. |

**Sources:** `S/v7_5_citywide_matsim_coupler.py:14–15,45–106,312–405`, `S/v7_5_extract_transfer_factors.py:35–63,102–149`, `D/V7_5_EMPIRICAL_TRANSFER_FACTORS.json:17–26,196–270`, T:1033–1109.

The microscopic residual also combines controlled-area CO₂/km with a whole-network MFD speed estimate and a stylized 1 km macro-emissions calculation. Its physical independence from the macro speed and stop–go treatment remains unverified.

**Wound 3 conclusion:** The arithmetic is internally consistent. The strongest defects concern intervention timing, weak feedback, baseline consistency, emissions attribution and replication. Existing evidence cannot support a stable daily causal estimate.

---

## Wound 4 — Manuscript, accounting, figures and citations

### 4.1 Scientific claims requiring correction

| Manuscript claim | Ground truth |
|---|---|
| M:11,19,55–63 — universal simultaneous multi-pollutant savings | Joint negative CO₂/NOx/recorded PMx occurs in **6/6** Berlin-Mitte, **2/6** InTAS and **8/12** LuST DI cells. Full-city MPC is absent. |
| M:25,98 — all four controllers certified for isolated savings | The selected stopping subset uses baseline CO₂ >160 g. Original MPC across all 18 offsets produces **+0.12% CO₂**, +0.10% approach-zone CO₂ and +3.01% travel time. |
| M:27 — 1,640 paired runs | 1,640 jobs include 165 uncontrolled baselines, leaving **1,475 treatment-baseline pairs**. |
| M:29 — district GLOSA backfire associated with widespread local cooling | Seed 1001 actually increases controlled emissions by **147.315 kg** and buffer emissions by 9.446 kg. The aggregate controlled-area contribution dominates that example. |
| M:35–39 — matched causal static counterfactual | Static simulations use three seeds, while actuated comparisons use five or ten. |
| M:57,95 — exact discharge invariance and smoothness | Lean substitutes identical capacity operands and evaluates algebraic barrier endpoints. It does not derive equality of realized discharge variables or prove differentiability of the full implemented controller. |
| M:59 — 99.99% physical invariance | `0.9999` is a regime average of clipped corridor-level seed medians, with network-outflow fallback. IQR [.9971,1.0027]. |
| M:61 — exclusively single-seed outer-corridor failures | Repeated adverse outcomes occur at `berlin_sat_c04` and `berlin_mid_c02`. |
| M:63 — monotonic DI savings | DI-GLOSA changes from −.035% to **+.014%** at 10–20% penetration. DI-GlidePath changes from −.169% to −.002% at 20–30%. |
| M:63 — >97% mitigation under combined human imperfections | DI-GLOSA changes +1.290% to +.141%, approximately **89.1% attenuation**. |
| M:109 — strictly converged 07–08 intervention | Exposure duration, feedback and convergence issues documented above. |

Supporting records include B:5474–5852,5908–6177,7964–8413,11162–11175,11281–11294,11697–11743, `D/GATE_V7_1_CERTIFICATION.json:87–102`, `S/v7_2_build_static_twin_manifest.py:35–46`, and `S/v7_1_controllers_and_isolated_gate.py:793–810`.

The district comparator is especially important. Pure-red gliding produces **−106.917 kg F and −132.937 kg R**, substantially larger savings than any of the three DI families tested there.

### 4.2 Accounting reconciliation

The nine-panel master summary genuinely records **3,444/3,444 completed result files**, with a maximum reported XML/live CO₂ discrepancy of **0.1529%**.

It also records **1,607 collisions across all arms**. The aggregate cannot attribute those collisions to particular controllers.

| Issue | Evidence |
|---|---|
| PM species | Runner:481–491,534–540 reads `PMx_abs` and publishes it as `pm25_g`. SUMO's [HBEFA4 documentation](https://sumo.dlr.de/userdoc/Models/Emissions/HBEFA4-based.html) describes PMx as usually PM₁₀ including exhaust and non-exhaust contributions. |
| Electricity | Live integration discards negative electricity values. XML and live electricity therefore have different accounting behavior. |
| Concrete discrepancy | `D/berlin_mitte_fig1_data/no_eco_s1001.json:21,59` reports 165.3051 versus 225.2130 kWh. DI-GlidePath reports 164.8462 versus 224.7318 kWh. |
| MFD corruption | `glidepath_di_s1001.json:1113–1116` contains **−966,312,280.4 veh-km/h** at 27,240 s. The figure builder filters the observation. |
| Bus delay | Runner:494–496 computes a speed-deficit proxy against 13.89 m/s, including low-speed activity. Passenger delay and timetable reliability remain separate quantities. |

### 4.3 Empirical grounding

- The 2,701 Los Angeles observations are sampled moving intersection frames meeting headway and speed filters. The extraction does not identify queued vehicles crossing a stop line during green. `S/v7_0_ngsim_signalized_empirical_benchmark.py:111–151`.
- Zurich and Berlin capacity envelopes use the **99.5th percentile**, whereas M:90 specifies the 99th percentile. `S/v7_0_complete_open_empirical.py:62–70,113–121`.
- Paris's 19.88% describes occupancy records, drawn from 1,700 records covering 429 unique arcs. M:17 changes the observational unit to arcs.
- The TrafficGCN summary has 39 entries with zero nodes. The only nonzero entry is named `adj_matrix`. `D/V7_0_MULTICITY_EMPIRICAL_GROUNDING.json:48–350`.
- The nominal 2025 2% BEV scenario uses a 2022 fleet specification with BEV probability .0165. `S/v7_2_complete_mfd_runner.py:49–58`, `S/v7_5_global_empirical_scaling.py:91–112`.

The empirical datasets can support descriptive exposure and kinematic findings. They currently provide insufficient evidence for the proposed precise physical regime boundaries.

### 4.4 Hard-coded figures and auditor integrity

| File and lines | Finding |
|---|---|
| `v7_6_build_all_ns_figures.py:119,423–424,652,670–698,712–719` | Hard-coded local savings range, correlation, sample sizes, detector counts, fleet years/shares and policy conclusions. |
| `:206–221` | Figure 1d excludes 16/256 point centers through fixed axis limits, including six DI observations. |
| `:422–433` | Figure 3b clips the largest Berlin holdout response, +15.580%, at an upper limit of 14%. |
| `:538–547` | Figure 4b suppresses 35/288 boxplot outliers, including 17/128 DI values. |
| `:587–594` | Figure 4d combines median-of-means halting with median-of-medians CO₂. Three DI families have positive median halting changes. |
| `:621–636` | Figure 5a displays 12/18 metropolitan arms, omitting both Queue variants. |
| `v7_6_generate_si_markdown.py:210,218–226` | Hard-coded Luxembourg exposure, baseline ranges, alternative AUROC and convergence statements. |
| `v7_6_generate_source_data_excel.py:137–155` | Missing isolated collision fields default to zero. Figure 4 source data use a different median estimand from the plotted boxplots. |

The forensic auditor is materially incomplete.

Its docstring promises exact manuscript-number verification, zero collisions, external superiority and successful DI mean and tail performance. Its implementation checks selected summary fields, Berlin holdout MAE against zero, three fast DI medians and pre-existing MATSim convergence flags.

It never joins manuscript numeric claims to their denominators and source ledgers.

Even its prose checks label limits of 150 and 3,500 words while implementing 155 and 3,600.

**Source:** `S/v7_6_forensic_manuscript_auditor.py:4–13,64–70,89–114,127–142`.

### 4.5 All twelve references verified

| Ref. | Verdict | Verified bibliographic record |
|---|---|---|
| 1 | **Correct title, authors and pages** | Xia, Y., Liao, C., Chen, X. et al. *Future reductions of China’s transport emissions impacted by changing driving behaviour.* **6**, 1228–1236 (2023). [Nature Sustainability](https://www.nature.com/articles/s41893-023-01173-x) |
| 2 | **Correct authors and pages** | Hu, S., Santi, P., Benson, T. et al. **9**, 818–829 (2026). DOI `10.1038/s41893-026-01797-9`. [Nature Sustainability](https://www.nature.com/articles/s41893-026-01797-9) |
| 3 | Correct | Katsaros et al. IWCMC, 918–923 (2011). [DOI](https://doi.org/10.1109/IWCMC.2011.5982524) |
| 4 | Correct | Altan et al. *IEEE Transactions on Intelligent Vehicles* **2**, 266–277 (2017). [DOI](https://doi.org/10.1109/TIV.2017.2767289) |
| 5 | Correct | Yang, Rakha & Ala. *IEEE Transactions on Intelligent Transportation Systems* **18**, 1575–1585 (2017). [DOI](https://doi.org/10.1109/TITS.2016.2613740) |
| 6 | Correct | Kamal et al. *IEEE Transactions on Control Systems Technology* **21**, 831–841 (2013). [DOI](https://doi.org/10.1109/TCST.2012.2198478) |
| 7 | **Correct volume and article number** | Jayawardana et al. *Transportation Research Part C* **179**, 105146 (2025). [DOI](https://doi.org/10.1016/j.trc.2025.105146) |
| 8 | Correct | Daganzo. *Transportation Research Part B* **41**, 49–62 (2007). [Publisher](https://www.sciencedirect.com/science/article/pii/S0191261506000282) |
| 9 | Correct | Geroliminis & Daganzo. *Transportation Research Part B* **42**, 759–770 (2008). [DOI](https://doi.org/10.1016/j.trb.2008.02.002) |
| 10 | Bibliographically correct, uncited in main prose | Mintsis et al. *Journal of Transportation Engineering A* **146**, 04020018 (2020). [ASCE](https://ascelibrary.org/doi/10.1061/JTEPBS.0000318) |
| 11 | Correct | Loder et al. *Scientific Reports* **9**, 16283 (2019). [Publisher](https://www.nature.com/articles/s41598-019-51539-5) |
| 12 | **Correct second author and publication details** | Wang, Z., Liu, C., Xin, Y. et al. Published online 22 September 2026. DOI `10.1038/s41893-026-01944-2` is valid. [Nature Sustainability](https://www.nature.com/articles/s41893-026-01944-2) |

**Important methodological correction:** Wang et al.'s [published author correction](https://www.nature.com/articles/s41893-026-01976-8) specifies unnormalized Shannon entropy. `S/v7_3_extract_physics_features.py:49–64` divides entropy by \(\ln36\).

V7 may retain normalized entropy as an explicitly defined adaptation. Its attribution to Wang's exact implementation requires correction. This normalization cannot explain the observed inversion because both fitted SNE coefficients are zero.

The reference audit establishes bibliographic identities. Exact equivalence between each literature controller and its V7 implementation remains unverified.

---

# 3. Zero-leakage diagnostic opportunities

## 3.1 Available immediately from existing evidence

| Analysis | Current evidence capability |
|---|---|
| Tail influence, adverse-seed counts, mean–median disagreement | Fully available. Recomputed above. |
| DI improvement over original versus net saving over no-control | Fully available at corridor-mean level. |
| Regression reconstruction and scaler shifts | Fully available. Reproduced above. |
| Harmonized three-family prediction and raw storage-ratio test | Completed above without held-out fitting. |
| Classification endpoint sensitivity | Fully available from the master summary. |
| Metropolitan peak, other-hour, PT, activity and intensity decomposition | Completed above at aggregate level. |
| Manuscript, SI, figure and workbook reconciliation | Available locally. |

## 3.2 Existing server outputs that should be inspected before requesting new simulations

These would require only server-side reductions and small returned summaries, assuming the corresponding outputs remain archived.

1. **Berlin adverse seeds.** Join the original `seed_*.json` records for the nine adverse corridors. Extract actual paired CO₂, teleports, inserted/arrived counts, terminal stock, MFD and detector summaries. Prioritize `berlin_mid_c01`, `berlin_mid_c02` and `berlin_sat_c04`.

2. **Static counterfactuals.** Recompute actuated-versus-static comparisons on identical seeds 1001–1003.

3. **Metropolitan temporal decomposition.** Read the existing `final_link_hourly_car.csv.gz` files on the server. Return aggregate changes by hour, regime, VKT and VHT. Separate hour 7, the other intervention periods and subsequent recovery.

4. **Transfer-factor completeness.** Identify the omitted transitional corridor and verify the actual baseline/event configurations used in the metropolitan runs.

These are missing local evidence questions. Their resolution may avoid substantial recomputation.

## 3.3 New Scheduleurm simulation panels genuinely required

### R1 — Establish the event sequence

Run matched control and no-control traffic with movement-specific signal states, actual detector activations, stop-line crossing timestamps, receiving-link free storage and queue propagation.

The decisive observation is the temporal ordering of approach-speed modification, signal response, discharge change, spillback and additional emissions.

### R2 — Establish transferable prediction

Construct identical spatial accounting boundaries around treated movements in every city, including upstream and downstream receiving links and internal junctions.

Retain whole-network emissions separately. A physically consistent local outcome could be

\[
Y_{\mathcal C}=
\frac{E_{\mathcal C,s}-E_{\mathcal C,0}}
{E_{\mathcal C,0}},
\]

where precisely the same catchment \(\mathcal C\) is evaluated in both arms.

Candidate dimensionless quantities include

\[
\frac{q}{s\,g/C},\qquad
\frac{q r\,l_{\rm veh}}{L_{\rm storage}},\qquad
\frac{h_{\rm arrival}}{\tau_{\rm gap}},\qquad
\frac{L_{\rm queue}}{L_{\rm receiving}}.
\]

These require consistent physical definitions and observation support. Newly reserved geographical or scenario blocks are necessary for an independent V8 claim.

### R3 — Establish a defensible correction

Prioritize one development-defined correction addressing movement-specific time to green, inherited arrival state and finite receiving storage.

Evaluate it against the original controller, no-control and the existing pure-red comparator. Preserve adverse outcomes and service measures.

### Metropolitan applicability

Use common network-change intervals and emissions-accounting intervals, reproducible identity baselines and independently replicated F/R/A realizations. Record temporally resolved effects, convergence trajectories and daily uncertainty.

A sign-stable metropolitan benefit remains a scientific question.

---

# 4. Reusable V7 asset inventory and clean boundaries

## 4.1 Assets worth retaining

| Asset | Reusable component | Boundary |
|---|---|---|
| `v7_1_controllers_and_isolated_gate.py` | Four original families, four DI variants, MPC implementation, isolated/platoon cases | Correct timing, sensing, execution and solver acceptance before qualification. |
| `FormalV7DischargeInvarianceLaws.lean:185–315` | Capacity decomposition, activity–intensity identity, improvement versus net-saving identity | Algebraic results. Physical invariance remains open. |
| `v7_2_complete_mfd_runner.py` | Shared SUMO execution, four spatial strata, fleet assignment, MFD collection | Correct detector, PM, electricity and terminal accounting. |
| `v7_2_build_manifests.py` and `v7_2_build_static_twin_manifest.py` | Existing scenario definitions and seed identities | Preserve historical panels and repair future spatial matching. |
| `v7_2_aggregate_and_verify.py` | Paired whole-network calculations and corridor summaries | External local denominators require reconstruction. |
| `V7_2_MASTER_SUMMARY.json` | Nine panels and all 3,444 summarized jobs | Historical benchmark and development evidence. |
| Four `V7_3_*PHYSICS` / `*TELEMETRY` JSONs | 32 Berlin and 28 external corridor-mode feature records | Useful for development and distribution-shift diagnosis. |
| `v7_3_universal_criticality_law.py` | Constrained regression, scaling, cross-validation and subset attribution | Preserve as the failed V7 predictor benchmark. |
| `v7_5_citywide_matsim_coupler.py` | MATSim integration and emissions partitioning | Correct intervention timing and feedback. |
| Five MATSim shards, unified summary and identity baselines | Exact historical arithmetic and F/R/A comparisons | Insufficient for causal daily replication. |
| `v7_6_figure_style_and_palette.py` | Figure styling and layout infrastructure | Rebuild figures from reconciled source data. |

## 4.2 Reproducibility boundary

The local release's ten canonical JSON files and Lean source match their working-copy counterparts byte-for-byte.

However, `M:115` claims that all controller, simulation, coupling, figure and audit scripts are archived. The actual `06_Code_and_Data_Reproducibility_Release/` contains the JSONs, Lean source and manifests, without those Python implementations.

The local checkout contains the MATSim JAR and compiled Java classes. I did not find the required HBEFA emissions map, full Berlin corridor scenario directories, external corridor registries, raw V7 Panel A manifests, hourly metropolitan CSVs or executed network-change XMLs at their referenced local locations.

The server-side archive was outside this read-only local audit. Lean compilation and simulation execution were not repeated.

---

## Final scientific recommendation

The strongest defensible V8 research question is:

> **Under what traffic, signal and finite-storage conditions do vehicle-level eco-driving benefits reverse at network scale, and can a locally implementable correction reduce that reversal without sacrificing transport service?**

V7 already provides meaningful evidence of cross-scale divergence, substantial improvement over several original controllers, and important differences between fixed and adaptive traffic.

The decisive missing evidence is **causal identification of discharge loss, independent prediction on comparable physical boundaries, and replicated net sustainability benefits**.

The highest-value immediate step is recovery and analysis of the existing adverse-seed and hourly metropolitan records. Those records should determine which new experiments V8 actually needs.

