# Independent Read-Only Confirmation Re-Audit (Cycle 2 — P0=0 Gate before Stage 1B)

**Mode**: STRICT `read-only` forensic audit. Do NOT modify any repository files or submit any server jobs. Reply in English.

## Audit Scope
Verify the Cycle 2 commit of `scripts/stage11_v8_route_d/` (`v8_1_controllers_and_qualification.py`, `v8_2_catchment_observer_and_runner.py`, `tests/test_v8_1_controllers.py`, `tests/test_v8_2_accounting.py`), the regenerated `05_experiment_runs/stage11_v8_route_d/stage1a_qualification/V8_1_QUALIFICATION_648.json`, and the completed zero-truncation Hamburg empirical output `05_experiment_runs/stage11_v8_route_d/stage0b_empirical/hamburg_frost_14d_ampeak/hamburg_summary.json`.

## Checklist
1. **Confirm closure of Cycle 1's 2 remaining P0s**:
   - `P0-02`: Same-edge lane-change emission allocation matches SUMO 1.26.0 `executeMovements`-before-`changeLanes` ground truth AND `reconcile()` independently checks split-edge per-lane discrepancies so lane swaps within a split edge (e.g. Berlin `24968394#4_1` vs `_0`) fail closed (`within_0_2_percent=False`).
   - `P0-03`: Cross-junction + same-step lateral lane change (e.g. Berlin `joinedS_168` `-438644356#1_1 -> :4363544528_2_1 -> -438644356#0_1 -> lateral -438644356#0_0`) preserves stop-line crossing time, core dwell, longitudinal receiving-lane mass, and `unresolved_lane_transitions == 0`.
2. **Confirm closure of Cycle 1's 3 remaining P1s**:
   - `P1-06`: Virtual downstream reservoir requires observed `downstream_receiving_lanes` passage prior to removal (Berlin `125513` departing on `4615063#2_0` is NOT removed).
   - `P1-07`: Actuated detector eligibility matches SUMO 1.26.0 `MSActuatedTrafficLightLogic` (mixed red/green lane `387211430#0_2` on Berlin `gneJ2` phase 2 is excluded).
   - `P1-13`: Qualification `_observe_approach` passes measured `phase_remaining` identically to `v8_2._approach`, and regenerated `V8_1_QUALIFICATION_648.json` reconciles 648/648 cases with 0 prohibited commands across all 8 guarded V8 arms.
3. **Audit newly added Cycle 2 production runner controls** (`fleet_profile`, `penetration`, `compliance`, `speed_noise_mps`, `time_to_teleport`, `rerouting`, `ALL_SIGNALIZED`, `.poly.xml` filtering, `--config-json`):
   - Check for ANY new P0 or P1 bugs: e.g., non-deterministic participation, fleet class mutation leaking across runs or failing reconciliation, `speed_noise_mps` accidentally applied when `0.0` or mutating `no_eco`, `--config-json` failing with negative edge IDs or `ALL_SIGNALIZED`, `expected_catchment_sha256` bypass, or visual-file filter accidentally dropping non-polygon files.
4. **Verify Hamburg 14-day AM-peak output** (`hamburg_summary.json`):
   - Verify `truncated_by_obs_cap=false`, `movements_with_risk=25`, `covered_days=8`, and transparent reporting of `result_time_after_grid_count` and cluster hazard estimates.
5. **Independent test & reconciliation verification**:
   - Inspect diffs and run non-mutating verification checks (in-memory/tempdir only; do not write inside the repo).

## Required Output Format
Provide a concise evidence-backed audit report ending with a JSON block containing:
```json
{
  "P0 count": 0,
  "P1 count": 0,
  "closed_p0": ["P0-02", "P0-03"],
  "closed_p1": ["P1-06", "P1-07", "P1-13"],
  "new_p0": [],
  "new_p1": [],
  "verdict": "pass"
}
```
(Use `"fix_required"` if any P0 or P1 remains or is newly found.)
