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
