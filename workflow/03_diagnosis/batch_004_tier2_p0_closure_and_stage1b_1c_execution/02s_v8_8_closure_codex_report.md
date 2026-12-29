**All 12 audit findings addressed.** Only the two whitelisted files changed. Lean and `v8_0`–`v8_7` remain untouched.

| Findings | Implementation | Regression tests |
|---|---|---|
| P0-1, P0-2, P0-3, P1-1 | [Native reconciliation, fleet decomposition and certification](scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L466) | [L549–747](scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py#L549) |
| P0-4, P1-3, P1-4 | [Figure panels and equal-site estimator](scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L1260), [pathway reconciliation](scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L1581) | [L388–548](scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py#L388), [L621](scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py#L621) |
| P0-5 | [All four manuscript bypasses](scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L128) | [L266–304](scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py#L266) |
| P1-2, P1-5 | [Regional charging bounds and joint bootstrap](scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L765) | [L774–815](scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py#L774) |
| P2-1, P2-2 | [FASTSim exit status](scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L1872), [distance validation](scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L555) | [L816](scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py#L816), [L201](scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py#L201) |

**Verification**

- `pytest -q scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py` — **73 passed in 29.22s**, exit 0.
- Python 3.10 AST grammar — **PASS**, both files.
- FASTSim 3.1.0 standalone and exact-map tests — **PASS**.
- Six XLSX, six PDF and six 300-DPI PNG exports — **PASS** using synthetic fixtures.
- `git diff --check` — **PASS**.

**Scientific boundary.** Without Stage 2C pressure labels, native mode reports pooled effects and leaves regime-specific break-even unidentified. Certified deployment requires exact site identities. Missing GRG-H observations trigger an integrity hold. No production experiments were launched.

