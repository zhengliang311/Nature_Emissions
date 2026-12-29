# Independent confirmation audit — `ebb77e4`

**Verdict: P0=0, P1=3, P2=0.**

Both original P0 defects are fixed. All eight original counterexamples are addressed in the current execution path. However, three related integrity gaps prevent confirmation of zero remaining P1 issues.

## Remaining P1 findings

**1. Stage 1C accepts stale Stage 1B CSV integrity decisions.**

`v8_4_stage1c_causal_factorial.py:89–106,124–143`

A 13-corridor, five-seed in-memory reproduction produced the following results for 100 due, 99 loaded and zero scheduled deferrals.

| Input | Stage 1C decision |
|---|---|
| `4e26081` exported CSV | Accepted |
| `ebb77e4` exported CSV | Rejected |
| Raw JSON | Rejected |

The CSV reader trusts the previously calculated integrity flag. Earlier exports require regeneration.

**2. Collision reinsertion can suppress a genuine pre-impact crossing.**

`v8_2_catchment_observer_and_runner.py:615–624,1446–1450,1536–1540,1635–1644`

Using the committed Berlin short-link fixture, simulated TraCI observations produced zero recorded crossings despite a resolved physical crossing at 0.167 s before impact. Both invalid and unresolved counters remained zero.

This changed Stage 1C's two-slot-loss detection from absent to present in an in-memory comparison.

`v8_4_stage1c_causal_factorial.py:319–359`

**3. Stage 2A/B can still shrink the evaluation denominator through omitted penetration levels.**

`v8_5_stage2_phase_diagram.py:46–54,251–256,936–978,1069–1097`

Expected penetration levels are inferred from submitted observations.

| Synthetic panel | Supported slices | Verdict |
|---|---:|---|
| Complete | 24/33 | Fail |
| Three unsupported penetration levels omitted | 24/24 | Pass |

The expected-controller check works, but complete penetration-level omission remains undetected.

## Original eight findings

| Finding | Confirmation | Evidence |
|---|---|---|
| P0-1 Legacy conservation | Fixed | `v8_3_batch_worker_and_tournament.py:338–415,637–638` |
| P0-2 Reinsertion `KeyError` | Fixed | `v8_2_catchment_observer_and_runner.py:615–624` |
| P1-1 Unfinished teleport diagnostics | Fixed | `v8_2_catchment_observer_and_runner.py:1440–1445,1879–1886` |
| P1-2 Raw JSON/CSV parity | Fixed for fresh exports | `v8_4_stage1c_causal_factorial.py:70–106` |
| P1-3 Missing controller arms | Fixed for observed levels | `v8_5_stage2_phase_diagram.py:1069–1105` |
| P1-4 Locked arm subsets | Fixed | `v8_6_stage2c_prospective.py:594–602,652–671,1096–1108` |
| P1-5 Treatment provenance | Fixed | `v8_3_batch_worker_and_tournament.py:130–159`, `v8_6_stage2c_prospective.py:779–785` |
| P2-1 Deferred-departure naming | Fixed | `v8_2_catchment_observer_and_runner.py:1895–1914` |

The `0.002` reconciliation tolerances and ten-decimal precision remain intact. The single-GRG prospective evaluation also passed an in-memory 240-run synthetic panel, with missing or mismatched provenance correctly triggering `INTEGRITY_HOLD`.

**Verification scope:** Exact committed diff, source inspection and isolated in-memory probes. No files modified, native SUMO execution, server activity or independent rerun of the reported 607-test suite.

**Final verdict: P0=0, P1=3.**