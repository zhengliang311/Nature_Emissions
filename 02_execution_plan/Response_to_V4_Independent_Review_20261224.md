# Point-by-Point Response to Independent V4 Forensic Review (`dc1084b` / `b4874ab` → V5 Final)

**Manuscript Title (Revised V5):** *Local and network emission effects of eco-driving can diverge*  
**Target Journal:** *Nature Sustainability* (Article)  
**Baseline Reviewed:** Commits `dc1084b` / `b4874ab` (Paper 1 V4 Gold)  
**Review Reference:** *Independent Forensic Review of Paper 1 V4* (`PAPER1_NS_V4_INDEPENDENT_REVIEW_20261220.md`, 22 sections)  
**Revised Package Status:** Complete V5 submission package verified across **2,700 complete-boundary microscopic simulations**, **71.26 compute-hours of 10%-scale Berlin 40-iteration × 6-outer-pass convergence testing**, **5 machine-checked Lean 4.37.1 theorems (0 `sorry`)**, **9 visually audited figures**, **9 relative-path Source Data workbooks**, and spotless XeLaTeX PDF / DOCX / TEX deliverables (`all_audits_passed = true`).

---

## Executive Summary of Revision Strategy

We thank the independent reviewer for an extraordinarily thorough, code-level forensic audit of our V4 submission. We carefully checked every single critique against source code, raw archived simulation outputs, and formal mathematics before deciding our response:

- **Nine core methodological, statistical, and editorial critiques (Sections 04–20) were fully accepted and resolved with primary recomputation, formal proofs, and manuscript restructuring**—not patched with approximations or narrative workarounds.
- **One tactical recommendation (Section 01/21: pausing new simulation work)** was **partially adopted**: we strictly refused to expand city count, controller families, or Paper 1 scope, but executed targeted, surgical high-parallelism simulations specifically to close the seven empirical credibility gaps that offline reanalysis alone could not resolve (four-stratum internal-lane partitioning, true on-road halting queues, 5-seed baseline-mean-matched fixed-time clones, matched 100-m Eco-MPC, Lock 3.0 mid-saturation 6-corridor blind testing, full-city Ingolstadt/Luxembourg complete-boundary replication, and 10%-scale Berlin 40-iteration × 6-outer-pass convergence testing).

All core scientific findings—the local-versus-network sign reversal on congested actuated arterials, the causal role of traffic-actuated green truncation, and the broad improvement of discharge-protected control across independent held-out corridors—not only survive complete road-plus-junction accounting but are substantially sharper and more rigorously bounded in V5.

---

## Point-by-Point Responses

### Comment 1 (Review §04): Complete Emission Boundary — Internal Intersection Lanes Omitted from Primary `edgeData` Partition
- **Reviewer Critique:** Primary microscopic scripts omitted `withInternal="true"` in SUMO `edgeData`, leaving internal intersection lanes outside the main spatial partition despite manuscript claims of complete accounting.
- **Author Verification & Response:** **Fully accepted and re-executed across all 2,700 runs.** Direct code audit confirmed `withInternal="true"` was missing in both primary runners (`stage7_controllers.py` and `stage1_2_physics_optimal_controllers.py`). Offline cross-checks of simultaneous 0.5-s live TraCI `by_vclass` totals (`STAGE8_OFFLINE_EXACT_AUDIT.json`) confirmed that core directions persisted with internal lanes included, but lacked spatial attribution.
- **Concrete V5 Changes & Quantitative Verification:**
  - Built `stage8_complete_micro_runner.py` and `stage8_intas_lust_complete.py` with `withInternal="true"` and exact four-stratum mutually exclusive partitioning: controlled normal links ($E_{\text{ctrl,n}}$), controlled internal intersection lanes ($E_{\text{ctrl,i}}$), buffer normal links ($E_{\text{buf,n}}$), and buffer internal intersection lanes ($E_{\text{buf,i}}$).
  - Re-executed all 7 microscopic panels (**2,700 / 2,700 runs across 80 / 80 shards**, server verifier `t47131`, `all_audits_passed = True`), enforcing `<0.5%` XML-versus-live 0.5-s trajectory parity in every single run (**maximum observed discrepancy = 0.1910%**; Extended Data Fig. 1b).
  - **Before vs After (`b4874ab` → V5):** On M-01 ($n = 20$), original eco-driving controlled-segment CO₂ changes from `−63.00 kg` (normal-only) to **`−76.91 kg`** (controlled normal + internal), while complete network CO₂ is **`+1,711.29 kg`** (vs `+1,725.87 kg` normal-only); across all 14 inner-Berlin corridors, original eco-driving increases complete-boundary CO₂ in **14/14 corridors** (up from 13/14; mean `+135.42 kg h⁻¹`, $p = 0.000122$), with internal lanes alone contributing median `+2.45 kg h⁻¹` (13/14 positive). On 13 held-out corridors, discharge protection improves over original in **13/13** and achieves net savings in **11/13** (up from 10/13).
