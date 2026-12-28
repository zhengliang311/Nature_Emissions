# Real-Road Validation Preparation

Status: kickoff note after synthetic mechanism spine.  
Date: 2026-05-28.

## Why This Step Starts Now

The synthetic high-density grid has served its purpose:

- the MATSim-SUMO outer-loop coupling is runnable;
- the B1/B2/B3 behavioral ladder works;
- SUMO/TraCI protected discharge control has been tested;
- city-scale AMF and emissions-proxy reporting are implemented;
- the D3 deployment boundary has been calibrated with coarse, refined, and extra-seed tests;
- Fig. 6 deployment-boundary assets have been generated.

The next scientific question is external validity: whether the same mechanism spine appears on a realistic Berlin road network and activity-based demand layer.

## Current Real-Road Route

Primary route:

```text
Open Berlin MATSim scenario
  -> standalone 1pct smoke run
  -> behavior toggle inspection
  -> Berlin-Mitte micro-region selection
  -> MATSim-to-SUMO handoff
  -> human/protected TraCI small sample
  -> B1/B2/B3 + AMF replication
```

Micro-region route:

```text
Local BeST / Berlin-Mitte SUMO asset
  path: 04_simulation_assets/sumo/berlin_mitte_best
  role: first realistic SUMO micro-region candidate
```

Synthetic route:

```text
Keep as mechanism sandbox only.
Do not continue expanding synthetic variables unless a real-road blocker needs a controlled fallback.
```

## Source Status To Verify Before Download

Local memo `MATSIM_OPEN_BERLIN_FEASIBILITY.md` recommended Open Berlin `v6.4` / `1pct` as first smoke-test target. A fresh source check on 2026-05-28 indicates:

- MATSim's open-data model page still lists Berlin among open scenario datasets.
- The VSP public SVN Berlin directory lists both `berlin-v6.4/` and `berlin-v7.0/`.
- Zenodo has an Open Berlin `v7.0` software archive published on 2026-04-15.

Engineering decision:

```text
Use v6.4 / 1pct first for the smoke test.
Record v7.0 as the newer archived candidate, but do not switch the first engineering target until config paths, Java/MATSim compatibility and input completeness are inspected.
```

## Local Execution Update

2026-05-28 update: Open Berlin has been cloned locally, built with the PyCharm JBR Java 21 runtime, and smoke-tested as a standalone `v6.4 / 1pct` MATSim run.

Tracked inspection notes:

```text
04_simulation_assets/matsim/open_berlin/OPEN_BERLIN_LOCAL_INSPECTION.md
05_experiment_runs/phase2_matsim_open_berlin_smoke/OPEN_BERLIN_SMOKE_REPORT.md
05_experiment_runs/phase2_matsim_open_berlin_smoke/open_berlin_v6p4_1pct_0it_summary.csv
```

Local-only raw assets:

```text
04_simulation_assets/matsim/open_berlin/repo
05_experiment_runs/phase2_matsim_open_berlin_smoke/open_berlin_v6p4_1pct_0it
```

Core result:

```text
Open Berlin starts and terminates locally as a standalone MATSim run and emits events, plans, network, trips, legs, persons and link outputs.
```

Caveat:

```text
The core run exits successfully, but Open Berlin post-processing attempts an emissions analysis that requires MATSIM_DECRYPTION_PASSWORD for encrypted HBEFA resources. Treat the smoke as a runnability and mapping gate, not an emissions-analysis baseline.
```

## Non-Negotiable Gates

Do not couple to SUMO until all of these are true:

1. Open Berlin starts and terminates in a standalone MATSim run. **Status: passed for `v6.4 / 1pct / 0it`.**
2. The run uses an explicit local Java path, not an implicit PATH assumption. **Status: passed with `D:\PyCharm 2025.2.5\jbr`.**
3. The output directory is isolated under `05_experiment_runs`. **Status: passed and raw outputs are Git-ignored.**
4. Route-choice, departure-time and mode-choice modules are inspected and documented.
5. Berlin-Mitte can be spatially identified in the MATSim network. **Status: first-pass SUMO route-footprint bbox generated.**
6. Candidate MATSim links and SUMO edges are mapped through a versioned mapping table. **Status: first-pass mapping package generated; visual/topology QA still pending.**
7. Human baseline and protected TraCI SUMO runs use the same time window and comparable demand slice.

