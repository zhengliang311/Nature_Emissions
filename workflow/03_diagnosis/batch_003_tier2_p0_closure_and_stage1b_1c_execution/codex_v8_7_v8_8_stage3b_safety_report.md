Implemented the changes in all four whitelisted files only. **188 insertions, 24 deletions.**

- **v8_7** — Unsafe treatments retain complete CSV records, receive `safety_ok=False`, and fail both dominance checks. Added per-arm event totals and per-condition unsafe counts. All integrity, warmup, baseline and censoring checks remain strict.
- **v8_8** — Accepts reconciled unsafe treatments while rejecting unsafe `no_eco` baselines. Preserves safety flags through the sustainability ledger, pathway tables and figure source data.

### Verification

| Check | Result |
|---|---|
| Requested pytest suites | **161 passed, 0 failed, 0 skipped** |
| Python 3.10 AST compatibility | **Both passed** |
| Git whitespace check | **Passed** |

Three non-blocking SWIG deprecation warnings occurred.

The original 960 production runs were neither rerun nor re-evaluated. Verification used the requested test suites.

