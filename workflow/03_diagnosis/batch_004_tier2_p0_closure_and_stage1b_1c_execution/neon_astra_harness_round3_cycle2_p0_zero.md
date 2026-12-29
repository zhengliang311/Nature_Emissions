# Neon Surgical Harness — Round 3 Cycle 2 (Close ALL Residual P0, P1, P2 to Zero)

## Mission
Close **EVERY** finding in the fresh read-only Codex forensic audit `workflow/03_diagnosis/batch_004_tier2_p0_closure_and_stage1b_1c_execution/02d_round3_codex_readonly_audit.md` (`P0-01`..`P0-05`, `P1-01`..`P1-04`, `P2-01`) with surgical precision and adversarial unit tests so the follow-up independent read-only audit achieves **`P0 = 0, P1 = 0, P2 = 0, verdict = PASS`**.

## File Whitelist (STRICT — Do NOT touch any other file!)
- `scripts/stage11_v8_route_d/v8_0_empirical_open_data.py`
- `scripts/stage11_v8_route_d/v8_1_controllers_and_qualification.py`
- `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py`
- `scripts/stage11_v8_route_d/v8_3_batch_worker_and_tournament.py`
- `scripts/stage11_v8_route_d/v8_4_stage1c_causal_factorial.py`
- `scripts/stage11_v8_route_d/v8_5_stage2_phase_diagram.py`
- `scripts/stage11_v8_route_d/tests/test_v8_0_empirical.py`
- `scripts/stage11_v8_route_d/tests/test_v8_1_controllers.py`
- `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`
- `scripts/stage11_v8_route_d/tests/test_v8_3_tournament.py`
- `scripts/stage11_v8_route_d/tests/test_v8_4_causal.py`
- `scripts/stage11_v8_route_d/tests/test_v8_5_phase.py`

## Anti-Drift & Integrity Rules
1. Do NOT touch any existing experiment result JSONs (except DO NOT run full Berlin sims here; unit tests + qualification fixture only).
2. Keep original `grg_v8` decision logic 100% frozen.
3. Preserve all strict JSON guarantees (`allow_nan=False`).
4. Every single counterexample reported in `02d_round3_codex_readonly_audit.md` MUST have an explicit regression test proving it is now closed.

---

## Exact Surgical Fixes Required (10 Items)

### 1. `P0-01` (`v8_2_catchment_observer_and_runner.py` + `test_v8_2_accounting.py`)
1. **Preserve wrong-lane electricity rejection under regeneration**:
   - REMOVE the `live_gross + live_regen` denominator relaxation in `split_edge_self_rel_error_v2`! Use the EXACT net denominator `max(1e-4, sum(abs(y_v2[4]) for _, y_v2 in rows))` just like V1! (Our multi-hop fan-out fix already solved `:3293178658_0` electricity structurally!)
   - Verify with the auditor's exact counterexample (`+1 Wh` consumption and `-0.999 Wh` regeneration, net `0.001 Wh` transferred to wrong lane, `2 Wh` matched elsewhere, zero emergency stops): BOTH `within_0_2_percent_v1` AND `within_0_2_percent_v2` MUST return **`False`** (error `2.0`)!
2. **Tighten emergency-stop confirmation + add per-vehicle `tripinfo_conservation`**:
   - Trigger `estop_meandata_active[vid]` ONLY when ALL of:
     (a) non-parked vehicle entered a different edge (`lane_edges[previous.lane] != lane_edges[current.lane]`),
     (b) `current.speed == 0.0` AND `lane_lengths[current.lane] - current.pos <= 0.25`, AND
     (c) instantaneous deceleration exceeded normal deceleration: `(previous.speed - current.speed) / dt > 4.5` (confirming kinematic emergency braking/stop, NOT gentle normal stopping!).
   - Furthermore, when building `xml_v2`, NEVER silently absorb an over-credited wrong lane: only apply the recorded `estop_xml_drop` on a lane when `xml_lane[i] < live_lane[i]` (i.e., SUMO `MSMeanData_Emissions` actually dropped mass below live on that exact `estop_lane`, bounded by `min(estop_drop[i], live_lane[i] - xml_lane[i])` — wait: even stricter, apply the EXACT recorded `estop_xml_drop[lane]` directly and do NOT exempt any lane where `abs(live_lane - (xml_lane + estop_drop)) > 0.002 * max(floor, live_lane)` — AND do NOT apply any blanket upstream-edge exemption!). Wait: check whether on our real `libsumo` `0.73 m` emergency-stop test, `e0_0` (upstream edge) needs entry-tick accounting: in our local probe, on the single emergency-stop transition tick `previous=e0_0 -> current=e1_0`, `LiveLedger` allocated `dt` across `e0_0`, `:n1_0_0`, `e1_0` using `remaining / total`, while SUMO put the braking emission on `e0_0` (`+802 mg` vs `+707.5 * frac`), so verify in the real `libsumo` `0.73 m` emergency-stop test what `e0_0` error is and make sure ONLY the exact recorded `estop_entry_tick` delta (strictly bounded and audited, never blanketing unrelated lanes!) is accounted if `e0_0` is a split edge, while any unrelated wrong-lane transfer still fails!
   - In `tripinfo_conservation`, verify BOTH aggregate system relative error (`<= 0.002`) AND **per-vehicle relative error** across all non-removed tracked vehicles present in `trips.xml` (`max_vehicle_rel_error <= 0.002` with absolute floor `1e-2` mg / `1e-4` Wh for zero-emission EVs/idling-zero trips; report `n_vehicles_checked`, `n_vehicles_failed`, `max_vehicle_rel_error`)! Require `n_vehicles_failed == 0` for `tripinfo_conservation["within_0_2_percent"]`!

