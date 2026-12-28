# Hybrid City Deployment Experiment Flow

Status: canonical workflow added after the mixed-fleet penetration and outside-intensity-benefit design discussion.

This document is the operating manual for the next real-road MATSim-SUMO experiments. It supersedes any shortcut that treats a hybrid deployment as a citywide free emissions discount. The workflow keeps three objects separate:

- the SUMO micro-region intervention signal;
- the MATSim city-behavior response;
- the emissions accounting layer.

## 1. Core Research Question

The next experiments should answer:

```text
Under what combinations of microscopic benefit, outside-route intensity benefit,
penetration, bottleneck coverage, route/cost side effects and demand-management
constraints is a microscopic eco-driving benefit preserved at city scale?
```

The target is a boundary surface, not a single positive run.

After the V18 theory absorption, this workflow should be read as the executable version of the benefit-preservation inequality:

```text
B_micro + B_outside + G_policy
>
R_queue + R_route + R_exposure
```

SUMO estimates `B_micro` and the traffic-flow part of `R_queue`. MATSim estimates `R_route` and `R_exposure` through route, departure-time and mode-choice adaptation. The outside-region accounting estimates `B_outside`. Policy-cost, parking/access and demand-management scenarios estimate `G_policy`. This division is important: the workflow is not a free emissions-discount mechanism; it is a way to measure whether the left-hand side can dominate the right-hand side under realistic deployment conditions.

## 2. Definitions

### Micro-Region

The SUMO micro-region is the selected bottleneck, signal, queue or corridor window where SUMO supplies the high-resolution trajectory and direct emissions calculation. In the current Open Berlin bridge, this is the `60333313` / Molkenmarkt corridor mask and its mapped SUMO route-gated edges.

### Outside Region

The outside region is every MATSim car exposure outside the selected SUMO replacement mask and time bins. It is not the same as the `other_route_slice` diagnostic in SUMO:

```text
SUMO non-micro route-slice:
  fixed SUMO route-slice vehicles on route segments outside the treated micro-region;
  used as a controller side-effect diagnostic.

MATSim outside region:
  citywide links/time bins outside the SUMO replacement masks;
  used in final hybrid city emissions accounting.
```

### Penetration

`penetration` is the share of vehicles or persons assigned to the eco-equipped fleet. It is a vehicle-level state, not merely a scalar emissions discount.

```text
vehicle/person id -> eco_equipped = true or false
```

The same equipment state must be used consistently:

```text
eco-equipped vehicle:
  inside SUMO micro-region -> eco / queue-aware / hybrid controller
  outside MATSim region -> outside-region emissions intensity correction

non-equipped vehicle:
  inside SUMO micro-region -> human driving
  outside MATSim region -> no emissions-intensity correction
```

If one-to-one vehicle IDs cannot be mapped between MATSim and SUMO for a given experiment, use the same seed and stratified assignment by OD class, vehicle class, departure window or route template. The design must report this as a same-distribution assignment rather than a strict same-vehicle assignment.

### Outside Intensity Benefit

`r_outside` is the per-kilometre emissions-intensity reduction for eco-equipped vehicles outside the SUMO micro-region:

```text
r_outside =
1 - (CO2/km)_eco_outside / (CO2/km)_human_outside
```

It should not be chosen arbitrarily. It must be constrained by three sources:

1. SUMO full-route or non-micro route-slice evidence:

```text
r_outside_observed =
1 - (CO2/km)_eco_non_micro_route_slice /
    (CO2/km)_human_non_micro_route_slice
```

2. literature-reported eco-driving, SPaT, queue-aware, ACC/CACC or connected-control fuel/CO2 ranges;
3. break-even inversion from the current MATSim rebound:

```text
r_outside_required =
minimum outside intensity benefit needed to make Delta E_city < 0
given the observed MATSim outside rebound, penetration and coverage.
```

The manuscript should compare:

```text
r_outside_observed
vs
r_outside_literature_range
vs
r_outside_required
```

Detailed method note for manuscript writing:

- `07_manuscript_materials/OUTSIDE_INTENSITY_BENEFIT_METHOD_NOTE.md`

Operationally, the three constraints enter the workflow as follows:

