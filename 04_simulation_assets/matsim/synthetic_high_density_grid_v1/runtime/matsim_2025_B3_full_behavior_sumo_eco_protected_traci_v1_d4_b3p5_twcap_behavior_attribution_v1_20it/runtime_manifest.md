# MATSim 2025 B3_full_behavior Runtime Config

Status: generated for a synthetic behavior run.

Behavior layer: route, departure-time and mode choice
Iterations: 0-20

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

- `05_experiment_runs/phase3_outer_loop_feedback_mvp/runs/B3_full_behavior_sumo_eco_protected_traci_v1_d4_b3p5_twcap_behavior_attribution_v1_20it`

SUMO-derived feedback:

- Source measured table: `05_experiment_runs/phase3_outer_loop_feedback_mvp/feedback_tables/sumo_traci_protected_behavior_attribution_feedback_v1.csv`
- Network correction table: `05_experiment_runs/phase3_outer_loop_feedback_mvp/feedback_tables/sumo_traci_protected_behavior_attribution_corrections_v1.csv`
- Source SUMO run: `B3_protected_traci_v1_d4_b3p5`
- Corrected links: 32
- Freespeed factor min/mean/max: 0.229/0.771/0.937
- Injection method: static network freespeed correction from measured SUMO edgeData; capacity unchanged
- Output variant: `B3_full_behavior_sumo_eco_protected_traci_v1_d4_b3p5_twcap_behavior_attribution_v1_20it`
