# Neon Surgical Harness — Round 3 Track B (`P0-01`, `P0-02`, `P0-03`, and Path B `grg_h_v8`)

## Mission
Close ALL remaining Tier-2 P0 blockers (`P0-01`, `P0-02`, `P0-03`) from `workflow/03_diagnosis/batch_002_stage0b_open_data_and_stage1a_grg_rebuild/03_web_pro_round2_review.md` AND add the frozen 19th development candidate `grg_h_v8` (Path B: local forecast peak storage + strictly local multi-cycle non-clearance latch), strictly based on our live Slurm forensic discovery (`t50303`) and local `libsumo 1.25.0` reproductions.

## File Whitelist (STRICT — Do NOT touch any other file!)
- `scripts/stage11_v8_route_d/v8_1_controllers_and_qualification.py`
- `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py`
- `scripts/stage11_v8_route_d/v8_3_batch_worker_and_tournament.py`
- `scripts/stage11_v8_route_d/tests/test_v8_1_controllers.py`
- `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`
- `scripts/stage11_v8_route_d/tests/test_v8_3_tournament.py`

## Anti-Drift & Integrity Rules
1. **NEVER touch `v8_0`, `v8_4`, `v8_5`, or existing experiment JSON files.**
2. **NEVER weaken the individual split-edge guard or replace it with aggregate reconciliation** (ChatGPT Web `6.3 Astra Pro` counterexample: 1 unit put on the wrong lane of a quiet edge with 2,000 units elsewhere MUST continue failing BOTH `ACCOUNTING_V1` AND `ACCOUNTING_V2` with error = `2.0`!).
3. **NEVER alter `grg_v8`'s frozen runtime behavior** — `grg_h_v8` MUST be a separate frozen 19th arm.
4. **NEVER alter `LiveLedger` physical emission totals** to mask SUMO's `MSMeanData_Emissions` emergency-stop drop bug — `LiveLedger` MUST remain 100% physically faithful and equal to `tripinfo.xml` (`MSDevice_Emissions`).
5. All JSON outputs MUST remain strict (`allow_nan=False`).

---

## Verified Root Causes for `P0-01` (From Slurm `t50303` + Local `libsumo 1.25.0` Repro)

### Root Cause 1A — Structural Multi-Hop Fan-Out Hint Precedence Bug (`:3293178658_0` & `:533626128_3`)
In Berlin `berlin.net.xml`:
- `4463570_0` (`length = 0.20 m`) fans out 1-to-2 via `:3293178658_0_0 -> 322543974_0` and `:3293178658_0_1 -> 322543974_1`.
- `40371327#0_0` (`length = 1.19 m`) fans out 1-to-3 via `:533626128_3_0 -> 335487064#0_2`, `_3_1 -> _3`, `_3_2 -> _4`.
In a single `0.5 s` tick, vehicles cross BOTH the short edge (`0.20 m` / `1.19 m`) AND the multi-lane internal edge (`8.51 m` / `11.24 m`).
Previously, `LiveLedger.step` stored ONLY `links[0]` (`planned_next_lane` = `4463570_0`) and dropped `links[1:]`. Then `_lane_distances` checked `any(h in path for h in hints)`, which matched ALL fan-out branches equally, and broke ties lexicographically (`_0` before `_1`/`_2`), while `if hinted: best = hinted` OVERRODE `exact` (`receiving_lane == current.lane`)! This caused an exact zero-sum mass transfer between sibling internal lanes (`+1722.86 / -1722.86 mg CO2` on `:3293178658_0` and `+876.44 / -404.31 / -472.13 mg` on `:533626128_3`).

**Required Fix 1A (`v8_2`)**:
1. In `LiveLedger.step`, when `lane_lengths[v.lane] - v.pos <= max(v.allowed, v.speed) * self.dt + 10.`:
   - Store upcoming links `links = api.getNextLinks(vid)[:4]` in `self.planned_links[vid]` (collecting all non-empty `to_lane` (`l[0]`) and `via_lane` (`l[4]` if `len(l) > 4`) across the next up to 4 hops, while still maintaining `self.planned_next_lane[vid] = links[0][0]` for compatibility).
