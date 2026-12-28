# Supplementary Information

**Title:** Local and network emission effects of eco-driving can diverge  
**Target journal:** *Nature Sustainability* (Article)  
**Contents:** Section 1 (Governing equations, Lean 4 proofs, exact prioritized control logic, complete-boundary verification and five-city technical inventory; Table S1); Section 2 (Berlin primary battleground ledgers, statistical test specifications, pre-registered out-of-sample binary closure, matched nonlinear Eco-MPC and common-seed signal counterfactuals; Tables S2–S5); Section 3 (Passenger fleet electrification, separated MOVESTAR fuel-model sensitivity, imperfect compliance and external city generalization; Tables S6–S9); Section 4 (Metropolitan Berlin coupling diagnostics, full per-arm traffic-service/collision/teleport ledger across 2,700 runs and consolidated registry of null and adverse findings; Tables S10–S11).

---

## Supplementary Section 1 | Physical Governing Equations, Exact Control Logic and Five-City Inventory

### 1.1 Exact physical identities and formal verification

Every mathematical symbol in the Article and Supplementary Information represents an explicit physical observable with fixed SI or transport units:

- **Spatial emission conservation:** Each simulated subnetwork partitions every road element into four disjoint physical domains—controlled normal links ($E_{\text{ctrl,n}}$), controlled internal intersection lanes ($E_{\text{ctrl,i}}$), surrounding buffer normal links ($E_{\text{buf,n}}$) and surrounding buffer internal lanes ($E_{\text{buf,i}}$), all measured in kg of hot tailpipe $\mathrm{CO_2}$ over the 07:00–08:00 scoring hour:

$$E_{\text{whole}} = \big(E_{\text{ctrl,n}} + E_{\text{ctrl,i}}\big) + \big(E_{\text{buf,n}} + E_{\text{buf,i}}\big)$$

- **Paired policy contrasts:** For matched policies $s \in \{s_0, s_e, s_{\text{red}}, s_m\}$ on the same corridor and random seed, $\Delta E_s = E_s - E_0$ (kg h$^{-1}$) is the emission change relative to driving without advice (negative indicates saving), $I = E_e - E_m$ is the improvement of discharge protection over original advice, $N = E_0 - E_m = -\Delta E_m$ is the net carbon saving over driving without advice, and $J = E_{\text{red}} - E_m$ is the incremental gain of full protection over red-phase gliding alone. These satisfy the exact algebraic identity:

$$I - N = \Delta E_e$$

Consequently, $I > 0$ implies a net saving over no advice ($N > 0$) if and only if $I > \Delta E_e$.

- **Activity–intensity–interaction decomposition:** For any spatial domain with total vehicle distance travelled $D_s > 0$ (veh-km) and distance-specific emission intensity $e_s = 10^3 E_s / D_s$ ($\text{g CO}_2\text{ km}^{-1}$; zero-distance idling retains positive mass $E_s$ while $e_s$ is undefined), the mass change $\Delta E = E_s - E_0$ (kg) decomposes identically without singularities into:

$$\Delta E = 10^{-3}\big(e_0\,\Delta D + D_0\,\Delta e + \Delta D\,\Delta e\big)$$

where $\Delta D = D_s - D_0$ and $\Delta e = e_s - e_0$.

- **Four-channel intersection discharge capacity law:** For an approach with $n_{\text{lane}} > 0$ discharge lanes, realized signal cycle period $T_s > 0$ (s), gross displayed green duration $G_s$ (s), startup lost time $L_s \ge 0$ (s, with effective discharging green $g_s = G_s - L_s > 0$) and steady saturation headway $h_s > 0$ (s veh$^{-1}$), maximum stop-line discharge capacity $C_s = (n_{\text{lane}}/T_s)(g_s/h_s)$ (veh s$^{-1}$) obeys:

$$\frac{C_s}{C_0} = \frac{T_0}{T_s}\,\frac{G_s - L_s}{G_0 - L_0}\,\frac{h_0}{h_s}, \qquad \ell(s) = 1 - \frac{C_s}{C_0} \approx \frac{\Delta h}{h_0} + \frac{\Delta L}{g_0} - \frac{\Delta G}{g_0} + \frac{\Delta T}{T_0}$$

All five algebraic identities (spatial additivity, activity–intensity decomposition, $I - N = \Delta E_e$, four-channel capacity ratio and first-order expansion) are machine-verified in Lean 4.37.1 (`FormalCapacityAndEmissionLaws.lean`, zero unproved tactics and zero non-standard axioms; provided in the Code and Data Reproducibility Release as a formal proof attachment).

### 1.2 Exact prioritized longitudinal control logic (code-equivalent specification)

All controllers act exclusively on equipped passenger vehicles while traversing declared controlled approach links and invoke native speed release (`setSpeed(-1)`) upon leaving controlled links (exceptions on vehicles that already exited the network are caught and logged). At each 0.5-s step, let $v$ (m s$^{-1}$) be current vehicle speed, $v_{\max}$ (m s$^{-1}$) the vehicle's current legal speed ceiling, $d$ (m) distance to the upcoming stop line within lookahead ($240\text{ m}$ heuristic controllers, $350\text{ m}$ GLOSA), $\tau_{\text{rem}}$ (s) remaining time in the current green phase, $\tau_{\text{red}}$ (s) predicted remaining time in the current red/yellow phase, $d_{\text{ldr}}$ (m) and $v_{\text{ldr}}$ (m s$^{-1}$) bumper gap and speed of the immediate leader, and $g_{\text{ldr}} = d_{\text{ldr}} / \max(v, 1.5)$ (s) net leader time gap. Branches execute strictly in the priority order listed below:

| Controller | Signal state | Priority branch condition | Executed speed target $v_{\text{cmd}}$ (m s$^{-1}$) |
|---|---|---|---|
| No advice ($s_0$) | Any | All steps | Native Krauss car-following (no command) |
| Original eco-driving ($s_e$) | No signal in 240 m | Free-flow cruising | Cap acceleration at $1.10\text{ m s}^{-2}$ up to $\min(v_{\max}, 13.5)$ |
| Original eco-driving ($s_e$) | Green (`G`/`g`) | 1. Predicted clearance $d/\max(v_{\max},1) \le \max(\tau_{\text{rem}}-0.5, 0)$ | Cap acceleration at $1.10\text{ m s}^{-2}$ up to $v_{\max}$ |
| Original eco-driving ($s_e$) | Green (`G`/`g`) | 2. Otherwise, if $d > 25\text{ m}$ | Coast at $1.60\text{ m s}^{-2}$ down to $7.0\text{ m s}^{-1}$ |
| Original eco-driving ($s_e$) | Red/yellow (`r`/`y`/`u`) | 1. Close stop ($d \le 20\text{ m}$) or stopped queue ($d_{\text{ldr}} < 18\text{ m}$ and $v_{\text{ldr}} < 2.0\text{ m s}^{-1}$) | Native Krauss handoff |
| Original eco-driving ($s_e$) | Red/yellow (`r`/`y`/`u`) | 2. Feasible glide: $7.0 \le v_g \le v_{\max} - 0.5$, where $v_g = d / \max(\tau_{\text{red}}+1.0, 0.5)$ | Decelerate at $1.60\text{ m s}^{-2}$ toward $v_g$ |
| Original eco-driving ($s_e$) | Red/yellow (`r`/`y`/`u`) | 3. Inside stopping envelope $d \le v^2/(2\times 1.60)+8.0$ and $v > 4.0\text{ m s}^{-1}$ | Coast at $1.60\text{ m s}^{-2}$ down to $3.5\text{ m s}^{-1}$ |
| Original eco-driving ($s_e$) | Red/yellow (`r`/`y`/`u`) | 4. Upstream cruise with $v_g > v_{\max}-0.5$ | Native handoff; otherwise trim at $1.20\text{ m s}^{-2}$ toward $\min(11.0, v_{\max})$ |
| Red-phase gliding ($s_{\text{red}}$) | No signal / Green / `u` | All steps | Zero intervention (native Krauss) |
| Red-phase gliding ($s_{\text{red}}$) | Red/yellow (`r`/`y`) | 1. $d \le 20\text{ m}$ or stopped queue ($d_{\text{ldr}} < 18\text{ m}, v_{\text{ldr}} < 2.0\text{ m s}^{-1}$) | Native Krauss handoff |
| Red-phase gliding ($s_{\text{red}}$) | Red/yellow (`r`/`y`) | 2. Feasible glide: $7.5 \le v_g \le v_{\max} - 0.5$ | Decelerate at $1.60\text{ m s}^{-2}$ toward $v_g$ |
| Red-phase gliding ($s_{\text{red}}$) | Red/yellow (`r`/`y`) | 3. Stopping envelope $d \le v^2/(2\times 1.60)+8.0$ and $v > 4.0\text{ m s}^{-1}$ | Coast at $1.60\text{ m s}^{-2}$ down to $3.5\text{ m s}^{-1}$; else native (no $11.0\text{ m s}^{-1}$ trim) |
| Discharge-protected ($s_m$) | Red/yellow (`r`/`y`) | **Pre-green release** (checked *before* $v_g$): $\tau_{\text{red}} \le 4.5\text{ s}$ and $d \le 140\text{ m}$ | Immediate native Krauss handoff |
| Discharge-protected ($s_m$) | Red/yellow (`r`/`y`) | **Leader-gap guard** (checked *inside* feasible-glide branch): $g_{\text{ldr}} > 2.6\text{ s}$ and $d \le 150\text{ m}$ | Immediate native Krauss handoff; otherwise follows $s_{\text{red}}$ |
| SPaT GLOSA ($s_{\text{GLOSA}}, s_{\text{GLOSA},m}$) | Any within 350 m | Computes green window using current switch prediction plus nominal cycle durations (0.5-s buffer) | Glide floor $4.5\text{ m s}^{-1}$ (bare) or $7.5\text{ m s}^{-1}$ plus green release, 4.5-s pre-green and 2.6-s gap guard (protected) |
| Nonlinear Eco-MPC (SLSQP) | Controlled edge (default) or $\le 100\text{ m}$ signal-gated | 12-step $\times$ 1.0-s finite-horizon nonlinear program (replan every 2.0 s) minimizing cubic cruise fuel / floored $v^2$ + accel + speed tracking + exponential headway barrier subject to linear speed/clearance bounds | Solved via SciPy SLSQP; evaluated in 4 variants: controlled-edge default, 100-m signal-gated, 100-m green-suspended, and 100-m 3-channel protected |

