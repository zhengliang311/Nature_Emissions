# Supplementary Information

**Companion Manuscript:** *Protecting actuated signal discharge prevents eco-driving backfires across five cities*  
**Master Verification Manifest:** `STAGE7_MASTER_VERIFICATION_MANIFEST.json` (`23` verified analytical blocks, `>4,100` paired microscopic runs, `208` cross-city equilibrium runs and `20/20` closed-loop Robbins–Monro equilibrium suites; `5/5` cryptographic SHA-256 locks verified exact match)  
**Reporting Policy:** Zero fabricated numbers, zero selective seed exclusion and zero hidden failures. Every statistic reports both parametric (mean ± SD) and nonparametric (median, IQR, bootstrap 95% CI, exact Clopper–Pearson 95% CI and exact Wilcoxon / McNemar / binomial tests) summaries tracing one-to-one to archived server manifests.

---

## Supplementary Note 1 | Formal Mathematical Nomenclature and Governing Equations

### Governing equations

1. **Three-Channel Capacity Loss Decomposition (equation (S1)).** For an actuated signal approach with cycle length $T_c$, lane count $n_{\text{lane}}$, realized effective green $G(s)$, startup lost time $L(s)$ and late-queue saturation headway $h(s)$ under driving policy $s \in \{0, e, \text{2ch}, \text{red}, m\}$, discharge capacity $C(s) = (n_{\text{lane}}/T_c)[G(s) - L(s)]/h(s)$ yields first-order relative loss:
   $$\ell(s) \equiv \frac{C_0 - C_s}{C_0} \approx \frac{\Delta h}{h_0} + \frac{\Delta L}{G_0 - L_0} - \frac{\Delta G}{G_0 - L_0}, \qquad \Delta x \equiv x_s - x_0$$
2. **Dual-Channel Cross-Scale Survival Law (equation (S2)).** Denoting local emission-intensity gain $\delta_e = -\Delta e_M / e_0$, capacity-margin consumption $\chi = \ell / (1 - \rho_0)$ for baseline peak saturation $\rho_0$, corridor travel-time shift $\delta_T = \Delta T_M / T_M$, route-detour elasticity $\eta_R = \partial\ln X_{\text{city}}/\partial\ln T_M \ge 0$ and car mode elasticity $\eta_M = \partial\ln D_{\text{car}}/\partial\ln T_M \le 0$, the micro-to-macro amplification factor $\text{AMF} \equiv -\Delta E_{\text{city}}/B_{\text{fixed}}$ obeys:
   $$\text{AMF} \approx 1 - \frac{\mathcal{Q}(\chi, \sigma_{\text{spill}})}{\delta_e} - \frac{\gamma_{\text{ext}}}{\alpha_M \delta_e}\big(\eta_R + \eta_M\big)\delta_T$$
3. **Discharge-Protected Longitudinal Control Law (equations (S3)–(S4)).** Let $v$ denote instantaneous speed, $d$ longitudinal distance to the next stop line, $\tau_{\text{red}}$ remaining red-phase duration and $g_{\text{ldr}}$ net time gap to the immediate leading vehicle. Under discharge-protected eco-driving ($s_m$), green-wave gliding (with minimum glide speed $v_{g,\min} = 7.5\text{ m s}^{-1}$ and fuel-cut deceleration magnitude $a_{\text{fc}} = 1.60\text{ m s}^{-2}$) is overridden back to native human acceleration whenever either Channel 3 guard triggers:
   $$\text{Pre-green release: } \big(\tau_{\text{red}} \le \tau_{\text{rel}} = 4.5\text{ s}\big) \land \big(d \le d_{\text{rel}} = 140.0\text{ m}\big)$$
   $$\text{Leader-gap guard: } \big(g_{\text{ldr}} > g_{\max} = 2.6\text{ s}\big) \land \big(d \le d_{\text{gap}} = 150.0\text{ m}\big)$$
4. **Outside-Corridor Link Emission Weighting (equation (S5)).** For macroscopic links in road class $r \in \{\text{local}, \text{arterial}, \text{highway}\}$ with mean speed $\bar{v}$, free-flow speed $v_{\text{free}}$ and congestion index $c = 1 - \bar{v}/v_{\text{free}}$, stop-and-go weighting is:
   $$w_{\text{sg}, r}(c) = \min\!\big(0.75,\; a_r + b_r c\big), \qquad a_r \in [0, 0.8],\; b_r \in [0, 3.5]$$
5. **Dimensionless Coupling & Robbins–Monro Fixed-Point Iteration (equations (S6)–(S8)).** Microscopic corridor shocks transfer bounded capacity and speed ratios:
   $$f_C = \min\!\big(1.10,\; \max(0.35,\, Q_{x,s}/Q_{x,0})\big), \qquad f_v = \min\!\big(1.10,\; \max(0.70,\, \bar{v}_s/\bar{v}_0)\big)$$
   Outer demand scaling updates via Robbins–Monro stochastic approximation with dual convergence diagnostics—undamped fixed-point residual $r_{\text{fp}}^{(k)}$ and damped step $\Delta_{\text{RM}}^{(k)}$:
   $$\boldsymbol{\alpha}^{(k+1)} = (1 - \lambda_k)\boldsymbol{\alpha}^{(k)} + \lambda_k \boldsymbol{\alpha}_{\text{raw}}^{(k)}, \qquad \lambda_k = (k + 1)^{-0.75}$$
   $$r_{\text{fp}}^{(k)} = \big\|\boldsymbol{\alpha}_{\text{raw}}^{(k)} - \boldsymbol{\alpha}^{(k)}\big\|_\infty, \qquad \Delta_{\text{RM}}^{(k)} = \big\|\boldsymbol{\alpha}^{(k+1)} - \boldsymbol{\alpha}^{(k)}\big\|_\infty = \lambda_k r_{\text{fp}}^{(k)}$$
6. **Collapse Indicators and Paired Contrasts (equation (S9)).** Let $N_{\text{wait}}$ be remaining queued vehicles at peak end, $\Delta E_{\text{whole}} = E_s - E_0$ whole-window CO₂ shift and $\Delta E_{\text{micro}}$ corridor stop-line shift. Strict collapse is $\mathbb{I}(N_{\text{wait}} \ge 50)$; composite collapse is $\mathbb{I}(N_{\text{wait}} \ge 50 \lor \Delta E_{\text{whole}} \ge 250\text{ kg h}^{-1})$. Paired improvement is $I = E_{\text{orig}} - E_{\text{prot}}$ (positive favours discharge protection) and net benefit is $N = E_0 - E_{\text{prot}}$ (positive denotes net reduction below baseline).

### Nomenclature summary

| Symbol | Mathematical Definition & Units |
| :--- | :--- |
| $s_0, s_e, s_{\text{2ch}}, s_{\text{red}}, s_m$ | Baseline human, standard eco-driving, departure-released, red-phase gliding only and discharge-protected policies |
| $\rho_0,\; \max\rho_0$ | Baseline approach volume-to-capacity saturation ratio and corridor peak saturation |
| $G_{\text{nom}},\, \bar{G}_0,\, G_{\min},\, G_{\max},\, \Delta G$ | Nominal green, observed baseline mean green, actuated min/max bounds and realized green shift (s) |
| $a_{\max},\, a_{\text{fc}},\, v_{g,\min},\, d_{\text{prot}}$ | Departure acceleration cap ($\text{m s}^{-2}$), fuel-cut deceleration ($\text{m s}^{-2}$), minimum glide speed ($\text{m s}^{-1}$), near-signal protection distance (m) |
| $\tau_{\text{red}},\, \tau_{\text{rel}},\, d_{\text{rel}},\, g_{\text{ldr}},\, g_{\max},\, d_{\text{gap}}$ | Remaining red (s), pre-green release horizon (s) and distance (m); leader time gap (s), guard threshold (s) and distance (m) |
| $p,\, c_{\text{exec}},\, p_{\text{eff}},\, \delta_{\text{lag}},\, \varepsilon_v$ | Equipment share, voluntary compliance, effective participation ($p\,c_{\text{exec}}$), driver lag (s) and speed noise ($\text{m s}^{-1}$) |
| $N_{\text{wait}},\, N_{\text{tp}},\, p_{\text{col}},\, P_{5\text{min}}^{\max}$ | Peak-end queued vehicles, network teleports, collapse probability and rolling 5-min peak BEV grid power (kW) |
| $\beta_{\text{PT}},\, \beta_{\text{car}}$ | Alternative-specific mode-choice constants for public transit and private car |
| $f_C,\, f_v,\, \alpha_{\text{micro}},\, \hat{\alpha}_{\text{proxy}}$ | Capacity and speed transfer ratios; microscopic and speed-proxy dynamic-rerouting demand ratios |
| $r_{\text{fp}}^{(k)},\, \Delta_{\text{RM}}^{(k)},\, \phi_R,\, \phi_D,\, \phi_M$ | Undamped fixed-point residual, damped Robbins–Monro step and cooperative-game Shapley values for routing, departure time and mode |

