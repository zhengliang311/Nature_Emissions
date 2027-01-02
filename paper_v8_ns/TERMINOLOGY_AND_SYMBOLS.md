# Canonical Terminology & Mathematical Symbols (`Nature Sustainability` Analysis)

> **Rule**: Every term and symbol below maps 1-to-1 across Main Text, Methods, Figure Captions, and Supplementary Information. Internal repository tokens (`glidepath_ead_v8`, `grg_h_v8`, `pure_red_v8`, `v8_7`, `ACCOUNTING_V2`, etc.) are **strictly forbidden** in manuscript prose.

## 1. Canonical Controller & Policy Terminology

| Internal Ledger ID (Never in Prose) | Manuscript Canonical Name | Short Label in Tables/Captions |
|---|---|---|
| `no_eco` | Untreated traffic | Untreated |
| `glidepath_ead_v8` | GlidePath eco-approach and departure | GlidePath EAD |
| `glosa_std_v8` | Standard Green Light Optimal Speed Advisory | Standard GLOSA |
| `queue_ead_v8` | Queue-aware eco-approach and departure | Queue-EAD |
| `eco_mpc_v8` | Nonlinear eco-model predictive control | Eco-MPC |
| `pure_red_v8` | Plain solid-red gliding | Plain red |
| `pure_red_storage_v8` | Storage-guarded red gliding | Red + storage |
| `grg_withholding_v8` | Frequency-matched random withholding | Random withholding |
| `grg_v8` | Guarded red gliding (unlatched) | GRG |
| `grg_h_v8` | Hysteresis-guarded red gliding | GRG-H |
| `queue_di_v8` / `eco_mpc_di_v8` / `glosa_di_v8` / `glidepath_di_v8` | Discharge-invariant Queue-EAD / Eco-MPC / GLOSA / GlidePath | Queue-DI / Eco-MPC-DI / GLOSA-DI / GlidePath-DI |
| `*_v7` | Legacy discharge-invariant variants (archived baseline) | Legacy DI variants |
| `tvn_id1_sham` | Duplicate-identity sham control | Identity sham |

## 2. Canonical Physical & Statistical Symbols

| Symbol | Physical Meaning | Units |
|---|---|---|
| $\Delta E_{\mathrm{fixed}}$ | Paired catchment CO₂ change over the fixed intervention hour (07:00–08:00) | $\mathrm{kg}$ |
| $\Delta E_{\mathrm{catch}}$ | Paired catchment CO₂ change through complete clearance (07:00–10:00) | $\mathrm{kg}$ |
| $\Delta E_{\mathrm{sys}}$ | Paired system-wide CO₂ change (catchment plus exterior) through complete clearance | $\mathrm{kg}$ |
| $\Delta E_I, \Delta E_F, \Delta E_R, \Delta E_A$ | Paired CO₂ change across isolated, fixed-route, rerouted, and fully adapted metropolitan scales | $\mathrm{kg}$ or $\mathrm{t}$ |
| $\Pi_1, \Pi_2, \Pi_3, \Pi_4$ | Dimensionless baseline observables: service load ($\Pi_1$), upstream storage ($\Pi_2$), receiving storage ($\Pi_3$), and shadow-executed signal-actuation exposure ($\Pi_4$) | dimensionless |
| $X_{\mathrm{eff}} = \Pi_1 / (1 - \Pi_4)$ | Effective actuated service load in analytical boundary model | dimensionless |
| $\mathcal{R}_{\mathrm{2A}} = \max\{X_{\mathrm{eff}}, \Pi_2, \Pi_3\}$ | Analytical regime index (synthetic phase diagram) | dimensionless |
| $\mathcal{R}_{\mathrm{2C}} = \max\{\Pi_1, \Pi_2, \Pi_3, \Pi_4\}$ | Sealed prospective transfer index (preregistered Munich/Bologna evaluation) | dimensionless |
| $d$ | Uniform demand multiplier relative to baseline schedule | dimensionless |
| $p$ | Advisory-equipped passenger vehicle penetration | fraction or $\%$ |
| $\varepsilon$ | Fractional discharge-headway expansion under synthetic perturbation | fraction or $\%$ |
| $d_{\mathrm{zero}}$ | Interpolated demand multiplier at carbon sign reversal ($\Delta E_{\mathrm{catch}} = 0$) | dimensionless |
| $\rho_{\mathrm{ext}}$ | Single-cycle phase-extension queue rescue fraction (conditional vs unrestricted reported side-by-side) | fraction or $\%$ |
| $\omega$ | Vulnerable-regime exposure share (observed city proxy $\omega_{\mathrm{obs}}$) | fraction or $\%$ |
| $\omega^* = b / (b + l)$ | Break-even vulnerable-exposure share balancing stable-regime savings $b$ against vulnerable-regime losses $l$ | fraction or $\%$ |
| $\Delta C_t$ | Annual operational greenhouse-gas change in year $t \in \{2025,\dots,2050\}$ per $10^9$ activated vehicle-km | $\mathrm{kt\,CO_2e\,yr^{-1}}$ or $\mathrm{Mt\,CO_2e\,yr^{-1}}$ |
| $f_{\mathrm{BEV},t}$ | Passenger battery-electric vehicle fleet share in year $t$ | fraction or $\%$ |
| $g_t$ | Grid greenhouse-gas emission intensity in year $t$ | $\mathrm{g\,CO_2e\,kWh^{-1}}$ |
| $\eta$ | Battery-electric charging efficiency ($0.85$–$0.95$, central $0.90$) | dimensionless |
| $\mathrm{PM}_{10}$ | Exhaust coarse particulate matter from HBEFA 4.2 (strictly never labeled $\mathrm{PM}_{2.5}$) | $\mathrm{g}$ |
