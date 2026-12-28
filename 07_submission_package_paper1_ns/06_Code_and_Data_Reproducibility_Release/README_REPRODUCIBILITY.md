# Reproducibility & Open-Science Release Guide (*Nature Sustainability*)

**Manuscript:** *Local and network emission effects of eco-driving can diverge*  
**Verified Master Manifests:** `STAGE8_V5_MASTER_MANIFEST.json` + `STAGE9_FORENSIC_GROUND_TRUTH.json` + `STAGE8_R3_CONVERGENCE_SUMMARY.json` + `STAGE7_MASTER_VERIFICATION_MANIFEST.json` (**2,700** verified complete-boundary microscopic runs across Berlin, Ingolstadt and Luxembourg; max XML-versus-live discrepancy **0.191%**; **0/25** near-zero sign flips; **1,020** clearly separated legacy normal-road compliance/2D sweeps; **208** Leipzig/Los Angeles MATSim runs; **1%** and **10%** Open Berlin coupling diagnostics; **5/5** Lean 4.37.1 machine-checked algebraic theorems).

---

## 1. Three-Layer Reproducibility Architecture

To distinguish transparently between what reproduces offline from this archive alone and what requires downloading upstream third-party transport benchmarks, reproducibility is organized into three layers:

1. **Layer 1 — Instant Offline Table, SI & Comparison Regeneration (100% self-contained):**
   All summary statistics, Tables S1–S11, V4–V6 dynamic diffs, and automated manuscript/code-alignment audits reproduce deterministically in seconds from `verified_manifests/` with zero external network dependencies.
2. **Layer 2 — Instant Offline Source Data & Publication Figure Regeneration (100% self-contained):**
   All nine multi-sheet Excel Source Data workbooks (`04_Source_Data/Source_Data_*.xlsx`) and all nine vector PDF / 300-DPI PNG figures (`03_Figures_HighRes/Fig1`–`Fig5`, `Extended_Data_Fig1`–`4`) reproduce deterministically from `verified_manifests/` and `verified_manifests/fig1_assets/` (real Berlin corridor geometry and anonymized 3-arm M-01 trajectories) using 100% relative paths.
3. **Layer 3 — Full Raw Microscopic & Metropolitan Re-Simulation (requires upstream open-access benchmark downloads):**
   All original Python controllers (`stage1_2_physics_optimal_controllers.py`, `causal_eco_mpc.py`), SUMO complete-boundary runners (`stage8_complete_micro_runner.py`, `stage8_intas_lust_complete.py`), MATSim Java runner (`CoupledOfficialRestrictedScenario.java`), coupling orchestrators (`stage8_berlin_10pct_convergence.py`), and Lean 4 formal proofs (`FormalCapacityAndEmissionLaws.lean`) are bundled in `code/`. Because upstream city networks (`BeST`, `Open Berlin v6.4`, `InTAS`, `LuST`, `Open Leipzig v1.3`, `Los Angeles WSC v1.1`) carry separate upstream licenses and multi-gigabyte footprints, users fetch them directly from their original public repositories prior to executing Layer 3.

---

## 2. Submission Package Directory Map
- `01_Main_Manuscript/` — *Nature Sustainability* Main Manuscript (`.md`, `.pdf`, `.docx`, `.tex`; 9-word / 61-char Title, 149-word Abstract, 3,233-word Main Text, 5 Main Figures + 1 Main Table, 1,409-word Methods, 37 strictly sequential references, 4 Extended Data Figures).
- `02_Supplementary_Information/` — Streamlined 4-part Supplementary Information (`.md`, `.pdf`, `.docx`; Tables S1–S11 including prioritized code-equivalent controller logic, complete 32-corridor Berlin ledger, exact pre-registered seed-level binary closure, common-seed Berlin-14 static-5 DiD, separated MOVESTAR fuel sensitivity, cross-city joint dominance, metropolitan trace and full 2,700-run per-arm service/collision/teleport ledger).
- `03_Figures_HighRes/` — Vector `.pdf` and 300-DPI `.png` files for `Fig1`–`Fig5` and `Extended_Data_Fig1`–`Extended_Data_Fig4`.
- `04_Source_Data/` — Nine multi-sheet Excel workbooks (`Source_Data_Fig1.xlsx`–`Fig5.xlsx`, `Source_Data_Extended_Data_Fig1.xlsx`–`Fig4.xlsx`) and their relative-path generator (`generate_source_data_v6.py`).
- `05_Editorial_Submission_Forms/` — Pure journal submission forms: Cover Letter (`.md`, `.pdf`, `.docx`), Nature Portfolio Reporting Summary (`.md`, `.pdf`, `.docx`), and Editorial Policy Checklist & Declarations (`.md`).
- `06_Code_and_Data_Reproducibility_Release/` — This guide, `ENGINEERING_AUDIT_AND_CODE_CROSSWALK.md`, `SUBMISSION_PACKAGE_STATUS.json`, `SHA256_CHECKSUMS.txt`, `verified_manifests/` (incl. `fig1_assets/`), `preregistration_locks/`, `code/`, and `legacy_v4_archive/`.

---

## 3. Software Environment
| Component | Tested Version | Role |
|---|---|---|
| Eclipse SUMO | `1.25.0` | Microscopic traffic simulation, HBEFA 4.2 complete 4-stratum emissions, TraCI |
| OpenJDK / MATSim | `JDK 21` / `MATSim 2024.0` (`Open Berlin v6.4`) | Metropolitan multimodal coupling (`CoupledOfficialRestrictedScenario.java`) |
| US EPA MOVESTAR | `v1.4` (`arXiv:2008.04986`) | Independent 1-Hz passenger-car fuel-model sensitivity |
| Lean 4 | `4.37.1` | Formal verification of all five governing algebraic laws (`0` unproved tactics) |
| Python | `3.10`–`3.12` (`numpy`, `scipy`, `matplotlib`, `openpyxl`) | Controllers (SLSQP Eco-MPC), verification, figures, SI, Source Data |

---

## 4. Exact Offline Reproduction Commands (Layers 1 & 2)

Run from the root of `07_submission_package_paper1_ns/` (or repository root):

```bash
# 1. Verify cryptographic digests across all package deliverables and locks
sha256sum -c 06_Code_and_Data_Reproducibility_Release/SHA256_CHECKSUMS.txt

# 2. Regenerate all 9 Excel Source Data workbooks from verified manifests
python 04_Source_Data/generate_source_data_v6.py

# 3. Regenerate all 9 publication figures (vector PDF + 300-DPI PNG)
python 06_Code_and_Data_Reproducibility_Release/code/stage9_v6_masterpiece/stage9_build_v6_figures.py

# 4. Regenerate complete Supplementary Information (Tables S1-S11)
python 06_Code_and_Data_Reproducibility_Release/code/stage9_v6_masterpiece/stage9_build_v6_si.py

# 5. Regenerate dynamic zero-hardcoded V4-V5-V6 quantitative comparison
python 06_Code_and_Data_Reproducibility_Release/code/stage9_v6_masterpiece/stage9_v5_vs_v6_comparison.py

# 6. Verify Lean 4 formal proofs (requires Lean 4.37+)
lean 06_Code_and_Data_Reproducibility_Release/code/stage8_v5_remediation/FormalCapacityAndEmissionLaws.lean
```
