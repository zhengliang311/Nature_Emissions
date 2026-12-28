# Supplementary Information

**Article Title:** Discharge-invariant eco-driving prevents urban emission backfires  
**Target Journal:** *Nature Sustainability*

---

## Supplementary Note 1. Open-access empirical sensor and trajectory grounding

All empirical benchmarks rely strictly on publicly accessible open-data repositories without proprietary data requests. Real-world human signalized-arterial kinematics and queued intersection discharge headways were extracted from U.S. DOT ITS JPO NGSIM open 10-Hz trajectories (Lankershim Boulevard, Los Angeles and Peachtree Street, Atlanta), complemented by Changchun SinD 10-Hz signalized tracks. Real-world urban arterial saturation exposure was quantified from Stadt Zürich Open Data MIV 2024, Berlin VIZ TEU 2023, Ville de Paris OpenData permanent counters and TrafficGCN 40-city urban topologies.

| Dataset | Spatial / temporal scope | Sample size | Primary empirical finding |
|---|---|---|---|
| U.S. DOT NGSIM (Lankershim Blvd, Los Angeles) | 4 signalized intersections, 10 Hz | 249,205 frames; 178 trajectories; 2,701 discharges | 82.6% stop rate; +24.6% $\mathrm{CO}_2$ stop penalty (324.8 vs 260.6 $\mathrm{g\,km^{-1}}$); median headway 1.99 s (29.3% in 2.0–3.0 s knife-edge) |
| U.S. DOT NGSIM (Peachtree St, Atlanta) | 5 signalized intersections, 10 Hz | 120,233 frames; 92 trajectories | 82.6% stop rate; +30.7% $\mathrm{CO}_2$ stop penalty (338.7 vs 259.2 $\mathrm{g\,km^{-1}}$) |
| SinD Signalized Tracks (Changchun) | Signalized intersection, 10 Hz | 1,523 frames; 5 tracks | +10.1% stop penalty (9.2% theoretical stop-avoidance ceiling) |
| Stadt Zürich MIV 2024 | Directional urban inductive loops | 1,794,699 hourly rows; 203 loops | Median $M_{\mathrm{cap}} = 0.854$; 62.6% at $M_{\mathrm{cap}} \ge 0.75$; 51.2% at $\ge 0.85$ |
| Berlin VIZ TEU 2023 | Arterial inductive loops | 221 loops | Median $M_{\mathrm{cap}} = 0.821$; 64.7% at $M_{\mathrm{cap}} \ge 0.75$; 43.4% at $\ge 0.85$ |
| Ville de Paris Permanent Loops | Urban arterial road arcs | 429 arcs (1,700 records) | Median occupancy 6.59%; 19.9% at $\ge 15\%$; 7.8% at $\ge 25\%$ |
| TrafficGCN 40-City Street Graphs | Global urban topologies | 40 cities | Cross-city topological context across European, North American and Asian networks |

## Supplementary Note 2. Machine-checked mathematical foundations (Lean 4)

All ten algebraic conservation laws and smooth barrier properties underlying the Main Text and Methods are formally verified in Lean 4 (`FormalV7DischargeInvarianceLaws.lean`, compiling with exit code 0, zero unproved `sorry` obligations and zero custom axioms over any algebraic `RealField`):

| Theorem | Lean 4 identifier | Physical statement verified |
|---------|---------------------------------------|-------------------------------------------------------------|
| 1 | `exact_four_term_capacity_ratio` | $C_s / C_0 = ((G_s - L_s)/(G_0 - L_0))(h_0/h_s)(T_0/T_s)$ |
| 2 | `exact_four_channel_loss_identity` | Exact non-approximate decomposition of $\ell(s) = 1 - C_s/C_0$ into headway, effective-green and cycle-length terms |
| 3 | `exact_activity_intensity_identity` | Non-singular single-stratum $\Delta(Ae) = (\Delta A)e_0 + A_0(\Delta e) + (\Delta A)(\Delta e)$ valid for all $\rho_0 \ge 0$ |
| 4 | `exact_multistratum_emission_decomposition` | Exact additive conservation across any finite partition of spatial, temporal and fleet strata |
| 5 | `paired_improvement_vs_net_saving` | Exact algebraic separation of paired improvement $I = E_{\mathrm{orig}} - E_{\mathrm{corr}}$ from net saving $N = E_0 - E_{\mathrm{corr}}$ |
| 6 | `di_eco_exact_green_discharge_invariance` | Preserving $E_s = E_0, h_s = h_0, T_s = T_0$ on green guarantees $\ell_{\mathrm{DI}} = 0$ identically |
| 7a–7b | `di_raised_cosine_at_zero`, `di_raised_cosine_at_one` | Exact raised-cosine spillback barrier endpoints $w(0) = 1$ ($\cos 0 = 1$) and $w(1) = 0$ ($\cos\pi = -1$) |
| 7c | `di_raised_cosine_c1_zero_slope` | Continuous $C^1$ zero-jerk slope $w'(0) = w'(1) = 0$ ($\sin 0 = \sin\pi = 0$), eliminating discrete switching shocks |
| 7d | `di_accel_blend_endpoints` | Unilateral acceleration-space update $v_{\mathrm{DI}} = v + w\,\Delta v$ reduces exactly to full bounded eco-deceleration at $w=1$ and zero throttling at $w=0$ |

