Both P0 issues are fixed. Only the four whitelisted files were modified.

- **P0-01:** The sibling-lane regression now rejects the transfer with an error of `2.0`.
- **P0-02:** Both 95%-completion counterexamples fail `residual_bounds_preserve_dominance` and receive `FORK2_ELIGIBLE`. Full-clearance behavior remains unchanged.

**Verification: 161 passed, 0 failed, 0 skipped** in 134.30 seconds. Exit code `0`.