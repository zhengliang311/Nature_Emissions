VERDICT: FAIL  
P0 = 5, P1 = 32, P2 = 12

**The principal numerical results reproduce, but several scientific descriptions do not match the experiments that generated them.** The most consequential discrepancies concern the prospective certification threshold, the implemented controller, the sham intervention, Hamburg sampling and the accounting comparison.

All 189 marked numerical occurrences reproduce at their displayed precision. All nine generated SI tables reproduce from the supplied builders. The independent 10,000-draw climate reconstruction reproduces the reported paired contrasts. All eight Lean theorems compile without axioms.

The verdict reflects 49 distinct findings, with repeated occurrences of the same defect grouped together.

## 1. Audit scope

The audit was strictly read-only. I used the local repository at `E:\papers\Nature_Emissions`, including the two specified evidence roots, underlying implementation scripts, archived observation caches and six figure workbooks.

The local Git HEAD inspected was `74927767cd614cee3da9b34ba6f1e0eae215c4fd`. The `paper_v8_ns` files were untracked working-tree files. The audit therefore covers their inspected contents.

I used the following abbreviations for file locations.

| Abbreviation | File |
|---|---|
| M | [MANUSCRIPT_NATURE_SUSTAINABILITY.md](E:/papers/Nature_Emissions/paper_v8_ns/MANUSCRIPT_NATURE_SUSTAINABILITY.md) |
| SI | [SUPPLEMENTARY_INFORMATION.md](E:/papers/Nature_Emissions/paper_v8_ns/SUPPLEMENTARY_INFORMATION.md) |
| C | [build_canonical_metrics.py](E:/papers/Nature_Emissions/paper_v8_ns/build_canonical_metrics.py) |
| T | [build_si_tables.py](E:/papers/Nature_Emissions/paper_v8_ns/build_si_tables.py) |
| A | [MANUSCRIPT_CLAIM_MAP.json](E:/papers/Nature_Emissions/paper_v8_ns/MANUSCRIPT_CLAIM_MAP.json) |
| F | [v8_8_stage4_sustainability_and_figures.py](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py) |
| L | [FormalV8RouteDLaws.lean](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/lean4/FormalV8RouteDLaws.lean) |
| V0–V7 | Corresponding `v8_0_*` through `v8_7_*` implementation scripts in `scripts/stage11_v8_route_d/` |

P0 denotes a material error in the reported intervention, experimental population, accounting comparison or prospective protocol. P1 denotes a substantive scientific or reproducibility discrepancy. P2 denotes a localized numerical, labeling, provenance or presentation defect.

## 2. P0 findings — 5

| ID | File:line | Manuscript claim | Exact evidence | Required fix |
|---|---|---|---|---|
| P0-01 | M:110 · SI:135 | Certification requires an upper 95% index bound below **0.85**. | Both locked prediction JSONs specify `R_star = 1.0`. V6:574–597 additionally requires support and minimum baseline seed CDR ≥0.99. At 0.85, Munich GRG-H qualifies **16/24**, versus the archived **18/24**. Nineteen of 144 city–arm–site decisions change. | Specify the actual one-sided 95% upper bound **<1.0**, support and minimum CDR requirements. Reserve 0.85 for the separate scalar sensitivity. |
| P0-02 | M:48,100 · SI:61–87 | GRG targets \(x/\max(t_{\rm red},\Delta t)\). GRG-H releases after one low-occupancy clearance cycle. The improvement is attributed to the latch. | V1:305–328 uses \(x/(t_{\rm earliest\ green}+t_{\rm startup}+n_{\rm ahead}h_{\rm sat})\), additional safety and follower checks. V1:517–554 and V2:1095–1106 implement movement-specific upstream and receiving-storage forecasts, latch activation below one spare slot or residual queue, and release after **two** consecutive qualifying cycles with ≥2 spare slots. | Replace the equations and eligibility conditions with the implemented rules. Attribute −121.9/−274.4 kg to the combined forecast-and-latch modification. |
| P0-03 | M:42,104 · SI:119,249 · T:161 | A matched sham extends an unaffected green phase. | `STAGE1C_CAUSAL_SUMMARY.json:11` identifies cell 13 as `matched_no_op`. V4:472–474 preserves the original advisory window. Cell 13 equals cell 5 across **40/40** outcomes. | Describe four targeted interventions and a matched no-op. The observed 0% sham rescue cannot establish the effect of perturbing an unaffected phase. |
| P0-04 | M:40,126,158 · SI:186,388 · T:392 | Eight **weekday** mornings produce \(p=0.0014\). | The recovered Hamburg risk observations cover 21–28 December 2026, including Saturday and Sunday. All eight dates give 588,574 risk-seconds, 12,001 events and \(p=0.0014440\). The six-weekday refit gives **439,484 risk-seconds, 9,164 events, 150 clusters, β=0.000485716, SE=0.000465556, p=0.298498**. | Relabel the primary sample as eight mornings including the weekend. Report the weekday-only result wherever weekday-specific evidence is claimed. |
| P0-05 | M:32,88 · SI:43 · C:62–63,88–89 · A:39 | Fixed-window accounting passes 1,143/1,235, while clearance-inclusive accounting passes 1,235/1,235. | `STAGE1B_V4_FINAL_1235_RUNS.csv` gives original accounting fixed **1,146**, clearance **1,147**, joint **1,143**. Corrected accounting gives **1,235 for each window and jointly**. V2:821–890 distinguishes the reconciliation procedures. | Report the two accounting procedures separately from the two observation windows. Remove the attribution of the 92-run difference to extending the horizon. |

