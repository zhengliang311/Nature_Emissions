# Tier-L forensic audit — **HOLD**

**Commit:** `7cb971c6feefefa1e2ea9371c0a7853e95e98b8e`

I ran `git show 7cb971c`, inspected every modified line in both Python files, cross-checked the SUMO 1.25.0 C++ implementation, and performed read-only, in-memory accounting checks.

**No P0 integrity violation was found. Two P1 accounting defects and two P2 findings remain.**

## 1. Scientific integrity

| Audit item | Verdict |
|---|---|
| Reconciliation threshold of 0.002 | **PASS** — unchanged across all metrics |
| XML-fitted correction or empirical fudge factor | **PASS** — none introduced |
| `collisions_total`, `teleports_total`, teleported ticks | **PASS** — unchanged |
| Traffic physics and production SUMO flags | **PASS** — unchanged |
| `catchment_sha256` and `ACCOUNTING_VERSION` | **PASS** — unchanged |
| Python 3.10 syntax compatibility | **PASS** — both files parsed successfully |
| TraCI/libsumo connection lifecycle | **PASS** — sequential execution, proper closure |
| Teleport accounting completeness | **HOLD** |

The primary diagnosis is correct. SUMO registers the first successor's lane-0 reminder before selecting the physical reinsertion lane. Subsequent virtual edges use the first permitted lane. Physical teleport insertion deliberately skips reminder registration. The implementation follows these rules correctly under fixed lane permissions. [MSVehicleTransfer.cpp](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/MSVehicleTransfer.cpp#L64-L74) · [MSVehicle.cpp](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/MSVehicle.cpp#L5698-L5707)

## 2. Concrete findings

### P1-01 — Teleport and emergency-stop corrections interfere

[Observer lines 1444–1464](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1444), [1833–1836](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1833), [1847–1881](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1847).

When a reinserted vehicle retains a virtual sibling's reminder and subsequently encounters emergency clipping on a downstream short lane, both corrections operate independently on the upstream sample.

SUMO retains the reminder across junction crossings and evaluates the clipped movement using its mean front speed. [MSMeanData.cpp](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/output/MSMeanData.cpp#L254-L265) · [MSMeanData_Emissions.cpp](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/output/MSMeanData_Emissions.cpp#L71-L82)

My in-memory composition check used the retained SUMO 1.25.0 emergency-stop fixture's measured rates.

| CO₂ (mg) | Correct allocation | Patched allocation |
|---|---:|---:|
| Virtual sibling | 0 | 235.749819 |
| Physical lane | 557.142857 | 321.393039 |
| Edge total | 557.142857 | 557.142857 |

The grouped-edge relative error was approximately `6.58e-14`, while the split-edge relative error reached **0.8462814**. V2 failed.

**Required fix:** Compose the emergency-stop adjustment with the actual virtual reminder's sampled mass. Add a combined teleport-and-clipping regression.

### P1-02 — Missing detector registration across warmup on ordinary edges

[Observer lines 1504–1509](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1504).

The following condition returns prematurely.

```python
if t < self.start or edge not in self.net["split_edges"]:
    return None
if entered < self.start:
    return ""
```

A vehicle can enter a virtual edge before scoring begins and physically reinsert afterward. SUMO initializes MeanData at the scoring boundary and attaches reminders to vehicles physically present on lanes. The off-road vehicle misses registration, including for ordinary `edgeData`. [Detector initialization](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/output/MSMeanData.cpp#L762-L765) · [Lane registration](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/MSLane.cpp#L360-L367)

My in-memory check produced:

| Reinsertion edge | Missing sample restored | V2 |
|---|---|---|
| Split edge | Yes | PASS |
| Ordinary edge | No | FAIL |

The existing blocked-collision fixture already provides a relevant timeline, with teleportation from `0.5 s` through `6.0 s`. Starting scoring at `2.0 s` exercises this condition.

**Required fix:** Handle missing detector registration before excluding non-split edges. Record the one-sided restoration separately from zero-sum sibling transfers.

### P2-01 — Submillisecond terminal overshoot is missed

[Observer lines 1457–1459](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1457), [1957–1983](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1957).

`_transfer_teleport` suppresses submillisecond exits only when `len(parts) > 1`.

A direct terminal overshoot can have one segment. For a vehicle reinserted at 5 m on a 5.01 m final lane and moving at 16 m/s, the remaining duration is `0.000625 s`.

SUMO discards that sample under its numerical epsilon rule. The patched code still subtracts mass from the virtual lane. [SUMO exit sampling](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/output/MSMeanData.cpp#L142-L154)

The in-memory terminal check passed tripinfo conservation and failed V2.

**Required fix:** Recognize terminal lane-end overshoot explicitly and apply the existing short-exit treatment.

### P2-02 — Native replay can use a different SUMO version

[Observer lines 1776–1796](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1776).

The current default local environment resolves to:

- Embedded `libsumo` — **1.26.0**
- External `sumo.exe` selected for rate replay — **1.25.0**

The connection lifecycle is correct. However, `_teleport_rates` can evaluate saved kinematics using a different native version from the traffic engine.

The retained regression artifacts identify their traffic engine as 1.25.0, so this finding does not invalidate those artifacts. No numerical discrepancy from version mixing was established.

**Required fix:** Ensure the execution environment supplies matching embedded and external SUMO versions.

## 3. Function-level assessment

| Function | Assessment |
|---|---|
| `_teleport_reminder` | Correct initial and continued virtual-lane selection. Warmup defect remains. |
| `_transfer_teleport` | Correct ordinary movement, lateral changes and partial exits. Two exceptional movement interactions remain. |
| `_teleport_rates` | Deterministic kinematic replay. No XML residual fitting. Version consistency needs attention. |
| `_finish_offroad_entries` | Correct retained lifetime references and precision selection. No independent defect identified. |

The new terminal transfer derives its rates independently from saved kinematics. The pre-existing physical arrival residual and HBEFA4 cutoff validation remain unchanged.

## 4. Verification boundary

- The retained five new regression outputs each recorded **one collision and one teleport**.
- The retained direct-arrival fixture confirms physical arrival on `out_1` with **8,196.173 mg CO₂** attributed to `out_0`.
- The multi-edge continuation and subsequent lateral-change logic passed an in-memory state-transition check.
- Both Python files passed Python 3.10 grammar parsing under Python 3.13. Actual Python 3.10 execution remains unverified.
- The reported **153 pytest passes** were not independently rerun. No simulation was launched, and no files were modified.

The commit also contains two Markdown additions beyond the two Python files, contrary to the accompanying report's statement that only two files changed.

## Final verdict

**HOLD for general accounting acceptance.**

The Munich teleport-reminder diagnosis is credible, and the patch preserves the scientific integrity constraints. The two P1 defects prevent unconditional acceptance because they can produce incorrect spatial reconciliation despite valid physical accounting.

Neither defect has been demonstrated in the original Munich run. Its resolution remains unverified until the corrected implementation is evaluated against that run.

