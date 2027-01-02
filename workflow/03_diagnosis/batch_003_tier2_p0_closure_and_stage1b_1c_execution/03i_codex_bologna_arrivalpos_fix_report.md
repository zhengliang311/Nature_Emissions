## Fix completed and verified

**148 tests passed, 0 failed, 0 skipped** using live `libsumo` 1.25.0. Both pytest and `git diff --check` exited 0.

### 1. Confirmed root cause

`LiveLedger.finish_trips()` underestimated arrival-step emissions by truncating movement at the requested `arrivalPos`.

SUMO 1.25.0 implements three distinct behaviors.

- [MSBaseVehicle](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/MSBaseVehicle.cpp#L1228-L1249) resolves `arrivalPos="-1"` to `lane.length - 1 m`.
- [MSVehicle](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/MSVehicle.cpp#L4863-L4871) advances the vehicle through its Euler displacement. [MSDevice_Tripinfo](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/devices/MSDevice_Tripinfo.cpp#L260-L281) reports the requested position despite overshoot.
- [MSMeanData](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/output/MSMeanData.cpp#L95-L154) integrates the vehicle front's actual time on the lane, clipping at the physical lane boundary. The [emissions device](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/devices/MSDevice_Emissions.cpp#L123-L126) independently integrates the full tick.

### 2. Exact live reproduction

100 m lane, 10 m/s, `arrivalPos="-1"` resolved to **99 m**. Ordinary and split edges produced identical results.

All emissions below are arrival-step CO₂ in mg.

| Step (s) | Previous position (m) | Euler newPos (m) | Old → corrected dt (s) | Old live | Corrected live | XML | Tripinfo |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 97 | 107 | 0.20 → 0.30 | 341.632 | 512.448 | 512.448 | 1708.160 |
| 0.5 | 97 | 102 | 0.20 → 0.30 | 341.632 | 512.448 | 512.448 | 854.080 |
| 1.0 | 89.5 | 99.5 | 0.95 → 1.00 | 1622.752 | 1708.160 | 1708.160 | 1708.160 |
| 0.5 | 94.5 | 99.5 | 0.45 → 0.50 | 768.672 | 854.080 | 854.080 | 854.080 |

This confirms the missing 0.1 s when the vehicle crosses the lane end, explaining the direction and localization of the Bologna discrepancy.

### 3. Exact modifications

Only the two whitelisted files were edited.

| File | Modified lines | Change |
|---|---|---|
| [v8_2_catchment_observer_and_runner.py](./scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1861) | 1847, 1861–1870 | Reconstruct terminal Euler displacement, preserve upstream distances and clip at the physical lane end. |
| [test_v8_2_accounting.py](./scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py#L1687) | 865, 1687–1750 | Correct the explanatory comment and add eight deterministic live regression cases. |

The new tests cover `-1`, interior `50`, and `max`, both step lengths, ordinary and split edges, and outside-zone reconciliation.

### 4. Validation

| Check | Result |
|---|---|
| New regressions before fix | 6 failed, 2 passed |
| New regressions after fix | **8 passed** |
| Full accounting suite | **148 passed, 0 failed, 0 skipped** |
| Pytest runtime | 227.36 s |
| Berlin early-arrival split stub | Passed |
| New regression maximum tripinfo relative error | 3.52 × 10⁻⁷ |
| Multi-lane crossing maximum grouped error | 6.31 × 10⁻¹⁵ |
| `git diff --check` | Exit 0 |

**All scientific safeguards remain unchanged.** The `0.002` tolerance, `catchment_sha256`, ACCOUNTING_V2 guards, independent lifetime verification, controllers and traffic physics are untouched.

An additional single-movement probe exposed an existing PMx CSV rounding error of `1.76 × 10⁻⁶` in the independent lifetime calculation. Spatial emissions reconciled exactly, and the full-trip regressions satisfy the requested `1e-6` criterion.

**Bologna status:** The mechanism is reproduced and corrected locally. The 97 previously failing HPC trials have not been rerun, so their recovery remains unverified.