# MATSim Synthetic City Generator Design

Status: generator design and pseudocode only. No Python generator, MATSim XML input, download, build, or simulation run is created by this document.

Companion files:

- `04_simulation_assets/MATSIM_SYNTHETIC_CITY_SPEC.md`
- `04_simulation_assets/MATSIM_SYNTHETIC_CITY_IMPLEMENTATION_CHECKLIST.md`

## Design Goal

The future generator should create a deterministic synthetic MATSim scenario:

```text
synthetic_high_density_grid_v1
```

It must be boring in the best way: same seed, same inputs, same files, same counts. The scientific complexity should live in the experiment design, not in hidden generator behavior.

## Proposed Script Path

```text
scripts/matsim_synthetic/generate_synthetic_city.py
```

First implementation should support a dry-run mode:

```text
python scripts/matsim_synthetic/generate_synthetic_city.py ^
  --scenario-id synthetic_high_density_grid_v1 ^
  --out 04_simulation_assets/matsim/synthetic_high_density_grid_v1 ^
  --grid-size 15 ^
  --spacing-m 250 ^
  --agents 1000 ^
  --seed 251920 ^
  --modes car,pt,walk_bike ^
  --write-variants ^
  --dry-run
```

`--dry-run` should print counts and planned file paths without writing scenario inputs.

## Core Parameters

Use one parameter object shared by every writer.

```text
ScenarioParams
    scenario_id = synthetic_high_density_grid_v1
    grid_size = 15
    spacing_m = 250.0
    seed = 251920
    agents = 1000
    modes = [car, pt, walk_bike]
    road_freespeed_mps = 13.89
    road_capacity_veh_h = 900
    road_lanes = 1
    bottleneck_capacity_factor = 0.65
    signalized_rows = 3..11
    signalized_cols = 3..11
    micro_region_row = 7
    micro_region_cols = 5..9
```

The `900 veh/h/lane` value is a first engineering placeholder, not a calibrated traffic-flow claim. The bottleneck capacity factor implements the 60-70 percent capacity rule from the spec.

## Module Structure

Recommended internal modules or functions:

| Function | Output | Notes |
|---|---|---|
| `parse_args()` | CLI options | Include `--dry-run` and `--force` |
| `build_params(args)` | `ScenarioParams` | Resolve defaults and validate ranges |
| `build_grid_nodes(params)` | node records | 225 nodes for 15 x 15 |
| `build_grid_links(params, nodes)` | link records | 840 directed road links |
| `mark_signalized_nodes(params, nodes)` | node attributes | central 9 x 9 only |
| `mark_micro_region(params, links)` | mapping records | corridor, gates, bottlenecks |
| `build_facilities(params, nodes)` | facility records | home/work/transit access |
| `build_population(params, facilities)` | person records | deterministic home-work-home tours |
| `build_vehicle_types(params)` | vehicle type records | car and optional pt bus |
| `build_transit(params, nodes, links)` | transit records | optional after car-only smoke |
| `build_behavior_configs(params)` | B0-B3 config records | strategy toggles |
| `build_micro_feedback_placeholder(params)` | CSV records | AMF placeholder inputs |
| `write_all(...)` | files | no overwrite unless `--force` |
| `validate_generated(...)` | validation report | counts, refs, paths, XML parse |
| `write_manifest(...)` | manifest markdown/json | provenance and limitations |

## Data Records

Keep records plain and serializable. Avoid a complex object model.

```text
Node
    id
    row
    col
    x
    y
    signalized

Link
    id
    from_node
    to_node
    length
    freespeed
    capacity
    permlanes
    modes
    role
    capacity_factor

Facility
    id
    type
    node_id
    x
    y
    activities

Person
    id
    home_facility_id
    work_facility_id
    initial_mode
    car_availability
    morning_departure_s
    evening_departure_s
```

## Network Generation Pseudocode

```text
nodes = []
for row in 0..grid_size-1:
    for col in 0..grid_size-1:
        nodes.append(Node(
            id = f"n_r{row}_c{col}",
            x = col * spacing_m,
            y = row * spacing_m,
            signalized = row in 3..11 and col in 3..11
        ))

links = []
for each node:
    for each neighbor in east, west, north, south if inside grid:
        link = Link(from=node, to=neighbor)
        link.length = spacing_m
        link.freespeed = 13.89
        link.capacity = 900
        link.permlanes = 1
        link.modes = car
        if link is in central bottleneck:
            link.capacity *= 0.65
            link.role = bottleneck
        links.append(link)

assert len(nodes) == 225
assert len(links) == 840
```

Link count formula:

```text
directed_links = 4 * grid_size * (grid_size - 1)
               = 4 * 15 * 14
               = 840
```

