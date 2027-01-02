# Neon Surgical Harness Prompt — Stage 3A Transparent Treatment Safety Reporting (`v8_7`)

## Context & Observed Failure
In live Stage 3A Berlin-Mitte cordon runs (`stage3a_berlin_mitte_cordon_i20`), all baseline (`no_eco`) and guarded (`pure_red_v8`, `grg_v8`, `grg_h_v8`) runs pass with `0` collisions and `0` teleports. However, the focal unguarded adverse baseline `glidepath_ead_v8` triggers 1 genuine scored-window rear-end collision/teleport (`vehicle '181837'` at `t=27612.5s`, `collisions_total=1, teleports_total=1`) while passing 100% of `ACCOUNTING_V2`, `tripinfo_conservation`, `cohort_conservation_ok`, and warmup-zero-safety checks.

In `92b44b5`, we fixed Stage 3B so genuine scored-window treatment collisions are recorded transparently (`safety_ok=False`, `safety_events_by_arm`) instead of crashing into `INTEGRITY_HOLD`. Stage 3A still has a legacy `if any(audit_v8_run(run, cfg).values()): raise ValueError("Unsafe Stage 3A cordon run")` on line 581 of `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`, which crashes `glidepath_ead_v8` instead of measuring its metropolitan carbon penalty alongside its safety failure.

## Exact Scope & File Whitelist
ONLY edit:
1. `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`
2. `scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py`

DO NOT edit any other file. DO NOT touch `v8_2`, `v8_8`, or any Stage 3B logic.

## Exact Requirements
1. **Keep ALL hard integrity gates fail-closed in `_live_bins(cfg)`**:
   - Continue calling `events = audit_v8_run(run, cfg)` (which already enforces `ACCOUNTING_V2`, `0.2%` reconciliation, `tripinfo_conservation`, `cohort_conservation_ok`, zero warmup collisions/teleports, and raises `ValueError("Unsafe no_eco baseline ...")` if `strategy == "no_eco"` has ANY collision or teleport).
   - Remove the unconditional crash on non-zero scored-window treatment `events` (`collisions_total`, `teleports_total`) when `cfg["strategy"] != "no_eco"`.
   - Still raise `ValueError("Unsafe Stage 3A no_eco cordon run")` if `cfg["strategy"] == "no_eco"` and `any(events.values())`.
2. **Transparently record Stage 3A micro safety events (100% backward-compatible with existing `micro/*.json` and `arms/.../arm.json`)**:
   - Return `events` from `_live_bins` and store `safety_ok=not any(events.values())` and `safety_events=events` in `run_micro(...)` return dict.
   - CRITICAL BACKWARD COMPATIBILITY: Existing cached `micro/*.json` files and existing completed `arms/.../arm.json` files (e.g. `no_eco`, `pure_red_v8`, `grg_v8`, `grg_h_v8` from `F`, `R`, `A`) MUST continue to load and pass `MicroCache` and `evaluate-stage3a` without re-running!
   - Specifically:
     - Do NOT add new required keys to `MicroCache` cache-hit check (`{"bus_bins_kg", "groups"} <= prior["result"].keys()` stays unchanged).
     - In `couple(...)`: extract `safety_events` from each `sim` pass (`sim.get("safety_events")` falling back to `{k: int((sim.get("service") or {}).get(k, 0)) for k in _SAFETY_COUNTS}` when absent in legacy cached `micro/*.json`), and include `sumo_safety_ok` and `sumo_safety_events` in each trace point (optional/backward-compatible in `_panel`).
     - In `_panel` / `_stage3a_tables`: NEVER reject existing completed `arm.json` files that predate these optional safety fields; derive per-arm `sumo_safety_events` (`collisions_total`, `teleports_total` summed across trace passes or read from `micro_metrics.service` if trace lacks `sumo_safety_events`) and `sumo_safety_ok = not any(...)`, include them in each `summary["service"]` row, and add top-level `summary["safety_ok"]` (bool across all arms) and `summary["safety_events_by_arm"]` (per-strategy dict with `n_unsafe_arms`, `collisions_total`, `teleports_total`).
     - Do NOT change `status` from `"COMPLETE"` to `"INTEGRITY_HOLD"` for genuine scored-window treatment collisions (so `v8_8`'s `metropolitan()` can read `STAGE3A_CORDON_MATSIM_SUMMARY.json` and plot `glidepath_ead_v8`'s metropolitan carbon penalty transparently alongside its recorded safety events!).
     - STILL reject (`INTEGRITY_HOLD`) if `strategy == "no_eco"` has any non-zero collision/teleport in `arm.json`!
3. **Tests**:
   - Update any existing Stage 3A test in `test_v8_7_stage3.py` that explicitly asserted treatment collisions raise `ValueError("Unsafe Stage 3A cordon run")` so it verifies:
     (a) `no_eco` collision STILL raises `ValueError` (`INTEGRITY_HOLD`),
     (b) treatment (`glidepath_ead_v8`) scored-window collision succeeds when `ACCOUNTING_V2` passes, records `safety_ok=False` and exact `collisions_total`/`teleports_total` in `micro_metrics`, `trace`, `service`, and `summary["safety_events_by_arm"]`, while `status == "COMPLETE"`,
     (c) legacy `arm.json` & `micro/*.json` without `safety_events` keys still load cleanly in `MicroCache` and `evaluate-stage3a`.
   - Run full `pytest scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py` and verify 100% PASS and Python 3.10 AST syntax validity.

## Output
Reply in English with exact changed lines, test results, and confirmation that zero unrelated files were modified.
