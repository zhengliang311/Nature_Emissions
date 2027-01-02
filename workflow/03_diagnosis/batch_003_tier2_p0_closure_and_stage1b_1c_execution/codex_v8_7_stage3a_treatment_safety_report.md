Implemented Stage 3A transparent safety reporting. Genuine scored-window treatment collisions now retain `COMPLETE` with `safety_ok=False`. Unsafe `no_eco` baselines and failed integrity checks still produce `INTEGRITY_HOLD`.

### Exact changes

| File | Changed lines | Changes |
|---|---|---|
| [v8_7_stage3_matsim_and_bev.py](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py) | 529–531, 538, 603, 605 | Preserve audit gates and return scored safety events through the existing run record. |
| Same file | 677–680, 693–694, 722, 725 | Support legacy micro caches and record per-pass safety events. |
| Same file | 963–975, 1006, 1020, 1025, 1028–1033, 1038, 1043 | Aggregate arm safety events, reject unsafe baselines and populate summary fields. |
| [test_v8_7_stage3.py](scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py) | 1–140 | Created the requested regression test file, which was absent from this checkout. |

### Verification

| Check | Result |
|---|---:|
| Requested Stage 3A and Stage 4 suites | **87/87 PASS** |
| Existing Stage 3 and live bus suites | **83/83 PASS** |
| Python 3.10 AST validation | **PASS** |
| `git diff --check` | **PASS** |

**Total: 170/170 tests passed, zero failures or skips.**

The synthetic regression verified one collision and one teleport, preserved the positive metropolitan carbon penalty through `v8_8.metropolitan()`, and confirmed legacy cache compatibility. No Berlin production runs were relaunched.

**Zero unrelated files modified.** `v8_2`, `v8_8`, Stage 3B logic and `MicroCache` remain unchanged. The three pre-existing untracked workflow files were left untouched.

