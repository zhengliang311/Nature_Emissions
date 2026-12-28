# Fig. 5 V5 Full-Panel Lane/FCD Forensics Note

## Purpose

This package upgrades the Fig. 5 lane/FCD evidence from the
five-candidate Berlin-Mitte subset to the full nine-candidate V5
Open Berlin panel. It assembles existing fixed-route SUMO
strategy-gate outputs and does not run a new simulation.

## Source Scope

- Human baseline: `human_baseline`
- Strategy: `trip_wide_mild_eco_weaker_p100`
- V5 candidates audited: 9
- Candidates ready for lane/FCD reuse: 9/9
- Rerun needed: False

The V5 Stage-2 root retained edgeData/emissions only, but the
original source strategy-gate packages retained `lane_60s.xml` and
`fcd.xml`. The rerun manifest confirms whether those source files
are sufficient for full-panel lane/FCD forensics.

## Main Full-Panel Findings

- 4 of 9 candidates cross the
  lane-level adverse queue-front threshold
  `delta(queue proxy) >= 30 s`.
- 9 of 9 candidates have a
  matching FCD vehicle trace on the onset or peak lane/time window.
- The maximum lane-level strategy-minus-human queue proxy increase
  is 226.99 s.
- Weighted cluster FCD changes are: high-VSP share
  -8.459 percentage points, idle/low-speed share
  0.081 percentage points, and mean speed
  1.167 m/s.
- The earliest lane queue-front signal appears at 6.0 min on candidate 4615457#0 (downstream lane 341080390_0), with delta queue proxy 48.87 s.

## Manuscript Interpretation

The full V5 panel now supports the physical claim more directly:
local trajectory-intensity diagnostics can improve while lane-level
queue-front burdens still appear. This is not just a summary-table
sign reversal and not only an edgeData aggregation artifact. It is
a lane/FCD expression of the preservation inequality:

`B_micro + B_outside + G_policy > R_queue + R_route + R_exposure`.

The strongest manuscript wording is therefore not "eco-driving
fails" or "eco-driving succeeds." The sharper claim is:

microscopic low-carbon benefits survive to the city scale only
when trajectory-intensity gains are not offset by queue-front,
route, and exposure rebound.

## Outputs

- `fig5_v5_lane_fcd_source_audit.csv`
- `fig5_v5_lane_fcd_rerun_manifest.csv`
- `fig5_v5_lane_fcd_queue_front_events.csv`
- `fig5_v5_lane_fcd_patient_zero_vehicle_events.csv`
- `fig5_v5_lane_fcd_patient_zero_vehicle_traces.csv`
- `fig5_v5_lane_fcd_forensics_summary.csv`
- `fig5_v5_full_panel_lane_fcd_forensics.png`
- `fig5_v5_full_panel_lane_fcd_forensics.svg`
