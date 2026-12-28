# Neon Surgical Harness Prompt — Stage 2A/2B 2D Phase Diagram, Analytical Boundary R=1 & Hysteresis Suite

**Role**: Implement `scripts/stage11_v8_route_d/v8_5_stage2_phase_diagram.py` and its unit test suite `scripts/stage11_v8_route_d/tests/test_v8_5_phase.py` implementing Master Plan §4.2 & Stage 2A/2B (3/6/12-signal stylized arterial chains + hysteresis ramps + Berlin-Mitte 6×6 slice + analytical boundary $\mathcal{R}=1$ verification).

**Strict Language**: Reply in English.

## 1. File Whitelist (STRICT — Do NOT touch any file outside this list)
- `scripts/stage11_v8_route_d/v8_5_stage2_phase_diagram.py` (new)
- `scripts/stage11_v8_route_d/tests/test_v8_5_phase.py` (new)

**Anti-Drift Ban**:
- Do NOT touch `v8_0`, `v8_1`, `v8_2`, `v8_3`, `v8_4`, or any V7 file.
- Reuse `v8_2_catchment_observer_and_runner` (`build_frozen_catchment`, `run_v8_simulation`) and emit `v8_3_batch_worker_and_tournament.py run-shard`-compatible manifests (or provide a fast `run-stage2a-shard` worker for the 6,252 fast stylized chain runs that writes identical atomic JSON summaries with zero file-system bloat!).

---

## 2. Exact Functional Requirements

### A. Stylized 3-, 6-, and 12-Signal Arterial Chain Generator (`build-chain-assets`)
- Builds valid SUMO networks (using installed `netconvert` if available OR pure deterministic valid SUMO `.net.xml` verified directly in `libsumo`!) for $N \in \{3, 6, 12\}$ signalized intersections spaced `250 m` apart:
  - 2 lanes/direction along the main eastbound/westbound arterial + 1-lane northbound/southbound cross streets at each intersection (`speed=13.89 m/s`, `50 km/h`),
  - Both **static fixed-time** (`cycle=90 s`, main green `42 s`, yellow `3 s`, cross green `36 s`, yellow `3 s`, all-red `3 s` × 2) AND **actuated** (`minDur=12 s`, `maxDur=52 s`, `max-gap=3.0 s`, `detector-gap=2.0 s`, native `<inductionLoop>` detectors) `.net.xml` + `.add.xml` pairs!
  - Generates deterministic demand route generator for any `(demand_multiplier d, seed, ramp_profile)` with calibrated arterial + cross-street Poisson arrivals (baseline `d=1.0` operating near `X_0 ≈ 0.85` saturation so `d in [0.70, 1.30]` cleanly spans Regime I stable, Regime II metastable crossover, and Regime III overloaded!).
  - Supports **imposed headway expansion $\epsilon \in [0.0, 0.20]$** via clean passenger `vType` `tau` scaling (`tau = tau_0 * (1 + epsilon)` on equipped fraction `p`!) so Surface 2 (`d × epsilon`) cleanly tests the analytical boundary $d_{\mathrm{crit}} = (1 - \Pi_4)/(X_0 (1 + p\epsilon))$ independent of any single controller heuristic!
  - Verify directly in live `libsumo` unit tests that all 6 chain configs (`3/6/12 × static/actuated`) load with **0 collisions, 0 teleports, and `within_0_2_percent == True`** under `v8_2.run_v8_simulation`!

### B. Stage 2A Manifests & Fast Crash-Safe Shard Worker
1. **`build-stage2a-surfaces`**:
   - Emits compact JSONL jobs for:
     - **Surface 1 (`d × p`)**: `chains (3, 6, 12)` × `signal_mode (actuated, static)` × `d (11 levels: 0.70..1.30)` × `p (9 levels: 0.0..1.0)` × `n_seeds (default 8)` under paired `no_eco`, `focal_adverse_arm` (default `glidepath_ead_v8`), and `grg_v8` (for `p=0` baseline only runs once per `(chain, mode, d, seed)` so zero redundant runs!).
     - **Surface 2 (`d × epsilon`)**: `chains (3, 6, 12)` × `signal_mode (actuated, static)` × `d (11 levels: 0.70..1.30)` × `epsilon (9 levels: 0.00..0.20 step 0.025)` × `n_seeds (default 8)` (baseline `epsilon=0` shared!).
   - Each job specifies compact scoring horizon (`warmup_s=360`, `scoring_start_s=360`, `scoring_end_s=2160` [20 cycles = 30 min], `clearance_end_s=3060` [+15 min clearance], `fleet_profile="berlin_2022_official"`).
2. **`build-stage2a-hysteresis`**:
   - Emits paired **upward vs downward slow demand ramps** (`d: 0.70 -> 1.25 -> 0.70` over 60 cycles), **free vs pre-congested initializations**, and **30-cycle (`2,700 s`) post-disturbance recovery windows** across `3/6/12` chains × `actuated/static` × `focal_adverse_arm` / `grg_v8` / `no_eco` × `n_seeds (default 8)`.
   - Tracks 30-second MFD `(N_running, N_halting, P_veh_km_h, G_outflow_veh_h)` and cycle-level queue depth so hysteresis loop area (upward vs downward branch difference at matched `d`) and 30-cycle recovery fraction are rigorously testable!
