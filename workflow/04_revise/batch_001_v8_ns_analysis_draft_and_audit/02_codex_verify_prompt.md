You are conducting an independent, zero-context ground-truth scientific audit (Mode B1: Numeric, Script-Hygiene, Lean-Proof & Reproducibility Audit) of a Nature Sustainability Analysis manuscript and its Supplementary Information.

STRICT RULES:
- You are strictly READ-ONLY. Do NOT edit any file and do NOT critique prose style or rhetoric.
- Verify every quantitative claim directly against the archived raw JSON/CSV ledgers and Lean 4 files in this repository. Do NOT trust any summary prose or claim map without checking the raw source file.

FILES TO AUDIT:
1. Main Manuscript: `paper_v8_ns/MANUSCRIPT_NATURE_SUSTAINABILITY.md`
2. Supplementary Information: `paper_v8_ns/SUPPLEMENTARY_INFORMATION.md`
3. Extraction & Table Scripts: `paper_v8_ns/build_canonical_metrics.py`, `paper_v8_ns/build_si_tables.py`, `paper_v8_ns/MANUSCRIPT_CLAIM_MAP.json`
4. Formal Proofs: `scripts/stage11_v8_route_d/lean4/FormalV8RouteDLaws.lean`
5. Plotting & Claim Auditor: `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py`

RAW EVIDENCE ROOTS (source of truth):
- `workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/`
- `05_experiment_runs/stage11_v8_route_d/`

AUDIT CHECKLIST (verify every item programmatically with Python/commands):
1. **Complete Numeric Fidelity (Main Text, Abstract, Figure Legends, SI Notes, SI Tables 1–9)**:
   - Recompute key headline numbers, means, medians, 95% CIs, counts, fractions, p-values, non-additivity gaps, substitution ratios, sham thresholds, and 2025–2050 paired bootstrap contrasts directly from raw JSON/CSV ledgers.
   - Check for ANY rounding inflation, sign flip, wrong denominator, conflation of catchment vs system or 07:00–08:00 vs 07:00–10:00 or conditional vs unrestricted rescue or treatment-cleared vs pair-cleared counts, or mismatch between Main Text, Figure Legends, and SI Tables 1–9.
2. **Script Hygiene & Reproducibility**:
   - Inspect `paper_v8_ns/build_canonical_metrics.py`, `paper_v8_ns/build_si_tables.py`, and `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py` to confirm ZERO hardcoded absolute local paths (e.g., `E:\`, `C:\`, `/home/`), ZERO hand-typed result arrays, and clean relative-path execution.
3. **Formal Proofs & Accounting Contract**:
   - Inspect `FormalV8RouteDLaws.lean` to confirm all 8 theorems listed in Supplementary Note 6 match exact theorem names, mathematical statements, and have zero `sorry` or non-standard axioms.
   - Verify PM10 vs PM2.5 labeling across both Manuscript and SI (HBEFA4 exhaust particulate mass must strictly be labeled PM10, never equated with PM2.5).
4. **Scientific Integrity & Scope Overclaim Check**:
   - Verify every negative confirmatory result is preserved honestly without cherry-picking (GRG-H failing 4 strict dominance criteria, single-cycle phase extension below 50% and −89.1% unrestricted, Stage 2A/2B 0/198 service-collapse onset slices, Stage 2C continuous prediction failure & 95.6% controller replacement vs p=0.4165 certification, Stage 3A 19.8x hybrid scope & 5/24 convergence & unresolved full-day sham, Stage 4 37.3% omega* identification).
   - Flag any remaining internal code/run/corridor jargon or ungrounded claims in Manuscript or SI.

OUTPUT FORMAT (in English):
- Start with `VERDICT: PASS | WARN | FAIL` and exact counts `P0 = <n>, P1 = <n>, P2 = <n>`.
- Provide an itemized table of ALL mismatches or defects found (severity P0/P1/P2, file:line, manuscript claim, exact raw-ledger value, required exact fix).
- Provide a concise verification ledger summarizing the exact checks executed and passed.
