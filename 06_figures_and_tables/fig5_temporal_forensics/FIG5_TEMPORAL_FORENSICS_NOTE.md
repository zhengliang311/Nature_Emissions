# Fig. 5 Temporal-Forensics Package

## Purpose

This is the v2 hardening layer for Fig. 5. The previous package showed
summary-level physical forensics; this package adds time-resolved
evidence from SUMO `edge_60s.xml` outputs for the V5 multi-bottleneck
fixed-route panel.

## Input Scope

- Raw input root:
  `05_experiment_runs/phase3_open_berlin_multibottleneck_stage2_gate_root_v5`.
- Scenarios compared: `human_baseline` versus
  `trip_wide_mild_eco_weaker_p100`.
- Spatial scope: candidate-specific micro-region edges from
  `summary/hybrid_strategy_cluster_definition.csv`, split into
  upstream, cluster/core and downstream roles.
- Time normalization: each candidate is indexed by its own first SUMO
  edgeData interval, so patient-zero minutes are comparable within each
  local route-slice window.

## What The Proxies Mean

- Accumulation proxy = edge sampledSeconds / interval duration.
- Production proxy = speed-weighted accumulation proxy.
- Queue/spillback proxy = edge waiting time + time loss, aggregated by
  upstream/core/downstream role.
- Patient-zero edge = first edge/time window where strategy-minus-human
  queue, waiting or speed-relative deterioration exceeds the current
  diagnostic threshold.

These are edgeData diagnostics, not yet a full lane-level spillback
front or calibrated city MFD.

## Summary

- `production_accumulation_loop_area`: human=41.709804; strategy=17.641828; delta=-24.067977 (EdgeData production-accumulation proxy; sign/magnitude is a temporal-state diagnostic, not a calibrated city MFD.)
- `upstream_peak_weighted_delta_queue_proxy_s`: 100.824368 at minute 34.0 (Positive values mark time windows where strategy creates more waiting/time-loss pressure than human.)
- `cluster_peak_weighted_delta_queue_proxy_s`: 4.050783 at minute 21.0 (Positive values mark time windows where strategy creates more waiting/time-loss pressure than human.)
- `downstream_peak_weighted_delta_queue_proxy_s`: 102.945073 at minute 27.0 (Positive values mark time windows where strategy creates more waiting/time-loss pressure than human.)
- `all_micro_peak_weighted_delta_queue_proxy_s`: 172.693477 at minute 34.0 (Positive values mark time windows where strategy creates more waiting/time-loss pressure than human.)
- `candidate_count_with_adverse_onset`: 7 (First edge/time meeting queue, waiting or speed-relative adverse-onset thresholds.)
- `earliest_onset`: 4615457#0 edge 338573434#1 role upstream at minute 1.0 (Earliest detected local adverse physical signal in the fixed-route V5 SUMO panel.)

Earliest detected adverse onset: candidate `4615457#0`, edge `338573434#1`, role `upstream`, minute `1.0`.

## Manuscript Use

This package supports the physical part of the preservation theory:
the same microscopic strategy can alter the temporal state of the
bottleneck panel before MATSim behavior feedback is even considered.
It gives a reproducible bridge from summary evidence to direct
temporal-causal evidence.

## Outputs

- `fig5_temporal_forensics.png`
- `fig5_temporal_forensics.svg`
- `fig5_temporal_edge_rows.csv`
- `fig5_temporal_scope_timeseries.csv`
- `fig5_temporal_panel_timeseries.csv`
- `fig5_temporal_delta_timeseries.csv`
- `fig5_temporal_patient_zero_edges.csv`
- `fig5_temporal_forensics_summary.csv`

## Next Hardening

If publication-grade physical causality is required, add lane-level or
FCD-based outputs for the same candidates and rerun this package with
explicit queue-front propagation and vehicle trajectory evidence.
