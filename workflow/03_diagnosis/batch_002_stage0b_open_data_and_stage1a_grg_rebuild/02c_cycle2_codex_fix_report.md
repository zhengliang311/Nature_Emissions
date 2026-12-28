**Cycle 2 complete. All five reported defects are resolved in local confirmation testing.**

| Verification | Result |
|---|---:|
| Remaining P0 findings | **0** |
| Remaining P1 findings | **0** |
| Pytest | **153/153 PASS** |
| Qualification | **648/648 PASS** |
| Guarded V8 commands | 9,840 |
| Red accelerations | **0** |
| Yellow commands | **0** |
| Non-red commands | **0** |

### Live SUMO 1.26.0 verification

| Finding | Verified result |
|---|---|
| P0-02 | `24968394#4_1` received all 898.4 mg CO₂, `_0` received zero. Deliberate misallocation produced split-lane error 2.0 and failed reconciliation. |
| P0-03 | `joinedS_168` crossing at 0.060 s, core dwell 0.080 s, receiving-lane dwell 0.420 s, zero unresolved transitions. |
| P1-06 | Newly departing `125513` retained. Stalled vehicles with observed receiving-lane passage removed. |
| P1-07 | Both mixed-lane detector ages produced `GAP_OUT_CONFIRMED`. The eligible detector independently extended the phase. |
| P1-13 | Qualification and production produced identical timing and commands of 8.75 and 5.581395 m/s. |

Detector eligibility follows the [SUMO 1.26.0 implementation](https://github.com/eclipse-sumo/sumo/blob/v1_26_0/src/microsim/traffic_lights/MSActuatedTrafficLightLogic.cpp#L257-L424).

### Production runner

All requested controls are implemented, including the six fleet profiles, deterministic participation, execution noise, teleport settings, rerouting, `ALL_SIGNALIZED`, visual-file filtering, `--step-length`, `--sumo-bin` and `--config-json`.

Live fleet reconciliation produced these maximum relative errors across both accounting windows.

| Fleet | CO₂ | Signed electricity |
|---|---:|---:|
| Berlin 2022 official | 2.56e-15 | 5.93e-13 |
| BEV only | 3.15e-15 | 6.68e-13 |

The acceptance threshold remains **≤ 0.002**. Berlin citywide initialization resolved 8,013 approaches, 2,344 TLS and 22,853 movements.

### Mandatory verification

Exact pytest summary, exit 0.

```text
153 passed, 3 warnings in 46.73s
```

The three warnings are SWIG deprecation warnings. The suite contains 23 empirical, 70 controller and 60 accounting tests.

Qualification regeneration exited 0. The regenerated JSON confirms 648 unique cases, 324 static and 324 actuated, with 2,916/2,916 arrivals. All eight guarded arms individually recorded zero prohibited commands.

[Regenerated qualification JSON](E:/papers/Nature_Emissions/05_experiment_runs/stage11_v8_route_d/stage1a_qualification/V8_1_QUALIFICATION_648.json) · [Production runner](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py)

### Scope and limitations

Only the five whitelisted files were changed. Git reports four modified Python files because the qualification JSON is ignored. Three existing workflow entries remain unchanged from the starting worktree.

The live checks used `libsumo 1.26.0`. The standalone `sumo.exe` on PATH is 1.25.0. Two existing regression expectations were updated to reflect the explicitly requested behavior changes.

The zero-finding verdict covers the supplied audit findings and local confirmation tests. An independent re-audit and full Stage 1B–3B production experiments remain outstanding. No server jobs were submitted.

