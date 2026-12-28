# Selected Bottleneck Review

Status: topology-aware route-gate trace completed for the first visual-QA candidates.

## Primary Selection

Use a primary bottleneck cluster rather than a single isolated edge for the first real-road smoke:

```text
154381208#1
-195430952
-38505062#0
-461900066
```

Rationale:

- the cluster is visually coherent in `geometry_qa_primary_bottleneck_cluster.png`;
- all four component candidates have sub-15 m nearest MATSim road-link matching distances;
- the cluster is traversed by 14153 of 357978 parsed SUMO route records (`3.9536%`);
- it gives enough exposure for a human/protected small-sample micro test without relying on a single fragile edge id.

## Primary Cluster Route-Gate Trace

| signal | top edges `edge:count:share-within-signal` |
|---|---|
| entry | 24540244:2071:0.146 | 28299346#1:955:0.067 | 160130945#1:755:0.053 | 36920052#1:742:0.052 | 4686033#1:403:0.028 | 23252396#2:301:0.021 | 160130967#3:233:0.016 | 42732319#3:191:0.013 |
| exit | -206807724:2774:0.196 | 23026126#1:2250:0.159 | 4068045#1:1186:0.084 | 142018561#1:946:0.067 | -32975880#1:448:0.032 | -172219133#1:415:0.029 | 156132843#1:228:0.016 | -32976592#2:90:0.006 |
| immediate upstream | 37289104#0:5246:0.374 | 317878311:4119:0.293 | 461900067#0:3607:0.257 | -53357390#1:705:0.050 | 176031303#0:239:0.017 | -4887452:114:0.008 | 4878045#0:6:0.000 |
| immediate downstream | 154381207:8737:0.622 | 4878045#0:5190:0.370 | -195418556:75:0.005 | 176031312:40:0.003 |

## Component Candidates

| candidate | SUMO edge | nearest MATSim link | match m | matched routes | route share |
|---|---|---|---:|---:|---:|
| `bn_0001` | `154381208#1` | `988868964#0` | 12.62 | 8896 | 0.024851 |
| `bn_0002` | `-195430952` | `-195430952` | 7.26 | 13055 | 0.036469 |
| `bn_0003` | `-38505062#0` | `-38505062#2` | 6.16 | 12992 | 0.036293 |
| `bn_0004` | `-461900066` | `-29548009` | 2.44 | 12977 | 0.036251 |

## Fallback Candidate

Use this only if the primary cluster fails manual topology QA or cannot be cleanly sliced into the real-road micro test:

| candidate | SUMO edge | nearest MATSim link | match m | matched routes | route share |
|---|---|---|---:|---:|---:|
| `bn_0018` | `81112790#1` | `23851927` | 6.57 | 11238 | 0.031393 |

## Remaining Gate Before Experiment

Do not yet run the coupled Open Berlin/SUMO experiment. The next implementation step is to convert the selected cluster and its route-gate trace into a small real-road demand slice:

```text
Open Berlin trips crossing the selected corridor
  -> SUMO route slice for the same time window
  -> human baseline / protected_traci_v1 micro runs
  -> MATSim B1/B2/B3 reinjection and AMF
```
