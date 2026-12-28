# Tier-L confirmation audit — Cycle 1

**Verdict: `fix_required` — 2 remaining P0s and 3 P1s, including one newly identified P1.**

Commit `563558a` fixes all eight original regression examples. However, two additional Berlin counterexamples expose incomplete repairs to P0-02 and P0-03. I would withhold Stage 1B clearance until these are resolved.

## 1. Independent verification

| Verification | Result |
|---|---:|
| Non-live pytest cases executed with in-memory filesystem fixtures | 122/122 passed |
| Live SUMO tests excluded by read-only scope | 6 |
| Qualification records independently reconciled | 648/648 |
| Unique strategy × mode × offset combinations | 648 |
| Vehicle arrivals | 2,916/2,916 |
| Guarded V8 qualification cases | 288 |
| Guarded commands | 9,840 |
| Guarded red accelerations | 0 |
| Guarded yellow commands | 0 |
| Recorded prohibited commands | 0 |

The qualification ledger is internally consistent. Historical comparator violations remain preserved.

Source references below use [W1 — controllers](scripts/stage11_v8_route_d/v8_1_controllers_and_qualification.py), [W2 — runner](scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py), [E — empirical analysis](scripts/stage11_v8_route_d/v8_0_empirical_open_data.py), and [NET — Berlin network](04_simulation_assets/sumo/berlin_mitte_best/berlin.net.xml).

## 2. P0 confirmation

| ID | Status | Independent finding |
|---|---|---|
| P0-01 | **Closed** | The 11.175 m/s GLOSA proposal violates the uncertainty-adjusted 3 s gap and is rejected, including delayed delivery. W1:238–264,586–610. |
| P0-02 | **Open** | Directed masks and connectivity-sensitive digests work. Lane-change emissions remain spatially incorrect. |
| P0-03 | **Open** | The original double crossing passes. A crossing followed by a lane change within the same step can still disappear. |
| P0-04 | **Closed** | All 22,853 Berlin signalized lane-to-lane movement identities are unique. Alternative branches retain separate discharge counts and targeted restoration. |
| P0-05 | **Closed** | Actual Berlin filtering retained 16,126 private vehicles and 150 bus departures. It excluded 9,840 private and 72 bus departures between 08:00 and 08:30, including the exact boundary. W2:1070–1175. |
| P0-06 | **Closed** | `joinedS_65` repeated vectors retain phase identity, elapsed time and native switch timing through replay. |
| P0-07 | **Closed** | Real GRG dispatch produced 7.25 m/s on red, release on yellow and 12 m/s on green. W2:842–845. |
| P0-08 | **Closed** | Missing-leader reconstruction produces exactly 10 startup and 3 saturated headways. Rank 5 is correctly classified. E:800–807. |

### P0-02 — Lane-change emissions are assigned to the wrong spatial zone

**W2:239–244,498–519,554–569,942–949.**

The directed catchment construction itself passes. With `4724895#0` controlled, swapping the actual `437191430_0/1` connections changes upstream membership and the digest.

The remaining defect is this assumption in `_lane_distances`:

```python
if net["lane_edges"][start] == net["lane_edges"][end]:
    # SUMO performs lateral changes before longitudinal motion.
    return [(end, max(0., current.pos - previous.pos))]
```

