## Round 2 completed

All five authorized Python files were updated. The Stage 4 ledger, pathways, six figures, six Excel workbooks, canonical metrics, ten SI tables and both XeLaTeX PDFs were regenerated.

**Final test result — 134 passed, 0 failed, 0 skipped, exit 0.** Runtime was 119.79 seconds, with `UserWarning` treated as an error.

I preserved the three Neon-owned files. Both Markdown files received concurrent external edits during execution.

## 1. Stage 4 climate sensitivity

The independent review calculation was reproduced using four Berlin corridors, 120 endpoint runs, the original untreated catchment-distance denominator, 34.3981% effective vulnerable exposure, seed `20261229` and 10,000 paired hierarchical bootstrap draws.

**APS × central EV, cumulative 2025–2050, kt CO₂e**

| Outcome | Catchment | System boundary |
|---|---:|---:|
| GlidePath | +10.57 [4.67, 17.14] | +11.68 [−1.43, 23.01] |
| GRG-H | −0.61 [−6.35, 5.20] | +0.30 [−8.08, 6.82] |
| GRG-H − GlidePath | −11.18 [−21.58, −1.85] | **−11.38 [−22.18, +2.49]** |
| Favorable draws | 99.39% | **94.85%** |
| Intervals excluding zero | 9/9 | **0/9** |

System-boundary point estimates range from −15.90 to −8.29 kt.

All original ledger fields and 936 primary pathway rows retained their previous values. The combined CSV contains 1,872 annual rows. The separate break-even CSV remains unchanged.

[Stage 4 ledger](workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_results/STAGE4_SUSTAINABILITY_LEDGER.json) · [Pathways CSV](workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_results/STAGE4_2025_2050_PATHWAYS.csv)

## 2. Figure and Source Data verification

| Figure | Completed changes |
|---|---|
| 1 | En-dash time range, capped follow-up CO₂, separate 08:30 clearance subtitle |
| 2 | Sentinel exclusion, × 10⁶ units, 2,000-second ticks, equal-site versus pooled precedence, intervention references and uncertainty |
| 3 | Explicit zero-collapse annotation through d = 1.30, tightened colorbars |
| 4 | Rounded asinh ticks, Unicode minus, comma formatting, latency/noise marker differentiation |
| 5 | APS trajectories with grid-pathway shading, 18 boundary-specific paired estimates and intervals, ≥10 tick |
| 6 | All-sites isolated label, controller-pair identification, Verify for deployment wording |

**Figure 2g audit**

| Detector evidence | Verified count |
|---|---:|
| Raw rows | 3,830 |
| Excluded initialization rows | 217 |
| Physically observed rows plotted | 3,613 |
| Initialization rows under confirmed gap-outs | 34 |
| Confirmed endings relying exclusively on initialization | **0/371** |

The workbook retains excluded observations and a dedicated audit sheet. Figure 5's workbook contains all 1,872 pathway rows and 54 paired contrasts.

**Visual and reproducibility receipts**

- All six figures passed 100 and 300 DPI text-overlap, clipping and plotted-range checks.
- All six exported figure PDFs passed independent `fitz` word-overlap and page-boundary checks.
- All PNGs are 2,160 × 2,700 pixels at 300 DPI.
- The independent rebuild reproduced **18/18 figure and workbook files byte-for-byte**, along with both Stage 4 result files.

[All figures and workbooks](workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_figures/) · [Figure 2](workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_figures/Fig2_discharge_mechanism.pdf) · [Figure 5](workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_figures/Fig5_metropolitan_sustainability.pdf)

## 3. Canonical metrics

