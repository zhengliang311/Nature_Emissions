# Neon Surgical Harness Prompt — Root-Cause & Fix `v8_2` Internal-Edge Live-vs-XML Reconciliation Discrepancy (`:610197930_4` in 3/592 Stage 1C Runs)

## 1. Ground-Truth Forensic Context (From Live HPC Stage 1C & Probe `t50378`/`t50386`)
- Across all **592** Stage 1C Berlin causal-factorial runs (`v8_4`), **589 / 592** pass `ACCOUNTING_V2` (`within_0_2_percent_v2 == True`).
- The **ONLY 3 failing runs** are all on `berlin_sat_c02`:
  1. `berlin_sat_c02/cell04_no_eco_replay_reservoir_seed1010.json` (`max_corrected_rel_error = 0.013815`)
  2. `berlin_sat_c02/cell06_adv_native_reservoir_seed1009.json` (`max_corrected_rel_error = 0.007828`)
  3. `berlin_sat_c02/cell10_remove_single_cycle_seed1002.json` (`max_corrected_rel_error = 0.014853`)
- All 3 failing runs have:
  - `within_0_2_percent_v1 == True`
  - `tripinfo_conservation`: **26,377 vehicles checked**, **`n_vehicles_failed == 0`**, `max_rel_error <= 4.13e-10`, `max_vehicle_rel_error <= 4.39e-7`, `within_0_2_percent == True`
  - `co2_rel_error_v2 <= 2.75e-8`, `zone_rel_error_v2 <= 2.75e-8`, `split_edge_self_rel_error_v2 <= 2.9e-8`
  - `emergency_stop_meandata_audit.vehicles == 0`, `ticks == 0`, `lanes == 0`, `entry_ticks == 0`
  - `invalid_live_samples == 0`, `teleported_vehicle_ticks == 0`, `incomplete_teleported_vehicles == 0`, `missing_arrival_intervals == 0`, `unresolved_lane_transitions == 0`
- Exact forensic hook output on `berlin_sat_c02/cell10_remove_single_cycle_seed1002` (`t50378` & `t50386`):
  - Across the ENTIRE Berlin network (~15,000 edges), **ONLY ONE EDGE** has `|live_co2 - xml_co2| > 50 mg`: non-split outside internal junction edge **`:610197930_4`**:
    - `live_edges[':610197930_4'] = [27235.0789, 21.3815, 1.0849, 24.1515, 0.0]`
    - `xml_edges[':610197930_4']  = [26956.0950, 21.2868, 1.0687, 24.0781, 0.0]`
    - `diff (live - xml)          = [+278.9839 mg CO2, +0.0947 mg NOx, +0.0161 mg PMx, +0.0734 mg CO, 0.0]`
    - `short_exit_drop[':610197930_4'] = [0.6453, 0.000218, 2.816e-5, 0.000267, 0.0]` (tiny `0.645 mg`, unrelated to the `278.98 mg` discrepancy!)
    - Neighboring edges in `berlin.net.xml`:
      - `47973246` (`from` edge): `diff(live - xml) = [0.0, 0.0, 0.0, 0.0, 0.0]`!
      - `158579659#3` (`to` edge): `diff(live - xml) = [+1.2171, +0.0004, +0.0002, +0.0045, 0.0]`!
    - Note that **NO OTHER EDGE IN THE ENTIRE NETWORK** has a balancing `-278.98 mg` deficit (`total 1` edge with `|diff| > 50 mg`), yet `tripinfo_conservation` matches `live_lifetime` to `4.7e-11` (`0.69 mg` across `14.53 tonnes`!). That means **SUMO `MSMeanData` genuinely omitted ~278.98 mg (~one 0.5 s tick) on `:610197930_4` while `tripinfo` recorded it**, OR an unlogged SUMO `MSMeanData` drop happened specifically on `:610197930_4`!
  - Furthermore, the vehicle trace on `:610197930_4_0` in `cell10` showed:
    - Multiple vehicles entering `:610197930_4_0` at **exact `pos == 0.0` with `speed ~ 5.53 m/s`** (e.g., `t=28099.0` veh `195846` `(':610197930_4_0', 0.0, 5.5276)`, `t=28568.0` veh `217099` `(':610197930_4_0', 0.0, 5.538)`), AND notice `:610197930_4_0` has connection `from='47973246' to='158579659#3' via=':610197930_4_0' dir='l' state='m'` — check ALL incoming edges and internal lanes of junction `610197930` in `04_simulation_assets/sumo/berlin_mitte_best/berlin.net.xml`!

## 2. File Whitelist (STRICT — Do NOT Modify Any Other Files)
- `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py`
- `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`

## 3. Hard Scientific & Anti-Drift Rules
1. **DO NOT** relax the `0.002` reconciliation threshold, **DO NOT** remove `short_exit_drop` or `affected_edges` validation blindly without understanding why `:610197930_4` lost `278.98 mg` in `MSMeanData`, **DO NOT** fit corrections to observed residuals, and **DO NOT** change `catchment_sha256` or any controller/physics behavior!
2. First **reproduce the exact SUMO 1.25 `MSMeanData` mechanism locally** using `04_simulation_assets/sumo/berlin_mitte_best/berlin.net.xml` and `libsumo`! Specifically test:
   - Inspect junction `610197930` and internal lane `:610197930_4_0` (length, shape, foe/internal junction, connections, incoming/outgoing edges, `internalJunction` / `via` chain!).
   - Test a vehicle traversing `:610197930_4_0` (including landing at `pos == 0.0`, stopping/waiting inside internal junction, emergency braking `severity=1.0`, departing/arriving, or crossing an internal-junction split `:610197930_4_0 -> :610197930_X_0`!) under `libsumo` (`step_length = 0.5`) and compare `LiveLedger` vs `MSMeanData` (`edgeData`/`laneData`) vs `tripinfo`.
   - Find the **EXACT** physical/SUMO `MSMeanData` mechanism that causes a single `~279 mg` (`~0.5 s` or fractional-step) difference on `:610197930_4` while `tripinfo` conserves 100% of emissions!
3. Once reproduced cleanly with a minimal `libsumo` test case:
   - Implement the exact, physically/mechanically faithful fix in `v8_2_catchment_observer_and_runner.py` (whether it is a missed `LiveLedger` transition/internal-lane case, a missed SUMO `MSMeanData` exact drop event analogous to `short_exit_drop`/clipped stop, OR a bug in how `v8_2` handles `pos == 0.0` / internal junctions / `reconcile`).
   - Add deterministic regression test(s) in `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py` proving the exact mechanism is reproduced and reconciled to `< 1e-6` relative error without relaxing any guard!
4. Run the full `pytest scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py` suite (using a clean writable `TMPDIR` if needed) and verify `0` failures, `0` skips, and `git diff --check` clean.

## 4. Required Output Summary (Reply in English)
- Exact SUMO 1.25 mechanism reproduced on `:610197930_4` (with numbers from the local `libsumo` repro).
- Exact modified lines in `v8_2_catchment_observer_and_runner.py` and `test_v8_2_accounting.py`.
- Exact `pytest` pass/fail counts and confirmation that `catchment_sha256` and all existing `ACCOUNTING_V2` guards remain strictly intact.