The first and fourth findings materially affect interpretation. The certification outcome belongs to a different decision rule from the one published, and the Hamburg significance result changes under the stated weekday population.

## 3. P1 findings — 32

### Empirical evidence, accounting and mechanisms

| ID | File:line | Manuscript claim | Exact evidence | Required fix |
|---|---|---|---|---|
| P1-01 | M:40,126,150 · SI:187 | The 250 verified NGSIM crossings demonstrate absence of lane-change and blocking artefacts, with all 250 represented in Fig. 1g. | `V8_0_NGSIM_250_AUDIT_VERIFIED.csv` contains **57 lane-change, 10 blocked and 83 censored flags**. All 250 flag audits pass. Only **124** crossings are eligible, including 76 startup and 48 saturated. Fig. 1g contains 248 bracket points. | Distinguish 250 verified classifications, 124 eligible crossings and 92 eligible headways. State the plotted denominator as 124. |
| P1-02 | M:40,72,126 · SI:186 | Hamburg provides a statistically supported physical link to premature gap-out. | `hamburg_summary.json:34943–35202` records movement-day \(p=0.001444\), controller-day \(p=0.0770854\), and controller-day excluding delayed reports \(p=0.2542002\), with 480,534 retained risk-seconds. The response is observed green ending. Internal termination causes are unavailable. | Report the observed transition association, clustering sensitivity and delayed-report sensitivity. Identify the fitted fixed-intercept logistic model and its 188,544 informative observations. |
| P1-03 | M:86 · SI:25–31 | Catchment ring extends two topological hops. | V2:123–124,234–255,266–315 uses a **two-cycle propagation distance**, nominally \(2×90×4=720\) m, with an upstream signal condition and downstream receiving links. Boundary truncation occurs at 21/24 Munich and 12/12 Bologna sites. | Replace the two-hop definition with the actual directed-lane construction and disclose boundary truncation. |
| P1-04 | M:86,88 · SI:35,61 | All simulations use 0.5 s steps, 1,800 s warm-up and 07:00–08:00 scoring. | Munich locked JSON:1097–1102 uses **1 s**, 1,800 s warm-up, [25200,28800), cap 30600. Bologna:402–407 uses **1 s**, 600 s warm-up, [600,3600), cap 4800. V5:66–67,235 uses 360 s synthetic warm-up, [360,2160) or [360,8460) for ramps. | Give the actual stage-specific clocks and half-open intervention intervals. |
| P1-05 | M:30,60,88 · SI:35,147 | The fixed cohort contains vehicles departing during the advisory hour. All 251–1,181 residual vehicles are advised vehicles remaining on the network. | V2:2048–2067 includes outstanding warm-up vehicles. Fixed-route seeds begin with **1,566/1,548/1,545** running vehicles. The residual totals **251/735/1,181** include **1/11/79** vehicles awaiting insertion. | Define the scored cohort by scheduled demand less pre-window arrivals/removals. Identify residuals as unfinished demand, including waiting vehicles. |
| P1-06 | M:30 · SI:43 | Unfinished demand establishes a strict lower bound on the paired delay-driven emissions effect. | Of 1,170 Berlin treatment comparisons, **106** have unfinished demand on both sides, **74** only on the baseline side and **60** only on the treatment side. GRG-H symmetric upper sensitivity is +7.655862 kg. | Restrict the lower-bound interpretation to accumulated physical mass where justified. Report symmetric uncertainty for paired effects. |
| P1-07 | M:60,86 · SI:41,149 | Teleportation is disabled throughout. Scaled untreated baselines are non-teleporting. | Six Berlin tournament runs contain collisions and teleports. Among 24 required metropolitan arms, **five** scaled baselines have scored collision/teleport events and **three** have warm-up events. V7:954 disables waiting-time teleportation. | Identify the disabled timeout mechanism and retain the observed collision-related teleportations. |
| P1-08 | M:22,38 · SI:99 · C:130–131 | There are 603 causal and car-following experiments. | `STAGE1C_CAUSAL_SUMMARY.json:3` reports **592**. The factorial ledger contains 40×13=520 cells, with 72 IDM runs implied by the design. C adds **11** literally. No corresponding 11-run outcome ledger exists in the specified roots. | Report 592 supported runs or provide the distinct additional execution records and derive their count. |
| P1-09 | M:40,152 · SI:117 | The trace contains 371 confirmed premature endings and 2,941 other phase endings. | The compressed trace contains **4,081 phases**, 371 confirmed gap-outs with 889 detector rows. There are **2,941 other detector rows across 1,483 represented phase endings** and 3,710 non-gap-out phases overall. V4:306–315 requires paired shortening to establish prematurity. | Separate detector records, phase counts and paired premature terminations. |
| P1-10 | M:42,72,104 · SI:119 | The intervention rescues a minority of eligible queues and the five interventions occur at the first gap-out. | The conditional estimator is **7,274,383 / 19,383,777.5 = 37.5282%** of pooled excess queue-time. Thirteen of 20 eligible pairs improve, seven fully offset their excess, and ten show matching IDM evidence. V4:377–395 selects different gap and slot targets. | Define the pooled queue-time estimand, eligibility and target selection explicitly. Avoid interpreting 37.5% as a proportion of cases. |
| P1-11 | M:42,48,74 · SI:123,252–254 | IDM preserves the controller sign hierarchy across the six catchments. | The six-site averages reproduce. Site-level sign agreement is **4/6 GlidePath, 5/6 GRG and 2/6 GRG-H**. GRG-H reverses at all three adverse sites, from an adverse-site mean of −201.249841 kg under Krauss to +2.569457 kg under IDM. | Restrict sign preservation to the six-site aggregate and disclose the adverse-site reversal. |

