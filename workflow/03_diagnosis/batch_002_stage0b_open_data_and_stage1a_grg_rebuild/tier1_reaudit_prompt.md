# Tier-L Read-Only Confirmation Audit (Post-Cycle-1 Repair) — Stage 1A / Stage 0B (`scripts/stage11_v8_route_d/`)

You are Codex (`gpt-6.3-astra @ ultra`, `read-only` sandbox, fresh clean session) verifying whether **Cycle 1 Repairs (Fix A + Fix B)** cleanly closed ALL **8 P0s (P0-01..P0-08)** and **12 P1s (P1-01..P1-12)** reported in `workflow/03_diagnosis/batch_002_stage0b_open_data_and_stage1a_grg_rebuild/02_codex_audit.md` without introducing any new P0 defect. Reply strictly in English.

## Files Under Audit
- `scripts/stage11_v8_route_d/v8_0_empirical_open_data.py` & `tests/test_v8_0_empirical.py`
- `scripts/stage11_v8_route_d/v8_1_controllers_and_qualification.py` & `tests/test_v8_1_controllers.py`
- `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py` & `tests/test_v8_2_accounting.py`
- `05_experiment_runs/stage11_v8_route_d/stage1a_qualification/V8_1_QUALIFICATION_648.json`

## Concrete Checklist
1. Verify each of `P0-01`..`P0-08` is genuinely closed (not papered over by weak tests!), specifically re-checking the Berlin counterexamples (`glosa_di_v8` secondary detector `11.175 m/s`, `437191430_0/1` lane-directed catchment digest, `0.20 m` double crossing, multi-branch `movement_id`, frozen-cohort route filtering at `08:00`, repeated signal-vector `joinedS_65` replay, green-only slot restoration, and NGSIM rank-5 saturated split).
2. Verify each of `P1-01`..`P1-12` is closed cleanly.
3. Check that no new P0 bug was introduced across the unified `v8_0`/`v8_1`/`v8_2` codebase.
4. End with explicit JSON verdict: `{"P0 count": ..., "P1 count": ..., "closed_p0": [...], "remaining_p0": [...], "remaining_p1": [...], "verdict": "pass" | "fix_required"}`.
