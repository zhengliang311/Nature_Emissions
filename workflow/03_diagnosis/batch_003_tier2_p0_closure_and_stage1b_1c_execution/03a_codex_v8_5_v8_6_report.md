Implemented both Stage 2C fixes within the four-file whitelist. **All 121 tests passed.**

### Verification

| Test suite | Passed | Failed |
|---|---:|---:|
| `test_v8_5_phase.py` | 41 | 0 |
| `test_v8_6_prospective.py` | 80 | 0 |
| **Total** | **121** | **0** |

Pytest exited with code 0 in 118.57 seconds, with three SWIG deprecation warnings. All 30 additional synthetic comparisons against the original Stage 2A implementation produced exactly identical legacy results and service totals.

### Exact modified lines

Line numbers refer to the updated files under `scripts/stage11_v8_route_d/`.

| File | Modified lines | Diff |
|---|---|---:|
| `v8_5_stage2_phase_diagram.py` | 268–299, 354–362, 418–437, 468, 492, 540, 542, 550–552, 741, 754, 828, 901–902, 915–919, 921–923, 930, 937, 945, 951–988 | +122 / −17 |
| `v8_6_stage2c_prospective.py` | 86, 92, 112–120, 150–151, 182, 222, 380–391, 510, 646–647 (former line 176 removed) | +30 / −11 |
| `tests/test_v8_5_phase.py` | 439–490 | +52 / −0 |
| `tests/test_v8_6_prospective.py` | 212–262, 916–970 | +106 / −0 |

### Regression results

- **Bologna TLS:** All 12 synthetic catchments across five untreated seeds support `utopia`, retain their catchment hashes and produce `Pi_4 = 0`.
- **Lateral conservation:** Verified `441 → 323` conserved arrivals, with `phi_u = 323/441`. No-lane-change cases retain `phi_u = 1`.
- **Cycle-90 shadow:** Zero response reproduces observed cycle-mean storage exactly. Positive actuated gap-out increases both `Pi_2` and `Pi_4`.
- **Scalar comparator:** Development fitting and prediction freezing both use conserved demand.

For receiving-lane balancing, I used the smaller of modeled and observed entry volumes as the common reference, keeping both scaling factors at or below one.

`git diff --check` passed. All existing tests remain unchanged. `v8_2.build_frozen_catchment` and `catchment_sha256` remain untouched.

**Zero real-city treatment exposure.** No Munich or Bologna treatment data was accessed, and no server jobs were submitted. Actual untreated city prediction coverage remains to be recomputed with the corrected code.