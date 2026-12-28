# Experiment synthesis for manuscript drafting

Last updated: 2026-06-30

## Working manuscript claim

This research package is now organized around a single sharp claim, now elevated with the V18 theory memo into a cross-scale benefit-preservation framework:

> Eco-driving strategies that reduce microscopic vehicle-level acceleration, idling or emissions intensity do not necessarily reduce city-scale emissions. Their benefit is governed by a cross-scale preservation boundary. At the vehicle layer, smoother driving can lower emissions intensity. At the bottleneck layer, the same smoothing can increase effective headway, reduce discharge capacity, and amplify queues near critical demand. At the city layer, route, departure-time and mode-choice feedback can change total car exposure. A city-scale benefit is preserved only when microscopic intensity gains and any defensible outside-route benefit exceed queue, route, exposure and induced-demand rebound.

This claim should be written as a theory of cross-scale resilience rather than as a ranking of eco-driving algorithms. Low-carbon driving is a resilience lever: in an under-critical regime it can be locally clean but systemically low-leverage; in a metastable regime it becomes seed/topology-sensitive; in an oversaturated regime it can either dampen queues or trigger a bifurcation into higher city emissions.

The corresponding preservation inequality is:

```text
B_micro + B_outside + G_policy
>
R_queue + R_route + R_exposure
```

where `B_micro` is the measured SUMO micro-region benefit, `B_outside` is a measured or bounded outside-route intensity benefit, `G_policy` is generalized-cost/demand-management support, and the three rebound terms represent bottleneck queue amplification, route redistribution and induced exposure. This is now the manuscript's theoretical spine. Detailed formulation: `07_manuscript_materials/THEORY_ELEVATION_FOR_NATURE.md`.

The main experimental findings already support this spine:

- V5 fixed-route SUMO panel benefit reverses after full MATSim B3 behavior: weighted route CO2 `-0.686596%`, weighted micro CO2 `-1.324006%`, but city proxy `+0.158806%`.
- B1/B2/B3 attribution shows that route-only feedback preserves the benefit, departure-time feedback erodes the margin, and full behavior/mode-exposure feedback flips the sign.
- The real-road policy-cost boundary is stochastic: `-0.0525` to `-0.0575` is a majority-preserved but seed-unstable transition band, while `-0.0600` is the first all-tested-seed preserved offset.
- Bottleneck transferability is type-conditioned: the signal/intersection candidate `462969550#0` is strongly beneficial, while the bridge/narrow-passage candidate `-1079247911` is adverse across all tested mild-eco cells.
- V5 outside-route evidence is adverse, so outside intensity cannot be assumed as a free citywide eco-driving discount.

## Evidence chains supported by the current experiments

### Evidence chain 1: coupling framework changes conclusions

Purpose:

Show that the inferred benefit or harm of a microscopic intervention depends on how the micro-region feedback is coupled back into the city-scale behavioral model.

Current support:

- A static MATSim-only or freespeed-only correction gives a limited view of the intervention.
- A measured SUMO-derived correction changes MATSim travel-time and behavioral outcomes.
- A time-windowed, capacity-aware correction changes both the magnitude and the direction of some behavioral responses relative to freespeed-only feedback.

Main experimental artifacts:

- `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_DERIVED_REINJECTION_REPORT.md`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_SWEEP_FEEDBACK_REPORT.md`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_TWCAP_FEEDBACK_REPORT.md`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/summary_sumo_sweep_feedback_v1_20it.csv`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/summary_sumo_sweep_twcap_feedback_v1_20it.csv`

Manuscript-ready result statement:

> Moving from a freespeed-only correction to a time-windowed capacity-aware correction altered the city-scale response to the same microscopic bottleneck signal. In the medium-pressure case (`d3_b5p0`), full behavioral feedback changed from a positive car-share response under freespeed-only feedback (`+0.011`) to a negative car-share response under time-windowed capacity-aware feedback (`-0.005`), while the mean travel-time increase more than doubled from `+6.21 s` to `+13.46 s`. This demonstrates that the coupling operator itself affects the qualitative interpretation of the intervention.

What this can support in the paper:

- Main Figure 2: coupling framework comparison.
- Main text claim that one-way or overly static coupling can misclassify the macroscopic effect of a microscopic control.

What is not yet fully supported:

- A final citywide emissions reversal claim. That requires the emissions/VSP AMF step.

### Evidence chain 2: effective domains and phase-boundary behavior

Purpose:

Show that the intervention has an effective domain, a critical transition domain, and a potential rebound or backfire domain as demand and bottleneck capacity vary.

Current support:

- A 3 x 3 SUMO demand/capacity sweep was run with demand multipliers `2`, `3`, and `4`, and bottleneck speeds `7.0`, `5.0`, and `3.5 m/s`.
- All `27` SUMO sweep runs completed cleanly.
- Three representative pressure cells were selected for MATSim reinjection: `d2_b7p0`, `d3_b5p0`, and `d4_b3p5`.
- All `9` freespeed-only MATSim reinjection runs and all `9` time-windowed capacity-aware reinjection runs completed successfully.

Main experimental artifacts:

- `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_SWEEP_FEEDBACK_REPORT.md`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_TWCAP_FEEDBACK_REPORT.md`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/summary_sumo_sweep_feedback_v1_20it.csv`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/summary_sumo_sweep_twcap_feedback_v1_20it.csv`

Key quantitative spine:

- Selected SUMO pressure cells produced increasing mean time loss:
  - `d2_b7p0`: `5.720 s`
  - `d3_b5p0`: `8.795 s`
  - `d4_b3p5`: `17.167 s`
- Under freespeed-only reinjection, the full-behavior MATSim case showed nonlinear behavior:
  - low pressure: car-share delta `+0.011`
  - medium pressure: car-share delta `+0.011`
  - high pressure: car-share delta `-0.007`
  - high pressure: mean departure-time shift `+21.39 s`
- Under time-windowed capacity-aware reinjection, the medium-pressure full-behavior case flipped sign:
  - freespeed-only car-share delta: `+0.011`
  - time-windowed capacity-aware car-share delta: `-0.005`

Manuscript-ready result statement:

> The demand-capacity sweep produced a monotone microscopic pressure gradient, but the city-scale response was not monotone. Full behavioral feedback initially absorbed the micro-region penalty through route and schedule adaptation, then shifted mode share and departure timing once the pressure crossed a critical range. This pattern is consistent with a domain structure in which local smoothness benefits are preserved at low pressure, attenuated near the transition, and potentially reversed under high demand or reduced discharge capacity.

What this can support in the paper:

- Main Figure 4: effective-domain / critical-domain / rebound-domain phase map.
- The conceptual claim that the effect is conditional, not universally beneficial or harmful.

What is not yet fully supported:

- A calibrated phase boundary in emissions space.
- Statistical confidence intervals across stochastic seeds.

### Evidence chain 3: behavioral feedback sources

Purpose:

Identify whether route choice, departure-time choice, and mode choice are mechanisms that amplify, suppress, or reverse the microscopic signal.

Current support:

- MATSim synthetic behavior ablation was run as a controlled behavioral ladder:
  - `B0`: fixed/no behavioral adaptation baseline where applicable.
  - `B1`: route choice only.
  - `B2`: route choice plus departure-time choice.
  - `B3`: full behavior, including route choice, departure-time choice, and mode choice.
- The same SUMO-derived pressure signals were reinjected across B1/B2/B3 to isolate which behavioral degrees of freedom change the macroscopic response.
- The `protected_traci_v1` signal has now been reinjected across B1/B2/B3 for the selected low, medium, and high pressure cells, turning the failed B3 city-scale solution into a behavior-attribution test.

Main experimental artifacts:

- `05_experiment_runs/phase2_matsim_synthetic_behavior_ablation/BEHAVIOR_ABLATION_20IT_REPORT.md`
- `05_experiment_runs/phase2_matsim_synthetic_behavior_ablation/summary_20it.csv`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_STRESS_FEEDBACK_REPORT.md`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_SWEEP_FEEDBACK_REPORT.md`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_TWCAP_FEEDBACK_REPORT.md`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/traci_protected_behavior_attribution_v1/TRACI_PROTECTED_BEHAVIOR_ATTRIBUTION_REPORT.md`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/traci_protected_behavior_attribution_v1/traci_protected_behavior_attribution_summary.csv`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/traci_protected_behavior_attribution_v1/traci_protected_behavior_attribution_increments.csv`

Manuscript-ready result statement:

> The behavioral ablation converts the coupled model from a black box into a mechanism test. Route-only and route-plus-departure responses primarily redistribute travel-time costs within the car network, whereas the full-behavior setting introduces mode-share adaptation and therefore changes the aggregate exposure of the city population to the microscopic signal. The sign changes in the full-behavior cases indicate that mode choice is not a cosmetic extension; it can determine whether the micro-region penalty is absorbed, amplified, or avoided.

TraCI protected attribution result statement:

> Applying the same `protected_traci_v1` SUMO feedback to B1, B2, and B3 shows a two-stage rebound mechanism. Route choice alone is sufficient to reverse the microscopic benefit in all three pressure cells, but only weakly: the B1 city emissions-proxy deltas are `+0.002091`, `+0.002794`, and `+0.001899`. Departure-time feedback adds almost nothing: the mean B2-minus-B1 increment is only `+0.000002`. Mode choice dominates the magnitude of the rebound: the mean B3-minus-B2 increment is `+0.026300` in city emissions proxy and `+0.016333` in car-trip share. The failure mode is therefore not only a bottleneck discharge problem; it is a city-layer behavioral attraction problem.

What this can support in the paper:

- Main Figure 4: behavioral feedback decomposition.
- Supplementary figures separating route, departure-time, and mode-choice contributions.

What is not yet fully supported:

- A fully calibrated real-world behavioral elasticity claim. The current setup is a synthetic mechanism model.

### Evidence chain 4: traffic-flow physical mechanism

Purpose:

Show that the macroscopic rebound is not random model noise but emerges from a traffic-flow mechanism: smoothness can reduce discharge capacity, capacity loss causes queues, and queues propagate through the network.

Current support:

- SUMO micro-region experiments generated measured bottleneck time-loss signals.
- The first real-road Fig. 5 physical-forensics package has been created:
  `06_figures_and_tables/fig5_physical_forensics/`.
- The Fig. 5 v2 temporal-forensics package has also been created:
  `06_figures_and_tables/fig5_temporal_forensics/`. It reads V5 SUMO
  `edge_60s.xml` outputs and compares `human_baseline` with
  `trip_wide_mild_eco_weaker_p100` on candidate-specific upstream,
  cluster/core and downstream micro-region edges.
- The Fig. 5 v3 lane/FCD-forensics package has now been created:
  `06_figures_and_tables/fig5_lane_fcd_forensics/`. It reuses the existing
  Berlin-Mitte five-candidate lane/FCD subset from
  `phase3_open_berlin_multibottleneck_weighted_panel_strategy_gate_v1` and
  compares `human_baseline` with `trip_wide_mild_eco_weaker_p100`.
- The Fig. 5 v4 V5 full-panel lane/FCD-forensics package has now been created:
  `06_figures_and_tables/fig5_v5_full_panel_lane_fcd_forensics/`. It assembles
  lane/FCD outputs for all nine V5 candidates from the original source
  strategy-gate packages, so no new SUMO run was required.
- For the V5 nine-candidate real-road panel and main strategy
  `trip_wide_mild_eco_weaker_p100`, `5/9` candidates reduce micro-region CO2,
  `8/9` preserve or improve peak outflow, and only `4/9` do both. This turns
  the capacity-smoothness trade-off into a measured interface condition rather
  than a qualitative assumption.
- The weighted fixed-route SUMO signal is negative in the desired direction:
  route-slice CO2 `-0.686596%` and micro-region CO2 `-1.324006%`. However, the
  physical signal is heterogeneous by bottleneck type. Signal/intersection and
  some arterial windows can be clean, while activity-center, bridge/narrow and
  merge/ramp windows can be adverse or partial. Therefore the paper should not
  claim that an eco-driving label has uniform physical meaning across a city.
- The same V5 physical input changes sign after city behavior feedback:
  B1 route-only `-0.143970%`, B2 route plus departure time `-0.013446%`, and
  B3 route plus departure time plus mode choice `+0.158806%`. This is the
  current strongest evidence that the rebound is an exposure/behavior mechanism,
  not random simulation noise.
- The policy-cost seed sweep shows a seed-sensitive critical transition band:
  offsets `-0.0525` to `-0.0575` utility are majority-preserved but
  seed-unstable, while `-0.0600` is the first all-tested-seed preserved offset
  in the current panel.
- The outside-route sufficiency test shows that observed outside-route benefit
  is below break-even: `-3.331814%` observed outside benefit versus `+0.163555%`
  required. This explains why a beneficial micro-region signal can still fail
  to become a preserved city benefit.
- The v2 edgeData temporal layer adds direct time-resolved evidence. The panel
  production-accumulation proxy loop area changes from `41.709804` in human to
  `17.641828` under the eco strategy. Weighted queue/spillback proxy peaks at
  `+100.824368 s` upstream, `+4.050783 s` in the cluster/core, `+102.945073 s`
  downstream and `+172.693477 s` over all micro-region roles. Patient-zero
  thresholds detect adverse onsets in `7` candidates, with the earliest
  normalized onset at candidate `4615457#0`, upstream edge `338573434#1`, at
  minute `1.0` of its local SUMO window. This supports temporal state-change
  evidence, while remaining an edgeData proxy rather than a calibrated city
  MFD or lane-level spillback-front proof.
- The v3 lane/FCD layer adds the first direct lane and vehicle-trajectory
  hardening. In the five-candidate Berlin-Mitte FCD subset, `5/5` candidates
  have complete human/strategy lane and FCD outputs, `4/5` cross a lane-level
  adverse queue-front threshold `delta(queue proxy) >= 30 s`, and `5/5` have
  a matching FCD vehicle on the onset or peak lane/time window. The largest
  lane-level queue-front increase is `226.99 s` on candidate `60333313`,
  downstream lane `82654055#0_2`; the earliest lane-level onset is
  `4615457#0` at minute `6.0`, downstream lane `341080390_0`. At the same time,
  weighted cluster FCD diagnostics improve: high-VSP share changes by
  `-18.090` percentage points, idle/low-speed share by `-0.020` percentage
  points, and mean speed by `+2.679 m/s`.
- This v3 result is especially useful for the manuscript because it shows the
  nonlinearity directly: an eco-driving strategy can improve local
  trajectory-intensity diagnostics while still generating lane-resolved
  queue-front burdens. That is the physical version of the linear-extrapolation
  fallacy.
- The v4 full-panel layer confirms that this is not only a Berlin-Mitte subset
  finding. Across the nine-candidate V5 panel, `9/9` candidates are ready for
  lane/FCD reuse, `4/9` cross the lane-level adverse queue-front threshold,
  and `9/9` have a matching FCD vehicle on the onset or peak lane/time window.
  Weighted cluster FCD diagnostics still improve in the aggregate: high-VSP
  share changes by `-8.459` percentage points and mean speed by `+1.167 m/s`,
  while idle/low-speed share rises slightly by `+0.081` percentage points.
  The full-panel mechanism is therefore the same but more defensible:
  trajectory-intensity benefits and queue-front risks coexist at the V5 panel
  scope used for the city-scale B3 reversal.
- The stress setup used:
  - demand multiplier `4`
  - peak compression into `08:00-09:00`
  - conservative car-following behavior
  - bottleneck speed `5 m/s`
- SUMO stress runs were clean.
- Stress time loss was approximately:
  - B1/B2: about `19 s`
  - B3: about `10.9 s`
- Time-windowed edgeData made the bottleneck signal explicitly peak-period and capacity-based rather than a static all-day freespeed correction.
- Bottleneck-only capacity factors used in the time-windowed capacity-aware feedback were:
  - `d2_b7p0`: `0.504`
  - `d3_b5p0`: `0.360`
  - `d4_b3p5`: `0.252`

Main experimental artifacts:

- `06_figures_and_tables/fig5_physical_forensics/FIG5_PHYSICAL_FORENSICS_NOTE.md`
- `06_figures_and_tables/fig5_physical_forensics/fig5_forensic_evidence_register.csv`
- `scripts/real_road_mapping/prepare_fig5_physical_forensics_package.py`
- `06_figures_and_tables/fig5_temporal_forensics/FIG5_TEMPORAL_FORENSICS_NOTE.md`
- `06_figures_and_tables/fig5_temporal_forensics/fig5_temporal_forensics_summary.csv`
- `scripts/real_road_mapping/prepare_fig5_temporal_forensics_package.py`
- `06_figures_and_tables/fig5_lane_fcd_forensics/FIG5_LANE_FCD_FORENSICS_NOTE.md`
- `06_figures_and_tables/fig5_lane_fcd_forensics/fig5_lane_fcd_forensics_summary.csv`
- `06_figures_and_tables/fig5_lane_fcd_forensics/fig5_lane_fcd_queue_front_events.csv`
- `06_figures_and_tables/fig5_lane_fcd_forensics/fig5_lane_fcd_patient_zero_vehicle_events.csv`
- `scripts/real_road_mapping/prepare_fig5_lane_fcd_forensics_package.py`
- `06_figures_and_tables/fig5_v5_full_panel_lane_fcd_forensics/FIG5_V5_FULL_PANEL_LANE_FCD_FORENSICS_NOTE.md`
- `06_figures_and_tables/fig5_v5_full_panel_lane_fcd_forensics/fig5_v5_lane_fcd_forensics_summary.csv`
- `06_figures_and_tables/fig5_v5_full_panel_lane_fcd_forensics/fig5_v5_lane_fcd_rerun_manifest.csv`
- `scripts/real_road_mapping/prepare_fig5_v5_full_panel_lane_fcd_forensics_package.py`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_MICRO_SMOKE_REPORT.md`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_STRESS_FEEDBACK_REPORT.md`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_SWEEP_FEEDBACK_REPORT.md`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/SUMO_TWCAP_FEEDBACK_REPORT.md`

Manuscript-ready result statement:

> The microscopic SUMO layer was not used as a visual animation of MATSim demand; it supplied an empirical bottleneck signal. Under peak-period stress, the micro-region generated measurable time loss and capacity reduction, which then changed the MATSim behavioral equilibrium after reinjection. The contrast between freespeed-only and capacity-aware reinjection indicates that the relevant physical mechanism is not merely slower link traversal but reduced discharge capacity during the congested window.

> In the real-road Open Berlin panel, the micro signal is already conditional
> before it reaches the city model. For the main V5 strategy, only four of nine
> candidates both reduce micro-region CO2 and preserve peak outflow. The
> weighted SUMO panel nevertheless provides a beneficial route-slice signal,
> yet MATSim B3 reverses it through exposure and mode-choice feedback. This is
> the empirical core of the paper's preservation inequality:
> `B_micro + B_outside + G_policy > R_queue + R_route + R_exposure`.

> The time-resolved edgeData and lane/FCD layers show that this mechanism has
> a temporal and trajectory-level footprint, not just an aggregate sign. Under
> the main strategy, production-accumulation trajectories change shape,
> queue-pressure spikes appear in upstream/downstream roles, and lane-level
> queue-front events can be paired with FCD vehicle traces. Crucially, the V5
> full-panel FCD evidence shows that weighted high-VSP exposure can fall while
> lane-resolved queue burden rises in a subset of bottlenecks. This is the
> physical signature of why microscopic emissions-intensity gains cannot be
> linearly extrapolated to city-scale emissions benefits.

What this can support in the paper:

- Main Figure 5: current v1 physical-forensics package showing
  capacity-smoothness heterogeneity, B1/B2/B3 behavior propagation,
  seed-sensitive transition and outside-intensity sufficiency.
- Main Figure 5 v2 / supplementary physical panel: time-resolved edgeData
  evidence for production-accumulation proxy, queue-pressure role dynamics and
  patient-zero onset.
- Main Figure 5 v3/v4 / supplementary physical panel: lane-level queue-front
  evidence and FCD patient-zero vehicle traces for both the Berlin-Mitte
  mechanism-hardening subset and the full nine-candidate V5 panel.
- Methods justification for using SUMO as a microscopic mechanism layer.
- Theory claim that AMF is a resilience-leverage index: the city can preserve,
  erase or reverse the same microscopic input depending on traffic state and
  behavior feedback.

What is not yet fully supported:

- A full MFD hysteresis loop.
- A final Open Berlin census-panel lane/FCD rerun only if the panel definition
  changes beyond V5.
- A calibrated full-city MFD hysteresis loop rather than the current
  production-accumulation proxy.

### Evidence chain 5: discharge-protected eco-driving solution

Purpose:

Move from diagnosis to design: if ordinary smoothing causes a capacity penalty, then eco-driving should protect bottleneck discharge while still reducing acceleration/idling emissions elsewhere.

Current support:

- The conceptual solution is defined.
- The experimental ladder has prepared the mechanism tests needed to evaluate it.
- Variants have been named and run in the static SUMO strategy spine:
  - human baseline
  - ordinary eco-driving
  - aggressive smoothing
  - discharge-protected eco-driving
- A first true TraCI discharge-protected controller has now been implemented and run across the selected low/medium/high pressure cells.
- The TraCI controller switches vehicle parameters at runtime: ordinary eco-smoothing away from the bottleneck, and human-like discharge parameters on upstream-approach and bottleneck links.

Main gap:

- The TraCI discharge-protected controller has now been reinjected into MATSim as a city-scale emissions AMF experiment, and the first result is negative in an important way: it preserves SUMO discharge but does not yet prevent city-scale rebound under the current feedback operator.
- The remaining design gap should be framed as a falsifiable deployment-boundary question: after discharge is protected, what additional network-neutral or demand-neutral conditions are required, if any, for the microscopic benefit to survive city-scale behavioral feedback?

Manuscript-ready result statement for future use:

> The mechanism suggests a design principle rather than only a warning. Eco-driving should be constrained by discharge protection: smoothing should be applied where it reduces acceleration and idling without increasing bottleneck headways, while bottleneck discharge should be protected during critical windows. The coupled platform provides a direct test of this principle by comparing ordinary smoothing, aggressive smoothing, and discharge-protected smoothing under identical demand and behavioral-feedback conditions.

What this can support later:

- Main Figure 6: discharge-protected eco-driving.
- Policy/design recommendation.

What must be done before claiming success:

- Direct SUMO emission devices or calibrated VSP/MOVES factors for final emissions claims.
- A second-generation controller that improves on `protected_traci_v1` at city scale, not only at the SUMO bottleneck layer.

Update after first strategy spine:

- A preliminary SUMO-only strategy spine now exists for B3 full-behavior demand across low, medium and high pressure cells.
- Artifact: `05_experiment_runs/phase3_outer_loop_feedback_mvp/sumo_eco_variant_spine_v1/ECO_VARIANT_SPINE_SUMO_REPORT.md`.
- `ordinary` and `protected` static-proxy strategies reduce microscopic excess VSP proxy relative to `human` across all three cells.
- `aggressive` increases excess VSP proxy and mean time loss across all three cells, and reduces peak bottleneck outflow in the medium-pressure cell.
- This supports the plausibility of the capacity-smoothness trade-off, but it is not yet the final discharge-protected result because `protected` is still a static vType proxy rather than a state-dependent TraCI controller.

Update after strategy-level MATSim AMF:

- The strategy-level SUMO signals have now been reinjected into MATSim B3 and summarized as emissions AMF proxies.
- Artifact: `05_experiment_runs/phase3_outer_loop_feedback_mvp/eco_strategy_amf_v1/ECO_STRATEGY_AMF_REPORT.md`.
- The main cross-scale finding is sharper than the SUMO-only result: `ordinary` and `protected` reduce microscopic excess VSP proxy, but their city emissions proxy increases after MATSim behavioral feedback in all three pressure cells. These are classified as `benefit_reversed`.
- `aggressive` preserves harm in low and high pressure cells, while the medium-pressure case is behaviorally mitigated through lower car-trip share.
- This supports the paper's core warning that microscopic eco-driving benefits are not sufficient evidence for city-scale emission benefits. The strategy conclusion remains preliminary until `protected` is upgraded from a static proxy to true TraCI state-dependent discharge protection and trajectory-level VSP bins are added.

### Strategy-level eco-driving experiment package

Purpose:

This experiment is the first direct test of the paper's constructive mechanism: whether different eco-driving strategies produce different microscopic capacity/emissions signals, and whether those signals survive city-scale behavioral feedback.

Experimental design:

- Demand source: B3 full-behavior MATSim micro-region demand slice.
- Pressure cells:
  - `d2_b7p0`: low pressure, demand `2x`, bottleneck speed `7.0 m/s`.
  - `d3_b5p0`: medium pressure, demand `3x`, bottleneck speed `5.0 m/s`.
  - `d4_b3p5`: high pressure, demand `4x`, bottleneck speed `3.5 m/s`.
- SUMO strategy variants:
  - `human`: reference human driver behavior.
  - `ordinary`: mild smoothing without intentional headway expansion.
  - `aggressive`: stronger smoothing with slower acceleration and longer reaction headway.
  - `protected`: static discharge-protected proxy; baseline-like discharge acceleration/headway with lower randomness/braking harshness.
- Important limitation: `protected` is not yet a state-dependent TraCI controller. It is a static proxy for the discharge-protection principle.
- SUMO runs: `3` pressure cells x `4` strategies = `12` runs, all complete with zero collisions and zero teleports.
- MATSim reinjection: all `12` SUMO strategy signals were converted into peak-window freespeed plus bottleneck capacity feedback and reinjected into B3 full-behavior MATSim for `20` iterations.