### Synthetic experiments and prospective transfer

| ID | File:line | Manuscript claim | Exact evidence | Required fix |
|---|---|---|---|---|
| P1-12 | M:108 · SI:131,260,264 · T:191,195 | Demand begins at 0.6 in a full factorial penetration-by-headway experiment. | The 6,534-row grid starts at **0.70**, ending at 1.30 in steps of 0.06. It comprises six baseline, 144 penetration and 48 headway slices, each with 11 demand values and three seeds. | Specify \(d=0.70,0.76,\ldots,1.30\) and separate penetration and headway sweeps. |
| P1-13 | M:44 · SI:131,264–266 · T:184–197 | Carbon reversal occurs well below an established service-collapse boundary. | **0/198** synthetic slices have supported onset and **134/198** have carbon crossings. The parent 7,014-row grid additionally contains 480 Berlin records, 67 invalid pairs, 24 collision/teleport records and 148 collapse flags. All **16 Berlin slices** are unsupported because of invalid pairs. | State that reversal was observed within the tested synthetic range without an identified service-onset boundary. Disclose the excluded Berlin evidence separately. |
| P1-14 | M:44 · SI:131,268 · T:199 | Queue hysteresis separation is +91.95 vehicle-seconds. | V5:556–570,1091–1104 defines cycle-average queued vehicles. Recomputed separation is **91.953583 vehicles**, CI [75.534666,107.770908]. Multiplication by 90 s gives 8,275.82 vehicle-seconds per cycle. | Change the unit to vehicles throughout or consistently convert the estimate and both endpoints to integrated queue-time. |
| P1-15 | M:52,110 · SI:135 | Predictions were committed before any Munich or Bologna simulation. | Commit `4964d7b5` contains the archived prediction inputs from **120 Munich and 60 Bologna untreated site-seed observations**. The files match the inspected locked predictions. | State that predictions were frozen following untreated baseline characterization and before treatment evaluation. |
| P1-16 | M:108,110 · SI:135 | All four predictors are measured directly on untreated traffic. | V6:385–405,664–669 generates controller-specific shadow quantities. Munich site 1 seed 2001 has untreated load 0.09642857, GlidePath \(\Pi_1=0.11738997\), GRG-H \(\Pi_1=0.09183728\). The modified relationship holds across 720 prediction records. | Distinguish untreated measurements from controller-conditioned shadow predictions and Berlin-calibrated changes. |
| P1-17 | M:34,52,74 · SI:137,280–281 | Seven Munich collapses demonstrate exported congestion, with the negative transfer results summarized principally through GlidePath. | Seven GlidePath collapse-site means sum to +6,772.632534 kg and the other 17 sum to −157.387041 kg. The collapse rule is sustained storage occupancy ≥85% for three cycles or CDR <0.95 with backlog. Bologna GRG-H also records **20/60 collapses**, alongside GlidePath 21/60. | Describe the actual composite collapse indicator, qualify the causal interpretation and report the adverse Bologna GRG-H outcome. |
| P1-18 | M:10,58,74 · SI:137,287 | Simultaneous deployment establishes a reversal in network emissions. | The archived signed non-additivity gap is **−6,736.074414 kg**, with paired 95% CI **[−20,287.036257,+3,336.484416] kg**. The simultaneous treatment CI also crosses zero. | Present a reversal of point estimates and report the gap interval. Preserve uncertainty in its direction. |
| P1-19 | M:58,160 · F:1979–2009 | Fig. 6c illustrates the isolated-sum versus simultaneous-total comparison. | The source plot places the isolated equal-site mean **+275.635229 kg** on the same ordinate as the simultaneous total **−120.828921 kg**. The comparable isolated sum is **+6,615.245493 kg**. | Plot the isolated sum against the simultaneous total, or separate and explicitly identify the two estimands. |

### Metropolitan coupling and climate inference

