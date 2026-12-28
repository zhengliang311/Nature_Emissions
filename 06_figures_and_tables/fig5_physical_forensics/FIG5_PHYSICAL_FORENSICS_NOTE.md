# Fig. 5 Physical-Forensics Package

## Purpose

This package turns the current Open Berlin / SUMO-MATSim real-road evidence into a
figure-ready physical-forensics panel. It is not a new simulation run. It is a
reproducible synthesis of completed results used to support the paper's central
mechanism claim: microscopic low-carbon benefits are filtered by bottleneck physics
and city-scale behavior feedback before they become, or fail to become, city-scale
emissions reductions.

## Inputs

- Multi-bottleneck fixed-route SUMO gate:
  `05_experiment_runs/phase3_open_berlin_multibottleneck_weighted_panel_strategy_gate_v5`.
- B1/B2/B3 time-windowed MATSim feedback:
  `05_experiment_runs/phase3_open_berlin_panel_cpu1_b3_20it_v5_offline_inputs`.
- Policy-cost seed sweep:
  `05_experiment_runs/phase3_open_berlin_panel_cpu1_b3_policy_cost_proxy_seed_sweep_v1`.
- Outside-intensity sufficiency boundary:
  `panel_stage2b_outside_intensity_boundary_summary.csv`.

## Main Figure Logic

Panel A shows the candidate-level capacity-smoothness trade-off for
`trip_wide_mild_eco_weaker_p100`. Among the nine real-road bottleneck candidates, `5/9`
reduce micro-region CO2, `8/9` preserve or improve peak outflow,
and `4/9` do both simultaneously. This is the current real-road evidence that
discharge protection is not automatic; it depends on bottleneck type and local
traffic state.

Panel B shows the behavior-channel propagation. The same weighted SUMO panel input
has route-slice CO2 delta `-0.686596%`
and micro-region CO2 delta `-1.324006%`.
Under MATSim B1, the city proxy changes by `-0.143970%`;
under B2, by `-0.013446%`; under full B3, by
`0.158806%`. Thus the sign change appears when the
full behavior layer, including mode/exposure adjustment, is active.

Panel C shows that the deployment support boundary is a transition band, not a
deterministic point. The first all-tested-seed preserved policy-cost offset is
`-0.060000`, while weaker offsets in the tested range are
majority-preserved but seed-unstable.

Panel D shows the outside-intensity sufficiency check. The observed outside-route
benefit is `-3.331814%`, while the
break-even requirement is `0.163555%`.
This explains why single-panel microscopic benefits do not automatically produce
city-scale preserved benefit.

## Manuscript-Safe Interpretation

The evidence supports a conditional preservation law rather than a universal
eco-driving claim:

`B_micro + B_outside + G_policy > R_queue + R_route + R_exposure`

The real-road panel already has a negative fixed-route SUMO CO2 signal, but B3 can
reverse it through exposure rebound. The current boundary experiments show how much
deployment support is required before the city signal becomes preserved across tested
behavioral seeds.

## Outputs

- `fig5_physical_forensics.png`
- `fig5_physical_forensics.svg`
- `fig5_candidate_tradeoff_input.csv`
- `fig5_weighted_physical_signature_input.csv`
- `fig5_b123_behavior_attribution_input.csv`
- `fig5_penetration_sensitivity_input.csv`
- `fig5_policy_cost_seed_input.csv`
- `fig5_policy_cost_offset_summary_input.csv`
- `fig5_outside_intensity_boundary_input.csv`
- `fig5_forensic_evidence_register.csv`

## Remaining Hardening Step

This package uses completed summary-level physical signals. The next hardening layer
should add direct time-series for MFD/proxy production-accumulation, patient-zero
link onset, and queue/spillback front propagation from SUMO edge/lane/FCD outputs.
That will convert the current forensic summary into a full temporal-causal
mechanism figure.
