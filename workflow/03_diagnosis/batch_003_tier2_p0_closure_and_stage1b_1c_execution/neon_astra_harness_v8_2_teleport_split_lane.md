# Neon Surgical Harness — Fix Eclipse SUMO 1.25.0 Teleport-Reinsertion Split-Edge Accounting in `v8_2`

## Role & Strict Objective
You are Codex (`gpt-6.3-astra`, effort `ultra`) executing a surgical accounting-reconciliation fix inside `E:\papers\Nature_Emissions`.
Communicate and write all code/comments/reports strictly in **English**.

## Exact Forensic Observation (1 of 730 Munich-24 Stage 2C Runs)
Across `730` Munich-24 Stage 2C runs (`120` baselines + `610` treatments, all on commit `eaf9d06`) and `253+` Bologna-12 runs (`0` fails), **729/730 Munich runs PASS `within_0_2_percent_v2 = True`**.

The **sole** failing run is `munich_c19_grg_v8_seed2003` (`controlled_edges = ['4000324#0']`), with these exact reconciliation numbers:
- `service_ledger`: `cohort_due_count = 35155`, `cohort_arrived = 35155`, `collisions_total = 1`, `teleports_total = 1`, `teleported_vehicle_ticks = 1`, `incomplete_teleported_vehicles = 0`.
- Exact SUMO 1.25.0 warnings:
  - `Warning: Teleporting vehicle '27300_7022'; collision with vehicle '27300_7970', lane='-292948255#0_0', gap=-0.0044122340, time=28162.000, stage=move.`
  - `Warning: Vehicle '27300_7022' ends teleporting on edge '149782118#0', time=28162.000.`
  - Note: `-292948255#0` (2 lanes, 38.81 m) feeds directly into junction `cluster283540984_...` whose outgoing edge is `149782118#0` (2 lanes: `149782118#0_0`, `149782118#0_1`, length 227.37 m).
- Exact reconciliation fields on `munich_c19_grg_v8_seed2003`:
  - `tripinfo_conservation`: `45867/45867` checked, `n_vehicles_failed = 0`, `relative_error.co2_kg = 7.62e-11`, `max_vehicle_rel_error = 1.19e-6`, `within_0_2_percent = True`.
  - `co2_rel_error_v2 = 2.59e-14`, `net_elec_rel_error_v2 = 1.22e-13`.
  - `zone_self_rel_error_v2`: `core = 2.58e-15`, `catchment_ring = 1.57e-14`, `outside = 2.65e-14`, `catchment_total = 1.55e-14`.
  - `lane_grouped_edge_rel_error_v2` (comparing `live_edges` vs `xml_edges`, i.e., SUMO `edgeData` XML): `co2_kg = 1.81e-13`, `nox_g = 3.64e-13`, `pm10_g = 1.10e-13`, `co_g = 1.30e-13`, `net_elec_kwh = 4.39e-13`!
  - `split_lane_rel_error_v2` (global L1 across split lanes): `co2_kg = 4.86e-06`, `nox_g = 7.89e-06`.
  - **SOLE FAILURE**:
    - `worst_split_edges_v2 = [{"edge": "149782118#0", "max_rel_error": 0.00365969, "relative_error": {"co2_kg": 0.00240915, "nox_g": 0.00365969, "pm10_g": 0.00184740, "co_g": 0.00083495, "net_elec_kwh": 1.17e-13}}]`
    - `emergency_stop_meandata_audit`: `vehicles = 0, ticks = 0, lanes = 0`, `max_corrected_rel_error = 0.00332807`, `max_uncorrected_sibling_rel_error = 0.00408130`
    - `submillisecond_lane_exits`: `{'co2_kg': 0.0014758, 'nox_g': 0.0013311, 'pm10_g': 0.0001596, 'co_g': 0.0051257, 'net_elec_kwh': 2.28e-05}`
    - `zero_time_lane_entries`: `None`
- Note: `munich_c19` has 1 controlled edge (`4000324#0`); `149782118#0` is a 2-lane split edge (some lanes in `catchment_ring` and some in `outside` or split across zones; wait — notice `zone_self_rel_error_v2` is `1.5e-14` for BOTH `catchment_ring` and `outside`! That means BOTH lanes `149782118#0_0` and `149782118#0_1` are either in the same zone OR one lane gained exact mass the other lost, while `live_edges['149782118#0'] == xml_edges['149782118#0']` to `1.81e-13`!).

