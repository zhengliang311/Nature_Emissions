# MATSim Synthetic City Fallback Specification

Status: design specification only. No MATSim network, population, config, or run output has been generated in this step.

## Role In The Research Package

The synthetic city is not a named real city and should not replace Open Berlin as the realistic case unless Open Berlin blocks progress. Its role is to provide a controlled mechanism sandbox for:

- behavior feedback ablation,
- demand x smoothing x penetration phase diagrams,
- AMF calculation,
- first MATSim-SUMO coupling prototypes,
- fallback progress if Open Berlin download/build/mapping is delayed.

Short framing:

```text
Open Berlin = realism and Berlin continuity.
Synthetic city = controlled mechanism isolation.
Berlin-Mitte bridge = interface prototype, not a full city.
```

## Minimum Scientific Claim It Can Support

The synthetic city can support mechanism claims:

```text
In an adaptive transport system, micro-level low-carbon driving can be amplified, dampened or reversed by route, departure-time and mode feedback.
```

It cannot by itself support a calibrated Berlin policy claim. Any result from this fallback must be framed as a controlled mechanism result unless later reproduced in Open Berlin.

## Prototype Name

Use the internal name:

```text
synthetic_high_density_grid_v1
```

Target directory when implementation is approved:

```text
04_simulation_assets/matsim/synthetic_high_density_grid_v1/
```

Recommended generated files:

```text
network.xml
population.xml
facilities.xml
vehicles.xml
transitSchedule.xml
transitVehicles.xml
config.xml
scenario_manifest.md
```

Implementation checklist:

`04_simulation_assets/MATSIM_SYNTHETIC_CITY_IMPLEMENTATION_CHECKLIST.md`

Generator design:

`04_simulation_assets/MATSIM_SYNTHETIC_CITY_GENERATOR_DESIGN.md`

## City Topology

### Network

Start with a high-density grid because it matches the main experiment matrix city type `high_density_grid`.

| Element | Draft value | Purpose |
|---|---:|---|
| Grid size | 15 x 15 nodes | Large enough for rerouting, small enough for fast iteration |
| Link length | 250 m | Urban short-link regime |
| Main lanes | 1 lane per direction | Easier to expose capacity loss and spillback |
| Arterial corridor | central east-west corridor | Controlled bottleneck and micro-region |
| Parallel alternatives | 2 to 4 nearby east-west corridors | Route choice can relieve or amplify congestion |
| Signalized nodes | all grid intersections in central 9 x 9 area | Short-link stop-and-go and queue interactions |
| Peripheral connectors | outer ring links with higher speed/capacity | Avoid all demand collapsing onto one path |

Coordinate convention:

```text
x = column_index * 250 m
y = row_index * 250 m
origin = southwest corner
```

### Bottleneck And Micro-Region

Define one primary micro-region for coupling and physics diagnostics:

```text
micro_region_id = central_bottleneck_corridor
rows = 7
columns = 5 to 9
primary direction = east-west
```

The bottleneck should be created by one of these controlled mechanisms:

| Bottleneck type | First-pass choice | Why |
|---|---|---|
| Lane drop | yes | Clean capacity-smoothness test |
| Short green / signal bottleneck | yes | Matches SUMO discharge mechanism |
| Low-speed segment | no for first pass | Confounds smoothing with free-flow speed |
| Curb friction | supplementary only | Useful later for E24 |

Recommended first-pass bottleneck:

```text
One central eastbound link pair has effective capacity 60-70 percent of upstream arterial capacity.
The downstream signal is timed to create a repeatable discharge phase.
```

## Population And Demand

### Activities

Use simple home-work-home tours first:

```text
home -> work -> home
```

Optional later tours:

```text
home -> work -> shop -> home
home -> education -> home
```

### Synthetic Zones

| Zone type | Location | Role |
|---|---|---|
| Residential west | west side of grid | morning eastbound demand |
| Residential east | east side of grid | counterflow demand |
| CBD center | central 5 x 5 grid | main work destination |
| Secondary employment | north and south corridors | creates route and destination dispersion |
| Transit spine access | along central corridor | enables mode competition |

### Demand Levels

Use three demand scales aligned with the paper matrix:

| Level | Scale | Interpretation |
|---|---:|---|
| low | 0.7 | below critical, smoothing should mostly help |
| near-critical | 1.0 | main transition regime |
| high | 1.1 to 1.2 | backfire/spillback stress regime |

Agent counts should be selected after a quick MATSim runtime check. First implementation can start with:

```text
1,000 agents for smoke test
5,000 agents for mechanism runs
10,000 agents only after stable
```

## Modes

Minimum mode set:

| Mode | Purpose |
|---|---|
| car | primary mode affected by eco-driving and bottleneck capacity |
| pt | mode feedback and transit buffer sensitivity |
| walk_bike | outside option for short trips and mode-share stability |

Transit can initially be abstracted as a fixed-speed line along the central corridor plus north-south feeders. The first version does not need a highly realistic transit network; it only needs a credible alternative with tunable generalized cost.

PT levels for later sensitivity:

| PT level | Design |
|---|---|
| degraded | lower frequency, longer access/egress penalty |
| baseline | moderate headway and generalized cost |
| improved | higher frequency or lower access/egress penalty |

## Behavior Switches

These switches are the main reason the synthetic city exists.

| Switch set | Route choice | Departure-time choice | Mode choice | Experiment use |
|---|---|---|---|---|
| B0 no feedback | off | off | off | E18 no behavior feedback |
| B1 route only | on | off | off | E19 route feedback decomposition |
| B2 route + departure | on | on | off | intermediate mechanism check |
| B3 full behavior | on | on | on | E20 full feedback decomposition |

