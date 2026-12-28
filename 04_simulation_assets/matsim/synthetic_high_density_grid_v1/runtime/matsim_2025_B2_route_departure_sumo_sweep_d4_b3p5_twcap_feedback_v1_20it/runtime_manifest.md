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

- `05_experiment_runs/phase3_outer_loop_feedback_mvp/runs/B2_route_departure_sumo_sweep_d4_b3p5_twcap_feedback_v1_20it`

SUMO-derived feedback:

- Source measured table: `05_experiment_runs/phase3_outer_loop_feedback_mvp/feedback_tables/sumo_sweep_time_windowed_feedback_v1.csv`
- Network correction table: `05_experiment_runs/phase3_outer_loop_feedback_mvp/feedback_tables/sumo_sweep_time_windowed_capacity_network_corrections_v1.csv`
- Source SUMO run: `B2_baseline_20it_sweep_d4_b3p5_tau2p5_gap8p0`
- Corrected links: 32
- Freespeed factor min/mean/max: 0.100/0.652/0.932
- Injection method: static network freespeed correction from measured SUMO edgeData; capacity unchanged
- Output variant: `B2_route_departure_sumo_sweep_d4_b3p5_twcap_feedback_v1_20it`
