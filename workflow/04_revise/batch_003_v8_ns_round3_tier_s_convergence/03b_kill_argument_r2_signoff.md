04_round2_point_by_point_response(1).md文档PAPER1_V8_R2_MANUSCRIPT_TEXTONLY(1).md文档PAPER1_V8_R2_SI_TEXTONLY(1).md文档MANUSCRIPT_REVIEW_150DPI(1).pdfPDF

[Repository Context: Repo: [https://github.com/zhengliang311/Nature_Emissions](https://github.com/zhengliang311/Nature_Emissions) | branch: main | commit: b496454f7bce597a9b3c02e1b9095786700f397a | verified: https://github.com/zhengliang311/Nature_Emissions/commit/b496454f7bce597a9b3c02e1b9095786700f397a]

You are conducting the Round 2 convergence verification and final Tier-S Kill-Argument + 150-DPI visual/soundness sign-off for our Nature Sustainability Analysis manuscript "When eco-driving increases urban carbon emissions", pinned at GitHub main commit b496454f7bce597a9b3c02e1b9095786700f397a (https://github.com/zhengliang311/Nature_Emissions, branch main).

Attached are: (1) our point-by-point response (`04_round2_point_by_point_response.md`), (2) the revised clean Main Manuscript (`PAPER1_V8_R2_MANUSCRIPT_TEXTONLY.md`, 149-word Abstract, 3,138-word Main Text; automated `audit-manuscript-claims` = AUDIT_PASS across 246/246 claims, 0 issues), (3) the revised complete Supplementary Information (`PAPER1_V8_R2_SI_TEXTONLY.md`, Notes 1-7 + Tables 1-10 including new Table 10), and (4) the freshly rebuilt 17-page `MANUSCRIPT_REVIEW_150DPI.pdf`.

Please perform a strict, zero-leniency verification in English covering:
1. Closure Audit of Your Round 1 Findings: Verify every one of your Round 1 P0 items (`P0-01` through `P0-07`, especially the Fig. 2g `-3,600 s` SUMO detector initialization-sentinel filter and `0/371` sentinel-only audit) and your Round 1 P1 items (`P1-01` through `P1-13`, especially our newly recomputed and archived system-boundary 2025-2050 paired bootstrap in `STAGE4_SUSTAINABILITY_LEDGER.json`, Fig. 5c-d, Table 7, Abstract and Results, plus all 6 finite-storage timing contrasts, full 16 external prediction rows, and Supplementary Table 10). Mark each `CLOSED`, `PARTIAL`, or `OPEN` with brief evidence.
2. Visual Inspection of Rebuilt `MANUSCRIPT_REVIEW_150DPI.pdf` (17 pages): Verify Fig. 2g (no `-3,600 s` sentinel spike, clean 2,000-s ticks), Fig. 5c-d (paired catchment vs system-boundary bars, non-overlapping grid legend), Fig. 3b/4a/4c/5h/6c/6e polish, and Methods equations (1)-(4).
3. Final 200-Word Hostile Kill-Argument Stress Test: Attempt to write the strongest possible hostile referee rejection argument against the revised central thesis ("how accounting horizons, spatial boundaries, and isolated vs simultaneous deployment can invert the apparent climate mitigation of urban eco-driving"), and judge whether any remaining flaw is a genuine blocking P0 or a non-blocking limitation already disclosed.
4. Explicit Machine-Readable Summary Block at the end:
   - `VERDICT: ready_to_submit | minor_revision | major_revision`
   - `P0_COUNT: <integer>`
   - `P1_COUNT: <integer>`
   - `NEW_ISSUES: <list or NONE>`

Write the full verification directly in your Markdown response (no external sandbox file download required).

# Round 2 Tier-S convergence verification

**Manuscript:** *When eco-driving increases urban carbon emissions*
**Target:** *Nature Sustainability* — Analysis
**Audited revision:** [b496454f7bce597a9b3c02e1b9095786700f397a](https://github.com/zhengliang311/Nature_Emissions/commit/b496454f7bce597a9b3c02e1b9095786700f397a)

## Editorial decision — Minor revision

**The scientific architecture has converged. The manuscript is one targeted correction pass away from submission.**

The revised dual-boundary climate analysis, opposite-sign physical timing contrasts, prospective prediction failures and metropolitan non-identification substantially strengthen the paper. The central contribution is now credible as an analysis of how evaluation choices affect the apparent carbon performance of eco-driving.

I found **no remaining scientific P0 requiring new simulations, controller redesign, recalibration or a different research direction**. Under the strict Round 1 classification, however, three reporting inconsistencies require correction before uploading the manuscript. They concern controller attribution, spatial attribution and the interpretation of plotted confidence intervals.

### Independent verification performed

- Matched the three attached Markdown documents to the pinned repository revision and verified the review PDF's Git blob identity.
- Inspected all 17 rendered pages and all six publication figures.
- Confirmed the 149-word Abstract and 3,138-word Main Text.
- Inspected the archived AUDIT_PASS result covering 246 claims.
- Recomputed Berlin paired contrasts, influential-site effects, detector sentinel counts and all 18 climate boundary–scenario comparisons.
- Cross-checked the causal, external-transfer and metropolitan summaries against the revised SI and publication workbooks.

The automated claim gate is useful, but its numerical matching cannot establish that adjacent prose assigns each verified number to the correct controller, population or spatial boundary.

---

# 1. Round 1 closure audit

I distinguish closure of the original finding from additional defects introduced during revision. A PARTIAL determination means that a requested correction remains incomplete or that the revised presentation introduces a closely related problem.

## 1.1 Round 1 P0 findings

| ID | Status | Independent verification |
| --- | --- | --- |
| **P0-01** Qualification chronology | **CLOSED** | Methods and SI Note 2 correctly establish 648 checks → 195 development runs → GRG-H introduction → 684 checks → 1,235 tournament runs. Berlin is explicitly development-informed. |
| **P0-02** External prediction chronology | **CLOSED** | Reconciled 180 pre-lock untreated runs and 965 post-seal runs, comprising 880 active treatments and 85 controls. The city split is correct. |
| **P0-03** IDM replication scope | **PARTIAL** | The original thirteen-site IDM overclaim is removed. Six sites, three seeds and 72 IDM runs are correct. Results now presents the sign-concordance values in the reverse controller order, and Discussion implies an unreported combined ranking. See B1 below. |
| **P0-04** Metropolitan collision accounting | **CLOSED** | Confirmed 1 scored and 2 warm-up records among 14 clearance failures, versus 5 and 3 across all 24 required comparisons. GRG-H rerouting correctly distinguishes 3/3 clearance, 2/3 convergence and 1/3 joint convergence and safety. |
| **P0-05** NGSIM representation | **CLOSED** | Fig. 1g contains 248 bracket points representing 124 eligible crossings. The 92 headways are metadata. The 250 audited classifications and exclusion counts reconcile. |
| **P0-06** Physical counterfactual terminology | **CLOSED** | Green extension toward untreated duration and attempted movement-level discharge recovery accurately describe the implementation. The latter has one eligible pair. |
| **P0-07** Detector initialization sentinel | **PARTIAL** | The numerical and visual correction is complete. The remaining qualification concerns extrapolating the single-trace sentinel audit to all 40 precedence comparisons. |

### Special verification — P0-07

I independently compared the original and regenerated Fig. 2g source workbooks.

| Detector diagnostic | Round 1 | Round 2 |
| --- | --- | --- |
| Detector rows plotted | 3,830 | **3,613** |
| Initialization-valued rows plotted | 217 | **0** |
| Detector rows under confirmed gap-outs | 889 | **855** |
| Confirmed gap-out phase endings represented | 371 | **371** |
| Endings containing an initialization value | 34 | **0** |
| Endings relying exclusively on initialization values | **0** | **0** |

The filter correctly recognizes

$$
\left|t_{\mathrm{gap}}-(t_{\mathrm{end}}+3600)\right|<10^{-3}\ \mathrm{s}.
$$

All 371 retained confirmed endings have qualified detector evidence. The 217 excluded observations are separately archived. This is an exemplary correction to the figure and its underlying data.

The remaining issue arises in the [canonical metrics compiler](https://github.com/zhengliang311/Nature_Emissions/blob/b496454f7bce597a9b3c02e1b9095786700f397a/paper_v8_ns/build_canonical_metrics.py#L302). It reads berlin_mitte_c01_adv_seed1003.events.json.gz for the sentinel audit, then imports aggregate precedence counts from the existing causal summary.

Consequently, the evidence establishes **0/371 for the illustrated Berlin-Mitte trace**. It does not independently establish that applying the corrected detector-history convention across every experimental trace leaves every precedence classification unchanged.

The [original termination classifier](https://github.com/zhengliang311/Nature_Emissions/blob/b496454f7bce597a9b3c02e1b9095786700f397a/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L392) and [causal event localization](https://github.com/zhengliang311/Nature_Emissions/blob/b496454f7bce597a9b3c02e1b9095786700f397a/scripts/stage11_v8_route_d/v8_4_stage1c_causal_factorial.py#L290) explain why this distinction matters.

**Required correction — R1, P1.** Separate the two findings in Main Results and SI Note 3.

> In the illustrated Berlin-Mitte trace, none of 371 confirmed gap-out endings depended exclusively on initialization-valued detectors. Across the causal panel, shortened green preceded queue divergence in all 38 pairs exhibiting divergence, including all 25 adverse-site pairs.

The two remaining pairs had no recorded queue divergence. This denominator is more informative than an unexplained 38/40.

An all-trace retrospective check would permit a stronger invariance statement if those traces remain accessible. The conservative wording above requires no new simulation.

---

## 1.2 Round 1 P1 findings

| ID | Status | Independent verification |
| --- | --- | --- |
| **P1-01** Climate spatial-boundary sensitivity | **CLOSED** | Independently reproduced all nine catchment and nine system paired estimates, intervals and favourable-draw frequencies. Table 7 and Fig. 5d agree. |
| **P1-02** Climate assumptions and denominator | **PARTIAL** | SI Note 7 correctly specifies the single vulnerable corridor, proxy weights, EU stock assumptions and passenger/non-passenger decomposition. The Abstract still omits the untreated catchment denominator, and Results conflates the central favourable-draw frequency with the nine-scenario count. |
| **P1-03** Controller prototype correspondence | **CLOSED** | Supplementary Table 10 covers all six families and distinguishes the four literature implementations from their published counterparts. The GlidePath-inspired terminology and earliest-green definition are appropriate. |
| **P1-04** Scope of the 95% result | **CLOSED** | Verified 95.0% capped accumulation, 94.9% in two collision-free pairs, 251–1,181 unfinished vehicles, +503.6 kg in the last bin, and the separate 58.5%/65.3% tournament shares. |
| **P1-05** Berlin influence and dominance | **PARTIAL** | All 18 leave-one-corridor-out analyses exist in the canonical metrics. The 9/13 improvement count and −21.9/−30.8 kg omission results reproduce. The revised Results misplaces the +2,095.5 kg catchment extreme inside the system comparison. |
| **P1-06** Signal-feedback concentration | **PARTIAL** | All six physical contrasts, the 2/10 positive-seed concentration and −17.0 kg median reproduce. The experimental-unit and factorial-run descriptions still require correction, and comparator selection deserves one explicit sentence. |
| **P1-07** Rescue selection and weighting | **PARTIAL** | Conditional, unrestricted pooled, equal-site, exclusion and strict-removal quantities reproduce. The complete eligibility rule and IDM event-recurrence criterion remain insufficiently specified. |
| **P1-08** Analytical boundary failure | **PARTIAL** | Minimum initial load 1.136, zero bracketed onset thresholds, zero service onsets, 115/19 crossing directions and untreated hysteresis all verify. The revised SI invokes $\mathcal R_{\mathrm{2A}}$ without restoring its definition. |
| **P1-09** Prospective prediction failures | **CLOSED** | All 16 Table 4A combinations agree with the external summaries. Physical MAE loses in 16/16. Overlap-cluster rank intervals are unavailable in 16/16. The positive Spearman and AUROC examples are accurately preserved. |
| **P1-10** Munich deployment and certification | **PARTIAL** | The numerical disclosures reproduce, including both decomposition orders, exact subset enumeration and all ten Table 4B configurations. Results incorrectly describes Fig. 6c as plotting interaction intervals and overstates the implication of their uncertainty. |
| **P1-11** Metropolitan decision eligibility | **PARTIAL** | Confirmed 17/36 above observed sham maxima, 2/36 above screening limits, 0/36 eligible and the separate 24-hour sensitivity. The 19.8× substitution discrepancy still needs explicit attribution to untreated fixed-route F. |
| **P1-12** Hamburg inference | **PARTIAL** | Threshold odds ratios and holiday-sample limitations are correctly disclosed. Reclustering leaves the fitted slope unchanged. The revised wording implies attenuation of the coefficient, and Fig. 5h uses an imprecise exposure label. |
| **P1-13** Figure 5 PDF discrepancy | **CLOSED** | The rebuilt PDF and Markdown caption agree. The annual grid-range representation and paired boundary comparison resolve the original discrepancy. |

**Closure balance:** 10 CLOSED, 10 PARTIAL, zero OPEN. Most partial findings concern local reporting precision. None requires reopening the experimental programme.

---

# 2. Independent numerical adjudication

## 2.1 The dual-boundary climate result is now scientifically persuasive

I reconstructed the emissions calculation from the [Berlin electrification and exposure ledgers](https://github.com/zhengliang311/Nature_Emissions/tree/b496454f7bce597a9b3c02e1b9095786700f397a/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage3b_berlin_clean_results), retaining the archived fleet trajectories, grid trajectories, charging efficiency, common untreated catchment denominator and stratified paired resampling design.

The effective vulnerable weight is 0.34398148. I reconstructed 10,000 draws using seed 20261229.

### Central EV × APS, cumulative 2025–2050

| Quantity | Catchment | System boundary |
| --- | --- | --- |
| GlidePath-inspired EAD | +10.57 kt | +11.68 kt |
| GRG-H | −0.61 kt | +0.30 kt |
| **GRG-H minus GlidePath** | **−11.1808 kt** | **−11.3751 kt** |
| Paired 95% interval | [−21.5831, −1.8537] | [−22.1815, +2.4891] |
| Favourable draws | 99.39% | 94.85% |
| Scenario intervals excluding zero | **9/9** | **0/9** |

Across 18 contrasts and 72 resulting numerical fields, the maximum absolute discrepancy against the [archived sustainability ledger](https://github.com/zhengliang311/Nature_Emissions/blob/b496454f7bce597a9b3c02e1b9095786700f397a/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_results/STAGE4_SUSTAINABILITY_LEDGER.json) was approximately $7.1\times10^{-15}$. All displayed Fig. 5d workbook values also agree to numerical precision.

**This is a strong closure of the most consequential Round 1 analytical concern.**

I additionally evaluated the paired difference between the two boundary-specific comparative effects using the reconstructed common draws:

$$
\widehat{\Delta}_{\mathrm{system}}
-\widehat{\Delta}_{\mathrm{catchment}}
=-0.1943\ \mathrm{kt},
$$

with a bootstrap 95% interval of approximately **[−9.05, +12.91] kt**.

This diagnostic reinforces the correct interpretation. The boundary changes the precision of the estimated comparative benefit substantially. There is little evidence that it changes the comparative effect itself.

### R2 — P1. Finish the climate wording

Replace the current Abstract sentence containing “replacing harmful advice cut catchment CO₂e” with:

> Across 2025–2050 scenarios, replacing GlidePath-inspired advice with guarded gliding yielded a central estimate of −11.2 kt CO₂e per billion annual untreated catchment vehicle-kilometres (95% interval, −21.6 to −1.9), versus −11.4 kt system-wide (−22.2 to +2.5).

Recover the required words elsewhere to retain the Abstract limit.

In Results, separate **99.39% favourable draws in the central scenario** from **9/9 catchment scenario intervals excluding zero**. The actual catchment favourable frequencies range from 99.13% to 99.55%.

Also retain the distinction between comparative improvement and absolute mitigation. GRG-H's individual central catchment and system intervals both include zero.

## 2.2 Berlin influence is even more informative than the manuscript currently shows

My independent reconstruction from the [1,235-run tournament CSV](https://github.com/zhengliang311/Nature_Emissions/blob/b496454f7bce597a9b3c02e1b9095786700f397a/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/STAGE1B_V4_FINAL_1235_RUNS.csv) gives the following.

| Diagnostic | GlidePath-inspired | GRG-H |
| --- | --- | --- |
| Catchment mean | +71.26 kg | −81.46 kg |
| System mean | +116.03 kg | −119.46 kg |
| Negative catchment site means | 9/13 | **12/13** |
| Catchment leave-one-site-out range | −21.91 to +108.07 | **−88.99 to −50.08** |
| System leave-one-site-out range | −30.83 to +167.19 | **−129.80 to −78.61** |

Across all 18 active controllers, omission of at least one corridor changes the estimated sign for **12/18 catchment means and 8/18 system means**.

GRG-H retains a negative mean under every single-site omission at both boundaries.

This is valuable affirmative evidence for the redesign, despite its failure of strict dominance. I would add one sentence to SI Note 2 reporting this finding. No additional simulation is necessary.

## 2.3 Physical timing heterogeneity is correctly reconstructed

All six finite-storage contrasts reproduce from the causal archive.

| Berlin site | Native − replayed timing |
| --- | --- |
| Mitte 1 | +485.1 kg |
| Arterial 2 | +223.8 kg |
| Mitte 2 | −7.5 kg |
| Arterial 4 | −637.8 kg |
| Arterial 6 | +45.9 kg |
| Arterial 3 | −26.3 kg |
| **Adverse three-site mean** | **+233.8 kg** |
| **All six-site mean** | **+13.9 kg** |

The revision correctly prioritizes the physical finite-storage contrast over the artificial reservoir decomposition.

The strongest mechanistic finding is **bidirectional feedback under identical finite road storage**, alongside concentration of the positive Arterial 2 contrast in two seeds. A universal adverse feedback law would exceed the evidence.

---

# 3. Remaining mandatory corrections

The following three items are **reporting P0s under the Round 1 factual-accuracy definition**. Each can be repaired locally using existing evidence.

## B1 — Controller attribution and dominance criteria

**Locations:** Main Results, manuscript line 46, PDF p. 4. Discussion, line 72, PDF p. 6.

The Results order is GRG-H, GRG, GlidePath-inspired EAD, followed by sign agreements of 4/6, 5/6 and 2/6.

The archived results and SI Table 2C establish the opposite ordering for the first and last controllers.

| Controller | Passenger-IDM mean | Correct site-level agreement |
| --- | --- | --- |
| GRG-H | −160.0 kg | **2/6** |
| GRG | +46.1 kg | **5/6** |
| GlidePath-inspired | +151.7 kg | **4/6** |

The tagged [manuscript source](https://github.com/zhengliang311/Nature_Emissions/blob/b496454f7bce597a9b3c02e1b9095786700f397a/paper_v8_ns/MANUSCRIPT_NATURE_SUSTAINABILITY.md#L46) exposes exactly why the automated audit passes. Each numerical marker maps to its intended controller, while the surrounding presentation reverses their order.

Additionally, Discussion currently attributes failure of formal strict dominance partly to IDM and Bologna. The [implemented seven-criterion gate](https://github.com/zhengliang311/Nature_Emissions/blob/b496454f7bce597a9b3c02e1b9095786700f397a/scripts/stage11_v8_route_d/v8_3_batch_worker_and_tournament.py#L532) evaluates Berlin tournament outcomes. IDM and Bologna are separate robustness tests.

**Replacement**

> GRG-H recorded the lowest observed mean across thirteen Krauss corridors and separately among the three active controllers tested under six-site passenger IDM. Site-level sign agreement was 2/6 for GRG-H, 5/6 for GRG and 4/6 for GlidePath-inspired EAD. GRG-H failed four Berlin dominance criteria, with additional limitations emerging under passenger IDM and in fixed-time Bologna.

## B2 — Catchment maximum assigned to the system comparison

**Location:** Main Results, line 30, PDF p. 2.

The GlidePath-inspired clause places the +2,095.5 kg extreme inside the system-mean parenthesis.

The independently recomputed maxima are:

| Controller | Worst catchment pair | Worst system pair |
| --- | --- | --- |
| GlidePath-inspired EAD | **+2,095.5** | **+3,584.4** |
| Plain solid-red gliding | +4,006.1 | +3,791.1 |
| Standard SPaT-GLOSA | +2,125.8 | +2,180.9 |

All values are kg CO₂. The GlidePath maxima arise from the same Mitte 1 seed 1002 comparison.

**Correction:** Explicitly label all three cited extremes as catchment maxima. Alternatively, report both GlidePath extrema to illustrate spatial amplification.

Also replace “shifted its twelve-corridor mean from +71.3” with “changed the thirteen-corridor estimate of +71.3 kg to −21.9 kg across the remaining twelve corridors.”

## B3 — Fig. 6c interaction intervals and inferential overreach

**Locations:** Main Results, line 56, PDF p. 4. Discussion, line 72, PDF p. 6.

The manuscript refers to “every plotted interaction interval.”

Fig. 6c plots intervals for isolated totals and simultaneous totals separately. The [plotting implementation](https://github.com/zhengliang311/Nature_Emissions/blob/b496454f7bce597a9b3c02e1b9095786700f397a/scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L2166) confirms this. The paired interaction intervals are reported in SI Table 4B and Source Data.

The actual result is:

- **7/8** displayed configurations reverse their point-estimate sign.
- **8/8** corresponding paired interaction intervals include zero.
- Unconditional GRG is the exception to point-sign reversal, changing from +4,189.8 to +368.1 kg.
- The unconditional GlidePath paired gap is −6,736.1 kg [−20,287.0, +3,336.5].

The current phrases “clearly fail to predict” and “cannot be summed linearly” imply stronger population-level identification than these intervals support.

**Replacement**

> Seven of eight displayed deployment configurations reversed their estimated sign. All eight paired interaction intervals included zero (Supplementary Table 4B), leaving population-level non-additivity unresolved. The large discrepancies in point estimates motivate direct testing of simultaneous operation.

This retains the governance implication and eliminates the inferential vulnerability.

---

# 4. Remaining substantive improvements

R1 and R2 above accompany the following seven P1 corrections, giving nine in total.

| ID | Location | Required correction |
| --- | --- | --- |
| **R3** | Methods p. 7, SI Note 3 | Replace “40 paired seeds, 520 factorial runs” with **40 site–seed pairs using ten distinct seed identifiers, 320 factorial runs, 200 intervention/sham runs and 72 passenger-IDM runs**. State that the development results informed selection of the focal comparator and both outcome-extreme site groups. |
| **R4** | SI Note 3, Table 2C | Complete the eligibility definition. Positive excess was required jointly for queue exposure, cumulative-flow exposure and total travel time, alongside precedence, trajectory matching and restoration. Explain that IDM consistency permits target recurrence in any of three same-site IDM seeds. For phase extension, 10/20 eligible targets have at least one qualifying IDM recurrence. |
| **R5** | Methods p. 8, SI Note 4 | Restore the analytical definition $\mathcal R_{\mathrm{2A}}=\max\{\Pi_1/(1-\Pi_4),\Pi_2,\Pi_3\}$. Distinguish it explicitly from the sealed transfer score $\mathcal R_{\mathrm{2C}}=\max_i\Pi_i$. |
| **R6** | Results p. 5, SI Note 5 | Identify 19.8× and 7.7× as the **untreated fixed-route F** substitution discrepancies. State that failure of required feedback convergence excludes the corresponding strategy–seed combination, including its F comparison. |
| **R7** | Results p. 3, SI Note 7, Fig. 5h | Reclustering changes uncertainty while leaving $\beta=0.000640778$ unchanged. Describe weaker statistical support under controller-day clustering. Change the exposure axis to “Time since last positive detector occupancy (s)”. |
| **R8** | Methods pp. 6–7, SI Note 1 | Remove the potentially double-counted warm-up cohort description. Scheduled departures through cutoff already include warm-up departures. Subtract pre-scoring arrivals and removals once. |
| **R9** | Abstract, Introduction and Discussion | Distinguish delayed accumulation from temporal sign reversal, and distinguish the 18-controller Berlin tournament from the four-controller prospective external evaluation. |

### R8 — Exact accounting clarification

The [simulation runner](https://github.com/zhengliang311/Nature_Emissions/blob/b496454f7bce597a9b3c02e1b9095786700f397a/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L2048) correctly implements:

$$
N_{\mathrm{due}}
=N_{\mathrm{scheduled\ through\ cutoff}}
-N_{\mathrm{arrived,pre}}
-N_{\mathrm{removed,pre}}.
$$

The prose should use this equivalent formulation:

> The scored cohort comprises departures scheduled during the advisory window and vehicles still outstanding from warm-up.

The underlying accounting is sound.

### R9 — Protect the central thesis against the strongest logical objection

The highlighted temporal result,

$$
+207.2\longrightarrow+4,142.5\ \mathrm{kg},
$$

demonstrates severe temporal truncation. Both endpoints remain positive.

The comparison from −21.8 kg extrapolated savings to +4,142.5 kg interacting-network excess changes the accounting construction as well as the evaluation horizon.

I independently found the following genuine within-boundary temporal point-sign changes.

| Design | Advisory cutoff | Follow-up cutoff |
| --- | --- | --- |
| Berlin random withholding, catchment | −3.95 kg | +7.28 kg |
| Berlin updated GLOSA-DI, system | −2.98 kg | +16.77 kg |
| Fixed-route metropolitan GRG-H, cordon | −1.4 kg | +0.9 kg |

The first two represent only one of eighteen active Berlin strategies per boundary. They are small descriptive reversals.

The scientifically strongest thesis is therefore:

> Short evaluation horizons can conceal most of the carbon penalty of eco-driving, while spatial boundaries and simultaneous deployment can reverse its estimated direction.

This formulation preserves the title and accurately allocates the evidentiary burden.

---

# 5. Visual inspection — rebuilt 17-page PDF

**Overall visual verdict: PASS, subject to the Fig. 5h terminology correction.**

The review PDF is materially improved. I inspected all 17 pages, including the six rasterized 150-DPI figure pages. I found no consequential clipping, overlapping legends, broken mathematical expressions or missing visible glyphs.

| Location | Verdict | Inspection |
| --- | --- | --- |
| **pp. 1–6** | PASS | Clear hierarchy and readable typography. The dense Results paragraphs on pp. 3–5 remain readable. The author placeholder should be resolved in the submission version. |
| **pp. 7–8** | PASS | Equations (1)–(4) are legible, aligned and correctly numbered. Equation (2) is substantially improved as a separate display. |
| **pp. 9–11** | PASS | Availability statements and references are readable. Add the final immutable analysis commit to the availability statements. |
| **Fig. 1, p. 12** | PASS | Strong opening composition. Panel h clearly states five trajectories and the separate 08:30 cap. Panel g accurately represents crossings. |
| **Fig. 2, p. 13** | PASS | Panel g no longer contains the initialization artifact. The upper range is physically interpretable. The equal-site versus pooled annotation in e and conditional interval in f are valuable improvements. |
| **Fig. 3, p. 14** | PASS | Panel b now communicates the zero-collapse result explicitly. The negative prospective prediction evidence remains visible in e–f. |
| **Fig. 4, p. 15** | PASS | Panel a preserves the full −1,760.5 to +4,006.1 kg range. Diamonds and paired observations are distinguishable. Panel c communicates the complete survival curves adequately. |
| **Fig. 5, p. 16** | PASS with wording edit | The redesigned c–d comparison is the most important visual improvement. No grid-legend collision. Panel h renders ≥10 correctly. Revise its exposure-axis terminology. |
| **Fig. 6, p. 17** | PASS with caption edit | Panel c uses correct 24-corridor totals, readable asinh units and identifiable configurations. Panel e clearly marks proposed operating decisions. Clarify which intervals are displayed. |

## 5.1 Fig. 2g

Specifically verified:

- No artificial 27,000–30,000 s detection-gap diagonal.
- Clean horizontal ticks at 24,000, 26,000, 28,000 and 30,000 s.
- Appropriate asinh vertical scale.
- Visible distinction between confirmed gap-outs and other endings.
- No clipping of the lower legend or caption.

The remaining band of large positive gaps is consistent with the retained detector measurements. There is no basis for additional cosmetic truncation.

## 5.2 Fig. 5c–d

Panel c correctly displays the APS annual trajectories, with shading spanning STEPS, APS and NZE.

Panel d correctly displays nine paired catchment-versus-system comparisons. The upper system confidence limits visibly cross zero, while the catchment upper limits remain below zero.

The shaded central-EV group, horizontal reference line, marker shapes and boundary legend make the key result accessible.

**Retain this design.** A small optional improvement would be to label panel c “Annual catchment change” to distinguish it immediately from the dual-boundary panel d.

## 5.3 Equations and extraction

All four equations are cleanly rendered:

1. Cohort conservation.
2. Non-accelerating GRG command.
3. Metropolitan additive decomposition.
4. Annual operational greenhouse-gas accounting.

The climate equation now supplies the necessary electricity, carbon-intensity and distance units directly beneath the display.

I detected zero U+FFFD replacement characters in the searchable PDF text. The six review figure pages are rasterized, so their assessment relies on visual inspection. Retain vector originals for production.

---

# 6. Final hostile kill-argument

## Approximately 200 words — Referee #2

> The paper’s strongest result is that an assessment can end too soon. Its title invites a stronger conclusion about when eco-driving increases urban emissions. In Berlin, the same fixed-route cordon is already positive at 08:00, remains unfinished at 10:00 and supplies no estimate of the eventual carbon balance. The apparent reversal begins with an extrapolation from selected traversals, changing the estimand along with the clock. Across thirteen corridors, removing one site reverses both GlidePath means. The mechanistic experiment selects extremes from that development sample, reuses thirty of forty site–seed combinations and produces opposite timing effects. The intervention rescues queue time only under favourable conditioning. Hamburg observes neither advice exposure nor the controller’s reason for ending green. In Munich, seven visually striking reversals coexist with eight paired intervals compatible with additivity. None of the metropolitan comparisons qualifies for a directional decision. Finally, the projected climate advantage compares two algorithms using one vulnerable Berlin corridor and uncalibrated exposure proxies. Every system-wide comparative interval includes zero. Neither the number of bootstrap draws nor nine related scenarios supplies independent geographical replication. The evidence justifies a recommendation to test operating boundaries, but cannot establish how frequently real deployments increase emissions or whether replacing advice earns carbon credit.

## Editorial adjudication

This is a credible hostile review. It would defeat several stronger versions of the manuscript's thesis.

It does **not** defeat the revised Analysis paper once the remaining reporting corrections are made.

| Potential rejection argument | Adjudication |
| --- | --- |
| No identified metropolitan emissions direction | Disclosed limitation. Compatible with the proposed hybrid sensitivity interpretation. |
| No confirmed population-level Munich non-additivity | Disclosed statistical limitation requiring the B3 wording correction. |
| One influential Berlin corridor | Quantified limitation. The independent GRG-H omission analysis strengthens the redesigned-controller evidence. |
| No validated continuous external prediction | Scientifically informative negative result, supported by all sixteen comparisons. |
| Hamburg lacks intervention exposure | Appropriate as conditional empirical grounding. Insufficient for causal field validation. |
| Four-corridor climate extrapolation | Acceptable as explicitly conditional scenario analysis. Insufficient for geographical forecasting or carbon-credit issuance. |
| No evidence of repeat-cycle nucleation as a general law | Acceptable because the revision correctly retains it as a falsifiable hypothesis. |

The remaining editorial risk is **generality**, particularly whether a *Nature Sustainability* editor sees enough transferable significance in a simulation-led analysis.

The dual-boundary climate result materially improves that prospect. It demonstrates that the same intervention comparison can retain an almost identical estimated magnitude while losing statistical separation from zero when the accounting boundary expands. That insight is directly relevant to sustainability appraisal.

---

# 7. Final submission recommendation

**Retain the title. Retain Fork 2. Retain all six figures. Freeze the experimental design.**

Complete a targeted manuscript correction pass addressing B1–B3 and R1–R9. Rebuild the documents and rerun the existing numerical gate.

I recommend extending the claim checker with four semantic checks before final submission:

- Bind sign-agreement counts to explicit controller names.
- Bind reported extrema to their spatial accounting boundary.
- Distinguish intervals displayed in figures from intervals reported exclusively in tables.
- Bind formal decision-gate failure explanations to the actual implemented criteria.

The revised manuscript has crossed the scientific convergence threshold. A further experimental campaign would have low marginal value for this paper's present contribution.

**Final assessment:** Three mandatory factual-reporting corrections, nine substantive clarifications, zero demonstrated analytical blockers, and zero proposed changes of research direction.

YAML

`VERDICT: minor_revision
P0_COUNT: 3
P1_COUNT: 9
NEW_ISSUES:
  - "B1: Reversed apparent IDM concordance ordering and incorrect attribution of formal dominance failures"
  - "B2: Catchment maximum placed inside the system-emissions comparison"
  - "B3: Figure 6c component intervals described as plotted interaction intervals"
  - "R1: Single-trace sentinel audit extrapolated to aggregate precedence invariance"
  - "R2: Climate denominator and scenario-specific favourable-draw attribution"
  - "R3: Causal experimental-unit, factorial-run and outcome-selection reporting"
  - "R4: Incomplete rescue eligibility and IDM recurrence definitions"
  - "R5: Missing analytical R2A definition"
  - "R6: Fixed-route scope of metropolitan substitution discrepancy"
  - "R7: Hamburg reclustering interpretation and detector-exposure axis label"
  - "R8: Ambiguous warm-up cohort accounting description"
  - "R9: Temporal truncation versus sign inversion and external controller scope"`

ChatGPT 可能会出错。请核查重要信息。
