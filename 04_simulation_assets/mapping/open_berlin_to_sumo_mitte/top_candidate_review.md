# Open Berlin To SUMO Berlin-Mitte Top Candidate Review

Status: first visual-QA package generated; still requires manual/topology review before coupled experiments.

## Generated QA Figures

| figure | purpose |
|---|---|
| `geometry_qa_preview.png` | full first-pass overlay of Open Berlin MATSim links and transformed SUMO Berlin-Mitte active edges |
| `geometry_qa_top_candidates.png` | zoomed overview of top boundary gates and bottleneck candidates |
| `geometry_qa_primary_bottleneck_cluster.png` | close-up of the provisional primary bottleneck cluster |

## Visual QA Observation

The generated overlays show no gross coordinate-system failure: transformed SUMO active edges align with the Open Berlin MATSim road network at the district scale. The provisional primary bottleneck cluster (`bn_0001`-`bn_0004`) lies on a coherent local road corridor, and all four candidates have sub-15 m nearest-road matching distances.

This is sufficient to proceed from coordinate QA to topology-aware candidate review. It is not sufficient to run a coupled experiment yet, because boundary gates are still bbox-inferred and bottleneck candidates do not yet use observed Open Berlin delay or SUMO spillback.

## Interpretation Rules

- `good_geometry_match`: nearest MATSim road link is within 15 m of the SUMO edge midpoint.
- `usable_but_review`: 15-35 m; plausible in dense urban geometry but should be checked visually.
- `weak_match_review_required`: 35-75 m; do not use before manual repair or topology-aware matching.
- `reject_without_manual_repair`: above 75 m.

The current bottleneck score is only a first-pass exposure/supply screen:

```text
screening_score = SUMO route_count / (speed_mps * num_lanes)
```

It must be replaced or supplemented with observed Open Berlin delay, SUMO queueing and spillback before publication-grade bottleneck selection.

## Top Bottleneck Candidates

| rank | candidate | SUMO edge | nearest MATSim link | match m | route count | speed m/s | lanes | QA status | comment |
|---:|---|---|---|---:|---:|---:|---:|---|---|
| 1 | `bn_0001` | `154381208#1` | `988868964#0` | 12.62 | 8896 | 8.33 | 1 | good_geometry_match | provisional primary cluster |
| 2 | `bn_0002` | `-195430952` | `-195430952` | 7.26 | 13055 | 13.89 | 1 | good_geometry_match | provisional primary cluster |
| 3 | `bn_0003` | `-38505062#0` | `-38505062#2` | 6.16 | 12992 | 13.89 | 1 | good_geometry_match | provisional primary cluster |
| 4 | `bn_0004` | `-461900066` | `-29548009` | 2.44 | 12977 | 13.89 | 1 | good_geometry_match | provisional primary cluster |
| 5 | `bn_0005` | `354528932` | `251884680` | 1.88 | 10706 | 13.89 | 1 | good_geometry_match | candidate for visual/topology review |
| 6 | `bn_0006` | `340498982#5` | `169195795#0` | 7.48 | 10693 | 13.89 | 1 | good_geometry_match | candidate for visual/topology review |
| 7 | `bn_0007` | `340498982#1` | `169195795#5` | 33.30 | 10495 | 13.89 | 1 | usable_but_review | candidate for visual/topology review |
| 8 | `bn_0008` | `340498982#2` | `169195795#1` | 24.65 | 10321 | 13.89 | 1 | usable_but_review | candidate for visual/topology review |
| 9 | `bn_0009` | `-71143837` | `-71143837` | 7.15 | 10289 | 13.89 | 1 | good_geometry_match | candidate for visual/topology review |
| 10 | `bn_0010` | `181462420` | `984489089` | 4.20 | 10135 | 13.89 | 1 | good_geometry_match | candidate for visual/topology review |
| 11 | `bn_0011` | `465382940#1` | `465382933` | 4.29 | 6020 | 8.33 | 1 | good_geometry_match | candidate for visual/topology review |
| 12 | `bn_0012` | `465382944#0` | `-465382944#1` | 8.13 | 6014 | 8.33 | 1 | good_geometry_match | candidate for visual/topology review |
| 13 | `bn_0013` | `-182689596` | `-182689596` | 2.73 | 5833 | 8.33 | 1 | good_geometry_match | candidate for visual/topology review |
| 14 | `bn_0014` | `170780644` | `170780644` | 2.09 | 9588 | 13.89 | 1 | good_geometry_match | candidate for visual/topology review |
| 15 | `bn_0015` | `370361656` | `-370361656` | 6.66 | 5660 | 8.33 | 1 | good_geometry_match | candidate for visual/topology review |
| 16 | `bn_0016` | `69750079` | `23044098` | 31.73 | 5631 | 8.33 | 1 | usable_but_review | candidate for visual/topology review |
| 17 | `bn_0017` | `15971197#1` | `1126246695#1` | 29.51 | 9372 | 13.89 | 1 | usable_but_review | candidate for visual/topology review |
| 18 | `bn_0018` | `81112790#1` | `23851927` | 6.57 | 11238 | 8.33 | 2 | good_geometry_match | candidate for visual/topology review |
| 19 | `bn_0019` | `15971197#0` | `339201217` | 16.54 | 9338 | 13.89 | 1 | usable_but_review | candidate for visual/topology review |
| 20 | `bn_0020` | `113101845#0` | `23044098` | 22.46 | 5594 | 8.33 | 1 | usable_but_review | candidate for visual/topology review |

