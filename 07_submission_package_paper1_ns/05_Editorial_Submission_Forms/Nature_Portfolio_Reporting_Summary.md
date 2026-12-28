# Nature Portfolio Reporting Summary

> **Manuscript Title:** Local and network emission effects of eco-driving can diverge  
> **Target Journal:** *Nature Sustainability* (Article)  
> **Status:** Synchronized with the Main Manuscript, Supplementary Information, and relative-path Source Data workbooks.

---

## Corresponding Author & General Information
- **Corresponding author:** [Insert Name]
- **Last updated:** 2026-12-25

## Reporting Summary Sections

### 1. Statistics
- **Exact sample size ($n$) for each experimental group:** Reported explicitly across the Main Text, Table 1, Supplementary Tables S1–S11, and all nine Source Data workbooks: $n = 20$ paired seeds on focal Berlin corridor M-01; $n = 5$ paired seeds across the remaining 31 Berlin corridors (13 development, 13 held-out, 6 prospective mid-saturation); exact common-seed fixed-time counterfactual pairing ($n = 10$ on M-01, $n = 5$ on M-02 to M-14; 450 runs); $n = 10$ (M-01) and $n = 3$ (13 held-out corridors) for matched-scope nonlinear Eco-MPC (196 runs); $n = 10$ (M-01) and $n = 5$ (M-08) across four passenger electrification stages (180 runs); $n = 3$ seeds across 12 Ingolstadt corridors (294 runs) and 8 Luxembourg corridors (300 runs) — totaling exactly **2,700 verified complete-boundary microscopic runs**. Legacy normal-road sensitivity sweeps are explicitly separated: 2D demand-load × adoption grid ($n = 15$ seeds per cell, 825 runs) and human compliance ($n = 5$ seeds per cell, 195 runs). Metropolitan simulations comprise $n = 5$ default seeds in Leipzig and Los Angeles plus $2 \times 3$ Los Angeles transit-preference sweeps (208 MATSim runs), $n = 6$ independent 1%-scale Berlin coupled seeds and 10%-scale (526,111 agents) Berlin propagation and 40-iteration convergence diagnostics. Exact valid paired seed counts on M-01 per-cycle telemetry are reported explicitly ($n = 13$ for $\Delta G, \Delta T, \Delta Q_x$; $n = 9$ for $\Delta L_4, \Delta h_{\text{late}}$; $n = 20$ for duration-based early-end fraction).
- **Distinction between independent sites vs paired simulation seeds:** Independent corridors represent spatially disjoint network units; paired random seeds share common random-number streams across control arms and are averaged within each corridor before equal-weight cross-corridor inference.
- **Statistical tests and exact $p$-values:** Two-sided exact Wilcoxon signed-rank tests (location across corridors), paired $t$-tests and 95% $t$-intervals, exact binomial sign tests and Clopper–Pearson 95% intervals (win rates), exact two-sided McNemar tests (paired seed-level binary collapse outcomes), within-corridor averaged Brier scores compared against the training-set constant collapse rate, and Mann–Whitney AUROC.
- **Central tendency and distributional tail reporting:** Because near-critical congestion bifurcations produce heavily right-skewed losses, every cohort reports four distributional metrics jointly: site win rate, median, equal-weight mean and worst single corridor.
- **Data exclusions:** None. Every unfavorable, null, baseline-gridlocked (S-04, S-01, S-09, B-01 seed 1004, B-06), teleport-bearing external benchmark run (Table 1 and Table S11) and unconverged metropolitan adaptive run is retained and reported transparently.

### 2. Software and Code
- **Simulation engines:** Eclipse SUMO v1.25.0 (HBEFA 4.2-based complete road-plus-internal-lane emission accounting and TraCI API), MATSim Open Berlin v6.4, Open Leipzig v1.3 and Los Angeles WSC v1.1 on OpenJDK 21, and US EPA MOVESTAR v1.4 (`arXiv:2008.04986`, 1-Hz light-duty vehicle type 2 passenger-car fuel sensitivity).
- **Optimization and verification:** Python 3.10–3.12 (`numpy`, `scipy.optimize` SLSQP for nonlinear Eco-MPC, `matplotlib`, `openpyxl`) and Lean 4.37.1 (`FormalCapacityAndEmissionLaws.lean`, zero unproved tactics and zero non-standard axioms).
- **Code availability:** All original controller implementations (heuristic eco-driving and nonlinear SLSQP Eco-MPC), complete-boundary SUMO and MATSim runners, Lean 4 formal proofs, verification reducers, figure scripts and relative-path Source Data generators are included in `06_Code_and_Data_Reproducibility_Release/code/` for peer review and will be released under the MIT License upon acceptance.

### 3. Data
- **Open-access benchmarks:** Berlin SUMO Traffic (`BeST`), Open Berlin MATSim v6.4 (1% & 10%), Ingolstadt (`InTAS`), Luxembourg (`LuST`), Open Leipzig v1.3, Los Angeles WSC v1.1, Berlin TEU 2019 & 2023 loop counts (independent calibration benchmark), 2022 Berlin KBA passenger-car registry ($N = 1{,}228{,}393$, scenario fleet-mix parameter mapping), SUMO HBEFA 4.2-based emission model and MOVESTAR v1.4. Third-party benchmark licenses are respected; upstream bundles are retrieved directly from their public repositories.
- **Source Data & Manifests:** Nine multi-sheet Excel Source Data workbooks (`Source_Data_Fig1.xlsx`–`Fig5.xlsx`, `Source_Data_Extended_Data_Fig1.xlsx`–`Fig4.xlsx`) are generated deterministically via relative-path scripts directly from verified manifests with zero hardcoded private paths and zero empty sheets.

### 4. Field-Specific Reporting (Computational Transport & Sustainability Modeling)
- **Complete emission boundaries & reconciliation:** Every run in the seven complete-boundary microscopic panels (2,700 runs) records emissions across all four mutually exclusive spatial strata (controlled normal, controlled internal intersection lanes, buffer normal, buffer internal) and reconciles XML totals against simultaneous 0.5-s live vehicle sums within $<0.5\%$ (maximum 0.191%; 0/25 sign flips across all near-zero corridor–arm pairs).
- **Pre-registration firewall:** Corridor assignment into development (13 odd) vs held-out test (13 even) used solely outcome-independent baseline saturation $\max\rho_0$, followed by the prospective mid-saturation panel ($n = 6$), with registries and forecasts frozen prior to extraction. Exact original seed-level binary composite endpoints (uninserted $\ge 50$ or $\Delta E \ge 150\text{ kg h}^{-1}$), zero-change point baselines and training-set constant Brier baselines are reported verbatim.
- **Strict convergence gating:** Metropolitan adaptive coupling runs are classified as converged equilibrium only when all treated arms satisfy undamped fixed-point residual $r_{\text{fp}} < 0.03$ with stable contrast signs across the final two synchronous passes; runs failing either criterion (including asymmetric 10%-scale Berlin adaptation) are designated strictly as bounded sensitivity diagnostics.
- **Human/Animal Subjects:** Not applicable (purely computational study of anonymized open-access transport models).
