# Neon Surgical Harness Prompt — Stage 1A Canary & Final Audit Closure

**Role**: Fix the **3 real-network defects exposed by the Stage 1A HPC real-corridor canary (`t50290` on `berlin_mitte_c01` & `berlin_sat_c04`)** AND the **4 remaining narrow items from `02d_codex_p0_zero.md`** in `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py` (plus regression tests in `tests/test_v8_2_accounting.py`), achieving **`P0 = 0, P1 = 0`** and **`within_0_2_percent = True`** on real Berlin corridors with parked buses.

**Strict Language**: Reply in English.

## 1. File Whitelist (STRICT — Do NOT touch any file outside this list)
- `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py`
- `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`

**Anti-Drift Ban**:
- Do NOT touch `v8_0_empirical_open_data.py`, `v8_1_controllers_and_qualification.py`, `tests/test_v8_0_empirical.py`, `tests/test_v8_1_controllers.py`, or any V7 file.
- Do NOT weaken ANY audit threshold (`within_0_2_percent` stays `<= 0.002` across CO2, NOx, PM10, CO, and signed net electricity!).
- Keep all 153 existing pytest tests passing.

---

## 2. Three Real-Network Bugs Exposed by Stage 1A HPC Canary (`t50290`)

### Bug C1 (CRITICAL — Crashed 10/13 Berlin corridors in `build_frozen_catchment`)
- **Observed failure**: `KeyError: (':2020514544_9', '1')` at `v8_2:157` (`u, v = by_index[a, c.get("fromLane", "0")], by_index[b, c.get("toLane", "0")]`).
- **Root cause verified in `berlin_mitte_c06.net.xml`**: SUMO `netconvert` writes multi-lane internal edges with duplicate `index="0"` attributes on EVERY `<lane>` element:
  ```xml
  <edge id=":2020514544_9" function="internal">
    <lane id=":2020514544_9_0" index="0" .../>
    <lane id=":2020514544_9_1" index="0" .../>
  </edge>
  ```
  Line 141 wrote `by_index[edge, l.get("index", str(i))] = lane`, so lane `_1` overwrote `(":2020514544_9", "0")` and `(":2020514544_9", "1")` was never populated!
- **Required repair**:
  - Populate `by_index[edge, str(i)] = lane` using positional index `str(i)` (and if `l.get("index")` exists and is not already mapped to a different lane on `edge`, keep `str(i)` authoritative because SUMO connection `fromLane`/`toLane` indices are 0-based positional indices matching `f"{edge}_{i}"`).
  - Add a unit test with an internal edge having two `<lane>` elements both declaring `index="0"` and connections using `fromLane="0"` and `fromLane="1"`.

### Bug C2 (CRITICAL — Parked Berlin buses at `busStop` with `parking="true"` caused `56,496` false `invalid_live_samples`, `119` `missing_arrival_intervals`, and `0.39–0.64%` PM10 reconciliation failure)
- **Observed failure on real `berlin_mitte_c01`**:
  - 100% of `invalid_live_samples` were Berlin buses stopped at off-road bus bays (`parking="true"`, `tc.VAR_STOPSTATE == 19`, bit 1 `parking` set, `VAR_LANE_ID == ""`, `rates == (0,0,0,0,0)`).
  - `LiveLedger.step` saw `if not lane:` and incremented `self.invalid += 1` AND executed `self.incomplete.add(vid)`!
  - Because `vid` was placed in `self.incomplete`, `finish_trips` skipped ALL 119 bus arrival intervals (`missing_arrival_intervals = 119`)! And because `HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C` has high PM10 emission intensity, dropping bus arrival intervals (and any bus-bay entry transition emissions) pushed `lane_grouped_edge_rel_error["pm10_g"]` to `0.00392–0.00643` (`> 0.002`)!
- **Required repair**:
  1. Subscribe to `tc.VAR_STOPSTATE` in `LiveLedger.variables`.
  2. When `not lane` AND `vid not in teleports` AND `(r[tc.VAR_STOPSTATE] & 2) != 0` (SUMO off-road parking bit — legitimate bus bay or parking stop!):
     - Do **NOT** increment `self.invalid` and do **NOT** add `vid` to `self.incomplete`!
     - **CRITICAL EMPIRICAL CHECK**: Build a minimal live SUMO 1.26.0 test with an HBEFA4 bus (`HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C`) that stops at a `<busStop ... parking="true"/>` (entering the bus bay, parking for 20 s, resuming, and arriving), and compare `edgeData` XML vs `live` AND `tripinfo` emissions for CO2, NOx, PM10, CO!
     - Check empirically whether SUMO 1.26.0 emits a non-zero step into `edgeData` on the exact step the bus enters `parking="true"` (when post-step `VAR_CO2EMISSION` reports `0.0`!). If `tripinfo` includes that bus-bay entry step (while `live` observed `0.0` at the entry step), check how `live` and `edgeData` compare — if SUMO emits during the deceleration-into-bay step before parking, measure the exact discrepancy and account for it cleanly (or confirm whether simply preserving `previous` and not poisoning `self.incomplete` already achieves `< 0.0005` on all 5 pollutants including `pm10_g`!).
     - Note: if a bus is parked (`stop_state & 2 != 0`), preserve or clear `self.previous[vid]` appropriately so that when it unparks and resumes on a lane, `_segments` does NOT report a false `unresolved_lane_transitions`! And verify `invalid_live_samples == 0`, `missing_arrival_intervals == 0`, `unresolved_lane_transitions == 0`, and `within_0_2_percent == True` across ALL 5 pollutants (including `pm10_g`!) on the live parked-bus test!

