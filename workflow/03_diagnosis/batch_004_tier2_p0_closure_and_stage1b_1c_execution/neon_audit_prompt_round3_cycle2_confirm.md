# Final Independent Read-Only Confirmation Audit — Round 3 Cycle 2 (`v8_0`–`v8_5`)

You are an independent **read-only** forensic auditor (`gpt-6.3-astra @ ultra`). Do NOT modify any files.
Verify cleanly whether ALL 10 findings recorded in `workflow/03_diagnosis/batch_004_tier2_p0_closure_and_stage1b_1c_execution/02d_round3_codex_readonly_audit.md` (`P0-01`..`P0-05`, `P1-01`..`P1-04`, `P2-01`) are now completely closed at local `HEAD`, plus check the 1-line short-lane emergency-stop clamp (`or current.pos <= .01`) at `v8_2_catchment_observer_and_runner.py` (added after live Slurm canary `t50304` caught vehicle `209055` clamped at `pos=0.0` on `0.73 m` lane `29277836#1_1`).

## Verify Each Item Specifically (Line-by-Line + Targeted In-Memory Counterexamples)
1. **P0-01 (`v8_2`)**:
   - Confirm wrong-lane electricity transfer under `+1 Wh / -0.999 Wh` regeneration is now REJECTED by BOTH `V1` and `V2`!
   - Confirm emergency-stop audit requires kinematic emergency deceleration `(previous.speed - speed) / dt > 4.5`, cannot mask unrelated wrong-lane errors, AND `tripinfo_conservation` checks per-vehicle conservation (`max_vehicle_rel_error <= 0.002`, `n_vehicles_failed == 0`)!
2. **P0-02 (`v8_2`, `v8_3`, `v8_4`, `v8_5`)**:
   - Confirm warmup reservoir removal (`removed_before`) preserves exact `D = A + R + W + reservoir_removed` (`residual == 0`).
   - Confirm `v8_4` and `v8_5` enforce `cohort_conservation_ok`.
   - Confirm `v8_3` residual unfinished-demand bounds prevent a 95%-completion panel from claiming `FORK1_PASS` when unfinished residual can flip dominance.
3. **P0-03 (`v8_3`)**:
   - Confirm incomplete candidate sets (e.g., 12 comparators + `grg_h_v8`, omitting `grg_v8`/`pure_red_storage_v8`/challengers without `--prior-phase1-summary`) return `INCOMPLETE_EVIDENCE` (NOT `FORK2_ELIGIBLE`), and missing run files return `INCOMPLETE_EVIDENCE` cleanly.
4. **P0-04 (`v8_4`, `v8_2`)**:
   - Confirm transient deficit (`4 s` vanishes at `8 s` before `t_q = 30 s`, late `89 s` crossing) returns `eligible == 0, passed == False`.
   - Confirm strict temporal precedence (`<`), strict sham bound (`abs(sham) < 0.15 and abs(sham) < 0.25 * rho`), and exact MFD bin-mean `W_uninserted`.
5. **P0-05 (`v8_5`)**:
   - Confirm occupied-loop timing extends green past `minDur`, continuous phase-ring propagation advances subsequent phase starts, and 1-second time-ordered storage integration gives `peak_upstream == 5` for 5 post-green arrivals.
6. **P1-01..P1-04 & P2-01 (`v8_0`–`v8_5`)**:
   - `P1-01`: `job_fingerprint` hashes referenced input files + `export_event_trace` existence.
   - `P1-02`: `grg_h_v8` strictly respects $\mathcal{G}_i^H(t) = \mathcal{G}_i^{\mathrm{GRG}}(t)\,\mathbf{1}\{L_m(t)=0\}$ (abstains at 14/15 occ) and advances latch state on empty movements.
   - `P1-03`: patient-zero panel matches `mitte_c01/1003,1005` and exports compact per-step advisory trace.
   - `P1-04`: Paris `_paris_days` uses `limit=-1` with NO `offset`.
   - `P2-01`: `V8_1_QUALIFICATION_684.json` exists with all 19 strategies (`grg_h_v8` included) and `v8_5` loads it cleanly.

## Output Format (English Only)
Concise table of all 10 items (`CLOSED` / `OPEN`), exact `file:line` citations, explicit counts `P0 = <N>`, `P1 = <N>`, `P2 = <N>`, and verdict (`PASS` if `P0 == 0 and P1 == 0`, else `FIX_REQUIRED`).
