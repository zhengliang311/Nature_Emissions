**All eight findings are closed.** The final suite passed **607 tests, with 0 failures and 0 skips**. Only the ten whitelisted files changed. All `0.002` thresholds and `--precision 10` remain intact.

| Finding | Resolution |
|---|---|
| P0-1 | Exact numerical cohort conservation with schedule-derived legacy deferrals. Removed the ten-vehicle allowance and flag-only bypass. |
| P0-2 | Same-step collision reinsertion no longer raises `KeyError` or fabricates crossings. |
| P1-1 | Unresolved movements invalidate tripinfo conservation and surface in diagnostics. |
| P1-2 | Stage 1B and Stage 1C share the accounting integrity predicate. |
| P1-3 | Stage 2A/B rejects missing expected controller arms unless explicitly configured otherwise. |
| P1-4 | Stage 2C supports valid locked arm subsets throughout execution and evaluation. |
| P1-5 | Treatment provenance survives worker execution and is verified during evaluation. |
| P2-1 | New outputs use `deferred_substep_departures`. |

Stage 2C evaluation now requires the same `--git-commit-sha` supplied during treatment manifest construction.

The initial full run exposed five stale six-decimal test expectations. I corrected them for ten-decimal output and retained separate legacy fuel-cutoff regression coverage.

## Exact final verification outputs

### `pytest scripts/stage11_v8_route_d/tests/ -q`

```text
........................................................................ [ 11%]
........................................................................ [ 23%]
........................................................................ [ 35%]
........................................................................ [ 47%]
........................................................................ [ 59%]
........................................................................ [ 71%]
........................................................................ [ 83%]
........................................................................ [ 94%]
...............................                                          [100%]
============================== warnings summary ===============================
scripts/stage11_v8_route_d/tests/test_v8_1_controllers.py::test_full_qualification
  <frozen importlib._bootstrap>:488: DeprecationWarning: builtin type SwigPyPacked has no __module__ attribute

scripts/stage11_v8_route_d/tests/test_v8_1_controllers.py::test_full_qualification
  <frozen importlib._bootstrap>:488: DeprecationWarning: builtin type SwigPyObject has no __module__ attribute

scripts/stage11_v8_route_d/tests/test_v8_1_controllers.py::test_full_qualification
  <frozen importlib._bootstrap>:488: DeprecationWarning: builtin type swigvarlink has no __module__ attribute

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
607 passed, 3 warnings in 427.96s (0:07:07)
```

### `git -c safe.directory=E:/papers/Nature_Emissions diff --stat`

```text
 .../tests/test_v8_2_accounting.py                  |  71 ++++++++++--
 .../tests/test_v8_3_tournament.py                  | 105 +++++++++++++++---
 .../stage11_v8_route_d/tests/test_v8_4_causal.py   |  56 ++++++++--
 .../stage11_v8_route_d/tests/test_v8_5_phase.py    |  55 +++++++++-
 .../tests/test_v8_6_prospective.py                 | 112 +++++++++++++++++--
 .../v8_2_catchment_observer_and_runner.py          |  39 +++++--
 .../v8_3_batch_worker_and_tournament.py            | 122 ++++++++++++++-------
 .../v8_4_stage1c_causal_factorial.py               |  31 +++---
 .../v8_5_stage2_phase_diagram.py                   |  48 +++++++-
 .../stage11_v8_route_d/v8_6_stage2c_prospective.py | 114 +++++++++++--------
 10 files changed, 589 insertions(+), 164 deletions(-)
```

### `git -c safe.directory=E:/papers/Nature_Emissions diff --check`

No output. Exit code `0`.

All three commands exited `0`. Git's filesystem cache was disabled for the verification processes after it reported permission errors on unrelated directories. No persistent Git settings changed.

No commit or server experiment was launched.

