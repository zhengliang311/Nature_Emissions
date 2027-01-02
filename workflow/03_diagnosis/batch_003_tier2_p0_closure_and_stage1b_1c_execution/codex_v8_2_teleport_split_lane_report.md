## Verified root cause

Reproduced locally on **Eclipse SUMO 1.25.0**.

SUMO registers the successor edge’s lane-0 MeanData reminder before selecting the physical reinsertion lane. When reinsertion selects lane 1, SUMO retains lane 0’s reminder until a subsequent lane change or edge exit.

The fixture recorded **8,196.173 mg CO₂** physically on lane 1 but attributed it to lane 0 in XML. Edge totals remained correct.

The observer correctly refreshed `previous`, transitions and planned links. The Munich audit maxima independently reconstruct the reported split-edge error of `0.00365969`.

[SUMO transfer source](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/MSVehicleTransfer.cpp#L64-L74) · [Reinsertion source](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/MSVehicle.cpp#L5694-L5707)

## Fix implemented

Only the two authorized files changed.

- [Observer and runner](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py) tracks the virtual reminder and applies deterministic signed XML-side lane corrections, including partial exits and terminal movements.
- [Accounting tests](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py) adds five live regression cases covering lateral movement, delayed reinsertion, submillisecond exits, regenerative braking and direct arrival.

All thresholds, event counters, traffic simulation flags, catchment identity and accounting version remain unchanged.

## Verification

| Check | Result |
|---|---|
| Full accounting suite | **153 passed** |
| New regression cases | **5 passed** |
| V2 edge and split-lane errors | ≤ 1e-6 |
| Python 3.10 AST compatibility | PASS |
| Git diff whitespace check | PASS |

The original Munich run was not rerun. Its reported discrepancy is consistent with the verified mechanism.

