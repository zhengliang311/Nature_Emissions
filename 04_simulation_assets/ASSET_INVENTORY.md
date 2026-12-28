# Simulation Asset Inventory

Status: A3 refined inventory. This file separates assets that are ready for local use from assets that still need downloading, construction or validation.

Principle: future experiments should use assets copied under `E:\papers\Nature_Emissions\04_simulation_assets`, not direct paths from other projects.

## Executive Summary

| Asset class | Current status | Decision |
|---|---|---|
| SUMO scenario | Local Berlin-Mitte candidate exists and smoke baseline has run. | Use as Phase 1 micro-mechanism candidate after user confirms experiments resume. |
| MATSim runtime | Local Maven and MATSim runner exist; runtime self-check passes with MATSim 2025.0 on JBR Java 21. | Use for synthetic B0 smoke validation; install JDK 25 only if MATSim 2026.0 becomes necessary. |
| MATSim scenario | Synthetic city mechanism spine is now mature: B0-B3 behavior, SUMO-derived feedback, emissions AMF, TraCI protected control, D3 deployment calibration, Fig. 6 panel and medium-pressure extra-seed robustness have completed; Open Berlin `v6.4 / 1pct / 0it` standalone smoke has passed. | Stop expanding synthetic variables; prepare Open Berlin to SUMO Berlin-Mitte mapping. |
| Network mapping | Synthetic city internal micro-region mapping exists; Open Berlin/SUMO Berlin-Mitte first-pass mapping package now exists. | Run geometry QA and topology-aware review before real-road coupling. |
| Demand / OD / population | SUMO vehicle routes exist; MATSim population/plans do not. | SUMO demand can support Phase 1 only; it cannot replace MATSim behavior. |
| Signals | SUMO network contains traffic-light logic. | Usable for SUMO mechanism tests; signal export/matching to MATSim not available. |
| Emissions | No final emission model package yet. | Start with VSP/MOVES proxy or surrogate interface; preserve replaceability. |
| Validation data | No independent counts/speeds/camera validation data inside this repo. | Treat early results as mechanism validation, not calibrated policy estimates. |

## SUMO: Berlin-Mitte BEST Candidate

Local path: `04_simulation_assets\sumo\berlin_mitte_best`

Source path copied from: `E:\papers\Nature_SignalControl\data\raw\best\scenario\sumo`

Purpose: Phase 1 micro-mechanism validation candidate only. No new experiments should run until the Phase 1 decision gate is confirmed.

### Files

| File | Size | Role | Readiness |
|---|---:|---|---|
| `berlin.net.xml` | 170,514,590 bytes | SUMO network with edges, junctions and traffic lights | Ready for SUMO; large file, keep local |
| `berlin_bus_stops.add.xml` | 904,872 bytes | Bus stops / additional file | Ready |
| `berlin-mitte.local.sumocfg` | 993 bytes | Local SUMO configuration using relative paths | Preferred config for future local runs |
| `berlin-mitte.original.sumocfg` | 1,438 bytes | Original copied SUMO configuration | Preserve for provenance |
| `cutouts.txt` | 963 bytes | Cutout notes / provenance | Reference only |
| `mitte.rou.gz` | 19,930,006 bytes | Passenger vehicle route demand | Ready for SUMO Phase 1 |
| `mitte_bus.rou.xml` | 93,897 bytes | Bus route definitions | Ready for SUMO Phase 1 |
| `sumo_config.json` | 199 bytes | External integration metadata | Reference only; points to `berlin.sumocfg`, not the local config |

### Quick Facts

| Item | Value |
|---|---:|
| Passenger route records in `mitte.rou.gz` | 357,934 |
| Passenger departure range | 17.00 s to 87,132.43 s |
| Bus route definitions in `mitte_bus.rou.xml` | 44 |
| Edge tags in `berlin.net.xml` | 231,633 |
| Junction tags in `berlin.net.xml` | 39,546 |
| Traffic-light logic tags in `berlin.net.xml` | 2,344 |
| Local config horizon | 0 to 86,400 s |
| Local config route files | `mitte.rou.gz,mitte_bus.rou.xml` |
| Local config additional files | `berlin_bus_stops.add.xml` |

### Known Run History

The smoke baseline `0-1800 s` completed and is documented under:

- `05_experiment_runs/phase1_sumo_micro_mechanism/notes/PHASE1_PROGRESS.md`
- `05_experiment_runs/phase1_sumo_micro_mechanism/metrics/smoke_baseline_metrics.csv`

That run validated that the local SUMO asset can execute, but the window was too light to expose the capacity-smoothness mechanism.

### Phase 1 Suitability

Strong points:

