# Theory Elevation for a Nature-Style Manuscript

Last updated: 2026-10-04

## Status of This Historical Theory Note

This document records the development of the V18-inspired hypotheses. Current
estimands and mathematical statements are given in
`THEORY_OPERATIONAL_DEFINITIONS.md`. In particular, the six-term decomposition
below is a conceptual list of mechanisms rather than an independently
identified additive emissions identity. Queue emissions already included in
SUMO totals are not added a second time. A microscopic benefit, discharge
protection and demand management are not universal necessary conditions for
an overall policy-package benefit. Their incremental contributions are tested
with explicit fixed-demand, adaptive-demand and policy-only comparisons.

The statistical seed-sensitive emissions boundary is distinct from traffic
metastability, and AMF measures effect amplification rather than resilience
unless recovery and service-loss evidence is separately established.

## Purpose

This note converts the current experiment package and the ideas distilled from `C:\Users\Liang\Desktop\V18.pdf` into a sharper theoretical manuscript spine. The goal is not to add another simulation result, but to elevate the paper from "a MATSim-SUMO eco-driving application" to a cross-scale theory of when microscopic low-carbon driving benefits are preserved, attenuated, amplified, or reversed at city scale.

## Central Theoretical Claim

Microscopic low-carbon driving creates a cross-scale benefit-preservation problem, not a linear scaling problem.

The common assumption is:

```text
vehicle-level smoothing benefit -> corridor benefit -> city emissions benefit
```

The paper should explicitly reject this linear extrapolation. The correct object is a boundary condition:

```text
microscopic benefit is preserved at city scale
only if
vehicle-level intensity gains exceed bottleneck, route, exposure and demand rebound.
```

In manuscript language:

> Low-carbon driving is not an emissions benefit by default. It is a resilience lever in a congested urban network. The same microscopic smoothing intervention can dampen stop-and-go waves, reduce per-vehicle CO2, or trigger a capacity/exposure rebound, depending on bottleneck discharge, network pressure, route redistribution and behavioral adaptation.

## From V18 to This Paper

V18 contributes four ideas that should be absorbed, but translated into this project's MATSim-SUMO framing:

1. Linear-extrapolation fallacy.
   V18 frames the target as breaking the assumption that AV eco-driving benefits scale linearly from micro trajectories to city emissions. In this paper, the broader object is low-carbon/eco-driving control, including automated, connected, guided or calibrated driver-behavior strategies.

2. Capacity-smoothness trade-off.
   V18 emphasizes that smoothing can increase effective start-up headway and reduce saturation discharge at static urban bottlenecks. This aligns directly with our SUMO bottleneck evidence and the need for discharge protection.

3. Phase and bifurcation structure.
   V18 uses low-saturation, metastable and oversaturated zones. In this paper, the equivalent is an effective domain, a seed/topology-sensitive transition domain, and a rebound/bifurcation domain.

4. Resilience leverage and forensic verification.
   V18's "resilience leverage" idea should be used to explain why small microscopic changes can have large system effects near capacity. Its MFD hysteresis and patient-zero logic maps directly to our planned Fig. 5 physical-evidence layer.

The key extension beyond V18 is the city-behavior layer. V18 is mainly a traffic-flow and AV-control theory. Our paper adds the MATSim layer:

```text
SUMO: microscopic physics and emissions intensity
MATSim: route, departure-time, mode and exposure response
```

Therefore the final theory is not only capacity-smoothness. It is:

```text
capacity-smoothness trade-off
+ exposure/behavioral rebound
+ deployment-boundary control
```

## The Cross-Scale Benefit Preservation Inequality

Define the total city emissions change as:

```text
Delta E_city =
    Delta E_micro_intensity
  + Delta E_bottleneck_queue
  + Delta E_route_redistribution
  + Delta E_exposure_rebound
  + Delta E_outside_intensity
  + Delta E_policy_guard
```

Where:

- `Delta E_micro_intensity` is the local vehicle-level emissions-intensity change measured by SUMO in the treated micro-region.
- `Delta E_bottleneck_queue` is the penalty from discharge loss, queues, spillback, waiting and low-speed crawling.
- `Delta E_route_redistribution` is the emissions change from changed route distances and network loading.
- `Delta E_exposure_rebound` is the change in total car exposure, including induced car trips, car-km and changed micro-region traversals.
- `Delta E_outside_intensity` is the measured or bounded CO2/km change outside the micro-region for equipped travel.
- `Delta E_policy_guard` is the effect of parking/access/pricing/demand-management support that bounds induced car exposure or route-cost side effects.

For positive-benefit notation, define:

```text
B_micro = -Delta E_micro_intensity
B_outside = -Delta E_outside_intensity
G_policy = -Delta E_policy_guard
R_queue = Delta E_bottleneck_queue
R_route = Delta E_route_redistribution
R_exposure = Delta E_exposure_rebound
```

The city-scale benefit is preserved only when:

```text
B_micro + B_outside + G_policy
>
R_queue + R_route + R_exposure
```

This is the manuscript's core theoretical inequality.

It reframes the paper's findings:

- A clean SUMO micro benefit is necessary but not sufficient.
- A larger micro benefit does not guarantee preservation if exposure rebound grows.
- Low penetration does not guarantee preservation if the microscopic benefit weakens faster than rebound falls.
- Policy-cost and demand-management experiments are not cosmetic add-ons; they estimate the right-hand side of the preservation inequality.

## Semi-Analytical Traffic-Flow Layer

Let `S` denote smoothing/control intensity. V18's traffic-flow logic can be translated into a compact analytical layer:

```text
tau(S) = tau_0 + f(S),  with f'(S) >= 0
```

Here `tau(S)` is the effective discharge headway or start-up response time at the bottleneck. Smoother or more cautious control can reduce acceleration intensity but may increase headway.

If bottleneck capacity is approximately:

```text
C_b(S) = 1 / tau(S)
```

then:

```text
Delta C_b ~= - Delta tau / tau^2
```

This is the physical core of the capacity-smoothness trade-off.

Queue accumulation is governed by:

```text
dQ/dt = arrivals - departures, with Q >= 0
departures = min(sending ability, effective capacity, downstream receiving ability)
```

When the demand-capacity ratio:

```text
rho = D / C_b
```

approaches one, a small capacity loss can create a large queue and delay penalty. A generic amplification factor can be represented as:

```text
G_queue(rho) ~ 1 / (1 - rho)
```

near the critical region, with spillback creating a discontinuous jump once queues block upstream links or junctions.

This gives the physical statement:

```text
Delta E_city < 0
if
emissions-intensity benefit dominates queue/exposure amplification.

Delta E_city > 0
if
queue/exposure amplification dominates emissions-intensity benefit.
```

The exact function need not be claimed as universal. The paper should present it as a semi-analytical mechanism that explains the simulation phase map and guides falsifiable tests.

## Three Regimes

The paper should use a three-regime theory, inspired by V18 but adapted to the MATSim-SUMO evidence.

### Regime I: Low-Leverage / Under-Critical

Demand is below effective capacity. Interactions are weak and queues are short.

Expected behavior:

- microscopic smoothing can reduce per-vehicle intensity;
- city-scale change is small because exposure is limited;
- MATSim behavior may absorb the perturbation without large mode or route shifts.

Manuscript interpretation:

> In under-critical conditions, eco-driving may be locally clean but systemically low-leverage. It cannot be assumed to produce large citywide reductions because too few vehicles are exposed to a binding bottleneck.

### Regime II: Metastable / Seed-Sensitive Transition

Demand is near bottleneck capacity. The system is sensitive to topology, route choice, signal timing, behavioral adaptation and stochastic seed.

Expected behavior:

- small changes in discharge or route cost can flip the city sign;
- policy-cost boundary results become non-monotonic;
- multiple seeds are required;
- majority-preserved and all-seed-preserved thresholds differ.

Direct evidence in the current package:

```text
policy-cost offsets -0.0525 to -0.0575:
2/3 seeds preserved, seed-unstable

offset -0.0600:
3/3 seeds preserved
```