Artifacts:

- SUMO design: `05_experiment_runs/phase3_outer_loop_feedback_mvp/sumo_eco_variant_spine_v1/ECO_VARIANT_SPINE_DESIGN.md`
- SUMO report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/sumo_eco_variant_spine_v1/ECO_VARIANT_SPINE_SUMO_REPORT.md`
- SUMO summary: `05_experiment_runs/phase3_outer_loop_feedback_mvp/sumo_eco_variant_spine_v1/eco_variant_sumo_summary.csv`
- SUMO delta table: `05_experiment_runs/phase3_outer_loop_feedback_mvp/sumo_eco_variant_spine_v1/eco_variant_delta_vs_human.csv`
- MATSim AMF report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/eco_strategy_amf_v1/ECO_STRATEGY_AMF_REPORT.md`
- MATSim AMF table: `05_experiment_runs/phase3_outer_loop_feedback_mvp/eco_strategy_amf_v1/eco_strategy_emissions_amf.csv`
- TraCI protected design: `05_experiment_runs/phase3_outer_loop_feedback_mvp/sumo_traci_discharge_protected_v1/TRACI_DISCHARGE_PROTECTED_DESIGN.md`
- TraCI protected report: `05_experiment_runs/phase3_outer_loop_feedback_mvp/sumo_traci_discharge_protected_v1/summary/TRACI_DISCHARGE_PROTECTED_REPORT.md`
- TraCI protected combined summary: `05_experiment_runs/phase3_outer_loop_feedback_mvp/sumo_traci_discharge_protected_v1/summary/combined_sumo_summary_with_traci.csv`

SUMO-only result:

| pressure cell | ordinary vs human | aggressive vs human | protected vs human |
|---|---:|---:|---:|
| `d2_b7p0` | excess VSP `-0.000745`, outflow `0` | excess VSP `+0.000774`, outflow `0` | excess VSP `-0.001158`, outflow `0` |
| `d3_b5p0` | excess VSP `-0.000979`, outflow `0` | excess VSP `+0.002456`, outflow `-60 veh/h` | excess VSP `-0.001433`, outflow `0` |
| `d4_b3p5` | excess VSP `-0.001489`, outflow `+60 veh/h` | excess VSP `+0.002664`, outflow `+60 veh/h` | excess VSP `-0.002260`, outflow `+60 veh/h` |

Interpretation:

- Ordinary smoothing reduces the SUMO excess VSP proxy across all pressure cells and does not reduce observed peak bottleneck outflow in this static-vType spine.
- Aggressive smoothing increases SUMO excess VSP proxy and mean time loss across all pressure cells; in the medium-pressure cell it also reduces observed peak bottleneck outflow.
- The static protected proxy gives the lowest microscopic excess VSP proxy in all cells while preserving observed peak outflow in this first spine.
- This SUMO-only layer supports the capacity-smoothness trade-off: stronger smoothing is not automatically cleaner once delay and discharge are included.

Strategy-level MATSim AMF result:

| pressure cell | strategy | micro delta excess VSP | city delta emissions proxy | direction |
|---|---:|---:|---:|---|
| `d2_b7p0` | ordinary | `-0.000745` | `+0.002058` | benefit reversed |
| `d2_b7p0` | aggressive | `+0.000774` | `+0.004619` | harm preserved |
| `d2_b7p0` | protected | `-0.001158` | `+0.026438` | benefit reversed |
| `d3_b5p0` | ordinary | `-0.000979` | `+0.013647` | benefit reversed |
| `d3_b5p0` | aggressive | `+0.002456` | `-0.027985` | harm mitigated by behavior |
| `d3_b5p0` | protected | `-0.001433` | `+0.017418` | benefit reversed |
| `d4_b3p5` | ordinary | `-0.001489` | `+0.036656` | benefit reversed |
| `d4_b3p5` | aggressive | `+0.002664` | `+0.019022` | harm preserved |
| `d4_b3p5` | protected | `-0.002260` | `+0.014682` | benefit reversed |

Main analysis:

- The SUMO-only strategy ranking does not survive unchanged after MATSim behavioral feedback.
- `ordinary` and static-proxy `protected` reduce the microscopic excess VSP proxy in all cells, but after city-scale feedback their city emissions proxy increases relative to `human` in all cells. This is the clearest current example of `benefit_reversed`.
- `aggressive` is harmful at the micro scale. In low and high pressure cells, that harm is preserved at city scale. In the medium-pressure cell, the city layer mitigates the harm because B3 behavior reduces car-trip share.
- The result is exactly why AMF is needed: strategy quality cannot be inferred from isolated microscopic emissions proxy.

Manuscript-ready result statement:

> The strategy experiment shows that microscopic eco-driving benefits can reverse after behavioral feedback. In the SUMO micro-region, ordinary eco-driving and the static discharge-protected proxy reduced the excess VSP proxy across all three pressure cells. However, after the corresponding strategy signals were reinjected into MATSim, the city-scale emissions proxy increased relative to the human strategy in all three cells. Conversely, aggressive smoothing worsened the microscopic proxy and increased city emissions in the low- and high-pressure cells, but its medium-pressure harm was mitigated by behavioral adaptation through a lower car-trip share. These results demonstrate that an eco-driving strategy cannot be evaluated from its microscopic emissions profile alone; its city-scale effect depends on the coupled capacity and behavioral response.

Methods text:

> We constructed a strategy-level SUMO spine using the B3 full-behavior demand slice from MATSim. For each selected pressure cell, we simulated human baseline, ordinary eco-driving, aggressive smoothing and a static discharge-protected proxy. The SUMO outputs were summarized using an excess-VSP proxy and bottleneck outflow measures. Each strategy-specific SUMO signal was then translated into peak-window MATSim feedback, consisting of link freespeed corrections and bottleneck capacity factors, and reinjected into the B3 full-behavior MATSim model for 20 iterations. Strategy AMF was computed within each pressure cell by comparing each strategy against the human strategy in both the microscopic excess-VSP proxy and the city-scale tailpipe proxy.

Claims this supports now:

- Strategy-level cross-scale reversal is observable in the synthetic coupled platform.
- Micro-level eco-driving benefit is not sufficient evidence for city-level benefit.
- Behavioral feedback can both reverse microscopic benefits and mitigate microscopic harms.
- The constructive discharge-protection idea has first SUMO support in a true runtime controller: TraCI protected v1 preserves observed bottleneck peak outflow while retaining smaller trajectory/VSP benefits.
- The first MATSim reinjection of TraCI protected v1 shows that discharge protection alone is not sufficient: all three pressure cells remain `benefit_reversed` at city scale.

Claims that should still wait:

- Final proof that discharge-protected eco-driving solves the rebound.
- Any calibrated CO2 inventory claim.
- Any statement that the current TraCI protected controller solves the rebound at city scale.
- Any statement that the static protected proxy is equivalent to the true TraCI controller.

Update after trajectory-level VSP bins:

- FCD trajectory outputs have now been generated for the same `12` SUMO strategy runs.
- Artifact: `05_experiment_runs/phase3_outer_loop_feedback_mvp/sumo_eco_variant_spine_v1/trajectory_vsp/ECO_STRATEGY_TRAJECTORY_VSP_REPORT.md`.
- Ordinary, aggressive and protected all reduce mean absolute acceleration and high-VSP sample share relative to human across the selected pressure cells.
- Aggressive smoothing produces the largest acceleration/high-VSP reduction, but also the largest idle-share and hard-braking penalties.
- This explains why simple smoothing metrics are insufficient: high-VSP exposure can decrease while idling, braking and delay-related emission components increase.
- The next unresolved strategy step was true TraCI state-dependent discharge protection.

Update after TraCI discharge-protected v1:

- A true state-dependent TraCI discharge-protected controller has now been implemented and run for the three selected pressure cells.
- Artifact: `05_experiment_runs/phase3_outer_loop_feedback_mvp/sumo_traci_discharge_protected_v1/summary/TRACI_DISCHARGE_PROTECTED_REPORT.md`.
- The controller completed all three pressure cells with zero control errors and zero teleports/collisions in the final SUMO summaries.
- Runtime exposure was substantial and pressure-dependent: discharge-protected samples accounted for `0.418`, `0.440`, and `0.475` of controlled samples in `d2_b7p0`, `d3_b5p0`, and `d4_b3p5`.
- Relative to human, TraCI protected v1 preserved or improved observed bottleneck peak outflow: `0`, `0`, and `+120 veh/h` in low, medium, and high pressure cells.
- It retained a smaller but consistent microscopic emissions benefit: excess-VSP-proxy deltas were `-0.000666`, `-0.000244`, and `-0.000613`; high-VSP-share deltas were `-0.013025`, `-0.012078`, and `-0.009633`.
- Interpretation: the true TraCI version is more conservative than the static protected proxy. It gives up some smoothing benefit, but it better supports the intended design claim: protect bottleneck discharge while retaining part of the vehicle-level VSP benefit.

Update after TraCI protected MATSim reinjection:

- The TraCI protected SUMO signal has now been translated into the same time-windowed capacity-aware MATSim feedback interface and run for B3 full behavior across the three selected pressure cells.
- Artifact: `05_experiment_runs/phase3_outer_loop_feedback_mvp/eco_strategy_amf_with_traci_v1/ECO_STRATEGY_AMF_WITH_TRACI_REPORT.md`.
- All three MATSim 20-iteration runs completed with exit code `0`.
- TraCI protected v1 remains `benefit_reversed` in all three cells:
  - `d2_b7p0`: micro excess-VSP delta `-0.000666`, city proxy delta `+0.002064`.
  - `d3_b5p0`: micro excess-VSP delta `-0.000244`, city proxy delta `+0.045105`.
  - `d4_b3p5`: micro excess-VSP delta `-0.000613`, city proxy delta `+0.036671`.
- Interpretation: this is a useful negative result. `protected_traci_v1` solves the narrow SUMO discharge problem but not the full city-scale rebound problem. The remaining mechanism is behavioral: car-trip share increases in all three TraCI protected reinjection runs.

## Experimental ladder already completed

### Step 1: synthetic MATSim behavior ablation

Question:

Which behavioral feedback channels are available in the city-scale model?

Design:

Run the synthetic MATSim city under controlled behavioral settings: route-only, route-plus-departure, and full behavior including mode choice.

Interpretation:

This step defines the behavioral ladder used later for reinjection. It does not by itself prove the emissions claim; it gives the macro layer enough structure to test whether microscopic signals are amplified, suppressed, or avoided by travelers.

Methods text:

> We first constructed a synthetic MATSim city as a mechanism testbed. The scenario was intentionally stylized rather than calibrated to a specific city, allowing behavioral channels to be activated sequentially. Route choice, departure-time choice, and mode choice were introduced as separate ablation levels so that the cross-scale response to a microscopic bottleneck signal could be attributed to specific behavioral degrees of freedom.

### Step 2: MATSim-to-SUMO trip-slice handoff

Question:

Can the city-scale demand be transformed into a microscopic demand slice for the central micro-region?

Design:

Extract central micro-region trips from MATSim and convert them into SUMO-compatible route demand.

Interpretation:

This creates the first bridge from behavioral city demand to microscopic traffic physics. At this stage, SUMO is not yet feeding back to MATSim; it is receiving demand from MATSim.

Methods text:

> Trips crossing the central micro-region were sliced from the MATSim output and converted into SUMO route demand. This handoff preserves the role of MATSim as the demand and behavioral-equilibrium generator while assigning short-window bottleneck dynamics to SUMO.

### Step 3: SUMO micro-region smoke test

Question:

Can the micro-region simulation run cleanly and produce usable time-loss signals?

Design:

Run B1/B2/B3 micro-region demand in SUMO and check completion status, tripinfo, and edgeData outputs.

Interpretation:

This validates the technical coupling path and produces the first measured microscopic signal.

Results text:

> The micro-region smoke test completed cleanly for all behavioral demand variants, confirming that MATSim demand slices could be simulated in SUMO and converted into measured bottleneck signals for feedback.

### Step 4: static and SUMO-derived reinjection

Question:

Does the MATSim city respond differently when feedback is measured from SUMO rather than imposed as a static correction?

Design:

Compare a static feedback MVP with SUMO-derived freespeed corrections.

Interpretation:

Static feedback is useful as a pipeline proof, but SUMO-derived feedback starts the actual cross-scale loop.

Results text:

> The first reinjection experiments established that the pipeline could close: MATSim demand generated SUMO micro-region conditions, SUMO produced measured time-loss signals, and those signals were translated back into MATSim network corrections. This creates the minimal outer-loop coupling required to test cross-scale amplification.

### Step 5: measured-feedback stress test

Question:

Does stronger microscopic congestion create a detectable behavioral response after reinjection?

Design:

Increase demand and reduce bottleneck capacity in SUMO:

- demand multiplier: `4`
- peak compression: `08:00-09:00`
- bottleneck speed: `5 m/s`
- conservative car-following behavior

Interpretation:

The stress test verifies that the micro layer can produce a strong enough signal to move the macro behavioral layer.

Results text:

> Under the stress configuration, SUMO generated clear time-loss signals. B1/B2 produced approximately `19 s` mean time loss, while B3 produced approximately `10.9 s`, consistent with full behavioral demand being less concentrated in the stressed car network. After reinjection, the MATSim city responded through changes in travel time, departure timing, and mode share, showing that the feedback path is behaviorally active rather than purely technical.

### Step 6: demand-capacity sweep

Question:

Is there a systematic pressure gradient across demand and bottleneck capacity?

Design:

Run a 3 x 3 SUMO sweep:

- demand multipliers: `2`, `3`, `4`
- bottleneck speeds: `7.0`, `5.0`, `3.5 m/s`
- behavioral demand variants: B1, B2, B3

Then reinject three representative cells into MATSim:

- `d2_b7p0`
- `d3_b5p0`
- `d4_b3p5`

Interpretation:

This gives the backbone for the phase-map figure. The selected cells act as low, medium, and high pressure points.

Results text:

> The SUMO demand-capacity sweep produced a clean pressure spine. Mean time loss increased from `5.720 s` in the low-pressure cell to `8.795 s` in the medium-pressure cell and `17.167 s` in the high-pressure cell. Reinjection of these cells into MATSim revealed a nonlinear behavioral response: full behavior increased car share under low and medium pressure (`+0.011`) but decreased car share under high pressure (`-0.007`), with a large high-pressure departure-time shift (`+21.39 s`).

### Step 7: time-windowed capacity-aware feedback

Question:

Does representing peak-window capacity loss change the conclusion compared with static freespeed-only correction?

Design:

Use SUMO 60-second edgeData during the `08:00-09:00` peak window. Apply:

- peak-window mean travel-time/freespeed correction
- bottleneck-only capacity factors
- non-bottleneck capacity left unchanged

Interpretation:

This is the strongest current evidence that coupling design matters scientifically.

Results text:

> Time-windowed capacity-aware feedback changed the city-scale behavioral interpretation. In the medium-pressure full-behavior case, the car-share response changed from `+0.011` under freespeed-only feedback to `-0.005` under capacity-aware feedback, while the mean travel-time penalty increased from `+6.21 s` to `+13.46 s`. In the high-pressure case, the response became nonmonotonic: travel-time and departure-time deltas no longer scaled simply with the microscopic time-loss signal. These results indicate that the capacity component of the micro-to-macro feedback is essential for representing rebound mechanisms.

## Current main conclusions

1. The pipeline has progressed from a conceptual MATSim-SUMO coupling plan to an executable outer-loop prototype.
2. SUMO is now used as the microscopic traffic-physics layer, not as a replacement for MATSim.
3. MATSim remains the faster and broader city-scale behavioral layer.
4. The current coupling is an outer-loop measured-feedback architecture:
   - MATSim generates city-scale behavioral demand.
   - A central micro-region trip slice is passed to SUMO.
   - SUMO measures peak-window bottleneck time loss and capacity signals.
   - Those signals are reinjected into MATSim.
5. Freespeed-only feedback is insufficient for the main paper mechanism because it misses bottleneck discharge capacity.
6. Time-windowed capacity-aware feedback begins to express the capacity-smoothness trade-off needed for the main paper.
7. The most important current empirical finding is not yet an emissions finding; it is that the representation of micro-to-macro coupling changes city-scale behavioral conclusions.

## Claims that are safe to make now

- The current platform can execute a MATSim-to-SUMO-to-MATSim outer-loop coupling.
- A SUMO-derived microscopic signal changes MATSim city-scale outcomes after reinjection.
- Demand and bottleneck capacity create a pressure gradient.
- Full behavioral feedback can respond nonlinearly to the same microscopic pressure spine.
- Time-windowed capacity-aware feedback can change the direction and magnitude of behavior response relative to freespeed-only feedback.

## Claims that should wait

- Ordinary eco-driving increases or decreases final citywide CO2.
- Discharge-protected eco-driving solves the rebound.
- A calibrated real-world threshold has been identified.
- MFD hysteresis has been fully demonstrated.
- The current AMF is an emissions AMF.

## Emissions proxy update

The first emissions-oriented AMF proxy has now been computed for the selected sweep spine.

Artifact:

- `05_experiment_runs/phase3_outer_loop_feedback_mvp/emissions_proxy/EMISSIONS_AMF_PROXY_REPORT.md`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/emissions_proxy/emissions_amf_proxy_selected_spine.csv`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/emissions_proxy/sumo_micro_vsp_proxy_selected_spine.csv`
- `05_experiment_runs/phase3_outer_loop_feedback_mvp/emissions_proxy/matsim_city_emissions_proxy_selected_spine.csv`

Definition:

- SUMO micro proxy uses route length, waiting time, non-waiting time loss, and depart delay.
- MATSim city proxy uses car distance, wait time, excess travel time, and mode-share changes.
- `emissions_amf_pct_proxy` compares the city-scale percentage tailpipe-proxy change with the microscopic excess-VSP percentage.

Key B3 full-behavior result:

| feedback family | pressure cell | SUMO excess VSP proxy | city emissions proxy delta | emissions AMF proxy |
|---|---:|---:|---:|---:|
| freespeed-only | `d2_b7p0` | `0.984%` | `+1.143%` | `1.162` |
| freespeed-only | `d3_b5p0` | `1.391%` | `+1.413%` | `1.016` |
| freespeed-only | `d4_b3p5` | `2.398%` | `-0.841%` | `-0.351` |
| time-windowed capacity-aware | `d2_b7p0` | `0.984%` | `+1.143%` | `1.162` |
| time-windowed capacity-aware | `d3_b5p0` | `1.391%` | `-0.498%` | `-0.358` |
| time-windowed capacity-aware | `d4_b3p5` | `2.398%` | `+0.763%` | `0.318` |

Manuscript-ready result statement:

> Replacing the travel-time proxy with an emissions-oriented proxy preserved the central coupling finding. In the full-behavior case, the city-scale emissions proxy did not follow the microscopic congestion signal monotonically. Under freespeed-only feedback, the low- and medium-pressure cells increased the city emissions proxy, whereas the high-pressure cell reduced it through behavioral avoidance. Under time-windowed capacity-aware feedback, the medium-pressure case flipped from a positive to a negative emissions response, while the high-pressure case became positive again. This nonmonotonic pattern shows why the AMF must be evaluated after both capacity feedback and behavioral adaptation are included.

What this can support now:

- A preliminary emissions AMF panel for Fig. 2 or Fig. 4.
- A stronger statement that the coupling operator changes not only travel-time outcomes but also emissions-oriented conclusions.

What still requires caution:

- The result is still a proxy, not a calibrated emissions inventory.
- It does not yet compare actual ordinary/aggressive/discharge-protected eco-driving variants.
- It should be upgraded with trajectory-level VSP bins or direct SUMO emission outputs before final manuscript claims.

## Immediate manuscript gap

The current AMF has advanced from a travel-time/capacity proxy to a first emissions-oriented proxy. For the paper's final emissions claim, the next analysis must upgrade this proxy from aggregate tripinfo/trips summaries to trajectory-level or direct emissions evidence:

- SUMO trajectory-level VSP bins or direct emissions outputs.
- Speed, acceleration, idling, and time-loss decomposition.
- Ordinary, aggressive, and discharge-protected eco-driving variants.
- Emissions AMF comparing microscopic strategy benefit with city-scale emissions response after behavioral feedback.

The current emissions proxy should remain explicitly labeled as a proxy unless direct SUMO emission models or calibrated VSP models are added later.

After the strategy-level AMF run, the immediate gap is narrower:

- The trajectory-level FCD/VSP-bin step is now complete for the static strategy spine.
- The true TraCI state-dependent discharge-protection smoke/spine step is now complete at the SUMO micro scale.
- The TraCI protected v1 MATSim reinjection and strategy AMF step is now complete.
- The TraCI protected v1 B1/B2/B3 behavior-attribution step is now complete.
- The feedback-neutrality rebound-budget step is now complete as an accounting design layer.
- The D0-D3 feedback-neutrality accounting-boundary cases are now complete.
- The first concrete D3 deployment-package MVP has been run through the same B3 full-behavior AMF interface.
- The current D3 MVP should be interpreted as a strict induced-demand-neutral deployment envelope: existing car users may still shift away from car, but initially non-car users are not allowed to be attracted into car by the intervention.
- The D3 mild/neutral calibration sweep is now complete for a 3-cell x 5 x 5 grid. It quantifies route-cost and induced-demand guard strengths instead of treating "demand management" as a qualitative label.
- The remaining immediate gap is to refine the grid around the sign-change boundary and add stochastic seeds before treating the numerical thresholds as final.
- A later emissions upgrade should use direct SUMO emission devices or calibrated MOVES/PHEMlight factors rather than the current proxy.

## Suggested figure mapping

### Figure 1: cross-scale mechanism and evidence chains

Show three-layer closed loop:

- vehicle layer: smoothing reduces acceleration/idling emissions
- bottleneck layer: smoother starts can increase headway and reduce discharge
- city layer: costs trigger route, departure-time, and mode-choice feedback

Map to five evidence chains:

- coupling changes conclusions
- effective domains and phase boundary
- behavioral feedback sources
- traffic-flow physical mechanism
- discharge-protected solution

### Figure 2: coupling framework changes conclusions

Use the same pressure cells and behavior variants across:

- no feedback / baseline
- static feedback
- SUMO-derived freespeed feedback
- time-windowed capacity-aware feedback

Main visual:

- bars or connected points for mean travel-time delta, car-share delta, and emissions AMF once available.

### Figure 3: capacity-smoothness trade-off

Use SUMO evidence:

- micro-region time loss
- bottleneck capacity factor
- future eco-driving variants: ordinary, aggressive, discharge-protected

### Figure 4: effective-domain phase map

Use 3 x 3 demand/capacity sweep:

- x-axis: demand multiplier
- y-axis: bottleneck capacity or speed
- color: SUMO pressure, citywide emissions AMF, or travel-time proxy AMF

### Figure 5: physical mechanism

Use edgeData and link-level traces:

- bottleneck time loss
- spillback or queue indicators
- patient-zero link if implemented
- MFD/hysteresis if implemented

### Figure 6: discharge-protected eco-driving

Compare:

- human baseline
- ordinary eco-driving
- aggressive smoothing
- discharge-protected eco-driving

Main expected result:

- ordinary/aggressive smoothing may reduce vehicle-level emissions but increase city-level cost near the critical domain.
- discharge-protected smoothing should preserve discharge capacity; the open city-scale question is whether this also avoids rebound after MATSim behavioral feedback.

## Draft Results section skeleton

### Result 1: A coupled testbed separates behavioral feedback from microscopic physics

> We constructed a two-layer testbed in which MATSim represents city-scale demand and behavioral adaptation, while SUMO represents a central microscopic bottleneck region. The MATSim layer was run under a behavioral ablation ladder, allowing route choice, departure-time choice, and mode choice to be activated sequentially. This design lets the same microscopic signal be reinjected into increasingly flexible behavioral systems and therefore identifies where cross-scale amplification arises.

### Result 2: SUMO-derived feedback changes the MATSim equilibrium

> The first outer-loop experiments closed the MATSim-SUMO-MATSim path. MATSim demand slices were simulated in SUMO, SUMO produced measured time-loss signals, and these signals were reinjected into MATSim. The reinjected scenarios changed mean travel time and behavioral indicators relative to the corresponding MATSim baselines, demonstrating that microscopic congestion signals can propagate into the city-scale behavioral equilibrium.

### Result 3: demand and bottleneck capacity create a nonlinear response spine

> A 3 x 3 microscopic sweep over demand and bottleneck speed generated a pressure gradient with increasing mean time loss. However, the city-scale response after reinjection was not a simple monotonic function of the microscopic signal. In the full-behavior case, low and medium pressure increased car share, whereas high pressure decreased car share and shifted departure timing. This indicates that behavioral feedback can either absorb or avoid microscopic penalties depending on the pressure regime.

### Result 4: capacity-aware feedback changes the interpretation

> When the same SUMO signals were translated into time-windowed capacity-aware MATSim corrections, the interpretation changed. In the medium-pressure full-behavior case, the car-share response changed sign relative to freespeed-only correction, and the travel-time penalty more than doubled. The result shows that bottleneck discharge capacity is a scientifically consequential part of the coupling operator.

### Result 5: emissions AMF turns microscopic benefits into cross-scale classifications

> The emissions-oriented AMF compares the microscopic SUMO emissions proxy with the city-scale MATSim tailpipe proxy after behavioral feedback. In the current synthetic strategy spine, this converts apparently beneficial microscopic smoothing into explicit cross-scale classifications such as benefit preserved, benefit attenuated, benefit reversed, harm preserved, or harm mitigated by behavior. The first strategy-level AMF result shows that ordinary eco-driving and the static protected proxy can reduce SUMO excess VSP while increasing the MATSim city emissions proxy, making the main low-carbon claim directly testable rather than inferred from travel time alone.