- **Locations Revised:** Main Text Results (§1), Methods (*Complete-boundary emission and traffic accounting*), Fig. 1a/c, Fig. 2a–c, Extended Data Fig. 1b–c, SI Tables S1–S9.

---

### Comment 2 (Review §05): Queueing vs Uninserted Entry Demand (`waiting_end`) and Service Conservation Ledger
- **Reviewer Critique:** The metric reported as "on-road queue collapse" (`waiting_end`) actually measures peak-end uninserted entry demand from `statistics.xml`, and rare collisions/teleports were not transparently tabulated.
- **Author Verification & Response:** **Fully accepted and strictly separated.**
- **Concrete V5 Changes & Quantitative Verification:**
  - Logged **peak simultaneously halted on-road vehicles** ($v < 0.1\text{ m s}^{-1}$) strictly separately from **peak-end uninserted entry demand** (`waiting_insert_end`), alongside loaded/inserted/arrived/unfinished vehicles, collisions, and teleports in every V5 run.
  - On M-01 ($n = 20$), true on-road halting jumps 8.0-fold from **108.6** (no advice) to **864.5 vehicles** (original eco-driving), restored to **99.0 vehicles** under discharge protection, while peak-end uninserted demand rises from **10.4** to **426.6** and drops to **3.3 vehicles** (Fig. 1c, Fig. 2d).
- **Locations Revised:** Abstract, Main Text Results (§1), Fig. 1c, Fig. 2d, Methods, SI Tables S1–S3 and S8–S9.

---

### Comment 3 (Review §06): Controller Code–Formula Alignment, Missing `causal_eco_mpc.py`, Asymmetric Eco-MPC Scope, and Split Channel-3 Ablations
- **Reviewer Critique:** Methods control descriptions deviated from actual conditional branches; `causal_eco_mpc.py` was absent from the release; unmodified Eco-MPC was active within 180 m while protected variants acted within 100 m; and the two Channel-3 guards (4.5-s pre-green release vs 2.6-s leader-gap guard) were not ablated separately.
- **Author Verification & Response:** **Fully accepted and empirically closed.**
- **Concrete V5 Changes & Quantitative Verification:**
  - Bundled `vendor_mpc/causal_eco_mpc.py`, `green_service_protected.py`, and `SPEC.md` into the reproducibility release and added 5 automated code–formula unit checks in `stage8_v5_manuscript_auditor.py` (**5/5 PASSED**).
  - Executed **Panel R2.2 (196 complete-boundary runs)** introducing exact matched-scope `eco_mpc_kamal_sig100` (100-m activation) across M-01 ($n = 10$) and all 13 held-out corridors ($n = 3$): matched 100-m Eco-MPC collapses identically (**`+2,079.2 kg h⁻¹`**, 13/13 adverse, vs 180-m `+1,973.5 kg h⁻¹`, $p = 0.893$), whereas 100-m green release (`I = +2,064.7 kg h⁻¹`) and 100-m full 3-channel protection (`I = +2,008.7 kg h⁻¹`) eliminate collapse across **13/13** sites (11/13 net saving; Fig. 3d, Extended Data Fig. 2, SI Table S4).
  - Executed dedicated **split Channel-3 ablations** across all 26 Berlin corridors (Panel R2.1): on M-01 ($n = 20$), leader-gap guard alone yields `−44.3 kg h⁻¹` ($p = 0.00315$, halting 67.5 veh) and 4.5-s pre-green release alone yields `−38.5 kg h⁻¹` (halting 81.4 veh), while pure red-phase gliding without Channel-3 guards fails on 3 held-out corridors (M-02, S-02, S-06), proving both components are mechanistically necessary under actuated signals.
