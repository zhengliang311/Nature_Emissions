# Programmatic Exact Tables for Paper 1 V3 (Zero Hand-Transcription)

## Table W1.1: Sentinel `berlin_mitte_c01` (n = 20 paired seeds, 100 runs)
| Strategy | Strict col (`we≥50`) | CP 95% CI | Comp col | McNemar *p* | Mean ± SD ΔE_whole (kg) | Median [IQR] (kg) | Uncol. mean (n) | Mean ΔE_micro (kg) | ΔG (s) | ΔL4 (s) | Δh (s) |
|---|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| `no_eco` | 1/20 (5%) | [0.001, 0.249] | 1/20 | — | +0.00 ± 0.0 | +0.00 [+0.0, +0.0] | +0.00 (19) | +0.00 | +0.00 | +0.00 | +0.000 |
| `eco_ead` | 15/20 (75%) | [0.509, 0.913] | 16/20 | 0.00012207 | +1725.87 ± 1291.0 | +2181.84 [+233.2, +3040.8] | +43.19 (4) | -63.00 | -2.08 | -0.37 | -0.011 |
| `eco_2ch_only` | 0/20 (0%) | [0.000, 0.168] | 0/20 | 1 | -41.25 ± 184.8 | +0.64 [-1.1, +2.3] | +0.04 (19) | +7.33 | -0.86 | +0.04 | +0.015 |
| `eco_2ch_pure_red` | 0/20 (0%) | [0.000, 0.168] | 0/20 | 1 | -37.74 ± 190.3 | -2.40 [-6.7, +0.1] | +4.15 (19) | +3.85 | +0.43 | +0.07 | +0.019 |
| `eco_3ch_protected` | 1/20 (5%) | [0.001, 0.249] | 1/20 | 1 | -24.43 ± 206.6 | -2.32 [-5.3, +0.6] | -2.84 (18) | +0.98 | -0.58 | +0.13 | +0.001 |

## Table T_BLIND13: Combined n = 13 Independent Blind Berlin Corridors (65 paired seeds/arm)
| Corridor | Panel | max ρ₀ | base col | `eco_ead` mean (med) [col_s/c] | `pure_red` mean (med) [col_s] | `eco_3ch` mean (med) [col_s] | `I = ead − 3ch` mean (med) |
|---|---|---:|---:|---:|---:|---:|---:|
| `berlin_sat_c02` | Lock 2.0 | 1.437 | 0/5 | +57.82 (+8.04) [1/1] | +166.09 (+9.08) [1] | -3.79 (-6.13) [0] | +61.61 (+1.37) |
| `berlin_sat_c04` | Lock 2.0 | 0.783 | 5/5 | +1086.36 (+382.79) [5/5] | +604.30 (+449.75) [5] | +588.17 (+79.46) [5] | +498.18 (+221.49) |
| `berlin_sat_c06` | Lock 2.0 | 0.742 | 1/5 | -62.27 (+14.08) [0/0] | +714.28 (+407.83) [3] | -81.40 (-2.80) [0] | +19.12 (+16.88) |
| `berlin_sat_c08` | Lock 2.0 | 0.689 | 1/5 | -473.53 (+8.56) [0/1] | -214.33 (-4.33) [1] | -603.43 (-7.04) [0] | +129.91 (+11.15) |
| `berlin_sat_c10` | Lock 2.0 | 0.682 | 0/5 | +15.88 (+15.49) [0/0] | -2.83 (-3.63) [0] | -1.35 (+0.74) [0] | +17.23 (+14.36) |
| `berlin_sat_c12` | Lock 2.0 | 0.644 | 0/5 | +16.05 (+14.88) [0/0] | -5.99 (-5.57) [0] | -0.39 (+1.14) [0] | +16.44 (+17.22) |
| `berlin_mitte_c02` | Lock 1.0 | 0.484 | 0/5 | +11.61 (+12.55) [0/0] | +161.94 (-0.21) [1] | +0.06 (-0.19) [0] | +11.55 (+12.68) |
| `berlin_mitte_c04` | Lock 1.0 | 0.305 | 0/5 | +8.18 (+6.87) [0/0] | -2.03 (-2.69) [0] | -3.17 (-3.51) [0] | +11.35 (+12.48) |
| `berlin_mitte_c06` | Lock 1.0 | 0.287 | 0/5 | -1.27 (-0.82) [0/0] | -5.07 (-4.46) [0] | -1.85 (-1.56) [0] | +0.58 (+0.03) |
| `berlin_mitte_c08` | Lock 1.0 | 0.245 | 0/5 | +22.46 (+24.75) [0/0] | -7.74 (-9.40) [0] | -5.17 (-4.14) [0] | +27.63 (+28.34) |
| `berlin_mitte_c10` | Lock 1.0 | 0.201 | 0/5 | +10.16 (+9.89) [0/0] | -3.60 (-3.03) [0] | -0.29 (+0.29) [0] | +10.45 (+11.36) |
| `berlin_mitte_c12` | Lock 1.0 | 0.175 | 0/5 | +12.59 (+13.44) [0/0] | -1.70 (-1.51) [0] | +0.17 (-0.92) [0] | +12.41 (+12.49) |
| `berlin_mitte_c14` | Lock 1.0 | 0.141 | 0/5 | +11.40 (+12.30) [0/0] | -2.15 (-2.46) [0] | -0.01 (-0.16) [0] | +11.41 (+13.08) |

