# Round 2 Plan-Fidelity, Integrity Audit & Stage 1B Phase 1A Milestone Dossier (`batch_002_stage0b_open_data_and_stage1a_grg_rebuild`)

**Date**: 2026-12-28  
**Project**: `Nature_Emissions` — Paper 1 V8 (*Nature Sustainability*, Route D: *"When eco-driving increases urban carbon emissions"*)  
**Public Verification Repo**: `https://github.com/zhengliang311/Nature_Emissions` (branch `main`; local full-history `master` untouched; single 162.6 MB `berlin.net.xml` excluded from `main` with source pointer)  
**Canonical Web Thread**: `Nature_Emissions-code-gpt` (`https://chatgpt.com/c/6b323b8a-4934-83ee-bb85-39cbd9ef0a71`, reused)  
**Independent Local Tier-1 Audit**: `workflow/03_diagnosis/batch_002_stage0b_open_data_and_stage1a_grg_rebuild/02f_codex_final_p0_zero.md` (**`verdict: pass`, `P0 = 0`, `P1 = 0`** across 173/173 audited tests; expanded cleanly to **233/233 passing pytest tests** with Stage 1B/1C/2A/2B modules!)

---

## 1. Provenance Anchors & Plan-vs-Actual Fidelity Matrix

All V8 Route D requirements from `02_execution_plan/PAPER1_V8_NS_MASTER_PLAN_AND_SLURM_PIPELINE_20261228.md` and `workflow/ROADMAP.md` were implemented strictly without touching V7 archives (`scripts/stage10_v7_rebirth/`):

| Master Plan Module | Status | Concrete Evidence & Delta Notes |
| :--- | :--- | :--- |
| **Stage 0B: Historical 492-run V7 reconciliation** | **EXACT** | 100% of V7's 3,444 runs reconciled (`00_stage0_server_forensics.json` + `00_stage0b_hpc_staging.json`). |
| **Stage 0B: Zero-exposure prospective cities (`TUMFTM/munich-sumo-scenario` & `DLR-TS` Bologna)** | **EXACT** | Cloned via zero-credential HTTP 200 & verified on Slurm lease `slurm_node006`: Munich (`t50280`, AM peak `21000–30600 s`, 76,129 veh, **154 TLS / 987 native loops / 0 collisions / 2 teleports** in `126.7 s`); Bologna `joined` (`t50281`, 11,176 veh, **100% clearance / 13 static TLS / 106 native loops / 0 collisions / 1 teleport** in `23.4 s`). Both also pass `v8_2.build_frozen_catchment(..., "ALL_SIGNALIZED")`. |
| **Stage 0B: U.S. DOT NGSIM queued stop-line crossings (`8ect-6jqj`)** | **EXACT** | Downloaded **100.0%** of Lankershim Blvd (LA, 1,607,319 frames) + Peachtree St (Atlanta, 873,887 frames) = **2,481,206** unbroken 10-Hz frames via deterministic `$order=:id`. Reconstructed **300 release waves, 747 queued vehicles, 567 eligible unblocked crossings, 250 stratified audit rows**: startup headway (pos 1–4, `n=293`, 116 clusters) median **`2.21 s`** (`95% CI [2.11, 2.31]`); saturated queued discharge (pos 5+, `n=137`, 42 clusters) median **`2.02 s`** (`95% CI [1.77, 2.12]`), **`40.9%` (`[31.6%, 51.4%]`)** in `[2.0, 3.0] s` actuated knife-edge band. |
| **Stage 0B: Hamburg live municipal FROST actuated signal hazard** | **MODIFIED_OR_COMPROMISED** *(server retention bound)* | Zero-truncation 14-day AM-peak (`06:00–08:00 UTC` = `07:00–09:00 CET`) query across **25/25** live movements (`truncated_by_obs_cap = false`, max `2,602 / 8,000` obs/stream-window). Hamburg's live server retains an 8-day rolling window (`Dec 21–28` = `8` distinct UTC mornings, `13.2–15.9` overlap hrs/movement). Across **`588,574` risk-seconds (`188,544` within-stratum informative rows, `12,001` green-termination events, `200` movement×day clusters, `1,644` fixed-effect strata)**: discrete-time logit green-ending hazard rises significantly with time since last car detection (**$\hat{\beta} = +0.000641\text{ s}^{-1}$, `SE = 0.000198`, `95% CI [+0.000250, +0.001032]`, two-sided `p = 0.001444`**). Independently reproduced by read-only Codex (`02d_codex_p0_zero.md`); delayed reporting (`108,040 / 588,574 = 18.36%`) and 5 shared-history movement pairs transparently audited. |
| **Stage 0B: 4-City standardized exposure** | **EXACT** | Zurich MIV 2024 (`1,665,720` valid hrs, 205 loops: median `q90/q99.5 = 0.854`), Berlin VIZ TEU 2023 (`235,778` hrs, 224 loops: median `0.819`), Paris OpenData (`record_share >= 15% = 19.88%` explicitly separated from `arc_share >= 15% = 21.45%`, flow turnover `841.5 -> 791.0 veh/h`), NYC DOT SODA (`50,000` rows, 85 Bronx stations: median `0.845`). |
| **Stage 1A: 18-arm controller suite (`GRG`, originals, V7 DI, Pure-red, Withholding, DI-v4) & 648-case qualification** | **EXACT** | `scripts/stage11_v8_route_d/v8_1_controllers_and_qualification.py`: **648/648 PASS** (`2,916/2,916` vehicle arrivals, `9,840` guarded V8 commands, **`0` red accelerations, `0` yellow commands, `0` non-red / post-green latency leaks** across all 8 guarded arms). Independently regenerated with 0 field diffs by read-only Codex. |
| **Stage 1A: Frozen directed catchment, true stop-line/detector observer, PM₁₀ / signed-kWh / clearance accounting** | **EXACT** | `scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py`: passed **3 rounds of read-only Codex forensic auditing** (`02_codex_audit.md` -> `02b_codex_reaudit.md` -> `02d_codex_p0_zero.md` -> **`02f_codex_final_p0_zero.md` `P0=0, P1=0, verdict=pass`**) plus real-network canary debugging (`t50290`, `t50295`: duplicate XML internal lane `index="0"`, off-road `parking="true"` Berlin buses reconstructed via batched `emissionsDrivingCycle` + blocked-reentry idling, mid-block controlled corridor approach resolution, and internal `via_lane` hint disambiguation). |
| **Stage 1B–2B Pipeline Code (`v8_3`, `v8_4`, `v8_5`)** | **EXACT** | Built and verified locally (**233/233 pytest PASS**): `v8_3_batch_worker_and_tournament.py` (crash-safe Slurm shard worker + 18-arm calibration manifests + 6-criterion Dominance Gate), `v8_4_stage1c_causal_factorial.py` (6-site 2×2×2 factorial + 4 targeted single-cycle replays + live-verified IDM robustness), `v8_5_stage2_phase_diagram.py` (3/6/12-signal chains, 2D `d×p` & `d×ε` surfaces, hysteresis ramps, Berlin 6×6 slice, $\mathcal{R}=1$ evaluator). |

