# Neon Surgical Harness Prompt — Stage 1B Slurm Shard Worker, 18-Arm Manifest Builder & Full-Baseline Dominance Gate Evaluator

**Role**: Implement `scripts/stage11_v8_route_d/v8_3_batch_worker_and_tournament.py` and its unit test suite `scripts/stage11_v8_route_d/tests/test_v8_3_tournament.py` so Stage 1B (and reusable shard execution for Stages 1C/2A/2B/2C) runs cleanly across Scheduleurm Slurm leases (`submit-cpu-batch`), calibrates matched-frequency withholding cleanly without leakage, and evaluates the exact 6-criterion Full-Baseline Dominance Gate.

**Strict Language**: Reply in English.

## 1. File Whitelist (STRICT — Do NOT touch any file outside this list)
- `scripts/stage11_v8_route_d/v8_3_batch_worker_and_tournament.py` (new)
- `scripts/stage11_v8_route_d/tests/test_v8_3_tournament.py` (new)

**Anti-Drift Ban**:
- Do NOT touch `v8_0_empirical_open_data.py`, `v8_1_controllers_and_qualification.py`, `v8_2_catchment_observer_and_runner.py`, or any V7 file.
- Import `V8_STRATEGIES`, `ORIGINALS`, `CHALLENGERS`, `compute_matched_withhold_prob` directly from `v8_1_controllers_and_qualification` and `build_frozen_catchment`, `run_v8_simulation` directly from `v8_2_catchment_observer_and_runner`.

---

## 2. Exact Functional Requirements

