# Preserved-Benefit Boundary Experiment Plan

Status: added after the Open Berlin B3 20it robustness and signal-sufficiency diagnostic; updated with the mixed-fleet hybrid deployment workflow.

Canonical workflow reference:

- `02_execution_plan/HYBRID_CITY_DEPLOYMENT_EXPERIMENT_FLOW.md`

That workflow is now the operating manual for the next real-road experiments. It makes penetration a vehicle-level equipment state, keeps SUMO micro-region replacement separate from MATSim outside-region accounting, and requires `outside intensity benefit` to be constrained by SUMO route-slice evidence, literature ranges and break-even inversion rather than by an arbitrary discount.

## 1. Scientific Reframing

The paper should not claim that an eco-driving strategy either works or fails in a universal way. The sharper claim is a boundary statement:

> Microscopic low-carbon driving benefits are preserved at city scale only when the direct SUMO micro-region benefit is large enough, broadly enough deployed, and not offset by route/cost side effects or induced car demand.

After absorbing the V18 theory memo, the boundary should be expressed as a cross-scale preservation inequality rather than only as an accounting identity:

```text
B_micro + B_outside + G_policy
>
R_queue + R_route + R_exposure
```

Interpretation:

- `B_micro`: direct SUMO micro-region or route-slice emissions benefit.
- `B_outside`: measured or bounded outside-route CO2/km benefit.
- `G_policy`: parking/access/pricing/generalized-cost or demand-management support.
- `R_queue`: queue, waiting, low-speed crawling and discharge-capacity penalties from the capacity-smoothness trade-off.
- `R_route`: route-distance and network-loading rebound.
- `R_exposure`: induced car exposure, car-km, mode-choice and treated-region exposure rebound.

The identity below remains the accounting implementation, but the inequality above is the theory: it explains why a positive SUMO benefit can still reverse after MATSim behavior feedback, and why policy-cost or demand-management experiments are boundary tests rather than artificial fixes.

The core accounting identity is:

```text
Delta E_city =
Delta E_SUMO_micro_region
+
Delta E_MATSim_outside_micro_region
```

A preserved benefit requires:

```text
Delta E_SUMO_micro_region + Delta E_MATSim_outside_micro_region < 0
```

This creates a more complete mechanism than a simple rebound story:

- Microscopic nonlinearity: smoothing can reduce high-VSP exposure but may also change waiting, low-speed crawling or discharge.
- Exposure/signal sufficiency: even if the micro sign is beneficial, one bottleneck may be too small to move city totals.
- Network side effects: route redistribution can increase car-km or excess time even when car trips fall.
- Demand response: better car generalized cost can induce additional car use unless deployment is demand-neutral.

## 2. Boundary Variables

The preserved-benefit boundary should be studied over five main axes.

| Boundary axis | Model abstraction | Real-world meaning | Current evidence |
|---|---|---|---|
| Bottleneck coverage | number or weighted share of micro-regions replaced by SUMO | how many important bottlenecks receive the strategy | single `60333313` is below break-even |
| Penetration rate | vehicle-level eco-equipped assignment used consistently in SUMO and MATSim accounting | deployment scale among vehicles | must be handled as mixed fleet, not as a pure emissions-discount multiplier |
| Micro-effect size | direct SUMO CO2 delta per vehicle, per vehicle-km or per micro-region under mixed fleet | controller quality and calibration strength | strict-pass variants differ strongly |
| Route/cost side effects | car-km, route redistribution, travel time/excess time changes | network externality of the intervention | route/cost rebound appears even when car trips fall |
| Demand-management strength | demand guard, cost neutrality, car-share constraints | parking, pricing, access, commute management, mobility credits | synthetic D3 boundary quantified guard thresholds |

Additional boundary variable for full hybrid deployment:

| Boundary axis | Model abstraction | Real-world meaning | Required evidence |
|---|---|---|---|
| Outside intensity benefit | `r_outside = 1 - (CO2/km)_eco_outside / (CO2/km)_human_outside` | per-km CO2 reduction for eco-equipped vehicles outside SUMO replacement masks | SUMO non-micro/full-route evidence, literature range, and break-even inversion |

The outside-intensity term must be tied to eco-equipped vehicle exposure:

```text
E_MATSim_outside_adjusted =
sum(non-equipped outside exposure * EF_base)
+
sum(equipped outside exposure * EF_base * (1 - r_outside))
```

The aggregate approximation

```text
E_outside_adjusted = E_outside_base - penetration * r_outside * E_outside_eligible
```

is allowed as a boundary gate only. It should not be described as a final inventory, and it should never be applied as an unconditional whole-city discount.

`r_outside` should be reported through a three-part evidence check, not as a modelling assumption:

```text
observed:
  measured from SUMO non-micro route-slice or full-route CO2/km

plausibility:
  checked against conservative eco-driving / connected-control literature ranges

required:
  inverted from the MATSim B3 rebound and corrected outside exposure
```

The decision logic is:

