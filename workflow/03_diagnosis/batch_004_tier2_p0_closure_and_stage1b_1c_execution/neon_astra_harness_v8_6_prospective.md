# Neon Surgical Harness — Stage 2C Zero-Exposure Prospective Validation & Network-Regime Certification (`v8_6_stage2c_prospective.py`)

## Mission
Implement `scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py` and `scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py` for **Zero-Exposure Prospective Validation in Munich (24 catchments) & Bologna (12 catchments — static signal negative control)** and **Network-Regime Certification** (Path A / Fork 2 primary strategy from `03_web_pro_round2_review.md` §2.2 and `04_triage_decision.md`).

## File Whitelist (STRICT — Do NOT touch any other file!)
- `scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py` (new)
- `scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py` (new)

## Anti-Drift & Integrity Rules
1. Do NOT touch `v8_0`–`v8_5`, any existing test files, or run any Munich/Bologna simulations here (Munich & Bologna stay strictly SEALED until pre-treatment predictions are committed to GitHub `main`!).
2. **Python 3.10+ compatible** (HPC runs Python 3.10 — NEVER use `hashlib.file_digest` or other Python 3.11+ only APIs!).
3. **Zero treatment leakage**: `freeze-predictions` MUST consume ONLY (a) Berlin 13-corridor development summaries/models, (b) `V8_1_QUALIFICATION_684.json`, and (c) untreated baseline Munich/Bologna runs (`strategy == "no_eco"`). If ANY Munich/Bologna input has `strategy != "no_eco"`, raise `ValueError` immediately!
4. **Hard cryptographic seal before treatment**: `build-treatment-manifest` MUST verify `locked_predictions_sha256` AND refuse to build treatment manifests unless `--git-commit-sha` (40-hex commit SHA) is explicitly supplied and recorded in the manifest metadata!
5. Strict JSON (`allow_nan=False`), exact `cohort_conservation_ok` and `ACCOUNTING_V2` integrity checks on every run!

## Exact Technical Architecture

### Subcommand 1: `select-catchments`
- Given a city SUMO network (`--net-xml`), `--sumocfg`, `--city` (`munich` or `bologna`), `--n-catchments` (`24` for Munich, `12` for Bologna), and `--out-json`:
  - Discover signalized corridors/arterials purely from static network topology (NO treatment exposure!) using `build_frozen_catchment` from `v8_2`, selecting `n_catchments` distinct signalized corridors stratified across connectivity/lane-count/signal-type (actuated vs static) with deterministic seed ordering.
  - Record each catchment's `corridor_id`, `controlled_edges`, `controlled_tls_ids`, `tls_types` (`actuated` / `static`), `catchment_sha256`, `core_lanes_n`, `catchment_2c_lanes_n`, `truncated_boundary_2c`, and pairwise lane-overlap Jaccard matrix (`overlap_matrix`) so spatial dependence across Bologna's 12 / Munich's 24 catchments is transparently quantified!
  - Emit `build-baseline-manifest` (`strategy == "no_eco"`, paired seeds `2001..2005`, `export_event_trace=True`, `fleet_profile` configurable, `time_to_teleport=-1`) to run untreated baselines ONLY.

### Subcommand 2: `fit-dev-model`
- Fits strictly on **Berlin 13 development corridors** (NO Munich/Bologna data!):
  - Reads Berlin dev runs/summary (`--berlin-summary` or `--berlin-runs-root`) and `V8_1_QUALIFICATION_684.json` (`--qualification-json`), computes baseline-driven shadow physical observables $(\widehat{\Pi}_1^a, \widehat{\Pi}_2^a, \widehat{\Pi}_3^a, \widehat{\Pi}_4^a)$ and criticality $\widehat{\mathcal{R}}_j^a = \max(\widehat{\Pi}_1^a, \widehat{\Pi}_2^a, \widehat{\Pi}_3^a, \widehat{\Pi}_4^a)$ via `v8_5`'s shadow execution helpers, plus baseline scalar saturation $s_j = \widehat{\Pi}_1^0$.
  - Fits two clean, interpretable, low-DOF models per focal arm (`grg_v8`, `grg_h_v8`, `pure_red_v8`) strictly on Berlin 13 dev corridors:
    1. **4-observable physical predictor** of catchment & system $\Delta\text{CO}_2$ (regularized ridge / linear regression on $(\widehat{\Pi}_1^a, \widehat{\Pi}_2^a, \widehat{\Pi}_3^a, \widehat{\Pi}_4^a, \widehat{\mathcal{R}}_j^a)$ with leave-one-corridor-out CV uncertainty $\hat{\sigma}_{\mathrm{LOCO}}$ and logistic collapse probability model if collapses occur in dev).
    2. **Scalar-saturation baseline predictor** (using ONLY untreated scalar saturation $\widehat{\Pi}_1^0$) — the exact competitor for the `>= 35% MAE improvement` gate!
  - Note: **Primary certification threshold is FIXED analytically at $\mathcal{R}^* = 1.0$ — NEVER tuned on Berlin emission outcomes!**
  - Writes frozen `STAGE2C_DEV_MODEL.json` with SHA-256 digest.

