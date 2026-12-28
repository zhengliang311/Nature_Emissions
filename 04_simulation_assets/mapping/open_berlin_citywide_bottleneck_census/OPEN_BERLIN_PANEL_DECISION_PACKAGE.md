# Open Berlin Panel Decision Package

Status: first concrete shortlist after citywide census and panel QA.

## Purpose

This package turns the link-level census and QA tables into a near-term experimental decision. It keeps two panels separate:

- immediate Berlin-Mitte panel: candidates that can use the current SUMO cutout after route-gate tracing;
- outside-Mitte expansion panel: high-scoring candidates that protect citywide external validity but require new SUMO cutouts or expanded SUMO coverage.

This distinction is important. The immediate panel is an engineering route. The outside-Mitte panel is the external-validity route.

It also defines the formal Layer 1 reselection route. The previous four-edge Berlin-Mitte cluster remains an early engineering proof, but the manuscript's canonical single-bottleneck case should be selected from these census-first candidates after fresh SUMO validation.

## Recommended Immediate Berlin-Mitte Panel

These candidates should be used if the next experiment is to repeat SUMO-only human/protected smoke across more real-road bottleneck types without generating new assets.

| priority | MATSim link | type | why selected | next action |
|---|---|---|---|---|
| Tier A | `60333313` | arterial corridor | high score, close SUMO match (`14.78 m`), group of nearby top candidates, strong delay signal | trace route gates, then run human/protected smoke |
| Tier A | `-24242882` | bridge/narrow passage | near-exact SUMO match (`1.61 m`), high delay, distinct bottleneck type | trace route gates, then run human/protected smoke |
| Tier A | `-159081775` | commercial/activity-center corridor | existing cutout candidate, distinct local/commercial type, moderate geometry match (`46.61 m`) | trace route gates, then run human/protected smoke |
| reserve | `4615457#0` | arterial corridor | close SUMO match (`17.74 m`), useful if a second arterial is needed | trace after Tier A |
| reserve | `-4399488` | local/collector corridor | long local corridor exposure, but geometry should be checked (`91.47 m`) | manual geometry review, then trace |

Hold before SUMO use:

| MATSim link | type | reason |
|---|---|---|
| `4687257#0` | signal/intersection candidate | it is flagged inside the existing cutout, but the nearest active SUMO edge is `402.87 m` away, so the footprint match must be repaired or manually explained before use |

## Recommended Outside-Mitte Expansion Panel

These candidates should be used if the next experiment is to test whether the citywide census can produce a representative panel beyond the existing Berlin-Mitte SUMO footprint.

| priority | MATSim link | type | why selected | next action |
|---|---|---|---|---|
| Tier A | `330951949#0` | arterial corridor | highest outside-Mitte no-overlap score among the expansion shortlist | generate or locate SUMO cutout |
| Tier A | `226972815` | merge/ramp candidate | distinct merge/ramp type with high full-scale-equivalent peak flow | generate or locate SUMO cutout |
| Tier A | `322543975` | commercial/activity-center corridor | high peak-flow-equivalent and distinct activity-center type | generate or locate SUMO cutout |
| reserve | `462969550#0` | signal/intersection candidate | useful if a signalized outside-Mitte case is prioritized | generate cutout if needed |
| reserve | `-1079247911` | bridge/narrow passage | useful if bridge/narrow-passage external validity is prioritized | generate cutout if needed |

## Recommended Next Experiment

The cleanest next experiment is not MATSim B1/B2/B3 reinjection yet. It should be:

```text
multi-bottleneck Berlin-Mitte SUMO smoke v1
```

Run human/protected TraCI smoke on 2-3 immediate Berlin-Mitte candidates:

1. `60333313`
2. `-24242882`
3. `-159081775`

For each candidate:

- trace upstream/downstream route gates;
- select the busiest one-hour route slice;
- run human baseline;
- run protected TraCI v1;
- compare completion, teleport/collision count, time loss, waiting, peak outflow, VSP/high-VSP proxy, and queue proxy.

This will answer whether the first real-road signal was specific to one selected bottleneck or repeats across different real-road bottleneck types.

Current preparation status:

| anchor | selected hour | selected vehicles | prepared directory |
|---|---:|---:|---|
| `60333313` | 15 | 1,029 | `05_experiment_runs/phase3_real_road_multi_bottleneck_smoke_v1/60333313_molkenmarkt` |
| `-24242882` | 17 | 52 | `05_experiment_runs/phase3_real_road_multi_bottleneck_smoke_v1/-24242882_behrenstra_e` |
| `-159081775` | 16 | 198 | `05_experiment_runs/phase3_real_road_multi_bottleneck_smoke_v1/-159081775_hans_von_b_low_stra_e` |

After these runs, select one candidate as the formal Layer 1 canonical bottleneck. The selection should prioritize clean MATSim/SUMO geometry, clear route gates, low and balanced teleport/collision counts, interpretable bottleneck type, and a clear protected-vs-human mechanism signal.

In parallel, keep the outside-Mitte panel as an asset-generation queue. Do not use it as evidence until at least one new cutout is generated and passes the same smoke-test gate.
