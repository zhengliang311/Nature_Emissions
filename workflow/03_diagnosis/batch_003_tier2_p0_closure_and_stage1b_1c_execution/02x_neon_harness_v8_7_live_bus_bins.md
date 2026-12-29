# Neon Surgical Harness Prompt — Fix `v8_7` Cordon Bus CO2 Accounting (`t50350` Bug)

## 1. Exact Root Cause Verified on Live Stage 3A Canary (`t50350`)
On the live 23,000-vehicle Berlin-Mitte Stage 3A F-canary (`t50350`, `c4d7fef`), SUMO completed cleanly (`0` collisions, `0` teleports, `within_0_2_percent=true`, `_audit_service` passed!), and `v8_7_stage3_matsim_and_bev.py` failed in `_cordon_bus_bins` with:
`{"status": "INTEGRITY_HOLD", "reason": "Bus lane measurements disagree with fixed_window service ledger"}`

Why `_cordon_bus_bins` (`laneData id="cordon_bus" vTypes=...`) failed:
1. In `v8_2_catchment_observer_and_runner.py` (`LiveLedger.step`, line 1471), `api.setEmissionClass(vid, emission)` under `fleet_profile="berlin_2022_official"` causes SUMO to clone each bus's `vType` from `<busType>` to `<busType>@<vid>`. Therefore SUMO's `laneData vTypes="<busType>"` filter fails to match the emission-overridden buses.
2. Even without `vType` cloning, SUMO `laneData` (`MSMeanData_Emissions`) omits sub-millisecond (`<0.001 s`) lane exits, off-road parking entries, and emergency-stop adjustments that `LiveLedger` accounts for in `service_ledger["bus_co2_kg"]`, making a `1e-6` XML-vs-live equality check impossible on real city networks.

## 2. Surgical Scope & File Whitelist
ONLY edit:
1. `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py`
2. `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`
3. `tests/stage11_v8_route_d/test_v8_7_matsim_and_bev.py`

ZERO other files may be modified.

## 3. Required Exact Implementation
1. In `v8_2_catchment_observer_and_runner.py`:
   - Add an optional keyword parameter `is_bus: bool = False` (default `False`) to `LiveLedger._record_movement(self, names, parts, rates, speed, *, is_bus=False)` (or positional-or-keyword `is_bus=False` for clean subclass override).
   - Pass `is_bus=(vid in self.buses)` at ALL THREE call sites of `self._record_movement(...)` in `LiveLedger`:
     (a) `step`, (b) `_finish_offroad_entries`, (c) `finish_trips`.
   - Do NOT alter any existing `v8_2` accounting math, schema, or output fields!
2. In `v8_7_stage3_matsim_and_bev.py`:
   - Track both `cordon_bus_bins_kg` (`[0.] * len(BINS)`) and `system_bus_bins_kg` (`[0.] * len(BINS)`) LIVE inside `TimedLedger` in `_live_bins(cfg)` by overriding `_record_movement(self, names, parts, rates, speed, is_bus=False)`:
     - Call `super()._record_movement(names, parts, rates, speed, is_bus=is_bus)`.
     - If `is_bus` and `"complete_clearance" in names`:
       for `lane, dt` in `parts`:
         `kg = rates[0] * dt * 1e-6`
         `system_bus_bins[self.bin_15m] += kg`
         if `lane in live.core or lane in live.ring`:
           `cordon_bus_bins[self.bin_15m] += kg`
     - Verify edge-case safety: what if `rates[0]` is added in `finish_trips` where `self.windows(t)` was called right before `_record_movement`? `TimedLedger.windows(t)` sets `self.bin_15m = int(t // 900)`, which matches `live.add` exactly. Also verify whether `TimedLedger` needs to exclude bus electricity if any electric bus ever occurred (currently `berlin_2022_official` buses are diesel with `0.0 kWh`, still guard if `cordon_bus_bins` vs `bins["co2_kg"]`: check `abs(sum(system_bus_bins[i] for i in indices) - run[name]["service_ledger"]["bus_co2_kg"]) <= 1e-6` for BOTH `fixed_window` (`PEAK`) and `complete_clearance` (`BINS`)!).
     - Subtract `cordon_bus_bins[i]` from `bins["co2_kg"][i]` with strict finite / non-negative checks (`0 <= mass` and `bins["co2_kg"][i] - mass >= -1e-6`), clamping tiny `-1e-12` rounding to `0.0`.
   - Remove the broken `cordon_bus` `laneData vTypes=...` XML element and `_cordon_bus_bins` XML parser from `run_micro` (keep `scaled_schedule` signature backward-compatible with optional `bus_types=None` if any test passes it!).
   - Keep `run_micro` return schema (`bins`, `bus_bins_kg`, `groups`, etc.) 100% identical!
3. In `tests/stage11_v8_route_d/test_v8_7_matsim_and_bev.py`:
   - Update any existing test targeting `_cordon_bus_bins` or `run_micro` if needed, AND add a focused test verifying that `run_micro` / `_live_bins` accurately separates `cordon_bus_bins_kg` from `bins["co2_kg"]` on a live SUMO/libsumo or realistic `TimedLedger` case WITH `fleet_profile="berlin_2022_official"` (where `api.setEmissionClass` overrides the bus `vType` to `bus@<vid>`) and matches `service_ledger["bus_co2_kg"]` to `<= 1e-6` across both `fixed_window` and `complete_clearance`, including cordon vs outside bus transitions and terminal arrival.

## 4. Verification Commands
Run:
```bash
pytest tests/stage11_v8_route_d/test_v8_7_matsim_and_bev.py tests/stage11_v8_route_d/test_v8_2_accounting.py
```
Report exact modified lines and test pass counts in English.
