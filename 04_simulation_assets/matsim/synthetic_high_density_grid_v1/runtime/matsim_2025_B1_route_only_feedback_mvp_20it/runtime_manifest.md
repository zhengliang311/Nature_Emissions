# MATSim 2025 B1_route_only Runtime Config

Status: generated for a synthetic behavior run.

Behavior layer: route choice only
Iterations: 0-20

Strategies:

- ChangeExpBeta: 0.80
- ReRoute: 0.20

Mode counts in initial plans:

- car: 709
- pt: 186
- walk: 105

Important limitations:

- This is still a runtime check, not a calibrated behavior experiment.
- `pt` is teleported; no transit schedule is claimed.
- Opening and closing times are added only to make departure-time mutation identifiable.

Expected output directory:

- `05_experiment_runs/phase3_outer_loop_feedback_mvp/runs/B1_route_only_feedback_mvp_20it`

Feedback MVP:

- Feedback table: `05_experiment_runs/phase3_outer_loop_feedback_mvp/feedback_tables/synthetic_micro_region_penalty_v1.csv`
- Penalized links: 20 of 32 central micro-region links
- Injection method: static network freespeed/capacity penalty as a stand-in for outer-loop SUMO feedback
- Output variant: `B1_route_only_feedback_mvp_20it`
