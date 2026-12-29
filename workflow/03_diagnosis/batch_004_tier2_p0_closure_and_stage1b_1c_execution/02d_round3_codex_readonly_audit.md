# Round 3 Independent Forensic Audit

**Verdict — `FIX_REQUIRED`**

**P0 = 5 · P1 = 4 · P2 = 1**

Audited local HEAD `00ecef91c9724603c965115d6a27c913bcf12dfd` against `03_web_pro_round2_review.md:81–236,322–386,446–536` and `04_triage_decision.md:26–32`.

All six source modules and corresponding test suites were inspected. Targeted in-memory probes reproduced several defects beyond the existing regression tests. P0 counts refer to the five original blocker categories, counted once each.

## P0 — Remaining blockers

### P0-01 — V2 can still accept a complete wrong-lane transfer

**Status: Partially closed.**

The original Web counterexample correctly fails both accounting versions. However, V2 normalizes electricity discrepancies using live gross consumption plus regeneration, allowing a spatial error to disappear under offsetting electricity flows.

| In-memory counterexample | V1 | V2 |
|---|---:|---:|
| Wrong-lane transfer, 0.001 Wh net, 2 Wh matched elsewhere | Reject | Reject |
| Same transfer, +1 Wh consumption and −0.999 Wh regeneration | Reject | **Pass** |

The second case has zero emergency stops. Its individual-edge error falls from 2.0 to 0.0010005 despite complete displacement of the net mass.

**Evidence:** `v8_2_catchment_observer_and_runner.py:675–677,765–770,1841`; `test_v8_2_accounting.py:1215–1249`.

The emergency-stop audit also lacks independent event confirmation. Its trigger requires an edge transition, zero speed and remaining lane distance ≤0.25 m. A SUMO emergency-stop warning is optional. The correction copies observed non-upstream segment allocations into the XML reference, so errors within those copied allocations can cancel. An unrelated wrong-lane error receives no blanket exemption.

`tripinfo_conservation` independently checks aggregate tracked lifetime emissions within **0.2%**, excluding removed vehicles. It does not establish exact per-vehicle or spatial conservation.

**Evidence:** `v8_2_catchment_observer_and_runner.py:803–817,1345–1346,1376–1380,1429–1451,1482–1506,1514–1579`.

**Required correction:** Preserve structural wrong-lane rejection under regeneration and independently confirm emergency-stop identity before applying corrections.

### P0-02 — Warmup reservoir removals break scored-cohort conservation

**Status: Partially closed.**

The ordinary fixed-window, clearance and top-level ledgers correctly exclude completed warmup trips and accumulate running, parked and pending-insertion vehicle-time.

However, reservoir deletion operates during warmup. The denominator subtracts only pre-scoring arrivals, while removals are counted only inside scored windows.

An in-memory reproduction with one warmup deletion and one pending vehicle produced:

- Reported demand `D = 2`
- `A + R + W + reservoir_removed = 1`
- Conservation residual `+1`
- Emissions reconciliation `True`

Stage 1C accepts this failed conservation state because `_reconciled` checks emissions alone. Stage 2 has the same downstream omission.

**Evidence:** `v8_2_catchment_observer_and_runner.py:1217–1234,1323–1332,1415–1426,1585–1597,1819–1823`; `v8_4_stage1c_causal_factorial.py:67–68,267–273,462–463`; `v8_5_stage2_phase_diagram.py:743–753`; `test_v8_2_accounting.py:453–476,786–826`.

Additionally, the runner can terminate at the clearance cap with unfinished demand. A synthetic panel with 95% completion in every arm still returned `FORK1_PASS`. The residual-outcome bounds requested in `03_web_pro_round2_review.md:123` remain absent.

### P0-03 — Incomplete candidate evidence can still manufacture Fork 2

**Status: Partially closed.**

The four verdict branches are mutually exclusive. Confirmed accounting failures produce `INTEGRITY_HOLD`, and omitted required comparators produce `INCOMPLETE_EVIDENCE`.

The remaining defect is that **one candidate is sufficient to declare the candidate evidence complete**. The evaluator does not establish that all eligible candidates were assessed or independently eliminated.

Using the existing tournament test fixture:

| Evaluated panel | Result |
|---|---|
| 12 comparators + `grg_h_v8`, 845 runs | `FORK2_ELIGIBLE` |
| All 19 arms, 1,235 runs | `FORK1_PASS`, winner `grg_v8` |

Both results were reproduced in memory. A missing individual result file instead raises `FileNotFoundError` without emitting an evidence verdict.

