# Fig. 5 Lane/FCD Forensics Note

## Purpose

This package upgrades the Fig. 5 physical-mechanism evidence from edgeData-only
proxies to lane-level and vehicle-trajectory evidence. It uses existing SUMO
fixed-route outputs and does not run a new simulation.

## Source Scope

- Source root: `05_experiment_runs\phase3_open_berlin_multibottleneck_weighted_panel_strategy_gate_v1`
- Human baseline: `human_baseline`
- Strategy: `trip_wide_mild_eco_weaker_p100`
- Complete lane/FCD candidate count: 5
- Important scope note: this is the Berlin-Mitte five-bottleneck FCD subset.
  The later V5 nine-candidate panel retained edge/emission outputs but not
  lane/FCD files, so this package is a mechanism-hardening subset rather than
  the final full-panel lane/FCD census.

## Main Lane/FCD Findings

- 4 of 5 candidates show a lane-level
  adverse queue-front signal using the threshold
  `delta(queue proxy) >= 30 s`.
- 5 candidates have a matching FCD vehicle on the
  onset/peak lane and time window, allowing a patient-zero trajectory trace.
- The maximum lane-level strategy-minus-human queue proxy increase is
  226.99 s.
- Weighted cluster FCD changes are: high-VSP share -18.090
  percentage points, idle/low-speed share -0.020 percentage points,
  and mean speed 2.679 m/s.
- The earliest lane queue-front signal appears at 6.0 min on candidate 4615457#0 (downstream lane 341080390_0), with delta queue proxy 48.87 s.

## Interpretation For The Manuscript

These results make the physical claim sharper: the adverse city-scale outcome
is not only a MATSim behavioral artifact and not only an edgeData aggregation
artifact. In at least part of the real-road SUMO evidence, the strategy changes
lane-resolved queue burden and produces identifiable vehicle-level low-speed
events near the onset/peak lane. This supports the forensic chain:

`micro control -> lane queue-front / discharge disturbance -> link cost signal
-> route/mode/exposure response -> city-scale AMF`.

The result should still be worded carefully. It is a hardening subset, not a
final full-city lane/FCD proof. The full Nature-grade version should regenerate
lane/FCD outputs for the nine-candidate V5 panel or for the final Open Berlin
bottleneck census panel.

## Outputs

- `fig5_lane_fcd_source_audit.csv`
- `fig5_lane_fcd_lane_rows.csv`
- `fig5_lane_fcd_lane_delta_rows.csv`
- `fig5_lane_fcd_queue_front_events.csv`
- `fig5_lane_fcd_fcd_rows.csv`
- `fig5_lane_fcd_fcd_summary.csv`
- `fig5_lane_fcd_patient_zero_vehicle_events.csv`
- `fig5_lane_fcd_patient_zero_vehicle_traces.csv`
- `fig5_lane_fcd_forensics.png`
- `fig5_lane_fcd_forensics.svg`
