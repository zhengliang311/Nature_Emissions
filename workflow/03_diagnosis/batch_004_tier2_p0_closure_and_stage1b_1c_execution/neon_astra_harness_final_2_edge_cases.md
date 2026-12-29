# Neon Surgical Harness — Round 3 Final 2-Item Edge Tightening (`v8_2` & `v8_3`)

## Mission
Close the final two residual edge cases reported in `workflow/03_diagnosis/batch_004_tier2_p0_closure_and_stage1b_1c_execution/02f_round3_cycle2_codex_readonly_audit.md` (`P0-01` uncorrected sibling-lane dilution, `P0-02` full-comparator mean+median residual sensitivity) with explicit regression tests.

## File Whitelist (STRICT — Do NOT touch any other file!)
- `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py`
- `scripts/stage11_v8_route_d/v8_3_batch_worker_and_tournament.py`
- `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`
- `scripts/stage11_v8_route_d/tests/test_v8_3_tournament.py`

## Exact Fixes Required
1. **`P0-01` (`v8_2_catchment_observer_and_runner.py` in `reconcile`)**:
   - On any split edge that has one or more emergency-stop-corrected lanes (`affected_lanes`), ALSO evaluate the **uncorrected sibling lanes** (`lane not in affected_lanes` on `edge in affected_split_edges`) against their OWN uninflated denominator:
     - `scale = max(1e-4 if i == 4 else 1e-3, sum(abs(y[i]) for _, y in uncorrected_rows))`
     - `uncorrected_split_error = max(sum(abs(x[i] - y[i]) for x, y in uncorrected_rows) / scale)`
   - Store `audit["max_uncorrected_sibling_rel_error"] = uncorrected_split_error` and require `uncorrected_split_error <= .002` inside `adjusted["within_0_2_percent"]`!
   - Add regression test reproducing the auditor's exact counterexample: 2 mg CO2 transferred from lane 0 to lane 1 PLUS 3,000 mg emergency-stop correction on lane 2 (with zero vehicle lifetime error and zero corrected-lane error) -> MUST return `within_0_2_percent_v2 == False` with `max_uncorrected_sibling_rel_error == 2.0`!
2. **`P0-02` (`v8_3_batch_worker_and_tournament.py` in `_residual_bounds`, `_contrast`, `_gate`, `evaluate`)**:
   - Compute `residual_demand_bounds` for **EVERY** comparator pair (`comparator in pairs`), pricing unfinished vehicles of BOTH `treatment` and `comparator` at the matched untreated `no_eco` run's mean system emissions per completed vehicle (`kg_per_vehicle = untreated[CO2["system_complete"]] / max(1, untreated["cohort_arrived"])`).
   - Compute BOTH `upper_bound_mean_ci95_high` AND `upper_bound_median_ci95_high` (using the exact same corridor-block bootstrap `draws` on `symmetric = delta + (arm_res + comp_res) * kg_per_vehicle`, and similarly `adjusted_upper_bound_mean_ci95_high` / `adjusted_upper_bound_median_ci95_high`).
   - In `_gate(...)`, require `residual_bounds_preserve_dominance` across **ALL required comparators**:
     - Every `comparator in BASELINES` (present in `pairs`): `max_residual_unfinished_veh == 0 or (upper_bound_mean_ci95_high < 0 and upper_bound_median_ci95_high < 0)`.
     - `WITHHOLDING` (when present in `pairs`): `max_residual_unfinished_veh == 0 or upper_bound_mean_ci95_high < 0`.
   - Note: When all runs clear 100% (`max_residual_unfinished_veh == 0`), `residual_bounds_preserve_dominance` is `True` unchanged!
   - Add regression tests reproducing BOTH of the auditor's counterexamples (95%-completion panel with 1 kg GRG advantage over `pure_red_v8`, and 95%-completion panel with untreated median CI upper bound `-60 kg` that flips positive under symmetric residual bound) -> BOTH MUST fail `residual_bounds_preserve_dominance` and NOT receive `FORK1_PASS`!

## Verification
Run `pytest scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py scripts/stage11_v8_route_d/tests/test_v8_3_tournament.py -q --tb=short` and confirm 100% PASS. Report concisely in English.
