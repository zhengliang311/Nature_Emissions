# Final Targeted Read-Only Confirmation — `P0-01` & `P0-02` (`HEAD` Sign-Off)

You are an independent **read-only** forensic auditor (`gpt-6.3-astra @ ultra`). Do NOT modify any files.
In `workflow/03_diagnosis/batch_004_tier2_p0_closure_and_stage1b_1c_execution/02f_round3_cycle2_codex_readonly_audit.md`, 8 of 10 findings were already confirmed `CLOSED`, leaving ONLY two targeted edge cases (`P0-01` uncorrected sibling-lane dilution in `v8_2`, and `P0-02` full-comparator mean+median residual sensitivity in `v8_3`).

Verify strictly at current `HEAD`:
1. **`P0-01` (`v8_2_catchment_observer_and_runner.py`)**: Run the exact Berlin split-edge `312651886#2` counterexample (2 mg transferred from lane 0 to lane 1 + 3,000 mg emergency-stop correction on lane 2, zero vehicle lifetime error, zero corrected-lane error) in memory and confirm `within_0_2_percent_v2 == False` with `max_uncorrected_sibling_rel_error == 2.0`.
2. **`P0-02` (`v8_3_batch_worker_and_tournament.py`)**: Run BOTH exact 1,235-run 95%-completion synthetic counterexamples (1 kg GRG advantage over `pure_red_v8`, and `-60 kg` untreated median CI upper bound flipping to `+2 kg`) in memory and confirm BOTH fail `residual_bounds_preserve_dominance` and do NOT receive `FORK1_PASS`, while full 100%-clearance dominance still passes cleanly.

## Output Format (English Only)
Concise verification table (`P0-01`, `P0-02`), exact `file:line` citations, explicit final counts across all 10 items (`P0 = <N>`, `P1 = <N>`, `P2 = <N>`), and verdict (`PASS` if `P0 == 0 and P1 == 0`, else `FIX_REQUIRED`).
