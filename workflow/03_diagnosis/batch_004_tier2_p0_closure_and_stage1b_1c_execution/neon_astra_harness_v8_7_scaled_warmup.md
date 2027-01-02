# Neon Surgical Harness Prompt — Transparent Scaled-Demand Warmup Event Accounting for Stage 3A (`alpha != 1.0`)

## 1. Root Cause Observed on HPC
In Stage 3A `A/two_way_closed_loop/grg_v8/1001` `pass_2`, MATSim adapted demand produced `alpha = 1.0019` (`round(alpha, 4) != 1.0`), so `scaled_schedule` cloned ~0.19% of passenger vehicles into the Berlin-Mitte cordon. At `t = 24200.5 s` (16 minutes before scoring/control onset at `25200 s`), a single 1.1 cm Krauss substep overlap (`gap = -0.011 m`) occurred on lane `460217105#1_1`, producing `warmup_collisions_total = 1` and `warmup_teleports_total = 1`.

Commit `7fdbec3` already allowed transparently surfaced scored safety events on scaled `alpha != 1.0` `no_eco` transfer references (`allow_scaled_no_eco_events`), while preserving strict zero-tolerance on `alpha == 1.0` and Stage 3B. However, `_audit_service` still unconditionally raises `ValueError("Invalid or unsafe system warmup_collisions_total=1")` even on `round(alpha, 4) != 1.0` Stage 3A transfer pairs, halting `A/two_way_closed_loop/grg_v8/1001` (and potentially any other `pass_2+` arm with `alpha != 1.0`).

## 2. Allowed File Whitelist (STRICT — Do NOT touch any other file)
1. `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`
2. `scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py`

## 3. Exact Design Requirements
1. **Strictly Scoped Scaled-Demand Warmup Allowance**:
   - In `_audit_service(ledger, name, *, allow_warmup_events: bool = False)`:
     - Keep default `allow_warmup_events=False` so ALL Stage 3B runs, ALL `alpha == 1.0` Stage 3A runs (both `no_eco`/`SHAM` and treatments), and ALL direct callers retain strict `ledger[key] == 0` fail-closed validation!
     - When `allow_warmup_events=True`, validate `type(ledger[key]) is int and ledger[key] >= 0` instead of `== 0`.
   - In `audit_v8_run(run, cfg, *, allow_scaled_no_eco_events: bool = False, allow_scaled_warmup_events: bool = False)`:
     - Keep both flags defaulting to `False` (100% backwards-compatible with all existing callers and tests).
     - Pass `allow_warmup_events=allow_scaled_warmup_events` to `_audit_service(...)`.
     - Transparently surface warmup safety events in the returned `events` dict so NOTHING is hidden:
       - Keep existing keys `collisions_total` and `teleports_total` exact for scored events.
       - Also include `warmup_collisions_total` and `warmup_teleports_total` when non-zero (OR include them in `_SAFETY_COUNTS` / separate keys—WAIT: check every test and consumer of `events` & `_SAFETY_COUNTS` carefully! If adding keys to `_SAFETY_COUNTS` breaks existing `assert events == {"collisions_total": ..., "teleports_total": ...}` tests, instead keep `_SAFETY_COUNTS = ("collisions_total", "teleports_total")` OR add warmup counts transparently into `warmup_safety_events` / fold into `safety_ok = False` and `scaled_warmup_safety_events_by_arm` in `STAGE3A_CORDON_MATSIM_SUMMARY.json`!).
       - Specifically: preserve existing `test_v8_7_stage3.py` and `test_v8_7_matsim_and_bev.py` assertions 100% unchanged! Ensure that whenever ANY warmup collision or teleport occurs on a scaled `alpha != 1.0` run:
         1. It is recorded in `run_micro` output (e.g., `warmup_safety_events={"warmup_collisions_total": ..., "warmup_teleports_total": ...}`),
         2. It is recorded in the pass `trace` entry (`sumo_warmup_safety_events` / `base_warmup_safety_events`),
         3. In `evaluate_stage3a` (`_stage3a_tables`), any non-zero warmup safety event is transparently reported in `summary["scaled_warmup_safety_events_by_arm"]` AND sets `row["sumo_safety_ok"]` / `row["base_safety_ok"]` and `summary["safety_ok"]` to `False` (never hidden or silently marked safe!).
   - In `run_micro(cfg, mask, alpha)`:
     - Pass `allow_scaled_warmup_events=(round(alpha, 4) != 1.)` into `_live_bins(...)` -> `audit_v8_run(...)`.
     - Keep `allow_scaled_no_eco_events=(cfg["strategy"] == "no_eco" and round(alpha, 4) != 1.)` unchanged.
   - In `MicroCache.__call__`:
     - Preserve full backwards compatibility with existing cached JSONs in `micro/` that do NOT have `warmup_safety_events` yet (treat missing as `{"warmup_collisions_total": 0, "warmup_teleports_total": 0}`).
   - In `couple` and `_arm_safety_events`:
     - Keep `alpha == 1.0` `no_eco` and `SHAM` strictly fail-closed (`ValueError` on ANY collision, teleport, warmup collision, or warmup teleport!).
     - Legacy completed `arm.json` files without `sumo_warmup_safety_events` / `base_warmup_safety_events` MUST remain 100% accepted by `evaluate_stage3a` (defaulting missing warmup counts to 0).

## 4. Anti-Drift Ban
- Do NOT relax `alpha == 1.0` (untreated or treatment) warmup or scored safety checks.
- Do NOT relax ANY Stage 3B safety checks, `ACCOUNTING_V2` (`0.002`) tolerances, `cohort_conservation_ok`, `strict_convergence`, or `verify_nce_readback` checks.
- Do NOT alter or weaken any existing test assertions.

## 5. Required Verification Tests
Add focused unit tests in `scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py`:
1. `audit_v8_run` STILL rejects `warmup_collisions_total = 1` by default (`allow_scaled_warmup_events=False`, including Stage 3B and `alpha == 1.0`), and accepts & surfaces it when `allow_scaled_warmup_events=True`.
2. Stage 3A `run_micro` enables `allow_scaled_warmup_events` ONLY when `round(alpha, 4) != 1.0` and keeps `alpha == 1.0` strictly fail-closed.
3. `evaluate_stage3a` transparently surfaces non-zero scaled warmup safety events in `scaled_warmup_safety_events_by_arm`, flips `safety_ok` to `False`, and stays backwards-compatible with legacy `arm.json` files lacking warmup safety keys.

Run and report exact pass counts for:
```powershell
pytest scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py -q
```
Reply in **English** with exact modified line summary, test counts, and confirmation of zero unintended edits.