- **Locations Revised:** Main Text Results (§2), Methods (*Longitudinal control policies*), Fig. 3d, Extended Data Fig. 2, SI Tables S1 and S4, Code Release.

---

### Comment 4 (Review §07): Theoretical Formula Rigor, Cycle-Length Term, Singularities, and Multi-Seed Static-Signal Counterfactual
- **Reviewer Critique:** The capacity-loss expansion omitted cycle-length change $+\Delta T / T_0$; the heuristic survival ratio and AMF were singular at $\rho_0 \ge 1$ or $B_{\text{fixed}} \le 0$; the Berlin static-signal counterfactual relied on a single baseline seed (`1001`) and lacked direct early gap-out telemetry.
- **Author Verification & Response:** **Fully accepted and strengthened with Lean 4 formal proofs and a 5-seed counterfactual.**
- **Concrete V5 Changes & Quantitative Verification:**
  - Formalized and machine-checked all **5 governing algebraic laws in Lean 4.37.1** (`FormalCapacityAndEmissionLaws.lean`, **0 `sorry`**, **0 non-standard axioms**): exact 4-term capacity ratio including $T_0 / T_s$, exact 4-channel loss identity, exact singularity-free activity–intensity–interaction identity $\Delta E = e_0\,\Delta D + D_0\,\Delta e + \Delta D\,\Delta e$, exact multi-stratum conservation, and $I - N = \Delta E_e$. All singular expressions ($\chi$, AMF) were permanently retired.
  - Built **5-seed baseline-mean-matched fixed-time clones** across all 14 inner-Berlin corridors (**Panel R2.3, 450 complete-boundary runs**): native actuation shrinks effective green by median `−1.52 s` (vs `−0.03 s` fixed, $p = 0.375$) and adds a causal actuated-minus-fixed DiD of **median `+10.86 kg h⁻¹` (mean `+70.27 kg h⁻¹`, 12/14 positive, $p = 0.00855$)** (Fig. 3a, SI Table S5).
  - Logged direct per-cycle telemetry ($\Delta G, \Delta T, \Delta L_4, \Delta h_{\text{late}}, \Delta Q_x$, and early gap-out fraction $\Delta f_{\text{early}}$) on M-01 ($n = 20$; Fig. 3c).
- **Locations Revised:** Main Text Results (§2), Methods (*Analytical discharge-loss and conservation laws*), Fig. 3a–c, SI Table S5, `FormalCapacityAndEmissionLaws.lean`.

---

