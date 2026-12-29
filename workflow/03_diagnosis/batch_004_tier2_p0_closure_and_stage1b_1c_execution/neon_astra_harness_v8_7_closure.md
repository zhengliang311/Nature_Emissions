# Neon Surgical Harness Prompt — Close All 6 P0s + 6 P1s in `v8_7_stage3_matsim_and_bev.py` & `CoupledV8CordonScenario.java`

## Context & Objective
An independent read-only forensic audit (`workflow/03_diagnosis/batch_004_tier2_p0_closure_and_stage1b_1c_execution/02n_v8_7_codex_readonly_audit.md`) of commit `7dc5ba0` identified 6 P0 and 6 P1 defects in Stage 3A/3B. Close ALL 12 cleanly with strict regression tests covering every single adversarial probe from the audit!

## Strict File Whitelist (DO NOT modify `v8_0`–`v8_6` or any other file!)
1. `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`
2. `scripts/stage11_v8_route_d/java/CoupledV8CordonScenario.java`
3. `scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py`

## Exact Fixes Required

### P0-1 — Cross-Scale Temporal Alignment (Zero Boundary Double-Counting or Omission)
- **Java (`CoupledV8CordonScenario.java:290-308`)**: When a car traversal spans from `t0` (`LinkEnterEvent`) to `t1` (`LinkLeaveEvent`) across a 15-min bin boundary (e.g., `06:59:50 -> 07:00:15` or `07:59:50 -> 08:00:10`), split `sum_tt_s` and fractional traversal weight `dt_bin / (t1 - t0)` **proportionally by time overlap** across each crossed 15-min bin (`0..143`) and each crossed hour (`0..35`), so `sum_bins(dt_bin) == (t1 - t0)` and `sum_bins(frac_count) == 1.0`! (Keep total distance `frac_count * length_m` conserved to `1e-12`!)
- **Python (`v8_7_stage3_matsim_and_bev.py:320-327, 345-363, 423-436`)**: Match the exact substituted cordon window between macro MATSim and micro SUMO:
  - For **fixed-window peak (`07:00–08:00`, bins `28..31`)**: subtract `E_macro_cordon(bins 28..31)` and add `E_micro_cordon_fixed_window(07:00–08:00)`.
  - For **clearance-aligned full-day (`00:00–36:00`)**: subtract `E_macro_cordon` over the EXACT SAME temporal window `[scoring_start_s, clearance_end_s)` (e.g., `07:00–08:30`, bins `28..33`) as `E_micro_cordon_complete_clearance` (or report BOTH fixed-window substitution `[07:00,08:00)` and clearance-window substitution `[07:00,08:30)` explicitly, with exact non-overlapping bin partition verified by test!).

### P0-2 — Spatial Demand Coverage & Car-Only vs Bus Fleet Alignment
- **Spatial Coverage (`v8_7:139-174, 205-208, 425-430`)**: Reject unpopulated `ALL_SIGNALIZED` mapping against geographically restricted Mitte demand! Require explicit `--controlled-edges` / `--corridors-meta` (or filter/verify that every mapped cordon edge has non-zero baseline route/demand support, rejecting any cordon map where `> 20%` of mapped approaches lack demand coverage in the SUMO route files).
- **Car-Only vs Bus Fleet Consistency (`CoupledV8CordonScenario.java:252-260`, `v8_7:425-430`)**: Because MATSim `final_link_*_car.csv.gz` tracks passenger cars only (and PT emissions are added separately via `pt_co2_uba_longrun_kg`), subtract `bus_co2_kg` from SUMO cordon substitution (or extract car-only cordon emissions `cordon_car_co2_kg = cordon_total_co2_kg - cordon_bus_co2_kg` while reporting `cordon_bus_co2_kg` separately alongside MATSim PT!) so buses are NEVER double-counted!

### P0-3 — True Undamped Link-Group Fixed-Point Convergence
- **Fix `v8_7:471-480, 516-519, 540-564`**:
  - Compute per-link-group (`core`, `catchment_ring`, or per-corridor group) `alpha_raw_z`, `tt_ratio_raw_z`, and `fc_raw_z` (never only aggregate scalars).
  - Compute **strictly UNDAMPED** residuals between consecutive raw evaluations: `res_demand_agg = |alpha_raw(k) - alpha_raw(k-1)|`, `res_demand_zone = max_z |alpha_raw_z(k) - alpha_raw_z(k-1)|`, `res_tt = max_z |tt_raw_z(k) - tt_raw_z(k-1)|`, `res_cap = max_z |fc_raw_z(k) - fc_raw_z(k-1)|` (comparing raw `k` vs raw `k-1` — NEVER damped vs raw, so `1 -> 1.019 -> 0.991` with a `2.8%` raw swing MUST NOT converge!).
  - Reject any non-finite (`NaN`/`inf`) residual immediately (`all(math.isfinite(...))` required for ALL four residuals!).

