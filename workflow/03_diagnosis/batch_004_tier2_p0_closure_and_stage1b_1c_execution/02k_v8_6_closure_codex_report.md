**All six findings closed.** Only the two whitelisted files were modified.

| Finding | [Implementation](scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py) | [Regression tests](scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py) |
|---|---:|---:|
| P0 — Complete prediction lock and both GRG comparisons | 635–668, 1074–1080 | 367–413, 440–452 |
| P1 — Full advisory window | 263–273 | 570–594 |
| P1 — Matched demand cohorts | 288–307, 759–764 | 515–540, 597–635 |
| P1 — Corrupt gzip handling and atomic summary replacement | 753–759, 791–795, 1091–1103 | 644–676 |
| P2 — Resample-exact VKT coverage | 983–990 | 730–745 |
| P2 — Distinct qualification identities | 341–353 | 260–276 |

**Verification**
- `pytest -q scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py` — **66 passed in 13.16s**, exit 0.
- Python 3.10 AST grammar — both files passed.
- Actual 684-case qualification ledger — accepted.
- `git diff --check` — passed.

Simultaneous manifests now reuse one `no_eco` baseline per distinct deployment mask and seed to enforce exact matching.

Tests ran under Python 3.13.12. Python 3.10 runtime execution remains unverified. No simulations ran or Munich/Bologna inputs changed.