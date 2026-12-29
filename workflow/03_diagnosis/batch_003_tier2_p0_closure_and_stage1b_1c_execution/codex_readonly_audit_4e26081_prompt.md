# Independent Read-Only Forensic Audit — Commit `4e26081` (`v8_2`–`v8_6`)

Reply in **English**. You are in **strict `read-only` sandbox mode**.

Inspect ONLY commit `4e26081` (`git show 4e26081 -- scripts/stage11_v8_route_d/`) across:
- `v8_2_catchment_observer_and_runner.py`
- `v8_3_batch_worker_and_tournament.py`
- `v8_4_stage1c_causal_factorial.py`
- `v8_5_stage2_phase_diagram.py`
- `v8_6_stage2c_prospective.py`

Verify strictly against these forensic anti-cheating criteria:
1. **No threshold weakening or silent error hiding**: Verify every `0.002` (0.2%) reconciliation, `tripinfo`, stop-entry, sibling-lane, and conservation guard remains strict. Specifically audit:
   - Sub-millisecond exit drop (`MSMeanData::notifyMove` `< 0.001 s`): confirm physical live mass is preserved and XML adjustment applies ONLY to exiting lanes with `0 < dt < 0.001 s`, never non-exiting lanes or larger durations.
   - HBEFA4 fuel-cutoff bracket (`v ± 1e-5`): confirm nominal evaluation runs first, bracket only triggers on decelerating vehicles straddling a genuine zero/nonzero cutoff jump, and all 5 pollutants must pass `<= 0.002`.
   - `fixed_window` discrete-step `depart <= end - dt` and `v8_3` legacy compatibility: confirm zero vehicles can be lost or fabricated in either `fixed_window` or `complete_clearance`.
   - Emergency-stop isolated native SUMO rate call & collision-teleport accounting: confirm safety failures (`collisions_total`, `teleports_total`) remain strictly recorded and still fail candidate safety gates.
2. **Stage 1C / 2A-2B / 2C `grg_h_v8` + `glidepath_ead_v8` wiring**: Confirm zero leakage, zero broken evaluation contracts, and exact consistency across `v8_4`, `v8_5`, `v8_6`.

Output a concise severity-ranked report (`P0` blocking bugs / anti-cheating violations, `P1` substantive gaps, `P2` minor notes) with exact file:line citations. If zero P0/P1 exist, explicitly state `P0=0, P1=0`.
