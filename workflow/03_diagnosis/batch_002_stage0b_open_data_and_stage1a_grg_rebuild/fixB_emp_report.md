**Stage 0B Cycle 1 complete. All three findings are closed at the implementation and regression-test level.**

| Finding | Status | Verification |
|---|---|---|
| P0-08 | Fixed | Missing-leader fixture produces exactly **10 startup / 3 saturated** headways. |
| P1-08 | Fixed | PT remains unknown at 10 s when its first observation occurs at 11 s. Added `result_time_after_grid_count`. |
| P1-09 | Fixed | Added `--window-utc-hours`, independent daily queries, coverage metrics and explicit cap-truncation reporting. |

### Verification

`pytest -v scripts/stage11_v8_route_d/tests/test_v8_0_empirical.py`

**23 passed, 0 failed, 0 skipped — 100% PASS, exit 0.**

Read-only verification against cached Hamburg movement 43 reproduced the audit exactly.

- 44,663 risk rows
- 942 rows with initially unknown PT availability
- 13,111 rows with delayed car reports
- 22.73 overlap hours across two UTC dates, with `truncated_by_obs_cap=true`

The 14-day windowed queries passed offline regression tests. No live download was performed. Controller-event timing remains the estimator basis, with reporting delays audited separately.

**Whitelist compliance:** Only the two authorized Python files changed. `git diff --check` passed. All V7, V8.1, V8.2 and workflow files remain untouched.