# Open Berlin Citywide Bottleneck Census Report

Status: first ranked citywide candidate table generated from Open Berlin MATSim outputs.

## Scope

This is Layer 2 of the real-road validation route. It starts from Open Berlin full-network MATSim outputs, not from the Berlin-Mitte SUMO cutout. Berlin-Mitte overlap is marked only to identify candidates that can be simulated immediately with the existing SUMO asset.

## Input Summary

- road-mode MATSim links parsed: `202828`
- candidate links after minimum observed-count filter (`20`) and minimum peak-hour filter (`5`): `36230`
- sample rate used for full-scale-equivalent proxies: `0.01`
- top candidate table rows written: `500`
- preliminary representative panel rows written: `10`
- candidates inside existing Berlin-Mitte SUMO cutout: `2786`
- event type counts used for QA: `{'left link': 6869572, 'entered link': 6869572, 'VehicleArrivesAtFacility': 1681666, 'VehicleDepartsAtFacility': 1681657, 'departure': 587601, 'arrival': 587434, 'actend': 509495, 'actstart': 509338}`

## Top 20 Candidates

| rank | link | type | score | peak hour count | mean delay s | total delay s | v/c proxy | activity exposure | SUMO status |
|---:|---|---|---:|---:|---:|---:|---:|---:|---|
| 0001 | `-159081776` | bridge_or_narrow_passage_candidate | 0.850241 | 6 | 443.631185 | 24843.346375 | 1.134216 | 137 | existing_berlin_mitte_cutout |
| 0002 | `-24242882` | bridge_or_narrow_passage_candidate | 0.842083 | 6 | 329.607332 | 19117.225272 | 1.134216 | 118 | existing_berlin_mitte_cutout |
| 0003 | `60333313` | arterial_corridor | 0.836119 | 14 | 355.617610 | 51920.171090 | 0.766703 | 49 | existing_berlin_mitte_cutout |
| 0004 | `-176273730#2` | arterial_corridor | 0.824797 | 15 | 107.162496 | 16717.349453 | 0.850340 | 52 | existing_berlin_mitte_cutout |
| 0005 | `4615457#0` | arterial_corridor | 0.814610 | 13 | 157.484163 | 21102.877780 | 0.769231 | 49 | existing_berlin_mitte_cutout |
| 0006 | `1126170614` | arterial_corridor | 0.804501 | 13 | 245.746337 | 36861.950527 | 0.769231 | 13 | existing_berlin_mitte_cutout |
| 0007 | `330951949#0` | arterial_corridor | 0.804477 | 19 | 297.652151 | 61911.647365 | 1.124260 | 108 | requires_new_sumo_cutout_or_expanded_coverage |
| 0008 | `-4399488` | local_or_collector_corridor | 0.803803 | 10 | 94.767108 | 10708.683175 | 0.830565 | 69 | existing_berlin_mitte_cutout |
| 0009 | `-159081779` | local_or_collector_corridor | 0.796790 | 5 | 376.298518 | 18814.925877 | 0.945180 | 43 | existing_berlin_mitte_cutout |
| 0010 | `-1055085509` | bridge_or_narrow_passage_candidate | 0.796708 | 6 | 86.630735 | 4331.536746 | 1.134216 | 53 | existing_berlin_mitte_cutout |
| 0011 | `-23735660` | bridge_or_narrow_passage_candidate | 0.796575 | 6 | 75.468086 | 3848.872404 | 1.134216 | 61 | existing_berlin_mitte_cutout |
| 0012 | `-4773029` | bridge_or_narrow_passage_candidate | 0.794599 | 6 | 66.410353 | 3652.569433 | 1.134216 | 58 | existing_berlin_mitte_cutout |
| 0013 | `340498976#1` | bridge_or_narrow_passage_candidate | 0.793350 | 8 | 210.270339 | 8831.354244 | 1.000000 | 24 | existing_berlin_mitte_cutout |
| 0014 | `39839437#0` | arterial_corridor | 0.789496 | 13 | 121.169195 | 19387.071253 | 0.769231 | 12 | existing_berlin_mitte_cutout |
| 0015 | `-1100646924` | bridge_or_narrow_passage_candidate | 0.788709 | 9 | 25.668930 | 1360.453290 | 1.125000 | 66 | existing_berlin_mitte_cutout |
| 0016 | `-4396528` | local_or_collector_corridor | 0.787379 | 9 | 59.170866 | 4556.156679 | 0.870406 | 73 | existing_berlin_mitte_cutout |
| 0017 | `72157174#0` | arterial_corridor | 0.785988 | 19 | 65.946059 | 16288.676468 | 0.749507 | 6 | existing_berlin_mitte_cutout |
| 0018 | `4687257#0` | signal_or_intersection_candidate | 0.785945 | 10 | 508.016300 | 55881.792977 | 1.010101 | 0 | existing_berlin_mitte_cutout |
| 0019 | `68647309#0` | bridge_or_narrow_passage_candidate | 0.783622 | 6 | 235.522353 | 14131.341157 | 0.750000 | 72 | existing_berlin_mitte_cutout |
| 0020 | `-1089751335#0` | local_or_collector_corridor | 0.780805 | 8 | 135.963055 | 11013.007488 | 0.735971 | 51 | existing_berlin_mitte_cutout |

