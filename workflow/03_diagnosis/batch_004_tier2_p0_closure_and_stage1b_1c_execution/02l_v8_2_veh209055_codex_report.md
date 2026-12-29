Fixed in both whitelisted files. **162/162 tests passed** using local `libsumo 1.25.0`. Python 3.10 syntax checks passed.

### Verified SUMO mechanism

SUMO clips the emergency stop while retaining the original displacement. The rear bumper keeps the upstream reminder active, and the reconstructed front position causes a second apparent crossing before the lateral lane change.

The measured pre-clip speed was 6.696 m/s. SUMO evaluated the upstream emissions at **3.348 m/s**, producing the following exact observations.

| Lane | CO₂ (mg) | NOₓ (mg) | PM₁₀ (mg) |
|---|---:|---:|---:|
| `e0_1` | 741.385423 | 2.652679 | 0.224052 |
| `e1_1` | 0 | 0 | 0 |
| `e1_0` | 0 | 0 | 0 |

Confirmed against [MSVehicle.cpp:4690–4799](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/MSVehicle.cpp#L4690-L4799) and [MSMeanData_Emissions.cpp:71–82](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/output/MSMeanData_Emissions.cpp#L71-L82).

### Fix and verification

[LiveLedger lines 1559–1624](scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1559) reconstruct the upstream correction from live kinematics, warning offsets and `emissionsDrivingCycle`. V1 remains untouched.

The [new regression test](scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py#L610) passed both windows.

- V2 reconciliation **PASS**
- Maximum corrected error `8.82e-5`
- Maximum uncorrected sibling error `0`
- Tripinfo conservation **2/2 PASS**
- Existing [sibling counterexample](scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py#L1490) still rejects at exactly `2.0`.

Validation was local. The Slurm canary has not been rerun.