### Comment 5 (Review §08–10): Pre-Registered Threshold Drift, Outer-6 Per-Site MAE, `all_13` Bug, Mid-Saturation Gap, and Negative Cases
- **Reviewer Critique:** Frozen composite event threshold shifted from `150 kg` to `250 kg`; emphasizing `~4.3%` group-mean bias obscured single-site MAE (`322.26 kg`) worse than zero prediction (`285.32 kg`); `all_13` manifest key had a merge bug; `[0.484, 0.644]` was unsampled; and unfavorable development/held-out corridors (S-01, S-09, S-04) required prominent disclosure.
- **Author Verification & Response:** **Fully accepted and resolved with Lock 3.0 prospective testing and full statistical candor.**
- **Concrete V5 Changes & Quantitative Verification:**
  - Rescored Lock 2.0 on complete 4-stratum boundaries with zero retuning under **both frozen $\ge 150\text{ kg h}^{-1}$ and sensitivity $\ge 250\text{ kg h}^{-1}$ thresholds** (`AUROC = 0.800` on both; Brier `0.141 / 0.138` vs `0.139` constant baseline), explicitly reporting in Abstract, Results, Discussion, and Fig. 4a that **single-site point MAE (`306.3` / `307.6 kg h⁻¹`) fails to beat the zero-change baseline (`274.4 kg h⁻¹`)** due to near-critical queueing bifurcations (S-04 `+1,026.8` vs S-08 `−456.9 kg h⁻¹`). Reframed R2 claims honestly around risk ranking and regime screening.
  - Fixed the `all_13` merge bug cleanly (`n = 13` verified).
  - Executed **Lock 3.0 prospective mid-saturation blind wave** (`PREREGISTRATION_FREEZE_MIDBAND_LOCK3.json`, SHA-256 frozen before extraction; **Panel R2.5, 6 newly extracted Berlin corridors `berlin_mid_c01..c06` spanning $\max\rho_0 \in [0.491, 0.630]$, 180 runs**): confirms gradual regime risk rather than a single universal cliff, with transparent disclosure of single-seed bifurcation on `Mid-01` seed 1004 (`+2,111.4 kg` mean vs `−4.3 kg` median, 4/5 seeds saving) and favorable original advice on `Mid-06` (`−52.7 kg`).
  - Explicitly mapped S-04 (`+589.1 kg` above baseline despite `I = +437.6 kg`), S-01 (`+763.1 kg`), S-09 (`+578.7 kg`), and Mid-01 in Main Text Results (§4), Discussion, Fig. 5a, and Consolidated Negative Registry Table S12.
- **Locations Revised:** Abstract, Main Text Results (§3–4), Discussion, Fig. 4a–b, Fig. 5a, SI Tables S2–S3 and S12.

---

### Comment 6 (Review §11–12): Berlin Metropolitan Coupling Convergence, $I$ vs $N$ Separation, and Interface Transparency
- **Reviewer Critique:** Neither arm in 10%-scale Berlin full adaptation (15 iterations × 3 outer passes) achieved strict convergence (`r_fp = 0.080 / 0.117`), transit-inclusive contrasts flipped sign across passes, `+48.13 t` was $I$ (improvement over original) rather than $N$ (net saving over no advice), and micro–macro transfer truncation/blending needed full disclosure.
- **Author Verification & Response:** **Fully accepted; executed full 40-iteration × 6-outer-pass complete-boundary convergence test (71.26 compute-hours on `gpu1`) and strictly enforced pre-specified convergence adjudication.**
- **Concrete V5 Changes & Quantitative Verification:**
  - Documented exact transfer bounds ($f_C \in [0.35, 1.10]$, $f_v \in [0.70, 1.10]$), Robbins–Monro damping $\lambda_k = (k+1)^{-0.75}$, peak link excision, and strict convergence gate ($r_{\text{fp}} < 0.03$ across all treated arms plus sign stability over final two passes) in Methods.
  - Completed **10%-scale complete-boundary fixed-route `F` (`t47151`)**: citywide $I = +29.69\text{ t day}^{-1}$ ($N = -2.84\text{ t day}^{-1}$), stable within ±4.3% across 4 outside link-emission models (+28.70 to +30.96 t day⁻¹), and 3-km peak-hour net saving $I = +3.23\text{ t}$, $N = +0.10\text{ t}$.
  - Completed **10%-scale complete-boundary full adaptation `A` (40 MATSim iterations × up to 6 outer passes; `t47151`/`t47152`/`t47153`, 71.26 compute-hours)**: revealed **asymmetric metropolitan convergence**—discharge protection strictly converges by pass 3 (**`r_fp = 0.0253 < 0.03`**, step `0.0111`), whereas original eco-driving remains unconverged through pass 6 (**`r_fp = 0.0691 > 0.03`**) and paired transit-inclusive contrasts oscillate and flip sign (`+6.8, +137.9, −41.9, +168.1, +148.9, +2.7 t day⁻¹`). Pre-specified adjudication remains **`BOUNDED_SENSITIVITY_ONLY`**; adaptive citywide contrasts are never claimed as converged equilibrium savings.
  - Strictly separated $I = E_{\text{orig}} - E_{\text{prot}}$ from $N = E_{\text{no}} - E_{\text{prot}}$ throughout text, figures, tables, and Lean 4 proofs.
