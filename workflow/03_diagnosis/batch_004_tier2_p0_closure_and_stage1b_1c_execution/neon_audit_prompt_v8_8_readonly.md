# Independent Read-Only Forensic Audit — Stage 4 (`v8_8_stage4_sustainability_and_figures.py` & `FormalV8RouteDLaws.lean`)

You are an independent **read-only** forensic auditor (`gpt-6.3-astra @ ultra`). Do NOT modify any files or run simulations.

Audit these newly built Stage 4 files against `workflow/03_diagnosis/batch_004_tier2_p0_closure_and_stage1b_1c_execution/neon_astra_harness_v8_8_stage4.md` and `02_execution_plan/PAPER1_V8_NS_MASTER_PLAN_AND_SLURM_PIPELINE_20261228.md`:
1. `scripts/stage11_v8_route_d/lean4/FormalV8RouteDLaws.lean`
2. `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py`
3. `scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py`

## Check Strictly (Line-by-Line + In-Memory Probes)
1. **Lean 4 Proofs (`FormalV8RouteDLaws.lean`)**: Verify all 7 laws match the exact paper formulas (`AMF`, cordon substitution, GRG non-acceleration + GRG-H refinement, critical demand boundary $d_{\mathrm{crit}}$, break-even $\omega^* = b/(b+l)$ with sign flip theorems, signed net electricity conservation, scored cohort conservation) with ZERO `sorry`, ZERO `admit`, ZERO custom axioms.
2. **2025–2050 Sustainability Ledger & $\omega^*$ (`compute-sustainability-ledger`)**:
   - Verify exact units (`10^-12` for Mt CO2e from vkm × g/km, `10^-9` for TWh from vkm × Wh/km or check exact Wh/km vs kWh/km unit consistency!, `10^-3` for TWh × g/kWh -> Mt CO2e!). CHECK EVERY UNIT CONVERSION WITH EXTREME CARE!!
   - Verify fail-closed rejection on upstream `INTEGRITY_HOLD` / `CENSORED_HOLD`.
   - Verify partial-identification bounds $\Delta C_t^{\min/\max}$ actually use the empirical 4-city exposure vertices without inventing data, and verify $\omega^*$ handles $b \le 0$ or $l \le 0$ edge cases cleanly without silent NaNs or invalid probabilities.
3. **FASTSim 3.1.0 Verification (`verify-fastsim-drive-cycles`)**: Verify real `fastsim 3.1.0` execution, sign concordance check, and no silent fallback masking errors.
4. **Figures 1–6 & Source Data (`build-source-data-and-figures`)**: Verify ZERO hard-coded scientific outcomes, ZERO clipped outliers, ZERO omitted arms (all 19 arms retained in Fig. 4 & Source Data), and fail-closed on `INTEGRITY_HOLD` inputs.
5. **Claim-to-Ledger Auditor (`audit-manuscript-claims`)**: Test adversarial bypasses (wrong denominator phrase, slightly out-of-tolerance number, PM2.5 mislabeling, forbidden code tokens, `INTEGRITY_HOLD` ledger).
6. **Python 3.10 Compatibility & Frozen-File Integrity**: Verify zero edits to `v8_0`–`v8_7`.

Classify every genuine issue as **P0**, **P1**, or **P2**. Reply concisely in English with exact line citations.
