# Open Berlin High-Coverage Bottleneck Panel Design

Status: generated from the existing Open Berlin link-level bottleneck census.

This is a panel-design artifact, not a new simulation result. It upgrades the
link-level census into grouped corridor/junction/area bottleneck units and
identifies the next SUMO cutout queue for higher citywide coverage.

## Method

Input:

- `open_berlin_citywide_bottleneck_candidates.csv`
- completed V5 / supplementary SUMO anchors from Fig. 5 physical-forensics

Grouping rule:

- nearby candidates are grouped when midpoints are within `300 m`
  and either very close, on the same named road, or the same bottleneck type.

Exposure-coverage weight:

```text
composite_exposure_weight =
  0.30 * peak-flow share
+ 0.40 * delay share
+ 0.20 * activity-exposure share
+ 0.10 * v/c-pressure share

v/c-pressure share =
  group peak flow * group max v/c
  divided by the same quantity summed over all groups
```

This is not a final emissions inventory weight. It is a high-coverage panel
selection weight for deciding which bottleneck groups need SUMO micro-regions
next.

## Summary

- candidate links used: `500`
- grouped bottleneck units: `266`
- current V5/supplement completed groups: `10`
- current completed coverage: `14.352%`
- groups needed for 60% panel: `67`
- groups needed for 70% panel: `95`
- groups needed for 80% panel: `128`
- new or mixed SUMO cutout groups inside 80% panel: `67`

## Top 10 Grouped Bottleneck Units

| rank | representative link | dominant type | weight | cumulative coverage | SUMO readiness |
|---:|---|---|---:|---:|---|
| 1 | `60333313` | arterial_corridor | 5.737% | 5.74% | already_completed_v5_or_supplement |
| 2 | `-24242882` | arterial_corridor | 4.204% | 9.94% | already_completed_v5_or_supplement |
| 3 | `-32976592` | arterial_corridor | 4.190% | 14.13% | existing_berlin_mitte_cutout_ready |
| 4 | `627608825` | local_or_collector_corridor | 1.970% | 16.10% | existing_berlin_mitte_cutout_ready |
| 5 | `4615457#0` | arterial_corridor | 1.738% | 17.84% | already_completed_v5_or_supplement |
| 6 | `4687257#0` | signal_or_intersection_candidate | 1.536% | 19.37% | existing_berlin_mitte_cutout_ready |
| 7 | `463150094` | commercial_or_activity_center_corridor | 1.463% | 20.84% | requires_new_sumo_cutout |
| 8 | `-4906395#0` | arterial_corridor | 1.460% | 22.30% | requires_new_sumo_cutout |
| 9 | `310172798#0` | arterial_corridor | 1.326% | 23.62% | existing_berlin_mitte_cutout_ready |
| 10 | `-176273730#2` | arterial_corridor | 1.261% | 24.88% | existing_berlin_mitte_cutout_ready |

## Cutout Queue for 80% Panel

| priority | representative link | type | weight | reason |
|---:|---|---|---:|---|
| 1 | `463150094` | commercial_or_activity_center_corridor | 1.463% | generate new OSM/SUMO cutout and run SUMO smoke gate |
| 2 | `-4906395#0` | arterial_corridor | 1.460% | generate new OSM/SUMO cutout and run SUMO smoke gate |
| 3 | `192497995#0` | arterial_corridor | 1.037% | generate new OSM/SUMO cutout and run SUMO smoke gate |
| 4 | `4764111` | commercial_or_activity_center_corridor | 0.975% | generate new OSM/SUMO cutout and run SUMO smoke gate |
| 5 | `-679256467` | arterial_corridor | 0.844% | generate new OSM/SUMO cutout and run SUMO smoke gate |
| 6 | `322543955` | commercial_or_activity_center_corridor | 0.809% | generate new OSM/SUMO cutout and run SUMO smoke gate |
| 7 | `24599279` | commercial_or_activity_center_corridor | 0.794% | generate new OSM/SUMO cutout and run SUMO smoke gate |
| 8 | `305608389` | commercial_or_activity_center_corridor | 0.775% | generate new OSM/SUMO cutout and run SUMO smoke gate |
| 9 | `4543988` | arterial_corridor | 0.762% | generate new OSM/SUMO cutout and run SUMO smoke gate |
| 10 | `427577077` | commercial_or_activity_center_corridor | 0.742% | generate new OSM/SUMO cutout and run SUMO smoke gate |
| 11 | `292532875` | commercial_or_activity_center_corridor | 0.728% | generate new OSM/SUMO cutout and run SUMO smoke gate |
| 12 | `227985279` | commercial_or_activity_center_corridor | 0.654% | generate new OSM/SUMO cutout and run SUMO smoke gate |
| 13 | `233763053` | commercial_or_activity_center_corridor | 0.648% | generate new OSM/SUMO cutout and run SUMO smoke gate |
| 14 | `292526264` | commercial_or_activity_center_corridor | 0.638% | generate new OSM/SUMO cutout and run SUMO smoke gate |
| 15 | `60769279` | arterial_corridor | 0.613% | generate new OSM/SUMO cutout and run SUMO smoke gate |

## Interpretation

The current V5 panel is a strong representative-panel stage, but it does not
cover enough of the ranked citywide bottleneck exposure to be treated as an
all-city bottleneck deployment. The next external-validity step should select
the high-weight missing grouped units from this queue, generate OSM/SUMO
cutouts where needed, and rerun the SUMO micro gate only for those missing
groups.

This directly addresses the all-bottleneck question: the manuscript should use
Open Berlin as the citywide census parent population, then expand SUMO
micro-regions by ranked exposure coverage instead of claiming that the current
V5 panel represents all city bottlenecks.

## Outputs

- `open_berlin_high_coverage_bottleneck_groups.csv`
- `open_berlin_high_coverage_panel_targets.csv`
- `open_berlin_high_coverage_sumo_cutout_queue.csv`
- `open_berlin_high_coverage_panel_summary.csv`
- `open_berlin_high_coverage_panel_design.png`
- `open_berlin_high_coverage_panel_design.svg`
