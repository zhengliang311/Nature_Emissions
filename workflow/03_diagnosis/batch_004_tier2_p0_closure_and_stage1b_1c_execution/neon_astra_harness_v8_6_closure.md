# Neon Surgical Harness Prompt — Close All 6 Findings (1 P0 + 3 P1 + 2 P2) in `v8_6_stage2c_prospective.py`

## Context & Objective
An independent read-only audit (`workflow/03_diagnosis/batch_004_tier2_p0_closure_and_stage1b_1c_execution/02j_v8_6_codex_readonly_audit.md`) of `scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py` found 1 P0, 3 P1, and 2 P2 defects. Close all 6 cleanly with strict regression tests in `scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py`, keeping Python 3.10+ compatibility intact.

## Strict File Whitelist (DO NOT touch any other file!)
1. `scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py`
2. `scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py`

## Exact Fixes Required

### 1. [P0] Complete Prediction Lock Arm Coverage (`v8_6_stage2c_prospective.py:562,608-610,644-646,920-921,984-988,1030`)
- Never permit a partial prediction lock (e.g., `pure_red_v8`-only) to generate full 3-arm treatment manifests or pass `evaluate-stage2c` with `PREDICTION_GATES_PASS`.
- Require that the locked predictions JSON contains predictions for EVERY required evaluated arm (`{"pure_red_v8", "grg_v8", "grg_h_v8"}`, or every non-`no_eco` arm in the target policy set / manifest) for EVERY registered catchment in the city before `build-treatment-manifest` emits any jobs and before `evaluate-stage2c` can return `PREDICTION_GATES_PASS`.
- Specifically:
  - In `build-treatment-manifest`: fail closed (`ValueError`) if any requested treatment arm (default full lock `("pure_red_v8", "grg_v8", "grg_h_v8")`) or any registered catchment is missing from `predictions["catchments"]` / `predictions["arms"]`.
  - In `evaluate-stage2c`: fail closed to `INTEGRITY_HOLD` (or `INCOMPLETE_EVIDENCE` if runs are missing, `INTEGRITY_HOLD` if lock is incomplete for evaluated arms) whenever any required arm (`pure_red_v8`, `grg_v8`, `grg_h_v8`) is missing from the lock or missing its certification comparison (`grg_v8` and `grg_h_v8` certification comparisons MUST both be present and verified!).

### 2. [P1] Advisory Window Completeness Verification (`v8_6_stage2c_prospective.py:261-268,685-686`)
- Do NOT accept a zero-duration or truncated advisory window as a valid full treatment run.
- Verify in `_audit` / treatment validation that every non-`no_eco` run has advisory window matching the run's full scoring window (`advisory_start_s` / `advisory_end_s` or `cfg` / `advisory_telemetry` fields matching `scoring_start_s` and `scoring_end_s`, with strictly positive scoring duration `scoring_end_s > scoring_start_s`, and `advisory_telemetry["advisory_window_active"]` / full-window active steps consistent with `v8_2_catchment_observer_and_runner.py` lines 945-947 & 1892-1895). Check exact telemetry/config keys emitted by `v8_2` before writing the check so real `v8_2` runs always pass while zero-duration / partial-window treatments fail closed to `INTEGRITY_HOLD`!

### 3. [P1] Paired Demand Cohort Equality (`v8_6_stage2c_prospective.py:269-282,705-707,823-835`)
- Two individually conserved runs (`100/100` vs `80/80`) MUST NOT be paired as matched counterfactuals.
- Enforce exact equality of `cohort_due_count` (and matching `scoring_start_s`, `scoring_end_s`, `clearance_end_s`, `seed`, `catchment_sha256`) between every treatment run and its paired `no_eco` baseline run; mismatch triggers `INTEGRITY_HOLD` with an explicit integrity failure record.

### 4. [P1] Graceful Handling of Truncated / Corrupted Gzip Measurement Files (`v8_6_stage2c_prospective.py:658-663,701-716,974-1000`)
- Never let a truncated or corrupt `.xml.gz` / `.json.gz` measurement or run file raise an uncaught `EOFError`, `gzip.BadGzipFile`, `ET.ParseError`, `OSError`, or `json.JSONDecodeError` that crashes `evaluate-stage2c` and leaves a stale prior summary JSON on disk.
- Catch read/parse/decompression errors cleanly, record an explicit integrity failure for that catchment/run, emit `INTEGRITY_HOLD` atomically to the output summary JSON, and return clean non-zero or integrity verdict as designed.

### 5. [P2] Resample-Exact Catchment-Bootstrap VKT Coverage (`v8_6_stage2c_prospective.py:868-887,901-907`)
- In catchment-level bootstrap resampling, compute `covered_vkt_share` strictly from the resampled catchments' deployment indicators (not retaining deployment union flags from catchments absent in the bootstrap draw!).
- Verify explicitly that a resample containing zero deployed catchments yields `covered_vkt_share == 0.0` (never `41.18%` leaked from an unsampled overlapping catchment).

### 6. [P2] Distinct 684-Case Qualification Ledger Validation (`v8_6_stage2c_prospective.py:316-325`)
- Verify that the qualification ledger (`V8_1_QUALIFICATION_684.json`) contains 684 **distinct** canonical case identities (check actual keys in `05_experiment_runs/stage11_v8_route_d/stage1a_qualification/V8_1_QUALIFICATION_684.json`), rejecting a malformed file that repeats 4 cases 171 times.

## Anti-Drift & Verification Requirements
- Do NOT touch any Munich or Bologna simulation inputs or run any simulations.
- Keep strict Python 3.10 syntax and stdlib compatibility (`ast.parse(..., feature_version=(3, 10))`).
- Add targeted unit tests in `scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py` covering ALL 6 fixes above (including exact reproductions of every probe from `02j_v8_6_codex_readonly_audit.md`).
- Run `pytest -q scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py` and verify 100% PASS, plus Python 3.10 AST syntax check.
- Reply concisely in English with exact line citations and test results.