```text
if r_outside_observed >= r_outside_required
and r_outside_observed is literature-plausible:
  Stage 2B can be described as conditional accounting preservation.

if r_outside_observed < r_outside_required:
  preserved benefit requires broader coverage, route/cost guard,
  demand management, or a stronger verified microscopic/outside benefit.

if r_outside_required exceeds plausible literature ranges:
  the current deployment envelope is not realistic.
```

Current five-candidate panel boundary:

```text
Stage 2A B3 city delta              = +0.112405%
r_outside_required                  = +0.115810%
r_outside_observed_weighted         = +0.424788%
r_outside_candidate_mean            = +0.197919%
Stage 2B observed accounting delta  = -0.299894%
```

Full method note:

- `07_manuscript_materials/OUTSIDE_INTENSITY_BENEFIT_METHOD_NOTE.md`

## 3. Strategy Ladder

Main text should keep the strategy ladder compact:

| Strategy | Role |
|---|---|
| human baseline | reference behavior |
| ordinary eco-driving | common smoothing baseline |
| aggressive smoothing | capacity-risk / over-smoothing contrast |
| discharge-protected eco-driving | constructive mechanism |
| calibrated protected variants | real-road strict-pass micro-benefit inputs |

For the real-road Open Berlin bridge, the current calibrated protected variants are:

| Strategy | Role | Current real-road micro status |
|---|---|---|
| `protected_static_weaker` | primary micro-benefit input | strongest route-slice direct CO2 reduction with preserved outflow |
| `protected_static_balanced` | discharge-positive robustness | smaller route CO2 benefit but stronger outflow/high-VSP margin |
| `protected_static_weak_sigma_only` | minimal-change robustness | tiny variance-reduction test; small micro benefit |

These calibrated protected variants are mechanism probes. They should not be described as named literature algorithms. The literature-aligned strategy layer is now implemented as an executable controller package:

| Strategy class | Implemented key | Boundary role |
|---|---|---|
| signal-aware eco-driving | `spat_eco_approach` | tests SPaT/GLOSA benefit without explicit queue-discharge protection |
| queue-aware eco-driving | `queue_aware_eco_approach` | tests the constructive discharge-aware mechanism most directly |
| ACC/CACC eco-driving | `acc_cacc_adaptive` | tests connected/adaptive longitudinal control and penetration-rate effects |

Implementation files:

- `scripts/real_road_mapping/literature_eco_controllers.py`
- `scripts/real_road_mapping/run_real_road_literature_eco_controllers.py`
- `02_execution_plan/LITERATURE_ALIGNED_ECO_DRIVING_CONTROLLER_PLAN.md`

Current canonical-gate status:

| Strategy class | Current gate result | Boundary implication |
|---|---|---|
| `spat_eco_approach` | fails safety/CO2 gate: `17` collision teleports, route CO2 `+1.417%`, micro-region CO2 `+0.166%` | useful as a signal-aware negative/control case; not eligible for B1/B2/B3 AMF propagation |
| `queue_aware_eco_approach` | clean partial benefit: `0` collision teleports, micro-region CO2 `-0.479%`, route CO2 `+1.442%`, outflow `-60 veh/h` | best candidate for a refinement sweep; not yet a strict-pass positive input |
| `acc_cacc_adaptive` | fails hard safety gate: `1350` collision teleports despite apparent CO2 reductions | must be redesigned or moved to sensitivity-only; no city-scale propagation until safety passes |

Queue-aware refinement has one improved clean pilot: `phase3_real_road_literature_eco_controllers_queue_refine_pilot_v2` reaches `0` collision teleports, micro-region CO2 `-3.134%`, mean time loss `-11.895 s`, and outflow `+120 veh/h`, but route-slice CO2 is still `+0.802%`. A follow-up mini-sweep has now tested penetration rates and several `p = 0.25` intensity/guard variants. No strict-pass literature-aligned queue-aware point was found. The best clean near-boundary point is `p = 0.25`, with route-slice CO2 `+0.329%`, micro-region CO2 `-2.127%`, and outflow `+480 veh/h`. Lower penetration loses the micro-region benefit, intermediate penetration can fail safety, and simple weakening or extra guarding of the speed command does not remove the route-slice CO2 penalty. This result keeps the literature-aligned queue-aware controller in the development/diagnostic track rather than the MATSim AMF propagation track.

Boundary rule:

```text
Literature-aligned strategies enter preserved-benefit boundary experiments only after they pass SUMO-only
direct-CO2, discharge, and collision/teleport gates. Apparent CO2 gains caused by unsafe short-headway
artifacts are not admissible micro-benefit signals.
```

The queue-aware mini-sweep sharpens this boundary rule. A strategy may be locally useful at the treated micro-region and still be inadmissible as a city-scale positive input if the full route slice remains positive. For the preserved-benefit boundary experiment, this means three gates must stay separate:

```text
micro-region benefit:
  treated bottleneck/core CO2, high-VSP, time loss and outflow

route-slice neutrality:
  emissions side effects over the complete selected route slice

city-scale preserved benefit:
  MATSim/SUMO hybrid accounting after route, departure-time and mode-choice feedback
```

The current queue-aware controller reaches the first gate in selected clean cells but not the second. Therefore the preserved-benefit boundary should continue to use the calibrated static strict-pass variants as real-road AMF inputs while the literature-aligned queue-aware controller is refined with route-side-effect diagnostics.