*Executed nonlinear Eco-MPC live solver telemetry across all 196 runs (M-01 and 13 held-out corridors): 4,133,228 successful SLSQP solves, 10,093,271 cached-plan reuses, 722 solver failures returning native fallback and 26,011 feasibility yields (live solve success rate 99.983%).*

### 1.3 Complete-boundary reconciliation across 2,700 microscopic runs

Across all 2,700 complete-boundary microscopic runs spanning seven experimental panels (Berlin, Ingolstadt and Luxembourg), four-stratum XML emission exports reconcile against simultaneous 0.5-s live vehicle trajectory sums within a maximum relative discrepancy of 0.191% (strictly below the 0.50% acceptance gate; Extended Data Fig. 1b). Across all 25 near-zero Berlin corridor–arm pairs ($|\Delta E| < 10\text{ kg}$), XML and live trajectory sums exhibit 0/25 sign flips (Extended Data Fig. 1c). Legacy 2D load-by-adoption (825 runs) and human-compliance (195 runs) sweeps in Extended Data Fig. 3a–b retain normal-road accounting and are separated from the 2,700 complete-boundary runs.

### Table S1 | Five-City Open-Access Benchmark Inventory, Licensing and Boundary Specifications

| City & dataset | Role in study | Scale & demand | Signal regime | Spatial boundary & buffer | Teleport setting | Emission / fleet source | Upstream license |
|---|---|---|---|---|---|---|---|
| Berlin `BeST` (SUMO) | Primary battleground (32 actuated corridors) | 100% weekday morning peak (06:30–08:00, scored 07:00–08:00) | Native actuated (+ 5-seed fixed clones on M-01–M-14) | 4-stratum (normal + internal); 750 m (M-01–M-14), 1,000 m (7 outer, 5 mid), 1,300 m (5 outer, 1 mid) | Congestion teleport disabled (`-1`); rare collision teleports logged (Table S11) | HBEFA 4.2-based in SUMO 1.25.0 mapped from 2022 Berlin KBA ($N=1.23\text{M}$); MOVESTAR v1.4 1-Hz check | Open Berlin / SUMO open data (upstream terms apply) |
| Berlin Open Berlin v6.4 (MATSim) | Metropolitan coupling & convergence audit | 1% (52.3k agents, 6 seeds) & 10% (526.1k agents, 5.08M legs) | Micro transfer ($f_C, f_v$) on M-01, M-03, M-05 | 4-stratum micro replacement on controlled links + 4 calibrated outside link models | MATSim queue model (no SUMO teleports) | HBEFA-consistent link speed/stop-and-go calibration (3,958 InTAS links) + UBA bus factor | GPL / CC-BY (TU Berlin VSP) |
| Ingolstadt `InTAS` (SUMO) | Full-city external replication (12 corridors) | 100% full city (22,571 peak vehicles) | Native signalization | 4-stratum full city | Official scenario settings preserved (logged Table 1 & S11) | SUMO HBEFA 4.2-based | Open-source (`silaslobo/InTAS`) |
| Luxembourg `LuST` (SUMO) | Full-city external replication & timing counterfactual (8 corridors) | 100% full city | Native fixed + synthetic actuated ($0.5$–$1.6\,G_{\text{nom}}$) | 4-stratum full city | Official 600-s teleport/delay settings preserved (logged Table 1 & S11) | SUMO HBEFA 4.2-based | Open-source (`lcodeca/LuSTScenario`) |
| Leipzig v1.3 & Los Angeles WSC v1.1 (MATSim) | Exogenous capacity-loss urban-form sensitivity (208 runs) | 1% scale (5 seeds default + LA $2\times 3$ transit sweeps) | Exogenous arterial capacity loss $\ell \in \{0.15, 0.25, 0.45\}$ | Full metropolitan network (road buses in Leipzig; teleported transit in LA) | MATSim queue model | Link speed/stop-and-go calibrated factors | Open-source MATSim scenarios |

---

## Supplementary Section 2 | Berlin Primary Battleground Ledgers and Pre-Registered Closure

### 2.1 Statistical inference specification by analysis unit

Within each corridor and treatment arm, paired differences against no advice ($s_0$) are first averaged across matched random seeds to obtain one independent corridor-level contrast before equal-weight cross-corridor inference. Two-sided Wilcoxon signed-rank tests (exact small-sample $p$-values for $n \le 20$) evaluate location shifts across corridors (Tables S2, S4, S5 and S8); paired $t$-tests and 95% $t$-intervals accompany skewed distributions; exact binomial sign tests and Clopper–Pearson intervals evaluate corridor win rates; and exact two-sided McNemar tests evaluate paired binary seed-level collapse endpoints in pre-registered panels (Table S3). Because congestion responses are strongly right-skewed, every cohort reports four distributional statistics jointly: corridor win rate, corridor median, equal-weight corridor mean and worst single corridor. No post-hoc outlier trimming or single-site deletion is performed.

### Table S2 | Complete 32-Corridor Berlin Panel (All Spatial Strata, Buffer Radii, $I$, $N$, Medians and $J$)

