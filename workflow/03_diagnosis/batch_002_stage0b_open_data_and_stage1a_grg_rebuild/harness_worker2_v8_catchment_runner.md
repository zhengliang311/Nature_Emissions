# Neon Surgical Harness Prompt — Stage 1A Worker 2: Frozen Directed-Lane Catchment, True Signal/Stop-Line Observer, Exact Accounting & Counterfactual Runner

You are Codex (`gpt-6.3-astra @ ultra`, `workspace-write`) implementing **Stage 1A Module 2** of Paper 1 V8 (*Nature Sustainability* — Route D) for `Nature_Emissions`. Reply strictly in English.

## 1. Strictly Allowed File Whitelist (Anti-Drift Ban)
You may ONLY create/edit the following files:
- `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py`
- `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`

**HARD PROHIBITIONS**:
- Do NOT modify ANY file in `scripts/stage10_v7_rebirth/`, `05_experiment_runs/`, `07_submission_package_paper1_ns_v7/`, or `workflow/`.
- Do NOT create/modify `v8_1_controllers_and_qualification.py` (owned by parallel Worker 1 — design clean duck-typed/protocol imports of `v8_1_controllers_and_qualification` with graceful standalone testability!).
- NEVER publish SUMO HBEFA4 `PMx_abs` as `pm25_g` — EVERY key MUST be named **`pm10_g`** with explicit metadata `"pm10_note": "SUMO HBEFA4 PMx_abs (PM10 exhaust + non-exhaust)"`!
- NEVER drop negative electricity values (regenerative braking) in live integration — live and XML electricity MUST BOTH accumulate **signed net battery kWh**!
- NEVER construct a corridor denominator from `ALL_SIGNALIZED` or include citywide `buffer_all` in local catchment metrics!

## 2. Read-Only Reference Context (Inspect First)
Inspect these files in the repo:
- `scripts/stage10_v7_rebirth/v7_2_complete_mfd_runner.py`
- `workflow/03_diagnosis/batch_001_v7_forensic_and_v8_ns_rebirth/02_codex_audit.md` (Wounds 1, 2 & 4: exact P0-3, P1-2 accounting, detector & MFD defects!)
- `02_execution_plan/PAPER1_V8_NS_MASTER_PLAN_AND_SLURM_PIPELINE_20261228.md` (Sections 4.1, 4.2, 5.1)

## 3. Exact Engineering Specification for `v8_2_catchment_observer_and_runner.py`

### A. Frozen Directed-Lane Physical Catchment Builder (`build_frozen_catchment`)
Implement `build_frozen_catchment(net_xml: Path, controlled_edges: set[str], cycle_s: float = 90.0, wave_speed_mps: float = 4.0, jam_spacing_m: float = 7.5) -> dict[str, Any]`:
1. Parses SUMO `.net.xml` once (edges, lanes, lane lengths/speeds, `connection` elements including `from`, `to`, `fromLane`, `toLane`, `via`, `tl`, `linkIndex`, and `tlLogic` phases including `minDur`/`maxDur`/`duration` and `param` tags like `max-gap`).
2. Builds the exact **frozen directed-lane physical catchment $\mathcal{C}_j$** around `controlled_edges`:
   - `core_edges` & `core_lanes`: all controlled approach edges/lanes.
   - `controlled_tls_ids`: all traffic lights regulating outgoing connections from `core_edges`.
   - `cross_street_edges` & `cross_street_lanes`: all competing/conflicting incoming approaches into `controlled_tls_ids` not in `core_edges`.
   - `internal_edges` & `internal_lanes`: all `:junction_*` internal & turning connector edges/lanes belonging to `controlled_tls_ids` junctions.
   - `upstream_edges_1c`, `upstream_edges_2c`, `upstream_edges_3c` (and matching lane sets): backward BFS on the directed edge graph starting from `core_edges` + `cross_street_edges`, traversing upstream through at least the first upstream signalized junction AND extending cumulative upstream distance $\ge k \cdot \text{cycle\_s} \cdot \text{wave\_speed\_mps}$ for $k \in \{1, 2, 3\}$! Record `truncated_boundary_2c: bool` if any branch hits a network boundary sink before reaching $2 \cdot \text{cycle\_s} \cdot w$.
   - `downstream_receiving_edges` & `downstream_receiving_lanes`: forward traversal from all outgoing connections of `controlled_tls_ids` through the next downstream signalized junction (or 1st downstream link if unsignalized).
   - `catchment_2c_edges` (primary frozen mask $\mathcal{C}_j$): exact union of `core_edges | cross_street_edges | internal_edges | upstream_edges_2c | downstream_receiving_edges` (plus sensitivity masks `catchment_1c_edges` and `catchment_3c_edges`).
   - **Per-lane physical topology table** (`lane_storage_slots`, `movement_map[from_lane, tl_id, link_index] -> {to_lane, via_lane, receiving_cap_veh, upstream_cap_veh}`) so `GRG` and R2 $\Pi_1\text{–}\Pi_4$ use 100% consistent lane-specific capacities $K_u = \max(1, \lfloor L_u / \text{jam\_spacing\_m} \rfloor)$ and $K_d = \max(1, \lfloor L_d / \text{jam\_spacing\_m} \rfloor)$!
   - Deterministic `catchment_sha256` over sorted edge/lane sets so baseline and every treatment arm verify identical mask identity (`assert mask_sha_trt == mask_sha_base`).