## Micro-Region Logic

Primary micro-region:

```text
row = 7
cols = 5..9
direction = east-west
```

Mark these roles:

| Role | Rule |
|---|---|
| internal | links fully inside cols 5..9 on row 7 |
| upstream_approach | links entering the corridor from col 4 or adjacent rows |
| downstream_exit | links leaving toward col 10 or adjacent rows |
| bottleneck | selected eastbound central links with capacity factor 0.65 |

Boundary gate pseudocode:

```text
for each micro-region link:
    if from_node outside region and to_node inside region:
        create entry gate
    if from_node inside region and to_node outside region:
        create exit gate
```

This is intentionally graph-based, not hard-coded only for eastbound movement, so westbound and cross movements can be captured later.

## Facility Generation Pseudocode

```text
home_west_nodes = cols 0..3, rows 2..12
home_east_nodes = cols 11..14, rows 2..12
work_cbd_nodes = rows 5..9, cols 5..9
work_north_nodes = rows 11..14, cols 4..10
work_south_nodes = rows 0..3, cols 4..10
transit_access_nodes = row 7 and cols 0..14 plus selected feeder nodes

create one or more facilities per selected node
```

Facility weighting should be explicit:

| Facility group | Draft weight |
|---|---:|
| home_west | 0.45 |
| home_east | 0.25 |
| work_cbd | 0.60 |
| work_secondary_north | 0.20 |
| work_secondary_south | 0.20 |

Weights should be stored in `generation_parameters.json`, not hidden in code.

## Population Generation Pseudocode

```text
rng = Random(seed)

for i in 0..agents-1:
    home = sample(home_facilities, home_weights)
    work = sample(work_facilities, work_weights)
    mode = sample_initial_mode(home, work)

    morning_departure = clipped_normal(
        mean = 8:00,
        std = 30 min,
        min = 6:30,
        max = 9:30
    )

    evening_departure = clipped_normal(
        mean = 17:30,
        std = 45 min,
        min = 15:30,
        max = 19:30
    )

    create selected plan:
        home act ending at morning_departure
        leg mode = mode
        work act ending at evening_departure
        leg mode = mode
        home act
```

Initial mode seed:

| Mode | Smoke default share |
|---|---:|
| car | 0.70 |
| pt | 0.20 |
| walk_bike | 0.10 |

Mode shares are only starting plans. Final mode-share behavior should be produced by MATSim replanning and scoring once the scenario is runnable.

## XML Writer Strategy

Use structured XML APIs, not string concatenation.

Recommended first implementation:

```text
Python standard library:
    xml.etree.ElementTree
    gzip only if output size becomes annoying later
```

MATSim XML syntax should be implemented through small writer functions:

| Writer | Responsibility |
|---|---|
| `write_network_xml()` | network nodes/links |
| `write_population_xml()` | persons/plans |
| `write_facilities_xml()` | facilities/activity options |
| `write_vehicles_xml()` | vehicle types |
| `write_config_xml()` | baseline config |
| `write_variant_config_xml()` | B0-B3 strategy variants |

Do not write final config syntax until the target MATSim version is fixed. The generator may first emit a config template plus a warning in the manifest.

## Draft Network XML Shape

The network writer should target MATSim network v2 style:

```xml
<network>
  <nodes>
    <node id="n_r7_c5" x="1250.0" y="1750.0"/>
  </nodes>
  <links capperiod="01:00:00">
    <link id="l_n_r7_c5_n_r7_c6"
          from="n_r7_c5"
          to="n_r7_c6"
          length="250.0"
          freespeed="13.89"
          capacity="585.0"
          permlanes="1"
          modes="car"/>
  </links>
</network>
```

The exact DOCTYPE/schema line should be selected when the MATSim runtime version is fixed.

## Draft Population XML Shape

The population writer should produce simple selected plans:

```xml
<population>
  <person id="p_000001">
    <plan selected="yes">
      <act type="home" x="250.0" y="1250.0" end_time="08:03:00"/>
      <leg mode="car"/>
      <act type="work" x="1750.0" y="1750.0" end_time="17:22:00"/>
      <leg mode="car"/>
      <act type="home" x="250.0" y="1250.0"/>
    </plan>
  </person>
</population>
```

Facility references can be added once the chosen MATSim version/config expects them. Coordinates should always be present as a fallback.

## Behavior Variant Config Design

Variant configs should be generated from a single base config template.

```text
B0 no feedback:
    keep plans fixed
    no route/departure/mode mutation

B1 route only:
    enable route replanning
    disable departure-time and mode mutation

B2 route + departure:
    enable route replanning
    enable departure-time mutation
    disable mode mutation

B3 full behavior:
    enable route replanning
    enable departure-time mutation
    enable mode mutation
```