2. In `_lane_distances(net, previous, current, dt, hint_lane=None)`:
   - Accept `hint_lane` as `None`, `str`, or a tuple/iterable of lane IDs.
   - Normalize `hints` into an ordered tuple/set of valid lane IDs; define `end_edge_hints = {h for h in hints if net["lane_edges"].get(h) == end_edge}`.
   - For every candidate path `(path, receiving_lane)` reaching `end_edge`, let `full_seq = path[1:] + (receiving_lane,)` and compute:
     - `dist_err = abs(distance + current.pos - target)`
     - `plausible = (dist_err <= tolerance)`
     - `n_hint_hits = sum(1 for h in hints_set if h in full_seq)`
     - `receiving_hint_match = (receiving_lane in end_edge_hints)`
     - `exact_match = (receiving_lane == end)`
   - **Selection rule**:
     - Prefer candidates with `plausible=True` over `plausible=False` (when any plausible path exists).
     - Maximize `n_hint_hits` (so matching `4463570_0` + `:3293178658_0_1` + `322543974_1` [3 hits] strictly beats matching only `4463570_0` [1 hit]!).
     - Among paths with equal `n_hint_hits`:
       - If `end_edge_hints` is non-empty, prefer `receiving_hint_match` (this preserves the true post-crossing lateral lane-change case where `links` specifically targeted `e1_0` on `end_edge` before the vehicle changed lanes laterally to `e1_1`!).
       - Otherwise (when `end_edge_hints` is empty or tied!), **prefer `exact_match` (`receiving_lane == current.lane`)** strictly over non-exact siblings!
     - Finally tie-break by `(dist_err, len(path), receiving_lane, path)`.
   - Notice: if a 1-to-many fan-out occurs AND `links[:4]` includes `links[1]`, `n_hint_hits` uniquely selects the exact internal lane; even if `links` was unavailable or stopped at `links[0]`, `exact_match` selects the exact receiving lane & internal lane instead of arbitrary lexicographic `_0`!

### Root Cause 1B — Upstream SUMO 1.25.0 `MSMeanData_Emissions` Red-Light Emergency-Stop Drop (`29277836#1`)
Verified directly in local `libsumo 1.25.0`: when a vehicle crosses onto a short edge (e.g., `29277836#1`, `0.73 m`) and performs an emergency stop at a red light (`current.speed == 0.0` upon entering the new edge at/near `lane_length`), SUMO's `MSDevice_Emissions` (`VAR_CO2EMISSION` + `tripinfo.xml`) correctly records 100% of idling emissions (`17,110.5843686353 == 17,110.5843686353` to 14 digits!), while SUMO's `MSMeanData_Emissions` (`edgeData`/`laneData`) **silently drops 100% of emissions on that lane (`CO2_abs = 0.0`)** for the entire red-light hold (e.g., `+79,424 mg` on `29277836#1_3` in `sat_c04`) and attributes the single emergency-stop entry tick to the upstream edge (`29277836#0`).

**Required Fix 1B (`v8_2`)**:
1. **NEVER modify `LiveLedger.live`** — `LiveLedger` stays 100% physically faithful!
2. **Independent `tripinfo.xml` system conservation cross-check**:
   - In `LiveLedger.finish_trips(path, observer)`, for EVERY `<tripinfo>` element (both arrived AND `--tripinfo-output.write-unfinished true`), sum `emissions` (`CO2_abs`, `NOx_abs`, `PMx_abs`, `CO_abs`, `electricity_abs`) across all vehicles that were tracked in `LiveLedger` (accounting cleanly for vehicles that entered before/during simulation and excluding `virtual_downstream_reservoir` removed vehicles if any), and compare against total `live_lifetime` accumulated across all tracked vehicles (finished + unfinished).
   - Expose `tripinfo_conservation` dict in the result (and pass it to `reconcile`) with per-species relative error and `within_0_2_percent` (`max_rel_error <= 0.002`).