*(Omissions count = 0; Compromises count = 1 [Hamburg live server 8-day rolling retention vs 14-day request, zero truncation].)*

---

## 2. Stage 1B Phase 1A Empirical Results (195 Real Berlin Dev Corridor Runs — Full Transparency)

Before dispatching the remaining 15 arms (975 runs), we executed **Stage 1B Phase 1A** on 5 Slurm-lease nodes (`slurm_node001, 003, 004, 005, 006`, 195 physical cores, `t50298–t50302`, wall-clock 34 min, `exit_code = 0`, peak RAM `5.5–7.7 GB/shard`): **13 frozen Berlin dev corridors × 3 calibration anchor arms (`no_eco`, `grg_v8`, `pure_red_v8`) × 5 paired seeds (`1001..1005`)** under `berlin_2022_official` HBEFA4.2 fleet mix (`warmup 23400–25200 s`, `scoring 25200–28800 s`, `frozen-cohort clearance 28800–30600 s`, `time_to_teleport = -1`).

### 2.1 Accounting & Integrity Telemetry Across All 195 Runs
- **`collisions_total = 0`**, **`teleports_total = 0`** across all 195 runs (`no_eco`: 0/0, `grg_v8`: 0/0, `pure_red_v8`: 0/0).
- **`invalid_live_samples = 0`**, **`missing_arrival_intervals = 0`**, **`unresolved_lane_transitions = 0`** across **195/195** runs!
- **`co2_rel_error` (live vs XML)**: `7.3e-8` to `2.9e-7` (**0.00003%**) across all 195 runs.
- **`zone_rel_error` (`core`, `catchment_ring`, `outside`, all 5 pollutants)**: `<= 5.2e-7` (**0.00005%**) across all 195 runs.
- **`split_lane_rel_error` (L1 across all 103–276 split edges / network mass)**: `<= 5.8e-5` (**0.0058%**) across all 195 runs.
- **One narrow diagnostic flag (`41/195` runs)**: `split_edge_self_rel_error` (which takes `max` over up to 276 individual split edges with a `1e-4 Wh / 1e-3 mg` floor) exceeded `0.002` on 41 runs (`berlin_mitte_c07`, `sat_c01..c04`), driven primarily by `net_elec_kwh` on quiet 1-BEV split edges (e.g., `sat_c03` `net_elec_kwh` max single edge `0.286` while `split_lane_rel_error = 4.6e-5` and `zone_rel_error = 2.1e-7`) or single internal split edges. Aggregate split-edge group discrepancy remains `~1e-7` to `1e-4`!
- **Calibrated Withholding Keep Probabilities (`grg_v8` vs `pure_red_v8` pooled across 5 seeds)**:
  - Global pooled (`4.11M` eligible red steps): `grg_v8` empirical red advisory rate = **`16.86%`** (`692,206` commands) vs `pure_red_v8` **`22.65%`** (`911,643` commands) $\implies$ global `withhold_keep_prob = 0.7443`; per-corridor `withhold_keep_prob` spans **`0.5379` (`mitte_c01`) to `0.9712` (`mitte_c04`)**.

