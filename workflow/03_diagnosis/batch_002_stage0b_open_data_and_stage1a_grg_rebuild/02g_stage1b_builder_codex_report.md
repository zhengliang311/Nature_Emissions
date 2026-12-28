Implemented both requested files, with no changes to V7 or existing V8 modules.

- [Worker, manifest builders, calibration and gate evaluator](./scripts/stage11_v8_route_d/v8_3_batch_worker_and_tournament.py)
- [Unit test suite](./scripts/stage11_v8_route_d/tests/test_v8_3_tournament.py)

**Verification passed.** `pytest -v scripts/stage11_v8_route_d/tests` completed with exit code 0 in 80.65 seconds.

| Test suite | Passed |
|---|---:|
| Existing V8 tests | 173 |
| New Stage 1B tests | 21 |
| **Total** | **194** |

Verified manifest counts of 195, 975 and 650 jobs, all 83 paired comparisons, deterministic 10,000-draw bootstrap intervals, and all six dominance criteria.

The unspecified advisory-rate tolerance defaults to an absolute gap below 2.5 percentage points on pooled red opportunities. Ranking uses ascending equal-corridor mean CO₂ difference, followed by median and strategy name.

All tournament results were synthetic test fixtures. No server jobs were submitted or scientific winner declared.