3. **`run-stage2a-shard`**:
   - Same crash-safe `ProcessPoolExecutor`, idempotent skip, atomic JSONL/JSON output, and progress log as `v8_3 run-shard`, optimized for thousands of fast chain jobs (writes one compact `.json` per job OR one `.jsonl.gz` shard summary + per-job resume index so we don't create 50,000 tiny files on NFS if undesired — writing compact per-slice `.json` or per-shard resumeable `.jsonl` with atomic append/compact is great; make sure resume works cleanly on partial shard crash!).
4. **`build-stage2b-berlin-slice`**:
   - Takes a real Berlin corridor/district `.sumocfg`/`.net.xml` (e.g. `berlin_mitte_c01` or `berlin_mitte_best`) and builds a clean `6 × 6` grid (`d in [0.75, 0.85, 0.95, 1.00, 1.05, 1.15]` × `p in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]`) × `n_seeds=5` (`180` jobs) by scaling scheduled passenger departure rates deterministically (subsampling for `d < 1.0` and deterministic jittered cloning for `d > 1.0` on frozen route files, NEVER mutating original assets!), emitting standard `v8_3 run-shard` JSONL!

### C. Analytical Boundary $\mathcal{R}=1$, Zero-Carbon Contour & Hysteresis Evaluator (`evaluate-stage2ab`)
- Computes from untreated baseline (`p=0` or `epsilon=0`) and treated outcomes across every slice:
  - Dimensionless observables $\Pi_1 = A / S_H$ (service load), $\Pi_2$ (max upstream lane occupancy ratio), $\Pi_3$ (max receiving lane occupancy ratio), $\Pi_4 = (S_H - S_{\mathrm{logic}}) / S_H$ (`0.0` identically on static!), effective load $X_{\mathrm{eff}} = \Pi_1 / (1 - \Pi_4)$, and composite criticality $\mathcal{R} = \max\{X_{\mathrm{eff}}, \Pi_2, \Pi_3\}$.
  - Analytical boundary crossing $d_{\mathrm{crit}}^{\mathrm{anal}}$ (where $\mathcal{R} = 1$) vs empirical service-collapse onset $d_{\mathrm{crit}}^{\mathrm{emp}}$ AND empirical zero-carbon reversal contour $d_{\mathrm{zero}}^{\mathrm{CO2}}$ (where $\Delta E_{\mathcal{C}} = 0$, explicitly kept separate from $\mathcal{R}=1$!).
  - Evaluates the preregistered Stage 2A/2B Gate: **fraction of supported slices where $|d_{\mathrm{crit}}^{\mathrm{anal}} - d_{\mathrm{crit}}^{\mathrm{emp}}| \le 1\text{ grid step}$ (`>= 80%` threshold)**.
  - Evaluates **hysteresis test**: paired Wilcoxon/bootstrap test of upward vs downward branch queue/CO2 difference at matched intermediate `d` AND 30-cycle recovery rate (`< 50%` recovery = persistent metastable branch; if hysteresis fails significance `p >= 0.05` or recovers quickly, automatically sets `"terminology_recommendation": "finite_network_nonlinear_crossover"` rather than `"metastable_hysteresis"`!).
  - Outputs `STAGE2AB_PHASE_SUMMARY.json`, `STAGE2A_SURFACE_GRID.csv`, and `STAGE2A_HYSTERESIS.csv`.

---

## 3. Mandatory Unit Tests (`tests/test_v8_5_phase.py`)
Write comprehensive fast unit tests covering:
1. `build-chain-assets`: builds 3-signal static & actuated chains and runs live `libsumo` through `v8_2.run_v8_simulation` confirming `0` collisions, `0` teleports, `within_0_2_percent == True`, and distinct `Pi_4 == 0` on static vs actuated behavior.
2. `build-stage2a-surfaces`, `build-stage2a-hysteresis`, and `build-stage2b-berlin-slice`: exact job counts, deterministic demand scaling (`d < 1` subsampling and `d > 1` cloning without mutating original route files), and valid `epsilon` headway-expansion `vType` generation.
3. `run-stage2a-shard`: atomic completion, idempotent resume, and non-zero exit on error.
4. `evaluate-stage2ab`: verifies analytical $\mathcal{R}=1$ vs empirical boundary within 1 grid step gate (`>= 80%`), separation of $\mathcal{R}=1$ from $\Delta E_{\mathcal{C}}=0$, and automatic hysteresis terminology switch (`metastable_hysteresis` vs `finite_network_nonlinear_crossover`).
5. Run `pytest -v scripts/stage11_v8_route_d/tests` confirming ALL tests pass (`215` existing + all new Stage 2A/2B tests).
