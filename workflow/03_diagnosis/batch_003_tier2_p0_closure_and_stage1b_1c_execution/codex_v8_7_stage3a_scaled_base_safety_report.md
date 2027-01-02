**Implemented and verified. All 189 tests passed.**

Scaled-demand Stage 3A `no_eco` references now retain scored collisions and teleports, allowing `COMPLETE` status with `safety_ok=False`. Unit-demand baselines, SHAM, Stage 3B, and all existing accounting and clearance requirements remain strict.

### Exact changed lines

[v8_7_stage3_matsim_and_bev.py](./scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py) — 30 additions, 19 deletions.

| New line numbers | Change |
|---|---|
| 477, 530–531 | Optional `_live_bins` safety parameter and forwarding |
| 582–584 | Enable exception only for scaled `no_eco` |
| 699–700, 742–743 | Conditional rejection and per-pass reference safety reporting |
| 989–994 | Strict baseline and SHAM validation |
| 1059, 1066, 1070–1076 | Separate scaled-reference event ledger |
| 1090–1091, 1096 | Service-row safety fields and combined overall safety |
| 1332, 1379 | Optional `audit_v8_run` parameter and conditional enforcement |

[test_v8_7_stage3.py](./scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py#L58) — lines 58–175, 118 additions, zero deletions. Added 13 regression cases covering scaled events, strict baselines, accounting failures, legacy compatibility and multi-pass aggregation.

### Verification

| Check | Result |
|---|---|
| `test_v8_7_matsim_and_bev.py` | 82 passed |
| `test_v8_7_stage3.py` | 28 passed |
| `test_v8_8_stage4.py` | 79 passed |
| **Total** | **189/189 passed, exit 0** |
| Python 3.10 AST syntax | PASS, all four files |
| `git diff --check` | PASS |

Runtime was 143.33 seconds, with three SWIG deprecation warnings and zero skips.

**Zero unrelated files were modified by this work.** Existing tests and `MicroCache` remain unchanged. Untracked workflow artifacts were left untouched.

The live HPC jobs were neither restarted nor resubmitted.

