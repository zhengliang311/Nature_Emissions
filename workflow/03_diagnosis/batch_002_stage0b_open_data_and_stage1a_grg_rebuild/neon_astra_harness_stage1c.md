# Neon Surgical Harness Prompt — Stage 1C 6-Site 2×2×2 Causal Factorial, Targeted Single-Cycle Replays & IDM Structural Check

**Role**: Implement `scripts/stage11_v8_route_d/v8_4_stage1c_causal_factorial.py` and its unit test suite `scripts/stage11_v8_route_d/tests/test_v8_4_causal.py` to execute Master Plan §4.1 & Stage 1C (Kill-Shot 1 causal event-chain identification) using `v8_2` and `v8_3`'s `run-shard` worker.

**Strict Language**: Reply in English.

## 1. File Whitelist (STRICT — Do NOT touch any file outside this list)
- `scripts/stage11_v8_route_d/v8_4_stage1c_causal_factorial.py` (new)
- `scripts/stage11_v8_route_d/tests/test_v8_4_causal.py` (new)

**Anti-Drift Ban**:
- Do NOT touch `v8_0`, `v8_1`, `v8_2`, `v8_3`, or any V7 file.
- Reuse `v8_2_catchment_observer_and_runner.build_frozen_catchment` and emit standard `v8_3_batch_worker_and_tournament.py run-shard`-compatible JSONL manifests (`{job_id, corridor_id, cfg}`).

---

## 2. Exact Functional Requirements

### A. Site & Focal Arm Selection (`select-stage1c-sites`)
- Given `--stage1b-summary <json>` (from `v8_3 evaluate-stage1b`) and `--corridors-meta <json>`:
  - Automatically pick (unless overridden via `--adverse-sites` / `--stable-sites` / `--focal-arm`):
    - `--focal-arm`: the timing-corrected literature original (`glosa_v8`, `glidepath_ead_v8`, `queue_ead_v8`, `eco_mpc_v8`) with the largest adverse equal-corridor mean catchment `ΔCO2_complete` (or worst adverse tail across the 13 dev corridors),
    - `3 adverse sites`: the 3 Berlin dev corridors with the largest positive paired mean `ΔCO2_catchment_complete` under `focal_arm` vs `no_eco`,
    - `3 stable sites`: the 3 Berlin dev corridors with the most negative (or smallest) paired mean `ΔCO2_catchment_complete` under `focal_arm` vs `no_eco`,
    - `2 focal_deep_sites` (top 2 adverse sites) expanded to `n=10` paired seeds (`1001..1010`), while the remaining 4 sites run `n=5` paired seeds (`1001..1005`).
  - Save locked site/arm manifest to `STAGE1C_SELECTION.json`.

### B. Wave 1A Manifest — Baseline Recording & Treated Event Trace (`build-stage1c-wave1a`)
- Emits jobs for the 6 selected sites × their paired seeds (`2×10 + 4×5 = 40` corridor-seed pairs) × 2 anchor cells:
  - `cell01_no_eco_native_finite`: `strategy="no_eco"`, `record_tls_trace=<out_root>/traces/<cid>_seed<seed>_tls.json.gz`, `export_event_trace=<out_root>/traces/<cid>_no_eco_seed<seed>.events.json.gz`, `expected_catchment_sha256=<frozen_sha>`.
  - `cell05_adv_native_finite`: `strategy=<focal_arm>`, `export_event_trace=<out_root>/traces/<cid>_adv_seed<seed>.events.json.gz`, `expected_catchment_sha256=<frozen_sha>`.
- Total Wave 1A jobs = `80` (compatible directly with `v8_3 run-shard`).