---

## Audit Closure Matrix | Resolution of Pre-Submission Methodological Audits (B1–B2, C1–C6, D1–D7)

| Item | Pre-Submission Audit Finding | Resolution Executed | Verified Quantitative Outcome |
|---|---|---|---|
| **B1** | Code-to-Methods parameter mismatches ($v_{g,\min}$, convergence tolerance, 12 vs 16 emission classes, $f_C$ clamp) | Automated AST parameter extraction directly from frozen controller source | Table S12 ($v_{g,\min}=7.0\text{ vs }7.5\text{ m s}^{-1}$, tolerance $0.01$, 12 live vs 16 macro classes) — **Closed** |
| **B2** | Departure-released policy $s_{\text{2ch}}$ retained distant ($d > 120\text{ m}$) green deceleration | Added surgical red-phase-gliding-only arm $s_{\text{red}}$ (strictly zero green intervention) across Berlin and Ingolstadt | Out-of-sample gap-out replication: M-02 $+161.9\text{ kg}$ (1/5), blind S-06 $+714.3\text{ kg}$ (3/5), clean blind-12 $6/60 \to 0/60$ — **Closed** |
| **C1** | Single saturated inner-Berlin corridor (M-01) and small seed count ($n=3$) | Expanded M-01 to $n=20$ (100 runs) and identified 12 saturated outer-Berlin corridors (6 development, 6 blind; 528 runs) | M-01 strict collapse $15/20$ vs $1/20$ (McNemar $p = 1.2\times 10^{-4}$); Wave 2 blind error $<4.4\%$ — **Closed** |
| **C2** | Two-seed 2D $(\text{load} \times p_{\text{eff}})$ phase diagram showed high-load artifact | Expanded to $n=15$ paired seeds per cell (825 runs) | $s_e$: $193/375$ (51.5%; $53/75 = 70.7\%$ at $1.30\times$) vs $s_m$: $4/375$ (1.1%; $1/75$ at $1.30\times$) — **Closed** |
| **C3** | Single-seed BEV test lacked grid power, $\text{NO}_x$ and bus-delay equity | Expanded to M-01 ($n=10$, 120 runs) + M-08 ($n=5$, 60 runs) across 4 fleet stages + live 1-Hz EPA MOVES | 100% BEV M-01: $P_{5\text{min}}^{\max}$ $+102.1\%$ vs $-4.0\%$, total $\text{NO}_x$ $+192.4\%$ vs $-5.8\%$, bus delay $+421\text{ s}$ vs $-22\text{ s}$ — **Closed** |
| **C4** | No causal static counterfactual separating signal actuation from geometry | Baseline-mean-matched ($\bar{G}_0$) static clones for 14 Berlin corridors (480 runs) + Luxembourg LuST (150 runs) | Berlin DiD $+7.03\text{ kg}$ ($12/13, p=0.00049, 2.95\times$); Luxembourg synthetic $5/8$ ($p=0.641$); pooled $17/21$ ($p=0.0072$) — **Closed** |
| **C5** | Single heuristic controller exposed to weak-baseline critique | Added minimum-stop SPaT GLOSA and Kamal (2013) QP Eco-MPC across 1-signal, 6-signal and all 26 Berlin corridors | Eco-MPC saves $-11.0\%$ at 1-signal red yet collapses $72/75$ (96.0%) live runs; green/3-channel protection saves $>2,000\text{ kg}$ — **Closed** |
| **C6** | Wave 1 blind inner-city test had flat $\rho_S = +0.002$ within subcritical range | Sealed Wave 2 freeze (`66e67081...`) predicting 6 unseen outer corridors; pooled $n=13$ blind panel | $\text{AUROC} = 0.967$ (comp.) / $1.000$ (strict), $\rho_S(\rho_0, p_{\text{col}}) = +0.682$ ($p=0.010$), $\rho_S(\rho_0, I) = +0.709$ ($p=0.0067$) — **Closed** |
| **D1** | Ingolstadt covered only 9/12 corridors × 1 seed | Completed all 12/12 corridors × $n=3$ seeds (294 runs) | Fixed micro $I = +12.35\text{ kg}$ ($31/36$); reroute $I = +0.71\text{ g km}^{-1}$ ($23/36$); Seed 1 baseline $N_{\text{tp}}=133$ disclosed — **Closed** |
| **D2** | Uncalibrated heuristic outside-corridor link weighting | Five-fold CV bounded L-BFGS-B road-class fit over 3,958 active 0.5-s Ingolstadt links | Out-of-fold $R^2$: $0.562 \to 0.670$ ($\text{wMAE}\; 71.5 \to 66.2\text{ g km}^{-1}$) — **Closed** |
| **D3** | Single-seed Leipzig vs Los Angeles could reflect $\beta_{\text{PT}}$ calibration | 208 multi-seed MATSim runs (16 seeds) including causal $(\beta_{\text{PT}}, \beta_{\text{car}})$ sweeps | $10.0\times$ fixed-route gap and weak rerouting relief persist at identical $(\beta_{\text{PT}}, \beta_{\text{car}})$; exposed 1% Seed 1 full-adapt. trap ($p=0.778$) — **Closed** |
| **D4** | Missing isolated 10%-scale non-additivity and multi-outer convergence | Completed 10% isolated/joint Berlin (526,111 agents) + 10% $k=3$ closed-loop Robbins–Monro equilibrium | Full-adapt. sign reversal ($-27.0 \to +15.7\text{ t}$ with transit); $k=3$: $I_F = +26.2\text{ t}$, $I_A = +48.1\text{ t}$ ($+49.5\text{ t}$ road-class CV, $<5\%$ spread) — **Closed** |
| **D5** | Single-seed legacy 1% Berlin outer loop | Completed 18 closed-loop 1% Robbins–Monro suites ($n=6$ inner portfolio + $n=5$ 6-thread sensitivity, $n=3$ non-add., GLOSA, Eco-MPC, blind outer) | 1% $n=6$: $s_m$ saves $5/6$ reroute and $4/6$ full-adapt. seeds (3-km med $+3.9\text{ t}$); GLOSA $I_A = +23.2\text{ t}$; blind $I_R = +92.9\text{ t}$; $\pm 13\text{–}38\text{ t}$ floor quantified — **Closed** |
| **D6** | Unaudited dimensionless SUMO-to-MATSim transfer interface | Same-engine Ingolstadt microscopic dynamic rerouting vs speed-proxy $f_v$ (96 runs, 24 pairs) | Unbiased ($\text{med}\; +0.0041$, $\text{MAE}\; 0.0547$); saturated c01 ($f_v=0.993$ vs $\alpha_{\text{micro}}=0.870$) confirms dual $(f_C, f_v)$ need — **Closed** |
| **D7** | Assumed instantaneous 100% compliance; omitted internal-lane audit | Added imperfect human compliance sweep (195 runs, $\delta_{\text{lag}}=1\text{ s}, \sigma_v=0.5\text{ m s}^{-1}$) + internal-lane audit | $s_e$ worsens to $+55.5\text{ kg}$, $s_m$ stays $-2.2\text{ to }+4.2\text{ kg}$; internal junction lanes generate $25.5\%$ kWh and $18.8\%$ $\text{CO}_2$ — **Closed** |

---

## Table S1 | Cryptographic Pre-Registration Freezes and Immutable File Digests