**Evidence:** `v8_3_batch_worker_and_tournament.py:176–181,461–499`; `test_v8_3_tournament.py:276–300,310–331,473–502`.

**Required correction:** Distinguish confirmation of selected finalists from rejection of the complete eligible candidate set. Require the appropriate candidate-selection evidence before declaring Fork 2.

### P0-04 — Discharge rescue can certify the wrong causal event

**Status: Open.**

The original `MAX_OUT → MIN_OUT` counterexample is correctly rejected. Signal restoration, pre-intervention trajectory matching, positive excess queue-time and IDM recurrence checks are present.

The discharge mechanism still admits a false-positive sequence.

| Event | Time relative to cycle start |
|---|---:|
| Baseline crossings | 2, 4, 45, 48 s |
| Treatment crossings | 6, 8 s |
| Initial two-crossing deficit disappears | 8 s |
| Queue divergence | 30 s |
| Persistent two-crossing deficit develops | 48 s |
| Additional rescue crossing | 89 s |

The implementation identifies the lost crossing at 4 s, declares precedence, and accepts the 89 s crossing as restoration. With matched history, positive excess and IDM recurrence supplied, the actual eligibility and gate functions returned **`passed=True`**.

The existing regression test explicitly accepts restoration at 179.5 s following queue onset at 120 s.

**Evidence:** `v8_4_stage1c_causal_factorial.py:306–331,366–367,601–644,718–744`; `test_v8_4_causal.py:230–259,555–566`.

Two additional qualifications matter:

- Temporal precedence uses `<=`, allowing simultaneous events.
- The sham criterion uses `abs(sham) < .15 OR abs(sham) < .5*rho`. A 40% sham fails against 60% rescue but **passes against 90% rescue**. This follows the later implementation specification, although it does not guarantee negligible sham effects.

The cumulative-flow check also substitutes end-of-bin pending stock for mean pending stock.

**Evidence:** `v8_4_stage1c_causal_factorial.py:488–504,730–734`; `v8_2_catchment_observer_and_runner.py:835–855`.

### P0-05 — The shadow model does not reproduce native actuated signal execution

**Status: Partially closed.**

The original algebraic cancellation is eliminated. Treatment observations are separated from predicted criticality, and the storage quantities respond to the perturbation.

Three physical discrepancies remain.

