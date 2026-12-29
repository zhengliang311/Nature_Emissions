**Implemented all five requested changes. The complete V8 suite passed with 575 tests, zero failures and zero skips.** All ten modified files are on the whitelist. The frozen controllers and all accounting thresholds remain unchanged.

## Implementation and verification

| Area | Verified result |
|---|---|
| XML precision | `--precision 6` produces six-decimal XML. The BEV regression retains the 2.0 transfer detection. |
| HBEFA4 cutoff | Independent nominal evaluation and narrow ±1e-5 endpoint checks pass in both cutoff directions. Deliberately corrupted NOₓ fails. |
| Cohort conservation | Real 0.5 s and 1.0 s tests confirm `depart <= end - dt`. Both windows achieve exactly zero residual. |
| Emergency stops | Cross-edge and same-edge 0.73 m stub regressions pass, including delayed lateral movement and zero upstream physical emissions. |
| `188865514#1` | Reproduced the 0.003714 discrepancy on the actual Berlin network and corrected the submillisecond exit accounting. |
| Collision teleports | Immediate reinsertion, delayed reinsertion and terminal teleport pass accounting checks. Safety failures remain recorded. |
| Stage 1C | GRG-H patient-zero support and three controlled-arm IDM robustness comparisons implemented. |
| Stage 2A/2B | Both guarded arms enabled by default. Single-guard operation remains supported. |
| Stage 2C | All four requested arms are supported throughout fitting, prediction freezing, treatment construction and evaluation. |

## Important findings

Three additional mechanical causes emerged during verification.

- Both the checkout and `48b9b55` already specified precision **10**. The historical two-decimal explanation therefore remains unconfirmed.
- SUMO's [MeanData implementation](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/output/MSMeanData.cpp#L142-L154) suppresses exiting-lane durations below 0.001 s. The live ledger now preserves this physical mass while correcting the XML comparison.
- HBEFA4 fuel cutoff depends on vehicle mass and frontal area. Passing the actual vehicle parameters resolved an independently reproduced bus failure.

Emergency-stop corrections now use an isolated native SUMO rate calculation before vehicle movement to avoid six-significant-digit CSV rounding.

## Exact verification output

Verified runtime versions:

```text
(22, 'SUMO 1.25.0')
Eclipse SUMO emissionsDrivingCycle 1.25.0
Eclipse SUMO sumo 1.25.0
```

```powershell
pytest scripts/stage11_v8_route_d/tests/ -q
```

```text
........................................................................ [ 12%]
........................................................................ [ 25%]
........................................................................ [ 37%]
........................................................................ [ 50%]
........................................................................ [ 62%]
........................................................................ [ 75%]
........................................................................ [ 87%]
.......................................................................  [100%]
============================== warnings summary ===============================
scripts/stage11_v8_route_d/tests/test_v8_1_controllers.py::test_full_qualification
  <frozen importlib._bootstrap>:488: DeprecationWarning: builtin type SwigPyPacked has no __module__ attribute

scripts/stage11_v8_route_d/tests/test_v8_1_controllers.py::test_full_qualification
  <frozen importlib._bootstrap>:488: DeprecationWarning: builtin type SwigPyObject has no __module__ attribute

scripts/stage11_v8_route_d/tests/test_v8_1_controllers.py::test_full_qualification
  <frozen importlib._bootstrap>:488: DeprecationWarning: builtin type swigvarlink has no __module__ attribute

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
575 passed, 3 warnings in 427.80s (0:07:07)
```

**Exit code 0.** All three warnings are SWIG deprecation warnings.

```powershell
git diff --stat
```

```text
 .../tests/test_v8_2_accounting.py                  | 252 ++++++++++++++++--
 .../tests/test_v8_3_tournament.py                  |  37 ++-
 .../stage11_v8_route_d/tests/test_v8_4_causal.py   |  43 +++-
 .../stage11_v8_route_d/tests/test_v8_5_phase.py    |  78 ++++--
 .../tests/test_v8_6_prospective.py                 |  53 +++-
 .../v8_2_catchment_observer_and_runner.py          | 282 ++++++++++++++++-----
 .../v8_3_batch_worker_and_tournament.py            |  39 ++-
 .../v8_4_stage1c_causal_factorial.py               |  34 +--
 .../v8_5_stage2_phase_diagram.py                   |  45 +++-
 .../stage11_v8_route_d/v8_6_stage2c_prospective.py |   9 +-
 10 files changed, 695 insertions(+), 177 deletions(-)
```

`git diff --check` also passed.

## Remaining evidence boundary

The archived Berlin summary still records **1,157/1,235 V2 passes**, with `grg_h_v8` ranked first and `INTEGRITY_HOLD` retained. The historical tournament and city canaries were not rerun. Stage 2C fitting was exercised with fixtures because the local archive lacks the complete per-run detector inputs.

The frozen `v8_7` audit also retains its previous full-cohort assumption for fixed windows, as required by the edit ban.

**Next step:** run the affected Berlin and Munich cases under the corrected accounting implementation before revising the historical integrity verdict.

