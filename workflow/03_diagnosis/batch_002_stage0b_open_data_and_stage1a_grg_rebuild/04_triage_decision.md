# Neon Hub Triage Decision — Round 2 (`batch_002_stage0b_open_data_and_stage1a_grg_rebuild`)

**Date**: 2026-12-28  
**Reviewed Inputs**:
- Local Tier-1 Read-Only Codex Audit: `02f_codex_final_p0_zero.md` (`P0 = 0`, `P1 = 0`, `verdict = pass` on `v8_0`–`v8_2` at `a3761c4`, `173/173` pytest; expanded cleanly to `233/233` with `v8_3`–`v8_5`).
- Stage 1B Phase 1A Empirical 195-Run Batch: `STAGE1B_PHASE1A_FORENSIC_SUMMARY.json` (`13` frozen Berlin dev corridors × `[no_eco, grg_v8, pure_red_v8]` × `5` paired seeds on 5 Slurm-lease nodes, `0` collisions, `0` teleports, `0` invalid/missing/unresolved samples).
- Tier-2 ChatGPT Web `6.3 Astra Pro` (max) Independent Review: `03_web_pro_round2_review.md` (verified against GitHub `main` SHA `c15addc9`, verdict: **`HOLD_PRODUCTION_SWEEP — PROCEED_WITH_TARGETED_DIAGNOSTICS`**).

---

## 1. Strategic Scientific Synthesis (Neon Hub Ruling)

ChatGPT Web `6.3 Astra Pro` uncovered a **flagship spatial-boundary ranking reversal** embedded directly inside our own 195-run Phase 1A ledger:
- **Frozen Catchment (`13`-corridor equal mean)**: `GRG = +40.43 kg` vs `plain red = +94.33 kg` (`GRG − plain red = -53.90 kg`, `-57%`).
- **Outside Catchment**: `GRG = +114.48 kg` vs `plain red = -8.15 kg` (`GRG − plain red = +122.62 kg`).
- **Entire Simulated System**: `GRG = +154.91 kg` vs `plain red = +86.18 kg` (`GRG − plain red = +68.73 kg`, driven largely by `berlin_sat_c04` saving `-450.61 kg` inside the catchment while exporting `+1,638.19 kg` exterior spillover!).

**Decision**: Adopt **Path A (Network-Regime Certification / Fork 2 trajectory)** as our primary *Nature Sustainability* architecture AND execute **Path B (Patient-Zero Reconstruction + one frozen strictly local refinement `GRG-H` populating forecast peak storage + multi-cycle non-clearance latch)** as the sharpest falsification test of purely vehicle-side control. Preserve all 195 existing Phase 1A observations and never weaken any baseline, corridor inclusion, or tail criterion.

---

## 2. Point-by-Point Neon Triage of Tier-2 Findings (All 5 P0s Verified & Accepted)