### 2. `P0-02` (`v8_2`, `v8_3`, `v8_4`, `v8_5` + tests)
1. **Warmup reservoir removals (`v8_2`)**:
   - Track `self.removed_before` in `LiveLedger` whenever `removed` is non-empty and `not names` (before `scoring_start_s`).
   - Subtract `self.removed_before` from `due`: `due = cohort_due_count - self.arrived_before - self.removed_before`.
   - Verify with the auditor's exact counterexample (1 warmup reservoir removal + 1 pending vehicle): `D == 1`, `A + R + W + reservoir_removed == 1`, `cohort_conservation_residual == 0`, `cohort_conservation_ok == True`!
2. **Enforce `cohort_conservation_ok` downstream (`v8_4`, `v8_5`)**:
   - In `v8_4._reconciled(run)` and `v8_5` run integrity checks, require BOTH `within_0_2_percent is True` AND `service_ledger.get("cohort_conservation_ok") is True` (and both windows' `service_ledger.cohort_conservation_ok is True`)!
3. **Residual unfinished-demand outcome bounds (`v8_3`)**:
   - In `v8_3.evaluate`, for each candidate vs `no_eco` pair, compute `residual_unfinished_veh = unfinished_running_end + uninserted_waiting_end` per run.
   - Compute conservative unfinished-demand CO₂ sensitivity bound per corridor-seed pair: for each unfinished vehicle in arm `a` (or `no_eco`), bound its unserved remaining-trip CO₂ by `mean_co2_per_completed_veh` (computed from `complete_clearance_system_total_co2_kg / max(1, cohort_arrived)` of the untreated baseline run — zero magic constants!).
   - Define `residual_adjusted_delta_upper_kg = delta_catchment_co2 + max(0, residual_arm - residual_base) * mean_co2_per_completed_veh` (and also compute symmetric worst-case bound `delta_catchment_co2 + (residual_arm + residual_base) * mean_co2_per_completed_veh` when `residual_arm > 0` or `residual_base > 0`).
   - Record `residual_demand_bounds` in pairwise stats (`max_residual_unfinished_veh`, `mean_residual_unfinished_veh`, `upper_bound_mean_ci95_high`), AND in `_gate(...)`, require `residual_bounds_preserve_dominance`: when ANY run has unfinished demand (`residual > 0`), the conservative unfinished-demand upper bound `upper_bound_mean_ci95_high < 0` MUST still hold (so a 95%-completion panel whose unfinished residual could flip the decision NEVER receives `FORK1_PASS`, whereas a 100%-cleared panel has `residual == 0` so upper bound == observed delta identically!).

### 3. `P0-03` (`v8_3_batch_worker_and_tournament.py` + `test_v8_3_tournament.py`)
1. **Require complete candidate evidence before `FORK2_ELIGIBLE`**:
   - In `evaluate(...)`, define `missing_candidates = [c for c in CANDIDATES if c not in panel]`.
   - Accept optional `--prior-phase1-summary <path>` on `evaluate-stage1b` (default `None`) so Phase 2 finalist confirmation can supply the Phase 1 full-panel summary proving omitted candidates were already evaluated and rejected with valid integrity on Phase 1.
   - Verdict precedence (strictly mutually exclusive):
     1. `INTEGRITY_HOLD`: any present run has `accounting_integrity_ok == False` (including `within_0_2_percent == False`, `cohort_conservation_ok == False`, `catchment_sha256_match == False`, `invalid_live_samples > 0`, `missing_arrival_intervals > 0`, `unresolved_lane_transitions > 0`).
     2. `INCOMPLETE_EVIDENCE`: missing individual run files (`missing_runs` non-empty — catch `FileNotFoundError` cleanly instead of crashing!), OR `missing_comparators` non-empty, OR `len(corridors) != 13`, OR `len(seeds) < 5`, OR no candidate evaluated!
     3. `FORK1_PASS`: integrity clean, comparators/seeds/corridors complete, AND at least one evaluated candidate satisfies ALL gate criteria (including `residual_bounds_preserve_dominance`)!
     4. `FORK2_ELIGIBLE`: integrity clean, comparators/seeds/corridors complete, zero candidates pass, **AND `missing_candidates` is empty (or every missing candidate was validly evaluated & rejected in `--prior-phase1-summary`)**! If `missing_candidates` is non-empty without valid Phase 1 rejection proof, return **`INCOMPLETE_EVIDENCE`** (recording `missing_candidates` in summary)!
   - Verify with the auditor's exact counterexample: evaluating only 12 comparators + `grg_h_v8` (845 runs, omitting `grg_v8`, `pure_red_storage_v8`, and challengers) without `--prior-phase1-summary` MUST return **`INCOMPLETE_EVIDENCE`**, NOT `FORK2_ELIGIBLE`!

### 4. `P0-04` (`v8_4_stage1c_causal_factorial.py` + `v8_2` MFD + tests)
1. **Fix false-positive discharge rescue sequence (`v8_4`)**:
   - In discharge-channel event detection (`_first_discharge_loss` / eligibility):
     - A lost crossing at time `t_loss` is eligible ONLY if the cumulative baseline-minus-treatment crossing deficit `D(t) = N_base(t) - N_treat(t)` becomes positive at `t_loss` AND **remains `>= 1` continuously (never returns to `<= 0`) from `t_loss` through queue divergence `t_q` (`t_loss < t_q`)**! (In the auditor's counterexample — base `[2, 4, 45, 48]`, treat `[6, 8]`, deficit disappears at `8 s` before queue divergence at `30 s`, then re-appears at `48 s` — the `4 s` deficit vanished at `8 s` before `t_q = 30 s`, so it is NOT a persistent pre-divergence discharge loss, and the `48 s` deficit occurs AFTER `t_q = 30 s`, so `eligible == 0` and `passed == False`!)
     - Require the verified restored crossing in the intervention arm to occur **within the target intervention window `[t0, t1]`** (NOT at `89 s` or `179.5 s` in an unrelated later cycle!).
2. **Strict temporal precedence (`<`, NOT `<=`)**:
   - Require `t_event < t_queue_divergence` (strict `<`, rejecting simultaneous events!).
3. **Strict sham bound**:
   - Require `abs(sham_rho) < 0.15 and abs(sham_rho) < 0.25 * rho_m` (strict `AND`, so a `40%` sham FAILS even when `rho_m == 0.90`!).
4. **Exact mean pending stock in `v8_2` `MFD`**:
   - In `v8_2.MFD`, accumulate `self.waiting_sum += waiting` every step and emit `W_uninserted = self.waiting_sum / self.steps` in `flush()` (exact bin-mean pending stock instead of end-of-bin snapshot!), aligning `v8_4` cumulative-flow checks with exact generalized vehicle-time!

### 5. `P0-05` (`v8_5_stage2_phase_diagram.py` + `test_v8_5_phase.py`)
Fix all three physical discrepancies in the baseline-driven shadow actuated signal model:
1. **Occupancy-based induction-loop timing**:
   - For each baseline arrival crossing the induction loop at `t_enter` (with vehicle length `L_veh = 5.0 m` and speed `v_loop`), compute perturbed `t_enter_pert` and `t_exit_pert = t_enter_pert + L_veh / max(v_loop_pert, 0.5)` so each vehicle occupies the loop over `[t_enter_pert, t_exit_pert]`.
   - At any time `t`, the loop is **occupied** (`gap(t) == 0.0`) whenever any vehicle satisfies `t_enter_pert <= t <= t_exit_pert`; otherwise `gap(t) = t - max(t_exit_pert <= t)` (or `t - phase_start` if none exited since phase start).
   - Verify with the auditor's counterexample: a vehicle entering at `8 s` and still covering the loop at `minDur = 12 s` has `gap(12) == 0.0 < max_gap (3.0 s)` and MUST extend the phase past `12 s`, NOT terminate at `12 s`!
2. **Continuous phase-ring propagation across the scoring window**:
   - Do NOT discard arrivals beyond untreated phase ends or freeze subsequent phase start times!
   - Run the shadow signal controller continuously from `scoring_start_s` to `scoring_end_s` over the full perturbed arrival stream, advancing `current_t` to the actual shadow switch time of each phase in the signal ring so an early gap-out or extended green genuinely propagates into subsequent cycles!
3. **Time-ordered 1-second storage integration**:
   - Replace 30 s batch bins in `_predict_unconstrained_storage` with time-ordered `1.0 s` (or event-ordered) storage integration `N(t+1) = max(0, N(t) + A(t) - S(t))` where `S(t)` is strictly active ONLY during shadow green seconds!
   - Verify with the auditor's counterexample: 5 arrivals arriving AFTER green ends at `42 s` within a `30–60 s` window MUST accumulate `peak_upstream == 5` (NOT `0`!).

### 6. All Four P1s + P2-01
- **`P1-01` (`v8_3`)**: Include `export_event_trace` (boolean) AND SHA-256 hashes of referenced input files (`sumocfg`, `net_xml`, and if set `single_cycle_intervention` file, `replay_tls_trace` file, `extra_additional_files`) inside `compute_job_fingerprint(cfg)`, AND if `cfg.get("export_event_trace")` is enabled, skip existing output ONLY if the companion trace file also exists!
- **`P1-02` (`v8_1`, `v8_2`)**:
  - Guarantee strict multiplicative conservativeness $\mathcal{G}_i^H(t) = \mathcal{G}_i^{\mathrm{GRG}}(t)\,\mathbf{1}\{L_m(t)=0\}$! Specifically:
    - In `v8_2._approach` for `grg_h_v8`, enforce `forecast_upstream_peak_veh = max(upstream_occ + 1, upstream_occ + approaching_in_red)` and `forecast_receiving_peak_veh = max(receiving_occ + 1, receiving_occ + expected_inflow - expected_outflow)` (so `grg_h_v8` can NEVER have a smaller forecast peak than `grg_v8`'s `occ + 1`, closing the `14/15` occupancy counterexample!).
    - In `v8_1.V8ControllerSuite.step`, accept an optional `movement_signals: Mapping[str, tuple[str, int, int, int, int]] | None = None` (mapping every controlled `movement_id` -> `(signal_state, up_occ, up_cap, rec_occ, rec_cap)` — populated by `v8_2.Commands.step` for ALL controlled movements even when empty of vehicles!) so an empty movement properly transitions through RED -> GREEN -> RED and clears its latch after 2 clean cycles instead of holding stale latch history!
- **`P1-03` (`v8_4`, `v8_2`)**:
  - Fix the 10-case GRG patient-zero panel in `v8_4` to match `03_web_pro_round2_review.md:344-361` exactly (including `berlin_mitte_c01` seeds `1003` AND `1005` instead of duplicating `1003`!).
  - Add optional `export_advisory_trace` flag in `v8_2` (enabled automatically by `build-stage1c-grg-patient-zero`), writing compact per-step `(t_s, veh_id, movement_id, signal_state, speed_mps, cmd_speed_mps, abstention_reason, upstream_occ, receiving_occ, latch_state)` to `<out_json>.advisory.json.gz` so exact first-divergence episode reconstruction is 100% supported!
- **`P1-04` (`v8_0` + `test_v8_0_empirical.py`)**:
  - Fix `_paris_days` in `v8_0_empirical_open_data.py` to query OpenDataSoft Explore v2.1 `exports/json` with `limit=-1` and NO `offset` parameter (matching official API docs and our real 7-day 500,304-row archive!) and update the pagination mock test in `test_v8_0_empirical.py` accordingly.
- **`P2-01` (`v8_5` + `v8_1`)**:
  - Update `v8_5` default qualification JSON path to `V8_1_QUALIFICATION_684.json` (and fall back cleanly with a clear error message if a requested `focal_arm` is absent from the supplied qualification JSON), and ensure `v8_1` CLI supports writing `V8_1_QUALIFICATION_684.json` cleanly (we will regenerate the canonical 684-case JSON right after this fix!).

## Verification Requirements
1. Add explicit adversarial unit tests for EVERY SINGLE ONE of the 10 items above (`P0-01` regen wrong-lane & per-veh tripinfo, `P0-02` warmup reservoir & residual bounds, `P0-03` partial-candidate Fork-2 block & missing file handling, `P0-04` transient-deficit / late-crossing / simultaneous / 40%-sham rejection & MFD mean waiting, `P0-05` occupied-loop extension / continuous phase propagation / post-green arrival storage peak, `P1-01` input-file hash & trace existence, `P1-02` 14/15 conservativeness & empty-movement latch clear, `P1-03` patient-zero `mitte_c01/1005` & advisory trace, `P1-04` Paris `limit=-1` no-offset, `P2-01` `grg_h_v8` qualification lookup).
2. Run the ENTIRE V8 pytest suite: `pytest scripts/stage11_v8_route_d/tests -q --tb=short` and confirm **100% PASS**!
3. Report concisely in English with exact verification counts and modified file list.