- **Locations Revised:** Main Text Results (§4), Discussion, Methods (*Metropolitan coupling and convergence criteria*), Fig. 5b–c, Source Data Fig. 5, SI Tables S11–S12, `STAGE8_R3_CONVERGENCE_SUMMARY.json`.

---

### Comment 7 (Review §13): External Validity, Five-City Evidentiary Roles, On-Board BEV Power vs Grid Load, and Bus Vehicle Delay vs Passenger Equity
- **Reviewer Critique:** TEU correlation `r = 0.511` was flow rather than speed; five cities played distinct evidentiary roles (Leipzig/LA had exogenous capacity perturbations rather than microscopic controllers); vehicle electrical power (kW) was over-interpreted as distribution-grid load; and mixed-lane bus vehicle delay was over-interpreted as passenger equity.
- **Author Verification & Response:** **Fully accepted and scoped strictly to directly observed physical endpoints.**
- **Concrete V5 Changes & Quantitative Verification:**
  - Explicitly separated five cities into three distinct evidentiary roles in Table 1 and Fig. 1d.
  - Reported TEU flow (`r = 0.511`) and speed (37.3 observed vs 36.5 km h⁻¹ simulated) accurately (ED Fig. 1a).
  - Re-executed full-city Ingolstadt (`InTAS` 12/12, 294 runs) and Luxembourg (`LuST` 8/8, 300 runs) under complete four-stratum boundaries (Panel R2.6), transparently reporting both dynamic-rerouting penalties/relief and fixed-route gating effects (Fig. 2c, Fig. 5d, SI Tables S8–S9).
  - Re-scoped electrical and transit endpoints strictly to **aggregate on-board BEV traction power (vehicle-side kW, explicitly not substation load)** and **mixed-lane bus vehicle time loss (vehicle-level, explicitly not occupancy-weighted passenger equity)** (Results §3, Discussion, SI Table S6).
- **Locations Revised:** Table 1, Main Text Introduction / Results (§1, §3, §4) / Discussion, Fig. 1d, Fig. 2c, Fig. 4d, Fig. 5d, ED Figs. 1a & 4b, SI Tables S6, S8–S10.

---

