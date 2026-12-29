# Neon Surgical Harness — Stage 0B Empirical Closure (`v8_0_empirical_open_data.py`)

## Mission
Close all Tier-2 empirical robustness and audit follow-ups from `workflow/03_diagnosis/batch_002_stage0b_open_data_and_stage1a_grg_rebuild/03_web_pro_round2_review.md` Section 1.3 in `scripts/stage11_v8_route_d/v8_0_empirical_open_data.py` and `scripts/stage11_v8_route_d/tests/test_v8_0_empirical.py`, while preserving 100% backward compatibility with all existing functions, CLI arguments, and all 23 existing tests.

## File Whitelist (STRICT — Do NOT touch any other file!)
- `scripts/stage11_v8_route_d/v8_0_empirical_open_data.py`
- `scripts/stage11_v8_route_d/tests/test_v8_0_empirical.py`

## Anti-Drift & Integrity Rules
1. Do NOT touch `v8_1`, `v8_2`, `v8_3`, `v8_4`, `v8_5`, or any existing experiment JSON files.
2. Do NOT fabricate manual human video inspection — label the NGSIM 250-row cross-audit honestly as `"independent_raw_trajectory_waveform_verification"`.
3. Every statistical model must use real data-driven estimators with finite-value guards (`allow_nan=False` JSON safe) and clean status codes when sparse/separated.
4. Keep code concise, idiomatic, deterministic, and fast.

## Exact Technical Specifications

### 1. Hamburg FROST Sensitivity & Nonlinear 0–10 s Gap-Out Hazard
Preserve `fit_green_hazard(rows)` and existing keys in `hamburg_summary.json` unchanged. Add:
- `controller_id` extraction helper: from movement `name` (e.g. `"353_2"` -> `"353"` by splitting on `"_"` when present, else `str(thing_id)`). Pass `controller_id` into risk rows in `fetch_and_analyze_hamburg_frost` (keeping `green_risk_rows(..., controller_id=None)` backward-compatible with default `None`).
- `fit_green_hazard_sensitivity(rows)` (called automatically inside `fetch_and_analyze_hamburg_frost` and stored under `"hazard_sensitivity"` in `hamburg_summary.json`; also expose a helper/CLI flag or `hamburg-sensitivity` subcommand if helpful, though re-running `hamburg` on a cached `--out-dir` already replays from cache with zero network calls!):
  1. `full_movement_day`: existing linear `delta_req_s` clustered by `movement × day` (plus `or_3s = exp(3 * beta)` when `beta is not None`).
  2. `full_controller_day`: same linear `delta_req_s` clustered by `controller × day` (using `controller_id` if present else `movement`), reporting `n_controllers` and `n_clusters`.
  3. `restricted_0_10s_movement_day` and `restricted_0_10s_controller_day`: same fixed-effects discrete-time logit (`movement × elapsed_green_s × program × pt_request`) restricted to `0 <= delta_req_s <= 10.0`, reporting `beta`, `se`, `p`, `ci95`, `or_3s`, `n_risk`, `n_events`, `n_clusters`, `n_strata`.
  4. `threshold_ge_2s_controller_day` and `threshold_ge_3s_controller_day`: same fixed-effects logit with binary regressor `I(delta_req_s >= 2.0)` and `I(delta_req_s >= 3.0)` (clustered by `controller × day`, plus `odds_ratio = exp(beta)` and `odds_ratio_ci95`).
  5. `nonlinear_bins_0_10s`: fixed-effects discrete-time logit with multivariate step indicators for `delta_req_s` bins `[1,2)`, `[2,3)`, `[3,4)`, `[4,5)`, `[5,10)`, `>=10` (reference `[0,1)`), using Schur-complement Newton-Raphson (generalizing the scalar Schur step to a small `p × p` Fisher information matrix `H = Z^T W Z`, `p <= 6`, with cluster-robust sandwich covariance `H^{-1} (sum_c s_c s_c^T) H^{-1} * G/(G-1)` on `controller × day` clusters, and dropping collinear/empty bins cleanly). Return per-bin `beta`, `se`, `p`, `odds_ratio`, `odds_ratio_ci95`, `n_risk`, `n_events`.
  6. `no_delayed_reporting`: re-run `full_controller_day`, `restricted_0_10s_controller_day`, and `threshold_ge_3s_controller_day` strictly on rows where `result_time_after_grid == False` (excluding both `True` and `None`), reporting `excluded_delayed_count` and `excluded_missing_count`.
  7. `unique_controller_subset`: if multiple movements share the same `controller_id`, keep the lexicographically first `movement` per `controller_id` and re-run `full_controller_day`, `restricted_0_10s_controller_day`, and `threshold_ge_3s_controller_day` (report `n_movements_before`, `n_movements_after`).

