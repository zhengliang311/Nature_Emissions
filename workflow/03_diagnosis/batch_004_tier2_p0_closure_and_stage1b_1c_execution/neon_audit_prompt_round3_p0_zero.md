# Independent Forensic Ground-Truth Audit (Read-Only) — Round 3 Tier-2 P0 Closure (`v8_0`–`v8_5`)

You are an independent **read-only** forensic auditor (`gpt-6.3-astra @ ultra`). Do NOT modify any files. Inspect the exact source code of `scripts/stage11_v8_route_d/v8_0_empirical_open_data.py` through `v8_5_stage2_phase_diagram.py` and their test suites against ALL 5 Tier-2 P0 blockers + Path B `grg_h_v8` + Stage 0B empirical follow-ups recorded in `workflow/03_diagnosis/batch_002_stage0b_open_data_and_stage1a_grg_rebuild/03_web_pro_round2_review.md` and `04_triage_decision.md`.

## Audit Checklist (Verify Line-by-Line — Report Exact File:Line Citations!)
1. **P0-01 (`v8_2`) — Multi-Hop Fan-Out Hint Precedence + SUMO `MSMeanData_Emissions` Emergency-Stop Drop Audit + `ACCOUNTING_V2`**:
   - Does `LiveLedger` keep physical emission totals (`self.live`) 100% unmodified and verify exact conservation against `tripinfo.xml` (`tripinfo_conservation`)?
   - Does `_lane_distances` resolve multi-hop short-edge 1-to-many fan-outs (`links[:4]` + `exact_match` priority) WITHOUT breaking post-junction lateral lane changes?
   - Does `reconcile` preserve `within_0_2_percent_v1`, compute catchment-relative `zone_self_rel_error`, AND reject the ChatGPT Web `6.3 Astra Pro` wrong-lane counterexample (1 unit allocated to the wrong lane of a quiet edge with 2,000 units elsewhere, zero emergency stops) under BOTH `ACCOUNTING_V1` AND `ACCOUNTING_V2`?
   - Could `emergency_stop_meandata_audit` ever falsely forgive a genuine non-emergency-stop observer bug? Check exact trigger conditions!
2. **P0-02 (`v8_2`) — Exact Cohort Conservation & Generalized Vehicle-Time**:
   - Does every accounting endpoint (`fixed_window`, `complete_clearance`, and top-level `service_ledger`) enforce exact scored-cohort conservation `D = A(T) + R(T) + W(T) + reservoir_removed` with `cohort_conservation_residual == 0`?
   - Does generalized `total_travel_time_s` equal `integral_{scoring_start}^{T} [R(t) + W(t)] dt` (running + pending insertion) across all endpoints without warmup-cohort dilution?
3. **P0-03 (`v8_3`) — 4-Outcome Gate, Fingerprinted Resume & Full-Comparator Phase 2**:
   - Are `INTEGRITY_HOLD`, `INCOMPLETE_EVIDENCE`, `FORK1_PASS`, and `FORK2_ELIGIBLE` strictly mutually exclusive, preventing any accounting failure, conservation failure, or missing comparator from falling into `FORK2_ELIGIBLE`?
   - Does `run-shard` verify both `cfg` hash AND `v8_1`/`v8_2` source code hash (`job_fingerprint`) before skipping an existing result?
   - Does `build-stage1b-phase2` retain ALL 12 required comparators (`no_eco`, 4 originals, 4 v7 DI, `pure_red_v7`, `pure_red_v8`, `grg_withholding_v8`) plus candidates (`grg_v8`, `grg_h_v8`, `pure_red_storage_v8`, top-k challengers)?
   - Are `catchment_complete`, `outside_complete`, and `system_complete` all computed cleanly and transparently?
4. **P0-04 (`v8_4`) — Strict Causal Mechanism Rescue Gate & GRG Patient-Zero Panel**:
   - Does `evaluate-stage1c` require mechanism-specific verified event identity (`GAP_OUT_CONFIRMED` / verified lost crossing), strict temporal precedence, verified physical restoration, identical pre-`t0` trajectories, matched sham check, and IDM robustness before certifying `passed=True`?
   - Can an adversarial `MAX_OUT -> MIN_OUT` non-gap-out event or high-sham rescue ever pass?
   - Does `build-stage1c-grg-patient-zero` cleanly construct the 10-case GRG/plain-red forensic panel?
5. **P0-05 (`v8_5`) — Baseline-Driven Shadow Actuated Signal Model**:
   - Is the `f = 1 + p*eps` cancellation bug 100% eliminated, using genuine baseline-driven shadow execution of native actuated signal logic against controller-perturbed arrivals (zero treatment leakage) + cumulative storage peaks + persistent spillback collapse + dual 80% coverage/accuracy gates?
6. **Path B (`grg_h_v8` in `v8_1`, `v8_2`, `v8_3`)**:
   - Is original `grg_v8` behavior 100% preserved/frozen?
   - Does `grg_h_v8` use strictly local current-step observations (zero corridor IDs, zero global state, zero future leakage) for both `forecast_*_peak_veh` and the multi-cycle non-clearance latch `L_m(t)` (latches on pre-green queued residual after usable green OR forecast stock > K-1; clears ONLY after 2 consecutive clean cycles with >= 2 spare storage slots)?
   - Does `grg_h_v8` enforce strict solid-red-only, non-accelerating guard invariants with zero prohibited commands?
7. **Stage 0B Empirical Closure (`v8_0`)**:
   - Verify no bugs, data leakage, or misleading labels in Hamburg sensitivity (`0-10s`, controller-day clustering, delayed-report exclusion, unique-controller), NGSIM `audit-ngsim`, Paris within-arc + hour-of-day FE turnover, and NYC balanced 5-borough scope labeling. (Note: inspect `_paris_days` `exports/json` `offset` behavior — flag if P1/P2!)

## Output Format (English Only)
Return a concise, evidence-grounded audit report with exact `file:line` citations, explicit counts `P0 = <N>`, `P1 = <N>`, `P2 = <N>`, and verdict (`PASS` if `P0 == 0 and P1 == 0`, else `FIX_REQUIRED`). Focus strictly on genuine correctness, accounting, causal, or anti-cheating defects — avoid off-roadmap style pedantry.
