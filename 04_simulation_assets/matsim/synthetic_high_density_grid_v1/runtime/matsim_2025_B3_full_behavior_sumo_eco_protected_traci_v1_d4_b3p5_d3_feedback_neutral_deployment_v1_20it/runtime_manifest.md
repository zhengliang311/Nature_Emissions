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

- `05_experiment_runs/phase3_outer_loop_feedback_mvp/runs/B3_full_behavior_sumo_eco_protected_traci_v1_d4_b3p5_d3_feedback_neutral_deployment_v1_20it`

D3 feedback-neutral deployment package:

- Deployment label: `D3_integrated_feedback_neutral_deployment_mvp`
- SUMO micro signal: TraCI `protected_traci_v1` retained for AMF comparison.
- MATSim network package: cost-neutral network, with freespeed/capacity factors set to 1.0 in the runtime network.
- Original TraCI feedback links neutralized: 32
- Original freespeed factor min/mean/max before neutralization: 0.229/0.771/0.937
- Demand-management package: non-car initial agents have `car_avail=never`; subtour mode choice respects car availability.
- Subtour mode-choice innovation modes: `car,pt,walk`
- Interpretation: concrete deployment package, not a vehicle-controller-only result.
- Output variant: `B3_full_behavior_sumo_eco_protected_traci_v1_d4_b3p5_d3_feedback_neutral_deployment_v1_20it`
