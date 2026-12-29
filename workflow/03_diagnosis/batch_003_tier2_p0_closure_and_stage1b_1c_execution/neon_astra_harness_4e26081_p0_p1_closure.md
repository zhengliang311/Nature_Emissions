# Neon Surgical Harness Prompt — Close All 2 P0 + 5 P1 + 1 P2 Findings from `02u_codex_readonly_audit_4e26081.md`

Reply in **English**.

## Mission
Independent read-only forensic audit (`workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/02u_codex_readonly_audit_4e26081.md`) confirmed all core accounting mechanisms in `4e26081` are sound, and identified **2 P0 + 5 P1 + 1 P2** exact defects. Close EVERY SINGLE ONE cleanly without weakening any tolerance, and verify with focused regression tests + full `pytest scripts/stage11_v8_route_d/tests/ -q` (`0` failures).

## File Whitelist (EDIT ONLY THESE FILES)
- `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py`
- `scripts/stage11_v8_route_d/v8_3_batch_worker_and_tournament.py`
- `scripts/stage11_v8_route_d/v8_4_stage1c_causal_factorial.py`
- `scripts/stage11_v8_route_d/v8_5_stage2_phase_diagram.py`
- `scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py`
- `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`
- `scripts/stage11_v8_route_d/tests/test_v8_3_tournament.py`
- `scripts/stage11_v8_route_d/tests/test_v8_4_causal.py`
- `scripts/stage11_v8_route_d/tests/test_v8_5_phase.py`
- `scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py`

**HARD ANTI-DRIFT BAN**: Do NOT touch `v8_0`, `v8_1`, `v8_7`, `v8_8`, `java/`, `lean4/`, or weaken ANY `0.002` threshold. Keep `--precision 10` in `v8_2`.

---

## Exact Closure Specifications

### P0-1 (`v8_3` + `v8_2` helper): Zero-Slack Numerical Cohort Conservation Audit (Eliminate `<= 10` Slack & Flag-Only Bypass)
- Ref: `v8_3_batch_worker_and_tournament.py:340–364,381–413`
- Fix:
  1. Always verify the numerical conservation balance directly from the recorded ledger counts (never trust `cohort_conservation_ok == True` blindly without checking `arrived + running_end + waiting_end + reservoir_removed == expected_due` when those fields exist!).
  2. For legacy `48b9b55` run JSONs that lack `fixed_window_due_count` / `deferred_substep_departures`:
     - NEVER allow an arbitrary `<= 10` slack!
     - Instead, in `v8_3.evaluate()`, compute the EXACT deterministic substep-boundary departure count (`depart in (scoring_end_s - step_length, scoring_end_s)`) for each corridor directly from `corridors[cid]["sumocfg"]` using a shared helper in `v8_2` (handling both `<vehicle>`/`<trip>` and periodic `<flow>`).
     - Require EXACT equality (`residual == 0`):
       - `complete_clearance`: `arrived + running_end + waiting_end + reservoir_removed == cohort_due_count` AND `loaded == cohort_due_count` AND `cohort_conservation_residual == 0`,
       - `fixed_window`: `arrived + running_end + waiting_end + reservoir_removed == cohort_due_count - exact_substep_count` (or when `fixed_window_due_count` is present in new runs, `== fixed_window_due_count` with `residual == 0`).
     - If `exact_substep_count` is not provided (e.g., unit test calling `_audit_run` directly without route metadata), require strict `cohort_conservation_residual == 0` with ZERO slack (`0`, never `<= 10`!).
  3. Add a unit test reproducing the audit counterexample (`100` due, `99` loaded, `residual=1`, no scheduled substep departure) and proving `_audit_run` returns `False`, while a corridor with exact `exact_substep_count == 2` and `loaded == due - 2` with zero balance residual returns `True`.

### P0-2 (`v8_2`): Fix Same-Step Collision Reinsertion `KeyError` in `TrueSignalDischargeObserver`
- Ref: `v8_2_catchment_observer_and_runner.py:615–621,1426–1447,1526–1536,2068–2071`
- Fix:
  1. When a vehicle is reinserted on another lane in the same step (`teleports` / same-step collision reinsertion) and its normal road transition is skipped, ensure `TrueSignalDischargeObserver.step(...)` does NOT unconditionally index `transitions[vid]` (handle missing transition cleanly without fabricating a physical stop-line crossing!).
  2. Add a direct regression test reproducing the exact simulated-TraCI counterexample (same-step collision reinsertion onto another lane) and asserting ZERO `KeyError` and no fabricated stop-line crossing.

