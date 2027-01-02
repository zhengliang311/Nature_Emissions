You are fixing verified script, figure, and PDF-build P1/P2 defects identified by our zero-context scientific audit (`workflow/04_revise/batch_001_v8_ns_analysis_draft_and_audit/02_codex_verify.md`).

STRICT FILE SCOPE GUARDRAIL (HARD INVARIANT):
- Do NOT edit `paper_v8_ns/MANUSCRIPT_NATURE_SUSTAINABILITY.md`, `paper_v8_ns/SUPPLEMENTARY_INFORMATION.md`, or `paper_v8_ns/MANUSCRIPT_CLAIM_MAP.json`! Gemini Neon owns all manuscript/SI prose edits.
- Edit ONLY Python scripts (and regenerate `CANONICAL_MANUSCRIPT_METRICS.json`, `SI_TABLES_GENERATED.md`, and affected figures/Source Data workbooks in `workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_figures/`):
  1. `paper_v8_ns/build_canonical_metrics.py`
  2. `paper_v8_ns/build_si_tables.py`
  3. `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py` (and `tests/test_v8_8_stage4.py` if adding tests)
  4. `paper_v8_ns/build_pdfs.py` (NEW clean XeLaTeX publication PDF compiler)

TASKS TO COMPLETE (ALL MUST PASS VERIFICATION):

1. **Fix `paper_v8_ns/build_canonical_metrics.py`** (Audit P1-08, P1-31, P1-32):
   - Zero hand-typed result literals anywhere (remove `+ 11`, `600`, `960`, `8`, hardcoded protocol constants where derivable from ledgers).
   - Fix `catch_ci025_kg`/`catch_ci975_kg` to read `nb["catchment_complete"]["mean_ci95"]` instead of `ci95`, and fix `grgh_residual_sensitivity_kg` to read `pairwise["grg_h_v8"]["no_eco"]["residual_demand_bounds"]["symmetric_delta_upper_kg"]` (plus `symmetric_delta_upper_mean_ci95_hi_kg` or exact key in JSON).
   - Derive `stage1b` original vs corrected reconciliation counts directly from `STAGE1B_V4_FINAL_1235_RUNS.csv` (`v1_fixed_pass`, `v1_clearance_pass`, `v1_joint_pass`, `v2_fixed_pass`, `v2_clearance_pass`, `v2_joint_pass`, `n_pairs_total=1170`, `n_active_arms=18`).
   - Derive `stage1c.n_runs` strictly from `s1c["n_runs"]` (`592`, NO `+ 11`), plus `idm_adverse_grgh_krauss_kg` and `idm_adverse_grgh_idm_kg`, plus `cond_phase_ext_n_improved` / `pooled_num` / `pooled_den` if present.
   - Derive `stage0b` Hamburg full movement-day (`p`), controller-day (`p`), no-delayed-reporting linear (`p`) and `>=3s` threshold (`odds_ratio`, `p`, `ci95`), full `>=3s` threshold (`odds_ratio`, `p`, `ci95`), AND refit/compute or extract the 6-weekday subset (`n_risk=439484`, `n_events=9164`, `p=0.2985`) directly from the archived Hamburg risk dataset if present in `05_experiment_runs/stage11_v8_route_d/stage0b_empirical/hamburg_frost_14d_ampeak/`; derive NGSIM audited (`250`), eligible clean (`124`, startup `76`, saturated `48`), lane-change (`57`), blocked (`10`), censored (`83`) directly from `V8_0_NGSIM_250_AUDIT_VERIFIED.csv`; derive Paris high-pressure count (`48`) and total (`1737`).
   - Derive `stage2c.munich_isolated_native_runs` from `STAGE2C_MUNICH_TABLE.csv` (`len(rows) * 5` or actual run count), `munich_sim_gp_gap_kg` & `munich_sim_gp_gap_ci025_kg`/`ci975_kg`, `bologna_grgh_collapses` (`20`), `bologna_gp_collapses` (`21`), `r_star_threshold` (`1.0`) and `min_cdr_threshold` (`0.99`) from locked prediction JSONs.
   - Derive `stage3a` exact 135-run mode counts (`two_way_closed_loop`, `feedback_disabled_ablation`, `one_way_ablation`, `tvn_id1_sham`), `qualified_decisions_36` (`0`), AND `sham_24h_t` (`F/R/A` limits & max-abs & `raw_exceeds_max_abs_24h_36`) directly from `STAGE3A_CROSS_SCALE_DECOMPOSITION.csv`.
   - Derive `stage3b` (`s3b["n_jobs"]`, compliance count `720`, electrification count `300`, overlap `60`, censored-hold panel summary from `stage3b_results` if present: `332` ambiguous, `16` GlidePath unsafe, `4` pure_red unsafe) and `stage4.effective_vulnerable_weight` (`0.34398...`), `lean4_theorems` (counted programmatically from `FormalV8RouteDLaws.lean`), and `protocol` constants cleanly.
   - Run `python paper_v8_ns/build_canonical_metrics.py` and verify exit 0.