## Preliminary Representative Panel

| panel | link | type | score | reason | SUMO status |
|---:|---|---|---:|---|---|
| 1 | `4687257#0` | signal_or_intersection_candidate | 0.785945 | top signal_or_intersection_candidate | existing_berlin_mitte_cutout |
| 2 | `60333313` | arterial_corridor | 0.836119 | top arterial_corridor | existing_berlin_mitte_cutout |
| 3 | `226972815` | merge_or_ramp_candidate | 0.693594 | top merge_or_ramp_candidate | requires_new_sumo_cutout_or_expanded_coverage |
| 4 | `-159081776` | bridge_or_narrow_passage_candidate | 0.850241 | top bridge_or_narrow_passage_candidate | existing_berlin_mitte_cutout |
| 5 | `-159081775` | commercial_or_activity_center_corridor | 0.752720 | top commercial_or_activity_center_corridor | existing_berlin_mitte_cutout |
| 6 | `-4399488` | local_or_collector_corridor | 0.803803 | top local_or_collector_corridor | existing_berlin_mitte_cutout |
| 7 | `-24242882` | bridge_or_narrow_passage_candidate | 0.842083 | top remaining score | existing_berlin_mitte_cutout |
| 8 | `-176273730#2` | arterial_corridor | 0.824797 | top remaining score | existing_berlin_mitte_cutout |
| 9 | `4615457#0` | arterial_corridor | 0.814610 | top remaining score | existing_berlin_mitte_cutout |
| 10 | `1126170614` | arterial_corridor | 0.804501 | top remaining score | existing_berlin_mitte_cutout |

## Candidate Type Counts

| type | candidates |
|---|---:|
| arterial_corridor | 15072 |
| signal_or_intersection_candidate | 12365 |
| local_or_collector_corridor | 5474 |
| commercial_or_activity_center_corridor | 1688 |
| merge_or_ramp_candidate | 995 |
| bridge_or_narrow_passage_candidate | 636 |

## Interpretation

- This census creates the citywide parent population for real-road external validity.
- The current Berlin-Mitte four-edge smoke remains Layer 1; it should not be interpreted as the citywide bottleneck set.
- Candidates outside the existing Berlin-Mitte SUMO cutout require new SUMO cutouts or expanded SUMO coverage before micro simulation.
- The ranking now excludes very sparse peak-hour links and uses log-scaled flow/delay/exposure terms, so it is less likely to be dominated by isolated pathological travel-time observations.
- The score is preliminary because it uses `v6.4 / 1pct / 0it` outputs. Later versions should rerun the census on converged Open Berlin iterations and, if available, calibrated counts/speeds.

## Next Step

Review the top ranked candidates and the preliminary panel, then decide which candidates can be converted into SUMO micro-regions for a multi-bottleneck validation panel.
