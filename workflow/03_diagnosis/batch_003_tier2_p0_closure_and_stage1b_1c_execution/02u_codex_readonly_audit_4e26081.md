# Independent forensic audit — `4e26081`

**Verdict: P0=2, P1=5, P2=1.** The numerical reconciliation thresholds remain intact. The commit does not satisfy the requested zero-loss and evaluation-integrity guarantees.

## P0 — Blocking

**1. Legacy compatibility converts failed conservation into a pass.**

`v8_3_batch_worker_and_tournament.py:340–364,381–413`

- Legacy successful flags bypass numerical verification entirely.
- Explicit failures with up to **10 missing vehicles** are accepted without establishing their scheduled departure times.
- An in-memory counterexample with 100 due, 99 loaded, residual 1 and subsequent complete clearance returned `True`. The same discrepancy under the new format correctly returned `False`.

This relaxation propagates into Stage 1C and Berlin Stage 2C development through `v8_4_stage1c_causal_factorial.py:70–75,99–101` and `v8_6_stage2c_prospective.py:291–301`.

**2. Same-step collision reinsertion can crash the observer.**

`v8_2_catchment_observer_and_runner.py:615–621,1426–1447,1526–1536,2068–2071`

A vehicle reinserted on another lane remains visible, while its transition is deliberately skipped. The discharge observer subsequently accesses `transitions[vid]` unconditionally.

**Reproduced `KeyError`** using the committed methods with simulated TraCI observations. Execution aborts before final safety accounting.

## P1 — Substantive gaps

| Finding | Evidence |
|---|---|
| Unresolved teleport movement can escape diagnostics for unfinished vehicles. An in-memory example passed tripinfo reconciliation with zero reported invalid samples despite an incomplete vehicle. | `v8_2_catchment_observer_and_runner.py:1437–1441,1799–1811,1881,2182–2184` |
| Stage 1C raw JSON and CSV acceptance differ. A run with an unresolved lane transition was rejected by Stage 1B integrity checking but accepted by Stage 1C's raw-input path. | `v8_3_batch_worker_and_tournament.py:409–413` · `v8_4_stage1c_causal_factorial.py:70–75,88–101` |
| Stage 2A/B permits omitted controller arms without invalidating the evaluation denominator. A synthetic panel excluding `grg_h_v8` achieved 25/25 supported slices and `passed=True`. | `v8_5_stage2_phase_diagram.py:217–221,936–978,1069–1079,1122–1123` |
| Stage 2C accepts and seals a subset through `--focal-arms`, then rejects that same prediction file during manifest construction or evaluation. | `v8_6_stage2c_prospective.py:596,634–647,707,1050,1136` |
| Stage 2C writes prediction-lock and commit identities into manifest metadata, but the worker discards that metadata and evaluation does not verify it. Prospective provenance is therefore incomplete. | `v8_6_stage2c_prospective.py:704–722,752–767` · `v8_3_batch_worker_and_tournament.py:129–157` |

## P2 — Minor

`unloaded_substep_boundary` measures deferred eligibility, including vehicles already preloaded by SUMO. Its name misrepresents the quantity.

`v8_2_catchment_observer_and_runner.py:1893–1909`

## Confirmed correct

- **Sub-millisecond exits.** Physical live mass is retained. Corrections apply exclusively to moving, nonterminal segments satisfying `0 < dt < 0.001`. Boundary probes passed. `v8_2_catchment_observer_and_runner.py:1414–1424`
- **HBEFA4 bracket.** Nominal evaluation precedes probing. Only failed HBEFA4 decelerations qualify. The zero/nonzero jump and a single endpoint satisfying all five lifetime tolerances are required. Continuous changes and fifth-field mismatches failed correctly. `v8_2_catchment_observer_and_runner.py:1776–1785,1850–1881`
- **Reconciliation and emergency stops.** The `0.002` thresholds, tripinfo prerequisite, corrected-lane and sibling-lane checks remain intact. The isolated native rate call enforces zero acceleration and subprocess success. `v8_2_catchment_observer_and_runner.py:803–804,825–878,1658–1694,1716–1722`
- **Fresh conservation.** Discrete departure eligibility and complete-clearance aggregate balances are correctly implemented. `v8_2_catchment_observer_and_runner.py:1888–1909,1934–1978`
- **Safety gates.** Native counters remain recorded for completed runs. The unchanged tournament gate rejects excess collisions and teleports relative to matched `no_eco`. Equal nonzero counts are permitted. `v8_2_catchment_observer_and_runner.py:1330–1336,1885–1886` · `v8_3_batch_worker_and_tournament.py:436–439,513–526`
- **Controller wiring.** Both GRGs enter Stage 1C robustness comparisons. Glidepath remains dependent on focal selection there. Stage 2A/B defaults and Stage 2C include both requested controllers. No direct held-out treatment-outcome leakage into prediction features was identified. `v8_4_stage1c_causal_factorial.py:114–118,504–507,713–726` · `v8_5_stage2_phase_diagram.py:52–53,891–910` · `v8_6_stage2c_prospective.py:46–47,481–491,509–528,591–635`

**Scope:** Strictly read-only inspection of the five committed files, supplemented by isolated in-memory counterexamples. No files changed, native SUMO execution, external code inspection or independent reproduction of the claimed 575 tests.