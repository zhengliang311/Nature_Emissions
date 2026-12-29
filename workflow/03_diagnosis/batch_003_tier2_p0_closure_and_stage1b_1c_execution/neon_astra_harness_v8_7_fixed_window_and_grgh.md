# Neon Micro-Harness Prompt — Align `v8_7` `fixed_window` Discrete-Step Conservation & Include `grg_h_v8` in Stage 3A/3B Defaults

Reply in **English**.

## Mission
Stage 3A Berlin-Mitte MATSim 10% F-canary (`t50342`) ran the entire 23,000-vehicle Berlin-Mitte SUMO simulation cleanly (`0` collisions, `0` teleports, `0` tripinfo failures, `complete_clearance` exact conservation) and stopped ONLY at `v8_7._audit_service` line 1195:
`{"status": "INTEGRITY_HOLD", "reason": "Failed fixed_window cohort conservation or travel time"}`
because `v8_7` had been frozen prior to `4e26081`/`ebb77e4` and still compared `fixed_window` `arrived + running + waiting + removed` against full `cohort_due_count` instead of `fixed_window_due_count` (`cohort_due_count - deferred_substep_departures`).

## File Whitelist (EDIT ONLY THESE 2 FILES)
- `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`
- `scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py`

**HARD ANTI-DRIFT BAN**:
- NEVER weaken ANY `0.002` error threshold, zero-collision/teleport guard, NCE readback check, or conservation residual check.
- Do NOT touch any file outside these 2 files.

## Exact Specifications

### 1. Fix `v8_7._audit_service` for `v8_2`'s Discrete-Step `fixed_window` Conservation
- Ref: `v8_7_stage3_matsim_and_bev.py:1188–1204`
- In `v8_2.LiveLedger.window("fixed_window", ...)` (lines 1895–1917):
  - `due = cohort_due_count`
  - `window_due = fixed_window_due_count`
  - `deferred = deferred_substep_departures == due - window_due >= 0`
  - `arrived + running + waiting + removed == window_due`
  - `window_due <= loaded <= due`
  - `cohort_conservation_residual == 0` and `cohort_conservation_ok is True`
- Update `_audit_service(ledger, name)` (and `audit_v8_run(run, cfg)` if `cfg` has `sumocfg` / `step_length` / `scoring_end_s` to cross-check exact `deferred_substep_departures` against the route file if desired, or verify `fixed_window_due_count` + `deferred_substep_departures == cohort_due_count`, `0 <= deferred_substep_departures <= cohort_due_count`, `window_due <= loaded <= due`, `arrived <= window_due`, `arrived + running + waiting + removed == window_due`, `cohort_conservation_residual == 0`, `cohort_conservation_ok is True`!):
  - Specifically, when `name == "fixed_window"` and `"fixed_window_due_count"` is present:
    - Validate `fixed_window_due_count`, `deferred_substep_departures`, and `loaded` are non-negative `int`s,
    - Validate `fixed_window_due_count + deferred_substep_departures == cohort_due_count`,
    - Validate `fixed_window_due_count <= loaded <= cohort_due_count`,
    - Validate `arrived <= fixed_window_due_count` and `arrived + running + waiting + removed == fixed_window_due_count`,
    - Keep `completed_demand_ratio == arrived / max(cohort_due_count, 1)` (matching `v8_2` line 1913!), `cohort_conservation_ok is True`, `cohort_conservation_residual == 0`, `collisions_total == 0`, `teleports_total == 0`.
  - When `name != "fixed_window"` (i.e., `"system"` or `"complete_clearance"`), keep strict full-cohort check `arrived + running + waiting + removed == cohort_due_count` and `loaded == cohort_due_count` (when `"loaded"` is present) with zero slack!
  - In `audit_v8_run(run, cfg)`, also verify that `fixed_window`'s `cohort_due_count` equals `complete_clearance`'s `cohort_due_count` (both refer to the same scored cohort!).
- Add focused unit tests in `test_v8_7_matsim_and_bev.py`:
  1. A valid `fixed_window` ledger with `cohort_due_count = 100`, `fixed_window_due_count = 98`, `deferred_substep_departures = 2`, `loaded = 98`, `arrived + running + waiting + removed = 98`, `residual = 0` PASSES `_audit_service(ledger, "fixed_window")`.
  2. A tampered `fixed_window` ledger with `fixed_window_due_count + deferred_substep_departures != cohort_due_count` or `loaded < fixed_window_due_count` or `arrived + running + waiting + removed != fixed_window_due_count` FAILS `_audit_service`.
  3. A `complete_clearance` ledger with `deferred_substep_departures > 0` or `arrived + running + waiting + removed != cohort_due_count` FAILS `_audit_service`.

### 2. Include `grg_h_v8` in Stage 3A/3B Default Treatments
- Ref: `v8_7_stage3_matsim_and_bev.py:69` (`TREATMENTS = ("glidepath_ead_v8", "pure_red_v8", "grg_v8")`) and `build-stage3b-manifest` default `--strategies`.
- Include `"grg_h_v8"` alongside `"glidepath_ead_v8"`, `"pure_red_v8"`, `"grg_v8"` in `TREATMENTS` (and verify `evaluate-stage3a` / `build-stage3b-manifest` / `evaluate-stage3b` handle all 4 strategies cleanly while still supporting explicit `--strategies` subsets!).
- Update/add test coverage in `test_v8_7_matsim_and_bev.py` ensuring all existing tests and new `grg_h_v8` tests pass.

## Verification (Mandatory)
Run and report EXACT outputs of:
```powershell
pytest scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py -q
git -c safe.directory=E:/papers/Nature_Emissions -c core.fscache=false diff --stat
git -c safe.directory=E:/papers/Nature_Emissions -c core.fscache=false diff --check
```
