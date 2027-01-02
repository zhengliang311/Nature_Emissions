Implemented and verified atomic per-pass caching and recovery for Stage 3A.

### Modified files

| File | Additions | Deletions |
|---|---:|---:|
| [v8_7_stage3_matsim_and_bev.py](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py) | 81 | 28 |
| [test_v8_7_stage3.py](scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py) | 149 | 7 |
| **Total** | **230** | **35** |

- Added deterministic SHA-256 pass keys and atomic cache persistence.
- Added verified recovery of completed legacy simulations.
- Invalid or mismatched caches force clean reruns.
- Preserved completed passes across requeues and removed orphan trailing passes.
- Preserved existing `arm.json` protection and all scientific gates.

### Verification

| Test suite | Passed |
|---|---:|
| `test_v8_7_stage3.py` | 42 |
| `test_v8_7_matsim_and_bev.py` | 82 |
| `test_v8_8_stage4.py` | 79 |
| **Total** | **203** |

**203 passed, 0 failed, 0 skipped**, 3 SWIG deprecation warnings, 76.19 seconds. Exit code 0.

The simulated requeue confirmed that completed `pass_1` was reused, interrupted `pass_2` was rerun, and `pass_3` completed normally.

**Recovery limitation:** Legacy outputs lack the original seed and full identity. Recovery therefore uses the requested NCE and final-output checks exclusively when no cache exists. A known key mismatch always forces recomputation.

**Zero unintended edits confirmed.** Only the two whitelisted files changed. Existing test assertions remain intact, `git diff --check` passed, and no HPC jobs were submitted.