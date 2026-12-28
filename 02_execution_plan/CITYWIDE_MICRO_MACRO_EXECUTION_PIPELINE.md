# Citywide Micro-Macro Execution Pipeline

## 2026-10-04 Current Scientific Specification

The single-bottleneck, citywide census and representative-panel design remains in effect. Current operational details are in `NATURE_SUBJOURNAL_MASTER_EXECUTION_PLAN.md` and `../03_experiment_design/CONFIRMATORY_EXPERIMENT_PROTOCOL.md`; mathematical definitions are in `../07_manuscript_materials/THEORY_OPERATIONAL_DEFINITIONS.md`.

The historical benefit-versus-rebound terms below are conceptual mechanisms, not independently additive measured quantities. Use paired fixed/adaptive demand and policy-only counterfactuals for exact emissions differences. Separate census ranking weights from activity/emissions coverage and retain adverse sites. High coverage is evaluated by the sampled population and predictive uncertainty rather than a universal percentage requirement.

### Current execution order and result structure

```text
Common emissions accounting and human-model bridge
    -> physical and behavioral interventions on development sites
    -> prospective evaluation on independent sites/types
    -> equal-resource deployment and policy decisions
```

The five evidence chains support three result themes: R1 cross-scale strategy evaluation (C1/C3, with C4 explanation); R2 prediction of benefit-preservation domains (C2/C4 with behavioral inputs); R3 deployment value (C5 with C2/C3 constraints). Ranking changes, predictive superiority and targeting advantages are hypotheses, not required outcomes.

T94/T104 and the T105 prototype precede large batches. Census/calibration and controller preparation can proceed alongside method development. T113 defines transfer scope before T97 assigns whole sites/connected corridors to development or independent evaluation. Previously observed responses remain development evidence.

T100 fits development response relationships; T102/T103 identify city-scale rankings and behavioral effects. T106 records predictions before evaluating responses, separating baseline-only transfer from micro-informed prediction using a new site's fixed-demand SUMO response. Adapted exposure and city emissions are never prospective inputs. Independent seeds address simulation variability but do not establish transfer to new sites.

T108 follows prediction assessment: compare uniform and targeted deployment under a common baseline equipment budget, report costs and controlled distance, and use policy-only controls. Target selection cannot use evaluation outcomes. Unsupported prediction domains require direct simulation and a narrower inference. New simulations have not been run as part of this document revision.

## Previous Design Record

Last updated: 2026-06-30

## Purpose

This file is the reset operating manual for the next experiments. It restores
the original large plan in a more executable form:

```text
Open Berlin citywide bottleneck census
    -> tiered selection of SUMO micro-regions
    -> SUMO fixed-route human/control micro simulation
    -> MATSim B1/B2/B3 city feedback
    -> replacement-style hybrid emissions accounting
    -> benefit-preservation boundary and physical forensics
```

The scientific target is not to prove that every eco-driving controller is
beneficial. The target is to identify the physical and behavioral-feedback
conditions under which a microscopic low-carbon benefit is preserved, amplified,
attenuated, or reversed at city scale.

The execution pipeline should therefore be organized around the preservation
inequality:

```text
B_micro + B_outside + G_policy
>
R_queue + R_route + R_exposure
```

where:

- `B_micro` is the SUMO-measured micro-region emissions-intensity benefit.
- `B_outside` is the measured or bounded per-km benefit outside selected SUMO
  replacement masks for equipped vehicles.
- `G_policy` is the deployment support from pricing, parking, access, demand
  management, or explicit generalized-cost guards.
- `R_queue` is the queue, discharge, waiting, low-speed and spillback penalty.
- `R_route` is the route-distance and network-cost redistribution penalty.
- `R_exposure` is the extra treated-region exposure, car-km, car trips, or
  mode-induced demand response.

## Scope Definitions

### Citywide Bottleneck Census

The parent population of bottlenecks must come from Open Berlin MATSim network
and events, not from the existing Berlin-Mitte SUMO cutout. MATSim is the right
tool for this census because it contains the citywide population, routes,
activity locations, link events and full-network exposure.

The census output should be a ranked table of link, corridor, junction, or area
groups with:

- flow and peak-window flow;
- speed, delay, time loss, volume/capacity proxy and queue/spillback proxy;
- car-km and activity-center exposure;
- bottleneck type;
- matchability to an existing SUMO cutout or a generated OSM SUMO cutout;
- exposure weight for panel aggregation.

### SUMO Micro-Region

