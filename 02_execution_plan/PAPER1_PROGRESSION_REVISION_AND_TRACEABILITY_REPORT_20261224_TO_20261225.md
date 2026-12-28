# Paper 1 Progression, Revision & Traceability Report (`1afda59` → V6, `2026-12-24` to `2026-12-25`)

**Baseline Git commit:** `1afda59` (V5 submission package, `2026-12-24`)  
**Trigger:** Second 22-page independent forensic review (`02_execution_plan/PAPER1_NS_V5_INDEPENDENT_REVIEW_20261224.md`) + author editorial directive demanding elevated conceptual abstraction, Berlin-as-primary-battleground architecture, clear first-principles physical definitions for every mathematical symbol, and zero tolerance for misreported counts or code–text discrepancies.  
**Master plan executed:** `02_execution_plan/PAPER1_V6_MASTER_REMEDIATION_PLAN_AND_PIPELINE_20261225.md`

---

## 1. Chronological Execution & Verification Trail

1. **Read-Only HPC Forensic Audit Across All 2,700 Raw Runs + M-01 `.net.xml` (`stage9_hpc_forensic_extract.py`)**
   - Executed directly on `scheduleurm-hpc` against all 2,700 raw complete-boundary Stage 8 run JSONs (`r2_1` through `r2_6`) plus `berlin_mitte_c01.net.xml` and frozen Lock 2.0 predictions (`PREDICTIONS_BEFORE_EVALUATION_STAGE7.csv`).
   - Extracted and saved immutable ground truth to `05_experiment_runs/stage8_v5_remediation_20261220/STAGE9_FORENSIC_GROUND_TRUTH.json` and `07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release/verified_manifests/STAGE9_FORENSIC_GROUND_TRUTH.json` (`206,750` bytes).
   - Verified every disputed metric from the V5 review directly from raw simulation records (zero guessing, zero server reruns needed because all 2,700 raw JSONs already held complete 4-stratum emissions, live trajectory checks, solver counters, collisions, teleports, and per-seed records).

2. **Re-Engineered All 9 Publication Figures + All 9 Self-Contained Source Data Workbooks (`stage9_build_v6_figures.py`, `generate_source_data_v6.py`)**
   - Bundled real Berlin arterial geometry & 3-arm M-01 trajectories into `verified_manifests/fig1_assets/` (~1 MB), making figure generation 100% relative-path and offline reproducible.
   - Rebuilt all 9 figures (`Fig1`–`Fig5`, `Extended_Data_Fig1`–`4`, `.pdf` + 300-DPI `.png`), visually audited every single PNG, fixed all 8 minor label overlaps and Arial missing-glyph warning (`CO₂` → `$\mathrm{CO_2}$`), and re-verified spotless rendering.
   - Rebuilt all 9 Excel Source Data workbooks (`Source_Data_Fig1.xlsx`–`Fig5.xlsx`, `Source_Data_Extended_Data_Fig1.xlsx`–`Fig4.xlsx`), adding brand-new `Panel_b_M01_Veh_Exits` & `Panel_b_M01_TLS_Link5` sheets, exact common-seed Berlin-14 DiD, exact-`n` M-01 telemetry, exact seed-level binary Lock 2/3 records, win-rate vs equal-weight mean asymmetry, and true cross-city corridor-level joint `I>0 ∩ N>0`.