2. **Fix `paper_v8_ns/build_si_tables.py`** (Audit P0-03, P0-04, P0-05, P1-11, P1-12, P1-13, P1-14, P1-17, P1-18, P1-20, P1-21, P1-25, P1-29, P1-32, P2-11):
   - Zero literal counts (`24/18` etc.): derive active site counts and run counts directly from JSON/CSV.
   - Table 1: distinguish `18 active controllers + 1 untreated baseline (1,170 paired comparisons across 1,235 runs)` and clarify `1,235/1,235 under corrected active-boundary reconciliation (both fixed and clearance windows) vs 1,143/1,235 jointly under original reconciliation`.
   - Table 2: rename `Sham phase extension` -> `Matched no-op control (original advisory window; identical to treatment across 40/40 pairs)`; add a row for IDM vs Krauss on the 3 adverse sites showing GRG-H reversal (`−201.2` Krauss vs `+2.6` IDM kg).
   - Table 3: fix demand range `d ∈ [0.70, 1.30]` (step 0.06), state `6 baseline + 144 penetration + 48 headway = 198 synthetic slices`, fix hysteresis queue unit to **`queued vehicles`** (not `veh-s`, optionally noting `8,275.8 veh-s/cycle`), and note `16 excluded Berlin surface slices (480 runs, 67 invalid pairs)` separately.
   - Table 4: include Bologna GRG-H collapses (`20/60`) in Part A; include signed non-additivity gap and 95% CI in Part B (`−6,736.1 kg [−20,287.0, +3,336.5]`).
   - Table 5: clarify `135 total runs = 45 two-way closed-loop (36 treatment + 9 untreated) + 45 feedback-disabled + 36 one-way + 9 sham`, label `36-h operational horizon (144 quarter-hours, zero added transit factor)`, and note 24-h sensitivity limits (`28.7 / 228.3 / 550.7 t`) and `0/36` qualified directional decisions.
   - Table 6: clarify `960 = 720 compliance + 300 electrification − 60 shared (all 300 electrification runs cleared; 3 compliance runs retained unfinished demand)` and label `HBEFA4 PM₁₀ (exhaust + non-exhaust)`.
   - Table 9: label Hamburg as `8 consecutive winter mornings (21–28 Dec, incl. 2 weekend days)`, add rows/stats for controller-day `p = 0.0771`, delayed-report excluded `p = 0.2542`, 6-weekday refit `p = 0.2985`, and `≥3 s` detector threshold (`OR = 1.82`, controller-day `p = 1.0×10⁻⁵`; no-delayed `OR = 1.46`, `p = 0.0007`); label NGSIM as `250/250 audited classifications (124 eligible clean crossings: 76 startup, 48 saturated; 57 lane-change, 10 blocked, 83 censored)`; specify Paris `48/1,737` arcs and peak-hour `q90` / all-hour `q99.5` (noting 4 sparse NYC 1-hour units).
   - IMPORTANT: Do NOT overwrite `SUPPLEMENTARY_INFORMATION.md` directly (only write `paper_v8_ns/SI_TABLES_GENERATED.md` for now — remove or gate auto-splice behind `--splice-si` CLI flag so Neon controls when `SUPPLEMENTARY_INFORMATION.md` is updated!).

