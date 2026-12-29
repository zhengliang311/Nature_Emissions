# Neon Surgical Harness Prompt — Round 3 Track A: Close Tier-2 P0-04 (`v8_4` Stage 1C) & P0-05 (`v8_5` Stage 2A/2B)

**Role**: Implement surgical fixes for Tier-2 **`P0-04`** (in `scripts/stage11_v8_route_d/v8_4_stage1c_causal_factorial.py` + `tests/test_v8_4_causal.py`) and Tier-2 **`P0-05`** (in `scripts/stage11_v8_route_d/v8_5_stage2_phase_diagram.py` + `tests/test_v8_5_phase.py`) from `workflow/03_diagnosis/batch_002_stage0b_open_data_and_stage1a_grg_rebuild/03_web_pro_round2_review.md`.

**Strict Language**: Reply in English.

## 1. File Whitelist (STRICT — Do NOT touch any file outside this list)
- `scripts/stage11_v8_route_d/v8_4_stage1c_causal_factorial.py`
- `scripts/stage11_v8_route_d/tests/test_v8_4_causal.py`
- `scripts/stage11_v8_route_d/v8_5_stage2_phase_diagram.py`
- `scripts/stage11_v8_route_d/tests/test_v8_5_phase.py`

**Anti-Drift Ban**:
- Do NOT touch `v8_0`, `v8_1`, `v8_2`, `v8_3`, or any V7 file (`v8_1`–`v8_3` are handled in Track B right after Slurm `P0-01` forensics return!).
- Keep all existing passing tests green (updating only assertions specifically testing the broken pre-fix behavior!).

---

## 2. Exact Required Repairs for Tier-2 `P0-04` (`v8_4_stage1c_causal_factorial.py`)

From `03_web_pro_round2_review.md` §1.2 P0-04:
1. **Eliminate unsupported rescue certification**:
   - Previously, `v8_4` allowed `passed=True` when a phase merely ended 2s shorter (e.g. `MAX_OUT` -> `MIN_OUT` with NO `GAP_OUT_CONFIRMED`), with NO discharge loss, NO queue divergence, and `precedence = False`, by taking `max(rescue_fractions)`.
   - **Mandatory fix in `localize-focal-cycles` and `evaluate-stage1c`**:
     - **Signal-feedback mechanism (`signal_gap_out`) eligible event set $\mathcal{E}_{\mathrm{signal}}$**: ONLY include `(corridor_id, seed)` pairs where ALL FOUR hold:
       1. Verified event identity: treated phase terminated with `termination == "GAP_OUT_CONFIRMED"` AND lost positive green duration (`base_phase.duration_s - treat_phase.duration_s > 0.0`, matched on same `(tl_id, phase_index)` with aligned start time `<= 5.0 s`),
       2. Strict temporal precedence: `gap_out_t <= queue_divergence_t` (with valid finite `queue_divergence_t`),
       3. Positive paired excess queue-time (`Q_treat - Q_base > 0`, where queue-time is integrated halting vehicle-seconds `sum(N_halting * 30.0)` over common MFD window or cumulative travel-time excess — AND cross-checked against cumulative inflow-outflow queue!),
       4. Verified post-intervention physical restoration: in the rescued run (`cell11`), confirm that `restored_phase_extensions > 0` AND the target phase's realized duration actually increased toward baseline duration AND pre-intervention trajectories/signal history matched identically prior to `t0`!
     - **Discharge-slot mechanism (`discharge_slot`) eligible event set $\mathcal{E}_{\mathrm{slot}}$**: ONLY include pairs where ALL FOUR hold:
       1. Verified lost crossing (`Q_x_base - Q_x_treat >= 2` in `[t0, t1)` on a controlled movement),
       2. Strict temporal precedence (`slot_loss_t <= queue_divergence_t`),
       3. Positive paired excess queue-time (`Q_treat - Q_base > 0`),
       4. Verified post-intervention restoration (`restored_slot_steps > 0` AND realized crossing count in `[t0, t1)` increased over `cell05`, with identical pre-`t0` history!).
     - **Mechanism-specific pooled rescue estimator** (DO NOT take `max` across unrelated mechanisms or include ineligible/fallback pairs!):
       $$\rho_m = \frac{\sum_{i \in \mathcal{E}_m} (Q_i^a - Q_i^{a, m\text{-restored}})}{\sum_{i \in \mathcal{E}_m} (Q_i^a - Q_i^0)}$$
       Report $\rho_m$, $|\mathcal{E}_m|$, paired bootstrap 95% CI, AND `passed_m = (len(E_m) > 0 and rho_m >= 0.50 and sham_ok and precedence_ok and idm_consistent)` separately for EACH mechanism `m in ("signal_gap_out", "discharge_slot", "single_cycle_removal")`!
     - **Honest labeling**:
       - Label `cell11` explicitly as `"phase_extension_rescue"` (noting in metadata that SUMO `setPhaseDuration` extends green directly rather than injecting a hardware detector pulse).
       - Label virtual downstream reservoir cells (`cell02, cell04, cell06, cell08`) explicitly as `"diagnostic_deletion_sensitivity"` (NOT conservation-preserving counterfactual) and record `reservoir_removals` alongside all factorial cells.
       - Add a **matched sham intervention cell** (`cell13_sham_neutral_window` — or a zero-change sham check comparing a non-implicated stable cycle window / matched no-op intervention) into Wave 1B AND validate in `evaluate-stage1c` that sham rescue stays near zero (`|rho_sham| < 0.15` or `< 0.5 * rho_m`)!
     - **Independent cumulative-flow queue cross-check**: Compute cumulative inflow minus outflow queue proxy from `mfd_30s_series` (`N_running` + `W_uninserted` integral AND `N_halting` integral) and verify sign agreement with `total_travel_time_s`!
