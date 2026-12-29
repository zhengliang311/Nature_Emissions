## Independent Stage 4 audit — HOLD

**5 P0, 5 P1, 2 P2 findings.** The Lean proofs and dimensional conversions are correct. Scientific reconciliation and manuscript verification remain incomplete.

Audited commit `31396bf` against the [harness](workflow/03_diagnosis/batch_004_tier2_p0_closure_and_stage1b_1c_execution/neon_astra_harness_v8_8_stage4.md) and [master plan](02_execution_plan/PAPER1_V8_NS_MASTER_PLAN_AND_SLURM_PIPELINE_20261228.md).

Line references below use **S** for the [Stage 4 Python implementation](scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py) and **T** for its [tests](scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py).

### P0 — Blocking defects

| Finding | Evidence |
|---|---|
| **P0-1. Unreconciled treatment emissions** | S:418–432, 460–486. Native accounting rereads only untreated runs and sets `reconciled = delta` for system effects. Changing treatment CO₂ from 99 to 130 kg changed the result from **−10 to +300 g/km**, both `PASS`. |
| **P0-2. Incorrect fleet extrapolation** | S:472–486, 612–615. Passenger BEV share scales total fleet CO₂, forcing zero tailpipe change at full passenger electrification. Buses and trucks retain combustion engines under `bev_only` ([v8_2:47–69](scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L47)). |
| **P0-3. Incomplete controller and certification reconciliation** | S:496–529, 658–666. A single-controller `regime_effects` panel passed. Swapping certified sites while preserving deployment counts also passed, changing stable/vulnerable effects from `(-6, 0)` to `(0, +18)` g/km. |
| **P0-4. Unreconciled figure data** | S:995–1025, 1122–1129. Figure 3 incorporates explicitly invalid pairs ([v8_5:936–960](scripts/stage11_v8_route_d/v8_5_stage2_phase_diagram.py#L936)). An injected 9,999 kg invalid observation entered the heatmap. Figure 5 accepted corrupted cumulative emissions and exposure bounds. |
| **P0-5. Manuscript auditor bypasses** | S:87–93, 118–140, 165–199. `AUDIT_PASS` reproduced for `−4.2% per vehicle, not per completed trip`, `−4.2 × 10²%`, an unmapped 87.6% claim, and multiline or Markdown-formatted PM2.5 mislabeling. |

### P1 — Major defects

- **P1-1. Native input incompatibility.** Stage 3B defaults omit the ICE endpoint and GRG-H. Native Stage 4 also requires Stage 2C loads despite its optional designation. T:72–145 supplies additional synthetic exposure data, masking these dependencies. S:451–458, 490–507; [v8_7:1393–1402](scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L1393).
- **P1-2. Invalid charging interval.** S:613–627, 635–636. Opposite regional energy changes with efficiencies 0.85/0.95 produced **+0.00006192 Mt** inside a reported interval of `[0, 0]`.
- **P1-3. Figure 2 changes the estimator.** S:944–961 pools seeds, contradicting [Stage 1C:785–790](scripts/stage11_v8_route_d/v8_4_stage1c_causal_factorial.py#L785). A 10/5-seed probe reversed the equal-site mean from **−2 to +1.5 kg**.
- **P1-4. Figure blueprint incomplete.** S:885–938, 941–1057, 1113–1247. Missing NGSIM trajectories, MFD hysteresis, detector-level mechanism evidence, Hamburg hazard analysis and other required panels. Figure 1 also mixes nonfocal strategies under a focal-controller title. Master plan:144–154.
- **P1-5. Incomplete uncertainty propagation.** S:628–636 computes bootstrap intervals only for annual operational carbon. Signed grid electricity and partial-identification bounds lack the corresponding uncertainty distributions required by master plan:135.

### P2 — Secondary defects

- **P2-1.** Directional disagreement returns CLI exit 0. Figure 6a can conceal ICE disagreement by plotting only BEV metrics. S:313, 1187–1195, 1313.
- **P2-2.** The missing-distance test fails on pair-count mismatch before reaching distance validation. T:199–201; S:461–462, 481–483.

### Verified correct

| Check | Independent result |
|---|---|
| [Lean 4.37.1](scripts/stage11_v8_route_d/lean4/FormalV8RouteDLaws.lean#L13) | **PASS.** All seven laws, including both break-even sign implications. Exit 0, zero warnings, zero `sorry`/`admit`, all eight statements axiom-free. Lines 13–155, 159–166. |
| Unit conversions | **PASS.** g → Mt `10⁻¹²`; kWh → TWh `10⁻⁹`; Wh → TWh would require `10⁻¹²`; TWh × g/kWh → Mt `10⁻³`. S:484–486, 612–622. |
| Exposure and ω* | All eight empirical profiles recovered across four cities. Independently verified 234 annual scenario calculations. Nonpositive benefit/loss draws correctly preserve unidentified counts, null estimates and probability bounds. S:366–391, 545–556, 598–636. |
| Explicit holds | Both hold types rejected. Figure JSON/CSV holds, ordinary wrong denominators, forbidden tokens and a 0.0011 deviation against 0.001 tolerance rejected. |
| FASTSim 3.1.0 | Recomputed **10/10 concordant signs** from retained standalone and exact-map execution records. Maximum CO₂ spread **10.724155 g**. No silent fallback found. S:235–322. |
| Figures and Source Data | Six workbooks, six PDFs and six 300-DPI PNGs passed in-memory fixture checks. All **19 arms, 1,235 observations and the 8,123.75 kg outlier** retained. No hard-coded experimental outcomes found. |
| Python and Git | Both files pass Python 3.10 AST grammar. Frozen `v8_0`–`v8_7` unchanged against `ea8ba70`. |

**Verification boundary.** All 23 non-simulation test cases passed through in-memory execution. The two FASTSim tests were assessed using their retained execution artifacts. No simulations were rerun and no files were modified.

**Recommendation:** Resolve the five P0 findings before accepting Stage 4 for manuscript production.