## Top Boundary Gate Candidates

| rank | gate | side | SUMO edge | MATSim link | match m | route count | QA status | comment |
|---:|---|---|---|---|---:|---:|---|---|
| 1 | `gate_001` | south | `4068045#1` | `1101326645#1` | 15.15 | 12230 | usable_but_review | review bbox-inferred side and direction |
| 2 | `gate_002` | south | `110450329#1` | `110450329#0` | 59.94 | 11768 | weak_match_review_required | review bbox-inferred side and direction |
| 3 | `gate_003` | south | `42998617#0` | `34059286#0` | 42.40 | 11654 | weak_match_review_required | review bbox-inferred side and direction |
| 4 | `gate_004` | south | `24704435#1` | `24704435#0` | 17.91 | 11406 | usable_but_review | review bbox-inferred side and direction |
| 5 | `gate_005` | south | `416679372#0` | `416679372#0` | 11.09 | 11380 | good_geometry_match | good gate candidate |
| 6 | `gate_006` | south | `26472938#1` | `26472938#0` | 54.17 | 11063 | weak_match_review_required | review bbox-inferred side and direction |
| 7 | `gate_007` | west | `206170874#1` | `78298214#1` | 22.21 | 11045 | usable_but_review | review bbox-inferred side and direction |
| 8 | `gate_008` | east | `4045243#1` | `4045243#0` | 5.17 | 10804 | good_geometry_match | good gate candidate |
| 9 | `gate_009` | north | `160130942` | `160130942` | 11.78 | 10780 | good_geometry_match | good gate candidate |
| 10 | `gate_010` | east | `4045243#2` | `881902285` | 17.66 | 10691 | usable_but_review | review bbox-inferred side and direction |
| 11 | `gate_011` | east | `310172798#0` | `310172798#0` | 19.35 | 10669 | usable_but_review | review bbox-inferred side and direction |
| 12 | `gate_012` | south | `47157399` | `47157388` | 17.21 | 10439 | usable_but_review | review bbox-inferred side and direction |
| 13 | `gate_013` | south | `381816939#2` | `1101326645#1` | 37.06 | 9966 | weak_match_review_required | review bbox-inferred side and direction |
| 14 | `gate_014` | south | `4526203#0` | `4526203#0` | 14.78 | 9951 | good_geometry_match | good gate candidate |
| 15 | `gate_015` | south | `146008683#0` | `146008683#0` | 14.94 | 9534 | good_geometry_match | good gate candidate |
| 16 | `gate_016` | south | `381816947#1` | `381816947#0` | 11.29 | 8666 | good_geometry_match | good gate candidate |
| 17 | `gate_017` | east | `24540244` | `893550999` | 8.88 | 8587 | good_geometry_match | good gate candidate |
| 18 | `gate_018` | east | `310172810#0` | `310172810#0` | 10.71 | 8535 | good_geometry_match | good gate candidate |
| 19 | `gate_019` | south | `61745072` | `61745072` | 11.15 | 8519 | good_geometry_match | good gate candidate |
| 20 | `gate_020` | west | `-279549312#2` | `-279549312#4` | 10.60 | 8420 | good_geometry_match | good gate candidate |

## Provisional Decision

The first-pass overlay supports moving to manual QA rather than rerunning the coordinate conversion. The top bottleneck candidates form a plausible high-exposure road cluster with mostly sub-15 m nearest-road matches.

Provisional primary cluster for visual review:

```text
bn_0001
bn_0002
bn_0003
bn_0004
```

Do not yet run a real-road coupled experiment. The next step is to visually inspect `geometry_qa_preview.png` and `geometry_qa_top_candidates.png`, then confirm one primary and one fallback bottleneck.
