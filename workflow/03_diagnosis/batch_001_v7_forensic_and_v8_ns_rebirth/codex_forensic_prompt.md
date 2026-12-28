# Forensic Read-Only Audit — Paper 1 V7 Scientific Wounds & V8 Nature Sustainability Rebirth

**Role**: Independent Read-Only Forensic Ground-Truth Auditor (`gpt-6.3-astra @ ultra`, strictly `read-only`, reply strictly in **English**).
**Target**: Inspect the actual local codebase and canonical V7 JSON ledgers in `E:\papers\Nature_Emissions` to establish hard, line-cited ground truth on the four critical scientific/methodological wounds currently blocking genuine *Nature Sustainability* publication quality, and verify exact reusable assets before Neon + ChatGPT Web `6.3 Astra Pro` design the V8 Master Plan.

## Scope & Mandatory Inspections (Read-Only)

1. **Wound 1 — Why 5–7 of 32 Berlin Corridors STILL Backfire `>150 kg` Under `DI-Eco` (`V7_2_MASTER_SUMMARY.json` + `v7_1_controllers_and_isolated_gate.py`)**:
   - Inspect `05_experiment_runs/stage10_v7_rebirth/V7_2_MASTER_SUMMARY.json` (`panelA_berlin32_fast` & `panelA_berlin32_mpc`) for ALL corridors where `glosa_di`, `glidepath_di`, `queue_di`, or `eco_mpc_di` has `mean_d_whole_co2_kg > 50` or `> 150`.
   - Report the exact corridor IDs, per-corridor baseline `base_whole_co2_kg`, `mean_d_whole_co2_kg`, `median_d_whole_co2_kg`, `n_pairs`, `mean_d_qx_exits`, `mean_d_gapout_frac`, `mean_d_max_halting`, and compare against `glosa_std` / `glidepath_ead` / `queue_ead` / `eco_mpc_opt` on those exact same corridors.
   - Audit `scripts/stage10_v7_rebirth/v7_1_controllers_and_isolated_gate.py` line-by-line to check whether any `DI-Eco` rule (e.g., yellow-phase `y` handling, red-approach deceleration upstream of short links, `w_spill` occupancy sensor lane lookup, or release speed transition) can still induce queue/spillback or whether the positive equal-weight means (`+51.1 kg` DI-GLOSA, `+7.4 kg` DI-GlidePath, `+20.2 kg` DI-Eco-MPC) are driven by single-seed structural gridlock chaos on 1–2 extreme outer corridors.

2. **Wound 2 — Why the V7 Cross-City "Criticality Law" Inverted to `AUROC = 0.0` / `Spearman r = -0.602` on External Cities (`V7_3_CRITICALITY_LAW_RESULTS.json` + `v7_3_universal_criticality_law.py` + `v7_3_extract_crosscity_physics.py`)**:
   - Inspect the exact feature distributions (`M_cap`, `Phi_spill`, `Gamma_act`, `SNE`, `Psi_topo`), standardization scalers, regression weights, and target variable (`actual_delta_co2_pct`) across `berlin_dev_fit` (13), `berlin_blind_holdout` (19), `intas` (12), and `lust` (16).
   - Pinpoint the EXACT mathematical and physical causes of the inversion (`AUROC = 0.0`, `r = -0.602`, `MAE 1.394` vs `0.344` zero baseline): e.g., whole-city denominator mismatch (48.5 t/h Luxembourg city vs ~1–10 t/h Berlin corridor cutout), un-normalized `Phi_spill` / `Gamma_act` scale shifts across cities, or sign/target definition mismatch.
   - Check directly from the existing `V7_2_MASTER_SUMMARY.json` and `V7_3_*` JSONs whether switching to a **physically consistent dimensionless target & matched-catchment scale** (or testing true Buckingham-$\Pi$ dimensionless variables) restores positive zero-shot transfer WITHOUT touching held-out labels for fitting.

3. **Wound 3 — Why MATSim `R` 24-h Coupled `DI-GlidePath` (`+36.67 t/day`) & `DI-Queue` (`+53.22 t/day`) Appear Worse Than Naive Over 24 Hours (`V7_5_CITYWIDE_MATSIM_SUMMARY.json` + `v7_5_citywide_matsim_coupler.py` + `v7_5_merge_unified_matsim_summary.py`)**:
   - Inspect `v7_5_citywide_matsim_coupler.py` and `V7_5_CITYWIDE_MATSIM_SUMMARY.json` to trace how `E_peak_kg` (07:00–08:00), `E_day_car_macro_kg` (24-h), `micro_peak_residual_t`, and `TimeVariantNetwork` (`TVN_ID1`) events interact across `F`, `R`, and `A`.
   - Quantify how much of the 24-h delta occurs OUTSIDE the active 07:00–08:00 window (i.e. 23 unperturbed hours of single-seed MATSim replanning noise vs true peak-hour causal effect), and check whether `v7_5_citywide_matsim_coupler.py` has any subtle bug, double-counting, or missing travel-time/capacity feedback loop.

4. **Wound 4 — Accounting, Reconciliation, Citation & Script Integrity Check (`07_submission_package_paper1_ns_v7/` + `scripts/stage10_v7_rebirth/`)**:
   - Verify whether any hard-coded numbers or unverified claims exist in `07_submission_package_paper1_ns_v7/01_Main_Manuscript/NS_Main_Manuscript_V7.md`, `v7_6_build_all_ns_figures.py`, or `v7_6_forensic_manuscript_auditor.py`.
   - Audit the 12 references in `NS_Main_Manuscript_V7.md` (note: check Xia et al. 2023 pagination `1228–1236` vs `1228–1238`, Hu et al. 2026 citation/DOI, Wang et al. 2026 citation/DOI, etc.) and inventory exact reusable V7 code/data modules for V8.

## Output Format (Concise, Evidence-Cited English Markdown)
Organize into:
1. **Executive Forensic Verdict** (P0 / P1 defects ranked by severity with exact file:line & JSON keys)
2. **Wound-by-Wound Root-Cause Analysis (Wounds 1–4)** with exact numbers tables
3. **Zero-Leakage Diagnostic Opportunities** (what can be tested strictly from existing data vs what genuinely requires new Slurm-lease simulation panels in V8)
4. **Reusable V7 Asset Inventory & Clean Boundaries**