| ID | File:line | Manuscript claim | Exact evidence | Required fix |
|---|---|---|---|---|
| P1-20 | M:22,60,114 · SI:145,299 · T:267 | The 135 observations form the paired closed-loop metropolitan experiment. | The service ledger contains **45 two-way records**, including nine untreated, nine sham, 36 one-way and 45 feedback-disabled records. Table 5 uses 36 two-way treatment records. Eighteen GlidePath non-clearances comprise nine two-way and nine one-way records. | Report the design partition and each analysis denominator separately. |
| P1-21 | M:60,122,158 · SI:153,299–314 | The reported sham limits refer to an unspecified full day. | V7:70–74 defines `full_day` as **144 quarter-hours = 36 h**. At zero added transit emissions, its limits are 30.809696/240.754004/643.975905 t. The actual 24-hour limits are **28.692757/228.312280/550.739596 t**, with 18/36 exceeding observed sham maxima. | Identify the 36-hour operational horizon and zero additional transit factor explicitly. Distinguish it from the 24-hour sensitivity. |
| P1-22 | M:60,122 · SI:153 | The decision limit uses a Student-\(t\) interval endpoint, and noise is attributed to replanning. | V7:1009–1018 uses the maximum absolute observation and **both absolute CI endpoints**. The R interval is [−240.754,+217.831] t and A is [−643.976,+382.771] t. F has nonzero sham variability despite zero replanning iterations. **0/36** treatment pairs qualify for a directional decision. | Specify the absolute-endpoint formula and distinguish overall metropolitan stochastic variability from replanning-specific variation. State zero qualified decisions. |
| P1-23 | M:114 · SI:145 | Two consecutive undamped outer passes establish convergence, with 20 R/A iterations. | V7:748–749 damps every transfer after the first by averaging the previous and current values. V7:688–697 checks two consecutive raw residuals below 1% aggregate and 2% zone, capacity and travel-time thresholds. The CLI default is 60 iterations. The archive lacks linked execution metadata proving 20 iterations. | Report the actual damping and residual tests. Supply run-linked iteration and restoration evidence before asserting 20 iterations across all runs. |
| P1-24 | M:60,114 · SI:145,299–314 | The reported R/A emissions differences and paired clearance counts share the same untreated comparator. | V7:738–740 uses equal-demand controls for transfer factors. V7:1242–1255,1280 uses the unscaled untreated arm for reported effects. All **24/24** iterative treatment cohorts differ from that reference by −679 to +159 vehicles. | Define the two reference populations and distinguish the effect contrast from the matched clearance assessment. |
| P1-25 | M:50,62,128,156 · SI:192,320 | Fig. 4e and the electrification analysis represent 960 complete-clearance observations. | **960 = 720 compliance + 300 electrification − 60 shared records**. Fig. 4e contains 60 condition means from 720 records. Three compliance runs retain **1,077, 1,285 and 212** unfinished vehicles under GlidePath, plain red and GRG-H. All 300 electrification records clear. | State panel-specific counts, overlap and residual demand. Restrict complete-clearance claims to the applicable observations. |
| P1-26 | M:50,62,78 · SI:192,320 | The clean four-corridor panel is the sole fleet sensitivity evidence presented. | The separate `stage3b_results` archive contains 960 mixed Berlin–Munich runs, **332 ambiguous comparisons**, 16 unsafe GlidePath runs and four unsafe plain-red runs. Its status is `CENSORED_HOLD`. The selected Berlin panel has zero ambiguous comparisons. | Disclose the earlier censored panel, the reason for its exclusion and the basis for selecting the replacement corridors. Preserve the two populations separately. |
| P1-27 | M:62,128–134 · SI:192–194 | Climate contrasts are estimated from the five fleet shares and twelve tracking profiles. | F:533–607 uses only the **120 runs** at 1.65% and 100% passenger BEV, compliance 1, latency 0.5 s and noise 0. The calculation uses untreated catchment kilometres, equal city weights, pooled NYC units and effective vulnerable weight **0.3439814780**. | Specify the endpoint estimator, fixed non-passenger residual, spatial denominator and empirical weighting. Identify the other profiles as sensitivity evidence. |
| P1-28 | M:62,134,158 · SI:194 | The break-even threshold is presented alongside cumulative electrified-fleet mitigation as if it describes that climate pathway. | F:753–771 evaluates the **ICE-only** contrast. The GRG-H point effects are −0.012095914 and +0.101374630 g/km. Its 3,729 identified draws are independent of the year-specific grid and fleet combination. | Define \(\omega^*\) as the ICE-regime break-even quantity. Separate its identification from cumulative operational CO₂e uncertainty. |

### Accounting, formal statements and reproducibility