3. **Full Conceptual & Readability Overhaul of Main Manuscript (`NS_Main_Manuscript_Submission.md`)**
   - Elevated structure from case-by-case numerical catalog to **two general scaling principles** — **Spatial Boundary Inversion** and **Tail-Risk Dominance over Win-Rate** — anchored on **Berlin as primary experimental battleground** (32 corridors + 10% metropolitan coupling) with external cities (`InTAS`, `LuST`, Leipzig, Los Angeles) cleanly separated into **Table 1** and structured cross-city generalization.
   - Tightened strictly within every official *Nature Sustainability* Article limit:
     - **Title:** 9 words, 61 characters (`≤ 10` words, `≤ 90` chars)
     - **Abstract:** **149 words** (`≤ 150` words)
     - **Main text (Intro + Results + Discussion):** **3,233 words** (267 words below the `3,500`-word cap; reduced from V5's cramped `3,487` words!)
     - **Display items:** 5 Main Figures + 1 Main Table = 6 items (`≤ 6`); 4 Extended Data Figures (`≤ 10`)
     - **References:** **37 entries**, verified **100% cited in strictly ascending order (`1`–`37`)** (replaced uncited bootstrap ref 36 with McNemar 1947 actually used in Table S3!)
     - **Physical symbol grounding:** Every mathematical symbol in Methods & SI carries an explicit first-principles physical definition and SI/transport unit.
     - **Automated auditor (`STAGE9_V6_FINAL_MANUSCRIPT_AUDIT.json`):** `all_passed = true` (`0` jargon hits, `0` code-variable hits, `0` overclaim hits, `5/5` executable code-to-formula checks passing).

4. **Rebuilt Streamlined, Code-Exact 4-Part Supplementary Information (`stage9_build_v6_si.py` → `NS_Supplementary_Information.md`)**
   - 100% generated dynamically from `verified_manifests/` (zero hardcoded paths, zero stale V5 miscounts).
   - Includes prioritized code-equivalent controller decision table (including exact nonlinear SLSQP Eco-MPC formulation and `99.983%` solve rate across `4,133,228` solves), Table S1 (5-city inventory & licenses), Table S2/S2b (all 32 Berlin corridors with exact 750/1,000/1,300 m buffer radii, $I, N, J$, medians, and M-01 controlled-zone + whole decompositions), Table S3 (exact Lock 2/3 seed-level binary closure, McNemar, training-constant Brier, and `B-01` 5-seed breakdown), Table S4 (matched 100-m nonlinear Eco-MPC), Table S5 (exact common-seed Berlin-14 static-5 DiD), Table S6/S6b (electrification cleanly separated from MOVESTAR 1-Hz sensitivity), Table S7 (compliance), Table S8 (cross-city true joint wins), Table S9 (Leipzig/LA), Table S10 (10% Berlin synchronous vs held passes), and Table S11/S11b (full 2,700-run per-arm traffic-service/collision/teleport ledger + consolidated negative findings).

5. **Editorial Forms & Reproducibility Release Hygiene**
   - Moved internal `Response_to_V4_Independent_Review.md` out of `05_Editorial_Submission_Forms/` to `02_execution_plan/` so `05_Editorial_Submission_Forms/` contains strictly the three pure journal forms (`Cover_Letter`, `Reporting_Summary`, `Editorial_Policy_Checklist`).
   - Bundled missing source files (`stage1_2_physics_optimal_controllers.py`, `CoupledOfficialRestrictedScenario.java`, `berlin_midband_registry.json`, `fig1_assets/`, `code/stage9_v6_masterpiece/`), removed stale `refresh_after_t46038.py` and duplicate audit JSON, archived `generate_source_data_v5.py` into `legacy_v4_archive/`, replaced hardcoded V4-vs-V5 script with zero-hardcoded `stage9_v5_vs_v6_comparison.py`, modernized `README_REPRODUCIBILITY.md` (explicit 3-layer reproducibility model), `ENGINEERING_AUDIT_AND_CODE_CROSSWALK.md`, `SUBMISSION_PACKAGE_STATUS.json`, and `SHA256_CHECKSUMS.txt`.

6. **Clean Compilation & PyMuPDF Full-Page Verification (`compile_ns_v6_pdfs.py`)**
   - Removed `(V5)` draft tags from PDF running headers.
   - Compiled all deliverables cleanly and verified via PyMuPDF + direct visual page inspection:
     - `NS_Main_Manuscript_Submission.pdf`: **16 pages | 0 bad tokens | 0 margin overflows** (+ `.docx`, `.tex`)
     - `NS_Supplementary_Information.pdf`: **14 pages | 0 bad tokens | 0 margin overflows** (+ `.docx`)
     - `Cover_Letter_Nature_Sustainability.pdf`: **2 pages | 0 bad tokens | 0 margin overflows** (+ `.docx`)
     - `Nature_Portfolio_Reporting_Summary.pdf`: **2 pages | 0 bad tokens | 0 margin overflows** (+ `.docx`)

---

## 2. Quantitative Before-and-After Verification Summary (`V5 → V6`)

All values below are dynamically generated by `stage9_v5_vs_v6_comparison.py` (`STAGE9_V4_V5_V6_BEFORE_AFTER_COMPARISON.json`):

| Metric | V5 (`1afda59`) | V6 (`2026-12-25`) | Reason for correction |
|---|---|---|---|
| 19-site equal-weight mean net benefit $N$ | Omitted from headline | **−69.18 kg h⁻¹** (16/19 save; med +1.78 kg) | Eliminates selective win-rate framing; exposes tail-risk dominance |
| 19-site positive corridor medians | Misreported as `17/19` | **15/19** (`9/13` held-out + `6/6` mid-band) | Exact forensic recount from verified manifest |
| `B-01` (`Mid-01`) protected seed savings | Misreported as `4/5` | **3/5** (seeds 1001–1003 neg; 1005 `+5.44`, 1004 `+10,583.04`) | Exact seed-level audit (seed 1005 is slightly positive!) |
| 32-site local-vs-whole opposite-sign count | Only 3 `local<0, whole>0` highlighted | **7/32 bidirectional** (`3` local<0/whole>0 + `4` local>0/whole<0) | Full symmetric accounting across all 32 corridors |
| Inner-Berlin 14 V4→V5 shift (`+81.66 → +135.42`) | Attributed globally to internal lanes | **`+51.48 kg` sample shift (`M-01 n=5→20`) + `+2.28 kg` same-sample internal-lane shift** | Isolates true internal-lane boundary effect from sample change |
| Berlin-14 Table S5 M-01 actuated row | `+1,711.3` (20-seed) vs `+738.9` (10-seed) | **`+1,593.8 − +738.9 = +854.9 kg` (exact common $n=10$)** | Restores exact algebraic identity on every row |
| Lock 2.0 Outer-6 binary endpoint | Corridor-level `dE>=150` AUROC | **Exact seed-level composite (`we>=50 OR dE>=150`, 7/30); Brier `0.180/0.178 vs 0.180`; McNemar `p=1.0/0.50`** | Restores original pre-registered binary endpoint verbatim |
| Eco-MPC mathematical description & scope | "QP", "180-m scope" | **Nonlinear SLSQP** (`99.983%` over 4.13M solves), **controlled-edge default vs 100-m signal-gated** | Exact match to `causal_eco_mpc.py` source code |
| Fig. 1b signal & vehicle exits | Position threshold, no yellow phase | **Exact `joinedS_258` `linkIndex=5` `G/y(3s)/r`, exact exits `34 / 26 / 28`, Source Data sheets included** | Direct verification against M-01 `.net.xml` & trajectories |
| Cross-city dominance metric | Marginals `I>0` and `N>0` only | **True corridor-level joint `I>0 ∩ N>0`** (`InTAS F 5/12, R 2/12; LuST act R 0/8`) | Eliminates marginal-rate ambiguity |
| 10% Berlin full-adaptation pairing | Mixed passes 1–6 in one trace | **Synchronous passes 1–3 (`+6.8, +137.9, −41.9 t`) separated from held passes 4–6 (`+168.1, +148.9, +2.7 t`)** | Prevents apples-to-oranges pass comparison |
| Main text length / Abstract / Refs | 3,487 w / 150 w / 37 (non-monotonic & 1 uncited) | **3,233 w / 149 w / 37 (100% cited, strictly 1→37)** | Generous *Nature Sustainability* headroom & crisp readability |
