# Evidence available for the Results section

## Scientific organization

The central research question is whether local emissions improvements, spare traffic capacity and travel adaptation can explain and predict the urban value of eco-driving, and whether this understanding improves deployment decisions.

Three results themes structure the analysis: cross-scale strategy evaluation; prediction of benefit-preservation domains; and the value of spatially and temporally matched deployment. Coupling comparisons and behavioral interventions support the first theme. Physical interventions and independent prediction support the second. Equal-resource deployment comparisons and policy-only controls support the third.

These themes organize the available evidence and the forthcoming analysis. The completed evidence below concerns exploratory responses; independent predictive performance, strategy-ranking reversals and deployment advantages have not yet been established.

## Local emissions and urban response

Across the nine-site exploratory panel, the historical weighted change in fixed-route SUMO CO2 was -0.686596% for the simulated route slices and -1.324006% within the selected microscopic regions. These are weighted local percentage effects, not changes in total urban emissions.

The corresponding MATSim experiments reported urban tailpipe-proxy changes of -0.143970%, -0.013446% and +0.158806% under progressively expanded innovation-strategy configurations. The restricted configurations disabled new mode or time alternatives but retained existing selectable plans. Inspection of the initial population found 1,756 travelers with both car-containing and non-car alternatives and 10,402 with different main-activity end times. Thus, the historical restricted configurations do not isolate pure route or departure-time effects. Their response motivates a matched behavioral-intervention analysis rather than identifying a mode-specific cause of the sign reversal. Local and urban percentages have different denominators; their differences do not quantify additive emissions contributions.

A confirmatory comparison will estimate absolute emissions under paired fixed and adaptive travel plans, using a common regional accounting method. All behavioral combinations will start from the same selected neutral plans, with human/control contrasts for each permitted choice set. Planned main modes, activity-time constraints and unchanged-mode paths will be compared to establish that the intended restrictions hold. Path generation required by a new mode will be distinguished from independent within-mode route reconsideration.

## Physical responses

Network inspection found that the identically labelled 60333313 segment spans 0.20 m in SUMO and 162.37 m in MATSim, with different lane counts and junction aggregation. Thus, shared identifiers do not establish a common physical measurement boundary. Corridor paths and intersection movements must be aligned before transferring local service changes or comparing emissions within that boundary.

A continuous corridor comparison matched two complete through trips. Their travel times were 443 and 241 s in the sampled MATSim baseline, compared with 72 and 90 s in SUMO without the complete background demand. The difference indicates that geometric correspondence alone does not establish equivalent traffic conditions. Population and capacity scaling, boundary arrivals and intersection traffic must be aligned before the contrast can support a physical interpretation.

The MATSim links encode a free-flow reference of 110.879 s. Driver-specific references inferred from SUMO duration minus time loss were 50.568 and 51.422 s. These diagnostics also expose differences in speed encoding and intersection representation. Travel time above either reference combines several processes and does not independently identify a queueing contribution.

The upstream signal comprises 18 lane-level movements from four approaches. Within a 150 m search neighbourhood, historical events identified 20 car, seven truck and one freight vehicle identities during the selected hour; only two car identities were represented in the through-trip comparison. This identifies background and turning movements requiring reconstruction, rather than measuring complete traffic coverage.

Lane and trajectory analysis identified queue-front signals in four of nine sites. The historical weighted high-VSP change was -8.459 percentage points, accompanied by a +0.081 percentage-point change in idle/low-speed activity. These observations demonstrate coexistence of different trajectory responses. They do not independently establish a loss of saturated discharge or show that queues caused the urban emissions response.

The physical analysis will compare stable discharge headways, effective green use, downstream blocking and queue propagation under matched demand. Controlled perturbations will test whether capacity loss relative to baseline spare capacity predicts the growth and recovery of queues at held-out bottlenecks.

Passive instrumentation of one fixed human route slice recorded 984 front crossings across four straight-through lanes, without changing any completed trip or its accumulated CO2. The largest stopped queues at green onset were two, five, five and four vehicles on the respective approach lanes. After excluding the first four initially stopped vehicles and screening downstream reception, only one initial-cohort headway remained, at 2.196 s. Delivered flow in this sparse sample therefore does not identify saturated capacity.

Controlled loading extended the observed upstream storage and completed 1,200 trips in each of two driver-seed realizations, under fixed lanes, a common signal sequence and an unobstructed downstream exit. Across lanes and realizations, equal-episode mean headways were 2.039-2.093 s after excluding four initial-cohort passages and 1.854-1.958 s after excluding eight. The difference persisted when the same long-queue episodes were compared. Thus, selecting a startup exclusion alone did not establish a stable saturation headway; the subsequent service analysis must identify the stable portion of the discharge sequence. These measurements establish service-estimation conditions, separately from reconstruction of real background traffic.