The first route-side-effect diagnostic is now complete for the two clean queue-aware partial-benefit points. It shows the same structure in both cases:

| Queue-aware point | Route-slice CO2 delta | Treated micro-region CO2 delta | Non-micro route-slice CO2 delta | Boundary interpretation |
|---|---:|---:|---:|---|
| `p = 0.25` | `+5.809 kg` | `-3.117 kg` | `+8.926 kg` | local benefit overcompensated by route-side-effect |
| `p = 1.00` | `+14.159 kg` | `-4.593 kg` | `+18.752 kg` | stronger local benefit, but larger non-micro side effect |

This adds a smaller-scale analogue of the citywide preserved-benefit boundary. Even before MATSim behavior is activated, a local controller must satisfy:

```text
Delta E_route_slice =
Delta E_micro_region
+
Delta E_non_micro_route_slice
< 0
```

The current queue-aware strategy has `Delta E_micro_region < 0`, but `Delta E_non_micro_route_slice` is positive and larger in magnitude. This reinforces the paper's central accounting logic: emissions benefits are preserved only when intensity gains are not outweighed by exposure or side-effect terms.

Remaining low-carbon strategy families should be marked for supplementary or later robustness unless they become reviewer-critical:

- V2I / connected eco-driving beyond SPaT;
- eco-routing;
- platooning;
- different penetration rates;
- different emissions models.

## 4. Behavioral Ladder

B1/B2/B3 remain the city-behavior attribution ladder:

| Level | Behavior enabled | Use |
|---|---|---|
| B1 | route choice | network redistribution response |
| B2 | route choice plus departure-time choice | temporal adaptation response |
| B3 | route, departure-time and mode choice | full city behavioral adaptation |

For expensive real-road runs, B3 should be the default sign test. B1/B2 should be run selectively when the manuscript needs a long-adaptation attribution figure or when B3 results differ qualitatively across strategies.

## 5. Experiment Sequence

### Stage A: Proxy Break-Even Diagnostic

Already completed for the canonical `60333313` Open Berlin bridge:

