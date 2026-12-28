# Outside-Region Intensity Benefit Method Note

Status: manuscript-method note for Stage 2B and full hybrid deployment accounting.

## Definition

`r_outside` is the per-kilometre CO2 intensity benefit for eco-equipped vehicles outside the SUMO replacement micro-regions:

```text
r_outside =
1 - (CO2/km)_eco_outside / (CO2/km)_human_outside
```

Positive values mean that eco-equipped vehicles emit less CO2 per kilometre outside the SUMO micro-region. Negative values mean the strategy is adverse outside the treated region.

This quantity is not the SUMO micro-region benefit and it is not a MATSim behavioral input. It belongs to the emissions-accounting layer. MATSim supplies citywide exposure after route, departure-time and mode-choice feedback; `r_outside` changes the emissions intensity assigned to the outside-region exposure of eco-equipped vehicles.

## Computation From SUMO Route Slices

For each candidate bottleneck, strategy and penetration cell, split the fixed SUMO route slice into:

```text
micro-region edges:
  bottleneck / upstream / queue / controlled-region edges

outside-route-slice edges:
  route-slice edges outside the micro-region
```

Then compute:

```text
I_human_outside =
CO2_human_outside / VKT_human_outside

I_eco_outside =
CO2_eco_outside / VKT_eco_outside

r_outside_observed =
1 - I_eco_outside / I_human_outside
```

The fixed-route SUMO estimate is the first empirical source because it compares the same route-slice demand under human and eco-equipped driving. It captures whether the strategy produces a route-wide mild-eco intensity gain outside the treated micro-region or whether it creates outside-route side effects.

## Panel Aggregation And Sign Convention

Candidate-level tables use:

```text
outside_benefit_pct > 0  => beneficial
outside_benefit_pct < 0  => adverse
```

Some panel summary tables store outside-route CO2 as a strategy-vs-human delta:

```text
weighted_outside_route_slice_delta_CO2_pct < 0  => beneficial
```

For boundary accounting, the sign is converted to a positive benefit:

```text
observed_weighted_outside_benefit_pct =
- weighted_outside_route_slice_delta_CO2_pct
```

In the current five-candidate Open Berlin panel:

```text
weighted_outside_route_slice_delta_CO2_pct = -0.424788%
observed_weighted_outside_benefit_pct      = +0.424788%
candidate_mean_outside_benefit_pct         = +0.197919%
```

The weighted value is used as the primary panel boundary input because the panel is designed as a coverage-weighted experiment. The candidate mean is retained as a heterogeneity diagnostic.

## Three Constraints On r_outside

`r_outside` is not a free discount. It must be bounded by three sources.

### 1. SUMO Observed Evidence

Use SUMO non-micro route-slice or full-route CO2/km evidence as the empirical input:

```text
r_outside_observed =
1 - (CO2/km)_eco_non_micro_route_slice /
    (CO2/km)_human_non_micro_route_slice
```

This value is strategy-, penetration-, route-slice- and bottleneck-specific. It can be positive, neutral or adverse. A deployment claim must report this heterogeneity rather than applying a single optimistic value to the whole city.

### 2. Literature Plausibility Range

Compare `r_outside_observed` against conservative ranges reported for eco-driving, SPaT/GLOSA, queue-aware control, ACC/CACC, connected eco-driving or related fuel/CO2 interventions.

The literature range is not used to replace the SUMO measurement. It is a plausibility guard:

```text
if r_outside_observed is inside a conservative literature range:
  treat it as plausible for boundary accounting

if required r_outside is far above literature-supported values:
  report that the deployment boundary is not realistic under current evidence

if r_outside_observed exceeds literature expectations:
  downgrade to sensitivity analysis until validated on more routes/seeds/models
```

### 3. Break-Even Inversion

Use the MATSim B3 city rebound to compute the minimum outside benefit needed to cross zero:

```text
r_outside_required =
Delta E_city_stage2A /
E_corrected_outside_eligible
```

In the current proxy implementation:

```text
E_corrected_outside_eligible
approx corrected car-distance proxy
```

The comparison is:

```text
r_outside_observed
vs
r_outside_required
vs
r_outside_literature_range
```

Only when the observed value exceeds the required value and remains literature-plausible can Stage 2B be described as conditionally preserved.

## Current Panel Example

The five-candidate Open Berlin panel has:

```text
Stage 2A B3 city delta                    = +0.112405%
Stage 2A direction                        = benefit_reversed
weighted route-slice SUMO CO2 delta       = -0.568968%
weighted micro-region SUMO CO2 delta      = -1.805772%
required outside benefit                  = +0.115810%
observed weighted outside benefit         = +0.424788%
candidate-mean outside benefit            = +0.197919%
observed Stage 2B accounting city delta   = -0.299894%
candidate-mean accounting city delta      = -0.079695%
```

Interpretation:

```text
Stage 2A:
  micro-only traffic/cost feedback remains benefit_reversed.

Stage 2B:
  accounting becomes benefit_preserved only if measured outside-route
  CO2/km benefit is credited to corrected outside exposure.
```

This is conditional accounting preservation. It is not a universal proof that eco-driving reduces city emissions. The condition is that the measured outside-route intensity benefit holds over the exposed equipped fleet and that route/cost and demand rebound do not create additional unaccounted exposure.

## Manuscript Wording

Recommended wording:

> The outside-region benefit was not imposed as a free citywide discount. For each SUMO route slice, we estimated the CO2/km change on route segments outside the replacement micro-region and used this as the empirical `r_outside` input. We then compared the observed value with literature-plausible eco-driving benefit ranges and with the break-even value implied by the MATSim B3 rebound. Thus Stage 2B tests a quantified deployment boundary: whether the measured outside-route intensity gain is large enough to offset city-scale exposure rebound.

Avoid wording such as:

```text
eco-driving receives an assumed citywide emissions discount
```

Use instead:

```text
outside-region emissions accounting credits only the measured or bounded
CO2/km benefit for eco-equipped exposure outside SUMO replacement masks.
```
