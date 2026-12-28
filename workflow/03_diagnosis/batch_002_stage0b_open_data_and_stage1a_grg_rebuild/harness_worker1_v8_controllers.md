# Neon Surgical Harness Prompt — Stage 1A Worker 1: V8 Route D Controllers (`GRG`, Corrected Originals, Withholding, `DI-Eco v4`) & Deterministic Qualification

You are Codex (`gpt-6.3-astra @ ultra`, `workspace-write`) implementing **Stage 1A Module 1** of Paper 1 V8 (*Nature Sustainability* — Route D) for `Nature_Emissions`. Reply strictly in English.

## 1. Strictly Allowed File Whitelist (Anti-Drift Ban)
You may ONLY create/edit the following files:
- `scripts/stage11_v8_route_d/__init__.py`
- `scripts/stage11_v8_route_d/v8_1_controllers_and_qualification.py`
- `scripts/stage11_v8_route_d/tests/test_v8_1_controllers.py`

**HARD PROHIBITIONS**:
- Do NOT modify ANY file in `scripts/stage10_v7_rebirth/`, `05_experiment_runs/`, `07_submission_package_paper1_ns_v7/`, or `workflow/`.
- Do NOT claim physical invariance theorems in comments/docstrings; measure actual command & discharge behavior.
- Do NOT include silent fallbacks that execute unguarded speed commands when sensing/signal/solver state is missing or failed — ALWAYS abstain explicitly (`return None`) and increment the corresponding abstention counter.

## 2. Read-Only Reference Context (Inspect First)
Inspect these files in the repo to align conventions and preserve exact historical comparators:
- `scripts/stage10_v7_rebirth/v7_1_controllers_and_isolated_gate.py`
- `workflow/03_diagnosis/batch_001_v7_forensic_and_v8_ns_rebirth/02_codex_audit.md` (Wound 1: exact P0-1 defects you MUST eliminate!)
- `02_execution_plan/PAPER1_V8_NS_MASTER_PLAN_AND_SLURM_PIPELINE_20261228.md` (Section 4.3: exact GRG equations & 18-arm development tournament!)

## 3. Exact Engineering Specification for `v8_1_controllers_and_qualification.py`

### A. Clean Physical State Schema (`ApproachState` dataclass)
Define a pure, simulator-agnostic `ApproachState` (so 100% of controller logic is deterministically unit-testable without SUMO AND cleanly populated by `v8_2_catchment_observer_and_runner.py` in live libsumo/traci):
- `veh_id: str`, `now_s: float`, `sim_dt: float`
- `speed_mps: float`, `speed_limit_mps: float`, `dist_to_stopline_m: float`
- `lane_id: str`, `edge_id: str`, `movement_id: str`, `tl_id: str`, `tl_link_index: int`
- `signal_state: str` (single SUMO char: `'r'`, `'y'`, `'g'`, `'G'`, `'s'`, `'u'`, `'o'`, `'O'`)
- `is_actuated: bool`
- **Movement-specific phase timing** (NEVER raw `getNextSwitch` conflated with green onset!):
  - Provide a pure helper `compute_movement_phase_windows(program_phases, current_phase_idx, phase_elapsed_s, tl_link_index, is_actuated)` returning `MovementTiming(signal_state, earliest_green_s, latest_green_s, earliest_red_s, latest_red_s, cycle_s, timing_valid)`:
    - Traverses the ACTUAL TLS phase ring for `tl_link_index`!
    - For static programs: `earliest_green_s == latest_green_s` (exact time until first phase where `state[tl_link_index] in ('g', 'G')`).
    - For actuated programs: uses phase `minDur` along intervening phases for `earliest_green_s` ($T_m^-$) and `maxDur` (or `duration` if fixed) for `latest_green_s` ($T_m^+$).
    - Explicitly marks `timing_valid=False` if no green phase exists for `tl_link_index` or metadata is malformed.
