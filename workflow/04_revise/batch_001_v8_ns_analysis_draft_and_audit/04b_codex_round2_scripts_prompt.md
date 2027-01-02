You are executing Round 2 script, figure, table, and XeLaTeX PDF upgrades to close ALL verified code/figure/ledger P0/P1/P2 findings from our two independent Tier-S peer reviews (`workflow/04_revise/batch_001_v8_ns_analysis_draft_and_audit/03b_kill_argument_gpt.md` and `workflow/04_revise/batch_001_v8_ns_analysis_draft_and_audit/attachments/EcoDriving_V8_Blind_Review.md`) and our local 38-page Visual QA.

STRICT FILE SCOPE GUARDRAIL (HARD INVARIANT):
- Do NOT edit `paper_v8_ns/MANUSCRIPT_NATURE_SUSTAINABILITY.md`, `paper_v8_ns/SUPPLEMENTARY_INFORMATION.md`, or `paper_v8_ns/MANUSCRIPT_CLAIM_MAP.json`! Gemini Neon owns all manuscript/SI prose edits.
- Edit ONLY Python scripts (and regenerate `STAGE4_SUSTAINABILITY_LEDGER.json`, `STAGE4_2025_2050_PATHWAYS.csv`, all 6 Figures + 6 Source Data Excel workbooks in `workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_figures/`, `CANONICAL_MANUSCRIPT_METRICS.json`, and `SI_TABLES_GENERATED.md`):
  1. `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py` (and `scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py`)
  2. `paper_v8_ns/build_canonical_metrics.py`
  3. `paper_v8_ns/build_si_tables.py`
  4. `paper_v8_ns/build_pdfs.py`

REQUIRED UPGRADES (ALL MUST BE DETERMINISTIC, RELATIVE-PATH, ZERO HAND-TYPED RESULTS):