A micro-region is the local high-resolution replacement unit. It can be a
single bottleneck core, an upstream-core-downstream corridor mask, a signal
approach, a merge/weaving zone, a bridge/narrow passage, or a commercial-center
queue corridor.

SUMO is used because the intervention-induced local delta is not known in
advance. The same route slice must be simulated under human and control
conditions to measure:

- direct CO2 or trajectory emissions proxies;
- high-VSP, speed, acceleration, braking, idling and waiting;
- outflow/discharge, time loss and queue proxy;
- lane-level queue-front and FCD patient-zero diagnostics when available.

### Replacement-Style City Accounting

Final city emissions should use the no-double-counting identity:

```text
E_city =
sum E_SUMO(selected micro-regions, selected time bins)
+
E_MATSim(all links/time bins outside selected micro-regions)
```

MATSim supplies city behavior and outside-region exposure. SUMO replaces the
selected micro-region/time-bin emissions. A micro-region/time-bin must never be
counted twice.

## Tiered Bottleneck Selection

The project should not jump directly from one bottleneck to "all links in the
city." The scientific and engineering route has four tiers.

### Tier 1: Canonical Single-Bottleneck Mechanism Gate

Purpose: prove that the real-road micro mechanism and SUMO-MATSim interface are
executable and interpretable.

Current status:

- The early Berlin-Mitte four-edge cluster was an engineering gate, not the
  final citywide bottleneck set.
- The formal census-first canonical candidate is `60333313` / Molkenmarkt.
- The single-bottleneck program has already shown the key mechanism:
  micro CO2 can improve, but MATSim B3 can still reverse the city signal through
  route-distance, exposure and mode-response channels.

Role in the paper:

- mechanism proof;
- interface proof;
- actual-demand SUMO rerun proof;
- not a citywide deployment proof by itself.

### Tier 2: Representative Weighted Panel

Purpose: test whether the micro signal transfers across bottleneck types and
aggregate it by defensible exposure weights.

Current status:

- V5 panel has 9 Open Berlin candidates, including Berlin-Mitte and generated
  outside-Mitte OSM cutouts.
- The panel provides the first heterogeneous real-road evidence:
  weighted SUMO route CO2 benefit can reverse under MATSim B3.
- Fig. 5 lane/FCD forensics now cover the same 9-candidate V5 scope.

Role in the paper:

- main external-validity bridge;
- bottleneck-type heterogeneity;
- weighted `B_micro`, `R_queue`, `R_route`, `R_exposure` evidence;
- current main Fig. 5/Fig. 6 input.

### Tier 3: High-Coverage Census Panel

Purpose: move beyond 5-10 representative candidates toward a coverage-based
citywide signal without blindly micro-simulating every individual link.

Selection rule:

1. Group the citywide census into corridor, junction, and area bottleneck units.
2. Rank grouped units by exposure weight, not raw link score alone.
3. Select the smallest set of micro-regions that covers a target share of
   weighted bottleneck exposure, for example 60%, 70%, or 80%.
4. Ensure type diversity: signal/intersection, arterial corridor, merge/weaving,
   bridge/narrow passage, commercial/activity center, local/collector corridor.
5. Mark each unit as immediately SUMO-ready, OSM-cutout-ready, or requiring
   additional network engineering.

This is the next citywide expansion after the current V5 panel. It directly
answers the user's concern: a large city has many bottlenecks, so the final
claim should be anchored in a citywide census and a coverage-weighted panel,
not only a hand-picked cluster.

### Tier 4: All-Major-Bottleneck Sensitivity

Purpose: supplementary sensitivity, not the first main-text target.

Run only after Tier 3 if the paper needs a stronger robustness layer:

- include all grouped bottlenecks above a minimum exposure threshold;
- simulate or approximate each as a SUMO micro-region where feasible;
- for missing SUMO coverage, report a transparent extrapolation or omit from
  replacement accounting with a coverage caveat.

The paper should avoid promising "all city bottlenecks are microsimulated" until
the grouped census, cutout coverage and runtime costs are solved.

## Experiment Stages

### Stage A: Census Refinement

Inputs:

- Open Berlin MATSim network;
- Open Berlin events and trips;
- existing census candidate tables;
- Berlin-Mitte SUMO matchability;
- OSM cutout feasibility metadata.

Actions:

1. Cluster high-ranking link candidates into corridor/junction/area units.
2. Compute grouped exposure weights: flow, delay, car-km, peak-window exposure
   and activity-center proximity.
