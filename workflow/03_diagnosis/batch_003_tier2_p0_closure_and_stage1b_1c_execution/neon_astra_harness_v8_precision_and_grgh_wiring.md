# Neon Surgical Harness Prompt — V8 Accounting Precision Closure & `grg_h_v8` Pipeline Wiring

Reply in **English**.

## Mission
We just completed the full 1,235-run 19-arm Berlin Stage 1B V2 tournament (`1,235/1,235 ok`, `0` crashes, `max_co2_v2 = 9.01e-7`, `max_zone_v2 = 1.65e-5`, `complete_clearance_cohort_conservation_ok = 1,235/1,235`) and Stage 2C canaries (Bologna `bologna_c01` 100% PASS; Munich `munich_c01` `co2_v2 = 9.10e-8`, `v1 = True`, `worst = []`, `18/45,867` `tripinfo` vehicles flagged).

Forensic root-cause diagnosis across all 1,235 Berlin runs and the Munich canary isolated **four exact mechanical/serialization causes** (ZERO threshold weakening permitted) plus **exact pipeline wiring for the #1 Stage 1B arm (`grg_h_v8`) and green-phase focal adverse original arm (`glidepath_ead_v8`)** into Stages 1C, 2A/2B, and 2C.

Implement ALL five surgical fixes cleanly, verify every single fix with real `libsumo 1.25.0` unit/regression tests, and run the full `pytest` suite (`v8_0`–`v8_8`) to `100% PASS`.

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

**HARD ANTI-DRIFT BAN**:
- Do NOT touch `v8_1_controllers_and_qualification.py` (all 19 controller definitions and `684/684` qualification are frozen).
- Do NOT touch `v8_0`, `v8_7`, `v8_8`, `java/`, or `lean4/`.
- NEVER weaken ANY `0.002` (0.2%) error threshold, `tripinfo` per-vehicle threshold, or conservation residual check. Every fix must improve physical/numerical exactness or fix a verified bug.

---

## Exact Specifications

### 1. `v8_2`: Pass `--precision 6` to SUMO & Close Munich HBEFA4 Fuel-Cutoff `tripinfo` Rounding Discontinuity
- **Observed root cause**:
  - SUMO defaults to `--precision 2` (2 decimal places) in XML outputs (`tripinfo.xml`, `edgeData`, `laneData`).
  - **Effect A (44/78 Berlin V2 flags)**: On quiet internal junction lanes (e.g., `:1840309869_0`, `:5313339453_0`, `:4513891413_0`), `co2_kg` matches to `1e-15`, while `electricity_abs` (`~0.8 Wh`) suffers `±0.005 Wh` 2-decimal XML truncation (`0.005 / 0.8 = 0.006 > 0.002`).
  - **Effect B (Munich `munich_c01` `18/45,867` `tripinfo` flags, e.g., `van_delivery` `HBEFA4/LCV_diesel_N1-III_Euro-6ab` `prev=8.09 -> arrivalSpeed=7.98`)**: `tripinfo.xml` rounds `arrivalSpeed` to `±0.005 m/s` (`±0.01 m/s²` at `dt=0.5`), pushing a decelerating diesel vehicle across HBEFA4's discontinuous fuel-cutoff boundary (`0 mg/s` vs `1,676 mg/s`).
- **Required fix**:
  1. In `v8_2._start`, pass `["--precision", "6"]` to SUMO so `tripinfo.xml`, `edgeData`, and `laneData` emit 6-decimal precision (`±5e-7 m/s` and `±5e-7 Wh`). Verify in real `libsumo 1.25.0` that `--precision 6` works cleanly with `tripinfo-output` and `edgeData`/`laneData` and eliminates both 2-decimal rounding errors.
  2. In `v8_2.LiveLedger.finish_trips`, STILL keep the exact independent `emissionsDrivingCycle` check at nominal `(speed, (speed - prev.speed) / dt, prev.slope)`. If a decelerating vehicle (`speed < previous.speed`) fails `error > 0.002` at nominal `arrivalSpeed` solely because of residual floating-point / 6-decimal speed quantization across a discontinuous HBEFA4 fuel-cutoff cliff, verify at `v ± 1e-5` (still inside XML print precision when `--precision 6` is active — NEVER a wide search!) ONLY when the two bracket endpoints straddle a zero/nonzero fuel-cutoff jump, requiring all 5 pollutants to match `<= 0.002` at one exact bracket endpoint.
  3. Add real `libsumo 1.25.0` tests verifying: (a) `--precision 6` eliminates quiet-lane `electricity_abs` 2-decimal rounding on a small BEV crossing while keeping real transfer detection (`2.0`) intact, and (b) a decelerating `HBEFA4/LCV_diesel_N1-III_Euro-6ab` arriving right at the fuel-cutoff speed passes `tripinfo_conservation` cleanly without weakening the 0.2% check on genuine emission errors.