Implementation note:

The exact MATSim strategy names should be chosen after the MATSim version is fixed. This spec defines the behavioral degrees of freedom, not final Java/config syntax.

## Coupling Modes To Support

The synthetic city should support the four main coupling comparisons:

| Coupling mode | Synthetic implementation meaning |
|---|---|
| MATSim-only | all links use MATSim QSim and static/memory travel times |
| MATSim-to-SUMO | converged MATSim demand is exported to the micro-region for SUMO postprocessing |
| outer_loop | SUMO micro-region travel time/capacity/emission feedback is written back to MATSim between batches |
| online_boundary | later prototype where vehicles entering the central corridor are handed to SUMO |

Do not start with online boundary coupling. First prove MATSim-only and outer-loop behavior feedback because those are enough to compute early AMF signs.

## Eco-Driving Inputs

Synthetic MATSim does not need microscopic car-following itself. It needs parameters that represent the aggregate effect of SUMO micro-region variants:

| Input | Meaning | Source |
|---|---|---|
| smoothing_level | none, medium, aggressive | experiment matrix |
| eco_adoption | 0, 0.1, 0.2, 0.5 | experiment matrix |
| local_delta_emission | micro-region emission change | SUMO Phase 1 or controlled placeholder |
| local_delta_capacity | bottleneck effective capacity change | SUMO Phase 1 or controlled placeholder |
| local_delta_travel_time | micro-region travel-time change | SUMO Phase 1 or controlled placeholder |

The synthetic city can begin with controlled placeholders before SUMO results exist:

```text
ordinary eco-driving:
    local_delta_emission < 0
    local_delta_capacity approximately 0 to slightly negative

aggressive smoothing:
    local_delta_emission < 0
    local_delta_capacity clearly negative

discharge-protected:
    local_delta_emission < 0
    local_delta_capacity approximately 0
```

Once SUMO Phase 1 results exist, replace placeholders with measured values.

## AMF Definition In The Synthetic City

Use the same AMF definition as the main package:

```text
AMF = citywide emission change under behavior/coupled feedback
      / isolated local micro-region emission change
```

Interpretation:

| AMF range | Meaning |
|---|---|
| AMF < 0 | reversal: local reduction becomes citywide increase |
| 0 to 1 | dampened benefit |
| around 1 | near-linear transfer |
| > 1 | amplified benefit |

Synthetic outputs needed:

- citywide VKT,
- citywide VHT,
- car mode share,
- route split around the bottleneck,
- departure-time distribution,
- micro-region inflow/outflow,
- queue/spillback proxy if coupled to SUMO,
- total emission proxy.

## Experiment Mapping

The synthetic city is the natural first home for these main experiments:

| Experiment | Role in synthetic city |
|---|---|
| E01 | MATSim-only baseline city equilibrium |
| E02 | one-way MATSim-to-SUMO postprocessing bias |
| E03 | outer-loop feedback changes route/time/mode adaptation |
| E04 | later online boundary prototype |
| E05-E07 | demand scale effective-domain map |
| E08 | aggressive smoothing capacity-loss case |
| E09 | discharge-protected fix |
| E10 | penetration phase transition |
| E18-E20 | behavior feedback ablation |

Supplementary experiments E11-E24 can be layered on later through PT level, parking cost, pricing and curbside friction. They should not be implemented before the main E01-E10 and E18-E20 path is runnable.

## First Build Sequence When Approved

No implementation is performed in this step. When approved, build in this order:

1. Generate grid network and simple facilities.
2. Generate home-work-home population.
3. Create baseline MATSim config with car only.
4. Run a 1,000-agent smoke test for 5 iterations.
5. Add route replanning and verify route split changes.
6. Add departure-time replanning and verify peak spreading.
7. Add pt/walk_bike and verify mode share changes.
8. Add synthetic micro-region feedback placeholders.
9. Run B0/B1/B2/B3 behavior ablation.
10. Only then connect to SUMO Phase 1 measured feedback.

## Success Criteria

The synthetic city spec is implementation-ready only when a later run can show:

1. MATSim runs locally with explicit Java path.
2. Runtime is fast enough for repeated 20-50 iteration tests.
3. Route choice produces measurable rerouting around the central bottleneck.
4. Departure-time choice shifts departures under congestion.
5. Mode choice changes car share when car generalized cost changes.
6. Demand scale crosses a visible congestion threshold.
7. The AMF sign and magnitude respond to behavior switches.
8. The micro-region can be exported to or represented by SUMO without changing the city definition.

## What Not To Do

- Do not present this as Berlin.
- Do not use synthetic-only results as calibrated policy estimates.
- Do not add pricing, parking, bus priority or many city types before the core behavior-ablation loop works.
- Do not make online boundary coupling the first implementation target.
- Do not tune the synthetic city until it always proves backfire; it must be able to show benefit, neutral and reversal regimes.

## Decision Gate

Proceed to synthetic implementation only if:

- Open Berlin download/build is deferred, or
- a faster behavior-ablation sandbox is needed before Open Berlin mapping, or
- the user explicitly approves creating generated MATSim files.

If implementation is approved, the first concrete deliverable is:

```text
04_simulation_assets/matsim/synthetic_high_density_grid_v1/scenario_manifest.md
```

plus generated MATSim input files under the same directory.

Before generating those files, follow the implementation checklist in:

`04_simulation_assets/MATSIM_SYNTHETIC_CITY_IMPLEMENTATION_CHECKLIST.md`
