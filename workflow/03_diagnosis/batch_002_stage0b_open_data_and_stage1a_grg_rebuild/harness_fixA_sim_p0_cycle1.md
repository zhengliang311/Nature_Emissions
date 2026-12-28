# Neon Surgical Harness Prompt — Stage 1A Cycle 1 P0+P1 Repair (Simulation Core: W1 + W2)

You are Codex (`gpt-6.3-astra @ ultra`, `workspace-write`) executing **P0 Repair Cycle 1** to bring `v8_1_controllers_and_qualification.py` and `v8_2_catchment_observer_and_runner.py` to **`P0 = 0` and zero blocking P1s** as audited in `workflow/03_diagnosis/batch_002_stage0b_open_data_and_stage1a_grg_rebuild/02_codex_audit.md`. Reply strictly in English.

## 1. Strictly Allowed File Whitelist (Anti-Drift Ban)
You may ONLY edit these 4 files:
- `scripts/stage11_v8_route_d/v8_1_controllers_and_qualification.py`
- `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py`
- `scripts/stage11_v8_route_d/tests/test_v8_1_controllers.py`
- `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`

**HARD PROHIBITIONS**:
- Do NOT touch `v8_0_empirical_open_data.py` or `test_v8_0_empirical.py` (owned by parallel Fix Worker B).
- Do NOT touch any file in `scripts/stage10_v7_rebirth/`, `workflow/`, or `07_submission_package_paper1_ns_v7/`.

## 2. Read First
Read `workflow/03_diagnosis/batch_002_stage0b_open_data_and_stage1a_grg_rebuild/02_codex_audit.md` Sections 2, 3, 4, 6 carefully so you address EVERY cited line & counterexample cleanly.

## 3. Exact Mandatory Repairs (ALL 7 Simulation P0s + 10 Simulation P1s)

1. **FIX P0-01 (Secondary detector guard evaluates actual proposed command speed)**:
   - Pass every relevant detector's `(distance_to_detector_m, age_s, max_gap_s)` into `ApproachState` (e.g., `secondary_detectors: tuple[dict[str, float], ...]` or list of detector descriptors) so W1 (`_detector_ok` and delivery-time revalidation!) computes the advised headway from the **ACTUAL proposed `v_cmd`** (not W2's hardcoded `v - 1.5*dt` guess!).
   - Add a regression test reproducing Codex's exact `glosa_di_v8` counterexample (`v=12`, proposed `11.175`, secondary detector `19.6 m`, `age=1.0`, `max_gap=3.0`, `u_h=0.25` -> implied `3.0039 > 3.0` -> MUST ABSTAIN!).

2. **FIX P0-02 (True directed lane-to-lane catchment traversal & lane-level spatial accounting)**:
   - In `build_frozen_catchment`, traverse SUMO `<connection>` elements at the **directed lane level** (`from_lane -> to_lane` and `via`), NOT edge-expanded (`all lanes of edge`).
   - Unrelated lanes on a shared upstream edge that only feed non-catchment turns MUST NOT enter `upstream_lanes_*` or `catchment_*_lanes`, and reconnecting a lane MUST change `catchment_sha256`!
   - Live vehicle accounting MUST classify every step by **lane ID** (`core_lanes`, `catchment_ring_lanes`, `outside_lanes`) with exact additive conservation; XML edgedata cross-check reconciles at system total AND lane-grouped edge totals cleanly (documenting explicitly when an edge has split lane membership!).
   - Add a test replicating the unrelated-lane fixture proving `catchment_sha256` changes when connectivity changes!

