**All three audit findings are closed.** The requested default pytest run completed successfully with **208 passed, 0 failed, 0 skipped**, and 3 SWIG deprecation warnings.

### Fixes and exact modified lines

All paths below are relative to `scripts/stage11_v8_route_d/`.

| Finding | File | Modified lines |
|---|---|---|
| P1-01 | [v8_5_stage2_phase_diagram.py](scripts/stage11_v8_route_d/v8_5_stage2_phase_diagram.py#L937) | 937, 945–947 |
| P1-01 | [tests/test_v8_5_phase.py](scripts/stage11_v8_route_d/tests/test_v8_5_phase.py#L412) | 412–439 |
| P1-02 | [v8_6_stage2c_prospective.py](scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py#L57) | 57–58, 379–384, 388, 513, 519–522, 542, 638, 658–659 |
| P1-02 | [tests/test_v8_6_prospective.py](scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py#L236) | 136, 236–250, 258–265, 267–268, 277, 285–308, 964, 1011 |
| P2 | [tests/test_v8_7_live_bus_bins.py](scripts/stage11_v8_route_d/tests/test_v8_7_live_bus_bins.py#L9) | Moved lines 1–67, adjusted import root at line 9 |

The duplicate test file and its empty original directory were removed.

### Verification results

| Test file | Passed |
|---|---:|
| `test_v8_5_phase.py` | 43 |
| `test_v8_6_prospective.py` | 85 |
| `test_v8_7_matsim_and_bev.py` | 79 |
| `test_v8_7_live_bus_bins.py` | 1 |
| **Total** | **208** |

**P1-01 counterexample verification**

| Metric | Before | After |
|---|---:|---:|
| Combined stock at second 17 | 2 | **1** |
| Fictitious through discharge | 1 | **0** |
| Correct left-turn discharge | 1 | **1** |

Both corridor discharge and cross-street inflow cases passed. Legacy `_shadow_service` matched commit `9be0276` exactly across **288 service triples and 129,600 stock states**.

**P1-02 verification** confirmed consistent feature-basis enforcement across all 13 Berlin corridors and seeds, inclusion in `model_sha256`, rejection of mismatches in both directions, and successful Bologna prediction using a matching cycle-90 development model.

**P2 verification** confirmed successful default pytest collection without `--import-mode=importlib`.

### Execution details

- Exit code **0**, elapsed **151.22 seconds**.
- A fresh `TMPDIR` resolved the initial Windows temporary-directory permission error. The requested pytest command remained unchanged.
- `git diff --check` passed.
- `catchment_sha256` and legacy `_shadow_service` remain unchanged.
- All modifications stayed within the whitelist. No production models or research results were regenerated.