### P1-1 (`v8_2`): Unresolved Teleport Movement on Unfinished Vehicles Must Not Escape Diagnostics
- Ref: `v8_2_catchment_observer_and_runner.py:1437–1441,1799–1811,1881,2182–2184`
- Fix:
  1. Ensure any vehicle placed in `self.incomplete` due to an unresolved teleport / missing lane observation that remains unfinished at simulation end (or has unresolved teleport emission loss) is NOT silently ignored by diagnostics or `tripinfo_conservation` — explicitly surface `incomplete_teleported_vehicles` / non-zero diagnostic or fail conservation when unverified movement occurred.
  2. Add a regression test reproducing the in-memory counterexample and asserting it is caught.

### P1-2 (`v8_4`): Align Stage 1C Raw JSON Integrity Check with Stage 1B CSV Integrity Check
- Ref: `v8_3_batch_worker_and_tournament.py:409–413` · `v8_4_stage1c_causal_factorial.py:70–75,88–101`
- Fix:
  1. In `v8_4._reconciled(run)` (and anywhere Stage 1C validates raw Stage 1B JSONs), enforce the EXACT SAME integrity predicate as `v8_3._audit_run` (including `invalid_live_samples == 0`, `missing_arrival_intervals == 0`, `unresolved_lane_transitions == 0`, `within_0_2_percent_v2`, and zero-slack cohort conservation).
  2. Add a test proving a raw run with `unresolved_lane_transitions == 1` is rejected identically by both CSV and raw-JSON paths.

### P1-3 (`v8_5`): Stage 2A/B Evaluation Must Reject Omitted Expected Controller Arms
- Ref: `v8_5_stage2_phase_diagram.py:217–221,936–978,1069–1079,1122–1123`
- Fix:
  1. In `evaluate_stage2ab`, do NOT allow a missing expected guarded arm (`grg_v8` or `grg_h_v8`, or whichever arms are declared in the manifest / expected default set) to silently shrink the slice denominator and report `passed=True`. Validate completeness of all expected arms per block/corridor/seed (or accept explicit `--expected-guarded-arms` defaulting to `GUARDED_ARMS = ("grg_v8", "grg_h_v8")`, failing evaluation if an expected arm is absent!).
  2. Add a regression test proving a synthetic panel omitting `grg_h_v8` fails the default completeness check unless `--expected-guarded-arms grg_v8` is explicitly declared.

### P1-4 & P1-5 (`v8_6` + `v8_3`): Stage 2C `--focal-arms` Consistency & End-to-End Provenance Verification
- Ref: `v8_6_stage2c_prospective.py:596,634–647,704–722,752–767,1050,1136` · `v8_3_batch_worker_and_tournament.py:129–157`
- Fix:
  1. **P1-4**: In `v8_6`, allow `build-treatment-manifest` and `evaluate-stage2c` to honor the locked `arms` subset recorded in `STAGE2C_PROSPECTIVE_PREDICTIONS_LOCKED.json` (while still requiring at least one certification arm and rejecting empty/unknown arms), OR explicitly validate that `freeze-predictions` only accepts the full required `ARMS` unless `--allow-arm-subset` is set; cleanest & most consistent: default `ARMS` = all 4 (`glidepath_ead_v8`, `pure_red_v8`, `grg_v8`, `grg_h_v8`), and `build-treatment-manifest` + `evaluate-stage2c` iterate over `locked["arms"].keys()` validated as a non-empty subset of `ARMS`!
  2. **P1-5**: Preserve Stage 2C prospective provenance end-to-end: in `v8_3.run_shard` (or `v8_2.run_v8_simulation`), preserve safe optional provenance metadata passed in `job["cfg"]` (e.g., `prospective_provenance: {"prediction_lock_sha256": ..., "git_commit_sha": ..., "prediction_lock_file": ...}`) into the saved run JSON (without affecting simulation physics or `job_fingerprint` unfairly — wait: include or keep separate provenance block in run JSON!), AND in `v8_6.evaluate_stage2c`, verify that every treatment run JSON carries the matching `prediction_lock_sha256` and `git_commit_sha`!
  3. Add regression tests for both P1-4 (subset round-trip) and P1-5 (tampered or missing provenance fails `evaluate-stage2c`).

### P2-1 (`v8_2`): Accurate Naming for Deferred Substep Departures
- Ref: `v8_2_catchment_observer_and_runner.py:1893–1909`
- Rename `unloaded_substep_boundary` -> `deferred_substep_departures` (accurately reflecting departures scheduled in `(end - dt, end)` whose SUMO step tick falls at `end`).

---

## Verification (Mandatory)
Run and report EXACT outputs of:
```powershell
pytest scripts/stage11_v8_route_d/tests/ -q
git -c safe.directory=E:/papers/Nature_Emissions diff --stat
git -c safe.directory=E:/papers/Nature_Emissions diff --check
```
All tests MUST pass (`0` failures, `0` skips).
