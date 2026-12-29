Implemented Stage 0B empirical closure in both whitelisted files.

- **Hamburg:** Added controller-day clustering, restricted and nonlinear gap hazards, threshold models, delayed-reporting sensitivity, and unique-controller analysis.
- **NGSIM:** Added `audit-ngsim` with all six independent raw-trajectory checks, audited CSV output, and JSON summaries.
- **Exposure:** Added coverage sensitivities, Paris within-arc and hour-controlled turnover estimates, NYC scope labels, and balanced borough queries.

**Verification: 31/31 tests passed (100%)** in 4.47 seconds, including all 23 original tests and 8 new tests.

The original Hamburg estimates matched exactly across five regression comparisons. All 250 synthetic audit rows passed, and deliberate corruptions were detected.

Only the two whitelisted files changed. Existing experiment JSON files remain untouched. Real-data verification and human video inspection were not performed.