| Tier-2 ID | Verdict | Verification Against Local Code | Round 3 Action Owner |
| :--- | :--- | :--- | :--- |
| **P0-01** *(41/195 split-edge failures; `sat_c04/grg/1005` 24.35% CO₂; `sat_c03/pr/1005` 36.9% elec)* | **ACCEPT (P0)** | Confirmed in `STAGE1B_PHASE1A_FORENSIC_SUMMARY.json` (`36/41` had non-electric errors; raw JSON also had a 1-line stdout prefix). Replacing individual split-edge check with aggregate would reopen Codex `P0-02`. | Run Slurm-lease instrumented diagnostic on `sat_c04/grg/1005` & `sat_c03/pr/1005` first to recover exact discrepant edges; repair any structural observer bug; archive `ACCOUNTING_V1` & apply hybrid tolerance ONLY if strictly numerical/near-zero regen. |
| **P0-02** *(`v8_2` top-level `service_ledger` includes warmup cohort & `stats.xml` totalTravelTime)* | **ACCEPT (P0)** | Verified at `v8_2:1623–1633` vs `v8_2:1406–1428`. | Fix in `v8_2`: enforce exact scored-cohort conservation $D = A(T) + R(T) + W(T)$ at every endpoint (`fixed_window`, `complete_clearance`, and top-level `service_ledger`) and generalized vehicle-time $TT(T) = \int_{07:00}^T [R(t)+W(t)]\,dt$ (running + pending insertion). |
| **P0-03** *(`v8_3` maps integrity failure & incomplete comparators straight into `FORK2`; unhashed resume)* | **ACCEPT (P0)** | Verified at `v8_3:378–479` and `v8_3` `run-shard` key-presence skip. | Fix in `v8_3`: implement 4 mutually exclusive outcomes (`INTEGRITY_HOLD`, `INCOMPLETE_EVIDENCE`, `FORK1_PASS`, `FORK2_ELIGIBLE`); require exact config + controller/runner code-version fingerprint on resume; ensure Phase 2 confirmation includes all 12 required comparators. |
| **P0-04** *(`v8_4` Stage 1C rescue gate allows `passed=True` without temporal precedence / confirmed gap-out; deletion reservoir)* | **ACCEPT (P0)** | Verified at `v8_4:465–535` and `v8_2:844–875,1144–1159`. | Fix in `v8_4`: require verified event identity (`GAP_OUT_CONFIRMED` for signal channel, verified lost crossing for discharge channel) + strict temporal precedence + positive excess queue-time before computing mechanism-specific $\rho_m$; add matched sham intervention & cumulative-flow check; label phase-extension and deletion-reservoir honestly; add explicit GRG patient-zero forensic panel (`sat_c02/1005`, `sat_c04/1003,1005`, `sat_c06/1001`, `mitte_c01/1003`). |
| **P0-05** *(`v8_5` Stage 2A/2B $\Pi_4^a$ cancellation bug)* | **ACCEPT (P0)** | Verified at `v8_5:626–649`: dividing both numerator and denominator by $f = 1 + p\epsilon$ cancelled out treatment completely! | Fix in `v8_5`: implement genuine baseline-driven shadow execution of native actuated signal logic against controller-perturbed arrivals (using ONLY untreated baseline arrivals + frozen `v8_1` response kernel) + predicted unconstrained cumulative upstream/receiving storage peaks $\Pi_2^a, \Pi_3^a$ + persistent connected-spillback collapse criterion. |
| **Path B (`GRG-H`)** *(`v8_2._approach` left `forecast_*_peak_veh = None`)* | **ACCEPT (High-Value Scientific Candidate)** | Verified at `v8_2:944–981` & `v8_1:224–237`. | Keep original `grg_v8` frozen; add distinct frozen 19th arm `grg_h_v8` (populated forecast peak upstream/receiving storage + strictly local multi-cycle non-clearance latch $L_m(t)$, zero corridor leakage) + regenerate 684-case qualification (`19 × 18 × 2`). |
| **Stage 0B Empirical Follow-Ups** | **ACCEPT (Parallel Track)** | Complete ≥200 NGSIM manual audit checks (from `V8_0_NGSIM_250_MANUAL_AUDIT.csv`), Hamburg 0–10 s nonlinear/controller-day/delayed-report sensitivity + prospective morning pulls, Berlin TEU coverage audit, Paris within-arc check, and label NYC as Bronx sample explicitly. | Run in parallel on local/`311linux` without blocking Berlin simulations. |

---

## 3. Round 3 Execution Sequence (`batch_003_tier2_p0_closure_and_stage1b_1c_execution`)
1. Close **P0-04 (`v8_4`) + P0-05 (`v8_5`)** immediately via Codex `gpt-6.3-astra @ ultra` while Slurm executes the **P0-01** split-edge forensic replay (`sat_c04/grg/1005` & `sat_c03/pr/1005`).
2. Upon `P0-01` edge classification, close **P0-01 + P0-02 + P0-03 + `GRG-H` (`v8_1`, `v8_2`, `v8_3`)** via Codex `gpt-6.3-astra @ ultra`, verify `100%` pytest + 684-case qualification + independent fresh `read-only` Codex `P0 = 0` confirmation.
3. Re-verify `sat_c04/grg/1005` & `sat_c03/pr/1005` on Slurm (`ACCOUNTING_V1` clean!), then launch **Stage 1B full 19-arm tournament (`192` Slurm cores)** $\to$ **Stage 1C (causal factorial + GRG patient-zero + IDM)** $\to$ **Stage 2A/2B** $\to$ **Stage 2C zero-exposure prospective Munich/Bologna (with committed pre-treatment $\mathcal{R}<1$ certification predictions!)**.
