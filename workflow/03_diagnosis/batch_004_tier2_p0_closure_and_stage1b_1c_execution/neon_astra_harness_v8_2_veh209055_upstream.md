# Neon Surgical Harness Prompt — Fix Final `209055` Short-Edge Lateral Emergency-Stop Upstream Attribution in `v8_2_catchment_observer_and_runner.py`

## Exact Empirical Finding from Live Slurm Canary `t50308` (`berlin_sat_c04 / grg_v8 / seed 1005`)
Live Slurm canary `t50308` verified our `bc58702` fixes across all 22,961 vehicles:
- `tripinfo_conservation`: **PASS** (`22,961 / 22,961` vehicles checked, `0` failed, `max_vehicle_rel_error = 4.67e-7`, `co2_rel_error = 3.4e-12`).
- `co2_rel_error_v2 = 3.69e-8`, `net_elec_rel_error_v2 = 6.84e-8`, `zone_rel_error_v2 <= 1.3e-8`, `zone_self_rel_error_v2 <= 2.9e-7`, `lane_grouped_edge_rel_error_v2 <= 3.6e-7`, `split_lane_rel_error_v2 <= 2.5e-7`.
- `29277836#1` (which previously had `24.35%` CO2 error) completely disappeared from `worst_split_edges_v2`!

**The SOLE remaining residual (`within_0_2_percent_v2 = False`)** is ONE single vehicle tick on `29277836#0_1` from vehicle `209055`:
Exact 0.5 s trace of vehicle `209055` (`PROBE_T50306_DETAIL.json`):
- `t = 28370.5`: `lane = 29277836#0_1` (`len = 12.86 m`), `pos = 8.191 m`, `speed = 15.696 m/s`
- `t = 28371.0`: `lane = 29277836#1_1` (`len = 0.73 m`), `pos = 0.179 m`, `speed = 11.196 m/s` (front enters 0.73 m edge; rear bumper still on `29277836#0_1`)
- `t = 28371.5`: `lane = 29277836#1_0` (`len = 0.73 m`), `pos = 0.730 m`, `speed = 0.000 m/s` (same-edge lateral emergency stop!)

Observed XML vs Live discrepancy on `29277836#0_1` and `29277836#1_1` (from `STAGE1B_P0_01_SPLIT_EDGE_FORENSICS.json` & `t50308`):
- `29277836#1_1`: `live - xml` was `+661.0 mg CO2`, `+2.6305 mg NOx`, `+0.1598 mg PM10` (fixed to `< 0.001` by `same_edge_estop` adding `estop_xml_drop` on `29277836#1_1`!).
- `29277836#0_1`: `xml - live` is **`+~742 mg CO2`, `+2.6527 mg NOx`, `+0.2240 mg PM10`**!
- Because `same_edge_estop` ONLY added `estop_xml_drop` to `previous.lane` (`29277836#1_1`) and did NOT record the matching upstream-lane `estop_entry_delta` on `29277836#0_1`, `29277836#0` retained:
  - `split_edge_self_rel_error_v2["pm10_g"] = 0.002121` (fixed window `0.002257`), and
  - `max_uncorrected_sibling_rel_error = 0.009711` (fixed window `0.010839`, because `113411` put `29277836#0_3` in `affected_lanes`, leaving `29277836#0_1`'s `0.2240 mg` inside the 3 uncorrected sibling lanes of `29277836#0`!).

## Strict File Whitelist (DO NOT touch any other file!)
1. `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py`
2. `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`

## Required Root-Cause Verification & Fix
1. **Reproduce directly in local `libsumo 1.25.0`**: Build a tiny focused unit test in `test_v8_2_accounting.py` reproducing a vehicle crossing from an upstream lane `e0_1` (`12.86 m`) onto a short 2-lane split edge `e1_1` (`0.73 m`, with sibling `e1_0`) at `t-1` (speed ~11 m/s, pos ~0.18 m), then performing a same-edge lateral emergency stop onto `e1_0` at `t` (`pos = 0.73 m`, `speed = 0.0`), while ALSO having a separate cross-edge stop on `e0_3 -> e1_3` (so `e0` is an affected split edge with sibling `e0_1`!).
2. **Inspect the EXACT SUMO 1.25.0 `MSMeanData_Emissions` behavior** on `e0_1`, `e1_1`, and `e1_0` for that exact 2-step sequence (`t = 28371.0` and `t = 28371.5`):
   - Determine precisely WHY SUMO `laneData` placed extra mass (`~742 mg CO2`, `~2.65 mg NOx`, `~0.22 mg PM10`) on `e0_1` while dropping `~661 mg CO2`, `~2.63 mg NOx`, `~0.16 mg PM10` on `e1_1`!
   - Is it because at `t = 28371.5` (or `28371.0`) SUMO `MSMeanData_Emissions` evaluated `notifyLeave`/`notifyMove` using the vehicle's rear-bumper lane (`e0_1`) or pre-clip speed on `e0_1`? Measure it directly from `libsumo` in the test — NEVER guess or fit to XML totals!
3. **Implement the exact kinematic, XML-independent V2 audit correction** in `LiveLedger`:
   - Keep `V1` completely raw and untouched.
   - Keep `V2` strictly kinematic / XML-independent (derived purely from live vehicle kinematics + `warnings.log` + `emissionsDrivingCycle`, NEVER fitted to `edgeData`/`laneData`!).
   - Keep the uncorrected sibling-lane transfer rejection intact (the existing `2.0` counterexample test MUST still fail with `2.0`!).
   - Verify in the new real `libsumo` test that BOTH `e0` and `e1` pass `within_0_2_percent_v2 == True`, `max_corrected_rel_error <= 0.002`, `max_uncorrected_sibling_rel_error <= 0.002`, AND `tripinfo_conservation["within_0_2_percent"] == True`!
4. Keep strict Python 3.10+ compatibility (`ast.parse(..., feature_version=(3, 10))`).
5. Run `pytest -q scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py scripts/stage11_v8_route_d/tests/test_v8_3_tournament.py` and verify 100% PASS!
6. Reply concisely in English with the exact SUMO 1.25.0 mechanism observed in `libsumo`, exact line citations, and test counts.
