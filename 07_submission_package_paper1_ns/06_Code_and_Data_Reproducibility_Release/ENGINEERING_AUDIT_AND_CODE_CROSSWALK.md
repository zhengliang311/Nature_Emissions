# Engineering Audit, Lean 4 Proof Certificate, and Symbol-to-Code Crosswalk

> **Purpose:** Separates internal cryptographic pre-registration digests, formal proof verification outputs, and mathematical-symbol-to-code-identifier mappings from the scientific Supplementary Information (`02_Supplementary_Information/NS_Supplementary_Information.md`). Every negative, boundary, and sensitivity scientific finding remains directly in the Main Manuscript and Supplementary Information.

---

## 1. Cryptographic Pre-Registration Locks (Waves 1, 2, and 3)

| Pre-registration wave | Freeze timestamp (UTC) | Scope | Frozen manifest & SHA-256 digest | Pre-freeze blind extractions |
|---|---|---|---|---:|
| **Wave 1 (Lock 1.0)** | `2026-12-04T15:41:08Z` | Inner-Berlin blind 7 (`M-02,04,06,08,10,12,14`) | `PREREGISTRATION_FREEZE_STAGE3.json` (`ad6c95da...77c1`)<br>`PREDICTIONS_BEFORE_EVALUATION.csv` (`5f017b33...22f27abc`) | 0 |
| **Wave 2 (Lock 2.0)** | `2026-12-08T09:36Z` | Outer-Berlin saturated blind 6 (`S-02,04,06,08,10,12`) | `PREREGISTRATION_FREEZE_STAGE7.json` (`66e67081...deac9e`)<br>`PREDICTIONS_BEFORE_EVALUATION_STAGE7.csv` (`86246b92...5fd0`) | 0 |
| **Wave 3 (Lock 3.0)** | `2026-12-20T02:21:46Z` | Mid-saturation prospective 6 (`B-01..B-06`, $\max\rho_0 \in [0.491, 0.630]$) | `PREREGISTRATION_FREEZE_MIDBAND_LOCK3.json` (`354590c0...15ac9b`)<br>`berlin_midband_registry.json` (`d0d5da3e...ed86784`) | 0 |

---

## 2. Formal Mathematical Verification Certificate (Lean 4.37.1)

All five governing algebraic identities in Methods and Supplementary Section 1 are machine-checked in Lean 4 (`code/stage8_v5_remediation/FormalCapacityAndEmissionLaws.lean`) with **zero `sorry` tactics and zero non-standard axioms** (`lean` exit code `0`):

1. `exact_four_term_capacity_ratio` — $C_s / C_0 = (T_0 / T_s)[(G_s - L_s)/(G_0 - L_0)](h_0 / h_s)$.
2. `exact_four_channel_loss_identity` — finite-difference fractional capacity loss $\ell(s) = 1 - C_s / C_0$ matching the four-channel linearization to first order.
3. `exact_activity_intensity_identity` — $\Delta E = 10^{-3}(e_0 \Delta D + D_0 \Delta e + \Delta D\,\Delta e)$ (for $D > 0$).
4. `exact_multistratum_emission_decomposition` — exact spatial additivity across the four disjoint road strata (controlled normal, controlled internal, buffer normal, buffer internal).
5. `paired_improvement_vs_net_saving` — $I - N = \Delta E_e$, proving $I > 0$ implies $N > 0$ if and only if $I > \Delta E_e$.

---

## 3. Code-to-Formula Verification & Live Solver Telemetry

Verified programmatically directly against `code/stage1_breakthrough/stage1_2_physics_optimal_controllers.py` (SHA-256 `86509c486368dcc805b92964ee0f497b3fa8bae9c9c66a551ea6aa76737049d3`) and `code/stage7_ns_hardcore/vendor_mpc/causal_eco_mpc.py`:

