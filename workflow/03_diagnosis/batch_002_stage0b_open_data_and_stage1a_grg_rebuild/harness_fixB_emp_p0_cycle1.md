# Neon Surgical Harness Prompt — Stage 0B Cycle 1 P0+P1 Repair (Empirical Pipeline: W3)

You are Codex (`gpt-6.3-astra @ ultra`, `workspace-write`) executing **P0 Repair Cycle 1** for `v8_0_empirical_open_data.py` to close **P0-08, P1-08, and P1-09** from `workflow/03_diagnosis/batch_002_stage0b_open_data_and_stage1a_grg_rebuild/02_codex_audit.md`. Reply strictly in English.

## 1. Strictly Allowed File Whitelist (Anti-Drift Ban)
You may ONLY edit these 2 files:
- `scripts/stage11_v8_route_d/v8_0_empirical_open_data.py`
- `scripts/stage11_v8_route_d/tests/test_v8_0_empirical.py`

**HARD PROHIBITIONS**: Do NOT modify `v8_1_*`, `v8_2_*`, or any V7/workflow file.

## 2. Exact Mandatory Repairs (P0-08 + P1-08 + P1-09)
1. **FIX P0-08 (NGSIM startup vs saturated headway split by `queue_position`, NOT slice index)**:
   - At `v8_0_empirical_open_data.py:609-636,724-732`, split startup (`queue_position <= 4`) vs saturated (`queue_position >= 5`) strictly by `r["queue_position"]` (NEVER `rows[:4]` vs `rows[4:]`!).
   - Add an explicit regression test on the missing-leader fixture (`queue_position = [2, 3, 4, 5]`) asserting that rank 5 enters **saturated** (NOT startup), reproducing Codex's exact `10` startup / `3` saturated verification!
2. **FIX P1-08 (Strictly causal Hamburg PT availability & `resultTime` sensitivity audit)**:
   - Never use future PT observations (e.g., first observation at `t=11 s`) to mark an earlier grid point `t=10 s` as `pt_known=0` instead of `unknown (-1)`! A stream is known at grid time `t` ONLY after its first observed timestamp `<= t` (otherwise explicitly `unknown / -1`).
   - Also record `result_time_after_grid_count` (and optionally support `--causal-result-time` mode filtering strictly by `max(phenomenonTime, resultTime) <= t`) so real-time availability vs controller-event causality are both transparently audited!
   - Add a regression test verifying adding a PT observation at `t=11 s` leaves `t=10 s` unchanged (`unknown / -1`).
3. **FIX P1-09 (Multi-day temporal coverage for Hamburg 14-day study without 22.7-hour truncation)**:
   - Add optional `--window-utc-hours` (e.g., `--window-utc-hours 05:30-08:30` for weekday AM peaks across all `days_back=14` days, querying per-day slices cleanly!) AND explicitly report `covered_days`, `overlap_hours_per_movement`, and `truncated_by_obs_cap: bool` in `hamburg_summary.json` so a 14-day study actually spans 14 distinct days rather than silently saturating 15,000 observations in 22.7 hours!
   - Add a unit test verifying multi-day windowed query construction and explicit `truncated_by_obs_cap` reporting!

## 3. Verification
Run `pytest -v scripts/stage11_v8_route_d/tests/test_v8_0_empirical.py` (100% PASS) and report exact counts & closure mapping for P0-08, P1-08, P1-09!
