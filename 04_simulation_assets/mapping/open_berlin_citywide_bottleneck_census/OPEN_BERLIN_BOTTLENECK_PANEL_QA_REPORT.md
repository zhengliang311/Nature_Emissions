# Open Berlin Bottleneck Panel QA Report

Status: first QA pass from link-level citywide census toward representative corridor/junction/area panels.

## Scope

This QA pass starts from the Open Berlin citywide census. It does not claim that a link-level candidate is already a final bottleneck. It checks whether candidates form interpretable local groups, whether they overlap the existing Berlin-Mitte SUMO cutout, and whether a separate outside-Mitte expansion panel is needed for citywide external validity.

## Summary

- candidate rows available: `500`
- candidates inside existing Berlin-Mitte SUMO cutout: `402`
- top rows used for local grouping: `100` plus any preliminary panel rows outside that top-N window
- corridor/junction groups found in top rows: `84`
- preliminary panel rows QA'd: `10`
- preliminary panel rows inside existing Berlin-Mitte cutout: `9`
- panel QA action counts: `{'existing_cutout_geometry_review_before_sumo': 1, 'immediate_berlin_mitte_sumo_candidate_after_gate_trace': 8, 'requires_new_sumo_cutout_or_expanded_coverage': 1}`
- outside-Mitte expansion panel rows: `10`

## Preliminary Panel QA

| panel | link | type | score | no-overlap score | group | group size | nearest SUMO edge | dist m | QA action |
|---:|---|---|---:|---:|---|---:|---|---:|---|
| 1 | `4687257#0` | signal_or_intersection_candidate | 0.785945 | 0.685945 | ob_grp_026 | 1 | `28299346#1` | 402.869387 | existing_cutout_geometry_review_before_sumo |
| 2 | `60333313` | arterial_corridor | 0.836119 | 0.736119 | ob_grp_001 | 4 | `60333313` | 14.778098 | immediate_berlin_mitte_sumo_candidate_after_gate_trace |
| 3 | `226972815` | merge_or_ramp_candidate | 0.693594 | 0.693594 | ob_grp_084 | 1 | `-279549312#2` | 5963.545396 | requires_new_sumo_cutout_or_expanded_coverage |
| 4 | `-159081776` | bridge_or_narrow_passage_candidate | 0.850241 | 0.750241 | ob_grp_013 | 1 | `159081776` | 62.399038 | immediate_berlin_mitte_sumo_candidate_after_gate_trace |
| 5 | `-159081775` | commercial_or_activity_center_corridor | 0.752720 | 0.652720 | ob_grp_012 | 2 | `48859718#4` | 46.605050 | immediate_berlin_mitte_sumo_candidate_after_gate_trace |
| 6 | `-4399488` | local_or_collector_corridor | 0.803803 | 0.703803 | ob_grp_018 | 1 | `623593133#2` | 91.467549 | immediate_berlin_mitte_sumo_candidate_after_gate_trace |
| 7 | `-24242882` | bridge_or_narrow_passage_candidate | 0.842083 | 0.742083 | ob_grp_014 | 1 | `-24242882#0` | 1.609746 | immediate_berlin_mitte_sumo_candidate_after_gate_trace |
| 8 | `-176273730#2` | arterial_corridor | 0.824797 | 0.724797 | ob_grp_015 | 1 | `-176273730#0` | 25.977503 | immediate_berlin_mitte_sumo_candidate_after_gate_trace |
| 9 | `4615457#0` | arterial_corridor | 0.814610 | 0.714610 | ob_grp_016 | 1 | `341080389` | 17.740004 | immediate_berlin_mitte_sumo_candidate_after_gate_trace |
| 10 | `1126170614` | arterial_corridor | 0.804501 | 0.704501 | ob_grp_004 | 2 | `4401920#8` | 46.775009 | immediate_berlin_mitte_sumo_candidate_after_gate_trace |

## Top Corridor/Junction Groups