```text
1. SUMO observed evidence:
   estimate r_outside_observed from fixed-route SUMO non-micro route-slice
   CO2/km or full-route CO2/km.

2. Literature plausibility:
   check whether the observed or required value sits inside conservative
   eco-driving / SPaT / queue-aware / ACC-CACC CO2 benefit ranges.

3. Break-even inversion:
   compute r_outside_required from the MATSim B3 city rebound and corrected
   outside exposure. This is the minimum benefit needed for Delta E_city < 0.
```

Current five-candidate Open Berlin panel example:

```text
Stage 2A B3 city delta                    = +0.112405%
required r_outside                        = +0.115810%
observed weighted r_outside               = +0.424788%
candidate-mean r_outside                  = +0.197919%
observed Stage 2B accounting city delta   = -0.299894%
```

This should be described as conditional accounting preservation. It is not a universal deployment proof, because the outside benefit is heterogeneous across bottleneck candidates and still needs broader cutout coverage plus behavior-coupled side-effect checks.

## 3. Accounting Identities

The final city accounting target is:

```text
E_city =
E_SUMO_micro_regions
+
E_MATSim_outside_regions
```

For mixed-fleet deployment:

```text
E_SUMO_micro_mixed(p) =
sum(equipped vehicles inside micro-region under eco/hybrid control)
+
sum(non-equipped vehicles inside micro-region under human driving)
```

and:

```text
E_MATSim_outside_adjusted(p) =
sum(outside non-equipped exposure * EF_base)
+
sum(outside equipped exposure * EF_base * (1 - r_outside))
+
waiting/excess terms if the proxy model includes them
```

The aggregate approximation is allowed only as a boundary gate:

```text
E_MATSim_outside_adjusted =
E_MATSim_outside_base
-
penetration * r_outside * E_MATSim_outside_eligible
```

It must not be described as a final inventory if it is not vehicle/link/time-bin specific.

## 4. Stage 1: SUMO-Only Hybrid Strategy Gate

Goal: test whether each strategy is clean under fixed vehicles, fixed routes, fixed time window and fixed SUMO route slice before it is propagated through MATSim.

Canonical strategy taxonomy:

| Strategy | Outside the micro-region | Bottleneck / signal / queue region | Purpose |
|---|---|---|---|
| `human_baseline` | human | human | baseline |
| `trip_wide_mild_eco` | mild eco | mild eco | test whether whole-trip mild eco-driving works by itself |
| `local_spat_aware` | human | SPaT-aware | local signal-aware eco-approach |
| `local_queue_aware` | human | queue/discharge-aware | local queue/discharge protection |
| `local_acc_cacc` | human | ACC/CACC | connected/adaptive car-following exploration |
| `hybrid_mild_plus_spat` | mild eco | SPaT-aware override | hybrid strategy control case |
| `hybrid_mild_plus_queue` | mild eco | queue/discharge-aware override | primary constructive candidate |
| `hybrid_mild_plus_acc_cacc` | mild eco | ACC/CACC override | retain only after safety gate |

The main-text spine should prioritize the smallest strategy set that can answer the mechanism question. At the current gate status, this means:

```text
primary:
  human_baseline
  trip_wide_mild_eco
  local_queue_aware
  hybrid_mild_plus_queue

secondary / diagnostic:
  local_spat_aware
  hybrid_mild_plus_spat

safety-gated / supplementary:
  local_acc_cacc
  hybrid_mild_plus_acc_cacc
```

SPaT-aware and ACC/CACC remain in the taxonomy because they are important literature-aligned strategy classes. They should not become positive MATSim AMF inputs until they pass the same mixed-fleet SUMO safety, direct-CO2, route-slice and discharge gates as the queue-aware and mild-eco candidates.

Initial executable strategy set:

```text
human
trip_wide_mild_eco_weaker
trip_wide_mild_eco_balanced
local_spat_aware
local_queue_aware_p025
local_queue_aware_p100
local_acc_cacc
hybrid_weaker_plus_spat
hybrid_weaker_plus_queue_aware
hybrid_balanced_plus_queue_aware
hybrid_weaker_plus_acc_cacc
```

The first runtime batch may omit `local_acc_cacc` and `hybrid_weaker_plus_acc_cacc` if the current ACC/CACC safety gate remains failed. If omitted, mark them as safety-gated rather than absent from the design.

Strategy meanings:

```text
trip_wide_mild_eco:
  mild eco-driving across the full route, including bottleneck areas.

local_queue_aware:
  human outside the controlled micro-region/upstream window;
  queue-aware/discharge-aware control inside the micro-region/upstream window.

hybrid:
  mild eco outside the micro-region;
  queue-aware/SPaT-aware/ACC-CACC local override inside the bottleneck/signal/queue window.
```