### Result 6: strategy-level eco-driving benefits can reverse after behavioral feedback

> Strategy-specific feedback experiments show that the sign of an eco-driving benefit can change across scales. Ordinary eco-driving and the static discharge-protected proxy reduced SUMO excess VSP proxy in all pressure cells, but after their signals were reinjected into the B3 full-behavior MATSim model, the city emissions proxy increased relative to the human strategy. Aggressive smoothing increased the microscopic emissions proxy and preserved harm in the low- and high-pressure cells, while its medium-pressure harm was mitigated by a reduction in car-trip share. These results convert the AMF from a coupling diagnostic into a strategy diagnostic: the relevant question is not only whether a controller lowers microscopic emissions, but whether the coupled city response preserves, attenuates or reverses that benefit.

### Result 7: runtime discharge protection preserves discharge but does not yet solve city rebound

> Replacing the static protected proxy with a TraCI state controller produced a more conservative but more credible discharge-protection result. The controller applied ordinary eco-smoothing away from the micro-region bottleneck and switched to human-like discharge parameters on upstream-approach and bottleneck links. Across the three pressure cells, the controller completed without control errors, preserved or improved observed bottleneck peak outflow relative to the human baseline, and retained negative excess-VSP and high-VSP-share deltas. However, after the TraCI protected signal was reinjected into MATSim, all three cells remained `benefit_reversed`: the microscopic VSP benefit became a city-scale emissions-proxy increase. This shows that discharge protection is necessary but not sufficient in the current synthetic setup; the remaining failure mode is behavioral feedback that increases car-trip share.

### Result 8: behavior attribution identifies the rebound channel

> The `protected_traci_v1` failure was decomposed by reinjecting the same SUMO signal into the B1, B2, and B3 behavioral ladder. In all three pressure cells, B1 route choice already reversed the microscopic VSP benefit into a small positive city emissions-proxy change. Adding departure-time choice changed the result negligibly. Adding mode choice produced the dominant amplification, raising car-trip share by `+0.010`, `+0.015`, and `+0.024` in the low-, medium-, and high-pressure cells. This does not prove that a vehicle controller can or should directly control route choice or mode share. It defines the next boundary experiment: test whether network-neutral and demand-neutral deployment conditions are necessary for a discharge-protected microscopic benefit to remain beneficial at city scale.

### Result 9: the rebound budget makes the boundary test explicit

> A feedback-neutrality budget was computed from the B1/B2/B3 attribution. In the low-, medium-, and high-pressure cells, the observed B3 city rebound is `+0.008889`, `+0.041504`, and `+0.035297`. Mode choice accounts for `76.4%`, `93.3%`, and `94.6%` of these rebounds, but route-only redistribution remains positive in all three cells. A demand-neutral accounting bound that removes the B3-minus-B2 mode increment still leaves a positive B2 residual, while a network-neutral accounting bound that removes only the route-only component leaves departure and mode feedback active and also remains positive. The next experiment must therefore compare integrated feedback-neutral boundary cases, not claim that either network neutrality or demand neutrality alone is sufficient.

### Result 10: integrated feedback neutrality reaches only an accounting break-even

> The D0-D3 boundary cases make the deployment condition explicit. D0, the observed discharge-only full-behavior result, remains `still_reversed` in all three pressure cells. D1, which offsets route-only redistribution, also remains `still_reversed`; D2, which offsets mode-choice rebound, likewise remains `still_reversed`. Only D3, which offsets both route redistribution and mode-demand rebound, reaches `near_break_even_boundary`, with residual city deltas of `+0.000005`, `+0.000002`, and `0.000000`. This is not evidence of a universal fix. It is an accounting boundary: a real deployment package would still need to be simulated and shown to cross break-even under B3 full behavioral feedback.

### Result 11: the first concrete D3 deployment package is conditional and policy-dominated

> The D3 accounting boundary was translated into a runnable MATSim B3 deployment MVP: TraCI `protected_traci_v1` supplies the microscopic signal, while the MATSim deployment package uses a cost-neutral network and a car-demand cap. All three low-, medium-, and high-pressure runs completed. The city emissions proxy becomes negative in all three cells (`-0.190673`, `-0.182344`, and `-0.184080`), so the cross-scale direction changes to `benefit_preserved`. However, this is not a controller-only success. The deployment reduces car-trip share by `-0.100`, `-0.091`, and `-0.092`, and car-km by more than `530 km` in each case. The result should therefore be reported as a policy-dominated conditional deployment benefit, not as proof that discharge-protected eco-driving alone guarantees city-scale emissions reductions.

### Result 12: mild/neutral calibration gives a quantitative deployment boundary

> The strict D3 package was relaxed into a two-dimensional calibration sweep over `route_guard` and `demand_guard`. `route_guard` measures the fraction of SUMO-derived network side effect neutralized, while `demand_guard` measures the fraction of initially non-car agents protected from induced car demand. Across `75` MATSim B3 runs (`3` pressure cells x `5` route-guard levels x `5` demand-guard levels), all runs completed successfully. The low-pressure cell is already close to break-even without guards (`+0.000199`) and crosses into `benefit_preserved` with a small route guard (`route_guard = 0.25`, `demand_guard = 0`, city delta `-0.004480`). The medium-pressure cell needs a clearer guard: the nearest preserved break-even grid point is route-only (`route_guard = 0.75`, `demand_guard = 0`, city delta `-0.002043`), while a demand-only guard of `0.25` also avoids reversal but overshoots into a more policy-dominated reduction (`-0.062044`). The high-pressure cell avoids reversal with either demand-only `0.25` (`-0.006640`) or route-only `0.50` (`-0.004129`). These results turn the deployment condition into a measurable boundary: stronger demand management is sufficient, but not always the closest-to-boundary package; near-break-even deployment can require route-cost control rather than broad demand suppression.

### Result 13: refined stochastic calibration separates mean and seed-stable boundaries

> The coarse D3 boundary was refined around the sign-change points with `0.05`- to `0.10`-scale guard steps and three stochastic MATSim seeds. Across `123` B3 runs, all cases completed with exit code `0`. The refined table shows that the deployment boundary is real but stochastic: mean sign-change and seed-stable sign-change are not identical. In the low-pressure cell, a demand-only guard of `0.15` is sufficient on the cross-seed mean (`-0.019705`) and preserves the benefit in two of three seeds, while an all-seed threshold appears at `0.25`. In the medium-pressure cell, `demand_guard = 0.15` is again the weakest mean-plus-majority boundary (`-0.011142`), but no all-seed boundary is found in the tested grid. In the high-pressure cell, `demand_guard = 0.15` is both mean-preserving and all-seed preserving (`-0.039755`). A route-only high-pressure near-break-even point at `route_guard = 0.45` is numerically close to zero (`-0.000904`) but seed-unstable, preserving the benefit in only one of three seeds. The manuscript-safe conclusion is therefore not a single universal guard value; it is a pressure-dependent deployment envelope with explicit stochastic uncertainty.

### Result 14: medium-pressure extra seeds confirm a probabilistic boundary

> A targeted medium-pressure robustness sweep reran `d3_b5p0` with ten stochastic seeds at `demand_guard = 0.15, 0.20, 0.25, and 0.30`. All `40` MATSim B3 runs completed with exit code `0`. The result strengthens the mean-plus-majority interpretation but does not produce an all-seed threshold. At `demand_guard = 0.15`, the city emissions-proxy delta is `-0.020570` and `8/10` seeds preserve the microscopic benefit. At `0.20`, `7/10` seeds preserve; at `0.25` and `0.30`, `9/10` seeds preserve. Thus the medium-pressure boundary is robust in expectation and in most stochastic realizations, but not deterministic across all tested seeds. For the manuscript, this should be reported as a probabilistic deployment boundary rather than a hard policy threshold.

### Deployment-boundary interpretation for manuscript writing

The strict D3 MVP should not be described as a literal rule that permanently fixes each traveller's mode. The more defensible interpretation is an induced-demand-neutral deployment envelope:

- Existing car users are still allowed to leave car if the full system makes car less attractive.
- Initially non-car users are not allowed to become induced car demand because the vehicle-control intervention has reduced car generalized cost.
- Additional car-km and route redistribution are treated as side effects that must be bounded if the microscopic benefit is to be interpreted as a city-scale benefit.

This deployment envelope maps to real transport policy instruments rather than to the vehicle controller itself:

| Model constraint | Policy interpretation | Candidate real-world instruments |
|---|---|---|
| No induced non-car to car shift | Do not let eco-driving make car travel more attractive than the baseline | parking pricing or supply caps, congestion pricing, access permits, employer commute management, low-emission or low-traffic zones |
| Existing car users may shift out | Demand management can still reduce car exposure | transit improvement, parking cash-out, mobility credits, flexible departure-time programs |
| No extra car-km or route spillover | Prevent city-scale rebound through detours or redistributed congestion | distance-based road pricing, cordon pricing, route guidance with externality constraints, bottleneck-protection signal control |
| Cost-neutral car generalized cost | Offset intervention-induced car attractiveness | a toll, parking fee, access charge, or credit adjustment calibrated against the car utility gain |

For the paper, the boundary should be reported quantitatively. A useful calibration ladder is:

| Envelope | Quantitative target | Interpretation |
|---|---|---|
| strict | `Delta car share <= 0`, `Delta car-km <= 0`, near-zero non-car-to-car attraction | current D3 MVP; a strong upper-bound demand-management test |
| neutral | `Delta car share <= 0` and `Delta car-km <= 0`, without forcing a large car-share decline | realistic induced-demand-neutral deployment target |
| mild | `Delta car share <= +0.5 percentage point` and `Delta car-km <= +1%` | tolerance band for stochastic variation or weaker policy |

The generalized-cost implementation can be written as:

```text
U_car = beta_time * travel_time
      + beta_money * (fuel_cost + toll + parking)
      + mode_constant
      + other terms
```

If eco-driving improves car utility by `Delta U_car`, the policy-neutralizing charge can be approximated as:

```text
required_charge ~= Delta U_car / abs(beta_money)
```

This turns "demand management" from a vague qualitative phrase into a measurable deployment condition: the experiment should tune the minimum toll, parking, access, or car-availability guard needed to keep `Delta car share`, `Delta car-km`, and route side effects inside the chosen envelope.

### Eco-driving and demand-management taxonomy for manuscript writing

Low-carbon control strategies should be separated from deployment-side demand management:

| Class | Concrete examples | Role in the paper |
|---|---|---|
| Vehicle-control strategies | human baseline, ordinary eco-driving, aggressive smoothing, signal-aware eco approach/departure, queue-aware eco-driving, V2I speed guidance, discharge-protected eco-driving | Test whether microscopic VSP, idling, hard-acceleration and discharge-capacity effects are beneficial or harmful |
| Demand-management strategies | congestion pricing, parking management, access permits, low-traffic zones, employer commute management, mobility credits, transit/bike/walk improvements | Test whether deployment conditions prevent induced car demand from erasing microscopic benefits |
| Network-side-effect controls | route guidance with externality constraints, bottleneck metering, cut-through restrictions, signal/ramp coordination | Test whether route redistribution and extra car-km are bounded after microscopic control changes generalized cost |

The current deployment-boundary parameters map to these policy classes as abstractions rather than literal instruments:

| Model abstraction | Primary real-world interpretation | Notes |
|---|---|---|
| `demand_guard` | Suppression of induced non-car-to-car shifts | Closest to parking management, access control, commute management and alternative-mode support; it summarizes mode-choice effects, not a specific percentage change in a single policy lever |
| `route_guard` | Suppression of route redistribution, extra car-km and network side effects | Closest to route guidance, area traffic management, cordon design, bottleneck metering and externality-aware signal/ramp control |
| `cost_neutrality` | Offsetting the car generalized-cost reduction created by eco-driving | Can be implemented through congestion charges, parking fees, access prices, mobility credits or other generalized-cost adjustments |

Parking management mainly corresponds to `demand_guard` because parking cost, supply and permits directly affect mode choice and car-trip attractiveness. If implemented as a monetary term, parking also contributes to `cost_neutrality`. If parking search, curbside friction or parking entrance queues are explicitly simulated, parking can additionally affect `route_guard` or car-km side effects.

Manuscript-safe interpretation:

> A calibrated guard is not a literal toll, fee or parking-supply percentage. It is the deployment-envelope strength required to keep car share, car-km and route side effects within a specified bound. A real policy package must later be translated into these modeled effects before it can be compared with the simulated boundary.

Result wording:

> Discharge-protected eco-driving is not treated as a universal standalone fix. We evaluate whether its city-scale benefits can be preserved under an induced-demand-neutral deployment envelope. This envelope is operationalized by constraints on car mode share, car-km, and route-cost side effects, representing policy instruments such as parking management, congestion pricing, access permits, and demand-management measures.

### Real-road validation bridge

The synthetic spine has now been extended to a first real-road SUMO-only smoke using the Open Berlin to Berlin-Mitte mapping package. The selected real bottleneck is a four-edge SUMO cluster (`154381208#1`, `-195430952`, `-38505062#0`, `-461900066`) crossed by 1,073 passenger vehicles in the selected `50400-54000 s` route-slice window. This experiment is not yet a full city validation because it excludes full background traffic and does not yet reinject SUMO signals into MATSim B1/B2/B3.

This first four-edge cluster should be described as an early engineering gate rather than the final manuscript's canonical single-bottleneck case. After the Open Berlin citywide census, the formal Layer 1 bottleneck should be reselected from the census-first candidate pool and revalidated with fresh human/protected SUMO smoke.

The first smoke result is useful as an engineering and mechanism bridge:

| Signal | Human baseline | Protected TraCI v1 | Interpretation |
|---|---:|---:|---|
| completed vehicles | 1,073 | 1,073 | the selected slice is executable in SUMO |
| teleports/collisions | 2 | 5 | protected run is usable as a smoke but not yet a clean validation baseline |
| mean time loss | 163.37 s | 149.89 s | protected control does not create a delay penalty in this isolated slice |
| cluster peak outflow | 5,220 veh/h | 5,460 veh/h | discharge protection is observed at the selected real cluster |
| all-route high-VSP share | 0.1692 | 0.1363 | protected smoothing reduces high-VSP exposure away from the bottleneck |

The important manuscript-safe interpretation is that protected control can be ported from the synthetic micro-region to a real Berlin-Mitte SUMO cluster and can reach the intended upstream/bottleneck links. However, the extra teleports/collisions and missing full-background demand mean this should be reported as a real-road feasibility gate, not as final external-validity evidence.

### Real-road time-windowed AMF bridge

The first real-road positive micro-benefit input is `protected_static_weaker`, selected after the direct SUMO emissions calibration pass. In the canonical `60333313` / Molkenmarkt route slice, it reduces direct SUMO route-slice CO2 by `-0.736782%` and micro-region CO2 by `-4.732759%` while preserving the discharge gate. This provides an admissible micro-benefit signal for city-scale propagation, unlike the earlier TraCI protected setting that reduced high-VSP exposure but increased direct CO2.

The first Open Berlin B1/B2/B3 propagation used a static compression of the same SUMO signal on MATSim link `60333313`. This diagnostic result already showed the main cross-scale warning: B3 full behavior changed from a short 3-iteration `benefit_preserved` signal (`-0.093230%`) to a 20-iteration `benefit_reversed` signal (`+0.065324%`, AMF `-0.088661`). The B1/B2/B3 20-iteration static attribution suggested that departure-time choice was the sign-changing channel in that compressed-feedback setting: B1 preserved the benefit (`-0.059347%`), B2 reversed it (`+0.074313%`), and B3 remained reversed (`+0.065324%`).

The feedback operator was then upgraded to MATSim-native `networkChangeEvents`, preserving the one-minute SUMO speed/capacity signal instead of collapsing it into an all-day network edit. This changed the scientific interpretation. Under the time-windowed operator, the 3-iteration B1/B2/B3 pilot was already reversed at every behavior level: B1 `+0.030685%`, B2 `+0.110131%`, and B3 `+0.094285%`. Thus the coupling operator is not implementation plumbing; it changes which behavioral channel appears responsible for the rebound.

The 20-iteration time-windowed B3 check strengthens the real-road AMF bridge. The B3 city tailpipe proxy rises by `+0.123807%` despite the direct SUMO CO2 benefit, giving an AMF proxy of `-0.168038`. The mechanism is not simply induced car demand: car trips decrease by `22` and car-trip share falls slightly, but total car distance increases by `927.026 km` (`+0.118530%`), mean car travel time increases by `+4.725 s`, and moving excess time increases by `+2.551 s`. Manuscript-safe wording:

> In the real-road Open Berlin bridge, preserving the time structure of the SUMO bottleneck signal made the city-scale rebound stronger, not weaker. The longer B3 adaptation run reversed a measured microscopic CO2 benefit even though net car trips declined. This indicates that city-scale reversal can arise through route-distance and network-cost composition, not only through induced car demand.

This distinction should be kept explicit in the manuscript. The synthetic deployment-boundary experiments identified induced car demand as a major failure mode, especially through mode-choice feedback. The real-road B3 time-windowed check shows a second failure mode: a microscopic benefit can be erased even when car-trip count falls, if the adapted city equilibrium produces longer car routes, redistributed network costs, or more moving excess time. These two mechanisms should be reported as complementary rebound channels rather than collapsed into a single "more cars" explanation:

| Rebound channel | Observable signature | Current evidence |
|---|---|---|
| induced car demand | car trips or car share increase after the intervention | synthetic TraCI protected B3 and deployment-boundary tests |
| route-distance / network-cost rebound | car trips do not increase, but car-km, travel time, or excess time rise | Open Berlin time-windowed B3 20it check |

Manuscript implication: a credible city-scale eco-driving claim must pass both tests. It must avoid induced car demand, and it must avoid route redistribution or network-cost changes that increase car-km or excess time enough to offset the microscopic CO2 gain.

This result should be treated as a strong single-bottleneck bridge, not yet the final external-validity claim. It is single-seed, single-bottleneck, and still uses a MATSim tailpipe proxy rather than the final replacement-style hybrid emissions accounting. The next paper-relevant robustness step is to run the same time-windowed B3 20-iteration propagation for `protected_static_balanced` and `protected_static_weak_sigma_only`. Full dynamic B1/B2 20-iteration attribution should be run only if the manuscript needs a long-adaptation decomposition figure; the current 3-iteration dynamic ladder already shows that the feedback operator changes the apparent rebound channel.

Update after robustness:

The time-windowed B3 20-iteration robustness check has now been completed for all three strict-pass real-road micro-benefit inputs:

| strategy | micro route CO2 % | city proxy % | AMF proxy | car trips | car-km % | mechanism signature |
|---|---:|---:|---:|---:|---:|---|
| `protected_static_weaker` | -0.736782 | 0.123807 | -0.168038 | -22 | 0.118530 | route-distance / network-cost rebound |
| `protected_static_balanced` | -0.266825 | 0.069831 | -0.261712 | 28 | 0.059826 | mixed induced-car and route-distance rebound |
| `protected_static_weak_sigma_only` | -0.214516 | 0.128694 | -0.599927 | -23 | 0.104582 | route-distance / network-cost rebound |

Manuscript finding:

> In the real-road Open Berlin bridge, all three calibrated micro-benefit inputs reduced direct SUMO CO2 but increased the city-scale tailpipe proxy after time-windowed B3 behavioral adaptation. The reversal was robust across primary, discharge-positive and minimal-change protected variants. Its mechanism was not uniform: one case showed a small induced-car component, while two cases showed higher car-km and excess time despite fewer car trips. Thus the city-scale failure mode is broader than induced demand alone.

This robustness result strengthens the main text but also sets a boundary: the current evidence is still a single-bottleneck bridge. The next manuscript-grade step is replacement-style hybrid emissions accounting and then representative multi-bottleneck validation, rather than more single-bottleneck strategy variants.

### Signal-sufficiency and preserved-benefit boundary

A second mechanism has now been added to the manuscript logic: exposure or signal sufficiency. The Open Berlin B3 20it robustness results do not only show that behavioral feedback can reverse a micro benefit. They also show that a single-bottleneck micro benefit may be too small to move the city total.

The city-scale accounting target is:

```text
Delta E_city =
Delta E_SUMO_micro_region
+
Delta E_MATSim_outside_micro_region
```

A city-level preserved benefit requires:

```text
Delta E_SUMO_micro_region + Delta E_MATSim_outside_micro_region < 0
```

The signal-sufficiency diagnostic compares the direct SUMO micro benefit with the MATSim B3 city proxy rebound. Under a micro-region replacement interpretation:

| strategy | micro-region benefit | city rebound proxy | equivalent bottlenecks for break-even | rebound reduction needed |
|---|---:|---:|---:|---:|
| `protected_static_weaker` | `6.94 kg` | `179.77 kg` | `25.9` | `96.1%` |
| `protected_static_balanced` | `5.95 kg` | `101.40 kg` | `17.0` | `94.1%` |
| `protected_static_weak_sigma_only` | `0.44 kg` | `186.86 kg` | `428.6` | `99.8%` |

This should be written as a boundary finding:

> Directionally correct microscopic CO2 reductions are not sufficient for city-scale preserved benefit. The micro signal must also be large enough, broadly enough deployed, and protected from route/cost and demand-side rebound. In the Open Berlin single-bottleneck bridge, the micro benefit is real but below the exposure threshold required to offset outside-network changes.

This makes the Nature-style conclusion more interesting. The paper is not merely asking whether eco-driving helps. It is identifying the preserved-benefit boundary over:

- bottleneck coverage;
- penetration rate;
- micro-effect size;
- route/cost side effects;
- demand-management or cost-neutrality guards;
- B1/B2/B3 behavioral degrees of freedom.

The expected final figure should therefore be a boundary surface or phase diagram, not just a bar chart of strategies.

### Citywide accounting and bottleneck-selection frame

For the final paper, citywide emissions should be written as replacement-style hybrid accounting rather than as a simple sum of independent MATSim and SUMO estimates:

```text
E_city =
E_SUMO(micro regions, selected time bins)
+
E_MATSim(all links/time bins outside those micro regions)
```

This means MATSim supplies citywide behavior, routes, departure times, mode choice and full-network car-km, while SUMO replaces selected micro-region/time-bin emissions with trajectory-level evidence. The micro-region contribution should be masked out of the MATSim emissions table to avoid double counting.

The models should be aligned through interface metrics rather than identical trajectories. The key aligned quantities are micro-region inflow/outflow, travel time, time loss, outflow/effective capacity, queue or spillback proxy, per-km emissions proxy, and time-windowed link-level cost/capacity corrections. In manuscript language: SUMO supplies micro-physical signals; MATSim propagates city behavioral responses.

The real-road bottleneck strategy should be reported in three layers:

| Layer | Purpose | Manuscript interpretation |
|---|---|---|
| Single-bottleneck validation | Prove one high-quality real bottleneck can be simulated, controlled and summarized | engineering/mechanism gate, not final citywide validation |
| Open Berlin citywide bottleneck census | Rank citywide links/corridors/junctions/areas by flow, speed, delay, queue, spillback risk, activity/OD relevance and SUMO matchability | parent population for external validity |
| Representative multi-bottleneck panel | Select 5-10 bottlenecks across signalized intersections, arterial corridors, merges/weaves, bridges/narrow passages and commercial-center corridors | weighted external-validity panel |

Berlin-Mitte should be described as the currently available SUMO cutout coverage area. It is not the citywide bottleneck universe. Important Open Berlin bottlenecks outside Berlin-Mitte require new SUMO cutouts or expanded SUMO coverage before they can enter the multi-bottleneck panel.

The first citywide census has now been generated from Open Berlin `v6.4 / 1pct / 0it` MATSim outputs. It parses 202,828 road-mode links, streams 6,869,572 `left link` events, retains 36,230 candidate links after minimum observed-count and peak-hour gates, and writes a top-500 candidate table plus a preliminary 10-link panel. The ranking uses full-scale-equivalent proxies from the 1% sample and log-scaled flow, delay and activity-exposure terms, so it should be presented as a parent-population screening index rather than a calibrated congestion measurement.

The immediate manuscript value is methodological:

| Census output | Role in the paper | Caveat |
|---|---|---|
| top-500 citywide candidate table | demonstrates that bottleneck selection starts from the Open Berlin citywide MATSim universe | link-level ranking still needs corridor/junction grouping |
| preliminary 10-link panel | gives a first representative panel across bottleneck types | not yet final; requires topology, geometry and SUMO-cutout feasibility QA |
| Berlin-Mitte overlap flag | identifies candidates immediately simulatable with the existing SUMO asset | non-overlap candidates are not invalid; they require new SUMO cutouts |
| full-scale-equivalent flow/v/c proxies | makes the 1% smoke useful for screening | not a substitute for calibrated counts or converged Open Berlin iterations |

The first panel-QA pass separates two roles that should not be confused in the manuscript. The immediate panel is an engineering panel: 9 of the 10 preliminary candidates are inside the existing Berlin-Mitte SUMO cutout, and 8 are close enough to existing SUMO edges to proceed to route-gate tracing before SUMO smoke. This is useful for quickly repeating the human/protected real-road test across more bottleneck types. The external-validity panel is different: it removes the SUMO-overlap component from the score and marks high-scoring outside-Mitte candidates that would require new SUMO cutouts or expanded coverage.