### 2.2 Per-Corridor Complete-Clearance Catchment ΔCO₂ (kg, Mean & Max Over 5 Paired Seeds)

| Corridor | Base Cat CO₂ (kg) | Base CDR | `grg_v8` Mean ΔCat (kg) | `grg_v8` Max Pair (kg) | `pure_red_v8` Mean ΔCat (kg) | `pure_red_v8` Max Pair (kg) | `grg − pr` Mean (kg) | `grg` TT Ratio |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `berlin_mitte_c01` | 1,513.92 | 0.9658 | **-447.42** | **+1.38** | -139.27 | **+1,332.60** | **-308.14** | 0.7414 |
| `berlin_mitte_c02` | 1,555.24 | 1.0000 | -4.61 | +3.72 | -5.39 | -3.90 | +0.78 | 0.9993 |
| `berlin_mitte_c03` | 1,549.02 | 1.0000 | -2.83 | +3.31 | -8.45 | -5.39 | +5.61 | 1.0012 |
| `berlin_mitte_c04` | 879.76 | 1.0000 | -3.63 | -0.74 | -3.08 | 0.00 | -0.55 | 0.9992 |
| `berlin_mitte_c05` | 953.62 | 1.0000 | -0.67 | +8.76 | -2.84 | +5.11 | +2.17 | 1.0002 |
| `berlin_mitte_c06` | 657.49 | 1.0000 | -5.00 | -4.32 | -7.96 | -6.85 | +2.96 | 0.9988 |
| `berlin_mitte_c07` | 1,378.43 | 1.0000 | -2.76 | +2.34 | -4.60 | +0.09 | +1.83 | 0.9996 |
| `berlin_sat_c01` | 2,195.05 | 1.0000 | -5.35 | +1.34 | -14.98 | -7.24 | +9.63 | 1.0007 |
| **`berlin_sat_c02`** | 2,465.49 | 1.0000 | **+237.63** | **+1,233.01** | **+251.32** | **+1,290.19** | -13.69 | 1.0582 |
| `berlin_sat_c03` | 1,351.38 | 0.9976 | -29.33 | +7.81 | -29.10 | +19.92 | -0.23 | 0.9942 |
| **`berlin_sat_c04`** | 3,450.86 | 0.9682 | **+876.35** | **+3,794.22** | **+1,326.96** | **+4,006.11** | **-450.61** | 1.2542 |
| `berlin_sat_c05` | 1,920.67 | 1.0000 | -3.69 | +3.08 | -9.83 | -3.88 | +6.13 | 0.9997 |
| `berlin_sat_c06` | 1,667.89 | 0.9916 | -83.08 | +212.98 | -126.52 | +0.74 | +43.44 | 0.9633 |
| **13-Corridor Summary** | — | — | **Mean +40.43 / Med -3.69** (`11/13` win) | **Max +3,794.22** | **Mean +94.33 / Med -7.96** (`11/13` win) | **Max +4,006.11** | **Mean -53.90 / Med +1.83** (`5/13` win) | — |