Extending red intervals for queue accumulation and protected-green intervals for discharge observation produced initially stopped queues of up to 28 vehicles per lane. Both driver-seed realizations completed all 1,600 requested trips without collisions or teleports. Within the same long-queue episodes, equal-episode mean headways were 1.804-1.874 s after excluding 12 initial-cohort passages and 1.811-1.903 s after excluding 20. The largest within-lane, within-realization difference between these exclusions was 1.55%. This reduced sensitivity identifies a candidate late-discharge observation range for subsequent measurement. The controlled signal and open downstream boundary do not establish calibrated urban capacity.

## Acceleration limits, startup and source waiting

A controlled three-realization experiment compared an acceleration limit of 1.30 m/s² with human driving at 1.50 m/s². A third condition restored the human acceleration limit within 90 m of the stop line during the current protected-green state, while retaining the lower limit elsewhere. Vehicle properties, requested arrivals, lanes, signal sequence and downstream boundary were common. All nine simulations completed 1,600 trips without collisions or teleports.

Across matched green episodes, acceleration limitation shortened late-discharge headways by 0.006-0.017 s but increased startup excess by 0.659-1.062 s. Actual front passages during green decreased by 0.208-0.438 vehicles per lane-episode. Local acceleration restoration reduced startup excess relative to human driving by 0.180-0.546 s and improved delivered service relative to the unprotected acceleration-limited condition. Nevertheless, it did not fully restore the human green-episode passage count. Thus, the effect of smoothing on bottleneck service cannot be inferred from late headway alone.

The actual elapsed time to the 12th initial-cohort passage increased by 0.585-0.860 s under acceleration limitation. With local restoration, its paired changes were -0.150, +0.081 and -0.080 s. Because startup excess subtracts a condition-specific late-headway reference, its reduction does not imply earlier completion of the initial prefix in every realization. Both measures are reported together.

Simulated route CO2 decreased by 2.933-6.274 kg under acceleration limitation and by 7.196-9.507 kg with local protection. However, mean requested-to-arrival time increased by 12.429-14.874 s and 6.831-10.753 s, respectively. The on-network emissions gains therefore coincided with additional waiting before insertion, outside the modeled engine trajectories. A boundary sensitivity using the same model's stationary rate placed the emitting-time fraction required to offset these gains at 5.6-9.6% and 18.5-22.0%, respectively. These fractions characterize sensitivity to source-waiting assumptions; they are neither observed upstream emissions nor deployment thresholds.

## Paired fixed-route emissions comparison

In two paired simulations of the existing corridor route slice, each condition completed all 1,029 trips without collisions or teleports. Under the common gasoline passenger-car emission class, mild driving reduced whole-route CO2 by 12.084877 and 13.463576 kg, corresponding to 0.681725% and 0.763268% of the human-driving totals. Within the defined microscopic region, the paired changes were +6.516988 and -5.212617 kg. Thus, consistent whole-route improvements did not imply a consistent local improvement in this comparison.

Spatially partitioned emissions were reconciled with accumulated trip emissions after accounting for insertion and arrival time-step conventions. Every completed trip agreed within the propagated recording precision. This comparison concerns the fixed route slice and informs accounting and variance assessment; it does not estimate the urban effect or establish a population-level reduction.

## Sensitivity to trajectory aggregation

A same-model approximation replacing each completed trip by constant mean speed and zero acceleration underestimated total emissions by 15.53-16.65% in the four simulations. It estimated paired reductions of 28.162019 and 28.560077 kg, compared with the trajectory-based reductions of 12.084877 and 13.463576 kg. The corresponding relative reductions were 1.882946% and 1.916822%, rather than 0.681725% and 0.763268%. Thus, emission-estimation errors did not cancel in the paired strategy contrast.

The discrepancy reflects omitted stopping and speed dynamics under the specified gasoline passenger-car model. This trip-level comparison does not evaluate every macroscopic emissions model or separately attribute the discrepancy to acceleration and idling. It motivates evaluating state-dependent emissions aggregation before interpreting urban adaptation effects.

An ordered information decomposition retained low-speed duration, then the complete speed distribution, and finally the observed acceleration states. In the two strategy contrasts, the acceleration-associated model increment changed by +18.442 and +17.494 kg. Partitioning that increment by the observed acceleration state yielded changes of -48.676/-49.046 kg during acceleration, +66.952/+66.257 kg during deceleration, and +0.167/+0.283 kg during near-constant speed. Hence the positive combined increment does not imply more intensive acceleration under mild driving: it also contains a weakened negative increment during deceleration relative to the zero-acceleration reference. Together with the speed-distribution and low-speed terms, these signed changes reproduce the 16.077/15.097 kg error in the mean-speed strategy contrast. They characterize information omitted from the emissions calculation, not separate causal sources of actual emissions.

The mutually exclusive partition of simulated trajectory emissions changed by -120.763/-121.461 kg in accelerating states, +27.502/+26.011 kg in decelerating states and +81.176/+81.986 kg in near-constant-speed states. These changes sum to the modest whole-route reductions. The state durations and memberships differ between strategies, and near-constant speed includes stopped operation. This descriptive redistribution therefore does not independently attribute the offsets to idling, braking or a single control action.