The first decision package recommends three immediate Berlin-Mitte smoke candidates: `60333313` (arterial corridor), `-24242882` (bridge/narrow passage), and `-159081775` (commercial/activity-center corridor). It also marks three outside-Mitte candidates for new-cutout feasibility: `330951949#0`, `226972815`, and `322543975`. This gives a manuscript-safe transition from a single real bottleneck to a multi-bottleneck validation route without claiming full citywide representativeness too early.

For manuscript structure, these three immediate anchors should also serve as the formal Layer 1 reselection pool. Each anchor should be expanded into a SUMO route-gated cluster and rerun under human/protected TraCI. The cleanest and most interpretable result should become the canonical single-bottleneck mechanism case; the others become the beginning of the multi-bottleneck panel.

The route-gated SUMO inputs for these three anchors have now been prepared. `60333313` has the strongest route exposure, with 12,509 all-day matching vehicles and 1,029 vehicles in the selected 15:00-16:00 slice. `-159081775` is a moderate-exposure commercial/activity-center candidate, with 2,211 all-day matching vehicles and 198 vehicles in the selected 16:00-17:00 slice. `-24242882` is a lower-flow bridge/narrow-passage candidate, with 576 all-day matching vehicles and 52 vehicles in the selected 17:00-18:00 slice. This exposure gradient is useful: it tests whether the protected-control signal survives across high-, medium-, and low-exposure real-road bottleneck candidates.

The first multi-bottleneck SUMO-only smoke pass has now completed for all three census-first anchors using a common 10 s FCD sampling period. All final human/protected runs completed with zero teleports/collisions and zero control errors. `60333313` / Molkenmarkt is the strongest current formal Layer 1 case: protected v1 reduces mean time loss by 11.56 s, reduces route-slice high-VSP share by 0.0320, and increases observed cluster peak outflow by 720 veh/h relative to human. `-24242882` is clean and shows the same sign pattern, but its 52-vehicle selected slice is too sparse for the canonical case. `-159081775` is scientifically useful for the opposite reason: protected v1 lowers high-VSP share but reduces peak outflow by 300 veh/h, making it a real-road panel example of the capacity-smoothness trade-off rather than a protected-success canonical case.

Manuscript implication: the old four-edge Berlin-Mitte cluster should remain described as an engineering gate. The census-first canonical single-bottleneck case is now `60333313`, pending focused validation and SUMO-to-MATSim interface metrics. The other two anchors should be retained as the beginning of a representative multi-bottleneck panel, not discarded as failed experiments.

The focused canonical validation package for `60333313` adds one important methodological refinement: the final canonical run is role-aware. The upstream and target edges receive discharge protection, while downstream edges remain diagnostic context rather than discharge-control links. This avoids overstating the protected zone and gives a cleaner interface for MATSim feedback. In this role-aware run, both human and protected cases complete 1,029 vehicles with zero teleports/collisions and zero control errors. Protected v1 lowers mean time loss by 4.69 s, lowers route-slice high-VSP share by 0.0298, and increases target/core peak outflow by 240 veh/h. At the same time, waiting time rises by 4.18 s and the simple trip-level excess proxy rises slightly. The manuscript should present this as a clean micro-physical signal, not as a standalone emissions victory.

The direct SUMO emissions gate then prevents a stronger claim. Using SUMO `--emission-output`, route-level `emissionClass="HBEFA3/PC_G_EU4"`, 1 s emission devices, and step-scaled output, protected v1 increases CO2 by 51.424 kg over the full route slice (+2.91%) and by 3.419 kg inside the canonical micro-region (+2.33%). This is the most important real-road lesson so far: lower high-VSP share and protected discharge are not equivalent to a direct micro-emissions benefit. The current `60333313` case is therefore a clean interface/mechanism case but not yet a positive micro-emissions case.

Manuscript implication: VSP/high-VSP metrics should be written as mechanism diagnostics, not as final emissions evidence. A direct emissions result must come either from SUMO emission devices, HBEFA/PHEMlight/MOVES-style factors, or a replacement-style hybrid accounting table. Until such a gate is negative, the correct statement is that the controller altered the physical ingredients of emissions; it did not yet prove microscopic CO2 reduction on this real-road slice.

Wrapper-method wording:

> We first used the existing Berlin-Mitte SUMO cutout as an engineering gate, then constructed a citywide Open Berlin bottleneck census to avoid selecting bottlenecks solely from the available micro-simulation footprint. The census produces both an immediate Berlin-Mitte test panel and an outside-footprint expansion panel; only the latter should be interpreted as the path toward citywide external validity.

Immediate next analysis:

> Run a real-road micro-emissions calibration/comparison pass before positive AMF claims. The immediate question is whether any controller setting, such as weaker smoothing, ordinary eco-driving, or a refined discharge-protected rule, can reduce direct SUMO CO2 without sacrificing bottleneck discharge. If no setting passes this gate, the next B1/B2/B3 experiment should be framed as propagation of an adverse or ambiguous SUMO signal rather than as amplification of a microscopic emissions benefit.

The real-road micro-emissions calibration pass now gives the first direct CO2-positive candidates. The experiment compares the synthetic strategy ladder (`ordinary`, `aggressive`, `protected`) plus weaker/refined protected variants on the same `60333313 / Molkenmarkt` route slice using direct SUMO `HBEFA3/PC_G_EU4` emission output. The result is sharper than the VSP-only story:

| strategy | route-slice CO2 delta | micro-region CO2 delta | peak outflow delta | interpretation |
|---|---:|---:|---:|---|
| `ordinary` | `+2.102%` | `+1.934%` | `+240 veh/h` | smoother VSP proxy does not imply direct CO2 benefit |
| `aggressive` | `+8.580%` | `+3.293%` | `+60 veh/h` | strong smoothing is harmful on direct CO2 |
| `protected_traci_v1` | `+2.912%` | `+2.332%` | `+240 veh/h` | current state-dependent controller protects discharge but fails the CO2 gate |
| `protected_static_weaker` | `-0.737%` | `-4.733%` | `0 veh/h` | strict-pass direct micro-emissions candidate |
| `protected_static_weak_sigma_only` | `-0.215%` | `-0.297%` | `+300 veh/h` | smaller but discharge-positive candidate |
| `protected_static_balanced` | `-0.267%` | `-4.062%` | `+360 veh/h` | strongest discharge-preserving compromise |

Manuscript interpretation: direct micro-emissions benefits are achievable on the real-road slice, but only after calibrating the protected strategy. The current TraCI controller should not yet be presented as the final solution; it is a controller-development baseline. For the next real-road AMF experiment, the study should use a strict-pass calibrated variant such as `protected_static_balanced` or `protected_static_weaker` as the micro-benefit input, and separately continue refining the state-dependent TraCI implementation so that the final controller can reproduce the calibrated static benefit.

The high-VSP signal for the strict-pass variants is consistent but not rank-equivalent to CO2. The human baseline high-VSP share is `0.161648`. `protected_static_weaker` lowers it to `0.140574` (`-0.021074`, about `-13.0%`), `protected_static_weak_sigma_only` lowers it to `0.137708` (`-0.023940`, about `-14.8%`), and `protected_static_balanced` lowers it to `0.132323` (`-0.029325`, about `-18.1%`). All three therefore have a genuine smoothing/high-VSP benefit signal, but the largest high-VSP reduction is not the largest CO2 reduction. This is useful for the paper because it shows that high-VSP reduction is a necessary mechanism signal but not a sufficient or monotonic surrogate for direct emissions benefit.

Mechanism synthesis for Results:

- The useful signal hierarchy is now clear. Direct SUMO CO2 is the hard outcome; high-VSP share, acceleration, waiting/idle share, time loss and outflow are explanatory signals. A strategy can improve the explanatory signal while failing the outcome.
- Ordinary eco-driving is the first warning case. It lowers the high-VSP/acceleration-style signal and improves delay, but direct CO2 rises. This means mild smoothing can move vehicles into a less efficient low-speed or idling regime even when severe acceleration events fall.
- Aggressive smoothing is the cleanest negative control. It reduces high-VSP exposure more strongly, but increases waiting/time loss and direct CO2. This is the vehicle-level version of the capacity-smoothness trade-off: smoothness obtained through slower response or larger headways can create emission-relevant operating penalties.
- Current `protected_traci_v1` is an important mechanism bridge but not the final controller. It protects discharge and lowers high-VSP share, yet direct CO2 rises. This shows that discharge protection is necessary but not sufficient; the controller must also avoid additional waiting, idling and low-speed crawling.
- The strict-pass variants occupy a calibrated middle regime. `protected_static_weaker`, `protected_static_weak_sigma_only`, and `protected_static_balanced` reduce direct CO2 while preserving or improving outflow. They do not maximize smoothing. They reduce inefficient stochastic fluctuations while keeping acceleration/headway close enough to human discharge behavior.

Result claim that can support the Nature storyline:

> The microscopic layer already contains a sign-change boundary. Below this boundary, reduced stochasticity or moderate smoothing lowers trajectory-level CO2 without sacrificing discharge. Beyond it, stronger smoothing still looks beneficial in high-VSP diagnostics but increases direct CO2 through waiting, idling or low-speed exposure. Therefore micro-level eco-driving benefits cannot be inferred from smoothness metrics alone; they must be gated by direct emissions and discharge-capacity constraints before being propagated to city-scale MATSim feedback.

Paper-useful contrast:

| Mechanism class | Example strategy | Signal pattern | Manuscript meaning |
|---|---|---|---|
| Apparent smoothing benefit | `ordinary` | high-VSP improves but CO2 rises | proxy benefit is not an emissions result |
| Over-smoothed failure | `aggressive` | high-VSP improves but waiting/time loss and CO2 rise strongly | capacity-smoothness trade-off appears even before city feedback |
| Discharge-only protection | `protected_traci_v1` | outflow and high-VSP improve but CO2 rises | discharge protection alone is incomplete |
| Calibrated protected benefit | `protected_static_weaker`, `protected_static_balanced` | CO2 falls and outflow is preserved/improved | valid micro-benefit input for the next AMF test |

Suggested Results subsection wording:

> We next replaced the VSP proxy with direct SUMO emission output for the census-selected Berlin-Mitte bottleneck. The comparison shows why microscopic eco-driving cannot be validated from smoothness alone. Ordinary and aggressive smoothing reduce high-power acceleration exposure, but their direct CO2 emissions increase by 2.10% and 8.58% over the route slice. The initial state-dependent protected controller preserves bottleneck discharge but still increases route-slice CO2 by 2.91%, indicating that discharge protection alone does not eliminate waiting and low-speed emission penalties. A calibrated protected regime reverses this sign: weaker protected variants reduce route-slice CO2 by up to 0.74% and micro-region CO2 by up to 4.73% while preserving observed discharge. These results identify a narrow micro-control regime in which low-carbon driving is both emission-positive and capacity-safe.

## Real-Road AMF Input Package

The next real-road manuscript step has now been converted from a qualitative plan into a runnable input package. The package uses `60333313` / Molkenmarkt as the canonical census-first bottleneck and prepares three strict-pass SUMO micro-emissions candidates for MATSim B1/B2/B3 behavior propagation.

Primary input:

- `protected_static_weaker`: route-slice CO2 `-0.737%`, micro-region CO2 `-4.733%`, no peak-outflow loss. This is the strongest route-slice direct CO2 candidate and should be the first real-road AMF run.

Robustness inputs:

- `protected_static_balanced`: route-slice CO2 `-0.267%`, micro-region CO2 `-4.062%`, peak outflow `+360 veh/h`. This is the discharge-positive robustness case.
- `protected_static_weak_sigma_only`: route-slice CO2 `-0.215%`, micro-region CO2 `-0.297%`, peak outflow `+300 veh/h`. This keeps human acceleration, braking and headway, and only reduces driver imperfection (`sigma`). It is not the main effect-size case; it is a minimal-change robustness test of whether variance reduction alone can survive city feedback.

This package also clarifies the next engineering bottleneck. The current Open Berlin jar adds route choice, departure-time mutation and subtour mode choice in Java code, so a true real-road B1/B2/B3 test needs a controlled wrapper or config path before MATSim can isolate:

| variant | behavioral channel |
|---|---|
| `B1` | route choice only |
| `B2` | route choice plus departure-time choice |
| `B3` | route choice plus departure-time plus mode choice |

Wrapper progress: a tracked Java subclass, `OpenBerlinB123Scenario`, now compiles against the local Open Berlin jar and exposes `--behavior-variant B1|B2|B3`. It calls the normal Open Berlin scenario preparation, then removes person-level innovation strategies according to the ablation definition. B1 removes `TimeAllocationMutator` and `SubtourModeChoice`, B2 removes `SubtourModeChoice`, and B3 retains the full behavior set. This is an engineering step, not yet a city-scale AMF result; the remaining step is to apply the prepared link/time-window corrections during wrapper runs.

The wrapper smoke now passes as a real-road runtime and behavior-isolation gate. The smoke reuses local Open Berlin `v6.4 / 1pct / 0it` outputs for network, plans, facilities, counts, transit schedule and transit vehicles, which avoids treating remote input access as part of the scientific result. The emitted strategy settings confirm the intended ladder: B1 keeps passenger route choice only, B2 adds departure-time mutation, and B3 adds subtour mode choice. This matters for the paper because the next AMF test can attribute city-scale propagation to route, departure-time and mode-choice channels using the same real-road micro-benefit input.

The first correction-application gate is now complete for `protected_static_weaker`. The prepared SUMO feedback is time-windowed, but the current Open Berlin wrapper does not yet apply time-dependent link-cost corrections. We therefore compressed the measured signal into a static correction on the matched Open Berlin anchor link `60333313`: freespeed `x1.020934` and capacity `x1.013568`, derived by absolute time-loss weighting across 125 source rows from the upstream-approach and bottleneck-core regions. B1, B2 and B3 all run successfully at 0 MATSim iterations and their emitted configs reference the corrected network.

This result should be written carefully. The 0-iteration corrected-network run is a coupling-engineering gate, not a city-scale AMF result. It produces the same city proxy response in B1/B2/B3, as expected without replanning: no car-trip or car-km change, and a tiny tailpipe-proxy increase of `+0.007390%`. That small positive response is useful because it prevents an overly easy narrative. A direct SUMO micro-CO2 benefit does not automatically become an immediate MATSim city benefit even before behavior is allowed to adapt; the sign depends on how the microscopic time-windowed signal is represented in the city network. The manuscript should therefore reserve the cross-scale claim for the next multi-iteration B3/B1/B2 propagation run.

The first B3 full-behavior real-road propagation result now makes this caution concrete. Using paired uncorrected/corrected Open Berlin runs, the 3-iteration pilot initially appears `benefit_preserved`: city tailpipe proxy falls by `0.093230%`, car trips fall by `179`, and car distance falls by `713.9 km`. After 20 iterations, however, the sign reverses. The corrected B3 run has `95` more car trips, `344.3 km` more car travel, `2.94 s` higher mean car travel time, and a `0.065324%` increase in city tailpipe proxy relative to the uncorrected B3 baseline. With the micro route-slice CO2 benefit of `-0.736782%`, the real-road AMF proxy is `-0.088661`, classified as `benefit_reversed`.

This is not yet the final Nature-number because the SUMO time-windowed signal is still represented as a static Open Berlin link correction and the run uses one stochastic realization. But it is the first real-road Open Berlin evidence for the paper's central mechanism: a microscopic CO2 benefit can be lost after city-scale behavioral adaptation. It also shows why short pilots can mislead; the early 3-iteration response preserved the benefit, while the 20-iteration response reversed it after fuller mode/route/departure adaptation.

Result wording:

> In the census-selected real-road bottleneck, a calibrated protected strategy reduced direct SUMO CO2 at the micro scale. When the corresponding signal was injected into Open Berlin's full behavioral model, the short replanning pilot initially preserved the benefit. After 20 iterations, however, the city response reversed: car trips and car-km increased, and the city tailpipe proxy rose despite the negative microscopic CO2 signal. This result is provisional because the current feedback operator is a static compression of a time-windowed signal, but it demonstrates on a real network the same cross-scale failure mode observed in the synthetic testbed.

The B1/B2/B3 attribution ladder adds a sharper mechanism. Route choice alone does not reverse the real-road micro benefit in this static-correction run: B1 reduces the city proxy by `0.059347%`, with `10` fewer car trips and `648.0 km` less car travel. The sign changes when departure-time choice is added: B2 increases the city proxy by `0.074313%` even though car trips fall by `35`, because car distance rises by `429.3 km` and mean car travel time rises by `6.34 s`. Full B3 remains reversed at `+0.065324%`. Mode choice adds `130` car trips relative to B2, but the city-proxy rebound is slightly smaller than B2 because distance and travel-time composition shift.

This should be written as a provisional real-road attribution, not a final universal behavioral law. It is single-seed, each B level has its own baseline equilibrium, and the feedback is a static compression of a time-windowed SUMO signal. Still, it is valuable because it shows that the real-road failure mode is not identical to the synthetic sandbox: in the synthetic spine, route choice alone already produced a small reversal and mode choice dominated the rebound; in Open Berlin, departure-time choice is currently the sign-changing channel.

Attribution wording:

> The real-road attribution ladder shows that the behavioral source of reversal is context dependent. Under the current Open Berlin feedback operator, route choice alone preserved the measured microscopic benefit, but adding departure-time adaptation reversed the city-scale emissions proxy. The full route-departure-mode model remained reversed. Mode choice increased the number of car trips, indicating induced car demand, but did not dominate the tailpipe-proxy increment because the resulting trips had a different distance and travel-time composition. This reinforces the need to diagnose behavioral channels rather than assuming a single universal rebound mechanism.

Wrapper-method wording:

> Before applying SUMO-derived feedback, we verified that the Open Berlin behavior layer could be run under a controlled ablation ladder. A lightweight wrapper around the Open Berlin scenario preserved the standard scenario preparation while selectively removing passenger-agent innovation strategies. The resulting configurations isolate route choice, route-plus-departure-time choice, and full route-departure-mode feedback. This gate ensures that subsequent real-road AMF comparisons attribute city-scale changes to behavioral feedback channels rather than to uncontrolled differences in the scenario setup.

Paper-useful wording:

> After identifying direct-SUMO micro-emissions candidates, we converted the strict-pass strategies into MATSim-facing time-windowed interface signals. The primary real-road AMF input is a weaker protected regime that reduces route-slice CO2 while preserving discharge. A balanced protected regime and a weak-sigma-only regime are retained as robustness cases, separating discharge-positive smoothing from minimal stochastic-variance reduction. This design allows the city-scale AMF experiment to ask whether a measured microscopic CO2 benefit is preserved, amplified, attenuated or reversed by route, departure-time and mode-choice feedback.

Update after real-road time-windowed feedback operator:

- The same `protected_static_weaker` SUMO signal has now been injected into Open Berlin as MATSim-native `networkChangeEvents` rather than only as a static all-day correction.
- Artifact: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_TIME_WINDOWED_VS_STATIC_COMPARISON.md`.
- Technical gate: B3 0 iterations completes with `network.inputChangeEventsFile` and `network.timeVariantNetwork=true` present in the emitted config; city proxy changes only `-0.002076%`, as expected without replanning.
- Behavioral pilot: B3 3 iterations becomes `benefit_reversed` with city proxy `+0.094285%`, `+43` car trips, and `+0.088112%` car-km. The earlier static-compression B3 3-iteration pilot had been `benefit_preserved` at `-0.093230%`.
- Mechanism implication: preserving the timing of speed/capacity changes can alter the sign of short-horizon behavioral response. The feedback operator is therefore part of the causal design, not a neutral software detail.

Manuscript-ready result statement:

> The real-road Open Berlin experiment shows that the coupling operator can change the apparent sign of the city-scale response. When the SUMO bottleneck signal was compressed into a static link correction, the short B3 pilot appeared to preserve the microscopic CO2 benefit. When the same signal was injected as time-windowed MATSim network-change events, the B3 pilot reversed: car trips and car-km increased and the city tailpipe proxy rose. This does not yet constitute a final converged AMF number, but it demonstrates that temporally resolving the bottleneck feedback is necessary before drawing city-scale conclusions.

Update after time-windowed B1/B2/B3 attribution:

- Artifact: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_B123_TIME_WINDOWED_ATTRIBUTION_3IT_REPORT.md`.
- B1 route-only already reverses the micro benefit under the dynamic operator: city proxy `+0.030685%`, AMF `-0.041647`, `+47` car trips, and `+0.045380%` car-km.
- B2 route plus departure-time amplifies the rebound: city proxy `+0.110131%`, AMF `-0.149475`, and `+0.136189%` car-km.
- B3 full behavior remains reversed but is smaller than B2: city proxy `+0.094285%`, AMF `-0.127969`, and `+0.088112%` car-km.
- Incremental attribution: route choice triggers the dynamic reversal, departure-time adds the largest positive increment, and mode choice partly offsets the B2 rebound through distance/time composition.

Manuscript-ready result statement:

> Under time-resolved Open Berlin feedback, the behavioral source of reversal differs from the earlier static-correction diagnostic. Route choice alone is already sufficient to reverse the measured microscopic CO2 benefit, departure-time adaptation further amplifies the rebound, and mode choice partly offsets the B2 response rather than dominating it. This shows that behavioral attribution is conditional on the coupling operator: the same micro-scale control can appear route-stable under a static all-day correction but route-sensitive once the timing of bottleneck capacity changes is preserved.

## Draft Methods section skeleton

### Coupled simulation architecture

> The simulation architecture uses MATSim as the city-scale activity-based demand and behavioral-equilibrium model and SUMO as the microscopic traffic-flow model for a central bottleneck region. The coupling is implemented as an outer loop. MATSim first generates trips and behavioral equilibria. Trips crossing the micro-region are extracted and simulated in SUMO. SUMO outputs, including trip-level time loss and edge-level peak-window travel times, are then aggregated into feedback corrections and reinjected into MATSim.

> The coupling deliberately separates behavioral inputs from emissions outputs. MATSim receives local traffic-cost and capacity perturbations, such as link freespeed, effective capacity, time-windowed network-change events and generalized-cost corrections. These variables affect route choice, departure-time choice and mode choice. Microscopic CO2, VSP, acceleration, braking and idling metrics are not used as behavioral utility inputs in the current implementation; they are used to evaluate whether the microscopic intervention benefit is preserved or reversed after behavioral adaptation.

> This distinction explains why a MATSim-only experiment is insufficient for the central mechanism. MATSim can propagate a hypothesized local capacity or travel-time change through a city-scale population, but it cannot independently determine whether an eco-driving controller changes acceleration, queue discharge, waiting, low-speed crawling or direct CO2 at a bottleneck. SUMO supplies that micro-physical perturbation; MATSim propagates its behavioral consequences.

> MATSim is still essential for identifying and propagating local effects. Its full-network events can be used to rank candidate bottlenecks, estimate link flows, detect time-dependent delay and expose which OD pairs or activity centers interact with a bottleneck. What MATSim does not provide is the intervention-induced microphysical delta of an eco-driving controller. For that delta, the relevant quantities are emergent properties of vehicle interaction: effective headway, queue discharge, acceleration and braking distributions, low-speed crawling, idling and direct emissions. Treating these as assumed link-capacity or emissions factors would make the core mechanism exogenous. We therefore use SUMO as the local perturbation generator and MATSim as the city-scale behavioral propagation model.

> Operationally, the SUMO-to-MATSim feedback uses a difference-in-conditions design. The same micro-region route slice is simulated under a human baseline and under the control strategy. SUMO-measured deltas in speed, travel time, time loss, queue proxy and discharge are translated into MATSim link-cost or capacity changes. SUMO-measured CO2 and trajectory diagnostics are retained for the emissions denominator and mechanism interpretation. This prevents microscopic emissions from entering the traveler utility while still allowing the city model to respond to the traffic consequences of the intervention.

### Behavioral ablation

> To isolate behavioral feedback, MATSim scenarios were run under a behavioral ablation ladder. Route-only scenarios allow path adaptation while holding broader behavioral channels fixed. Route-plus-departure scenarios additionally allow travelers to shift departure time. Full-behavior scenarios include route choice, departure-time choice, and mode choice. Comparing these levels under identical microscopic feedback signals identifies which behavioral channels amplify, dampen, or reverse the microscopic effect.

> For the TraCI protected attribution batch, the `protected_traci_v1` feedback table was generated once from the same SUMO pressure cells and applied separately to B1, B2, and B3 runtime configurations. The B1 result is interpreted as the route-only component, B2-minus-B1 as the departure-time increment, and B3-minus-B2 as the mode-choice increment.

> In the real-road Open Berlin stage, the same attribution logic is applied using paired uncorrected and corrected runs within each behavior level. The current feedback operator compresses the SUMO time-windowed bottleneck signal into a static correction on the matched Open Berlin link, so B1/B2/B3 differences should be interpreted as a provisional behavior-channel diagnostic rather than a final time-dependent coupling result.

> The upgraded real-road feedback operator writes SUMO-derived one-minute freespeed and flow-capacity factors as MATSim `networkChangeEvents`. This preserves the temporal sequence of the bottleneck signal and activates Open Berlin's `timeVariantNetwork` path. Static correction results are retained as diagnostic contrasts, while final real-road AMF should use the time-windowed operator or explicitly state that a static compression was used.

> The first time-windowed B1/B2/B3 attribution was run as a short 3-iteration pilot. It is not a converged AMF number, but it is a useful operator diagnostic because it shows that the route-only channel becomes sign-changing once the SUMO signal is represented with its time structure.

### SUMO pressure generation