### Bug C3 (HIGH — Mid-block `controlled_edges` caused `96,194 / 143,670 = 67%` `unresolved_movement` abstentions on `berlin_mitte_c01`)
- **Observed behavior on real `berlin_mitte_c01`**:
  - Out of 11 `controlled_edges` in `berlin_mitte_c01`, 4 directly terminate at a TLS (`53357390#1`, `188866874#1`, `-33231769#1`, `-328426240#0`) while 7 are mid-block approach segments along the same corridor feeding into those 3 controlled TLS.
  - Because `Commands.step` looked up ONLY `self.net["movement_map"].get((v.lane, signal[0], signal[1]))`, every vehicle on those 7 mid-block segments approaching a controlled TLS within 240 m got rejected as `unresolved_movement`!
- **Required repair**:
  - In `build_frozen_catchment`, also index `tls_link_movements: dict[tuple[str, int], list[dict]]` mapping `(tl_id, link_index)` to the controlled movement entries in `movement_map` (including any `alternatives`).
  - In `Commands.step`, when a vehicle `vid` on `core_lanes` has `signal = signals[0]` (from `getNextTLS(vid)`):
    1. If `signal is None` or `signal[0] not in self.net["controlled_tls_ids"]`: abstain cleanly with reason `"no_controlled_tls"` (it has already passed the last controlled TLS on the corridor or is turning away).
    2. First try direct lookup `self.net["movement_map"].get((v.lane, signal[0], signal[1]))` (resolving `alternatives` via `getNextLinks(vid)` when needed).
    3. If `v.lane` is an upstream mid-block core lane (not directly the stop-line lane), resolve the downstream target stop-line movement via `self.net["tls_link_movements"].get((signal[0], signal[1]))`:
       - Match the candidate movement whose `from_lane` belongs to an edge ahead on `conn.vehicle.getRoute(vid)[conn.vehicle.getRouteIndex(vid):]` (or unique entry if only 1 candidate for `(tid, link_index)`).
       - In `_approach()`, use the resolved `m["from_lane"]` for `upstream_lane_occ_veh` / `upstream_lane_cap_veh` / detector lookup AND compute `queue_veh_ahead_same_lane` as queued vehicles ahead on `v.lane` PLUS (when `v.lane != m["from_lane"]`) queued vehicles on `m["from_lane"]` (and any intermediate route edges? Counting `ahead_on_current_lane + queued_on_stopline_lane` is fast, O(1), and strictly conservative — never undercounts the standing queue at the stop line!). Keep `dist_to_stopline_m = signal[2]` (exact SUMO distance to stop line!).
  - Add a unit/live test confirming a vehicle on a mid-block controlled edge 100 m upstream of a controlled TLS resolves the movement, receives valid GRG red-gliding advice (respecting standing queue on the downstream stop-line lane), and does NOT count as `unresolved_movement`.

---

## 3. Four Narrow Audit Closures From `02d_codex_p0_zero.md`

### Audit Item 1 — `P1-14`: Unsubscribe before virtual-downstream-reservoir removal
- In `Commands.step` (line ~1082), call `conn.vehicle.unsubscribe(vid)` immediately BEFORE `conn.vehicle.remove(vid)` (wrapping unsubscribe safely only if needed, or since every active vehicle in `vehicles` is subscribed by `LiveLedger`, call `conn.vehicle.unsubscribe(vid)` right before `conn.vehicle.remove(vid)`).
- Add a **native live `libsumo` regression test** on Berlin or synthetic multi-edge network where a vehicle traverses a receiving lane, enters `reservoir_exit_lanes`, stalls, gets removed by `virtual_downstream_reservoir`, and the simulation continues for `>= 10` additional steps without raising `TraCIException`!

### Audit Item 2 — `P1-15`: Fail-fast when `export_event_trace=True` without `out_json`
- In `run_v8_simulation` (BEFORE launching SUMO!), check:
  `if cfg.get("export_event_trace") is True and not cfg.get("out_json"): raise ValueError("export_event_trace=True requires out_json or an explicit file path")`
- Add a unit test verifying `ValueError` is raised before SUMO launch when `export_event_trace=True` and `out_json` is omitted, while explicit path (`export_event_trace=tmp / "events.json.gz"`) succeeds without `out_json`.

