# Formal Layer 1 Canonical Bottleneck Reselection

Status: current canonical Layer 1 candidate selected after census-first SUMO smoke.

## Decision

The previous Berlin-Mitte four-edge SUMO cluster remains valid as an early engineering gate. It proved that the real-road SUMO slice, route extraction, and TraCI protected controller could run on a real network.

It should not be treated as the final manuscript's canonical single-bottleneck case unless it also passes the new census-first selection standard.

For the formal Layer 1 mechanism validation in the paper, the canonical single bottleneck should be selected from the Open Berlin citywide census and panel-QA candidates, then revalidated with a clean SUMO human/protected smoke.

## Why This Matters

The old four-edge cluster was asset-first:

- start from the available Berlin-Mitte SUMO cutout;
- find a coherent, route-covered, spatially matched cluster;
- verify that the pipeline runs.

The formal manuscript case should be census-first:

- start from Open Berlin full-network MATSim events and link statistics;
- identify citywide bottleneck candidates;
- check SUMO matchability;
- expand anchor links into SUMO micro-region clusters;
- rerun human/protected smoke;
- select the cleanest and most interpretable case.

This avoids the impression that the paper chose a convenient bottleneck only because a SUMO cutout already existed.

## Current Formal Layer 1 Candidate Pool

The immediate Berlin-Mitte candidates selected from the census and panel QA are:

| anchor MATSim link | type | current role |
|---|---|---|
| `60333313` | arterial corridor | Tier-A formal Layer 1 candidate |
| `-24242882` | bridge/narrow passage | Tier-A formal Layer 1 candidate |
| `-159081775` | commercial/activity-center corridor | Tier-A formal Layer 1 candidate |

These are anchor links, not final micro-regions. Each must be expanded into a SUMO route-gated cluster before simulation.

Current preparation status:

| anchor MATSim link | selected hour | selected-hour vehicles | prepared directory |
|---|---:|---:|---|
| `60333313` | 15 | 1,029 | `05_experiment_runs/phase3_real_road_multi_bottleneck_smoke_v1/60333313_molkenmarkt` |
| `-24242882` | 17 | 52 | `05_experiment_runs/phase3_real_road_multi_bottleneck_smoke_v1/-24242882_behrenstra_e` |
| `-159081775` | 16 | 198 | `05_experiment_runs/phase3_real_road_multi_bottleneck_smoke_v1/-159081775_hans_von_b_low_stra_e` |

Each prepared directory contains a route-gated `selected_bottleneck.md`, `cluster_definition.csv`, `selected_cluster_route_slice.csv`, and `inputs/selected_cluster_human_routes.rou.xml`.

## Smoke Result And Current Promotion

The first census-first SUMO smoke pass has completed. Report:

`05_experiment_runs/phase3_real_road_multi_bottleneck_smoke_v1/MULTI_BOTTLENECK_SUMO_SMOKE_REPORT.md`

All final runs use 10 s FCD sampling for comparable VSP summaries. The earlier `60333313` 1 s protected run was aborted by I/O timeout and is not used as evidence.

| anchor MATSim link | clean run | protected time-loss delta | protected peak-outflow delta | protected high-VSP delta | current role |
|---|---|---:|---:|---:|---|
| `60333313` | yes | -11.56 s | +720 veh/h | -0.0320 | promote as current canonical Layer 1 candidate |
| `-24242882` | yes | -5.21 s | +60 veh/h | -0.0185 | retain as low-volume panel/supplementary candidate |
| `-159081775` | yes | -2.50 s | -300 veh/h | -0.0206 | retain as capacity-smoothness trade-off panel case |

Current decision: promote `60333313` / Molkenmarkt as the census-first canonical Layer 1 candidate for the next focused validation step. The other two candidates remain useful panel evidence but should not carry the canonical single-bottleneck case.

## Selection Test

For each anchor link:

1. Match to the nearest SUMO edge or local SUMO corridor.
2. Trace upstream/downstream route gates.
3. Select the busiest one-hour route slice.
4. Run human baseline SUMO smoke.
5. Run protected TraCI v1 SUMO smoke.
6. Compare completion, teleports/collisions, time loss, waiting, peak outflow, VSP/high-VSP proxy, and queue proxy.
7. Run a direct SUMO emission-output gate before treating VSP/high-VSP changes as a micro-emissions benefit.

## Canonical Case Rule

The formal Layer 1 case should be the candidate with:

- clear MATSim/SUMO geometry and topology;
- clean route gates;
- stable SUMO runs with low and balanced teleport/collision counts;
- interpretable bottleneck type;
- a clear protected-vs-human mechanism signal for discharge, delay, and VSP proxy;
- a direct emissions result if the case is used to support a micro-CO2 benefit claim.

The previous four-edge cluster can remain in the record as an engineering proof. The manuscript should now treat `60333313` as the current census-first canonical case, pending the focused canonical validation and SUMO-to-MATSim interface-metric gate.

## Focused Canonical Validation

The focused validation package for `60333313` has now completed:

`05_experiment_runs/phase3_real_road_canonical_bottleneck_60333313_v1/CANONICAL_BOTTLENECK_VALIDATION_REPORT.md`

Important refinement: the focused run is role-aware. Upstream and target edges receive discharge protection; downstream edges remain in the micro-region mask for diagnostics but are not treated as discharge-control edges.

Key role-aware result:

- 1,029 vehicles complete in both human and protected runs;
- zero teleports, zero collisions, and zero TraCI control errors;
- protected v1 lowers mean time loss by 4.69 s;
- protected v1 lowers route-slice high-VSP share by 0.0298;
- protected v1 raises target/core peak outflow by 240 veh/h;
- protected v1 raises waiting time by 4.18 s and slightly raises the simple trip-level excess proxy.

Interpretation: `60333313` passes the formal Layer 1 micro-physical interface gate, but it does not yet establish a city-scale emissions benefit. The next test must route the canonical SUMO signal through MATSim B1/B2/B3 feedback and AMF.

## Direct Micro-Emissions Gate

The focused `60333313` case has now also been checked with SUMO direct emission output:

`05_experiment_runs/phase3_real_road_canonical_bottleneck_60333313_v1/CANONICAL_MICRO_EMISSIONS_GATE_REPORT.md`

Setup:

- SUMO `--emission-output`;
- route `vType` copied with `emissionClass="HBEFA3/PC_G_EU4"`;
- emission device probability 1.0;
- 1 s period with step-scaled output.

Result:

- full route slice CO2: protected is `+51.424 kg` (`+2.91%`) relative to human;
- canonical micro-region CO2: protected is `+3.419 kg` (`+2.33%`) relative to human;
- bottleneck core samples are very sparse and should not be used alone as the emissions decision.

Interpretation: `60333313` remains the current formal Layer 1 interface/mechanism case, but the current `protected_traci_v1` setting does not pass a direct micro-emissions-benefit gate. The next positive AMF pathway requires a controller calibration/comparison pass that obtains direct SUMO CO2 reduction while preserving discharge. Otherwise, B1/B2/B3 should be reported as propagation of a negative or ambiguous micro signal.
