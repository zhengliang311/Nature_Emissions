# Tier-L forensic audit — Stage 1A / Stage 0B

**Verdict: `fix_required` — 8 P0 and 12 P1 findings.**

The eight guarded V8 controllers pass their isolated red-acceleration and yellow-command checks. The merged runner still contains scientific correctness defects affecting detector protection, spatial accounting, clearance, counterfactual replay and empirical discharge estimates.

**I would withhold Stage 1B authorization.** Several failures are reproducible using the actual Berlin network geometry.

## 1. Audit coverage

| Verification | Result |
|---|---:|
| Git revision inspected | `7677430` |
| Original pytest cases executed | 76/76 passed |
| Additional accounting tests invoked with in-memory fixtures | 5/5 passed |
| Qualification records independently reconciled | 648/648 |
| Unique strategy × mode × offset combinations | 648/648 |
| Qualification vehicle arrivals | 2,916/2,916 |
| Real W1–W2 integration with synthetic SUMO readings | 18/18 arms exercised |
| Guarded V8 qualification cases | 288 |
| Guarded V8 commands | 9,840 |
| Guarded red-acceleration commands | **0** |
| Guarded yellow commands | **0** |

The audit was read-only. I did not launch SUMO, submit Slurm jobs, modify files or download data. The remaining pytest cases require filesystem output or live simulation. Munich live behavior remains unverified.

The qualification JSON exists locally but is excluded from Git by `.gitignore:9`. Its contents were inspected independently of the commit message.

### Citation key

All Python paths below are relative to `scripts/stage11_v8_route_d/`.

| Reference | File |
|---|---|
| W1 | `v8_1_controllers_and_qualification.py` |
| W2 | `v8_2_catchment_observer_and_runner.py` |
| E | `v8_0_empirical_open_data.py` |
| T1 | `tests/test_v8_1_controllers.py` |
| T2 | `tests/test_v8_2_accounting.py` |
| TE | `tests/test_v8_0_empirical.py` |
| Q | `05_experiment_runs/stage11_v8_route_d/stage1a_qualification/V8_1_QUALIFICATION_648.json` |
| NET | `04_simulation_assets/sumo/berlin_mitte_best/berlin.net.xml` |

## 2. P0 — Blocking findings

### P0-01. Secondary detector guard evaluates the wrong command speed

**W2:585–594,610–611 · W1:227–247,447–452**

W2 calculates secondary detector headways using:

```python
slow = v.speed - 1.5 * ctx.dt
advised = age + dist / slow
```

The controller can issue a different speed. W1 consumes the secondary predictions unchanged.

I reproduced a prohibited detector-gap crossing through the actual W2 → W1 interface using `glosa_di_v8`.

| Input or calculation | Value |
|---|---:|
| Current speed | 12 m/s |
| Actual issued speed | 11.175 m/s |
| Secondary detector distance | 19.6 m |
| Detector age | 1 s |
| Maximum gap | 3 s |
| Predicted headway including uncertainty | 2.9922 s |
| Headway implied by issued command | **3.0039 s** |

The command passes despite violating the configured uncertainty-adjusted gap.

**Required correction:** Evaluate every relevant detector using the actual proposed command, including delivery-time revalidation.

### P0-02. The frozen catchment is edge-expanded rather than genuinely lane-directed

**W2:129–197,383–409,768–786**

Upstream and downstream traversal operates on edge IDs. The mask subsequently includes every lane belonging to each selected edge:

```python
frozenset(l for e in edges for l in lanes[e])
```

The accountant also assigns emissions by edge ID.

I extended the existing in-memory test fixture with an upstream lane that exclusively feeds an unrelated branch. W2 included that lane in the catchment. Reconnecting it directly to the controlled approach produced **the same `catchment_sha256`**.

The lane mask therefore cannot distinguish these physically different connectivity cases.

Berlin contains such directionally distinct lanes, including `437191430_0` and `437191430_1` at `NET:671752–671753,1095970–1095971`.

**Required correction:** Traverse directed lane connections and retain lane identity through spatial accounting. Enforce the existing digest against the resulting physical masks.

### P0-03. Real Berlin short links cause missed stop-line crossings and incorrect spatial emissions

**W2:242–246,333–358,768–786**

The observer recognizes a crossing only when the next sampled lane is an immediate movement target or its internal connector.

The actual Berlin network contains this sequence:

| Segment | Length | Evidence |
|---|---:|---|
| `188283090#0_0` | 50.53 m | NET:613240 |
| First internal connector | 1.98 m | NET:415205 |
| `188283090#2_0` | 0.20 m | NET:613247 |
| Second internal connector | — | NET:1055897–1055901 |

Both relevant movements can be green simultaneously, as shown at `NET:739093`.

At 10 m/s, with 1 m remaining before the first stop line, a 0.5 s step crosses both stop lines.

| Quantity | Correct | W2 result |
|---|---:|---:|
| First crossing time within step | 0.100 s | Missing |
| Second crossing time within step | 0.318 s | Missing |
| Number of crossings | 2 | **0** |
| Core motion duration | 0.298 s | **0.100 s** |

I reproduced this using the actual Berlin network and W2 observer.

System-wide emissions reconciliation can still pass because the incorrectly allocated mass remains inside the system total.

**Required correction:** Resolve the traversed sequence of lanes between observations and interpolate every crossed boundary, including intermediate controlled movements.

### P0-04. Distinct lane-to-lane movements share an identical movement ID

**W2:120–127,242–246,347–355,542–544,674–677**

The movement identity is constructed as:

```python
movement_id = f"{u}|{tid}|{index}"
```

Different receiving lanes can share this tuple.

`NET:975006–975007` contains two connections from `-142810557#2_0` sharing a signal index but entering:

- `26708309#0_0`
- `140964912#1_0`

W2 resolves the destination for storage calculations, yet both alternatives retain the same movement ID. Their discharge counts are pooled, and a targeted slot restoration can affect both branches.

The Berlin network contains 132 additional connections sharing an existing movement tuple.

**Required correction:** Include the resolved receiving lane in the movement identity used by the observer, controller context and targeted intervention.

### P0-05. Clearance accounting admits new demand after the scoring window

**W2:731–733,903–912,930–948,984–985,1005**

The runner extends SUMO's simulation end to the clearance cap while retaining the entire original route input.

For the existing Berlin schedule, I counted the following private-vehicle departures directly in `mitte.rou.gz`.

| Interval | Scheduled departures |
|---|---:|
| 07:00–08:00 | 16,126 |
| 08:00–08:30 | **9,840** |

The first additional departure occurs at decompressed route-file line 107141.

The completion denominator also uses:

```python
loaded = final["loaded"] - self.arrived_before
```

The Berlin configuration loads routes 200 seconds ahead, as specified in `berlin-mitte.local.sumocfg:17`. Loaded vehicles can consequently include departures that are not yet due.

The current `complete_clearance` output cannot establish clearance of the frozen requested population.

**Required correction:** Close the intended demand admission window, retain explicit cohort counts through clearance, and calculate completion against vehicles actually due within that cohort.

### P0-06. TLS replay can cause 100% GRG abstention on a real Berlin approach

**W2:481–509,640–654,688–695 · T2:307–319**

The replay trace stores signal-state strings. Reconstructing phase timing requires the string to identify a unique phase:

```python
matches = [i for i, p in enumerate(program["phases"])
           if p["state"] == state]
if len(matches) != 1:
    return None
```

Berlin signal `joinedS_65` repeats the same green-bearing and yellow-bearing vectors four times at `NET:739658–739668`.

For approach `196520271`, both controlled movements, indices 8 and 9, are red during those repeated vectors (`NET:1057452–1057453`).

**Every red opportunity on that approach becomes ambiguous during replay.**

I also found 95 Berlin signal programs containing repeated state strings.

Even unique states have a timing problem. Replay derives the remaining duration from nominal duration and reconstructed elapsed time, losing initial phase age and native actuated extensions.

The live replay test uses an always-abstaining callback, bypassing the actual W1 timing path.

**Required correction:** Record and replay phase identity, phase age and the relevant native timing observations alongside the signal strings.

### P0-07. Single-cycle discharge restoration bypasses the red-acceleration invariant

**W2:678–680,714–715 · T2:334–346**

The restoration branch directly assigns:

```python
commands[vid] = v.allowed
```

It bypasses the complete controller suite, including signal, acceleration and storage guards.

I reproduced `grg_v8` issuing **12 m/s at a current speed of 8 m/s on red** through this branch. The existing test explicitly expects that behavior.

This is a Stage 1C intervention defect. Ordinary GRG dispatch preserves its non-acceleration invariant.

**Required correction:** Restrict slot restoration to the intended usable discharge opportunity and prevent the intervention from issuing red-acceleration commands.

### P0-08. NGSIM rank-5 headways are misclassified as startup headways