Run penetration as mixed fleet:

```text
p = 0.25, 0.50, 0.75, 1.00
```

For each cell, report:

```text
safety:
  collisions, teleports, emergency artifacts, completion rate

micro-region emissions:
  total CO2, CO2/veh, CO2/km, VSP/high-VSP, idling, waiting

non-micro route-slice emissions:
  total CO2, CO2/km, top positive edges/time bins

full route-slice emissions:
  total CO2, CO2/km, route-slice neutrality

bottleneck physics:
  outflow/discharge, time loss, queue proxy, speed, acceleration
```

Stage-1 gates:

```text
strict-pass:
  no extra safety artifacts
  micro-region CO2 <= human
  full route-slice CO2 <= human
  no material discharge/outflow loss

partial-pass:
  no extra safety artifacts
  micro-region CO2 <= human
  full route-slice CO2 > human
  clear route-side-effect diagnosis

fail:
  safety artifacts, no local CO2 benefit, or material discharge loss
```

Only strict-pass strategies become positive city-scale AMF inputs. Partial-pass strategies can be used as mechanism diagnostics but must be labelled as local-benefit / route-side-effect boundary cases.

### Stage-1 v1 result: compact mixed-fleet gate

The first executable mixed-fleet gate has now been run:

```text
script:
  scripts/real_road_mapping/run_real_road_hybrid_strategy_gate.py

outputs:
  05_experiment_runs/phase3_real_road_hybrid_strategy_gate_v1/

fixed route slice:
  1029 vehicles
  54000-61200 s
  60333313 / Molkenmarkt corridor

penetration cells:
  p = 0.25 and p = 1.00

stable equipped-fleet assignment:
  hybrid_strategy_gate_v1_equipped_fleet
```

The v1 gate intentionally used a compact strategy subset:

```text
human_baseline
trip_wide_mild_eco_weaker
trip_wide_mild_eco_balanced
local_queue_aware
hybrid_weaker_plus_queue_aware
hybrid_balanced_plus_queue_aware
```

The headline result is that the whole-trip mild eco profiles pass the fixed-route SUMO CO2 gate more cleanly than the local/hybrid queue-aware controller on this route slice:

| Condition | p | route CO2 vs human | micro CO2 vs human | outside-slice CO2 vs human | outflow vs human | relative gate |
|---|---:|---:|---:|---:|---:|---|
| `trip_wide_mild_eco_weaker` | 0.25 | `-0.280%` | `-3.447%` | `+0.007%` | `+180 veh/h` | clean fixed-route candidate |
| `trip_wide_mild_eco_weaker` | 1.00 | `-0.737%` | `-4.733%` | `-0.375%` | `+0 veh/h` | clean fixed-route candidate |
| `trip_wide_mild_eco_balanced` | 0.25 | `+0.131%` | `-0.392%` | `+0.179%` | `+60 veh/h` | partial signal |
| `trip_wide_mild_eco_balanced` | 1.00 | `-0.267%` | `-4.062%` | `+0.077%` | `+360 veh/h` | clean fixed-route candidate |
| `local_queue_aware` | 0.25 | `+0.490%` | `+0.437%` | `+0.495%` | `+480 veh/h` | not reduced |
| `local_queue_aware` | 1.00 | `+1.438%` | `-0.943%` | `+1.653%` | `+120 veh/h` | safety failed relative to human |
| `hybrid_weaker_plus_queue_aware` | 0.25 | `+1.052%` | `+2.216%` | `+0.946%` | `-120 veh/h` | not reduced |
| `hybrid_weaker_plus_queue_aware` | 1.00 | `+0.429%` | `-4.261%` | `+0.853%` | `+240 veh/h` | safety failed relative to human |
| `hybrid_balanced_plus_queue_aware` | 0.25 | `-0.064%` | `+0.886%` | `-0.150%` | `+240 veh/h` | partial signal |
| `hybrid_balanced_plus_queue_aware` | 1.00 | `+1.512%` | `-2.247%` | `+1.853%` | `-180 veh/h` | safety failed relative to human |

Interpretation:

```text
1. Whole-trip mild eco can produce a clean fixed-route direct-CO2 signal in the real-road slice.
2. Local queue-aware control is still useful as a discharge/side-effect diagnostic, but it is not yet a positive AMF input.
3. Hybrid queue-aware control is not automatically better than trip-wide mild eco. Adding a local queue override can introduce outside-slice penalties, discharge loss, or safety artifacts.
4. The Stage-2 MATSim line should therefore branch:
   - Stage 2A micro-only injection can use strict-pass mild-eco traffic/cost signals.
   - Stage 2B full-hybrid accounting should first use the mild-eco outside-intensity evidence and treat queue-aware hybrid as a diagnostic until it passes a stricter gate.
```

In this v1 gate, `outside-slice CO2` is computed as route-slice CO2 minus micro-region CO2. It is a fixed-route SUMO diagnostic for route-side effects, not yet the final MATSim outside-region inventory. The manuscript-grade `r_outside` should still be converted to a CO2/km-style intensity measure using FCD/route exposure or a direct non-micro distance table before it is used as a final Stage-2B accounting parameter.

## 5. Stage 2A: MATSim Micro-Only Injection

Goal: test whether a micro-region traffic-cost/capacity signal is preserved, weakened or reversed by city behavior.

This stage uses only the SUMO micro-region traffic-cost signal:

```text
SUMO discharge / speed / time loss / queue / capacity signal
-> MATSim time-windowed link-cost or capacity correction
-> B1/B2/B3 behavior response
```

It does not add `r_outside`.

Behavior ladder:

```text
B1 = route choice
B2 = route choice + departure-time choice
B3 = route choice + departure-time choice + mode choice
```

Accounting:

```text
E_city =
E_SUMO_micro_mixed(p)
+
E_MATSim_outside_unadjusted
```

Stage 2A answers:

```text
Does the local micro-region benefit survive city behavioral feedback if the
outside-region mild-eco benefit is not credited?
```

A reversal here is not a failure. It is the baseline evidence for non-linear micro-to-city scaling.

## 6. Stage 2B-1: Full Hybrid Accounting Boundary

Goal: retain the hybrid strategy's outside-region mild eco effect in emissions accounting without yet changing MATSim behavior costs.

Use the MATSim B3 exposure from Stage 2A or the corresponding behavior run, then compute:

```text
E_city =
E_SUMO_micro_mixed(p)
+
E_MATSim_outside_adjusted(p, r_outside)
```

Scan:

```text
r_outside = 0%, 1%, 2%, 3%, 5%, 8%, 10%
penetration = 25%, 50%, 75%, 100%
```

Use three interpretations:

```text
observed:
  r_outside from SUMO non-micro route-slice or full-route CO2/km.

literature-bounded:
  r_outside range from published eco-driving / connected-control evidence.

required:
  break-even r_outside required to make Delta E_city < 0.
```

Stage 2B-1 is an accounting boundary, not a final real-world deployment. It answers:

```text
How large must outside-region per-km eco-driving benefit be, at each
penetration level, to offset the current MATSim rebound?
```

## 7. Stage 2B-2: Full Hybrid Behavior-Coupled Deployment

Goal: represent the fact that a full hybrid strategy can change both emissions intensity and traffic cost.

Separate two effects:

```text
emissions-intensity effect:
  equipped vehicles emit less per km outside the micro-region.

traffic-cost/capacity effect:
  the mixed fleet changes speed, discharge, time loss or queue;
  all travelers may respond to the resulting link/time-window cost.
```

The behavior input to MATSim remains traffic cost/capacity, not CO2:

```text
SUMO mixed-fleet cost/capacity delta
-> MATSim link/time-window correction
-> B1/B2/B3 re-equilibrium
```

Then accounting uses:

```text
E_city =
E_SUMO_micro_mixed(p, actual exposed demand)
+
E_MATSim_outside_adjusted(p, r_outside)
```

Run three deployment interpretations:

```text
intensity-only:
  outside emissions intensity changes; behavior cost unchanged.

cost-neutral:
  outside intensity changes; generalized cost is constrained not to attract extra car exposure.

observed-cost:
  SUMO-observed speed/time-loss/discharge changes are fed to MATSim.
```

Stage 2B-2 answers:

```text
If the full hybrid strategy changes both emissions intensity and travel cost,
does the city equilibrium preserve, attenuate or reverse the microscopic benefit?
```

## 8. Stage 3: Demand and Route/Cost Guard Boundary

Only run this after Stage 2B-2 shows reversal or near-break-even sensitivity. The guard experiment is not a device for forcing a positive result; it identifies the minimum deployment envelope needed to avoid reversal.

