# Neon Surgical Harness Prompt — Gate Cross-Edge Emergency-Stop Audit Strictly on `warnings.log` + Use `gross+regen` Electricity Denominator in `ACCOUNTING_V2`

## Exact Empirical Diagnosis from 195-Run Live Berlin Slurm Phase 1A (`df2a2ef`)
Across 194 completed real Berlin corridor simulations (~4,000,000 vehicles):
- **194 / 194 (`100.0%`) PASS `tripinfo_conservation`** (`n_vehicles_failed = 0`, `max_vehicle_rel_error <= 5e-7`).
- **194 / 194 (`100.0%`) PASS `co2_rel_error_v2 <= 9e-7`**, **`zone_self_rel_error_v2 <= 4.1e-6`**, and **`cohort_conservation_ok = True`**.
- **181 / 194 (`93.3%`) PASS `within_0_2_percent_v2 == True`** (including `berlin_sat_c04 / grg_v8 / seed 1005` AND `15 / 15` `berlin_sat_c03`!).

The ONLY 13 remaining `within_0_2_percent_v2 == False` runs fall into **two exact root causes** already visible in `v8_2_catchment_observer_and_runner.py`:

### Root Cause A (7 / 13 runs — ALL on `29277836#1` in `berlin_sat_c04`)
In `LiveLedger.step` + `_finish_stop_entries`:
- `self.lateral_stops` (lines 1586–1591) properly gates on SUMO's authoritative `warnings.log` (`offset = offsets.get((vid, lane, t))`).
- **BUG**: Cross-edge `self.estop_meandata_active` / `_audit_stop` does **NOT** gate on `warnings.log`! It eagerly dumps every zero-speed tick into `self.estop_xml_drop` whenever `(previous.speed - speed) / self.dt > 4.5`.
  1. **False positives (`6` runs: `grg_v8 1001/1002`, `no_eco 1002`, `pure_red_v8 1002/1003/1004`)**: Normal hard braking (`> 4.5 m/s²`) at the end of `29277836#1` without a SUMO emergency-stop warning did NOT cause SUMO `MSMeanData_Emissions` to drop ticks — yet `estop_meandata_active` added 5–16 phantom ticks to `xml`, creating `max_corrected_rel_error = 0.011..0.355` (while `max_uncorrected_sibling_rel_error <= 0.00038`)!
  2. **False negative (`1` run: `no_eco 1004`)**: A real SUMO emergency stop on `29277836#1` had `(previous.speed - 0) / 0.5 <= 4.5` (or occurred without a cross-edge lane change / with `pos` slightly inside the lane), so `vehicles == 0` missed it and left `worst = ('29277836#1', 0.02135)`!

