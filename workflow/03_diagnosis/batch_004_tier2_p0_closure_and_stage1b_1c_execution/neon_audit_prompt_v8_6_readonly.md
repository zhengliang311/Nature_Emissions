# Independent Read-Only Forensic Audit — Stage 2C Prospective Validation (`v8_6_stage2c_prospective.py`)

You are an independent **read-only** forensic auditor (`gpt-6.3-astra @ ultra`). Do NOT modify any files.
Inspect `scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py` and `scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py` line by line against `workflow/03_diagnosis/batch_004_tier2_p0_closure_and_stage1b_1c_execution/neon_astra_harness_v8_6_prospective.md` and `workflow/03_diagnosis/batch_002_stage0b_open_data_and_stage1a_grg_rebuild/03_web_pro_round2_review.md` §2.2.

## Audit Checklist
1. **Zero Treatment Leakage**: Confirm `freeze-predictions` rejects ANY Munich/Bologna run with `strategy != "no_eco"`, checks `catchment_sha256`, `within_0_2_percent`, and `cohort_conservation_ok`, and never tunes the analytical threshold `R* = 1.0` on outcome data.
2. **Pre-Treatment Cryptographic Seal**: Confirm `build-treatment-manifest` fails closed if `STAGE2C_PROSPECTIVE_PREDICTIONS_LOCKED.json` is tampered with or `--git-commit-sha` is not a valid 40-char hex SHA.
3. **Certification Rule & Comparators**: Verify `I_j^a = 1{U_0.95(R) < 1.0, baseline clears (CDR >= 0.99 all seeds), supported}`, separate `prediction_coverage` vs `deployed_coverage`, exact evaluation over ALL originally eligible catchments (abstentions = 0 delta), coverage-matched random withholding + permutation test, scalar-saturation certification, and simultaneous overlapping deployment trials.
4. **Statistical & Negative-Control Rigor**: Verify Bologna static-signal negative control (`Pi_4 == 0`), overlap-cluster block bootstrap, `AUROC >= 0.85` identification guard (`>= 3` collapse & `>= 3` non-collapse), and `INTEGRITY_HOLD` / `INCOMPLETE_EVIDENCE` fail-closed verdicts.
5. **Python 3.10 Compatibility**: Confirm zero Python 3.11+ only APIs (`file_digest`, etc.) so `v8_6` runs cleanly on HPC Python 3.10.

## Output Format (English Only)
Concise findings table with exact `file:line` citations, explicit counts `P0 = <N>`, `P1 = <N>`, `P2 = <N>`, and verdict (`PASS` if `P0 == 0 and P1 == 0`, else `FIX_REQUIRED`).