### B. True Event-Based Signal, Detector & Stop-Line Observer (`TrueSignalDischargeObserver`)
Replace V7's duration/disappearance proxy with an event-based observer:
1. **Exact Stop-Line Crossing Events**: Track each vehicle's `(prev_lane, prev_pos, prev_speed)` across steps; when a vehicle transitions from an approach lane `l in core_lanes | cross_street_lanes` onto a junction internal connector (`:` lane) or downstream receiving lane, record an exact stop-line crossing timestamp (linearly interpolated within `sim_dt` using remaining distance and speed), `movement_id`, `signal_state_at_crossing`, and whether the vehicle was previously queued (`speed < 0.5 m/s` for $\ge 2.0\text{ s}$).
2. **Exact Phase Transition & Detector Attribution**:
   - Track exact per-TLS, per-phase start/end timestamps, actual duration, `minDur`, `maxDur`, and per-movement discharged vehicle count $Q_x$ (strictly from recorded stop-line crossings, NOT vehicle disappearances!).
   - Inspect live `traci.inductionloop.getIDList()` if detectors exist in the SUMO scenario (`detector_source = "native_inductloop"`), logging `getTimeSinceDetection(det_id)` and `getLastStepOccupancy(det_id)` at phase termination; if the scenario uses SUMO internal actuated detectors without exposed `e1Detector` IDs, evaluate virtual detector zones at SUMO's standard upstream position (`detector_source = "tls_virtual_zone"`) and tag the source explicitly in output JSON!
   - Classify phase termination cleanly: `STATIC_SWITCH` (if static TLS), `MIN_OUT` (`dur <= minDur + 0.5`), `MAX_OUT` (`dur >= maxDur - 0.5`), `GAP_OUT` (`minDur + 0.5 < dur < maxDur - 0.5`).
   - Optional compact per-crossing/per-phase event trace export (`--export-event-trace`) for Stage 1C / Fig. 2 causal ordering!

### C. Exact Clearance-Inclusive, Multi-Stratum Emissions, MFD & Service Accountant
1. **Clearance-Inclusive Simulation**:
   - Accept `--warmup-s`, `--scoring-start-s`, `--scoring-end-s`, and `--clearance-end-s` (default `scoring_end_s + 1800` or until `minExpectedNumber == 0`, whichever comes first!).
   - Report BOTH:
     - `fixed_window`: emissions & traffic strictly inside `[scoring_start_s, scoring_end_s)` (with advisory active strictly inside `[advisory_start_s, advisory_end_s)` — default IDENTICAL to `[scoring_start_s, scoring_end_s)`!), AND
     - `complete_clearance`: emissions & completed trips through `[scoring_start_s, clearance_actual_end_s]` ($\Delta E_{\mathrm{complete}}$), plus explicit `unfinished_running_end`, `uninserted_waiting_end`, and `completed_demand_ratio = arrived / max(loaded, 1)`.
2. **4-Zone Frozen Spatial Decomposition** (computed identically from XML `edgedata` with `withInternal="true"` AND 0.5-s live vehicle integration):
   - `core` (`core_edges` + `internal_edges` serving `core_edges`),
   - `catchment_ring` (`catchment_2c_edges \ core`),
   - `catchment_total` (`core + catchment_ring` = exact $\mathcal{C}_j$, plus sensitivity totals for `catchment_1c` and `catchment_3c`),
   - `outside` (all remaining network edges),
   - `system_total` (`catchment_total + outside`).
