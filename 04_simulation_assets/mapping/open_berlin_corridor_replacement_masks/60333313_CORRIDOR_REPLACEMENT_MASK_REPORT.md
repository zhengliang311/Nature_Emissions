# Open Berlin Corridor Replacement Mask

Status: T29 corridor/micro-region mask v1 generated.

## Purpose

This mask upgrades replacement-style hybrid accounting from a single anchor MATSim link to a corridor/micro-region boundary for the current `60333313` / Molkenmarkt canonical bottleneck.

The mask is still an accounting boundary, not a new SUMO run. It defines which Open Berlin MATSim links should be removed from the MATSim emissions/proxy table before adding the SUMO micro-region replacement term.

## Method

- anchor MATSim link: `60333313`
- max selected geometry distance: `35 m`
- minimum same-direction cosine: `0.7`
- matching uses MATSim link midpoint distance to each route-gated SUMO cluster edge, with exact link-id matches taking priority;
- links are selected only when the nearest cluster edge is both close and directionally consistent;
- opposite-direction and near-distance candidates are retained in the near-miss table for QA, but excluded from the mask.

## SUMO Cluster

| order | SUMO edge | role | replacement region | discharge control |
|---:|---|---|---|---|
| 1 | `328426208#0` | `upstream_cluster` | `upstream_approach` | `true` |
| 2 | `23851917#0` | `upstream_cluster` | `upstream_approach` | `true` |
| 3 | `60333313` | `target` | `bottleneck_core` | `true` |
| 4 | `82654055#0` | `downstream_cluster` | `downstream_context` | `false` |
| 5 | `60333311#1` | `downstream_cluster` | `downstream_context` | `false` |

## Selected MATSim Mask

- selected MATSim links: `6`
- total selected MATSim length: `615.67 m`
- near-miss QA links: `22`

| region | selected links | length m | links |
|---|---:|---:|---|
| `upstream_approach` | 3 | 298.34 | `328426208#0`, `23851917#0`, `23851922` |
| `bottleneck_core` | 1 | 162.37 | `60333313` |
| `downstream_context` | 2 | 154.96 | `60333311#0`, `289966097` |

## Interpretation

This mask is wider than the previous anchor-link v0 and is therefore a better boundary for hybrid accounting. It is still conservative: it keeps the direction of the SUMO route-gated micro-region and excludes opposite-direction links even when they are spatially close.

The next step is to rerun replacement-style hybrid accounting with this mask. If the mask exposure remains small or unstable, the result should still be treated as an accounting/boundary diagnostic rather than final citywide emissions evidence.

Mask CSV: `04_simulation_assets\mapping\open_berlin_corridor_replacement_masks\60333313_corridor_replacement_mask.csv`
Near-miss QA CSV: `04_simulation_assets\mapping\open_berlin_corridor_replacement_masks\60333313_corridor_replacement_near_misses.csv`