## Table T_3FAM: Three Controller Families Across Panels
| Panel | Strategy | n_corr | Strict col | Comp col | Corr. mean ΔE (kg) | Corr. med ΔE (kg) | Save (mean) | Wilcoxon p2 (corr) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Mitte subcrit13 (n=5) | `eco_ead` | 13 | 0/65 | 0/65 | +10.62 | +10.07 | 1/13 | 0.00073242 |
| Mitte subcrit13 (n=5) | `eco_2ch_only` | 13 | 1/65 | 1/65 | +17.38 | +5.01 | 2/13 | 0.00610352 |
| Mitte subcrit13 (n=5) | `eco_2ch_pure_red` | 13 | 1/65 | 1/65 | +10.61 | -1.51 | 10/13 | 0.16772461 |
| Mitte subcrit13 (n=5) | `eco_3ch_protected` | 13 | 0/65 | 0/65 | -0.42 | -0.09 | 6/13 | 0.94604492 |
| Mitte Blind7 (n=5) | `eco_ead` | 7 | 0/35 | 0/35 | +10.73 | +12.30 | 1/7 | 0.03125 |
| Mitte Blind7 (n=5) | `eco_2ch_only` | 7 | 1/35 | 1/35 | +26.93 | +3.85 | 1/7 | 0.109375 |
| Mitte Blind7 (n=5) | `eco_2ch_pure_red` | 7 | 1/35 | 1/35 | +19.95 | -2.69 | 6/7 | 0.296875 |
| Mitte Blind7 (n=5) | `eco_3ch_protected` | 7 | 0/35 | 0/35 | -1.47 | -0.92 | 5/7 | 0.15625 |
| Mitte subcrit13 GLOSA (n=5) | `eco_glosa_opt` | 13 | 0/65 | 0/65 | +10.19 | +7.68 | 1/13 | 0.00048828 |
| Mitte subcrit13 GLOSA (n=5) | `eco_glosa_75_unprot` | 13 | 1/65 | 1/65 | +10.66 | +1.48 | 3/13 | 0.01342773 |
| Mitte subcrit13 GLOSA (n=5) | `eco_glosa_opt_3ch` | 13 | 0/65 | 0/65 | -0.41 | -0.31 | 8/13 | 0.49731445 |
| Mitte subcrit13 EcoMPC (n=3) | `eco_mpc_kamal` | 13 | 29/39 | 37/39 | +1696.05 | +1182.64 | 0/13 | 0.00024414 |
| Mitte subcrit13 EcoMPC (n=3) | `eco_mpc_kamal_green` | 13 | 1/39 | 1/39 | +5.28 | -8.82 | 12/13 | 0.02148438 |
| Mitte subcrit13 EcoMPC (n=3) | `eco_mpc_kamal_3ch` | 13 | 0/39 | 0/39 | -2.38 | -2.83 | 11/13 | 0.01049805 |
| Outer SatDev all-6 (n=5) | `eco_ead` | 6 | 8/30 | 9/30 | +82.71 | +11.77 | 1/6 | 0.21875 |
| Outer SatDev all-6 (n=5) | `eco_2ch_pure_red` | 6 | 4/30 | 4/30 | -73.86 | -1.73 | 3/6 | 1.0 |
| Outer SatDev all-6 (n=5) | `eco_3ch_protected` | 6 | 5/30 | 5/30 | +146.44 | -0.02 | 3/6 | 0.6875 |
| Outer SatDev all-6 (n=5) | `eco_glosa_opt` | 6 | 5/30 | 6/30 | +54.38 | +19.79 | 2/6 | 0.84375 |
| Outer SatDev all-6 (n=5) | `eco_glosa_opt_3ch` | 6 | 4/30 | 4/30 | -41.73 | -2.47 | 5/6 | 0.3125 |
| Outer SatDev clean-5 (n=5) | `eco_ead` | 5 | 3/25 | 4/25 | +126.31 | +15.78 | 0/5 | 0.0625 |
| Outer SatDev clean-5 (n=5) | `eco_2ch_pure_red` | 5 | 1/25 | 1/25 | +46.09 | -1.28 | 2/5 | 0.625 |
| Outer SatDev clean-5 (n=5) | `eco_3ch_protected` | 5 | 2/25 | 2/25 | +265.36 | -4.30 | 2/5 | 0.4375 |
| Outer SatDev clean-5 (n=5) | `eco_glosa_opt` | 5 | 2/25 | 2/25 | +179.27 | +19.21 | 1/5 | 0.4375 |
| Outer SatDev clean-5 (n=5) | `eco_glosa_opt_3ch` | 5 | 1/25 | 1/25 | +32.53 | -0.61 | 4/5 | 0.625 |
| Outer SatDev EcoMPC all-6 (n=3) | `eco_mpc_kamal` | 6 | 17/18 | 18/18 | +3552.56 | +3483.05 | 0/6 | 0.03125 |
| Outer SatDev EcoMPC all-6 (n=3) | `eco_mpc_kamal_green` | 6 | 2/18 | 2/18 | -50.02 | -2.74 | 4/6 | 0.4375 |
| Outer SatDev EcoMPC all-6 (n=3) | `eco_mpc_kamal_3ch` | 6 | 3/18 | 3/18 | -60.52 | -1.22 | 3/6 | 0.84375 |
| Outer SatHoldout* all-6 (n=5) | `eco_ead` | 6 | 6/30 | 7/30 | +106.72 | +14.48 | 2/6 | 0.84375 |
| Outer SatHoldout* all-6 (n=5) | `eco_2ch_pure_red` | 6 | 10/30 | 10/30 | +210.25 | +2.73 | 3/6 | 0.5625 |
| Outer SatHoldout* all-6 (n=5) | `eco_3ch_protected` | 6 | 5/30 | 5/30 | -17.03 | -1.03 | 5/6 | 0.3125 |
| Outer SatHoldout* all-6 (n=5) | `eco_glosa_opt` | 6 | 6/30 | 8/30 | +85.09 | +15.59 | 1/6 | 0.3125 |
| Outer SatHoldout* all-6 (n=5) | `eco_glosa_opt_3ch` | 6 | 7/30 | 8/30 | +100.58 | +0.46 | 2/6 | 0.4375 |
| Outer SatHoldout* clean-5 (n=5) | `eco_ead` | 5 | 1/25 | 2/25 | -89.21 | +14.08 | 2/5 | 0.8125 |
| Outer SatHoldout* clean-5 (n=5) | `eco_2ch_pure_red` | 5 | 5/25 | 5/25 | +131.44 | -3.63 | 3/5 | 1.0 |
| Outer SatHoldout* clean-5 (n=5) | `eco_3ch_protected` | 5 | 0/25 | 0/25 | -138.07 | -2.80 | 5/5 | 0.0625 |
| Outer SatHoldout* clean-5 (n=5) | `eco_glosa_opt` | 5 | 1/25 | 3/25 | -4.48 | +13.70 | 1/5 | 0.625 |
| Outer SatHoldout* clean-5 (n=5) | `eco_glosa_opt_3ch` | 5 | 2/25 | 3/25 | -48.50 | -0.75 | 2/5 | 0.8125 |
| Outer SatHoldout* EcoMPC all-6 (n=3) | `eco_mpc_kamal` | 6 | 12/18 | 17/18 | +2192.94 | +2269.95 | 0/6 | 0.03125 |
| Outer SatHoldout* EcoMPC all-6 (n=3) | `eco_mpc_kamal_green` | 6 | 4/18 | 4/18 | +25.31 | -10.54 | 5/6 | 0.4375 |
| Outer SatHoldout* EcoMPC all-6 (n=3) | `eco_mpc_kamal_3ch` | 6 | 5/18 | 5/18 | +171.08 | -1.58 | 3/6 | 1.0 |
| Outer SatHoldout* EcoMPC clean-5 (n=3) | `eco_mpc_kamal` | 5 | 9/15 | 14/15 | +2129.32 | +1732.07 | 0/5 | 0.0625 |
| Outer SatHoldout* EcoMPC clean-5 (n=3) | `eco_mpc_kamal_green` | 5 | 1/15 | 1/15 | -50.65 | -11.12 | 5/5 | 0.0625 |
| Outer SatHoldout* EcoMPC clean-5 (n=3) | `eco_mpc_kamal_3ch` | 5 | 2/15 | 2/15 | -80.96 | -6.60 | 3/5 | 0.4375 |