**E:609–636,724–732 · TE:332–344**

The reconstruction correctly retains missing-leader queue positions starting at rank 2. The aggregate calculation then splits rows by array position:

```python
early = [r["headway_s"] for r in rows[:4] ...]
late = [r["headway_s"] for r in rows[4:] ...]
```

When the observed queue positions are `[2, 3, 4, 5]`, rank 5 enters the startup aggregate.

I reproduced the existing missing-leader fixture in memory.

| Headway category | Reported | Correct from audit rows |
|---|---:|---:|
| Startup | 11 | **10** |
| Saturated | 2 | **3** |

The test verifies the individual rank labels, leaving the inconsistent aggregate undetected.

**Required correction:** Split using `queue_position <= 4` and `queue_position >= 5`.

## 3. P1 — Material quality findings

| ID | Finding | Exact evidence |
|---|---|---|
| P1-01 | **Temporary disappearance loses the release command.** W2 ignores W1’s negative release callback, intersects releases with the visible snapshot and then forgets missing IDs. A commanded vehicle disappearing for one tick and returning outside the core never receives `-1`. | W2:702–716,815–829 |
| P1-02 | **Withholding is deterministic but frequency matching is unestablished.** Qualification recorded 1,767 GRG commands, 1,775 plain-red commands and only 814 withholding commands. The default probability is 0.5. No matching calculation exists in these modules. | W1:477–489; W2:624–628; T1:314–326; Q:1 |
| P1-03 | **Controller settings are incompletely propagated.** W2 ignores `b_c` supplied through its configuration dictionary. Its CLI exposes neither braking rate, latency nor withholding probability. I confirmed `b_c=1.0` still produces the default 1.5 m/s² braking calculation. | W2:624–628,1068–1085; W1:459–465 |
| P1-04 | **Diagnostic `no_eco` arms bypass mandatory baseline identity.** Replay, reservoir or restoration configurations using `strategy="no_eco"` can run without supplying the paired baseline digest. | W2:1014–1024; T2:402–409 |
| P1-05 | **Plain JSON TLS recording cannot be replayed.** Recording chooses compression by suffix, while replay unconditionally calls `gzip.open`. A supported `.json` recording fails during replay. | W2:474–478,487–489 |
| P1-06 | **Reservoir removal can occur before the receiving junction.** The exit mask uses the immediate successor of the first receiving edge. In Berlin, `-4500154_0` is simultaneously classified as receiving and reservoir exit. A stalled vehicle there was removed in my probe before its downstream signal crossing. | W2:159–177,189–190,718–723; NET:970191,1010360,1012301–1012302 |
| P1-07 | **Phase termination is inferred from duration alone.** Every intermediate actuated duration is labeled `GAP_OUT`, including externally imposed phase extensions. This cannot establish the actual detector-related termination mechanism. | W2:215–222,307–311,533–540 |
| P1-08 | **Hamburg covariates contain a future-availability dependency.** Adding the first PT observation at 11 s changes the 10 s PT covariate from −1 to 0. The entire-series truth test determines earlier availability. `resultTime` is also discarded after auditing. | E:91–108,150–157,173–175,322–323; TE:157–165 |
| P1-09 | **The default Hamburg observation cap materially truncates the 14-day study.** The cached movement 43 car stream contains 15,000 observations covering only 22.73 hours. The implementation fits the available overlap without requiring the requested temporal coverage. | E:285–299,302–336,978–980 |
| P1-10 | **Berlin negative edge IDs break the documented CLI syntax.** `--controlled-edges 196520271 -10098785#3` reproduced an argparse exit code of 2. Both are actual network edges. | W2:1072–1085; NET:970190–970191,1057452 |
| P1-11 | **Parallel runs may share `summary.xml`.** The runner isolates its tripinfo and statistics files but preserves the Berlin configuration’s common summary-output path. | W2:930–948; `berlin-mitte.local.sumocfg:9` |
| P1-12 | **Quadratic local queue and follower searches.** Every eligible vehicle rescans its lane, and the V7 path rebuilds pooled approach membership per vehicle. | W2:577–579,595–600,663–694 |

## 4. Verified controller invariants

### W1 ↔ W2 interface

The required `ApproachState` constructor arguments are compatible. I found no missing mandatory argument or general units mismatch.

