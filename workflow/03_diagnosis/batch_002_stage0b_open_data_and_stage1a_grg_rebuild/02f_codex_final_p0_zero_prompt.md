# Final Independent Read-Only Confirmation Audit (Commit a3761c4 — Stage 1B Clearance)

**Mode**: STRICT `read-only` forensic audit. Do NOT modify any repository files or submit any server jobs. Reply in English.

## Audit Scope
Verify commit `a3761c4c5e8002abb53c6b9ab39c937cb7ab2fd5` against `b4637e7dfa898bbe13b8b1ef777705cb981fb637` in `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py` and `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`.

## Verification Checklist
1. **`P0-02` strict split-edge self-denominator**: Verify `reconcile()` rejects a wrong-lane swap on a split edge even when embedded in 1,000 veh-s of correctly matched background, while genuine runs pass `within_0_2_percent=True`.
2. **`P0-03` equal-length parallel connectors (`joinedS_47` and `4782481_2`)**: Verify `planned_next_lane` from pre-step `getNextLinks` resolves longitudinal receiving lane and link index accurately on both natural `speedGain` and 0.5-s lane-change probes.
3. **`P1-14` reservoir removal**: Verify `unsubscribe(vid)` precedes `remove(vid)` and native `libsumo` advances 10+ steps past removal without `TraCIException`.
4. **`P1-15` event trace validation**: Verify `export_event_trace=True` without `out_json` fails fast BEFORE launching SUMO, while explicit paths succeed.
5. **Canary real-network fixes C1/C2/C3**:
   - `C1`: Positional lane indexing (`str(i)`) handles multi-lane internal edges with duplicate XML `index="0"`.
   - `C2`: Off-road parked buses (`stopState & 2`) are not falsely marked invalid/incomplete; bay-entry deceleration (`emissionsDrivingCycle` batched once per emission class) + blocked-reentry idling reconcile live vs XML within `<= 0.2%` across CO2, NOx, PM10, CO, and electricity!
   - `C3`: Mid-block `controlled_edges` approaching a controlled TLS resolve their downstream stop-line movement cleanly (accounting for downstream stop-line standing queue), while vehicles without an upcoming controlled TLS report `"no_controlled_tls"`.
6. **Check for any new P0/P1 regressions** in the diff `b4637e7..a3761c4` and run `pytest` (using tempdir/in-memory only, zero repo writes).

## Required Output Format
Provide a concise evidence-backed report ending with:
```json
{
  "P0 count": 0,
  "P1 count": 0,
  "closed_items": ["P0-02", "P0-03", "P1-14", "P1-15", "C1", "C2", "C3"],
  "new_p0": [],
  "new_p1": [],
  "verdict": "pass"
}
```
(Use `"fix_required"` only if a concrete, reproducible P0 or P1 defect exists.)