### P0-4 — Bounded Censored Emissions in Stage 3A & Stage 3B
- **Stage 3A (`v8_7:480-482, 553-569`)**: Require `sumo_cleared == True` (zero unfinished vehicles at clearance end) OR compute explicit residual-demand emission bounds (identical to `v8_3._residual_bounds`) and withhold `converged_strict` / directional dominance whenever `unfinished > 0` can flip the sign or break convergence!
- **Stage 3B (`v8_7:1000-1006, 1067-1090`)**: Enforce residual-unfinished-demand upper bounds (`delta + max(0, arm_unfinished - base_unfinished) * kg_per_veh` and symmetric bound) before granting dominance or PASS (`99/100` vs `100/100` MUST NOT blindly pass without residual-demand bounding!).

### P0-5 & P0-6 — Independent Stage 3B Accounting Re-Verification & Full Fingerprint Identity
- **Fix `v8_7:984-1039, 1075-1078`**:
  - Do NOT blindly trust boolean flags (`within_0_2_percent`, `cohort_conservation_ok`). Re-verify independently from numeric fields: `cohort_due_count >= 0`, `0 <= cohort_arrived <= cohort_due_count`, `unfinished_running_end >= 0`, `uninserted_waiting_end >= 0`, exact conservation `cohort_due == arrived + running_end + waiting_end + reservoir_removed`, `total_travel_time_s >= 0`, non-null integer `collisions_total >= 0` & `teleports_total >= 0`, AND numeric V2 relative errors (`co2_rel_error_v2`, `net_elec_rel_error_v2`, `zone_self_rel_error_v2`, `split_edge_self_rel_error_v2`, `lane_grouped_edge_rel_error_v2`, `split_lane_rel_error_v2`, `tripinfo_conservation`) all `<= 0.002`!
  - Verify paired `job_fingerprint` (`code_sha256` and `input_files_sha256` from `v8_3`) match between paired baseline and treatment runs (when present, fail closed on mismatch; require fingerprint presence in strict evaluation mode).

### All 6 P1 Fixes
1. **Readback coverage (`v8_7:241-258`, `Java:141-150`)**: Require at least one unmodified control link in `nce_readback_verification.json` (when unmodified links exist in the network) and reject empty readback payloads even for `feedback_disabled` unless explicitly marked `time_variant_network=false` with zero NCE links expected.
2. **Accounting completeness (`v8_7:314-331, 639-641`)**: Reject duplicate `(link_id, bin)` keys in CSV readers (raise `ValueError` -> `INTEGRITY_HOLD`), preventing duplicate rows from masking missing bins.
3. **Evaluator consistency (`v8_7:756-765, 792-823`)**: Reconcile stored peak & full-day totals against the sum of 15-min trajectory bins (`abs(stored - sum_bins) <= 1e-3`), failing closed to `INTEGRITY_HOLD` on mismatch.
4. **Sham qualification & atomic outputs (`v8_7:715-724, 814-823, 1186-1189`)**: Require `>= 3` finite paired sham seeds (matching Master Plan `n=3`), require `converged_strict == True` for `exceeds_sham_noise` on `R`/`A` arms, and atomically write/clear outputs on `INTEGRITY_HOLD` so stale CSVs never survive failed re-evaluation.
5. **Offline input binding (`v8_7:301, 584-609`)**: Bind `scale_factor` (`10.0` vs `100.0`) and `matsim_net_sha256` into cached manifests and verify network hash matches `cordon_map["matsim_net_sha256"]` on reuse!
6. **Negative Berlin edge IDs in CLI (`v8_7:1147-1149`)**: Handle leading-hyphen edge IDs like `-33231769#1` in `--controlled-edges` (identical to `v8_5` lines 1134–1139).

## Verification Requirements
- Add explicit regression tests in `tests/test_v8_7_matsim_and_bev.py` reproducing EVERY SINGLE P0 (`P0-1`..`P0-6`) and P1 (`P1-1`..`P1-6`) probe from `02n_v8_7_codex_readonly_audit.md`!
- Verify Python 3.10 AST grammar, Java 21 compilation against Berlin 6.4 JAR, and `pytest -q scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py` 100% PASS!
- Reply concisely in English with exact line citations and test results.