Guard axes:

```text
route_guard:
  limits extra car-km, route redistribution, cut-through and network side effects.

demand_guard:
  limits induced non-car-to-car shifts or additional car demand.

cost_neutrality:
  prevents the eco-driving deployment from lowering car generalized cost enough
  to attract extra exposure that erases the emissions benefit.
```

Outputs:

```text
minimum route_guard
minimum demand_guard
minimum combined guard
seed stability: mean, majority-seed, all-seed boundary
```

Policy interpretation should be effects-based:

```text
The guard parameters quantify how much route/cost or demand-side rebound must be
suppressed. They are not one-to-one policy levers. Concrete instruments such as
parking management, congestion pricing, access control, route guidance, transit
improvements or mobility credits must be calibrated to these model effects.
```

## 9. Stage 4: Multi-Bottleneck Coverage Panel

The single `60333313` case is a mechanism gate, not a city deployment. City-level preserved benefit requires coverage tests.

Use the Open Berlin bottleneck census as the parent population:

```text
Open Berlin events/network
-> ranked bottleneck census
-> corridor/junction/area grouping
-> representative panel of 5-10 bottlenecks
```

Panel should cover:

```text
signalized intersections
arterial bottlenecks
merge/weaving sections
bridge/narrow-passage constraints
commercial/activity-center corridors
```

Aggregate by:

```text
flow
delay/time loss
car-km exposure
activity-center exposure
bottleneck type weights
```

Coverage scan:

```text
coverage = 1, 3, 5, 10, weighted panel
penetration = 25%, 50%, 75%, 100%
r_outside = observed / literature-bounded / required
guard = none / route / demand / combined
```

## 10. Stage 5: Final Emissions Inventory Upgrade

The current MATSim city emissions signal is a transparent proxy. It is appropriate for mechanism and boundary development because it decomposes car-km, waiting and excess-time effects.

The final inventory target should be:

```text
E_city =
E_SUMO_direct_CO2_micro_regions
+
E_MATSim_emissions_contrib_outside_regions
```

Use formal MATSim emissions contrib or another calibrated outside-region inventory only after the mechanism and boundary workflow is stable. This prevents HBEFA licensing/configuration work from blocking the causal design, while still preserving a path to manuscript-grade emissions accounting.

## 11. Immediate Next Execution Order

The next concrete steps should be:

```text
1. Implement SUMO-only hybrid strategy gate v1 with mixed-fleet penetration. [complete]
2. Estimate r_micro and r_outside_observed from SUMO outputs. [complete]
3. Run Stage 2A micro-only B3 for strict-pass strategies. [B3 0it gate passed; behavior run pending]
4. Build Stage 2B-1 outside-intensity accounting boundary.
5. If needed, run Stage 2B-2 behavior-coupled full hybrid deployment.
6. If still reversed, run route_guard / demand_guard minimum-boundary sweeps.
7. Expand from single bottleneck to the Open Berlin multi-bottleneck weighted panel.
8. Upgrade the outside-region emissions model from proxy to formal emissions contrib for final inventory.
```

Hard rule:

```text
Do not promote a strategy to city-scale positive evidence unless it has passed
the mixed-fleet SUMO safety, micro-emissions, route-slice, and discharge gates.
Do not represent outside-region eco-driving by an unconditional whole-city
discount. It must be tied to eco-equipped vehicle exposure, penetration and a
documented r_outside source.
```

## 12. Stage-2 Input and B3 0it Gate Result

The Stage-2 input package is now prepared in:

```text
05_experiment_runs/phase3_real_road_hybrid_stage2_input_v1/
```

Strict-pass Stage-2 candidates:

| strategy | penetration | role | fleet r_route | fleet r_micro | fleet r_outside |
|---|---:|---|---:|---:|---:|
| `trip_wide_mild_eco_weaker_p025` | 0.25 | primary low-penetration input | +0.282% | +3.434% | -0.004% |
| `trip_wide_mild_eco_weaker_p100` | 1.00 | primary full-penetration input | +0.743% | +4.646% | +0.388% |
| `trip_wide_mild_eco_balanced_p100` | 1.00 | robustness full-penetration input | +0.268% | +3.996% | -0.070% |

