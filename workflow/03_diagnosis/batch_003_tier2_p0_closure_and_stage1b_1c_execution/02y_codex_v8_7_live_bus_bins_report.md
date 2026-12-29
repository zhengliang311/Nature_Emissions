**Fixed the `t50350` bus CO₂ accounting bug. All 219 tests passed, exit code 0.**

### Modified lines

| File | Modified lines |
|---|---|
| [v8_2_catchment_observer_and_runner.py](scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1416) | 1416, 1555, 1640, 1846 |
| [v8_7_stage3_matsim_and_bev.py](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L482) | 482–483, 506–515, 534–548, 552, 563, 570, 573–574, 577 |
| [test_v8_7_matsim_and_bev.py](tests/stage11_v8_route_d/test_v8_7_matsim_and_bev.py#L1) | 1–67, new regression test |

### Verification

| Test suite | Passed |
|---|---:|
| Existing v8.7 | 79 |
| New live libsumo regression | 1 |
| v8.2 accounting | 139 |
| **Total** | **219** |

The live regression confirmed cloned bus types, cordon transitions, off-road parking, terminal arrival and reconciliation within `1e-6 kg` across both windows. Diesel bus electricity remained zero.

Existing v8.2 accounting mathematics and `run_micro` return schema are unchanged.

**Path discrepancy:** The existing suites reside under `scripts/stage11_v8_route_d/tests/`. I preserved the literal three-file whitelist and used `--import-mode=importlib` for combined verification. The standalone XML reader remains for the existing out-of-whitelist test, but `run_micro` no longer generates or reads bus XML.

No server jobs were submitted or rerun. The full `t50350` canary remains unrerun.

