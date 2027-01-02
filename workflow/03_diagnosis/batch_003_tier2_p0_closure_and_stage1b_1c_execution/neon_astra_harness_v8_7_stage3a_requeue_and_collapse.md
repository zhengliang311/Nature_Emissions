# Neon Surgical Harness Prompt — Stage 3A Stale-Pass Requeue Cleanup & Transparent Treatment Cordon-Collapse Accounting (`v8_7`)

## Context & Observed Live HPC Facts
In live Stage 3A Berlin-Mitte cordon runs (`stage3a_berlin_mitte_cordon_i20`, `--iterations 20 --clearance-end-s 36000`), two concrete issues occurred:

1. **Operational bug — stale `pass_1/` crash on scheduler auto-requeue**:
   - When a running MATSim job is evicted by node RAM headroom mid-`pass_1`, an incomplete `arms/<beh>/<mode>/<strategy>/<seed>/pass_1/` directory remains on disk without `arm.json`.
   - When Scheduleurm automatically requeues the task, `run_cordon_arm` passes `if target.exists(): raise FileExistsError(...)` (because `arm.json` was never written), enters `_macro_pass`, and immediately crashes on `directory.mkdir(parents=True, exist_ok=False)` with `[Errno 17] File exists: '.../pass_1'`.
2. **Genuine scientific discovery — treatment-induced permanent cordon gridlock (`glidepath_ead_v8`)**:
   - Across all 3 seeds (`1001, 1002, 1003`) at baseline demand `alpha = 1.0`, untreated `no_eco` and all guarded strategies (`pure_red_v8`, `grg_v8`, `grg_h_v8`) clear 100.0% of Berlin-Mitte demand (`0` unfinished vehicles, `sumo_cleared = True`).
   - By contrast, the focal unguarded adverse baseline `glidepath_ead_v8` triggers genuine permanent gridlock collapse on 3/3 seeds (`251`, `735`, and `1,181` unfinished vehicles still idling at a flat `258.2`, `492.6`, and `759.8 kg` CO2/15-min through `36,000 s` — 2 hours post-peak), while passing 100% of `ACCOUNTING_V2`, `tripinfo_conservation`, and `cohort_conservation_ok`!
   - Currently:
     - In `couple()`, `if cleared is False: break` aborts `R`/`A` `two_way_closed_loop` right after `pass_1`, preventing MATSim's adapted lower demand (`alpha_raw < 1.0`) from being tested in `pass_2..pass_8` to see whether metropolitan rerouting/mode-shift relieves or sustains the gridlock!
     - In `_panel()`, `if mode != DISABLED and not all(p["sumo_cleared"] is True for p in trace): raise ValueError("Uncleared SUMO demand")` turns the entire 135-arm evaluation into `INTEGRITY_HOLD` (writing 0-byte CSVs and hiding all valid converged arms!).

## Exact Scope & File Whitelist
ONLY edit:
1. `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`
2. `scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py`

DO NOT edit any other file. DO NOT weaken `test_v8_7_matsim_and_bev.py` — ALL existing tests in `test_v8_7_matsim_and_bev.py` (including `test_censored_sumo_pair_never_qualifies`!) MUST continue to pass 100% unchanged!

## Exact Requirements

### Requirement 1: Idempotent Stale-Pass Cleanup on Requeue (`run_cordon_arm`)
- Keep `if target.exists(): raise FileExistsError(f"Completed arm already present at {target}")` strictly intact so completed `arm.json` files are NEVER overwritten.
- Immediately after that check (ONLY when `not target.exists()`), if `target.parent` already exists, remove any leftover incomplete `pass_*` subdirectories (`for stale in target.parent.glob("pass_*"): if stale.is_dir(): shutil.rmtree(stale)`) before calling `couple(...)`.
- Keep `directory.mkdir(parents=True, exist_ok=False)` inside `_macro_pass` so two passes within the same run can never silently collide.