### C. Automated Focal-Cycle Localization (`localize-focal-cycles`)
- Reads completed Wave 1A paired `events.json.gz` files (`no_eco` vs `focal_arm`) for every `(corridor_id, seed)`:
  - Compares per-TLS phase histories (`phases`) and per-movement discharge crossings (`crossings`) chronologically across the scoring window `[scoring_start_s, scoring_end_s)`.
  - Identifies:
    1. **Earliest divergent signal truncation (`gap_out_event`)**: earliest native phase where `focal_arm` terminated with `GAP_OUT_CONFIRMED` (or shorter `duration_s` by `>= 2.0 s` than the paired `no_eco` phase starting within `<= 5.0 s` on the same `(tl_id, phase_index)`), recording `tl_id`, `phase_index`, `t0 = treat_phase.start_s`, `t1 = treat_phase.start_s + base_phase.duration_s` (baseline phase end!).
    2. **Earliest lost discharge slot (`slot_loss_event`)**: earliest 90-second cycle window `[t0, t0+90)` where cumulative movement discharge `Q_x[movement_id]` in `focal_arm` drops below `no_eco` by `>= 2` vehicles on a controlled movement, recording `movement_id`, `t0`, `t1 = t0 + 90.0`.
    3. **Earliest queue-time divergence (`queue_divergence_t`)**: first 30-second MFD bin where `N_halting_treat - N_halting_base >= 5.0` vehicles sustained for `>= 2` consecutive bins.
    4. **Temporal precedence flag**: `precedence_signal_before_queue = (gap_out_t <= queue_divergence_t)` and `precedence_slot_before_queue = (slot_loss_t <= queue_divergence_t)`.
  - Writes deterministic `single_cycle_intervention` JSON files per `(corridor_id, seed)` for Cells 9–12:
    - `inject_single_cycle`: `{"type": "inject_single_cycle", "t0": t0, "t1": t1}` (using earliest focal cycle window; fallback `[scoring_start_s + 900, scoring_start_s + 990)` if site is stable with zero divergence, transparently marked `"fallback_window": true`!).
    - `remove_single_cycle`: `{"type": "remove_single_cycle", "t0": t0, "t1": t1}`.
    - `restore_detector_call`: `{"type": "restore_detector_call", "tl_id": tl_id, "phase_index": phase_index, "t0": t0, "t1": t1}` (only valid when `gap_out_event` found; otherwise fallback to earliest actuated phase on controlled TLS and mark `"had_native_gap_out": false`).
    - `restore_discharge_slot`: `{"type": "restore_discharge_slot", "movement_id": movement_id, "t0": t0, "t1": t1}` (using `slot_loss_event` movement; fallback to busiest controlled movement and mark `"had_slot_loss": false`).
  - Saves `STAGE1C_FOCAL_CYCLES.json`.

### D. Wave 1B Manifest — Remaining 10 Counterfactual Cells + IDM-vs-Krauss Robustness (`build-stage1c-wave1b`)
- Emits the remaining **10 counterfactual cells** per `(corridor_id, seed)` (40 pairs × 10 = **400 jobs**):
  - `cell02_no_eco_native_reservoir`: `no_eco`, native, `virtual_downstream_reservoir=True`
  - `cell03_no_eco_replay_finite`: `no_eco`, `replay_tls_trace=<trace>`, finite
  - `cell04_no_eco_replay_reservoir`: `no_eco`, `replay_tls_trace=<trace>`, `virtual_downstream_reservoir=True`
  - `cell06_adv_native_reservoir`: `focal_arm`, native, `virtual_downstream_reservoir=True`
  - `cell07_adv_replay_finite`: `focal_arm`, `replay_tls_trace=<trace>`, finite
  - `cell08_adv_replay_reservoir`: `focal_arm`, `replay_tls_trace=<trace>`, `virtual_downstream_reservoir=True`
  - `cell09_inject_single_cycle`: `focal_arm`, native, finite, `single_cycle_intervention=<inject_json>`
  - `cell10_remove_single_cycle`: `focal_arm`, native, finite, `single_cycle_intervention=<remove_json>`
  - `cell11_restore_detector_call`: `focal_arm`, native, finite, `single_cycle_intervention=<restore_call_json>`
  - `cell12_restore_discharge_slot`: `focal_arm`, native, finite, `single_cycle_intervention=<restore_slot_json>`
