# Neon Surgical Harness Prompt — Build Stage 3A/3B (`v8_7_stage3_matsim_and_bev.py` + `CoupledV8CordonScenario.java` + Tests)

## Objective
Implement Stage 3A (Geometrically Mapped Berlin-Mitte SUMO Cordon embedded inside 10% Open Berlin MATSim, closing every V7 P0-4 defect) and Stage 3B (Fleet Electrification 0/25/50/75/100% BEV + Human Compliance / Latency / Speed-Tracking-Noise Robustness) cleanly in new V8 files without touching `v8_1` or `v8_2` (which are frozen for running Stage 1B Slurm jobs!).

## Strict File Whitelist (DO NOT modify `v8_0`–`v8_6` or any historical files!)
Create ONLY these new files:
1. `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`
2. `scripts/stage11_v8_route_d/java/CoupledV8CordonScenario.java`
3. `scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py`

*(Read `scripts/real_road_mapping/java/CoupledOfficialRestrictedScenario.java`, `scripts/stage2_breakthrough/stage2_0_map_corridors_to_matsim.py`, `scripts/stage2_breakthrough/stage2_1_berlin_outer_loop_coupler.py`, and `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py` as references.)*

## Exact Technical & Scientific Specifications

### Part 1 — `scripts/stage11_v8_route_d/java/CoupledV8CordonScenario.java`
Extend `OfficialCalibratedBaselineScenario` (preserving exact Open Berlin v6.4 config + `R[01]D[01]M[01]` behavioral switches identical to `CoupledOfficialRestrictedScenario.java`), adding three V8 P0-4 upgrades:
1. **15-minute AND hourly link car metrics through 36:00 (post-midnight clearance)**:
   - Write `final_link_hourly_car.csv.gz` (hours `0..35`, identical schema to `CoupledOfficialRestrictedScenario` for compatibility) AND `final_link_15min_car.csv.gz` (`link_id,bin_15m,count,sum_tt_s,length_m,freespeed_mps,capacity_veh_h`, bins `0..143`, covering `00:00` to `36:00`, excluding transit vehicles).
2. **Exact NetworkChangeEvent (NCE) Live Readback Verification (`nce_readback_verification.json`)**:
   - Accept optional CLI option `--nce-verify-links-file <path>` (or inspect all links present in the input change events file / all time-variant links in `network`).
   - Inside `notifyIterationEnds` (on `lastIteration`), for every modified link (and a deterministic sample of unmodified control links), read back `link.getFlowCapacityPerSec(t)` (converted to veh/h `× 3600`) and `link.getFreespeed(t)` at 5 exact timestamps: `t = 25199.0` (`06:59:59`), `25201.0` (`07:00:01`), `28799.0` (`07:59:59`), `28801.0` (`08:00:01`), `32400.0` (`09:00:00`).
   - Verify and record `exact_0800_restoration_ok` (max relative deviation between `t=25199` and `t=28801` / `t=32400` `<= 1e-6`!) and `active_0700_0800_applied_ok` into `nce_readback_verification.json`.
3. **Stuck-Vehicle & Uncompleted-Leg Service Ledger**:
   - Implement `PersonStuckEventHandler` to record `stuck_events_total` and `stuck_car_events` in `final_system_metrics.json` alongside `mode_legs`, `pt_completed_legs`, `pt_total_travel_s`.

### Part 2 — `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`
Must be 100% Python 3.10+ compatible (`ast.parse(..., feature_version=(3, 10))`) with single-thread BLAS env guard when running workers. Provide clean CLI subcommands:

1. **`build-cordon-map`**:
   - Geometrically and directionally maps the Berlin-Mitte SUMO cordon (`--sumo-net-xml`, `--controlled-edges` / `--corridors-meta`, `--matsim-net-xml-gz`) onto Open Berlin v6.4 MATSim car links via exact WGS84 -> EPSG:25832 (UTM 32N) segment distance (`<= 35 m`) and bearing alignment (`<= 40 deg`), reusing the frozen directed-lane catchment definition (`v8_2.build_frozen_catchment`) to tag each mapped MATSim link with `zone` (`core` vs `catchment_ring`), base `capacity`, base `freespeed`, and `length_m`.
   - Emits `STAGE3A_BERLIN_MITTE_CORDON_MAP.json` with deterministic `cordon_map_sha256`, match-coverage diagnostics, and length ratios.

