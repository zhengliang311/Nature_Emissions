# Neon Surgical Harness Prompt — Stage 0B Worker 3: Zero-Email Empirical Open-Data Rebuilders (NGSIM Queued Stop-Line, Hamburg FROST Signal Hazard, Multi-City Exposure)

You are Codex (`gpt-6.3-astra @ ultra`, `workspace-write`) implementing **Stage 0B Empirical Grounding** of Paper 1 V8 (*Nature Sustainability* — Route D) for `Nature_Emissions`. Reply strictly in English.

## 1. Strictly Allowed File Whitelist (Anti-Drift Ban)
You may ONLY create/edit the following files:
- `scripts/stage11_v8_route_d/v8_0_empirical_open_data.py`
- `scripts/stage11_v8_route_d/tests/test_v8_0_empirical.py`

**HARD PROHIBITIONS**:
- Do NOT modify ANY file in `scripts/stage10_v7_rebirth/`, `05_experiment_runs/`, `07_submission_package_paper1_ns_v7/`, or `workflow/`.
- Do NOT require any API keys, login credentials, or emails (100% zero-credential public open APIs & already-archived CSVs ONLY!).
- NEVER conflate moving intersection frames with queued stop-line crossings, NEVER mislabel `q90/q99.5` as 99th percentile or physical capacity, NEVER confuse Paris record share with road-arc share, and NEVER invent unobserved signal-termination labels!

## 2. Read-Only Reference Context (Inspect First)
Inspect these files in the repo:
- `scripts/stage10_v7_rebirth/v7_0_ngsim_signalized_empirical_benchmark.py`
- `scripts/stage10_v7_rebirth/v7_0_complete_open_empirical.py`
- `workflow/03_diagnosis/batch_001_v7_forensic_and_v8_ns_rebirth/03_web_diagnosis.md` (Section 3D: exact NGSIM queued stop-line protocol & Hamburg FROST hazard test!)

## 3. Exact Engineering Specification for `v8_0_empirical_open_data.py`

Build a clean, modular, CLI-driven Python script with three independently runnable subcommands (`ngsim`, `hamburg`, `exposure`):

### Subcommand 1: `ngsim` — True Queued Stop-Line Crossing Reconstruction
Implement `reconstruct_ngsim_queued_discharge(csv_path_or_dir, out_json, out_audit_csv, n_audit=250)`:
1. Works on the archived open U.S. DOT NGSIM CSV (`8ect-6jqj`: Lankershim Blvd LA & Peachtree St Atlanta, 10-Hz frames; supports both local and `311linux` paths).
2. Map-matches trajectories by `(location, intersection_id, lane_id, direction/movement)`.
3. Identifies signalized intersection stop-line positions from observed stopped queue front distributions per `(location, intersection_id, direction, lane_id)` (using empirical queue-leader front-bumper cluster median — explicitly documenting the geometric calibration and stop-line coordinates rather than arbitrary hardcoded offsets!).
4. Recovers green-release discharge waves per `(intersection, direction, cycle)` directly from queue-leader release timestamps (explicitly noting whether timing records or trajectory-inferred green onsets are used!).
5. Strictly identifies **queued vehicles**: vehicles whose speed stays `< 0.5 m/s` for `>= 2.0 s` (`>= 20` consecutive 10-Hz frames) upstream of the stop line BEFORE green release.
6. Interpolates each vehicle's exact **front-bumper stop-line crossing timestamp** (linear sub-0.1-s interpolation between the last frame upstream and first frame downstream of the stop line!).
7. Separates **startup positions 1–4** from **saturated discharge positions 5+**; explicitly stratifies/excludes lane-changing (`lane_id` changes within 30 m of stop line), censored, and downstream-blocked trajectories into separate transparent counts (NEVER silently discarding!).
8. Computes cluster-bootstrapped CIs (clustered by `(intersection_id, cycle_id)`, `B=2000` draws) for median/mean/IQR startup lost time, saturated discharge headway, and share in the `[2.0, 3.0] s` actuated knife-edge band.
9. Exports **`out_audit_csv`** containing **250 stratified random crossings** (vehicle ID, location, intersection, lane, cycle, queue position, stopped duration, pre/post crossing frames, interpolated crossing time, headway, lane-change/blocked flags) for transparent manual verification!

