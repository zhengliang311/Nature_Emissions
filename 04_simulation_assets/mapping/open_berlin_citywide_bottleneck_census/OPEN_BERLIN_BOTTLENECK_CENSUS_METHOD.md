# Open Berlin Citywide Bottleneck Census Method

Status: first citywide census generated from the Open Berlin `v6.4 / 1pct / 0it` smoke outputs.

## Inputs

- links: `05_experiment_runs/phase2_matsim_open_berlin_smoke/open_berlin_v6p4_1pct_0it/berlin-v6.4.output_links.csv.gz`
- events: `05_experiment_runs/phase2_matsim_open_berlin_smoke/open_berlin_v6p4_1pct_0it/berlin-v6.4.output_events.xml.gz`
- activities: `05_experiment_runs/phase2_matsim_open_berlin_smoke/open_berlin_v6p4_1pct_0it/berlin-v6.4.output_activities.csv.gz`
- trips: `05_experiment_runs/phase2_matsim_open_berlin_smoke/open_berlin_v6p4_1pct_0it/berlin-v6.4.output_trips.csv.gz`
- existing SUMO overlap mapping: `04_simulation_assets/mapping/open_berlin_to_sumo_mitte`
- sample rate used for full-scale-equivalent proxies: `0.01`
- minimum observed link traversals: `20`
- minimum peak-hour link traversals: `5`

## Ranking Variables

- `peak_hour_count`: observed road-mode link traversals from MATSim events in the 1% run.
- `full_scale_peak_hour_count_equiv`: `peak_hour_count / sample_rate`; used only as a screening proxy.
- `mean_delay_s`: observed mean link travel time minus free-flow link time.
- `total_delay_s`: `mean_delay_s * observed_road_vehicle_count`.
- `full_scale_total_delay_s_equiv`: `total_delay_s / sample_rate`; used only as a screening proxy.
- `peak_hour_vc_proxy`: full-scale-equivalent peak-hour count divided by MATSim link capacity.
- `activity_exposure_count`: activities plus trip endpoints assigned to the same link.
- `inside_existing_berlin_mitte_sumo_cutout`: whether the link is inside the current mapped Berlin-Mitte SUMO coverage.

## Score

```text
screening_score = 0.30 * normalized_log_peak_flow
                + 0.35 * normalized_log_total_delay
                + 0.15 * normalized_peak_vc
                + 0.10 * normalized_log_activity_exposure
                + 0.10 * existing_sumo_overlap
```

The log-scaled flow, delay, and activity terms reduce the chance that one sparse but pathological link dominates the parent population. The score is a first screening index, not a calibrated congestion truth. It is designed to create a ranked parent population for later representative bottleneck-panel selection.
