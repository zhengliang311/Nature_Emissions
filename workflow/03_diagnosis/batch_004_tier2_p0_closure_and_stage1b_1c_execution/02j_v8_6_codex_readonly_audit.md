**Verdict: FIX_REQUIRED**

**P0 = 1 · P1 = 3 · P2 = 2**

All 32 existing tests passed using in-memory fixtures on Python 3.13. Additional read-only probes reproduced the failures below.

### Findings

| Severity | Finding | Exact evidence |
|---|---|---|
| **P0** | **Incomplete prediction locks permit treatment exposure.** A `pure_red_v8`-only lock generated all 360 Munich treatment jobs and returned `PREDICTION_GATES_PASS`, omitting both GRG certification comparisons. | `v8_6_stage2c_prospective.py:562,608–610,644–646,920–921,984–988,1030` |
| **P1** | Zero-duration advisory windows are accepted as full treatments. The evaluator returned `PREDICTION_GATES_PASS` despite this mismatch. | `v8_6_stage2c_prospective.py:261–268,685–686` · `v8_2_catchment_observer_and_runner.py:945–947,1892–1895` |
| **P1** | Individually conserved but unequal demand cohorts can enter paired comparisons. A baseline of 100/100 versus treatment of 80/80 passed integrity checks. | `v8_6_stage2c_prospective.py:269–282,705–707,823–835` · `test_v8_6_prospective.py:82–99` |
| **P1** | Truncated gzip measurement files raise uncaught `EOFError`, preventing either required integrity verdict and potentially leaving a previous summary intact. | `v8_6_stage2c_prospective.py:658–663,701–716,974–1000` |
| **P2** | Ordinary catchment-bootstrap VKT coverage retains deployment from absent catchments. The existing overlap fixture produced 41.18% covered VKT in a resample with zero deployments. | `v8_6_stage2c_prospective.py:868–887,901–907` · `test_v8_6_prospective.py:500–505` |
| **P2** | Qualification validation accepts four cases repeated 171 times. The actual local qualification ledger contains all 684 distinct cases. | `v8_6_stage2c_prospective.py:316–325` · `test_v8_6_prospective.py:105–119` |

### Confirmed correct

| Requirement | Assessment | `v8_6_stage2c_prospective.py` lines |
|---|---|---|
| Baseline-only leakage rejection, mask and accounting checks | PASS | `248–282,475–494,554–570` |
| Canonical SHA-256 verification and lowercase 40-hex commit requirement | PASS | `59–79,604–611,635–646` |
| Fixed analytical threshold, one-sided upper bound, clearance and support | PASS | `50,336–346,497–504,515–527` |
| Separate coverage measures and both scalar comparators | PASS | `524–527,540–551` |
| All-eligible emissions averaging, zero abstention, matched withholding and exact permutation test | PASS | `846–865,883–928` |
| Bologna negative control, overlap-cluster bootstrap and AUROC identification guard | PASS | `578–591,687–692,720–743,771–814,966–972` |
| Simultaneous deployment unions and non-additivity calculation | PASS | `614–653,932–958` |
| Python 3.10 syntax and standard-library API compatibility | PASS by inspection | `15–42,59–61` |

**Verification boundary.** Both files passed Python 3.10 grammar parsing. Actual HPC Python 3.10 execution remains unverified. The SHA check establishes payload consistency and commit-token syntax, while the all-36 pre-treatment Git commitment required by §2.2 remains an external verification step.

No files were modified. No simulations or remote jobs were launched.