## Outside-region emissions

The current summary reports a +3.331814% weighted CO2 change on the portions of the fixed SUMO route slices outside the selected microscopic regions. This is an adverse local result. Transferring it to urban emission intensity requires verifying the corresponding distance denominator and matching vehicle classes and traffic states.

The historical accounting calculation estimated a 0.163555% outside benefit requirement under its proxy assumptions. This is a break-even requirement, not an observed reduction and not evidence that such a reduction is achievable. Measured outside effects, comparable literature ranges and required reductions answer different questions.

## Policy-cost sensitivity

In the historical three-seed sweep, offsets from -0.0525 through -0.0575 yielded a negative city-proxy difference in two of three seeds. At -0.0600, all three tested seeds yielded a negative difference. The mean response was non-monotonic across tested offsets.

These results locate a candidate region for independent confirmation in utility space. They neither establish a deterministic policy threshold nor identify a monetary charge. The policy experiments will include human driving with the same policy, allowing the incremental contribution of eco-driving to be distinguished from the policy-only effect.

## Spatial heterogeneity

The completed extension sites include positive, conditional and adverse emissions responses. These results justify retaining heterogeneous bottleneck types and equipment shares in the confirmatory sample. Site selection will use the citywide bottleneck census before treatment effects are evaluated.

The previously reported 14.352% coverage describes a composite ranking weight within the screened candidate frame. Actual vehicle-kilometre and baseline-emissions coverage will be calculated separately for the urban inference.

## Limitations

The current urban effects are model-based proxies rather than a completed regional replacement inventory. The microscopic and urban outcomes do not yet share a common emissions denominator. The historical innovation-only restrictions do not isolate pure behavioral channels. Existing weighted temporal plots combine local simulations rather than observing a single connected urban reservoir. Three random seeds characterize only the tested variation; the remaining citywide confirmation requires calibrated demand, paired emissions accounting and independent replication.

Inspection also found differences between the mode-utility constants of the project baseline and the public calibrated reference, despite identical initial aggregate mode shares. Re-adaptation of inherited plans under a different preference specification can affect the neutral urban response. Formal urban inference therefore requires matching the behavioral specification to the calibration source, or recalibrating the adopted specification against observations. The parameter comparison alone does not establish how much of the observed drift it explains.

An event-level audit identified public-transport services within the original network-mode-car activity summary. Of 12 unclosed episodes, 10 belonged to bus or rail services and two to commercial road cars. Consequently, the original distance and duration summaries cannot establish road-car convergence. Subsequent activity estimation distinguishes vehicle identities and service categories, while retaining transit operations separately for transport-system accounting.

The acceleration intervention uses a controlled signal sequence, fixed lanes, an open downstream exit and one gasoline passenger-car emission class. It identifies a local service mechanism rather than the effect of a complete literature algorithm or calibrated urban deployment. The stationary emission rate used in source-waiting sensitivity is model-specific; actual upstream traffic and engine operation remain to be reconstructed.

## Source material

- `06_figures_and_tables/fig5_physical_forensics/fig5_b123_behavior_attribution_input.csv`.
- `06_figures_and_tables/fig5_physical_forensics/fig5_outside_intensity_boundary_input.csv`.
- `06_figures_and_tables/fig5_v5_full_panel_lane_fcd_forensics/fig5_v5_lane_fcd_forensics_summary.csv`.
- `06_figures_and_tables/fig6_real_road_policy_cost_boundary/policy_cost_seed_sweep_offset_summary.csv`.
- `05_experiment_runs/phase7_accounting_interface_60333313_20261004/boundary_reconciliation/reconciled_paired_differences.csv`.
- `05_experiment_runs/phase7_accounting_interface_60333313_20261004/mean_speed_coarsening/paired_mean_speed_comparison.csv`.
- `05_experiment_runs/phase7_accounting_interface_60333313_20261004/kinematic_coarsening/paired_kinematic_coarsening.csv`.
- `05_experiment_runs/phase7_accounting_interface_60333313_20261004/kinematic_coarsening/acceleration_states/paired_acceleration_state_increments.csv`.
- `06_figures_and_tables/accounting_interface_20261004/queued_service/matched_episode_sensitivity.csv`.
- `06_figures_and_tables/accounting_interface_20261004/dense_queued_service/matched_episode_sensitivity.csv`.
- `05_experiment_runs/phase7_accounting_interface_60333313_20261004/controlled_acceleration_intervention_summary/paired_seed_effects.csv`.
- `05_experiment_runs/phase7_accounting_interface_60333313_20261004/controlled_acceleration_intervention_summary/source_backlog_definition.json`.
- `06_figures_and_tables/accounting_interface_20261004/controlled_acceleration_mechanism/figure_sources.json`.
- `05_experiment_runs/phase7_accounting_interface_60333313_20261004/background_activity_inventory/background_activity_inventory.json`.
- `05_experiment_runs/phase7_neutral_baseline_convergence_20261004/input_plan_choice_audit.json`.

