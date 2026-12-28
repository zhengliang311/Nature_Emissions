Implemented Stage 1C in the two whitelisted files.

- [Causal factorial implementation](./scripts/stage11_v8_route_d/v8_4_stage1c_causal_factorial.py)
- [Unit test suite](./scripts/stage11_v8_route_d/tests/test_v8_4_causal.py)

**All 215 tests passed** in 125.34 seconds, with exit code 0.

| Verification | Result |
|---|---:|
| Existing tests | 194 passed |
| New Stage 1C tests | 21 passed |
| Wave 1A manifest | 80 jobs |
| Wave 1B counterfactual manifest | 400 jobs |
| IDM robustness manifest | 54 jobs |
| Factorial identity tolerance | ≤ 1e-9 |
| Live libsumo IDM reconciliation | Passed |

The live worker also successfully executed all 12 cells and one IDM job on a small fixture.

**Implementation decisions:** Site selection uses individual Stage 1B results because its aggregate summary lacks corridor-level estimates. The evaluator reports both the raw 50% rescue threshold and rescue restricted to observed intervention targets. GLOSA uses the existing worker identifier `glosa_std_v8`.

Only the two requested files were added. No existing V7 or V8 module was modified. The 534-run evaluation used synthetic fixtures. No production experiments were dispatched or causal conclusions claimed.

