**Implemented both fixes. All 79 tests passed.** Only the two whitelisted files were edited.

- `fixed_window` now conserves against `fixed_window_due_count`, validates deferred departures and loaded bounds, and retains the full-cohort completion ratio.
- `system` and `complete_clearance` enforce exact full-cohort conservation. Cross-window cohort equality is covered by regression tests.
- Stage 3A/3B defaults now include `grg_h_v8`. All four treatments and explicit subsets passed CLI tests.
- All existing `0.002` thresholds, safety guards, NCE readback checks and zero-residual requirements remain unchanged.

The implementation uses the permitted ledger-based validation. No server jobs were submitted or rerun.

## Mandatory verification

### 1. Pytest — exit 0

```powershell
pytest scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py -q
```

```text
........................................................................ [ 91%]
.......                                                                  [100%]
============================== warnings summary ===============================
scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py::test_live_micro_observation_on_tiny_cordon
  <frozen importlib._bootstrap>:488: DeprecationWarning: builtin type SwigPyPacked has no __module__ attribute

scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py::test_live_micro_observation_on_tiny_cordon
  <frozen importlib._bootstrap>:488: DeprecationWarning: builtin type SwigPyObject has no __module__ attribute

scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py::test_live_micro_observation_on_tiny_cordon
  <frozen importlib._bootstrap>:488: DeprecationWarning: builtin type swigvarlink has no __module__ attribute

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
79 passed, 3 warnings in 21.90s
```

### 2. Git diff stat — exit 0

```powershell
git -c safe.directory=E:/papers/Nature_Emissions -c core.fscache=false diff --stat
```

The command emitted the shared diagnostic block reproduced below, followed by exactly these lines.

```text
 .../tests/test_v8_7_matsim_and_bev.py              | 87 +++++++++++++++++++---
 .../v8_7_stage3_matsim_and_bev.py                  | 17 ++++-
 2 files changed, 92 insertions(+), 12 deletions(-)
```

### 3. Git diff check — exit 0

```powershell
git -c safe.directory=E:/papers/Nature_Emissions -c core.fscache=false diff --check
```

The following is the complete output of `--check` and the identical diagnostic prefix of `--stat`.

<details>
<summary>Exact shared Git diagnostic output</summary>

```text
scripts/stage0_breakthrough/stage0_1_sumo_and_movestar.py: Permission denied
scripts/stage0_breakthrough/stage0_1_sumo_and_movestar_v2.py: Permission denied
scripts/stage0_breakthrough/stage0_2_hbefa42_and_berlin_open_data.py: Permission denied
scripts/stage0_breakthrough/stage0_3_cross_city_matsim.py: Permission denied
scripts/stage0_breakthrough/stage0_4_best_full.py: Permission denied
scripts/stage0_breakthrough/stage0_5_gate0_validation_and_lookup.py: Permission denied
scripts/stage0_breakthrough/stage0_6_cross_city_svn_and_intas_smoke.py: Permission denied
scripts/stage0_breakthrough/stage0_7_fetch_leipzig_la_compact.py: Permission denied
scripts/stage1_breakthrough/stage1_0_discover_and_extract_berlin_corridors.py: Permission denied
scripts/stage1_breakthrough/stage1_1_run_sentinel_benchmark.py: Permission denied
scripts/stage1_breakthrough/stage1_2_physics_optimal_controllers.py: Permission denied
scripts/stage1_breakthrough/stage1_corridor_controller_benchmark.py: Permission denied
scripts/stage1_breakthrough/stage1_corridor_controller_benchmark_v2.py: Permission denied
scripts/stage2_breakthrough/GenericCrossCityMATSimRunner.java: Permission denied
scripts/stage2_breakthrough/GenericCrossCityMATSimRunner.java.legacy_5plan_bak: Permission denied
scripts/stage2_breakthrough/classes/CoupledOfficialRestrictedScenario$1.class: Permission denied
scripts/stage2_breakthrough/classes/CoupledOfficialRestrictedScenario$2.class: Permission denied
scripts/stage2_breakthrough/classes/CoupledOfficialRestrictedScenario$FinalLinkAndPtMetrics.class: Permission denied
scripts/stage2_breakthrough/classes/CoupledOfficialRestrictedScenario.class: Permission denied
scripts/stage2_breakthrough/classes/GenericCrossCityMATSimRunner$1.class: Permission denied
scripts/stage2_breakthrough/classes/GenericCrossCityMATSimRunner.class: Permission denied
scripts/stage2_breakthrough/classes/NeutralBaselineScenario$1.class: Permission denied
scripts/stage2_breakthrough/classes/NeutralBaselineScenario$CarActivity$Trip.class: Permission denied
scripts/stage2_breakthrough/classes/NeutralBaselineScenario$CarActivity.class: Permission denied
scripts/stage2_breakthrough/classes/NeutralBaselineScenario.class: Permission denied
scripts/stage2_breakthrough/classes/OfficialCalibratedBaselineScenario$1.class: Permission denied
scripts/stage2_breakthrough/classes/OfficialCalibratedBaselineScenario.class: Permission denied
scripts/stage2_breakthrough/classes/OpenBerlinB123Scenario.class: Permission denied
scripts/stage2_breakthrough/classes/RestrictedBehaviorScenario$1.class: Permission denied
scripts/stage2_breakthrough/classes/RestrictedBehaviorScenario$FixedRoadModeChoice$1.class: Permission denied
scripts/stage2_breakthrough/classes/RestrictedBehaviorScenario$FixedRoadModeChoice.class: Permission denied
scripts/stage2_breakthrough/classes/RestrictedBehaviorScenario$RoadPathMemory$RoadPath.class: Permission denied
scripts/stage2_breakthrough/classes/RestrictedBehaviorScenario$RoadPathMemory.class: Permission denied
scripts/stage2_breakthrough/classes/RestrictedBehaviorScenario.class: Permission denied
scripts/stage2_breakthrough/stage2_0_map_corridors_to_matsim.py: Permission denied
scripts/stage2_breakthrough/stage2_1_berlin_outer_loop_coupler.py: Permission denied
scripts/stage2_breakthrough/stage2_2_intas_ground_truth_validation.py: Permission denied
scripts/stage3_breakthrough/stage3_0_extract_all_dev_corridors.py: Permission denied
scripts/stage3_breakthrough/stage3_1_movestar_cross_model_check.py: Permission denied
scripts/stage3_breakthrough/stage3_2_berlin_dev7_sumo_panel.py: Permission denied
scripts/stage3_breakthrough/stage3_3_fit_r2_and_freeze_prereg.py: Permission denied
scripts/stage4_breakthrough/GenericCrossCityMATSimRunner.java: Permission denied
scripts/stage4_breakthrough/stage4_1_extract_and_evaluate_heldout.py: Permission denied
scripts/stage4_breakthrough/stage4_2_score_blind_r2_and_r3.py: Permission denied
scripts/stage4_breakthrough/stage4_4_cross_city_dual_channel.py: Permission denied
scripts/stage5_breakthrough/stage5_1_applicability_sweep.py: Permission denied
scripts/stage6_breakthrough/stage6_1_generate_nature_figures.py: Permission denied
warning: in the working copy of 'scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py', LF will be replaced by CRLF the next time Git touches it
```

</details>

**Verification limitation.** Both repository-wide Git commands encountered permission errors on 47 unrelated files. Approval requests for unrestricted verification failed. Separate Git checks restricted to the two whitelisted files both exited 0, confirmed the same change statistics and found no whitespace errors. Only the LF-to-CRLF warnings remained.

The local fix is verified. `t50342` itself remains unretested.