> Microscopic pressure was generated by varying demand intensity and bottleneck capacity in the SUMO micro-region. The sweep used demand multipliers of `2`, `3`, and `4`, and bottleneck speeds of `7.0`, `5.0`, and `3.5 m/s`. Three representative cells were selected as low-, medium-, and high-pressure cases for MATSim reinjection.

### Feedback operators

> Two feedback operators were tested. The freespeed-only operator translates SUMO travel-time penalties into MATSim link speed corrections. The time-windowed capacity-aware operator uses SUMO peak-window edgeData to apply travel-time corrections during the congested window and bottleneck-only capacity factors while leaving non-bottleneck capacity unchanged. The contrast between these operators tests whether discharge capacity is necessary for reproducing the macroscopic rebound mechanism.

> In Open Berlin, the time-windowed operator is implemented with MATSim `networkChangeEvents`, using absolute link freespeed and flow-capacity values for each SUMO time bin and a final reset to the base network. This implementation is closer to the intended capacity-aware coupling than an all-day static network variant because it preserves when the bottleneck signal occurs.

> The feedback operator translates SUMO micro-region traffic physics into MATSim-facing travel-cost and capacity signals. It does not feed SUMO CO2 directly into traveler choice. This reflects the behavioral assumption that travelers respond to travel time, congestion, reliability, cost and accessibility rather than to the micro-region tailpipe emissions generated by a specific control strategy.

> This choice also avoids a circular specification. If the local feedback were generated by MATSim alone, the analyst would have to prescribe a capacity multiplier, speed correction or emissions benefit before testing the intervention. In contrast, the coupled workflow estimates these values from SUMO and then asks how the city responds. MATSim-only variants are therefore used as controls for behavioral propagation, whereas SUMO-derived feedback is required for claims about eco-driving-induced local traffic cost and emissions changes.

### AMF and strategy metrics

> AMF was first used as a travel-time/capacity diagnostic and then extended to an emissions-oriented proxy. The SUMO side combines route length, waiting time, non-waiting time loss, and depart delay into an excess-VSP proxy; the MATSim side combines car distance, wait time, excess travel time, and mode-share changes into a city tailpipe proxy. Strategy AMF compares each eco-driving strategy with the human baseline within the same pressure cell. Trajectory-level FCD summaries add speed, acceleration, idling, hard-braking, and VSP-bin evidence. Direct SUMO emissions or calibrated MOVES/PHEMlight factors remain the next upgrade for final emissions inventory claims.

> In the real-road stage, the emissions inventory should move from proxy AMF toward replacement-style hybrid accounting: selected SUMO micro-regions and time bins replace the corresponding MATSim link/time-bin emissions, while all non-micro-region links remain in the MATSim emissions table. This avoids double counting and makes the citywide total consistent with both microscopic trajectory physics and city-scale behavioral adaptation.

> The AMF numerator and denominator should therefore be interpreted carefully. The microscopic emissions term is an evaluation baseline produced by SUMO or a calibrated emissions model. The city-scale term is the result after MATSim behavioral response to traffic-cost/capacity feedback. A reversal means that behaviorally induced car-km, route redistribution, departure-time shifts or mode shifts have outweighed the measured micro-region benefit; it does not mean that travelers optimized emissions directly.

### Replacement-style hybrid accounting

> The first executable hybrid accounting prototype was implemented for the Open Berlin anchor-link bridge. The accounting identity is `E_hybrid = E_MATSim_city_proxy - E_MATSim(mask) + E_SUMO(mask)`. In the current v0, `mask` is the mapped Open Berlin anchor link and selected time window, and `E_SUMO(mask)` is computed by converting SUMO direct micro-region CO2 into a per-vehicle quantity and scaling it by the number of MATSim car traversals observed in that mask. This exposure scaling is important: the SUMO route slice contains 1029 vehicles and should not be inserted into the city inventory as a raw absolute quantity unless the city-side exposure is matched.

> The v0 results remain benefit-reversed under full B3 behavior: `protected_static_weaker` gives a hybrid proxy delta of `+0.124060%`, `protected_static_balanced` gives `+0.070014%`, and `protected_static_weak_sigma_only` gives `+0.129128%`. This is close to the earlier city-proxy sign and therefore confirms that the reversal is not an artifact of simple double counting in the anchor-link mask. However, it is not a final citywide inventory result because the current mask is only one MATSim link and contains very little Open Berlin baseline exposure.

> The more interesting mechanism is exposure feedback. The anchor mask has only 3 baseline Open Berlin car traversals in the selected window, while the corrected B3 runs have 5-8 traversals. Thus, even when the SUMO controller lowers per-vehicle micro-region CO2, the absolute replacement term can rise if behavioral feedback routes more vehicles through the treated micro-region. This gives a manuscript-useful explanation for why "micro benefit" must be separated into intensity benefit and exposure coverage. A city-level preserved benefit requires: enough covered bottleneck exposure, sufficient per-vehicle micro reduction, and limited outside-network route/cost/demand rebound.

> The mechanism should be written as an intensity-exposure decomposition rather than as a simple statement that "lower CO2 means better traffic." A per-vehicle micro-region CO2 reduction is an emissions-intensity result: each vehicle produces less CO2 while traversing the treated region. It does not by itself prove that bottleneck capacity has increased. Capacity and traffic cost must be read from separate SUMO interface metrics such as discharge/outflow, travel time, time loss, queue proxy and speed. In the strict-pass protected variants, the useful signal is that lower per-vehicle CO2 coexists with discharge-preserving or discharge-positive traffic signals. MATSim therefore receives a lower generalized-cost or higher effective-capacity perturbation, not a CO2 signal.

> Per-vehicle CO2 is introduced only for the hybrid accounting bridge. It does not replace the earlier micro-emissions or mechanism metrics. In SUMO-only comparisons, total route-slice CO2 and total micro-region CO2 remain the direct tests of whether a strategy reduces emissions under the same route slice and vehicle set. VSP, high-VSP share, acceleration, braking, idle share, waiting time and time loss remain explanatory mechanism metrics. Outflow, discharge, capacity, queue proxy and travel time remain bottleneck-physics metrics. City proxy emissions, car trips, car-km, mode share and AMF remain city-response metrics. The per-vehicle term is needed only when a SUMO route slice with 1029 vehicles is mapped onto a MATSim mask with a different observed exposure; it converts SUMO's local emissions intensity into a city-exposure-scaled replacement term.

> This distinction explains the B3 feedback. Travelers in MATSim respond to travel time, congestion, accessibility and generalized cost. If SUMO-derived feedback makes the treated bottleneck cheaper or more reliable, route choice can send more car paths through it, departure-time choice can shift trips into its active window, and mode choice can change car exposure. The local micro-region total is therefore approximately `E_micro = N_mask * e_per_vehicle`. Its change contains both an intensity term and an exposure term: `Delta E_micro approx N0 * Delta e + e0 * Delta N + Delta N * Delta e`. A negative `Delta e` can be outweighed by a positive `Delta N`, especially when the baseline mask exposure is small. This is exactly what the anchor-link v0 reveals: the controller lowers the per-vehicle micro-region intensity, but B3 increases the number of vehicles exposed to the treated mask.

> Outside-network rebound is the part of the citywide response that occurs outside the SUMO replacement mask. It is not synonymous with induced car demand. It can include longer car routes selected to exploit the improved bottleneck, additional car-km on surrounding links, higher moving-excess time or stop-go delay after network redistribution, departure-time shifts into congested windows, and mode shifts from non-car to car. The Open Berlin B3 robustness results show both forms. `protected_static_balanced` has a small induced-car component, while `protected_static_weaker` and `protected_static_weak_sigma_only` reduce net car trips but still increase car-km and moving-excess time. Those latter cases are route-distance or network-cost rebound without net induced car demand.

> The manuscript implication is that preserved city-scale benefit is a boundary condition, not an automatic consequence of a cleaner vehicle trajectory. It requires the treated set to cover enough relevant bottleneck exposure, the per-vehicle micro benefit to be large enough, and the behavioral side effects outside the mask to remain below the local benefit. This is why the single anchor-link result should motivate corridor-level replacement and multi-bottleneck weighted panels rather than be treated as a final deployment-scale emissions estimate.

> The final manuscript-grade accounting should eventually remove the per-vehicle scaling approximation. After MATSim B3 has re-equilibrated under the SUMO-derived traffic-cost feedback, the actual vehicles, entry times and route fragments that enter the micro-region mask should be extracted from MATSim. Those actual exposed trips should then be converted into a SUMO route slice and rerun in SUMO under the human and control cases. The SUMO output then supplies direct micro-region total CO2 for the demand that the city model actually sends into the treated region. The city total becomes `E_city = E_SUMO_actual_micro_region + E_MATSim_outside_micro_region`, with the corresponding MATSim micro-region/time-bin emissions masked out. This is the proper basis for final quantitative citywide emissions claims.

> The execution order matters. The actual-demand SUMO rerun should come after the corridor/micro-region replacement mask has been built. If the mask remains a single anchor link, the handoff would faithfully rerun the wrong accounting boundary. The present v0 is therefore valuable as a gate: it proves the replacement logic, exposes the role of city exposure, and tells us why the next step is mask expansion before final-demand reruns.

> The corridor-mask expansion has now been completed for the `60333313` Molkenmarkt case. The replacement mask contains six same-direction Open Berlin links across the SUMO route-gated upstream, core and downstream corridor: `328426208#0`, `23851917#0`, `23851922`, `60333313`, `60333311#0`, and `289966097`. The widened mask raises baseline exposure from 3 anchor-link traversals to 22 corridor traversals, but the behavioral response still increases treated exposure to 32, 33 and 51 traversals across the strict-pass strategy set. Hybrid v1 remains benefit-reversed: `+0.124546%` for `protected_static_weaker`, `+0.070632%` for `protected_static_balanced`, and `+0.131166%` for `protected_static_weak_sigma_only`.

> This is a stronger mechanism result than the anchor-link v0. It shows that the reversal is not merely caused by an unrealistically narrow accounting mask. Even after using a corridor boundary matched to the SUMO micro-region direction, the city-scale behavioral equilibrium increases exposure to the treated corridor enough to offset the per-vehicle micro-region benefit. The appropriate next manuscript-grade step is therefore actual-demand SUMO rerun using this corridor mask, not another per-vehicle scaling variant.

> Manuscript phrasing should therefore avoid saying that the single bottleneck "fails" in a negative sense. The single bottleneck succeeds as a mechanism and accounting gate. It shows that a real SUMO-derived micro signal can be inserted into Open Berlin, propagated through B3 behavior, and evaluated without double counting. It also shows that one low-exposure anchor link is not sufficient evidence for deployment-scale benefit. The next evidence step is a corridor-level replacement mask, followed by a weighted multi-bottleneck panel selected from the Open Berlin citywide bottleneck census.

### T30a actual-demand extraction for strict replacement accounting

The next accounting gate has now moved from aggregate exposure scaling to actual MATSim-exposed demand. The extraction script reads the Open Berlin B3 20-iteration event streams and identifies the actual car vehicles that enter the 60333313 corridor replacement mask, with entry/exit times, MATSim link sequences, mapped SUMO edge sequences, and grouped corridor episodes. This is not yet the final SUMO rerun, but it is the necessary demand handoff for that rerun.

The extraction reproduces the hybrid v1 traversal counts exactly: baseline has `22` corridor link traversals, while the corrected B3 equilibria have `32` (`protected_static_weaker`), `33` (`protected_static_balanced`), and `51` (`protected_static_weak_sigma_only`). At the vehicle-episode level, baseline has `6` corridor episodes, increasing to `8`, `11`, and `12` after B3 feedback. Core-crossing episodes rise from `3` in baseline to `6`, `5`, and `8`. This strengthens the exposure-feedback interpretation because the result is now visible at the actual-vehicle level, not only as an aggregate link-traversal count.

The extraction also clarifies a manuscript boundary condition. A corridor replacement mask has upstream, bottleneck-core and downstream roles. Some vehicles touch only the context links and do not cross the bottleneck core. These vehicles belong in the full-corridor no-double-counting accounting if the replacement boundary includes context links, but they should not be described as direct evidence of the discharge-protected core intervention. The final strict SUMO replacement should therefore report two layers:

```text
full-corridor replacement = all actual vehicles touching the replacement mask
core-crossing subset = actual vehicles whose episode crosses the bottleneck-core link
```

This distinction is useful for Nature-style framing. It prevents the paper from hiding behind a single aggregate emissions number and makes the scale-transition mechanism explicit: microscopic control acts on a core bottleneck signal, while citywide accounting must also handle upstream/downstream context exposure created by route redistribution. If the full-corridor and core-crossing results diverge, that divergence is itself evidence that deployment-scale benefit depends on exposure coverage and accounting boundary, not only on cleaner trajectories.

A subtle but important mechanism appears in the primary `protected_static_weaker` case. The corrected equilibrium sends more vehicles through the corridor, but the corridor moving-excess time falls sharply relative to the baseline. Thus the city-scale reversal is not merely "the local bottleneck became worse." It is closer to the paper's intended cross-scale mechanism: microscopic operating conditions can improve locally, yet the improvement changes route/cost exposure and interacts with outside-network redistribution so that the citywide emissions total still moves in the wrong direction.

### T30b actual-demand SUMO rerun bridge

The actual-demand replacement route has now been extended from extraction to a runnable SUMO bridge. Each T30a MATSim corridor episode is mapped to a legal SUMO route-template fragment from the existing `60333313` route library. The rerun then evaluates three sets of conditions: the baseline actual exposure with human vehicle parameters, each corrected B3 exposure with human parameters, and each corrected B3 exposure with the calibrated strategy parameters. This creates a clean decomposition between the number and type of vehicles exposed by city behavior and the residual vehicle-level emissions intensity under the strategy.

The stable full-corridor micro-region result is not preserved. `protected_static_balanced` gives a total direct SUMO CO2 delta of `+50.244%`, `protected_static_weaker` gives `+68.325%`, and `protected_static_weak_sigma_only` gives `+125.758%` relative to the baseline actual exposure. The decomposition shows why. The corrected-demand human counterfactual already produces `+50.478%`, `+73.932%`, and `+124.466%`, while the strategy-intensity terms are much smaller: `-0.156%`, `-3.224%`, and `+0.576%`.

This is a useful result precisely because it does not rely on the old per-vehicle scaling approximation. Under actual route-regenerated SUMO demand, the single-bottleneck sign is still dominated by exposure growth. The controller can reduce emissions intensity for a corrected exposure set, as in the `protected_static_weaker` case, but that reduction is too small to offset the extra exposed vehicles and route fragments created by B3 behavior.

The caveat is equally important. T30b uses local route fragments without full Berlin-Mitte background traffic, so it should be written as a route-regeneration and accounting smoke, not as the final citywide inventory. Its manuscript value is methodological and mechanistic: actual-demand handoff works; full-corridor and core-crossing layers can be separated; and the exposure-versus-intensity decomposition becomes directly measurable with SUMO CO2.

### Literature-aligned eco-driving controller package

The strategy taxonomy has now been sharpened. `protected_static_weaker` and `protected_static_balanced` should be retained as mechanism-calibrated proxies, not described as named literature algorithms. Their role is to isolate the capacity-smoothness trade-off with simple car-following parameter changes. To support literature-facing strategy claims, a separate controller package has been implemented with three TraCI strategy classes:

- `spat_eco_approach`;
- `queue_aware_eco_approach`;
- `acc_cacc_adaptive`.

The SPaT-aware controller represents the classic signal-aware eco-approach / GLOSA family. It queries the next traffic light through TraCI, predicts passable green windows from the active signal program, computes a target arrival time, and issues speed guidance using `slowDown` when the vehicle would otherwise arrive too early or during red/yellow. This gives the paper a clean literature-aligned baseline for "signal timing helps smooth approach trajectories."

The queue-aware controller adds the missing discharge mechanism. It estimates same-lane stopped or slow vehicles ahead, converts the queue count into a discharge delay using startup lost time and saturation headway, and shifts the target arrival time until after the predicted queue has cleared. It also switches to human-like discharge parameters in the upstream/core protected window. This is the most important literature-aligned constructive strategy because it directly tests whether queue/discharge awareness can avoid the bottleneck-capacity penalty that ordinary smoothing may create.

The ACC/CACC controller represents connected/adaptive longitudinal control. It deterministically selects equipped vehicles by penetration rate, adapts `tau`, `sigma`, acceleration and deceleration by traffic state, applies CACC-like low-randomness following when a leader is close and stable, and applies discharge-preserving parameters in the protected upstream/core window. Its shorter CACC headway setting must be interpreted with safety QA: teleports, collisions and emergency braking need to be checked before the strategy can feed an AMF experiment.

Manuscript-safe wording:

> We separate mechanism probes from literature-aligned controllers. The calibrated static variants isolate the capacity-smoothness mechanism by changing a small number of car-following parameters. We then implement three literature-aligned controller classes, representing SPaT-aware eco-approach, queue-aware/discharge-aware eco-approach, and ACC/CACC-inspired adaptive car-following. These controllers are evaluated with the same direct SUMO CO2 and discharge gates before any city-scale behavioral propagation.

This package has now passed dry-run/runtime gates and a SUMO-only canonical outcome gate. It should be described as an implemented experimental capability with first gate evidence, but not yet as evidence that a literature-aligned strategy has passed the full micro-emissions, safety, discharge and city-scale gates.

The first SUMO-only canonical gate turns this package into a useful result rather than just a capability. A full-route SPaT run was deliberately retained as a failed-scope diagnostic. When SPaT speed guidance was allowed to affect the whole route slice, route-slice CO2 rose by `+63.282%`, micro-region CO2 rose by `+49.229%`, peak outflow fell by `-300 veh/h`, and mean time loss increased by `+457.423 s`. This is not a valid eco-driving benefit test, but it is an important methods lesson: a bottleneck eco-driving experiment must be spatially bounded to the micro-region/upstream control window. Otherwise a signal-aware controller becomes a route-wide speed penalty and will confound the scale-transition mechanism.

The localized v2 canonical gate then applied intervention only on `upstream,cluster` roles and added safety-bounded speed guidance. The results are manuscript-relevant because they separate three common strategy classes:

| Strategy | Direct SUMO outcome | Manuscript interpretation |
|---|---|---|
| `spat_eco_approach` | `17` collision teleports; route CO2 `+1.417%`; micro-region CO2 `+0.166%` | signal-aware smoothing alone is not a clean positive input on this bottleneck |
| `queue_aware_eco_approach` | `0` collision teleports; route CO2 `+1.442%`; micro-region CO2 `-0.479%`; mean time loss `-12.324 s`; outflow `-60 veh/h` | only clean literature-aligned candidate so far, but still a partial micro benefit that needs calibration |
| `acc_cacc_adaptive` | `1350` collision teleports; route CO2 `-4.771%`; micro-region CO2 `-26.733%` | apparent emissions gains are inadmissible because safety artifacts dominate |

The scientific takeaway is subtle and useful. Literature alignment is not enough. A controller must also pass a simulation-safety gate, a direct CO2 gate, and a discharge/capacity gate before its signal is propagated through MATSim. The ACC/CACC case is especially instructive: short-headway connected-control assumptions can make CO2 and outflow look better, but if they create collision teleports, the result is not a valid micro-benefit. Conversely, queue-aware eco-approach shows the right direction inside the micro-region while still raising route-slice CO2, making it a realistic refinement target rather than a finished solution.

Manuscript-safe conclusion:

> Canonical eco-driving strategy classes did not automatically pass the micro-to-city pipeline. Signal-aware smoothing alone and unsafe short-headway ACC/CACC both failed the SUMO gate for different reasons. Queue-aware discharge protection produced the cleanest local signal, but its benefit remained partial. This supports the paper's central claim that city-scale low-carbon benefit is conditional on physical discharge protection, exposure control, and strict accounting gates, not on the presence of an eco-driving label.

The first queue-aware refinement pilots sharpen this result. The clean v2 canonical gate used a very conservative queue-aware controller: both upstream and core edges were treated as hard discharge-guard links, so the controller produced no speed-guidance commands. Relaxing the hard guard to the core link only allowed upstream queue/SPaT speed guidance. That made the micro-region emissions result much stronger (`-5.570%` CO2) and improved route-slice CO2 from `+1.442%` to `+0.728%`, but it also produced `21` collision teleports. This is a classic boundary result: making the controller more active improves the emissions direction but violates the simulation-safety gate.

A gentler upstream-guidance pilot then restored the safety gate. With a `6 s` command duration, `0.5 m/s` maximum speed drop per command, `20 s` maximum hold-for-green, `4.0 m/s` minimum guidance speed, and a `40 m` close-signal no-command zone, queue-aware control completed with `0` collision teleports. It reduced micro-region CO2 by `-3.134%`, lowered mean time loss by `-11.895 s`, and increased peak outflow by `+120 veh/h`. However, route-slice CO2 remained `+0.802%`. This pilot should be described as a clean partial-benefit candidate, not a finished solution.

The interpretation is constructive rather than negative. Queue-aware discharge protection has a feasible direction: local, gentle upstream speed guidance can reduce direct micro-region CO2 while preserving discharge and safety. The unresolved boundary is route-level emissions neutrality. The next calibration should therefore search over penetration rate and speed-guidance limits, not immediately propagate the current literature-aligned controller into MATSim. This keeps the paper's logic disciplined: a strategy must first pass local safety, direct CO2, and bottleneck-discharge gates before its city-scale AMF is meaningful.

The first mini-sweep around this pilot has now been completed. Varying penetration rate alone did not produce a strict-pass queue-aware controller. At `p = 0.10`, the controller is safe but too weak: micro-region CO2 increases by `+2.786%` and outflow falls by `-60 veh/h`. At `p = 0.25`, the controller reaches the best clean near-boundary point: route-slice CO2 remains positive (`+0.329%`), but micro-region CO2 falls (`-2.127%`) and peak outflow rises (`+480 veh/h`). At `p = 0.50` and `p = 0.75`, additional collision teleports appear and micro-region CO2 is not reduced. At full penetration, the pilot remains safe and has a larger micro-region benefit (`-3.134%`) but route-slice CO2 is still positive (`+0.802%`).

Four additional `p = 0.25` intensity and guard checks sharpen the mechanism. A smaller maximum speed drop (`0.25 m/s`) loses the micro-region CO2 benefit and creates safety artifacts. A shorter hold-for-green (`10 s`) keeps a small micro benefit but harms discharge and safety. Expanding the hard discharge guard to upstream plus cluster is safe but nearly removes the micro-region CO2 benefit and reduces outflow. Increasing the close-signal no-command distance to `80 m` preserves safety and outflow but makes micro-region CO2 positive. The current best point therefore remains the original `p = 0.25` pilot-v2 setting, and even that point is only a local-benefit / route-side-effect boundary, not a positive city-scale input.

Manuscript-safe interpretation:

> The queue-aware controller demonstrates that canonical literature mechanisms can create a clean local signal without yet satisfying the full emissions gate. The most informative setting reduces micro-region CO2 and improves discharge, but the complete route slice still emits more CO2. This separates three quantities that are often collapsed in eco-driving evaluations: local treated-region benefit, route-level emissions neutrality, and city-scale preserved benefit. The result supports the paper's scale-transition argument: before a controller is propagated through MATSim, it must pass not only a bottleneck mechanism gate but also a route-side-effect gate.

The route-side-effect decomposition makes the mechanism explicit. For the best clean near-boundary setting (`p = 0.25`), the selected SUMO route slice emits `+5.809 kg` more CO2 than the human baseline. This increase is not produced by the treated bottleneck region: the upstream/core/downstream micro-region emits `-3.117 kg` less CO2. The sign is reversed by the non-micro route-slice remainder, which emits `+8.926 kg` more CO2. The same pattern appears at full penetration: the micro-region emits `-4.593 kg` less CO2, but non-micro route segments add `+18.752 kg`, producing a route-slice increase of `+14.159 kg`.

This result is a useful bridge between the microscopic and citywide findings. It shows that the scale-transition problem begins even before MATSim route, departure-time and mode-choice feedback are activated. A controller can succeed inside the treated bottleneck and still fail over the complete route slice if it creates emissions penalties outside the control window. The citywide version is the same accounting problem with a larger outside term:

```text
route slice:
Delta E_route = Delta E_micro_region + Delta E_non_micro_route

city:
Delta E_city = Delta E_SUMO_micro_regions + Delta E_MATSim_outside_micro_regions
```

Manuscript-safe conclusion:

> Queue-aware discharge protection produced a genuine local emissions signal, but the route-slice accounting exposed a side-effect boundary: non-treated links generated more additional CO2 than the treated micro-region saved. This finding cautions against reporting eco-driving benefits from a controlled bottleneck alone. A strategy must pass a nested set of gates: local micro-region benefit, route-slice neutrality, and finally city-scale preservation after behavioral feedback.

### Mixed-fleet hybrid deployment logic

The next manuscript methods section should describe penetration as a vehicle-level equipment state rather than as a post-hoc emissions multiplier. For a penetration rate `p`, only a share `p` of vehicles is assigned to the eco-equipped fleet. The same equipment state then follows the vehicle across the modelling boundary:

```text
eco-equipped vehicle:
  inside SUMO replacement region -> eco / queue-aware / hybrid controller
  outside SUMO replacement region -> MATSim outside accounting uses lower CO2/km

non-equipped vehicle:
  inside SUMO replacement region -> human driving
  outside SUMO replacement region -> baseline MATSim emissions intensity
```

This prevents two overstatements. First, a SUMO micro-region is not automatically a 100% eco-driving region unless the experiment explicitly sets `penetration = 1.00`. Second, a full-hybrid city experiment is not a whole-network emissions discount. The outside-region benefit is applied only to the actual outside-region exposure of equipped vehicles.