| Contract | Assessment | Evidence |
|---|---|---|
| Movement-specific `tl_link_index` | Correct | W2:573–575,604 |
| Same-lane queue | Correct | W2:577–579,605 |
| Upstream occupancy and capacity | Vehicle counts | W2:606 |
| Receiving occupancy and capacity | Vehicle counts | W2:607 |
| Detector maximum gap | Seconds | W2:584,610 |
| Primary detector headway | Computed from distance and speed | W1:227–241 |
| Secondary detector headway | **P0-01** | W2:588–594 |
| Visible vehicle leaving core | Correct release | W2:712–716 |
| Empty controlled membership | W1 correctly clears state | W1:519–531,557–560 |
| Temporarily missing vehicle | **P1-01** | W2:712–716 |

The primary `predicted_det_headway_*` fields legitimately remain `None` when a measured detector distance is supplied. W1 calculates both headways internally.

There is also a genuine, intentional source of complete abstention. A receiving lane with capacity one cannot satisfy `_storage_ok`. Berlin’s `188283090#2` receiving lanes are only 0.20 m long (`NET:613247–613250`). Their computed capacity is one, so GRG necessarily abstains on the preceding movement.

That behavior follows the implemented storage rule.

### Qualification ledger

`Q:1` independently reconciles to the complete 18 × 18 × 2 design.

| Controller | Commands | Red acceleration | Yellow |
|---|---:|---:|---:|
| `pure_red_v8` | 1,775 | 0 | 0 |
| `pure_red_storage_v8` | 1,775 | 0 | 0 |
| `grg_v8` | 1,767 | 0 | 0 |
| `grg_withholding_v8` | 814 | 0 | 0 |
| `glosa_di_v8` | 549 | 0 | 0 |
| `glidepath_di_v8` | 604 | 0 | 0 |
| `queue_di_v8` | 802 | 0 | 0 |
| `eco_mpc_di_v8` | 1,754 | 0 | 0 |
| **Total** | **9,840** | **0** | **0** |

The ledger also records **254 red accelerations in the four literature originals**, **1,020 in the historical V7 comparators**, and **31 V7 yellow commands**.

These historical outcomes are preserved. The `prohibited_commands=0` field applies the strategy-specific qualification rules at W1:708–725.

Other verified properties:

- **Multi-phase TTG:** Correct single-successor/ring traversal, including elapsed-time subtraction and actuated `minDur`/`maxDur` bounds. W1:60–123.
- **Yellow rejection:** Correct in the guarded V8 arms and corrected originals. W1:198–210,420–423.
- **Latency:** Guarded requests are reconsidered at delivery and rejected after relevant state changes. W1:507–555. The saved qualification used zero latency.
- **Eco-MPC:** Failed and nonfinite optimizer outputs cause abstention and cache removal. W1:372–386,493–504.
- **Determinism:** Withholding decisions are reproducible by seed, vehicle and step. W1:484–488.

## 5. Accounting and empirical checks that passed

| Check | Result | Evidence |
|---|---|---|
| `ALL_SIGNALIZED` rejection | Pass | W2:43–45 |
| Citywide `buffer_all` leakage | No occurrence | W2:41–203 |
| Treatment digest mismatch rejection | Pass for standard treatment arms | W2:1014–1018 |
| Ordinary stop-line interpolation | Pass for directly observed transitions | W2:333–355 |
| PM₁₀ field naming | Pass | W2:27,379–380 |
| Signed live battery energy | Pass | W2:393–410,832–849 |
| Signed XML battery energy | Pass | W2:421–427 |
| CO₂ and electricity reconciliation | Correct system-total formula | W2:430–434 |
| MFD invalid-speed rejection and finite output | Pass | W2:445–468 |
| NGSIM consecutive stopped-frame requirement | Pass | E:369–374,579–584 |
| NGSIM contiguous crossing interpolation | Pass | E:526–539 |
| FROST timestamp deduplication and conflicting-state handling | Pass | E:74–108 |
| Discrete-time hazard estimation | Positive-effect and null tests passed | E:160–223; TE:189–207 |
| Peak q90 / all-hour q99.5 | Pass | E:781–800 |
| Paris record-versus-arc separation | Pass | E:907–944 |

The literal `pm25_g` occurs exactly once, in the negative schema assertion at `T2:101`. There is no production `pm25_g` field.

For Hamburg, the car and program update loops correctly enforce controller-event timestamps at or before the risk-grid time. The PT availability issue remains. In cached movement 43, 942 risk rows precede the first PT observation. Additionally, 13,111 of 44,663 risk rows use a latest positive car observation whose `resultTime` is later than the grid time. This distinction matters if the analysis claims information availability in real time.