- report: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_B3_20IT_SIGNAL_SUFFICIENCY_BOUNDARY_REPORT.md`;
- table: `open_berlin_b3_20it_signal_sufficiency_boundary.csv`.

Current result:

- under micro-region replacement, `protected_static_weaker` needs about `25.9` equivalent independent bottleneck signals or `96.1%` rebound reduction to break even;
- `protected_static_balanced` needs about `17.0` equivalent signals or `94.1%` rebound reduction;
- `protected_static_weak_sigma_only` needs about `428.6` equivalent signals or `99.8%` rebound reduction.

Interpretation: one bottleneck is a mechanism bridge, not a sufficient citywide deployment.

### Stage B: Replacement-Style Hybrid Accounting

Implement the actual accounting identity:

```text
E_city =
E_SUMO(selected micro-regions, selected time bins)
+
E_MATSim(all links/time bins outside selected micro-regions)
```

Required outputs:

- micro-region link/time-bin mask;
- SUMO direct emissions replacement table;
- MATSim outside-region link/time-bin emissions proxy or direct emissions table;
- no-double-counting check;
- hybrid `Delta E_city` for each B level and strategy.

Current v0 status: an anchor-link implementation is complete for Open Berlin link `60333313`. Script: `scripts/real_road_mapping/analyze_open_berlin_replacement_hybrid_accounting.py`; report: `05_experiment_runs/phase3_real_road_b123_time_windowed_feedback_v1/OPEN_BERLIN_REPLACEMENT_HYBRID_ACCOUNTING_V0_REPORT.md`.

The v0 uses exposure-scaled replacement:

```text
E_hybrid =
E_MATSim_city_proxy
-
E_MATSim(anchor link/time-window mask)
+
E_SUMO(micro-region CO2 per vehicle * MATSim mask traversals)
```

This avoids treating the SUMO 1029-vehicle route slice as a raw citywide absolute quantity. The result remains reversed for the three strict-pass inputs:

| Strategy | Hybrid city proxy delta | Direction | Key reason |
|---|---:|---|---|
| `protected_static_weaker` | `+0.124060%` | benefit_reversed | outside rebound plus local mask exposure growth |
| `protected_static_balanced` | `+0.070014%` | benefit_reversed | smaller city rebound but still not enough local benefit |
| `protected_static_weak_sigma_only` | `+0.129128%` | benefit_reversed | very weak micro-region intensity benefit and larger mask exposure |

The anchor-link mask is intentionally only a gate. It has only 3 baseline Open Berlin car traversals in the selected window, rising to 5-8 corrected traversals depending on strategy. Therefore the next Stage B refinement is not another one-link sign test; it is to build a corridor/micro-region replacement mask that covers all matched upstream, bottleneck-core and downstream MATSim links for the SUMO region.

Interpretation rule for the boundary sweep:

```text
E_micro = N_mask * e_per_vehicle
Delta E_micro approx N0 * Delta e + e0 * Delta N + Delta N * Delta e
```

`Delta e` is the microscopic intensity benefit measured by SUMO. It can be direct CO2 per vehicle, CO2 per vehicle-km, or a calibrated emissions-model equivalent. `Delta N` is the exposure response produced by MATSim behavior: how many vehicles, car-km or vehicle-minutes are sent into the treated mask after the cost/capacity change. A preserved city benefit requires the negative intensity term to be larger than the positive exposure and outside-network terms. Therefore a boundary sweep should not only ask "how much does each vehicle save?" It must also ask "how many vehicles are attracted, shifted or rerouted by the improved bottleneck?"

Per-vehicle CO2 should be treated as a bridge metric for this decomposition, not as a replacement for the full metric set. The experiment tables should continue to keep four metric families separate:

1. SUMO direct emissions: route-slice total CO2, micro-region total CO2, per-vehicle CO2 and later per-vehicle-km CO2;
2. SUMO micro-physics: VSP/high-VSP, acceleration, braking, idling, waiting and time loss;
3. bottleneck flow physics: outflow, discharge, capacity, queue proxy, travel time and speed;
4. MATSim city response: car trips, car-km, route redistribution, departure-time shifts, mode share, city emissions proxy, hybrid emissions and AMF.

The boundary sweep should use per-vehicle CO2 only where exposure scaling is required. Total SUMO CO2 remains the cleaner within-SUMO strategy comparison when the route slice and vehicle count are fixed.

Final strict accounting upgrade after the corridor mask:

```text
MATSim B3 re-equilibrium
-> actual vehicles/time windows entering the corridor micro-region mask
-> SUMO route-slice regeneration for that actual exposed demand
-> SUMO direct micro-region CO2 rerun
-> replacement of the corresponding MATSim micro-region/time-bin emissions
-> MATSim outside-mask emissions retained
```

This final route should be used for manuscript-grade citywide emissions numbers. The current per-vehicle scaling v0 remains useful because it identifies the exposure problem and validates the no-double-counting accounting structure, but it should be labeled as an accounting gate. The immediate next task is therefore the corridor/micro-region mask. Actual-demand SUMO rerun comes after the mask boundary is defensible.

Corridor-mask v1 status: the immediate Stage B refinement is complete. The `60333313` replacement mask now contains 6 same-direction MATSim links over 615.67 m, with separate upstream, core and downstream roles. Hybrid accounting v1 gives:

| Strategy | baseline mask traversals | corrected mask traversals | hybrid city proxy delta | Direction |
|---|---:|---:|---:|---|
| `protected_static_weaker` | 22 | 32 | `+0.124546%` | benefit_reversed |
| `protected_static_balanced` | 22 | 33 | `+0.070632%` | benefit_reversed |
| `protected_static_weak_sigma_only` | 22 | 51 | `+0.131166%` | benefit_reversed |

This turns the previous anchor-link result into a corridor-boundary result. The key boundary message is unchanged: B3 behavior increases exposure to the treated corridor enough to erase the per-vehicle micro-region benefit. The next accounting step is T30 actual-demand SUMO rerun; the next boundary-experiment step is to evaluate how much coverage, effect size or route/cost guard is needed to overcome this exposure response.

T30a actual-demand extraction status: the actual vehicle handoff for strict SUMO replacement has been built. The extractor identifies MATSim B3 vehicles, episodes, link sequences and mapped SUMO edge sequences in the `60333313` corridor mask. Its link-traversal counts reproduce hybrid v1 exactly, so it is consistent with the existing accounting boundary. The more important boundary insight is that exposure must now be separated into full-corridor exposure and core-crossing exposure. Corrected B3 runs increase both total corridor episodes (`6 -> 8/11/12`) and core-crossing episodes (`3 -> 6/5/8`), but some corrected exposure is context-only. Future preserved-benefit boundary sweeps should therefore distinguish:

- coverage of accounting micro-regions;
- coverage of intervention-relevant core bottlenecks;
- context-only exposure that belongs in no-double-counting accounting but not in core mechanism attribution.

This distinction will matter when moving from the single-bottleneck bridge to a multi-bottleneck weighted panel: a high coverage value should mean coverage of relevant core bottleneck exposure, not merely any nearby upstream/downstream link exposure.

T30b actual-demand SUMO rerun bridge result: the exposure-versus-intensity decomposition is now executable with direct SUMO CO2. In the full-corridor micro-region scope, the corrected-demand human counterfactual already increases direct SUMO CO2 by `+50.478%` to `+124.466%` depending on the strategy-specific B3 exposure pattern. The calibrated strategy intensity term is much smaller (`-3.224%` to `+0.576%`). Therefore the sign is controlled primarily by exposure, not by the residual vehicle-parameter intensity term. This is a local route-fragment smoke without background traffic, so it should not set final citywide thresholds, but it strongly supports the boundary design: preserved benefit will require sufficient covered bottleneck exposure, stronger or broader micro-intensity gains, and explicit route/cost or demand-management guards that prevent exposure growth from dominating.

In this framework, outside-network rebound is:

```text
Delta E_MATSim_outside =
Delta car-km outside mask
+
Delta moving-excess / stop-go outside mask
+
Delta departure-time congestion outside mask
+
Delta induced car demand outside mask
```

The last term is only one form of rebound. Route-distance and network-cost rebound can occur even when total car trips do not increase. This distinction matters for policy interpretation because demand-management guards mainly target induced car demand, while route-cost guards and network-design constraints target longer-route and redistributed-congestion rebound.

### Stage C: SUMO-Only Hybrid Strategy Gate

Before any full-hybrid MATSim deployment, run a fixed-route SUMO gate with mixed-fleet penetration. The purpose is to determine whether the strategy itself is clean under fixed vehicles, fixed route slice and fixed time window.

Initial strategy set:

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

The conceptual taxonomy is:

```text
human_baseline:
  human outside and human inside the bottleneck/signal/queue region.