## Table T_W41B: Cross-City Multi-Seed Equilibrium & Eq.(2) Slopes (208 MATSim runs)
| Panel | n | pt_asc / car_asc | Slope F (t/ℓ ± SD) | Slope R (t/ℓ ± SD) | R absorb (%) | Slope A (t/ℓ ± SD) | A @ ℓ=0.25 (t ± SD) | F @ ℓ=0.45 (t ± SD) | R @ ℓ=0.45 (t ± SD) |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| `leipzig__default_asc` | 5 | -0.3 / -0.5 | +89.3 ± 7.0 | +20.1 ± 40.8 | 77.5% | -21.9 ± 114.4 | -27.7 ± 14.1 | +46.0 ± 5.4 | +11.4 ± 12.8 |
| `los_angeles__default_asc` | 5 | -3.0 / 0.5 | +889.6 ± 87.2 | +551.9 ± 133.7 | 38.0% | +363.4 ± 1001.7 | +90.5 ± 252.3 | +448.6 ± 53.6 | +294.2 ± 86.9 |
| `los_angeles__pt_asc_m1p5` | 3 | -1.5 / 0.0 | +901.5 ± 141.2 | +505.4 ± 202.5 | 43.9% | +629.4 ± 735.3 | +48.3 ± 66.7 | +450.6 ± 57.0 | +231.3 ± 105.2 |
| `los_angeles__pt_asc_leipzig_matched` | 3 | -0.3 / -0.5 | +841.6 ± 75.2 | +400.8 ± 231.2 | 52.4% | +320.3 ± 905.9 | +20.9 ± 342.3 | +428.9 ± 34.8 | +189.9 ± 95.0 |

