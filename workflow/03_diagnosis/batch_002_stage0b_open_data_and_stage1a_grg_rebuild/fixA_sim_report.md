## Stage 1A Cycle 1 — Repair complete

**Simulation scope: P0 = 0, blocking P1 = 0.** All seven P0 and ten P1 findings assigned to W1/W2 have been addressed.

Only the four whitelisted files were modified. Worker B's empirical files, V7, workflow documents and submission materials remain untouched.

### 1. Mandatory verification

| Verification | Result |
|---|---:|
| W1 controller tests | 68/68 PASS |
| W2 accounting tests | 37/37 PASS |
| **Combined pytest** | **105/105 PASS** |
| Failed / skipped | 0 / 0 |
| Live SUMO tests | 6/6 PASS |
| Qualification cases | **648/648 PASS** |
| Unique strategy × mode × offset combinations | 648 |
| Vehicle arrivals | 2,916/2,916 |
| Guarded V8 commands | 9,840 |
| Guarded red accelerations | **0** |
| Guarded yellow commands | **0** |
| Prohibited commands | **0** |
| `git diff --check` | PASS |

Both mandatory commands exited **0**. Pytest reported three nonblocking SWIG deprecation warnings.

[Qualification JSON — 648 cases](C:/Users/Liang/AppData/Local/Temp/v8_fixA_sim_18b391922011409e84323abedff262cb.json)

### 2. Modified files

All paths are under `E:\papers\_wt_v8_fixA_sim\scripts\stage11_v8_route_d\`.

| Reference | File | Lines |
|---|---|---:|
| W1 | [v8_1_controllers_and_qualification.py](scripts/stage11_v8_route_d/v8_1_controllers_and_qualification.py) | 878 |
| W2 | [v8_2_catchment_observer_and_runner.py](scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py) | 1,355 |
| T1 | [test_v8_1_controllers.py](scripts/stage11_v8_route_d/tests/test_v8_1_controllers.py) | 395 |
| T2 | [test_v8_2_accounting.py](scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py) | 778 |
| | **Total** | **3,406** |

### 3. P0 closure mapping

| Finding | Implementation lines | Regression lines | Verified outcome |
|---|---|---|---|
| P0-01 | W1 176, 238–264, 468, 586–610 · W2 741–770 | T1 324–351 · T2 560–571 | Actual 11.175 m/s proposal rejected, including delivery-time revalidation. |
| P0-02 | W2 44–227, 486–569, 1156–1165 | T2 104–126, 150–175, 667–702 | Directed lane masks, connectivity-sensitive digest, split-edge XML reconciliation and additive conservation. |
| P0-03 | W2 239–275, 415–472, 942–949, 1029–1068 | T2 473–505 | Both crossings recovered at **0.100 s** and **0.318 s**, with **0.298 s** core dwell. |
| P0-04 | W1 561–564, 681 · W2 122–139, 311–319, 415–445, 797–801, 836–845 | T1 237–245 · T2 508–527 | Receiving-lane-specific identities, separate counts and branch-specific restoration. |
| P0-05 | W2 1070–1082, 1093–1151, 1174–1175, 1266–1276 | T2 751–778 | XML/gzip cohort filtering excludes boundary and later departures. Cleared cohort ratio equals 1.0. |
| P0-06 | W1 60–134 · W2 380–413, 616–645, 741–746, 803–813, 1201–1209 | T1 102–110 · T2 575–601, 705–730 | Four repeated signal vectors produce 4/4 unambiguous GRG commands. Live replay matches native telemetry and emissions. |
| P0-07 | W2 678–680, 842–845 | T2 378–398, 733–748 | Real GRG regression confirms red deceleration, yellow release and green restoration. |

### 4. P1 closure mapping

| Finding | Implementation lines | Regression lines | Verified outcome |
|---|---|---|---|
| P1-01 | W2 791, 883–894, 1207 | T2 605–621 | Pending release survives disappearance and executes upon reappearance. |
| P1-02 | W1 473–490, 619–643, 825–836 · W2 792–794, 879–881 | T1 382–395 · T2 575–601 | Empirical advisory telemetry and matched withholding calculation. |
| P1-03 | W1 496–524, 848–874 · W2 778–789, 1317–1319 | T2 605–621, 635–652 | All four settings propagated. Braking rates 1.0 and 1.5 verified independently. |
| P1-04 | W2 1243–1254 | T2 627–632 | Diagnostic `no_eco` requires matching catchment identity. |
| P1-05 | W2 609–645 | T2 575–601 | Plain JSON and gzip replay both pass. |
| P1-06 | W2 165–204, 889–896 | T2 129–142, 401–415 | Reservoir exits lie beyond the downstream signal and exclude receiving lanes. |
| P1-07 | W2 278–294, 352–413, 815–820 | T2 217–264, 452–464, 530–542 | Intervention extensions and detector-confirmed gap-outs distinguished from intermediate durations. |
| P1-10 | W2 1304–1351 | T2 635–652 | Negative edge IDs accepted through direct arguments, CSV and JSON/text files. |
| P1-11 | W2 1168–1175 | T2 751–778 | Summary, tripinfo and statistics outputs isolated per run. |
| P1-12 | W1 661–677 · W2 707–738, 823–830 | T2 655–664 | Single lane sort, linear queue/follower processing and cached V7 edge pooling. |

### 5. Qualification interpretation

The paired qualification telemetry yields the following withholding calibration.

| Arm | Eligible red steps | Commands | Advisory rate |
|---|---:|---:|---:|
| `grg_v8` | 6,943 | 1,767 | 25.4501% |
| `pure_red_v8` | 6,943 | 1,775 | 25.5653% |

**Matched keep probability = 0.9954929577.** The mandatory qualification retained its original default of 0.5. The new helper calculates the matched probability from paired results.

The historical comparators retain their observed red accelerations under their existing qualification rules.

### 6. Scope and remaining limitations

- Berlin schedule inspection confirmed 16,126 private departures and 150 scheduled buses in the 07:00–08:00 cohort. No full Berlin or Munich traffic experiment was launched.
- Cohort filtering supports scheduled numeric departures and fixed-period flows used by the project.
- The empirical findings P0-08, P1-08 and P1-09 remain with Worker B.

**Cycle 1 is ready for independent re-audit.** No Stage 1B experiment was started.