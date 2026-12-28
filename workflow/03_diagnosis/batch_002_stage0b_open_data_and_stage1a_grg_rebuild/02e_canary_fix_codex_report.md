**All seven requested fixes are implemented. P0 = 0, P1 = 0 for the listed defects.** The reconciliation threshold remains unchanged at `0.002` across all five pollutants.

### Verification results

```text
======================= 173 passed in 75.23s (0:01:15) ========================
```

All 153 existing tests and 20 additional regression cases passed. Exit code 0.

| Regression | Result |
|---|---|
| C1 — Duplicate internal lane indices | PASS |
| C2 — Parked HBEFA4 bus, 20-second dwell | PASS |
| C2 — Blocked re-entry, 23 idle intervals | PASS |
| C3 — Mid-block GRG, 100 m upstream | PASS, 10 → 9.25 m/s |
| P1-14 — Reservoir removal | PASS, 10 subsequent steps |
| P1-15 — Event trace destination | PASS |
| P0-02 — Wrong-lane swap with matched background | Rejected, self-error = 2.0 |
| P0-03 — Berlin parallel connectors | Correct links 6 and 2, both receiving lane `_2` |

### Real Berlin corridor verification

Live libsumo 1.26.0 runs used the original corridor geometry and bus stops, with ten passenger vehicles and one bus per run.

| Corridor | Strategy | Arrived | Both windows reconciled |
|---|---|---:|---|
| `berlin_mitte_c01` | no_eco | 11/11 | True |
| `berlin_mitte_c01` | grg_v8 | 11/11 | True |
| `berlin_sat_c04` | no_eco | 11/11 | True |
| `berlin_sat_c04` | grg_v8 | 11/11 | True |

All four runs reported:

```text
invalid_live_samples = 0
missing_arrival_intervals = 0
unresolved_lane_transitions = 0
unresolved_movement = 0
within_0_2_percent = True
```

All six fleet profiles also passed both windows. Maximum split-edge self-error was `8.36475362179997e-12`.

### File boundary

Only the two whitelisted files were changed by this work.

```text
 M scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py
 M scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py
```

Pre-existing workflow changes remain untouched. `git diff --check` passed.

### Verification boundary

The parking repair uses SUMO's `emissionsDrivingCycle` utility, installed locally at version 1.25.0, to reconstruct bay-entry emissions independently of edgeData. Its results reconciled against libsumo 1.26.0.

The original full-demand HPC canary `t50290` was not resubmitted. Production-scale confirmation remains pending.