- Real Berlin-Mitte network and route demand.
- Local paths are isolated inside this project.
- Traffic lights and bus routes exist.
- Demand covers most of the day and can be windowed/scaled.

Limitations:

- Not a MATSim scenario and has no agent replanning behavior.
- No local OD/population/activity-chain model.
- No independent validation data packaged here.
- Existing old run configs outside this local copy should not be reused without path repair.

## MATSim Assets

Current local status: a MATSim runner exists, the synthetic scenario skeleton exists, B0 runtime smoke has passed, B1-B3 short checks have passed, B0-B3 20it preliminary ablation has passed, the synthetic static-feedback MVP has passed, and Open Berlin `v6.4 / 1pct / 0it` has passed a standalone local smoke test.

Runtime:

- Local runner: `tools/matsim_runner`
- Build/run script: `scripts/run_matsim_runtime.ps1`
- Local Maven: `tools/maven/apache-maven-3.9.11` (ignored by Git)
- Java: `D:\PyCharm 2025.2.5\jbr`
- MATSim dependency: `org.matsim:matsim:2025.0`
- Runtime check: passed with `scripts/run_matsim_runtime.ps1 -CheckRuntime -SkipBuild`
- Synthetic B0 smoke: passed with `scripts/run_matsim_runtime.ps1 -ConfigPath .\04_simulation_assets\matsim\synthetic_high_density_grid_v1\runtime\matsim_2025_B0_smoke\config.xml -SkipBuild`
- Synthetic B1-B3 behavior checks: passed with the MATSim 2025 runtime configs generated by `scripts/matsim_synthetic/prepare_matsim2025_behavior_checks.py`
- Synthetic B0-B3 20it behavior ablation: passed preliminarily; report is `05_experiment_runs/phase2_matsim_synthetic_behavior_ablation/BEHAVIOR_ABLATION_20IT_REPORT.md`
- Synthetic static-feedback MVP: passed; report is `05_experiment_runs/phase3_outer_loop_feedback_mvp/FEEDBACK_MVP_REPORT.md`
- MATSim micro-region trip-slice handoff: exported; report is `05_experiment_runs/phase3_outer_loop_feedback_mvp/TRIP_SLICE_HANDOFF_REPORT.md`
- Synthetic SUMO micro-region smoke: passed; report is `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_MICRO_SMOKE_REPORT.md`
- Open Berlin local inspection: cloned/built/smoke-tested; note is `04_simulation_assets/matsim/open_berlin/OPEN_BERLIN_LOCAL_INSPECTION.md`
- Open Berlin standalone smoke: passed for `v6.4 / 1pct / 0it`; report is `05_experiment_runs/phase2_matsim_open_berlin_smoke/OPEN_BERLIN_SMOKE_REPORT.md`
- Version note: `org.matsim:matsim:2026.0` was attempted first but requires a newer Java class-file level than the available Java 21 runtime.