### Requirement 2: Allow Two-Way Adaptation Beyond `pass_1` Treatment Gridlock While Strictly Preserving Non-Qualification of Censored Arms
- In `couple()`:
  - Track `base_cleared` (`base["cleared"] is True and base["service"]["cohort_due_count"] == base["service"]["cohort_arrived"]`) and `treatment_cleared` (`sim["cleared"] is True and sim["service"]["cohort_due_count"] == sim["service"]["cohort_arrived"]`), plus `treatment_unfinished_veh = sim["service"]["cohort_due_count"] - sim["service"]["cohort_arrived"]`, alongside existing `sumo_cleared = base_cleared and treatment_cleared`.
  - Include `base_cleared` and `treatment_cleared` (and `treatment_unfinished_veh`) in each trace point when `sim` is present (`None` when `sim is None`).
  - If `base_cleared is False` (the untreated `no_eco` baseline failed to clear!), break immediately (untreated baseline failure is NEVER permitted).
  - If `base_cleared is True` and `treatment_cleared is False`:
    - If `closed` is `False` (`F` / `ONE_WAY`), the loop already executes 1 pass.
    - If `closed` is `True` (`R` / `A` `two_way_closed_loop`): break ONLY if `alpha_raw == alpha` (no demand adaptation occurred — notice this also keeps `test_censored_sumo_pair_never_qualifies` where `lambda *_: city()` returns constant `alpha=1.0` identical in behavior!). If MATSim adapted demand (`abs(raw - alpha) > 1e-9`), DO NOT break on `pass_1`; continue iterating (`pass_2..pass_8`) with `alpha, fc_prev, fv_prev = raw, fc_used, fv_used` so MATSim adaptation gets a real chance to relieve (or confirm persistence of) the treatment-induced cordon collapse!