### 2. NGSIM 250-Row Independent Raw-Trajectory Verification
Add `verify_ngsim_audit_sample(csv_path_or_dir, audit_csv, out_audited_csv, out_json)` and CLI subcommand `audit-ngsim`:
- Reads `audit_csv` (e.g. `V8_0_NGSIM_250_MANUAL_AUDIT.csv`) and independently streams the raw DOT CSV(s) filtering ONLY to the `(location, session, vehicle_id)` keys present in `audit_csv` (plus matching preceding vehicles if needed).
- Independently verifies for every row in `audit_csv`:
  1. `bracket_verified`: exact contiguous frames `pre_frame`, `post_frame = pre_frame + 1` exist in raw DOT data and computed `pre_m <= stop_line_m < post_m` agrees with CSV `pre_m`, `post_m`, `crossing_time_s` within `1e-5`.
  2. `pre_release_stop_verified`: raw frames `[release_frame - 20, release_frame - 1]` are contiguous, all upstream `<= stop_line_m`, and all `v_vel < STOP_FPS`.
  3. `forward_motion_verified`: vehicle speed at `post_frame` is `> 0` and net downstream displacement across `[pre_frame, post_frame]` is `> 0`.
  4. `lane_change_flag_verified`: independently recomputed within-section lane change within `30 m` agrees with `lane_change`.
  5. `blocked_flag_verified`: independently recomputed downstream 20-frame re-stop within `30 m` agrees with `blocked`.
  6. `censored_flag_verified`: independently recomputed incomplete 30 m downstream follow-up / frame gap agrees with `censored`.
  7. `all_checks_passed`: boolean AND of all 6 checks.
- Writes `out_audited_csv` (original columns + the 7 verification columns + `audit_mode="independent_raw_trajectory_waveform_verification"`) and `out_json` summarizing `n_rows`, `n_verified`, `pass_rate`, per-check failure counts, stratum breakdown, and explicit `limitations` noting this is automated raw-trajectory verification rather than human video review.

### 3. 4-City Exposure Audit Enhancements
- **Coverage support in `_ratios(...)`**: Add `"coverage_support"` dict summarizing per-unit valid hours (`n_units`, `min_hours`, `p10_hours`, `median_hours`, `p90_hours`, `max_hours`, `units_ge_720h`, `units_ge_4380h`, `units_ge_7008h`, `share_ge_4380h`, `share_ge_7008h`) and `"q90_over_q995_ge_720h"` and `"q90_over_q995_ge_4380h"` sensitivity distributions.
- **Paris within-arc + hour-of-day turnover (`paris_occupancy`)**:
  - In `_paris_records(path)`, support `"api:YYYY-MM-DD:YYYY-MM-DD"` (inclusive UTC start date to exclusive UTC end date, queried day-by-day using the existing Paris endpoint) in addition to `"api:YYYY"` and local JSON/CSV files.
  - In `paris_occupancy(records)`, compute `"within_arc_turnover"` on records with valid `(iu_ac, t_1h, q, k)`:
    - Parse hour-of-day `0..23` from `t_1h`.
    - Direct paired within-arc summary: for every arc (`iu_ac`) having observations in BOTH `15 <= k < 25` and `k >= 25`, compute `arc_median(q | k >= 25) - arc_median(q | 15 <= k < 25)` (and same-hour paired differences when both regimes occur in the same `(iu_ac, hour_of_day)` cell!), reporting `n_paired_arcs`, `median_flow_change_veh_h`, `mean_flow_change_veh_h`, `share_arcs_flow_drops`.
    - Fixed-effects OLS of `q` on `I(15 <= k < 25)` and `I(k >= 25)` (reference `k < 15`) controlling for `iu_ac` FE + `hour_of_day` FE (iterative alternating demeaning / Frisch-Waugh-Lovell projection with arc-clustered SEs), reporting coefficients for `mid_15_25_vs_low`, `high_ge25_vs_low`, and the direct turnover contrast `high_ge25_minus_mid_15_25` with cluster-robust SE, `t`, `p`, and 95% CI!
- **NYC explicit scope labeling + optional balanced 5-borough query**:
  - In `parse_nyc_soda(records)`, add `"boroughs_covered": sorted(boroughs)`, `"n_boroughs": len(boroughs)`, and `"scope": "all_five_boroughs" if len(boroughs) == 5 else "partial_borough_extract_not_citywide"` (plus `"single_borough_label": next(iter(boroughs)) if len(boroughs) == 1 else None`).
  - Add optional `--nyc-balanced-per-borough` (int, default `0`) to `exposure` CLI and `build_multicity_exposure(..., nyc_balanced_per_borough=0)`. When `> 0`, query `nyc_balanced_per_borough` records for each of `("Bronx", "Brooklyn", "Manhattan", "Queens", "Staten Island")` via `$where=boro='<B>'` from the open NYC SODA API.

## Verification Requirements
Add thorough unit tests in `scripts/stage11_v8_route_d/tests/test_v8_0_empirical.py` covering:
1. Hamburg `fit_green_hazard_sensitivity` on synthetic data with true `0-10s` step jump at `>= 3 s` (verifying `restricted_0_10s`, `threshold_ge_3s`, `nonlinear_bins_0_10s`, `controller_day` clustering, `no_delayed_reporting` filtering, and `unique_controller_subset`).
2. `verify_ngsim_audit_sample` on synthetic NGSIM CSV + audit CSV (passing exact rows AND flagging a deliberately corrupted row).
3. `_ratios` coverage support (`ge_720h`, `ge_4380h`), `paris_occupancy` within-arc + hour-of-day turnover (verifying negative `high_ge25_minus_mid_15_25` when flow bends down within the same arc/hour even if high-capacity arcs have higher average occupancy!), and `parse_nyc_soda` scope labeling (`single_borough_extract_not_citywide` vs `all_five_boroughs`).

Run `pytest scripts/stage11_v8_route_d/tests/test_v8_0_empirical.py -v` and confirm 100% PASS, and summarize all changes concisely in English.