3. **FIX P0-03 (Multi-boundary crossings & short-link spatial mass allocation)**:
   - Track each vehicle's route/lane graph between `(prev_lane, prev_pos)` and `(curr_lane, curr_pos)` using the directed lane graph (BFS/DFS up to depth 6 along valid `<connection>` + `:internal` connectors).
   - When a vehicle traverses multiple boundaries in one 0.5-s step (such as Berlin's `50.53 m -> 1.98 m internal -> 0.20 m short link -> internal`), interpolate and emit **EVERY crossed stop-line event** AND partition the step's time/emissions proportionally across all traversed segments by exact distance!
   - Add a unit test reproducing Berlin's exact `50.53 m -> 1.98 m -> 0.20 m -> internal` 0.5-s double-crossing at 10 m/s proving 2 crossings (`0.100 s` & `0.318 s`) and exact core dwell (`0.298 s`)!

4. **FIX P0-04 (Unique lane-to-lane movement identity including resolved receiving lane)**:
   - Define `movement_id = f"{from_lane}|{tl_id}|{link_index}|{to_lane}"` consistently across `build_frozen_catchment`, `TrueSignalDischargeObserver`, `ApproachState`, `V8ControllerSuite`, and Stage 1C targeted interventions!
   - Add a test with two outgoing connections sharing `(from_lane, tl_id, link_index)` into distinct `to_lane`s proving distinct `movement_id`s, separate discharge counts, and branch-specific slot restoration!

5. **FIX P0-05 (True frozen-cohort clearance without post-window demand admission)**:
   - Implement exact cohort isolation for `complete_clearance`:
     - When `clearance_end_s > scoring_end_s`, NEVER admit new scheduled departures after `scoring_end_s` into the clearance cohort! Either:
       (a) When route files are XML/gzip, automatically generate a per-run temporary filtered route file (or filter via TraCI/libsumo by removing any vehicle whose scheduled `depart >= scoring_end_s` before/at `scoring_end_s` AND/OR tracking `cohort_ids` = vehicles loaded/departed with `depart < scoring_end_s` and suppressing any new `depart >= scoring_end_s` via a clean temporary filtered `.rou.xml` whenever `--freeze-cohort-at-scoring-end` is active — default **True**!), AND
       (b) Compute `completed_demand_ratio = cohort_arrived / max(cohort_due_count, 1)` strictly against the exact vehicles due before `scoring_end_s` (NEVER inflated by 200-s lookahead `loaded` vehicles!).
   - Add a live SUMO test with scheduled departures BOTH before and after `scoring_end_s` proving post-`scoring_end_s` departures are excluded from the frozen clearance cohort and `completed_demand_ratio == 1.0` when all due cohort vehicles clear!

6. **FIX P0-06 & P1-05 (Rich TLS replay trace preserving phase identity, phase age & native timing + plain/gzip JSON support)**:
   - Record per-step `{tl_id: {"state": ryg, "phase": phase_idx, "elapsed": phase_elapsed_s, "next_switch": next_switch_s, "program_id": prog_id}}` in the TLS trace (supporting both `.json` and `.json.gz` symmetrically on read AND write — fixes P1-05!).
   - During replay, inject the exact recorded `(phase_idx, phase_elapsed_s, next_switch_s)` into `compute_movement_phase_windows` so repeated signal vectors (like Berlin `joinedS_65`) NEVER become ambiguous and `GRG` operates identically on replayed traces!
   - Add a test with repeated identical state strings across 4 phases proving 100% unambiguous `GRG` operation during replay!

7. **FIX P0-07 (Discharge slot restoration respects red-acceleration invariant)**:
   - Restrict `restore_discharge_slot` strictly to movements currently displaying green (`g`/`G`) — NEVER override speed on solid red or yellow!
   - Update the test to verify `restore_discharge_slot` restores native green free-flow without EVER commanding acceleration on red!

8. **FIX P1-01, P1-02, P1-03, P1-04, P1-06, P1-07, P1-10, P1-11, P1-12**:
   - **P1-01**: Track commanded vehicles persistently across temporary disappearances; whenever a previously commanded vehicle reappears outside `core_lanes` (or is no longer commanded), explicitly release `-1` and clear tracking only once release succeeds or vehicle permanently departs/arrives!
   - **P1-02**: Add clean helper `compute_matched_withhold_prob(grg_result_json, plain_red_result_json)` (or empirical `commanded_steps / eligible_red_steps` from paired `grg_v8` telemetry) AND record `eligible_red_steps`, `commanded_steps`, `empirical_advisory_rate` explicitly in every run JSON!
   - **P1-03**: Propagate `b_c`, `cmd_latency_s`, `withhold_keep_prob`, `headway_uncertainty_s` cleanly from CLI AND config dict into `V8ControllerSuite` (verified by unit test checking `b_c=1.0` vs `1.5`!).
   - **P1-04**: Require `expected_catchment_sha256` on diagnostic `no_eco` runs (when replay/reservoir/intervention is active) just like treatment runs!
   - **P1-06**: Define virtual downstream reservoir exit STRICTLY beyond the downstream receiving junction (never removing vehicles while still inside `downstream_receiving_lanes` before crossing the downstream signal!).
   - **P1-07**: Label externally extended/intervened phases explicitly as `INTERVENTION_EXTENDED` (not `GAP_OUT`) and record detector `time_since_last_detection` & `max_gap_s` evidence alongside termination class (`GAP_OUT_CONFIRMED` when detector evidence matches `>= max_gap_s`, vs `INTERMEDIATE_DURATION` when virtual/unobserved)!
   - **P1-10**: Fix CLI argument parsing for negative SUMO edge IDs (e.g., `-10098785#3`) by supporting `--controlled-edges-csv` (comma-separated string, e.g., `--controlled-edges-csv="196520271,-10098785#3"`) AND `--controlled-edges-file` (JSON/txt) AND `--controlled-edges=...` cleanly!
   - **P1-11**: Always pass per-run isolated `--summary-output <tmp>/summary.xml` (plus isolated `--tripinfo-output` and `--statistic-output`) to SUMO so parallel Slurm jobs NEVER collide on `summary.xml`!
   - **P1-12**: Pre-sort vehicles per controlled lane ONCE per step (`O(n_l log n_l)` + `O(n_l)` suffix queue count & adjacent follower lookup) and cache V7 approach pooling per edge once per step, eliminating ALL quadratic per-lane/per-edge rescans!

## 4. Mandatory Verification Before Returning
1. Run `pytest -v scripts/stage11_v8_route_d/tests/test_v8_1_controllers.py scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py` (100% PASS!).
2. Re-run `python scripts/stage11_v8_route_d/v8_1_controllers_and_qualification.py --run-qualification --out-json <tmp>` confirming 648/648 PASS with 0 prohibited commands!
3. Report exact test counts, file line counts, and line-by-line closure mapping for P0-01..P0-07 and P1-01..P1-07, P1-10..P1-12!