Manuscript interpretation:

> Near the benefit-preservation boundary, the same intervention is not deterministically beneficial or harmful. Behavioral adaptation turns microscopic benefit preservation into a stochastic stability problem.

### Regime III: Oversaturated / Bifurcation

Demand exceeds effective capacity or spillback couples local bottlenecks into a network-wide state change.

Expected behavior:

- small headway/capacity penalties can cause queue spillback;
- MFD curves may show premature breakdown and hysteresis;
- patient-zero links or short links can trigger network-level collapse;
- low-carbon control becomes a resilience lever: it can either dampen waves or accelerate breakdown.

Manuscript interpretation:

> In oversaturated conditions, the sign of eco-driving is governed by network state, not by vehicle-level smoothness alone. The intervention can become a system-level perturbation source.

## Resilience Leverage and AMF

V18's "resilience leverage" concept can be formalized with the AMF already used in this project.

Define:

```text
AMF = Delta E_city / Delta E_SUMO_fixed_route
```

For a microscopic benefit, `Delta E_SUMO_fixed_route < 0`.

Interpretation:

- `AMF > 1`: benefit amplified at city scale.
- `0 < AMF < 1`: benefit preserved but attenuated.
- `AMF ~= 0`: benefit absorbed.
- `AMF < 0`: benefit reversed into city-scale harm.

This turns AMF into more than a diagnostic ratio. It is a cross-scale resilience-leverage index:

```text
AMF = how the city transforms a microscopic emissions signal.
```

The V5 panel result is a strong example:

```text
SUMO weighted route CO2 = -0.686596%
SUMO weighted micro CO2 = -1.324006%
MATSim B3 city proxy = +0.158806%
AMF = -0.231294
direction = benefit_reversed
```

This result is manuscript-grade because it shows that a broader, type-covered real-road panel can have a beneficial fixed-route microscopic signal and still reverse after full behavior feedback.

## Spatial-Temporal Decoupling as a Constructive Design Principle

V18 proposes spatial-temporal decoupling: smooth on links, protect discharge at nodes. This should become the paper's constructive mechanism, but extended to the city layer.

### Layer 1: Link Interior

Goal: reduce high VSP, unnecessary acceleration and speed oscillation.

Candidate strategies:

- mild trip-wide eco-driving;
- queue-aware smoothing away from queue heads;
- CAV/ACC smoothing where safety gates pass.

### Layer 2: Node / Bottleneck / Queue Head

Goal: protect discharge and saturation flow.

Design principle:

```text
if vehicle is at queue head, signal discharge zone, merge throat or critical bottleneck:
    use Capacity-Max / discharge-protected behavior
else:
    allow smoothing
```

The key is not "more smoothing". It is location- and state-conditioned smoothing.

### Layer 3: Hysteresis and State Memory

Avoid chattering between smoothing and discharge modes by using dual thresholds:

```text
enter protection when speed < v_low or queue length > q_high
exit protection only when speed > v_high and queue length < q_low
```

This provides a mechanism-based reason to add hysteresis to future protected controllers.

### Layer 4: City Deployment Boundary

Even a discharge-protected local controller can fail at city scale if it attracts extra car exposure or longer route distance. Therefore spatial-temporal decoupling must be paired with deployment constraints:

- parking/access/pricing generalized-cost support;
- car-demand neutrality for baseline non-car users;
- route-cost guard against excessive rerouting;
- coverage control over which bottlenecks receive treatment.

Manuscript phrasing:

> Discharge protection solves the bottleneck-physics part of the problem; it does not by itself solve the city-behavior part. City-scale preservation requires discharge-protected control plus exposure-neutral deployment.

## Forensic Verification Layer

To make the theory credible for a Nature-level paper, the simulation must not look like a black box. V18's forensic-verification idea should become a dedicated evidence module.

### MFD Hysteresis

Plot flow-density or production-accumulation curves for:

- human baseline;
- clean microscopic strategy;
- reversed B3 city response;
- policy-cost preserved boundary case.

