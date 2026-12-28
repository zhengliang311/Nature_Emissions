# MATSim 2025 B2_route_departure Runtime Config

Status: generated for a synthetic behavior run.

Behavior layer: route choice plus departure-time mutation
Iterations: 0-20

Strategies:

- ChangeExpBeta: 0.70
- ReRoute: 0.15
- TimeAllocationMutator_ReRoute: 0.15

Mode counts in initial plans:

- car: 709
- pt: 186
- walk: 105

Important limitations:

- This is still a runtime check, not a calibrated behavior experiment.
- `pt` is teleported; no transit schedule is claimed.
- Opening and closing times are added only to make departure-time mutation identifiable.

Expected output directory:

- `05_experiment_runs/phase2_matsim_synthetic_behavior_ablation/runs/B2_route_departure_20it`
