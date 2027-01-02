PAPER1_V8_MANUSCRIPT_TEXTONLY.md文档PAPER1_V8_SI_TEXTONLY.md文档MANUSCRIPT_REVIEW_150DPI.pdfPDF

[Repository Context: Repo: [https://github.com/zhengliang311/Nature_Emissions](https://github.com/zhengliang311/Nature_Emissions) | branch: main | commit: d1e06b86bee41a4a9d5ea0032790bf662543b18e | verified: https://github.com/zhengliang311/Nature_Emissions/commit/d1e06b86bee41a4a9d5ea0032790bf662543b18e]

You are conducting a Tier-S Nature Sustainability soundness, claims-vs-evidence, and hostile Kill-Argument gate (Mode B3) on the completed Paper 1 V8 Analysis package ("When eco-driving increases urban carbon emissions"), synced on GitHub main (commit d1e06b86bee41a4a9d5ea0032790bf662543b18e). Attached are the clean Main Manuscript text, the complete Supplementary Information (Notes 1–7 + Tables 1–9), and the 150-DPI rendered manuscript PDF (19 pages, including all six regenerated Figures 1–6). Please respond in English.

Execute THREE focused assessments:

1. THE 200-WORD HOSTILE KILL-ARGUMENT:
Write the single strongest ~200-word rejection paragraph that a tough Nature Sustainability Area Editor or Referee #2 would write to kill this submission. Target the most vulnerable load-bearing points: any subtle mismatch between headline claims and empirical/simulation evidence, overclaiming from non-significant/wide-CI results (e.g., Munich simultaneous non-additivity CI crossing zero, Hamburg sensitivity attenuation, GRG-H adverse-site IDM shift, 4-corridor Berlin extrapolation to 2025–2050), figure-versus-text discrepancies, or framing weaknesses relative to Nature Sustainability standards.

2. LOAD-BEARING SOUNDNESS, FIGURE VISUAL & CLAIMS-VS-EVIDENCE AUDIT:
Audit the Main Manuscript, SI, and rendered 19-page PDF (including regenerated Fig. 1h and Fig. 6c 24-corridor totals):
- Verify whether every headline claim in the Title, Abstract, Results, Discussion, and Figure Legends is strictly supported by the archived ledgers and negative-result disclosures (zero silent inflation, zero omitted caveats, zero figure-vs-text mismatch).
- Inspect rendered PDF readability, equation legibility, and visual clarity of Figures 1–6.
- Classify every concrete defect strictly into: P0 (Submission Blocker: factually wrong, contradicted by archived data/code, or scientifically fatal), P1 (Substantive Improvement: strengthens analytical rigor, framing clarity, or visual fidelity materially), or P2 (Minor Polish: small wording, formatting, or typographic cleanup).

3. STRUCTURED CONVERGENCE BLOCK:
Conclude with this exact YAML block:
```yaml
P0: <integer>
P1: <integer>
P2: <integer>
new_direction_proposed: <true|false>
disagreement_status: <none|minor|substantive>
goal_achieved: <true|false>
verdict: <ready_to_submit|minor_revision|major_revision|reject>
```

# Tier-S B3 editorial and scientific soundness audit

**Manuscript:** *When eco-driving increases urban carbon emissions*
**Target:** *Nature Sustainability* — Analysis
**Audited revision:** [d1e06b86](https://github.com/zhengliang311/Nature_Emissions/commit/d1e06b86bee41a4a9d5ea0032790bf662543b18e)

**Editorial verdict — Major revision. Submission clearance withheld.**

The central scientific contribution survives independent scrutiny. The strongest evidence establishes that the evaluation boundary can change the apparent carbon consequences of eco-driving. The manuscript becomes vulnerable when it converts that finding into general conclusions about controller performance, causal mechanisms and long-term climate mitigation.

I examined the main manuscript, complete SI, all nineteen pages of the rendered PDF, all six Source Data workbooks, the archived experimental ledgers and the relevant implementation modules. The attachments match the pinned repository versions.

I independently reconstructed several principal estimates and performed additional sensitivity calculations using the archived observations. I did not rerun the underlying SUMO, MATSim or HPC experiments.

---

# 1. The hostile kill-argument

> This manuscript presents an impressive simulation infrastructure but does not establish its central sustainability claims at the level implied by the title and abstract. The headline 95% delayed carbon penalty derives from three seeds in one selected Berlin cordon, none of which completes clearance, with one experiencing a collision-triggered teleport. Across thirteen corridors, the principal comparator's positive mean reverses when a single influential corridor is omitted. The purported causal mechanism is similarly fragile: the reported signal-timing sign reversal is driven by two of ten seeds, and the 37.5% rescue estimate conditions on successful intervention restoration while unrestricted rescue is negative. Neither the proposed analytical boundary nor prospective continuous prediction succeeds. Munich's spectacular deployment reversal has a confidence interval spanning zero, and metropolitan coupling fails its own directional eligibility criteria. Nevertheless, the authors extrapolate four Berlin catchments, including one vulnerable site, into a 26-year climate benefit using heterogeneous exposure proxies. Repeating their calculation with archived system-wide emissions removes statistical separation from zero across all nine scenarios. The proposed certification framework therefore exceeds the demonstrated predictive and intervention evidence. These results could support an important methodological warning about carbon accounting, but the present manuscript has yet to establish a sufficiently general, empirically grounded mitigation conclusion for *Nature Sustainability*.

**Assessment:** This is a credible rejection argument. Its most dangerous component is the climate-accounting boundary sensitivity, which I independently quantified below.

---

# 2. Load-bearing soundness and claims-versus-evidence audit

## 2.1 Overall evidence matrix

| Scientific claim | Independent finding | Assessment |
| --- | --- | --- |
| Eco-driving can increase urban emissions | Demonstrated in interacting simulated networks under identifiable conditions | **Supported within simulation scope** |
| 95.0% of excess accumulates after advice ends | Correct for the three-seed fixed-route Berlin-Mitte experiment through 10:00 | **Correct, scope overextended** |
| Multiple conventional controllers increase emissions | Positive Berlin sample means reproduce, with pronounced site dependence and wide intervals | **Descriptive evidence** |
| Signal feedback can reverse the carbon sign | Reproduced at the selected adverse site, driven by two extreme realizations | **Fragile mechanism evidence** |
| First-cycle extension rescues 37.5% | Correct conditional pooled estimate | **Conditional, highly influential-site dependent** |
| Synthetic chains exhibit nonlinear crossover | Supported. No identified service-collapse boundary | **Supported with limitations** |
| GRG-H ranks first in Berlin | Correct catchment and system mean ranking | **Supported as observed ranking** |
| Continuous prospective transfer fails | All sixteen physical MAEs exceed both benchmarks | **Strong negative finding** |
| Munich controller replacement accounts for 95.6% of improvement | Correct under the specified sequential decomposition | **Path-dependent accounting** |
| Munich simultaneous deployment reverses the estimated sign | Correct point estimates. All eight plotted gap intervals include zero | **Descriptive warning** |
| Metropolitan carbon direction remains unresolved | Correct. Zero comparisons qualify for directional inference | **Supported** |
| FASTSim confirms ten sign comparisons | Correct across two synthetic cycles and five related metrics | **Limited structural corroboration** |
| GRG-H saves 11.2 kt relative to GlidePath | Reproduced for the catchment-based scenario calculation | **Materially sensitive to spatial accounting** |

The repository's automated [192-claim audit](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/paper_v8_ns/MANUSCRIPT_CLAIM_AUDIT.json) passes. That check is useful for numerical transcription. It does not establish that the surrounding scientific interpretation, comparator identity, population denominator or causal language is correct.

## 2.2 P0 — Submission blockers

I identify **seven concrete blockers**. These are primarily correctable reporting and evidence-provenance defects. I found no demonstrated need to discard the experimental programme.

### P0-01. The qualification chronology is factually incorrect

**Locations:** Main Methods, line 98, PDF pp. 8–9. SI Note 2, line 57.

The manuscript claims that all nineteen arms passed 684 checks before any city-scale experiment.

The [archived chronology](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/workflow/ROADMAP.md#L63-L67) establishes the following sequence.

1. The original eighteen-arm suite passed 648 qualification checks.
2. A 195-run Berlin development experiment revealed residual GRG failures.
3. GRG-H was introduced following that investigation.
4. The expanded suite passed 684 checks before the definitive tournament.

The distinction matters because GRG-H was informed by the same Berlin development environment subsequently used to rank it.

**Required replacement**

> Following a 195-run Berlin development experiment, we introduced GRG-H and qualified the final nineteen-arm benchmark across 684 deterministic test cases before conducting the definitive tournament.

Preserve the distinction between development-informed controller design and prospectively frozen external evaluation.

### P0-02. Stage 2C treatment chronology double-counts baseline experiments

**Locations:** Main Results, line 52. Methods, line 110. SI Note 4, lines 141–143.

The wording places 730 Munich and 415 Bologna experiments after the respective untreated characterization runs. Those totals already include the pre-lock baselines.

I reconstructed the design from the [prospective manifest generator](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py#L728-L776) and locked masks.

| City | Pre-lock baseline | Isolated treatment | Simultaneous treatment | Additional matched controls | Total |
| --- | --- | --- | --- | --- | --- |
| Munich | 120 | 480 | 80 | 50 | 730 |
| Bologna | 60 | 240 | 80 | 35 | 415 |
| **Total** | **180** | **720** | **160** | **85** | **1,145** |

There were **965 additional experiments after sealing**, including 880 active treatments.

Importantly, I confirmed that both locked prediction files and the prospective evaluator are unchanged between [the original seal](https://github.com/zhengliang311/Nature_Emissions/commit/4964d7b57813a62d178ab8ad3c1736ec80adab71) and the current revision. The integrity of the prospective evaluation survives this correction.

### P0-03. The Discussion claims an unperformed thirteen-site IDM replication

**Location:** Main Discussion, line 74, PDF p. 7.

The manuscript claims that redesign lowered both six-site and thirteen-site Berlin means across both car-following models.

The [causal experiment implementation](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/scripts/stage11_v8_route_d/v8_4_stage1c_causal_factorial.py#L426-L459) and Supplementary Table 2 establish that IDM sensitivity covered six sites, three seeds and four arms, with passenger vehicle types changed to IDM.

**Required replacement**

> GRG-H achieved the lowest observed mean across thirteen Berlin catchments under Krauss dynamics and retained the lowest aggregate mean among the three active controllers evaluated in the six-site passenger-IDM sensitivity experiment.

Immediately retain the adverse-site reversal from −201.2 to +2.6 kg and the **2/6** site-level sign agreement.

### P0-04. Metropolitan collision counts are assigned to the wrong subset

**Locations:** Main Results, line 60, PDF p. 6. SI Note 5, line 155.

The manuscript places five scored collision-triggered teleport records inside the fourteen scaled-baseline clearance failures.

Independent filtering of [STAGE3A_CORDON_MATSIM_SUMMARY.json](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage3a_results/STAGE3A_CORDON_MATSIM_SUMMARY.json) gives:

| Matched baseline comparisons | Number | Scored teleport records | Warm-up teleport records |
| --- | --- | --- | --- |
| All required R/A comparisons | 24 | 5 | 3 |
| With scaled-baseline clearance failure | 14 | **1** | **2** |
| Remaining comparisons | 10 | 4 | 1 |

Additionally, GRG-H's three rerouting comparisons cleared, but only two converged strictly and only one both converged and remained safety-clean on both sides.

Correct the counts and report these distinctions in Supplementary Table 5. These are records aggregated over coupling passes, so avoid treating them as independent physical crashes.

### P0-05. SI Note 7 describes a quantity that Fig. 1g does not plot

**Location:** SI line 193, PDF Fig. 1g, p. 14.

The SI states that 92 eligible discharge headways are plotted.

The [figure generator](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L1282-L1319) and workbook establish that the panel plots:

- 124 crossings.
- 248 position–time bracket points.
- No simulated comparison trajectories.
- No headway distribution.

The workbook contains the 92 eligible headway records as metadata.

Correct the SI. Preferably replace the bracket visualization with an observed-versus-simulated discharge-headway comparison if making a quantitative kinematic validation claim.

### P0-06. The intervention description misstates what was physically implemented

**Locations:** Main Methods, line 104. SI Note 3, line 125.

The manuscript repeatedly describes restoring a single lost discharge slot. The implementation detects a persistent deficit of at least two slots and attempts recovery by issuing allowed-speed commands to movement vehicles during green.

The phase-extension eligibility criterion also requires an extension closer to the untreated duration. Exact duration restoration is unnecessary.

Evidence appears in the [event localization code](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/scripts/stage11_v8_route_d/v8_4_stage1c_causal_factorial.py#L319-L395), [intervention implementation](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1216-L1240) and [restoration checks](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/scripts/stage11_v8_route_d/v8_4_stage1c_causal_factorial.py#L629-L675).

Use **attempted movement-level discharge recovery** and **extension toward untreated phase duration**. Disclose that only one pair satisfied the slot-recovery eligibility gate.

### P0-07. Fig. 2g presents initialization values as physical detector gaps

**Location:** PDF p. 15, Fig. 2g.

This is a previously unreported forensic finding.

The conspicuous upper diagonal near 27,000–30,000 s is explained by the following exact relationship in the workbook:

$$
t_{\mathrm{gap}}=t_{\mathrm{phase\ end}}+3,600\ \mathrm{s}.
$$

I identified **217 of 3,830 detector rows** satisfying this identity, including 34 rows classified under confirmed gap-out endings.

SUMO 1.25.0 initializes myLastLeaveTime to −3,600 s and subsequently returns simulation time minus that value for an unoccupied detector. See the [initialization](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/output/MSInductLoop.cpp#L74) and [accessor](https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/output/MSInductLoop.cpp#L274-L283).

These are detectors without an observed previous departure. Their numerical values cannot be interpreted as measured inter-vehicle gaps.

**Required correction**

- Separate never-previously-detected observations from elapsed gaps.
- Redraw Fig. 2g using physically observed durations.
- Audit the corresponding precedence labels under the corrected missing-history convention.

Reassuringly, none of the 34 affected confirmed phase endings relied exclusively on initialization-valued detectors. This finding does not automatically overturn the 371 classified endings or the temporal-precedence result.

---

## 2.3 P1 — Substantive scientific and analytical improvements

### P1-01. The climate headline is materially sensitive to the spatial boundary

**This is the most consequential scientific finding of this audit.**

The manuscript correctly calculates the reported climate result from **catchment-level** emissions. Yet its central scientific argument is that catchment accounting can conceal spatially displaced costs.

I independently reconstructed the scenario calculation using the archived [electrification table and exposure ledger](https://github.com/zhengliang311/Nature_Emissions/tree/d1e06b86bee41a4a9d5ea0032790bf662543b18e/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage3b_berlin_clean_results), preserving:

- The same four corridors and twelve site–seed combinations.
- The same untreated catchment-distance denominator.
- The same exposure weights, fleet and grid paths.
- The same 10,000 paired bootstrap draws and random seed.
- The same fixed non-passenger residual and charging assumptions.

I then substituted archived system-wide emissions and electricity contrasts for the catchment contrasts. This estimates system effects per unit of activated catchment exposure.

**Independent boundary sensitivity — central EV × APS, cumulative 2025–2050**

| Outcome, kt CO₂e | Published catchment calculation | System-boundary sensitivity |
| --- | --- | --- |
| GlidePath | +10.57 [4.67, 17.14] | +11.68 [−1.43, 23.01] |
| GRG-H | −0.61 [−6.35, 5.20] | +0.30 [−8.08, 6.82] |
| GRG-H minus GlidePath | **−11.18 [−21.58, −1.85]** | **−11.38 [−22.18, +2.49]** |
| Favorable paired draws | 99.39% | 94.85% |
| Scenario intervals excluding zero | **9/9** | **0/9** |

The system-boundary contrast remains favorable in all nine point estimates, ranging from approximately −15.90 to −8.29 kt. Every corresponding two-sided interval includes zero.

This calculation is an independent sensitivity analysis, outside the archived primary results. It preserves the original exposure denominator intentionally and does not estimate total metropolitan emissions.

**Editorial consequence:** The comparative point estimate is remarkably stable. Its statistical precision is not. That is an excellent scientific result for this particular paper.

Put both boundaries in Supplementary Table 7 and display them in Fig. 5. Remove the unconditional climate-saving statement from the abstract.

### P1-02. The climate scenario assumptions require explicit interpretation

**Locations:** Main lines 62, 74, 128–134. SI Note 7.

The climate calculation uses three stable corridors and **one vulnerable corridor**, berlin_sat_c05.

Consequently, bootstrap resampling cannot estimate between-corridor heterogeneity in the vulnerable regime. The 10,000 draws do not create additional geographical replication.

Three further qualifications are essential.

- The 34.4% exposure weight combines heterogeneous pressure proxies. It is an assumed scenario weight, with no demonstrated calibration to the probability of entering the simulated vulnerable regime.
- The central and rapid trajectories approximate passenger BEV penetration using overall and corporate zero-emission vehicle stock projections, respectively. The European Commission distinguishes these two populations explicitly. [eur-lex.europa.eu](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=celex%3A52025SC1060&utm_source=chatgpt.com)
- The GRG-H stable ICE estimate of −0.0121 g/km combines a **positive passenger contribution of +0.1356 g/km** and a negative non-passenger contribution of −0.1477 g/km.

The last result materially changes the physical interpretation of guarded eco-driving.

Retain the 37.3% break-even identification rate and the conditional nature of the 45.3% median. State that the paired intervals condition on the selected corridors, fixed proxy weights and assumed pathways.

### P1-03. Distinguish the implemented comparator from the original GlidePath prototype

The original GlidePath publication specifies piecewise trigonometric-linear velocity profiles covering approach and departure, including jerk-constrained profile construction. [escholarship.org](https://escholarship.org/content/qt1513m3tz/qt1513m3tz.pdf?utm_source=chatgpt.com#page=2)

The repository's [implemented reference law](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/scripts/stage10_v7_rebirth/v7_1_controllers_and_isolated_gate.py#L449-L480) applies receding speed targets, bounded deceleration heuristics and a fixed acceleration increment. The V8 dispatcher inherits that implementation.

Use **GlidePath-inspired EAD implementation** throughout the article and figures unless algorithmic equivalence to the published prototype is demonstrated.

Provide a short SI table documenting the correspondence and deviations for all four literature families. This protects the paper against the argument that a deliberately weak comparator drives the principal result.

### P1-04. Restrict the 95% headline to its actual estimand

The reported arithmetic is correct:

$$
\frac{4,142.5-207.2}{4,142.5}=95.0\%.
$$

However, the three treatment cohorts retain 251, 735 and 1,181 unfinished vehicles at 10:00.

The final fifteen-minute interval alone contributes approximately +503.6 kg on average. Accumulation is still substantial at the cap.

The wider thirteen-corridor tournament produces a different result.

| GlidePath accounting boundary | Advisory-hour mean | Capped follow-up mean | Fraction accumulated afterwards |
| --- | --- | --- | --- |
| Berlin-Mitte cordon | +207.2 kg | +4,142.5 kg | 95.0% |
| Thirteen-corridor catchment | +29.5 kg | +71.3 kg | 58.5% |
| Thirteen-corridor system | +40.2 kg | +116.0 kg | 65.3% |

These are different designs and follow-up horizons. Presenting them together strengthens the delayed-emissions argument while defining its scope.

Replace “through clearance” with **“through the 10:00 follow-up cap”** wherever cohort completion was not achieved.

### P1-05. Berlin controller means are tail-sensitive and outcome-selected

The manuscript's wording “systematically increase” is too strong. All four highlighted positive catchment means have intervals crossing zero.

Independent recomputation from the [1,235-run ledger](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/STAGE1B_V4_FINAL_1235_RUNS.csv) yields:

| GlidePath effect | All thirteen corridors | Excluding Mitte c01 diagnostically |
| --- | --- | --- |
| Catchment mean | +71.26 kg | **−21.91 kg** |
| System mean | +116.03 kg | **−30.83 kg** |

GlidePath actually reduces the catchment mean in nine of thirteen corridors.

Preserve every corridor in the primary estimator. Add leave-one-corridor-out influence estimates for all eighteen controllers.

For GRG-H, report the excellent observed ranking alongside its four failed criteria. Explicitly distinguish failed mean or median confidence-interval comparisons. Against GlidePath, the mean interval excludes zero while the median interval does not.

Also describe the symmetric residual-demand adjustment as a **stress scenario**. Its implemented formula is

$$
\Delta E_{\mathrm{stress}}
=\Delta E_{\mathrm{catch}}
+(U_T+U_B)\frac{E_{B,\mathrm{sys}}}{N_{B,\mathrm{arr}}}.
$$

This is an assumed emissions price for unfinished demand. It does not mathematically bound future gridlock emissions. See the [implementation](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/scripts/stage11_v8_route_d/v8_3_batch_worker_and_tournament.py#L480-L501).

### P1-06. The signal-feedback reversal is concentrated in two seeds

The +123.0 versus −100.8 kg contrast reproduces correctly.

For each seed, I calculated

$$
D_s=\Delta E_{\mathrm{native,finite},s}
-\Delta E_{\mathrm{replay,finite},s}.
$$

At berlin_sat_c02, the resulting distribution has:

| Statistic | Result |
| --- | --- |
| Mean | +223.79 kg |
| Median | −16.97 kg |
| Positive contrasts | 2/10 |
| Seed 1002 | +1,186.94 kg |
| Seed 1009 | +1,204.02 kg |
| Exploratory paired-seed bootstrap 95% interval | Approximately [−21.6, +586.5] kg |

This is compelling evidence of a possible high-amplitude feedback mechanism. It provides limited evidence about its frequency or average direction.

The [selection procedure](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/scripts/stage11_v8_route_d/v8_4_stage1c_causal_factorial.py#L113-L143) also chooses the most adverse original comparator and extreme positive and negative sites using earlier Berlin results. Thirty of forty site–seed combinations reuse development seeds.

Disclose outcome selection explicitly. Replace “demonstrating that actuated signal feedback alone reverses the carbon sign” with a statement about the selected site's sample-mean reversal.

The +466.6 kg adverse-site figure is an equal-site **mean**. Include the omitted +0.9 kg storage contribution when presenting the four-term decomposition.

### P1-07. The single-cycle rescue result changes substantially with selection and weighting

The reported 37.53% is reproducible. Its interpretation needs strengthening.

| Estimator | Queue rescue |
| --- | --- |
| Conditional pooled, 20 eligible pairs | +37.53% |
| Conditional pooled, 16 adverse-site pairs | +28.6% |
| Unrestricted pooled, all 40 pairs — independently calculated | **−26.53%** |
| Unrestricted equal-site, six sites | −89.06% |
| Conditional pooled excluding Mitte c01 diagnostically | **+70.19%** |

Mitte c01 contributes **81.28%** of the eligible excess queue-time denominator.

The manuscript currently changes both eligibility and weighting when moving from +37.5% to −89.1%. The unrestricted pooled estimate separates these effects.

Further corrections:

- Thirteen eligible pairs improved, including seven fully offsetting excess. Six worsened and one was unchanged.
- The 95% interval of 3.7–73.4% includes the 50% sufficiency threshold.
- Eligibility conditions on intervention restoration, prior trajectory matching and concordant positive outcomes.
- The IDM identity check asks whether an event recurs in any of three same-site IDM seeds.
- The strict single-cycle removal gate yields 31.5% queue rescue across nine eligible pairs. The reported 49.2% CO₂ and 58.6% queue rescue use the descriptive adverse-site estimator.

The repeat-cycle nucleation explanation is scientifically reasonable. Retain its present status as a falsifiable hypothesis.

### P1-08. Report the analytical boundary failure as explicitly as the empirical failure

The synthetic [phase summary](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage2ab_results/stage2a_only_v4/STAGE2AB_PHASE_SUMMARY.json) exposes a more informative negative result.

- All 198 synthetic slices already have mean analytical load $\mathcal R\geq1$ at $d=0.70$.
- The minimum initial analytical load is 1.136.
- Zero analytical onset thresholds are bracketed.
- Zero simulated service-collapse onsets occur.
- The 134 carbon crossings include 115 negative-to-positive and 19 positive-to-negative crossings.

Moreover, untreated ramps alone produce +76.87 queued vehicles and +12.66 kg CO₂ of hysteresis, both with $p=0.0078125$.

The pooled +91.95 vehicles and +13.39 kg demonstrate network path dependence. Their attribution specifically to eco-driving requires the paired difference against untreated ramps.

Retain the conservative nonlinear-crossover classification. Explicitly disclose failure of the analytical onset model.

### P1-09. Prospective prediction failure and ranking non-identification must be separated

All sixteen physical-regression MAEs genuinely exceed both zero and scalar benchmarks. This is a strong negative result.

However, each external city contains a single connected catchment-overlap cluster. The [evaluation code](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py#L928-L953) consequently returns unavailable overlap-cluster rank intervals.

Therefore:

- The MAE criterion failed empirically in 16/16 combinations.
- The overlap-adjusted ranking criterion was unevaluable in 16/16.
- Positive point correlations exist, including Munich GRG-H system Spearman $+0.502$.
- Bologna plain-red collapse AUROC reaches 0.869.

Expand Supplementary Table 4A to all sixteen combinations and explain the five-input ridge model, consisting of four dimensionless observables plus their maximum. Define the scalar benchmark and the separate collapse classifier.

Avoid describing every aspect of prediction as uniformly unsuccessful.

### P1-10. Munich is evidence for deployment uncertainty, with little evidence for certification efficacy

The regenerated Fig. 6c uses the correct totals. The use of those totals requires further qualification.

| Munich GlidePath quantity | Estimate | Five-seed 95% interval |
| --- | --- | --- |
| Sum of isolated system effects | +6,615.2 kg | **[−3,665.3, +20,308.8]** |
| Simultaneous system effect | −120.8 kg | [−328.8, +11.8] |
| Signed interaction gap | −6,736.1 kg | [−20,287.0, +3,336.5] |

The isolated-total interval is missing from the principal textual comparison. All eight plotted signed-gap intervals cross zero.

Additional findings from the [Munich site ledger](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage2c_results/STAGE2C_MUNICH_TABLE.csv):

- Six of seven GlidePath collapse sites pass that controller's eligibility screen.
- The seven affected sites' +6,772.6 kg total sums seven **five-seed site means**, including non-collapse realizations.
- The certified GRG-H mask covers 66.5% of eligible approach VKT versus 77.9% for the random mask.
- The exact $p=0.4165$ establishes insufficient evidence of improvement over random equal-count selection. It is not an equivalence test.

The 95.6% controller-replacement share is also order-dependent. Applying the frozen GRG-H mask to GlidePath first and replacing the controller second gives **91.3%**.

Both decompositions support the same substantive conclusion. Controller replacement explains most of the observed improvement. Identify the decomposition order and avoid “purely” or “solely.”

### P1-11. Clarify metropolitan decision eligibility

The underlying metropolitan disclosures are substantially correct.

| Diagnostic | Verified result |
| --- | --- |
| Strict R/A convergence | 5/24 |
| GRG-H strict convergence | 3/6 |
| GRG-H rerouting clearance | 3/3 |
| Exceed observed sham maximum | 17/36 |
| Exceed constructed decision limit | 2/36 |
| Eligible directional comparisons | **0/36** |

The [decision logic](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L1259-L1278) excludes strategy–seed combinations with failed feedback convergence, including their associated fixed-route comparison.

State explicitly that **all 36 directional decisions were ineligible**.

Also distinguish:

- Unity change events at 07:00 and restoration at 08:00.
- A separate sham MATSim seed offset of 1,000,000.
- A 36-hour scoring horizon.
- The 19.8× substitution discrepancy measured for untreated fixed-route simulation.

The 36-hour adapted-demand decision limit of ±644.0 t is distinct from the observed maximum sham magnitude of 293.6 t.

### P1-12. Hamburg supports a conditional association, with no identified physical discontinuity

The reported Hamburg statistics reproduce correctly.

| Specification | Result |
| --- | --- |
| Movement-day linear slope | $p=0.001444$ |
| Controller-day linear slope | $p=0.0771$ |
| Delayed-report exclusion | $p=0.2542$ |
| Weekday-only restriction | $p=0.2985$ |
| Controller-day gap ≥3 s | OR 1.82 |
| Gap ≥3 s excluding delayed reports | OR 1.46 |

Two additional archived estimates deserve disclosure:

- The ≥2 s specification gives OR **1.96**.
- The 2–3 s bin already gives adjusted OR **1.49** [1.14, 1.95] relative to the shortest bin.

These results provide evidence of nonlinear association between elapsed detector occupancy and observed green endings. They do not isolate a physical discontinuity at three seconds.

The eight mornings cover 21–28 December, including the Christmas period. Avoid generalizing this sample to ordinary annual commuting conditions.

Replace “physical step response” with **“threshold-coded association”** and distinguish measured green termination from controller-internal gap-out causes.

---

## 2.4 Rendered PDF and figure audit

The regenerated PDF is visually professional. I detected no material clipping, overlapping text, missing visible mathematical symbols or unreadable display equations.

Body text is approximately 11 pt, with figure captions around 9.4 pt. The most important remaining visual issues concern what the graphics communicate.

| Figure | Visual and scientific assessment | Required action |
| --- | --- | --- |
| **1 — Cross-scale reversal** | **Strongest opening figure.** Panel a communicates delayed accumulation effectively. Panel h correctly contains five trajectories, 900 thirty-second observations and the 08:30 cap. The residual range 253–1,213 is correct. | Distinguish the 08:30 tournament and 10:00 metropolitan clocks prominently. Replace “complete-clearance” in c because 15/65 GlidePath pairs retain unfinished demand on at least one side. Panel f cannot show the claimed Munich system tail because its vertical axis is catchment CO₂. See P0-05 and P1-04. |
| **2 — Physical mechanism** | The most scientifically vulnerable graphic. Panel g is dominated by initialization values. Panel e plots equal-site percentages, whereas the prose reports pooled pair counts. | Correct P0-07. Label e as equal-site means, including 93.3% signal precedence versus pooled 38/40. Panel f should distinguish injection-versus-untreated from interventions-versus-treatment and display conditional rescue uncertainty. |
| **3 — Synthetic crossover and prediction** | Panels e–f convincingly expose prediction failure. Panel b resembles an empty plotting area. | Annotate b directly with “0 collapses observed.” Identify $\varepsilon$ as the imposed car-following time-gap change. Explain that g shows 96 GlidePath ramps with min–max shading, whereas the reported pooled test spans 384 ramps. See P1-08–09. |
| **4 — Controller tournament** | Excellent full-range preservation and honest tail visualization. Panel e suffers substantial overplotting near zero. | Retain the full-axis range. Add a near-zero inset or distinguish latency/noise conditions through marker shapes. Define the advisory-rate denominator as eligible red vehicle-steps. See P1-05. |
| **5 — Metropolitan and climate** | Attractive but excessively compressed relative to its scientific importance. The central comparative climate result is largely absent from the plotted pathways. | Address P1-01 and P1-13 below. Show the paired controller contrast and its boundary sensitivity explicitly. |
| **6 — Verification framework** | Panel c is numerically repaired and suitable for publication after clarification. The conceptual synthesis remains stronger visually than its predictive evidence. | Label blue points “All sites, isolated.” Add the missing certified-policy rows to SI Table 4B. Identify controller pairs in d. Replace “Permit” with “Verify for deployment” to avoid implying successful certification. See P1-10. |

### P1-13. Figure 5 contains a genuine PDF-versus-manuscript discrepancy

The PDF caption on p. 18 describes three grid pathways using line styles. The supplied clean Markdown and repository manuscript describe three nearly coincident grid trajectories, explicitly naming STEPS, APS and NZE.

I verified that the uploaded PDF and pinned GitHub review PDF have the same Git blob identifier. The discrepancy is present in the archived submission package itself.

The [plotting implementation](https://github.com/zhengliang311/Nature_Emissions/blob/d1e06b86bee41a4a9d5ea0032790bf662543b18e/scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L1884-L1903) draws nine nearly overlapping trajectories in panels c–d, while the visible legend identifies only EV uptake.

Regenerate the PDF from the final Markdown. Provide an explicit grid-pathway legend or show the grid range as a band around each EV pathway.

The highest-value redesign would replace one redundant trajectory panel with the paired catchment-versus-system climate contrasts.

---

## 2.5 P2 — Minor polish

| ID | Location | Correction |
| --- | --- | --- |
| P2-01 | Methods equations, PDF pp. 8–11 | Number the three principal displayed equations. Move the long GRG command expression to a separate display. Define the electricity units directly beneath the climate equation. |
| P2-02 | PDF pp. 10–11 | The visible equations are clear, but text extraction encounters five replacement glyphs around mathematical delimiters. Repair the Cambria Math Unicode mapping for accessibility and downstream text extraction. |
| P2-03 | PDF p. 1, Data/Code Availability | Resolve the author placeholder in the appropriate submission version. Pin the analysis commit and prospective prediction seal in the availability statements. |
| P2-04 | Throughout | Standardize British versus American spelling, especially “behavioural/behavioral” and “characterised/characterized.” Expand DI at first appearance and use consistent colour naming in legends. |

---

## 2.6 Recommended editorial reconstruction

### Preserve the title

**When eco-driving increases urban carbon emissions**

The conditional wording is defensible, provided that the abstract immediately establishes the simulation-based evidence and the limited scope of the external observations.

### Make evaluation-boundary dependence the central scientific contribution

The manuscript currently competes with itself through three possible contributions:

1. A physical explanation of congestion-induced carbon backfire.
2. A superior vehicle-side controller.
3. A sustainability assessment showing when conventional carbon evaluation becomes unreliable.

The third has the highest editorial ceiling. The mechanism and controller experiments provide complementary evidence for that contribution.

The newly identified climate-boundary sensitivity connects the entire article. The accounting problem survives even after controller redesign, electrification modelling and long-horizon extrapolation.

### Recommended replacement abstract conclusion

> In a fixed-route Berlin-Mitte simulation, 95.0% of the GlidePath-inspired controller's excess CO₂ recorded by 10:00 accumulated after advice ended at 08:00. Guarded red gliding achieved the lowest observed mean emissions across thirteen Berlin catchments, although adverse tails persisted and prospective prediction failed in Munich and Bologna. Simultaneous Munich deployment reversed the estimated sign obtained by summing isolated effects, with substantial uncertainty. Across illustrative 2025–2050 scenarios, controller replacement reduced estimated cumulative catchment emissions by 11.2 kt CO₂e per billion activated vehicle-kilometres annually, while corresponding system-wide estimates remained statistically uncertain. These findings identify recovery duration, spatial accounting and simultaneous deployment as essential dimensions of urban eco-driving assessment.

### Minimum closure requirements

Before submission, I would require:

1. Correction of all seven factual and implementation-description blockers.
2. Independent reproduction and incorporation of the system-boundary climate sensitivity.
3. Disclosure of Berlin site influence, causal selection and conditional rescue denominators.
4. Complete reporting of external prediction gates, including unavailable cluster-adjusted inference.
5. Regeneration of the synchronized manuscript and figures, particularly Figs. 2g and 5.

The existing archived results are sufficient for most of these revisions. I would not authorize another large simulation sweep solely to improve the headline estimates.

**Final editorial judgment:** The project remains a credible *Nature Sustainability* Analysis candidate. Its publishable contribution is the demonstration that carbon benefits can depend critically on when, where and how eco-driving is evaluated. The current manuscript still overstates the generality of the physical explanation and the precision of the climate benefit. Both problems are tractable within the existing scientific direction.

# 3. Structured convergence block

YAML

`P0: 7
P1: 13
P2: 4
new_direction_proposed: false
disagreement_status: substantive
goal_achieved: false
verdict: major_revision`

PAPER1_V8_MANUSCRIPT_TEXTONLY.mdPAPER1_V8_SI_TEXTONLY.mdMANUSCRIPT_REVIEW_150DPI.pdf

ChatGPT 可能会出错。请核查重要信息。