3. **Fix `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py`** (Audit P1-19, P1-32, P2-07):
   - **Fig. 6c (`P1-19`)**: Plot **comparable 24-corridor total estimands** on the same axis: compare the **sum of 24 isolated corridor deltas** (`sum_isolated_deltas_kg` in kg or t, e.g., GlidePath `+6,615 kg`, GRG-H `+807 kg`, Certified GRG-H `+541 kg`) directly against the **simultaneous 24-corridor total** (`−121 kg`, `−77 kg`, `−71 kg` with 95% CIs) using a clean continuous `symlog` / `asinh` axis (and optional clean annotation of isolated per-site means `+276`, `+34`, `+23 kg`), so the two plotted series share the exact same 24-corridor total unit! Update `Source_Data_Fig6.xlsx` sheet for 6c to store both `isolated_mean_kg`, `isolated_sum_24_kg`, `simultaneous_total_kg`, and `non_additivity_gap_ci95_kg`.
   - **Fig. 1h (`P2-07`)**: Export the actual corridor identifier (e.g., `berlin_mitte_c01`) instead of `catchment_sha256` into `Source_Data_Fig1.xlsx`, and verify Fig. 1h legend/title clearly reflects 5 GlidePath trajectories through 08:30 clearance cap.
   - **Hardened `audit_claims` (`P1-32`)**: Expand `_PM_FINE` regex to ALSO detect LaTeX-formatted `\mathrm{PM}_{2.5}`, `PM_{2.5}`, `PM_2.5` (not just plain `PM2.5` / `PM₂.₅`). Keep all existing tests passing and add unit tests in `tests/test_v8_8_stage4.py`.
   - Re-run `pytest tests/test_v8_8_stage4.py` and re-generate all figures + Source Data workbooks into `workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_figures/` (verify 0 UserWarnings / overlaps / clipping at 100 & 300 DPI!).

4. **Create `paper_v8_ns/build_pdfs.py`** (clean XeLaTeX publication PDF compiler using installed MiKTeX `xelatex` + PyMuPDF `fitz`):
   - Reads `paper_v8_ns/MANUSCRIPT_NATURE_SUSTAINABILITY.md` and `paper_v8_ns/SUPPLEMENTARY_INFORMATION.md`.
   - Strips all `<!-- claim:... -->` and `<!-- BEGIN/END_... -->` HTML comments before typesetting.
   - Cleanly translates Markdown formatting (`#`/`##`/`###`, `**bold**`, `*italic*`, `` `code` ``, Unicode superscripts `¹⁻³` / subscripts `₂`/`₁₀`/`ₓ` / math symbols `−`, `×`, `≥`, `≤`, `β`, `Δ`, `ω`, `Π`, `ε`, `α`, `η`, `→`, display `$$...$$` and inline `$...$`, Markdown tables via `longtable` + `booktabs` with auto-sized wrapped columns so ZERO Overfull hboxes occur, numbered References list, and clickable `hyperref` URLs).
   - Embeds all 6 publication 300-DPI Figures (`Fig1`–`Fig6` from `workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_figures/Fig*.png` via relative paths!) cleanly at the end of the Main Manuscript (or right beside Figure Legends, one full-width figure per clean page with its legend directly underneath, standard *Nature Sustainability* submission manuscript layout!).
   - Typesets clean *Nature Sustainability* aesthetic with XeLaTeX (`Cambria` or `Georgia` serif body + `Calibri`/`Arial` sans headings, clean running header/footer with page numbers, crimson/slate accent rule under title, clean abstract box/rule, generous margins, 0 undefined references, 0 missing glyphs).
   - Outputs:
     - `paper_v8_ns/MANUSCRIPT_NATURE_SUSTAINABILITY.pdf`
     - `paper_v8_ns/SUPPLEMENTARY_INFORMATION.pdf`
     - `paper_v8_ns/MANUSCRIPT_REVIEW_150DPI.pdf` (lightweight 150-DPI JPEG-recompressed review copy ~2–4 MB built via `fitz` for Web upload!)
     - `paper_v8_ns/pdf_preview_jpg/ms_p01.jpg` ... and `si_p01.jpg` ... (100-DPI JPEGs at quality 75 rendered via `fitz` for chunked visual QA!).
   - Test `python paper_v8_ns/build_pdfs.py` on the current `.md` files to verify exit 0, zero XeLaTeX fatal errors, zero missing Unicode glyphs (`Missing character:` check in `.log`), and clean page counts!

Verify everything cleanly (`build_canonical_metrics.py`, `build_si_tables.py`, `pytest tests/test_v8_8_stage4.py`, figure rebuild, and `build_pdfs.py`) and report concise verification receipts.
