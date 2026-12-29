**Fixed both accounting mechanisms under `ebb77e4`. All 139 accounting tests passed using libsumo 1.25.0.** Only the two whitelisted files changed. All reconciliation thresholds and `--precision 10` remain intact.

## Findings and corrections

### 1. BEV and multiple emergency stops

Reproduced vehicle `122269` on the real Berlin network at `25699.5 s`, including its recorded speed and `0.1085775233 s` connector duration.

The native electricity calculations confirmed the following.

| Speed (m/s) | Acceleration (m/s²) | Electricity per tick (Wh) |
|---:|---:|---:|
| 2.837290 | 0 | **0.4645522863** |
| 2.837290 | −11.349158 | −7.9009 |
| 5.674579 | 0 | 0.5331 |

The first calculation matches SUMO's [MeanData emissions implementation](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/output/MSMeanData_Emissions.cpp#L71-L82).

The defect was spatial attribution. Emergency clipping can move the reconstructed starting position behind the entire connector. A preceding lateral movement can also clear the upstream measurement reminder.

The correction now handles both situations. This explains the BEV discrepancy, `pure_red`'s approximately 780 mg CO₂ overcorrection, and `queue_di`'s different relative errors between windows.

The five-vehicle native regression passed both windows with maximum corrected error **3.33 × 10⁻⁹**.

### 2. `188865514#1`

The real network contains two **0.20 m** lanes on this edge.

SUMO [accepts arrivals up to 0.1 m early](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/MSVehicle.cpp#L1125-L1130), while [tripinfo records the requested arrival position](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/devices/MSDevice_Tripinfo.cpp#L273-L280).

The previous calculation redistributed the resulting distance shortfall across preceding lanes. This reproduced a **0.0037065** local discrepancy while preserving system-wide mass.

The fix assigns the shortfall exclusively to the terminal lane. The new regression also exercises a submillisecond sibling exit. Both windows pass with split-edge errors below `1e-7`.

## Exact verification outputs

```powershell
pytest scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py -q
```

```text
........................................................................ [ 51%]
...................................................................      [100%]
139 passed in 197.23s (0:03:17)
```

```powershell
git -c safe.directory=E:/papers/Nature_Emissions -c core.fscache=false diff --stat
```

```text
 .../tests/test_v8_2_accounting.py                  | 152 +++++++++++++++++++++
 .../v8_2_catchment_observer_and_runner.py          |  21 ++-
 2 files changed, 166 insertions(+), 7 deletions(-)
```

```powershell
git -c safe.directory=E:/papers/Nature_Emissions -c core.fscache=false diff --check
```

No output. Exit code `0`.

All three commands exited `0`. Git index preloading was disabled process-locally to resolve permission warnings on unrelated files.

## Remaining verification

I inspected all seven saved HPC run summaries and verified both mechanisms through native micro-harnesses. The seven original tournament runs have not been rerun.

**The verified historical count remains 1,228/1,235.** Confirming 1,235/1,235 requires rerunning those seven cases with the corrected implementation.