### Audit Item 3 — `P0-02` Strict Split-Edge Self-Denominator in `reconcile()`
- Keep existing `lane_grouped_edge_rel_error`, `split_lane_rel_error` (system-normalized), and `zone_rel_error`.
- **ADD `split_edge_self_rel_error`**: for every split edge `e` (grouped over all lanes of `e` in `xml_split_lanes | live_split_lanes`), compute the per-pollutant L1 discrepancy across lanes of `e` divided by `edge_mass_e = sum(abs(xml_split_lanes[l][i]) for l in lanes_of_e)` (whenever `edge_mass_e` exceeds a non-trivial noise floor, e.g. `1e-3` mg for CO2/NOx/PMx/CO or `1e-4` Wh for electricity — or equivalently compute the aggregated split-edge group L1 error divided by total split-edge mass `max(sum(abs(row[i]) for row in xml_split_lanes.values()), floor)` AND max over substantial individual split edges!).
- Include `split_edge_self_rel_error` inside `within_0_2_percent` so that on Codex's counterexample (100% wrong-lane swap on `24968394#4_1 <-> _0` embedded in 1,000 veh-s of matched background), `split_edge_self_rel_error["co2_kg"] == 2.0` and `within_0_2_percent == False`!
- **Verify** that on normal live runs (including our 6 fleet profiles and parked-bus test), `split_edge_self_rel_error` is `<= 0.002` (`within_0_2_percent == True`).

### Audit Item 4 — `P0-03` Pre-Step `getNextLinks` Disambiguation for Equal-Length Parallel Outgoing Connectors (`joinedS_47`)
- **Root cause (`02d_codex_p0_zero.md`)**: At Berlin `joinedS_47`, a vehicle on an approach lane has two equal-length (11.10 m) outgoing connectors onto `307098733_2` (link 6) and `307098733_3` (link 7). If it crosses link 6 onto `_2` and executes a natural `speedGain` lane change to `_3` in the SAME step, `_lane_distances` had two equal-length paths and defaulted to `current.lane` (`_3`, link 7).
- **Clean, O(k) Native Repair**:
  - At the end of `LiveLedger.step` (i.e., AFTER `simulationStep()` and `changeLanes` for step `k-1`, right BEFORE step `k`'s `simulationStep()` — when each vehicle is ALREADY on its longitudinal start lane for step `k`!), for any active vehicle `vid` near the end of its lane (`net["lane_lengths"][current.lane] - current.pos <= max(current.allowed, current.speed) * dt + 10.0`), query `links = api.getNextLinks(vid)` and store `self.planned_next_lane[vid] = links[0][0]` (the exact longitudinal receiving lane SUMO's `executeMovements` will enter if it crosses during step `k`!).
    *(Note: `getNextLinks` is only called for the small subset of vehicles within ~18 m of a lane end, keeping overhead negligible!)*
  - Pass `hint_lane = self.planned_next_lane.get(vid)` into `_lane_distances(net, previous, current, dt, hint_lane=None)`.
  - In `_lane_distances`: when searching cross-edge longitudinal paths from `start` to lanes on `end_edge`:
    - If `hint_lane` is provided and is on `end_edge` (or is an internal lane along a path to `end_edge`) and is longitudinally reachable from `start` within 6 hops, prefer the path through/to `hint_lane` over an un-hinted sibling lane (even if `end` is also reachable with the same length!).
    - Specifically: if `hint_lane == end`, no lane change occurred; if `hint_lane != end` and `hint_lane in net["edge_lanes"][end_edge]` and longitudinally reachable from `start`, the vehicle crossed longitudinally onto `hint_lane` and then lane-changed laterally to `end`! So return the longitudinal path ending at `hint_lane`!
    - Also handle the case where `previous` is already an internal lane (`:` edge) or `hint_lane` is reached via internal lane `via`: check `links[0]` carefully (`links[0][0]` is the external `to_lane`, `links[0][4]` is the `via` internal lane in TraCI/libsumo `getNextLinks`!). Verify exact tuple layout of `libsumo.vehicle.getNextLinks(vid)` in live SUMO 1.26.0!
  - Add a **live SUMO 1.26.0 regression test** reproducing BOTH Berlin `joinedS_47` (`307098733_2 -> _3` natural `speedGain` lane change) AND `4782481_2 -> 440061668#0` (0.5 s step) confirming the observer records the exact native SUMO link (link 6 / link 2) and longitudinal receiving lane (`_2`), NOT the post-lane-change lane (`_3`)!

---

## 4. Mandatory Verification Before Returning
Run ALL of the following and report exact stdout/counts:
1. Live SUMO 1.26.0 bus-stop `parking="true"` test (`HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C`): verify `invalid_live_samples == 0`, `missing_arrival_intervals == 0`, `unresolved_lane_transitions == 0`, and `within_0_2_percent == True` across CO2, NOx, PM10, CO, electricity!
2. Live SUMO 1.26.0 tests for `P1-14` (reservoir removal + 10+ subsequent steps), `P0-02` (split-edge self-denominator failing closed on 1-veh-s swap in 1,000 veh-s background), `P0-03` (`joinedS_47` and `4782481_2` equal-length parallel connectors + same-step lane change), `Bug C1` (duplicate `index="0"` internal lanes), and `Bug C3` (mid-block controlled edge resolving downstream controlled TLS movement).
3. `pytest -v scripts/stage11_v8_route_d/tests` — 100% PASS!
4. `git status --short` confirming ONLY the two whitelisted files were modified.