The installed SUMO version is 1.26.0. Its [simulation implementation](https://github.com/eclipse-sumo/sumo/blob/v1_26_0/src/microsim/MSNet.cpp#L820-L837) executes longitudinal movement before lane changes.

I identified a reachable Berlin example with `188283090#0` controlled.

- `24968394#4_1` belongs outside the catchment.
- `24968394#4_0` belongs inside the catchment ring.
- 33 scheduled morning routes enter through lane 1 and require lane 0 for their next movement. NET:632185–632186,1055401,1069058.

An in-memory `LiveLedger.step` probe using 1,000 mg/s CO₂ and −2 Wh/s over 0.5 s produced the following allocation.

| Quantity | Correct movement order | W2 |
|---|---:|---:|
| Outside CO₂ | 500 mg | 0 |
| Catchment-ring CO₂ | 0 | 500 mg |
| Outside electricity | −1 Wh | 0 |
| Catchment-ring electricity | 0 | −1 Wh |
| System CO₂ | 500 mg | 500 mg |

**The reconciliation still returned `within_0_2_percent=True`**, with every reported discrepancy equal to zero. Its edge-level aggregation cannot detect transfers between lanes of the same edge.

**Required repair:** Assign longitudinal emissions to the pre-lane-change lane and reconcile split-edge spatial groups against their corresponding XML lane totals.

### P0-03 — A short-link crossing still disappears after a lateral change

**W2:239–275,415–459,942–949.**

The original `188283090#2` regression genuinely passes. Both crossings occur at 0.100 and 0.318 s, and core dwell is 0.298 s.

A second Berlin example exposes the remaining failure at `joinedS_168`.

| Segment | Geometry |
|---|---:|
| `-438644356#1_1` | 16.51 m |
| `:4363544528_2_1` | 0.25 m |
| `-438644356#0_1` | 98.40 m |

NET:315079,548815–548820,737845–737849,1010265–1010267.

Eleven scheduled morning routes enter this sequence through a connection requiring lane 1 and subsequently need lane 0.

With 0.75 m remaining before the stop line, speed 12.5 m/s and a 0.5 s step, I reproduced the following results using the actual Berlin graph and observer.

| Post-step observation | Crossings recorded | Core dwell |
|---|---:|---:|
| Remains on receiving lane 1 | 1 at 0.060 s | 0.080 s |
| Changes to receiving lane 0 | **0** | **0 s** |

The second case increments `unresolved_lane_transitions` and assigns the entire interval to the final lane. The crossing disappears because the directed search requires the observed destination lane to be directly reachable through longitudinal connections.

SUMO permits newly integrated vehicles to participate in the subsequent lane-changing stage. [SUMO edge-control implementation](https://github.com/eclipse-sumo/sumo/blob/v1_26_0/src/microsim/MSEdgeControl.cpp#L238-L278).

**Required repair:** Resolve the longitudinal receiving lane before applying the observed lateral transition. Preserve the crossed movement and its interpolated time.

I found no additional independent P0 outside these two accounting defects.

## 3. P1 confirmation

| ID | Status | Finding |
|---|---|---|
| P1-01 | Closed | Pending release survives temporary disappearance. W2:882–888. |
| P1-02 | Closed at implementation level | Matching helper and empirical telemetry work. Actual qualification remains unmatched. |
| P1-03 | Closed | All four controller settings propagate through configuration and CLI. |
| P1-04 | Closed | Diagnostic `no_eco` requires baseline identity. |
| P1-05 | Closed | Plain and gzip JSON replay both pass. |
| P1-06 | **Open** | Reservoir mode can remove unrelated newly inserted vehicles. |
| P1-07 | **Open** | Phase termination still incorporates detectors that cannot actuate the phase. |
| P1-08 | Closed | PT remains unknown before its first observation. Reporting delays are explicitly audited. |
| P1-09 | Closed at implementation level | Daily windows, coverage reporting and cap detection work. Actual 14-day coverage remains incomplete. |
| P1-10 | Closed | Negative Berlin edge IDs pass direct, CSV and file-based parsing. |
| P1-11 | Closed | SUMO summary, statistics and tripinfo paths are isolated per run. |
| P1-12 | Closed | Lane sorting, suffix queue counts and cached V7 pooling eliminate the reported quadratic searches. |

### P1-06 — Reservoir removal still contaminates demand

**W2:173–204,890–896 · `test_v8_2_accounting.py`:401–415.**

The original `-4500154_0` receiving-lane error is fixed.

The replacement still removes vehicles solely from their current exit-lane membership and speed. With `188283090#0` controlled, six actual morning vehicles begin their routes on designated reservoir exit `4615063#2_0`.

Vehicle `125513`, departing at 25,212 s, is one example. Its route begins at decompressed `mitte.rou.gz`:58931–58932. SUMO's [default departure speed](https://eclipse.dev/sumo/docs/Definition_of_Vehicles,_Vehicle_Types,_and_Routes.html#departspeed) is zero.

An in-memory first-observation probe removed this vehicle immediately, before any junction crossing.

Require an observed receiving-to-exit passage before reservoir removal.

### P1-07 — Detector eligibility remains incorrect

**W2:278–294,389–400.**

Explicit phase extensions are correctly distinguished. However, the observer selects a lane whenever **any** movement on it is green.

At Berlin `gneJ2`, phase 2, lane `387211430#0_2` serves links 10 and 11, displaying red and green respectively. NET:737255,1090602–1090603.

Under the default [SUMO detector eligibility rules](https://eclipse.dev/sumo/docs/Simulation/Traffic_Lights.html#detectors), that mixed lane cannot control this phase.

Holding the eligible detector's age at 3.5 s and changing only the ineligible detector's age reproduced:

| Ineligible detector age | W2 termination |
|---:|---|
| 3.5 s | `GAP_OUT_CONFIRMED` |
| 1.0 s | `INTERMEDIATE_DURATION` |

Termination attribution must use the phase's actual controlling detectors.

### P1-13 — New qualification-to-runner timing discrepancy

**W1:659–664 · W2:741–745.**

The repaired runner passes measured remaining phase time into `compute_movement_phase_windows`. The qualification observer still omits that argument.

Using the installed SUMO cross fixture and identical synthetic actuated observations:

| Quantity | Qualification | Runner |
|---|---:|---:|
| Phase 8 elapsed | 28.5 s | 28.5 s |
| Observed remaining | 2.5 s | 2.5 s |
| Computed usable green remaining | 0 s | 2.5 s |
| `glidepath_ead_v8` command | Abstain | 8.75 m/s |

A corresponding red-phase probe also produced GRG abstention in qualification and a 5.5814 m/s command in the runner.

The saved qualification remains internally consistent, but its timing path does not fully represent production dispatch.

## 4. Qualification and empirical evidence boundaries

The withholding helper correctly calculates the matched keep probability.

| Arm | Eligible red steps | Commands | Advisory rate |
|---|---:|---:|---:|
| GRG | 6,943 | 1,767 | 25.4501% |
| Plain red | 6,943 | 1,775 | 25.5653% |
| Withholding | 6,943 | 814 | 11.7240% |

The calibrated keep probability is **0.995493**. The supplied qualification used 0.5. Frequency-matched performance remains unverified.

For Hamburg movement 43, independent cache reconstruction yielded:

| Evidence | Rolling cache | Daily AM-peak cache |
|---|---:|---:|
| Covered UTC dates | 2 | 8 |
| Overlap hours | 22.73 | 15.80 |
| Risk rows | 44,663 | 30,639 |
| Initially unknown PT rows | 942 | 1,230 |
| Delayed car reports | 13,111 | 8,038 |

The daily cache contains six empty requested mornings. The repaired coverage mechanism exposes this limitation correctly.

This audit was read-only. No files were modified, simulations launched, server jobs submitted or empirical observations downloaded. The additional Berlin failures were reproduced using actual network geometry and schedules with controlled in-memory vehicle and detector observations.

## 5. Final verdict

Six original P0s are closed. Two require further repair. Ten original P1 implementation repairs pass, two remain open, and one new P1 affects qualification fidelity.

```json
{
  "P0 count": 2,
  "P1 count": 3,
  "closed_p0": [
    "P0-01",
    "P0-04",
    "P0-05",
    "P0-06",
    "P0-07",
    "P0-08"
  ],
  "remaining_p0": [
    "P0-02",
    "P0-03"
  ],
  "remaining_p1": [
    "P1-06",
    "P1-07",
    "P1-13"
  ],
  "verdict": "fix_required"
}
```