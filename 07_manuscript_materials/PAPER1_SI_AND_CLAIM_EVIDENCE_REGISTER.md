# Supplementary Information & Claim–Evidence Gate Register (Paper 1 — V2 Complete)

> **Companion Main Text (V2)**: [PAPER1_NATURE_SUSTAINABILITY_MANUSCRIPT_V2.md](file:///C:/Users/Liang/.gemini/antigravity/brain/f354918d-3d3e-400a-a8ac-277cf815299e/PAPER1_NATURE_SUSTAINABILITY_MANUSCRIPT_V2.md)  
> **Superseded Draft (Archived)**: [PAPER1_NATURE_SUSTAINABILITY_MANUSCRIPT_V1.md](file:///C:/Users/Liang/.gemini/antigravity/brain/f354918d-3d3e-400a-a8ac-277cf815299e/PAPER1_NATURE_SUSTAINABILITY_MANUSCRIPT_V1.md)  
> **Authoritative Archive Root**: `311linux:/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions`  
> **Updated**: `2026-12-08` | **Status**: **100% COMPLETE — ZERO PENDING COMPUTE** | **Policy**: Zero fabricated numbers; every statistic traces 1-to-1 to an archived server JSON/CSV.

---

## Table S1 | Complete 14-Corridor Berlin-Mitte Actuated Registry & Paired 3-Seed SUMO Results

- **Development Panel (`Stage 3.2A`, `t44319`)**: 84 runs (`7 corridors × 4 strategies × 3 seeds`), `--time-to-teleport -1`, `elapsed = 8,450.99 s`, `col = 4`, `tp = 4`, `leakage = 0`.  
  Source: `05_experiment_runs/stage3_breakthrough_20261204/berlin_dev7_sumo_panel_v1/sumo_panel_summary.json`
- **Blind Held-Out Panel (`Stage 4.1B`, `t44879`, strictly post-SHA-256 freeze)**: 84 runs, `--time-to-teleport -1`, `elapsed = 2,031.9 s`, `col = 2`, `tp = 2`, `leakage = 0`.  
  Source: `05_experiment_runs/stage4_breakthrough_20261204/berlin_heldout7_sumo_panel_summary.json`

| Corridor | Split | $n_{\text{tls}}$ | Length (m) | $\max\rho_0$ | `eco_ead` $\Delta E_M$ (kg) | `eco_ead` $\Delta E_{\text{whole}}$ (kg) | `eco_2ch_only` $\Delta E_{\text{whole}}$ (kg) | `eco_3ch_protected` $\Delta E_{\text{whole}}$ (kg) | $I = E(e)-E(m)$ (kg) | $N = E(0)-E(m)$ (kg) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `berlin_mitte_c01` | Development | 3 | 1,636.5 | 0.915 | −51.72 | +1,478.11 (+93.55%) | −275.56 (−11.47%) | **−275.49 (−11.50%)** | +1,753.60 | +275.49 |
| `berlin_mitte_c03` | Development | 5 | 1,714.1 | 0.324 | +13.84 | +17.61 (+0.66%) | +13.61 (+0.51%) | **+0.02 (+0.00%)** | +17.59 | −0.02 |
| `berlin_mitte_c05` | Development | 5 | 1,243.7 | 0.296 | +6.71 | +4.45 (+0.20%) | −2.71 (−0.12%) | **−1.74 (−0.08%)** | +6.19 | +1.74 |
| `berlin_mitte_c07` | Development | 5 | 1,190.5 | 0.285 | +10.75 | +13.69 (+0.64%) | +5.01 (+0.23%) | **−0.24 (−0.01%)** | +13.93 | +0.24 |
| `berlin_mitte_c09` | Development | 5 | 1,139.3 | 0.204 | +9.66 | +12.57 (+0.76%) | +10.01 (+0.61%) | **+0.30 (+0.02%)** | +12.27 | −0.30 |
| `berlin_mitte_c11` | Development | 3 | 487.7 | 0.179 | −0.54 | −0.20 (−0.02%) | −2.00 (−0.24%) | +0.54 (+0.06%) | −0.74 | −0.54 |
| `berlin_mitte_c13` | Development | 4 | 1,970.8 | 0.166 | +13.18 | +11.40 (+0.36%) | +9.68 (+0.31%) | **+2.67 (+0.09%)** | +8.73 | −2.67 |
| `berlin_mitte_c02` | **Blind Held-Out** | 5 | 1,762.5 | 0.484 | +12.12 | +9.45 (+0.47%) | +7.88 (+0.39%) | **−0.81 (−0.04%)** | **+10.26** | **+0.81** |
| `berlin_mitte_c04` | **Blind Held-Out** | 4 | 801.0 | 0.305 | +7.62 | +9.06 (+0.69%) | +4.04 (+0.31%) | **−1.87 (−0.14%)** | **+10.93** | **+1.87** |
| `berlin_mitte_c06` | **Blind Held-Out** | 5 | 957.4 | 0.287 | +0.75 | −1.55 (−0.12%) | −5.75 (−0.43%) | **−1.77 (−0.13%)** | **+0.22** | **+1.77** |
| `berlin_mitte_c08` | **Blind Held-Out** | 5 | 1,168.3 | 0.245 | +22.70 | +23.41 (+1.64%) | +11.27 (+0.79%) | **−6.24 (−0.44%)** | **+29.65** | **+6.24** |
| `berlin_mitte_c10` | **Blind Held-Out** | 5 | 940.8 | 0.201 | +9.90 | +9.92 (+1.02%) | +3.15 (+0.33%) | **−1.87 (−0.19%)** | **+11.79** | **+1.87** |
| `berlin_mitte_c12` | **Blind Held-Out** | 4 | 1,601.2 | 0.175 | +10.51 | +11.64 (+0.55%) | +5.51 (+0.26%) | **−2.34 (−0.11%)** | **+13.98** | **+2.34** |
| `berlin_mitte_c14` | **Blind Held-Out** | 3 | 919.6 | 0.141 | +10.97 | +12.14 (+0.65%) | +7.74 (+0.42%) | +0.13 (+0.01%) | **+12.00** | −0.13 |

*Blind held-out ($n = 7$) statistical summary: $I = +12.6909\text{ kg}$ (median $+11.7898$, SD $8.7101$, 95% bootstrap CI $[+7.0523, +19.4168]$, exact two-sided Wilcoxon $p = 0.015625$, $W^+ = 28, W^- = 0$); $N = +2.1104\text{ kg}$ (median $+1.8681$, SD $2.0030$, 95% CI $[+0.9279, +3.6591]$, exact Wilcoxon $p = 0.03125$, $W^+ = 27, W^- = 1$).*

---

## Table S2 | Complete 9-Corridor (18-Cell) 100%-Scale Full-City Ingolstadt (`InTAS`) Ground Truth

Sources: `05_experiment_runs/stage2_breakthrough_20261204/intas_ground_truth_{cid}_summary.json` (`22,571` loaded morning-peak vehicles; `0` parameter leakage across all 54 full-city runs; `c10*` and `c12*` completed under `t44880`, bringing blind coverage to **6/6**). Baseline equal-service intensity: `268.21 g CO₂/km` (`F`), `268.49 g CO₂/km` (`R`).

> **V2 Factual Correction vs V1**: Unlike our Berlin subnetworks (`--time-to-teleport -1`), `InTAS` uses the official scenario's default `SUMO` deadlock-clearing teleports (`no_eco` baseline `9` teleports in `F`, `1` in `R`). V1 errantly described `InTAS` as `"zero teleports"`; exact run-by-run `tp (0/e/m)` and `col (0/e/m)` counts directly extracted from `sumo_stats` are reported below.

| Corridor | Role | Regime | `eco_ead` $\Delta E$ (kg) | `eco_ead` $\Delta$VKT (km) | `eco_ead` $\Delta\text{g/km}$ | `3-Ch` $\Delta E$ (kg) | `3-Ch` $\Delta$VKT (km) | `3-Ch` $\Delta\text{g/km}$ | $I_{\text{g/km}}$ | $\alpha_R(e)$ / $\alpha_R(m)$ | Teleports `0/e/m` | Collisions `0/e/m` |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `intas_c01` | Dev | `F` | −209.5 | −955.4 | **+0.59** | +120.6 | −182.9 | +2.11 | −1.52 | 0.8713 / 1.0012 | `9 / 9 / 12` | `5 / 3 / 1` |
| `intas_c01` | Dev | `R` | −101.8 | −795.4 | **+1.43** | +52.1 | −1.8 | **+0.67** | **+0.76** | 0.8340 / 0.9972 | `1 / 12 / 7` | `1 / 2 / 2` |
| `intas_c03` | Dev | `F` | +555.0 | −1,185.6 | **+10.98** | +133.2 | −147.8 | **+2.15** | **+8.83** | 0.8992 / 1.0032 | `9 / 13 / 7` | `5 / 2 / 1` |
| `intas_c03` | Dev | `R` | −21.8 | −329.1 | **+0.85** | +25.3 | −112.7 | **+0.70** | **+0.14** | 0.9365 / 1.0534‡ | `1 / 10 / 5` | `1 / 3 / 2` |
| `intas_c05` | Dev | `F` | +132.9 | −11.7 | **+1.69** | +114.0 | +173.2 | **+0.84** | **+0.85** | 0.9984 / 0.9940 | `9 / 12 / 10` | `5 / 4 / 3` |
| `intas_c05` | Dev | `R` | +172.8 | +322.6 | **+1.09** | **−58.8** | −69.3 | **−0.51** | **+1.60** | 1.0144 / 1.0313 | `1 / 10 / 12` | `1 / 4 / 3` |
| `intas_c02*` | **Blind** | `F` | +110.3 | +289.9 | **+0.40** | +113.5 | −211.7 | +2.12 | −1.71 | 1.0023 / 1.0037 | `9 / 6 / 18` | `5 / 3 / 4` |
| `intas_c02*` | **Blind** | `R` | +75.7 | −150.5 | **+1.47** | +25.6 | −100.0 | **+0.67** | **+0.81** | 0.9478 / 1.0044 | `1 / 5 / 7` | `1 / 2 / 0` |
| `intas_c04*` | **Blind** | `F` | +28.4 | +77.6 | **+0.09** | +165.7 | +385.5 | +0.77 | −0.67 | 0.9983 / 1.0019 | `9 / 9 / 7` | `5 / 6 / 2` |
| `intas_c04*` | **Blind** | `R` | +47.8 | −131.6 | **+1.06** | **−37.9** | −94.8 | **−0.16** | **+1.21** | 0.9829 / 0.9908 | `1 / 5 / 11` | `1 / 3 / 5` |
| `intas_c06*` | **Blind** | `F` | +811.6 | −1,395.9 | **+14.96** | +183.5 | +339.0 | **+1.14** | **+13.81** | 0.9898 / 0.9893 | `9 / 98 / 13` | `5 / 4 / 0` |
| `intas_c06*` | **Blind** | `R` | −103.2 | −494.1 | **+0.38** | +110.9 | +288.0 | +0.42 | −0.05 | 0.9147 / 1.0076 | `1 / 11 / 8` | `1 / 5 / 3` |
| `intas_c08*` | **Blind** | `F` | +112.5 | +380.8 | **+0.13** | +621.3† | −1,320.8 | +12.29† | −12.16 | 1.0361 / 0.9937 | `9 / 2 / 115†` | `5 / 0 / 1` |
| `intas_c08*` | **Blind** | `R` | +83.0 | +20.4 | **+0.98** | **−25.0** | −248.6 | **+0.53** | **+0.45** | 0.9764 / 0.9644 | `1 / 6 / 5` | `1 / 2 / 3` |
| `intas_c10*` | **Blind** | `F` | +263.2 | −64.3 | **+3.48** | **−77.7** | +179.8 | **−1.56** | **+5.03** | 1.0014 / 1.0031 | `9 / 19 / 3` | `5 / 4 / 0` |
| `intas_c10*` | **Blind** | `R` | +6.2 | −132.7 | **+0.53** | +97.7 | −20.8 | +1.31 | −0.78 | 0.9835 / 1.0029 | `1 / 1 / 10` | `1 / 0 / 4` |
| `intas_c12*` | **Blind** | `F` | +124.2 | +87.0 | **+1.25** | **−12.1** | +127.4 | **−0.57** | **+1.82** | 1.0038 / 1.0030 | `9 / 3 / 7` | `5 / 1 / 3` |
| `intas_c12*` | **Blind** | `R` | −37.9 | −158.0 | **+0.06** | +100.9 | +125.9 | +0.85 | −0.79 | 0.9058 / 0.9743 | `1 / 2 / 6` | `1 / 0 / 3` |

*Totals: `eco_ead` degrades equal-service `g CO₂ / served-km` in **18/18 cells (100%: 9/9 `F` & 9/9 `R`, exact two-sided sign test $p = 0.0039$ per regime)**. `eco_3ch_protected` beats `eco_ead` on `g/km` in **11/18** (`5/9 F, 6/9 R`), delivers net-negative `g/km` in **4/18**, net-negative raw CO₂ in **5/18**, and maintains mean dynamic corridor flow ratio $\bar{\alpha}_R(m) = 1.0029$ (versus `eco_ead` $\bar{\alpha}_R(e) = 0.9440$). †`intas_c08* F`: long-green cycle shift (`69 s → 60 s`, `115` teleports) resolved immediately under `R` (`−25.0 kg`, `5` teleports). ‡`intas_c03 R`: +5.34% rerouting attraction consistent with equation (2).*

---

## Table S3 | Complete Coupled `SUMO ↔ Open Berlin 1% MATSim` (`20it × 3 outer`) Summaries (`7/7` Dev + Portfolio)

Sources: `05_experiment_runs/stage2_breakthrough_20261204/t115_coupled_v2/{cid}/seed_1001/t115_coupled_summary.json` (`c07` & `c09` completed under `t44877`, bringing coverage to **7/7**) and `t115_joint_multi_v2/joint_c01_c03_c05/seed_1001/t115_coupled_summary.json`. All runs enforce zero-leakage single-plan behavioral restriction (`CoupledOfficialRestrictedScenario.java`).

| Unit | Reg. | 3-km `e` (kg) | 3-km `m` (kg) | $I_{3\text{km}}$ (kg) | $N_{3\text{km}}$ (kg) | Peak `e` (kg) | Peak `m` (kg) | 24h car `e` (kg) | 24h car `m` (kg) | 24h+PT `e` (kg) | 24h+PT `m` (kg) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `c01` | `F` | −1,123.8 | +85.0 | −1,208.8 | −85.0 | −2,463.0 | −32.3 | −28,007.3 | −8,683.9 | −28,017.4 | −8,722.2 |
| `c01` | `R` | −4,497.8 | −3,575.2 | −922.7 | **+3,575.2** | −10,889.5 | −4,081.9 | +14,055.4 | +43,427.4 | +13,411.2 | +45,257.0 |
| `c01` | `A` | −3,178.9 | −231.5 | −2,947.4 | **+231.5** | +1,472.2 | +817.1 | −63,819.9 | +17,858.9 | −61,815.8 | +19,865.5 |
| `c03` | `F` | +47.5 | +31.4 | **+16.1** | −31.4 | −30.8 | −46.8 | −32,950.5 | −32,966.6 | −32,925.5 | −32,941.6 |
| `c03` | `R` | +2,692.8 | −3,105.5 | **+5,798.3** | **+3,105.5** | +1,904.8 | −10,476.0 | +7,744.1 | +1,653.2 | +5,574.5 | −606.0 |
| `c03` | `A` | −574.6 | −594.9 | **+20.3** | **+594.9** | +4,735.8 | +4,715.5 | −36,641.4 | −36,661.7 | −39,296.9 | −39,317.2 |
| `c05` | `F` | +9.1 | −0.8 | **+9.9** | **+0.8** | +191.0 | −1.2 | −21,690.7 | −11.6 | −21,716.0 | −11.6 |
| `c05` | `R` | −2,440.8 | −0.7 | −2,440.1 | **+0.7** | +404.6 | −0.7 | +17,374.3 | −0.7 | +13,760.0 | −0.7 |
| `c05` | `A` | −1,162.1 | −1,832.2 | **+670.2** | **+1,832.2** | −6,954.3 | +1,979.7 | −54,906.2 | −4,637.5 | −53,163.1 | −7,838.3 |
| `c07` | `F` | +76.8 | +62.3 | **+14.4** | −62.3 | −134.4 | +432.4 | −30,035.9 | −19,706.1 | −30,044.7 | −19,666.8 |
| `c07` | `R` | −193.9 | −3,925.4 | **+3,731.5** | **+3,925.4** | −1,898.3 | −13,444.8 | −16,359.9 | −14,008.2 | −19,071.6 | −18,825.7 |
| `c07` | `A` | −3,287.7 | −4,917.4 | **+1,629.7** | **+4,917.4** | −3,725.8 | −936.8 | −35,990.4 | −31,269.4 | −35,041.8 | −35,234.2 |
| `c09` | `F` | +28.2 | +21.7 | **+6.6** | −21.7 | +28.2 | +21.7 | +28.2 | +21.7 | +28.2 | +21.7 |
| `c09` | `R` | −4,179.8 | +3,721.2 | −7,901.1 | −3,721.2 | +3,737.9 | +11,563.5 | +8,157.1 | +102.8 | +6,835.1 | −4,162.3 |
| `c09` | `A` | −639.3 | −2,491.2 | **+1,851.9** | **+2,491.2** | +5,994.1 | +2,048.8 | −26,658.5 | −16,690.0 | −26,058.0 | −17,198.1 |
| `c11` | `F` | +20.4 | −10.9 | **+31.3** | **+10.9** | +6.4 | +3.3 | −23,293.3 | −23,499.3 | −23,319.7 | −23,539.2 |
| `c11` | `R` | −2,279.8 | +2,895.0 | −5,174.8 | −2,895.0 | −7,681.5 | +4,175.0 | +52,130.5 | +12,437.8 | +49,408.1 | +10,385.0 |
| `c11` | `A` | −5,635.4 | −2,297.8 | −3,337.7 | **+2,297.8** | +1,739.7 | +8,737.0 | −32,277.3 | −49,867.3 | −29,537.3 | −47,803.3 |
| `c13` | `F` | +45.2 | −0.4 | **+45.6** | **+0.4** | +45.2 | −0.4 | +40.3 | +0.5 | +40.3 | +0.5 |
| `c13` | `R` | −8,637.3 | −3,171.3 | −5,466.0 | **+3,171.3** | −4,020.6 | −4,192.8 | +9,195.8 | +20,467.3 | +7,633.4 | +17,356.3 |
| `c13` | `A` | −2,084.5 | −5,068.4 | **+2,983.9** | **+5,068.4** | +2,328.8 | +3,216.3 | +3,135.7 | −81,223.4 | +119.8 | −76,764.3 |
| **`joint_135`** | `F` | −216.9 | −398.5 | **+181.5** | **+398.5** | −2,103.2 | −47.6 | −32,909.3 | −40,119.7 | −32,932.0 | −40,130.2 |
| **`joint_135`** | `R` | −654.0 | −3,810.1 | **+3,156.0** | **+3,810.1** | +1,479.8 | −5,759.6 | −875.4 | −19,214.7 | −3,823.8 | −21,059.2 |
| **`joint_135`** | `A` | −1,107.9 | −1,779.8 | **+671.9** | **+1,779.8** | **+7,382.3** | **−1,591.6** | **+27,191.3** | **−13,281.3** | **+23,784.9** | **−15,480.7** |

*Across all 7 single development corridors (`c01–c13`): **$N_{3\text{km}}(A)$ is 7/7 positive** (mean **+2,490.5 kg**, median +2,297.8 kg, 95% bootstrap CI $[+1,220.8, +3,826.6]\text{ kg}$, exact Wilcoxon **$p = 0.0156$**); $I_{3\text{km}}(A)$ is 5/7 positive (mean +124.4 kg, $p = 0.8125$); $N_{3\text{km}}(R)$ is 5/7 positive (mean +1,023.1 kg, $p = 0.375$); $N_{24\text{h+PT}}(A)$ is 6/7 positive (mean **+29.18 t day⁻¹**, median +35.23 t, 95% CI $[+7.51, +49.91]\text{ t}$, exact Wilcoxon $p = 0.0781$). Naive isolated sum (`c01+c03+c05`, `A`) for `eco_ead`: **−155.37 t** car-only / **−154.28 t** +PT (flips to **+27.19 t / +23.78 t** under simultaneous `joint_c01_c03_c05`).*

---

## Table S4 | Zero-Leakage Single-Plan Cross-City Dual-Channel Contrast (`Leipzig v1.3` vs `Los Angeles WSC v1.1`, `1%`)

Sources: `05_experiment_runs/stage4_breakthrough_20261204/cross_city_dual_channel/{city}/cross_city_{city}_summary.json` (35 congested peak arterial links per city). `R` re-executed under `t45149` (`exit_code = 0`) after patching `GenericCrossCityMATSimRunner.java` to prune all non-selected warmup plans when `D == 0 || M == 0` (**`11,596` agents pruned in Leipzig; `26,009` in Los Angeles**).

| City | Regime | $\ell$ | $\Delta$Target Trav. (%) | $\Delta E_{\text{peak}}$ (kg) | $\Delta E_{\text{24h}}$ (kg) | $\Delta E_{\text{24h+UBA PT}}$ (kg) | $\Delta$Car VKT (km) | $\Delta$PT pkm | $\Delta$Car / $\Delta$PT legs |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| Leipzig | `F` | 0.25 | −5.05% | +4,613.9 | +8,432.8 | +8,468.4 | 0.0 | +548.2 | `0 / 0` |
| Leipzig | `F` | 0.45 | −14.39% | +11,237.7 | +45,626.4 | +45,781.8 | 0.0 | +2,390.0 | `0 / 0` |
| Leipzig | **`R` (zero-leak)** | 0.25 | −10.29% | −2,524.6 | −4,768.7 | −5,114.4 | −28,324.7 | −5,319.0 | **`+1 / −5`** |
| Leipzig | **`R` (zero-leak)** | 0.45 | −25.00% | **+6,585.7** | **+757.6** | **+139.4** | −77,184.8 | −9,510.6 | **`+1 / −9`** |
| Leipzig | `A` | 0.25 | −4.70% | +6,909.6 | +34,287.8 | +37,855.6 | −198,965.1 | +54,889.6 | `+72 / +47` |
| Leipzig | `A` | 0.45 | −19.12% | +11,046.7 | +9,293.4 | +17,160.1 | **−219,598.0** | **+121,025.3** | `+150 / +80` |
| Los Angeles | `F` | 0.25 | −5.44% | +703.3 | +149,790.5 | +149,682.5 | −50,990.3 | −1,660.4 | `−21 / −1` |
| Los Angeles | `F` | 0.45 | −12.78% | +16,506.1 | **+459,491.8** | +459,138.6 | −73,081.7 | −5,432.7 | `−28 / +1` |
| Los Angeles | **`R` (zero-leak)** | 0.25 | −7.46% | **+6,070.2** | **+190,136.7** | **+191,668.5** | −221,568.9 | +23,566.5 | **`−36 / −3`** |
| Los Angeles | **`R` (zero-leak)** | 0.45 | −28.48% | **+22,836.4** | **+435,842.1** | **+435,910.4** | −71,611.2 | +1,051.1 | **`−66 / −7`** |
| Los Angeles | `A` | 0.25 | −8.16% | +16,013.1 | −85,171.2 | −77,968.3 | **+303,834.7** | +110,813.8 | `+81 / +56` |
| Los Angeles | `A` | 0.45 | −18.26% | +16,272.1 | −152,916.4 | −163,815.3 | **+165,564.8** | **−167,676.7** | `−232 / −82` |

### Audit Sub-Table S4b | Superseded Legacy 5-Plan `R` Outputs (Preserved in `*.legacy_5plan_bak.json`)

| City | $\ell$ | Legacy `R` $\Delta E_{\text{peak}}$ (kg) | Legacy `R` $\Delta E_{\text{24h}}$ (kg) | Legacy $\Delta$Car / $\Delta$PT legs | Diagnosis |
|---|---:|---:|---:|---|---|
| Leipzig | 0.25 | +2,550.1 | −42,006.7 | `+8 / −21` | `ChangeExpBeta` selected non-car warmup plans |
| Leipzig | 0.45 | +2,755.0 | −20,788.3 | `−12 / −48` | Eliminated by `t45149` single-plan pruning |
| Los Angeles | 0.25 | −20,025.4 | −117,694.5 | `−149 / +159` | Severe warmup-plan mode leak (+159 PT legs!) |
| Los Angeles | 0.45 | −25,910.8 | −8,483.8 | `−93 / +124` | Inverted peak sign; zero-leak `R` yields **+22.84 t** |

---

## Table S5 | Complete Uniform `n = 2` 2D Applicability Phase Diagram (`110 / 110` Runs, `berlin_mitte_c01`)

Source: `05_experiment_runs/stage5_breakthrough_20261204/applicability_phase_diagram/berlin_mitte_c01/applicability_phase_diagram_summary.json` (`t44878`, `col = 2, tp = 2` across all 110 runs; $I > 0$ in **24/25 = 96%** of cells, exact two-sided sign test $p = 1.55 \times 10^{-6}$).

| Load Scale | $p_{\text{eff}} = 10\%$ (`I` / `N` kg) | $25\%$ (`I` / `N` kg) | $50\%$ (`I` / `N` kg) | $75\%$ (`I` / `N` kg) | $100\%$ (`I` / `N` kg) |
|---|---:|---:|---:|---:|---:|
| **`0.75×`** | +3.8 / +1.4 | +0.3 / −0.2 | +846.4 / +1.1 | +1,237.6 / +1.2 | +266.2 / −1.7 |
| **`0.90×`** | +4.7 / +6.5 | +2,786.4 / +1.7 | +1,406.2 / +0.6 | +1,197.4 / +0.4 | +1,391.7 / +5.6 |
| **`1.00×`** | **+2,862.3 / +417.8** | **+701.2 / +414.5** | **+608.7 / +414.8** | **+191.7 / +415.6** | **+1,942.8 / +413.5** |
| **`1.15×`** | −1.9 / **+910.4** | +2.3 / **+923.3** | +200.1 / **+920.5** | **+2,611.5 / +906.9** | **+2,442.9 / +916.5** |
| **`1.30×`** | **+1,869.1** / −21.5 | **+1,910.5** / +2.0 | **+2,751.4** / −34.0 | **+2,047.0** / −25.7 | **+2,217.7** / −3.6 |

---

## Table S6 | Pre-Registration Firewall Lock & Immutable Cryptographic Digests

- **Freeze manifest**: `05_experiment_runs/stage3_breakthrough_20261204/preregistration_freeze_v1/PREREGISTRATION_FREEZE_STAGE3.json`
- **Frozen timestamp (UTC)**: `2026-12-04T15:41:08Z`
- **Held-out directories extracted at freeze time**: `[]` (verified empty)
- **`PREDICTIONS_BEFORE_EVALUATION.csv` SHA-256**: `5f017b33c5c8e156e24b73b41d532fcd6d7bd05381547c97df62a89922f27abc`
- **Frozen controller `stage1_2_physics_optimal_controllers.py` SHA-256**: `86509c486368dcc805b92964ee0f497b3fa8bae9c9c66a551ea6aa76737049d3`
- **Frozen `Model P0` structural weights** (`[intercept, is_e, is_e*qs, (1-is_e)*qs]`): `[8.496648, -44.116772, 140.477726, -26.352327]`
- **Frozen `Model P` 3-Ch weights** (`[intercept, dE_m, ell*qs, is_e*qs]`): `[-0.280608, -6.979614, -170.344508, 173.886186]`
- **Frozen `Baseline 1` weights** (`[intercept, dE_m]`): `[123.161658, -21.908946]` *(negative slope caused by pooling bifurcated near-saturated `c01`)*

---

## Table S7 | Post-Hoc Sub-Critical Regime Diagnostic (Explicitly Separate from Frozen Lock)

Fitting strictly on the 6 sub-critical development corridors (`c03, c05, c07, c09, c11, c13`, excluding saturated `c01`, $\max\rho_0 = 0.915$) and evaluating on the same 7 blind held-out corridors ($\max\rho_0 \in [0.141, 0.484]$, $n = 14$ cells):
- Equation: $\widehat{\Delta E}_{\text{whole}} = 0.8429 + 1.0441\,\Delta E_{\text{micro}}$
- Performance: **`MAE = 1.633 kg`**, **`RMSE = 2.001 kg`**, **Pearson $r = 0.9894$ ($p = 1.96 \times 10^{-11}$)**, **Spearman $\rho = 0.9385$**, **Sign accuracy = `71.4%` (10/14)**.
- Blind held-out 3-channel ablation monotonicity ($n = 7$): `eco_ead` mean **`+10.581 kg`** (1/7 save) → `eco_2ch_only` **`+4.834 kg`** (1/7 save; −5.75 kg Ch. 1–2) → **`eco_3ch_protected` `−2.110 kg`** (6/7 save; **−6.94 kg = 55% strictly from Ch. 3**).

---

## Table S8 | Exact $2^3$ (8-Coalition) Cooperative-Game `R/D/M` Shapley & Möbius Attribution (`c01` & `c03`)

Completed on `gpu1` (`t44315` `c01`, `130,275 s`; `t44316` `c03`, `115,057 s`, `20it × 3 outer`, single-plan zero-leakage; archived on `311linux` in `t115_coupled_v2/{cid}/seed_1001/t115_coupled_summary.json`, pre-Shapley backups preserved as `.pre_shapley8_bak`).

### S8a | All 8 Coalition Outcomes ($\Delta E$ vs `no_eco`, kg)

| Corr. | Coal. | `e` 750 m | `e` 3-km | `e` Peak | `e` 24h+PT | `m` 750 m | `m` 3-km | `m` Peak | `m` 24h+PT |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `c01` | `F` | −8.7 | −1,123.8 | −2,463.0 | −28,017.4 | **−821.2** | +85.0 | −32.3 | −8,722.2 |
| `c01` | `R` | −1,429.7 | −4,497.8 | −10,889.5 | +13,411.2 | −661.8 | −3,575.2 | −4,081.9 | +45,257.0 |
| `c01` | `D` | +289.2 | −454.0 | +11,141.1 | −4,034.1 | +145.9 | **−1,327.6** | **−6,340.6** | **−21,696.0** |
| `c01` | `M` | −1,000.6 | +167.5 | +4,435.6 | −32,177.0 | −706.4 | +2,529.8 | **−4,314.1** | **−56,206.1** |
| `c01` | `RD` | −270.4 | −1,763.3 | −7,156.5 | +12,294.1 | **−623.4** | −555.3 | **−14,329.4** | **−20,031.8** |
| `c01` | `RM` | +102.0 | −1,639.2 | +2,125.7 | +7,355.0 | **−1,127.0** | **−2,235.1** | **−6,659.0** | **−16,239.0** |
| `c01` | `DM` | +2,729.9 | −6,707.2 | −9,827.5 | −20,047.4 | **−676.9** | −1,182.5 | +7,125.3 | +20,074.4 |
| `c01` | `A` | −507.4 | −3,178.9 | +1,472.2 | −61,815.8 | **−1,057.6** | −231.5 | **+817.1** | +19,865.5 |
| `c03` | `F` | +16.7 | +47.5 | −30.8 | −32,925.5 | **−4.9** | **+31.4** | **−46.8** | **−32,941.6** |
| `c03` | `R` | +171.0 | +2,692.8 | +1,904.8 | +5,574.5 | **−391.3** | **−3,105.5** | **−10,476.0** | **−606.0** |
| `c03` | `D` | +1,330.5 | −4,091.5 | −6,582.0 | −34,904.8 | **+1,310.0** | **−4,121.6** | **−6,612.1** | **−34,934.9** |
| `c03` | `M` | −366.8 | −13.3 | −13.3 | −13.3 | **−784.7** | **−1,310.6** | **−2,618.7** | **−53,562.7** |
| `c03` | `RD` | −353.3 | −3,955.5 | −2,891.0 | −47,396.4 | +1,000.5 | **−5,006.5** | **−3,970.9** | −8,424.1 |
| `c03` | `RM` | +1,378.9 | +6,475.9 | −5,051.7 | +11,530.6 | **+1,365.6** | **+6,448.2** | **−5,079.5** | **+11,502.8** |
| `c03` | `DM` | −28.3 | −5,686.4 | +6,222.6 | −10,278.6 | **−261.0** | **−6,075.6** | **−3,996.7** | **−10,871.0** |
| `c03` | `A` | +434.8 | −574.6 | +4,735.8 | −39,296.9 | **+417.6** | **−594.9** | **+4,715.5** | **−39,317.2** |

*Note: On `c03`, `eco_3ch_protected` beats `eco_ead` in **8/8 coalitions** on both 3-km catchment peak and full-Berlin peak CO₂. On `c01`, `eco_3ch_protected` saves SUMO 750 m CO₂ in **7/8 coalitions** (−623.4 to −1,127.0 kg; `DM` improvement $I = +3,406.8\text{ kg}$).*

### S8b | Exact Shapley Values ($\phi_R, \phi_D, \phi_M$) & Möbius Interactions ($i_{RD}, i_{RM}, i_{DM}, i_{RDM}$; kg)

| Corr. | Strategy | Boundary | $A - F$ | $\phi_R$ | $\phi_D$ | $\phi_M$ | $i_{RD}$ | $i_{RM}$ | $i_{DM}$ | $i_{RDM}$ |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `c01` | `eco_ead` | SUMO 750 m | −498.7 | −1,462.3 | +711.1 | +252.4 | +861.4 | +2,523.6 | +3,432.6 | −5,201.3 |
| `c01` | `eco_ead` | 3-km peak | −2,055.1 | −467.9 | −980.0 | −607.2 | +2,064.7 | +1,567.3 | −7,544.5 | +3,270.2 |
| `c01` | `eco_ead` | Full peak | +3,935.2 | −2,476.9 | +2,561.9 | +3,850.2 | −9,871.1 | +6,116.5 | −27,867.3 | +23,480.7 |
| `c01` | `eco_ead` | **24h+PT** | −33,798.5 | **+9,196.7** | −13,227.1 | −29,768.1 | −25,100.4 | −1,896.6 | −11,853.6 | **−56,200.1** |
| `c01` | `3-Ch` | SUMO 750 m | −236.4 | −272.1 | +356.8 | −321.1 | −928.7 | −580.0 | −937.6 | +968.5 |
| `c01` | `3-Ch` | 3-km peak | −316.4 | −1,568.5 | +81.6 | +1,170.4 | +4,432.4 | −1,104.8 | −2,299.8 | +1,283.5 |
| `c01` | `3-Ch` | Full peak | +849.4 | −5,174.9 | +587.9 | +5,436.4 | −3,939.3 | +1,704.7 | +17,747.7 | −24.0 |
| `c01` | `3-Ch` | **24h+PT** | +28,587.7 | **+24,862.0** | +9,542.2 | −5,816.5 | −52,315.0 | −14,012.2 | +89,254.2 | +12,139.1 |
| `c03` | `eco_ead` | SUMO 750 m | +418.2 | +216.2 | +92.3 | +109.7 | −1,838.1 | +1,591.3 | −975.3 | +555.5 |
| `c03` | `eco_ead` | 3-km peak | −622.1 | +3,689.9 | −5,783.4 | +1,471.4 | −2,509.3 | +3,844.0 | −1,534.0 | +1,131.8 |
| `c03` | `eco_ead` | Full peak | +4,766.6 | −75.0 | +1,318.8 | +3,522.7 | +1,755.4 | −6,974.0 | +12,787.1 | +1,796.2 |
| `c03` | `eco_ead` | **24h+PT** | −6,371.4 | **+3,002.6** | −28,141.6 | +18,767.6 | −50,991.6 | −26,956.1 | −8,286.0 | +10,429.4 |
| `c03` | `3-Ch` | SUMO 750 m | +422.6 | +404.2 | +441.6 | −423.2 | +76.8 | +2,536.7 | −791.2 | −1,548.6 |
| `c03` | `3-Ch` | 3-km peak | −626.3 | +1,926.9 | −4,843.0 | +2,289.8 | +2,252.0 | +10,895.7 | −612.0 | −4,530.1 |
| `c03` | `3-Ch` | Full peak | +4,762.3 | −542.3 | +1,931.1 | +3,373.5 | +13,070.3 | +7,968.3 | +5,187.2 | −1,897.3 |
| `c03` | `3-Ch` | **24h+PT** | −6,375.6 | **+16,559.2** | −11,792.2 | −11,142.6 | −5,824.9 | +32,729.8 | +44,685.0 | **−87,686.8** |

*Efficiency identity verified to `0.0 kg`: $\phi_R + \phi_D + \phi_M = A - F$ on all 16 rows. Key finding: **$\phi_R > 0$ in 4/4 full-Berlin 24h+PT decompositions**.*

---

## Table S9 | High-Resolution Open Berlin `10%` (`526,111` Agents) vs `1%` (`52,263` Agents) Scale-Invariance Audit

### Input Provenance (`gpu1:/data/erzhu419/open_berlin_v6p4_10pct`, `DOWNLOAD_VERIFIED.ok`)
- Official upstream archive: `berlin-v6.4.output_plans.xml.gz` (`1,082,201,350 B`, SHA-256 `9731253292124ef969dc5e63eaae610ca99a3dc02e13f36495e5f52f7fef0ab3`).
- Stream-filtered equilibrium plans: exact **`526,111 / 526,111`** `selected="yes"` plans extracted from `2,630,555` stored plans (`5,084,862` daily legs; uncompressed XML `4,452,967,654 B`, SHA-256 `fde19f84e774627c596628b21fec1e04cc8d5c7a80419e940b446782f541fc3e`; all 7 companion files verified via `gzip -t` and XML SHA-256).
- Isolated coupler: `scripts/stage5_breakthrough/stage2_1_berlin_outer_loop_coupler_10pct.py` (cache guarded strictly by `matsim_sample == '1pct' and iters == 20`; `-Xmx36g`; `10` inner iterations × `1` outer pass).
- Authoritative summaries (`311linux`): `t115_joint_multi_10pct_v1/joint_c01_c03_c05/seed_1001/t115_coupled_summary.json` (`t45154`, `63,009.4 s`, `exit_code = 0`) and `t115_coupled_10pct_v1/berlin_mitte_c01/seed_1001/t115_coupled_summary.json` (`t45155`, `60,675.9 s`, `exit_code = 0`).

| Unit | Sample | Reg. | $\alpha_e / \alpha_m$ | 3-km `e` / `m` (kg) | Peak `e` / `m` (kg) | 24h car `e` / `m` (t) | 24h+PT `e` / `m` (t) | **$I_{24\text{h+PT}}$ (t)** | **$N_{24\text{h+PT}}$ (t)** | $\Delta$VKT `e` / `m` (km) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `joint_135` | `1%` | `F` | `1.000 / 1.000` | −216.9 / −398.5 | −2,103.2 / −47.6 | −32.91 / −40.12 | −32.93 / −40.13 | **+7.20** | **+40.13** | +4,793 / +3,482 |
| `joint_135` | `10%` | `F` | `1.000 / 1.000` | +3,125.6 / −224.9 | −153.6 / +94.3 | **+40.90** / +4.11 | **+40.89** / +4.10 | **+36.79** | −4.10 | +379 / +254 |
| `joint_135` | `1%` | `R` | `0.955 / 1.055` | −654.0 / −3,810.1 | +1,479.8 / −5,759.6 | −0.88 / −19.21 | −3.82 / −21.06 | **+17.24** | **+21.06** | +76,903 / +15,884 |
| `joint_135` | `10%` | `R` | `0.881 / 1.010` | −70.9 / +2,388.5 | +978.5 / +3,388.6 | **+177.79** / **−14.07** | **+178.25** / **−13.91** | **+192.16** | **+13.91** | +8,206 / +21,554 |
| `joint_135` | `1%` | `A` | `1.162 / 1.158` | −1,107.9 / **−1,779.8** | +7,382.3 / −1,591.6 | **+27.19** / **−13.28** | **+23.78** / **−15.48** | **+39.27** | **+15.48** | +14,879 / −35,174 |
| `joint_135` | `10%` | `A` | `0.927 / 1.020` | −1,494.1 / **−1,659.1** | −2,525.1 / −2,336.3 | **+18.10** / **−36.58** | **+15.69** / **−37.45** | **+53.14** | **+37.45** | −107,597 / −196,915 |
| `c01` (iso) | `10%` | `F` | `1.000 / 1.000` | +1,774.8 / +449.9 | −30.8 / +178.0 | +51.70 / +6.23 | +51.69 / +6.22 | **+45.47** | −6.22 | +188 / +283 |
| `c01` (iso) | `10%` | `R` | `0.750 / 1.041` | +2.5 / −656.2 | +2,709.4 / +567.7 | −8.37 / +77.09† | −8.27 / +77.39† | −85.66† | −77.39† | +5,363 / +5,754 |
| `c01` (iso) | `10%` | `A` | `0.750 / 0.993` | +1,512.2 / +2,332.9 | +1,962.4 / −4,649.2 | −11.11 / **−89.66** | −15.21 / **−86.53** | **+71.32** | **+86.53** | −61,409 / −315,735 |

*Portfolio `I_24h+PT > 0` in **6/6 scale × regime cells** (exact two-sided sign test $p = 0.03125$). `N_3km(A)` matches across 10× scale to **93.2%** (`1,659.1 / 1,779.8 kg`). †Isolated `c01` `10%` `R`: `eco_3ch_protected` attracts +4.1% extra corridor flow ($\alpha = 1.041$), illustrating equation (2)'s attraction rebound under pure rerouting; under full adaptation `A` it shifts to **−86.53 t day⁻¹** (`+48,107 PT pkm`). Non-additivity at `10%` scale: isolated `c01 eco_ead` (`R: −8.27 t`, `A: −15.21 t`) flips to **+178.25 t (`R`)** and **+15.69 t (`A`)** when deployed simultaneously across `c01+c03+c05`.*

---

## Table S10 | Completed Cluster Task Provenance Ledger (`scheduleurm` — All Terminal `exit_code = 0`)

| Task ID | Node | Description | Wall Time | Exit | Synced to `311linux` |
|---|---|---|---:|---:|---|
| `t44319` | cluster | Berlin `Dev7` SUMO panel (84 runs, 3 paired seeds) | 8,451 s | `0` | Yes |
| `t44879` | cluster | Berlin **Blind `HeldOut7`** SUMO panel (84 runs, post-freeze) | 2,032 s | `0` | Yes |
| `t44878` | cluster | Uniform `n=2` 2D `(load × p_eff)` phase diagram (110 runs) | — | `0` | Yes |
| `t44880` | `311linux` | Final 2 blind `InTAS` corridors (`intas_c10*, c12*`; 6/6 blind) | — | `0` | Native |
| `t44877` | `gpu1` | Resumed Berlin `c07 + c09` coupled `1%` `F/R/A` (7/7 dev) | 63,412 s | `0` | Yes |
| `t44315` | `gpu1` | Exact $2^3$ `R/D/M` Shapley attribution on `berlin_mitte_c01` | 130,275 s | `0` | Yes |
| `t44316` | `gpu1` | Exact $2^3$ `R/D/M` Shapley attribution on `berlin_mitte_c03` | 115,057 s | `0` | Yes |
| `t45149` | `311linux` | Zero-leakage single-plan `R` rerun: Leipzig & Los Angeles | 3,336 s | `0` | Native |
| `t45154` | `gpu1` | Open Berlin **`10%`** (`526,111` agents) `joint_c01_c03_c05` | 63,009 s | `0` | Yes |
| `t45155` | `gpu1` | Open Berlin **`10%`** (`526,111` agents) isolated `c01` | 60,676 s | `0` | Yes |

---

## Historical Archive Preservation Note (`2026-10-16 – 2026-11-25`)

In full compliance with repository governance (`AGENTS.md`), all archived engineering diagnostics and terminal records from the superseded monolithic whole-city `SUMO` lifecycle exploration (`62,415` physical bodies, `215,889` edges, `phase7_*` directories) remain strictly preserved and unmodified on `311linux`, including:
- Terminal bus-store inventory and unserved PT accounting (`t11465`: 22 served / 1 unserved / 7 downstream not executed; `2,116/2,116` bus stops matched);
- Full-reference source-zero initialization check (`t12814`, `62,415` bodies, 1-s held-stock validation `124,830` intervals, 0 unknown emission intervals);
- Long connector offline diagnosis (`phase7_long_connector_cause_20261125/analysis/attempt_1/FINAL_RESULT.json`: `158220534 -> 575620718#0`, `source_adjacent_roads_have_no_native_direct_turn`, `40,549.40 m` passenger connector versus `45.74 m` ignored-turn comparison; 1 backward-position record unresolved).

No scientific claim in Paper 1 extrapolates from those unexecuted monolithic studies; they remain archived solely as engineering provenance motivating our dimensionless multi-scale outer-loop architecture.

---

## Claim–Evidence Gate Register (100% Traceable Audit — 17/17 PASS)

| Gate | Main-Text Claim | Exact Verified Metric | Authoritative Source Path (`311linux`) | Status |
|---|---|---|---|---|
| **G0** | Independent Berlin `TEU` empirical check | 2023 ($n=54$): `37.28` vs `36.47 km/h` (bias `−0.81`, $r=0.511$); 2019 ($n=67$): `40.19` vs `36.69` | `05_experiment_runs/stage0_breakthrough_20261204/stage0_5_gate0_validation_and_lookup_summary.json` | **PASS** |
| **G0** | Exact 16-class `HBEFA 4.2` lookup & `KBA 2022` fleet | `16/16` classes (`N = 1,228,393` Berlin PC) | `04_simulation_assets/emissions/hbefa42_exact_emissions_map.json` | **PASS** |
| **G1** | Cross-model eco-accel fallacy & $v_g \ge 7.5\text{ m/s}$ | `HBEFA +10.7%`, `MOVES +18.3%`; `MOVES +7.14%` @ `6.0` → `−8.05%` @ `7.5 m/s` | `05_experiment_runs/stage3_breakthrough_20261204/movestar_cross_model/movestar_vs_hbefa42_summary.json` | **PASS** |
| **G1** | Local-window mirage & 3-Ch ablation (`dev_sat`) | `eco_ead`: `−31.15%` micro vs `+93.55% (+1,478.1 kg)` whole; `3-Ch`: `−11.50% (−275.5 kg)` | `05_experiment_runs/stage1_breakthrough_20261204/stage1_2_v3p2_summary.json` | **PASS** |
| **G1** | Live 1-Hz cross-model trajectory agreement (`c01`) | `3-Ch`: `−860.0 kg (−35.5%)` HBEFA vs `−452.2 kg (−16.3%)` MOVES (`+203` trips) | `05_experiment_runs/stage3_breakthrough_20261204/movestar_cross_model/movestar_vs_hbefa42_summary.json` | **PASS** |
| **G1** | 100% BEV persistence + urban bus co-benefit | Electricity `−30.34% → −32.41%`; diesel bus CO₂ `−30.09 kg (−11.23%)` | `05_experiment_runs/stage1_breakthrough_20261204/stage1_2_v3p2_paired_results.csv` | **PASS** |
| **G2** | Full-city `InTAS` ground truth (**all 9/9 corridors**) | `18/18` cells `eco_ead` worsens `g/km` (`9/9 F`, `9/9 R`, $p=0.0039$); exact `tp` logged | `05_experiment_runs/stage2_breakthrough_20261204/intas_ground_truth_*_summary.json` | **PASS** |
| **G2** | All **7/7** Berlin dev single coupled (`1%`, `A`) | $N_{3\text{km}}(A)$: `7/7 > 0`, mean `+2,490.5 kg`, exact Wilcoxon $p = 0.0156$ | `05_experiment_runs/stage2_breakthrough_20261204/t115_coupled_v2/*/seed_1001/t115_coupled_summary.json` | **PASS** |
| **G2** | Non-additive joint portfolio `c01+c03+c05` (`1%`, `A`) | `eco_ead +23.78 t` vs `3-Ch −15.48 t` (`+39.27 t/day` swing; iso sum `−154.28 t`) | `05_experiment_runs/stage2_breakthrough_20261204/t115_joint_multi_v2/joint_c01_c03_c05/seed_1001/t115_coupled_summary.json` | **PASS** |
| **G2** | Exact **$2^3$ `R/D/M` Shapley** (`c01` & `c03`) | `4/4` 24h+PT $\phi_R > 0$; `i_RDM = −56.2 / −87.7 t`; `c03` `3-Ch` wins `8/8` peak coalitions | `05_experiment_runs/stage2_breakthrough_20261204/t115_coupled_v2/berlin_mitte_c0{1,3}/seed_1001/t115_coupled_summary.json` | **PASS** |
| **G3** | Immutable SHA-256 pre-registration firewall | `heldout_extracted_at_freeze_time == []`; `sha256 = 5f017b33...` | `05_experiment_runs/stage3_breakthrough_20261204/preregistration_freeze_v1/PREREGISTRATION_FREEZE_STAGE3.json` | **PASS** |
| **G4** | Blind R2 prediction beats both baselines (`n=14`) | `Model P0 MAE = 16.29 kg` (9.2× vs B1 `150.55`, 4.0× vs B2 `64.67`), PI cov `78.6%` | `05_experiment_runs/stage4_breakthrough_20261204/stage4_2_blind_r2_r3_summary.json` | **PASS** |
| **G4** | Independent blind R3 significance (`n=7` untouched) | $I = +12.69\text{ kg}$ (`7/7`, $p=0.0156$); $N = +2.11\text{ kg}$ (`6/7`, $p=0.0312$); Ch.3 = 55% | `05_experiment_runs/stage4_breakthrough_20261204/stage4_2_blind_r2_r3_summary.json` | **PASS** |
| **G4** | **Zero-leakage** Leipzig vs Los Angeles `F/R/A` | LA `R` `+22.84 t` (`+38.4%` vs `F`), `8.6×` at `ℓ=0.25`; `11,596` / `26,009` pruned | `05_experiment_runs/stage4_breakthrough_20261204/cross_city_dual_channel/*/*_summary.json` | **PASS** |
| **G5** | Uniform `n=2` 2D applicability phase diagram | `110/110` runs; `24/25` $I > 0$; critical plateau `N ≈ +415 / +916 kg/h` (`10–100%`) | `05_experiment_runs/stage5_breakthrough_20261204/applicability_phase_diagram/berlin_mitte_c01/applicability_phase_diagram_summary.json` | **PASS** |
| **G5** | **Open Berlin `10%` (`526,111`-agent)** audit | `6/6` portfolio `I > 0` ($p=0.0312$); `N_3km(A)` 93.2% match; non-additivity verified | `05_experiment_runs/stage2_breakthrough_20261204/t115_*_10pct_v1/*/seed_1001/t115_coupled_summary.json` | **PASS** |
| **G6** | All **7 publication figures** (vector PDF + 600-DPI PNG) | Visually verified zero overlap (`Figs. 1–5` + `ED Figs. 1–2`) | `06_figures/paper1_nature_sustainability_20261204/{fig,ed_fig}*.{pdf,png}` | **PASS** |