trip_wide_mild_eco:
  mild eco outside and mild eco inside.

local_spat_aware:
  human outside and SPaT-aware control inside.

local_queue_aware:
  human outside and queue/discharge-aware control inside.

local_acc_cacc:
  human outside and ACC/CACC control inside.

hybrid_mild_plus_spat:
  mild eco outside and SPaT-aware local override inside.

hybrid_mild_plus_queue:
  mild eco outside and queue/discharge-aware local override inside.

hybrid_mild_plus_acc_cacc:
  mild eco outside and ACC/CACC local override inside.
```

For the current main spine after the v1 mixed-fleet gate, `trip_wide_mild_eco_weaker` is the primary strict-pass candidate and `trip_wide_mild_eco_balanced` is the robustness candidate. `hybrid_mild_plus_queue` remains a constructive mechanism candidate, but it is not yet a positive Stage-2 AMF input because the v1 gate exposed route-slice and safety side effects. SPaT-aware variants are diagnostic/control cases, and ACC/CACC variants are retained only after the safety gate because current ACC/CACC runs produce severe teleport/collision artifacts.

Penetration is applied inside SUMO as an equipped-vehicle share:

```text
p = 0.25, 0.50, 0.75, 1.00
```

The same experimental cell must report:

```text
E_SUMO_micro_mixed(p)
E_SUMO_non_micro_route_slice_mixed(p)
E_SUMO_full_route_slice_mixed(p)
outflow / discharge / queue / waiting / time loss
collision / teleport / completion QA
```

This gate estimates:

```text
r_micro
r_outside_observed
route-slice side-effect
```

where:

```text
r_outside_observed =
1 - (CO2/km)_eco_non_micro_route_slice /
    (CO2/km)_human_non_micro_route_slice
```

The first v1 implementation has been executed:

```text
script:
  scripts/real_road_mapping/run_real_road_hybrid_strategy_gate.py

report:
  05_experiment_runs/phase3_real_road_hybrid_strategy_gate_v1/HYBRID_STRATEGY_GATE_REPORT.md
```

Compact result:

```text
strict-pass / current Stage-2 candidates:
  trip_wide_mild_eco_weaker_p025:
    route CO2 -0.280%
    micro CO2 -3.447%
    outside-slice CO2 +0.007%
    outflow +180 veh/h

  trip_wide_mild_eco_weaker_p100:
    route CO2 -0.737%
    micro CO2 -4.733%
    outside-slice CO2 -0.375%
    outflow +0 veh/h

  trip_wide_mild_eco_balanced_p100:
    route CO2 -0.267%
    micro CO2 -4.062%
    outside-slice CO2 +0.077%
    outflow +360 veh/h

partial / diagnostic:
  trip_wide_mild_eco_balanced_p025:
    route CO2 +0.131%
    micro CO2 -0.392%

  hybrid_balanced_plus_queue_aware_p025:
    route CO2 -0.064%
    micro CO2 +0.886%
    outside-slice CO2 -0.150%

not eligible for positive AMF input:
  local_queue_aware and hybrid queue-aware variants:
    route or micro CO2 not reduced, outflow loss, or extra collision/teleport artifacts.
```

The implication is that the immediate Stage-D / Stage-E inputs should be generated from the strict-pass mild-eco conditions. Queue-aware/hybrid queue should remain in the controller-refinement and route-side-effect branch until it passes the same nested gate.

### Stage D: MATSim 2A Micro-Only Injection

This line propagates only the SUMO micro-region traffic-cost/capacity signal:

```text
SUMO discharge / speed / time loss / queue
-> MATSim link/time-window cost or capacity correction
-> B1/B2/B3 behavior response
```

It does not add `r_outside`. The accounting is:

```text
E_city =
E_SUMO_micro_mixed(p)
+
E_MATSim_outside_unadjusted
```

This is the cleanest test of whether a single micro-region benefit is preserved, weakened or reversed by route, departure-time and mode-choice feedback.

### Stage E: MATSim 2B Full Hybrid Accounting Boundary

This line retains the hybrid strategy's outside-region mild-eco effect in accounting. It answers how large the non-micro per-km benefit must be to offset the observed city rebound.

```text
E_city =
E_SUMO_micro_mixed(p)
+
E_MATSim_outside_adjusted(p, r_outside)
```

The scan should include:

```text
r_outside = 0%, 1%, 2%, 3%, 5%, 8%, 10%
penetration = 25%, 50%, 75%, 100%
```

Use three `r_outside` readings:

```text
observed:
  estimated from SUMO full-route or non-micro route-slice CO2/km.