- **PLUS optional IDM Car-Following Structural Robustness (`--include-idm`, default True)**:
  - Creates a clean, non-mutating IDM corridor config directory `<out_root>/idm_configs/<cid>/` with a tiny SUMO `<additional>` or modified `.sumocfg` / `<routes>` override setting `carFollowModel="IDM"` on passenger `vType`s (verify against live `libsumo` in unit tests that SUMO actually loads IDM without touching original corridor assets!), emitting `6 sites × 3 arms (no_eco, focal_arm, grg_v8) × 3 seeds (1001..1003) = 54` IDM robustness jobs!

### E. Causal Attribution & Rescue Gate Evaluator (`evaluate-stage1c`)
- Reads all completed Stage 1C runs (`80 + 400 + 54 = 534` runs) and computes per site, per stratum (`adverse_3` vs `stable_3`), and overall:
  1. **Exact $2\times 2\times 2$ Factorial Decomposition** (for both `ΔCO2_catchment_complete` and `Δ_total_travel_time_s` / `Δ_queue_veh_s`):
     - `total_adverse_effect = cell05 - cell01`
     - `direct_smoothing_only = cell08 - cell04` (advisory under replay + reservoir)
     - `signal_feedback_marginal = (cell06 - cell02) - (cell08 - cell04)` (turning on native actuated signal under reservoir)
     - `storage_spillback_marginal = (cell07 - cell03) - (cell08 - cell04)` (turning on finite storage under replayed signals)
     - `signal_x_storage_interaction = (cell05 - cell01) - (cell06 - cell02) - (cell07 - cell03) + (cell08 - cell04)`
     - Exact identity check: `direct + signal_marginal + storage_marginal + interaction == total_adverse_effect` (verified to `1e-9`)!
  2. **Targeted Single-Cycle Rescue Fractions**:
     - `single_cycle_injection_fraction = (cell09 - cell01) / (cell05 - cell01)`
     - `remove_cycle_rescue_fraction = (cell05 - cell10) / (cell05 - cell01)`
     - `restore_call_rescue_fraction = (cell05 - cell11) / (cell05 - cell01)`
     - `restore_slot_rescue_fraction = (cell05 - cell12) / (cell05 - cell01)`
     - Evaluate the preregistered **`>= 50%` rescue gate** (`max(restore_call_rescue, restore_slot_rescue, remove_cycle_rescue) >= 0.50` on implicated adverse sites) AND temporal precedence counts (`precedence_signal_before_queue`, `precedence_slot_before_queue`)!
  3. **IDM vs Krauss Robustness**:
     - Compare sign and magnitude of `focal_arm - no_eco` and `grg_v8 - no_eco` under IDM vs Krauss on the 6 sites!
  4. Writes `STAGE1C_CAUSAL_SUMMARY.json` and `STAGE1C_FACTORIAL_TABLE.csv`.

---

## 3. Mandatory Unit Tests (`tests/test_v8_4_causal.py`)
Write comprehensive fast unit tests covering:
1. `select-stage1c-sites`: picks top 3 adverse + 3 stable sites and worst original arm cleanly.
2. `build-stage1c-wave1a`: emits exact 80 jobs with `record_tls_trace` and `export_event_trace` on `cell01` and `export_event_trace` on `cell05`.
3. `localize-focal-cycles`: synthetic paired event traces verify exact gap-out localization (`t0`, `t1`, `tl_id`, `phase_index`), slot-loss localization (`movement_id`), temporal precedence detection, and stable-site fallback behavior.
4. `build-stage1c-wave1b`: emits exact 400 counterfactual jobs + 54 IDM jobs, and includes a **live SUMO `libsumo` test** confirming the generated IDM override config runs cleanly with `v8_2.run_v8_simulation` (`carFollowModel="IDM"` active and `within_0_2_percent == True`)!
5. `evaluate-stage1c`: verifies exact algebraic identity `direct + signal + storage + interaction == total_effect` to `1e-9`, rescue fraction `>= 0.50` gate pass/fail logic, and IDM comparison output.
6. Run `pytest -v scripts/stage11_v8_route_d/tests` confirming ALL tests pass (`194` existing + all new Stage 1C tests).
