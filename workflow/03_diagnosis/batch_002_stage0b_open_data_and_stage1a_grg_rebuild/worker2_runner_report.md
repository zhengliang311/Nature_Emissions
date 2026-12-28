Implemented **Stage 1A Module 2** in exactly the two authorized files.

| File | Lines |
|---|---:|
| [Runner and observer](./scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py) | 1,089 |
| [Accounting tests](./scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py) | 411 |
| **Total** | **1,500** |

### Verification

**17 passed, 0 failed, 0 skipped.** Exit code 0. Three libsumo SWIG deprecation warnings.

The requested pytest command completed successfully, including live SUMO checks.

| Live synthetic baseline | Fixed window | Complete clearance |
|---|---:|---:|
| CO₂ relative error | 1.48 × 10⁻¹⁶ | 2.79 × 10⁻¹⁵ |
| Signed electricity relative error | 5.93 × 10⁻¹³ | 1.25 × 10⁻¹⁴ |
| MFD anomalies | 0 | 0 |

All three vehicles completed by 69.5 seconds, with zero collisions and teleports. The targeted detector-call restoration extended the specified phase from 5 to 8 seconds.

### Findings

- Corrected partial arrival-step emissions and spatial allocation across edge boundaries.
- Verified Worker 1’s current GRG interface read-only under native and replayed signals.
- XML edge-interval aggregation can cancel motoring against regeneration. The runner explicitly labels XML gross and regenerative components as lower bounds and retains the full signed vehicle-step decomposition.

Treatment runs require the paired baseline’s `catchment_sha256`. The real-corridor canary and scientific qualification remain pending.

Git status confirms only the two whitelisted files were created. No server jobs were submitted.

