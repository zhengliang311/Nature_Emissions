# Independent forensic audit — Stage 3A/3B

**Verdict: HOLD.** The implementation contains scientific and integrity blockers despite passing its existing unit tests.

Audited commit `7dc5ba0` against the [harness](workflow/03_diagnosis/batch_004_tier2_p0_closure_and_stage1b_1c_execution/neon_astra_harness_v8_7_stage3.md) and [master plan](02_execution_plan/PAPER1_V8_NS_MASTER_PLAN_AND_SLURM_PIPELINE_20261228.md).

Line references below use [P — Python](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py), [J — Java](scripts/stage11_v8_route_d/java/CoupledV8CordonScenario.java), and [T — Tests](scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py).

## P0 — Scientific and integrity blockers

| Finding | Evidence |
|---|---|
| **P0-1. Cross-scale double counting and omissions** | J290–308 assigns entire traversals to entry bins. P320–327, 345–363, 423–436 replaces peak-entry emissions with movement-time SUMO emissions. A traversal crossing 07:00 can remain in daily macro totals while its peak portion enters SUMO. Post-08:00 mapped activity can likewise overlap clearance. The algebraic residual remains zero. T188–199 misses this distinction. |
| **P0-2. Spatial and fleet mismatch** | P139–174, 205–208, 425–430 accepts `ALL_SIGNALIZED` across the full Berlin network despite geographically restricted Mitte demand. Actual input inspection found **7,039/8,000** passenger-eligible signalized approaches absent from both route files. Java excludes transit vehicles (J252–260), whereas SUMO substitution includes buses. |
| **P0-3. False strict convergence** | P471–480 uses aggregate vehicle-seconds and discharge instead of link-group TT and capacity. P516–519 accepts NaN TT or capacity residuals. P540–564 compares raw capacity against the previous damped capacity. A raw sequence `1 → 1.019 → 0.991` converged despite a **2.8% raw swing**. T210–241 misses these cases. |
| **P0-4. Unbounded censored emissions** | P480–482, 553–569, 1000–1006, 1067–1090 allows incomplete clearance without bounding residual emissions. Probes produced strict convergence with `sumo_cleared=False` and Stage 3B dominance with 99/100 arrivals against 100/100. This conflicts with master lines 85–87. |
| **P0-5. Stage 3B accepts corrupt accounting** | P984–1009, 1034–1039 trusts reconciliation flags and permits impossible balances. Probes returned `PASS` and dominance with 11 arrivals out of 10 due, −1 unfinished, negative TT, null collision totals, or reported V2 discrepancies of 55% and 81%. T385–438 lacks these cases. |
| **P0-6. Paired demand identity is insufficient** | P1017–1023, 1075–1078 checks configuration and total demand count only. Changing existing input-file or worker-code identities still produced `PASS`. Compare the existing identities emitted by `v8_3:84–110`. |

## P1 — Important integrity gaps

- **Readback coverage:** Removing every unmodified control link still passes. An empty disabled-arm readback also passes. P241–258, J141–150, T126–137.
- **Accounting completeness:** Duplicate link-bin rows can replace missing rows while preserving record count and zero substitution residual. A probe changed full-day coupled emissions from 90 to 0. P314–331, 639–641.
- **Evaluator consistency:** Altering a stored peak total by 1,000 kg produced `COMPLETE` with zero decomposition residual. `_panel` never reconciles stored horizons against trajectories. P756–765, 792–823.
- **Sham qualification:** Two seeds are accepted despite the master’s three-seed requirement. A nonconverged arm can retain `exceeds_sham_noise=True`. Failed reevaluation leaves previous CSV results intact. P715–724, 814–823, 1186–1189.
- **Offline input binding:** Reused manifests bypass the mapped-network comparison despite unconditional ×10 expansion. P301, 584–609.
- **Berlin CLI:** Actual edge ID `-33231769#1` causes argument parsing failure through `--controlled-edges`. P1147–1149. The metadata route works.

## P2 — Minor hygiene

Commit `7dc5ba0` adds three workflow documents beyond the harness’s three-file whitelist (harness lines 6–10).

## Verified correct

| Check | Result |
|---|---|
| Exact NCE onset and restoration | **PASS** — absolute 07:00/08:00 events, both capacity and speed. P213–235, J103–127. |
| MATSim capacity units | **PASS** — bundled `2025.0-PR3653` parser retains the XML number. Java divides veh/h by 3,600 exactly once and multiplies readback by 3,600. J123–127, 167. [MATSim SI specification](https://matsim.org/doxygen/classorg_1_1matsim_1_1core_1_1network_1_1_network_change_event.html). |
| Readback rejection | Missing modified links, wrong timestamps, numerical drift, incomplete restoration and NaN samples rejected. Java rejects `scaleFactor`. |
| Convergence basics | Fewer than three trace entries and threshold equality correctly rejected. |
| Berlin schedule | Actual in-memory scaling preserved vehicle types, routes, 44 bus flows, 569 stops and 223 eligible bus departures through the frozen runner. P366–406. |
| Algebra and bins | Correct bins 28–31 and 0–143, additive decomposition and AMF arithmetic. P51–59, 705–712. |
| Sham and ablations | Identity factors, TVN activation, paired independent sham seeds, single-pass one-way and pure-macro disabled branches are correctly separated. Missing or single sham seeds rejected. P522–544, 625–628, 680, 715–724. |
| Stage 3B electricity | Signed `net = gross − regen` correct. Missing listed runs, unequal counts and inconsistent electricity held. P1034–1038, 1075–1078. |
| Frozen files | **PASS** — zero changes to all 14 tracked `v8_0`–`v8_6` implementation and test files relative to `df2a2ef`. |

**Verification scope:** Three pure unit tests passed directly, supplemented by adversarial in-memory probes and inspection of the bundled MATSim bytecode. Python 3.10 AST grammar passed, and no incompatible standard-library calls were identified. The available interpreter was Python 3.13.12. The full pytest suite and Java compilation were deliberately excluded because they create files or invoke simulations.

**No files modified. No simulations executed.**