3. **Deterministic Emergency-Stop `MSMeanData_Emissions` Drop Audit**:
   - In `LiveLedger.step`, detect when a non-parked vehicle enters a new edge (`previous` exists, `lane_edges[previous.lane] != lane_edges[current.lane]`) with `current.speed == 0.0` (and `lane_lengths[current.lane] - current.pos <= 0.25`, i.e., stopped at the end of the lane).
   - Track `self.estop_meandata_active[vid] = (current.lane, previous.lane)` until `v.speed > 0.0` or `v.lane != estop_lane` or arrival/removal.
   - Maintain a separate audit-only accumulator `self.estop_xml_drop[window]` (`SpatialAccountant(net, track_edges=True)`) + counters (`vehicles`, `ticks`, `lanes`).
   - On every tick while `vid in self.estop_meandata_active`:
     - On the initial entry tick (`previous.lane != current.lane` and `current.speed == 0.0`), record the entry-tick lane emissions allocated to `current.lane` (or non-`previous.lane` segments) into `self.estop_xml_drop[window]`, AND on every subsequent `v.speed == 0.0` hold tick on `estop_lane`, add `(rates * dt)` on `estop_lane` into `self.estop_xml_drop[window]`!
     - Note: if `estop_meandata_active` ALSO includes the tiny upstream braking-rate shift on the single entry tick (`previous.lane`), also record `estop_affected_edges = {edge of estop_lane, edge of previous.lane}` in the audit!
4. **Dual `ACCOUNTING_V1` + `ACCOUNTING_V2` Reporting + Zone-Self Relative Error in `reconcile(...)`**:
   - Preserve exact **`within_0_2_percent_v1`** (`ACCOUNTING_V1`: unadjusted `live` vs raw `xml`).
   - Add **`zone_self_rel_error`** for each zone `("core", "catchment_ring", "outside", "catchment_total")` using `max(abs(xml[zone][k]), floor)` (NOT total system mass!) so small catchments cannot hide behind network-wide mass.
   - Construct `xml_v2` by adding `estop_xml_drop` (when non-zero!) to `xml`, `xml_edges`, and `xml_split_lanes` (strictly for the `MSMeanData_Emissions` drop audit — when no emergency-stop drop occurred, `xml_v2 == xml` identically!).
   - Compute **`within_0_2_percent_v2`** (`ACCOUNTING_V2`) checking ALL of:
     - `co2_rel_error_v2 <= 0.002`, `net_elec_rel_error_v2 <= 0.002`
     - `lane_grouped_edge_rel_error_v2 <= 0.002`, `split_lane_rel_error_v2 <= 0.002`
     - `zone_rel_error_v2 <= 0.002` AND `zone_self_rel_error_v2 <= 0.002` (ignoring empty zones where both `|live| <= floor` and `|xml| <= floor`)
     - Individual split-edge `split_edge_self_rel_error_v2 <= 0.002` for ALL 5 species:
       - For CO2/NOx/PM10/CO: `sum(|x - y_v2|) / max(floor, sum(|y_v2|))` (NO arbitrary loosening! Only for the single entry-tick upstream-lane emergency-stop rate mismatch where `edge in estop_entry_upstream_edges` and `live_vs_tripinfo` passes, check whether the entry-tick delta explains it — wait: keep it even simpler and check in local test! On `e0_0`, the entry tick had `802.25 mg` in XML vs `707.5 * frac` in live, a tiny `~100 mg` / `~2.6 mg NOx` shift on `29277836#0_1`! Wait: check `t50303`: on `29277836#0`, `pm10_g` rel error was `0.002453` (`0.259 mg` out of `105.67 mg`) and `nox_g` was `0.001892`! That's because `209055` braked from `e0_1` onto `e1_1` at `v=0` in 1 step, and SUMO `MSMeanData_Emissions` used `oldSpeed` on `e0_1` instead of `newSpeed=0`! So if we record the entry-tick upstream-vs-downstream shift (`estop_entry_ticks`: `previous.lane` & `current.lane`, bounded strictly by `max_1tick_braking_mass` OR specifically recording the `estop_entry_edges` audit while still requiring `live_vs_tripinfo <= 0.002`!), let's verify in a real `libsumo` test on our 0.73 m emergency-stop fixture that BOTH `e0` AND `e1` pass `within_0_2_percent_v2 == True` while ANY non-emergency-stop wrong-lane transfer STILL FAILS `within_0_2_percent_v2 == False`!)
       - For `net_elec_kwh`: use denominator `max(1e-4, sum(|y_net|), sum(live_gross + live_regen))` (when gross+regen is available per split lane in `SpatialAccountant`) so near-zero signed net electricity after regenerative braking never triggers a `0/0` false positive, while any genuine wrong-lane electric transfer still fails!
     - If `tripinfo_conservation` is provided, require `tripinfo_conservation["within_0_2_percent"] is True`.
   - Set `within_0_2_percent = within_0_2_percent_v2` and expose `within_0_2_percent_v1`, `within_0_2_percent_v2`, `accounting_version = "ACCOUNTING_V2"`, `emergency_stop_meandata_audit`, `zone_self_rel_error`, `split_edge_self_rel_error_v2`, `tripinfo_conservation`, and `worst_split_edges` (top 3 edges exceeding `0.001`).