Here `r` is a CO2/km emissions-intensity benefit computed from SUMO emission output and distance exposure. Positive values mean lower CO2/km than human. The most important result is not that all outside-region benefits are positive; they are not. The result is that the micro-region benefit is clear, while outside-route benefit is bounded and sometimes neutral or adverse. This is exactly why Stage 2B must remain an accounting boundary rather than a free whole-city discount.

Stage 2A B3 0it has passed for `trip_wide_mild_eco_weaker_p025`:

```text
report: 05_experiment_runs/phase3_real_road_hybrid_stage2a_micro_only_v1/OPEN_BERLIN_B3_TIME_WINDOWED_FEEDBACK_0IT_REPORT.md
exit_code: 0
events: 63 time-bin events + 1 reset
change-events in emitted config: true
timeVariantNetwork: true
```

This confirms the Open Berlin interface. It does not establish behavioral preserved benefit because no replanning occurs in 0it. The attempted B3 20it run exceeded the one-hour command budget around iteration 9 and should be rerun with a longer wall-time budget before Stage 2A conclusions are reported.

### Stage-2A primary B3 behavior result

The primary low-penetration Stage 2A case has now completed:

```text
strategy: trip_wide_mild_eco_weaker_p025
behavior: B3 route + departure-time + mode choice
outside-region mild-eco credit: none
feedback operator: time-windowed network change events
```

Results:

| run | city proxy delta | AMF proxy | car trips | car-km | direction |
|---|---:|---:|---:|---:|---|
| B3 10it pilot | -0.054351% | +0.194441 | -30 | -0.042383% | benefit_preserved |
| B3 20it behavior run | -0.091758% | +0.328266 | -144 | -0.104984% | benefit_preserved |

Interpretation:

```text
Stage 2A preserved the primary low-penetration micro-only signal.
The result is not caused by a whole-city eco-driving emissions discount.
It is caused by SUMO-derived traffic/cost/capacity feedback changing MATSim behavior.
```

Important caveat:

```text
mean car travel time increases by +5.997 s in the 20it run
moving-excess time increases by +4.743 s
car trips and car-km fall enough for the city proxy to remain negative
```

Thus this is a conditional behavioral-response result, not a claim that the intervention makes all network travel faster. The next robustness step is to run the same Stage 2A B3 20it workflow for `trip_wide_mild_eco_weaker_p100` and `trip_wide_mild_eco_balanced_p100`.

## 13. Stage-2C Routeguard050 Result and Next Gate

The first behavior-coupled route/cost guard case has completed for:

```text
strategy: trip_wide_mild_eco_weaker_p100_routeguard050
behavior: B3 route + departure-time + mode choice
guard: route/cost side-effect mitigation at 50% strength
outside-region mild-eco credit during B3 run: none
```

Result:

| condition | city proxy delta | AMF proxy | car trips | car-km | direction |
|---|---:|---:|---:|---:|---|
| unguarded `weaker_p100` Stage 2A | +0.123807% | -0.168038 | -22 | +0.118530% | benefit_reversed |
| `routeguard050` B3 20it | +0.070131% | -0.095186 | -85 | +0.057499% | benefit_reversed |

Interpretation:

```text
routeguard050 reduces the rebound but does not by itself create preserved benefit.
The experiment validates route/cost guarding as a partial mitigation, not as a
standalone deployment solution.
```

A final-state events replay was then used for replacement-style hybrid accounting:

| accounting variant | city proxy delta | direction |
|---|---:|---|
| routeguard050 + corridor micro replacement | +0.073260% | benefit_reversed |
| routeguard050 + corridor replacement + observed outside intensity credit | -0.290646% | benefit_preserved |

The key exposure diagnostic is that corridor mask traversals rise from `22` in the baseline to `62` in the corrected routeguard050 behavior state. Therefore, direct micro-region replacement can remain positive if behavioral feedback sends more vehicles through the treated corridor.

The next strict gate is:

```text
actual-demand SUMO replacement for routeguard050 final behavior
```

This means:

1. Extract the vehicles and route fragments that MATSim actually sends through the corridor after the B3 routeguard050 final behavior state.
2. Build a SUMO route slice for that actual demand.
3. Run human and eco / guarded counterfactual SUMO simulations on that demand.
4. Replace the MATSim mask term with the direct SUMO CO2 result.
5. Sweep `r_outside` to find the minimum outside-region CO2/km benefit required for city-scale preservation.

