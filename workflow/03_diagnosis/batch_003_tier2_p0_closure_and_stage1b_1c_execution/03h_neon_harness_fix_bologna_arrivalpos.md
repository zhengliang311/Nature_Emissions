# Neon Surgical Harness Prompt — Root-Cause & Fix `v8_2` `arrivalPos="-1"` Arrival-Step Reconciliation Discrepancy (Bologna Stage 2C Simultaneous Trials)

## 1. Ground-Truth Forensic Context (From Live HPC Bologna-12 Probe `t50396`)
- In Stage 2C Bologna (`DLR-TS/sumo-scenarios` `bologna/joined`, `step_length = 1.0`, `warmup_s = 600`, `scoring_start_s = 600`, `scoring_end_s = 3600`, `clearance_end_s = 4800`):
  - Every vehicle in `joined.rou.xml` specifies **`arrivalPos="-1"`** (e.g., `<vehicle id="Pertini_20_0" type="private" depart="0" departLane="best" departPos="0" arrivalPos="-1">`).
  - Across EVERY Bologna run (baselines, isolated catchments, and simultaneous trials), `within_0_2_percent_v1 == True`, `tripinfo_conservation` is exact (`11,168` vehicles, `0` failed, `max_rel_error = 2.30e-10`, `max_vehicle_rel_error = 4.44e-7`), `emergency_stop_meandata_audit.vehicles == 0`, `max_corrected_rel_error = 1.95e-10`, `split_edge_self_rel_error_v2 <= 7.3e-11`, and `zero_time_entry_drops == None`.
  - Yet **`xml_edges` systematically exceeds `live_edges`** by **`~0.3%–0.6%` on ALL 17 arrival edges (`last_edges`)** and ONLY on arrival edges (top 15/15 edge diffs are 100% arrival edges: `b4[1][1][1]`: `-320,546 mg`, `b3[1]b`: `-290,223 mg`, `a209`: `-249,586 mg`, `a204[1][1]`: `-187,033 mg`, `b2[1][1][1]b`: `-171,663 mg`, `b53a`: `-140,938 mg`, etc.).
  - System-wide `co2_rel_error_v2 = 0.000265` (`0.0265%`), which passes on single-corridor catchments (`outside` = 95% of Bologna), but on simultaneous citywide trials where the deployed union covers ~97% of Bologna (`outside` = only 3% of Bologna, dominated by the perimeter arrival edges!), `zone_self_rel_error_v2["outside"]` reaches **`0.00264` (`0.264% > 0.200%`)**, tripping `within_0_2_percent_v2 = False` on 97/233 Bologna runs!
- **Suspected Mechanism (`v8_2_catchment_observer_and_runner.py` lines 1845–1880)**:
  - In SUMO, `arrivalPos="-1"` resolves to `lane.length - 1.0` m (or negative offset from end of lane), so `tripinfo.xml` reports `arrivalPos = lane.length - 1.0` (1.0 m before the lane end, or check exact SUMO 1.25.0 `tripinfo` `arrivalPos` and `MSVehicle::executeMove` / `MSMeanData::notifyMove` behavior when a vehicle with `arrivalPos="-1"` arrives!).
  - Check what `MSMeanData::notifyMove` actually integrates on the arrival step vs what `v8_2.finish_trips()` computes (`pos = float(trip.attrib["arrivalPos"])`, `dt = min(self.dt, final_distance / speed)`, `rates = (expected - prior) / self.dt`, `self._record_interval(..., parts, rates, ...)`):
    - Does `MSMeanData` integrate to `newPos` / `lane.length` instead of `arrivalPos`, OR does `MSMeanData` integrate the full `step_length` on arrival when `pos` crosses `arrivalPos` before reaching `lane.length`, OR does `arrivalPos="-1"` interact with `POSITION_EPS` / `MSDevice_Tripinfo`?
    - Note that `live` is **LESS** than `xml` (`live < xml`) on ALL 17 arrival edges by `~0.1 s` per arriving vehicle (`~320 g / ~1000 veh`), while `live_lifetime == tripinfo_total` to `3.08e-11`!

## 2. File Whitelist (STRICT — Do NOT Modify Any Other Files)
- `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py`
- `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`

## 3. Hard Scientific & Anti-Drift Rules
1. **DO NOT** relax the `0.002` tolerance, **DO NOT** fit corrections to observed residuals, **DO NOT** change `catchment_sha256`, **DO NOT** weaken any existing `ACCOUNTING_V2` guard, and **DO NOT** change any controller or traffic physics!
2. First **reproduce `arrivalPos="-1"` locally in live SUMO 1.25.0 (`libsumo`)** with `step_length = 1.0` (and `0.5`), comparing `LiveLedger` (`live_edges`, `live_split_lanes`, `live_lifetime`) vs `MSMeanData` (`edgeData`, `laneData`) vs `tripinfo.xml`!
   - Also test general interior `arrivalPos` (e.g. `arrivalPos="-1"`, `arrivalPos="50"` on a 100 m lane, `arrivalPos="max"`, and early-arrival stub `test_live_berlin_early_arrival_on_split_stub`!) so our fix matches SUMO 1.25.0's exact C++ `MSVehicle`/`MSMeanData` arrival-step integration semantics across ALL `arrivalPos` values and `step_length`s!
   - Note: check BOTH possibilities cleanly:
     - Is `LiveLedger` missing part of the true vehicle arrival-step motion (i.e. `LiveLedger`'s `parts` time `dt` is shorter than the true on-lane time that SUMO's `MSMeanData` integrates, so `LiveLedger` under-accounts the arrival step on the arrival lane)? Look closely at `v8_2.finish_trips()` lines 1861 & 1872:
       - `rates = (expected - prior) / self.dt`
       - `live_total` adds `rates * self.dt = expected - prior` (full tick!),
       - while `self.live[name]` adds `rates * dt` where `dt = min(self.dt, final_distance / speed) < self.dt`!
       - **Check whether `MSMeanData` ACTUALLY integrates `dt_meandata` (up to `newPos` or `lane.length` or `self.dt`) vs `dt_tripinfo`!!** That will tell us immediately whether the true physical movement belongs in `live` OR is an exact SUMO `MSMeanData` over/under-attribution!
3. Implement the exact, physically and mechanically faithful fix in `v8_2_catchment_observer_and_runner.py`.
4. Add deterministic regression tests in `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py` covering `arrivalPos="-1"` (both `step_length=1.0` and `0.5`, normal edge and split edge, checking `< 1e-6` relative error on both `live` vs `xml` and `tripinfo_conservation`).
5. Run full `pytest scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py` (with a clean writable `TMPDIR` if needed) and verify `0` failures, `0` skips, and `git diff --check` exit `0`.

## 4. Required Output Summary (Reply in English)
- Exact SUMO 1.25.0 arrival-step C++ mechanism reproduced for `arrivalPos="-1"` (exact numbers: `live`, `xml`, `tripinfo`, `dt`, `newPos`, `arrivalPos`).
- Exact modified lines in `v8_2_catchment_observer_and_runner.py` and `test_v8_2_accounting.py`.
- Exact `pytest` pass/fail counts and confirmation that all 140+ tests pass with `0.002` threshold and `catchment_sha256` untouched.
