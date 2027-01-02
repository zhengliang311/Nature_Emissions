05_plan_fidelity_and_integrity_audit(20270102-120819).md文档ROADMAP(6).md文档

[Repository Context: Repo: [https://github.com/zhengliang311/Nature_Emissions](https://github.com/zhengliang311/Nature_Emissions) | branch: main | commit: fcebc56f46b346a43d1d16851b4231f15d88384f | verified: https://github.com/zhengliang311/Nature_Emissions/commit/fcebc56f46b346a43d1d16851b4231f15d88384f]

Delta Milestone Sign-Off Request (Code Hub -> Paper Loop Handoff):

Repository: https://github.com/zhengliang311/Nature_Emissions
Live public mirror branch & pushed SHA: main @ fcebc56f46b346a43d1d16851b4231f15d88384f (local master @ ab5cad9983e36e467ad089269e3476330fff04c1; pre-treatment sealed Stage 2C predictions @ 4964d7b57813a62d178ab8ad3c1736ec80adab71).

All 10 experimental, empirical, formal-verification (Lean 4: 8/8 theorems, 0 sorry), drive-cycle (FASTSim 3.1.0: 10/10 CONCORDANT), and publication-figure stages (6/6 Nature Sustainability Figures + 6 Source Data Excel workbooks, 6/6 independent visual QA PASS, 0 overlaps/clipping/warnings, HPC raw-run verify_native_co2 PASS on all 1,235 Stage 1B + 730 Stage 2C Munich runs) are now complete and archived on GitHub main. Attached:
1. `05_plan_fidelity_and_integrity_audit.md` (complete itemized Plan-vs-Reality audit against `PAPER1_V8_NS_MASTER_PLAN_AND_SLURM_PIPELINE_20261228.md`, full 19-arm Stage 1B table, complete 135/135 Stage 3A forensic table, and all honest empirical limits).
2. Updated `workflow/ROADMAP.md`.

Please reply strictly in English and provide:
1. **Plan-Fidelity & `code_stage_complete` Verdict**: Audit our compromises and empirical evidence against the preregistered Fork 2 (*Nature Sustainability* Analysis: "When eco-driving increases urban carbon emissions") criteria. State explicitly whether you clear `code_stage_complete` for immediate handoff to `paper-writing-relay` (or identify any genuine blocking P0 code/analytical defect with exact file/line evidence).
2. **Concrete Editorial & Framing Solutions (>= 2 distinct options)**: Propose at least 2 concrete structural/narrative strategies for presenting our three hardest honest limits as rigorous scientific findings rather than study flaws in the Nature Sustainability Analysis manuscript:
   - (a) Stage 3A's sharp deterministic peak cordon reversal (-190x in F; 18/18 active SUMO collapses under glidepath vs 0/18 GRG and 1/18 GRG-H, 3/3 cleared R under GRG-H) paired with full-day metropolitan totals bounded inside the +/-294 t MATSim sham envelope and scaled-demand (alpha != 1.0) baseline boundary instability;
   - (b) Stage 2C's PREDICTION_GATES_NOT_MET on continuous kg regression paired with 91.8% system-excess reduction and 7/120 -> 0/120 collapse elimination via dimensionless regime certification in unseen Munich;
   - (c) Stage 1C's 37.53% single-cycle phase-extension rescue (0.000% sham, 25/25 temporal precedence, 49.2% 1-cycle removal rescue) explained via repeat-cycle nucleation.
3. **Final Pre-Writing Claim Guardrails**: Any specific numbers, denominators, or phrasing traps we should lock into `v8_8 audit-manuscript-claims` before drafting.

# V8 Route D — Final Tier-2 Milestone Audit

**Reviewed public commit:** [fcebc56f46b346a43d1d16851b4231f15d88384f](https://github.com/zhengliang311/Nature_Emissions/commit/fcebc56f46b346a43d1d16851b4231f15d88384f)
**Prospective prediction seal:** [4964d7b57813a62d178ab8ad3c1736ec80adab71](https://github.com/zhengliang311/Nature_Emissions/commit/4964d7b57813a62d178ab8ad3c1736ec80adab71)

## Executive decision

| Decision | Ruling |
| --- | --- |
| Experimental execution milestone | **PASS** |
| Integrity of the prospective prediction freeze | **PASS within independently accessible evidence** |
| Preregistered Fork 1 | **REJECTED** |
| Preregistered Fork 2 | **NOT SATISFIED** |
| Immediate unconditional code_stage_complete | **HOLD — targeted offline corrections required** |
| Additional large-scale HPC experiments | **Unnecessary for the recommended manuscript** |
| *Nature Sustainability* Analysis potential | **Retain, with a substantially revised scientific proposition** |

There is a more interesting paper in these results than the current dossier presents. Its central discovery is the **failure of carbon benefits to transfer predictably across spatial boundaries, time horizons and deployment configurations**.

I would preserve the title *When eco-driving increases urban carbon emissions*. I would abandon the claim that V8 has successfully validated a transferable network-certification law.

I independently inspected the pinned implementation, archived summaries, execution plan, historical roadmap and all six Source Data workbooks. I reproduced all 18 Berlin treatment contrasts against untreated traffic, verified the three prospective model/prediction digests, enumerated all 134,596 equal-count Munich certification masks, reconstructed the Stage 4 paired bootstrap and tested the manuscript auditor with adversarial inputs.

I did not independently rerun SUMO, MATSim, Lean, FASTSim or the complete pytest suite. The underlying HPC-native archives were unavailable to this review.

---

# 1. Plan fidelity and code_stage_complete verdict

## 1.1 The publication fork has been misclassified

This is the first issue I would resolve before transferring responsibility to the writing agent.

The [original December 28 roadmap, lines 46–51](https://github.com/zhengliang311/Nature_Emissions/blob/c15addc9561acc504f513ff1d4e8303727bd77d5/workflow/ROADMAP.md#L46-L51), and the [current roadmap, lines 46–51](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/workflow/ROADMAP.md#L46-L51), specify the same prerequisites.

| Preregistered requirement | Outcome |
| --- | --- |
| Mechanism-specific rescue ≥50% | **FAIL** |
| Mechanism-specific IDM consistency | **FAIL** |
| Prospective Munich continuous prediction | **FAIL** |
| GRG applicability ceiling or adverse tails | **PASS** |
| Physical service boundary replicated | **Unidentified** |
| Metropolitan directional effect resolved | **Unidentified** |

The Stage 1B evaluator correctly returns FORK2_ELIGIBLE. Its [implementation, lines 661–676](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/scripts/stage11_v8_route_d/v8_3_batch_worker_and_tournament.py#L661-L676), evaluates tournament outcomes. It cannot establish subsequent mechanism and prediction success.

The master plan's Stage 1B routing language is broader than the roadmap's final publication criteria. Resolve this discrepancy explicitly in a dated adjudication.

**My recommended classification is FORK2_ELIGIBLE — PREREGISTERED_CONFIRMATION_FAILED — DESCRIPTIVE_ANALYSIS_RETAINED.** This is a proposed reporting classification. Preserve the original five forks verbatim.

Fork 3 also requires evidence of a replicated physical threshold. Fork 5 would be premature because the adverse phenomenon survives multiple model configurations.

## 1.2 Plan-fidelity findings by stage

| Stage | Tier-2 judgment |
| --- | --- |
| 0B | **Modified.** Eight Hamburg mornings replace fourteen. Automated NGSIM waveform verification replaces manual checks. Valuable empirical evidence with narrower validation scope. |
| 1A | **Pass.** The expansion to 19 arms is justified by the previous review. GRG-H remains a development candidate introduced after initial GRG failures were observed. |
| 1B | **Pass for execution.** All 1,235 V2 accounting flags pass. The dominance interpretation requires correction. |
| 1C | **Completed negative confirmation.** Useful intervention evidence, failed mechanism gate. |
| 2A/2B | **Completed negative boundary test.** Finite-network crossover is defensible. Criticality validation is unavailable. |
| 2C | **Authentic prospective test with failed predictive transfer.** Certification-specific benefits are overstated. |
| 3A | **Completed sensitivity experiment.** Genuine analytical reporting defect in the sham decision logic and unresolved population comparability. |
| 3B | **Modified.** The primary climate panel comprises four Berlin corridors, including one vulnerable corridor. Three treatment safety events remain. |
| 4 | **Conditional pass.** Arithmetic is reproducible. Break-even and cumulative-impact interpretations require correction. |
| Lean, FASTSim and figures | **Useful supporting evidence.** Formal identities, synthetic drive-cycle signs and rendering quality cannot establish empirical mechanism or transfer validity. |

## 1.3 Blocking findings

### P0-01 — Stage 3A incorrectly equates an unqualified comparison with an effect inside sham noise

The decisive implementation is [v8_7, lines 1242–1258](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L1242-L1258).

Python

`exceeds_sham_noise = qualified and not within`

Consequently, a nonconverged comparison automatically produces False, regardless of its actual magnitude.

I independently recomputed the 36 two-way, pt=0, full-day treatment contrasts.

| Test | Actual result |
| --- | --- |
| Joint R/A convergence flag false | 36/36 |
| Exceeds behavior-specific observed maximum sham | **17/36** |
| Exceeds the larger behavior-specific decision limit | **2/36** |
| Three-seed treatment means inside larger decision limits | 12/12 |

Two concrete counterexamples appear in the [archived CSV, lines 1388–1403](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage3a_results/STAGE3A_CROSS_SCALE_DECOMPOSITION.csv#L1388-L1403).

- Fixed-route plain red, seed 1001, **+44.796 t** against a 30.810 t limit.
- Fixed-route GRG, seed 1003, **+35.666 t** against the same limit.

Both carry exceeds_sham_noise=False.

**Required offline fix**

Python

`raw_exceedance = abs(effect) > sham_limit
eligible = convergence_ok and clearance_ok and safety_ok
decision = raw_exceedance if eligible else None`

Record the three fields separately. Preserve the original calculation for historical traceability.

Furthermore, distinguish the observed maximum from the constructed decision limit.

| Behavior | Maximum absolute sham | Decision limit |
| --- | --- | --- |
| F | 15.76 t | 30.81 t |
| R | 95.09 t | 240.75 t |
| A | 293.62 t | 643.98 t |

The [sham-envelope function](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L1009-L1018) constructs a threshold using three sham seeds and a Student interval for the mean. It does not establish a predictive bound on future metropolitan effects.

**Correct manuscript conclusion:** The metropolitan direction remains unresolved.

### P0-02 — The metropolitan substitution has a population and temporal-support mismatch

The [cordon substitution and schedule construction, lines 408–464](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L408-L464) replace mapped MATSim cordon emissions through 10:00 with SUMO emissions from a frozen cohort whose new demand ends at 08:00.

I recovered the following untreated F averages.

| Window | MATSim cordon removed | SUMO cordon inserted |
| --- | --- | --- |
| 07:00–08:00 | 44.015 t | 5.730 t |
| 07:00–10:00 | 122.326 t | 6.185 t |

The second substitution differs by a factor of **19.78**.

Algebraic reconciliation of the subtraction and addition is insufficient to demonstrate equivalent transport populations. The changing scale of the discrepancy after 08:00 is especially consequential.

For immediate closure, retain the coupling as a **hybrid metropolitan sensitivity analysis**. Publish the already available fixed-window substitution alongside the clearance substitution, and label scaled-demand effects against their actual reference populations.

A physically conserved metropolitan carbon estimate would require a matched demand and replacement design. That stronger claim can be removed without losing the central paper.

### P0-03 — The Munich certification headline confounds controller replacement with selective deployment

This is the most important scientific correction.

The [Munich prospective summary](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage2c_results/STAGE2C_MUNICH_SUMMARY.json#L1418-L1606) establishes the following.

| Isolated deployment estimand | System ΔCO₂ | Change attributable to next comparison |
| --- | --- | --- |
| GlidePath everywhere | +275.64 kg |  |
| GRG-H everywhere | +33.63 kg | −242.00 kg |
| Certified GRG-H | +22.55 kg | −11.08 kg |
| Randomly withheld GRG-H | +23.98 kg |  |
| Scalar-certified GRG-H | +55.76 kg |  |

Controller replacement accounts for **95.62% of the combined improvement**.

Certification contributes a 32.96% reduction in the remaining GRG-H excess. Its incremental advantage over the frozen random mask is only 1.43 kg.

My independent exhaustive enumeration reproduced the exact equal-count mask comparison:

$$
p=\frac{56,058}{134,596}=0.41649.
$$

More decisively, [unconditional GRG-H already records zero collapses in 120 trials](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage2c_results/STAGE2C_MUNICH_SUMMARY.json#L552-L564).

The correct accounting is:

- GlidePath — 7/120.
- Unconditional GRG-H — 0/120.
- Certified GRG-H — 0/90 active trials, with 30 abstentions.

Six of the seven GlidePath collapse-positive sites also satisfy GlidePath's own recorded eligibility indicator.

There is currently no demonstrated certification-specific collapse prevention.

### P0-04 — Public figure regeneration and native verification are overstated

I successfully opened all six Source Data workbooks. However, three entries in the [figure manifest, lines 19–21](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_results/STAGE4_FIGURE_INPUTS.json#L19-L21) returned GitHub 404 at the pinned commit.

- V8_0_MULTICITY_EXPOSURE.json
- V8_0_NGSIM_250_AUDIT_VERIFIED.csv
- hamburg_summary.json

The [figure loader, lines 1936–1937](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L1936-L1937), reads every manifest entry unconditionally.

Separately, [verify_native_co2, lines 1081–1136](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L1081-L1136), verifies the 96 isolated Munich site–treatment combinations against their shared baseline panel. This covers **600 distinct native runs**, comprising 480 treatments and 120 baselines. The remaining 130 simultaneous-deployment runs belong to the separate Stage 2C evaluation.

The function also silently returns when the native root is absent.

Archive the three missing dependencies and distinguish VERIFIED_NATIVE, VERIFIED_SUMMARY_ONLY and NOT_CHECKED. Preserve the 730-run execution count while correcting the verification denominator.

---

# 2. The three hardest empirical limits

## 2.1 Stage 3A — The strongest result is delayed carbon accumulation

I recommend replacing the −190× headline with a more interpretable discovery.

From the paired [07:00–08:00 rows](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage3a_results/STAGE3A_CROSS_SCALE_DECOMPOSITION.csv#L29-L35) and [07:00–10:00 rows](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage3a_results/STAGE3A_CROSS_SCALE_DECOMPOSITION.csv#L299-L305):

| Fixed-route GlidePath outcome | Mean ΔCO₂ |
| --- | --- |
| Extrapolated isolated approach effect | −21.83 kg |
| SUMO car-cordon effect through 08:00 | +207.21 kg |
| SUMO car-cordon effect through 10:00 | +4,142.51 kg |
| Additional excess after advice ended | **+3,935.30 kg** |

Therefore,

$$
\frac{4142.51-207.21}{4142.51}
=\boxed{95.00\%}.
$$

The individual seed fractions are 95.5%, 93.5% and 95.8%.

**This is the most compelling new R1 result in the archive.**

A manuscript-ready formulation would be:

> In the fixed-route Berlin simulation, approximately 95% of the excess cordon emissions observed by 10:00 accumulated after speed advice had ended at 08:00. Restricting evaluation to the intervention hour therefore concealed most of the ensuing carbon cost.

Retain four qualifications:

- At 10:00, 251, 735 and 1,181 vehicles remained unfinished.
- The first seed recorded one collision and one teleport. Both remaining seeds retain large adverse effects.
- The 18/18 controller records reuse microscopic realizations through caching. They are dependent scenario records.
- Only 5/24 required closed-loop treatment configurations converged, with no jointly converged R/A strategy–seed pair.

The GRG-H rerouting result remains encouraging at −23.9 kg, with 3/3 clearance and 2/3 strict convergence. Its network-wide benefit remains unconfirmed.

## 2.2 Stage 2C — The strongest result is non-additivity across deployment configurations

The prediction freeze is credible. I independently verified the internally recorded digests of both locked prediction files and the Berlin development model.

The predictive failure is substantial.

| Munich GlidePath catchment prediction | Result |
| --- | --- |
| Physical-model MAE | 449.52 kg |
| Zero-model MAE | 10.69 kg |
| Scalar-model MAE | 49.07 kg |
| Spearman correlation | −0.253 |
| Collapse AUROC | 0.465 |
| Independent overlap components | **1** |

The complete Munich deployment experiment offers a stronger finding than the isolated certification contrast.

### Isolated versus simultaneous deployment

| Policy | Mean isolated system ΔCO₂ | Simultaneous system ΔCO₂ |
| --- | --- | --- |
| GlidePath everywhere | +275.64 kg | **−120.83 kg** |
| GRG-H everywhere | +33.63 kg | −76.76 kg |
| Certified GRG-H | +22.55 kg | −71.01 kg |
| Scalar-certified GRG-H | +55.76 kg | −130.46 kg |

The two columns represent different deployment estimands. The simultaneous results have five paired seeds and substantial uncertainty. See the [simultaneous deployment ledger](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage2c_results/STAGE2C_MUNICH_SUMMARY.json#L1881-L2199).

For GlidePath, the sum of isolated effects is +6,615.25 kg, whereas simultaneous deployment produces −120.83 kg. This is a dramatic descriptive demonstration of interference and non-additivity.

A second important finding is distributional. Across the 24 isolated GlidePath sites, the **median system effect is −90.52 kg**, despite the positive +275.64 kg mean.

Lead with this tension between ordinary outcomes and adverse tails.

### Additional model-fidelity disclosure

The sealed [v8_6 model, lines 385–405](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py#L385-L405), uses

$$
R_{\mathrm{2C}}=\max(\Pi_1,\Pi_2,\Pi_3,\Pi_4),
$$

whereas the original analytical model uses

$$
R_{\mathrm{2A}}=
\max\left(\frac{\Pi_1}{1-\Pi_4},\Pi_2,\Pi_3\right).
$$

The sealed regression also uses ridge regression on kilograms instead of the originally proposed nonnegative incremental-overload percentage model.

My sensitivity calculation using the archived per-seed observables found that restoring the original effective-load definition changes 46/96 Munich upper bounds but changes **zero eligibility decisions**. Bologna also has zero decision changes.

This is reassuring for mask integrity. Document these as modifications made before prospective treatment exposure.

## 2.3 Stage 1C — Temporal precedence survives, causal sufficiency fails

The [mechanism-specific gate](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage1c_results/STAGE1C_CAUSAL_SUMMARY.json#L17-L32) records two failures. The rescue fraction falls below 50%, and idm_consistent=false.

| Estimand | Result |
| --- | --- |
| Signal precedence, adverse sites | 25/25 |
| Signal precedence, comparison sites | 13/15 |
| Signal precedence, all pairs | 38/40 |
| Conditional phase-extension rescue | 37.53% [3.66%, 73.42%] |
| Conditional rescue, adverse sites only | 28.56% across 16 eligible pairs |
| Eligible signals with matching IDM target evidence | 10/20 |
| Strict pooled advice-removal rescue | 31.49% across nine eligible pairs |
| Descriptive adverse-site advice removal | 49.18% CO₂ / 58.62% queue |

An important additional result emerges from the [unrestricted six-site analysis, lines 6832–6853](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage1c_results/STAGE1C_CAUSAL_SUMMARY.json#L6832-L6853).

The unrestricted equal-site phase-extension rescue fraction is **−89.06%**. Across those cases, the intervention increased average queue exposure. The conditional 37.53% result selects positive-excess, successfully restored pairs and uses different weighting. Mitte c01 alone contributes 81.28% of its denominator.

I would present this as evidence that **an early signal event can precede congestion while its targeted correction remains context-dependent**.

Repeat-cycle nucleation is a plausible explanation. The present experiment does not distinguish it from alternative pathways, intervention-induced disturbance or selection effects. Reserve it for the Discussion as a falsifiable hypothesis.

For Figure 2, prioritize the finite-storage native-versus-replayed signal comparison. At sat_c02, the paired mean GlidePath effect changes from **+123.04 kg to −100.75 kg**. This contrast avoids the diagnostic reservoir cells that explicitly delete vehicles and truncate emissions.

---

# 3. Two concrete *Nature Sustainability* manuscript architectures

## Option A — The carbon cost of delayed congestion

**My preferred architecture.**

**Title:** *When eco-driving increases urban carbon emissions*

**Central proposition:** Evaluating eco-driving over individual approaches or short intervention windows can conceal carbon costs that emerge through congestion persistence and spatial propagation.

| Results chapter | Narrative purpose |
| --- | --- |
| R1. Carbon costs emerge after advice ends | Open with Berlin's 95% post-intervention accumulation, followed by the 19-arm distribution and Munich spatial reversal. |
| R2. Signal feedback changes the trajectory of congestion | Use native/replay contrasts, temporal precedence, partial rescue and unsuccessful universal correction. |
| R3. Local safeguards reduce adverse outcomes unevenly | Present GRG-H's mean ranking, remaining tails, failed dominance and prospective prediction failure. |
| R4. Deployment configuration determines the carbon balance | Present Munich simultaneous deployment, metropolitan uncertainty and conditional sustainability scenarios. |

**Figure revisions**

- Figure 1 should foreground cumulative paired emissions from 07:00–10:00 with advice ending at 08:00.
- Figure 2 should show conditional and unrestricted intervention results.
- Figure 3 should present the failed prospective model alongside simpler benchmarks.
- Figure 6 should distinguish isolated evaluation from simultaneous deployment and propose a verification protocol.

The editorial advantage is a positive physical finding supported by transparent negative results.

## Option B — Why local carbon savings cannot be aggregated into urban climate benefits

**Alternative title:** *Local eco-driving benefits do not reliably predict urban carbon outcomes*

**Central proposition:** Carbon accounting for interacting transport interventions requires explicit treatment of spatial boundaries, recovery periods and deployment interference.

Organize the manuscript around three distinct prediction failures.

1. **Temporal failure.** The intervention hour misses approximately 95% of the observed fixed-route excess.
2. **Spatial failure.** Munich's average local saving coexists with a positive mean system effect.
3. **Aggregation failure.** Simultaneous deployment reverses the point-estimate sign implied by isolated deployment.

The failed 37.53% mechanism gate establishes why isolated corrective actions cannot automatically guarantee network recovery. The failed Munich prediction establishes why a simple eligibility index cannot substitute for system-level evaluation. The metropolitan sham analysis establishes the remaining limits of inference.

Under this architecture, Figure 6 becomes an **evaluation standard for urban eco-driving claims**, with four requirements:

- Matched transport demand.
- Post-intervention recovery accounting.
- Simultaneous network deployment testing.
- Explicit uncertainty and adverse-tail reporting.

This option is particularly attractive if the authors wish to minimize dependence on a transferable physical law.

**My preference is Option A, incorporating Option B's non-additivity result as the final empirical discovery.**

---

# 4. Final manuscript claim guardrails

## 4.1 Mandatory numerical locks

| Claim | Required qualification |
| --- | --- |
| GRG-H ranks first | Lowest observed mean among 19 arms on both spatial boundaries. No strict dominance claim. |
| GRG-H versus withholding | Advisory rates 13.18% versus 17.78%. The 4.60 percentage-point gap exceeds the 2.5-point tolerance. |
| 1,235 reconciled Berlin runs | V1 passed 1,143/1,235. V2 passed 1,235/1,235. Across all arms, 176 runs retain unfinished demand. |
| −81.46 kg GRG-H | Catchment mean versus untreated. Symmetric residual-demand sensitivity reaches +7.66 kg. |
| −190× | Ratio of mean capped F cordon excess to extrapolated isolated effect. Exclude from the abstract. It is distinct from metropolitan AMF. |
| 18/18 | Active scenario records, including cached microscopic realizations. Use “non-clearance by 10:00.” |
| 99.98% | Approximate attenuation of mean F carbon excess. Collapse-frequency elimination is a different statistic. |
| 91.8% | Combined controller and deployment-policy contrast in isolated-site evaluations. |
| 66.5% VKT | Untreated scoring-window distance over the union of eligible approach edges. |
| 134 carbon reversals | Interpolated sign changes among 198 slices. Zero supported service-onset slices. |
| Hysteresis $p=0.0078125$ | Eight paired seed means. Untreated traffic also exhibits loading–unloading differences. |
| 889 confirmed detector observations | Figure 2g contains 889 confirmed detector rows corresponding to 371 distinct signal-phase-ending combinations. |
| Hamburg $p=0.001444$ | Eight-day conditional association. Three-second odds ratio approximately 1.00192. |
| FASTSim 10/10 | Two synthetic cycle contrasts × five correlated metrics. Sign concordance only. |
| Lean 8/8 | Algebraic identities under explicit assumptions. |

The GRG-H dominance corrections are directly supported by the [tournament gate, lines 67–90](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/STAGE1B_V4_FINAL_1235_SUMMARY.json#L67-L90). Four criteria fail, including confidence-based comparator superiority, residual-demand robustness, adverse tails and matched withholding.

## 4.2 The break-even threshold requires a particularly important correction

The proposed 45.3% threshold is conditional on positive savings in the stable regime and positive losses in the vulnerable regime.

The [archived sustainability ledger](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_results/STAGE4_SUSTAINABILITY_LEDGER.json#L980-L996) identifies such a threshold in only **3,729/10,000 draws**.

| Quantity | Independently reproduced value |
| --- | --- |
| Stable ICE effect | −0.01210 g/km |
| Vulnerable ICE effect | +0.10137 g/km |
| Plug-in break-even threshold | **10.66%** |
| Conditional bootstrap median | **45.26%** |
| Conditional percentile interval | 3.41–90.26% |
| Fraction of draws admitting the intended threshold | **37.29%** |

The ratio of point estimates and the conditional median of bootstrap ratios differ dramatically because the stable-regime effect is close to zero.

Figure 5f must display both the identification frequency and the conditional nature of the interval. The eight observed pressure proxies represent four cities, with five NYC boroughs. Their definitions also differ between flow-based and occupancy-based measurements.

### A stronger climate result I independently recovered

Using the archived four-corridor panel and the same paired resampling procedure produces the following central-EV, APS-grid cumulative estimates.

| 2025–2050 contrast | ΔCO₂e, kt | 95% bootstrap interval |
| --- | --- | --- |
| GlidePath − untreated | +10.57 | [+4.67, +17.14] |
| GRG-H − untreated | −0.61 | [−6.35, +5.20] |
| **GRG-H − GlidePath** | **−11.18** | **[−21.58, −1.85]** |

The last row is an additional paired analysis I reconstructed from the [electrification panel](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage3b_berlin_clean_results/STAGE3B_ELECTRIFICATION_TABLE.csv) and [v8_8 resampling and pathway functions](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L719-L843).

The paired improvement remains directionally favorable across all nine archived fleet–grid scenario combinations under the implemented bootstrap.

This is stronger evidence for the comparative climate value of redesigning a harmful controller. Absolute GRG-H mitigation remains uncertain.

Lock the activity denominator as **one billion activated vehicle-kilometres per year across 26 years**, with equal-city weighting and fixed conditional response assumptions. This is an illustrative normalized scenario. The vulnerable regime contains one Berlin corridor and three seeds.

## 4.3 Harden audit-manuscript-claims

The current [claim parser, lines 89–103 and 219–221](https://github.com/zhengliang311/Nature_Emissions/blob/fcebc56f46b346a43d1d16851b4231f15d88384f/scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L89-L103) catches unmarked percentages and tonnage.

I executed the actual auditor against synthetic manuscript lines containing a correctly mapped reference claim and the following additional unmapped claims.

| Unmapped test input | Actual verdict |
| --- | --- |
| +999 kg | AUDIT_PASS |
| 4/120 events | AUDIT_PASS |
| −190× | AUDIT_PASS |
| 0.999 AUROC | AUDIT_PASS |
| +123.2 g/km | AUDIT_PASS |
| 666 kWh | AUDIT_PASS |
| 10% | AUDIT_FAIL |
| 5.0 kt | AUDIT_FAIL |

Extend the registry to cover kilograms, rates, energy, counts, fractions, ratios, confidence intervals and test statistics.

Each scientific claim should also carry:

YAML

`estimand:
spatial_boundary:
time_horizon:
treatment:
comparator:
population:
numerator:
denominator:
weighting:
uncertainty_method:
clearance_status:
safety_status:
preregistered_gate:
permitted_interpretation:`

Introduce explicit rejection rules for unsupported expressions such as *strictly dominates*, *permanent gridlock*, *validated universal threshold*, *successful prospective prediction*, *all outcomes within sham noise*, and *certification eliminated collapse*.

---

# 5. Minimal closure protocol

I would authorize one final offline correction cycle.

| Priority | Required closure |
| --- | --- |
| 1 | Split sham exceedance, eligibility and decision fields. Rebuild the Stage 3A summary and relevant Source Data. |
| 2 | Record the failed publication prerequisites and correct the roadmap's outcome classification. |
| 3 | Separate controller replacement, selective withholding and simultaneous deployment in the Munich evidence. |
| 4 | Publish conditional and unrestricted rescue estimates, including failed IDM consistency. |
| 5 | Add conditional threshold identification frequency and paired climate contrasts. |
| 6 | Restore the three missing empirical figure dependencies and harden native verification receipts. |
| 7 | Extend the manuscript auditor and regenerate affected Figures 1, 2, 5 and 6. |

No new controller search, prediction refitting, threshold optimization or external-city reselection is warranted.

**Final recommendation:** Finish these corrections, preserve all negative confirmatory outcomes, and release code_stage_complete for a descriptive, mechanism-informed *Nature Sustainability* Analysis.

The paper's defensible contribution is that a seemingly beneficial environmental intervention can impose delayed and spatially displaced carbon costs, that adverse tails can dominate otherwise favorable outcomes, and that evaluating urban deployment requires substantially more evidence than vehicle-level efficiency or isolated-site performance alone.

That is a credible high-ceiling sustainability story. It does not require claiming a successful universal certification law.

ChatGPT 可能会出错。请核查重要信息。