## Supplementary Table 1. Isolated-intersection and actuated-platoon controller certification

| Controller | Isolated red-stop $\Delta\mathrm{CO}_2$ (%) | Isolated stops (of 18) | 780 $\mathrm{veh\,h^{-1}}$ platoon $\Delta\mathrm{CO}_2$ (%) | 1,050 $\mathrm{veh\,h^{-1}}$ platoon $\Delta\mathrm{CO}_2$ (%) | 1,050 $\mathrm{veh\,h^{-1}}$ term. headway (s) | Collisions |
|---|---:|---:|---:|---:|---:|---:|
| No control | +0.00% | 8 | +0.00% | +0.00% | 3.60 | 0 |
| SPaT-GLOSA | -8.03% | 3 | -1.44% | +1.10% | 2.97 | 0 |
| GlidePath EAD | -10.37% | 5 | -1.03% | -3.18% | 3.51 | 0 |
| Queue-aware EAD | -7.09% | 4 | -1.36% | -2.08% | 3.24 | 0 |
| Eco-MPC | -9.75% | 3 | +8.66% | +14.13% | 8.17 | 0 |
| DI-GLOSA | -2.86% | 4 | -1.56% | -1.35% | 3.47 | 0 |
| DI-GlidePath | -6.94% | 5 | -2.40% | -2.01% | 3.27 | 0 |
| DI-Queue | -3.67% | 4 | -1.26% | -1.33% | 3.39 | 0 |
| DI-Eco-MPC | -6.92% | 2 | -4.00% | -4.04% | 3.96 | 0 |

## Supplementary Table 2. Complete 32-corridor Berlin actuated panel (1,640 paired runs)

All nine panels completed with zero invalid live or transit telemetry files and maximum XML-versus-live $\mathrm{CO}_2$ reconciliation discrepancy $\le 0.153\%$.

| Controller | Equal-weight mean $\Delta\mathrm{CO}_2$ (kg) | 95% bootstrap CI (kg) | Median of seed medians (kg) | Mean of seed medians (kg) | Max seed-median penalty (kg) | Corridors saving | Corridors $>150$ kg | Wilcoxon $p$ |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| SPaT-GLOSA | -4.73 | [-71.1, +59.5] | +2.80 | -5.32 | +133.9 | 9/32 | 4 | 0.18378 |
| GlidePath EAD | +96.16 | [+2.3, +211.8] | +1.69 | -5.26 | +219.2 | 10/32 | 10 | 0.01653 |
| Queue-aware EAD | +25.64 | [-49.5, +105.8] | +3.58 | +23.37 | +777.1 | 9/32 | 9 | 0.03582 |
| Eco-MPC | +157.92 | [+13.9, +336.2] | +12.44 | +162.69 | +3032.3 | 3/32 | 10 | 0.00019 |
| Pure-red gliding | +63.58 | [-23.0, +167.0] | -0.37 | +35.89 | +1104.0 | 18/32 | 8 | 0.99264 |
| DI-GLOSA | +51.10 | [-66.4, +214.3] | -1.20 | +2.99 | +277.3 | 16/32 | 6 | 0.97793 |
| DI-GlidePath | +7.36 | [-72.4, +86.4] | -1.74 | -2.29 | +17.5 | 19/32 | 5 | 0.41046 |
| DI-Queue | -0.34 | [-51.3, +62.4] | -0.15 | +2.52 | +44.4 | 18/32 | 7 | 0.62473 |
| DI-Eco-MPC | +20.21 | [-45.0, +106.9] | -0.57 | -9.75 | +385.4 | 15/32 | 7 | 0.90326 |

## Supplementary Table 3. Matched actuated versus static-signal counterfactual across 14 inner-Berlin corridors

