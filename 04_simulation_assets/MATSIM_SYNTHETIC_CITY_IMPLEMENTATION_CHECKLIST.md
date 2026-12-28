# MATSim Synthetic City Implementation Checklist

Status: implementation checklist only. No MATSim input files, scripts, downloads, builds, or simulation runs are created by this document.

Companion specification:

`04_simulation_assets/MATSIM_SYNTHETIC_CITY_SPEC.md`

Generator design:

`04_simulation_assets/MATSIM_SYNTHETIC_CITY_GENERATOR_DESIGN.md`

## Purpose

This checklist translates `synthetic_high_density_grid_v1` from a design spec into an implementation-ready work order. It defines the files, parameters, schemas and validation checks needed before generating:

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

The goal is to make the next implementation step deterministic rather than exploratory.

## Fixed Scenario Constants

| Item | Value |
|---|---:|
| Scenario id | `synthetic_high_density_grid_v1` |
| Grid nodes | `15 x 15 = 225` |
| Node spacing | `250 m` |
| Undirected grid links | `15 * 14 * 2 = 420` |
| Directed grid links | `840` |
| Signalized candidate area | central `9 x 9 = 81` nodes |
| Coordinate origin | southwest corner |
| Coordinate convention | `x = col * 250`, `y = row * 250` |
| Node id convention | `n_r{row}_c{col}` |
| Link id convention | `l_{fromNode}_{toNode}` |
| Micro-region id | `central_bottleneck_corridor` |
| Primary bottleneck row | `row = 7` |
| Primary bottleneck columns | `col = 5..9` |
| First smoke population | `1,000 agents` |
| First mechanism population | `5,000 agents` |

Indexing convention for generated files:

```text
row = 0..14
col = 0..14
central signalized area = rows 3..11 and cols 3..11
central bottleneck corridor = row 7, cols 5..9
```

## Target Directory Layout

When generation is approved, create:

```text
04_simulation_assets/matsim/synthetic_high_density_grid_v1/
  inputs/
    network.xml
    population.xml
    facilities.xml
    vehicles.xml
    transitSchedule.xml
    transitVehicles.xml
    config.xml
  manifests/
    scenario_manifest.md
    generation_parameters.json
  mapping/
    micro_region_links.csv
    boundary_gates.csv
    bottleneck_links.csv
  variants/
    behavior_B0_no_feedback.config.xml
    behavior_B1_route_only.config.xml
    behavior_B2_route_departure.config.xml
    behavior_B3_full_behavior.config.xml
  placeholders/
    micro_feedback_placeholder.csv
```

Do not write run outputs under `04_simulation_assets`. Later MATSim runs should write to:

```text
05_experiment_runs/phase2_synthetic_city_smoke/
05_experiment_runs/phase2_behavior_feedback_ablation/
```

## Generator Interface

Recommended future generator path:

```text
scripts/matsim_synthetic/generate_synthetic_city.py
```

Generator design details are specified in:

`04_simulation_assets/MATSIM_SYNTHETIC_CITY_GENERATOR_DESIGN.md`

Proposed command interface:

```text
python scripts/matsim_synthetic/generate_synthetic_city.py ^
  --scenario-id synthetic_high_density_grid_v1 ^
  --out 04_simulation_assets/matsim/synthetic_high_density_grid_v1 ^
  --grid-size 15 ^
  --spacing-m 250 ^
  --agents 1000 ^
  --seed 251920 ^
  --modes car,pt,walk_bike ^
  --write-variants
```

The generator must be deterministic for a fixed seed. It must never overwrite existing generated inputs unless an explicit `--force` flag is provided.

## Network File Requirements

Output:

```text
inputs/network.xml
```

Required node fields:

| Field | Example |
|---|---|
| id | `n_r7_c5` |
| x | `1250.0` |
| y | `1750.0` |

Required link fields:

| Field | Baseline value |
|---|---:|
| id | `l_n_r7_c4_n_r7_c5` |
| from | upstream node id |
| to | downstream node id |
| length | `250.0` |
| freespeed | urban default, e.g. `13.89 m/s` |
| capacity | baseline urban capacity |
| permlanes | `1` |
| modes | at least `car` on road links |

Special network rules:

- Add both directions for every adjacent grid pair.
- Assign higher capacity or speed to outer ring links only if needed to prevent unrealistic grid lock.
- Mark central bottleneck links in `mapping/bottleneck_links.csv`; do not hide bottleneck logic only inside XML.
- Avoid changing free-flow speed for the first capacity-smoothness experiments; capacity reduction should be explicit.