| Corridor | Role | Buf [m] | $n$ | $\max\rho_0$ | Orig $\Delta E_{\text{whole}}$ [kg] | Orig $\Delta E_{\text{ctrl}}$ [kg] | Red $\Delta E$ [kg] | Prot $\Delta E$ ($-N$) [kg] | Prot med [kg] | $I = E_e - E_m$ [kg] | $J = E_{\text{red}} - E_m$ [kg] | Peak halt (0 / e / m) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| M-01 | Dev | 750 | 20 | 0.915 | +1711.3 | -76.9 | -36.4 | -24.6 | -3.3 | +1735.8 | -11.8 | 109/864/99 |
| M-02 | Held-out | 750 | 5 | 0.484 | +11.6 | +12.9 | +154.3 | +0.1 | -0.2 | +11.5 | +154.2 | 79/78/81 |
| M-03 | Dev | 750 | 5 | 0.324 | +30.7 | +22.6 | +2.6 | +3.7 | +4.8 | +27.0 | -1.1 | 96/101/98 |
| M-04 | Held-out | 750 | 5 | 0.305 | +11.1 | +8.9 | -1.6 | -3.1 | -2.0 | +14.2 | +1.5 | 70/69/67 |
| M-05 | Dev | 750 | 5 | 0.296 | +9.0 | +9.2 | -2.9 | +1.0 | -2.4 | +8.0 | -3.9 | 84/85/86 |
| M-06 | Held-out | 750 | 5 | 0.287 | +1.6 | +2.8 | -5.7 | -1.6 | -1.0 | +3.2 | -4.1 | 54/54/53 |
| M-07 | Dev | 750 | 5 | 0.285 | +14.1 | +11.3 | -0.8 | +2.0 | +1.7 | +12.1 | -2.8 | 84/81/82 |
| M-08 | Held-out | 750 | 5 | 0.245 | +30.0 | +29.3 | -8.9 | -5.9 | -5.4 | +35.9 | -3.0 | 57/58/51 |
| M-09 | Dev | 750 | 5 | 0.204 | +17.9 | +14.5 | +0.4 | +3.5 | +2.7 | +14.5 | -3.1 | 73/71/71 |
| M-10 | Held-out | 750 | 5 | 0.201 | +11.6 | +10.7 | -4.7 | -0.8 | -0.8 | +12.4 | -4.0 | 38/41/40 |
| M-11 | Dev | 750 | 5 | 0.179 | +1.0 | +1.1 | -0.9 | +0.7 | +1.2 | +0.3 | -1.6 | 45/48/46 |
| M-12 | Held-out | 750 | 5 | 0.175 | +14.7 | +12.7 | -2.5 | -0.2 | +0.3 | +14.9 | -2.3 | 73/76/80 |
| M-13 | Dev | 750 | 5 | 0.166 | +13.7 | +15.2 | +3.2 | -0.1 | +1.3 | +13.8 | +3.3 | 116/118/112 |
| M-14 | Held-out | 750 | 5 | 0.141 | +17.5 | +17.0 | -2.9 | -0.2 | +1.6 | +17.7 | -2.7 | 82/81/86 |
| S-01 | Dev | 1000 | 5 | 1.713 | +26.1 | +16.9 | -4.8 | +763.1 | +3.0 | -737.0 | -767.9 | 104/108/536 |
| S-02 | Held-out | 1300 | 5 | 1.437 | +58.5 | +8.2 | +168.5 | -4.8 | -1.9 | +63.3 | +173.4 | 133/175/136 |
| S-03 | Dev | 1300 | 5 | 0.826 | +25.3 | +14.3 | +22.4 | -40.5 | -13.5 | +65.8 | +62.9 | 143/165/119 |
| S-04 | Held-out | 1300 | 5 | 0.783 | +1026.8 | -35.8 | +567.8 | +589.1 | +34.3 | +437.6 | -21.4 | 375/1040/827 |
| S-05 | Dev | 1000 | 5 | 0.765 | +17.0 | +11.1 | -5.5 | +5.7 | +7.2 | +11.3 | -11.1 | 89/90/92 |
| S-06 | Held-out | 1000 | 5 | 0.742 | -61.8 | +11.2 | +690.0 | -82.0 | -1.1 | +20.3 | +772.0 | 100/92/52 |
| S-07 | Dev | 1300 | 5 | 0.740 | -138.3 | +27.9 | -659.1 | -438.2 | +39.9 | +299.9 | -220.9 | 923/985/689 |
| S-08 | Held-out | 1000 | 5 | 0.689 | -456.9 | +6.6 | -210.3 | -582.8 | -9.7 | +125.9 | +372.5 | 379/225/47 |
| S-09 | Dev | 1300 | 5 | 0.686 | +148.1 | +16.8 | +211.8 | +578.7 | -8.4 | -430.6 | -366.9 | 121/202/617 |
| S-10 | Held-out | 1000 | 5 | 0.682 | +23.1 | +25.2 | -4.0 | -1.8 | +0.3 | +24.9 | -2.2 | 49/51/50 |
| S-11 | Dev | 1000 | 5 | 0.681 | +447.8 | -7.2 | +0.6 | -3.2 | -6.2 | +450.9 | +3.8 | 96/399/92 |
| S-12 | Held-out | 1000 | 5 | 0.644 | +19.5 | +19.1 | -7.1 | -0.8 | -0.4 | +20.3 | -6.3 | 92/93/93 |
| B-01 | Mid-sat | 1300 | 5 | 0.630 | +13.8 | +11.8 | -5.7 | +2111.4 | -4.3 | -2097.6 | -2117.1 | 115/117/1314 |
| B-02 | Mid-sat | 1000 | 5 | 0.606 | +34.0 | +26.0 | -2.9 | -0.6 | -2.3 | +34.6 | -2.3 | 98/170/102 |
| B-03 | Mid-sat | 1000 | 5 | 0.571 | +9.3 | +12.3 | -10.3 | -5.4 | -2.2 | +14.7 | -4.9 | 44/43/42 |
| B-04 | Mid-sat | 1000 | 5 | 0.548 | +48.9 | +49.1 | -4.7 | -6.2 | -6.4 | +55.1 | +1.5 | 60/63/60 |
| B-05 | Mid-sat | 1000 | 5 | 0.509 | +514.6 | +40.1 | +401.6 | -669.6 | -130.2 | +1184.2 | +1071.2 | 791/1177/354 |
| B-06 | Mid-sat | 1000 | 5 | 0.491 | -52.7 | +8.3 | -15.8 | -20.3 | -4.8 | -32.4 | +4.5 | 111/89/103 |

*Cohort distributional summary across independent Berlin test sets (equal-weight across corridors): Held-out 13 ($I>0$: 13/13, mean $+61.7\text{ kg}$, median $+20.3\text{ kg}$, Wilcoxon $p=0.00024$; $N>0$: 11/13, 9/13 site medians positive, mean $+7.3\text{ kg}$, median $+1.6\text{ kg}$, $p=0.0266$; jointly $I>0 \cap N>0$: 11/13). Prospective mid-saturation 6 ($I>0$: 4/6, mean $-140.2\text{ kg}$, median $+24.7\text{ kg}$; $N>0$: 5/6, 6/6 site medians positive, mean $-234.9\text{ kg}$, median $+5.8\text{ kg}$; jointly $I>0 \cap N>0$: 4/6). Combined 19 test corridors ($I>0$: 17/19, mean $-2.1\text{ kg}$, median $+20.3\text{ kg}$; $N>0$: 16/19, 15/19 site medians positive, equal-weight mean $-69.2\text{ kg}$, median $+1.8\text{ kg}$; jointly $I>0 \cap N>0$: 15/19). All 32 Berlin corridors ($I>0$: 28/32, mean $+44.8\text{ kg}$; $N>0$: 21/32, mean $-67.7\text{ kg}$; jointly positive: 20/32).*

### Table S2b | Focal Berlin Corridor M-01 Complete-Boundary Component Ablations ($n = 20$ Paired Seeds)

| Policy | Complete $\Delta E_{\text{whole}}$ mean (med) [kg] | Normal-only $\Delta E$ [kg] | Controlled $\Delta E_{\text{ctrl}}$ [kg] | Internal $\Delta E_{\text{int}}$ [kg] | $I$ vs orig [kg] | Peak halt [veh] | Uninserted [veh] | $\Delta G$ [s] | Bus delay [veh-s] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| No advice ($s_0$, reference) | 0.0 (0.0) | 0.0 | 0.0 | 0.0 | — | 108.5 | 10.4 | 0.00 | 0 |
| Original eco-driving ($s_e$) | +1711.3 (+2154.4) | +1725.9 | -76.9 | -14.6 | — | 864.5 | 426.6 | -2.08 | +50049 |
| Red-phase gliding ($s_{\text{red}}$) | -36.4 (-3.8) | -37.7 | +4.6 | +1.3 | +1747.7 | 82.7 | 0.4 | +0.43 | -1166 |
| Leader-gap guard only ($s_{\text{gap}}$) | -44.3 (-5.8) | -45.5 | +4.5 | +1.2 | +1755.6 | 67.5 | 0.2 | -0.60 | -1460 |
| Pre-green release only ($s_{\text{pre}}$) | -38.5 (-1.4) | -39.3 | +3.0 | +0.8 | +1749.7 | 81.4 | 0.6 | -0.12 | -1213 |
| Discharge-protected ($s_m$) | -24.6 (-3.3) | -24.4 | +1.2 | -0.1 | +1735.8 | 99.0 | 3.2 | -0.58 | -609 |
| SPaT GLOSA (bare) | -42.2 (-1.3) | -44.0 | +5.4 | +1.8 | +1753.5 | 66.2 | 0.2 | +1.55 | -1374 |
| SPaT GLOSA (protected) | -42.4 (-2.8) | -44.0 | +5.6 | +1.6 | +1753.7 | 67.4 | 0.1 | +0.77 | -1292 |

*Exact activity–intensity–interaction decompositions on M-01 under original eco-driving ($s_e$, $n=20$): (i) **Controlled zone** ($D_0=811.9\rightarrow D_e=348.8\text{ veh-km}$, $-57.05\%$): activity $-99.83\text{ kg}$, intensity $+82.05\text{ kg}$, interaction $-59.13\text{ kg}$ (exact sum $-76.91\text{ kg}$); (ii) **Complete subnetwork**: activity $-470.7\text{ kg}$, intensity $+3{,}359.9\text{ kg}$, interaction $-1{,}177.9\text{ kg}$ (exact sum $+1{,}711.3\text{ kg}$).*