### Subcommand 2: `hamburg` — Hamburg FROST Live/Historical Signal-Request Hazard Analyzer
Implement `fetch_and_analyze_hamburg_frost(out_dir, n_movements=25, days_back=14, max_obs_per_stream=15000)`:
1. Queries Hamburg's zero-credential OGC SensorThings FROST API (`https://tld.iot.hamburg.de/v1.1/`) — ALREADY verified HTTP 200 with 24 days of archived history (`2026-12-04` to `2026-12-28`, 19,994 Things, 79,706 Datastreams)!
2. Preselects `>= n_movements` (default 25) distinct signalized lane-connection Things (`description` containing lane connection / signal heads) that simultaneously possess:
   - `Primary signal heads` datastream,
   - Car detector request datastream (`car` / `detector` / `request` / `Anforderung` — discover exact German/English naming dynamically from `/Datastreams`!),
   - Optional `Signal program ID`, `Cycle second`, and `bus`/`pt` request datastreams!
3. Downloads up to `days_back` days of time-ordered observations with polite throttling, retry/backoff, explicit timeout, and clean pagination (`@iot.nextLink`), saving compact cached `.jsonl.gz` files so re-analysis never re-downloads!
4. Handles timestamp inconsistencies explicitly (deduplicating out-of-order / duplicate timestamps, logging anomaly rates, per Hamburg `TLD_UsageGuide_V1.2.pdf`!).
5. Extracts green intervals per movement, computes exact **time-since-last-car-request** ($\Delta t_{\mathrm{req}}$) at 1-second grid points inside active green phases, and fits a clean discrete-time logistic/Cox green-ending hazard model:
   $$\mathrm{logit}\,P(\text{green ends in }[t, t+1]\mid \text{elapsed green } g, \text{program } p, \text{PT request}, \Delta t_{\mathrm{req}})$$
   testing whether green-ending hazard increases significantly with $\Delta t_{\mathrm{req}}$ (clustered by movement/day), outputting explicit summary JSON + transparent caveat noting that controller-internal gap-out logs are not directly exposed!

### Subcommand 3: `exposure` — Honest Multi-City Arterial Exposure & Units Normalizer
Implement `build_multicity_exposure(zurich_path, berlin_path, paris_path, nyc_limit, out_json)`:
1. Reconciles Zurich MIV 2024 & Berlin VIZ TEU 2023 explicitly labeled as **`q90 / q99.5` recurrent demand-to-envelope ratio** (NEVER mislabeled as 99th percentile or physical capacity!).
2. Reconciles Paris OpenData permanent counters explicitly separating **record-level** vs **arc-level** occupancy distributions (and supports pulling full-year paginated open Paris records!).
3. Fetches zero-key **NYC DOT Automated Traffic Volume Counts** (`https://data.cityofnewyork.us/resource/7ym2-wayt.json`, verified HTTP 200) to compute North American arterial hourly peak-to-envelope ratios ($q_{90}/q_{99.5}$) by borough/segment!
4. Writes clean JSON with zero `TrafficGCN` empty-node stubs.

## 4. Exact Verification Tests Required (`tests/test_v8_0_empirical.py`)
Write deterministic `pytest` unit tests (no live network required for tests; use clean synthetic DataFrames/JSON fixtures!) verifying:
1. NGSIM stop-line interpolation accuracy (exact analytic front-bumper crossing time to `< 1e-4 s`), strict `<0.5 m/s` for `>=2.0 s` queued filter, separation of startup positions 1–4 vs saturated 5+, lane-change exclusion stratification, cluster bootstrap reproducibility, and 250-row audit CSV generation.
2. Hamburg FROST parser: deduplication & timestamp-anomaly logging, green-interval extraction, exact $\Delta t_{\mathrm{req}}$ calculation, and logistic hazard test detecting a positive synthetic gap-out hazard slope (`p < 0.01`, `beta > 0`) vs null on synthetic fixed-time data (`beta ≈ 0`).
3. Multi-city exposure normalizer: explicit `q90_over_q995` labeling, separate Paris `record_share` vs `arc_share` (verifying they differ cleanly on unequal-count synthetic arcs!), and NYC SODA schema parser.

Run `pytest -v scripts/stage11_v8_route_d/tests/test_v8_0_empirical.py` before finishing and report exact pass counts and any schema insights!