The outside-region intensity benefit is:

```text
r_outside =
1 - (CO2/km)_eco_outside / (CO2/km)_human_outside
```

It should be treated as a boundary variable with three evidence sources:

1. the observed non-micro route-slice or full-route SUMO CO2/km difference;
2. a conservative range from eco-driving, SPaT, queue-aware or connected-control literature;
3. the break-even value required to offset the MATSim outside-network rebound.

The three sources play different roles in the paper. The SUMO route-slice estimate is the empirical source. It is computed by comparing human and eco-equipped driving on the same fixed route-slice demand, after removing the controlled micro-region edges:

```text
I_human_outside = CO2_human_outside / VKT_human_outside
I_eco_outside   = CO2_eco_outside   / VKT_eco_outside

r_outside_observed =
1 - I_eco_outside / I_human_outside
```

The literature range is a plausibility guard, not a replacement for the SUMO measurement. If a deployment requires an outside benefit much larger than conservative eco-driving or connected-control studies support, the boundary should be reported as unrealistic under current evidence. Conversely, if the observed SUMO value is much larger than literature expectations, it should be demoted to sensitivity analysis until replicated across more routes, bottleneck types, seeds or emissions models.

The break-even value is a diagnostic inversion from MATSim:

```text
r_outside_required =
Stage 2A city rebound /
corrected outside eligible exposure
```

In the current proxy implementation, corrected outside eligible exposure is represented by the corrected car-distance proxy. Therefore the Stage 2B question is not "how large a benefit do we want to assume?" It is:

```text
is r_outside_observed >= r_outside_required,
and is that observed value literature-plausible?
```

Full method note:

- `07_manuscript_materials/OUTSIDE_INTENSITY_BENEFIT_METHOD_NOTE.md`

The hybrid city accounting can then be written as:

```text
E_city =
E_SUMO_micro_mixed(p)
+
E_MATSim_outside_adjusted(p, r_outside)
```

where:

```text
E_MATSim_outside_adjusted =
sum(outside non-equipped exposure * EF_base)
+
sum(outside equipped exposure * EF_base * (1 - r_outside))
```

This makes the full-hybrid experiment scientifically useful rather than tautological. If the accounting boundary preserves the benefit, it shows that a given combination of penetration and outside-intensity benefit is sufficient under the observed exposure pattern. It does not yet prove a real-world deployment unless behavior-coupled travel-cost effects, route/cost rebound, demand response and bottleneck coverage are also tested.

The paper should therefore present the next experiment ladder as:

```text
SUMO-only mixed-fleet hybrid gate
-> MATSim micro-only injection
-> full-hybrid outside-intensity accounting boundary
-> behavior-coupled full-hybrid deployment
-> route/cost and demand-management guard boundary if needed
-> multi-bottleneck weighted coverage panel
```

### SUMO-only mixed-fleet hybrid strategy gate

The first mixed-fleet hybrid gate has now been executed on the real-road `60333313` / Molkenmarkt route slice. This is a fixed-vehicle, fixed-route, fixed-time-window SUMO gate, not yet a MATSim city-scale result. Its purpose is to decide which strategy packages are clean enough to feed the next MATSim stages and to avoid giving a hybrid strategy a citywide benefit by assumption.

The gate uses 1029 fixed SUMO vehicles and a deterministic eco-equipped assignment. At `p = 0.25`, 270 of 1029 vehicles are assigned to the equipped fleet; at `p = 1.00`, all 1029 vehicles are equipped. The same assignment key is used across local and hybrid variants so that differences between strategies are not caused by changing the equipped vehicle subset.

The tested strategy families are:

```text
human_baseline:
  human driving everywhere.

trip_wide_mild_eco:
  equipped vehicles use a mild eco-driving profile across the full route.

local_queue_aware:
  equipped vehicles remain human outside the controlled window;
  queue/discharge-aware TraCI control is applied only inside upstream/core roles.

hybrid_mild_plus_queue:
  equipped vehicles use mild eco-driving across the route;
  queue/discharge-aware TraCI control overrides inside the upstream/core controlled window.
```

The result is sharper than the original expectation. The current clean candidates are the whole-trip mild eco profiles, not the local or hybrid queue-aware controller:

| Strategy | Penetration | Route-slice CO2 | Micro-region CO2 | Outside-slice CO2 | Outflow | Gate |
|---|---:|---:|---:|---:|---:|---|
| `trip_wide_mild_eco_weaker` | 0.25 | `-0.280%` | `-3.447%` | `+0.007%` | `+180 veh/h` | clean fixed-route candidate |
| `trip_wide_mild_eco_weaker` | 1.00 | `-0.737%` | `-4.733%` | `-0.375%` | `+0 veh/h` | clean fixed-route candidate |
| `trip_wide_mild_eco_balanced` | 0.25 | `+0.131%` | `-0.392%` | `+0.179%` | `+60 veh/h` | partial signal |
| `trip_wide_mild_eco_balanced` | 1.00 | `-0.267%` | `-4.062%` | `+0.077%` | `+360 veh/h` | clean fixed-route candidate |
| `local_queue_aware` | 0.25 | `+0.490%` | `+0.437%` | `+0.495%` | `+480 veh/h` | no direct CO2 reduction |
| `local_queue_aware` | 1.00 | `+1.438%` | `-0.943%` | `+1.653%` | `+120 veh/h` | relative safety failed |
| `hybrid_weaker_plus_queue_aware` | 0.25 | `+1.052%` | `+2.216%` | `+0.946%` | `-120 veh/h` | no direct CO2 reduction |
| `hybrid_weaker_plus_queue_aware` | 1.00 | `+0.429%` | `-4.261%` | `+0.853%` | `+240 veh/h` | relative safety failed |
| `hybrid_balanced_plus_queue_aware` | 0.25 | `-0.064%` | `+0.886%` | `-0.150%` | `+240 veh/h` | partial signal |
| `hybrid_balanced_plus_queue_aware` | 1.00 | `+1.512%` | `-2.247%` | `+1.853%` | `-180 veh/h` | relative safety failed |

The manuscript finding is not simply that mild eco "wins." The deeper point is that adding a local queue-aware override is not monotonic. A local controller can improve some bottleneck physics while worsening the full route slice, losing outflow, or creating safety artifacts. This supports the paper's nested-gate logic:

```text
local micro-region benefit
< route-slice neutrality
< city-scale preserved benefit after behavior
```

A strategy may pass the first gate and fail the second. The mixed-fleet gate therefore prevents the paper from overclaiming a bottleneck-local benefit as a route-level or city-level benefit.

The gate also clarifies how Stage 2 should proceed. Stage 2A should first propagate strict-pass mild-eco traffic/cost signals through MATSim as a micro-only behavioral test. Stage 2B should then use the observed outside-route mild-eco signal as a bounded outside-intensity input. The queue-aware hybrid branch should remain diagnostic until route-side effects are reduced. This ordering keeps the city-scale experiment falsifiable: any preserved benefit must arise from a measured combination of micro-region signal, outside-intensity evidence, penetration and behavior response, not from assuming that a hybrid label is beneficial.

### Hybrid Stage-2 input package and interface gate

The mixed-fleet gate has now been converted into a Stage-2 input package. This is the bridge between the SUMO-only strategy qualification result and the MATSim city-behavior experiment. It produces two distinct kinds of inputs: traffic/cost/capacity corrections for Stage 2A and bounded CO2/km outside-intensity evidence for Stage 2B.

The primary low-penetration input is `trip_wide_mild_eco_weaker_p025`. It has a clear micro-region CO2/km benefit (`+3.434%`) and a small route-slice CO2/km benefit (`+0.282%`), but its outside-route-slice CO2/km signal is essentially neutral (`-0.004%`). The full-penetration weaker case has stronger benefits (`+4.646%` in the micro-region and `+0.388%` outside the route-slice remainder), while the full-penetration balanced case preserves a strong micro benefit (`+3.996%`) but has slightly adverse outside intensity (`-0.070%`).

This is a useful manuscript finding because it prevents an overly simple deployment claim. The evidence does not say that a mild-eco label creates a large citywide discount everywhere. It says that the treated micro-region can show a robust intensity benefit, while the non-micro route remainder can be neutral, weakly beneficial, or adverse depending on penetration and calibration. In the paper, this supports the need to estimate preserved-benefit boundaries over penetration, micro-region coverage, outside intensity, route/cost side effects and demand response.

The Open Berlin B3 0-iteration Stage-2A gate has passed for `trip_wide_mild_eco_weaker_p025`. The run writes 63 time-bin network-change events plus one reset event, and the emitted MATSim config confirms both `network.inputChangeEventsFile` and `timeVariantNetwork=true`. The 0it city proxy changes by only `-0.002075%` and car trips/car-km do not change, as expected with no replanning. Therefore this should be reported only as an interface/runnability gate, not as evidence of behavioral preserved benefit.

A B3 20-iteration run was attempted but exceeded the one-hour command budget around iteration 9. No final status or city proxy table was produced, so it should not be interpreted. The next manuscript-grade result must come from a completed Stage 2A behavioral run, preferably first for `trip_wide_mild_eco_weaker_p025`, then for full-penetration weaker and balanced robustness.

### Stage 2A micro-only B3 behavior result

The primary Stage 2A behavior run has now completed for `trip_wide_mild_eco_weaker_p025`. This experiment feeds only the SUMO-derived time-windowed traffic/cost/capacity signal to Open Berlin B3. It does not credit any outside-region mild-eco emissions-intensity benefit. Scientifically, this separates the behavioral effect of the local micro-region signal from the accounting effect of full-trip eco-driving.

The B3 10-iteration pilot is already sign-preserving: city tailpipe proxy changes by `-0.054351%`, AMF proxy is `+0.194441`, car trips fall by `30`, and car-km falls by `0.042383%`. The full B3 20-iteration run strengthens the same sign: city tailpipe proxy changes by `-0.091758%`, AMF proxy is `+0.328266`, car trips fall by `144`, and car-km falls by `0.104984%`.

The mechanism is not simply that the network becomes faster. In the 20-iteration run, mean car travel time increases by `+5.997 s` and moving-excess time increases by `+4.743 s`. The city proxy remains negative because reduced car exposure and car-km outweigh those delay/excess-time penalties. This is valuable for the Nature-style storyline because it shows a more nuanced preserved-benefit condition: micro-level benefits can be preserved under city behavior feedback, but the preservation depends on how generalized-cost changes reshape car exposure. It is not an unconditional citywide eco-driving discount.

This result also sharpens the next experiments. The immediate robustness question is whether the preserved sign survives full penetration and the balanced calibration. The deployment question then becomes whether adding bounded outside-intensity benefits in Stage 2B moves the result from a modest preserved signal toward a stronger preserved benefit, or whether route/cost side effects reappear at higher penetration.

Manuscript-safe wording:

> In a fixed real-road SUMO route slice, the simple whole-trip mild eco profile produced the cleanest direct CO2 signal, while the queue-aware local and hybrid controllers exposed route-side-effect and safety boundaries. Thus, a more sophisticated local controller is not automatically a better city-scale deployment package. Eco-driving strategies must pass a nested sequence of gates: microscopic benefit, route-slice neutrality, and city-scale preservation after behavioral feedback.

### Stage 2A full-penetration robustness and Stage 2B break-even boundary

The Stage 2A robustness panel is now complete for the three strict-pass mixed-fleet mild-eco candidates. The result changes the manuscript framing from a single preserved case to a boundary story:

| strategy | penetration | SUMO route CO2 | SUMO micro CO2 | Stage 2A city proxy | AMF | car trips | car-km | direction |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `trip_wide_mild_eco_weaker_p025` | 0.25 | `-0.280%` | `-3.447%` | `-0.091758%` | `+0.328266` | `-144` | `-0.104984%` | preserved |
| `trip_wide_mild_eco_balanced_p100` | 1.00 | `-0.267%` | `-4.062%` | `+0.069831%` | `-0.261713` | `+28` | `+0.059826%` | reversed |
| `trip_wide_mild_eco_weaker_p100` | 1.00 | `-0.737%` | `-4.733%` | `+0.123807%` | `-0.168038` | `-22` | `+0.118530%` | reversed |

The full-penetration cases are especially informative. `weaker_p100` has the strongest SUMO micro and route-slice CO2 benefit, but still reverses at city scale because B3 behavior feedback increases total car-km. This separates microscopic emissions intensity from city exposure: a stronger per-route-slice benefit does not guarantee preserved city benefit if route redistribution increases outside-network exposure.

The first Stage 2B accounting boundary also has a useful asymmetry. If the measured outside-route mild-eco intensity benefit were credited to corrected-run car-km as an accounting-only adjustment, `weaker_p100` could cross the break-even boundary because its observed outside benefit (`+0.388%`) exceeds the estimated requirement (`+0.128%`). `balanced_p100` cannot cross this boundary because its outside-route evidence is adverse (`-0.070%`) while the required benefit is `+0.072%`. The low-penetration case is already preserved in Stage 2A and does not need outside credit to keep the sign.

The Stage 2B outside-intensity sweep confirms this asymmetry across a local grid around the break-even values. Under observed outside-route evidence, `trip_wide_mild_eco_weaker_p025` remains preserved (`-0.088307%` accounting city proxy). `trip_wide_mild_eco_balanced_p100` remains reversed and worsens to `+0.137605%`, because its observed outside intensity is adverse rather than beneficial. `trip_wide_mild_eco_weaker_p100` becomes accounting-preserved at `-0.253205%` if its measured outside-route intensity benefit is credited. The sweep therefore gives a concrete deployment-boundary reading: one full-penetration strategy can be rescued by measured outside-intensity accounting, while another full-penetration strategy cannot, despite both having micro-region CO2 reductions.

A first guard-boundary decomposition further separates the two full-penetration failure modes. For `balanced_p100`, the Stage 2A reversal is mainly an induced-car-demand plus small route-distance case: a pure distance guard would need to remove `120.4%` of the positive distance rebound, and a pure demand guard would need `125.3%`, so neither channel alone is sufficient without also reducing stop-go losses or adding outside benefit. Under observed outside evidence the case becomes even less feasible because the outside signal is adverse. For `weaker_p100`, the Stage 2A reversal is mainly route-distance plus stop-go rebound: a pure distance guard would need `107.7%` of the positive distance rebound, while combined positive distance plus stop-go control is exactly at the accounting boundary. Once the observed outside benefit is credited, `weaker_p100` is already accounting-preserved, but it still requires a behavior-coupled route/cost side-effect check before it can be interpreted as a deployment result.

This should be written carefully. Stage 2B accounting can show that a measured outside-intensity benefit is numerically sufficient, but it does not prove that behavior rebound has disappeared. The paper should therefore distinguish:

```text
Stage 2A:
  traffic/cost/capacity feedback only -> behavioral robustness or reversal

Stage 2B:
  add bounded outside CO2/km accounting -> break-even deployment boundary

Behavior-coupled deployment:
  test whether the deployment package changes costs, route choice, car-km or demand
```

Manuscript-safe conclusion:

> The Open Berlin Stage 2A results show that city-scale preservation is non-monotonic in penetration and microscopic benefit size. A low-penetration signal is preserved because car exposure falls, whereas two full-penetration signals reverse because car-km exposure grows. The preserved-benefit condition is therefore not simply "larger micro benefit"; it is a joint boundary over exposure, outside-region intensity, route-cost side effects, demand response and bottleneck coverage.

### Stage 2C behavior-coupled guard and hybrid accounting

The first behavior-coupled Stage 2C guard run tests whether the accounting-preserved `weaker_p100` case survives an explicit route/cost-side-effect mitigation. The input is `trip_wide_mild_eco_weaker_p100_routeguard050`, run as a B3 20-iteration Open Berlin experiment on GPU1. This is not another static accounting table: MATSim is allowed to adapt routes, departure times and modes under the guarded time-windowed correction.

The guard reduces but does not eliminate city-scale rebound. The unguarded full-penetration weaker case had a Stage 2A city proxy of `+0.123807%`. With `routeguard050`, the B3 20it city proxy falls to `+0.070131%`, car trips fall by `85`, and car-km still rises by `+0.057499%`. The sign remains `benefit_reversed`. This is a manuscript-useful negative/partial result: route/cost protection can make the rebound smaller, but one guarded bottleneck is not enough to guarantee city-level preserved benefit.

The final-state replay and corridor hybrid-accounting diagnostic make the mechanism clearer. In the `60333313` corridor replacement mask, baseline MATSim mask traversals are `22`, while the corrected routeguard050 behavior sends `62` traversals through the mask. After replacing the MATSim mask proxy with scaled SUMO micro-region CO2, the city proxy is still positive (`+0.073260%`). Thus, micro replacement does not automatically rescue the sign when behavior increases exposure inside the treated region.

The sign changes only when the measured outside-route mild-eco intensity benefit is also credited. With `r_outside = 0.375131%`, the hybrid accounting becomes `-0.290646%`, `benefit_preserved`. This should be phrased as conditional preserved benefit rather than as a universal eco-driving claim. The result says that city-scale preservation requires a combination of bounded route/cost rebound, sufficient outside-region CO2/km benefit, and enough treated exposure. It does not say that the controller alone guarantees citywide emissions reduction.

Manuscript-safe wording:

> A route/cost guard reduced the full-penetration rebound but did not by itself change the sign of the city-scale proxy. Replacement-style accounting further showed why: the guarded behavior increased exposure in the treated corridor, so direct micro-region replacement remained positive. The sign crossed only after adding the independently measured outside-route intensity benefit. City-scale preservation is therefore a conditional boundary over route-cost rebound, outside intensity benefit and treated exposure, not a monotonic consequence of stronger microscopic eco-driving.

### Actual-demand replacement boundary

The next strict gate replaces scaled micro-region accounting with actual-demand SUMO reruns. Instead of scaling a fixed 1029-vehicle SUMO slice, the routeguard050 B3 final behavior state is replayed to extract the vehicles that actually enter the `60333313` corridor mask. Those route fragments are then rerun in SUMO under baseline human demand, corrected-demand human counterfactual, and corrected-demand mild-eco strategy conditions.

This stricter bridge is less favorable than the scaled replacement. The generated route-fragment demand increases from `6` baseline vehicles to `15` corrected vehicles. For the full-corridor micro-region scope, direct SUMO CO2 rises by `+233.350%`; almost all of this is exposure-only (`+232.410%`), while the strategy-intensity term is slightly adverse (`+0.283%`). After removing the MATSim mask proxy and inserting the actual-demand SUMO delta, the city proxy is still `+0.070368%`.

The outside-intensity boundary is therefore explicit. The routeguard050 actual-demand replacement requires an outside-route CO2/km benefit of `0.072537%` to break even. The measured outside-route benefit from the SUMO gate is `0.375131%`, which gives an accounting city delta of `-0.293545%` if credited. This result is useful precisely because it prevents overclaiming: the preserved sign is not produced by the micro-region replacement alone. It requires measured outside-intensity benefit to hold under the deployment boundary.

Manuscript-safe wording:

> In the stricter actual-demand replacement, the behavior-coupled city equilibrium sends more vehicles through the treated corridor, and the direct SUMO replacement term remains positive. The city-scale sign crosses zero only after applying an independently measured outside-route emissions-intensity benefit. Thus, preserved benefit is a boundary condition over outside intensity, treated exposure and route-cost rebound, not a direct consequence of a local microscopic CO2 reduction.

### Manuscript finding: single-bottleneck benefit is insufficient

The accumulated single-bottleneck evidence should be treated as one of the paper's central findings. It does not merely say that one implementation failed to reduce city emissions. It shows why microscopic low-carbon benefits cannot be linearly extrapolated to the city scale.

At the vehicle and corridor scale, a strategy can reduce high-VSP operation, lower fixed-route SUMO CO2/km, or improve discharge. But after the signal is coupled to MATSim B3, city behavior changes the exposure field. In the routeguard050 actual-demand replacement, the corrected behavior sends more route fragments through the treated corridor (`6` baseline fragments versus `15` corrected fragments), so the direct SUMO replacement term remains positive. The city sign crosses zero only when a measured outside-route intensity benefit is also credited.

This gives a stronger Nature-style result than a simple positive demonstration:

```text
single bottleneck:
  proves the micro-to-macro mechanism and exposes the failure mode.

city preserved benefit:
  requires bounded exposure rebound,
  sufficient outside intensity benefit,
  and enough deployment coverage over bottleneck exposure.
```

The manuscript should therefore avoid a universal claim such as "eco-driving reduces city emissions." A more accurate claim is:

> Microscopic eco-driving benefits can be preserved at city scale only inside a deployment envelope. That envelope is defined by the size of the local emissions-intensity benefit, the amount of treated bottleneck exposure, the outside-route emissions-intensity benefit, and the behavioral rebound in route choice, car-km and mode share.

### Multi-bottleneck weighted panel transition

The next manuscript step is to move from the canonical `60333313` bridge to a representative Open Berlin bottleneck panel. The first panel manifest contains 10 census-derived candidates and keeps three roles separate: immediately runnable Berlin-Mitte candidates, existing-cutout candidates that still need route-gate/smoke preparation, and outside-Mitte candidates that require new SUMO cutouts.

The ready panel members are `60333313`, `-24242882`, and `-159081775`. They are not redundant: `60333313` is the high-volume arterial anchor, `-24242882` is a low-volume bridge/narrow-passage supplementary case, and `-159081775` is a commercial/activity-center corridor with a capacity-smoothness trade-off signal. The external-validity queue adds `330951949#0`, `226972815`, `322543975`, `462969550#0`, and `-1079247911`, covering arterial, merge/ramp, commercial, signal/intersection and bridge/narrow-passage types outside the existing Berlin-Mitte SUMO footprint.

This transition matters for the paper because single-bottleneck insufficiency can be resolved only by a coverage experiment. The panel will allow the manuscript to ask how the preserved-benefit boundary changes as treated bottleneck exposure increases, rather than asking whether one corridor can stand in for the city.

### First weighted panel gate result

The first executable multi-bottleneck gate has now been completed and expanded to five Open Berlin / Berlin-Mitte candidates inside the existing SUMO cutout. This is still a SUMO-only fixed-route gate, not a MATSim city-level AMF experiment, but it is the first evidence that the local strategy signal is heterogeneous across bottleneck types.

Weighted over the completed panel subset, `trip_wide_mild_eco_weaker` remains the only plausible strategy family:

```text
weaker_p025:
  weighted route-slice CO2 = -0.408%
  weighted micro-region CO2 = -0.857%
  clean candidates = 1 / 5

weaker_p100:
  weighted route-slice CO2 = -0.569%
  weighted micro-region CO2 = -1.806%
  clean candidates = 1 / 5
```

The `balanced` calibration should not be promoted as a panel-level deployment candidate:

```text
balanced_p025:
  weighted route-slice CO2 = +0.510%
  weighted micro-region CO2 = +0.310%

balanced_p100:
  weighted route-slice CO2 = +0.272%
  weighted micro-region CO2 = -1.887%
```

This gives a manuscript-useful heterogeneity finding. On `60333313`, weaker is clean at both penetrations, and balanced is clean at full penetration. On `4615457#0`, mild-eco strategies reduce route and micro-region CO2, although most cells carry interface-tradeoff flags. On `-24242882`, weaker only gives a route-level benefit while the local micro-region remains positive. On `-159081775` and `-4399488`, both mild-eco variants increase CO2. Therefore a single successful bottleneck does not identify a deployable city strategy. The preserved-benefit boundary must include bottleneck-type heterogeneity and coverage, not only penetration and local microscopic effect size.

Manuscript-safe wording:

> The first multi-bottleneck gate shows that local microscopic success is not transferable by assumption. A mild eco-driving profile that is clean on the high-volume arterial anchor can become partial or adverse on bridge/narrow-passage and activity-center corridors. This strengthens the central claim: city-scale preserved benefit is a coverage-weighted boundary over local intensity gains, route-side effects, exposure rebound and bottleneck-type heterogeneity, not a property of a single clean trajectory sample.

This result also determines the next experimental priority. The paper should use the five-candidate existing-cutout panel to construct a panel-level boundary input: coverage-weighted `r_micro`, `r_route` and `r_outside` for `weaker`, with `balanced` retained as a route-positive robustness/adverse case. Broader external validity requires the outside-Mitte new-cutout queue; another single-corridor MATSim reinjection would be less informative at this point.

### Panel-level MATSim coupling gate

The five-candidate panel has now been transformed into a panel-level MATSim feedback input. The construction deliberately keeps the heterogeneous SUMO evidence rather than selecting only the successful bottleneck. The selected panel strategy is `trip_wide_mild_eco_weaker_p100`, because it is the only strategy family with a negative weighted route-slice CO2 signal across the executable panel. The resulting panel input carries:

```text
weighted route-slice CO2 change = -0.568968%
weighted micro-region CO2 change = -1.805772%
clean candidates = 1 / 5
network-correction rows = 1602
MATSim network-change events = 305 time-bin events + 5 resets
```

The important scientific point is that the panel input is not a cleaner version of the single-bottleneck case. It is a coverage-weighted, type-heterogeneous signal. Some bottlenecks contribute genuine CO2 benefit, while others contribute partial or adverse local effects. This makes the panel a more realistic preserved-benefit boundary test: city-scale preservation must emerge despite heterogeneous local signs, not because the analysis silently filters out adverse bottleneck types.