- **Lane-specific & receiving-lane physical state** (NEVER pooled across unrelated lanes!):
  - `queue_veh_ahead_same_lane: int` ($n_m$: stopped/queued vehicles ahead in the EXACT same lane/movement)
  - `upstream_lane_occ_veh: int`, `upstream_lane_cap_veh: int` (usable jam-storage slots $K_u$ on current approach lane)
  - `receiving_lane_occ_veh: int`, `receiving_lane_cap_veh: int` (usable jam-storage slots $K_d$ on the vehicle's actual downstream receiving lane for `movement_id`; `None` if unavailable -> triggers storage abstention!)
  - `forecast_upstream_peak_veh: int | None`, `forecast_receiving_peak_veh: int | None` (optional lookahead; if `None`, compute conservative 1-cycle forecast from `upstream_lane_occ_veh + 1` and `receiving_lane_occ_veh + 1`)
  - `leader_gap_m: float | None`, `leader_speed_mps: float | None`
  - `detector_max_gap_s: float | None` ($\tau_{\mathrm{gap},m}$), `detector_time_since_last_veh_s: float | None`, `predicted_det_headway_native_s: float | None`, `predicted_det_headway_advised_s: float | None`
  - `startup_lost_time_s: float = 2.0` ($\ell_m$), `sat_headway_s: float = 2.0` ($h_m$), `cmd_latency_s: float = 0.0`, `headway_uncertainty_s: float = 0.25` ($u_h$)

### B. Primary V8 Candidate — Guarded Red Gliding (`grg_v8`)
Implement `compute_grg_command(state, b_c=1.5, enable_discharge_guard=True, enable_storage_guard=True, enable_detector_guard=True, telemetry=None)` with:
1. Target arrival time & target speed:
   $$T_i = T_m^- + \ell_m + n_m h_m, \qquad v_i^* = \frac{d}{T_i}.$$
2. Advisory command law (STRICTLY non-accelerating: $v_i^{\mathrm{cmd}} \le v$ ALWAYS!):
   - Only active when ALL 4 conjunctive guards pass ($\mathcal{G}_i = 1$) AND $0 < v_i^* < v$ (strict deceleration only; if $v_i^* \ge v$ or $v_i^* \le 0$, return `None` — native car-following!).
   - Command: $v_i^{\mathrm{cmd}} = \min\{v,\, v_{\lim},\, \max(v_i^*,\, v - b_c \Delta t)\}$.
   - Safety floor: if $v_i^{\mathrm{cmd}} < 1.5\text{ m/s}$ and $d > 15.0\text{ m}$ (unrealistic creeping), or leader gap `< 8.0 m`, abstain (`None`).
3. **Four Conjunctive Guards** (each increments explicit abstention counters in `telemetry`):
   - **Signal Guard**: `timing_valid` must be `True`; `signal_state` MUST be unambiguous solid red (`'r'` or `'R'` — NEVER `'y'`, `'Y'`, `'g'`, `'G'`); remaining earliest green after command latency MUST satisfy $T_m^- - \tau_{\mathrm{lat}} > \Delta t$ (so a delayed command can NEVER survive into green onset!).
   - **Discharge Guard**: Simulate/evaluate a simple lane-level kinematic forecast comparing native arrival vs advised arrival through the upcoming green window; abstain if the advised vehicle (or its follower) arrives strictly later than the native green clearance slot or causes arrival after $T_m^- + \ell_m + n_m h_m + 0.5\,\text{s}$ when native would clear earlier.
   - **Storage Guard**: Require BOTH `upstream_lane_cap_veh` and `receiving_lane_cap_veh` to be valid (`>= 2`), AND require BOTH `forecast_upstream_peak_veh <= upstream_lane_cap_veh - 1` AND `forecast_receiving_peak_veh <= receiving_lane_cap_veh - 1` (at least 1 physical vehicle slot of free storage slack in both approach lane and downstream receiving lane!).
   - **Multi-Detector Guard**: On actuated movements (`is_actuated` and `detector_max_gap_s is not None`), if the native counterfactual preserves detector extension (`predicted_det_headway_native_s <= detector_max_gap_s`), require `predicted_det_headway_advised_s + headway_uncertainty_s <= detector_max_gap_s`; otherwise abstain!

### C. Full 18-Arm Development Tournament Registry (`V8_STRATEGIES`)
Implement unified dispatcher `V8ControllerSuite` managing per-vehicle state, pending latency queues, **immediate command clearing whenever phase/lane/movement/controlled-membership changes OR controlled set becomes empty**, and all **18 arms**:
1. `no_eco` (uncontrolled baseline)
2–5. **Timing-corrected 4 literature originals**: `glosa_std_v8` (Katsaros 2011), `glidepath_ead_v8` (Altan 2017 raised-cosine), `queue_ead_v8` (Yang/Rakha 2017 queue-aware), `eco_mpc_v8` (Kamal 2013 nonlinear SLSQP with explicit solver-status check: abstain on `!res.success` or NaN!). ALL 4 use exact movement-specific `compute_movement_phase_windows` and separate yellow from red cleanly.
6–9. **Historical V7 DI comparators** (`glosa_di_v7`, `glidepath_di_v7`, `queue_di_v7`, `eco_mpc_di_v7`) delegating cleanly to imported V7 logic from `v7_1_controllers_and_isolated_gate` (read-only import, zero mutation!).
10. **Frozen legacy Pure-Red** (`pure_red_v7`) matching historical V7 `eco_2ch_pure_red`.
11. **Corrected plain red-only** (`pure_red_v8`): solid-red only, movement-specific $T_m^-$, strict non-acceleration $v_i^{\mathrm{cmd}} \le v$, immediate phase/lane clearing, NO storage/discharge/detector guards.
12. **Corrected red-only + storage guard** (`pure_red_storage_v8`): `grg_v8` with `enable_storage_guard=True, enable_discharge_guard=False, enable_detector_guard=False`.
13. **Primary candidate: `grg_v8`** (all 4 guards active, default $b_c = 1.5\text{ m/s}^2$; also allow configuring `b_c` for 1.0/2.0 sensitivity).
14. **Matched-Frequency Random Withholding** (`grg_withholding_v8`): applies `pure_red_v8` randomly with deterministic Bernoulli gate seeded by `sha256(f"{seed}:{veh_id}:{step_idx}")` matching `grg_v8`'s empirical advisory probability (`withhold_keep_prob`, default `0.5` or passed explicitly from measured `grg_v8` rate!).
15–18. **Storage- & movement-aware `DI-Eco v4` challengers** (`glosa_di_v8`, `glidepath_di_v8`, `queue_di_v8`, `eco_mpc_di_v8`): wraps the 4 timing-corrected originals with strict non-acceleration-into-red (`v_cmd <= v` on red!), active `detector_max_gap_s` guard, lane-specific queue & upstream/receiving storage guard, and immediate phase-change clearing.

### D. Qualification Suite CLI (`--run-qualification`)
Include a fast, clean CLI in `v8_1_controllers_and_qualification.py` that can run:
- Deterministic unit-gate check (`--check-deterministic`), AND
- Full 648-case isolated/platoon SUMO qualification (`18 arms × 18 signal offsets × 2 modes [static, actuated]`, `--run-qualification --out-json <path>`, using `libsumo` with fallback to `traci`, runnable locally or via Slurm!).

## 4. Exact Verification Tests Required (`tests/test_v8_1_controllers.py`)
Write comprehensive `pytest` tests verifying EVERY P0-1 invariant deterministically:
1. **Zero acceleration toward red** (specifically testing Codex's counterexample: solid red, `d=100 m`, `T_m^-=10 s`, `v=6.0 m/s` -> `v_star=10.0 > v` -> `grg_v8`, `pure_red_v8`, `pure_red_storage_v8`, AND all 4 `*_di_v8` arms MUST return `None` or `<= 6.0`, NEVER `9.5 m/s`!).
2. **Yellow (`y`/`Y`) NEVER enters red gliding** for `grg_v8`, `pure_red_v8`, `pure_red_storage_v8`, and `*_di_v8`.
3. **Multi-phase movement-specific TTG**: 4-phase TLS ring where phase 0 is red for movement `m`, phase 1 is also red for `m`, phase 2 is green for `m` -> `compute_movement_phase_windows` returns `T_m^- = remaining(phase 0) + minDur(phase 1)`, NOT `remaining(phase 0)`!
4. **Post-latency guard revalidation**: `T_m^- = 1.2 s`, `cmd_latency_s = 1.0 s`, `sim_dt = 0.5 s` -> `grg_v8` MUST abstain so command cannot bleed into green.
5. **Immediate release on empty controlled set / phase change / lane change**: `V8ControllerSuite.clear_stale_commands(...)` releases EVERY previously commanded vehicle even when `active_vehicle_ids` is empty!
6. **Lane-specific turning pocket blockage**: jammed left-turn lane (`occ=5, cap=5`) forces `grg_v8` & `pure_red_storage_v8` to abstain even if an adjacent lane has `occ=0`.
7. **Downstream receiving storage guard**: `receiving_lane_occ_veh == receiving_lane_cap_veh` (or `cap - occ < 1`) forces `grg_v8` & `pure_red_storage_v8` to abstain.
8. **Multi-detector gap guard**: actuated movement where native headway `2.2 <= 3.0` (`max_gap_s=3.0`) and advised headway `2.9 + u_h(0.25) = 3.15 > 3.0` forces `grg_v8` to abstain!
9. **Eco-MPC solver failure abstention**: monkeypatched failed SLSQP solve returns `None` and increments failure/abstention counter.
10. **Withholding determinism & frequency matching**: `grg_withholding_v8` is 100% seed-reproducible and matches configured `withhold_keep_prob` within Monte Carlo tolerance.

Run `pytest -v scripts/stage11_v8_route_d/tests/test_v8_1_controllers.py` before finishing and report exact pass counts, line counts, and any edge cases discovered!
