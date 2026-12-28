# Synthetic City Scenario Skeleton Validation Report

Status: passed.

- Parsed XML: `04_simulation_assets\matsim\synthetic_high_density_grid_v1\inputs\network.xml`
- Nodes: 225
- Directed links: 840
- Micro-region links checked: 32
- Boundary gates checked: 24
- Facilities parsed: 198
- Persons parsed: 1000
- Vehicles XML parsed: True
- Config XML parsed: True
- Behavior variant configs parsed: 4
- Population facility references: passed.
- Config input path references: passed.
- Behavior variant strategy flags: passed.
- MATSim run validation: B0 runtime copy passed zero-iteration smoke test.
- MATSim run validation: B1-B3 runtime copies passed 0-3 iteration behavior checks.
- MATSim run validation: B0-B3 20it runtime copies passed preliminary behavior ablation.
- MATSim run validation: B1-B3 static-feedback MVP runtime copies passed and triggered measurable route avoidance.
- Handoff validation: B1-B3 baseline and static-feedback selected car trip slices exported for the central micro-region.
- SUMO micro validation: minimal synthetic central micro-region network ran B1 baseline exported demand with 553 inserted and 553 arrived vehicles.
- MATSim runtime/schema validation: B0-B3 runtime copies passed with MATSim 2025.0; original draft configs remain design markers.
