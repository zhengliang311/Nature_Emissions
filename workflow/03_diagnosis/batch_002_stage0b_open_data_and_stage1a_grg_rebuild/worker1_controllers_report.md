**Stage 1A Module 1 is implemented.** All 18 controller arms are registered. Only the three whitelisted files changed.

### Verification results

| Check | Result |
|---|---:|
| Requested `pytest -v` | **63/63 passed** |
| `--check-deterministic` | **63/63 passed** |
| Full libsumo qualification | **648/648 passed** |
| Vehicle conservation | 2,916/2,916 |
| Actuated detector observations | 2,592/2,592 |
| Red acceleration commands across eight guarded arms | 0 |
| Commands persisting into green across all arms | 0 |
| Qualification runtime | 64.3 seconds |

Two additional TraCI checks with 1.0-second command latency also passed.

### Edge cases discovered

- Reproduced the historical DI-GLOSA counterexample of **6.0 → 9.5 m/s**. Corrected guarded arms abstain.
- Fixed stale MPC acceleration reuse after vehicle speed changes.
- Fixed 23 historical command leaks at exact SUMO phase-switch boundaries.
- Historical comparators retained 1,020 red acceleration requests, and the four timing-corrected literature originals retained 254. These remain separately measurable.

GRG crossing-time differences ranged from −1.249 to +0.896 seconds against no-control, confirming the need for measured discharge evaluation.

### Deliverables

| File | Lines |
|---|---:|
| [__init__.py](./scripts/stage11_v8_route_d/__init__.py) | 1 |
| [Controllers and qualification](./scripts/stage11_v8_route_d/v8_1_controllers_and_qualification.py) | 804 |
| [Deterministic tests](./scripts/stage11_v8_route_d/tests/test_v8_1_controllers.py) | 326 |
| **Total** | **1,131** |

**Qualification scope:** Local SUMO `cross` fixture, 18 offsets, static isolated vehicles and actuated eight-vehicle platoons. The JSON ledger was processed in memory to respect the whitelist. The withholding probability used the configured default of 0.5.

**Next step:** Integrate Module 2’s live movement observations and run the real-corridor canary before Stage 1B. No server jobs were submitted.

