# synthetic_high_density_grid_v1 Manifest

Status: scenario skeleton generated. B0 runtime smoke validation, B1-B3 short behavior checks, B0-B3 20it preliminary ablation, B1-B3 static-feedback MVP runs, central micro-region trip-slice handoff and first SUMO micro smoke exist through separate artifacts.

## Scope

- Synthetic scenario, not Berlin.
- Generated files include network, facilities, population, vehicles, draft config, mapping CSVs and manifests.
- `config.xml` is XML-parse checked but remains a design draft, not the runtime config.
- Runtime B0 smoke files are under `runtime/matsim_2025_B0_smoke/`.
- Runtime B1-B3 behavior-check files are under `runtime/matsim_2025_B1_route_only_check/`, `runtime/matsim_2025_B2_route_departure_check/` and `runtime/matsim_2025_B3_full_behavior_check/`.
- Runtime B0-B3 20it ablation files are under `runtime/matsim_2025_B0_no_feedback_20it/`, `runtime/matsim_2025_B1_route_only_20it/`, `runtime/matsim_2025_B2_route_departure_20it/` and `runtime/matsim_2025_B3_full_behavior_20it/`.
- Runtime B1-B3 static-feedback MVP files are under `runtime/matsim_2025_B1_route_only_feedback_mvp_20it/`, `runtime/matsim_2025_B2_route_departure_feedback_mvp_20it/` and `runtime/matsim_2025_B3_full_behavior_feedback_mvp_20it/`.
- Transit schedule is not generated in this milestone.
- B0-B3 behavior configs are generated only when `--write-variants` is used.

## Counts

- Nodes: 225
- Directed links: 840
- Signalized candidate nodes: 81
- Micro-region links: 32
- Entry gates: 12
- Exit gates: 12
- Facilities: 198
- Persons: 1000
- Behavior variant configs: 4

## Generated Files

- `inputs\network.xml`
- `inputs\facilities.xml`
- `inputs\population.xml`
- `inputs\vehicles.xml`
- `inputs\config.xml`
- `mapping\micro_region_links.csv`
- `mapping\boundary_gates.csv`
- `mapping\bottleneck_links.csv`
- `manifests\scenario_manifest.md`
- `manifests\generation_parameters.json`
- `manifests\validation_report.md`
- `variants\behavior_B0_no_feedback.config.xml`
- `variants\behavior_B1_route_only.config.xml`
- `variants\behavior_B2_route_departure.config.xml`
- `variants\behavior_B3_full_behavior.config.xml`

## Limitations

- MATSim runtime compatibility has been tested for B0-B3 runtime copies.
- Behavior replanning configs have passed short 0-3 iteration checks, preliminary 0-20 iteration ablation and static-feedback route-avoidance validation; MATSim trip slices are exported; first SUMO micro smoke passed; SUMO-derived feedback remains pending.
- No SUMO-MATSim coupling run has been performed.