| Stage | Verified results |
|---|---|
| 1B | Catchment +29.5 → +71.3 kg, 58.5% late. System +40.2 → +116.0 kg, 65.3% late. Excluding Mitte 1 gives −21.91 and −30.83 kg. Negative catchment means in 9/13 corridors. GRG-H system CI [−249.84, −17.19] kg. |
| 1C | Six finite-storage contrasts +485.1, +223.8, −7.5, −637.8, +45.9, −26.3 kg. Adverse mean +233.8 kg, overall +13.9 kg. Arterial 2 median −17.0 kg, 2/10 positive. |
| 1C interventions | Unrestricted pooled rescue −26.53%, n=40. Mitte 1 denominator share 81.28%. Strict removal 31.5%, n=9. Slot recovery n=1. |
| 2AB | Minimum load 1.136. Crossing directions 115 negative-to-positive and 19 positive-to-negative. Untreated hysteresis +76.87 vehicles and +12.66 kg, both p=0.0078125. |
| 2C | 180 pre-lock runs (120/60), 965 post-seal runs (610/355), comprising 880 treatments and 85 controls. Isolated GlidePath CI [−3,665.3, +20,308.8] kg. Reversed-order replacement 91.3%. Spearman +0.502, AUROC 0.869, screen passage 6/7. |
| 3A | Collision-free late share 94.89%, final quarter-hour +503.6 kg. Scored/warm-up collision teleports 5/3 across 24 comparisons and 1/2 within 14 failures. GRG-H rerouting converged and safety-clean in 1/3. |
| 4 | Stable GRG-H passenger +0.1356 and non-passenger −0.1477 g/km. Hamburg ≥2 s OR 1.96 and [2,3) OR 1.49. Full nine-scenario system sensitivity archived. |

The canonical generator also retains all 468 leave-one-corridor-out comparisons across 18 controllers and two boundaries. Existing scalar metrics were preserved.

[Canonical metrics JSON](paper_v8_ns/CANONICAL_MANUSCRIPT_METRICS.json)

## 4. SI tables and PDF receipts

All **10 supplementary tables** were regenerated, including the six-site physical timing decomposition, 16 prediction tests, seven Munich policies plus three additional screened comparisons, nine dual-boundary climate scenarios and six controller-family descriptions in Table 10.

| Verification | Result |
|---|---|
| Canonical metrics generator | Exit 0 |
| SI tables generator | Exit 0 |
| XeLaTeX build | Exit 0 |
| Main PDF | 17 pages |
| SI PDF | 20 pages |
| Missing glyphs / overfull boxes / undefined references | 0 |
| `fitz` U+FFFD, default and strict extraction | **0 in both PDFs** |
| Methods equation numbering | (1)–(4), aligned at 532.92 pt |
| Main-document URL occurrences | 12/12 intact |
| Stacked numeric estimate/CI alignment | 66/66 within 0.025 pt |
| Embedded figures matching regenerated PNGs | 6/6 pixel-identical |

Tables 3, 4, 7 and 9 received the requested alignment and 8 pt gutter corrections.

**Deliverables** — `E:\papers\Nature_Emissions\paper_v8_ns\`

- [Main manuscript PDF](paper_v8_ns/MANUSCRIPT_NATURE_SUSTAINABILITY.pdf)
- [Supplementary Information PDF](paper_v8_ns/SUPPLEMENTARY_INFORMATION.pdf)
- [Generated SI tables](paper_v8_ns/SI_TABLES_GENERATED.md)

## 5. Two numerical corrections for Neon

Full-precision ledger arithmetic revealed two rounding discrepancies in the requested reference values.

| Metric | Existing prose | Verified rounded value |
|---|---:|---:|
| Munich GlidePath exterior mean | +277.6 kg | **+277.7 kg** |
| Simultaneous GRG-H − GlidePath | +44.0 kg | **+44.1 kg** |

The underlying values are +277.658817 and +44.068992 kg. The generated metrics and tables use full-precision arithmetic.

The protected manuscript lines 32 and 56 and SI line 127 still contain the previous rounded values. Consequently, those prose discrepancies remain visible in the rebuilt PDFs pending Neon's edits.

No simulation, remote dispatch, manuscript-prose edit, claim-map edit or preview regeneration was performed. Verification used the archived local evidence.