The 0-iteration Open Berlin B3 gate passed with the panel signal using MATSim-native time-windowed `networkChangeEvents`. The emitted config confirms that the change-events file is active and that `timeVariantNetwork=true`. This result should be described as a coupling/runnability gate only. With no replanning iterations, MATSim has not yet expressed route, departure-time or mode-choice feedback, so the 0it result cannot be used as an AMF or preserved-benefit conclusion.

The panel B3 20-iteration behavior run has now completed and has been summarized locally. The result is the first city-level propagation test of the five-candidate panel signal:

```text
panel Stage 2A, B3 full behavior:
  SUMO weighted route-slice CO2 = -0.568968%
  SUMO weighted micro-region CO2 = -1.805772%
  MATSim city tailpipe proxy = +0.112405%
  AMF proxy = -0.197559
  car trips = +270
  car-km = +0.108558%
  direction = benefit_reversed
```

This resolves the experimental branch: heterogeneous local benefits plus the current Berlin-Mitte panel coverage are still insufficient under micro-only B3 feedback. The mechanism is not a failure of the SUMO signal. The panel input has a negative weighted SUMO emissions signal, but MATSim B3 changes the exposure field: car trips and car-km rise, so the city proxy becomes positive.

The panel-level Stage 2B outside-intensity boundary is also complete:

```text
required outside-route CO2/km benefit = 0.115810%
observed weighted outside-route benefit = 0.424788%
observed Stage 2B accounting city delta = -0.299894%
candidate-mean outside benefit = 0.197919%
candidate-mean Stage 2B accounting city delta = -0.079695%
```

This is a conditional accounting result. It says that the five-candidate panel can cross the preserved-benefit boundary if the measured outside-route mild-eco intensity benefit is credited to corrected car-km exposure. It does not yet prove a behavior-coupled citywide deployment because the outside benefit is heterogeneous across candidates: `60333313`, `4615457#0`, and `-24242882` have beneficial outside-route evidence, while `-4399488` and `-159081775` are adverse.

Manuscript-safe wording:

> A multi-bottleneck panel changes the question from whether a single corridor can carry the city-scale result to whether a coverage-weighted set of heterogeneous bottlenecks can preserve the microscopic signal after behavioral feedback. Passing the coupling gate shows that the SUMO-derived time-windowed panel signal can be injected into Open Berlin. The decisive result is the completed B3 behavior run, which tests whether route, departure-time and mode-choice adaptation preserve or reverse the panel-weighted benefit.

Updated manuscript-safe wording after the B3 result:

> In the five-bottleneck Open Berlin panel, the direct SUMO signal is beneficial on average, but the B3 city behavior response still reverses the micro-only accounting because car trips and car-km increase. The sign becomes preserved only when the measured outside-route CO2/km benefit is credited. This is therefore a conditional deployment boundary, not a universal eco-driving effect: preservation requires sufficient outside-route intensity benefit, controlled exposure rebound, and broader evidence over heterogeneous bottleneck types.

The next manuscript experiment should increase external validity by starting the outside-Mitte cutout queue from the Open Berlin census. The current five-candidate panel is limited to the existing Berlin-Mitte SUMO footprint and has only `1/5` clean candidates. The next coverage test should ask whether additional bottleneck types and higher treated exposure change the preserved-benefit boundary, rather than relying on another single-corridor or existing-cutout-only result.

The outside-Mitte queue is now initialized as an asset-generation package. It prioritizes `330951949#0` for arterial-corridor coverage, `226972815` for merge/ramp coverage, and `322543975` for high-flow commercial/activity-center coverage, with `462969550#0` and `-1079247911` retained as signal/intersection and bridge/narrow-passage reserve type-coverage cases. This is not yet new evidence; it defines the next external-validity gate: generate or locate a SUMO cutout, verify geometry against Open Berlin, trace route gates, run a human smoke baseline, then apply the same mixed-fleet mild-eco gate before adding the candidate to the weighted panel.

The first outside-Mitte OSM-derived candidate has now passed that local external-validity gate. For `330951949#0` / Am Juliusturm, the MATSim-derived engineering cutout established the behavior-to-micro handoff, while the OSM-derived cutout provides the preferred micro-physics network. The valid single-bottleneck route scope is the local upstream-target-downstream window: upstream `4453036#0`, target `1319270528#1`, and downstream `1454229218#1/1454229218#3`. This local-window route slice has `22` Open Berlin selected-plan vehicles and runs with `22/22` arrivals, `0` collisions and `0` teleports under the human baseline.

The first OSM local-window mild-eco gate is clean on safety and completion, but the emissions response is not monotonic:

```text
weaker_p025:
  route-slice CO2 = -0.991%
  micro-region CO2 = -1.241%
  mean time loss = -0.797 s

weaker_p100:
  route-slice CO2 = -0.135%
  micro-region CO2 = -0.304%
  mean time loss = -1.411 s

balanced_p025:
  route-slice CO2 = -0.831%
  micro-region CO2 = -1.283%
  mean time loss = -0.834 s

balanced_p100:
  route-slice CO2 = +1.462%
  micro-region CO2 = +0.967%
  mean time loss = -1.563 s
```

This is a manuscript-useful external-validity result: on a real OSM-derived outside-Mitte bottleneck, low-penetration mild eco-driving produces a small but clean fixed-route micro-emissions benefit, while the stronger full-penetration balanced setting reverses the direct CO2 sign even though time loss falls. The result supports the paper's deployment-boundary logic rather than a simple monotonic eco-driving story. Strategy intensity and penetration must be calibrated against local micro-physics before city-scale behavioral feedback is tested.

For accounting, this result has a hard boundary. The `outside-slice CO2` column in this local-window gate is only the short connector outside the target edge, not a citywide non-micro route-slice. It should not be used as `r_outside` for Stage 2B unless a broader route-scope or full-route evidence sample is generated for this candidate.

The second outside-Mitte OSM-derived candidate, `226972815`, adds a merge/ramp case and gives the complementary result. The pipeline passes cleanly: the MATSim-derived engineering cutout gives `343` all-day selected-plan route crossings and `27` target-hour route instances; OSM parity identifies the same OSM/SUMO edge `226972815` at `1.599 m` from the Open Berlin target geometry; the local-window route gate uses upstream `81631740`, target `226972815`, and downstream `81629710`; and the human local-window smoke completes with `27/27` arrivals, `0` collisions and `0` teleports. The broad anchor route scope fails (`0/27` routed), which is not a modeling failure but a route-scope warning for merge/ramp geometries: nearest full-route anchors can be topologically incompatible with a small OSM subnetwork, so the local target window is the valid single-bottleneck gate.

The mild-eco strategy result on this merge/ramp candidate is adverse:

```text
weaker_p025:
  route-slice CO2 = +0.048%
  micro-region CO2 = +0.461%
  mean time loss = -0.244 s

weaker_p100:
  route-slice CO2 = +0.871%
  micro-region CO2 = +0.443%
  mean time loss = -0.815 s

balanced_p025:
  route-slice CO2 = +0.196%
  micro-region CO2 = +0.615%
  mean time loss = -0.244 s

balanced_p100:
  route-slice CO2 = +1.384%
  micro-region CO2 = +1.141%
  mean time loss = -0.833 s
```

This should be written as a positive scientific finding, not as a failed experiment. It shows that lower local time loss and clean simulation safety do not guarantee direct CO2 reduction on a merge/ramp bottleneck. In the seven-candidate weighted panel, adding `226972815` weakens the `weaker` strategy's weighted route benefit: weaker p=0.25 is `-0.499%` route CO2 and `-0.786%` micro CO2; weaker p=1.00 is `-0.261%` route CO2 and `-1.108%` micro CO2. The `balanced` family remains route-positive. Manuscript-safe wording:

> Adding outside-Mitte OSM candidates changes the panel from a single-corridor confirmation exercise into a bottleneck-type transferability test. The arterial outside-Mitte case preserves a small low-penetration benefit, while the merge/ramp case reverses the same mild-eco profiles despite lower time loss. This strengthens the central claim that city-scale preserved benefit is a boundary over strategy intensity, penetration, bottleneck type, treated exposure and behavioral rebound, rather than an intrinsic property of eco-driving.

The third outside-Mitte OSM-derived candidate, `322543975`, adds a commercial/activity-center corridor with stronger target-hour exposure (`60` selected-plan route instances). The local-window gate is clean and mechanically interesting: the OSM baseline has `60/60` arrivals, `0` collisions and `0` teleports, but also clear delay (`17.983 s` mean waiting and `26.301 s` mean time loss over a 305 m local route). It is therefore a better stress candidate than a free-flow local window.

The strategy response is near-boundary:

```text
weaker_p025:
  route-slice CO2 = -0.039%
  micro-region CO2 = -0.036%
  mean time loss = -0.222 s
  mean waiting = +0.167 s

weaker_p100:
  route-slice CO2 = +0.022%
  micro-region CO2 = -0.174%
  mean time loss = -0.669 s
  mean waiting = +0.550 s

balanced_p025:
  route-slice CO2 = +0.080%
  micro-region CO2 = +0.104%
  mean time loss = -0.223 s
  mean waiting = +0.183 s

balanced_p100:
  route-slice CO2 = +0.366%
  micro-region CO2 = +0.253%
  mean time loss = -0.726 s
  mean waiting = +0.500 s
```

This candidate is important because it is not a dramatic adverse case like the merge/ramp, and not a clean benefit case like the arterial local window. It sits near the sign boundary: a weak mild-eco profile barely reduces CO2, while stronger or full-penetration profiles lose the route-level CO2 sign. After adding it, the eight-candidate panel still keeps `weaker` route-negative on average, but the magnitude shrinks:

```text
eight-candidate panel V4:
  weaker_p025 route CO2 = -0.406%
  weaker_p025 micro CO2 = -0.635%
  weaker_p100 route CO2 = -0.203%
  weaker_p100 micro CO2 = -0.919%
  balanced_p025 route CO2 = +0.108%
  balanced_p100 route CO2 = +0.660%
```

Manuscript-safe interpretation:

> As external-validity coverage expands from one arterial bottleneck to arterial, merge/ramp, and commercial/activity-center OSM local windows, the average mild-eco benefit narrows. This is not a weakness of the experiment; it is the deployment-boundary signal. The preserved-benefit envelope must account for bottleneck-type composition and treated-exposure coverage, because some high-exposure bottlenecks are near-neutral or adverse even when the same controller is safe and locally improves time loss.

The next external-validity experiment should add a signal/intersection OSM candidate (`462969550#0`) before a new panel-level MATSim B3 propagation. A new B3 run becomes more scientifically justified once the panel includes at least arterial, merge/ramp, commercial/activity-center and signal/intersection local windows.

The fourth outside-Mitte OSM-derived candidate, `462969550#0`, adds the missing signal/intersection type. This candidate is useful because it forced an explicit route-window decision. The immediate three-edge window was runnable but only about 24 m long, which is too short to represent a signal-approach mechanism. The retained window spans the upstream approach, the target signal link and downstream recovery:

```text
473757825 -> 151465237 -> 1324305434#0 -> 1324305434#1
-> 462969550#0 -> 462969550#1 -> 462969550#2
-> 304980006#0 -> 151465238#2
```

The human OSM smoke is clean and mechanistically strong for a signalized local window:

```text
vehicles arrived = 15/15
collisions = 0
teleports = 0
mean route length = 611.72 m
mean waiting = 22.07 s
mean time loss = 37.48 s
```

The strategy response is qualitatively different from the merge/ramp and commercial/activity-center cases. Full penetration gives a strong fixed-route CO2 benefit:

```text
weaker_p025:
  route-slice CO2 = -0.071%
  micro-region CO2 = +0.318%
  mean time loss = +0.017 s
  mean waiting = +0.067 s

weaker_p100:
  route-slice CO2 = -5.176%
  micro-region CO2 = -5.085%
  mean time loss = -4.887 s
  mean waiting = -2.667 s

balanced_p025:
  route-slice CO2 = -0.336%
  micro-region CO2 = -0.139%
  mean time loss = -0.011 s
  mean waiting = +0.067 s

balanced_p100:
  route-slice CO2 = -4.593%
  micro-region CO2 = -4.164%
  mean time loss = -4.960 s
  mean waiting = -2.533 s
```

After adding this signal/intersection case, the nine-candidate weighted panel changes as follows:

```text
nine-candidate panel V5:
  weaker_p025 route CO2 = -0.374%
  weaker_p025 micro CO2 = -0.542%
  weaker_p100 route CO2 = -0.687%
  weaker_p100 micro CO2 = -1.324%
  balanced_p025 route CO2 = +0.065%
  balanced_p100 route CO2 = +0.150%
```

Manuscript-safe interpretation:

> The signal/intersection candidate does not rescue the paper into a simple positive story. It shows why the paper needs a boundary theory. The same mild-eco family can be adverse on a merge/ramp window, near-neutral in a commercial/activity-center window, and strongly beneficial in a signalized-intersection window. Thus the relevant object is not a single controller effect, but a deployment envelope over bottleneck type, treated-exposure coverage, penetration and city-scale behavioral feedback. The next decisive test is whether the now-negative V5 weighted fixed-route SUMO signal remains preserved after MATSim B3 route, departure-time and mode-choice adaptation.

The post-V5 supplementary bridge/narrow-passage candidate `-1079247911` adds an intentionally less favorable transferability check. It should be described as a supplementary gate, not as part of the completed V5 city-level denominator unless a future V6 panel is explicitly recomputed. The pipeline itself works: the MATSim-derived cutout yields `82` deduplicated matched routes and `11` target-window route instances; the OSM-derived network matches the Open Berlin target with nearest edge `-1134445169#1` at `1.306 m`; and the local route gate

```text
-1145125736 -> -1134445169#1 -> 9896647#5
```

routes `11/11` requests through the target window. The human and mild-eco SUMO runs all exit cleanly with no collision/teleport penalty. The emissions response, however, is adverse across all tested mild-eco cells:

```text
weaker_p025:
  route-slice CO2 = +0.348%
  micro-region CO2 = +0.182%
  mean time loss = -0.586 s

weaker_p100:
  route-slice CO2 = +1.642%
  micro-region CO2 = +1.482%
  mean time loss = -1.524 s

balanced_p025:
  route-slice CO2 = +1.022%
  micro-region CO2 = +0.861%
  mean time loss = -0.737 s

balanced_p100:
  route-slice CO2 = +3.326%
  micro-region CO2 = +3.094%
  mean time loss = -1.961 s
```

Manuscript-safe interpretation:

> The bridge/narrow-passage reserve is a clean negative transferability case. It confirms that a lower time-loss response or smoother calibrated mild-driving profile is not equivalent to lower CO2. Local geometry and operating regime can turn the same strategy family from beneficial to adverse before any city-level behavior feedback is activated. This result strengthens the paper's central object: a deployment envelope over bottleneck type, treated exposure, penetration, route-side effects and city behavior, rather than a universal eco-driving effect.

That decisive V5 behavior-coupled test is now complete. The nine-candidate V5 panel uses `trip_wide_mild_eco_weaker_p100` as the main heterogeneous panel strategy because it has the strongest weighted fixed-route SUMO signal after adding the signal/intersection candidate. The direct SUMO evidence is beneficial at the panel level:

```text
weighted route-slice CO2 delta = -0.686596%
weighted micro-region CO2 delta = -1.324006%
time-bin network-change events = 414
reset events = 9
```

The Open Berlin B3 result reverses the sign after full route, departure-time and mode-choice adaptation:

```text
city tailpipe proxy delta = +0.158806%
AMF proxy = -0.231294
delta car trips = +178
delta car-km = +0.146183%
delta mean car travel time = -0.663 s
delta moving-excess time = +1.471 s
direction = benefit_reversed
```

This is a manuscript-important result because the direct SUMO panel signal becomes more favorable when the signal/intersection candidate is added, but the city response still reverses. It rules out a simple explanation that the earlier five-candidate panel failed only because the fixed-route micro signal was too weak. The more precise interpretation is that a larger or cleaner micro signal is still not sufficient when the induced/redistributed city exposure field changes. In V5, the rebound is not a pure travel-time deterioration story: mean car travel time slightly falls, but car trips, car-km and moving-excess time rise. A manuscript-safe phrasing is:

> Expanding the real-road panel from five to nine bottlenecks strengthened the measured microscopic CO2 benefit, especially through a signalized-intersection candidate, yet the city-scale B3 emissions proxy still increased. This shows that external validity is governed by a deployment boundary rather than by the sign of the fixed-route micro signal alone. The city-scale outcome depends on treated-exposure coverage, bottleneck-type composition, route/cost redistribution, induced car exposure and any defensible outside-route emissions-intensity benefit.

The next manuscript-facing analysis is a V5 Stage 2B outside-intensity boundary. It should estimate the minimum outside-route CO2/km benefit needed to offset the `+0.158806%` B3 rebound and compare that break-even value against weighted and candidate-mean SUMO outside-route evidence. This should be framed as a conditional preserved-benefit boundary, not as a guaranteed citywide eco-driving benefit.

The V5 Stage 2B boundary has now been run, and it is more informative than a simple rescue calculation. The B3 city rebound requires only a small outside-route CO2/km benefit to break even:

```text
Stage 2A B3 city proxy delta = +0.158806%
required outside-route CO2/km benefit = 0.163555%
```

However, the V5 observed outside-route evidence is adverse:

```text
observed weighted outside-route benefit = -3.331814%
candidate-mean outside-route benefit = -0.322158%
Stage 2B delta with observed weighted evidence = +3.393871%
Stage 2B delta with candidate-mean evidence = +0.471609%
direction = benefit_reversed
```

This is an important manuscript finding. The five-candidate panel had allowed a conditional accounting-preservation story if a positive outside-route benefit was credited. The nine-candidate V5 panel does not. After adding outside-Mitte OSM local windows, the outside-route term becomes adverse on average, even though the weighted route and micro-region SUMO deltas remain beneficial. This shows that `r_outside` cannot be treated as a general eco-driving discount. It is a measured boundary term that may be positive, neutral or negative depending on bottleneck type and route scope.

Manuscript-safe wording:

> The larger V5 panel sharpened the deployment-boundary result. Although the direct SUMO route and micro-region signals remained beneficial, the non-micro route-slice evidence became adverse. Crediting the observed outside-route term would worsen rather than rescue the city-scale B3 result. Thus preserved benefit requires not only a microscopic CO2 reduction, but also a favorable outside-route intensity response and bounded exposure rebound. Eco-driving deployment should therefore be evaluated as a boundary over bottleneck type, route scope, penetration and behavioral feedback, rather than as a transferable vehicle-level emission factor.

The V5 behavior-channel attribution has now been completed and gives a manuscript-useful decomposition of the B3 reversal:

```text
B1 route-only:
  city proxy delta = -0.143970%
  AMF = +0.209686
  car trips = -132
  car-km = -0.165811%

B2 route + departure-time:
  city proxy delta = -0.013446%
  AMF = +0.019584
  car trips = -96
  car-km = -0.035745%

B3 route + departure-time + mode:
  city proxy delta = +0.158806%
  AMF = -0.231294
  car trips = +178
  car-km = +0.146183%
```

Manuscript interpretation:

> Behavioral decomposition shows that the V5 city-scale reversal is not caused by route choice alone. When only route choice is active, the panel intervention reduces aggregate car exposure and preserves the benefit. Adding departure-time choice erodes the margin and brings the result close to break-even, but the sign remains negative. The sign changes only under the full behavioral layer that includes mode choice, where car trips and car-km increase. Thus the rebound should be described as a mode/exposure boundary on top of route and departure-time cost feedback. This is precisely why the paper should not present microscopic CO2 benefit, penetration rate or bottleneck coverage as sufficient conditions. Preserved city benefit requires that the mode-demand and exposure response remain bounded as well.

This V5 attribution also distinguishes the real-road panel from the earlier synthetic and single-bottleneck diagnostics. The synthetic system and early static Open Berlin runs were useful for discovering possible rebound channels, but the V5 panel is closer to the manuscript's external-validity claim: multiple bottleneck types, OSM-derived outside-Mitte candidates, time-windowed SUMO-derived network changes, and a full Open Berlin B3 behavior layer. The defensible wording is therefore conditional rather than universal:

> In a broader real-road panel, direct SUMO route and micro-region CO2 reductions survive route-only and route-plus-departure adaptation but can be overturned when mode choice changes total car exposure. This identifies a deployment envelope: low-carbon driving control must be evaluated jointly with bottleneck type, treated exposure, outside-route intensity response, route/departure redistribution and mode-demand management.

The first V5 penetration sensitivity strengthens this deployment-envelope interpretation. A low-penetration V5 panel signal, `trip_wide_mild_eco_weaker_p025`, was generated from the same nine candidate bottlenecks and run under B3 full behavior. Its fixed-route SUMO signal is beneficial but weaker than p100:

```text
p025 weighted route CO2 delta = -0.373775%
p025 weighted micro-region CO2 delta = -0.542078%
p025 outside-route CO2 delta = +1.746374%
```

The city result remains reversed:

```text
p025 B3 city proxy delta = +0.196092%
p025 AMF proxy = -0.524624
p025 car trips = +35
p025 car-km = +0.182111%
p025 moving-excess time = +4.305 s
```

Compared with p100, lower penetration adds fewer car trips (`+35` rather than `+178`) but produces a larger city proxy increase (`+0.196092%` rather than `+0.158806%`). This is useful for the manuscript because it prevents an overly simple policy story:

> Lower penetration is not a monotonic safeguard. Reducing the equipped share can weaken the microscopic benefit faster than it suppresses city-scale exposure rebound. In the V5 panel, the low-penetration case induces fewer additional car trips but still increases car-km and moving-excess time enough to reverse the city-scale emissions proxy. Preserved benefit therefore cannot be specified by penetration alone; it requires a joint boundary over penetration, controller intensity, treated-exposure coverage, outside-route intensity, route-cost redistribution and mode-demand response.

This result points to the next manuscript-facing boundary experiment: a demand/mode-guard B3 sensitivity that quantifies how much mode-induced car exposure must be bounded for the V5 panel to approach break-even or preserved benefit.

The first V5 demand/mode sensitivity used a soft mode-choice guard: the `SubtourModeChoice` replanning weight was scaled while keeping the B3 behavior layer active. The result is a valuable negative control:

```text
B2 reference, no mode choice:
  city proxy = -0.013446%
  car trips = -96
  car-km = -0.035745%

modeguard075:
  city proxy = +0.471270%
  car trips = +469
  car-km = +0.430386%

modeguard050:
  city proxy = +0.857691%
  car trips = +1083
  car-km = +0.794559%

modeguard025:
  city proxy = +1.074541%
  car trips = +1838
  car-km = +1.022949%

B3 unguarded:
  city proxy = +0.158806%
  car trips = +178
  car-km = +0.146183%
```

Manuscript interpretation:

> Softly reducing the mode-choice replanning weight does not approximate demand management. Instead, partial mode choice can produce larger car-exposure rebounds than the unguarded full-behavior case. The near-break-even B2 result is therefore not evidence that a weak mode guard is sufficient; it is evidence that the behavioral degree of freedom itself changes the exposure state space. A realistic preserved-benefit boundary must be stated in terms of explicit car-demand neutrality, induced-demand control, or mode-neutral deployment conditions, not in terms of arbitrary replanning-weight attenuation.

This negative result helps keep the paper honest. It prevents the deployment package from becoming a simulation trick and pushes the next experiment toward policy-legible constraints: parking/access/price/service policies that bound non-car-to-car shifts, or an accounting boundary that reports how much induced car exposure would need to be removed for preservation.

The explicit car-demand-neutral accounting boundary has now been computed for V5. This is the first version of demand management that maps cleanly to a policy statement rather than to a model weight. Trips were matched between the B3 baseline and corrected runs by person and trip number, and corrected car emissions were removed only when a baseline non-car trip became a corrected car trip.

```text
observed V5 B3:
  city proxy delta = +0.158806%
  net car trips = +178

trip-level non-car-to-car neutral:
  induced car trips removed = 3592
  induced car-km removed = 17,206.235
  city proxy delta = -2.142282%

person-level baseline-zero-car neutral:
  induced car trips removed = 2721
  induced car-km removed = 14,594.981
  city proxy delta = -1.785721%
```

Manuscript interpretation:

> The B3 rebound is not explained by the net car-trip change alone. A small net increase of `+178` car trips is the residual of much larger bidirectional mode churn, including thousands of non-car-to-car transitions and thousands of car-to-non-car transitions. When induced non-car-to-car exposure is removed as an explicit demand-neutral accounting boundary, the V5 result becomes preserved. Only `6.9-8.2%` of the induced car-emissions proxy needs to be prevented to recover break-even.

This is the policy-facing boundary that the soft mode-weight experiment could not provide. In manuscript terms, preserved benefit requires a condition like induced-car-demand neutrality, not merely a lower behavioral replanning rate. It corresponds to real deployment instruments such as parking/access management, pricing, employer commute rules, or public-transport/service protections that prevent an eco-driving intervention from attracting new car exposure.

The accounting boundary has now been converted into a real MATSim B3 runtime deployment package. The implementation uses the uncorrected V5 B3 20it baseline as the reference state. Passenger persons with no baseline car trips are assigned a car-demand-neutral guard (`carAvail=never`, `hasLicense=no`) and their car-containing alternative plans are removed; baseline car users remain unconstrained with respect to route choice, departure-time choice and mode choice. This is intentionally stronger than a mild policy, but it is scientifically cleaner than scaling a replanning weight because it has a direct deployment interpretation: the eco-driving intervention is not allowed to create new car users from the baseline non-car population.

Runtime guarded input:

```text
population persons = 52,263
passenger persons = 48,968
baseline car users = 10,925
guarded baseline-zero-car passenger persons = 40,335
removed car-containing alternative plans = 3,805
guarded persons without non-car plan = 0
```

Runtime result:

```text
V5 B3 unguarded:
  city proxy delta = +0.158806%
  car trips = +178
  car-km = +0.146183%
  direction = benefit_reversed

V5 B3 car-demand-neutral runtime:
  city proxy delta = -2.532640%
  AMF proxy = +3.688691
  car trips = -3861
  car-km = -2.365035%
  direction = benefit_preserved
```

Manuscript interpretation:

> The car-demand-neutral runtime experiment turns the accounting boundary into an executable deployment condition. The result shows that the V5 reversal is not inevitable once induced car adoption is bounded: under an explicit demand-neutral guard, the same SUMO-derived microscopic signal is preserved at city scale. This should not be presented as a universal eco-driving success. It is a conditional preserved-benefit result: microscopic low-carbon control requires deployment boundaries that prevent induced car exposure and route-cost side effects from overwhelming the local emissions benefit.

This result gives the paper a stronger and more nuanced deployment story. The negative unguarded B3 and failed soft mode-weight sweep show that unconstrained behavioral feedback can reverse micro benefits; the runtime car-demand-neutral run shows that preservation is possible under a clear boundary. The next manuscript-facing calibration is to relax the guard and search for the minimum policy-realistic boundary: car-access-only guard, license unchanged, partial compliance, parking/access pricing proxy, route-cost guard composition and outside-intensity credit.

The first guard relaxation has now been run. It keeps license status unchanged and only blocks practical car availability among baseline non-car users. In model terms, guarded passenger persons receive `carAvail=never`, their car-containing alternative plans are removed, and `hasLicense` is not changed. This is a more realistic deployment interpretation than license removal: it corresponds to parking/access management, household or workplace vehicle access, access-zone eligibility, or pricing/service packages that prevent an eco-driving intervention from creating new car exposure.

```text
carAvail-only / keep-license input:
  guarded baseline-zero-car passenger persons = 40,335
  removed car-containing alternative plans = 3,805
  forced hasLicense=no = 0

carAvail-only / keep-license result:
  city proxy delta = -2.532640%
  AMF proxy = +3.688691
  car trips = -3861
  car-km = -2.365035%
  direction = benefit_preserved
```

Manuscript interpretation:

> The preserved city-scale result does not require an unrealistic license-removal assumption. In Open Berlin, guarding effective car availability and car-plan exposure is sufficient to reproduce the preserved sign. The policy-relevant boundary is therefore not that travelers lose the legal ability to drive, but that deployment prevents baseline non-car users from gaining effective car access or being induced into new car use.

This sharpens the deployment claim. The paper can now distinguish three demand-management meanings: arbitrary mode-choice weight scaling fails; strict induced-car-demand neutrality succeeds; and a more realistic car-availability guard with license unchanged preserves the result as well. The next boundary should be partial compliance or generalized-cost pricing, which asks how many baseline non-car users can remain unguarded before the city benefit crosses back to zero.

The first partial-compliance boundary has now been run. It uses the same carAvail-only / keep-license logic but applies it only to a deterministic hash sample of eligible baseline-zero-car passenger persons.

```text
V5 B3 unguarded:
  city proxy delta = +0.158806%
  AMF proxy = -0.231294
  car trips = +178
  car-km = +0.146183%
  direction = benefit_reversed

partial guard 1%:
  requested fraction = 0.010
  actual fraction = 0.010239
  guarded persons = 413
  city proxy delta = -1.085171%
  AMF proxy = +1.580509
  car trips = -2057
  car-km = -1.020209%
  direction = benefit_preserved

partial guard 10%:
  requested fraction = 0.100
  actual fraction = 0.099269
  guarded persons = 4004
  city proxy delta = -1.196231%
  AMF proxy = +1.742264
  car trips = -2468
  car-km = -1.102834%
  direction = benefit_preserved
```

Warm-start control correction:

The first partial-compliance interpretation was too optimistic. The fine sweep showed that 0.1% and 0.01% guard fractions were already preserved, which triggered a necessary null-control check. Two matched controls were then run: one using the B3 baseline `output_plans` directly as the corrected-run `--plans-file`, and one passing the same plans through the guard generator with `--guard-fraction 0.0`. Both produce the same city result:

```text
raw/generated warm-start 0% control:
  city proxy delta = -0.907190%
  AMF proxy = +1.321287
  car trips = -1852
  car-km = -0.832694%
  direction = benefit_preserved
```

The corrected partial-compliance table is:

```text
original cold-start V5 B3 reference:
  +0.158806%, benefit_reversed

matched warm-start 0% control:
  -0.907190%, benefit_preserved

partial guard 0.01%, actual 0.000149, 6 guarded persons:
  -1.173745%, increment vs warm-start = -0.266555 percentage points

partial guard 0.1%, actual 0.001016, 41 guarded persons:
  -1.336925%, increment vs warm-start = -0.429735 percentage points

partial guard 1%, actual 0.010239, 413 guarded persons:
  -1.085171%, increment vs warm-start = -0.177981 percentage points

partial guard 10%, actual 0.099269, 4004 guarded persons:
  -1.196231%, increment vs warm-start = -0.289041 percentage points
```

Manuscript interpretation:

> The partial-compliance experiment revealed a crucial control issue. Car-demand guard runs that warm-start from the baseline final plans cannot be compared directly with the original cold-start unguarded V5 run. Under a matched warm-start control, the city proxy is already preserved; partial guards add further reductions but do so non-monotonically. Thus the current evidence supports a sensitive demand-exposure boundary, not a stable minimum-compliance threshold.

This correction is valuable because it prevents a false policy claim. The paper can use it to argue that deployment-boundary estimates require matched behavioral initial states and seed-aware uncertainty. The next publishable threshold experiment should either run every compliance level with a matched 0% warm-start control and multiple seeds, or use a policy-cost proxy that can be applied without changing the corrected-run plans-file baseline.

The policy-cost proxy MVP has now been run and gives a cleaner deployment-boundary result. Instead of editing the population/plans file, the Open Berlin wrapper adds a utility offset to the car mode constant:

```text
U_car' = U_car + car_mode_constant_offset
```

Negative values proxy parking/access/pricing/generalized-cost support. This keeps the B3 mode-choice mechanism active; travelers can still change mode, route and departure time, but car becomes slightly less attractive in the corrected deployment scenario.

```text
original V5 B3, no policy:
  city proxy delta = +0.158806%
  car trips = +178
  car-km = +0.146183%
  direction = benefit_reversed

car_mode_constant_offset = -0.050:
  city proxy delta = +0.089653%
  car trips = -29
  car-km = +0.074657%
  direction = benefit_reversed

car_mode_constant_offset = -0.075:
  city proxy delta = -0.005690%
  car trips = -66
  car-km = -0.017022%
  direction = benefit_preserved, near break-even

car_mode_constant_offset = -0.100:
  city proxy delta = -0.197232%
  car trips = -574
  car-km = -0.146631%
  direction = benefit_preserved

car_mode_constant_offset = -0.500:
  city proxy delta = -1.199329%
  car trips = -2058
  car-km = -1.111675%
  direction = benefit_preserved
```

Manuscript interpretation:

> A small generalized-cost offset to car use moves the V5 panel from city-scale reversal to near break-even. The estimated boundary lies between `-0.050` and `-0.075` utility, with a first linear estimate near `-0.0735`. This supports the deployment-envelope thesis: microscopic eco-driving benefits are not preserved automatically, but they can be preserved when deployment prevents the intervention from inducing additional car exposure.

This is more policy-legible than the failed soft mode-weight guard and cleaner than partial car-availability sampling. It should still be written carefully: the offset is a utility-space proxy, not a literal parking fee or toll. The next manuscript-facing step is a narrow seeded sweep around the estimated break-even point and, later, a translation from utility offset to concrete pricing/parking/access instruments.

The narrow seeded policy-cost sweep has now converted that first bracket into a stability boundary. The initial single-seed narrowing showed local non-monotonicity, so the Open Berlin B3 runner was extended to accept `--matsim-random-seed` and a three-seed panel was run at `car_mode_constant_offset = -0.0525, -0.05375, -0.055, and -0.060`. A follow-up midpoint reinforcement then added `-0.0575` with the same seeds.

```text
offset -0.0525: 2/3 seeds preserved
offset -0.05375: 2/3 seeds preserved
offset -0.0550: 2/3 seeds preserved
offset -0.0575: 2/3 seeds preserved
offset -0.0600: 3/3 seeds preserved
```

Manuscript interpretation:

> The policy-cost deployment boundary is not a hard monotonic threshold. Between `-0.0525` and `-0.0575` utility, the city-scale sign is seed-sensitive: the same offset can preserve the microscopic benefit in one MATSim realization and reverse it in another through route, departure-time and mode-choice reallocation. The first offset that preserves the benefit in all three tested seeds is `-0.0600`. Thus the real-road deployment result should be reported as a probabilistic stability boundary: majority-preserved support begins around `-0.0525` to `-0.0575`, while all-tested-seed preservation requires about `-0.0600` utility in the current V5 panel.

This result is useful precisely because it prevents overclaiming. It says not merely that a small car generalized-cost offset can rescue the city-scale sign, but that near the sign-change region the rescue is stochastic. A Nature-style version should emphasize the mechanism: deployment support must be strong enough to control exposure rebound, and city behavior feedback turns the micro-to-macro benefit into a stability problem rather than a deterministic linear extrapolation.

Accounting note for drafting:

> The policy-cost panel should use the V5 weighted-panel aggregate micro denominator, not a single candidate bottleneck row. The V5 stage-2 candidate file contains repeated `strategy_key` entries for multiple bottlenecks; the CPU1 midpoint runner's raw report therefore lists the first candidate row (`route-slice CO2 = +1.273934%`) even though the deployed time-windowed correction is built from all candidate rows. For manuscript AMF and direction labels, the consistent denominator is the weighted-panel aggregate (`route-slice CO2 = -0.686596%`, `micro-region CO2 = -1.324006%`). The city deltas from the completed MATSim runs remain valid; only the AMF denominator and sign labels require this aggregate accounting correction.

### TraCI discharge-protected controller

> The true discharge-protected strategy was implemented as a TraCI runtime controller. Each active vehicle was inspected at every simulation step. Vehicles on mapped `upstream_approach` or `bottleneck` links received human-like discharge parameters, while vehicles on all other links received ordinary eco-smoothing parameters. The controller logged the number of eco and discharge samples, unique vehicles controlled, and control errors, and produced tripinfo, edgeData, summary, vehroute, and 1-second FCD outputs for comparison with the static strategy spine.

### Deployment-envelope calibration

> The D3 deployment experiments operationalize demand-management and cost-neutrality as explicit model constraints rather than as an assumed policy success. The strict MVP prevents induced non-car-to-car shifts while allowing existing car users to shift away from car, and it evaluates city-scale emissions proxy, car share, car-km, and route-cost side effects against the human reference. Follow-up calibration will relax this strict envelope into neutral and mild variants, searching for the minimum generalized-cost or car-demand guard that keeps the intervention from reversing at city scale.

> The refined calibration adds stochastic MATSim seeds and therefore reports three related quantities: the cross-seed mean city emissions-proxy delta, the share of seeds that avoid reversal, and whether a boundary is mean-only, majority-seed, or all-seed stable. This distinction should be retained in the paper because a near-zero mean can be scientifically useful as a boundary marker while still being too seed-unstable to present as a robust policy threshold.

## One-paragraph abstract material

> Low-carbon vehicle control is often evaluated at the vehicle or corridor scale, where smoother speed profiles reduce acceleration and idling. We show why this conclusion may fail at city scale. Using a coupled MATSim-SUMO testbed, we separate microscopic bottleneck physics from city-scale behavioral adaptation. SUMO supplies measured peak-window bottleneck time-loss, capacity, and VSP-proxy signals, while MATSim propagates those signals through route, departure-time, and mode-choice feedback. A demand-capacity sweep shows that the city-scale response is regime-dependent: weak microscopic penalties can be absorbed, but stronger bottleneck pressure changes departure timing and mode share. Strategy-level experiments further show that microscopic excess-VSP reductions can reverse into city-scale emissions-proxy increases after behavioral feedback. A runtime TraCI discharge-protected controller preserves bottleneck discharge while retaining part of the VSP benefit, but its first city-scale reinjection still reverses into higher proxy emissions. A strict D3 deployment MVP can preserve the benefit only under induced-demand-neutral and network-side-effect constraints, indicating a conditional deployment boundary rather than a universal vehicle-controller fix.

## Citywide Pipeline and Figure-Validity Update

The cumulative experiment record should now be summarized through a citywide
census-to-panel pipeline:

```text
single bottleneck
    -> representative weighted panel
    -> high-coverage citywide bottleneck panel
    -> optional all-major-bottleneck sensitivity
```

The single-bottleneck experiments established mechanism and interface
runnability. The V5 panel established bottleneck-type heterogeneity, B3
reversal, policy-cost seed sensitivity and lane/FCD physical forensics at the
same panel scope. The next manuscript-grade task is to decompose V5 into the
preservation-inequality terms:

```text
B_micro, B_outside, G_policy, R_queue, R_route, R_exposure
```

This should become the bridge between the theory and the empirical results.

The seed-boundary evidence is sufficient for the current manuscript claim:
the result is a seed-sensitive transition band, with `-0.0600` utility as the
first all-tested-seed preserved offset in the current three-seed panel. Do not
present this as a deterministic exact threshold. More seeds are optional and
should be run only for precise policy translation or reviewer response.

The physical mechanism figures should use careful labels. The edgeData
temporal loop is a production-accumulation / MFD-style proxy. It should not be
called a calibrated full-city MFD until region-level accumulation and
production are computed. The V5 full-panel lane/FCD package can be used as the
stronger physical evidence because it directly connects trajectory-level
improvement with lane-resolved queue-front risk.

## V5 Preservation-Inequality Decomposition

The T78 decomposition package has now been generated:

```text
06_figures_and_tables/fig5_preservation_inequality_decomposition/
scripts/real_road_mapping/prepare_v5_preservation_inequality_decomposition.py
```

It provides the first direct theory-to-results bridge for the manuscript. The
V5 fixed-route SUMO signal is beneficial, but it is progressively transformed
by city feedback:

```text
SUMO fixed-route benefit       -0.686596%
B1 route-choice attenuation    +0.542626%
B2 departure-time increment    +0.130524%
B3 mode/full-behavior increment +0.172252%
final B3 city proxy             +0.158806%
```

Thus `B_micro` is real but insufficient. The B1/B2/B3 response terms dominate
and flip the city sign. The same package records the physical and deployment
conditions: `4/9` V5 candidates show lane-level queue-front risk, maximum lane
queue delta is `226.99 s`, high-VSP falls by `8.459` percentage points, outside
benefit is adverse (`-3.331814%` observed versus `+0.163555%` required), and
the first all-tested-seed preserved policy-cost offset is `-0.0600`.

Manuscript phrasing:

> The V5 panel contains a measurable microscopic emissions benefit, but city
> behavior transforms it into a reversed B3 outcome because route, departure,
> mode and exposure terms exceed the local benefit. Benefit preservation is
> therefore not a property of the controller alone; it is a boundary condition
> over micro benefit, queue risk, outside intensity and deployment support.

## High-Coverage Bottleneck Census Panel

The T79 high-coverage panel design has now turned the Open Berlin link-level
census into grouped bottleneck units:

```text
04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/high_coverage_panel_v1/
scripts/real_road_mapping/prepare_open_berlin_high_coverage_bottleneck_panel.py
```

The top-500 link candidates are grouped into `266` corridor/junction/area
units. The exposure weight is deliberately not a final emissions inventory; it
is a panel-selection weight:

```text
0.30 peak-flow share
+ 0.40 delay share
+ 0.20 activity-exposure share
+ 0.10 v/c-pressure share
```

The main result is that current V5 plus supplementary completed SUMO groups
cover `14.352%` of the grouped ranked exposure. Achieving 60/70/80% coverage
would require `67/95/128` grouped bottleneck units. This makes the external-
validity story more honest and stronger:

> V5 is a representative mechanism panel, not an all-city coverage panel. A
> citywide deployment claim requires either a high-coverage SUMO micro-region
> program or a transparent coverage/extrapolation boundary.

The next experimental step should therefore be a Tier-3a priority batch of
missing high-weight cutouts, not more tuning of the existing V5 behavior runs.

## Tier-3a Missing-Cutout Batch

The first Tier-3a missing-cutout batch has been selected from the high-coverage
Open Berlin census:

```text
04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/tier3a_missing_cutout_batch_v1/
```

It contains five high-priority missing groups: `463150094`, `-4906395#0`,
`192497995#0`, `4764111`, and `-679256467`. Together they add `5.778%` of the
top-500 grouped census exposure. This is not yet a new SUMO result; it is the
first asset-generation batch that turns the citywide census into additional
micro-region coverage.

The earlier experiments remain useful, but their manuscript role should be
precise:

- synthetic-grid results establish the cross-scale amplification principle and
  justify reporting a seed-sensitive transition band rather than a deterministic
  threshold;
- the canonical single-bottleneck bridge proves the real-road interface and
  shows why one bottleneck is not signal-sufficient for a citywide preserved
  benefit;
- the V5 weighted panel supplies the current quantitative preservation
  inequality and physical-forensics evidence;
- the Tier-3a batch is the route toward higher citywide exposure coverage.

This framing avoids a common overclaim. The previous results are not discarded,
but they should not be described as full-city high-coverage deployment evidence.
They are the mechanism and calibration base for selecting where the next SUMO
micro-regions must be generated.

The first T80 OSM cutout attempt for `463150094` failed at the public data
source rather than at the model layer: public Overpass endpoints returned
`504`/SSL failures and SUMO `osmGet.py` returned `406`. The next manuscript-safe
engineering step is to use a stable Berlin/Brandenburg OSM PBF or server-side
extract workflow before making any claim about the selected Tier-3a candidates.

### First Tier-3a asset gate

That stable-source route has now been demonstrated for `463150094`. The project
downloaded the Geofabrik Berlin PBF, verified MD5
`a046dbc7bc0aea02547e0afb57e904d7`, and used a local PBF bbox extractor to
produce a SUMO-readable OSM XML cutout. The first extraction wrote `1918`
highway ways, `7522` nodes and `3` restriction relations; `netconvert` produced
a SUMO network with `248` ordinary edges, `386` lanes and `10` traffic-light
logics.

The geometry and route-gate evidence is clean:

```text
nearest SUMO edge to Open Berlin target: 463150094
nearest distance: 2.605 m
matched MATSim routes: 769
selected target-window routes: 71
local OSM window: 463143005 -> 463150094 -> 463150093
local-window routing: 71/71
```

Human-baseline SUMO smoke also passes:

```text
arrived: 71/71
teleports/collisions: 0/0
mean time loss: 5.696 s
mean waiting: 0.000 s
tripinfo CO2_abs total: 10467.973 g
```

The manuscript meaning is narrow but important. This result does not yet show
an eco-driving benefit. It shows that the high-coverage Open Berlin census can
be operationalized into new, reproducible SUMO micro-regions using an offline
OSM source. The next result needed for the paper is whether the canonical
strategy gate at this newly generated bottleneck is clean, adverse, or
heterogeneous.

### First Tier-3a strategy-gate result

The first Tier-3a fixed-route strategy gate answers that question for
`463150094`: the candidate is clean as a simulation artifact but adverse or
near-neutral as an emissions-benefit sample.

All five conditions completed `71/71` vehicles with no teleports and no
collisions, and bottleneck peak outflow stayed at `180 veh/h`. Therefore the
result is not an invalid simulation. The direct CO2 gate, however, fails:

| condition | route CO2 vs human | micro-region CO2 vs human | mean time-loss change | high-VSP share change |
|---|---:|---:|---:|---:|
| `trip_wide_mild_eco_weaker_p025` | `+0.074%` | `-0.076%` | `-0.371 s` | `-0.008441` |
| `trip_wide_mild_eco_weaker_p100` | `+0.342%` | `+1.381%` | `-0.924 s` | `-0.010645` |
| `trip_wide_mild_eco_balanced_p025` | `+0.357%` | `+0.062%` | `-0.334 s` | `-0.008467` |
| `trip_wide_mild_eco_balanced_p100` | `+0.723%` | `+0.982%` | `-0.901 s` | `-0.022212` |

This is an important heterogeneity finding. At this bottleneck, mild eco-driving
improves several traffic-quality proxies but does not produce a robust direct
CO2 reduction. The manuscript should use it to avoid a simplistic
"smoother-is-lower-carbon" claim. The stronger statement is that every
micro-region must pass a direct-emissions gate before its physical signal is
allowed to enter the city-level AMF experiment; otherwise the panel would mix
true micro-benefit sites with sites where smoother trajectories are not enough.

### Tier-3a heterogeneity pair

The second Tier-3a candidate, `-4906395#0`, creates the first sharp
high-coverage heterogeneity pair. It uses the same PBF-derived cutout workflow
and the same canonical gate as `463150094`, but the result is the opposite at
full penetration.

For `-4906395#0`, the route-slice sample is small (`16` vehicles), but the
baseline is strongly congested (`31.250 s` waiting and `45.633 s` time loss in
the human smoke). The local window
`-172431877#1 -> -4906395#0 -> -4474789#0` routes all `16/16` vehicles and all
strategy-gate runs have `0` teleports and `0` collisions. The p100 cells are
clean:

| condition | route CO2 vs human | micro-region CO2 vs human | waiting change | time-loss change | high-VSP share change |
|---|---:|---:|---:|---:|---:|
| `trip_wide_mild_eco_weaker_p100` | `-6.533%` | `-6.668%` | `-7.188 s` | `-10.776 s` | `-0.041732` |
| `trip_wide_mild_eco_balanced_p100` | `-5.798%` | `-5.862%` | `-7.000 s` | `-10.898 s` | `-0.051379` |

The p25 cells equip only `1/16` vehicles, so they should be treated as
underpowered low-penetration diagnostics, not as a stable penetration-response
curve. The stronger manuscript finding is the paired contrast:

> Newly generated Open Berlin bottlenecks are not interchangeable. One
> high-priority Tier-3a site is safety-clean but CO2-adverse under mild
> eco-driving, while another congested arterial site shows aligned reductions
> in CO2, waiting, time loss and high-VSP exposure. This supports the paper's
> move from single-bottleneck demonstration to a coverage-weighted citywide
> bottleneck panel.

### Non-monotonic Tier-3a strategy response

The third Tier-3a candidate, `192497995#0`, adds a different kind of evidence.
It is not simply positive or negative. It passes all engineering and safety
gates, but the emissions result depends on penetration and parameter profile.

The local window `439101183 -> 192497995#0 -> 192497995#8` routes `37/37`
vehicles. The smoke uses `24000-68400 s` because some target-window vehicles
depart much earlier than they reach the bottleneck. Human baseline is clean:
`0` teleports/collisions, `11.568 s` waiting, `19.541 s` time loss, and
`120 veh/h` peak outflow.

| condition | route CO2 vs human | micro-region CO2 vs human | outside-slice CO2 vs human | gate |
|---|---:|---:|---:|---|
| `trip_wide_mild_eco_weaker_p025` | `-2.207%` | `-2.425%` | `+0.134%` | partial |
| `trip_wide_mild_eco_weaker_p100` | `-1.831%` | `-2.061%` | `+0.637%` | partial |
| `trip_wide_mild_eco_balanced_p025` | `-2.074%` | `-2.231%` | `-0.396%` | clean |
| `trip_wide_mild_eco_balanced_p100` | `+1.170%` | `+0.922%` | `+3.820%` | adverse |

This candidate sharpens the theory: benefit is not monotonic in penetration or
smoothing intensity. A moderate mixed-fleet condition can pass the strict
fixed-route gate while a full-penetration condition with a different smoothing
profile reverses. That is exactly why the paper should frame preserved benefit
as a boundary condition over micro-region physics, route-slice side effects,
penetration and deployment context, not as a universal property of eco-driving.

### Motorway/free-flow adverse domain

The fourth Tier-3a candidate, `4764111`, adds an important negative domain:
high-speed, weakly congested motorway traffic. The local window
`460608297 -> 4764111 -> 460614422` routes `70/70` vehicles, and the human
smoke is clean with `0` teleports/collisions, `0.000 s` waiting, `7.068 s` time
loss and `240 veh/h` peak outflow. Geometry QA also illustrates why
direction-aware matching matters: the nearest parallel carriageway is `0.000 m`
from the Open Berlin line, but the directionally correct SUMO target is
`4764111`.

The strategy gate is adverse in direct emissions:

| condition | route CO2 vs human | micro-region CO2 vs human | high-VSP share change | gate |
|---|---:|---:|---:|---|
| `trip_wide_mild_eco_weaker_p025` | `+0.235%` | `+0.242%` | `-0.006312` | partial |
| `trip_wide_mild_eco_weaker_p100` | `+0.664%` | `+0.475%` | `-0.032601` | adverse |
| `trip_wide_mild_eco_balanced_p025` | `+0.308%` | `+0.455%` | `-0.007977` | partial |
| `trip_wide_mild_eco_balanced_p100` | `+1.208%` | `+0.973%` | `-0.051419` | adverse |

The result is useful because it decouples smoother-looking trajectories from
direct CO2 benefit. In this motorway/free-flow domain, the control profiles
lower time loss and high-VSP share but still increase measured CO2. This
supports the paper's domain-of-validity argument: eco-driving benefits are not
universal across bottleneck types and baseline traffic states.