Expected physical evidence:

- reversed cases show earlier MFD breakdown or larger hysteresis loops;
- preserved cases show narrower hysteresis or delayed breakdown;
- near-boundary cases show seed-sensitive loops.

### Patient-Zero Bottleneck Tracing

Identify links or junctions where the earliest large residual appears:

```text
residual delay = corrected delay - baseline delay
residual queue = corrected queue - baseline queue
residual outflow = corrected outflow - baseline outflow
```

Rank by time of onset and downstream impact. The goal is to show that reversal starts from identifiable bottleneck/corridor mechanisms, not random model noise.

### Spillback and Exposure Decomposition

For each candidate or panel:

```text
Delta E_city =
    strategy intensity term
  + micro exposure term
  + route-distance term
  + outside-intensity term
  + mode/demand term
```

This decomposition links physical failure to behavioral failure.

## What Counts as a Breakthrough

The paper should not claim that it invents the best eco-driving controller. The stronger breakthrough is:

> a cross-scale theory and empirical validation of when microscopic low-carbon driving benefits survive city-scale traffic physics and behavioral adaptation.

The publishable theoretical contributions are:

1. Cross-scale benefit preservation inequality.
2. Capacity-smoothness mechanism connecting headway, discharge and queue amplification.
3. AMF as a resilience-leverage index.
4. Three-regime phase structure: low-leverage, metastable transition, oversaturated bifurcation.
5. Spatial-temporal decoupling plus exposure-neutral deployment as the constructive design principle.
6. Forensic verification using MFD hysteresis, patient-zero bottleneck tracing and exposure decomposition.

## Mapping to Current Results

### Already Supported

- Linear extrapolation fails: V5 SUMO panel benefit reverses under MATSim B3.
- Behavior feedback matters: B1/B2/B3 attribution locates the sign change at full behavior/mode-exposure layer.
- Policy-cost boundary is stochastic: `-0.0525` to `-0.0575` is seed-unstable; `-0.0600` is all-tested-seed preserved.
- Bottleneck-type transferability matters: signal/intersection candidate is strongly positive; bridge/narrow-passage reserve is adverse.
- Outside-intensity is not a free discount: V5 observed outside evidence is adverse.

### Partly Supported

- Capacity-smoothness mechanism is supported by SUMO route/micro CO2 and discharge metrics, but headway/discharge estimation should be made more explicit.
- Three-regime theory is supported by synthetic pressure cells and policy-cost seeds, but a figure should align all experiments into one conceptual phase map.
- Spatial-temporal decoupling is implemented in early controllers, but a second-generation hysteresis controller is not yet the main positive result.

### Still Needed for a Stronger Nature Submission

- MFD hysteresis evidence for preserved vs reversed cases.
- Patient-zero link/corridor tracing for the V5 B3 reversal.
- A compact derivation or Methods box for the capacity-smoothness inequality.
- A figure that maps V5 real-road results and policy-cost boundary onto the three-regime phase diagram.

## Proposed High-Level Figure Reframing

### Fig. 1: Linear Extrapolation Fallacy

Show why micro vehicle emissions cannot be linearly extrapolated to city emissions.

Core visual:

```text
vehicle smoothing -> bottleneck discharge -> city behavior -> emissions boundary
```

### Fig. 2: Cross-Scale Coupling Operator

Show SUMO as the microscopic physics/emissions layer and MATSim as the behavioral exposure layer.

### Fig. 3: Capacity-Smoothness Trade-Off

Show `S -> tau(S) -> C_b(S) -> Q(t)` and measured SUMO evidence.

### Fig. 4: Phase Map / Benefit-Preservation Boundary

Axes can combine:

- network pressure or demand-capacity ratio;
- smoothing/discharge loss or policy-cost support;
- color: AMF / city emissions delta.

Mark:

- preserved;
- absorbed;
- seed-unstable transition;
- reversed.

### Fig. 5: Forensic Physical Evidence

Current v1 package:

```text
06_figures_and_tables/fig5_physical_forensics/
```

This package already supports a summary-level physical-forensic claim:

- the candidate-level SUMO panel exposes the capacity-smoothness trade-off;
- the same V5 micro input is preserved under B1/B2 but reversed under B3;
- the policy-cost boundary has a seed-sensitive transition band;
- outside-route intensity is below the break-even requirement.

Numerically, for `trip_wide_mild_eco_weaker_p100`, `5/9` real-road
bottleneck candidates reduce micro-region CO2, `8/9` preserve or improve peak
outflow, and `4/9` do both. This is the current empirical bridge between the
capacity-smoothness theory and the city-scale preservation inequality.

Current v2 temporal package:

```text
06_figures_and_tables/fig5_temporal_forensics/
```

This package adds edgeData time-series evidence. It shows that the V5 strategy
changes the production-accumulation proxy trajectory, creates role-specific
queue-pressure spikes, and produces detectable patient-zero adverse onsets in
the fixed-route SUMO panel. The current numerical anchors are:

- MFD/proxy loop area: human `41.709804`, eco strategy `17.641828`;
- weighted queue/spillback proxy peaks: upstream `+100.824368 s`, cluster/core
  `+4.050783 s`, downstream `+102.945073 s`, all-micro `+172.693477 s`;
- patient-zero adverse onsets detected in `7` candidates, earliest normalized
  onset at `4615457#0`, upstream edge `338573434#1`, minute `1.0`.

Current v3 lane/FCD package:

```text
06_figures_and_tables/fig5_lane_fcd_forensics/
```

This package adds the first lane-level and FCD trajectory hardening layer. It
uses the existing Berlin-Mitte five-candidate FCD subset, comparing
`human_baseline` with `trip_wide_mild_eco_weaker_p100`. The numerical anchors
are:

- `5/5` candidates have complete human/strategy lane and FCD outputs;
- `4/5` candidates cross a lane-level adverse queue-front threshold
  `delta(queue proxy) >= 30 s`;
- `5/5` candidates have a matching FCD vehicle trace on the onset or peak
  lane/time window;
- maximum lane-level delta queue proxy is `226.99 s` on candidate `60333313`,
  downstream lane `82654055#0_2`;
- weighted cluster FCD diagnostics show high-VSP share `-18.090` percentage
  points, idle/low-speed share `-0.020` percentage points and mean speed
  `+2.679 m/s`;
- the earliest lane-level onset is at `4615457#0`, minute `6.0`, downstream
  lane `341080390_0`, with delta queue proxy `48.87 s`.

This is the clearest physical expression of the linear-extrapolation fallacy.
The local trajectory-intensity signature can improve while queue-front burden
appears at the lane level. In the preservation inequality, this means
`B_micro` can grow at the same time as `R_queue` grows; city benefit depends on
the balance, not on either term alone.

Current v4 V5 full-panel lane/FCD package:

```text
06_figures_and_tables/fig5_v5_full_panel_lane_fcd_forensics/
```

The v4 package assembles lane/FCD outputs for all `9` V5 candidates from the
original source strategy-gate packages. No SUMO rerun is required. It confirms:

- `9/9` candidates are ready for lane/FCD reuse;
- `4/9` candidates cross the lane-level adverse queue-front threshold;
- `9/9` candidates have a matching FCD vehicle trace on the onset or peak
  lane/time window;
- maximum lane-level delta queue proxy remains `226.99 s` on `60333313`;
- weighted cluster FCD diagnostics show high-VSP share `-8.459` percentage
  points, idle/low-speed share `+0.081` percentage points and mean speed
  `+1.167 m/s`.

This upgrades the physical theory from a subset demonstration to a V5-panel
claim. The theory-relevant conclusion is unchanged but more defensible:
`B_micro` and `R_queue` can move in opposite directions at the same time. A
trajectory-level improvement is therefore a necessary but insufficient
condition for city-scale benefit preservation.

Interpretation boundary: v2 is SUMO edgeData temporal evidence and v3/v4 are
lane/FCD mechanism-hardening evidence. They are still not a calibrated
full-city MFD or a final-census-panel proof if the panel definition changes.

