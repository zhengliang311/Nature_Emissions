# Neon Surgical Harness Prompt — Close All 12 Audit Findings (5 P0 + 5 P1 + 2 P2) in `v8_8_stage4_sustainability_and_figures.py`

## Context & Objective
An independent read-only forensic audit (`workflow/03_diagnosis/batch_004_tier2_p0_closure_and_stage1b_1c_execution/02r_v8_8_codex_readonly_audit.md`) of commit `31396bf` verified Lean 4.37.1 (`FormalV8RouteDLaws.lean`), unit conversions, and FASTSim 3.1.0 as **PASS**, and identified 5 P0, 5 P1, and 2 P2 defects in `v8_8_stage4_sustainability_and_figures.py` & `tests/test_v8_8_stage4.py`. Close ALL 12 cleanly with strict adversarial regression tests!

## Strict File Whitelist (DO NOT touch `FormalV8RouteDLaws.lean` or `v8_0`–`v8_7`!)
1. `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py`
2. `scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py`

## Exact Fixes Required

### P0-1 — Reconcile Treatment Emissions Too (`S:418-432, 460-486`)
- Never reread only untreated runs and assign `reconciled = delta` blindly! When verifying/loading native runs for Stage 1B/3B/2C, verify BOTH baseline AND treatment runs' `emissions_live` match the stored paired delta (`abs((trt - base) - stored_delta) <= 1e-4`), failing closed (`ValueError` / `INTEGRITY_HOLD`) if treatment CO₂ was tampered (e.g. changed from 99 to 130 kg).

### P0-2 — Exact Passenger vs Non-Passenger Fleet Extrapolation (`S:472-486, 612-615`)
- Do NOT scale total fleet CO₂ (which includes diesel buses, delivery vans, and trucks under `bev_only`!) by passenger BEV share `(1 - f_ct)` so that full passenger electrification forces zero tailpipe change!
- Separate **passenger-car ICE** tailpipe intensity (`delta_e_ice_pc`, scaled by `(1 - f_ct)`) from **residual non-passenger ICE** tailpipe intensity (`delta_e_ice_nonpc`, evaluated directly at `bev_only` where 100% of passenger cars are BEV while buses/trucks remain ICE, and carried unchanged across passenger BEV shares!), so at `f_ct = 1.0`, tailpipe change equals the exact `bev_only` residual (non-zero when buses/trucks are affected, zero only when passenger-only)!

### P0-3 — Complete Controller Family & Certified-Site Identity Reconciliation (`S:496-529, 658-666`)
- Reject an incomplete single-controller `regime_effects` panel! Require ALL required controller families (`focal_adverse`, `pure_red_v8`, `grg_v8`, `grg_h_v8`, and certified policy when Stage 2C is supplied) to be present and reconciled against their exact upstream catchment IDs and certification indicator `I_j^a` (NOT just matching deployment count `n_deployed` — swapping certified site identities while preserving count MUST raise `ValueError` / `INTEGRITY_HOLD`!).

### P0-4 — Reconcile Figure Data Strictly (`S:995-1025, 1122-1129`)
- **Figure 3**: Filter/verify `valid_pair == True` on Stage 2A/2B surface grids (reject or explicitly exclude invalid pairs — NEVER inject an explicitly invalid `9,999 kg` observation into the heatmap!).
- **Figure 5**: Independently recompute cumulative emissions (`sum_t annual_t`) and partial-identification exposure bounds from the annual table and fail closed (`ValueError`) if stored cumulative totals or exposure bounds diverge from the annual rows!

### P0-5 — Harden Manuscript Claim Auditor Against All 4 Bypasses (`S:87-93, 118-140, 165-199`)
- Close ALL 4 reproduced bypasses:
  1. **Negated denominator**: reject phrases like `per vehicle, not per completed trip` (check that the required denominator phrase is NOT immediately preceded by negation like `not `, `rather than `, `instead of `, `except ` within the same clause!).
  2. **Scientific notation**: parse scientific-notation multipliers attached to numbers (`-4.2 × 10²%`, `-4.2e2%`, `-4.2 * 10^2%`) as their true numeric value (`-420.0`), never matching only the `-4.2` prefix!
  3. **Unmapped headline quantitative claims**: require every declared claim-anchored span (or add strict mode rejecting unmapped quantitative percentage/tonnage claims in marked results blocks / rejecting unregistered `<!-- claim:ID -->` tags or mismatched claim registries).
  4. **Multiline & Markdown-formatted PM2.5 mislabeling**: normalize Markdown (`**`, `*`, `_`, `` ` ``, HTML `<sub>`) and collapse whitespace/newlines BEFORE scanning for `PM2.5` / `PM_2.5` / `PM₂.₅` in HBEFA4/SUMO emission contexts!

### All 5 P1 + 2 P2 Fixes
- **P1-1 (Native input compatibility)**: Support Stage 3B outputs even when optional `ice_only` endpoint is omitted (computing ICE intensity cleanly from `berlin_2022_official` `1.65%` BEV + `bev_only` linear interpolation without crashing!), support `grg_h_v8` natively alongside `grg_v8`, and make `--stage2c-summary` genuinely optional in native mode (skipping Stage 2C certification strata cleanly when omitted rather than crashing!).
- **P1-2 (Valid charging efficiency interval)**: Compute operational carbon interval bounds over **BOTH** grid/efficiency endpoints AND bootstrap draws cleanly so opposite-sign regional energy terms at `eta = 0.85` vs `0.95` ALWAYS lie strictly inside `[low, high]`!
- **P1-3 (Figure 2 equal-site estimator)**: Match Stage 1C (`v8_4:785-790`) exactly: average paired seeds within each site FIRST, then average sites equally — NEVER pool unequal seed counts (`10` vs `5`) across sites!
- **P1-4 (Complete 6-Figure Master Plan Blueprint)**: Include all required blueprint panels cleanly when upstream ledgers are provided (Fig. 1: NGSIM queued trajectories + MFD hysteresis + focal-only title/filter so nonfocal strategies aren't mixed under a focal title; Fig. 2: detector-level mechanism evidence + equal-site factorial; Fig. 5: Hamburg empirical signal-request hazard curve + exposure bounds; Fig. 6a: show BOTH ICE and BEV FASTSim cross-check concordance so ICE disagreement is never hidden!).
- **P1-5 (Complete uncertainty propagation)**: Compute 10,000-draw bootstrap 95% intervals for **signed EV grid electricity (TWh/yr)** AND **partial-identification exposure bounds ($\Delta C_t^{\min/\max}$)** alongside annual & cumulative operational CO₂e!
- **P2-1**: Return non-zero CLI exit code when FASTSim directional concordance fails (and plot BOTH ICE and BEV in Fig. 6a!).
- **P2-2**: Fix `test_missing_distance_is_not_a_zero_effect` so pair counts match and it genuinely exercises the missing-distance validation path!

## Verification Requirements
- Add explicit regression tests in `scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py` reproducing EVERY SINGLE P0 (`P0-1`..`P0-5`), P1 (`P1-1`..`P1-5`), and P2 (`P2-1`..`P2-2`) probe from `02r_v8_8_codex_readonly_audit.md`!
- Verify Python 3.10 AST grammar (`ast.parse(..., feature_version=(3, 10))`).
- Run `pytest -q scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py` and confirm 100% PASS!
- Reply concisely in English with exact line citations and test summary.