This is the correct next step before claiming a deployment boundary, because it avoids relying only on scaled fixed-route SUMO evidence when MATSim behavior has changed the treated-corridor exposure.

## 14. Actual-Demand Replacement Boundary Result

The actual-demand SUMO replacement gate has now completed for the routeguard050 final B3 behavior state.

Outputs:

```text
05_experiment_runs/phase3_remote_gpu1_stage2c_routeguard050_v1/
  OPEN_BERLIN_CORRIDOR_ACTUAL_DEMAND_EXTRACTION_ROUTEGUARD050_V1_REPORT.md
  actual_demand_sumo_replacement_routeguard050_v1/ACTUAL_DEMAND_SUMO_REPLACEMENT_V1_REPORT.md
  ROUTEGUARD050_ACTUAL_DEMAND_BOUNDARY_ROUTEGUARD050_V1_REPORT.md
```

Primary result:

| quantity | value |
|---|---:|
| generated baseline route fragments | 6 |
| generated corrected route fragments | 15 |
| actual-demand SUMO full-corridor micro-region delta | +233.350% |
| exposure-only component | +232.410% |
| strategy-intensity component | +0.283% |
| city delta without outside credit | +0.070368% |
| required outside intensity benefit | 0.072537% |
| observed outside intensity benefit | 0.375131% |
| city delta with observed outside credit | -0.293545% |

Interpretation:

```text
actual-demand micro replacement alone does not preserve benefit.
The corrected city behavior sends more treated-corridor exposure into SUMO,
and the direct replacement term is positive.
The preserved sign appears only after adding measured outside-route intensity
benefit, so it is a conditional deployment boundary.
```

Next experiment decision:

```text
Option A: full-background SUMO replacement around the actual exposed fragments
Option B: multi-bottleneck weighted panel from the Open Berlin census
Option C: formal emissions-contrib replacement once HBEFA resources are available
```

The scientifically clean next move is not to add another guard immediately. It is to test whether the observed outside-intensity benefit and exposure pattern survive a broader deployment scope: either full-background SUMO around this corridor or a representative multi-bottleneck panel.

## 15. Manuscript Finding From the Single-Bottleneck Boundary

The `60333313` corridor should be described as a mechanism and boundary case, not as a city-deployment proof. Its value is that it cleanly separates three layers:

```text
microscopic signal:
  fixed-route SUMO can show lower CO2/km or lower VSP in a treated region.

exposure response:
  MATSim B3 can send more vehicles or more car-km through the treated corridor.

city accounting:
  preserved benefit appears only if outside intensity benefit and deployment
  coverage are large enough to overcome exposure rebound.
```

The paper's sharper claim is therefore:

> A single microscopic bottleneck benefit is not enough to guarantee city-scale emissions reduction. City-scale preserved benefit is a boundary condition requiring bounded exposure rebound, sufficient outside-route emissions-intensity benefit, and enough bottleneck coverage.

This finding is more useful than a simple positive case because it gives the paper a quantitative target for the next stage: how much coverage, penetration, outside benefit and rebound control are needed for the sign to remain negative at city scale.

## 16. Multi-Bottleneck Weighted Panel V1

The next validation scope has been initialized in:

```text
05_experiment_runs/phase3_open_berlin_multibottleneck_weighted_panel_v1/
```

The panel contains 10 Open Berlin census candidates:

```text
ready for immediate SUMO-only strategy gate:
  60333313
  -24242882
  -159081775

existing Berlin-Mitte cutout expansion:
  4615457#0
  -4399488

outside-Mitte new-cutout queue:
  330951949#0
  226972815
  322543975
  462969550#0
  -1079247911
```

The immediate experimental move is to run the mixed-fleet SUMO-only strategy gate on the three ready candidates. This will estimate per-bottleneck `r_micro`, `r_route`, and `r_outside` under the same strategy definitions already used for the single-corridor hybrid gate. The panel weights are planning weights based on flow, delay and census score; they should guide aggregation but should not be presented as final emissions inventory weights until replacement-style accounting is run.

## 17. Multi-Bottleneck Weighted Panel Strategy Gate V1 Result

The immediately runnable candidates have now been expanded from three to five inside the existing Berlin-Mitte SUMO cutout and tested with the same fixed-route SUMO strategy gate:

```text
60333313     arterial anchor, high volume
-24242882    bridge / narrow-passage supplementary case, low volume
-159081775   commercial / activity-center corridor, trade-off case
4615457#0    arterial expansion case
-4399488     local / collector corridor expansion case
```

