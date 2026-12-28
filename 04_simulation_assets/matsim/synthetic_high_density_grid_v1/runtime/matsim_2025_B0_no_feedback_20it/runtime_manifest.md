# MATSim 2025 B0_no_feedback Runtime Config

Status: generated for a synthetic behavior run.

Behavior layer: no behavior replanning
Iterations: 0-20

Strategies:

- KeepLastSelected: 1.00

Mode counts in initial plans:

- car: 709
- pt: 186
- walk: 105

Important limitations:

- This is still a runtime check, not a calibrated behavior experiment.
- `pt` is teleported; no transit schedule is claimed.
- Opening and closing times are added only to make departure-time mutation identifiable.

Expected output directory:

- `05_experiment_runs/phase2_matsim_synthetic_behavior_ablation/runs/B0_no_feedback_20it`