---

## Specification for `P0-02` — Exact Cohort Conservation & Generalized Vehicle-Time (`v8_2`)
1. Exact scored cohort denominator at `t = scoring_start_s`:
   - `cohort_due_count = cohort_due_total - arrived_before` (equals `N_outstanding(scoring_start_s) + N_requested[scoring_start_s, scoring_end_s)`).
   - At every accounting endpoint (`fixed_window`, `complete_clearance`, and top-level `service_ledger`), compute:
     - `arrived = service["arrived"]` (arrivals during `[scoring_start_s, T]`)
     - `unfinished_running_end = snap["running_end"]`
     - `uninserted_waiting_end = snap["waiting_end"]`
     - `reservoir_removed_in_window = service["reservoir_removed"]`
     - `cohort_conservation_residual = cohort_due_count - (arrived + unfinished_running_end + uninserted_waiting_end + reservoir_removed_in_window)`
     - `cohort_conservation_ok = (cohort_conservation_residual == 0)`
     - `completed_demand_ratio = arrived / max(1, cohort_due_count)`
2. Generalized vehicle-time integral:
   - `TT(T) = integral_{scoring_start_s}^{T} [R(t) + W(t)] dt`
   - In `LiveLedger.step` when `names` is non-empty:
     - `running_veh_s = (len(speeds) + parked) * self.dt`
     - `waiting_veh_s = waiting * self.dt` (`waiting = len(sim.getPendingVehicles())`)
     - Add `running_veh_s` to `service[name]["running_vehicle_time_s"]`, `waiting_veh_s` to `service[name]["waiting_vehicle_time_s"]`, and `running_veh_s + waiting_veh_s` to `service[name]["total_travel_time_s"]`!
3. Top-level `service_ledger`:
   - MUST use the exact same scored cohort (`complete_clearance["service_ledger"]`) — exact `cohort_due_count`, `arrived`, `completed_demand_ratio`, `cohort_conservation_residual`, `cohort_conservation_ok`, generalized `total_travel_time_s`, `running_vehicle_time_s`, `waiting_vehicle_time_s`, `bus_co2_kg`, `bus_delay_s` — while preserving `sumo_stats_total_travel_time_s` (from `stats.xml`) and `warmup_arrived_before_scoring` as separate diagnostic keys!
   - Also keep `collisions_total` and `teleports_total` scoped to the scored window (`final - initial`, plus `warmup_collisions_total` / `warmup_teleports_total` as separate diagnostics).

---