### Subcommand 3: `freeze-predictions`
- Inputs: `--dev-model`, `--catchments-meta`, `--baseline-runs-root`, `--qualification-json`, `--focal-arms` (default `grg_v8 grg_h_v8 pure_red_v8`), `--out-json`.
- **Fail-closed baseline-only guard**: Verifies EVERY baseline run under `--baseline-runs-root` has `strategy == "no_eco"`, `catchment_sha256` matching `--catchments-meta`, `within_0_2_percent is True`, and `cohort_conservation_ok is True`!
- For every catchment $j$ and focal arm $a$:
  - Computes seed-level shadow observables $(\widehat{\Pi}_1^a, \widehat{\Pi}_2^a, \widehat{\Pi}_3^a, \widehat{\Pi}_4^a)$ and $\widehat{\mathcal{R}}_{j,s}^a$ across baseline seeds (`2001..2005`) using `v8_5`'s baseline-driven shadow model (verify $\widehat{\Pi}_4^a \equiv 0$ on static-signal Bologna catchments!).
  - Computes bootstrap/t upper 95% bound $U_{0.95}(\widehat{\mathcal{R}}_j^a)$ across baseline seeds.
  - Evaluates the exact **Network-Regime Certification Rule** (from `03_web_pro_round2_review.md` §2.2):
    $$I_j^a = \mathbf{1}\Big\{U_{0.95}(\widehat{\mathcal{R}}_j^a) < 1.0,\;\; \text{baseline clears (all seeds CDR} \ge 0.99\text{)},\;\; \text{physical measurements supported}\Big\}$$
  - Also evaluates **Scalar-Saturation Certification** $I_j^{\mathrm{scalar},a} = \mathbf{1}\{U_{0.95}(\widehat{\Pi}_{1,j}^0) < \tau_{\mathrm{matched}}\}$ (or threshold matched to the exact same deployment count / analytical `0.85` saturation threshold — store BOTH `scalar_analytical_0_85` AND `scalar_coverage_matched`!).
  - Generates deterministic **Randomly Withheld Coverage-Matched Assignment** (`seed=202612`, exact same number of deployed catchments $K_{\mathrm{cert}} = \sum_j I_j^a$ drawn without replacement, plus 100 random permutation draws for exact permutation-test baseline comparison!).
  - Computes point predictions + 95% prediction intervals for $\widehat{\Delta\text{CO}}_2^{\mathrm{catchment}}$, $\widehat{\Delta\text{CO}}_2^{\mathrm{system}}$, scalar-saturation predictions, and zero-predictor (`0.0`).
  - Records `prediction_coverage` (fraction of catchments with supported physical measurements) SEPARATELY from `deployed_coverage` (fraction certified $I_j^a = 1$)!
  - Writes `STAGE2C_PROSPECTIVE_PREDICTIONS_LOCKED.json` including canonical `predictions_sha256`.

### Subcommand 4: `build-treatment-manifest`
- Inputs: `--locked-predictions`, `--catchments-meta`, `--git-commit-sha` (MUST be 40-char lowercase hex confirming pre-treatment predictions are committed!), `--out-root`, `--manifest-out`, `--include-simultaneous` (flag).
- Verifies `--locked-predictions` SHA-256 self-consistency (`predictions_sha256` matches payload).
- Builds isolated-corridor treatment jobs for ALL catchments × paired seeds `2001..2005` × arms (`pure_red_v8`, `grg_v8`, `grg_h_v8`), enabling clean post-hoc exact evaluation of all 6 policy arms (`no_eco`, `pure_red_v8` everywhere, `grg_v8` everywhere, `grg_h_v8` everywhere, Certified `grg_v8`, Certified `grg_h_v8`, Randomly Withheld at matched coverage, and Scalar-Saturation Certified) over **ALL originally eligible catchments (including abstentions = 0 delta!)**!
- When `--include-simultaneous` is set, ALSO builds **Simultaneous City-Wide Overlapping Deployment Trials** (on the full city network with `controlled_edges` equal to the union of: (1) ALL catchments [`unconditional_all`], (2) ONLY certified catchments $\bigcup_{I_j^a=1} E_j$ [`certified_simultaneous`], (3) randomly withheld union at matched corridor count [`random_withheld_simultaneous`], (4) scalar-certified union [`scalar_certified_simultaneous`], vs citywide `no_eco` — on paired seeds `2001..2005`!) so overlapping-catchment interaction effects are directly simulated, NEVER assumed additive!

