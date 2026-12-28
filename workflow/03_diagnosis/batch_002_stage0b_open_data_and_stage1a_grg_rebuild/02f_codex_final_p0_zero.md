# Final independent audit — Stage 1B clearance

**Verdict: PASS.** All seven requested fixes are verified. No reproducible P0 or P1 regression was identified.

### Verification results

| Item | Result | Independent evidence |
|---|---|---|
| P0-02 | **PASS** | Wrong-lane transfer under 1,000 veh-s of matched background produced a self-error of `2.0` across all five fields and correctly failed reconciliation. Genuine runs passed all six fleet profiles. |
| P0-03 | **PASS** | Native Berlin probes correctly identified `joinedS_47` link 6 and `4782481_2` link 2, retaining longitudinal receiving lane `_2` before lateral movement to `_3`. |
| P1-14 | **PASS** | `unsubscribe()` precedes `remove()`. Native libsumo advanced ten additional steps without exceptions or residual subscriptions. |
| P1-15 | **PASS** | Missing destination raises `ValueError` before SUMO launch. Explicit gzip event paths succeed and preserve discharge counts. |
| C1 | **PASS** | Positional indexing correctly distinguishes internal lanes with duplicate XML indices, including the native mid-block fixture. |
| C2 | **PASS** | Parked-bus entry, blocked-reentry idling and reinsertion reconcile successfully. Independent Berlin testing confirmed two parking entries processed in one emission-class batch. |
| C3 | **PASS** | Downstream stop-line queues correctly influence advisory speed, producing 9.25 m/s. Shared-link resolution and `no_controlled_tls` abstentions passed. |

### Independent execution

Confirmed that `b4637e7` is the direct parent of `a3761c4`. Tests executed from exact committed Git objects in an isolated temporary directory.

| Test suite | Passed |
|---|---:|
| Empirical | 23/23 |
| Controllers | 70/70 |
| Accounting | 80/80 |
| **Total** | **173/173** |

**Pytest exit 0 · 92.46 seconds · zero failures · zero skips.**

Additional local probes included nonzero electricity alongside diesel-bus emissions.

| Probe | Maximum relative error | Threshold |
|---|---:|---:|
| Blocked bus reentry + BEV | 0.00000248% | 0.2% |
| Berlin scheduled bus, two entries + BEV | 0.00000705% | 0.2% |

Both probes reported zero invalid samples, incomplete vehicles, missing arrival intervals and unresolved lane transitions.

### Audit boundary

The supplemental Berlin probe used a bounded 60-second observation window. Full-scale server canaries were not rerun. No repository files were modified, and no server jobs were submitted.

**Stage 1B implementation clearance is supported within the requested audit scope.**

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