1. **`scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py`** (rebuild Stage 4 ledger + ALL 6 figures + ALL 6 Source Data Excel workbooks!):
   - **P0-07 (Fig. 2g SUMO `-3,600 s` initialization-sentinel fix)**:
     - Detect and exclude never-previously-detected initialization sentinel rows where `abs(t_gap - (t_phase_end + 3600.0)) < 1e-3` (217 of 3,830 detector rows, including 34 under confirmed gap-out endings) from the Fig. 2g scatter plot so Fig. 2g shows ONLY physically observed detector gap durations!
     - Verify programmatically and record in `Source_Data_Fig2.xlsx` that `0/371` confirmed gap-out endings relied solely on initialization-valued detectors, alongside exact raw vs observed-only row counts.
     - Also clean Fig. 2 visual polish: replace raw matplotlib `1e6` offset on 2a/2c/2f with clean `× 10⁶` formatting; thin 2g x-ticks cleanly (every 2,000 s) so ticks are uncrowded; clarify 2e label as equal-site mean precedence (`93.3%` equal-site vs `38/40` pooled).
   - **P1-01 & P1-13 (Stage 4 System-Boundary 2025–2050 Climate Sensitivity + Fig. 5 Upgrade)**:
     - Inside `v8_8` Stage 4 (`build_stage4_ledger` / equivalent subcommand), compute and archive BOTH the primary **catchment-boundary** 2025–2050 pathways/paired contrasts AND the matched **system-boundary sensitivity** (`system_boundary_sensitivity` key in `STAGE4_SUSTAINABILITY_LEDGER.json`, using the exact same 4 clean Berlin corridors, 120 endpoint runs, same untreated catchment-km denominator, same 34.4% exposure weights, same fixed non-passenger residual, same seed `20261229` and 10,000 hierarchical paired bootstrap draws, substituting archived system-wide CO₂/electricity contrasts for catchment contrasts!). Verify `APS × central_ev` reproduces `GlidePath +11.68 [−1.43, +23.01]`, `GRG-H +0.30 [−8.08, +6.82]`, paired `GRG-H − GlidePath = −11.38 [−22.18, +2.49]` (`94.85%` favorable, `0/9` intervals excluding zero)!
     - Upgrade **Fig. 5** cleanly:
       - Make Panels 5c–d clearly legible (e.g., show EV trajectories with explicit shaded grid-pathway range or legend for STEPS/APS/NZE, AND replace one redundant trajectory view or add a clean inset/paired bar strip comparing **catchment vs system-boundary paired GRG-H − GlidePath 2025–2050 cumulative contrast** with 95% CIs across the EV pathways so the central boundary-sensitivity finding is immediately visible!);
       - Fix Panel 5h last x-tick from ASCII `>=10` to Unicode `≥10`;
       - Export full catchment AND system-boundary paired contrasts into `Source_Data_Fig5.xlsx`.
   - **Other Figure Visual Polish (Figs. 1, 3, 4, 6)**:
     - **Fig. 1**: Panel 1a title en-dash `(07:00–10:00)`; Panel 1h sentence-case subtitle `"Through 08:30 clearance cap"` (distinguishing 08:30 tournament vs 10:00 metropolitan clocks); Panel 1c label `"Capped follow-up CO₂"` (not claiming 100% completion).
     - **Fig. 3**: Annotate Panel 3b cleanly with `"0 collapses observed (d ≤ 1.30)"`; tighten Panel 3a colorbar gap cleanly.
     - **Fig. 4**: Replace raw scientific asinh ticks (`-1.76e+03`, `4.01e+03`, ASCII hyphen) on Panels 4a & 4c with clean round comma-formatted Unicode minus ticks (matching Fig. 6c's crisp style!).
     - **Fig. 6**: Label blue points `"All sites, isolated"` on Panel 6c; replace `"Permit"` with `"Verify for deployment"` in Panel 6e decision matrix (`03b_kill_argument_gpt.md` §2.4).
   - Run `pytest scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py` (update/add tests for Fig. 2g sentinel filtering and Stage 4 system-boundary sensitivity!), re-run Stage 4 ledger generation, and regenerate ALL 6 figures + 6 Source Data workbooks with ZERO UserWarnings, ZERO overlaps, ZERO clipping at 100 and 300 DPI!

2. **`paper_v8_ns/build_canonical_metrics.py`** (add ALL newly needed verified metrics deterministically from ledgers — ZERO hand-typed numbers!):
   - `stage1b`: Berlin 13-corridor GlidePath advisory-hour vs capped follow-up catchment (`+29.5 → +71.3`, `58.5%`) & system (`+40.2 → +116.0`, `65.3%`) late shares; leave-one-corridor-out excluding `berlin_mitte_c01` (`−21.91` catch, `−30.83` sys) & count of corridors with negative GlidePath catchment mean (`9/13`); `grg_h_v8` system 95% CI (`mean_ci95`).
   - `stage1c`: All 6 site-level **finite-storage physical timing contrasts** (`native_finite − replay_finite`: Mitte 1 `+485.1`, Arterial 2 `+223.8` with seed median `−17.0` and `2/10` positive seeds, Mitte 2 `−7.5`, Arterial 4 `−637.8`, Arterial 6 `+45.9`, Arterial 3 `−26.3`, adverse 3-site mean `+233.8`, 6-site mean `+13.9`); unrestricted pooled queue rescue (`−26.53%`, 40 pairs); Mitte 1 share of eligible denominator (`81.28%`); strict single-cycle removal gate (`31.5%`, `n=9`); slot-recovery eligible count (`1`); Fig. 2g observed vs initialization-sentinel counts (`3,613` observed, `217` sentinel, `34` sentinel under gap-outs, `0` gap-out endings relying solely on sentinels).
   - `stage2ab`: Min analytical load at `d=0.70` (`1.136`), crossing directions (`115` neg→pos, `19` pos→neg), untreated-only ramp hysteresis (`+76.87` veh, `+12.66 kg` CO₂, `p=0.0078`).
   - `stage2c`: Exact pre-lock (`120` Munich, `60` Bologna, `180` total) vs post-seal (`610` Munich, `355` Bologna, `965` total, `880` active treatments, `85` matched controls) counts; Munich isolated-sum 95% CI (`[−3,665.3, +20,308.8]`); reversed-order controller replacement share (`91.3%`); simultaneous `GRG-H − GlidePath` (`+44.0 kg`); Munich exterior mean (`+277.6 kg`); Munich GRG-H system Spearman (`+0.502`); Bologna plain-red AUROC (`0.869`); `6/7` GlidePath collapse sites passing screen.
   - `stage3a`: 2 collision-free F seeds pooled late share (`94.89%`), final 15-min mean contribution (`+503.6 kg`), exact collision-teleport breakdown (`5` scored / `3` warm-up across `24` required R/A arms; `1` scored / `2` warm-up inside `14` scaled-baseline failures), `1/3` GRG-H rerouting converged & safety-clean both sides.
   - `stage4`: Full **system-boundary 2025–2050 sensitivity** (`APS × central_ev` GlidePath `+11.68 [−1.43, +23.01]`, GRG-H `+0.30 [−8.08, +6.82]`, paired `−11.38 [−22.18, +2.49]`, `prob_fav = 0.9485`, `fav_scenarios = 0`, point range `−15.90` to `−8.29`); GRG-H stable ICE passenger (`+0.1356`) vs non-passenger (`−0.1477 g/km`); Hamburg `>=2 s` OR (`1.96`) and `[2,3)` bin OR (`1.49`).

3. **`paper_v8_ns/build_si_tables.py`**:
   - **Table 1**: Add `System 95% CI` and concise leave-one-corridor-out note (GlidePath without Mitte 1: `−21.9 kg` catch / `−30.8 kg` sys, reducing `9/13` corridors).
   - **Table 2**: Add **Part A — Physical Finite-Storage Signal-Timing Contrasts (`Native Δ`, `Replay Δ`, `Native − Replay`)** for all 6 sites + adverse 3-site mean (`+233.8 kg`) + 6-site mean (`+13.9 kg`) BEFORE the diagnostic 4-term reservoir table; add `unrestricted pooled (−26.5%, n=40)` and `strict removal gate (31.5%, n=9)` and `slot-recovery (n=1 eligible)` rows!
   - **Table 3**: Add analytical load min `1.136`, crossing directions (`115` neg→pos / `19` pos→neg), and untreated-only ramp hysteresis (`+76.87` veh, `+12.66 kg`).
   - **Table 4A**: Expand to **ALL 16 controller × city × outcome prediction tests** (clearly noting `overlap-cluster rank CI unavailable` due to single connected cluster per city, Munich GRG-H system Spearman `+0.502`, Bologna plain-red AUROC `0.869`).
   - **Table 4B**: Include **all 7 Munich policies + isolated-sum 95% CIs + signed non-additivity gaps & CIs** (and `GRG-H − GlidePath` isolated `−5,808.0 kg` vs simultaneous `+44.0 kg`).
   - **Table 5**: Add exact collision/teleport subset note (`1` scored / `2` warm-up inside `14` scaled-baseline failures; `5` scored / `3` warm-up across all `24` required R/A arms; `0/36` eligible directional decisions; `1/3` GRG-H R converged and clean both sides).
   - **Table 7**: Add **System-Boundary 2025–2050 Sensitivity columns** (`Paired GRG-H − GlidePath system-boundary [95% CI]`, `Favorable %`) right alongside the primary catchment columns across all 9 scenarios!
   - **NEW Supplementary Table 10**: Compact structured comparison of all four implemented literature benchmark families (SPaT-GLOSA, GlidePath-inspired EAD, Queue-EAD, Nonlinear Eco-MPC) plus GRG / GRG-H versus published prototypes (input signals, signal-prediction method, longitudinal solver, key deviations).

4. **`paper_v8_ns/build_pdfs.py`** (fix ALL 4 SI Visual QA P1s + P2-01/P2-02!):
   - Fix **SI Tables 3, 4, 7, 9 alignment/gutter P1s**: use proper right-aligned `\raggedleft\arraybackslash` inside wrapped numeric/CI `p{...}` columns (never mixed left-aligned line 1 + right-aligned line 2!), left-align multi-line text/count columns (`Observations`, `95% CI / test statistic`) with generous `@{\hspace{8pt}}` inter-column gutters so adjacent columns never visually abut!
   - Fix **P2-01**: Number displayed equations in Main Methods (`(1)`, `(2)`, ...) cleanly!
   - Fix **P2-02**: Ensure clean math font configuration (`unicode-math` or standard Latin Modern Math without broken delimiter ToUnicode mappings) so `fitz` text extraction of `MANUSCRIPT_NATURE_SUSTAINABILITY.pdf` produces **ZERO Unicode replacement characters (`\ufffd`)**! Verify programmatically via `fitz`!
   - Fix **URL line breaks**: Enable clean `\UrlBreaks` / `xurl` so Data/Code Availability and Ref 10 DOI never split mid-word awkwardly; keep `(branch main)` consistently styled.
   - Re-run `build_canonical_metrics.py`, `build_si_tables.py`, `pytest`, and verify `build_pdfs.py` works cleanly (leave `.md` prose files untouched for Neon!).

Report exact verification receipts for every item upon completion.