### Table S3 | Pre-Registered Out-of-Sample Evaluation: Point Forecasts, Exact Seed-Level Binary Closure (`H1–H4`, `M1–M3`) and `B-01` Five-Seed Breakdown

**a. Frozen outer-6 forecasts vs complete-boundary observations ($n = 5$ seeds per corridor, 30 paired seeds):**

| Corridor | $\max\rho_0$ | Obs orig [kg] | Pred $P_0$ [kg] | Pred $P$ [kg] | Obs prot [kg] | Pred $P_0$ prot [kg] | Obs $I$ [kg] | Orig comp150 rate (obs / $P_0$ / $P$) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| S-02 | 1.437 | +58.5 | +102.5 | +103.5 | -4.8 | -16.6 | +63.3 | 0.20 / 0.214 / 0.216 |
| S-04 | 0.783 | +1026.8 | +97.8 | +105.9 | +589.1 | -15.8 | +437.6 | 1.00 / 0.203 / 0.222 |
| S-06 | 0.742 | -61.8 | +97.5 | +104.1 | -82.0 | -15.8 | +20.3 | 0.00 / 0.202 / 0.217 |
| S-08 | 0.689 | -456.9 | +97.1 | +89.5 | -582.8 | -15.8 | +125.9 | 0.20 / 0.201 / 0.184 |
| S-10 | 0.682 | +23.1 | +97.0 | +109.9 | -1.8 | -15.7 | +24.9 | 0.00 / 0.201 / 0.231 |
| S-12 | 0.644 | +19.4 | +96.8 | +100.2 | -0.8 | -15.7 | +20.3 | 0.00 / 0.201 / 0.208 |

*Outer-6 point forecast accuracy (complete boundary): Observed cohort mean $+101.53\text{ kg}$ vs $+98.10\text{ kg}$ ($P_0$) and $+102.16\text{ kg}$ ($P$), masking severe single-site cancellation—per-corridor MAE is **306.25 kg ($P_0$) and 307.59 kg ($P$)** versus **274.40 kg** for a zero-change baseline. Exact original seed-level binary composite endpoint (uninserted entry backlog $\ge 50$ or $\Delta E \ge 150\text{ kg}$; 7/30 events, identical under normal-only and four-stratum boundaries): within-corridor averaged Brier $= 0.1795$ ($P_0$) and $0.1784$ ($P$) versus training-set constant rate $0.1800$; seed-level AUROC $= 0.795$ ($P_0$) and $0.640$ ($P$). Exact McNemar closure on outer-6 composite events: H1 (orig vs base) $n_{0\to 1}=2, n_{1\to 0}=2, p=1.00$; H3 (prot vs orig) $0$ vs $2$, $p=0.50$; H4 (prot vs base) $0$ vs $2$, $p=0.50$. Prospective mid-band 6 composite McNemar closure (`M1–M3`): orig vs base $2$ vs $1$ ($p=1.00$); prot vs orig $1$ vs $1$ ($p=1.00$); prot vs base $2$ vs $1$ ($p=1.00$).*

**b. Individual-seed breakdown of prospective mid-saturation corridor `B-01` (exact 3 of 5 seeds save carbon under discharge protection):**

| Seed | Original $\Delta E$ [kg] | Protected $\Delta E$ [kg] | Protected peak halt [veh] | Protected uninserted [veh] | Protected collisions / teleports | Outcome under protection |
|---:|---:|---:|---:|---:|---|---|
| 1001 | +12.86 | -4.30 | 126 | 0 | 1 / 1 | Net saving |
| 1002 | +21.19 | -8.13 | 120 | 0 | 0 / 0 | Net saving |
| 1003 | +4.97 | -19.09 | 112 | 0 | 0 / 0 | Net saving |
| 1004 | +14.50 | +10583.04 | 6,104 | 2,285 | 0 / 0 | Tail gridlock bifurcation |
| 1005 | +15.41 | +5.44 | 108 | 0 | 0 / 0 | Slight increase |

### Table S4 | Matched-Scope Nonlinear Eco-MPC (SLSQP) Across 13 Held-Out Corridors & M-01

| Evaluation panel | Controlled-edge default $\Delta E$ [kg] | Matched 100-m $\Delta E$ [kg] | 100-m Green-suspended $\Delta E$ ($I$ vs 100 m) [kg] | 100-m 3-ch protected $\Delta E$ ($I$ vs 100 m) [kg] |
|---|---:|---:|---:|---:|
| Held-out 13 corridors (mean; $n=3$ seeds) | +1973.5 | +2079.2 | +14.6 (+2064.7) | +70.5 (+2008.7) |
| Held-out 13 corridors (median; $n=3$ seeds) | +1936.7 | +2355.6 | -12.4 (+2251.7) | -4.5 (+2181.0) |
| Focal corridor M-01 (mean; $n=10$ seeds) | +3754.9 | +3527.9 | +774.7 (+2753.2) | +517.9 (+3009.9) |

### Table S5 | Exact Common-Seed Fixed-Time Signal Counterfactual DiD (Inner Berlin, 14 Corridors)

Every corridor row below pairs native actuated and five-seed-calibrated fixed-time runs strictly over **identical random seeds** ($n = 10$ common seeds on M-01, $n = 5$ on M-02 to M-14; 450 complete-boundary static runs), guaranteeing exact row identity $\mathrm{DiD} = \Delta E_{\text{act}} - \Delta E_{\text{fix}}$. Replacing actuated signals with fixed plans eliminates median effective green shrinkage ($-1.52\text{ s}$ to $-0.03\text{ s}$, $p=0.375$) and yields an actuated-minus-fixed DiD of median $+10.86\text{ kg}$ (mean $+70.27\text{ kg}$; $+9.91\text{ kg}$ excluding M-01; 12/14 positive, two-sided Wilcoxon $p = 0.00855$).

| Corridor | Common seeds $n$ | Actuated orig $\Delta E$ [kg] | Fixed-time orig $\Delta E$ [kg] | Exact DiD (Act $-$ Fix) [kg] | Fixed-time prot $\Delta E$ [kg] |
|---|---:|---:|---:|---:|---:|
| M-01 | 10 | +1593.8 | +738.9 | +854.9 | -2.5 |
| M-02 | 5 | +11.6 | +3.6 | +8.0 | -0.8 |
| M-03 | 5 | +30.7 | -3.6 | +34.3 | -2.7 |
| M-04 | 5 | +11.1 | -1.0 | +12.1 | -2.1 |
| M-05 | 5 | +9.0 | -1.4 | +10.4 | -0.6 |
| M-06 | 5 | +1.6 | -7.6 | +9.2 | -3.8 |
| M-07 | 5 | +14.1 | +35.6 | -21.5 | +0.0 |
| M-08 | 5 | +30.0 | +0.9 | +29.2 | -4.8 |
| M-09 | 5 | +17.9 | +4.4 | +13.5 | -3.6 |
| M-10 | 5 | +11.6 | +6.7 | +4.9 | -0.9 |
| M-11 | 5 | +1.0 | +1.5 | -0.5 | +0.4 |
| M-12 | 5 | +14.7 | +3.3 | +11.4 | -1.9 |
| M-13 | 5 | +13.7 | +7.3 | +6.4 | -1.8 |
| M-14 | 5 | +17.5 | +5.9 | +11.6 | +0.3 |

---

## Supplementary Section 3 | Electrification, MOVESTAR Sensitivity, Compliance and External Cities

### Table S6 | Complete-Boundary Four-Stage Passenger Electrification, Vehicle-Side Traction Power and Mixed-Lane Bus Delay