## Specification for `P0-03` — 4-Outcome Tournament Gate, Fingerprinted Resume & Full-Comparator Phase 2 (`v8_3`)
1. **Four mutually exclusive gate outcomes** in `evaluate`:
   - `INTEGRITY_HOLD`: any evaluated run (candidate or comparator) has `accounting_integrity_ok == False` (including `within_0_2_percent == False`, `catchment_sha256_match == False`, `cohort_conservation_ok == False`, `invalid_live_samples > 0`, `missing_arrival_intervals > 0`, or `unresolved_lane_transitions > 0`).
   - `INCOMPLETE_EVIDENCE`: integrity is clean, BUT `missing_comparators` is non-empty OR `len(corridors) != 13` OR `len(seeds) < 5` OR no candidate arm is present in `arms`.
   - `FORK1_PASS`: integrity clean, evidence complete, AND at least one candidate in `CANDIDATES` passes ALL 6 Dominance Gate criteria!
   - `FORK2_ELIGIBLE`: integrity clean, evidence complete, AND zero candidates pass all 6 Dominance Gate criteria!
2. **Spatial boundary completeness**:
   - Include `"outside_complete": "complete_clearance_outside_co2_kg"` in `CO2` alongside `"catchment_complete"`, `"system_complete"`, `"catchment_fixed"` so every pairwise contrast reports catchment, exterior, AND entire system symmetrically!
   - Also report `ranking_system` (ascending `system_complete` corridor mean) alongside `ranking` (`catchment_complete`), and report both `accounting_v1_pass_count` and `accounting_v2_pass_count` in summary!
3. **Fingerprinted resume in `run-shard`**:
   - Implement `compute_code_fingerprint()` (SHA-256 of `v8_1_controllers_and_qualification.py` + `v8_2_catchment_observer_and_runner.py` source bytes) and `compute_job_fingerprint(cfg)` (SHA-256 of canonical JSON of `cfg` excluding `out_json` and `export_event_trace`, paired with `code_sha256` and `accounting_version="ACCOUNTING_V2"`).
   - Write `result["job_fingerprint"] = expected_fingerprint` before atomic `os.replace(tmp, out)`.
   - In `_run_job`, skip existing `out` ONLY when `_is_valid_completed_result(out)` AND `existing.get("job_fingerprint") == expected_fingerprint`! Any stale pre-fix result (missing or mismatched fingerprint) is automatically re-run!
4. **Full comparator retention in Phase 2 (`build-stage1b-phase2`)**:
   - `_finalists(summary, top_k)` MUST always include ALL `COMPARATORS` (`no_eco`, all `ORIGINALS`, all `V7_DI`, `pure_red_v7`, `pure_red_v8`, `grg_withholding_v8`) PLUS `grg_v8`, `grg_h_v8`, `pure_red_storage_v8`, and `top_k` best `CHALLENGERS` (so Phase 2 confirmation NEVER trips `INCOMPLETE_EVIDENCE`!).
   - Add `grg_h_v8` to `CANDIDATES` and `LOCKED`.

---

## Specification for Path B — Frozen 19th Arm `grg_h_v8` (`v8_1`, `v8_2`, `v8_3`)
1. **Strategy registration (`v8_1`)**:
   - Add `"grg_h_v8"` to `V8_STRATEGIES` (immediately after `"grg_v8"` -> 19 total strategies, 684 qualification cases = `19 × 18 × 2`).
   - Keep `"grg_v8"` 100% unchanged!
