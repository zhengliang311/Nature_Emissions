Implemented all four requirements. **176/176 tests passed**, with zero failures and zero skips.

### Exact changes

| File | Changed lines (post-edit) | Changes |
|---|---|---|
| [v8_7_stage3_matsim_and_bev.py](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py) | 27, 892–895 | Stale `pass_*` cleanup with completed-arm protection preserved. |
| Same | 664, 666–668, 716–721, 730–732, 742–744 | Separate clearance accounting, adaptive continuation and strict final-pair convergence. |
| Same | 898, 900–902, 905–906 | Correct exit status for treatment-only collapse. |
| Same | 1013–1023, 1029, 1037–1042 | Legacy compatibility, untreated failure rejection and legitimate early termination. |
| Same | 1052, 1057–1058, 1067–1074, 1078–1079, 1086, 1112–1114 | Collapse summaries, unfinished vehicle counts and censored-arm qualification exclusion. |
| [test_v8_7_stage3.py](scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py) | 3, 142–277 | Seven new regression cases. |

**Total diff:** 199 insertions, 17 deletions.

### Verification

| Check | Result |
|---|---|
| Full requested pytest suite | **176 passed in 48.31 s** |
| `test_censored_sumo_pair_never_qualifies` | Both cases passed unchanged |
| Python 3.10 AST syntax | Passed for all four Python files |
| 135-arm collapse regression | Passed |
| Decomposition CSV | 1,620 data rows |
| Trajectory CSV | 38,880 data rows |
| `git diff --check` | Passed |

Both `COMPLETE` and `NONCONVERGED` panels retained their full CSVs. Persistent treatment collapse remained unqualified, recovered treatment qualified under strict convergence, and untreated failure still triggered `INTEGRITY_HOLD`.

Three third-party SWIG deprecation warnings occurred.

**Zero unrelated files modified.** Both protected test files remain unchanged. Pre-existing workspace changes were preserved. No HPC jobs were submitted or restarted. Validation was local, so actual metropolitan gridlock recovery remains an experimental question.

