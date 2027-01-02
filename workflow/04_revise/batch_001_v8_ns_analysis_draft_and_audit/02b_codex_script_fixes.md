**All five requested build and verification steps passed.** The three protected manuscript, SI and claim-map files were left untouched.

| Verification | Result |
|---|---|
| Canonical metrics | Exit 0. All 36 Berlin CI endpoints populated. Hamburg weekday refit reproduced *p* = 0.2985. |
| SI tables | Exit 0. Nine tables, 116 data rows. Automatic SI splicing removed. |
| Stage 4 pytest | **132 passed** |
| Figures and Source Data | 18 artifacts regenerated. Zero UserWarnings, detected overlaps or clipping at 100 and 300 DPI. |
| XeLaTeX | Exit 0. Zero overfull boxes, missing glyphs or undefined references. |

Fig. 6c now compares like-for-like 24-corridor totals, including the signed GlidePath gap of −6,736.1 kg [−20,287.0, +3,336.5].

### Deliverables

`E:\papers\Nature_Emissions\paper_v8_ns\`

- [Main manuscript PDF](./paper_v8_ns/MANUSCRIPT_NATURE_SUSTAINABILITY.pdf) — 19 pages
- [Supplementary Information PDF](./paper_v8_ns/SUPPLEMENTARY_INFORMATION.pdf) — 19 pages
- [150-DPI review PDF](./paper_v8_ns/MANUSCRIPT_REVIEW_150DPI.pdf) — 2.30 MB
- [38 JPEG previews](./paper_v8_ns/pdf_preview_jpg/)
- [Canonical metrics](./paper_v8_ns/CANONICAL_MANUSCRIPT_METRICS.json) · [Generated SI tables](./paper_v8_ns/SI_TABLES_GENERATED.md)
- [Figures and Source Data](./workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_figures/)

The PDF compiler fills the currently empty SI table placeholder in memory only. The 0.99 CDR cutoff was extracted from `certify()` and verified against all 144 locked decisions.

**Remaining Neon handoff:** The separate live manuscript claim audit reports 39 unmapped numerical occurrences and 15 unknown claim-ID occurrences. No mapped-value discrepancies remain. These require edits to the protected files.