### 2. `v8_2` & `v8_3`: Fix Discrete-Step `fixed_window` Cohort Conservation (`697 / 1,235` False Flags)
- **Observed root cause**:
  - In `v8_2._freeze_routes`, vehicles with `begin <= depart < end` are included in `cohort_due_count`.
  - When `dt = 0.5` and `end = 28800.0`, vehicles with `depart in (28799.5, 28800.0)` (e.g., `196802` at `28799.51` and `224296` at `28799.74` in `berlin_mitte_c01`) are rounded by SUMO to step `28800.0 -> 28800.5` and are therefore NOT yet loaded when `fixed = _stats(sim)` snapshots at `now == 28800.0`.
  - Consequently, across all 1,235 runs, `complete_clearance_cohort_conservation_ok` is **`1,235 / 1,235` (`100%`, `residual = 0`)**, while `fixed_window` reports `residual = due - loaded = 1..3` on the 8 corridors having vehicles in `(28799.5, 28800.0)` even though `arrived + running_end + waiting_end + reservoir_removed == loaded` is exact!
- **Required fix**:
  1. In `v8_2._freeze_routes`, pass `dt` (`step_length`) and track BOTH:
     - `cohort_due_count`: all cohort vehicles/flows with `begin <= depart < end` (for `complete_clearance`), AND
     - `fixed_window_due_count`: cohort vehicles/flows whose SUMO discrete loading tick is `< end` (verify exact boundary `depart <= end - dt` vs `< end - dt` directly in `libsumo 1.25.0` at `dt = 0.5` and `dt = 1.0`!).
  2. In `v8_2.window("fixed_window", ...)`, evaluate `fixed_window` conservation against `fixed_window_due_count` (preserving `residual == 0` exact conservation AND also recording `unloaded_substep_boundary = cohort_due_count - fixed_window_due_count`), while `complete_clearance` continues checking `cohort_due_count` with `residual == 0`!
  3. In `v8_3._audit_run`: preserve full strictness for both new runs and our already-completed `48b9b55` Stage 1B V2 JSONs:
     - Require `complete_clearance` `cohort_conservation_ok is True` (`residual == 0` against total `cohort_due_count` AND `loaded == cohort_due_count`).
     - For `fixed_window`, accept `fixed_window.service_ledger.cohort_conservation_ok is True`, OR (strictly for legacy `48b9b55` JSONs lacking `fixed_window_due_count`) verify BOTH exact loaded balance `arrived + running_end + waiting_end + reservoir_removed == loaded` AND `0 <= cohort_due_count - loaded <= 10` AND `complete_clearance.service_ledger.loaded == complete_clearance.service_ledger.cohort_due_count` AND `complete_clearance.service_ledger.cohort_conservation_residual == 0`! (Zero vehicles can be lost or fabricated!)
  4. Add real `libsumo 1.25.0` tests with vehicles departing at `end - dt`, `end - 0.5*dt`, and `end - 0.01` proving `fixed_window` and `complete_clearance` BOTH achieve `residual == 0` and `cohort_conservation_ok == True`.