| Controller | Actuated mean $\Delta\mathrm{CO}_2$ (kg) | Static mean $\Delta\mathrm{CO}_2$ (kg) | Causal actuation DiD (kg) | Median DiD (kg) |
|---|---:|---:|---:|---:|
| SPaT-GLOSA | -1.88 | -10.60 | +8.72 | +2.11 |
| DI-GLOSA | -5.48 | -0.18 | -5.30 | +0.41 |
| GlidePath EAD | +80.64 | +101.21 | -20.56 | +0.01 |
| DI-GlidePath | -5.89 | +0.61 | -6.50 | -0.04 |
| Queue-aware EAD | +24.57 | -8.73 | +33.30 | +2.04 |
| DI-Queue | +2.12 | -12.06 | +14.18 | +0.38 |

## Supplementary Table 4. Full-district Berlin-Mitte and full-city Ingolstadt & Luxembourg multi-pollutant transfer

| City & scenario | Controller | Paired seeds | $\Delta\mathrm{CO}_2$ (kg $\mathrm{h^{-1}}$) | $\Delta\mathrm{CO}_2$ (%) | $\Delta\mathrm{NO}_x$ (%) | $\Delta\mathrm{PM}_{2.5}$ (%) | $\Delta$ peak halting (veh) | $\Delta$ bus delay (veh-s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Berlin-Mitte (District F) | SPaT-GLOSA | 5 | +170.1 | +1.28% | +0.81% | -1.81% | +12.0 | -47.4 |
| Berlin-Mitte (District R) | SPaT-GLOSA | 3 | +153.2 | +1.14% | +0.76% | -1.89% | +7.7 | -154.3 |
| Berlin-Mitte (District F) | GlidePath EAD | 5 | +48.8 | +0.37% | -0.22% | -2.83% | +17.2 | +23.0 |
| Berlin-Mitte (District R) | GlidePath EAD | 3 | +39.8 | +0.30% | -0.32% | -2.90% | +10.0 | +8.0 |
| Berlin-Mitte (District F) | Queue-aware EAD | 5 | +149.5 | +1.13% | +0.56% | -2.18% | +0.4 | +58.5 |
| Berlin-Mitte (District R) | Queue-aware EAD | 3 | +129.8 | +0.97% | +0.37% | -2.36% | +0.7 | -111.9 |
| Berlin-Mitte (District F) | Pure-red gliding | 5 | -106.9 | -0.81% | -1.13% | -1.76% | -4.0 | -25.9 |
| Berlin-Mitte (District R) | Pure-red gliding | 3 | -132.9 | -0.99% | -1.28% | -1.90% | -16.3 | -73.4 |
| Berlin-Mitte (District F) | DI-GLOSA | 5 | -31.2 | -0.23% | -0.39% | -0.66% | +2.0 | +76.2 |
| Berlin-Mitte (District R) | DI-GLOSA | 3 | -50.9 | -0.38% | -0.37% | -0.68% | -2.7 | -3.3 |
| Berlin-Mitte (District F) | DI-GlidePath | 5 | -44.6 | -0.34% | -0.48% | -0.79% | +2.4 | -49.1 |
| Berlin-Mitte (District R) | DI-GlidePath | 3 | -59.9 | -0.45% | -0.45% | -0.84% | +1.3 | -91.8 |
| Berlin-Mitte (District F) | DI-Queue | 5 | -23.5 | -0.18% | -0.36% | -0.74% | -6.8 | +40.3 |
| Berlin-Mitte (District R) | DI-Queue | 3 | -44.2 | -0.33% | -0.44% | -0.84% | -11.0 | -39.4 |
| Ingolstadt (InTAS) (City F) | SPaT-GLOSA | 3 | -61.5 | -0.24% | -0.06% | -0.19% | +8.3 | -852.3 |
| Ingolstadt (InTAS) (City R) | SPaT-GLOSA | 3 | +104.9 | +0.42% | +0.27% | -0.09% | +28.3 | +1971.3 |
| Ingolstadt (InTAS) (City F) | GlidePath EAD | 3 | -74.9 | -0.29% | -0.39% | -0.89% | +52.3 | -1514.6 |
| Ingolstadt (InTAS) (City R) | GlidePath EAD | 3 | -20.5 | -0.08% | -0.16% | -0.82% | +66.0 | +772.0 |
| Ingolstadt (InTAS) (City F) | Queue-aware EAD | 3 | +32.3 | +0.13% | +0.18% | -0.22% | -12.3 | -565.2 |
| Ingolstadt (InTAS) (City R) | Queue-aware EAD | 3 | +101.7 | +0.41% | +0.14% | -0.19% | +24.7 | +2310.9 |
| Ingolstadt (InTAS) (City F) | Pure-red gliding | 3 | -28.3 | -0.11% | -0.23% | -0.03% | +32.7 | -783.1 |
| Ingolstadt (InTAS) (City R) | Pure-red gliding | 3 | -120.6 | -0.48% | -0.38% | -0.41% | +24.7 | -45.4 |
| Ingolstadt (InTAS) (City F) | DI-GLOSA | 3 | +40.4 | +0.16% | -0.14% | -0.05% | +20.3 | -373.1 |
| Ingolstadt (InTAS) (City R) | DI-GLOSA | 3 | +39.2 | +0.16% | +0.10% | -0.00% | +33.7 | +1740.5 |
| Ingolstadt (InTAS) (City F) | DI-GlidePath | 3 | -25.5 | -0.10% | -0.18% | +0.01% | -8.7 | -894.4 |
| Ingolstadt (InTAS) (City R) | DI-GlidePath | 3 | -135.8 | -0.54% | -0.54% | -0.40% | +35.3 | +1517.8 |
| Ingolstadt (InTAS) (City F) | DI-Queue | 3 | -232.1 | -0.93% | -0.87% | -0.37% | -39.3 | -1805.7 |
| Ingolstadt (InTAS) (City R) | DI-Queue | 3 | +23.4 | +0.09% | +0.02% | -0.16% | +33.7 | +1665.2 |
| Luxembourg (LuST) (actuated F) | SPaT-GLOSA | 3 | -200.3 | -0.41% | -0.53% | +0.61% | -489.0 | -290.0 |
| Luxembourg (LuST) (actuated R) | SPaT-GLOSA | 3 | -86.9 | -0.18% | -0.33% | -0.03% | -3.7 | +233.1 |
| Luxembourg (LuST) (static F) | SPaT-GLOSA | 3 | +64.5 | +0.14% | -0.05% | -0.48% | +200.7 | +582.9 |
| Luxembourg (LuST) (static R) | SPaT-GLOSA | 3 | +66.7 | +0.14% | +0.23% | -0.02% | +12.0 | +1732.2 |
| Luxembourg (LuST) (actuated F) | GlidePath EAD | 3 | -478.1 | -0.99% | -1.19% | -0.44% | -303.0 | +1857.3 |
| Luxembourg (LuST) (actuated R) | GlidePath EAD | 3 | +139.2 | +0.28% | +0.28% | -0.35% | +39.3 | +3750.3 |
| Luxembourg (LuST) (static F) | GlidePath EAD | 3 | +132.9 | +0.28% | +0.17% | -1.77% | +442.3 | +1802.1 |
| Luxembourg (LuST) (static R) | GlidePath EAD | 3 | +3.5 | +0.01% | +0.04% | -0.41% | -6.7 | +4479.0 |
| Luxembourg (LuST) (actuated F) | Queue-aware EAD | 3 | +466.4 | +0.97% | +0.78% | -0.64% | +55.0 | +1269.8 |
| Luxembourg (LuST) (actuated R) | Queue-aware EAD | 3 | +76.5 | +0.16% | -0.26% | -0.32% | -78.3 | +142.2 |
| Luxembourg (LuST) (static F) | Queue-aware EAD | 3 | +120.4 | +0.25% | -0.07% | -0.67% | +268.3 | +2016.2 |
| Luxembourg (LuST) (static R) | Queue-aware EAD | 3 | +268.3 | +0.55% | +0.41% | -0.10% | -3.7 | +2298.1 |
| Luxembourg (LuST) (actuated F) | Pure-red gliding | 3 | +311.8 | +0.65% | +0.52% | -0.14% | -46.7 | +1029.9 |
| Luxembourg (LuST) (actuated R) | Pure-red gliding | 3 | -206.2 | -0.42% | -0.57% | -0.44% | +44.0 | +567.3 |
| Luxembourg (LuST) (static F) | Pure-red gliding | 3 | +38.1 | +0.09% | +0.05% | -0.22% | +110.0 | +1152.0 |
| Luxembourg (LuST) (static R) | Pure-red gliding | 3 | -95.2 | -0.20% | -0.32% | -0.47% | +38.0 | +1212.8 |
| Luxembourg (LuST) (actuated F) | DI-GLOSA | 3 | -202.9 | -0.42% | -0.70% | +0.17% | -233.7 | -141.7 |
| Luxembourg (LuST) (actuated R) | DI-GLOSA | 3 | -160.0 | -0.33% | -0.27% | -0.18% | +9.3 | +174.0 |
| Luxembourg (LuST) (static F) | DI-GLOSA | 3 | -389.4 | -0.81% | -0.56% | -0.28% | -88.3 | -576.8 |
| Luxembourg (LuST) (static R) | DI-GLOSA | 3 | -117.7 | -0.24% | -0.32% | +0.09% | -99.0 | +294.5 |
| Luxembourg (LuST) (actuated F) | DI-GlidePath | 3 | +0.3 | +0.00% | +0.08% | -0.99% | +93.0 | +1720.0 |
| Luxembourg (LuST) (actuated R) | DI-GlidePath | 3 | -299.7 | -0.61% | -0.41% | -0.35% | -95.3 | +400.7 |
| Luxembourg (LuST) (static F) | DI-GlidePath | 3 | -29.6 | -0.06% | -0.25% | -0.85% | +161.3 | +1152.7 |
| Luxembourg (LuST) (static R) | DI-GlidePath | 3 | -256.7 | -0.53% | -0.67% | -0.84% | -14.0 | +893.3 |
| Luxembourg (LuST) (actuated F) | DI-Queue | 3 | -415.7 | -0.86% | -0.94% | +0.25% | -217.7 | +109.4 |
| Luxembourg (LuST) (actuated R) | DI-Queue | 3 | -139.3 | -0.28% | -0.27% | -0.31% | -120.0 | -1044.4 |
| Luxembourg (LuST) (static F) | DI-Queue | 3 | -85.4 | -0.17% | -0.26% | -0.53% | +113.7 | +1009.3 |
| Luxembourg (LuST) (static R) | DI-Queue | 3 | -11.3 | -0.02% | -0.01% | -0.26% | -108.0 | +839.7 |

## Supplementary Table 5. Berlin-Mitte full-district penetration and human compliance stress tests

### Penetration curves (10% to 100% equipped passenger vehicles)

| Controller | 10% $\Delta\mathrm{CO}_2$ | 50% $\Delta\mathrm{CO}_2$ | 90% $\Delta\mathrm{CO}_2$ | 100% $\Delta\mathrm{CO}_2$ |
|---|---:|---:|---:|---:|
| SPaT-GLOSA | +0.14% (+18.6 kg) | +0.62% (+82.6 kg) | +1.17% (+155.2 kg) | +1.28% (+170.1 kg) |
| GlidePath EAD | -0.00% (-0.3 kg) | +0.14% (+18.0 kg) | +0.35% (+46.5 kg) | +0.37% (+48.8 kg) |
| DI-GLOSA | -0.04% (-4.7 kg) | -0.15% (-20.0 kg) | -0.33% (-43.9 kg) | -0.23% (-31.2 kg) |
| DI-GlidePath | -0.11% (-14.7 kg) | -0.19% (-25.1 kg) | -0.29% (-38.2 kg) | -0.34% (-44.6 kg) |

### Human execution imperfections (Berlin-Mitte full district)

| Condition | SPaT-GLOSA $\Delta\mathrm{CO}_2$ | GlidePath EAD $\Delta\mathrm{CO}_2$ | DI-GLOSA $\Delta\mathrm{CO}_2$ | DI-GlidePath $\Delta\mathrm{CO}_2$ |
|---|---:|---:|---:|---:|
| 50% voluntary compliance | +0.73% (+96.5 kg, n=3) | +0.15% (+20.1 kg, n=3) | -0.15% (-20.4 kg, n=3) | -0.21% (-28.3 kg, n=3) |
| 75% voluntary compliance | +0.97% (+128.9 kg, n=3) | +0.26% (+34.5 kg, n=3) | -0.19% (-25.5 kg, n=3) | -0.28% (-37.6 kg, n=3) |
| 1-s driver reaction lag | +0.66% (+87.4 kg, n=3) | +3.90% (+517.4 kg, n=3) | -0.02% (-3.1 kg, n=3) | -0.00% (-0.5 kg, n=3) |
| 2-s driver reaction lag | +0.49% (+65.6 kg, n=3) | +5.51% (+729.7 kg, n=3) | -0.06% (-8.5 kg, n=3) | +0.01% (+0.9 kg, n=3) |
| 0.5 $\mathrm{m\,s^{-1}}$ speed-tracking noise | +2.21% (+292.5 kg, n=3) | +2.15% (+284.2 kg, n=3) | -0.09% (-12.5 kg, n=3) | -0.15% (-19.5 kg, n=3) |
| 1.0 $\mathrm{m\,s^{-1}}$ speed-tracking noise | +3.79% (+501.8 kg, n=3) | +6.45% (+855.0 kg, n=3) | +0.33% (+43.5 kg, n=3) | +0.32% (+42.4 kg, n=3) |
| Combined realistic human profile | +1.29% (+170.9 kg, n=3) | +4.34% (+575.0 kg, n=3) | +0.14% (+18.7 kg, n=3) | +0.12% (+15.6 kg, n=3) |

## Supplementary Table 6. Dimensionless criticality law, Shapley attribution and zero-shot cross-city audit

| Evaluation split | $n$ | MAE Zero | MAE $M_{\mathrm{cap}}$ | MAE Law | AUROC ($M_{\mathrm{cap}}$ / Law) | Spearman $r$ ($p$) |
|------------------------------------------|---:|---:|---:|---:|---:|---:|
| Berlin development fit | 13 | 4.104 | 3.869 | 3.881 | 0.7381 / 0.619 | +0.494 (0.0858) |
| Berlin blind holdout | 19 | 2.207 | 1.879 | 1.714 | 0.8222 / 0.8333 | +0.560 (0.0127) |
| External InTAS + LuST (zero-shot from dev) | 28 | 0.344 | 1.648 | 1.085 | 0.9259 / 0.0 | -0.525 (0.0041) |
| External InTAS + LuST (zero-shot from Berlin-32) | 28 | 0.344 | 1.648 | 1.394 | 0.9259 / 0.0 | -0.602 (0.0007) |

**Forensic note on single-corridor cross-city signal-to-noise limits:** In the 48.5 $\mathrm{t\,h^{-1}}$ full-city Luxembourg network, individual corridors represent roughly 0.18% of baseline city emissions (~89 $\mathrm{kg\,h^{-1}}$), whereas seed-to-seed uncontrolled baseline chaos spans 48,025 to 48,508 $\mathrm{kg\,h^{-1}}$ (actuated) and 47,550 to 47,994 $\mathrm{kg\,h^{-1}}$ (static). Consequently, macro-regime weakest-link saturation ($M_{\mathrm{cap}}$) cleanly separates Ingolstadt from Luxembourg zero-shot (AUROC = 0.836 for $\Delta\mathrm{CO}_2 > 0$, Spearman $r = +0.613, p = 0.00053$), while uncalibrated five-channel corridor point forecasts encounter cross-city topological domain shift and baseline variance dominance—directly motivating city-independent local DI-Eco deployment.

## Supplementary Table 7. Three-regime empirical transfer factors and converged 10% Open Berlin MATSim equilibrium

### Microscopic-to-metropolitan discharge-rate and kinematic transfer factors

| Controller | Regime I $f_c$ ($n=11$) | Regime II $f_c$ ($n=8$) | Regime III $f_c$ ($n=13$) | Regime III kinematic micro-multiplier |
|---|---:|---:|---:|---:|
| SPaT-GLOSA | 1.0100 | 1.0056 | 0.9949 | 1.0117 |
| GlidePath EAD | 1.0126 | 1.0069 | 0.9757 | 1.0027 |
| Queue-aware EAD | 1.0072 | 1.0018 | 0.9734 | 0.9997 |
| Pure-red gliding | 1.0060 | 1.0056 | 0.9682 | 0.9752 |
| DI-GLOSA | 1.0003 | 0.9998 | 0.9944 | 0.9937 |
| DI-GlidePath | 0.9987 | 0.9975 | 0.9999 | 0.9883 |
| DI-Queue | 0.9975 | 0.9983 | 0.9917 | 0.9939 |

### Converged 10% Open Berlin MATSim equilibrium (all 18 treated arms across F, R, A)

All 18 treated metropolitan arms (6 strategies $\times$ 3 behavioural regimes: fixed demand F, dynamic rerouting R and full multimodal adaptation A) strictly satisfy the outer fixed-point convergence criterion ($r_{\mathrm{fp}} < 0.01$; achieved range $0.00172$–$0.00821$). To eliminate event-queue tie-breaking offsets induced solely by toggling MATSim's `TimeVariantNetwork` flag, every treatment arm is evaluated against its exact code-path-matched identity baseline (`scaleFactor = 1.00000` across all arterial links; F: $1,273.80\,\mathrm{t\,h^{-1}}$ peak / $17,991.25\,\mathrm{t\,day^{-1}}$; R: $1,285.50\,\mathrm{t\,h^{-1}}$ / $18,134.66\,\mathrm{t\,day^{-1}}$; A: $1,266.36\,\mathrm{t\,h^{-1}}$ / $17,735.86\,\mathrm{t\,day^{-1}}$).

| Regime | Controller | Final $r_{\mathrm{fp}}$ | Iters | Peak macro ($\mathrm{t\,h^{-1}}$) | Peak micro ($\mathrm{t\,h^{-1}}$) | Peak coupled ($\mathrm{t\,h^{-1}}$) | 24-h coupled ($\mathrm{t\,day^{-1}}$) | $\Delta$ car / PT legs |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| F | SPaT-GLOSA | 0.00734 | 1 | +0.883 | +8.708 | +9.591 | +36.33 | +0 / +0 |
| F | GlidePath EAD | 0.00400 | 1 | +2.838 | +2.113 | +4.951 | +51.28 | +0 / +0 |
| F | Queue-aware EAD | 0.00364 | 1 | +2.897 | +7.081 | +9.978 | +54.56 | +0 / +0 |
| F | DI-GLOSA | 0.00766 | 1 | +0.582 | -2.055 | -1.473 | +10.38 | +0 / +0 |
| F | DI-GlidePath | 0.00821 | 1 | -0.012 | -3.781 | -3.793 | -11.79 | +0 / +0 |
| F | DI-Queue | 0.00698 | 1 | +0.753 | -1.431 | -0.678 | +22.72 | +0 / +0 |
| R | SPaT-GLOSA | 0.00290 | 1 | +1.115 | +9.047 | +10.162 | +58.67 | -5 / -14 |
| R | GlidePath EAD | 0.00738 | 1 | +0.371 | +2.169 | +2.540 | +17.69 | -1 / -13 |
| R | Queue-aware EAD | 0.00787 | 1 | +1.199 | +7.689 | +8.888 | +27.33 | -5 / -28 |
| R | DI-GLOSA | 0.00372 | 1 | +1.551 | -1.943 | -0.392 | +3.51 | -2 / +24 |
| R | DI-GlidePath | 0.00366 | 1 | +1.261 | -3.733 | -2.472 | +36.67 | -2 / +33 |
| R | DI-Queue | 0.00478 | 1 | +2.046 | -1.339 | +0.707 | +53.22 | -3 / -5 |
| A | SPaT-GLOSA | 0.00720 | 1 | +4.724 | +8.739 | +13.463 | +32.24 | +474 / -913 |
| A | GlidePath EAD | 0.00494 | 1 | +2.583 | +2.106 | +4.689 | -4.44 | +718 / -703 |
| A | Queue-aware EAD | 0.00172 | 1 | -4.865 | +7.332 | +2.467 | -10.89 | -378 / -678 |
| A | DI-GLOSA | 0.00696 | 2 | +4.735 | -1.945 | +2.790 | +12.34 | +508 / -301 |
| A | DI-GlidePath | 0.00687 | 1 | -2.446 | -3.578 | -6.024 | -26.55 | +476 / -820 |
| A | DI-Queue | 0.00624 | 1 | -5.457 | -1.293 | -6.750 | -42.36 | +417 / -762 |

## Supplementary Table 8. Three-city 2025–2050 passenger electrification pathways (0% to 100% BEV)

| City | Year (BEV share) | Controller | Tailpipe $\Delta\mathrm{CO}_2$ (%) | EV traction $\Delta$ kWh (%) | $\Delta\mathrm{NO}_x$ (%) | $\Delta\mathrm{PM}_{2.5}$ (%) |
|---|---|---|---:|---:|---:|---:|
| Berlin-Mitte | 2030 (25%) | SPaT-GLOSA | +1.22% | +0.66% | +0.66% | -1.41% |
| Berlin-Mitte | 2030 (25%) | GlidePath EAD | +0.34% | +0.37% | -0.27% | -2.19% |
| Berlin-Mitte | 2030 (25%) | DI-GLOSA | -0.23% | -0.24% | -0.37% | -0.51% |
| Berlin-Mitte | 2030 (25%) | DI-GlidePath | -0.34% | -0.18% | -0.53% | -0.64% |
| Berlin-Mitte | 2035 (50%) | SPaT-GLOSA | +1.14% | +0.64% | +0.91% | -0.97% |
| Berlin-Mitte | 2035 (50%) | GlidePath EAD | +0.34% | +0.32% | -0.02% | -1.46% |
| Berlin-Mitte | 2035 (50%) | DI-GLOSA | -0.22% | -0.22% | -0.14% | -0.34% |
| Berlin-Mitte | 2035 (50%) | DI-GlidePath | -0.33% | -0.19% | -0.30% | -0.40% |
| Berlin-Mitte | 2040 (75%) | SPaT-GLOSA | +0.95% | +0.64% | +0.67% | -0.58% |
| Berlin-Mitte | 2040 (75%) | GlidePath EAD | +0.21% | +0.34% | -0.39% | -0.81% |
| Berlin-Mitte | 2040 (75%) | DI-GLOSA | -0.32% | -0.18% | -0.24% | -0.21% |
| Berlin-Mitte | 2040 (75%) | DI-GlidePath | -0.42% | -0.16% | -0.54% | -0.23% |
| Berlin-Mitte | 2050 (100% BEV) | SPaT-GLOSA | -0.29% | +0.64% | -0.24% | -0.15% |
| Berlin-Mitte | 2050 (100% BEV) | GlidePath EAD | -0.38% | +0.34% | -0.31% | -0.12% |
| Berlin-Mitte | 2050 (100% BEV) | DI-GLOSA | -0.31% | -0.19% | -0.18% | -0.05% |
| Berlin-Mitte | 2050 (100% BEV) | DI-GlidePath | -0.38% | -0.19% | -0.33% | -0.05% |
| Ingolstadt | 2030 (25%) | SPaT-GLOSA | -0.32% | +0.10% | -1.24% | -0.19% |
| Ingolstadt | 2030 (25%) | GlidePath EAD | -0.38% | +0.23% | -0.72% | -0.81% |
| Ingolstadt | 2030 (25%) | DI-GLOSA | +0.19% | +0.03% | -0.38% | +0.03% |
| Ingolstadt | 2030 (25%) | DI-GlidePath | -0.07% | -0.14% | -0.78% | +0.05% |
| Ingolstadt | 2035 (50%) | SPaT-GLOSA | -0.15% | -0.22% | -0.16% | -0.08% |
| Ingolstadt | 2035 (50%) | GlidePath EAD | -0.33% | -0.04% | -0.04% | -0.79% |
| Ingolstadt | 2035 (50%) | DI-GLOSA | +0.26% | +0.08% | +0.73% | +0.00% |
| Ingolstadt | 2035 (50%) | DI-GlidePath | +0.17% | -0.26% | +0.37% | +0.14% |
| Ingolstadt | 2040 (75%) | SPaT-GLOSA | -0.12% | -0.16% | -0.13% | +0.03% |
| Ingolstadt | 2040 (75%) | GlidePath EAD | -0.60% | +0.06% | -1.25% | -0.73% |
| Ingolstadt | 2040 (75%) | DI-GLOSA | +0.24% | +0.19% | -0.90% | +0.05% |
| Ingolstadt | 2040 (75%) | DI-GlidePath | +0.15% | -0.04% | -0.74% | +0.18% |
| Ingolstadt | 2050 (100% BEV) | SPaT-GLOSA | +1.02% | -0.15% | +0.24% | +0.03% |
| Ingolstadt | 2050 (100% BEV) | GlidePath EAD | -1.05% | -0.04% | -1.48% | -0.66% |
| Ingolstadt | 2050 (100% BEV) | DI-GLOSA | +1.44% | +0.14% | +0.78% | +0.06% |
| Ingolstadt | 2050 (100% BEV) | DI-GlidePath | +1.02% | +0.01% | +0.17% | +0.30% |
| Luxembourg | 2030 (25%) | SPaT-GLOSA | +0.82% | +0.59% | +0.43% | -1.76% |
| Luxembourg | 2030 (25%) | GlidePath EAD | -1.13% | -0.92% | -1.31% | -1.03% |
| Luxembourg | 2030 (25%) | DI-GLOSA | -0.33% | -0.59% | -0.80% | -0.76% |
| Luxembourg | 2030 (25%) | DI-GlidePath | +0.08% | -0.09% | -0.03% | -1.67% |
| Luxembourg | 2035 (50%) | SPaT-GLOSA | -0.44% | -0.23% | -0.39% | -0.26% |
| Luxembourg | 2035 (50%) | GlidePath EAD | -2.21% | -1.37% | -2.35% | -0.20% |
| Luxembourg | 2035 (50%) | DI-GLOSA | -1.45% | -0.91% | -1.27% | +0.73% |
| Luxembourg | 2035 (50%) | DI-GlidePath | -1.37% | -0.50% | -1.24% | +0.18% |
| Luxembourg | 2040 (75%) | SPaT-GLOSA | -0.53% | +0.04% | -0.57% | -0.56% |
| Luxembourg | 2040 (75%) | GlidePath EAD | -0.85% | -0.36% | -0.90% | -0.22% |
| Luxembourg | 2040 (75%) | DI-GLOSA | +0.07% | +0.14% | -0.21% | -1.43% |
| Luxembourg | 2040 (75%) | DI-GlidePath | -0.83% | -0.31% | -0.56% | +0.56% |
| Luxembourg | 2050 (100% BEV) | SPaT-GLOSA | +0.29% | -0.87% | -0.83% | +1.48% |
| Luxembourg | 2050 (100% BEV) | GlidePath EAD | +0.15% | -1.88% | -0.52% | +1.21% |
| Luxembourg | 2050 (100% BEV) | DI-GLOSA | +0.35% | -1.69% | -0.95% | +2.02% |
| Luxembourg | 2050 (100% BEV) | DI-GlidePath | -0.43% | -0.22% | +0.12% | -0.10% |