- **Heuristic controllers (`eco_ead`, `eco_2ch_pure_red`, `eco_3ch_gapguard_only`, `eco_3ch_pregreen_only`, `eco_3ch_protected`):** Exact prioritized branch order documented in Supplementary Section 1.2 (including free-flow cap `1.10 m/s^2 / 13.5 m/s`, `d <= 20 m`, stopped-queue handoff `d_ldr < 18 m & v_ldr < 2.0 m/s`, `tau_red + 1.0`, stopping envelope `v^2/(2*1.60) + 8.0`, pre-green release `tau_red <= 4.5 s & d <= 140 m` evaluated before `v_g`, and gap guard `g_ldr > 2.6 s & d <= 150 m` evaluated inside feasible glide).
- **Nonlinear receding-horizon Eco-MPC (`causal_eco_mpc.py`):** 12-step × 1.0-s **nonlinear** optimal control problem solved via SciPy SLSQP minimizing cubic cruise fuel / floored $v^2$ plus acceleration, speed-tracking and exponential headway-barrier terms subject to linear speed and obstacle-clearance bounds. Default variant acts across controlled edges without distance truncation; matched variant (`eco_mpc_kamal_sig100`) enforces $d \le 100\text{ m}$ signal gating. Across all 196 runs: `4,133,228` successful solves, `10,093,271` cache hits, `722` solver failures (native fallback) and `26,011` feasibility yields (`99.983%` live solve rate).
- **Metropolitan coupling (`CoupledOfficialRestrictedScenario.java` + `stage2_1_berlin_outer_loop_coupler.py` + `stage8_berlin_10pct_convergence.py`):** Exact bounds $f_C \in [0.35, 1.10]$, $f_v \in [0.70, 1.10]$, outer demand ratio clamp $[0.45, 1.55]$, Robbins–Monro schedule $\lambda_k = (k+1)^{-0.75}$, strict convergence gate $r_{\text{fp}} < 0.03$ across all treated arms plus synchronous sign stability.

---

## 4. Mathematical Symbol to Repository Code-Identifier Crosswalk

| Manuscript / SI symbol | Physical meaning | Repository identifier(s) | Source file |
|---|---|---|---|
| $s_0$ | No speed advice (native Krauss driving) | `no_eco` | `stage1_2_physics_optimal_controllers.py` |
| $s_e$ | Original eco-driving speed advisory | `eco_ead` | `stage1_2_physics_optimal_controllers.py` |
| $s_{\text{red}}$ | Red-phase gliding only | `eco_2ch_pure_red` | `stage8_complete_micro_runner.py` |
| $s_{\text{gap}}, s_{\text{pre}}$ | Split Channel-3 ablations (gap guard / pre-green) | `eco_3ch_gapguard_only`, `eco_3ch_pregreen_only` | `stage8_complete_micro_runner.py` |
| $s_m$ | Discharge-protected eco-driving | `eco_3ch_protected` | `stage1_2_physics_optimal_controllers.py` |
| $s_{\text{GLOSA}}, s_{\text{GLOSA},m}$ | SPaT GLOSA (bare / protected) | `eco_glosa_opt`, `eco_glosa_opt_3ch` | `stage8_complete_micro_runner.py` |
| $s_{\text{MPC}}, s_{\text{MPC},100}, s_{\text{MPC},g}, s_{\text{MPC},m}$ | Nonlinear SLSQP Eco-MPC (controlled-edge default / 100 m / green-rel / 3-ch) | `eco_mpc_kamal`, `eco_mpc_kamal_sig100`, `eco_mpc_kamal_green`, `eco_mpc_kamal_3ch` | `vendor_mpc/causal_eco_mpc.py` |
| $\Delta E_{\text{whole}}, \Delta E_{\text{ctrl}}, \Delta E_{\text{int}}$ | Paired $\mathrm{CO_2}$ change: 4-stratum whole, controlled normal+internal, internal lanes | `d_whole_with_internal_kg`, `d_controlled_total_kg`, `d_internal_total_kg` | `stage8_complete_micro_runner.py`, `stage8_reduce_and_verify.py` |
| $I, N, J$ | Paired improvement ($E_e - E_m$), net saving ($E_0 - E_m$), vs red-only ($E_{\text{red}} - E_m$) | `I_vs_orig_with_internal_kg`, `-d_whole_with_internal_kg` | `stage8_reduce_and_verify.py`, `stage9_build_v6_si.py` |
| $Q_{\text{halt}}^{\max}, N_{\text{unins}}$ | Peak simultaneously halted on-road vehicles vs peak-end uninserted entry backlog | `whole_max_halting_veh`, `waiting_insert_end` | `stage8_complete_micro_runner.py` |
| $P_{\text{veh}}^{95}, P_{\text{veh}}^{\text{5m}}$ | Vehicle-side on-board BEV traction power (95th pct / 5-min peak; NOT substation load) | `onboard_fleet_power_kw.p95_kw`, `peak_5min_kw` | `stage8_complete_micro_runner.py` |
| `B-01..B-06` | Prospective mid-saturation Berlin corridors ($\max\rho_0 \in [0.491, 0.630]$) | `berlin_mid_c01..berlin_mid_c06` | `berlin_midband_registry.json` |