Expected counts:

```text
nodes = 225
directed road links = 840 before optional transit-only links
```

## Facilities File Requirements

Output:

```text
inputs/facilities.xml
```

Required facility types:

| Facility type | Location rule | Purpose |
|---|---|---|
| home_west | west-side residential nodes | morning eastbound demand |
| home_east | east-side residential nodes | counterflow and balance |
| work_cbd | central 5 x 5 area | main work attraction |
| work_secondary_north | north corridor | route dispersion |
| work_secondary_south | south corridor | route dispersion |
| transit_access | central corridor and feeders | mode competition |

Facility id convention:

```text
fac_{type}_r{row}_c{col}_{index}
```

Minimum activities:

```text
home
work
```

Optional later:

```text
shop
education
```

## Population File Requirements

Output:

```text
inputs/population.xml
```

First-pass plan structure:

```text
home -> work -> home
```

Required person attributes:

| Field | Purpose |
|---|---|
| person_id | stable deterministic id |
| home_facility_id | origin |
| work_facility_id | destination |
| initial_mode | seed mode choice |
| car_availability | enables mode-choice sensitivity |
| value_of_time_group | later heterogeneity, optional first pass |

Departure-time distribution:

| Trip | Draft distribution |
|---|---|
| home to work | morning peak centered around 08:00 |
| work to home | evening peak centered around 17:30 |

Demand variants:

| Variant | Agents | Role |
|---|---:|---|
| smoke | `1,000` | syntax/runtime test |
| mechanism | `5,000` | repeated behavior experiments |
| stress | `10,000` | only after stable |

Demand scaling should be encoded by generated population variants or a manifest parameter, not by silently editing the base population.

## Vehicles File Requirements

Output:

```text
inputs/vehicles.xml
```

Minimum vehicle types:

| Vehicle type | Role |
|---|---|
| `car_default` | baseline car |
| `pt_bus_default` | abstract bus/transit vehicle if transit schedule is included |

Eco-driving does not need microscopic vehicle dynamics inside MATSim. MATSim should receive aggregate feedback variables from SUMO or placeholders, not duplicate SUMO car-following behavior.

## Transit File Requirements

Outputs:

```text
inputs/transitSchedule.xml
inputs/transitVehicles.xml
```

First-pass transit design:

| Element | Draft |
|---|---|
| East-west trunk | along central corridor |
| North-south feeder | 2 feeder lines crossing the trunk |
| Headway baseline | moderate, fixed |
| PT levels | degraded, baseline, improved as later config variants |

Transit can be omitted from the very first car-only smoke test, but must be included before claiming mode-choice feedback.

## Config File Requirements

Output:

```text
inputs/config.xml
```

Minimum modules to define:

| Config area | Required content |
|---|---|
| input files | network, population, facilities, vehicles, transit if used |
| controller | output path outside `04_simulation_assets`, iterations |
| qsim | start/end time, flow/storage capacity factors if used |
| routing | car and pt route settings |
| scoring | mode/time/activity utilities |
| strategy | behavior switches B0-B3 |
| replanning | route, departure-time, mode toggles |
| output | events, plans, link stats or travel-time outputs |

Use explicit output directories such as:

```text
05_experiment_runs/phase2_synthetic_city_smoke/runs/B0_smoke/
```

## Behavior Variant Configs

Outputs:

```text
variants/behavior_B0_no_feedback.config.xml
variants/behavior_B1_route_only.config.xml
variants/behavior_B2_route_departure.config.xml
variants/behavior_B3_full_behavior.config.xml
```

Required behavior mapping:

| Variant | Route replanning | Departure-time replanning | Mode replanning | Main experiment |
|---|---|---|---|---|
| B0 | off | off | off | E18 |
| B1 | on | off | off | E19 |
| B2 | on | on | off | intermediate |
| B3 | on | on | on | E20 |

Each variant config must share the same base network, facilities and population unless a test explicitly changes demand.

## Micro-Region Mapping Files

Outputs:

```text
mapping/micro_region_links.csv
mapping/boundary_gates.csv
mapping/bottleneck_links.csv
```

`micro_region_links.csv` fields:

| Field | Meaning |
|---|---|
| micro_region_id | `central_bottleneck_corridor` |
| matsim_link_id | link inside micro-region |
| role | internal, upstream_approach, downstream_exit |
| direction | eastbound, westbound, northbound, southbound |

`boundary_gates.csv` fields:

| Field | Meaning |
|---|---|
| gate_id | stable gate id |
| micro_region_id | region id |
| gate_type | entry or exit |
| matsim_link_id | boundary link |
| direction | movement direction |
| paired_sumo_edge_id | blank until SUMO mapping exists |

`bottleneck_links.csv` fields:

| Field | Meaning |
|---|---|
| bottleneck_id | bottleneck group |
| matsim_link_id | bottleneck link |
| capacity_factor | first-pass capacity multiplier |
| signalized_downstream_node | yes/no |

## Micro Feedback Placeholder

Output:

```text
placeholders/micro_feedback_placeholder.csv
```

Fields:

| Field | Example |
|---|---|
| experiment_id | `E08` |
| time_bin_start | `28800` |
| time_bin_end | `29100` |
| micro_region_id | `central_bottleneck_corridor` |
| strategy | `ordinary_eco_driving` |
| eco_adoption | `0.2` |
| smoothing_level | `medium` |
| local_delta_emission | negative proxy value |
| local_delta_capacity | capacity multiplier or delta |
| local_delta_travel_time | seconds or percent |
| spillback_pressure | `0..1` |

This placeholder allows early AMF and behavior-feedback tests before SUMO Phase 1 measured feedback exists. It must be clearly flagged as synthetic in every manifest and result table.

## Scenario Manifest

Output:

```text
manifests/scenario_manifest.md
```

Required sections:

- scenario id and generation date,
- generator version or commit hash,
- generation command,
- random seed,
- grid constants,
- node/link/facility/person counts,
- behavior variants generated,
- known limitations,
- statement that the scenario is synthetic and not Berlin,
- whether feedback values are placeholders or measured SUMO outputs.

## Pre-Run Validation Checklist

Before any MATSim run:

1. `network.xml` parses as XML.
2. `population.xml` parses as XML.
3. `facilities.xml` parses as XML.
4. `config.xml` parses as XML.
5. Node count equals `225`.
6. Directed road link count equals `840` before optional transit-only additions.
7. All population activity facility references exist.
8. All configured input paths are relative to the scenario directory or project root.
9. No output path points inside `04_simulation_assets`.
10. `central_bottleneck_corridor` links exist in network and mapping files.
11. Boundary gates include at least one eastbound entry and exit.
12. B0-B3 config variants differ only in behavior strategy unless otherwise documented.
13. Manifest records whether transit is enabled.
14. Manifest records whether feedback is placeholder or measured.

## First Smoke-Test Checklist

When the user later approves running MATSim:

1. Run only the `1,000`-agent smoke population.
2. Use explicit Java path: `D:\PyCharm 2025.2.5\jbr\bin\java.exe`.
3. Run `B0` first for `5` iterations.
4. Save outputs under `05_experiment_runs/phase2_synthetic_city_smoke/`.
5. Confirm the run starts and terminates cleanly.
6. Confirm events and final plans are written.
7. Confirm no generated output is written under `04_simulation_assets`.
8. Only then test B1 route choice.

## Post-Smoke Mechanism Checks

After smoke tests, but before coupling:

| Check | Expected signal |
|---|---|
| Route split | B1 should reroute some traffic around the bottleneck |
| Departure distribution | B2 should spread peak departure times under congestion |
| Mode share | B3 should reduce car share when car generalized cost rises |
| Demand scale | `1.1-1.2` should approach or exceed bottleneck stability |
| AMF placeholder | AMF should vary across B0/B1/B2/B3 |

If these checks fail, tune behavior costs or demand before adding SUMO coupling.

## Non-Goals For First Implementation

- No online boundary coupling.
- No calibrated Berlin policy result.
- No pricing, parking or curbside friction.
- No multi-city generalization.
- No full 10,000-agent stress run before the 1,000-agent smoke path is stable.

## Next Decision

Scenario skeleton and B0-B3 behavior config skeletons now exist. The project has three clean next choices:

1. Attempt a MATSim runtime smoke test only after explicitly approving runtime validation.
2. Clone/build Open Berlin and attempt the v6.4 1pct smoke test.
3. Return to Phase 1 SUMO and generate formal V1/V2 route/config files before a baseline-only run.