The generator should include placeholders such as:

```text
TODO_MATSIM_STRATEGY_ROUTE
TODO_MATSIM_STRATEGY_DEPARTURE_TIME
TODO_MATSIM_STRATEGY_MODE
```

until the exact MATSim strategy names are fixed by the runtime version or Open Berlin config inspection.

## Validation Pseudocode

```text
validate_counts:
    assert node_count == grid_size * grid_size
    assert directed_link_count == 4 * grid_size * (grid_size - 1)

validate_references:
    every link.from and link.to exists in nodes
    every person home/work facility exists
    every mapping link id exists in network
    every boundary gate link id exists in network

validate_paths:
    no output path under 04_simulation_assets
    generated inputs stay under scenario input directory

validate_xml:
    parse each XML file after writing

validate_behavior_variants:
    B0-B3 share same input files
    only strategy/replanning sections differ
```

Validation report should be written to:

```text
manifests/validation_report.md
```

## Dry-Run Output

In `--dry-run`, print a compact report:

```text
scenario_id: synthetic_high_density_grid_v1
grid_size: 15
nodes: 225
directed_links: 840
signalized_candidate_nodes: 81
agents: 1000
micro_region_links: <computed>
entry_gates: <computed>
exit_gates: <computed>
planned_outputs:
  inputs/network.xml
  inputs/population.xml
  ...
will_write: false
```

Dry-run is the safest next coding milestone because it tests the generator logic without creating scenario assets.

## Overwrite Safety

Rules:

- If output directory exists and `--force` is absent, stop.
- If `--dry-run` is set, never create directories.
- If generated files exist and checksums differ, stop unless `--force`.
- Always write `generation_parameters.json` and `scenario_manifest.md` for real generation.

## First Coding Milestone

Status: implemented in `scripts/matsim_synthetic/generate_synthetic_city.py`.

The first implementation includes only:

```text
parse_args
build_params
build_grid_nodes
build_grid_links
mark_micro_region
dry_run_report
```

It does not write XML in the first coding milestone. This keeps the first script review focused on counts, topology and micro-region logic.

## Second Coding Milestone

Status: implemented in `scripts/matsim_synthetic/generate_synthetic_city.py`.

After the dry-run is correct, the generator can write:

```text
write_network_xml
write_mapping_csvs
validate_network_counts
parse_written_xml
```

Generated skeleton:

```text
04_simulation_assets/matsim/synthetic_high_density_grid_v1/inputs/network.xml
04_simulation_assets/matsim/synthetic_high_density_grid_v1/mapping/micro_region_links.csv
04_simulation_assets/matsim/synthetic_high_density_grid_v1/mapping/boundary_gates.csv
04_simulation_assets/matsim/synthetic_high_density_grid_v1/mapping/bottleneck_links.csv
```

## Third Coding Milestone

Status: implemented in `scripts/matsim_synthetic/generate_synthetic_city.py`.

The generator now writes:

```text
inputs/facilities.xml
inputs/population.xml
inputs/vehicles.xml
inputs/config.xml
```

Validation currently checks:

```text
XML parse for network/facilities/population/vehicles/config
population facility references
config input path references
node/link/person/facility counts
```

It still does not run MATSim or validate against a MATSim runtime schema.

## Fourth Coding Milestone

Status: implemented in `scripts/matsim_synthetic/generate_synthetic_city.py`.

The generator now writes B0-B3 behavior config skeletons:

```text
variants/behavior_B0_no_feedback.config.xml
variants/behavior_B1_route_only.config.xml
variants/behavior_B2_route_departure.config.xml
variants/behavior_B3_full_behavior.config.xml
```

Validation currently checks that the XML parses and that the route/departure/mode flags match:

```text
B0 = off/off/off
B1 = on/off/off
B2 = on/on/off
B3 = on/on/on
```

These files are still draft strategy markers, not MATSim-runtime validated strategy modules.

## Open Questions Before Real Generation

1. Which MATSim version will be targeted for exact config syntax?
2. Should the first generated scenario be car-only or include abstract PT immediately?
3. Should facilities be referenced by id in the population, or should coordinates be primary in the first smoke test?
4. Should road capacity start at `900 veh/h/lane` or use a higher urban arterial baseline?
5. Should the first micro-region include only eastbound corridor links or all directions through the central corridor?

Conservative defaults:

```text
MATSim version: defer until runtime is fixed
first generated scenario: car-only smoke + mode-ready structure
population: coordinates first, facility ids also recorded in manifest/attributes if supported
capacity: 900 veh/h/lane baseline, 0.65 bottleneck factor
micro-region: all directions through central corridor, eastbound bottleneck marked primary
```