- Keep `strict_convergence(trace)` STRICTLY FAIL-CLOSED on any uncleared pass (DO NOT weaken `strict_convergence` — wait: what if `pass_1` at `alpha=1.0` collapsed under treatment, then MATSim lowered `alpha` and `pass_2`, `pass_3`, `pass_4` all cleared `sumo_cleared=True` and met undamped residuals `< 0.01 / < 0.02` on the last two passes?):
  - Check carefully! In `test_censored_sumo_pair_never_qualifies`, line 452 tests:
    `assert not s.strict_convergence([ok, ok, dict(ok, sumo_cleared=False)])`
  - That checks that a trace ending with `sumo_cleared=False` (or where the final converged pair `trace[-2:]` has `sumo_cleared=False`) NEVER qualifies!
  - Even cleaner: require `all(p["nce_readback_ok"] is True for p in trace)` AND `all(p.get("base_cleared", p.get("sumo_cleared")) is True for p in trace)` AND `all(p.get("sumo_cleared") is True for p in trace[-2:])` AND `3 <= len(trace) <= 8` AND finite non-negative residuals `< 0.01 / < 0.02` on `trace[-2:]`!
  - Verify this satisfies BOTH:
    1. `strict_convergence([ok, ok, dict(ok, sumo_cleared=False)])` is `False` (`test_censored_sumo_pair_never_qualifies` PASSES!).
    2. If `pass_1` (`alpha=1.0`) had treatment gridlock (`base_cleared=True, treatment_cleared=False`) and MATSim adaptation (`alpha < 1.0`) relieves the cordon so the final two passes `trace[-2:]` BOTH clear 100% (`sumo_cleared=True`) and satisfy undamped residuals `< 0.01 / < 0.02`, then the adapted metropolitan equilibrium legitimately qualifies as `converged_strict=True` (with `pass_1`'s initial collapse transparently preserved in `trace[0]`)!
    3. If treatment remains gridlocked through the final pass (`trace[-1]["sumo_cleared"] is False`), `converged_strict` is `False` (never falsely qualifies!).

### Requirement 3: Transparent Treatment Cordon-Collapse Reporting in `run_cordon_arm` & `evaluate_stage3a` (100% Backward Compatible with Existing `arm.json`)
- In `run_cordon_arm()`:
  - Do NOT fail the task with `NONCONVERGED` (exit code 1) when `strategy != "no_eco"` and `convergence_required` is `False` (`F` / `ONE_WAY`) and `base_cleared is True` and only `treatment_cleared` is `False` (genuine treatment-induced cordon collapse on fixed-route `F` or `ONE_WAY`!). Keep `status="NONCONVERGED"` (exit code 1) if `base_cleared is False` OR `(convergence_required and not converged_strict)`.
  - Note: for `F` / `ONE_WAY` `glidepath_ead_v8`, `arm.json` is written cleanly and the command exits `0` with `status="COMPLETE"` while recording `sumo_cleared=False` and `treatment_unfinished_veh > 0`!
- In `_panel()` and `_stage3a_tables()` (`evaluate_stage3a`):
  - **Backward compatibility**: Existing completed `arm.json` files (including `F/two_way_closed_loop/glidepath_ead_v8/{1001,1003}/arm.json`) do NOT have `base_cleared` or `treatment_cleared` keys in `trace`; they only have `sumo_cleared` and `micro_metrics["service"]`. Handle missing `base_cleared`/`treatment_cleared` gracefully:
    - For `arm in ("no_eco", SHAM)` (when `mode != DISABLED`): STILL hard-fail (`raise ValueError(f"Uncleared untreated SUMO demand in {path}")`) if ANY pass has `p["sumo_cleared"] is not True`!
    - For treatment arms (`arm not in ("no_eco", SHAM)` and `mode != DISABLED`):
      - Hard-fail (`raise ValueError(f"Uncleared untreated SUMO demand in {path}")`) if ANY pass has `p.get("base_cleared") is False`!
      - If a treatment pass has `sumo_cleared is False` (while `base_cleared` is `True` or absent in legacy treatment records where `micro_metrics["service"]["cohort_arrived"] < cohort_due_count`): DO NOT raise `ValueError("Uncleared SUMO demand")`!
      - Also relax the length check `not item["converged_strict"] and len(trace) < 8` ONLY when the loop legally terminated early because `trace[-1]["sumo_cleared"] is False` (e.g., legacy or constant-alpha break on uncleared treatment)!
      - If `needs_loop` and not `item["converged_strict"]`, append to `failures` (as already done, setting `paired_loop_converged = False` and `exceeds_sham_noise = False`).
      - Also if `mode != DISABLED` and `trace[-1]["sumo_cleared"] is False`, mark `cordon_collapsed = True` in `service[]`, set `treatment_unfinished_veh = due - arrived` (from `micro_metrics["service"]`), and NEVER allow `exceeds_sham_noise = True` on any right-censored (`sumo_cleared is False`) arm!
      - Add top-level `summary["sumo_all_cleared"]` (`bool`), `summary["cordon_collapse_by_arm"]` (`{arm: {"n_uncleared_arms": int, "total_unfinished_veh": int, "max_unfinished_veh": int}}`), and per-row `treatment_unfinished_veh` in `summary["service"]`!
      - Keep `summary["status"]` as `"NONCONVERGED"` if `failures` is non-empty, else `"COMPLETE"` (so when `F`/`ONE_WAY` has treatment gridlock on `glidepath_ead_v8` while `R`/`A` converged, or when evaluating any complete panel, `STAGE3A_CROSS_SCALE_DECOMPOSITION.csv` and `STAGE3A_15MIN_TRAJECTORIES.csv` are ALWAYS completely populated instead of wiped to 0 bytes!).

### Requirement 4: Regression Tests
- Add focused tests in `scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py` covering:
  1. Stale `pass_1/` directory without `arm.json` is cleanly removed on retry in `run_cordon_arm`, while existing `arm.json` still raises `FileExistsError`.
  2. Two-way `couple()` where `pass_1` (`alpha=1.0`) has `base_cleared=True, treatment_cleared=False`, MATSim lowers `alpha < 1.0`, and subsequent passes clear `sumo_cleared=True` and converge strictly (`converged_strict=True`), while persistent treatment gridlock through the final pass stays `converged_strict=False`.
  3. `evaluate-stage3a` on a panel containing a legacy `F` treatment arm with `sumo_cleared=False` (no `base_cleared` key, `unfinished_running_end > 0`): writes full CSVs + `STAGE3A_CORDON_MATSIM_SUMMARY.json` with `sumo_all_cleared=False`, exact `cordon_collapse_by_arm`, `exceeds_sham_noise=False` on the censored arm, while `no_eco` with `sumo_cleared=False` STILL fails closed with `INTEGRITY_HOLD`.
- Run the FULL pytest suite:
  `pytest scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py`
  and verify 100% PASS and Python 3.10 AST syntax validity.

## Output
Reply in English with exact changed lines, test results, and confirmation that zero unrelated files were modified.
