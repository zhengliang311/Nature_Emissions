# Theory and Figure Validity Audit

Last updated: 2026-10-04

## Current Scientific Corrections

This file is an internal evidence audit. Current mathematical definitions are in
`THEORY_OPERATIONAL_DEFINITIONS.md`; the older discussion below records the
exploratory interpretation.

- `prepare_v5_preservation_inequality_decomposition.py:build_city_waterfall`
  subtracts local SUMO percentages from urban proxy percentages. The first
  increment has no common emissions denominator, and nested city variants
  also require their paired baseline totals. Replot as separate comparisons
  until common-mass counterfactuals are available; the existing waterfall is
  not additive causal attribution.
- A mean of local percentage effects is not the percentage change in summed
  emissions unless its weights equal the corresponding baseline emissions
  shares. Census ranking weights do not establish this equality.
- `sampledSeconds / duration` is a legitimate local mean-accumulation
  estimator under the output's counting convention. The conceptual problem
  with the existing urban interpretation is aggregation of disconnected
  cutouts and aligned relative times, not that every local formula is wrong.
- Waiting time and time loss overlap. Their sum may be retained as an
  explicitly defined screening index but is neither queue length nor an
  additive measure of lost time. Queue length and spillback require spatial
  or vehicle-count observations.
- An arbitrary polygon closure of a temporal curve does not establish
  hysteresis. Compare loading/unloading branches on common accumulation
  support, with spatial density heterogeneity and common region boundaries.
- Earliest trajectory divergence is a localization result; controlled
  changes at that location are needed to test a causal propagation account.
- Three of three tested seeds preserving benefit describes the sample, not
  a population success probability of one. A sign change in emissions is
  distinct from a bifurcation in traffic dynamics.

These are interpretation and estimator requirements for the new experiments.
Existing data and plots remain as historical exploratory records; this update
does not assert that their raw simulation outputs are corrupted.

## Purpose

This audit answers three immediate manuscript questions:

1. Should the random-seed policy boundary continue now?
2. Are the macro/basic diagrams consistent with classic traffic-flow concepts?
3. Which physical-mechanism figures are already manuscript-ready, and which are
   still proxies or conceptual diagrams?

## Seed Boundary Status

The current random-seed policy-cost boundary is strong enough for the main
qualitative claim:

```text
car_mode_constant_offset -0.0525: 2/3 seeds preserved
car_mode_constant_offset -0.05375: 2/3 seeds preserved
car_mode_constant_offset -0.0550: 2/3 seeds preserved
car_mode_constant_offset -0.0575: 2/3 seeds preserved
car_mode_constant_offset -0.0600: 3/3 seeds preserved
```

Interpretation:

- The boundary is a stochastic transition band, not a deterministic threshold.
- The useful manuscript result is that near the benefit-preservation boundary,
  MATSim behavioral feedback can flip the city sign across seeds.
- The first all-tested-seed preserved offset is `-0.0600` utility for the
  current V5 panel and seed set.

Decision:

- Do not continue seed sweeps as the next priority.
- Continue only if the paper needs a precise policy threshold or reviewer-facing
  confidence interval.
- If continued later, use 10 seeds at `-0.055`, `-0.0575`, `-0.060` and
  `-0.0625`, and report majority-preserved, all-seed-preserved and uncertainty
  bands.

## Macro Fundamental Diagram Validity

The current Fig. 5 temporal package should not be described as a calibrated
classical full-city MFD. It is a SUMO edgeData temporal forensic proxy.

Current available package:

```text
06_figures_and_tables/fig5_temporal_forensics/
```

What it measures:

- fixed-route SUMO edgeData over selected micro-region roles;
- production-accumulation-style proxy loops;
- queue/spillback proxy peaks;
- patient-zero edge onset timing.

What it does not yet measure:

- a calibrated citywide MFD over a complete urban region;
- true region-level accumulation and production from all vehicles in a
  homogeneously defined network reservoir;
- preserved-versus-reversed MFD hysteresis under MATSim-equilibrated full city
  demand.

Allowed manuscript language:

```text
production-accumulation proxy
MFD-style physical forensic proxy
edgeData temporal loop
traffic-flow evidence consistent with hysteresis and spillback mechanisms
```

Avoid until computed:

```text
calibrated full-city MFD
classical MFD proof
network-wide MFD hysteresis area
```

If a classical MFD is needed later, compute it from a clearly bounded network
region with consistent time aggregation:

```text
accumulation = vehicle-hours in region / interval hours          [veh]
production   = vehicle-km in region / interval hours             [veh-km/h]
density      = accumulation / lane-km                           [veh/lane-km]
flow         = production / lane-km                             [veh/h/lane]
boundary outflow and trip completions are reported separately
```

Then compare loading and unloading trajectories for human, control, reversed
B3, and policy-preserved cases.

## Conceptual Physical Diagrams

