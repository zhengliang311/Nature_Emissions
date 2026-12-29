# Round 3 Cycle 2 — Independent read-only audit

**Verdict: `FIX_REQUIRED`**

**P0 = 2 · P1 = 0 · P2 = 0**

Audited local HEAD `8836323e4b2379c72238b5ae6a2ec274ec61a273`. Eight of ten findings are completely closed. All original named counterexamples now produce the expected results, but two additional in-memory counterexamples demonstrate residual P0 defects.

## Findings

| ID | Status | Independent verification | Exact source evidence |
|---|---|---|---|
| P0-01 | **OPEN** | Regeneration transfer rejected by both versions at error 2.0. Strict emergency deceleration and per-vehicle conservation pass. An unrelated lane transfer can still be masked. | `v8_2_catchment_observer_and_runner.py:764–769,811–830,1431–1435,1581–1587,1642–1653` |
| P0-02 | **OPEN** | Warmup removal gives D=1 and residual=0. Both downstream stages enforce conservation. Residual bounds still permit reversible dominance. | `v8_2_catchment_observer_and_runner.py:1377–1379,1660–1669`; `v8_3_batch_worker_and_tournament.py:408–424,441–443,456–474`; `v8_4_stage1c_causal_factorial.py:67–71`; `v8_5_stage2_phase_diagram.py:757–760` |
| P0-03 | CLOSED | The 845-run GRG-H subset and missing-file cases return `INCOMPLETE_EVIDENCE`. Valid prior rejection evidence works. | `v8_3_batch_worker_and_tournament.py:515–535,547–556,580–594` |
| P0-04 | CLOSED | Transient deficit produces zero eligible pairs and `passed=False`. Strict precedence, both sham inequalities and exact MFD means verified. | `v8_4_stage1c_causal_factorial.py:325–350,385–386,633–638,751–756`; `v8_2_catchment_observer_and_runner.py:848–873` |
| P0-05 | CLOSED | Occupied loop extends green from 12 to 16 s. Subsequent greens shift from 18/36 to 29/52 s. Five post-green arrivals produce peak 5. | `v8_5_stage2_phase_diagram.py:327–352,774–872` |
| P1-01 | CLOSED | Same-path input changes invalidate fingerprints. Missing requested traces prevent resume. Multi-chunk hashing verified. | `v8_3_batch_worker_and_tournament.py:84–110,135–151` |
| P1-02 | CLOSED | Both controllers abstain at 14/15 occupancy. Empty movements clear the latch after two clean cycles. All 2,970 additional state comparisons matched the guard relation. | `v8_1_controllers_and_qualification.py:224–243,517–559,585–611,694–708`; `v8_2_catchment_observer_and_runner.py:1222–1230` |
| P1-03 | CLOSED | Twenty paired jobs include Mitte 1003 and 1005. Compact advisory records contain commands, abstentions, occupancy and latch state. | `v8_4_stage1c_causal_factorial.py:50–55,189–221`; `v8_2_catchment_observer_and_runner.py:1257–1267,1889–1896` |
| P1-04 | CLOSED | `limit=-1`, no offset. Mocked leap-year extraction completed with 366 distinct daily requests. | `v8_0_empirical_open_data.py:1303–1310` |
| P2-01 | CLOSED | Local JSON contains 684/684 recorded passes, 36 cases per strategy. All 19 responses load successfully, including GRG-H at positive penetration. | `V8_1_QUALIFICATION_684.json:1`; `v8_5_stage2_phase_diagram.py:702–714,882–885,1120–1121` |

## Remaining blockers

**P0-01 — Emergency-stop correction can dilute unrelated lane errors.**

Using the actual Berlin split edge `312651886#2` and synthetic vehicle observations:

| Counterexample | V2 error | Verdict |
|---|---:|---|
| 2 mg CO₂ transferred from lane 0 to lane 1 | 2.000000 | Reject |
| Identical transfer plus 3,000 mg emergency-stop correction on lane 2 | 0.001332 | **Pass** |

Both vehicle lifetime errors were zero. The corrected-lane error was also zero. The correction enlarges the edge denominator while individual checks cover only corrected lanes.

Geometry verified at `berlin.net.xml:649809–649811`. The transfer crosses the three-cycle catchment boundary.

**P0-02 — Residual sensitivity covers only mean dominance against `no_eco`.**

Two independent 1,235-run synthetic panels used 95% completion and the default 10,000 bootstrap draws.

| Counterexample | Current verdict | After feasible residual completion |
|---|---|---|
| GRG advantage of 1 kg against `pure_red_v8` | `FORK1_PASS` | Advantage reverses to +1 kg |
| Untreated median CI upper limit of −60 kg | `FORK1_PASS` | Upper limit reverses to +2 kg |

Both completed panels lose Fork 1 eligibility. The additional emissions remain within the implementation’s own per-vehicle sensitivity bound. Apply residual sensitivity to every required dominance comparison and both required statistics.

## Short-lane emergency-stop clamp

**CONFIRMED.** Tested with vehicle `209055` and the actual 0.73 m lane `29277836#1_1`.

| Condition | Result |
|---|---|
| `pos=0.000` or `0.010` m | Accepted |
| `pos=0.011` m | Rejected |
| Deceleration exactly 4.5 m/s² | Rejected |
| Deceleration 4.5002 m/s² | Accepted |
| Parked vehicle | Rejected |

Evidence at `v8_2_catchment_observer_and_runner.py:1429–1435` and `berlin.net.xml:644422`.

## Audit scope

Source inspection and targeted in-memory execution completed without file modifications, simulations or server submissions. The qualification JSON exists locally in a Git-ignored results directory. The full pytest suite, native qualification and Slurm canary were not rerun.

**Final ruling — `FIX_REQUIRED`. Two P0 categories remain open.**