| Frozen Artifact | Hosts Verified | SHA-256 Digest | Verification |
|---|---|---|---|
| Frozen controller source `stage1_2_physics_optimal_controllers.py` | HPC & archive | `86509c486368dcc805b92964ee0f497b3fa8bae9c9c66a551ea6aa76737049d3` | **Exact match** |
| Wave 1 freeze `PREREGISTRATION_FREEZE_STAGE3.json` (`2026-12-04T15:41:08Z`) | HPC, archive & local | `ad6c95da60ae71d19160e247cec55436cffd7472589f289ab5419ea34c7577c1` | **Exact match** |
| Wave 1 sealed predictions `PREDICTIONS_BEFORE_EVALUATION.csv` (Inner Blind 7) | HPC, archive & local | `5f017b33c5c8e156e24b73b41d532fcd6d7bd05381547c97df62a89922f27abc` | **Exact match** |
| Wave 2 freeze `PREREGISTRATION_FREEZE_STAGE7.json` (Outer Blind 6) | HPC, archive & local | `66e67081dc706f107451d0cafdbcecdb84f02898c63124605f8b16db9ddeac9e` | **Exact match** |
| Wave 2 sealed predictions `PREDICTIONS_BEFORE_EVALUATION_STAGE7.csv` | HPC, archive & local | `86246b92ddef6ffd47786cc47d1fe59c19b041fb6f60418c776daf79057b5fd0` | **Exact match** |
| Open Berlin 10% population `berlin-v6.4.output_plans.xml.gz` (1.08 GB) | GPU archive | `9731253292124ef969dc5e63eaae610ca99a3dc02e13f36495e5f52f7fef0ab3` | **Exact match** |
| Filtered 526,111/526,111 selected-plan XML (4.45 GB) | GPU archive | `fde19f84e774627c596628b21fec1e04cc8d5c7a80419e940b446782f541fc3e` | **Exact match** |

---

## Table S2 | Berlin Sentinel Corridor M-01 Multi-Seed Ablation ($n = 20$ EAD; $n = 10$ GLOSA & Eco-MPC)

| Driving Policy | Strict col. ($N_{\text{wait}}\ge 50$) | Exact CP 95% CI | Comp. col. | McNemar *p* | Mean ± SD $\Delta E_{\text{whole}}$ (kg) | Median [IQR] (kg) | Non-col. mean ($n$) | $\Delta E_{\text{micro}}$ (kg) | $\Delta G / L_4 / h$ (s) |
|---|---:|---|---:|---:|---:|---|---:|---:|---|
| Baseline human ($s_0$, $n=20$) | 1/20 (5%) | [0.001, 0.249] | 1/20 | — | 0.0 ± 0.0 | 0.0 [0.0, 0.0] | 0.0 (19) | 0.0 | 0.00/0.00/0.000 |
| **Standard eco-driving ($s_e$)** | **15/20 (75%)** | [0.509, 0.913] | **16/20** | **0.000122** | **+1,725.9 ± 1,291.0** | **+2,181.8** [+233, +3,041] | +43.2 (4) | **−63.0** | −2.08/−0.37/−0.011 |
| Departure-released ($s_{\text{2ch}}$) | 0/20 (0%) | [0.000, 0.168] | 0/20 | 1.00 | −41.3 ± 184.8 | +0.6 [−1.1, +2.3] | +0.04 (19) | +7.3 | −0.86/+0.04/+0.015 |
| Red-phase gliding ($s_{\text{red}}$) | 0/20 (0%) | [0.000, 0.168] | 0/20 | 1.00 | −37.7 ± 190.3 | −2.4 [−6.7, +0.1] | +4.15 (19) | +3.9 | +0.43/+0.07/+0.019 |
| **Discharge-protected ($s_m$)** | **1/20 (5%)** | [0.001, 0.249] | **1/20** | **1.00** | **−24.4 ± 206.6** | **−2.3** [−5.3, +0.6] | **−2.84 (18)** | +1.0 | −0.58/+0.13/+0.001 |
| SPaT GLOSA optimal ($n=10$) | 0/10 (0%) | [0.000, 0.309] | 0/10 | 1.00 | −86.5 | −2.1 | −4.13 (9) | — | — |
| GLOSA ($v_{g,\min}=7.5\text{ m s}^{-1}$) | 0/10 (0%) | [0.000, 0.309] | 0/10 | 1.00 | −83.3 | +1.8 | −0.75 (9) | — | — |
| Protected GLOSA ($n=10$) | 0/10 (0%) | [0.000, 0.309] | 0/10 | 1.00 | −86.2 | −2.7 | −4.27 (9) | — | — |
| Unprotected Eco-MPC ($n=10$) | **10/10 (100%)** | [0.692, 1.000] | **10/10** | **0.0039** | **+3,756.9** | **+3,874.2** | — (0) | — | — |
| Green-released Eco-MPC ($n=10$) | 5/10 (50%) | [0.187, 0.813] | 6/10 | — | +782.5 | +406.0 | −9.29 (4) | — | — |
| Protected Eco-MPC ($n=10$) | 4/10 (40%) | [0.122, 0.738] | 4/10 | — | +522.9 | **−2.8** | −7.94 (6) | — | — |

---

## Table S3 | Complete Summary Across Three Controller Families (26 Actuated Berlin Corridors)

| Corridor Panel | Driving Policy | $n_{\text{corr}}$ | Strict col. | Comp. col. | Mean $\Delta E_{\text{whole}}$ (kg) | Med. $\Delta E_{\text{whole}}$ (kg) | Corridors saving | Two-sided Wilcoxon *p* |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Inner subcritical ($n=5$ seeds) | Standard eco-driving ($s_e$) | 13 | 0/65 | 0/65 | +10.62 | +10.07 | 1/13 | 0.00073 |
| Inner subcritical ($n=5$) | Departure-released ($s_{\text{2ch}}$) | 13 | 1/65 | 1/65 | +17.38 | +5.01 | 2/13 | 0.00610 |
| Inner subcritical ($n=5$) | Red-phase gliding ($s_{\text{red}}$) | 13 | 1/65 | 1/65 | +10.61 | −1.51 | 10/13 | 0.16772 |
| Inner subcritical ($n=5$) | Discharge-protected ($s_m$) | 13 | 0/65 | 0/65 | **−0.42** | **−0.09** | 6/13 | 0.94604 |
| Inner blind Wave 1 ($n=5$) | Standard eco-driving ($s_e$) | 7 | 0/35 | 0/35 | +10.73 | +12.30 | 1/7 | 0.03125 |
| Inner blind Wave 1 ($n=5$) | Departure-released ($s_{\text{2ch}}$) | 7 | 1/35 | 1/35 | +26.93 | +3.85 | 1/7 | 0.10938 |
| Inner blind Wave 1 ($n=5$) | Red-phase gliding ($s_{\text{red}}$) | 7 | 1/35 | 1/35 | +19.95 | −2.69 | 6/7 | 0.29688 |
| Inner blind Wave 1 ($n=5$) | Discharge-protected ($s_m$) | 7 | 0/35 | 0/35 | **−1.47** | **−0.92** | 5/7 | 0.15625 |
| Inner subcritical GLOSA ($n=5$) | SPaT GLOSA optimal | 13 | 0/65 | 0/65 | +10.19 | +7.68 | 1/13 | 0.00049 |
| Inner subcritical GLOSA ($n=5$) | GLOSA ($v_{g,\min}=7.5$) | 13 | 1/65 | 1/65 | +10.66 | +1.48 | 3/13 | 0.01343 |
| Inner subcritical GLOSA ($n=5$) | Protected GLOSA | 13 | 0/65 | 0/65 | **−0.41** | **−0.31** | 8/13 | 0.49731 |
| Inner subcritical Eco-MPC ($n=3$) | Unprotected Eco-MPC | 13 | 29/39 | **37/39** | **+1,696.05** | +1,182.64 | 0/13 | 0.00024 |
| Inner subcritical Eco-MPC ($n=3$) | Green-released Eco-MPC | 13 | 1/39 | 1/39 | +5.28 | **−8.82** | 12/13 | 0.02148 |
| Inner subcritical Eco-MPC ($n=3$) | Protected Eco-MPC | 13 | **0/39** | **0/39** | **−2.38** | −2.83 | 11/13 | 0.01050 |
| Outer dev. all-6 ($n=5$) | Standard eco-driving ($s_e$) | 6 | 8/30 | 9/30 | +82.71 | +11.77 | 1/6 | 0.21875 |
| Outer dev. all-6 ($n=5$) | Red-phase gliding ($s_{\text{red}}$) | 6 | 4/30 | 4/30 | −73.86 | −1.73 | 3/6 | 1.00000 |
| Outer dev. all-6 ($n=5$) | Discharge-protected ($s_m$) | 6 | 5/30 | 5/30 | +146.44† | −0.02 | 3/6 | 0.68750 |
| Outer dev. all-6 ($n=5$) | SPaT GLOSA optimal | 6 | 5/30 | 6/30 | +54.38 | +19.79 | 2/6 | 0.84375 |
| Outer dev. all-6 ($n=5$) | Protected GLOSA | 6 | 4/30 | 4/30 | −41.73 | −2.47 | 5/6 | 0.31250 |
| Outer dev. clean-5 ($n=5$) | Standard eco-driving ($s_e$) | 5 | 3/25 | 4/25 | +126.31 | +15.78 | 0/5 | 0.06250 |
| Outer dev. clean-5 ($n=5$) | Discharge-protected ($s_m$) | 5 | 2/25 | 2/25 | +265.36† | **−4.30** | 2/5 | 0.43750 |
| Outer dev. Eco-MPC all-6 ($n=3$) | Unprotected Eco-MPC | 6 | 17/18 | **18/18** | **+3,552.56** | +3,483.05 | 0/6 | 0.03125 |
| Outer dev. Eco-MPC all-6 ($n=3$) | Green-released Eco-MPC | 6 | 2/18 | 2/18 | −50.02 | −2.74 | 4/6 | 0.43750 |
| Outer dev. Eco-MPC all-6 ($n=3$) | Protected Eco-MPC | 6 | 3/18 | 3/18 | **−60.52** | −1.22 | 3/6 | 0.84375 |
| Outer blind Wave 2 all-6 ($n=5$) | Standard eco-driving ($s_e$) | 6 | 6/30 | 7/30 | **+106.72** | +14.48 | 2/6 | 0.84375 |
| Outer blind Wave 2 all-6 ($n=5$) | Red-phase gliding ($s_{\text{red}}$) | 6 | 10/30 | 10/30 | +210.25 | +2.73 | 3/6 | 0.56250 |
| Outer blind Wave 2 all-6 ($n=5$) | Discharge-protected ($s_m$) | 6 | 5/30 | 5/30 | **−17.03** | −1.03 | **5/6** | 0.31250 |
| Outer blind Wave 2 all-6 ($n=5$) | SPaT GLOSA optimal | 6 | 6/30 | 8/30 | +85.09 | +15.59 | 1/6 | 0.31250 |
| Outer blind Wave 2 all-6 ($n=5$) | Protected GLOSA | 6 | 7/30 | 8/30 | +100.58‡ | +0.46 | 2/6 | 0.43750 |
| Outer blind clean-5 ($n=5$) | Discharge-protected ($s_m$) | 5 | **0/25** | **0/25** | **−138.07** | **−2.80** | **5/5** | 0.06250 |
| Outer blind clean-5 ($n=5$) | Protected GLOSA | 5 | 2/25 | 3/25 | **−48.50** | −0.75 | 2/5 | 0.81250 |
| Outer blind Eco-MPC all-6 ($n=3$) | Unprotected Eco-MPC | 6 | 12/18 | **17/18** | **+2,192.94** | +2,269.95 | 0/6 | 0.03125 |
| Outer blind Eco-MPC all-6 ($n=3$) | Green-released Eco-MPC | 6 | 4/18 | 4/18 | +25.31 | **−10.54** | **5/6** | 0.43750 |
| Outer blind Eco-MPC all-6 ($n=3$) | Protected Eco-MPC | 6 | 5/18 | 5/18 | +171.08 | −1.58 | 3/6 | 1.00000 |
| Outer blind Eco-MPC clean-5 ($n=3$) | Green-released Eco-MPC | 5 | 1/15 | 1/15 | −50.65 | **−11.12** | **5/5** | 0.06250 |
| Outer blind Eco-MPC clean-5 ($n=3$) | Protected Eco-MPC | 5 | 2/15 | 2/15 | **−80.96** | −6.60 | 3/5 | 0.43750 |

