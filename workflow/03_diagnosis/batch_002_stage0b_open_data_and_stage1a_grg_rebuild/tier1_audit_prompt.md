# Tier-L Read-Only Forensic Audit — Stage 1A / Stage 0B V8 Route D Codebase (`scripts/stage11_v8_route_d/`)

You are Codex (`gpt-6.3-astra @ ultra`, `read-only` sandbox, fresh clean session) performing a mandatory **Tier-L post-build forensic code & integration audit** of our newly merged Stage 1A / Stage 0B modules before launching live Slurm-lease corridor canaries and Stage 1B sweeps. Reply strictly in English.

## Files Under Audit
1. `scripts/stage11_v8_route_d/v8_0_empirical_open_data.py` & `scripts/stage11_v8_route_d/tests/test_v8_0_empirical.py`
2. `scripts/stage11_v8_route_d/v8_1_controllers_and_qualification.py` & `scripts/stage11_v8_route_d/tests/test_v8_1_controllers.py`
3. `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py` & `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`
4. `05_experiment_runs/stage11_v8_route_d/stage1a_qualification/V8_1_QUALIFICATION_648.json`

## Strict Audit Scope (Concrete Code/Math/Integration Facts Only — No High-Level Strategy)
Check and report exact file:line citations for any real P0 (blocking scientific/correctness/cheating/crash bug) or P1 (material quality issue):
1. **W1 ↔ W2 Live Integration Contract**: Inspect how `v8_2_catchment_observer_and_runner.py` builds `ApproachState`, invokes `V8ControllerSuite` (`grg_v8`, `pure_red_v8`, `grg_withholding_v8`, `*_di_v8`, `*_v8`, `*_v7`), passes movement-specific `tl_link_index`, `upstream_lane_occ_veh/cap`, `receiving_lane_occ_veh/cap`, `detector_max_gap_s`, `predicted_det_headway_*`, and clears stale commands when vehicles leave `core_edges` or `active_ids` empties. Could ANY field mismatch, missing argument, silent `None` fallback, or unit mismatch break `GRG` or cause silent 100% abstention on real Berlin/Munich corridors?
2. **P0-1 Controller Invariants**: Verify ZERO red-acceleration commands in all 8 guarded V8 arms, ZERO yellow-as-red violations, exact multi-phase movement TTG traversal (`minDur`/`maxDur`), post-latency guard revalidation, Eco-MPC failure abstention, and deterministic matched-frequency withholding.
3. **P0-3 / P1-2 Catchment, Observer & Accounting Invariants**: Verify frozen directed-lane catchment $\mathcal{C}_j$ (no `ALL_SIGNALIZED` or citywide `buffer_all` leakage, exact `catchment_sha256` enforcement), true stop-line crossing interpolation, explicit `pm10_g` (ZERO `pm25_g` anywhere), signed net battery kWh in both XML and live integration, clearance-inclusive accounting (`E_complete`), MFD finiteness/non-negativity, and Stage 1C counterfactual hooks (TLS record/replay, virtual downstream reservoir, single-cycle intervention).
4. **Stage 0B Empirical Integrity (`v8_0_empirical_open_data.py`)**: Verify NGSIM queued stop-line crossing logic, Hamburg FROST timestamp deduplication & discrete-time green-ending hazard model (zero future leakage), and multi-city `q90_over_q995` / Paris record-vs-arc separation.
5. **Anti-Cheating & Code Efficiency for Slurm Scale-Up**: Verify zero hard-coded shortcuts, zero hidden `sys.exit`/test-skipping, and check for any $O(N^2)$ per-step hot-loop bottleneck in `v8_2_catchment_observer_and_runner.py` that would blow up wall-clock on 26,000-vehicle Berlin-Mitte or 200,000-vehicle Munich networks!

End with an explicit JSON-style verdict summary: `P0 count`, `P1 count`, exact issue list with `file:line`, and `verdict: pass | fix_required`.