The output package is:

```text
05_experiment_runs/phase3_open_berlin_multibottleneck_weighted_panel_strategy_gate_v1/
```

The weighted completed-panel summary is:

| strategy | weighted route CO2 delta | weighted micro-region CO2 delta | clean candidates | interpretation |
|---|---:|---:|---:|---|
| `trip_wide_mild_eco_weaker_p025` | `-0.408%` | `-0.867%` | `1/5` | route benefit, heterogeneous micro gate |
| `trip_wide_mild_eco_weaker_p100` | `-0.569%` | `-1.806%` | `1/5` | route benefit, heterogeneous micro gate |
| `trip_wide_mild_eco_balanced_p025` | `+0.510%` | `+0.310%` | `0/5` | not a panel candidate |
| `trip_wide_mild_eco_balanced_p100` | `+0.272%` | `-1.887%` | `2/5` | local benefit but route-positive panel sign |

The key result is not that `weaker` is already a city deployment solution. It is that `weaker` is the only strategy worth carrying into a broader panel-boundary analysis, while the apparent single-corridor strength of `balanced` does not survive the existing-cutout heterogeneity check.

Candidate-level interpretation:

```text
60333313:
  weaker is clean at p = 0.25 and p = 1.00.
  balanced is clean only at p = 1.00 and partial at p = 0.25.

-24242882:
  weaker lowers full route-slice CO2 but increases micro-region CO2, so it is a
  partial outside-route benefit, not a clean local bottleneck benefit.
  balanced fails.

-159081775:
  weaker and balanced both increase CO2, making this a useful trade-off case.

4615457#0:
  weaker and balanced both reduce route and micro-region CO2, but several cells
  carry interface-tradeoff flags. balanced p = 1.00 is clean.

-4399488:
  weaker and balanced both increase route and micro-region CO2, making it a
  useful adverse local/collector corridor case.
```

Manuscript implication:

```text
single-bottleneck success
  -> necessary local mechanism evidence
  -> insufficient external-validity evidence

multi-bottleneck panel
  -> tests whether strategy benefits survive bottleneck-type heterogeneity
  -> estimates coverage-weighted r_micro, r_route and r_outside
  -> prepares the coverage term for preserved-benefit boundary experiments
```

The immediate next step is not another MATSim B3 run from the same single bottleneck. The existing-cutout panel is now large enough to become a panel-level boundary input:

```text
derive panel-weighted r_micro, r_route and r_outside for weaker
compare p = 0.25 and p = 1.00 under coverage scaling
keep balanced as a route-positive robustness/adverse case
decide whether panel-level MATSim reinjection is warranted
start outside-Mitte new-cutout queue for broader external validity
```

Only after this boundary input is interpreted should the project decide whether a panel-level MATSim reinjection is scientifically meaningful.

## 18. 2026-06-30 Pipeline Alignment

This workflow now sits inside the citywide micro-macro execution pipeline:

```text
02_execution_plan/CITYWIDE_MICRO_MACRO_EXECUTION_PIPELINE.md
```

The hybrid deployment flow should not be used as a shortcut to credit a
citywide emissions discount. It is one stage in a larger pipeline:

```text
Open Berlin bottleneck census
    -> grouped/high-coverage panel
    -> SUMO micro gates
    -> MATSim B1/B2/B3 feedback
    -> replacement-style hybrid accounting
    -> preservation-boundary decomposition
```

In this sequence, `r_outside` remains an accounting and boundary term, not a
free whole-city benefit. It must be constrained by SUMO evidence, literature
plausibility and break-even inversion. Likewise, policy-cost offsets are not
"proof that eco-driving always works"; they estimate `G_policy`, the amount of
deployment support needed to keep exposure rebound from overwhelming the
micro-region benefit.

The next hybrid-accounting task should be a V5 decomposition report:

```text
B_micro:
  weighted SUMO route/micro CO2 benefit

R_queue:
  outflow, waiting, edgeData queue proxy, lane/FCD queue-front

R_route:
  MATSim car-km, route-distance and moving-excess changes

R_exposure:
  mode/car-trip changes and micro-mask exposure changes

B_outside:
  observed outside-route intensity benefit or penalty

G_policy:
  generalized-cost seed boundary
```

Only after this decomposition should the project decide whether the high-
coverage panel requires additional SUMO cutouts or another full B3 run.