2. **Exact Absolute-Restoration Network Change Events (`write_v8_network_change_events`)**:
   - **CRITICAL P0-4 FIX**: Use **EXACT `07:00:00` to `08:00:00`** (matching SUMO's `scoring_start_s = 25200`, `scoring_end_s = 28800` to the second — NEVER `06:30–09:00`!) and **`type="absolute"`** for BOTH onset (`07:00:00`: exact `base_cap_veh_h * fc` and `base_freespeed * fv`) AND restoration (`08:00:00`: exact original `base_cap_veh_h` and `base_freespeed`)!
   - Also support `tvn_id1_sham` mode: explicitly writes `startTime="07:00:00"` and `startTime="08:00:00"` with exact `base_cap_veh_h` and `base_freespeed` (`fc = 1.0, fv = 1.0`) so the `timeVariantNetwork=true` code path executes identically as a zero-perturbation identity sham!
   - Provide `verify_nce_readback(readback_json, expected_changes, tol=1e-5)` failing closed (`ValueError` / `INTEGRITY_HOLD`) if `07:00–08:00` mismatch or `08:00` restoration fails!

3. **`run-cordon-arm` (Two-Way Closed-Loop Cordon-in-MATSim + Ablations)**:
   - Supports behavior modes `F` (`R0D0M0`), `R` (`R1D0M0`), `A` (`R1D1M1`), paired metropolitan seeds (default `1001, 1002, 1003`), and coupling modes:
     - `two_way_closed_loop` (default): iteratively couples MATSim cordon demand ratio $\alpha^{(k)} = D_{\mathrm{cordon}}^{(k)} / D_{\mathrm{cordon}}^{(0)}$ with live SUMO cordon runs (`v8_2.run_v8_simulation` with route demand scaling by $\alpha^{(k)}$ — cached cleanly by `(strategy, round(alpha, 4), seed)`!) extracting exact SUMO cordon effective capacity factor $f_c(\alpha^{(k)})$ (throughput/flow ratio vs matched baseline), speed factor $f_v(\alpha^{(k)})$, and cordon travel-time ratio, updating MATSim NCE via damped MSA ($\lambda_k = 0.5 / (k+1)^\gamma$ or explicit damping `0.5`) while checking **UNDAMPED** fixed-point residuals!
     - **Strict Undamped Convergence Rule** (`min_passes = 3`, `max_passes = 8` for `R`/`A`; `1` pass for `F`):
       - Compute **undamped** residuals: `res_demand_agg = |alpha_raw - alpha_prev|`, `res_demand_zone = max_z |alpha_raw_z - alpha_prev_z|`, `res_tt = |tt_ratio_raw - tt_ratio_prev|`, `res_cap = |fc_raw - fc_prev|`.
       - Mark `converged_strict = True` ONLY if for **2 consecutive passes** (`max(res_demand_zone, res_tt, res_cap) < 0.02` AND `res_demand_agg < 0.01`) AND `nce_readback_ok == True`!
     - `one_way_ablation`: runs `k = 1` pass only (micro-to-macro transfer with zero outer feedback) to quantify feedback bias.
     - `feedback_disabled_ablation`: evaluates pure macro MATSim without microscopic SUMO cordon substitution.
     - `tvn_id1_sham`: duplicate identity sham arm (`fc = 1.0, fv = 1.0`, distinct paired seeds) measuring MATSim stochastic replanning noise floor.
   - **Zero-Double-Counting Exact Cross-Scale Accounting** (both `07:00–08:00` peak AND full 24h+post-midnight `00:00–36:00` AND 15-min time series `00:00–36:00`!):
     - Exclude mapped cordon links during `07:00–08:00` (bins `28..31` / `hour == 7`) from `E_macro_all` to obtain `E_macro_outside_cordon_peak`, then substitute exact 100%-scale SUMO cordon `E_micro_cordon` (complete-clearance + fixed-window both reported!):
       $$E_{\mathrm{coupled}} = E_{\mathrm{macro,all}} - E_{\mathrm{macro,cordon}}(07{:}00\text{–}08{:}00) + E_{\mathrm{micro,cordon}}.$$
     - Verify exact algebraic identity `abs(E_coupled - (E_macro_outside + E_micro_cordon)) < 1e-6`!
     - Compute signed EV electricity (`net_elec_kwh`, `gross`, `regen` where available) and HBEFA4.2 state-dependent CO₂ using `04_simulation_assets/emissions/hbefa42_exact_emissions_map.json`, plus PT long-run sensitivity (0 vs 65 g/pkm).

4. **`evaluate-stage3a`**:
   - Reads completed `F`, `R`, `A` arms across all paired seeds (`no_eco`, `tvn_id1_sham`, locked treatments, and ablations).
   - Computes the exact **Additive Cross-Scale Decomposition** & **AMF** for every paired seed and arm:
     $$\Delta E_A = \Delta E_I + (\Delta E_F - \Delta E_I) + (\Delta E_R - \Delta E_F) + (\Delta E_A - \Delta E_R), \qquad \mathrm{AMF} = \Delta E_A / \Delta E_I,$$
     verifying algebraic residual `< 1e-6`!
   - Computes the **Sham-Noise Envelope** (`max |delta_sham|` and 95% t/bootstrap envelope across `tvn_id1_sham` seeds) for peak, 15-min bins, and full day; explicitly flags `exceeds_sham_noise` for every arm and horizon (so any daily signal within sham noise is honestly reported as bounded within stochastic replanning noise!).
   - Emits `STAGE3A_CORDON_MATSIM_SUMMARY.json`, `STAGE3A_CROSS_SCALE_DECOMPOSITION.csv`, and `STAGE3A_15MIN_TRAJECTORIES.csv`.

5. **`build-stage3b-manifest` & `evaluate-stage3b` (Fleet Electrification + Human Compliance/Latency/Noise)**:
   - `build-stage3b-manifest`: Generates `v8_3`-compatible JSONL manifest covering:
     - **Electrification axis**: `fleet_profile ∈ ("berlin_2022_official", "berlin_2030_bev25", "berlin_2035_bev50", "berlin_2040_bev75", "bev_only")` (mapped to exact nominal BEV shares `0.0165, 0.25, 0.50, 0.75, 1.00`, plus optional pure-ICE zero-BEV sensitivity if requested via existing classes without editing `v8_2` — keep `v8_2` untouched!) across selected corridors (`berlin_mitte` + optional prospective city corridors) × locked strategies × seeds.
     - **Human compliance / latency / speed-noise axis**: `(compliance, cmd_latency_s, speed_noise_std)` factorial grid covering `(1.0, 0.5, 0.0)` reference plus imperfect compliance (`0.75, 0.50`), extra latency (`1.5 s`), and speed tracking noise (`0.5 m/s`) across locked strategies × seeds.
     - Every job inherits exact frozen `expected_catchment_sha256` and `ACCOUNTING_V2` integrity requirements.
   - `evaluate-stage3b`: Audits `ACCOUNTING_V2` + cohort conservation + zero collisions/teleports, and emits `STAGE3B_FLEET_AND_COMPLIANCE_SUMMARY.json` + `STAGE3B_ELECTRIFICATION_TABLE.csv` + `STAGE3B_COMPLIANCE_TABLE.csv` (reporting tailpipe CO₂, signed net/gross/regen EV kWh, PM₁₀, NOₓ, CDR, TT, and whether dominance / safety holds under imperfect compliance & latency!).

## Verification Requirements
- Write comprehensive unit tests in `scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py` covering:
  1. Exact WGS84->UTM32N cordon mapping & deterministic SHA-256.
  2. Exact `07:00:00–08:00:00` `type="absolute"` NCE XML generation + `tvn_id1_sham` + `verify_nce_readback` PASS and fail-closed rejection (wrong window, incomplete restoration at 08:00).
  3. Two-way undamped fixed-point convergence requiring 2 consecutive passes `< 2%` (`< 1%` aggregate) — rejecting a premature 1-pass or damped-only stop!
  4. Zero-double-counting exact cross-scale substitution identity & exact additive $\Delta E_A = \Delta E_I + (\Delta E_F-\Delta E_I) + (\Delta E_R-\Delta E_F) + (\Delta E_A-\Delta E_R)$ residual `< 1e-6`.
  5. Sham-noise envelope gating (flags directional claim inside sham noise as `exceeds_sham_noise = False` and outside as `True`).
  6. One-way & feedback-disabled ablation divergence quantification.
  7. Stage 3B manifest builder & evaluator (all 5 BEV profiles + compliance/latency/noise grid + integrity failure hold).
  8. Java syntax sanity check (verify `CoupledV8CordonScenario.java` compiles if `javac` + MATSim jar are available locally, otherwise verify clean Java 17/21 syntax and exact API signatures matching `CoupledOfficialRestrictedScenario.java`).
  9. Strict Python 3.10 AST grammar check (`ast.parse(..., feature_version=(3, 10))`).
- Run `pytest -q scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py` and verify 100% PASS!
- Reply concisely in English with exact line citations and test summary.