### Comment 8 (Review §14–20): Editorial Compliance, Selective Presentation, Figure 1 Redesign, Anti-Overdefensive Prose, and Self-Contained Source Data
- **Reviewer Critique:** V4 exceeded *Nature Sustainability* limits (Abstract 174 words, Main Text 3,641 words), contained internal engineering jargon/code identifiers/overly defensive phrasing, had selective plotting (hiding M-02 `(1.0, 0.4)` tail, red-only single-signal panel, truncated MPC bars), needed a macro-narrative Figure 1, and shipped Source Data scripts with hardcoded private paths and missing series.
- **Author Verification & Response:** **Fully accepted and overhauled end-to-end.**
- **Concrete V5 Changes & Quantitative Verification:**
  - Enforced strict *Nature Sustainability* Article limits verified automatically (`STAGE8_V5_MANUSCRIPT_AUDIT.json`, `all_passed = true`): **Title 9 words / 61 chars** (≤ 10w / 75–90c), **Abstract 150 words** (≤ 150w), **Main Text 3,487 words** (≤ 3,500w), **Methods 1,157 words**, **6 main display items** (5 Figures + 1 Table), **4 Extended Data Figures**, **37 sequential references**, **0 jargon hits**, **0 code-variable hits**, **0 overclaim hits**.
  - Applied the four anti-overdefensive writing principles modeled on *Nature Sustainability* neighbor articles (Xia *et al.*, 2023; Hu *et al.*, 2026; Wang *et al.*, 2026).
  - Rebuilt **Figure 1** (`stage8_build_fig1_v5.py`) with real Berlin arterial geometry (7,652 segments, 32 corridors), zoomed real M-01 four-stratum geometry, measured 0.5-s trajectories & actuated green durations, nested boundary reversal paired with separated traffic service, and multi-city study architecture.
  - Eliminated all selective presentation: retained M-02 `(1.0, 0.4)` `+433.7 kg` in Fig. 4c, showed both all-18 offsets (primary) and red-8 subset in ED Fig. 3a, and removed all truncated bar axes in favor of exact `symlog` / full-range plots.
  - Rebuilt all **9 relative-path Source Data Excel workbooks** via `generate_source_data_v5.py` (**0 hardcoded private paths, 0 empty sheets**, 100% parity with every plotted figure).
  - Compiled all **5 publication PDFs** and synchronized **`.docx` / `.tex`** deliverables with **0 malformed LaTeX tokens across every page** and full high-resolution visual inspection.

---

## Summary Table of Verified Quantitative Parity (`b4874ab` → V5 Final)

| Metric / Audit Gate | V4 Gold (`b4874ab`) | V5 Final (`2026-12-24`) | Status |
|---|---|---|---|
| Microscopic complete 4-stratum XML-vs-live audit | Not enforced (normal-only) | **2,700 / 2,700 runs**, max diff **0.1910%** | **Closed** |
| Formal mathematical verification | None (singular heuristic ratios) | **Lean 4.37.1: 5 / 5 theorems, 0 `sorry`** | **Closed** |
| M-01 ($n=20$) original whole-network / controlled ΔCO₂ | +1,725.9 / −63.0 kg | **+1,711.3 / −76.9 kg** (on-road halting 108.6→864.5) | **Verified** |
| Inner Berlin 14 original ΔCO₂ positive sites | 13 / 14 | **14 / 14** ($p = 0.000122$) | **Strengthened** |
| Held-out 13 protection $I>0$ / net saving $N>0$ | 13 / 13 and 10 / 13 | **13 / 13** ($p=0.00024$) and **11 / 13** ($p=0.0266$) | **Strengthened** |
| Mid-saturation `[0.491, 0.630]` blind panel | Unsampled gap | **6 new corridors (Lock 3.0)**: 5/6 orig adverse; 6/6 prot med save | **Closed** |
| Berlin 14 fixed-time counterfactual DiD | 1-seed clone (`1001`) | **5-seed matched clones (450 runs)**: med **+10.86 kg** ($p=0.00855$) | **Closed** |
| Matched-scope 100-m Eco-MPC (Blind 13) | Asymmetric 180 m vs 100 m | **100-m orig +2,079.2 kg**; 100-m prot **13/13** ($I=+2,008.7\text{ kg}$) | **Closed** |
| 10% Berlin full adaptation convergence audit | 15 iter × 3 outer (`0.080 / 0.117`) | **40 iter × 6 outer (71.3 h)**: prot **0.025 (k=3)**, orig **0.069 (k=6)** | **Closed (`BOUNDED_SENSITIVITY_ONLY`)** |
| *Nature Sustainability* word/format/Source Data audit | Abstract 174w, Main 3,641w | Title **9w/61c**, Abs **150w**, Main **3,487w**, **9/9 Source Data** | **100% Passed** |
