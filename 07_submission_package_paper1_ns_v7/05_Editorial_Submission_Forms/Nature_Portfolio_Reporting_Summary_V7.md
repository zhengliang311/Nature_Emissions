# Nature Portfolio Reporting Summary (Paper 1 V7)

**Manuscript Title:** Discharge-invariant eco-driving prevents urban emission backfires  
**Date:** 2026-12-27

---

## 1. Software and Code
- **Traffic microsimulation:** Eclipse SUMO (`libsumo` / TraCI, 0.5-s time step, HBEFA-4.2 emission model, `withInternal="true"` four-stratum edgeData and 0.5-s live vehicle reconciliation).
- **Metropolitan activity-based equilibrium:** Open Berlin v6.4 MATSim (10% sample, Java 21, damped outer fixed-point coupling over 21,021–22,597 arterial links across fixed demand F, dynamic rerouting R and full multimodal adaptation A; all 18 treated arms strictly converged with $r_{\mathrm{fp}} = 0.0017\text{–}0.0082 < 0.01$ against code-path-matched identity baselines).
- **Optimization and statistical inference:** Python 3.11 (`numpy`, `scipy` SLSQP nonlinear Eco-MPC and Wilcoxon signed-rank tests, `scikit-learn` sign-constrained regression and stratified cross-validation, `matplotlib` vector figures, `openpyxl` Source Data export).
- **Formal verification:** Lean 4 (`FormalV7DischargeInvarianceLaws.lean`, 10 theorems verified with zero `sorry` and zero custom axioms).

## 2. Data Sources (100% Open-Access)
- **Empirical vehicle trajectories:** U.S. DOT ITS JPO NGSIM open portal (`data.transportation.gov`, resource `8ect-6jqj`: 249,205 frames / 178 complete passenger-car trajectories on Lankershim Blvd, Los Angeles; 120,233 frames / 92 trajectories on Peachtree St, Atlanta) and SinD Changchun 10-Hz signalized tracks.
- **Empirical urban loop detectors & topologies:** Stadt Zürich Open Data MIV 2024 (1,794,699 hourly records across 203 directional loops), Berlin VIZ TEU 2023 (221 arterial loops), Ville de Paris OpenData permanent road counters (429 unique arcs), and TrafficGCN 40-city urban adjacency networks.
- **City simulation benchmarks:** Berlin `BeST` (32 actuated corridors + 14 static counterfactual twins + 23,000-vehicle Berlin-Mitte district), Open Berlin v6.4 (10% metropolitan network), Ingolstadt `InTAS` (full city + 12 corridors), and Luxembourg `LuST` (full city native actuated and static + 16 corridor-modes).

## 3. Experimental Design, Sample Size and Statistical Rigor
- **Paired common-random-number design:** Every controller run is paired on identical SUMO random seeds against its exact uncontrolled baseline (5 paired seeds across 32 Berlin corridors and Berlin-Mitte fixed routes; 3 paired seeds across dynamic rerouting, Ingolstadt, Luxembourg, penetration, human compliance and BEV panels; total 3,444 microscopic/city runs).
- **Complete emission boundary audit:** All 3,444 runs reconcile four-stratum XML emissions (controlled normal, controlled internal, buffer normal, buffer internal) against 0.5-s live integration within 0.153% maximum relative error, with zero invalid live or transit telemetry files.
- **Zero-leakage blind validation:** All feature scalers and sign-constrained weights for the criticality law are fit strictly on 13 frozen Berlin development corridors before blind scoring on 19 unseen Berlin corridors and strict zero-shot external transfer on 28 Ingolstadt and Luxembourg corridor-modes.
- **Non-parametric inference:** All corridor-panel comparisons report both equal-weight means with 2,000-draw percentile bootstrap 95% confidence intervals and robust corridor medians, paired two-sided Wilcoxon signed-rank $p$ values, and explicit worst-corridor tails without outlier removal.
