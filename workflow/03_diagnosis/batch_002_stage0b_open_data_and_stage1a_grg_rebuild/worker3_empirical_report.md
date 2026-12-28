Implemented all three CLI subcommands within the two permitted files.

- [v8_0_empirical_open_data.py](./scripts/stage11_v8_route_d/v8_0_empirical_open_data.py)
- [test_v8_0_empirical.py](./scripts/stage11_v8_route_d/tests/test_v8_0_empirical.py)

### Verification

`pytest -v scripts/stage11_v8_route_d/tests/test_v8_0_empirical.py`

**20 passed, 0 failed, exit code 0, 5.19 seconds.**

Tests cover crossing interpolation, strict queue eligibility, exclusion handling, 2,000-draw bootstrap reproducibility, 250-row audit generation, positive and null hazard models, cache replay, and multi-city normalization.

### Schema findings

- **NGSIM:** Peachtree intersection 4 is [unsignalized](https://cts-d10resmod-prd.oit.umn.edu/pdf/cts-12-35.pdf#page=18). Recording periods reuse vehicle IDs and require separate session identities.
- **Hamburg:** Live selection identified 25 distinct eligible movements, including 25 program streams, 24 cycle-second streams and 6 bus-request streams. The [usage guide](https://www.daten-hamburg.de/tlf_public/TLD_UsageGuide_V1.2.pdf) defines car detection as one-second occupancy percentages.
- **Exposure:** Zurich, Berlin and NYC use explicitly labeled `q90_over_q995` ratios. Paris reports record shares and arc shares separately.

### Validation boundary

The implementation and synthetic tests are complete. Full archival reconstruction, manual crossing verification and empirical Hamburg hazard estimation remain pending. Green onsets are trajectory-inferred, and controller termination causes remain unobserved.

Git confirms that only the two whitelisted files were added.