## Candidate Bottleneck Selection Logic

The real micro bottleneck should not be chosen by visual intuition alone. Candidate links or intersections should be ranked by:

| Criterion | MATSim-side signal | SUMO-side signal | Why it matters |
|---|---|---|---|
| High exposure | high link volume / many agents | high route count | Enough demand to matter citywide |
| Near-capacity operation | high volume-to-capacity proxy, high travel-time ratio | queueing, waiting time, discharge saturation | Tests capacity-smoothness trade-off |
| Spillback risk | route alternatives and upstream concentration | queue length, edge occupancy, blocking | Tests nonlinear amplification |
| Behavioral relevance | route-choice sensitivity, car-mode share around trips | boundary flow through cutout | Lets MATSim feedback matter |
| Geographic continuity | overlap with Berlin-Mitte / BeST cutout | existing SUMO edges and signals | Reduces mapping burden |

First practical candidate:

```text
Use the local Berlin-Mitte SUMO cutout as the initial micro-region.
Within Open Berlin, identify MATSim links whose geometry overlaps this cutout.
Rank boundary gates by flow, delay and path diversity after the standalone smoke run.
```

## Required Mapping Package

Create after Open Berlin smoke succeeds:

```text
04_simulation_assets/mapping/open_berlin_to_sumo_mitte/
  micro_region_definition.md
  coordinate_system_notes.md
  matsim_links_inside_mitte.csv
  sumo_edges_inside_mitte.csv
  boundary_gates.csv
  bottleneck_candidates.csv
  mapping_validation_report.md
```

2026-05-28 update: this mapping package has been initialized. It transforms the active Berlin-Mitte SUMO route footprint into Open Berlin's EPSG:25832 coordinate frame and exports:

```text
active SUMO edges with geometry: 4,214
Open Berlin MATSim links inside first-pass bbox: 9,698
boundary gate candidates: 100
bottleneck candidates: 100
```

Current package path:

```text
04_simulation_assets/mapping/open_berlin_to_sumo_mitte
```

The current mapping is a first-pass engineering screen. It is not yet a final coupled-experiment gate because the nearest-link matches are geometric, boundary directions are bbox-inferred, and bottleneck candidates do not yet use observed delay/spillback.

2026-05-28 geometry QA update: visual overlay figures have been generated and inspected:

```text
04_simulation_assets/mapping/open_berlin_to_sumo_mitte/geometry_qa_preview.png
04_simulation_assets/mapping/open_berlin_to_sumo_mitte/geometry_qa_top_candidates.png
04_simulation_assets/mapping/open_berlin_to_sumo_mitte/geometry_qa_primary_bottleneck_cluster.png
04_simulation_assets/mapping/open_berlin_to_sumo_mitte/top_candidate_review.md
```

No gross coordinate-system mismatch is visible. The provisional primary bottleneck cluster (`bn_0001`-`bn_0004`) lies on a coherent road corridor with sub-15 m nearest-road matches. The next gate is topology-aware review: trace real route entry/exit paths and select one primary plus one fallback bottleneck before any coupled experiment.

2026-05-28 route-gate update: topology-aware trace has been generated:

```text
04_simulation_assets/mapping/open_berlin_to_sumo_mitte/route_gate_trace.csv
04_simulation_assets/mapping/open_berlin_to_sumo_mitte/selected_bottleneck.md
```

Primary real-road smoke target:

```text
primary bottleneck cluster = bn_0001 to bn_0004
SUMO edges = 154381208#1, -195430952, -38505062#0, -461900066
matched SUMO route records = 14,153 / 357,978 = 3.9536%
fallback = bn_0018 / SUMO edge 81112790#1
```