**Required Fix A (`v8_2_catchment_observer_and_runner.py`)**:
- Do **NOT** eagerly write into `self.estop_xml_drop` or `self.estop_audit` during `LiveLedger.step()` before reading `warnings.log`!
- Instead, during `LiveLedger.step()`:
  - Track every vehicle currently stopped (`speed == 0.0` and not parked) on any lane (whether entered cross-edge, laterally, or stayed on the same lane!) in a lightweight per-vehicle candidate stay buffer storing `(entry_t, lane, upstream_lane, entry_distance, entry_speed_without_traci, entry_accel, entry_slope, entry_parts, entry_rates, stayed_ticks=[(t, parts, rates), ...])` (clearing as soon as the vehicle moves `speed > 0`, changes lane, arrives, or is removed; only record stays where the vehicle is near the stop-line / lane end OR has entered a short lane `< 5 m`, or simply any zero-speed stop at `lane_len - pos <= 1.0 or pos <= 0.05` so memory overhead is tiny!).
  - Inside `_finish_stop_entries(tmp)`, parse ALL `performs emergency stop at the end of lane '<lane>'` warnings from `warnings.log` (also check SUMO's exact warning regex — does SUMO ever print `performs emergency stop at the end of lane` without `offset=...` or with `pos=...`? Handle all SUMO 1.25.0 emergency-stop warning formats cleanly!).
  - Apply `estop_xml_drop` and `estop_entry_delta` **STRICTLY AND ONLY** to candidate stays whose `(vid, lane, entry_t)` matches an actual emergency-stop warning in `warnings.log`!
  - Verify in local `libsumo 1.25.0` tests:
    1. A vehicle that brakes hard (`> 4.5 m/s²`) to a stop on a `0.73 m` lane **WITHOUT** emitting a SUMO emergency-stop warning produces `estop_audit["vehicles"] == 0` and `within_0_2_percent_v2 == True` (NO false-positive 34% overshoot!).
    2. A vehicle that triggers a real SUMO emergency-stop warning on a `0.73 m` lane (both high-speed `> 4.5 m/s²` AND lower-speed `<= 4.5 m/s²` if reproducible, plus cross-edge and lateral `209055`) IS caught via `warnings.log`, producing `within_0_2_percent_v2 == True`, `max_corrected_rel_error <= 0.002`, and `max_uncorrected_sibling_rel_error <= 0.002`!
    3. Notice: because the correction is gated strictly on `warnings.log` + live kinematics + `emissionsDrivingCycle` (ZERO peeking at `edgeData`/`laneData` XML!), `V1` stays completely raw and the uncorrected sibling-lane fraud counterexample STILL rejects at `2.0`!

### Root Cause B (5 / 13 runs — Near-Zero Signed Net Electricity Denominator on Quiet Internal/Braking Edges)
In `_errors(..., v2=True)` (`v8_2_catchment_observer_and_runner.py` around line 760):
- Currently: `scale = max(1e-4 if i == 4 else 1e-3, sum(abs(y[i]) for _, y in rows))` — uses signed net electricity `|y[4]|`, so when an EV brakes (`-20 Wh` regen) and accelerates (`+20.1 Wh` traction) on a quiet internal junction connector (`:1840309869_0`, `:5313339453_0`, `302416095#0`, `:26904552_2`), `|y_net|` approaches `0` and turns a `0.001 Wh` rounding difference into `0.21%–1.00%` error (even when `co2_kg` error is `1e-16` to `5e-5`!).
- **Required Fix B (`v8_2_catchment_observer_and_runner.py`)**:
  - In `_errors(..., v2=True)` ONLY (keep `v2=False` / `V1` 100% untouched!), for `i == 4` (`net_elec_kwh`) on split edges (`split_edge_self_rel_error_v2`) AND in `zone_self_rel_error_v2` AND in `reconcile()`'s `stop_error`/`uncorrected_split_error`:
    use the gross energy flow denominator when `gross + regen` (`x[5] + x[6]`) is present in `live_split_lanes` (which `SpatialAccountant` ALREADY stores at indices `5` and `6`!!):
    `scale = max(1e-4, sum(abs(y[4]) for _, y in rows), sum(x[5] + x[6] for x, _ in rows if len(x) >= 7))`
    (and for `zone_self_rel_error_v2["net_elec_kwh"]`, `max(floor, abs(y), live[zone]["gross_elec_kwh"] + live[zone]["regen_elec_kwh"])`).
  - Keep signed-net numerator `|x[4] - y[4]|` completely strict! Verify that a wrong-lane electric transfer counterexample where 100% of an EV's energy is put on the wrong lane STILL fails `> 0.002` (in fact fails at `~2.0`!).

### Root Cause C (Check the 1/13 internal-edge `co_g = 0.00264` case on `:5313339453_0`)
- Check `sat_c01/grg_v8/1002`: on `:5313339453_0`, `co2 = 0.000313`, `nox = 0.000046`, `pm10 = 0.000288`, `elec = 3.1e-11`, `co_g = 0.00264`.
- Per ChatGPT Web `6.3 Astra Pro`'s Step 4 hybrid precision criterion (`03_web_pro_round2_review.md` §3.3 Step 4: `L_ef <= 0.002 * M_ef + eps_f`), verify whether a tiny physics-derived single-step discretization floor `eps_f` (in native mg/Wh units — strictly `<= 0.5 s` of a single petrol car's step-boundary rounding on an internal junction connector, e.g. ONLY when `edge.startswith(":")` or with `eps_f` strictly tiny enough that `1.0`-unit synthetic wrong-lane counterexamples STILL fail at `2.0`!) should be included, OR check why `co_g` differed on a `:` internal edge when `co2` was `0.03%` (hint: `HBEFA4` CO spikes nonlinearly during brief acceleration on a 1-step crossing of an internal edge when `v_end` vs `v_mean` differs!).
- IMPORTANT: If you add a hybrid precision term `eps_f` for `V2` internal edges (`:`), keep it strictly tiny and physically justified (single-vehicle `0.5 s` boundary rounding, NEVER fitted to production!), document the exact physical derivation in a code comment, AND add a regression test proving a genuine wrong-lane transfer on an internal edge STILL FAILS `within_0_2_percent_v2 == False`!

## Strict File Whitelist (DO NOT touch any other file!)
1. `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py`
2. `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`

## Verification Requirements
- Strict Python 3.10 syntax (`ast.parse(..., feature_version=(3, 10))`).
- Run `pytest -q scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py scripts/stage11_v8_route_d/tests/test_v8_3_tournament.py` and verify 100% PASS!
- Reply concisely in English with exact line citations and test results.