| Corridor & passenger fleet | Policy | $\Delta E_{\mathrm{CO_2}}$ [kg] | $\Delta E_{\text{elec}}$ [kWh] | $\Delta \mathrm{NO_x}$ [g] | Vehicle 95th-pct $\Delta P_{\text{veh}}^{95}$ [kW] | Vehicle 5-min peak $\Delta P_{\text{veh}}^{\text{5m}}$ [kW] | Bus $\Delta \mathrm{CO_2}$ [kg] | Bus delay [veh-s] |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| M-01 · 2022 fleet (1.7% BEV) | Original | +1593.8 | +13.96 | +1654.7 | +16.9 | +17.6 | +76.59 | +47091 |
| M-01 · 2022 fleet (1.7% BEV) | Protected | -82.6 | -0.70 | -82.8 | -0.8 | -0.7 | -1.37 | -2595 |
| M-01 · 25% passenger BEV | Original | +1260.8 | +189.51 | +1590.4 | +270.0 | +290.3 | +76.59 | +47091 |
| M-01 · 25% passenger BEV | Protected | -64.8 | -9.16 | -88.9 | -20.1 | -25.4 | -1.37 | -2595 |
| M-01 · 50% passenger BEV | Original | +853.3 | +410.56 | +1137.2 | +662.3 | +716.2 | +76.59 | +47091 |
| M-01 · 50% passenger BEV | Protected | -41.7 | -20.80 | -61.8 | -56.6 | -64.4 | -1.37 | -2595 |
| M-01 · 100% passenger BEV | Original | +76.6 | +830.19 | +190.1 | +1412.7 | +1489.9 | +76.59 | +47091 |
| M-01 · 100% passenger BEV | Protected | -1.4 | -41.05 | -10.0 | -121.4 | -115.9 | -1.37 | -2595 |
| M-08 · 2022 fleet (1.7% BEV) | Original | +30.0 | +0.21 | +22.8 | +0.8 | +0.2 | -0.19 | -28 |
| M-08 · 2022 fleet (1.7% BEV) | Protected | -5.9 | -0.05 | -8.9 | +0.2 | +0.3 | -0.15 | +33 |
| M-08 · 25% passenger BEV | Original | +22.1 | +2.80 | +11.8 | +4.9 | +2.7 | -0.19 | -28 |
| M-08 · 25% passenger BEV | Protected | -3.8 | -1.15 | -1.3 | -3.2 | -3.2 | -0.15 | +33 |
| M-08 · 50% passenger BEV | Original | +14.7 | +5.36 | +10.4 | +7.1 | +6.8 | -0.19 | -28 |
| M-08 · 50% passenger BEV | Protected | -3.0 | -1.57 | -4.2 | -7.2 | -7.9 | -0.15 | +33 |
| M-08 · 100% passenger BEV | Original | -0.2 | +10.21 | -0.1 | +9.9 | +19.0 | -0.19 | -28 |
| M-08 · 100% passenger BEV | Protected | -0.2 | -2.71 | -0.0 | -2.0 | -7.6 | -0.15 | +33 |

*Note: On-board power metrics measure aggregate vehicle-side electric traction plus auxiliary draw (kW), not electrical distribution-substation load. Bus delay metrics measure vehicle-level time loss on mixed arterial lanes, not passenger-occupancy-weighted equity.*

### Table S6b | Separated MOVESTAR v1.4 1-Hz Passenger-Car Fuel-Model Sensitivity (Baseline Fleet Only)

| Corridor | Policy | HBEFA 4.2 total $\Delta E_{\mathrm{CO_2}}$ [kg] | MOVESTAR v1.4 1-Hz passenger-car $\Delta E_{\mathrm{CO_2}}$ [kg] | Direction agreement |
|---|---|---:|---:|---|
| M-01 | Original | +1593.8 | +1038.0 | Same sign |
| M-01 | Protected | -82.6 | -45.9 | Same sign |
| M-08 | Original | +30.0 | +29.5 | Same sign |
| M-08 | Protected | -5.9 | -7.5 | Same sign |

*MOVESTAR v1.4 (`arXiv:2008.04986`, light-duty vehicle type 2) rescores 1-Hz passenger-car trajectories offline as an independent US fuel-model sensitivity check and is reported separately from battery-electric traction totals.*

### Table S7 | Equipment Penetration vs Voluntary Human Compliance (1.0-s Reaction Lag, 0.5 m s$^{-1}$ Speed Noise; 195 Legacy Normal-Road Runs)

| Corridor | Equipment $p$ | Compliance $c$ | Effective $p_{\text{eff}}$ | Original mean (med) [kg] | Protected mean (med) [kg] | Strict collapses (orig / prot, /5) |
|---|---:|---:|---:|---:|---:|---|
| M-01 | 0.5 | 0.4 | 0.20 | -154.3 (+9.8) | -4.5 (-1.5) | 0 / 1 |
| M-01 | 0.5 | 0.7 | 0.35 | +328.7 (+28.4) | -171.2 (-7.8) | 2 / 0 |
| M-01 | 0.5 | 1.0 | 0.50 | +147.7 (+29.9) | -166.7 (-3.9) | 1 / 0 |
| M-01 | 1.0 | 0.4 | 0.40 | -133.2 (+18.7) | -158.4 (-0.1) | 0 / 0 |
| M-01 | 1.0 | 0.7 | 0.70 | +357.7 (+286.9) | +8.0 (-3.2) | 2 / 0 |
| M-01 | 1.0 | 1.0 | 1.00 | +833.3 (+116.1) | -172.8 (-6.0) | 2 / 0 |
| M-02 | 0.5 | 0.4 | 0.20 | +12.7 (+15.0) | +2.3 (-0.1) | 0 / 0 |
| M-02 | 0.5 | 0.7 | 0.35 | +18.3 (+18.7) | +3.6 (+2.9) | 0 / 0 |
| M-02 | 0.5 | 1.0 | 0.50 | +27.0 (+27.2) | +3.7 (+3.1) | 0 / 0 |
| M-02 | 1.0 | 0.4 | 0.40 | +433.7 (+21.5) | +4.2 (+5.4) | 1 / 0 |
| M-02 | 1.0 | 0.7 | 0.70 | +33.8 (+34.0) | +0.1 (+0.5) | 0 / 0 |
| M-02 | 1.0 | 1.0 | 1.00 | +46.3 (+44.2) | +0.9 (-1.8) | 0 / 0 |
| M-08 | 0.5 | 0.4 | 0.20 | +16.6 (+15.8) | +2.5 (+1.9) | 0 / 0 |
| M-08 | 0.5 | 0.7 | 0.35 | +24.7 (+24.2) | -1.3 (-2.2) | 0 / 0 |
| M-08 | 0.5 | 1.0 | 0.50 | +32.9 (+33.1) | -2.2 (-0.1) | 0 / 0 |
| M-08 | 1.0 | 0.4 | 0.40 | +29.0 (+30.1) | -0.0 (-0.5) | 0 / 0 |
| M-08 | 1.0 | 0.7 | 0.70 | +44.0 (+44.3) | -0.7 (-1.3) | 0 / 0 |
| M-08 | 1.0 | 1.0 | 1.00 | +55.5 (+52.9) | -1.7 (-2.2) | 0 / 0 |

### Table S8 | Full-City Ingolstadt (12 Corridors) and Luxembourg (8 Corridors) Complete-Boundary Replication

| City, timing & regime | Policy | $n_{\text{corr}}$ | Complete $\Delta E$ mean (med) [kg] | Normal-only $\Delta E$ [kg] | $\Delta e$ [g km$^{-1}$] | $I$ [kg] | Corridor wins ($I>0$ / $N>0$ / Joint) |
|---|---|---:|---:|---:|---:|---:|---|
| Ingolstadt native (F) | Original | 12 | -129.9 (-194.7) | -131.4 | -1.71 | — | — |
| Ingolstadt native (F) | Red-only | 12 | -59.8 (-78.6) | -58.0 | -0.91 | -70.2 | — |
| Ingolstadt native (F) | Protected | 12 | -75.6 (-78.5) | -73.5 | -0.96 | -54.3 | 6/12 · 7/12 · **5/12** |
| Ingolstadt native (F) | SPaT GLOSA | 12 | -64.8 (-34.0) | -64.0 | -1.04 | -65.2 | — |
| Ingolstadt native (R) | Original | 12 | +96.7 (+123.4) | +90.1 | +1.71 | — | — |
| Ingolstadt native (R) | Red-only | 12 | +33.4 (+50.4) | +32.0 | +0.47 | +63.3 | — |
| Ingolstadt native (R) | Protected | 12 | +79.3 (+76.3) | +77.2 | +0.98 | +17.4 | 7/12 · 2/12 · **2/12** |
| Ingolstadt native (R) | SPaT GLOSA | 12 | +24.6 (+29.8) | +24.1 | +0.58 | +72.1 | — |
| Luxembourg native fixed (F) | Original | 8 | -284.4 (-251.0) | -296.0 | -2.56 | — | — |
| Luxembourg native fixed (F) | Red-only | 8 | -354.4 (-306.9) | -368.8 | -3.83 | +70.0 | — |
| Luxembourg native fixed (F) | Protected | 8 | -338.8 (-257.1) | -351.5 | -3.46 | +54.4 | 5/8 · 8/8 · **5/8** |
| Luxembourg native fixed (R) | Original | 8 | -54.1 (-59.2) | -49.3 | +0.48 | — | — |
| Luxembourg native fixed (R) | Red-only | 8 | -96.4 (-80.4) | -88.4 | +0.45 | +42.3 | — |
| Luxembourg native fixed (R) | Protected | 8 | -57.2 (-65.4) | -52.5 | +0.77 | +3.1 | 3/8 · 7/8 · **3/8** |
| Luxembourg synthetic actuated (F) | Original | 8 | -254.9 (-225.8) | -242.8 | -1.29 | — | — |
| Luxembourg synthetic actuated (F) | Red-only | 8 | -228.1 (-245.2) | -206.1 | -0.74 | -26.8 | — |
| Luxembourg synthetic actuated (F) | Protected | 8 | -167.7 (-116.1) | -148.3 | -0.54 | -87.1 | 3/8 · 6/8 · **3/8** |
| Luxembourg synthetic actuated (R) | Original | 8 | +218.1 (+224.3) | +202.8 | +0.44 | — | — |
| Luxembourg synthetic actuated (R) | Red-only | 8 | +76.8 (+81.8) | +68.8 | -0.16 | +141.3 | — |
| Luxembourg synthetic actuated (R) | Protected | 8 | +125.0 (+123.7) | +115.2 | -0.04 | +93.1 | 7/8 · 0/8 · **0/8** |