3. **Exact Pollutant & Signed Electricity Accounting**:
   - `co2_kg`, `nox_g`, **`pm10_g`** (NEVER `pm25_g`!), `co_g`, and **`net_elec_kwh`** (accumulating signed `getElectricityConsumption()` including negative regenerative braking values in BOTH live integration and XML `electricity_abs`, plus separate `gross_elec_kwh` and `regen_elec_kwh`!).
   - Verify `abs(live_co2 - xml_co2) / max(xml_co2, 1e-6)` and `abs(live_net_kwh - xml_net_kwh) / max(abs(xml_net_kwh), 1e-6)` and record both reconciliation errors explicitly.
4. **Validated 30-s MFD & Service/Anomaly Ledger**:
   - Validate every 30-s MFD bin: assert finite, `N_running >= 0`, `P_veh_km_h >= 0` (filtering any malformed SUMO teleport/negative-speed edge case into an explicit `mfd_anomalies_count` instead of polluting `P_veh_km_h` with `-966M`!).
   - Record exact per-arm `loaded`, `inserted`, `arrived`, `running_end`, `waiting_end`, `completed_demand_ratio`, `total_travel_time_s`, `collisions_total`, `teleports_total`, `bus_co2_kg`, `bus_delay_s`, and controller `advisory_telemetry` (eligible vehicle-steps, commanded steps, abstentions per guard).

### D. Stage 1C Causal Counterfactual Hooks
Build clean, lightweight hooks directly into `run_v8_simulation`:
1. **`--record-tls-trace <path.json.gz>` / `--replay-tls-trace <path.json.gz>`**: On `no_eco`, record `{step_idx: {tl_id: ryg_state}}` for `controlled_tls_ids`; on treatment replay, enforce those exact `ryg_state` strings at every step (`traci.trafficlight.setRedYellowGreenState`) to create an exact untreated-signal counterfactual!
2. **`--virtual-downstream-reservoir`**: Diagnostic counterfactual that prevents downstream receiving-link spillback from blocking `controlled_tls_ids` exits (by accelerating/removing stalled spillback downstream beyond the first receiving junction exit ONLY in this explicitly tagged diagnostic mode, clearly marked `"counterfactual_mode": "virtual_downstream_reservoir"` in output JSON).
3. **`--single-cycle-intervention <spec.json>`**: Supports 4 targeted Stage 1C replays: `inject_single_cycle` (enable advisory only during `[t0, t1)`), `remove_single_cycle` (suppress advisory only during `[t0, t1)`), `restore_detector_call` (extend specified TLS phase during `[t0, t1)`), and `restore_discharge_slot` (override speed to native free-flow for specified movement during `[t0, t1)`).

## 4. Exact Verification Tests Required (`tests/test_v8_2_accounting.py`)
Write thorough `pytest` tests (using synthetic mini `.net.xml` + pure Python mocks, plus live SUMO check if `sumo`/`libsumo` is present) verifying:
1. `build_frozen_catchment` on a multi-intersection synthetic `.net.xml`: verifies exact `core`, `cross_street`, `internal`, `upstream_1c/2c/3c` (with truncation flag), `downstream_receiving`, `lane_storage_slots`, and deterministic `catchment_sha256` invariance.
2. Exact additive spatial conservation: `core + catchment_ring == catchment_total` and `catchment_total + outside == system_total` to machine precision.
3. **Signed regenerative electricity reconciliation**: mock steps with both positive motoring (`+12.0 Wh/s`) and negative regen (`-4.5 Wh/s`) -> verifies `net_elec_kwh`, `gross_elec_kwh`, `regen_elec_kwh`, and XML-vs-live match `< 1e-6`!
4. **PM10 schema contract**: asserts `"pm10_g"` exists and `"pm25_g"` does NOT exist anywhere in output dicts.
5. **MFD finiteness & non-negativity guard**: injects a negative/NaN vehicle speed outlier -> verifies MFD bin remains finite/non-negative and increments `mfd_anomalies_count`.
6. **True stop-line crossing & termination classifier**: tests exact sub-step crossing interpolation, queued vs free-flow tagging, and `STATIC_SWITCH` / `MIN_OUT` / `GAP_OUT` / `MAX_OUT` classification.
7. **TLS trace record/replay & single-cycle intervention window gating**: tests exact state-string replay lookup and time-window gating for all 4 Stage 1C intervention types.

Run `pytest -v scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py` before finishing and report exact pass counts, line counts, and any findings!