1. `_arrival_calls` retains detector entries only. Native SUMO actuation uses detector occupancy and time since the last exit. A vehicle entering at 8 s and still covering the loop at minimum green 12 s produces a shadow termination at 12 s with a 3 s gap threshold, despite an occupied detector. See [SUMO actuation logic](https://sumo.dlr.de/doxygen/d9/d16/_m_s_actuated_traffic_light_logic_8cpp_source.html#l00987) and [induction-loop timing](https://sumo.dlr.de/doxygen/d3/dab/_m_s_induct_loop_8cpp_source.html#l00359).
2. `_phase_inputs` discards calls beyond the untreated phase ending. `_shadow_service` keeps subsequent phase starts fixed. Perturbed termination times therefore cannot propagate through the signal sequence.
3. Thirty-second storage bins apply all arrivals before allocating the bin’s service. Five arrivals after a green ends at 42 s can incorrectly consume its earlier service within the 30–60 s bin. The reproduced upstream peak was zero.

**Evidence:** `v8_5_stage2_phase_diagram.py:325–348,454–457,760–814,817–842`; `test_v8_5_phase.py:260–305`.

The persistent-storage criterion and dual 80% gates are correctly implemented for supplied slices at `v8_5_stage2_phase_diagram.py:309–322,864–906`.

## P1 — Material follow-up defects

| ID | Finding | Exact evidence |
|---|---|---|
| P1-01 | Resume verifies canonical configuration and both source modules, but input-file contents remain unchecked. Changing a same-path intervention or route file can preserve the fingerprint. Changing `export_event_trace` also preserves it, allowing required traces to remain absent. | `v8_3_batch_worker_and_tournament.py:68–87,106–127`; `test_v8_3_tournament.py:120–155` |
| P1-02 | GRG-H can issue advice where original GRG abstains. With upstream occupancy 14/15, no approaching traffic and the subject already on the lane, GRG abstained while GRG-H commanded 11.25 m/s. Empty movement observations also leave stale latch history. The proposed multiplicative guard relation is therefore violated. | `v8_1_controllers_and_qualification.py:224–243,517–557,598–608,684–693`; `v8_2_catchment_observer_and_runner.py:1028–1039`; `test_v8_1_controllers.py:365–425` |
| P1-03 | The patient-zero builder correctly creates ten treatments and nine distinct controls. Its output lacks the per-vehicle command and guard histories needed to reconstruct the first consequential advisory episode. The later ten-case specification also substitutes a second Mitte 1003 arm for the review’s Mitte 1005 case. | `v8_4_stage1c_causal_factorial.py:50–55,186–217`; `v8_2_catchment_observer_and_runner.py:635–640,1185–1216,1827–1831`; `03_web_pro_round2_review.md:344–361` |
| P1-04 | Paris `_paris_days` assumes dataset `exports/json` supports `offset`. The [official Explore v2.1 API](https://help.opendatasoft.com/apis/ods-explore-v2/explore_v2.1.html#tag/Dataset/operation/exportRecords) documents `limit=-1` for complete exports without dataset-export pagination. Ignored offsets repeat full pages indefinitely. The mock supplies shorter responses by invocation count. | `v8_0_empirical_open_data.py:1160–1161,1297–1316`; `test_v8_0_empirical.py:617–630` |

The Paris defect is reachable at the project's actual scale. The archived seven-day extract contains 500,304 records and explicitly identifies `limit=-1`. That archive does not demonstrate corruption, but its acquisition differs from the current implementation. See `V8_0_MULTICITY_EXPOSURE.json:3730–3736,3836`.

## P2 — Integration defect

**P2-01.** Stage 2 offers `grg_h_v8` as a focal arm while defaulting to the historical 648-case qualification JSON. The available file contains 18 response keys and no GRG-H entry. Selecting GRG-H therefore raises `KeyError` at positive penetration unless a newer qualification file is supplied.

`v8_5_stage2_phase_diagram.py:694–702,824,1043,1055–1057`.

## Confirmed correct behavior

| Audit item | Finding |
|---|---|
| Multi-hop fan-out | All seven hint-precedence cases passed against the extracted Berlin road connections. Post-junction lateral attribution is preserved. `v8_2_catchment_observer_and_runner.py:333–369,1405–1414`; `test_v8_2_accounting.py:1594–1633`. |
| Physical emissions | Emergency-stop adjustments modify the XML comparison reference without rewriting `self.live`. Raw V1 and catchment-relative errors remain available. `v8_2_catchment_observer_and_runner.py:726–738,799–824,1393–1399`. |
| Tournament comparators | All 12 comparators retained, plus three mandatory candidates and top-k challengers. Default 17 arms. Catchment, exterior and system contrasts use consistent paired aggregation. `v8_3_batch_worker_and_tournament.py:43–49,235–241,297–300,379–398`. |
| Original GRG | Original controller decision logic remains unchanged against `c15addc9`. GRG-H forecasts use local observations with no detected corridor or future-outcome leakage. Solid-red and non-accelerating command guards remain intact. `v8_1_controllers_and_qualification.py:209–221,305–328,598–608,675–715`. |
| Hamburg | Restricted 0–10 s models, nonlinear bins, controller-day clustering, reporting-delay exclusion and unique-controller sensitivity are correctly implemented. `v8_0_empirical_open_data.py:133–170,260–279,316–399`. |
| Paris and NYC | Within-arc/hour fixed effects and borough-specific support labels are correctly implemented. `v8_0_empirical_open_data.py:1284–1294,1338–1419,1495–1502`. |

## Evidence limitations

- **NGSIM:** The stored 250/250 result establishes automated waveform verification. Manual review remains explicitly pending. `V8_0_NGSIM_250_AUDIT_SUMMARY.json:2–5,42`; `V8_0_NGSIM_QUEUED_DISCHARGE.json:1051`.
- **Hamburg:** Eight observed mornings and 48 controller-day clusters are documented. Six additional prospective mornings remain unverified. `hamburg_summary.json:1376–1386,34962–34970`.
- **Berlin TEU:** Coverage is documented for 224 units, with zero reaching 4,380 hours. `V8_0_MULTICITY_EXPOSURE.json:3701–3712`.
- **Qualification:** The previous report records 684/684 passes and zero prohibited GRG-H commands. The 41 historical accounting failures remain unreplayed under V2. `02c_track_b_codex_report.md:5–17`.

This audit performed source inspection, Git comparison and read-only in-memory checks. No files were modified, simulations launched, or server jobs submitted. The complete pytest and SUMO qualification suites were not independently rerun.

**Final ruling — `FIX_REQUIRED`.** Retain the production-sweep hold until the five remaining blocker categories are resolved and the affected accounting and causal cases are independently validated.