- **Luxembourg timing counterfactual DiD (Synthetic actuated $-$ Native fixed, F):** mean $+29.6\text{ kg}$ (median $+3.2\text{ kg}$, 4/8 positive, Wilcoxon $p = 1.0000$).
- **Luxembourg timing counterfactual DiD (Synthetic actuated $-$ Native fixed, R):** mean $+272.2\text{ kg}$ (median $+283.5\text{ kg}$, 8/8 positive, Wilcoxon $p = 0.0078$).
- **Outside link stop-and-go calibration:** Five-fold cross-validation across 3,958 active 0.5-s simulated Ingolstadt links (77,586 veh-km; simulated micro reference, not empirical field counts) improves out-of-fold link $\mathrm{CO_2}$ $R^2$ from 0.562 to 0.670.

### Table S9 | Cross-City Exogenous Capacity-Loss Sensitivity (Leipzig & Los Angeles, 208 MATSim Runs)

| City & mode-preference panel | Seeds | $(\beta_{\text{PT}}, \beta_{\text{car}})$ | Fixed slope [t day$^{-1}$ $\ell^{-1}$] | Reroute slope [t day$^{-1}$ $\ell^{-1}$] | Reroute absorbed | Full-adapt. at $\ell=0.25$ [t $\pm$ SD] |
|---|---:|---|---:|---:|---:|---:|
| Leipzig default (road-network transit) | 5 | $(-0.3, -0.5)$ | +89.3 $\pm$ 7.0 | +20.1 $\pm$ 40.8 | 77.5% | −27.7 $\pm$ 14.1 ($p=0.012$) |
| Los Angeles default (teleported transit) | 5 | $(-3.0, +0.5)$ | +889.6 $\pm$ 87.2 | +551.9 $\pm$ 133.7 | 38.0% | +90.5 $\pm$ 252.3 |
| Los Angeles intermediate transit sweep | 3 | $(-1.5, 0.0)$ | +901.5 $\pm$ 141.2 | +505.4 $\pm$ 202.5 | 43.9% | +48.3 $\pm$ 66.7 |
| Los Angeles Leipzig-matched transit sweep | 3 | $(-0.3, -0.5)$ | +841.6 $\pm$ 75.2 | +400.8 $\pm$ 231.2 | 52.4% | +20.9 $\pm$ 342.3 (Welch $p=0.778$) |

---

## Supplementary Section 4 | Metropolitan Coupling Diagnostics, Complete Per-Arm Service Ledger and Negative-Findings Registry

### Table S10 | Coupled Berlin Metropolitan Propagation, Four-Model Robustness and 40-Iteration Convergence Trace

**a. Summary across 10%-scale (526,111 agents) and 1%-scale (52,263 agents, 6 seeds) Open Berlin configurations:**

| Coupled Berlin configuration | Regime | Orig $\Delta E_{24\text{h}}$ [t] | Prot $\Delta E_{24\text{h}}$ [t] | Paired $I$ (car) [t] | Paired $I$ (with transit) [t] | 3-km peak $I$ ($N$) [kg] | Final $r_{\text{fp}}$ (orig / prot) | Status |
|---|---|---:|---:|---:|---:|---:|---|---|
| **10% Berlin (complete 4-stratum, primary)** | Fixed (F) | +32.53 | +2.84 | +29.69 | +29.69 | +3,228 (+104) | 0.000 / 0.000 (0-iter) | Deterministic propagation |
| **10% Berlin (40 iters $\times$ 6 outer, complete 4-stratum)** | Full adapt. (A) | +32.17 | +36.04 | -3.86 | +2.75 | -1,234 (+60) | 0.0691 (k=6) / **0.0253 (k=3)** | Bounded sensitivity only (asymmetric convergence) |
| 10% Berlin (normal-only reference) | Fixed (F) | +28.14 | +1.92 | +26.22 | +26.20 | +3,189 | 0.000 / 0.000 | Deterministic reference |
| 10% Berlin (15 iters $\times$ 3 outer reference) | Rerouting (R) | −182.68 | −181.39 | −1.29 | −1.05 | −779 | 0.074 / 0.072 | Unconverged sensitivity |
| 10% Berlin (15 iters $\times$ 3 outer reference) | Full adapt. (A) | +18.59 | −29.54 | +48.13 | +47.05 | +2,470 | 0.080 / 0.117 | Unconverged sensitivity |
| 1% Berlin ($n=6$ seeds, 40 iters $\times$ 8 outer) | Fixed (F) | +6.71 $\pm$ 17.24 | +8.90 $\pm$ 20.56 | −2.19 $\pm$ 12.69 | −2.19 | −679 | 0.15 / 0.02 | 1% stochastic floor |
| 1% Berlin ($n=6$ seeds, 40 iters $\times$ 8 outer) | Rerouting (R) | +2.40 $\pm$ 42.50 | −10.06 $\pm$ 27.52 | +12.46 $\pm$ 30.18 | +14.00 | −34 | 0.29 / 0.44 | Unconverged (11/12 > 0.03) |
| 1% Berlin ($n=6$ seeds, 40 iters $\times$ 8 outer) | Full adapt. (A) | +3.47 $\pm$ 28.90 | +3.28 $\pm$ 26.49 | +0.19 $\pm$ 38.18 | +0.43 | +2,248 | 0.24 / 0.40 | Noise-dominated ($\pm 38.2\text{ t}$ floor) |

*Four-model outside link-emission robustness on 10% Berlin fixed-route propagation ($F$): state-dependent $I = +29.69$, constant-speed $I = +29.66$, five-fold CV global bounded $I = +30.96$ and road-class bounded $I = +28.70\text{ t day}^{-1}$ (all four within $\pm 4.3\%$; citywide $N = -2.43$ to $-2.84\text{ t day}^{-1}$, 3-km peak $N = +0.10\text{ t}$).*

**b. Pass-by-pass trace for 10% Berlin full adaptation (strictly separating synchronous passes 1–3 from held passes 4–6):**

| Original pass $k$ | Protected pass used | Pairing regime | Orig $r_{\text{fp}}$ | Orig step | Prot $r_{\text{fp}}$ | Prot step | Paired $I$ (car) [t] | Paired $I$ (with transit) [t] |
|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | 1 | Synchronous ($k_{\text{orig}} = k_{\text{prot}}$) | 0.5500 | 0.5500 | 0.1620 | 0.1620 | +10.35 | +6.84 |
| 2 | 2 | Synchronous ($k_{\text{orig}} = k_{\text{prot}}$) | 0.1106 | 0.0657 | 0.1479 | 0.0879 | +134.71 | +137.92 |
| 3 | 3 | Synchronous ($k_{\text{orig}} = k_{\text{prot}}$) | 0.1224 | 0.0537 | 0.0253 | 0.0111 | -45.08 | -41.92 |
| 4 | 3 | Held (prot fixed at pass 3) | 0.0980 | 0.0346 | 0.0253 | 0.0111 | +166.02 | +168.06 |
| 5 | 3 | Held (prot fixed at pass 3) | 0.0770 | 0.0230 | 0.0253 | 0.0111 | +143.94 | +148.94 |
| 6 | 3 | Held (prot fixed at pass 3) | 0.0691 | 0.0180 | 0.0253 | 0.0111 | -3.86 | +2.75 |

### Table S11 | Complete Per-Arm Traffic-Service, Uninserted-Demand, Collision and Teleport Ledger (All 7 Complete-Boundary Panels, 2,700 Runs)

