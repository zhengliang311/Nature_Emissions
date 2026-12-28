# Cycle 2 independent confirmation audit

**Verdict: `fix_required` — 2 P0 and 2 P1 findings. Stage 1B clearance should be withheld.**

Audited commit `b4637e7dfa898bbe13b8b1ef777705cb981fb637` against `563558a`, including both locally regenerated JSON artifacts.

## 1. Independent verification

| Check | Result |
|---|---:|
| Pytest | **153/153 passed**, exit 0 |
| Qualification rerun | **648/648 passed**, exit 0 |
| Differences from saved qualification JSON | **0 fields** |
| Vehicle conservation | 2,916/2,916 |
| Guarded V8 commands | 9,840 |
| Guarded prohibited commands | **0** |
| Native verification engine | libsumo 1.26.0 |

The two JSON artifacts are Git-ignored. I verified their local contents independently. All verification outputs stayed in memory or temporary directories outside the repository. No repository files were modified or server jobs submitted.

## 2. Remaining P0 findings

### P0-02 — Split-lane reconciliation can still accept complete misallocation

**Status: Partially repaired.**

[Runner, lines 323–330 and 710–738](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L710)

The longitudinal-first attribution is correct and agrees with [SUMO 1.26.0's movement ordering](https://github.com/eclipse-sumo/sumo/blob/v1_26_0/src/microsim/MSNet.cpp#L820-L837). The isolated Berlin `24968394#4_1 → _0` regression also passes.

However, `reconcile()` divides split-lane discrepancies by **total network emission mass** whenever `xml_edges` is supplied.

Independent counterexample using the Berlin catchment and identical background emissions:

| Complete wrong-lane transfer | Split-lane relative error | `within_0_2_percent` |
|---|---:|---|
| Isolated transfer | 2.000000 | False |
| Same transfer with 1,000 vehicle-seconds of correctly matched background | 0.0009995 | **True** |

The grouped edge discrepancy remains zero in both cases.

The Cycle 2 implementation follows the global normalization permitted by its repair brief. It nevertheless fails the stronger fail-closed requirement in this confirmation request.

**Required repair:** Independently evaluate discrepancies against each affected split edge’s own emission mass, retaining the existing system-wide reconciliation.

### P0-03 — Ambiguous longitudinal paths still corrupt movement identity

**Status: Partially repaired.**

[Runner, lines 335–352](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L335)

The requested `joinedS_168` regression is genuinely fixed.

| Measurement | Independently verified |
|---|---:|
| Stop-line crossing | 0.060 s |
| Core dwell | 0.080 s |
| Longitudinal receiving-lane dwell | 0.420 s |
| Unresolved transitions | 0 |

However, `_lane_distances()` prefers the observed final lane when competing longitudinal paths have equal lengths. SUMO can enter another lane longitudinally and subsequently change lanes.

**New native counterexample within the same P0-03 defect class:**

At Berlin `joinedS_47`, I reproduced a natural `speedGain` lane change using a one-second step, without issuing speed or lane-change commands.

| Measurement | Native SUMO | Cycle 2 observer |
|---|---|---|
| Signal link | 6 | **7** |
| Longitudinal receiving lane | `307098733_2` | **`307098733_3`** |
| Receiving dwell | 0.112786 s on `_2` | 0.112786 s on `_3` |
| Unresolved transitions | — | **0** |
| Reconciliation | — | **True** |

Native lane-change XML explicitly records `_2 → _3`. Both connectors are 11.10 m long. The corresponding route triple occurs in 493 scheduled 07:00–08:00 departures.

I also reproduced the same defect at the default **0.5-second** step using a controlled lane-change probe on `4782481_2 → 440061668#0`. The observer assigned link 3 instead of link 2.

These are demonstrated implementation errors. Their frequency in the Stage 1B production panel remains unmeasured.

**Required repair:** Resolve ambiguous paths using independent longitudinal movement evidence, such as the pre-step selected connection and native lane-change observations. Mark genuinely unresolved cases explicitly.

## 3. Cycle 1 P1 closure

| Finding | Status | Independent evidence |
|---|---|---|
| P1-06 | **Closed** | `125513` remains present without receiving-lane passage. Previously observed receiving vehicles remain eligible for removal. |
| P1-07 | **Closed** | `gneJ2` phase 2 excludes `387211430#0_2`. Both mixed-detector age probes produce `GAP_OUT_CONFIRMED`. |
| P1-13 | **Closed** | Identical measured phase remaining, timing windows and commands of 8.75 and 5.581395 m/s. Full qualification regeneration exactly matches the saved artifact. |

The detector implementation is consistent with the [SUMO 1.26.0 eligibility rules](https://github.com/eclipse-sumo/sumo/blob/v1_26_0/src/microsim/traffic_lights/MSActuatedTrafficLightLogic.cpp#L257-L424) for the verified cases. Citywide inspection accounted for all 13,676 native loops, with no missing eligible detectors or mismatched controlled-link indices across 5,329 actuated phases.

## 4. Newly identified P1 findings

### P1-14 — Valid reservoir removal crashes libsumo

[Runner, lines 1082, 1161 and 1414](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1082)

The corrected eligibility rule works. Actual removal leaves the vehicle subscription active.

Using the Berlin `4615034#2 → 4615063#2 → 4615063#3` route, the vehicle entered the receiving region, reached the exit and stalled. Removal occurred at 3.5 s. The next native simulation step failed:

```text
libsumo.libsumo.TraCIException: Vehicle 'probe' is not known.
```

The in-memory comparison issuing `vehicle.unsubscribe(vid)` before removal completed successfully. The existing regression uses a mocked removal API and misses this failure.

**Required repair:** Unsubscribe before removal and add a native regression that advances beyond the removal step.

### P1-15 — JSON event export can discard a completed run

[Runner, lines 1498–1502 and 1588–1590](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1498)

The new CLI permits omitted `out_json` and returns results through standard output. With `export_event_trace=true`, the simulation completes and subsequently fails with:

```text
KeyError: 'out_json'
```

I reproduced this using a live `--config-json` fixture with `ALL_SIGNALIZED`. No result reached standard output. Supplying an explicit event-trace path succeeded.

**Required repair:** Require an explicit event-trace destination before simulation when `out_json` is absent, or supply a defined destination.

## 5. Production runner controls

The remaining audited controls passed their independent checks.

| Control | Result |
|---|---|
| Six fleet profiles | All reconciled across both accounting windows |
| Cross-run fleet isolation | Default results reproduced exactly after cycling through every profile |
| Penetration and compliance | Deterministic under reversed vehicle ordering |
| Execution noise | Zero preserves commands, nonzero preserves untreated `no_eco` |
| Teleport and rerouting options | Correct flag forwarding and CLI overrides |
| `ALL_SIGNALIZED` | 8,013 approaches, 2,344 signals |
| Negative-edge JSON configuration | Live execution passed |
| Missing or incorrect catchment identity | Rejected |
| Polygon filtering | Preserved non-polygon stop and signal files |

Maximum observed CO₂ or signed-electricity relative discrepancy across the six fleet fixtures was **6.68 × 10⁻¹³**.

## 6. Hamburg empirical verification

[Hamburg summary](E:/papers/Nature_Emissions/05_experiment_runs/stage11_v8_route_d/stage0b_empirical/hamburg_frost_14d_ampeak/hamburg_summary.json)

Independent reconstruction from the local compressed observation cache and a separate clustered logistic regression reproduced the reported estimates.

| Measurement | Verified result |
|---|---:|
| `truncated_by_obs_cap` | **false** |
| `movements_with_risk` | **25** |
| `covered_days` | **8** |
| Maximum observations per stream-window | 2,602 / 8,000 |
| Risk rows | 588,574 |
| Termination events | 12,001 |
| `result_time_after_grid_count` | 108,040 (18.36%) |
| Missing result times | 0 |
| Movement-day clusters | 200 |
| Hazard log-odds coefficient | 0.000640778 |
| Clustered SE | 0.000198328 |
| 95% CI | [0.000249684, 0.001031872] |
| Two-sided p-value | 0.001444 |

**Hamburg passes the requested verification.** December 15–20 contained no observations. December 21–28 supplied the eight covered dates. The delay count is transparently reported. Five movement pairs share identical signal histories, which limits assumptions about cluster independence.

## Final disposition

The qualification artifact and Hamburg estimates are verified. Both original P0 regression examples now pass, but the broader spatial reconciliation and movement-identification requirements remain unsatisfied. The two additional P1 failures are independently reproducible.

```json
{
  "P0 count": 2,
  "P1 count": 2,
  "closed_p0": [],
  "closed_p1": ["P1-06", "P1-07", "P1-13"],
  "new_p0": [],
  "new_p1": ["P1-14", "P1-15"],
  "verdict": "fix_required"
}
```