3. Label bottleneck type and SUMO readiness.
4. Export Tier 2, Tier 3 and optional Tier 4 candidate lists.

Deliverables:

- grouped census table;
- high-coverage panel design note;
- SUMO-cutout work queue.

### Stage B: SUMO Micro Simulation Gate

For each selected micro-region:

1. Build or reuse a SUMO cutout.
2. Generate route slices from Open Berlin demand or route templates.
3. Run human baseline.
4. Run the main strategy set:
   - `human_baseline`;
   - `trip_wide_mild_eco`;
   - `local_queue_aware` where the literature-aligned safety gate passes;
   - `hybrid_mild_plus_queue` only after local and route-slice gates pass.
5. Run penetration levels only where they answer the boundary question.
6. Export CO2, VSP, acceleration, waiting, time loss, outflow, edgeData, lane
   and FCD summaries.

Micro gate:

```text
required:
  no uncontrolled collision/teleport penalty
  direct route-slice CO2 near-neutral or negative
  direct micro-region CO2 negative
  discharge/outflow not harmed

diagnostic:
  high-VSP reduction
  idling/waiting shift
  lane/FCD queue-front and patient-zero traces
```

### Stage C: MATSim Feedback

Only the traffic-cost and capacity side of the SUMO delta is fed back to
MATSim. CO2 remains an evaluation and accounting variable.

Feedback signals:

- link/time-window travel-time correction;
- freespeed or capacity correction;
- time-loss or queue generalized-cost correction;
- reset events outside the active time windows.

Behavior variants:

- `B1`: route choice;
- `B2`: route choice plus departure-time choice;
- `B3`: route choice plus departure-time plus mode choice.

The current main city result should use time-windowed/capacity-aware feedback.
Static all-day compression is a diagnostic contrast.

### Stage D: Hybrid Accounting

Use three nested accounting levels.

#### D1: Proxy AMF

Fast diagnostic:

```text
AMF = Delta E_city_proxy / Delta E_SUMO_fixed_route
```

Use for screening and behavior attribution, not as final inventory.

#### D2: Exposure-Scaled Replacement

Replace the MATSim micro-region mask by SUMO per-vehicle or per-traversal
micro-region CO2:

```text
E_hybrid =
E_MATSim_city_proxy
-
E_MATSim(mask)
+
E_SUMO_micro_scaled_to_MATSim_exposure
```

Use this as a no-double-counting accounting gate and signal-sufficiency test.

#### D3: Actual-Demand SUMO Replacement

Manuscript-grade target:

```text
MATSim B3 equilibrium
    -> extract actual exposed vehicles and time windows
    -> regenerate SUMO route slices
    -> rerun human/control micro-region cases
    -> compute direct SUMO total CO2 for actual demand
    -> replace MATSim mask and add outside MATSim emissions
```

This is the strict target for the final high-coverage panel, but it should be
used selectively because it is runtime-expensive.

### Stage E: Preservation-Boundary Decomposition

Every major result should be decomposed into:

```text
Delta E_city =
  - B_micro
  - B_outside
  - G_policy
  + R_queue
  + R_route
  + R_exposure
```

Minimum required outputs:

- SUMO fixed-route micro benefit;
- queue/discharge side effect;
- MATSim route-distance/car-km effect;
- mode or demand exposure effect;
- outside-intensity benefit;
- policy/generalized-cost offset if used;
- AMF and direction label.

This decomposition should become the next manuscript table/figure package.

## Random-Seed Boundary Decision

The existing policy-cost seed panel is sufficient for the main qualitative
claim:

```text
-0.0525 to -0.0575 utility: 2/3 seeds preserved, seed-sensitive transition
-0.0600 utility: 3/3 tested seeds preserved
```

Do not continue seed hunting as the next priority. The result should be reported
as a stochastic transition band, not as an exact deterministic threshold.

Continue seed experiments only if one of these conditions applies:

1. The manuscript needs a precise quantitative policy threshold.
2. A reviewer asks for a wider seed sample.
3. The policy-cost offset is translated into a concrete toll/parking/access
   instrument and needs confidence intervals.

If continued later, use 10 seeds around `-0.055`, `-0.0575`, `-0.060` and
`-0.0625`, and report majority, all-seed and confidence-band boundaries.

## Macro-Figure Validity Rule

The current Fig. 5 temporal package is a SUMO edgeData
production-accumulation proxy, not a calibrated classical full-city MFD.

Allowed wording:

- "production-accumulation proxy";
- "MFD-style forensic proxy";
- "edgeData temporal loop";
- "physical forensics consistent with MFD hysteresis concepts."

