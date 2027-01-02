# Neon Surgical Harness — Close Tier-L P1-01, P1-02, and P2-01 on `v8_2` (`7cb971c`)

## Context
The independent read-only Tier-L audit (`workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/codex_tierL_audit_7cb971c.md`) confirmed `P0 = 0` (all scientific integrity invariants PASS) and identified three small deterministic edge cases in `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py` (`7cb971c`). Close ALL THREE cleanly in one minimal pass.

## Exact Items to Close
1. **P1-01 (Teleport + emergency-stop composition)**:
   - When a reinserted vehicle retains a virtual sibling's reminder (`previous.teleport_reminder` non-empty) and subsequently encounters emergency stop clipping on a downstream short lane, compose `_audit_stop` / `_finish_stop_entries` cleanly with the virtual reminder's sampled mass so the virtual sibling and physical lane do not double-subtract/misallocate.
   - Add a regression test in `test_v8_2_accounting.py` exercising combined teleport-reinsertion + downstream emergency-stop clipping.
2. **P1-02 (Warmup virtual entry -> scoring-window physical reinsertion on ordinary non-split edges)**:
   - In `_teleport_reminder`, handle `entered < self.start` (missing detector registration across warmup -> scoring boundary) **before** excluding `edge not in self.net["split_edges"]`, and record the one-sided missing-registration restoration separately from zero-sum sibling transfers (or into `zero_entry_drop` / dedicated missing-registration field without breaking `teleport_lane_delta` zero-sum semantics).
   - Add a regression test exercising warmup teleport entry + scoring-window reinsertion on an **ordinary non-split edge** (e.g., blocked-collision fixture with scoring starting during teleport).
3. **P2-01 (Submillisecond terminal overshoot on a single-segment arrival)**:
   - In `_transfer_teleport` / terminal arrival handling, recognize a single-segment terminal lane-end overshoot (`0 < dt < 0.001` where vehicle overshoots lane length on direct arrival) so SUMO's `NUMERICAL_EPS` discard is matched cleanly instead of subtracting from the virtual lane.
   - Add a regression test covering single-segment submillisecond terminal overshoot on a reinserted vehicle.

## Hard Constraints & Whitelist
- **ONLY edit**: `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py` and `scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py`.
- Keep all thresholds (`0.002`), event counters (`collisions_total`, `teleports_total`), traffic physics, `catchment_sha256`, `ACCOUNTING_VERSION`, and Python 3.10 AST compatibility strictly unchanged.
- Run `pytest -q scripts/stage11_v8_route_d/tests/test_v8_2_accounting.py` (with SUMO 1.25.0 matching `libsumo` and `sumo`) AND Python 3.10 AST check, and report the exact diff & pass count in English.