*†Two rare hyper-saturated single-seed collapses (S-01 Seed 2 $+3,994\text{ kg}$, S-09 Seed 2 $+2,877\text{ kg}$) skew the outer development mean while the median remains net-saving ($-4.30\text{ kg}$). ‡Driven by baseline-jammed S-04 and one marginal collapse (S-02 Seed 2, $N_{\text{wait}} = 54$); run-level paired GLOSA improvement is positive in $22/30$ runs ($p = 0.0427$).*

---

## Table S4 | Pre-Registered Wave 2 Per-Corridor Predictions vs Observations (Outer Blind Panel, $n = 6$)

| Blind Corridor | $\max\rho_0$ | Pred. $P_0^{\text{2R}}\; p_{\text{col}}$ | Pred. $P^{\text{2R}}\; p_{\text{col}}$ | Obs. $p_{\text{col}}$ ($s_0/s_e/s_m$) | Pred. $P_0^{\text{2R}}\; \Delta E_e$ | Pred. $P^{\text{2R}}\; \Delta E_e$ | Obs. $\Delta E_e$ mean (med) | Obs. $\Delta E_m$ mean (med) | Obs. $I$ mean (med) |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| Outer S-02 | 1.437 | 0.214 | 0.216 | 0.0/0.2/0.0 | +102.5 | +103.5 | +57.8 (+8.0) | **−3.8 (−6.1)** | **+61.6 (+1.4)** |
| Outer S-04† | 0.783 | 0.203 | 0.222 | 1.0/1.0/1.0 | +97.8 | +105.9 | +1,086.4 (+382.8) | +588.2 (+79.5) | **+498.2 (+221.5)** |
| Outer S-06 | 0.742 | 0.202 | 0.218 | 0.2/0.0/0.0 | +97.5 | +104.1 | −62.3 (+14.1) | **−81.4 (−2.8)** | **+19.1 (+16.9)** |
| Outer S-08 | 0.689 | 0.201 | 0.184 | 0.2/0.2/0.0 | +97.1 | +89.5 | −473.5 (+8.6) | **−603.4 (−7.0)** | **+129.9 (+11.2)** |
| Outer S-10 | 0.682 | 0.201 | 0.231 | 0.0/0.0/0.0 | +97.0 | +109.9 | +15.9 (+15.5) | **−1.3** (+0.7) | **+17.2 (+14.4)** |
| Outer S-12 | 0.644 | 0.201 | 0.209 | 0.0/0.0/0.0 | +96.8 | +100.2 | +16.1 (+14.9) | **−0.4** (+1.1) | **+16.4 (+17.2)** |
| **Panel mean ($n=6$)** | — | — | — | Brier 0.126/0.125 | **+98.1** | **+102.2** | **+106.7** | **−17.0** | **+123.8** (6/6) |

*Note: Wave 1 historical blind scores (Inner Blind 7, $n = 14$ cells): structural model $P_0$ $\text{MAE} = 16.29\text{ kg}$ (prediction-interval coverage $78.6\%$), statistical model $P$ $38.01\text{ kg}$, Ridge $64.67\text{ kg}$, linear micro extrapolation $150.55\text{ kg}$ ($\rho_S = -0.939$). Post-hoc inner development fit (excluding M-01): $\widehat{\Delta E}_{\text{whole}} = 0.843 + 1.044\,\Delta E_{\text{micro}}$, $r = 0.9894$, $p = 1.96\times 10^{-11}$, $\text{MAE} = 1.63\text{ kg}$.*

---

## Table S5 | Causal Signal-Actuation Difference-in-Differences (Berlin Native & Luxembourg Synthetic)

- **Berlin-Mitte ($n = 13$ subcritical corridors, 480 baseline-mean-matched $\bar{G}_0$ static runs vs native actuated runs)**:
  - Standard eco-driving ($s_e$): static $+3.60\text{ kg} \to$ actuated $+10.62\text{ kg}$ (**$\text{DiD} = +7.03\text{ kg h}^{-1}$, $12/13$ positive, two-sided $p = 0.00049$, ratio $2.95\times$**).
  - Red-phase gliding ($s_{\text{red}}$): static $-2.10\text{ kg}$ ($0/65$ collapses) $\to$ actuated $+10.61\text{ kg}$ ($\text{DiD} = +12.71\text{ kg}$, $6/13$ positive, $p = 0.839$; driven by M-02 gap-out collapse $-2.47 \to +161.94\text{ kg}$).
  - Unprotected SPaT GLOSA: static $+8.67\text{ kg} \to$ actuated $+10.19\text{ kg}$ (**$\text{DiD} = +1.52\text{ kg}$, $10/13$ positive, $p = 0.0266$**).
  - Discharge-protected ($s_m$): static $-1.28\text{ kg} \to$ actuated $-0.42\text{ kg}$ ($\text{DiD} = +0.86\text{ kg}$, $9/13$ positive, $p = 0.146$, non-significant).