## Table T_10PCT_NONADD: 10% Open Berlin (526,111 agents, it=10, k=1) Non-Additivity
| Regime | Arm | `c01` (kg) | `c03`† (kg) | `c05` (kg) | SUM (kg) | Joint `135` (kg) | Joint − SUM (kg) | 3-km Peak SUM → Joint (kg) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `F` | `eco_ead` | +51,701 | +3,436 | +15,049 | +70,186 | +40,898 | -29,288 | +2,780 → +3,126 |
| `F` | `eco_3ch_protected` | +6,229 | +3,420 | +12,701 | +22,350 | +4,113 | -18,238 | +1,570 → -225 |
| `R` | `eco_ead` | -8,368 | +38,279 | +440,956 | +470,867 | +177,785 | -293,082 | +2,029 → -71 |
| `R` | `eco_3ch_protected` | +77,087 | +38,263 | +13,596 | +128,946 | -14,071 | -143,017 | +3,021 → +2,388 |
| `A` | `eco_ead` | -11,113 | +19,483 | -18,277 | -9,907 | +18,100 | +28,007 | -140 → -1,494 |
| `A` | `eco_3ch_protected` | -89,657 | +19,467 | -31,078 | -101,268 | -36,578 | +64,689 | -846 → -1,659 |

### With UBA 65 g CO₂/pkm PT:
- `F`: `eco_ead` SUM=+70,178 → Joint=+40,892 kg | `eco_3ch` SUM=+22,320 → Joint=+4,104 kg | Joint I=+36,787 kg
- `R`: `eco_ead` SUM=+471,518 → Joint=+178,249 kg | `eco_3ch` SUM=+129,449 → Joint=-13,909 kg | Joint I=+192,158 kg
- `A`: `eco_ead` SUM=-27,035 → Joint=+15,689 kg | `eco_3ch` SUM=-108,186 → Joint=-37,451 kg | Joint I=+53,141 kg

## Table T_WSG: Empirical 5-Fold CV `w_sg(c)` Calibration (3,958 0.5-s InTAS Links)
| Model | Out-of-fold $R^2$ | Link MAE (kg) | RMSE (kg) | VKT-wt MAE (g/km) | Total mass bias (%) |
|---|---:|---:|---:|---:|---:|
| `pure_cruise_w0` | 0.57860 | 1.3941 | 12.7658 | 71.12 | -19.62% |
| `legacy_heuristic_blend_0.15_0.65c` | 0.62298 | 1.3437 | 12.0749 | 68.55 | -16.11% |
| `exact_stage2_1_const_speed` | 0.57874 | 1.3878 | 12.7637 | 70.80 | -19.41% |
| `exact_stage2_1_state_dep` | 0.56192 | 1.4010 | 13.0160 | 71.47 | -18.70% |
| `cv_global_linear_wsg` | 0.66927 | 1.3486 | 11.3094 | 68.80 | -11.74% |
| `cv_roadclass_bounded_wsg` | 0.66982 | 1.2971 | 11.3000 | 66.17 | -12.93% |
| `cv_global_bounded_wsg` | 0.66929 | 1.3497 | 11.3091 | 68.86 | -11.69% |
