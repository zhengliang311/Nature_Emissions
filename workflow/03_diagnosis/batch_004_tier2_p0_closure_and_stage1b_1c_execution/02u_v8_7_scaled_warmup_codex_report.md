Implemented the Stage 3A scaled-demand warmup fix. **All 213 tests passed, with zero unintended edits.**

### Modified files

| File | Modified lines | Git diff |
|---|---|---:|
| [v8_7_stage3_matsim_and_bev.py](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py) | 488–558, 603–656, 710–785, 1074–1084, 1145–1192, 1263, 1398–1489 | +86 / −30 |
| [test_v8_7_stage3.py](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py) | 266–379 | +114 / −0 |

### Behavior confirmed

- Warmup events are permitted only when `round(alpha, 4) != 1.0` in Stage 3A.
- Micro results, pass traces and `scaled_warmup_safety_events_by_arm` retain event counts and mark affected runs unsafe.
- Legacy caches and completed arms remain compatible.
- Contradictory warmup counts across explicitly populated ledgers remain rejected.
- Stage 3B, unscaled safety checks, accounting tolerances, cohort conservation, convergence and NCE verification remain unchanged.

### Verification

| Test suite | Passed |
|---|---:|
| `test_v8_7_stage3.py` | 52 |
| `test_v8_7_matsim_and_bev.py` | 82 |
| `test_v8_8_stage4.py` | 79 |
| **Total** | **213** |

**Exit code 0 · 213 passed · 0 failed · 0 skipped · 3 SWIG deprecation warnings · 70.61 seconds**

All existing assertions remain unchanged. `git diff --check` passed. Only the two whitelisted files were modified. Both pre-existing untracked workflow documents remain untouched.

No HPC jobs were restarted or submitted.