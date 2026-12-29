# Neon Micro-Harness Prompt — Close Final 7 / 1,235 Berlin Accounting Edge Cases (BEV Estop + `188865514#1`)

Reply in **English**.

## Mission
Under `ebb77e4`, Stage 1B V2 jumped to **`1,228 / 1,235` (`99.43%`)** passing V2 0.2% reconciliation (`1,235/1,235` zero-slack cohort conservation, `0` invalid/missing/unresolved/incomplete diagnostics across all 1,235 runs, and Munich `munich_c01` passed at `co2_v2 = 1.93e-14`, `0/45,867` failed vehicles).

ONLY **7 runs out of 1,235** remain slightly above `0.002` on `split_edge_self_rel_error_v2` / `max_corrected_rel_error` (while `co2_v2` is `3.7e-12` to `4.1e-10`!). They fall into exactly TWO physical SUMO 1.25.0 cases:

1. **Case 1 — BEV Emergency Stop on `:1753097247_0 -> 29277836#1` (`berlin_sat_c04/glidepath_ead_v8_s1002`) & Multi-Stop `29277836#1` (`pure_red_v7_s1003`, `queue_di_v8_s1005`)**:
   - In `berlin_sat_c04/glidepath_ead_v8_s1002`: BEV `veh 122269` (`t=25699.5`, `lane_id=":1753097247_0_1"`, `stopped_lane="29277836#1_1"`, `duration_s=0.1085775`, `speed_without_traci=5.674579`, `preclip_speed=5.674579`) produced `CO2 = 0.0`, `NOx = 8.6e-15`, `CO = 2.1e-14`, `PM10 = 0.00025`, YET `net_elec_kwh` on `:1753097247_0` had `rel_error = 0.119` (`max_corrected_rel_error = 1.23`, `upstream_entry_delta electricity = -0.377 Wh`, `dropped electricity = +4.34 Wh`).
   - Reproduce this EXACT BEV emergency stop (`HBEFA4/PC_BEV` stopping on `0.73 m` stub `29277836#1_1` entering from `:1753097247_0_1`) in real `libsumo 1.25.0` on the Berlin network (or minimal `0.73 m` stub). Inspect what SUMO's `MSMeanData_Emissions::notifyMoveInternal` actually writes for a BEV's `electricity_abs` (remember `MSMeanData_Emissions` evaluates at `accel = 0` or `newSpeed`/`oldSpeed` AND check whether `HBEFA4/PC_BEV` energy rate at `v = mean`, `a = 0` vs `a = (0 - preclip_speed) / dt` vs `speed_without_traci` matches SUMO's exact XML `electricity_abs`!).
   - Also check why `pure_red_v7_s1003` (`2` vehicles `148573` & `207046` stopping on `29277836#1_0` and `29277836#1_1`, `worst = []`, `split_self <= 0.00044`) had `max_corrected_rel_error = 0.002295` (just `0.000295` over `0.002`!), and why `queue_di_v8_s1005` passed `complete_clearance` (`within_0_2_percent = True`, `estop_err = 0.00154`) while `fixed_window` had `estop_err > 0.002`.

2. **Case 2 — `188865514#1` on `berlin_mitte_c01` (`4` runs: `glidepath_di_v7_s1001`, `queue_di_v7_s1003`, `eco_mpc_di_v7_s1005`, `glosa_di_v8_s1004`)**:
   - In ALL 4 runs, `co2_v2` is **`3.7e-12` to `1.4e-11`**, `estop.vehicles == 0`, YET `188865514#1` has `split_self`: `co2 = 0.0020..0.0037`, `pm10 = 0.0030..0.0041`!
   - AND notice in `glosa_di_v8_s1004` (`estop.vehicles == 0`), `max_uncorrected_sibling_rel_error = 0.032966`!! That proves a lane-to-lane difference on `188865514#1` (which is a split-membership edge in `berlin_mitte_c01`!).
   - Inspect `188865514#1` on the real local Berlin network (`04_simulation_assets/sumo/berlin_mitte_best/berlin.net.xml` or `04_simulation_assets/sumo/berlin_mitte_corridors_100pct/berlin_mitte_c01/berlin_mitte_c01.net.xml` if present — check which Berlin nets exist locally!) and reproduce why `188865514#1`'s lanes disagree between `live` and `.lanes.xml` by `0.3%` when `co2_v2 = 3.7e-12`! (Check: lane change in the same step as entering/exiting `188865514#1`? Sub-ms exit on a lane-changed vehicle? Multi-lane internal via connection?)

## File Whitelist (EDIT ONLY THESE 2 FILES)
- `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py`
- `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`

**HARD ANTI-DRIFT BAN**:
- NEVER weaken ANY `0.002` threshold, `stop_error`, `uncorrected_split_error`, or `split_edge_self_rel_error_v2`.
- Keep `--precision 10` intact.
- Do NOT touch any file outside these 2 files.

## Verification
Run and report exact outputs of:
```powershell
pytest scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py -q
git -c safe.directory=E:/papers/Nature_Emissions -c core.fscache=false diff --stat
git -c safe.directory=E:/papers/Nature_Emissions -c core.fscache=false diff --check
```
