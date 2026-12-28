# Open Berlin Tier-3a Missing-Cutout Batch V1

Status: selected, not yet simulated.

## Purpose

This batch is the first practical expansion from the Open Berlin citywide bottleneck census toward a high-coverage SUMO/MATSim micro-macro panel. It does not replace the previous single-bottleneck and V5 panel experiments. Instead, it uses them as calibration evidence and expands the treated bottleneck exposure beyond the existing Berlin-Mitte SUMO cutout.

## Why The Previous Experiments Still Matter

- Synthetic-grid experiments established the amplification logic: microscopic benefits can be preserved, attenuated, or reversed once route, departure-time, mode and exposure feedback are allowed.
- The canonical Berlin-Mitte single-bottleneck runs proved the real-road SUMO/MATSim interface, but also showed that one bottleneck is not sufficient for a city-scale preserved-benefit claim.
- The V5 multi-bottleneck panel quantified mixed micro signs and preservation-boundary terms. It is a mechanism and panel-calibration result, not a full-city coverage result.
- The high-coverage census shows that current validated/supplementary groups cover only a limited share of weighted bottleneck exposure; therefore the next evidence must come from additional citywide census-selected micro-regions.

## Selection Rule

The batch is selected from the high-coverage missing-cutout queue by exposure rank, with a minimum centroid spacing target of `1200 m` where possible. This keeps the first expansion scientifically useful rather than merely choosing several adjacent links from the same local cluster.

- selected groups: `5`
- combined normalized exposure weight: `5.778%` of the top-500 grouped census exposure
- output batch CSV: `04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/tier3a_missing_cutout_batch_v1/open_berlin_tier3a_missing_cutout_batch_v1.csv`
- SUMO cutout generation queue: `04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/tier3a_missing_cutout_batch_v1/open_berlin_tier3a_sumo_cutout_generation_queue_v1.csv`
- reserve candidates: `04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/tier3a_missing_cutout_batch_v1/open_berlin_tier3a_reserve_candidates_v1.csv`

## Selected Batch

| order | group | representative link | type | exposure weight % | cumulative coverage % | radius m | time window s | rationale |
|---:|---|---|---|---:|---:|---:|---|---|
| 1 | `hc_grp_0013` | `463150094` | `commercial_or_activity_center_corridor` | 1.462920 | 20.83763078681379 | 2000.000000 | 61200-64800 | highest missing exposure weight while preserving arterial/activity-center contrast |
| 2 | `hc_grp_0002` | `-4906395#0` | `arterial_corridor` | 1.459903 | 22.297534235626564 | 1800.000000 | 61200-64800 | highest missing exposure weight while preserving arterial/activity-center contrast |
| 3 | `hc_grp_0008` | `192497995#0` | `arterial_corridor` | 1.037239 | 27.070309025029466 | 1800.000000 | 61200-64800 | adds geographically separated arterial corridor exposure |
| 4 | `hc_grp_0027` | `4764111` | `commercial_or_activity_center_corridor` | 0.974686 | 28.044995025908054 | 2000.000000 | 64800-68400 | adds activity-center bottleneck exposure outside the existing Mitte cutout |
| 5 | `hc_grp_0009` | `-679256467` | `arterial_corridor` | 0.843657 | 32.42017774667516 | 1800.000000 | 54000-57600 | adds geographically separated arterial corridor exposure |

## Execution Gates

1. Generate an OSM-derived SUMO cutout for each selected representative link.
2. Run geometry parity QA against the Open Berlin MATSim link and group bbox.
3. Build route-gate traces and one-hour route slices using the selected peak-hour window.
4. Run human-baseline SUMO smoke: completion, teleports/collisions, outflow, time loss, waiting, direct CO2.
5. Run the canonical strategy gate only for candidates that pass smoke QA.
6. Add passing candidates to the weighted panel and rerun the preservation-boundary decomposition.

## Reserve Queue

| reserve | representative link | type | exposure weight % | radius m |
|---:|---|---|---:|---:|
| 1 | `322543955` | `commercial_or_activity_center_corridor` | 0.808564 | 2000.000000 |
| 2 | `24599279` | `commercial_or_activity_center_corridor` | 0.794101 | 2000.000000 |
| 3 | `305608389` | `commercial_or_activity_center_corridor` | 0.774992 | 2000.000000 |
| 4 | `4543988` | `arterial_corridor` | 0.761956 | 1800.000000 |
| 5 | `427577077` | `commercial_or_activity_center_corridor` | 0.742433 | 2000.000000 |
| 6 | `292532875` | `commercial_or_activity_center_corridor` | 0.727609 | 2000.000000 |
| 7 | `227985279` | `commercial_or_activity_center_corridor` | 0.653895 | 2000.000000 |
| 8 | `233763053` | `commercial_or_activity_center_corridor` | 0.648424 | 2000.000000 |
| 9 | `292526264` | `commercial_or_activity_center_corridor` | 0.638334 | 2000.000000 |
| 10 | `60769279` | `arterial_corridor` | 0.613058 | 1800.000000 |
| 11 | `1106098732#0` | `arterial_corridor` | 0.581810 | 1800.000000 |
| 12 | `4474789#0` | `arterial_corridor` | 0.571995 | 1800.000000 |
| 13 | `314328585` | `commercial_or_activity_center_corridor` | 0.566860 | 2000.000000 |
| 14 | `231121695` | `commercial_or_activity_center_corridor` | 0.521785 | 2000.000000 |
| 15 | `310306833#0` | `arterial_corridor` | 0.515595 | 1800.000000 |

## Scientific Reading

The goal is not to hunt for one favorable bottleneck. The goal is to test whether adding high-exposure, census-selected micro-regions changes the city-scale preservation boundary. If these new regions produce clean microscopic benefits, the required outside-intensity credit or route/cost guard should decrease. If the signs remain heterogeneous, that is also useful: it supports the claim that preserved low-carbon benefit is conditional on bottleneck composition, not simply on the presence of an eco-driving controller.

## Next Action

Generate the first OSM/SUMO cutout from `open_berlin_tier3a_sumo_cutout_generation_queue_v1.csv`, starting with the first selected representative link. Run geometry QA before any behavior or emissions claim.

## 2026-06-30 Asset-Gate Attempt

The first cutout attempt targeted `463150094` with a reduced `1200 m` radius.
This was enough for a geometry smoke asset, but public OSM access failed:

- direct Overpass QL: `504 Gateway Timeout` on two public endpoints and SSL EOF
  on a third endpoint;
- SUMO `osmGet.py`: `406 Not Acceptable`;
- local SUMO tools are available: `netconvert 1.25.0` and `duarouter`.

Therefore this is an OSM data-source gate, not a modeling failure. The next
execution path should acquire a stable Berlin/Brandenburg OSM PBF or a
server-side extract, then run bbox extraction and `netconvert` locally for the
same Tier-3a queue.