literature-bounded:
  constrained by published eco-driving/connected-control fuel or CO2 benefits.

required:
  break-even value needed to make Delta E_city < 0.
```

This stage is accounting-only unless explicitly labelled behavior-coupled. It must not be interpreted as a real-world city deployment by itself.

### Stage F: Full Hybrid Behavior-Coupled Deployment

### Current Hybrid Stage-2 Status

The mixed-fleet hybrid workflow has advanced from Stage C to the first Stage-D input gate. The strict-pass SUMO fixed-route candidates have been converted into Stage-2 tables under:

```text
05_experiment_runs/phase3_real_road_hybrid_stage2_input_v1/
```

The boundary-relevant CO2/km inputs are:

| strategy | p | r_micro | r_outside | interpretation |
|---|---:|---:|---:|---|
| `trip_wide_mild_eco_weaker_p025` | 0.25 | +3.434% | -0.004% | primary low-penetration micro signal; outside effect effectively neutral |
| `trip_wide_mild_eco_weaker_p100` | 1.00 | +4.646% | +0.388% | strongest full-penetration outside-intensity evidence |
| `trip_wide_mild_eco_balanced_p100` | 1.00 | +3.996% | -0.070% | robustness micro signal; outside effect slightly adverse |

This reinforces the preserved-benefit boundary framing. A strategy can pass the micro-region gate while having little or no outside-route intensity benefit. Therefore preserved city benefit must be tested as:

```text
Delta E_city =
Delta E_SUMO_micro_region
+
Delta E_MATSim_outside_region
```

and not inferred from the micro signal alone.

Stage 2A has passed only the Open Berlin B3 0it interface gate so far. The gate confirms that the time-windowed SUMO correction table can be represented as MATSim network change events. It is not a behavioral result. The next boundary experiment is the B3 behavior run for `trip_wide_mild_eco_weaker_p025` with sufficient runtime budget, followed by p100 and balanced robustness if the primary line completes.

Update: the primary B3 behavior run has now completed. For `trip_wide_mild_eco_weaker_p025`, Stage 2A gives:

| adaptation | city proxy delta | AMF proxy | car trips | car-km | direction |
|---|---:|---:|---:|---:|---|
| B3 10it | -0.054351% | +0.194441 | -30 | -0.042383% | benefit_preserved |
| B3 20it | -0.091758% | +0.328266 | -144 | -0.104984% | benefit_preserved |

This result should be used carefully in the boundary narrative. It shows that a low-penetration micro-only signal can be preserved under full B3 behavior feedback, but it does not eliminate the need for boundary experiments. The 20it run also increases mean car travel time and moving-excess time, so preserved benefit is associated with reduced car exposure rather than universally improved network speeds.

Update: the full-penetration Stage 2A robustness panel is now complete and the sign is non-monotonic in penetration and micro-benefit strength.

| strategy | penetration | SUMO route CO2 | SUMO micro CO2 | Stage 2A city proxy | AMF | direction | dominant channel |
|---|---:|---:|---:|---:|---:|---|---|
| `trip_wide_mild_eco_weaker_p025` | 0.25 | -0.280% | -3.447% | -0.091758% | +0.328266 | preserved | lower car trips and lower car-km offset stop-go penalties |
| `trip_wide_mild_eco_balanced_p100` | 1.00 | -0.267% | -4.062% | +0.069831% | -0.261713 | reversed | induced car trips plus route-distance exposure |
| `trip_wide_mild_eco_weaker_p100` | 1.00 | -0.737% | -4.733% | +0.123807% | -0.168038 | reversed | route-distance and stop-go rebound despite fewer car trips |

This is important because `weaker_p100` has the strongest fixed-route SUMO emissions benefit but still reverses after B3 feedback under Stage 2A micro-only accounting. The result therefore should not be written as "higher penetration is better" or "larger micro benefit is sufficient". It should be written as a preserved-benefit boundary: city-scale preservation depends jointly on penetration, traffic-cost side effects, route-distance exposure, demand response and outside-region emissions intensity.

The first Stage 2B break-even diagnostic is:

| strategy | required outside CO2/km benefit | observed outside CO2/km benefit | accounting-only sign if observed benefit is credited | interpretation |
|---|---:|---:|---|---|
| `trip_wide_mild_eco_weaker_p025` | 0.000% | -0.004% | preserved | already preserved in Stage 2A; outside benefit is not needed |
| `trip_wide_mild_eco_balanced_p100` | 0.072% | -0.070% | reversed | needs route/cost guard, demand guard, stronger outside benefit or broader coverage |
| `trip_wide_mild_eco_weaker_p100` | 0.128% | +0.388% | preserved | accounting-only Stage 2B could preserve if measured outside benefit is credited |

The next boundary experiment is therefore a Stage 2B accounting-only outside-intensity sweep around these break-even values. It should remain clearly separated from behavior-coupled deployment: crediting an outside CO2/km benefit is an emissions-accounting assumption unless the corresponding traffic-cost and demand effects are also represented.

Update: the Stage 2B outside-intensity sweep has now been executed. Outputs are:

```text
05_experiment_runs/phase3_real_road_hybrid_stage2a_micro_only_v1/
  HYBRID_STAGE2B_OUTSIDE_INTENSITY_SWEEP_REPORT.md
  hybrid_stage2b_outside_intensity_sweep.csv
  hybrid_stage2b_outside_intensity_sweep_summary.csv