| ID | File:line | Manuscript claim | Exact evidence | Required fix |
|---|---|---|---|---|
| P1-29 | M:70,94 · SI:47 | HBEFA4 PM₁₀ is exhaust-only coarse particulate mass. | V2:41,648–649 explicitly maps `PMx_abs` to **PM10 exhaust + non-exhaust**. The [SUMO HBEFA4 documentation](https://sumo.dlr.de/userdoc/Models/Emissions/HBEFA4-based.html) confirms that convention. PM₁₀ also includes particles smaller than 2.5 μm. | Label the recorded quantity **HBEFA4 PM₁₀ mass, including exhaust and non-exhaust components**. Retain the distinction from PM₂.₅. |
| P1-30 | SI:168–172 · L:29–32,55–60,85–90,130–133,148–150 | Supplementary Note 6 gives the exact formal mathematical statements. | The critical-boundary row omits three nonzero assumptions. GRG omits the command definition and binary guards. Break-even omits positive benefit and loss assumptions. Cohort conservation omits \(D\ne0\), the scored-cohort premise and the residual conclusion. The electricity proof establishes a two-sided bound. | Transcribe the hypotheses and conclusions listed in Section 6 below. Retain the electricity statement in its formally proved two-sided form. |
| P1-31 | C:70–71,100 | The canonical metric extractor captures the Berlin confidence intervals and GRG-H residual sensitivity. | All **36** catchment CI endpoints are null because the extractor accesses `ci95` instead of `mean_ci95`. GRG-H residual sensitivity is also null. The raw symmetric upper value is **+7.655862253 kg**, with upper mean CI endpoint **+82.515673860 kg**. | Read `catchment_complete.mean_ci95` and `pairwise.grg_h_v8.no_eco.residual_demand_bounds.symmetric_delta_upper_kg`. |
| P1-32 | C:131,193–195,208–209,340,347 · T:92,227–247,267,299,365,392–393 · F:173–258 · A:2–160 | Quantitative extraction and automatic auditing establish complete numerical coverage with zero hand-entered results. | Several result counts and captions are literal. The policy table explicitly contains the 24/18 deployment counts. All 159 claim-map entries target the derived metrics file, and **157 lack a denominator phrase**. In-memory changes `7/120 → 7/999`, `1,181 → 11,811` and certification `0.85 → 0.45` all returned `AUDIT_PASS`. | Derive reported counts from their ledgers, bind numerators and denominators independently, and validate the SI, units, observation windows and protocol values alongside the marked manuscript values. |

## 4. P2 findings — 12

| ID | File:line | Manuscript claim or defect | Exact evidence | Required fix |
|---|---|---|---|---|
| P2-01 | M:16 | Road transport represents roughly one-fifth of global energy-related CO₂. | No supporting global inventory occurs in the designated roots. The cited [IPCC Chapter 10](https://www.ipcc.ch/report/ar6/wg3/chapter/chapter-10/) reports 23% for transport overall and 70% of direct transport emissions from road vehicles. | Give a directly sourced road-specific share with year and denominator. |
| P2-02 | M:22,126 · SI:184–188 | Four sensor archives are described inconsistently. | The named evidence includes Hamburg, Zurich, Berlin, Paris, NYC and US NGSIM. FASTSim is a simulation cross-check. | Distinguish six empirical sources, including four city-pressure datasets, from the powertrain model. |
| P2-03 | M:10,22,32,156 | Nineteen advisory controllers and 1,235 paired runs. | **18 active controllers + one untreated baseline**, 65 observations per arm, 1,235 runs and **1,170 treatment–baseline comparisons**. Fig. 4a includes 65 baseline self-differences. | Use 19 arms, 18 active strategies and the correct comparison denominator. |
| P2-04 | M:98 · SI:55 | The 684 qualification checks directly verify all stated speed and acceleration bounds. | `V8_1_QUALIFICATION_684.json` contains 36 cases per arm. V1:893–911 tests conservation, prohibited commands, timing, collisions, teleports and detector coverage. | Report the actual acceptance conditions and distinguish them from formal command bounds. |
| P2-05 | M:48,50 · SI:57,91,215 | Random withholding is described as frequency-matched. | The calibration targets unlatched GRG. GRG-H and withholding operate at **13.177765% and 17.777561%**, a 4.599796-point difference exceeding the 2.5-point tolerance. | Identify the intended calibration target and explicitly label the realized mismatch. |
| P2-06 | M:104 · SI:113,231 · T:117 | Every factorial identity residual is below \(10^{-13}\) kg. | Aggregate adverse and overall residuals are \(5.6843×10^{-14}\) and \(2.8422×10^{-14}\) kg. Maximum site residual is \(2.2737×10^{-13}\), and maximum pair residual is \(4.5475×10^{-13}\) kg. | Use \(<5×10^{-13}\) kg for the complete set or restrict the tighter bound to the relevant aggregates. |
| P2-07 | M:150 · F:1321–1329 | Fig. 1h displays paired trajectories through complete clearance. | The 900 source rows contain five **GlidePath-only** tracks ending at 08:30. Residual vehicles are **1,211/1,213/1,035/578/253**. F:1328 also substitutes the catchment digest for the available corridor identifier. | Identify five treatment trajectories through the clearance cap and export the actual corridor identifier. |
| P2-08 | M:154,160 | Fig. 3a–g and Fig. 6b are described using design-wide counts or controller-specific results without identifying their plotted subsets. | Fig. 3a uses 48 GlidePath slices, 1,584 runs and 528 seed means. Fig. 3c plots 32 crossings. Fig. 3g uses 96 ramps with +104.460317 vehicles and 71/96 recovery. Figs. 3e–f and 6b contain 96 Munich arm-site observations. Pooled MAEs are 228.908/20.666/62.011 kg. | Supply the plotted denominators and distinguish pooled controller estimates from the GlidePath-only results. |
| P2-09 | M:158 · F:1869–1891 | Fig. 5c–e all show three grid trajectories and exposure shading. | Panels c–d use nine GlidePath pathways with exposure envelopes. Panel e shows **three EV trajectories**, without grid-dependent differences or exposure shading. | Describe the electricity panel independently. |
| P2-10 | M:94,126 · SI:47,176,374,379 | Gross BEV draw is interpreted as traction alone. | F:309–314 and the FASTSim ledger specify positive terminal battery discharge **including auxiliary loads**. | Label this quantity gross battery electrical draw, including auxiliaries. |
| P2-11 | M:62,78,126 · SI:188,390–397 | City-pressure denominators and measurement support are incompletely specified. | Paris has **48/1,737** high-pressure arcs. NYC has 196 usable units, including four units with one total observed hour, each yielding a ratio of 1. The ratio uses peak-hour \(q_{90}\) divided by all-hour \(q_{99.5}\). | Explicitly identify the Paris numerator and denominator, the two temporal distributions and sparse NYC coverage. |
| P2-12 | M:38,60,114 · SI:43,89,99,135,145,149,171,276 | Internal execution terminology and a malformed mathematical table row remain. | Examples include `patient-zero`, `tripinfo`, `edge-dump`, `commit 4964d7b5`, cryptographic link digests and literal seed identifiers. SI:171 has **seven pipe delimiters** versus five in the other theorem rows because of unescaped absolute-value bars. | Move implementation identifiers into reproducibility records. Preserve scientific treatment and site labels. Use `\lvert` and `\rvert`, or the exact two-sided Lean inequality, in the table. |

## 5. Independent numerical verification ledger

### 5.1 Headline results

| Quantity | Independently calculated result | Assessment |
|---|---:|---|
| Berlin isolated extrapolation | −21.834589 kg | PASS |
| Berlin fixed-route 07:00–08:00 | +207.205849 kg | PASS |
| Berlin fixed-route 07:00–10:00 | +4,142.505329 kg | PASS |
| Accumulation after 08:00 | +3,935.299479 kg | PASS |
| Post-intervention share | 94.99805% | PASS |
| GRG-H catchment mean | −81.460113 kg | PASS |
| GRG-H catchment 95% CI | [−177.504525, −3.523842] kg | PASS |
| GRG-H system mean | −119.462327 kg | PASS |
| GRG-H adverse tails | 2/65, +208.540626 and +851.000921 kg | PASS |
| Conditional phase-extension rescue | 37.528201% | PASS |
| Conditional rescue 95% CI | [3.662098%, 73.422759%] | PASS |
| Unrestricted phase-extension rescue | −89.061589% | PASS |
| Adverse-cycle removal CO₂ rescue | 49.183835% | PASS |
| Adverse-cycle removal queue rescue | 58.620179% | PASS |
| Synthetic supported onset | 0/198 | PASS |
| Synthetic carbon sign crossings | 134/198 | PASS |
| Hysteresis Wilcoxon \(p\) | 0.0078125 | PASS |
| Post-unload recovery | 280/384 = 72.916667% | PASS |
| Munich GlidePath system mean | +275.635229 kg | PASS |
| Munich unconditional GRG-H | +33.634476 kg | PASS |
| Munich certified GRG-H | +22.549986 kg | PASS |
| Controller replacement share | 95.620255% | PASS |
| Exact certification permutation test | 56,058/134,596 = 0.416490832 | PASS |
| Munich isolated GlidePath sum | +6,615.245493 kg | PASS |
| Munich simultaneous GlidePath mean | −120.828921 kg | Archived mean confirmed |
| Signed non-additivity gap | −6,736.074414 kg | PASS |
| Untreated substitution ratio, 07:00–08:00 | 7.681114× | PASS |
| Untreated substitution ratio, 07:00–10:00 | 19.777954× | PASS |
| Strict metropolitan convergence | 5/24 | Archived flags confirmed |
| GRG-H convergence | 3/6 | Archived flags confirmed |
| Full-horizon decision-limit exceedances | 2/36 | PASS |
| Full-horizon maximum-sham exceedances | 17/36 | PASS |
| Qualified metropolitan decisions | 0/36 | PASS |
| FASTSim sign concordance | 10/10 | PASS |
| GRG-H break-even identification | 3,729/10,000 = 37.29% | PASS |
| GRG break-even identification | 1,600/10,000 = 16.00% | PASS |

### 5.2 SI Tables 1–9

| SI table | Checks executed | Result |
|---|---|---|
| 1 | Reconstructed all 18 controller rows from 1,235 runs, including 162 numerical entries, equal-corridor medians and 10,000 corridor-bootstrap draws with seed 20261228. | Numerical PASS |
| 2 | Reconstructed 520 factorial cells, six site decompositions, pooled rescue denominators and 5,000 paired-bootstrap draws with seed 1001. Checked the archived site-level IDM comparisons. | Estimates PASS, intervention description fails |
| 3 | Recomputed 6,534 synthetic observations, 198 slices, 34,560 cycle rows, 384 ramp outcomes and paired tests. | Estimates PASS, units and design fail |
| 4 | Checked 144 external arm-site rows, 720 locked seed predictions, both city prediction failures, policy arithmetic and all 134,596 masks. | Displayed estimates match, eligibility rule fails |
| 5 | Reconciled 38,880 quarter-hour records, 1,620 horizon records, 135 service records and all 12 displayed rows. | Numerical PASS, horizon and scope require correction |
| 6 | Recomputed all 20 electrification rows, 80 condition summaries, safety counts and PM₁₀ contrasts. | Numerical PASS |
| 7 | Reconstructed all 936 pathway rows, 32 break-even rows and 27 paired controller–scenario contrasts. | PASS |
| 8 | Recalculated all ten differences and absolute spreads from the three drive-cycle totals. Verified three 720 m, 94 s cycles and signed electricity balances. | PASS |
| 9 | Refit Hamburg using cached observations, checked 250 NGSIM audit records and reconstructed exposure proportions from available unit records. | Displayed estimates match, sample descriptions fail |

### 5.3 Metropolitan sham thresholds

The following calculations use the archived 36-hour horizon and zero added transit factor.

| Behaviour | Maximum absolute sham (t) | Recomputed decision limit (t) | Reported limit (t) |
|---|---:|---:|---:|
| Fixed routes | 15.758916 | 30.809696 | 30.8 |
| Rerouting | 95.088351 | 240.754004 | 240.8 |
| Full adaptation | 293.619970 | 643.975905 | 644.0 |

All twelve three-seed treatment means remain within their respective decision limits. The maximum cross-scale additive residual is \(4.55×10^{-13}\) kg.

**Treatment-cleared and pair-cleared counts in SI Table 5 are correctly distinguished.** In particular, unlatched GRG rerouting gives 3/3 treatment-cleared versus 0/3 pair-cleared. GRG-H rerouting gives 3/3 for both and 2/3 strictly converged.

### 5.4 Independent 2025–2050 paired bootstrap

I reconstructed the underlying effects from Stage 3B treatment and untreated totals, used the supplied untreated-distance ledger, resampled corridors and matched seeds jointly across controllers, and accumulated each draw across all 26 years before subtraction.

The calculation used seed `20261229` and 10,000 draws.

| Grid | EV pathway | Recomputed GRG-H − GlidePath (kt CO₂e) | 95% CI (kt) | Favorable |
|---|---|---:|---:|---:|
| STEPS | Low | −15.05836 | [−28.69345, −2.84585] | 99.55% |
| STEPS | Central | −11.21249 | [−21.69951, −1.84565] | 99.40% |
| STEPS | Rapid | −8.63213 | [−17.01012, −1.12709] | 99.13% |
| APS | Low | −15.04404 | [−28.65457, −2.85500] | 99.55% |
| APS | Central | −11.18083 | [−21.58310, −1.85368] | 99.39% |
| APS | Rapid | −8.59044 | [−16.90106, −1.13100] | 99.16% |
| NZE | Low | −15.03271 | [−28.63253, −2.87148] | 99.55% |
| NZE | Central | −11.15727 | [−21.49522, −1.85269] | 99.40% |
| NZE | Rapid | −8.55780 | [−16.82268, −1.12259] | 99.15% |

**All nine SI Table 7 rows pass at the published precision.** The abstract’s −11.2 kt estimate and [−21.6, −1.9] kt interval are correct for APS/central EV.

The absolute APS/central GRG-H estimate is −0.608252 kt, CI [−6.350670,+5.204197] kt. Its direction remains unresolved.

The independently reconstructed break-even values are:

- Plug-in estimate — **10.659960%**.
- Conditional median — **45.263359%**.
- Conditional 95% interval — **[3.413292%, 90.255676%]**.
- Identification frequency — **37.29%**.

## 6. Lean 4 formal-proof audit

I executed the installed Lean 4.37.1 compiler directly against the requested `.lean` file. The compiler returned exit code 0.

- Eight public theorem names match Supplementary Note 6 exactly.
- One private supporting theorem, `translate_lt`, is also present.
- Zero `sorry`, `admit`, explicit `axiom` or `unsafe` declarations were found.
- All eight `#print axioms` commands reported **no axiom dependencies**.

| Theorem | Lean lines | SI mathematical fidelity |
|---|---:|---|
| `exact_cross_scale_additive_decomposition` | 13–16 | PASS |
| `amf_exact_scaling` | 18–20 | PASS |
| `exact_cordon_substitution_identity` | 22–26 | PASS |
| `exact_critical_demand_boundary` | 29–49 | Add \(X_0\ne0,\;1+p\varepsilon\ne0,\;1-\Pi_4\ne0\). |
| `grg_non_acceleration_and_grgh_refinement` | 55–75 | Add the exact min–max command premise and \(g,\ell\in\{0,1\}\). |
| `exact_breakeven_vulnerable_share` | 85–126 | Add \(b>0,\ell>0\), the zero-at-root conclusion and both strict sign implications. |
| `exact_signed_net_electricity_conservation` | 130–145 | State \(-(G+R)\le N\le G+R\), given \(G,R\ge0\) and \(N=G-R\). |
| `exact_scored_cohort_conservation` | 148–155 | Add the pre-window subtraction, partition and \(D\ne0\) assumptions, plus the zero-residual conclusion. |

**Formal proof validity passes. Exact SI transcription fails.** The proofs establish algebraic implications under their premises. They do not establish that the empirical controller, cohort construction or simulation outputs satisfy those premises.

## 7. Script hygiene and reproducibility

| Check | Result |
|---|---|
| Hardcoded machine-specific absolute paths in C, T and F | PASS — zero found |
| Hand-entered arrays of measured scientific effects in F | PASS — arrays inspected were scenario inputs, synthetic cycle definitions, design indices or plotting coordinates |
| Zero hand-entered results throughout C and T | FAIL — literal counts and result captions remain |
| Relative-path extraction from another working directory | PASS |
| Canonical metrics regenerated in memory | Exact match to archived JSON |
| Generated SI tables reconstructed in memory | Exact match to generated Markdown and embedded SI tables |
| All figure-manifest input paths resolve locally | PASS |
| Stage 4 numerical computation reproduced in memory | Exact JSON match and CSV numerical agreement within \(10^{-10}\) |
| Manuscript auditor executed against the supplied map | `AUDIT_PASS`, 159 distinct claims |
| Independent displayed-precision comparison | 189/189 marked occurrences match |
| Auditor rejection of incorrect denominators | FAIL |
| Auditor detection of LaTeX-formatted PM₂.₅ substitution | FAIL |
| Six source workbooks inspected | Numerical contents match their corresponding plotted data |
| Clean-checkout availability | Incomplete |

The last item merits a specific reproducibility disclosure. The local `origin/main` reference contains the six source workbooks, Lean file, plotting script and manifest inputs. It does not contain `paper_v8_ns`, including the two manuscript builders and claim map. Local HEAD also omits the three Stage 0B figure inputs tracked in `origin/main`.

Consequently, the current populated workspace supports reconstruction. A clean checkout of the inspected references does not reproduce the complete manuscript package. I did not fetch from or modify the remote repository.

## 8. Negative confirmatory evidence

| Required adverse result | Audit conclusion |
|---|---|
| GRG-H fails four strict dominance criteria | **Preserved and confirmed**, 4/7 failed. |
| Single-cycle extension below 50% | **Preserved and confirmed**, 37.5282%. |
| Unrestricted phase-extension rescue | **Preserved and confirmed**, −89.0616%. |
| Synthetic service-collapse onset | **Preserved and confirmed**, 0/198. The 16 invalid Berlin slices require separate disclosure. |
| Continuous prospective prediction | **Preserved and confirmed**. All 16 arm–city–outcome combinations fail the MAE and ranking criteria. |
| Controller replacement versus certification | **Preserved and confirmed**, 95.6203% versus system permutation \(p=0.416491\). |
| Hybrid metropolitan scope | **Preserved and confirmed**, 19.777954×. |
| Metropolitan strict convergence | **Preserved**, 5/24 according to archived service flags. |
| Full-horizon sham inference | **Preserved and confirmed as unresolved**, with zero qualified directional decisions. |
| GRG-H break-even identification | **Preserved and confirmed**, 37.29%. |

Additional adverse evidence requiring disclosure includes the Hamburg weekday and clustering sensitivities, GRG-H adverse-site IDM reversals, Bologna GRG-H collapses, invalid Berlin surface slices, the earlier censored fleet panel and scaled-baseline safety failures.

## 9. Verification limitations

The following quantities could not be independently regenerated from their lowest-level observations because those observations are absent from the supplied evidence roots.

- The five individual simultaneous-deployment seed effects underlying the Munich bootstrap intervals.
- Individual IDM execution outputs underlying the archived site-level comparisons.
- The additional eleven claimed forensic executions.
- Metropolitan pass-by-pass residuals, run-linked iteration counts and signal-restoration records.
- Original NGSIM waveform data and individual Paris arc medians.
- Native simulation XML for every Berlin and external-transfer run.

For those quantities, I verified the available archived values, identities and downstream arithmetic. I have not elevated archived summaries or verification receipts into independent raw-level validation.

No simulation, experiment, file modification, repository update or external upload was performed.

**Final assessment:** The central delayed-emissions arithmetic, local-controller rankings, negative transfer results and paired climate comparison are numerically supported. The five P0 discrepancies prevent scientific sign-off on the current manuscript and SI. The highest-priority corrections concern the actual prospective rule, actual GRG-H implementation, actual sham intervention, Hamburg observation population and the distinction between accounting corrections and extended observation windows.

