04_round2_point_by_point_response.md文档PAPER1_V8_R2_MANUSCRIPT_TEXTONLY.md文档PAPER1_V8_R2_SI_TEXTONLY.md文档MANUSCRIPT_REVIEW_150DPI(2).pdfPDF

[Repository Context: Repo: [https://github.com/zhengliang311/Nature_Emissions](https://github.com/zhengliang311/Nature_Emissions) | branch: main | commit: b496454f7bce597a9b3c02e1b9095786700f397a | verified: https://github.com/zhengliang311/Nature_Emissions/commit/b496454f7bce597a9b3c02e1b9095786700f397a]

You are reconvening the exact same three-referee Nature Sustainability Analysis panel plus editorial/De-AI reviewer for the Round 2 re-review and submission-readiness sign-off of "When eco-driving increases urban carbon emissions", pinned at GitHub main commit b496454f7bce597a9b3c02e1b9095786700f397a (https://github.com/zhengliang311/Nature_Emissions, branch main).

Attached are: (1) our point-by-point response (`04_round2_point_by_point_response.md`), (2) the revised clean Main Manuscript (`PAPER1_V8_R2_MANUSCRIPT_TEXTONLY.md`: Abstract = 149 words <= 150, Main Text = 3,138 words <= 3,500, no Introduction heading, three topical Discussion subheadings, British spelling, 0 occurrences of "rather than"; automated `audit-manuscript-claims` = AUDIT_PASS across 246/246 claims, 0 issues), (3) the revised complete Supplementary Information (`PAPER1_V8_R2_SI_TEXTONLY.md`: Notes 1-7 + Tables 1-10), and (4) the freshly rebuilt 17-page `MANUSCRIPT_REVIEW_150DPI.pdf` (0 overfull boxes, 0 U+FFFD glyphs).

Please provide a concise, rigorous Round 2 evaluation in English covering:
1. Closure Verification Table: Audit every one of your Round 1 P0 items (`P0-A` opposite-sign finite-storage physical timing heterogeneity across all 6 Berlin corridors; `P0-B` 10:00 cutoff scope + 94.9% collision-free + 13-corridor 58.5%/65.3% late shares; `P0-C` dual catchment vs system-boundary 2025-2050 paired bootstrap, common untreated catchment-km denominator, 1-vulnerable-site conditioning and EU stock proxies), your 9 P1 items (`P1-1` through `P1-9`), and your De-AI / Nature Sustainability formatting register. Mark each `CLOSED`, `PARTIAL`, or `OPEN` with brief evidence.
2. Three-Referee Round 2 Assessments: Concise verdict from Referee 1 (Sustainable Transport & Climate), Referee 2 (Traffic Physics & Causal Identification), and Referee 3 (Statistical Methods, Visual Craft & Editorial Fit — including our rationale for retaining the conditional title "When eco-driving increases urban carbon emissions").
3. Visual & Prose Readability Check: Assess whether the revised 17-page `MANUSCRIPT_REVIEW_150DPI.pdf` and tightened prose now meet Nature Sustainability Analysis publication standards (story arc, readability, absence of AI/code-agent scars, figure clarity).
4. Explicit Machine-Readable Summary Block at the end:
   - `VERDICT: ready_to_submit | minor_revision | major_revision`
   - `P0_COUNT: <integer>`
   - `P1_COUNT: <integer>`
   - `NEW_ISSUES: <list or NONE>`

Write the entire re-review directly in your Markdown response (no external sandbox download link needed).

# Nature Sustainability — Round 2 independent re-review

**Manuscript:** *When eco-driving increases urban carbon emissions*
**Submission category:** Analysis
**Reviewed commit:** b496454f7bce597a9b3c02e1b9095786700f397a

## Associate Editor decision — Minor Revision

**All three Round 1 critical scientific blockers are closed.** The revised manuscript has a substantially stronger central argument, more credible physical attribution and appropriately qualified climate implications.

I would withhold unconditional submission sign-off pending one focused revision. Seven original P1 items retain identifiable reporting, interpretation or presentation deficiencies. These appear resolvable using existing experimental records. I see no justification for another experimental campaign.

I verified the revised manuscript, SI, response and review PDF against the pinned repository, inspected all 17 PDF pages, checked selected implementation details and independently recalculated the external prediction comparisons. The repository confirms AUDIT_PASS across 246 claims. This assessment does not constitute a complete simulation rerun.

## 1. Closure verification

Locations below use **M** for revised manuscript source lines, **S** for SI source lines and **T** for Supplementary Tables.

### Critical scientific blockers

| ID | Status | Round 2 assessment |
| --- | --- | --- |
| **P0-A — Physical timing attribution** | **CLOSED** | M36, S105–113, T2A. All six finite-storage contrasts are disclosed. Arterial 2 gives +223.8 kg and Arterial 4 −637.8 kg, with +233.8 kg across adverse sites and +13.9 kg overall. Seed leverage is explicit. The pinned implementation confirms replay information parity. Reservoir deletion is appropriately restricted to diagnostic interpretation. |
| **P0-B — Truncated accounting** | **CLOSED** | M28–30, T5. The 95.0% estimate is explicitly bounded by 10:00. The collision-free estimate reproduces at 94.9%. The precise thirteen-corridor shares reproduce at 58.545% and 65.346%. Outstanding vehicles and continuing accumulation are disclosed. |
| **P0-C — Climate extrapolation** | **CLOSED** | M128–134, S174–176, T7. The paired bootstrap uses a common untreated catchment-distance denominator and conditions on the single vulnerable corridor. Central estimates are −11.18 kt [−21.58, −1.85] within catchments and −11.38 kt [−22.18, +2.49] system-wide. The distinction between 9/9 and 0/9 intervals excluding zero is scientifically consequential and correctly established. |

The EU stock assumptions are now appropriately distinguished. The Commission baseline supports 83% overall and 98% corporate zero-emission car stocks in 2050. Their conversion into passenger-BEV travel scenarios remains an assumption, which the manuscript now acknowledges. [EUR-Lex](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A52025SC1060&utm_source=chatgpt.com)

### Substantive revision register

| ID | Status | Evidence and remaining requirement |
| --- | --- | --- |
| **P1-1 — Event identification and intervention** | **PARTIAL** | M38–40, T2C. All interventions and alternative weightings are reported. Specify the independent queue-onset criterion and phase-matching tolerance. Distinguish strict removal rescue of 57.7% across six adverse pairs from 31.5% across nine overall. |
| **P1-2 — Controller specification** | **PARTIAL** | M98–106, Note 2, T10. Chronology, prototype adaptations and latch behaviour are substantially clearer. Add equipment coverage, the implemented 2-s start-up loss and headway, forecast horizon, and precise residual-queue/reset conditions. |
| **P1-3 — Robustness and IDM** | **PARTIAL** | M30,46–48,72, T1–2. Site leverage and adverse-site reversal are disclosed. M46 reverses the controller ordering for sign agreement. Correct to GRG-H **2/6**, GRG **5/6**, GlidePath **4/6**. Explain the 18 matched IDM site–seed comparisons versus 40 factorial pairs. |
| **P1-4 — Synthetic crossover** | **PARTIAL** | M42, T3. The narrowed finite-network interpretation is sound. Explain three-seed interpolation, the selection of 32 displayed crossings, six reference settings and matching across the 28 interior ramp loads. |
| **P1-5 — Prospective transfer** | **PARTIAL** | M50,114, S125–127, T4A. I independently reproduced all 16 MAE comparisons. Physical regression loses to both benchmarks throughout. Document the Berlin training sample, standardized ridge penalty and chronology of the excluded mixed-city panel relative to the prediction freeze. |
| **P1-6 — Simultaneous deployment** | **PARTIAL** | M52–56,72, T4B. The +277.7 kg exterior mean and signed interaction gaps are supported. Supply paired uncertainty for the +44.1 kg joint controller contrast or label it descriptive. Explain controlled-edge unions and flag transitions. All reported interaction intervals include zero. |
| **P1-7 — Metropolitan coupling** | **CLOSED** | M58,116–122, Note 5, T5. The 19.8-fold population mismatch, 5/24 convergence and 0/36 eligibility are transparently reported. The exploratory interpretation is appropriate. Briefly explain that failure of either required feedback loop disqualifies the strategy–seed comparison. |
| **P1-8 — Empirical observations** | **CLOSED** | Notes 6–7, T8–9. Hamburg specifications, NGSIM crossing/headway populations, alternative proxy weights and dependent energy metrics are adequately qualified. Correct the wording about clustering changing statistical uncertainty. |
| **P1-9 — Positioning and displays** | **PARTIAL** | M14–20,68–78, Figs. 1–6. Literature positioning and structure have improved substantially. Distinguish eighteen Berlin strategies from four externally evaluated strategies. Reorder first figure citations and align the principal displays with their claimed comparisons. |

### De-AI and formatting register

| Register | Status | Assessment |
| --- | --- | --- |
| Analysis length and structure | **CLOSED** | 149-word Abstract, 3,138 main-text tokens under the stated counting convention, unheaded introduction, three Discussion subheadings, six figures and 48 references. Consistent with the journal’s principal limits. [Nature Sustainability](https://www.nature.com/natsustain/content?utm_source=chatgpt.com) |
| P2-1 — Defensive voice | **PARTIAL** | Substantial improvement. M38 and S111 retain forensic-report language. |
| P2-2 — Numerical inventories | **PARTIAL** | M58 and M60 remain unusually dense. |
| P2-3 — Internal terminology | **PARTIAL** | “Tournament”, “sentinel rows” and “co-archived” remain conspicuous. |
| P2-4 — Symbols and units | **PARTIAL** | S154 contains a cohort notation error. S404 retains “activated vehicle-kilometres”. |
| P2-5 — Display wording | **PARTIAL** | Figs. 2d, 5h and 6c require closer correspondence with the text. |
| P2-6 — Source presentation | **PARTIAL** | Reference 37 needs its official title. The archived Crossref checks do not establish complete verification of all 48 references. |

## 2. Three-referee assessments

### Referee 1 — Sustainable Transport & Climate

**Recommendation: Minor Revision.**

The dual-boundary climate analysis is the most important improvement in Round 2. It converts a vulnerable mitigation claim into a convincing demonstration of how accounting boundaries affect the strength of climate evidence.

Three small corrections remain important.

- **M10:** Replace “cut catchment CO₂e by −11.2 kt” with “reduced cumulative catchment emissions by 11.2 kt CO₂e per billion annual untreated catchment vehicle-kilometres”.
- **M60:** The 99.4% favourable-draw proportion belongs to the central scenario. Across scenarios, the proportions range from 99.13% to 99.55%.
- **S404:** Replace “activated vehicle-kilometres” with “untreated catchment vehicle-kilometres”.

The comparative climate benefit is conditional. GRG-H’s absolute climate effect against untreated traffic remains uncertain. Preserve this distinction throughout.

### Referee 2 — Traffic Physics & Causal Identification

**Recommendation: Minor Revision.**

The opposite-sign replay results now constitute credible evidence of heterogeneous signal feedback. The disclosure that two extreme seeds drive Arterial 2 is particularly valuable.

The single-cycle experiments also support a more mature conclusion. Frequent temporal precedence coexists with weak specificity and unstable intervention effectiveness.

The remaining methodological corrections are largely documentary.

- **Note 3:** Report the implemented phase-matching tolerance of 5 s and independent queue divergence criterion of five additional halted vehicles over two consecutive 30-s intervals.
- **M110/S105:** Describe the experiment as 320 factorial runs, 200 intervention and sham runs, and 72 IDM runs.
- **S154:** Replace $N_{\mathrm{due}}$ with $N_{\mathrm{sched}}$ on the right-hand side of the cohort definition. Under S37’s notation, the current expression subtracts pre-window exits twice.

The synthetic-chain evidence supports path dependence under the tested loading protocol. The revised manuscript appropriately avoids claiming a universal collapse threshold.

### Referee 3 — Statistical Methods, Visual Craft & Editorial Fit

**Recommendation: Minor Revision.**

The paper now has a coherent sustainability argument. Its strongest contribution concerns the consequences of evaluating transport interventions with incomplete temporal and spatial accounting.

**Retain the title, “When eco-driving increases urban carbon emissions”.**

The conditional wording is defensible because the manuscript identifies simulated configurations in which emissions increase. The title rationale should, however, be corrected.

The Berlin temporal comparison increases an already positive estimate from +207.2 to +4,142.5 kg. This demonstrates substantial underestimation at the early cutoff. The Munich spatial comparison and Berlin signal replays provide the clearer examples of sign reversal.

The joint-deployment conclusion also needs restraint. Five paired seeds and interaction intervals spanning zero support an important warning about aggregation, while leaving the direction and magnitude of non-additivity uncertain.

## 3. Visual and prose readability

### PDF assessment

I inspected **all 17 pages**, including the six full-page figures.

The proof is visually coherent, legible and substantially improved. I found no obvious clipped text, replacement glyphs or serious label collisions. The six figure pages are rasterized, so visual inspection remains essential alongside automated text checks.

| Figure | Assessment | Final correction |
| --- | --- | --- |
| **1 — Multi-scale accounting** | Good | Panel f shows completion and catchment emissions. It cannot directly demonstrate Munich’s exterior excess. |
| **2 — Physical mechanism** | Needs revision | Replace panel d’s unidentified factorial-component dots with six labelled native-minus-replay contrasts and uncertainty. This is the manuscript’s most important physical result. |
| **3 — Synthetic and external transfer** | Acceptable | Explain the displayed crossing subset and identify the relevant reference configurations. |
| **4 — Controller comparison** | Good | Replace internal labels such as DI (LEGACY) with reader-facing names or define them directly. |
| **5 — Climate and metropolitan effects** | Good | Panel d is substantially improved. Specify the comparator in panels c and e. Align panel h’s “last signal request” with the detector-occupancy definition in T9. |
| **6 — Deployment** | Needs minor revision | Panel c plots policy-level estimates and intervals. The interaction intervals appear in T4B. Correct M56 accordingly. |

The first figure citations currently follow **1 → 4 → 2 → 5 → 3 → 6**. Sequential numbering would improve the reading experience.

### Remaining prose corrections

The manuscript reads much more like a unified Analysis. Its remaining weaknesses are concentrated in a small number of sentences.

| Location | Current wording | Suggested replacement |
| --- | --- | --- |
| M36 | “acted powerfully in opposite directions across streets” | “varied in sign and magnitude across corridors” |
| M38 | “217 never-previously-detected initialization sentinel rows” | “217 records from detectors that had yet to register a vehicle” |
| M40 | “neither universally sufficient nor reliably benign” | “the effect of a single intervention varied across sites” |
| M46 | “the definitive thirteen-corridor Berlin tournament” | “the comparison across thirteen Berlin corridors” |
| M46 | “outperformed” | “had lower observed mean emissions than” |
| M56 | “isolated sums clearly fail to predict simultaneous network outcomes” | “isolated and simultaneous deployment yielded different point estimates, with substantial uncertainty” |
| M60 | “Crucially, repeating the exact same 10,000-draw bootstrap” | “Using the same bootstrap draws, we estimated system-wide emissions” |
| M72 | “ranked first across Berlin's thirteen Krauss corridors and six passenger-IDM corridors combined” | “had the lowest mean emissions in both the Krauss and passenger-IDM comparisons” |
| S111 | “Forensic inspection of the audited Berlin-Mitte trace” | “Examination of the Berlin-Mitte detector records” |
| S158 | “physically linked metrics rather than ten independent validations” | “physically linked metrics that provide dependent checks” |

The main manuscript contains zero occurrences of “rather than”. The SI retains one at S158. British spelling is also incomplete, including “normalized” and “Favorable”.

Finally, the response’s assertion that all 48 references were Crossref-verified exceeds the evidence in the pinned verification files. The initial record contains 26 HTTP 429 failures, and the separate title-retry record contains 16 entries. Correct the verification statement and reconcile the bibliography. Reference 37 should identify the Commission’s impact assessment accompanying its proposal on clean corporate vehicles. [eur-lex.europa.eu](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A52025SC1060&utm_source=chatgpt.com)

## 4. Final editorial sign-off

**The scientific architecture is sufficiently mature.** The manuscript has addressed the three objections that previously prevented submission.

The remaining revision should concentrate on statistical wording, reproducibility details, controller ordering, climate denominators and figure–text correspondence. I would preserve the present research direction, experimental scope and conditional title.

All three referees converge on **Minor Revision**. The P1 count below includes partially closed original items, with no double-counting of their associated editorial corrections.

YAML

`VERDICT: minor_revision
P0_COUNT: 0
P1_COUNT: 7
NEW_ISSUES:
  - Reversed IDM sign-agreement ordering in M46
  - Central-scenario bootstrap proportion generalized across nine scenarios in M60
  - Cohort notation double subtraction in S154
  - Inconsistent activated versus untreated distance label in Table 7
  - Unsupported assertion of complete Crossref verification`

ChatGPT 可能会出错。请核查重要信息。