```

The sweep confirms the boundary logic. `trip_wide_mild_eco_weaker_p025` remains preserved under observed outside evidence (`-0.088307%`) and does not need outside credit for sign preservation. `trip_wide_mild_eco_balanced_p100` remains reversed under observed outside evidence (`+0.137605%`) because its outside-route intensity signal is adverse; it needs a route/cost guard, demand guard, broader bottleneck coverage or stronger outside benefit. `trip_wide_mild_eco_weaker_p100` becomes accounting-preserved under observed outside evidence (`-0.253205%`), but this remains an accounting result until behavior-coupled deployment side effects are tested.

The next boundary layer should therefore be a route/cost and demand-guard test focused on the full-penetration cases, not a broader strategy search. The key question is how much route-distance rebound, induced car demand, or generalized-cost side effect must be bounded for Stage 2B accounting-preserved cells to remain defensible under behavior-coupled deployment.

Update: a Stage 2C route/cost and demand-guard diagnostic has now been generated:

```text
05_experiment_runs/phase3_real_road_hybrid_stage2a_micro_only_v1/
  HYBRID_STAGE2C_ROUTE_DEMAND_GUARD_BOUNDARY_REPORT.md
  hybrid_stage2c_route_demand_guard_boundary.csv
```

This is still an accounting diagnostic, not a MATSim policy run. It decomposes positive rebound into induced-demand distance, route-residual distance and stop-go proxy components. The main readings are:

| strategy/scenario | guard implication |
|---|---|
| `weaker_p025`, Stage 2A or observed Stage 2B | already preserved; no guard needed for sign |
| `balanced_p100`, Stage 2A | distance-only or demand-only guard is insufficient; needs combined route/cost plus stop-go control |
| `balanced_p100`, observed Stage 2B | adverse outside evidence makes guard-only preservation infeasible without stronger outside benefit or broader coverage |
| `weaker_p100`, Stage 2A | needs nearly complete combined control of positive car-km and stop-go rebound |
| `weaker_p100`, observed Stage 2B | accounting-preserved before guard, but behavior-coupled route/cost side effects must still be tested |

The next runnable experiment should implement a small behavior-coupled guard scenario for `weaker_p100` and a diagnostic constrained scenario for `balanced_p100`. It should report whether the guard assumptions are plausible rather than treating them as automatic policy success.

Update: the first behavior-coupled guard scenario has now completed for `trip_wide_mild_eco_weaker_p100_routeguard050` on GPU1. It gives the following boundary reading:

| condition | city proxy delta | direction | interpretation |
|---|---:|---|---|
| Stage 2A unguarded `weaker_p100` | `+0.123807%` | benefit_reversed | full penetration creates route-distance / stop-go rebound |
| B3 20it `routeguard050` | `+0.070131%` | benefit_reversed | route/cost guard shrinks but does not remove rebound |
| `routeguard050` + corridor micro replacement | `+0.073260%` | benefit_reversed | exposure in the replacement mask rises from `22` to `62` traversals |
| `routeguard050` + corridor replacement + observed outside credit | `-0.290646%` | benefit_preserved | conditional preservation when measured outside intensity is credited |

This is an important refinement of the boundary logic. The guard is not a magic policy switch; it changes the magnitude of rebound. The sign changes only when three terms align:

```text
smaller route/cost rebound from routeguard050
+ measured outside-region CO2/km benefit
+ micro-region replacement that does not hide corridor exposure growth
```

The immediate methodological upgrade is to replace the scaled corridor accounting with an actual-demand SUMO replacement for the routeguard050 final B3 behavior. In that stricter version, the vehicles that MATSim actually sends through the corridor after B3 feedback are extracted, converted into a SUMO route slice, simulated under the relevant human/eco counterfactuals, and then used to replace the MATSim mask term directly. After that, an outside-intensity break-even sweep should report the minimum `r_outside` needed to keep:

```text
Delta E_city =
  Delta E_SUMO_actual_demand_micro_region
+ Delta E_MATSim_outside_micro_region
+ outside_intensity_credit
< 0
```

Update: this actual-demand gate has now completed. The stricter bridge is less optimistic than the scaled replacement:

| scope | SUMO total delta | exposure-only | strategy-intensity | city delta without outside credit | required `r_outside` | city delta with observed `r_outside` |
|---|---:|---:|---:|---:|---:|---:|
| `full_corridor_micro_region` | `+233.350%` | `+232.410%` | `+0.283%` | `+0.070368%` | `0.072537%` | `-0.293545%` |
| `core_crossing_micro_region` | `+275.491%` | `+273.976%` | `+0.405%` | `+0.070319%` | `0.072486%` | `-0.293594%` |

The corrected actual-demand route fragments increase from `6` baseline vehicles to `15` corrected vehicles. Therefore the actual-demand replacement reinforces the exposure/signal-sufficiency mechanism: even when a fixed-route SUMO gate showed a mild-eco benefit, the behavior-coupled city equilibrium can send more vehicles and different fragments through the treated corridor. In this replay, the strategy-intensity term is slightly adverse, so the replacement term itself does not rescue the sign.

The boundary condition is now explicit:

```text
routeguard050 actual-demand replacement alone:
  benefit_reversed