This is now strong enough to prepare a real-road demand-slice recipe. It is still not a coupled-experiment result.

2026-05-28 demand-slice update: first real-road demand-slice design has been generated:

```text
05_experiment_runs/phase3_real_road_mitte_spine/REAL_ROAD_DEMAND_SLICE_DESIGN.md
05_experiment_runs/phase3_real_road_mitte_spine/selected_cluster_route_slice.csv
05_experiment_runs/phase3_real_road_mitte_spine/inputs/selected_cluster_human_routes.rou.xml
05_experiment_runs/phase3_real_road_mitte_spine/human_vs_protected_smoke_plan.md
```

The selected smoke window is `50400-54000 s` because hour 14 has the highest passenger route count crossing the primary cluster (`1,073` selected vehicles). This is a micro smoke slice, not a calibrated full-background Berlin-Mitte scenario.

Minimum mapping fields:

| File | Required fields |
---|---|
| `matsim_links_inside_mitte.csv` | `matsim_link_id`, `from_node`, `to_node`, `length_m`, `capacity`, `freespeed`, `geometry_wkt`, `inside_micro_region` |
| `sumo_edges_inside_mitte.csv` | `sumo_edge_id`, `from_junction`, `to_junction`, `length_m`, `speed`, `num_lanes`, `geometry_wkt`, `inside_micro_region` |
| `boundary_gates.csv` | `gate_id`, `direction`, `matsim_link_id`, `sumo_edge_id`, `matching_confidence`, `notes` |
| `bottleneck_candidates.csv` | `candidate_id`, `criterion_rank`, `matsim_link_ids`, `sumo_edge_ids`, `flow_score`, `delay_score`, `spillback_score`, `selected_for_smoke` |

## First Real-Road Experiment Spine

Run only after standalone Open Berlin smoke and mapping:

1. `R0`: Open Berlin human baseline, no SUMO feedback.
2. `R1`: Extract Berlin-Mitte boundary demand from Open Berlin.
3. `R2`: SUMO Berlin-Mitte human micro run for the matched time window.
4. `R3`: SUMO Berlin-Mitte `protected_traci_v1` micro run for the same demand.
5. `R4`: Convert SUMO micro signal to MATSim feedback.
6. `R5`: MATSim B1/B2/B3 reinjection and AMF summary.
7. `R6`: If reversal appears, run minimal D3 deployment-boundary test.

Do not immediately reproduce the full synthetic sweep. The real-road first pass should answer:

```text
Does the validated synthetic mechanism spine reappear in a realistic Berlin behavior layer?
```

## What Must Be Recalibrated On Real Roads

Synthetic values that cannot be transferred directly:

- `demand_guard = 0.15`;
- `route_guard = 0.45`;
- low/mid/high pressure labels;
- synthetic car-share or car-km changes;
- synthetic city emissions-proxy magnitudes.

Reusable from synthetic work:

- coupling architecture;
- B1/B2/B3 behavior ablation;
- AMF metrics;
- TraCI protected controller logic;
- demand/capacity pressure framing;
- mean / majority-seed / all-seed reporting;
- Fig. 6 deployment-boundary interpretation.

## Immediate Next Action

The download/build/smoke gate, first-pass mapping package, geometry QA overlay, topology-aware route-gate review, and demand-slice design are now complete. The next task is adapting the real-road SUMO smoke runner:

```text
Adapt the existing protected_traci_v1 runner to accept the selected real-road cluster and route slice, then run SUMO-only human/protected smoke.
```

Concrete next outputs:

```text
05_experiment_runs/phase3_real_road_mitte_spine/sumo_human_smoke/
05_experiment_runs/phase3_real_road_mitte_spine/sumo_protected_traci_smoke/
05_experiment_runs/phase3_real_road_mitte_spine/REAL_ROAD_SUMO_SMOKE_REPORT.md
```

Do not run coupled Open Berlin/SUMO experiments until the small SUMO-only human/protected smoke confirms the selected slice is runnable and produces interpretable micro signals.