- `04_simulation_assets/MATSIM_OPEN_BERLIN_FEASIBILITY.md`
- `04_simulation_assets/MATSIM_SYNTHETIC_CITY_SPEC.md`
- `04_simulation_assets/MATSIM_SYNTHETIC_CITY_IMPLEMENTATION_CHECKLIST.md`
- `04_simulation_assets/MATSIM_SYNTHETIC_CITY_GENERATOR_DESIGN.md`
- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/inputs/network.xml`
- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/inputs/facilities.xml`
- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/inputs/population.xml`
- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/inputs/vehicles.xml`
- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/inputs/config.xml`
- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/variants/behavior_B0_no_feedback.config.xml`
- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/variants/behavior_B1_route_only.config.xml`
- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/variants/behavior_B2_route_departure.config.xml`
- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/variants/behavior_B3_full_behavior.config.xml`
- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/mapping/micro_region_links.csv`
- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/mapping/boundary_gates.csv`
- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/mapping/bottleneck_links.csv`
- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/manifests/validation_report.md`

B0 smoke events, B1-B3 short behavior-check outputs, B0-B3 20it behavior-ablation outputs, and static-feedback MVP outputs have been generated under `05_experiment_runs/**/runs/` and are ignored by Git.

Required MATSim asset types:

| Required asset | Needed for | Current status |
|---|---|---|
| MATSim network | QSim and routing | Synthetic skeleton exists; Open Berlin missing |
| Population / plans | agent behavior and scoring | Synthetic 1,000-person population skeleton exists |
| Facilities / activity locations | activity-based schedules | Synthetic facilities skeleton exists |
| Vehicles | mode-specific and fleet assumptions | Synthetic vehicle type skeleton exists |
| Transit schedule | mode choice with public transport | Missing |
| Counts / validation | calibration and credibility | Missing |
| Config | reproducible MATSim runs | Draft configs exist; B0 runtime config passes; B1-B3 short configs pass; B0-B3 20it runtime configs pass preliminary ablation |

This means Phase 2/3 now has a controlled synthetic scenario skeleton, a working MATSim runtime, B0-B3 behavior-ablation paths, SUMO-derived feedback, strategy AMF, true TraCI protected control, D3 deployment-boundary calibration, a locally runnable Open Berlin smoke, and a first-pass Open Berlin to SUMO Berlin-Mitte mapping package. The next gap is geometry QA and topology-aware candidate review, not more synthetic variables.

Open Berlin to SUMO Berlin-Mitte mapping package:

- generator: `scripts/real_road_mapping/prepare_open_berlin_to_sumo_mitte_mapping.py`
- output: `04_simulation_assets/mapping/open_berlin_to_sumo_mitte`
- active SUMO edges: 4,214
- Open Berlin MATSim links inside first-pass bbox: 9,698
- boundary gate candidates: 100
- bottleneck candidates: 100
- geometry QA figures: `geometry_qa_preview.png`, `geometry_qa_top_candidates.png`, `geometry_qa_primary_bottleneck_cluster.png`
- top candidate review: `04_simulation_assets/mapping/open_berlin_to_sumo_mitte/top_candidate_review.md`
- current result: no gross coordinate-system mismatch; provisional primary cluster `bn_0001`-`bn_0004` is locally coherent.
- route-gate trace: `04_simulation_assets/mapping/open_berlin_to_sumo_mitte/route_gate_trace.csv`
- selected bottleneck note: `04_simulation_assets/mapping/open_berlin_to_sumo_mitte/selected_bottleneck.md`
- current selection: primary cluster `bn_0001`-`bn_0004`, fallback `bn_0018`.
- demand-slice design: `05_experiment_runs/phase3_real_road_mitte_spine/REAL_ROAD_DEMAND_SLICE_DESIGN.md`
- selected route slice: `05_experiment_runs/phase3_real_road_mitte_spine/selected_cluster_route_slice.csv`
- route file for first smoke: `05_experiment_runs/phase3_real_road_mitte_spine/inputs/selected_cluster_human_routes.rou.xml`
- selected smoke window: `50400-54000 s`, 1,073 passenger vehicles crossing the primary cluster.
- caveat: selected cluster still needs a small SUMO-only human/protected smoke before coupled experiments.

## Candidate External Routes For MATSim

Open Berlin is now cloned locally but ignored by Git as an external asset. Other external routes are not downloaded into the asset directory.

| Route | Candidate asset | Pros | Cons |
|---|---|---|---|
| Open Berlin | MATSim Open Berlin / public Berlin scenario | Realistic city context; aligns with Berlin-Mitte SUMO geography; local `v6.4 / 1pct / 0it` smoke passed | Larger engineering load; network matching still required; post-processing/emissions resources need cleanup |
| Synthetic city | grid / corridor / Manhattan-like synthetic MATSim | Clean mechanism control; fast to implement; fallback spec created | Less realistic; needs careful framing |
| Berlin-Mitte bridge | derive a small MATSim behavior shell around existing SUMO | Maximum continuity with local SUMO asset | Not a standard MATSim scenario; risk of artificial behavior model |

Final route decision is recorded separately in `04_simulation_assets/MATSIM_SCENARIO_DECISION.md`.

## Emission Model Assets

Current local status:

- Literature and technical references exist in `00_literature_sources`.
- No executable MOVES/MOVES-Matrix/MOVESTAR/NeuralMOVES integration is currently implemented.

Recommended first implementation:

1. Start with a replaceable VSP/MOVES-style proxy interface for Phase 1.
2. Keep inputs at second-level or trajectory-level resolution: speed, acceleration, idle time, grade if available, vehicle type.
3. Later compare against MOVESTAR, NeuralMOVES or MOVES-Matrix if the paper needs emission-model sensitivity.

## Validation And Calibration Data

Current local status: absent.

Needed later:

- observed speeds or link travel times,
- signal timing validation where possible,
- traffic counts or camera-derived flows,
- fleet composition assumptions,
- emissions-rate sensitivity table.

Until those are present, early SUMO results should be described as mechanism validation, not city-policy calibration.

## Asset Rules

1. Do not mutate the copied raw SUMO files during experiments. Generate derived configs under `05_experiment_runs`.
2. Do not write new run outputs into `04_simulation_assets`.
3. Do not use external absolute paths from `E:\papers\Nature_SignalControl` in future configs.
4. Any MATSim scenario download or build must land under `04_simulation_assets/matsim/...`.
5. Any SUMO-MATSim mapping table must be versioned under `04_simulation_assets/mapping/...` or `05_experiment_runs/...` depending on whether it is reusable or run-specific.