- **Luxembourg LuST ($n = 8$ corridors × 3 seeds, synthetic bounds $G_{\max} = 1.6\,G_{\text{nom}}$, not baseline-mean-matched)**:
  - Synthetic actuated ($\Delta G = -0.412\text{ s}$): pooled $I_{\text{micro}} = +8.95 \pm 15.39\text{ kg h}^{-1}$ (median $+5.95\text{ kg}$, $18/24$ positive, $p = 0.00314$).
  - Native fixed ($\Delta G = 0.000\text{ s}$): pooled $I_{\text{micro}} = +9.73 \pm 30.12\text{ kg h}^{-1}$ (median $+8.98\text{ kg}$, $17/24$ positive, $p = 0.01260$).
  - Corridor DiD (actuated minus fixed): mean $-0.78 \pm 16.97\text{ kg}$ (median $+1.22\text{ kg}$, $5/8$ positive, $p = 0.641$; outlier corridor c01: actuated $-0.79$ vs fixed $+37.95\text{ kg}$).
- **Pooled two-city directional test**: **$17/21$ corridors positive ($81.0\%$, exact two-sided binomial $p = 0.00720$)**.

---

## Table S6 | Full 12-Corridor Ingolstadt Ground Truth (294 Runs) and Interface Unbiasedness Audit (96 Runs)

- **Shared baseline deadlock disclosure**: Fixed-route Seed 1 experienced a network deadlock with $N_{\text{tp}} = 133$ vehicle teleports ($284.151\text{ g CO}_2\text{ km}^{-1}$, $N_{\text{wait}} = 217$), compared with Seed 2 ($270.045\text{ g km}^{-1}$) and Seed 3 ($269.535\text{ g km}^{-1}$).
- **Fixed routing ($n = 12$ corridors × 3 seeds = 36 paired runs per policy)**: Local corridor improvement $I_{\text{micro}} = +12.35\text{ kg h}^{-1}$ ($31/36$ positive, corridor $p = 0.0522$); red-phase gliding minus discharge-protected $E_{\text{red}} - E_m = -2.91\text{ kg h}^{-1}$ ($p = 0.00488$); whole-city intensity contrast $-0.898\text{ g km}^{-1}$ ($19/36$ positive, $p = 0.733$).
- **Dynamic 60-s rerouting**: Local corridor improvement $+0.97\text{ kg h}^{-1}$ ($21/36$ positive); whole-city equal-service intensity improvement **$+0.705\text{ g CO}_2\text{ km}^{-1}$ ($23/36$ positive, $p = 0.151$)**.
- **Same-engine microscopic vs speed-proxy demand-transfer audit (24 paired triples = 96 runs)**: $\text{med}(\hat{\alpha}_{\text{proxy}} - \alpha_{\text{micro}}) = +0.00413$, mean bias $+0.0200$, $\text{MAE}(\alpha) = 0.05471$, $\text{RMSE}(\alpha) = 0.07541$, median 2-km catchment mass error $-13.78\text{ kg}$. On saturated corridor c01 under $s_e$, $f_v = 0.9934$ versus $\alpha_{\text{micro}} = 0.870$ ($+0.112$ discrepancy under speed-only proxy), proving why queued corridors must transmit discharge capacity ratio $f_C$ jointly with $f_v$.

---

## Table S7 | Exact $2^3$ Cooperative-Game Shapley Decomposition (Berlin 1% Scale)

Exact efficiency $\phi_R + \phi_D + \phi_M = \Delta E_A - \Delta E_F$ verified to $0.0\text{ kg}$ across routing ($R$), departure time ($D$) and mode choice ($M$) (24-h car plus UBA transit $\text{CO}_2$, kg day⁻¹):

| Corridor | Policy | $E_A - E_F$ | $\phi_R$ | $\phi_D$ | $\phi_M$ | $i_{RD}$ | $i_{RM}$ | $i_{DM}$ | $i_{RDM}$ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Inner M-01 | Standard ($s_e$) | −33,798.5 | **+9,196.7** | −13,227.1 | −29,768.1 | −25,100.4 | −1,896.6 | −11,853.6 | **−56,200.1** |
| Inner M-01 | Protected ($s_m$) | +28,587.7 | **+24,862.0** | +9,542.2 | −5,816.5 | −52,315.0 | −14,012.2 | +89,254.2 | +12,139.1 |
| Inner M-03 | Standard ($s_e$) | −6,371.4 | **+3,002.6** | −28,141.6 | +18,767.6 | −50,991.6 | −26,956.1 | −8,286.0 | +10,429.4 |
| Inner M-03 | Protected ($s_m$) | −6,375.6 | **+16,559.2** | −11,792.2 | −11,142.6 | −5,824.9 | +32,729.8 | +44,685.0 | **−87,686.8** |

---

## Table S8 | Ten-Percent Open Berlin (526,111 Agents) Isolated vs Joint Portfolio Non-Additivity

| Regime | Policy | M-01 | M-03† | M-05 | Sum (kg) | Joint (kg) | Joint − Sum | 24-h + PT Sum→Joint (kg) | 3-km Sum→Joint (kg) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Fixed ($F$) | Standard ($s_e$) | +51,701 | +3,436 | +15,049 | +70,186 | +40,898 | −29,288 | +70,178 → +40,892 | +2,780 → **+3,126** |
| Fixed ($F$) | Protected ($s_m$) | +6,229 | +3,420 | +12,701 | +22,350 | **+4,113** | −18,238 | +22,320 → **+4,104** | +1,570 → **−225** |
| Reroute ($R$) | Standard ($s_e$) | −8,368 | +38,279 | +440,956 | +470,867 | +177,785 | −293,082 | +471,518 → +178,249 | +2,029 → −71 |
| Reroute ($R$) | Protected ($s_m$) | +77,087 | +38,263 | +13,596 | +128,946 | **−14,071** | −143,017 | +129,449 → **−13,909** | +3,021 → +2,388 |
| Full ($A$) | Standard ($s_e$) | −11,113 | +19,483 | −18,277 | **−9,907** | **+18,100** | **+28,007** | **−27,035 → +15,689 (+42.7 t)** | −140 → −1,494 |
| Full ($A$) | Protected ($s_m$) | −89,657 | +19,467 | −31,078 | −101,268 | **−36,578** | +64,689 | −108,186 → **−37,451** | −846 → **−1,659** |

*†On single-seed Seed 1 sparse-queue M-03, both policies reached the $f_C = 1.10$ upper clamp, producing identical macroscopic $\Delta\text{VKT}$ and differing solely by the $16.08\text{ kg}$ microscopic difference; multi-seed ($n = 3$) microscopic medians used in closed-loop equilibrium eliminate this clamp ($f_C = 1.011 / 1.022$).*

---

## Table S9 | Multi-Seed Electrification, Peak Grid Power, $\text{NO}_x$ and Bus Equity (180 Runs)