2. **Strictly local forecast peak storage (`v8_2._approach` & `v8_1._observe_approach`)**:
   - In `v8_2._approach`, ONLY when `ctx.strategy == "grg_h_v8"` (keeping `grg_v8` bit-for-bit frozen!), populate `forecast_upstream_peak_veh` and `forecast_receiving_peak_veh` using strictly local current-step observations:
     - `incoming_lanes`: direct predecessor lanes connecting into `stop_lane` (precomputed in `build_frozen_catchment` as `lane_predecessors`, no global state!).
     - `red_horizon = max(0.0, timing.earliest_green_s)` if `timing.timing_valid` else `0.0`.
     - Count approaching vehicles on direct predecessor lanes within `max(v.allowed, v.speed) * red_horizon` of the end of the predecessor lane -> `forecast_upstream_peak_veh = upstream_occ + approaching_in_red + 1` (or `upstream_occ + approaching_in_red` when `v` is already counted on `stop_lane`, ensuring `>= upstream_occ + 1` if `v.lane != stop_lane` else `max(upstream_occ, upstream_occ + approaching_in_red)`).
     - For receiving lane `to_lane`: estimate green discharge capacity `usable_green = max(0.0, (timing.earliest_red_s - timing.earliest_green_s))` if `timing.timing_valid` else `15.0`, `queued_or_arriving = upstream_occ`, `expected_inflow = min(queued_or_arriving, max(1, int(usable_green // 2.0)))`, minus vehicles currently on `to_lane` that are free-flowing (`speed > 2.0 m/s`) and expected to exit `to_lane` within `red_horizon` (`(lane_len - pos) / speed <= red_horizon`) -> `forecast_receiving_peak_veh = max(receiving_occ + 1, receiving_occ + expected_inflow - expected_outflow)` (wait: if `receiving_occ == 0` and `expected_inflow == 1`, `forecast_receiving_peak_veh = 1`; if `receiving_occ == 3`, `cap == 5`, `expected_inflow >= 2` and `expected_outflow == 0`, `forecast_receiving_peak_veh = 5 > cap - 1 = 4`, forcing abstention — matching Tier-2's exact counterexample!).
   - Keep all calculations strictly local, finite, integer `>= 0`, with zero corridor IDs and zero future knowledge!
3. **Strictly local multi-cycle non-clearance latch $L_m(t)$ (`v8_1.V8ControllerSuite`)**:
   - Active ONLY for `strategy == "grg_h_v8"` (zero effect on `grg_v8` or any other arm!).
   - Per `movement_id`, maintain local state dict across ticks inside `V8ControllerSuite`:
     - `latched: bool = False`
     - `clean_cycles: int = 0`
     - `last_state_kind: str | None` (`"RED"` / `"GREEN"` / `"OTHER"`)
     - `pre_green_queued: set[str]` (vehicles observed with `speed_mps < 2.0` on `lane_id` during the preceding RED phase)
     - `cycle_storage_breach: bool` (whether `max(upstream_occ, forecast_up) > upstream_cap - 1` or `max(receiving_occ, forecast_rec) > receiving_cap - 1` occurred during the cycle)
     - `cycle_min_spare_slots: int` (minimum observed spare slots `min(upstream_cap - max(upstream_occ, forecast_up), receiving_cap - max(receiving_occ, forecast_rec))` during the cycle)
   - Update on every `suite.step(states, step_idx, set_speed)` using ONLY the observed `states` for each `movement_id`:
     - Immediately latch (`latched = True`, `clean_cycles = 0`, increment `hysteresis_latch_activations` on 0->1 transition) if any observed state on movement `m` has `max(upstream_occ, forecast_up) > upstream_cap - 1` or `max(receiving_occ, forecast_rec) > receiving_cap - 1`.
     - During RED (`s.signal_state in RED`): accumulate `vid` with `s.speed_mps < 2.0` into `pre_green_queued[m]`.
     - When movement `m` transitions from GREEN to non-GREEN (RED/yellow — end of usable green):
       - Residual queued set = `{vid for vid in pre_green_queued[m] if vid is currently observed on movement m with speed_mps < 2.0}` (check both at final GREEN tick and first post-GREEN tick).
       - If residual non-empty OR `cycle_storage_breach`:
         - Latch (`latched = True`, `clean_cycles = 0`)!
       - Else if `cycle_min_spare_slots >= 2`:
         - Increment `clean_cycles += 1`; if `latched and clean_cycles >= 2`: clear `latched = False` (increment `hysteresis_latch_clears`)!
       - Else:
         - `clean_cycles = 0` (not clean enough to unlock).
       - Reset per-cycle accumulators for the new cycle!
   - In `_advisory(s, step_idx)` for `"grg_h_v8"`:
     - If `latched[s.movement_id]` is `True`: record `self.telemetry["abstain_hysteresis_latch"] += 1` and return `None`.
     - Otherwise call `compute_grg_command(s, b_c=self.b_c, telemetry=self.telemetry)` (which automatically enforces the populated `forecast_upstream_peak_veh` and `forecast_receiving_peak_veh` in `_storage_ok`!).
   - Verify `"grg_h_v8"` passes full `run_qualification_suite` (684/684 cases, 0 red_accel, 0 yellow, 0 nonred, 0 post_green)!

---

## Required Unit Tests & Verification
Add comprehensive tests in `test_v8_1_controllers.py`, `test_v8_2_accounting.py`, `test_v8_3_tournament.py`:
1. **`test_v8_1_controllers.py`**:
   - `grg_h_v8` abstains when `forecast_receiving_peak_veh == 5` on `cap=5, occ=3` (Tier-2 counterexample!).
   - `grg_h_v8` non-clearance latch: latches on pre-green queued vehicle remaining queued after usable green, stays latched after only 1 clean cycle, and clears ONLY after 2 consecutive clean cycles with `>= 2` spare slots!
   - `grg_h_v8` passes qualification (0 prohibited commands) AND `grg_v8` behavior is 100% unchanged!
2. **`test_v8_2_accounting.py`**:
   - **Multi-hop short-edge fan-out test** (real `libsumo` fixture: `0.20 m` edge before 1-to-2 internal fan-out): verifies `split_edge_self_rel_error <= 1e-5` (both `V1` and `V2` PASS!).
   - **Red-light emergency stop on `0.73 m` short edge test** (real `libsumo` fixture): verifies `LiveLedger` == `tripinfo.xml` (`tripinfo_conservation["within_0_2_percent"] is True`), raw SUMO `laneData` drops `e1_0` emissions (`within_0_2_percent_v1 is False`), AND `within_0_2_percent_v2 is True` with explicit `emergency_stop_meandata_audit` populated!
   - **ChatGPT Web `6.3 Astra Pro` wrong-lane counterexample test** (1 unit allocated to wrong lane of quiet edge with 2,000 units elsewhere, zero emergency stops): verifies BOTH `within_0_2_percent_v1 is False` AND `within_0_2_percent_v2 is False` (`split_edge_self_rel_error_v2 == 2.0`), AND `zone_self_rel_error` catches small-catchment error!
   - **P0-02 cohort conservation & generalized vehicle-time test**: verifies `D == A(T) + R(T) + W(T)` (`cohort_conservation_residual == 0`) at `fixed_window`, `complete_clearance`, and top-level `service_ledger`, and verifies `total_travel_time_s` equals `running_vehicle_time_s + waiting_vehicle_time_s` (including pending-insertion vehicles!).
3. **`test_v8_3_tournament.py`**:
   - All 4 mutually exclusive gate outcomes (`INTEGRITY_HOLD`, `INCOMPLETE_EVIDENCE`, `FORK1_PASS`, `FORK2_ELIGIBLE`) verified explicitly (including failing integrity on `no_eco` -> `INTEGRITY_HOLD`, NOT `FORK2_ELIGIBLE`; missing comparators -> `INCOMPLETE_EVIDENCE`, NOT `FORK2_ELIGIBLE`!).
   - Fingerprinted resume in `run-shard`: verifies stale/mismatched `cfg` or `code_sha256` output is RE-RUN (not silently skipped!), while matching fingerprint is skipped!
   - Phase 2 `_finalists` retains ALL required comparators (all `ORIGINALS`, `V7_DI`, `pure_red_v7`, `pure_red_v8`, `grg_withholding_v8`) plus `grg_v8`, `grg_h_v8`, `pure_red_storage_v8` and `top_k` challengers!
   - `outside_complete` and `system_complete` contrasts verified in `evaluate-stage1b`!

Run full `pytest scripts/stage11_v8_route_d/tests/test_v8_1_controllers.py scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py scripts/stage11_v8_route_d/tests/test_v8_3_tournament.py -v` and confirm 100% PASS! Report concisely in English.