| group | members | top link | type mix | inside-Mitte share | interpretation |
|---|---:|---|---|---:|---|
| ob_grp_001 | 4 | `60333313` | arterial_corridor:3;signal_or_intersection_candidate:1 | 1.000000 | immediate_existing_cutout_group |
| ob_grp_002 | 4 | `627608825` | local_or_collector_corridor:3;signal_or_intersection_candidate:1 | 1.000000 | immediate_existing_cutout_group |
| ob_grp_003 | 3 | `4686099#0` | arterial_corridor:2;signal_or_intersection_candidate:1 | 1.000000 | immediate_existing_cutout_group |
| ob_grp_004 | 2 | `1126170614` | arterial_corridor:2 | 1.000000 | immediate_existing_cutout_group |
| ob_grp_005 | 2 | `72157174#0` | arterial_corridor:2 | 1.000000 | immediate_existing_cutout_group |
| ob_grp_006 | 2 | `-4685892` | bridge_or_narrow_passage_candidate:1;local_or_collector_corridor:1 | 1.000000 | immediate_existing_cutout_group |
| ob_grp_007 | 2 | `-168942727` | bridge_or_narrow_passage_candidate:1;signal_or_intersection_candidate:1 | 1.000000 | immediate_existing_cutout_group |
| ob_grp_008 | 2 | `1119935543` | arterial_corridor:2 | 1.000000 | immediate_existing_cutout_group |
| ob_grp_009 | 2 | `651211758` | signal_or_intersection_candidate:1;arterial_corridor:1 | 1.000000 | immediate_existing_cutout_group |
| ob_grp_010 | 2 | `-320462163#2` | arterial_corridor:2 | 1.000000 | immediate_existing_cutout_group |
| ob_grp_011 | 2 | `4782523#4` | arterial_corridor:2 | 1.000000 | immediate_existing_cutout_group |
| ob_grp_012 | 2 | `-4588215` | bridge_or_narrow_passage_candidate:1;commercial_or_activity_center_corridor:1 | 1.000000 | immediate_existing_cutout_group |
| ob_grp_013 | 1 | `-159081776` | bridge_or_narrow_passage_candidate:1 | 1.000000 | immediate_existing_cutout_group |
| ob_grp_014 | 1 | `-24242882` | bridge_or_narrow_passage_candidate:1 | 1.000000 | immediate_existing_cutout_group |
| ob_grp_015 | 1 | `-176273730#2` | arterial_corridor:1 | 1.000000 | immediate_existing_cutout_group |

## Outside-Mitte Expansion Panel

The preliminary panel is intentionally useful for immediate SUMO testing, but it is biased toward the existing Berlin-Mitte cutout because the census score includes a SUMO-overlap term. For Nature-level external validity, this outside-Mitte panel marks candidates that would require new SUMO cutouts or expanded coverage.

| rank | link | type | score without overlap | peak hour equiv | mean delay s | next action |
|---:|---|---|---:|---:|---:|---|
| 1 | `462969550#0` | signal_or_intersection_candidate | 0.716206 | 1600.000000 | 117.126423 | requires new SUMO cutout or expanded SUMO coverage |
| 2 | `330951949#0` | arterial_corridor | 0.804477 | 1900.000000 | 297.652151 | requires new SUMO cutout or expanded SUMO coverage |
| 3 | `226972815` | merge_or_ramp_candidate | 0.693594 | 2700.000000 | 18.242919 | requires new SUMO cutout or expanded SUMO coverage |
| 4 | `-1079247911` | bridge_or_narrow_passage_candidate | 0.718073 | 900.000000 | 108.323896 | requires new SUMO cutout or expanded SUMO coverage |
| 5 | `322543975` | commercial_or_activity_center_corridor | 0.752119 | 4900.000000 | 31.495954 | requires new SUMO cutout or expanded SUMO coverage |
| 6 | `-364590494#2` | local_or_collector_corridor | 0.729243 | 1000.000000 | 197.928323 | requires new SUMO cutout or expanded SUMO coverage |
| 7 | `4543988` | arterial_corridor | 0.780749 | 2400.000000 | 176.801913 | requires new SUMO cutout or expanded SUMO coverage |
| 8 | `-4906395#0` | arterial_corridor | 0.753097 | 1600.000000 | 548.572458 | requires new SUMO cutout or expanded SUMO coverage |
| 9 | `60769279` | arterial_corridor | 0.746953 | 2300.000000 | 160.287557 | requires new SUMO cutout or expanded SUMO coverage |
| 10 | `227985279` | commercial_or_activity_center_corridor | 0.746950 | 5000.000000 | 51.602643 | requires new SUMO cutout or expanded SUMO coverage |

## Interpretation

- The link-level census has successfully produced a citywide parent population, but final bottleneck units should be corridors, junctions or areas rather than isolated links.
- The preliminary 10-link panel is dominated by existing Berlin-Mitte candidates. That is useful for immediate engineering progress, but it should not be presented as an unbiased citywide representative panel.
- The outside-Mitte expansion panel is therefore retained as a separate planning product. It protects the external-validity route from being limited by the current SUMO asset footprint.
- Before MATSim B1/B2/B3 reinjection on real roads, at least one chosen candidate should go through route-gate tracing, SUMO human/protected smoke, teleport QA and background-demand/stress-boundary review.

## Next Step

Create a concrete panel decision package: choose 2-3 immediate Berlin-Mitte candidates for near-term SUMO smoke and 2-3 outside-Mitte candidates for new-cutout feasibility. Then decide whether the next experiment should clean the existing single-bottleneck smoke or generate the first new SUMO cutout.
