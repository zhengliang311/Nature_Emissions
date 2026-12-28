# MATSim 2025 B0 Smoke Runtime Copy

Status: generated runtime-validation copy for a zero-iteration MATSim smoke test.

Source scenario:

- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/inputs/network.xml`
- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/inputs/population.xml`

Runtime changes:

- Added MATSim DTD declarations required by the MATSim 2025 XML readers.
- Converted root `population` to MATSim `plans`.
- Removed design-only person/activity attributes from plans.
- Mapped `walk_bike` to MATSim runtime mode `walk`.
- Kept `pt` as a teleported mode for smoke validation; no transit schedule is claimed.
- Set controller to iteration `0` only.

Mode counts:

- car: 709
- pt: 186
- walk: 105

Expected output directory:

- `05_experiment_runs/phase2_matsim_synthetic_smoke/runs/B0_0it`

This runtime copy is not the final behavior-feedback configuration.