### Subcommand 5: `evaluate-stage2c`
- Inputs: `--locked-predictions`, `--catchments-meta`, `--runs-root`, `--out-summary`, `--out-table-csv`.
- **Integrity-first check**: Verifies every required baseline & treatment run passes `within_0_2_percent is True`, `cohort_conservation_ok is True`, `catchment_sha256_match is True`, `invalid_live_samples == 0`, `missing_arrival_intervals == 0`, `unresolved_lane_transitions == 0`. If ANY fails, returns `verdict = "INTEGRITY_HOLD"`. If runs are missing, returns `verdict = "INCOMPLETE_EVIDENCE"`.
- Computes ALL locked Stage 2C metrics (with **overlap-cluster-aware block bootstrap** using connected components / spatial-overlap clusters from `overlap_matrix` alongside standard catchment bootstrap so spatial dependence in Bologna/Munich is honestly reflected in 95% CIs!):
  1. **Prospective Prediction Gates** (per city & focal arm, evaluated on both `catchment_complete` and `system_complete`):
     - Within-city Spearman $\rho$ + 95% bootstrap CI (`spearman_ci95_low > 0`)
     - MAE of 4-observable model vs zero-predictor (`mae_gain_vs_zero_pct >= 35.0%`) and vs scalar-saturation model (`mae_gain_vs_scalar_pct >= 35.0%`)
     - Supported `prediction_coverage >= 0.80` (distinct from `deployed_coverage`!)
     - Collapse AUROC (`>= 0.85` when `n_collapse >= 3 and n_non_collapse >= 3`, else explicitly labeled `"insufficient_events_not_identified"`!)
     - Bologna static negative control verification (`max_predicted_pi4 == 0.0` and zero actuated gap-out events!).
  2. **6-Arm Certification Policy Evaluation** (strictly evaluated over **ALL originally eligible catchments**, with abstentions contributing `0.0` delta, reporting `deployed_coverage`, `covered_vkt_share`, `avoided_adverse_tails_gt_150kg`, `catchment_co2_delta_kg`, `outside_co2_delta_kg`, `system_co2_delta_kg`, `mean_cdr`, `mean_travel_time_ratio`, plus exact permutation `p`-value of Certified vs 1,000 random coverage-matched withholdings!):
     - `no_eco`
     - `pure_red_v8_everywhere`
     - `grg_v8_everywhere` & `grg_h_v8_everywhere`
     - `certified_grg_v8` & `certified_grg_h_v8`
     - `random_withheld_grg_v8` (matched coverage) & `random_withheld_grg_h_v8`
     - `scalar_certified_grg_v8` & `scalar_certified_grg_h_v8`
  3. **Simultaneous Overlapping Deployment Evaluation** (if present in `--runs-root`): compares citywide `certified_simultaneous` vs `unconditional_all` vs `random_withheld_simultaneous` vs `scalar_certified_simultaneous` vs `no_eco` on total city emissions, CDR, travel time, and non-additivity gap (`simultaneous_delta - sum(isolated_deltas)`).

## Verification Requirements
Write thorough unit tests in `scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py` covering:
1. Baseline-only anti-leakage guard: passing a treatment run (`strategy != "no_eco"`) to `freeze-predictions` raises `ValueError`.
2. Cryptographic pre-treatment seal: `build-treatment-manifest` rejects invalid/missing `--git-commit-sha` or tampered `STAGE2C_PROSPECTIVE_PREDICTIONS_LOCKED.json`.
3. Static-signal negative control (Bologna): verifies $\widehat{\Pi}_4^a \equiv 0.0$ on static TLS catchments.
4. Certification rule $I_j^a$ exact boundary tests: `U_0.95(R) < 1.0` + clears + supported -> `1`; `U_0.95(R) >= 1.0` -> `0`; baseline fails clearance (`CDR < 0.99`) -> `0`; unsupported measurements -> `0`.
5. End-to-end synthetic 24-catchment prospective evaluation verifying: Spearman CI > 0, >=35% MAE gain over zero & scalar, >=80% prediction coverage separate from deployed coverage, AUROC >= 0.85 (and `"insufficient_events_not_identified"` when < 3 collapses), 6-arm policy comparison over ALL catchments (including abstentions), permutation test vs random matched withholding, spatial-overlap cluster bootstrap, simultaneous overlapping trial evaluation, and `INTEGRITY_HOLD` / `INCOMPLETE_EVIDENCE` fail-closed verdicts.

Run `pytest scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py -q --tb=short` and confirm **100% PASS**. Report concisely in English.