2. **Add Dedicated GRG Forensic Patient-Zero Panel Builder (`build-stage1c-grg-patient-zero`)**:
   - Preserves the literature-original causal panel AND adds an explicit `build-stage1c-grg-patient-zero` subcommand taking a list of `(corridor_id, strategy, seed)` focal cases (defaulting to the exact Tier-2 review panel: `berlin_sat_c02/grg_v8/1005`, `berlin_sat_c02/pure_red_v8/1002`, `berlin_sat_c04/grg_v8/1003`, `berlin_sat_c04/grg_v8/1005`, `berlin_sat_c04/grg_v8/1001`, `berlin_sat_c04/grg_v8/1004`, `berlin_sat_c06/grg_v8/1001`, `berlin_sat_c06/grg_v8/1003`, `berlin_mitte_c01/pure_red_v8/1003`, `berlin_mitte_c01/grg_v8/1003` + their paired `no_eco` baselines) with `export_event_trace=True` and `record_tls_trace` so we can reconstruct exact first-divergence episodes on GRG & plain-red!
3. **Adversarial Unit Test for `P0-04`**:
   - Explicitly reproduce ChatGPT Web's adversarial counterexample: untreated 10-second `MAX_OUT` phase and treated 8-second `MIN_OUT` phase with no discharge loss, no queue divergence, no `GAP_OUT_CONFIRMED`, both precedence indicators `False`, and a synthetic 60% rescue -> assert `evaluate-stage1c` returns `passed == False` and `eligible_count == 0`!

---

## 3. Exact Required Repairs for Tier-2 `P0-05` (`v8_5_stage2_phase_diagram.py`)

