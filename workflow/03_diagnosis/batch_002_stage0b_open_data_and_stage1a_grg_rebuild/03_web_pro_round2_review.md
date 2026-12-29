05_plan_fidelity_and_integrity_audit(20261228-151019).md文档02f_codex_final_p0_zero.md文档

[Repository Context: Repo: [https://github.com/zhengliang311/Nature_Emissions](https://github.com/zhengliang311/Nature_Emissions) | branch: main | commit: c15addc9561acc504f513ff1d4e8303727bd77d5 | verified: https://github.com/zhengliang311/Nature_Emissions/commit/c15addc9561acc504f513ff1d4e8303727bd77d5]

Continuing our approved Paper 1 V8 Route D execution ("When eco-driving increases urban carbon emissions", Nature Sustainability) in this canonical thread.

**Public Verification Repository**: `https://github.com/zhengliang311/Nature_Emissions` (branch `main`, verified pushed SHA `c15addc9561acc504f513ff1d4e8303727bd77d5`). All V8 modules (`scripts/stage11_v8_route_d/v8_0..v8_5` + 233 passing pytest tests), local Tier-1 read-only Codex P0=0 audit (`02f_codex_final_p0_zero.md`), and the 195-run Stage 1B Phase 1A forensic summary (`STAGE1B_PHASE1A_FORENSIC_SUMMARY.json`) are live at that pushed commit.

**Attached**:
1. `05_plan_fidelity_and_integrity_audit.md`: Complete Round 2 Plan-Fidelity Dossier covering Stage 0B (6 real open-access cities: 100% NGSIM 2.48M frames, zero-truncation Hamburg FROST 25 live movements / 588,574 risk-s / p=0.001444, Zurich/Berlin/Paris/NYC exposure, Munich & Bologna Slurm canaries), Stage 1A (648/648 qualification with 0 prohibited commands, 233/233 pytest, P0=0/P1=0 Codex confirmation), and our first full-demand 195-run real Berlin Slurm-lease batch (Stage 1B Phase 1A: 13 frozen dev corridors x [no_eco, grg_v8, pure_red_v8] x 5 paired seeds).
2. `02f_codex_final_p0_zero.md`: Independent read-only Codex gpt-6.3-astra confirmation audit (`verdict: pass`, `P0=0`, `P1=0`).

Please reply in English with sharp, constructive, quantitative guidance on the 3 questions in Section 3 of the attached dossier:
1. **Tier-2 Pre-Sweep Audit & Clearance**: Any concrete remaining scientific, statistical, or accounting P0 blocker in `v8_0..v8_5` or Stage 0B empirical results before we launch Stage 1B Phase 1B (975 runs across remaining 15 arms with calibrated per-corridor withholding) and Stage 1C (534 causal factorial + IDM runs)?
2. **Physical & Strategic Diagnosis of the `berlin_sat_c02` (+1,233 kg, 1/5 seeds) and `berlin_sat_c04` (+1,620 / +3,794 kg, 2/5 seeds) Bifurcations Under Local 4-Guard `GRG`**: Even strictly solid-red-only, non-accelerating 4-guard `GRG` wins 11/13 corridors (median -3.69 kg), completely cures `pure_red_v8`'s +1,333 kg disaster on `mitte_c01` (5/5 seeds on free branch, -447.4 kg mean), and cuts `pure_red_v8`'s 13-corridor mean penalty by 57% (+94.33 -> +40.43 kg), yet those 2 saturated corridors still undergo rare gridlock-attractor jumps wiping out the 13-corridor equal-corridor mean! Please evaluate **>=2 concrete paths** (e.g., embracing preregistered Fork 2 + prospective corridor-level regime certification R < R* in Munich/Bologna vs inspecting patient-zero in `sat_c02 s=1005` / `sat_c04 s=1003` for a non-leaking local hysteresis/non-clearance guard first) and recommend the sharpest Nature Sustainability strategy without goalpost shifting.
3. **Accounting Gate Diagnostic (`split_edge_self_rel_error` on 41/195 runs)**: With `co2_rel_error <= 2.9e-7`, `zone_rel_error <= 5.2e-7`, `split_lane_rel_error <= 5.8e-5`, and `0` invalid/missing/unresolved samples across all 195 runs, advise on handling single quiet split-edge `net_elec_kwh` / internal-edge denominators in `within_0_2_percent` cleanly and transparently.

# V8 Route D — Tier-2 Independent Pre-Sweep Ruling

**Reviewed commit:** [c15addc9561acc504f513ff1d4e8303727bd77d5](https://github.com/zhengliang311/Nature_Emissions/commit/c15addc9561acc504f513ff1d4e8303727bd77d5)

**Overall verdict: HOLD_PRODUCTION_SWEEP — PROCEED_WITH_TARGETED_DIAGNOSTICS**

My recommendation is to preserve Route D, freeze the existing GRG results, and undertake one focused engineering and scientific correction cycle before scaling.

The strongest new finding is a **reversal between catchment-level and system-level controller rankings** that the current dossier overlooks. This could materially elevate the paper's scientific contribution. It also makes resolving the accounting and clearance questions essential.

| Workstream | Tier-2 ruling |
| --- | --- |
| Stage 0B empirical collection | **PROCEED**, with validation qualifications |
| Stage 1A existing qualification | Preserve as valid within its tested scope |
| Stage 1B Phase 1A | Preserve all 195 observations as development evidence |
| Stage 1B Phase 1B — 975 runs | **HOLD** pending accounting, service and evaluation corrections |
| Stage 1C — 534 runs | **HOLD** pending causal intervention corrections |
| Stage 2A/2B | **HOLD** pending criticality-model correction |
| Munich/Bologna treatment evaluation | **KEEP SEALED** |

I inspected the two attachments, the pinned implementation of v8_0–`v8_5`, the master plan, builder reports and published forensic summary. I independently recalculated the corridor contrasts and executed selected implementation functions against synthetic adversarial inputs. I did not rerun the 233-test suite or access the underlying HPC vehicle-level and lane-level archives.

---

# 1. Tier-2 pre-sweep audit

## 1.1 The most consequential omitted result

The [published Phase 1A forensic summary](https://github.com/zhengliang311/Nature_Emissions/blob/c15addc9561acc504f513ff1d4e8303727bd77d5/workflow/03_diagnosis/batch_002_stage0b_open_data_and_stage1a_grg_rebuild/STAGE1B_PHASE1A_FORENSIC_SUMMARY.json#L1202-L1424) contains both catchment and system emissions. Reaggregating its 13 corridor means produces the following result.

### Equal-corridor mean ΔCO₂, kg

| Spatial boundary | GRG vs untreated | Plain red vs untreated | GRG − plain red |
| --- | --- | --- | --- |
| Frozen catchment | +40.43 | +94.33 | **−53.90** |
| Outside catchment | +114.48 | −8.15 | **+122.62** |
| Entire simulated system | **+154.91** | **+86.18** | **+68.73** |

The 57% reduction in catchment penalty is correct. At system scale, GRG's mean penalty is approximately **80% larger** than plain red's.

Furthermore:

- GRG beats plain red in **5/13 catchments** and **3/13 systems**.
- The median paired system contrast is **+3.76 kg**.
- On sat_c04, GRG saves 450.61 kg relative to plain red inside the catchment while adding **1,187.58 kg systemwide**. The implied exterior difference is **+1,638.19 kg**.

Using the implemented 10,000-draw corridor bootstrap on the published rounded means gives the following approximate intervals.

| GRG − plain red | Mean | 95% bootstrap interval |
| --- | --- | --- |
| Catchment | −53.90 | [−140.26, +7.94] |
| System | +68.73 | [−74.67, +279.66] |

These are descriptive development intervals. Shared network geography and the limited seed sample warrant additional uncertainty analysis.

One corridor is especially influential. Removing sat_c04 as an influence diagnostic changes the system contrast from +68.73 to −24.51 kg. It must remain in the primary analysis.

**Editorial implication:** The developing story is considerably more interesting than a comparison between two eco-driving algorithms.

> A vehicle-side safeguard can reduce measured emissions around controlled intersections while amplifying congestion and carbon costs across the surrounding network.

This is currently a compelling hypothesis. Spatial allocation errors, residual demand and incomplete clearance remain competing explanations.

## 1.2 Five remaining P0 findings

I accept Codex's 02f verdict within its stated scope. Its seven targeted repairs and 173-test confirmation establish substantial implementation quality. The later pipeline modules introduce additional scientific and decision-level failure modes.

### P0-01 — Spatial accounting remains unresolved

The 41 failed runs cannot currently be attributed predominantly to quiet BEV edges. The published ledger contradicts that interpretation. Section 3 gives the full diagnostic and correction.

### P0-02 — Completion and travel-time denominators are inconsistent

In [v8_2, lines 1406–1428](https://github.com/zhengliang311/Nature_Emissions/blob/c15addc9561acc504f513ff1d4e8303727bd77d5/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1406-L1428), the window ledger correctly excludes arrivals completed before scoring begins.

The [top-level service ledger](https://github.com/zhengliang311/Nature_Emissions/blob/c15addc9561acc504f513ff1d4e8303727bd77d5/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1623-L1633) instead uses the full warm-up-inclusive cohort and SUMO's aggregate travel time. The tournament consumes this top-level ledger.

Additionally, complete_clearance can terminate at 08:30 with unfinished demand.

These differences can dilute the estimated service penalty precisely in the saturated cases driving the scientific result.

**Required correction**

Define the scored cohort as

$$
D=N_{\mathrm{outstanding}}(07{:}00)
  +N_{\mathrm{requested}}[07{:}00,08{:}00).
$$

Require exact conservation at every accounting endpoint:

$$
D=A(T)+R(T)+W(T),
$$

where $R$ includes all inserted unfinished vehicles and $W$ includes pending insertion.

Measure generalized vehicle-time using

$$
TT(T)=\int_{07{:}00}^{T}
       [R(t)+W(t)]\,dt.
$$

Preserve the existing 08:30 estimand. Add paired extensions with frozen demand until clearance or a common prespecified censoring horizon. For persistent non-clearance, publish residual stocks and defensible outcome bounds. Withhold superiority whenever those bounds can change the decision.

### P0-03 — The tournament can manufacture a Fork 2 verdict

The current [v8_3 gate and evaluator](https://github.com/zhengliang311/Nature_Emissions/blob/c15addc9561acc504f513ff1d4e8303727bd77d5/scripts/stage11_v8_route_d/v8_3_batch_worker_and_tournament.py#L378-L479) route every absence of a passing candidate to FORK2_PHYSICAL_LIMITS_TRIGGERED.

That includes accounting failure and incomplete comparator panels.

I reproduced both problems using synthetic inputs.

- An otherwise passing candidate fails when one untreated comparator has invalid reconciliation.
- The default Phase 2 finalists omit six required comparator arms and consequently fail the full-baseline gate.

With **17 untreated reconciliation failures already recorded**, every candidate would presently fail the integrity criterion.

Implement four mutually exclusive outcomes:

| Outcome | Meaning |
| --- | --- |
| INTEGRITY_HOLD | Unresolved data, reconciliation, conservation or provenance defect |
| INCOMPLETE_EVIDENCE | Required comparator, seed, compliance or robustness evidence missing |
| FORK1_PASS | Valid complete evidence satisfies every locked requirement |
| FORK2_ELIGIBLE | Valid complete evidence rejects all eligible local candidates |

Also correct the Phase 2 budget. The implemented default selects ten arms, giving 650 additional runs. Full independent confirmation of one candidate against all twelve comparator arms requires

$$
13\times5\times(12+1)=845
$$

additional runs. The master plan's 390-run allowance cannot independently reproduce the full gate.

My recommendation is to screen all 18 arms on five seeds and expand only genuinely competitive candidates with every required comparator. Preserve independent confirmation seeds and account for candidate selection.

Require the restart worker to verify configuration, controller, withholding probability, input and observer-version hashes. Its current key-presence check permits stale results to survive a correction.

### P0-04 — Stage 1C can certify an unsupported mechanism

This is the most serious **causal identification** issue.

| Current implementation | Scientific problem |
| --- | --- |
| restore_detector_call uses setPhaseDuration | Directly extends green without demonstrating restoration of a missing detector request |
| restore_discharge_slot commands allowed speed to vehicles on the movement | Does not establish that exactly one lost crossing was restored |
| Virtual reservoir removes stopped vehicles | Truncates downstream demand, queue-time and emissions without a continuation ledger |
| Any sufficiently shortened actuated phase can qualify | Includes termination mechanisms other than confirmed gap-out |
| Rescue gate selects the maximum rescue fraction | Can certify a mechanism without requiring its temporal precedence |

Relevant code appears in the [intervention implementation](https://github.com/zhengliang311/Nature_Emissions/blob/c15addc9561acc504f513ff1d4e8303727bd77d5/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L844-L875), [reservoir implementation](https://github.com/zhengliang311/Nature_Emissions/blob/c15addc9561acc504f513ff1d4e8303727bd77d5/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1144-L1159) and [causal evaluator](https://github.com/zhengliang311/Nature_Emissions/blob/c15addc9561acc504f513ff1d4e8303727bd77d5/scripts/stage11_v8_route_d/v8_4_stage1c_causal_factorial.py#L465-L535).

I constructed a synthetic untreated 10-second MAX_OUT phase and treated 8-second MIN_OUT phase with no discharge loss, no queue divergence and no confirmed gap-out. Both precedence indicators were false. A synthetic 60% rescue nevertheless produced passed=True.

**Required replacement**

For each mechanism $m$, predefine its eligible event set $\mathcal E_m$ using verified event identity, temporal precedence and positive paired excess queue-time. Then calculate

$$
\rho_m=
\frac{\sum_{i\in\mathcal E_m}(Q_i^a-Q_i^{a,m\text{-restored}})}
{\sum_{i\in\mathcal E_m}(Q_i^a-Q_i^0)}.
$$

Require all of the following independently:

1. Identical pre-intervention trajectories and signal histories.
2. Verified restoration of the implicated physical event.
3. Correct post-event temporal sequence.
4. $\rho_m\ge0.50$, with uncertainty reported.
5. A matched sham intervention and independent cumulative-flow validation.
6. Persistence of the implicated mechanism under alternative car-following.

Retain phase extension as a separately labelled intervention. Require a conservation-preserving reservoir or restrict the deletion experiment to a diagnostic sensitivity analysis.

The current automatic site selection also chooses the most adverse literature original. It does not directly investigate GRG's adverse seeds. Add a separate, explicitly labelled GRG forensic panel.

### P0-05 — The implemented criticality surface cannot predict treatment-induced gap-out

In [v8_5, lines 626–649](https://github.com/zhengliang311/Nature_Emissions/blob/c15addc9561acc504f513ff1d4e8303727bd77d5/scripts/stage11_v8_route_d/v8_5_stage2_phase_diagram.py#L626-L649), both nominal and realized reference service are divided by $f=1+p\epsilon$. Consequently,

$$
\Pi_4^a
=1-\frac{S_{\mathrm{logic}}^0/f}{S_H^0/f}
=1-\frac{S_{\mathrm{logic}}^0}{S_H^0}.
$$

The predicted signal-feedback term is invariant to the treatment. Predicted $\Pi_2,\Pi_3$ similarly reuse untreated storage peaks.

I verified the cancellation numerically. Changing penetration from zero to one and observed green service from 90 to 50 left predicted $\Pi_4=0.10$, while the observed diagnostic increased to 0.50.

Before Stage 2, implement genuine baseline-driven shadow execution:

- Generate perturbed detector arrivals using the frozen controller-response model.
- Execute the native signal logic against those arrivals.
- Predict unconstrained cumulative upstream and receiving stocks under the perturbed service process.
- Keep treatment measurements exclusively for validation.

Also replace the current coarse collapse proxy with the prespecified persistent connected-spillback criterion. Require adequate supported-slice coverage alongside the 80% boundary-accuracy gate.

Otherwise, a prospective certification rule based on $\mathcal R$ would lack its central physical mechanism.

## 1.3 Stage 0B empirical evidence

I find no standalone empirical defect requiring suspension of Berlin diagnostic simulations. I would downgrade several EXACT declarations to provisional validation.

| Evidence | Tier-2 interpretation and required closure |
| --- | --- |
| NGSIM 2.02 s | Useful physical anchor from 137 saturated observations across 42 clusters. The [extractor](https://github.com/zhengliang311/Nature_Emissions/blob/c15addc9561acc504f513ff1d4e8303727bd77d5/scripts/stage11_v8_route_d/v8_0_empirical_open_data.py#L812-L831) explicitly records manual_review="pending". Complete ≥200 applicable manual checks. Retain inferred stop-line and release-timing limitations. |
| Hamburg $p=0.001444$ | Statistically detectable association. The reported slope implies a three-second odds ratio of only **1.00192**, approximately 0.192% higher odds. Establish the nonlinear 0–10 s response, controller-day clustering, shared-history sensitivity and delayed-reporting sensitivity. Collect six additional valid mornings prospectively. |
| Zurich/Berlin | Exposure proxies. Berlin's reported observations cover approximately 12% of the nominal 224-loop annual panel. Establish temporal and station support before weighting. |
| Paris | Demonstrate within-arc turnover after controlling for site composition and time of day. |
| NYC | Label the current Bronx sample explicitly. It cannot establish citywide exposure. |
| Munich/Bologna | Baseline canaries establish feasibility. Reconcile native teleport identities before confirmation. Preserve treatment blindness. |

Hamburg is presently evidence of signal responsiveness. It does not yet empirically validate the proposed gap-out amplification mechanism.

---

# 2. GRG bifurcations and the highest-ceiling scientific strategy

## 2.1 Distinguish three physically different phenomena

| Corridor | Observations | Defensible current interpretation |
| --- | --- | --- |
| mitte_c01 | GRG clears 5/5, mean −447.42 kg | Strong candidate for suppression of branch switching |
| sat_c02 | Untreated clears 5/5, GRG fails 1/5 | Candidate treatment-induced nucleation near a stability boundary |
| sat_c04 | Untreated already incomplete 5/5, GRG mean +876.35 kg | Amplification of existing congestion and residual demand |
| sat_c06 | −607.6 kg rescue and +213.0 kg adverse event | Bidirectional sensitivity to perturbations |

sat_c02 is your cleanest adverse mechanistic case. sat_c04 is your strongest stress test of service preservation and spatial accounting.

On sat_c04, the observed GRG completion ratio relative to untreated is

$$
\frac{0.9345}{0.9682}=0.9652,
$$

already below the locked 0.99 requirement. Travel time increases by 25.42%.

Across the 65 GRG pairs, the supplied observations identify four adverse tails exceeding 150 kg. The existing GRG implementation therefore fails multiple development criteria under the presently reported outcomes.

However, five seeds cannot establish that these events are rare. Even under independent Bernoulli sampling, approximate Wilson intervals are 3.6–62.4% for 1/5 and 11.8–76.9% for 2/5.

Avoid claiming chaos, a bifurcation or a fundamental impossibility theorem until Stage 1C and the hysteresis experiments establish those distinctions.

## 2.2 Path A — Network-regime certification

**Recommended primary direction.**

Complete the frozen tournament following the corrections above. If every valid local candidate fails, activate Fork 2 under the existing publication matrix.

The prospective intervention should be a physically interpretable applicability rule:

$$
I_j^a=
\mathbf 1\left\{
\begin{array}{l}
U_{0.95}(\widehat{\mathcal R}_j^a)<1,\\
\text{baseline demand clears},\\
\text{physical measurements supported}
\end{array}
\right\}.
$$

Here $\widehat{\mathcal R}_j^a$ is predicted from untreated observations plus the frozen controller-response kernel. The upper uncertainty bound protects against estimation error near the boundary.

Use **1.0** as the primary physical threshold. Do not optimize it against the 13 observed Berlin emission outcomes. Keep the analytical service boundary separate from the zero-carbon contour.

### Prospective Munich/Bologna experiment

Before treatment exposure, commit all 36 catchment masks, predictions, uncertainty intervals, eligibility decisions and test seeds.

Compare:

| Arm | Scientific purpose |
| --- | --- |
| No control | Absolute counterfactual |
| Plain red everywhere | Simple-controller reference |
| GRG everywhere | Unconditional local safeguard |
| Certified GRG | Physical applicability rule |
| Randomly withheld GRG at identical deployment coverage | Information value of certification |
| Scalar saturation-based certification | Incremental value of the four physical observables |

Retain the other locked comparator arms where required by the master plan.

Evaluate the policy over **all originally eligible corridors**, including abstentions. Report covered vehicle-kilometres, avoided adverse tails, system emissions, completion and travel time jointly.

Additionally, execute simultaneous deployment trials. Overlapping catchments make summation of isolated corridor benefits scientifically unreliable.

Retain the prospective prediction gates:

- Within-Munich Spearman lower 95% bound above zero.
- At least 35% MAE improvement against zero and scalar saturation.
- At least 80% supported prediction coverage.
- Collapse AUROC ≥0.85 when adequately identified.

Prediction coverage and deployed coverage must remain separate quantities.

Bologna's 13 static signal programs offer an especially useful negative control for actuated feedback. Its 12 catchments may have substantial spatial dependence, which should enter the uncertainty analysis.

## 2.3 Path B — Patient-zero reconstruction and one principled local refinement

**Recommended parallel mechanistic investigation.**

The present evidence does not establish that all local information is insufficient.

The [GRG storage guard](https://github.com/zhengliang311/Nature_Emissions/blob/c15addc9561acc504f513ff1d4e8303727bd77d5/scripts/stage11_v8_route_d/v8_1_controllers_and_qualification.py#L224-L237) defaults to

$$
\widehat N_{\mathrm{peak}}=N(t)+1
$$

when no forecast is supplied. The [live approach constructor](https://github.com/zhengliang311/Nature_Emissions/blob/c15addc9561acc504f513ff1d4e8303727bd77d5/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L944-L981) does not populate either peak-stock forecast.

I reproduced a simple counterexample. A receiving lane with capacity five and occupancy three passes the current guard. Supplying a forecast peak of five correctly forces abstention.

Thus, the implementation tests an instantaneous storage margin. The stronger forecast-based guard described in the approved plan remains untested.

### Patient-zero panel

Prioritize the following events:

| Case | Purpose |
| --- | --- |
| sat_c02 / 1005 | GRG-induced adverse transition |
| sat_c02 / 1002 | Plain-red adverse transition |
| sat_c04 / 1003,1005 | Severe amplification |
| sat_c04 / 1001,1004 | Opposite-sign response |
| sat_c06 / 1001,1003 | Adverse/rescue reversal |
| mitte_c01 / 1003,1005 | GRG protection against plain-red failure |

Record at 0.5-second resolution:

- Vehicle identity, native speed, commanded speed and every guard state.
- Detector occupation, call age, extension eligibility and actual termination.
- Stop-line crossings and green service opportunities.
- Upstream and receiving stocks, blocked green and queue-front position.
- Cumulative arrivals, discharge and exterior queue propagation.

Locate the first consequential divergence, then replay the individual vehicle-command episode while holding the preceding trajectory fixed.

### One additional candidate, GRG-H

Introduce a local non-clearance latch with memory across signal cycles.

Block advice when either:

1. A vehicle already queued before green remains queued after that usable green.
2. Predicted upstream or receiving stock exceeds $K-1$ within the next service cycle.

Re-enable only after two consecutive clean cycles with at least two vehicles of predicted spare storage.

The resulting decision is

$$
\mathcal G_i^{H}(t)
=\mathcal G_i^{GRG}(t)\,
\mathbf1\{L_m(t)=0\}.
$$

Use strictly local observations, no corridor identifiers, no knowledge of subsequent outcomes, and no access to future untreated trajectories during operation.

Freeze this as a **new development candidate**. Test against frequency-matched random abstention on fresh seeds. Preserve every existing GRG failure in the original tournament.

A successful refinement would justify a new independent confirmation attempt. It cannot retrospectively confer a Fork 1 pass on the original GRG.

## 2.4 My strategic recommendation

**Pursue Path A as the publication strategy and Path B as its strongest falsification attempt.**

| Subsequent evidence | Publication decision |
| --- | --- |
| A frozen challenger clears every dominance criterion and transfers | Fork 1 |
| Local candidates fail, mechanisms replicate and physical certification transfers | **Fork 2 — preferred current trajectory** |
| Certification predicts service instability but misses carbon reversal | Narrow to physical applicability and quantified carbon uncertainty |
| Mechanistic rescue or prospective transfer fails | Invoke the narrower preregistered fallback |

The highest-ceiling paper now has a stronger governing question:

> **Under what traffic conditions can vehicle-level eco-driving be trusted to deliver urban carbon savings without sacrificing transport service or transferring emissions beyond the controlled area?**

This preserves the original capacity–smoothness insight, the cross-scale architecture and the Paper 1 boundary. Infrastructure siting and pricing remain in Paper 2.

---

# 3. Accounting gate — inspect before amendment

## 3.1 The published ledger changes the diagnosis

**Do not replace the individual-edge test with aggregate reconciliation at this stage.**

My independent count of the 41 published complete-window failures gives:

| Failed self-relative field | Runs exceeding 0.002 |
| --- | --- |
| CO₂ | **26** |
| NOₓ | 18 |
| PM₁₀ | 31 |
| CO | 26 |
| Net electricity | 20 |
| Electricity alone | **5** |
| At least one non-electric field | **36** |

Field counts overlap.

The failures show substantial spatial concentration.

| Corridor | Failed runs |
| --- | --- |
| sat_c04 | **15/15** |
| sat_c03 | **14/15** |
| mitte_c07 | 8/15 |
| sat_c01 | 3/15 |
| sat_c02 | 1/15 |

The two highest-priority cases are:

- [sat_c04 / GRG / 1005](https://github.com/zhengliang311/Nature_Emissions/blob/c15addc9561acc504f513ff1d4e8303727bd77d5/workflow/03_diagnosis/batch_002_stage0b_open_data_and_stage1a_grg_rebuild/STAGE1B_PHASE1A_FORENSIC_SUMMARY.json#L1051-L1073) — **24.35% single-edge CO₂ error**.
- [sat_c03 / plain red / 1005](https://github.com/zhengliang311/Nature_Emissions/blob/c15addc9561acc504f513ff1d4e8303727bd77d5/workflow/03_diagnosis/batch_002_stage0b_open_data_and_stage1a_grg_rebuild/STAGE1B_PHASE1A_FORENSIC_SUMMARY.json#L821-L843) — **36.90% single-edge electricity error**.

The first case also reports system CO₂ and maximum zone errors of $6.34\times10^{-6}$ and $6.23\times10^{-6}$, respectively. Both exceed the dossier's stated maxima, although they remain comfortably below 0.002.

Correct the dossier directly from regenerated machine-readable ledgers. The currently published forensic JSON also contains a console-status line before its opening brace, which prevents strict JSON parsing.

## 3.2 Why the aggregate replacement is insufficient

The current [reconciler](https://github.com/zhengliang311/Nature_Emissions/blob/c15addc9561acc504f513ff1d4e8303727bd77d5/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L723-L765) deliberately protects against a spatial error hidden by large background mass.

For edge $e$ and field $f$, define

$$
L_{ef}=\sum_{\ell\in e}|x_{\ell f}-y_{\ell f}|,
\qquad
M_{ef}=\sum_{\ell\in e}|y_{\ell f}|.
$$

Consider a quiet edge whose entire one-unit mass is allocated to the wrong lane, with 2,000 units correctly matched elsewhere.

I executed precisely this counterexample against the pinned reconciliation function.

| Diagnostic | Result | Pass at 0.2%? |
| --- | --- | --- |
| System error | 0 | Yes |
| Grouped edge error | 0 | Yes |
| Aggregate split-lane error | 0.0009995 | Yes |
| Maximum network-normalized zone error | 0.0004998 | Yes |
| Individual-edge self-error | **2.0** | **No** |

Removing the individual guard would reopen the precise P0-02 defect that Codex previously closed.

The present zone_rel_error also uses total system mass as its denominator. Its excellent value cannot independently certify accuracy within a small catchment.

## 3.3 Scientifically defensible replacement protocol

### Step 1 — Preserve the original gate

Archive the existing result as ACCOUNTING_V1, with 154 passes and 41 failures. Keep every observation.

### Step 2 — Recover the actual discrepant edges

Run an instrumented one-item canary on sat_c04 / GRG / 1005, followed by a 12-run diagnostic batch comprising four corridor-seed combinations across all three anchor arms.

Include sat_c03 / 1005, sat_c04 / 1003 and sat_c02 / 1005.

Persist:

- Worst-edge identities and lane membership.
- XML and live absolute masses.
- Signed deviations and lane-level L1 errors.
- Internal-edge transition histories and time allocation.
- Gross battery consumption and regeneration separately.
- Both fixed-window and clearance-window results.

The runner currently creates temporary XML files and retains reconciliation maxima. Recover archived raw intermediates where available. Otherwise, deterministic diagnostic replay is necessary.

### Step 3 — Classify the discrepancy

| Cause | Required treatment |
| --- | --- |
| Wrong lane, connector or mask membership | Structural P0. Repair observer |
| Incorrect segment residence-time allocation | Structural P0. Repair integration |
| Verified numerical representation error | Introduce independently calibrated absolute tolerance |
| Near-zero signed electricity after regeneration | Reconcile gross components and retain signed-net reporting |
| Unexplained residual | Remain on hold |

### Step 4 — Introduce ACCOUNTING_V2 only after classification

A defensible hybrid numerical criterion is

$$
L_{ef}\le 0.002M_{ef}+\epsilon_f,
$$

where $\epsilon_f$ is derived independently from precision, time integration and controlled fixtures in the native units of each species.

Do not estimate $\epsilon_f$ from the 41 production failures.

Retain four independent protections:

1. Existing system, edge-group and aggregate reconciliation thresholds.
2. Individual-edge hybrid tolerance.
3. Exact structural lane-assignment regression tests, including complete wrong-lane transfer under substantial background traffic.
4. A paired treatment-effect error budget.

For the final item, let $B_a,B_b$ bound possible catchment allocation error in the two paired runs. I recommend the additional prospective criterion

$$
B_a+B_b\le0.10|\widehat{\Delta E}_{ab}|
$$

for directional interpretation, with a predefined absolute indifference band around zero.

More fundamentally, no numerical uncertainty interval may change a dominance classification, reverse the inferred carbon sign or conceal an adverse tail.

Report both V1 and V2 outcomes transparently.

---

# 4. Immediate execution order

| Priority | Workload | Release condition |
| --- | --- | --- |
| **R1** | Offline ledger regeneration and adversarial regression tests | Strict JSON, complete provenance, all newly identified counterexamples rejected |
| **R2** | 1 → 12 accounting diagnostic runs | Edge-specific explanations established and stored |
| **R3** | Remaining failed cases, matched controls and necessary clearance replays | Every observation adjudicated, exact service conservation, bounded residual demand |
| **R4** | Corrected 975-run tournament | Frozen controller semantics, valid accounting, complete comparator gate |
| **R5** | GRG patient-zero panel and corrected causal canaries | Intervention fidelity, temporal precedence, reservoir conservation |
| **R6** | 534-run Stage 1C | Mechanism-specific rescue estimators validated |
| **R7** | Stage 2 surfaces | Treatment-responsive shadow model and adequate support gates |
| **R8** | Munich/Bologna | Committed predictions, thresholds, masks and blinded treatment manifests |

Keep the existing per-corridor withholding probabilities frozen for the original tournament. Their global calibration of approximately 0.7443 is arithmetically consistent. Verify realized corridor-level intervention rates, command duration and integrated speed reduction. A pooled rate difference below 2.5 percentage points alone cannot establish matched intervention intensity for every challenger.

Use the approved Slurm lease ladder throughout. Preserve the 192-core Stage 1B ceiling and 144-core Stage 1C ceiling until the new canaries establish memory, output and runtime requirements.

---

# Final editorial judgment

**Route D remains scientifically compelling. Fork 2 currently has the stronger expected publication trajectory.**

The real discovery may be that even carefully constrained vehicle-side environmental interventions encounter physical limits imposed by collective traffic dynamics, with consequences that change sign across accounting boundaries.

Three facts must remain distinct:

- GRG's observed development performance fails the current dominance requirements.
- The failure of this implementation does not establish impossibility for every local controller.
- A useful physical certification rule still requires independent prospective validation.

Resolve the spatial accounting discrepancy first. Reconstruct the adverse events second. Challenge the local-control hypothesis once more under a frozen refinement. Then let the complete tournament and sealed external evidence determine the publication fork.

**Do not weaken the baseline, remove saturated corridors, relax the tail criterion or retrospectively redefine success. The adverse observations are presently among the most scientifically valuable results in the entire project.**

ChatGPT 可能会出错。请核查重要信息。