Avoid wording until a true MFD is computed:

- "calibrated full-city MFD";
- "network MFD proof";
- "classical MFD hysteresis area" if the axes are not true accumulation and
  production over a well-defined urban region.

The conceptual phase diagrams are still valid if they are labelled as
theory-guided diagrams based on classic traffic-flow concepts: discharge
headway, saturation flow, queue amplification near capacity, hysteresis, and
spillback.

## Next Concrete Experiments

The most scientific next sequence is:

1. Completed: build a V5 preservation-inequality decomposition report and
   figure input. Output:
   `06_figures_and_tables/fig5_preservation_inequality_decomposition/`.
   This directly strengthens the theoretical core without new long runs.
2. Completed: refine the Open Berlin census into grouped corridor/junction/area
   units and design the Tier 3 high-coverage panel. Output:
   `04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/high_coverage_panel_v1/`.
   The current V5/supplement completed groups cover `14.352%` of the grouped
   ranked exposure; 60/70/80% coverage would require `67/95/128` grouped units.
3. Next: design a practical Tier-3a missing-cutout batch from the high-coverage
   queue. Do not attempt all `67` new/mixed cutouts at once.
4. Completed: select the first Tier-3a missing-cutout batch. Output:
   `04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/tier3a_missing_cutout_batch_v1/`.
   The selected links are `463150094`, `-4906395#0`, `192497995#0`,
   `4764111`, and `-679256467`, adding `5.778%` grouped exposure weight.
5. Next: acquire a stable OSM source for these missing groups. Public Overpass
   attempts for `463150094` returned endpoint failures, so the production
   route should use an offline Berlin/Brandenburg PBF or a reliable
   server-side extract rather than repeated public Overpass calls.
6. Completed for first Tier-3a candidate: acquire Geofabrik Berlin PBF, extract
   a `463150094` bbox, generate an OSM-derived SUMO cutout, pass geometry QA,
   route `71/71` local-window vehicles, and pass human-baseline SUMO smoke with
   `0` teleports/collisions.
7. Completed: run the canonical fixed-route strategy gate for `463150094`.
   It is a clean safety/engineering pass but an adverse/heterogeneous emissions
   case: route CO2 rises for all mild-eco cells, while only weaker p25 gives a
   tiny micro-region reduction. This candidate should not be treated as a
   positive micro-benefit sample.
8. Next: repeat the PBF extraction and smoke gate for the remaining Tier-3a batch
   members.
   Update: `-4906395#0` has also passed cutout/smoke and its p100 strategy
   gate. It is a positive Tier-3a candidate (`weaker_p100` route/micro CO2
   `-6.533%/-6.668%`) with a small-sample caveat (`16` route-slice vehicles).
   The next batch member is `192497995#0`.
   Update: `192497995#0` has passed cutout/smoke and strategy gate. It is
   conditional/non-monotonic: `balanced_p025` is clean, `weaker_p025/p100` are
   partial, and `balanced_p100` is adverse. The next batch member is `4764111`.
   Update: `4764111` has passed cutout/smoke and strategy gate. It is a clean
   adverse motorway/free-flow sample: all mild-eco cells increase route and
   micro CO2 despite lower time loss/high-VSP and preserved outflow. The final
   batch member is `-679256467`.
9. Run a new panel-level B3 only after the high-coverage panel changes enough
   that the current V5 result is no longer representative.
10. Add B1/B2 attribution selectively, only for the final panel or a surprising
   sign change.

This sequence is better than continuing small policy-offset seed sweeps because
it advances the paper from "a boundary exists" to "which physical and exposure
terms create the boundary."

## Use Of Previous Experiments

The previous experiment results remain active evidence, but they now have
clearer roles:

- synthetic-grid experiments define the cross-scale amplification mechanism and
  seed-sensitive transition-band language;
- the canonical single-bottleneck bridge proves that the SUMO/MATSim interface
  and replacement-style accounting can be executed on a real road slice;
- the V5 multi-bottleneck panel supplies the current calibrated preservation
  inequality, physical-forensics evidence and bottleneck-type heterogeneity;
- the new high-coverage census and Tier-3a batch decide where the external
  validity evidence must expand next.

The manuscript should therefore avoid discarding earlier results, but it should
also avoid claiming that V5 already represents high-coverage citywide
deployment. V5 is the mechanism and representative-panel baseline; Tier-3a and
later high-coverage batches are the route toward citywide external validity.
