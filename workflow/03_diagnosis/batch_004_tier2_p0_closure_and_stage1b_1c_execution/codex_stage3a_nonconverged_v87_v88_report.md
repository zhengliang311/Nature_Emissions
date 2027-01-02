Implemented the requested changes in four whitelisted files.

- **Stage 3A** now reports valid terminal scaled-baseline collapses as `NONCONVERGED`, retains both CSVs, separates baseline and treatment collapse counts, and exports the nine new decomposition fields. Strict unscaled clearance and integrity checks remain enforced.
- **Stage 4** now renders nonconverged Figures 1 and 5 with explicit titles, sham bands, dashed or hollow markers, and preserved convergence flags in Excel.

**Verification passed**

- Requested pytest suite — **221 passed, 0 failed, 0 skipped**.
- Zero Matplotlib `UserWarning`s, text overlaps, or clipped ranges. Three unrelated SWIG deprecation warnings remain.
- Python 3.10 AST parsing passed for all five whitelisted files.
- Git confirmed four modified files, all whitelisted, with 255 insertions and 38 deletions.

The full Berlin experiment was not rerun. Verification used the regression fixtures and existing integration tests.