### 3. `v8_2`: Inspect & Close `29277836#1` Stub Emergency-Stop (`stop_err`) & Same-Edge Residual (`26/78` Runs) + Collision-Teleport Accounting (`6/1235` Runs)
- **Observed root causes**:
  - **3a (`29277836#1` in `berlin_sat_c04`)**: In `berlin_sat_c04/grg_h_v8_s1001` (`veh 222340`, `t=29034.0`, `lane=29277836#1_2`, `upstream=29277836#0_2`, `duration_s=0.0`, `ticks=3`), `max_uncorrected_sibling_rel_error = 8.1e-12`, `tripinfo` `n_fail = 0`, YET `max_corrected_rel_error = 0.04796` on `29277836#1` (`0.73 m` stub edge) and `worst_split_edges` shows `29277836#1` `pm10 = 0.00707, nox = 0.00665, co2 = 0.00217`. And in `berlin_sat_c04/pure_red_v8_seed1004` (`veh 171292`, `t=27588.0`, `duration_s=0.15765`, `affected_edges=['29277836#0', '29277836#1', ':1753097247_0']`), `max_corrected_rel_error = 0.0111`.
    - Inspect `_track_stop`, `_stop_upstream`, `_finish_stop_entries`, and `_audit_stop` carefully (including: what happens when `len(stay.parts) == 1` vs `> 1`, whether SUMO's `speed_without_traci` vs `preclip_speed` / `accel` / `offset` on a `0.73 m` stub lane where `lengths[lane] < 5.0` differs from `stay.distance`, or whether a vehicle makes a second stop / lane-change / departure from a `0.73 m` stub edge, or whether `stay.held` misses the tick when `speed` becomes `0` at `t` after emergency stop!).
    - Test directly in real `libsumo 1.25.0` on a synthetic `0.73 m` stub edge (`upstream -> :via -> 0.73m stub`) reproducing BOTH the cross-edge (`duration > 0`) AND same-edge (`duration == 0`) emergency-stop cases and closing `max_corrected_rel_error <= 0.002` cleanly!
  - **3b (`188865514#1` non-estop `0.0037` on `berlin_mitte_c01/glidepath_di_v7_seed1001`)**: Check if `--precision 6` or a `<= 5 m` stub lane / emergency-braking warning / lane-change interaction explains `188865514#1` (`co2=0.0037, nox=0.0028, pm10=0.0029, estop=0`). Note: if a vehicle performed an emergency stop on a lane whose warning was missed by `_track_stop` (e.g., `lengths[lane] >= 5.0` and `1.0 < lengths[lane] - current.pos` or non-zero `speed`?), check `_track_stop` preconditions against SUMO's `MSVehicle::planMove` emergency-stop condition!
  - **3c (Collision-teleport live accounting on `6 / 1,235` runs)**: In 6 runs (only on `queue_di_v7`, `pure_red_v7`, `glidepath_di_v8`, `queue_di_v8` — `collisions=1, teleports=1`), SUMO's collision-teleport caused `invalid_live_samples >= 1` and `missing_arrival_intervals = 1`.
    - Keep `collisions_total` and `teleports_total` strictly recorded and still failing the candidate safety gate (`zero_treatment_only_safety_failure`).
    - Check why `LiveLedger.step` incremented `self.invalid` and `self.incomplete` on a SUMO teleport (`sim.getStartingTeleportIDList()` / `sim.getEndingTeleportIDList()` / `sim.getCollidingVehiclesIDList()`): SUMO itself emits ZERO road emissions while a vehicle is teleporting (off-network) and `tripinfo` excludes teleported off-road ticks! Make sure we do NOT falsely treat a genuine SUMO teleport-absence as an observer bug (`invalid_live_samples`), OR document/separate `teleported_vehicle_ticks` from observer `invalid_live_samples` while still keeping `tripinfo_conservation` honest! Wait: verify in real `libsumo 1.25.0` what SUMO writes to `tripinfo.xml` and `edgeData.xml` when a vehicle collides/teleports so our accounting matches SUMO's exact emission behavior!

### 4. `v8_4`, `v8_5`, `v8_6`: Wire `#1 Overall` `grg_h_v8` & Green-Phase Focal `glidepath_ead_v8` Cleanly Across Stages 1C, 2A/2B, and 2C
1. **`v8_4_stage1c_causal_factorial.py`**:
   - Allow `"grg_h_v8"` alongside `"grg_v8"` and `"pure_red_v8"` in `build_patient_zero` (`if arm not in ("grg_v8", "grg_h_v8", "pure_red_v8")`).
   - In `build_wave1b` when `args.include_idm` is True, include `"grg_h_v8"` alongside `("no_eco", arm, "grg_v8")` (`("no_eco", arm, "grg_v8", "grg_h_v8")`) and report IDM robustness for all three controlled arms in `evaluate-stage1c`!
   - Keep backward compatibility for existing tests (check `test_v8_4_causal.py` and update/add assertions cleanly).
2. **`v8_5_stage2_phase_diagram.py`**:
   - Add CLI flag `--guarded-arms` (nargs="+", choices=`batch.V8_STRATEGIES[1:]`, default=`["grg_v8", "grg_h_v8"]`) to `build-stage2a-surfaces`, `build-stage2a-hysteresis`, and `build-stage2b-berlin-slice` (while keeping backward compatibility if `--guarded-arms` is single-arm `["grg_v8"]`!).
   - In `stage2a_jobs`, `berlin_jobs`, and `evaluate_stage2ab`, support evaluating ALL specified guarded arms (e.g., both `grg_v8` and `grg_h_v8`) cleanly so the 2D phase diagram and 8-seed hysteresis loop directly contrast unlatched `grg_v8` vs hysteresis-latched `grg_h_v8` alongside `no_eco` and `glidepath_ead_v8`!
3. **`v8_6_stage2c_prospective.py`**:
   - Include `"glidepath_ead_v8"` in `ARMS`:
     `CERTIFICATION_ARMS = ("grg_v8", "grg_h_v8")`
     `ARMS = ("glidepath_ead_v8", "pure_red_v8", *CERTIFICATION_ARMS)`
   - Ensure `fit-dev-model`, `freeze-predictions`, `build-treatment-manifest`, and `evaluate-stage2c` work cleanly across all 4 arms (`glidepath_ead_v8`, `pure_red_v8`, `grg_v8`, `grg_h_v8`), using `glidepath_ead_v8` + `pure_red_v8` + `grg_v8` + `grg_h_v8` from `V8_1_QUALIFICATION_684.json` and Berlin Stage 1B!
   - Update `test_v8_6_prospective.py` accordingly and verify 100% pass.

### 5. Verification Requirements (Mandatory Before Finishing)
Run and report EXACT command outputs:
```powershell
pytest scripts/stage11_v8_route_d/tests/ -q
```
All tests across `test_v8_0` through `test_v8_8` MUST pass (`0` failures, `0` skipped regressions). Also verify `git diff --stat` touches ONLY files in the whitelist.