routeguard050 actual-demand replacement + r_outside >= 0.072537%:
  break-even or preserved

routeguard050 actual-demand replacement + observed r_outside = 0.375131%:
  benefit_preserved
```

This is a stronger manuscript result than a simple positive case. It shows that preserved benefit is conditional on measured outside-route intensity evidence and bounded exposure rebound. If the outside-intensity evidence fails to generalize to a full-background or multi-bottleneck setting, the city-scale sign remains reversed.

For manuscript framing, this should be written as a positive scientific finding even though the single-bottleneck replacement alone is not positive. The single-bottleneck experiment reveals the boundary instead of merely failing to reduce emissions:

```text
single-bottleneck microscopic benefit
  is necessary for mechanism validation
  but insufficient for city-scale preserved benefit.

city-scale preserved benefit requires:
  bounded exposure rebound
  sufficient outside intensity benefit
  sufficient deployment coverage across bottleneck exposure
```

This is more informative than a clean one-case positive result. It turns the paper from "does eco-driving work here?" into "under what physical and behavioral boundary conditions can microscopic low-carbon benefits survive city-scale feedback?"

After the accounting boundary, run the behavior-coupled deployment only for plausible cells. This stage includes both:

```text
emissions-intensity effect:
  equipped vehicles have lower outside-region CO2/km.

traffic-cost/capacity effect:
  the mixed fleet changes speed, discharge, queue or time loss, and all travelers
  may respond to the resulting MATSim cost/capacity correction.
```

Run three interpretations:

```text
intensity-only
cost-neutral
observed-cost
```

and use B3 as the default sign test, with B1/B2 added for mechanism attribution when needed.

### Stage G: Demand / Route-Cost Guard Boundary

Convert the break-even condition into a controlled boundary sweep:

| Sweep axis | Example values | Purpose |
|---|---|---|
| bottleneck coverage | 1, 3, 5, 10, weighted panel | identify coverage needed for preserved benefit |
| penetration/effect scaling | 25%, 50%, 75%, 100% or effect multipliers | test deployment scale and controller strength |
| route/cost guard | 0.0 to 1.0 | bound route redistribution and car-km rebound |
| demand guard | 0.0 to 1.0 | prevent induced non-car-to-car shifts |
| behavior level | B1, B2, B3 | attribute network, temporal and mode feedback |
| strategy | ordinary, aggressive, protected, calibrated protected variants | compare strategy families without overloading main text |

The key output should be a preserved-benefit boundary surface, not a single yes/no result.

### Stage H: Representative Multi-Bottleneck Panel

Use the Open Berlin citywide bottleneck census as the parent population. Select a weighted panel covering:

- signalized intersections;
- arterial bottlenecks;
- merge/weaving sections;
- bridge/narrow passages;
- commercial/activity-center corridors.

Aggregate by exposure:

- flow;
- delay/time loss;
- car-km exposure;
- activity-center exposure;
- bottleneck type weights.

This is the external-validity bridge from one canonical bottleneck to city-relevant deployment.

Status after the first executable panel gate:

```text
completed candidates:
  60333313
  -24242882
  -159081775
  4615457#0
  -4399488

weaker mild eco:
  weighted route-slice CO2 benefit survives
  weighted micro-region CO2 benefit survives
  but only 1/5 candidates are clean

balanced mild eco:
  weighted route-slice CO2 remains positive
  not eligible as the panel deployment candidate
```

This confirms that the coverage dimension is not only a scalar multiplier. Coverage also changes the mixture of bottleneck mechanisms. The boundary experiment therefore needs to track:

- coverage quantity: how much bottleneck exposure is treated;
- coverage composition: which bottleneck types are included;
- strategy transferability: whether the same controller remains clean across those types;
- weighting uncertainty: whether flow, delay and car-km weights lead to the same sign.

The existing-cutout expansion step has been completed. `4615457#0` and `-4399488` were route-gated, smoke-tested and passed through the same mixed-fleet SUMO strategy gate. The next step is to convert the five-candidate panel into coverage-weighted boundary inputs, then decide whether to run a panel-level MATSim reinjection or start the outside-Mitte new-cutout queue first.

## 6. Expected Manuscript Findings

The revised expected findings should be:

1. Micro benefits cannot be linearly extrapolated to city scale.
2. The coupling operator matters: static compression and time-windowed feedback can change sign and mechanism attribution.
3. Even directionally correct micro benefits can fail because of exposure/signal insufficiency.
4. City-scale reversal has multiple channels: induced car demand and route-distance/network-cost rebound.
5. A preserved city benefit is a boundary condition over coverage, penetration, micro-effect size, route/cost side effects and demand-management strength.
6. Discharge-protected eco-driving is best framed as a component of a conditional deployment package, not as a universal standalone fix.