| Corridor & BEV Share | Policy | Strict col. | $\Delta\text{CO}_2$ (%) | BEV kWh (%) | $P_{5\text{min}}^{\max}$ (%) | Bus $\text{CO}_2$ (%) | Heavy $\text{NO}_x$ (%) | Total $\text{NO}_x$ (%) | MOVES (%) | Bus/Car delay (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M-01 2022 (1.7%) | Standard ($s_e$) | 8/10 | +101.67 | +81.91 | +39.02 | +26.64 | +164.06 | +125.49 | +44.91 | +421.2/+247.1 |
| M-01 2022 (1.7%) | Protected ($s_m$) | **0/10** | **−3.70** | **−3.71** | **−1.33** | **−0.42** | **−5.04** | **−4.19** | **−1.66** | **−22.1/−13.6** |
| M-01 2030 (25%) | Standard ($s_e$) | 8/10 | +99.82 | +88.00 | +81.11 | +26.64 | +164.06 | — | +44.91 | +421.2/+247.1 |
| M-01 2030 (25%) | Protected ($s_m$) | **0/10** | **−3.63** | **−3.30** | **−4.57** | **−0.42** | **−5.04** | — | **−1.66** | **−22.1/−13.6** |
| M-01 2035 (50%) | Standard ($s_e$) | 8/10 | +93.98 | +92.46 | +99.94 | +26.64 | +164.06 | — | +44.91 | +421.2/+247.1 |
| M-01 2035 (50%) | Protected ($s_m$) | **0/10** | **−3.40** | **−3.41** | **−5.07** | **−0.42** | **−5.04** | — | **−1.66** | **−22.1/−13.6** |
| M-01 **100% BEV** | Standard ($s_e$) | 8/10 | +36.02 | +93.94 | **+102.08** | **+26.64** | +164.06 | **+192.38** | +44.91 | **+421.2/+247.1** |
| M-01 **100% BEV** | Protected ($s_m$) | **0/10** | **−1.03** | **−3.42** | **−4.03** | **−0.42** | **−5.04** | **−5.76** | **−1.66** | **−22.1/−13.6** |
| M-08 100% BEV ($n=5$) | Protected ($s_m$) | **0/5** | **−0.47** | **−0.18** | **−0.51** | **−0.40** | — | — | **−0.31** | — |

---

## Table S10 | Empirical Five-Fold Cross-Validated Link Emission Calibration (3,958 Active 0.5-s Ingolstadt Links)

| Stop-and-Go Weighting Model $w_{\text{sg}}(c)$ | Out-of-fold $R^2$ | Link MAE (kg) | RMSE (kg) | VKT-wt MAE ($\text{g km}^{-1}$) | Total mass bias (%) |
|---|---:|---:|---:|---:|---:|
| State-dependent lookup (legacy reference) | 0.56192 | 1.4010 | 13.0160 | 71.47 | −18.70% |
| Constant-speed cruise ($w_{\text{sg}} = 0$) | 0.57860 | 1.3941 | 12.7658 | 71.12 | −19.62% |
| Constant-speed macro lookup | 0.57874 | 1.3878 | 12.7637 | 70.80 | −19.41% |
| Legacy heuristic linear blend ($a=0.15, b=0.65$) | 0.62298 | 1.3437 | 12.0749 | 68.55 | −16.11% |
| 5-fold CV global linear ($a=-0.024, b=3.943$) | 0.66927 | 1.3486 | 11.3094 | 68.80 | −11.74% |
| 5-fold CV global bounded ($a=0.044, b=3.500$) | 0.66929 | 1.3497 | 11.3091 | 68.86 | −11.69% |
| **5-fold CV road-class bounded $w_{\text{sg}, r}(c)$** | **0.66982** | **1.2971** | **11.3000** | **66.17** | **−12.93%** |

*Bounded L-BFGS-B parameters ($a_r \in [0, 0.8], b_r \in [0, 3.5]$): local roads ($\le 36\text{ km h}^{-1}$, $n=888$): $(0.0000, 0.0000)$; arterials ($36\text{–}58\text{ km h}^{-1}$, $n=2,567$): $(0.2904, 0.1037)$; highways ($>58\text{ km h}^{-1}$, $n=503$): $(0.2832, 3.5000)$.*

---

## Table S11 | Multi-Seed Cross-City Equilibrium Dose–Response Evidence (208 MATSim Runs)

- **Leipzig default ($n=5$, $\beta_{\text{PT}}=-0.3, \beta_{\text{car}}=-0.5$)**: Fixed routing ($F$): $+9.8 \pm 2.7\text{ t}$ ($p=0.0013$) at $\ell=0.15$, $+14.0 \pm 2.3\text{ t}$ ($p=0.00016$) at $\ell=0.25$, $+46.0 \pm 5.4\text{ t}$ ($p=5\times 10^{-5}$) at $\ell=0.45$; dynamic rerouting ($R$): $+11.4 \pm 12.8\text{ t}$ at $\ell=0.45$ ($77.5\%$ of slope absorbed); full adaptation ($A$): **$-27.7 \pm 14.1\text{ t}$ ($p=0.0119$) at $\ell=0.25$**.
- **Los Angeles default ($n=5$, $\beta_{\text{PT}}=-3.0, \beta_{\text{car}}=+0.5$)**: Fixed routing ($F$): $+75.3 \pm 21.4\text{ t}$ ($p=0.0014$) at $\ell=0.15$, $+170.3 \pm 16.2\text{ t}$ ($p=2\times 10^{-5}$) at $\ell=0.25$, $+448.6 \pm 53.6\text{ t}$ ($p=5\times 10^{-5}$) at $\ell=0.45$; dynamic rerouting ($R$): **$+132.3 \pm 95.1\text{ t}$ ($p=0.0358$) at $\ell=0.25$**, **$+294.2 \pm 86.9\text{ t}$ ($p=0.0016$) at $\ell=0.45$**; full adaptation ($A$) at $\ell=0.25$ per seed: $+417.5, -91.8, -193.4, +50.1, +269.9\text{ t}$ (mean $+90.5 \pm 252.3\text{ t}$).
- **Los Angeles Leipzig-matched ($n=3$, $\beta_{\text{PT}}=-0.3, \beta_{\text{car}}=-0.5$)**: Fixed slope $+841.6 \pm 75.2\text{ t}\,\ell^{-1}$; rerouting slope $+400.8 \pm 231.2\text{ t}\,\ell^{-1}$ ($52.4\%$ absorbed); full adaptation ($A$) at $\ell=0.25$ per seed: $-363.0, +131.3, +294.4\text{ t}$ (mean $+20.9 \pm 342.3\text{ t}$; Welch $t = 0.306, p = 0.778$ versus Los Angeles default, demonstrating that Seed 1 alone produced a single-seed artifact).

---

## Table S12 | Formal Mathematical Symbol to Repository Code-Identifier Crosswalk & Audit

*(This dedicated reproducibility table is the sole location mapping formal mathematical symbols and human-readable prose names to exact repository identifiers in the frozen codebase.)*

### Table S12a | AST-Verified Parameter Audit (`stage1_2_physics_optimal_controllers.py` & `stage2_1_berlin_outer_loop_coupler.py`)

| Formal Mathematical Parameter | Verified Mathematical Value | Source File & Line | Literal Repository Expression |
|---|---|---|---|
| Minimum green-wave glide speed $v_{g,\min}$ | $7.0\text{ m s}^{-1}$ ($s_e$) / $7.5\text{ m s}^{-1}$ ($s_{\text{2ch}}, s_{\text{red}}, s_m$) | `stage1_2_physics_optimal_controllers.py` L125 | `v_glide_min = 7.5 if strategy != "eco_ead" else 7.0` |
| Fuel-cut coast deceleration magnitude $a_{\text{fc}}$ | $1.60\text{ m s}^{-2}$ | `stage1_2_physics_optimal_controllers.py` L124 | `a_fuel_cut = 1.60` |
| Near-signal protection zone $(d_{\text{prot}}, v_{\text{prot}})$ | $d \le 120.0\text{ m}$, $v < 8.5\text{ m s}^{-1}$ | `stage1_2_physics_optimal_controllers.py` L126, L195 | `protect_dist = 120.0`, `v_now < 8.5` |
| Pre-green release guard $(\tau_{\text{rel}}, d_{\text{rel}})$ | $\tau_{\text{red}} \le 4.5\text{ s}$, $d \le 140.0\text{ m}$ | `stage1_2_physics_optimal_controllers.py` L149 | `rem_s <= 4.5 and dist_m <= 140.0` |
| Leader time-headway gap guard $(g_{\max}, d_{\text{gap}})$ | $g_{\text{ldr}} > 2.6\text{ s}$, $d \le 150.0\text{ m}$ | `stage1_2_physics_optimal_controllers.py` L161 | `ldr_gap_s > 2.6 and dist_m <= 150.0` |
| Passenger fleet emission classes | 12 live SUMO classes / 16 macro lookup classes | `stage1_2_physics_optimal_controllers.py` | `HBEFA4/*` fleet dictionary |
| Outer demand convergence threshold | $\max|\Delta\alpha| < 0.01$ ($1\%$) | `stage2_1_berlin_outer_loop_coupler.py` L683 | `if max_d_alpha < 0.01:` |
| Legacy stop-and-go weighting $w_{\text{sg}}(c)$ | $\min(0.75,\, 0.15 + 0.65c)$ | `stage2_1_berlin_outer_loop_coupler.py` L108–110 | `min(0.75, 0.15 + 0.65 * cong)` |

### Table S12b | Main-Text Terminology and Mathematical Symbol Crosswalk

| Main-Text Term & Mathematical Symbol | Frozen Repository Identifier | Role in Experimental Pipeline |
|---|---|---|
| Baseline human driving ($s_0$) | `no_eco` | Unmodified native Krauss reference |
| Standard eco-driving ($s_e$) | `eco_ead` | Departure-capped heuristic EAD ($a_{\max}=1.10, v_{g,\min}=7.0$) |
| Departure-released eco-driving ($s_{\text{2ch}}$) | `eco_2ch_only` | Removes green cap; keeps $d > 120\text{ m}$ green deceleration |
| Red-phase gliding only ($s_{\text{red}}$) | `eco_2ch_pure_red` | Strictly zero green intervention; isolates Ch. 3 gap-out |
| Discharge-protected eco-driving ($s_m$) | `eco_3ch_protected` | Frozen intervention ($\tau_{\text{rel}}=4.5\text{ s}, g_{\max}=2.6\text{ s}$) |
| SPaT GLOSA / Protected GLOSA | `eco_glosa_opt` / `eco_glosa_opt_3ch` | Analytical minimum-stop SPaT advisory bare vs protected |
| Eco-MPC / Green-released / Protected | `eco_mpc_kamal` / `_green` / `_3ch` | Kamal (2013) receding-horizon QP MPC variants |
| Inner / Outer Berlin (M-01..14, S-01..12) | `berlin_mitte_c01..c14`, `berlin_sat_c01..c12` | Wave 1 & Wave 2 corridor panels (incl. jammed `berlin_sat_c04`) |
| Fixed / Reroute / Full adaptation ($F, R, A$) | `F` / `R` / `A` | Zero-leakage MATSim behavioural equilibrium regimes |
| Road-class CV link model $w_{\text{sg}, r}(c)$ | `cal_rc` (`cv_roadclass_bounded_wsg`) | Five-fold CV outside-corridor link emission model |
| Mode constants $(\beta_{\text{PT}}, \beta_{\text{car}})$ & residual $r_{\text{fp}}^{(k)}$ | `pt_asc`, `car_asc`, `raw_fp_residual` | Cross-city mode constants & undamped fixed-point residual |

---

## Table S13 | Closed-Loop Coupled Berlin Robbins–Monro Equilibrium Suites (20 Completed Summaries)

### Table S13a | Per-Suite Coupled Contrasts Across Scales, Seeds and Controller Families

| Coupled Equilibrium Suite | Regime | Unprot. $\Delta E_{24\text{h}}$ (t) | Prot. $\Delta E_{24\text{h}}$ (t) | $I$ legacy (t) | $I$ road-class CV (t) | $I$ with transit (t) | $I$ 3-km peak (kg) | Outer $k$ | Final $r_{\text{fp}}$ (orig/prot) |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|
| **10% Berlin (526k, $k=3$)** | $F$ | **+28.14** | +1.92 | **+26.22** | **+25.39** | **+26.20** | **+3,189** | $1 / 1$ | $0.38 / 0.02$ |
| **10% Berlin (526k, $k=3$)**† | $R$ | −182.68† | −181.39† | −1.29 | −0.42 | −1.05 | −779 | $3 / 3$ | $0.07 / 0.07$ |
| **10% Berlin (526k, $k=3$)** | $A$ | **+18.59** | **−29.54** | **+48.13** | **+49.52** | **+47.05** | **+2,470** | $3 / 3$ | $0.08 / 0.12$ |
| 1% inner portfolio Seed 1 (HPC) | $F / R / A$ | $-11.7 / +47.9 / +32.8$ | $-20.2 / -0.1 / -0.9$ | $+8.5 / +48.0 / +33.7$ | $+11.5 / +42.2 / +29.9$ | $+8.5 / +51.7 / +34.1$ | $-697 / +2,890 / +7,412$ | $8 / 8$ | $A: 0.24 / 0.47$ |
| 1% inner portfolio Seed 2 (4-thread§) | $F / R / A$ | $+24.1 / +37.8 / -9.5$ | $+29.3 / -16.3 / -2.9$ | $-5.2 / +54.1 / -6.6$ | $-5.4 / +49.7 / -8.5$ | $-5.2 / +52.1 / -3.2$ | $-748 / +858 / -3,976$ | $3 / 8$ | $A: 0.02^* / 0.40$ |
| 1% inner portfolio Seed 3 (HPC) | $F / R / A$ | $+21.9 / -14.8 / +5.6$ | $+4.2 / -14.3 / +47.6$ | $+17.7 / -0.5 / -41.9$ | $+18.4 / -5.7 / -38.2$ | $+17.7 / -1.9 / -45.3$ | $-677 / +2,439 / +7,082$ | $8 / 8$ | $A: 0.27 / 0.48$ |
| 1% inner portfolio Seed 4 (HPC) | $F / R / A$ | $-16.1 / -63.0 / -18.3$ | $-6.8 / -50.6 / -33.2$ | $-9.3 / -12.4 / +14.9$ | $-11.4 / -14.7 / +13.2$ | $-9.2 / -8.7 / +14.4$ | $-690 / -5,341 / +2,792$ | $8 / 8$ | $A: 0.12 / 0.51$ |
| 1% inner portfolio Seed 5 (HPC) | $F / R / A$ | $+16.2 / +27.1 / -31.4$ | $+32.3 / +34.4 / +13.5$ | $-16.1 / -7.3 / -44.8$ | $-16.4 / -4.2 / -44.2$ | $-16.1 / -1.1 / -39.5$ | $-629 / +2,904 / -4,744$ | $8 / 8$ | $A: 0.43 / 0.29$ |
| 1% inner portfolio Seed 6 (HPC) | $F / R / A$ | $+5.8 / -20.5 / +41.6$ | $+14.5 / -13.5 / -4.4$ | $-8.7 / -7.1 / +46.0$ | $-10.7 / -5.8 / +38.8$ | $-8.8 / -8.1 / +42.1$ | $-633 / -3,952 / +4,922$ | $8 / 8$ | $A: 0.24 / 0.10$ |
| **1% inner all-seed ($n = 6$)** | $F$ | $+6.71 \pm 17.24$ | $+8.90 \pm 20.56$ | $-2.19 \pm 12.69$ | $-2.34 \pm 14.00$ | $-2.19 \pm 12.70$ | $-679 \pm 44$ | — | — |
| **1% inner all-seed ($n = 6$)** | $R$ | $+2.40 \pm 42.50$ | **$-10.06 \pm 27.52$** (5/6) | **$+12.46 \pm 30.18$** | $+10.23 \pm 28.00$ | $+14.00 \pm 29.51$ | $-34$ (med $+1,649$) | — | — |
| **1% inner all-seed ($n = 6$)** | $A$ | $+3.47 \pm 28.90$ | $+3.28 \pm 26.49$ (med $-1.9$) | $+0.19 \pm 38.18$ (med $+4.1$) | $-1.50$ (med $+2.4$) | $+0.43$ (med $+5.6$) | **$+2,248$** (med $+3,857$) | — | — |
| **1% inner 6-thread ($n = 5$§)** | $F / R / A$ | $+3.2 / -4.7 / +6.1$ | $+4.8 / -8.8 / +4.5$ | $-1.6 / +4.1 / +1.6$ (med $+14.9$) | $-1.7 / +2.3 / -0.1$ (med $+13.2$) | $-1.6 / +6.4 / +1.2$ | $-665 / -212 / \mathbf{+3,493}$ | — | $A: 0.24 / 0.39$ |
| **Blind outer S-02/06/10 (1%)** | $F / R / A$ | $+12.6 / +65.3 / -30.8$ | $-1.1 / -27.6 / -24.8$ | **+13.7 / +92.9** / $-6.0$ | **+12.8 / +93.8** / $-4.8$ | **+13.7 / +92.3** / $-6.7$ | $+38 / -1,319 / \mathbf{+1,391}$ | $6 / 6$ | $R\; s_e: 0.024^*$ |
| **Coupled SPaT GLOSA (1%)** | $F / R / A$ | $+20.6 / -60.1 / +15.9$ | $-8.5 / -20.3 / -7.2$ | **+29.2** / $-39.8$ / **+23.2** | **+25.4** / $-44.3$ / **+27.5** | **+29.2** / $-39.1$ / **+24.4** | $+230 / -1,599 / \mathbf{+3,849}$ | $6 / 6$ | $A: 0.11 / 0.25$ |
| **Coupled Eco-MPC (1%)**‡ | $F / R / A$ | $+5.0 / +12.6 / -36.0^\ddagger$ | $+26.8 / -16.0 / +26.3^\ddagger$ | $-21.8$ / **+28.6** / $-62.3^\ddagger$ | $-20.9$ / **+26.7** / $-59.2^\ddagger$ | $-21.9$ / **+24.0** / $-59.9^\ddagger$ | $+430 / +676 / -3,714$ | $6 / 6$ | $A: 0.10 / 0.28$ |

### Table S13b | Multi-Seed 1% ($n = 3$) and 10% Network Non-Additivity (Isolated Sum vs Simultaneous Portfolio)

| Suite | Regime | $\sum \Delta E_e$ (t) | Joint $\Delta E_e$ (t) | $s_e$ Swing (t) | $\sum \Delta E_m$ (t) | Joint $\Delta E_m$ (t) | $\sum I$ (t) | Joint $I$ (t) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **10% (526k, $k=1$)** | $F / R / A$ | $+70.2 / +470.9 / -9.9$ | $+40.9 / +177.8 / \mathbf{+18.1}$ | $-29.3 / -293.1 / \mathbf{+28.0}$ | $+22.4 / +128.9 / -101.3$ | $+4.1 / -14.1 / \mathbf{-36.6}$ | $+47.8 / +341.9 / +91.4$ | **$+36.8 / +191.9 / +54.7$** |
| 1% MSA Seed 3 ($k=8$) | $F / R / A$ | $+7.7 / -27.9 / +129.7$ | $+21.9 / -14.8 / +5.6$ | $+14.2 / +13.1 / -124.1$ | $-9.1 / -51.7 / +24.8$ | $+4.2 / -14.3 / +47.6$ | $+16.9 / +23.8 / +105.0$ | $+17.7 / -0.5 / -41.9$ |
| 1% MSA Seed 4 ($k=8$) | $F / R / A$ | $-40.9 / -74.9 / -178.6$ | $-16.1 / -63.0 / -18.3$ | $+24.9 / +11.9 / \mathbf{+160.3}$ | $-58.0 / -19.7 / -64.7$ | $-6.8 / -50.6 / -33.2$ | $+17.1 / -55.2 / -113.9$ | $-9.3 / -12.4 / \mathbf{+14.9}$ |
| 1% MSA Seed 6 ($k=8$) | $F / R / A$ | $+58.8 / -6.4 / +11.7$ | $+5.8 / -20.5 / \mathbf{+41.6}$ | $-53.0 / -14.2 / \mathbf{+30.0}$ | $+34.4 / -1.3 / +135.5$ | $+14.5 / -13.5 / \mathbf{-4.4}$ | $+24.4 / -5.1 / -123.8$ | $-8.7 / -7.1 / \mathbf{+46.0}$ |

*Note: §Seed 2 executed on a 4-thread host (strictly paired against same-host baseline $s_0$), whereas Seeds 1, 3, 4, 5 and 6 executed identically on 6-thread HPC nodes; both all-completed $n=6$ and homogeneous 6-thread $n=5$ summaries are reported without dropping any seed. Isolated 1% single-corridor units frequently achieve strict fixed-point convergence ($r_{\text{fp}} < 0.03$, e.g., Seed 3 M-01 $A$: $s_e$ $0.018$ and $s_m$ $0.006$, $I_A = +47.59\text{ t}$; Seed 4 M-01 $A$: $I_A = +34.78\text{ t}$).*

---

## Table S14 | Complete Registry of Unfavorable, Null and Boundary Findings

1. **Already-gridlocked blind arterial (Outer S-04, baseline $5/5$ collapsed)**: Discharge-protected control ($s_m$) halves standard eco-driving's penalty ($I = +498.2\text{ kg h}^{-1}$) yet remains **$+588.2\text{ kg h}^{-1}$** (median $+79.5\text{ kg h}^{-1}$) above baseline driving.
2. **Rare hyper-saturated outer development single seeds**: S-01 Seed 2 ($+3,994\text{ kg}$) and S-09 Seed 2 ($+2,877\text{ kg}$) pull the outer development clean-five $s_m$ mean to $+265.4\text{ kg}$ despite net-saving median $-4.30\text{ kg}$.
3. **Blind outer-ring protected GLOSA all-six mean**: $+100.6\text{ kg h}^{-1}$ (clean-five $-48.5\text{ kg}$, median $-0.75\text{ kg}$; $22/30$ runs improved, $p = 0.0427$) due to S-04 and one marginal collapse (S-02 Seed 2, $N_{\text{wait}} = 54$).
4. **Eco-MPC outer-Berlin smooth green release versus abrupt guard**: On blind clean-five corridors, smooth green release outperforms abrupt three-channel switching in median ($-11.1$ vs $-6.6\text{ kg h}^{-1}$) and collapse ($1/15$ vs $2/15$), although full guarding removed green release's lone inner-city collapse on M-06 ($0/39$).
5. **Luxembourg synthetic actuation DiD null**: $5/8$ positive (median $+1.22\text{ kg}$), mean $-0.78\text{ kg}$, $p = 0.641$ owing to fixed-timing outlier c01 ($+38.0$ vs $-0.8\text{ kg}$).
6. **Ingolstadt long semi-actuated cycles and Seed 1 deadlock**: Fixed-route Seed 1 baseline suffered $N_{\text{tp}} = 133$ teleports; whole-city fixed-route intensity contrast is noisy ($-0.90\text{ g km}^{-1}, p = 0.733$); unguarded red-phase gliding ($s_{\text{red}}$) slightly outperforms $s_m$ locally ($-2.91\text{ kg}, p = 0.0049$).
7. **Los Angeles 1% full-adaptation variance**: $\pm 252\text{–}342\text{ t day}^{-1}$ seed SD; transit-preference effect on full adaptation is statistically null (Welch $p = 0.778$), refuting Seed 1 alone; Los Angeles models public transit via teleportation without road-network buses.
8. **One-percent Berlin stochastic equilibrium floor ($n = 6$)**: One-percent sampling ($100\times$ scaling) imposes a $\pm 13\text{–}38\text{ t day}^{-1}$ seed SD ($F$: $I = -2.19 \pm 12.69\text{ t}$; $R$: $+12.46 \pm 30.18\text{ t}$ [$5/6$ $s_m$ save]; $A$: $+0.19 \pm 38.18\text{ t}$ [median $+4.12\text{ t}$, 3-km median $+3,857\text{ kg}$, $4/6$ save]; homogeneous 6-thread $n=5$: $A$ $I = +1.56 \pm 42.52\text{ t}$ [median $+14.88\text{ t}$, 3-km median $+4,922\text{ kg}$]) and $r_{\text{fp}} \approx 0.19\text{–}0.49$ on multi-corridor units—confirming why 10%-scale (526,111-agent) verification ($I_F = +26.2\text{ t}, I_A = +48.1\text{ t}$) is essential.
9. **Ten-percent dynamic rerouting baseline shift and tie**: Both 10% rerouting treatments ($15.9821$ vs $15.9834\text{ kt}$) sit $\sim 182\text{ t}$ below the single-seed 15-iteration rerouting baseline ($16.1648\text{ kt}$), yielding a $<0.008\%$ tie ($I = -1.29\text{ t}$ legacy / $-0.42\text{ t}$ road-class CV) even while $s_e$ evacuates $54.1\%$ of M-01 and adds $+14,911\text{ km}$ detour VKT.
10. **Coupled 1% GLOSA rerouting, blind full-adaptation and Eco-MPC fixed/full reversals**: Coupled GLOSA rerouting gives $I = -39.8\text{ t}$; blind outer full adaptation gives 24-h $I = -6.0\text{ t}$ inside the 1% floor despite $+1,391\text{ kg}$ 3-km savings; coupled Eco-MPC gives $I_F = -21.8\text{ t}$ and $I_A = -62.3\text{ t}$ because unmodified Eco-MPC collapses all three corridors ($+1,897\text{ kg}$ micro) and chokes $55\%$ of M-01 off-road while abrupt guarding leaves partial $2/3$ collapse on M-01.
11. **One-percent Seed 3 sub-additive full-adaptation swing**: Unlike 10% ($+28.0\text{ t}$), Seed 4 ($+160.3\text{ t}$) and Seed 6 ($+30.0\text{ t}$), Seed 3 displays a sub-additive $-124.1\text{ t}$ standard swing ($+129.7 \to +5.6\text{ t}$), showing strong non-additivity in $4/4$ suites and super-additive backfire in $3/4$.
12. **Ten-percent single-seed M-03 upper clamp**: Both policies reached $f_C = 1.10$ at $k = 1$; eliminated by $n = 3$ microscopic medians ($1.011 / 1.022$).
13. **Historical superseded monolithic archive (2026-10 to 2026-11)**: Preserved untouched on the archive server (62,415 initial bodies, 40,549.40 m connector diagnosis, 1 unresolved backward-position record); zero Paper 1 result extrapolates from those unexecuted monolithic runs.