| Panel | Signal / Regime / Fleet / Policy | Runs | Loaded | Inserted | Arrived / Fin. | Running / Unfin. | Uninserted mean (max) | Collisions sum (runs>0) | Teleports sum (mean or runs>0) |
|---|---|---:|---:|---:|---:|---:|---|---:|---|
| Berlin 26 core | act · F · 2022 · Red-only | 145 | 10,951.1 | 10,859.6 | 10,282.1 | 577.5 | 57.1 (1,391) | 1 (1) | 1 (1 runs) |
| Berlin 26 core | act · F · 2022 · Gap-guard only | 145 | 10,951.1 | 10,864.6 | 10,287.5 | 577.1 | 52.0 (1,201) | 1 (1) | 1 (1 runs) |
| Berlin 26 core | act · F · 2022 · Pre-green only | 145 | 10,951.1 | 10,866.6 | 10,316.9 | 549.8 | 50.0 (1,511) | 3 (3) | 3 (3 runs) |
| Berlin 26 core | act · F · 2022 · Protected | 145 | 10,951.1 | 10,861.9 | 10,285.5 | 576.4 | 54.7 (1,325) | 1 (1) | 1 (1 runs) |
| Berlin 26 core | act · F · 2022 · Original | 145 | 10,951.1 | 10,788.4 | 10,104.5 | 684.0 | 128.2 (1,536) | 3 (3) | 3 (3 runs) |
| Berlin 26 core | act · F · 2022 · GLOSA bare | 115 | 8,819.2 | 8,732.6 | 8,273.8 | 458.8 | 52.7 (1,404) | 2 (2) | 2 (2 runs) |
| Berlin 26 core | act · F · 2022 · GLOSA prot | 115 | 8,819.2 | 8,735.3 | 8,282.3 | 453.0 | 50.0 (1,523) | 1 (1) | 1 (1 runs) |
| Berlin 26 core | act · F · 2022 · No advice | 145 | 10,951.1 | 10,871.6 | 10,315.9 | 555.8 | 45.0 (1,179) | 3 (3) | 3 (3 runs) |
| Berlin Eco-MPC | act · F · 2022 · Eco-MPC default | 49 | 9,154.0 | 8,673.5 | 7,152.0 | 1,521.5 | 446.3 (1,365) | 0 (0) | 0 (0 runs) |
| Berlin Eco-MPC | act · F · 2022 · Eco-MPC 3-ch | 49 | 9,154.0 | 9,008.4 | 8,418.7 | 589.7 | 111.4 (1,398) | 1 (1) | 1 (1 runs) |
| Berlin Eco-MPC | act · F · 2022 · Eco-MPC green-rel | 49 | 9,154.0 | 8,997.7 | 8,405.2 | 592.5 | 122.1 (1,300) | 0 (0) | 0 (0 runs) |
| Berlin Eco-MPC | act · F · 2022 · Eco-MPC 100m | 49 | 9,154.0 | 8,722.9 | 7,162.1 | 1,560.8 | 396.9 (1,379) | 0 (0) | 0 (0 runs) |
| Berlin-14 static-5 | fix5 · F · 2022 · Red-only | 75 | 7,545.4 | 7,513.8 | 7,166.3 | 347.5 | 0.2 (1) | 2 (2) | 2 (2 runs) |
| Berlin-14 static-5 | fix5 · F · 2022 · Protected | 75 | 7,545.4 | 7,512.2 | 7,158.6 | 353.6 | 1.7 (113) | 3 (3) | 3 (3 runs) |
| Berlin-14 static-5 | fix5 · F · 2022 · Original | 75 | 7,545.4 | 7,488.6 | 7,074.5 | 414.2 | 25.3 (753) | 1 (1) | 1 (1 runs) |
| Berlin-14 static-5 | fix5 · F · 2022 · GLOSA bare | 75 | 7,545.4 | 7,507.5 | 7,135.1 | 372.4 | 6.5 (173) | 1 (1) | 1 (1 runs) |
| Berlin-14 static-5 | fix5 · F · 2022 · GLOSA prot | 75 | 7,545.4 | 7,511.1 | 7,150.2 | 360.9 | 2.9 (200) | 2 (2) | 2 (2 runs) |
| Berlin-14 static-5 | fix5 · F · 2022 · No advice | 75 | 7,545.4 | 7,512.2 | 7,156.8 | 355.4 | 1.7 (111) | 3 (3) | 3 (3 runs) |
| Berlin BEV sweep | act · F · 2022 · Protected | 15 | 6,743.0 | 6,704.7 | 6,439.5 | 265.3 | 0.3 (1) | 0 (0) | 0 (0 runs) |
| Berlin BEV sweep | act · F · 2022 · Original | 15 | 6,743.0 | 6,430.8 | 5,687.7 | 743.1 | 274.2 (759) | 0 (0) | 0 (0 runs) |
| Berlin BEV sweep | act · F · 2022 · No advice | 15 | 6,743.0 | 6,691.2 | 6,378.2 | 313.0 | 13.8 (206) | 0 (0) | 0 (0 runs) |
| Berlin BEV sweep | act · F · BEV25 · Protected | 15 | 6,743.0 | 6,704.7 | 6,439.5 | 265.3 | 0.3 (1) | 0 (0) | 0 (0 runs) |
| Berlin BEV sweep | act · F · BEV25 · Original | 15 | 6,743.0 | 6,430.8 | 5,687.7 | 743.1 | 274.2 (759) | 0 (0) | 0 (0 runs) |
| Berlin BEV sweep | act · F · BEV25 · No advice | 15 | 6,743.0 | 6,691.2 | 6,378.2 | 313.0 | 13.8 (206) | 0 (0) | 0 (0 runs) |
| Berlin BEV sweep | act · F · BEV50 · Protected | 15 | 6,743.0 | 6,704.7 | 6,439.5 | 265.3 | 0.3 (1) | 0 (0) | 0 (0 runs) |
| Berlin BEV sweep | act · F · BEV50 · Original | 15 | 6,743.0 | 6,430.8 | 5,687.7 | 743.1 | 274.2 (759) | 0 (0) | 0 (0 runs) |
| Berlin BEV sweep | act · F · BEV50 · No advice | 15 | 6,743.0 | 6,691.2 | 6,378.2 | 313.0 | 13.8 (206) | 0 (0) | 0 (0 runs) |
| Berlin BEV sweep | act · F · BEV100 · Protected | 15 | 6,743.0 | 6,704.7 | 6,439.5 | 265.3 | 0.3 (1) | 0 (0) | 0 (0 runs) |
| Berlin BEV sweep | act · F · BEV100 · Original | 15 | 6,743.0 | 6,430.8 | 5,687.7 | 743.1 | 274.2 (759) | 0 (0) | 0 (0 runs) |
| Berlin BEV sweep | act · F · BEV100 · No advice | 15 | 6,743.0 | 6,691.2 | 6,378.2 | 313.0 | 13.8 (206) | 0 (0) | 0 (0 runs) |
| Berlin Mid-band 6 | act · F · 2022 · Red-only | 30 | 13,712.3 | 13,649.1 | 12,881.5 | 767.7 | 29.2 (468) | 1 (1) | 1 (1 runs) |
| Berlin Mid-band 6 | act · F · 2022 · Gap-guard only | 30 | 13,712.3 | 13,646.2 | 12,853.6 | 792.6 | 32.1 (380) | 0 (0) | 0 (0 runs) |
| Berlin Mid-band 6 | act · F · 2022 · Pre-green only | 30 | 13,712.3 | 13,593.6 | 12,679.2 | 914.3 | 84.8 (2,284) | 2 (1) | 2 (1 runs) |
| Berlin Mid-band 6 | act · F · 2022 · Protected | 30 | 13,712.3 | 13,599.1 | 12,749.7 | 849.4 | 79.3 (2,285) | 1 (1) | 1 (1 runs) |
| Berlin Mid-band 6 | act · F · 2022 · Original | 30 | 13,712.3 | 13,646.7 | 12,847.9 | 798.8 | 31.6 (451) | 0 (0) | 0 (0 runs) |
| Berlin Mid-band 6 | act · F · 2022 · No advice | 30 | 13,712.3 | 13,658.4 | 12,923.4 | 735.1 | 19.9 (444) | 2 (2) | 2 (2 runs) |
| Ingolstadt 12 | act · F · std · Red-only | 36 | — | 20,953.9 | 17,972.8 | 2,981.1 | 214.9 (220) | 94 (32) | 1,510 (mean 41.9, max 159) |
| Ingolstadt 12 | act · F · std · Protected | 36 | — | 20,943.4 | 17,975.1 | 2,968.2 | 214.5 (219) | 86 (34) | 1,313 (mean 36.5, max 177) |
| Ingolstadt 12 | act · F · std · Original | 36 | — | 20,918.4 | 18,009.8 | 2,908.6 | 215.5 (220) | 91 (36) | 805 (mean 22.4, max 136) |
| Ingolstadt 12 | act · F · std · GLOSA bare | 36 | — | 20,956.8 | 17,981.5 | 2,975.3 | 214.6 (220) | 87 (33) | 1,398 (mean 38.8, max 168) |
| Ingolstadt 12 | act · F · std · No advice | 3 | — | 20,964.3 | 17,942.0 | 3,022.3 | 218.0 (219) | 7 (3) | 141 (mean 47.0, max 133) |
| Ingolstadt 12 | act · R · std · Red-only | 36 | — | 20,868.0 | 17,653.4 | 3,214.6 | 221.3 (230) | 75 (35) | 1,531 (mean 42.5, max 61) |
| Ingolstadt 12 | act · R · std · Protected | 36 | — | 20,878.1 | 17,638.6 | 3,239.4 | 221.6 (229) | 83 (31) | 1,603 (mean 44.5, max 61) |
| Ingolstadt 12 | act · R · std · Original | 36 | — | 20,861.7 | 17,610.0 | 3,251.7 | 222.2 (234) | 83 (32) | 1,667 (mean 46.3, max 70) |
| Ingolstadt 12 | act · R · std · GLOSA bare | 36 | — | 20,873.8 | 17,654.8 | 3,219.0 | 221.1 (226) | 98 (31) | 1,546 (mean 42.9, max 58) |
| Ingolstadt 12 | act · R · std · No advice | 3 | — | 20,872.3 | 17,658.0 | 3,214.3 | 220.7 (222) | 7 (3) | 113 (mean 37.7, max 43) |
| Luxembourg 8 | syn-act · F · std · Red-only | 24 | — | 31,819.6 | 25,591.0 | 6,228.6 | 590.9 (673) | 26 (15) | 1,744 (mean 72.7, max 207) |
| Luxembourg 8 | syn-act · F · std · Protected | 24 | — | 31,791.5 | 25,589.6 | 6,201.9 | 584.5 (685) | 32 (17) | 1,773 (mean 73.9, max 140) |
| Luxembourg 8 | syn-act · F · std · Original | 24 | — | 31,895.2 | 25,633.2 | 6,262.0 | 565.0 (677) | 27 (16) | 1,725 (mean 71.9, max 169) |
| Luxembourg 8 | syn-act · F · std · No advice | 3 | — | 31,953.7 | 25,635.7 | 6,318.0 | 568.7 (583) | 5 (2) | 229 (mean 76.3, max 101) |
| Luxembourg 8 | syn-act · R · std · Red-only | 24 | — | 33,299.9 | 28,542.1 | 4,757.8 | 248.0 (288) | 17 (13) | 294 (mean 12.2, max 24) |
| Luxembourg 8 | syn-act · R · std · Protected | 24 | — | 33,295.6 | 28,558.1 | 4,737.5 | 256.3 (290) | 23 (14) | 231 (mean 9.6, max 23) |
| Luxembourg 8 | syn-act · R · std · Original | 24 | — | 33,305.8 | 28,527.6 | 4,778.1 | 248.0 (297) | 16 (10) | 317 (mean 13.2, max 25) |
| Luxembourg 8 | syn-act · R · std · No advice | 3 | — | 33,290.0 | 28,513.0 | 4,777.0 | 259.7 (272) | 0 (0) | 41 (mean 13.7, max 18) |
| Luxembourg 8 | fix · F · std · Red-only | 24 | — | 31,697.0 | 25,391.6 | 6,305.4 | 655.6 (696) | 31 (20) | 1,734 (mean 72.2, max 119) |
| Luxembourg 8 | fix · F · std · Protected | 24 | — | 31,689.8 | 25,364.7 | 6,325.0 | 652.8 (692) | 38 (18) | 1,802 (mean 75.1, max 167) |
| Luxembourg 8 | fix · F · std · Original | 24 | — | 31,669.2 | 25,293.7 | 6,375.5 | 659.4 (699) | 35 (16) | 1,762 (mean 73.4, max 147) |
| Luxembourg 8 | fix · F · std · No advice | 3 | — | 31,749.7 | 25,221.7 | 6,528.0 | 672.3 (708) | 7 (3) | 215 (mean 71.7, max 98) |
| Luxembourg 8 | fix · R · std · Red-only | 24 | — | 33,126.2 | 27,913.3 | 5,212.8 | 279.6 (300) | 17 (11) | 234 (mean 9.8, max 26) |
| Luxembourg 8 | fix · R · std · Protected | 24 | — | 33,121.6 | 27,869.8 | 5,251.8 | 277.2 (299) | 16 (12) | 279 (mean 11.6, max 30) |
| Luxembourg 8 | fix · R · std · Original | 24 | — | 33,104.0 | 27,912.2 | 5,191.8 | 275.7 (290) | 25 (15) | 238 (mean 9.9, max 27) |
| Luxembourg 8 | fix · R · std · No advice | 3 | — | 33,127.0 | 27,988.0 | 5,139.0 | 276.7 (280) | 1 (1) | 20 (mean 6.7, max 17) |