### A. Reusable Crash-Safe Slurm Shard Worker (`run-shard`)
CLI:
```bash
python v8_3_batch_worker_and_tournament.py run-shard \
  --manifest <path.jsonl> --start <int> --end <int> \
  --workers <int> [--progress-jsonl <path.jsonl>]
```
Behavior:
- Reads JSONL lines `[start:end]` (1-line JSON dicts, each with `job_id`, `corridor_id`, `cfg` containing exact `run_v8_simulation` arguments).
- Sets single-thread BLAS env vars (`OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`).
- Runs jobs concurrently with `concurrent.futures.ProcessPoolExecutor(max_workers=workers)` (or sequential if `workers == 1`).
- **Idempotent Resume**: Before running a job, check if `Path(cfg["out_json"])` exists and `_is_valid_completed_result(path)` returns `True` (valid JSON dict containing `catchment_sha256`, `complete_clearance`, `fixed_window`, `service_ledger`, `advisory_telemetry`). If valid, record `status="skipped_existing"` and do NOT rerun!
- **Atomic Write**: Pass a temporary path (`out_path.with_name(out_path.name + f".tmp.{os.getpid()}")`) as `cfg["out_json"]` to `run_v8_simulation`, then atomically `os.replace(tmp_path, out_path)` after completion! (Ensure `export_event_trace` if `True` isn't broken by `.tmp` naming; if `export_event_trace` is a string path keep it unchanged.)
- **Progress Log**: Append one JSON line per completed/skipped/failed job to `--progress-jsonl` (flushing immediately): `{job_id, corridor_id, strategy, seed, status, wall_s, within_0_2_percent, completed_demand_ratio, catchment_co2_kg, system_co2_kg, collisions, teleports, error}`.
- **Fail-Closed Exit Code**: Print a concise summary line at end (`SHARD_DONE total=... ok=... skipped=... failed=...`); exit `1` if `failed > 0`, else `0`.

### B. Stage 1B Manifest Builders (2-Phase Calibration-Clean Pipeline)
1. **`build-stage1b-phase1a`**:
   - Args: `--corridors-meta <json>` (e.g. `berlin13_dev_corridors_meta.json`), `--out-root <dir>`, `--manifest-out <jsonl>`, `--sumo-bin <path>`, `--seeds 1001 1002 1003 1004 1005` (default 5 seeds), `--fleet-profile berlin_2022_official`, `--warmup-s 1800`, `--scoring-start-s 25200`, `--scoring-end-s 28800`, `--clearance-end-s 30600`, `--time-to-teleport -1`, `--freeze-catchments-out <json>` (optional).
   - For each corridor in sorted order, call `build_frozen_catchment(meta["net_xml"], meta["controlled_edges"])` ONCE to freeze its exact `catchment_sha256`, `core_lanes_n`, `catchment_2c_lanes_n`, `controlled_tls_n`, `split_edges_n`, `truncated_boundary_2c`! Save frozen corridor registry to `--freeze-catchments-out` (default `<out-root>/STAGE1B_FROZEN_CATCHMENTS.json`).
   - Emit manifest jobs for the **3 calibration anchor arms**: `("no_eco", "grg_v8", "pure_red_v8")` × all corridors × all seeds (`13 × 3 × 5 = 195` jobs). Every job (including `no_eco`!) sets `expected_catchment_sha256` to the corridor's frozen SHA!
   - Deterministic output path: `<out-root>/runs/<corridor_id>/<strategy>_seed<seed>.json`.
2. **`calibrate-stage1b-withholding`**:
   - Args: `--corridors-meta <json>`, `--out-root <dir>`, `--seeds 1001 1002 1003 1004 1005`, `--out-json <path>` (default `<out-root>/STAGE1B_WITHHOLDING_CALIBRATION.json`).
   - Reads completed Phase 1A `grg_v8` and `pure_red_v8` JSONs across all corridors & seeds (failing closed if any file is missing!).
   - Pools `eligible_red_steps` and `commanded_steps` (`commanded_red_steps`) per corridor across the 5 seeds AND globally across all 13 corridors; calls `compute_matched_withhold_prob` to compute BOTH:
     - `per_corridor_keep_prob[corridor_id]` (clamped in `(0, 1]`, matching `grg_v8`'s empirical red advisory rate to `pure_red_v8` on each corridor!), and
     - `global_pooled_keep_prob` (single pooled scalar across all 13 corridors).
   - Saves complete audit table (per-corridor rates, global rates, seed counts, exact `withhold_keep_prob`) to `--out-json`.
3. **`build-stage1b-phase1b`**:
   - Args: `--corridors-meta <json>`, `--frozen-catchments <json>`, `--calibration-json <json>`, `--out-root <dir>`, `--manifest-out <jsonl>`, `--sumo-bin <path>`, `--seeds 1001 1002 1003 1004 1005`, `--withhold-mode {per_corridor,global}` (default `per_corridor`), same timing/fleet flags.
   - Emits manifest jobs for the **remaining 15 arms** of `V8_STRATEGIES` (all arms except `no_eco`, `grg_v8`, `pure_red_v8`: `13 × 15 × 5 = 975` jobs), injecting each corridor's calibrated `withhold_keep_prob` for `grg_withholding_v8` and frozen `expected_catchment_sha256` for every run!
4. **`build-stage1b-phase2`**:
   - Args: `--corridors-meta <json>`, `--frozen-catchments <json>`, `--calibration-json <json>`, `--phase1-summary <json>`, `--out-root <dir>`, `--manifest-out <jsonl>`, `--sumo-bin <path>`, `--extra-seeds 1006 1007 1008 1009 1010`, `--top-k-challengers 2`.
   - Selects mandatory locked arms (`no_eco`, `pure_red_v7`, `pure_red_v8`, `pure_red_storage_v8`, `grg_v8`, `grg_withholding_v8`) PLUS the best-ranked original (`ORIGINALS`), best-ranked V7 DI arm, and top-k ranked `CHALLENGERS` (`DI-v4`) from `--phase1-summary` (deduplicated), and emits jobs for `--extra-seeds` (`1006..1010`) bringing every finalist and required comparator to `n = 10` paired seeds!

### C. Full-Baseline Dominance Gate Evaluator (`evaluate-stage1b`)
CLI:
```bash
python v8_3_batch_worker_and_tournament.py evaluate-stage1b \
  --corridors-meta <json> --out-root <dir> \
  --seeds 1001 1002 1003 1004 1005 [--arms ...] \
  --out-summary <json> [--out-runs-csv <csv>] [--out-pairwise-csv <csv>] \
  [--n-bootstrap 10000] [--bootstrap-seed 20261228]
```
Requirements:
- Verifies every expected `(corridor_id, strategy, seed)` JSON exists, matches frozen `catchment_sha256`, and records per-run audit metrics:
  - `within_0_2_percent` (both `fixed_window` and `complete_clearance`), max CO2/NOx/PM10/CO/net_elec error, `invalid_live_samples`, `missing_arrival_intervals`, `unresolved_lane_transitions`, `collisions_total`, `teleports_total`, `completed_demand_ratio`, `total_travel_time_s`, `bus_co2_kg`, `bus_delay_s`, `empirical_advisory_rate`.
  - Complete-clearance AND fixed-window `catchment_total`, `core`, `catchment_ring`, `outside`, `system_total` CO2 (kg), NOx (g), PM10 (g), CO (g), and signed `net_elec_kwh`, `gross_elec_kwh`, `regen_elec_kwh`.
- For every strategy `arm != "no_eco"`, computes paired differences against `no_eco` matched on `(corridor_id, seed)`:
  - Equal-corridor mean (average over seeds within corridor first, then average over 13 corridors!) AND equal-corridor median (median over the 13 corridor means!), PLUS pooled paired mean/median, worst paired corridor-seed tail (`max ΔCO2_catchment_complete`), count of paired adverse tails `> 150 kg`, count of corridors with mean `< 0` (`wins_corridors / 13`), mean `completed_demand_ratio / baseline_cdr`, mean `travel_time_ratio`, treatment-only collisions, treatment-only teleports, and persistent collapse count (defined transparently as `completed_demand_ratio < 0.90` or `unfinished_running_end + uninserted_waiting_end > 0.10 * cohort_due_count` when baseline did not collapse!).
- **Paired Corridor-Cluster Block Bootstrap (`n_bootstrap = 10,000`, seeded deterministically)**:
  - Resample the 13 corridors with replacement (keeping all paired seeds within each sampled corridor intact as a cluster!).
  - Compute 95% percentile CI (`[q2.5, q97.5]`) for equal-corridor mean AND equal-corridor median of:
    1. Every arm vs `no_eco` (`complete_clearance` catchment CO2, system CO2, fixed-window catchment CO2), AND
    2. Every candidate arm (`grg_v8`, `pure_red_storage_v8`, and all 4 `CHALLENGERS`) vs EVERY mandatory comparator (`no_eco`, all 4 `ORIGINALS`, all 4 V7 DI arms, `pure_red_v7`, `pure_red_v8`, `grg_withholding_v8`)!
- **Exact 6-Criterion Full-Baseline Dominance Gate** (evaluated for each candidate in `("grg_v8", "pure_red_storage_v8", *CHALLENGERS)`):
  1. `beats_all_baselines_mean_and_median_ci95_lt_0`: upper 95% bootstrap CI `< 0` for BOTH equal-corridor mean AND equal-corridor median vs `no_eco`, all 4 `ORIGINALS`, all 4 V7 DI arms, `pure_red_v7`, and `pure_red_v8`.
  2. `service_preserved`: equal-corridor mean `completed_demand_ratio >= 0.99 * baseline_mean_cdr` (and min corridor `cdr_ratio >= 0.99`) AND equal-corridor mean travel time `<= 1.01 * baseline_mean_tt`.
  3. `zero_treatment_only_safety_failure`: zero treatment-only persistent collapses, zero treatment-only collisions (`treat > base`), zero unexplained treatment-only teleports (`treat > base`).
  4. `no_adverse_tail_gt_150kg`: zero paired `(corridor, seed)` runs with `ΔCO2_catchment_complete > 150.0 kg` (when baseline was not exceeded — i.e., `max paired ΔCO2_catchment_complete <= 150.0 kg`).
  5. `beats_matched_withholding`: upper 95% bootstrap CI `< 0` for equal-corridor mean vs `grg_withholding_v8` (and empirical advisory rate within tolerance).
  6. `accounting_integrity_ok`: 100% of runs for candidate & comparators pass `within_0_2_percent == True` and `catchment_sha256` match.
- Outputs clear `gate_verdict`: `"FORK1_CANDIDATE_PASSED"` (with `locked_winner`) or `"FORK2_PHYSICAL_LIMITS_TRIGGERED"` (with exact failed criteria per candidate — zero silent goalpost shifting!).

---

## 3. Mandatory Unit Tests (`tests/test_v8_3_tournament.py`)
Write comprehensive fast unit tests covering:
1. `run-shard`: atomic write, idempotent skip of already-valid JSON, non-zero exit when a job raises, progress JSONL contents, partial slice `[start:end]`.
2. `build-stage1b-phase1a` & `build-stage1b-phase1b`: exact job counts (195 / 975 on a 13-corridor fixture or scaled small fixture), frozen `catchment_sha256` propagated to ALL jobs including `no_eco`, exact `withhold_keep_prob` injection ONLY on `grg_withholding_v8`.
3. `calibrate-stage1b-withholding`: exact per-corridor and global pooled matching via `compute_matched_withhold_prob`, fails closed if any input file is missing.
4. `evaluate-stage1b`: synthetic 13-corridor × 5-seed fixtures testing BOTH:
   - A clean dominant `grg_v8` passing all 6 criteria (`FORK1_CANDIDATE_PASSED`), AND
   - Individual failure modes (1 adverse tail of `+151 kg`, travel time `+1.5%`, failing to beat `grg_withholding_v8`, failing to beat `pure_red_v7`, 1 failed reconciliation `within_0_2_percent=False`) — each MUST fail closed to `FORK2_PHYSICAL_LIMITS_TRIGGERED`!
5. Run `pytest -v scripts/stage11_v8_route_d/tests` confirming ALL tests pass (173 existing + all new Stage 1B tests).