The conceptual figures are valid if they are labelled as theory-guided
mechanism diagrams based on classic traffic-flow ideas.

### Capacity-Smoothness Trade-Off

Classic basis:

- smoother or more cautious driving can reduce acceleration and high-power
  operation;
- at a bottleneck, effective start-up headway or reaction time can increase;
- saturation flow is approximately inverse to discharge headway:

```text
s ~= 3600 / h
```

- capacity loss becomes nonlinear when demand approaches capacity.

Recommended notation:

```text
tau(S) = tau_0 + f(S)
C_b(S) ~= 1 / tau(S)
dQ/dt = arrivals - departures, with Q >= 0
departures depend on sending, service and downstream receiving capacity
```

Use this as a semi-analytical explanation, not as a universal fitted law.

### Queue Amplification Near Capacity

Classic basis:

- as `rho = D / C` approaches 1, delay becomes highly sensitive to small
  capacity or demand changes;
- once queues spill back into upstream links or junctions, the response can
  jump rather than change smoothly.

Recommended language:

```text
near capacity, the city transforms a small local traffic-cost signal into a
large route, time and exposure response
```

### Three-Regime Phase Map

The three-zone figure is conceptually aligned with traffic-flow and resilience
ideas:

1. Under-critical / low-leverage:
   local benefits exist but city exposure is too small for a large effect.
2. Metastable / seed-sensitive:
   route, time and mode adaptation can flip the sign across seeds.
3. Over-critical / bifurcation:
   spillback, queue propagation and exposure rebound dominate vehicle-level
   smoothing.

The figure should not claim an exact mathematical phase transition unless the
regime boundaries are estimated with systematic demand/capacity and seed
experiments.

## Physical Forensics Status

### Fig. 5 v1 Summary Package

```text
06_figures_and_tables/fig5_physical_forensics/
```

Use:

- summary-level link between V5 weighted panel, B1/B2/B3 behavior, outside
  intensity and policy-cost boundary.

Manuscript status:

- ready as a synthesis input;
- not a direct lane-level physical proof by itself.

### Fig. 5 v2 Temporal Package

```text
06_figures_and_tables/fig5_temporal_forensics/
```

Use:

- edgeData production-accumulation proxy;
- queue/spillback proxy time series;
- patient-zero edge onset.

Manuscript status:

- ready as MFD-style temporal forensics;
- label as proxy, not calibrated MFD.

### Fig. 5 v3 Lane/FCD Subset

```text
06_figures_and_tables/fig5_lane_fcd_forensics/
```

Use:

- five-candidate Berlin-Mitte lane and FCD hardening;
- queue-front and patient-zero vehicle traces.

Manuscript status:

- ready as trajectory-level mechanism evidence;
- scope is a five-candidate subset.

### Fig. 5 v4 V5 Full-Panel Lane/FCD

```text
06_figures_and_tables/fig5_v5_full_panel_lane_fcd_forensics/
```

Use:

- nine-candidate V5 lane/FCD evidence;
- 4/9 lane queue-front signals;
- 9/9 patient-zero traces;
- weighted high-VSP decrease with small idle increase and higher speed.

Manuscript status:

- current strongest Fig. 5 physical-forensics asset;
- supports the claim that `B_micro` and `R_queue` can move in opposite
  directions at the same time.

## Figure 6 Policy Boundary Status

Current package:

```text
06_figures_and_tables/fig6_real_road_policy_cost_boundary/
```

Use:

- stochastic policy-cost transition band;
- majority-preserved and all-tested-seed preserved boundaries.

Manuscript status:

- ready for the qualitative deployment-boundary claim;
- not enough for a literal pricing/toll recommendation without translating
  utility offset into money, parking cost, access restriction or schedule cost.

## Theory Tightening for the Manuscript

The paper should present a clear hierarchy:

```text
vehicle-level:
  smoothing -> lower high-VSP / acceleration / sometimes lower CO2

bottleneck-level:
  smoothing or control -> discharge, headway, queue, waiting, spillback deltas

city-level:
  travel-cost/capacity deltas -> route/departure/mode/exposure response

accounting-level:
  replacement-style E_city -> preserved, attenuated, amplified or reversed
```

The manuscript should avoid the simplified claim:

```text
micro benefit -> city benefit
```

and use:

```text
micro benefit is preserved only when the benefit-preservation inequality holds
```

## Next Manuscript-Grade Work

The next theory-strengthening task should be a preservation-inequality
decomposition package, not another small seed sweep:

```text
V5 panel
    -> B_micro from SUMO route/micro CO2
    -> R_queue from edgeData/lane/FCD queue-front and discharge metrics
    -> R_route from MATSim car-km and route-distance change
    -> R_exposure from mode/car-trip/mask exposure change
    -> B_outside from outside-intensity evidence
    -> G_policy from policy-cost seed boundary
```

This package can become a Methods/Results bridge figure showing exactly why
the city sign flips and what conditions are required to prevent the flip.