*Ledger total verified across all seven complete-boundary panels: exactly 2,700 runs. In Berlin (`--time-to-teleport -1`), all logged teleports correspond 1-to-1 with rare SUMO safety-collision removals (zero congestion-wait teleports); in Ingolstadt and Luxembourg, official scenario teleport settings are preserved and logged transparently per arm.*

### Table S11b | Consolidated Registry of Boundary, Null and Unfavorable Findings

| Finding | Domain | Exact verified magnitude | Scientific interpretation |
|---|---|---|---|
| Tail-risk dominance over win rate | 19 independent Berlin test corridors | 16/19 mean net savings (15/19 medians, 15/19 joint), median $+1.8\text{ kg}$, equal-weight mean $N = -69.2\text{ kg h}^{-1}$ | Rare thousand-kilogram gridlock collapses (S-04, B-01 seed 1004) outweigh modest subcritical savings in equal-weight averages |
| Outer-6 point-prediction failure | Berlin blind outer 6 | MAE 306.2 ($P_0$) / 307.6 ($P$) vs 274.4 kg zero baseline; Brier 0.180 / 0.178 vs 0.180 training constant | Scalar baseline saturation cannot forecast single-site bifurcations near congestion thresholds |
| Prospective single-seed collapse `B-01` | Berlin mid-sat 6 | 3/5 seeds save carbon (median $-4.3\text{ kg}$); seed 1004 pure-flow gridlock ($+10{,}583\text{ kg}$, 0 collisions) lifts mean to $+2{,}111.4\text{ kg}$ | Hard threshold switching retains rare-tail instability near $\max\rho_0 \approx 0.63$ |
| Baseline-gridlocked S-04 & dev S-01/S-09 | Berlin held-out & dev | Protected $+589.1\text{ kg}$ (S-04), $+763.1\text{ kg}$ (S-01), $+578.7\text{ kg}$ (S-09) | Local speed software cannot substitute for capacity or demand management under gridlock |
| Full protection vs red-only trade-off | 19 Berlin test corridors | $J > 0$ at 8/19 corridors (median $-2.3\text{ kg}$, $p = 0.946$ on held-out 13); rescues 5 collapses ($+154$ to $+1{,}071\text{ kg}$) vs B-01 ($-2{,}117\text{ kg}$) | Channel-3 guards act as a tail-risk trade-off rather than universal improvement over red-only gliding |
| Bidirectional boundary divergence | 32 Berlin corridors | 7/32 opposite signs: 3 local<0 & whole>0 (M-01, S-04, S-11); 4 local>0 & whole<0 (S-06, S-07, S-08, B-06) | Approach-only boundaries can misstate sign in both directions (spillback hiding and upstream metering) |
| Full-city fixed metering vs rerouted $N<0$ | InTAS 12 & LuST 8 | Fixed routes: InTAS orig $-129.9\text{ kg}$; rerouted actuated LuST prot $I=+93.1\text{ kg}$ but joint win $0/8$ ($N<0$) | Fixed-route throttling meters pre-existing jams, while rerouted detour distance prevents net savings below baseline |
| Asymmetric 10%-scale metropolitan convergence | Open Berlin 10% (40 iters $\times$ 6 outer) | Protected converged pass 3 ($r_{\text{fp}}=0.025$); original unconverged pass 6 ($r_{\text{fp}}=0.069$); synchronous transit-inclusive $I$: $+6.8, +137.9, -41.9\text{ t}$ | Adaptive metropolitan totals remain bounded sensitivity diagnostics rather than converged citywide equilibrium savings |

