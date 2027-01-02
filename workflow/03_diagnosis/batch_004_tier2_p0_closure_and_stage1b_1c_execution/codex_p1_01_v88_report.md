**P1-01 and P2-01 closed.** Only the three whitelisted files were edited.

- **P1-01:** Added bidirectional status reconciliation, per-seed focal convergence validation, and trajectory CSV flag checks. Legitimate non-focal failures remain accepted.
- **P2-01:** Strengthened the regression with above-sham effects across all three cleared arms and an unaffected positive-control seed. In-memory removal of the qualification guard confirmed the test detects both R and A regressions.

**Verification**

| Check | Result |
|---|---|
| Requested pytest suite | **226 passed (100%)** |
| Failed / skipped | 0 / 0 |
| Python 3.10 AST compatibility | 3/3 files passed |
| `git diff --check` | Passed |
| Runtime | 82.01 seconds |

Exit code 0. Three SWIG deprecation warnings were reported.