Remaining hardening layer:

- regenerate lane/FCD outputs only if the final Open Berlin census panel
  changes beyond V5;
- build a calibrated MFD hysteresis loop rather than only a
  production-accumulation proxy;
- connect lane/FCD queue-front timing to the route/exposure decomposition time
  series.

### Fig. 6: Deployment Boundary

Real-road policy-cost seed boundary:

```text
-0.0525 to -0.0575: majority-preserved, seed-unstable
-0.0600: all-tested-seed preserved
```

### Fig. 7: Transferability and Policy Roadmap

Use bottleneck-type panel:

- arterial;
- signal/intersection;
- merge/ramp;
- commercial/activity center;
- bridge/narrow passage.

The headline should be:

```text
benefit is type-conditioned and deployment-boundary dependent
```

## Draft Abstract Spine

> Low-carbon driving strategies are commonly evaluated at the vehicle or corridor scale, where smoother trajectories can reduce acceleration and emissions intensity. We show that this microscopic benefit is not a sufficient condition for city-scale decarbonization. In a coupled SUMO-MATSim framework, microscopic trajectory control changes bottleneck discharge and local emissions intensity, while city agents respond through route, departure-time and mode choices. This creates a cross-scale benefit-preservation boundary. A real-road Open Berlin bottleneck panel shows that a fixed-route SUMO emissions benefit can reverse into a city-scale emissions increase after full behavioral adaptation. The sign is governed by a capacity-smoothness trade-off, bottleneck-type transferability, exposure rebound and deployment support. Policy-cost seed sweeps reveal a stochastic transition band rather than a deterministic threshold, while an adverse bridge/narrow-passage case shows that the same mild eco-driving profile can fail before city feedback is even activated. These results imply that low-carbon driving should be treated as a resilience lever: it preserves city-scale emissions benefits only when discharge protection and exposure-neutral deployment conditions jointly hold.

## 2026-06-30 Theoretical Refinement

The paper's theory should now be written as a measurable decomposition rather
than as a qualitative warning.

```text
Delta E_city =
  - B_micro
  - B_outside
  - G_policy
  + R_queue
  + R_route
  + R_exposure
```

This decomposition gives each model a specific role:

- SUMO estimates `B_micro` and the physical part of `R_queue`.
- MATSim estimates `R_route` and `R_exposure`.
- Outside-route SUMO/literature/break-even analysis estimates `B_outside`.
- Policy-cost, parking/access and demand-management scenarios estimate
  `G_policy`.

The current random-seed policy-cost evidence should be described as a
stochastic stability boundary. It is enough for the main claim that the
transition band is seed-sensitive. It is not enough to claim a literal monetary
or deterministic threshold without additional translation and seed expansion.

The MFD language should be sharpened. The current edgeData temporal figure is
best described as a production-accumulation or MFD-style proxy. A calibrated
MFD claim requires a region-level accumulation-production calculation over a
well-defined urban reservoir. Until then, the physical-forensics argument
should lean on the combined evidence: edgeData temporal proxy, lane-level
queue-fronts, FCD patient-zero traces, discharge/outflow metrics and MATSim
exposure decomposition.

The next theoretical figure should therefore be a preservation-inequality
decomposition: place the measured V5 terms on the left and right sides of the
inequality and show which term flips the city sign under B3.

This figure package now exists:

```text
06_figures_and_tables/fig5_preservation_inequality_decomposition/
```

Key numerical bridge:

```text
B_micro fixed-route input      = -0.686596% city-proxy component
R_route/B1 attenuation         = +0.542626%
R_departure/B2 increment       = +0.130524%
R_mode/full-behavior increment = +0.172252%
final B3 city response         = +0.158806%
```

The package also records that observed weighted outside-route benefit is
`-3.331814%`, below the required `+0.163555%`, and that the first
all-tested-seed preserved policy-cost offset is `-0.0600`. This closes the
theoretical loop: a real micro benefit exists, but the city sign is governed by
the balance of benefit, queue, route, exposure and deployment-support terms.