From `03_web_pro_round2_review.md` §1.2 P0-05:
1. **Fix the $\Pi_4^a$ cancellation bug AND static $\Pi_2^a, \Pi_3^a$ bug (`v8_5:626–649`)**:
   - Previously, `v8_5` divided BOTH `S_logic^0` and `S_H^0` by `f = 1 + p * epsilon`, so `(S_logic^0 / f) / (S_H^0 / f) = S_logic^0 / S_H^0` cancelled `f` completely, making predicted $\Pi_4^a$ 100% invariant to treatment (`p` and `epsilon`), and reused untreated $\Pi_2^0, \Pi_3^0$!
   - **Mandatory Replacement — True Baseline-Driven Shadow Actuated Signal & Storage Model (ZERO treatment outcome leakage!)**:
     - Using ONLY untreated baseline (`p=0` / `epsilon=0`) per-cycle arrival streams / inter-arrival headways on the controlled approaches, geometry (`K_u`, `K_d`, `minDur`, `maxDur`, `max_gap_s`, `cycle_s`, `is_actuated`), and the **frozen controller/expansion headway perturbation** ($f = 1 + p\epsilon$ for Surface 2 `d × epsilon`, or frozen `v8_1` platoon headway-expansion kernel $\hat{\epsilon}_{\mathrm{arm}}$ for Surface 1 `d × p`):
     - **Step 1 (Shadow-Executed Signal Feedback $\widehat{\Pi}_4^a$)**:
       - On **static** signals (`is_actuated == False`): $\widehat{\Pi}_4^a \equiv 0.0$ identically!
       - On **actuated** signals (`is_actuated == True`): Execute a deterministic discrete-event **shadow actuated phase controller** over the untreated baseline cycle arrival headways scaled by the perturbation factor $f$ (specifically: for each baseline green phase with baseline arrival gaps $\{g_k^0\}$ observed in untreated `no_eco` — or derived from untreated baseline discharge/arrival rate & headway distribution — scale equipped-vehicle gaps by $f = 1 + p\epsilon$, step through `[minDur, maxDur]` checking SUMO's exact gap-out condition `perturbed_gap >= max_gap_s` after `minDur`, compute the shadow-executed green duration $G_{\mathrm{shadow}}^a$ vs nominal full green $G_H^0$, and compute shadow-executed capacity $S_{\mathrm{logic}}^a$ vs unperturbed capacity $S_H^0$!):
         $$\widehat{\Pi}_4^a = \mathrm{clip}\left(\frac{S_H^0 - S_{\mathrm{logic}}^a}{S_H^0},\; 0,\; 0.99\right)$$
         Notice: when $p = 0$ or $\epsilon = 0$, $G_{\mathrm{shadow}}^a = G_{\mathrm{shadow}}^0$; as $p$ or $\epsilon$ increases, perturbed vehicle gaps cross `max_gap_s` earlier after `minDur`, reducing $G_{\mathrm{shadow}}^a$ and STRICTLY INCREASING $\widehat{\Pi}_4^a$ (NEVER cancelling out!!)!
         *(Make sure `run-stage2a-shard` records the untreated baseline's per-cycle detector/arrival headway stats or phase green-extension headways in the baseline summary JSON so shadow execution uses REAL baseline arrival gaps rather than invented constants!)*
     - **Step 2 (Treatment-Responsive Effective Service Load & Cumulative Storage Peaks $\widehat{X}_{\mathrm{eff}}^a, \widehat{\Pi}_2^a, \widehat{\Pi}_3^a$)**:
       - Effective service load:
         $$\widehat{\Pi}_1^a = \frac{A^0 \cdot (1 + p\epsilon)}{S_H^0}, \qquad \widehat{X}_{\mathrm{eff}}^a = \frac{\widehat{\Pi}_1^a}{1 - \widehat{\Pi}_4^a}$$
       - Predicted unconstrained cumulative upstream storage peak $\widehat{\Pi}_2^a$: evolve cumulative arrivals $A_u^0(t)$ minus shadow-perturbed discharge $D_u^a(t)$ (bounded by shadow service rate $S_{\mathrm{logic}}^a / (1 + p\epsilon)$) across the scoring horizon $H$, dividing max queue stock by physical upstream capacity $K_u$!
       - Predicted unconstrained cumulative receiving storage peak $\widehat{\Pi}_3^a$: evolve receiving stock from shadow discharge $D_{u\to d}^a(t)$ + cross-street baseline inflow $A_d^o(t)$ minus downstream baseline service $D_d^0(t)$, dividing by physical receiving capacity $K_d$!
       - Composite analytical criticality: $\widehat{\mathcal{R}}^a = \max\{\widehat{X}_{\mathrm{eff}}^a, \widehat{\Pi}_2^a, \widehat{\Pi}_3^a\}$ (STRICTLY computed from untreated baseline + frozen controller response kernel — NEVER using treated simulation outputs!).
     - **Step 3 (Persistent Connected-Spillback Collapse Criterion & Coverage Gate)**:
       - Replace any coarse single-bin collapse proxy with the prespecified **persistent connected-spillback criterion**: sustained high halting/storage occupancy (`>= 85%` upstream or receiving capacity for `>= 3` consecutive 90-s cycles OR `completed_demand_ratio < 0.95` with non-clearing backlog at horizon end!).
       - In `evaluate-stage2ab`, require BOTH: (a) **supported-slice coverage `>= 80%`** (fraction of slices that genuinely span both below and above boundary without censoring) AND (b) **analytical boundary $|\hat{d}_{\mathrm{crit}} - d_{\mathrm{crit}}^{\mathrm{emp}}| \le 1\text{ grid step}$ on `>= 80%` of supported slices**, keeping the zero-carbon contour $\Delta E_{\mathcal{C}} = 0$ completely separate!
2. **Adversarial Unit Test for `P0-05`**:
   - Explicitly reproduce ChatGPT Web's numerical check: on an actuated intersection with baseline gaps near `max_gap_s = 3.0 s` (e.g., `2.4 s`), changing penetration `p` from `0.0` to `1.0` (with `epsilon = 0.20`, pushing gaps to `2.88–3.1 s`!) MUST strictly increase predicted $\widehat{\Pi}_4^a$ (NOT stay frozen at `0.10`!) AND strictly increase predicted $\widehat{\Pi}_2^a$ when service drops below arrival rate, while remaining identically `0.0` on static signals!

---

## 4. Mandatory Verification Before Returning
Run ALL of the following and report exact stdout/counts:
1. New adversarial regression tests for `P0-04` (synthetic `MAX_OUT -> MIN_OUT` false-precedence counterexample rejected; verified `GAP_OUT_CONFIRMED` + precedence + sham accepted) and `P0-05` (actuated shadow $\widehat{\Pi}_4^a$ strictly responds to $p, \epsilon$, static stays `0.0`, $\widehat{\Pi}_2^a/\widehat{\Pi}_3^a$ respond to shadow service drop).
2. Full `pytest -v scripts/stage11_v8_route_d/tests` — 100% PASS!
3. `git status --short` confirming ONLY the four whitelisted files were modified.
