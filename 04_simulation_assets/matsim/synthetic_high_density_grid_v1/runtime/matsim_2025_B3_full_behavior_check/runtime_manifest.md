# MATSim 2025 B3_full_behavior Runtime Check

Status: generated for a short behavior-feedback runtime check.

Behavior layer: route, departure-time and mode choice
Iterations: 0-3

Strategies:

- ChangeExpBeta: 0.55
- ReRoute: 0.10
- TimeAllocationMutator_ReRoute: 0.15
- SubtourModeChoice: 0.20

Mode counts in initial plans:

- car: 709
- pt: 186
- walk: 105

Important limitations:

- This is still a runtime check, not a calibrated behavior experiment.
- `pt` is teleported; no transit schedule is claimed.
- Opening and closing times are added only to make departure-time mutation identifiable.

Expected output directory:

- `05_experiment_runs/phase2_matsim_synthetic_smoke/runs/B3_full_behavior_3it`