## Diagnostic Hypothesis to Verify with a Minimal Live SUMO 1.25.0 Reproduction
Investigate WHY `live_edges["149782118#0"] == xml_edges["149782118#0"]` to `1.81e-13` AND `tripinfo_conservation == 7.62e-11` AND `zone_self_rel_error_v2 == 1.55e-14`, YET `live_split_lanes` vs `xml_split_lanes` differs between sibling lanes `149782118#0_0` and `149782118#0_1` by `0.24% CO2 / 0.37% NOx` right on the exact edge `149782118#0` where vehicle `27300_7022` ended a same-step collision teleport (`t = 28162.000`)!
Specifically check Eclipse SUMO 1.25.0's `MSMeanData` + `v8_2` behavior for:
1. A vehicle that collides and teleports (`starting` AND `ending` in the same step, or across steps) onto a multi-lane split edge (`149782118#0`), then moves and/or changes lanes on that edge.
2. Whether `MSMeanData` (`laneData` vs `edgeData`) drops/transfers a lane reminder on `NOTIFICATION_TELEPORT_ARRIVED` or whether `v8_2` attributes a post-teleport movement / lateral lane-change / submillisecond exit to the wrong sibling lane (or leaves stale `previous` / `planned_links` / `missing_reminder` across `vid in reinserted`!).
3. Look carefully at `v8_2` lines 1534–1560:
   - When `vid in reinserted`: line 1538 does `continue`, **before** updating `self.previous`? No, check where `self.previous[vid]` is updated at the bottom of `step()`, and check `self.previous[vid].missing_reminder`, `self.transitions`, `self.planned_links`, and what SUMO 1.25.0 `laneData` vs `edgeData` actually writes when a vehicle ends teleporting onto a 2-lane edge and then accelerates/lane-changes!
   - Also check why `max_corrected_rel_error = 0.003328` AND `max_uncorrected_sibling_rel_error = 0.004081` were BOTH nonzero even though `emergency_stop_meandata_audit.vehicles == 0`! Remember `short_exit_drop` (`submillisecond_lane_exits`) added `affected_lanes` on `149782118#0` (or another split edge) — check whether a vehicle changed lanes on `149782118#0` (`_segments` vs SUMO `laneData`) OR whether the teleport-reinsertion happened on `149782118#0_0` while a sibling lane `149782118#0_1` had a `short_exit_drop`!

## Hard Constraints & File Whitelist
1. **File whitelist (ONLY edit these two files)**:
   - `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py`
   - `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`
2. **Forbidden actions (anti-drift & scientific integrity)**:
   - NEVER weaken or relax the `0.002` (`0.2%`) reconciliation threshold on any V2 metric (`co2_rel_error_v2`, `net_elec_rel_error_v2`, `zone_self_rel_error_v2`, `split_edge_self_rel_error_v2`, `max_corrected_rel_error`, `max_uncorrected_sibling_rel_error`, `tripinfo_conservation`).
   - NEVER suppress, hide, or alter `collisions_total`, `teleports_total`, `teleported_vehicle_ticks`, or traffic physics/SUMO CLI flags.
   - NEVER fit a correction to the observed XML discrepancy (every adjustment, if XML-side, must derive purely from exact deterministic physical/SUMO-C++ state observed live during the step, exactly like `short_exit_drop` and `zero_entry_drop`, OR fix `v8_2`'s own live lane attribution if `v8_2` misattributed a sibling lane!).
   - NEVER change `catchment_sha256` or `ACCOUNTING_VERSION` semantics.
   - Keep `v8_2` strictly Python 3.10+ compatible (HPC runs Python 3.10).

## Verification Requirements
1. Reproduce the exact Eclipse SUMO 1.25.0 behavior locally with a minimal multi-lane split-edge fixture (using local SUMO / `libsumo` / `sumo`) proving the exact root cause BEFORE patching.
2. Implement the minimal, physically exact fix in `v8_2_catchment_observer_and_runner.py`.
3. Add targeted regression test(s) in `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py` covering the exact mechanism (asserting both live-vs-XML edge AND split-lane errors `<= 1e-6`, `within_0_2_percent_v2 is True`, and `collisions_total`/`teleports_total` faithfully preserved).
4. Run:
   - `pytest -q scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`
   - `python -c "import ast; ast.parse(open('scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py', encoding='utf-8').read(), feature_version=(3, 10))"`
5. Return a concise English forensic report: exact root cause verified against SUMO 1.25.0, exact diff summary, and pytest pass count.