### 2.3 Seed-Level Bifurcation Forensics (Why Two Saturated Corridors Wipe Out 11 Corridors' Savings!)
- **`berlin_mitte_c01`** (metastable bimodal): Untreated `no_eco` splits into free (`s=1002,1003,1005`: `1,067 kg`, `cdr=1.000`) vs gridlocked (`s=1001,1004`: `2,820 / 1,547 kg`, `cdr=0.858 / 0.971`). `pure_red_v8` knocks `s=1003` (`+1,332.6 kg`) and `s=1005` (`+218.8 kg`) onto the gridlocked branch. **`grg_v8` puts 5/5 seeds cleanly on the free branch (`cdr=1.000`, `1,065–1,069 kg`, max pair `+1.38 kg`)!**
- **`berlin_sat_c02`** (metastable boundary, `base_cdr=1.000` on 5/5 seeds): `grg_v8` saves `-2.8` to `-20.7 kg` on 4/5 seeds (`s=1001–1004`), while **1 seed (`s=1005`) jumps `+1,233.0 kg` (`cdr=0.969`)**; `pure_red_v8` jumps **`+1,290.2 kg` on `s=1002`**!
- **`berlin_sat_c04`** (already chaotically overloaded, `base_cdr=0.949–0.987` on 5/5 seeds, `base_cat` swings `2,757–4,380 kg`): `grg_v8` swings `-578.4, +37.7, +3,794.2, -491.9, +1,620.1 kg`; `pure_red_v8` swings `+1,541.0, -348.4, -121.0, +1,557.1, +4,006.1 kg`!
- **`berlin_sat_c06`**: `grg_v8` rescues `s=1003` (`-607.6 kg`) and wins 3 other seeds (`-5.4` to `-9.2 kg`), while flipping `s=1001` (`+213.0 kg`, `cdr=0.969`).

---

## 3. Focused Constructive Questions for ChatGPT Web `6.3 Astra Pro` (Max)

Please verify our pushed code & empirical artifacts on `https://github.com/zhengliang311/Nature_Emissions` (branch `main`, latest SHA) and advise decisively on three questions BEFORE we launch the 975-run Phase 1B + Stage 1C + Stage 2 sweeps:

1. **Tier-2 Pre-Sweep Audit & Clearance**: Beyond local read-only Codex `02f_codex_final_p0_zero.md` (`P0=0, P1=0`), do you identify any remaining scientific, statistical, or accounting P0 blocker in `v8_0`–`v8_5` or our Stage 0B empirical results (NGSIM `2.02 s` saturated discharge, Hamburg `p=0.001444`, 4-city exposure) that must be fixed before launching Stage 1B Phase 1B (975 runs) and Stage 1C (534 runs)?
2. **Strategic & Physical Diagnosis of the `sat_c02`/`sat_c04` Bifurcation (Fork 1 vs Fork 2 vs Corridor-Certified Control)**:
   - Phase 1A ALREADY proves something extraordinary: even strictly solid-red-only, non-accelerating, 4-guard local `GRG` (which achieves `0` prohibited commands, `0` collisions, `0` teleports, wins `11/13` corridors, and fixes `mitte_c01` 5/5 seeds) STILL suffers rare `+1,233 kg` (`sat_c02 s=1005`) and `+3,794 kg` (`sat_c04 s=1003`) gridlock-attractor jumps because a **purely single-lane local controller cannot see multi-intersection network saturation ($\mathcal{R} \ge 1$) or prevent chaotic attractor switching on already-overloaded corridors**!
   - Propose **≥2 concrete, high-impact paths** for our next steps:
     - **Path 1 (Preregistered Fork 2 + Network-Level Certification)**: Finish the full 18-arm Stage 1B tournament honestly without tuning/cherry-picking; if NO purely local arm clears the 6-criterion Dominance Gate across saturated corridors, embrace **Fork 2 (*Nature Sustainability* Analysis: Physical Limits & Network Certification)** AND explicitly test **regime-gated corridor certification** (deploying `GRG` ONLY where untreated criticality $\mathcal{R} < \mathcal{R}^*$, withholding where $\mathcal{R} \ge \mathcal{R}^*$) prospectively in zero-exposure **Munich (24 catchments)** and **Bologna (12 catchments)**!
     - **Path 2 (Forensic Inspection & Local Guard Refinement Before Locking Fork 2)**: Inspect the exact patient-zero event in `sat_c02 s=1005` & `sat_c04 s=1003` first — could a physically principled local guard (e.g., refraining when local queue-wave / multi-cycle non-clearance / upstream spillback is observed, WITHOUT leaking corridor labels) eliminate the `sat_c02` jump while still acknowledging Regime III (`sat_c04`, `base_cdr < 0.99`) as an uncertifiable physical limit?
3. **Accounting Gate Diagnostic (`split_edge_self_rel_error` on 41/195 runs)**: With `co2_rel_error <= 2.9e-7`, `zone_rel_error <= 5.2e-7`, `split_lane_rel_error <= 5.8e-5`, and `0` invalid/missing/unresolved samples across all 195 runs, is gating `within_0_2_percent` on `co2`, `net_elec`, `worst_zone`, `lane_grouped_edge`, `split_lane`, AND **aggregate split-edge group self-error** `<= 0.002` (while reporting per-edge `max` transparently, and auditing `sat_c03`'s single-edge BEV `net_elec_kwh` outlier) scientifically clean, or should we inspect `sat_c03` first before changing the gate?