## 6. Slurm efficiency and anti-cheating

**No network-wide \(O(N^2)\) vehicle-pair loop was found.**

With \(N\) active vehicles, \(n_l\) vehicles on controlled lane \(l\), and \(n_e\) vehicles on controlled edge \(e\), the relevant per-step complexity is approximately

\[
O\left(N+\sum_l n_l^2\right)
\]

with an additional edge-level quadratic term for V7:

\[
O\left(\sum_e n_e^2\right).
\]

The global subscription, accounting and observer loops are linear in the active population. The local quadratic searches are avoidable by ordering each lane once per step and computing queue suffix counts and adjacent followers.

Eco-MPC additionally performs repeated nonlinear optimization because corrected V8 arms deliberately drop the cached solution at W1:497–500. Its actual wall-clock cost requires measurement.

I found no evidence of fabricated qualification results, hidden successful exits or hard-coded treatment outcomes.

- W1:586–662 contains explicit qualification-fixture constants.
- W1:800–804 propagates the qualification exit status correctly.
- T2:249–252 contains an explicit dependency-based `pytest.skip` affecting three live tests.
- T2:307–319 and 368–399 use substitute controllers, explaining why the original tests missed several integration failures.

## 7. Final verdict

The isolated controller qualification is internally consistent. The merged system fails the requested Tier-L acceptance criterion because the blocking defects affect the physical estimands and intervention behavior.

```json
{
  "P0 count": 8,
  "P1 count": 12,
  "P0 issues": [
    {"id":"P0-01","issue":"Incorrect secondary detector command projection","file:line":"W2:585-594; W1:227-247"},
    {"id":"P0-02","issue":"Edge-expanded catchment loses directed-lane identity","file:line":"W2:129-197,383-409"},
    {"id":"P0-03","issue":"Missed multi-boundary crossings and spatial mass misallocation","file:line":"W2:333-358,768-786"},
    {"id":"P0-04","issue":"Alternative receiving movements share one identity","file:line":"W2:120-127,347-355,542-544"},
    {"id":"P0-05","issue":"Clearance admits new demand and uses loaded-vehicle denominator","file:line":"W2:903-912,930-948,984-985"},
    {"id":"P0-06","issue":"TLS replay loses phase identity and native timing","file:line":"W2:481-509,640-654,688-695"},
    {"id":"P0-07","issue":"Slot restoration can command acceleration on red","file:line":"W2:678-680,714-715"},
    {"id":"P0-08","issue":"NGSIM missing-leader rank shifts headway aggregates","file:line":"E:609-636,724-732"}
  ],
  "P1 issues": [
    {"id":"P1-01","issue":"Lost release after temporary vehicle disappearance","file:line":"W2:702-716,815-829"},
    {"id":"P1-02","issue":"Withholding frequency matching unestablished","file:line":"W1:477-489; W2:624-628; Q:1"},
    {"id":"P1-03","issue":"Incomplete controller configuration propagation","file:line":"W2:624-628,1068-1085"},
    {"id":"P1-04","issue":"Diagnostic no_eco digest enforcement gap","file:line":"W2:1014-1024"},
    {"id":"P1-05","issue":"Plain JSON replay compression mismatch","file:line":"W2:474-478,487-489"},
    {"id":"P1-06","issue":"Premature downstream reservoir removal","file:line":"W2:159-177,189-190,718-723"},
    {"id":"P1-07","issue":"Duration-only gap-out attribution","file:line":"W2:215-222,307-311"},
    {"id":"P1-08","issue":"FROST future-dependent PT availability","file:line":"E:91-108,150-157"},
    {"id":"P1-09","issue":"Hamburg observation cap truncates temporal support","file:line":"E:285-299,302-336"},
    {"id":"P1-10","issue":"Negative Berlin edge IDs fail CLI parsing","file:line":"W2:1072-1085"},
    {"id":"P1-11","issue":"Shared SUMO summary output across parallel jobs","file:line":"W2:930-948"},
    {"id":"P1-12","issue":"Quadratic per-lane and V7 per-edge rescanning","file:line":"W2:577-579,595-600"}
  ],
  "qualification_cases_reconciled": 648,
  "guarded_v8_red_acceleration_commands": 0,
  "guarded_v8_yellow_commands": 0,
  "network_wide_quadratic_loop_found": false,
  "live_simulations_launched": 0,
  "files_modified": 0,
  "verdict": "fix_required"
}
```

