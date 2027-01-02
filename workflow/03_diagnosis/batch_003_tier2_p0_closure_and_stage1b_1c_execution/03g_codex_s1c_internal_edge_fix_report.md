**Fixed and verified locally with SUMO 1.25.0. All 140 accounting tests passed.**

## 1. Root cause

SUMO silently removes the `MSMeanData` movement reminder when a vehicle enters a lane with exactly zero computed occupancy time.

Junction `610197930` has a single 2.28 m left-turn connector, preceded and followed by 0.20 m external links. There is no intermediate junction split on the target connector.

The local reproduction established the following sequence.

1. A vehicle enters `:610197930_4_0` at **5.5276 m/s**, with position `1.6653345369377348e-16` m.
2. Floating-point arithmetic makes SUMO’s calculated entry time exactly 0.5 s.
3. `MSMeanData::notifyMove` calculates zero occupancy and returns false. `MSVehicle::workOnMoveReminders` subsequently erases the reminder.
4. Subsequent emissions on that lane disappear from both XML outputs. `tripinfo` continues recording them.

This follows the SUMO 1.25 implementations of [MSMeanData](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/output/MSMeanData.cpp#L87-L165) and [MSVehicle](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/MSVehicle.cpp#L1152-L1175).

### Local reproduction

| Measurement | Result |
|---|---:|
| Live connector CO₂ | 283.179019 mg |
| XML edgeData CO₂ | 0 mg |
| XML laneData CO₂ | 0 mg |
| Missing exit duration | 0.190909091 s |
| Live lifetime CO₂ | 17,357.77988517553 mg |
| Tripinfo lifetime CO₂ | 17,357.77988517550 mg |
| Corrected edge relative error | **0** |
| Maximum grouped-edge relative error | **9.32 × 10⁻¹¹** |

The reproduction also confirmed that a slower vehicle entering at the same tiny position retains its reminder. Consequently, a simple position tolerance would produce incorrect corrections.

## 2. Implementation

Only the two whitelisted files were modified.

| File | Modified lines |
|---|---|
| [v8_2_catchment_observer_and_runner.py](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py) | 332, 821, 828–829, 837, 1372, 1423–1432, 1463–1464, 1530, 1554–1564, 1579, 1660, 1664, 1762–1766, 1778, 1784–1785, 1876, 1972 |
| [test_v8_2_accounting.py](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py#L2099) | 2099–2209 |

The correction tracks discarded reminders using observed movement and SUMO’s exact arithmetic. It accounts for subsequent movement, waiting and terminal intervals, prevents overlapping corrections, and requires successful tripinfo conservation.

## 3. Verification

| Check | Result |
|---|---|
| Full accounting pytest suite | **140 passed, 0 failed, 0 skipped** |
| Runtime | 254.87 s |
| `git diff --check` | Exit 0 |
| Reconciliation threshold | Unchanged at `0.002` |
| `catchment_sha256` | Unchanged |
| Controller and traffic physics | Unchanged |
| Existing `ACCOUNTING_V2` guards | Preserved |

The regression also verifies that deliberately adding 10 mg to the affected XML edge still triggers rejection.

**Remaining verification boundary.** The historical `t50378` discrepancy after its existing short-exit correction is 278.338617 mg. The local reproduction establishes the exact omission mechanism with controlled post-entry speeds. The archived probe lacks the full subsequent trajectory needed to reproduce that historical mass numerically. The three HPC runs have not been rerun, so the recorded Stage 1C result remains **589/592** pending revalidation.

