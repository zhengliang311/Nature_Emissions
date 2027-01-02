# Neon Surgical Harness Contract — Tier-2 Offline Closure (P0-01..P0-04, Paired Climate Contrasts, Fig 1/2/5/6 Upgrades & Hardened Claim Auditor)

## Context
ChatGPT Web `6.3 Astra Pro` completed the final Tier-2 audit (`06_web_pro_code_stage_complete_signoff.md`) and cleared the empirical execution milestone with **zero new simulations required**, conditional on closing 4 concrete offline code/analytical/figure-truth defects (`P0-01`..`P0-04`) plus 3 high-value reporting upgrades (`Stage 4 paired climate contrast`, `ω* plug-in & identification rate`, and hardened `audit-manuscript-claims`).

## Strict File Whitelist (DO NOT EDIT ANY OTHER FILES)
1. `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`
2. `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py`
3. `scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py`
4. `scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py`

## Hard Guardrails
- Keep 100% Python 3.10 AST compatibility (`ast.parse(..., feature_version=(3, 10))`).
- Preserve ALL existing JSON/CSV column names and ALL existing pytest assertions (`test_v8_7_stage3.py`, `test_v8_7_matsim_and_bev.py`, `test_v8_8_stage4.py`).
- Verify ZERO text overlaps, ZERO clipped text/ranges, and ZERO Matplotlib `UserWarning`s at BOTH 100 DPI and 300 DPI (`RendererAgg`) on BOTH synthetic fixtures AND the real manifest (`workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_results/STAGE4_FIGURE_INPUTS.json`).
- Reply strictly in English with exact edit summary and test counts.

---

## Exact Implementation Specifications

### 1. `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`

1. **P0-01 — Split Sham Exceedance, Eligibility & Decision (`_stage3a_tables`)**:
   - Build a quick lookup `service_safety = {(r["coupling_mode"], r["strategy"], r["behavior"], r["seed"]): bool(r["sumo_safety_ok"] and r["base_safety_ok"]) for r in summary["service"]}`.
   - On every row in `summary["horizons"]` AND `series`:
     - Preserve `exceeds_sham_noise = qualified and not within` (for backward compatibility).
     - Add FOUR explicit, non-confounded fields:
       - `raw_exceeds_sham_limit = bool(abs(effect) > noise[b]["sham_limit_kg"])`
       - `raw_exceeds_max_abs_sham = bool(abs(effect) > noise[b]["max_abs_sham_kg"])`
       - `sham_comparison_eligible = bool(qualified and service_safety[mode, arm, b, seed])`
       - `sham_decision = raw_exceeds_sham_limit if sham_comparison_eligible else None`

2. **P0-02 — Population & Temporal-Support Disclosure (`_stage3a_tables`)**:
   - Compute `untreated_F_substitution` from `panel[CLOSED, "no_eco", "F", seed]["accounting"]` across `args.seeds` for BOTH `"peak"` (`07:00-08:00`) and `"peak_complete_clearance"` (`07:00-10:00`):
     - `macro_cordon_mean_kg`, `micro_cordon_mean_kg`, `macro_over_micro_ratio = macro_mean / micro_mean if micro_mean else None`.
   - Attach `summary["coupling_scope_disclosure"] = dict(classification="hybrid_metropolitan_sensitivity", note="SUMO simulates a frozen 07:00-08:00 departure cohort through clearance while MATSim injects demand across the full clearance window; both fixed-window and clearance-substituted totals are archived.", untreated_F_substitution=...)`.

3. **Export Cordon Micro-Scale Emissions on `series` (`STAGE3A_15MIN_TRAJECTORIES.csv`)**:
   - On every row of `series`, ALSO include:
     - `micro_cordon_co2_kg = account["co2_kg"]["micro_cordon"]`
     - `delta_micro_cordon_co2_kg = account["co2_kg"]["micro_cordon"] - baseline["co2_kg"]["micro_cordon"]`
   - This enables exact `07:00–10:00` cumulative fixed-route cordon accumulation plotting (`95.00%` post-08:00 excess) directly from `STAGE3A_15MIN_TRAJECTORIES.csv`!

---

### 2. `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py`

1. **P0-04 — Structured `verify_native_co2()` Verification Receipt**:
   - Change `verify_native_co2()` so it ALWAYS returns a structured dict receipt:
     - When `root is None`: return `dict(status="NOT_CHECKED", n_distinct_native_runs=0, n_pairs_checked=0, root=None)`.
     - When `root` is present: track every unique resolved native run file path read (`seen_paths.add(path.resolve())`), and return `dict(status="VERIFIED_NATIVE", n_distinct_native_runs=len(seen_paths), n_pairs_checked=len(pairs), root=str(root))`.
   - In `compute()`, record `out["native_verification"] = dict(stage1b=s1b_receipt, stage2c=s2c_receipt)` (where `s2c_receipt` defaults to `dict(status="NOT_CHECKED", ...)` if `stage2c_summary` was not provided, and `stage3b` records `"VERIFIED_NATIVE"` vs `"VERIFIED_SUMMARY_ONLY"` depending on whether native Stage 3B run JSONs were inspected).
   - In `build_figures()`, return `dict(verdict="FIGURES_BUILT", native_verification=dict(stage1b=s1b_receipt, stage2c=s2c_receipt))`.

2. **Stage 4 Ledger — Plug-In $\omega^*$, Identification Share, and Paired Cross-Strategy Climate Contrasts (`breakeven`, `compute`)**:
   - In `breakeven(arm, samples, vertices, *, points=None)`:
     - Keep ALL existing columns and formulas unchanged.
     - Add `identified_fraction = len(roots) / len(b)` and `plug_in_omega_star`: if `points` is provided (`points` = `(stable_vec, vulnerable_vec)` where `vec = (pc, bev, nonpc)`), let `b_pt = -(points[0][0] + points[0][2])`, `l_pt = points[1][0] + points[1][2]`; `plug_in_omega_star = float(b_pt / (b_pt + l_pt)) if (b_pt > 0 and l_pt > 0) else None`; else `None`.
   - In `compute()`:
     - Retain `samples_by_arm[arm] = (points, samples)` for every arm. Because every arm invokes `resample` with identical `np.random.default_rng(args.seed)` over the identical `(regime, corridor_id, seed)` design, draw index `k` is **strictly paired across all arms**!
     - Compute `paired_contrasts`: for each non-focal `arm` in `sorted(groups)` (excluding `focal`) that shares the same regime keys as `focal`:
       - Compute the paired draw-by-draw 2025–2050 cumulative operational CO₂e difference `cum_arm - cum_focal` (using the exact same `activity` and `scenarios` as `pathways()`) across all 9 `(grid, ev)` pathways!
       - Record in `out["paired_contrasts"]` (list of dicts with `treatment=arm`, `comparator=focal`, `grid`, `ev`, `delta_cumulative_2050_mt`, `ci025_mt`, `ci975_mt`, `prob_favorable`, `favorable_point_and_ci`).
       - Verify that for real Stage 3B Berlin-4 data (`APS_announced`, `central_ev`), `grg_h_v8` minus `glidepath_ead_v8` gives approximately `-0.01118 Mt` (`-11.18 kt`, 95% CI `[-0.02158, -0.00185] Mt`, favorable across all 9 grid×EV combinations)!

3. **Figures 1, 2, 5, 6 Scientific Polish (Zero Overlaps, Zero Clipped Ranges, Zero UserWarnings)**:
   - **Figure 1 Panel a (`cross_scale`)**:
     - When `"links"` is NOT in `data`, check whether `data["stage3a_series"]` contains fixed-route (`behavior == "F"`, `coupling_mode == "two_way_closed_loop"`, `pt_g_pkm == 0`) rows with `delta_micro_cordon_co2_kg` for `focal` across `bin_15m in range(28, 40)` (`07:00–10:00`).
     - If present: render Panel a as **"Delayed cordon accumulation (07:00–10:00)"** plotting cumulative paired `delta_micro_cordon_co2_kg` vs hour (`(bin_15m + 1) / 4`, `7.25..10.0`, anchored at `(7.0, 0.0)`) for `focal` (`RED`, solid per seed) and `grg_h_v8` (`BLUE`, solid per seed, if present), with a vertical dashed line at `x = 8.0` (`"Advice ends 08:00"`), horizontal `reference(ax)`, and concise legend (`legend(ax, 3)`), exporting the exact cumulative rows to `Source_Data_Fig1.xlsx`!
     - If absent (e.g., synthetic fixtures without `F` rows or `delta_micro_cordon_co2_kg`): keep the existing `"Effect of clearance"` scatter verbatim so existing synthetic tests stay 100% unchanged!
   - **Figure 2 Panel f (`mechanism`)**:
     - Keep all 5 intervention rows (`Inject, Remove, Extend, Restore, Sham`). If `causal` contains `rescue_gate` and `overall.metrics.queue_veh_s.phase_extension_rescue_fraction`, attach `conditional_phase_ext_rescue`, `unrestricted_phase_ext_rescue`, and `idm_consistent` metadata columns to every Panel f row in `Source_Data_Fig2.xlsx` so both conditional (`37.53%`) and unrestricted (`-89.06%`) estimates are permanently co-archived!
   - **Figure 5 Panel f (`climate`, `"Break-even share"`)**:
     - For each arm with `r["n_identified"] > 0`:
       - Append compact identification percentage to the y-tick label: `f"{arm_name(arm)} ({100*r['n_identified']/r['n_draws']:.0f}% id.)"`.
       - If `r.get("plug_in_omega_star") is not None`, plot `100 * r["plug_in_omega_star"]` as a hollow blue diamond (`"D"`, `mfc="white"`, `mec=BLUE`, `ms=3.5`, `zorder=4`) alongside the conditional bootstrap median (`"o"`, `RED`, `ms=4`, `zorder=5`), with a clean 2-entry legend (`"Cond. median"`, `"Plug-in"`) ONLY if at least one plug-in diamond was drawn (check zero text overlap!).
   - **Figure 6 Panel c (`framework`, `"Network · deployment alternatives"`)**:
     - Keep all isolated `policies` points (`Certified (isol.)` green diamonds, `Uncertified (isol.)` blue circles).
     - When `data["stage2c_summary"].get("simultaneous")` is present, ALSO extract simultaneous deployment points (`unconditional_all` and `certified_simultaneous` for each strategy dict in `simultaneous`, using `covered_vkt_share = 1.0` for `unconditional_all` and the matched policy's `covered_vkt_share` for `certified_simultaneous`, plotting `system_co2_delta_kg` as orange/red triangles `marker="^"`, `color=RED`, `s=20`, label `"Simultaneous"`), storing `deployment_mode` (`"isolated"` vs `"simultaneous"`) in `Source_Data_Fig6.xlsx` and rendering a concise 3-entry legend (`legend(ax, 2)` or `3`, zero overlap!).

4. **Harden `audit-manuscript-claims` (`audit_claims`)**:
   - Extend `_RESULT_UNIT` so unmapped numbers followed by ANY of these units/markers trigger `"Unmapped quantitative claim"`:
     - `%`, `percent`
     - mass/distance/rate: `kg`, `g/km`, `g\s*km(?:\^-1|⁻¹)`, `[kmg]?t(?=\b|co[2₂])`, `ton(?:ne)?s?`
     - energy/power: `(?:[kMGT])?Wh(?:/km)?`
     - multipliers: `×`, `(?<=\d)x\b` (e.g., `−190×`, `19.8x`)
     - traffic & stats: `veh(?:-|\s*)s\b`, `vehicle-seconds?\b`, `AUROC\b`, `Spearman\b`, `MAE\b`, `RMSE\b`, `vkm\b`
   - Also catch unmapped standalone statistical fractions `N/M` (e.g. `4/120`, `7/120`, `18/24` — exclude 4-digit years like `2025/2050` and URL/file paths!) AND unmapped `p\s*[=<>]\s*<num>`, `AUROC\s*=\s*<num>`, `MAE\s*=\s*<num>` when the numeric value is not covered by a claim marker!
   - Add `_BANNED_PHRASES` regex (case-insensitive) checking every line of `manuscript_md` and reporting `f"Prohibited overclaim phrase {m.group()!r}"` for:
     - `strictly dominates`
     - `permanent gridlock`
     - `validated universal threshold`
     - `successful prospective prediction`
     - `all outcomes within sham noise`
     - `certification eliminated collapse`
   - Preserve 100% compatibility with ALL existing `test_auditor*` tests in `test_v8_8_stage4.py` (NOTE: check `test_auditor_mapped_headlines_and_separate_ambient_measurement` and `test_auditor` — notice `"PM2.5"` or `"PM10"` or `"HBEFA4"` must NOT falsely trigger unmapped claim!).

---

### 3. Tests (`test_v8_7_stage3.py` & `test_v8_8_stage4.py`)
1. In `test_v8_7_stage3.py`:
   - Test `raw_exceeds_sham_limit`, `raw_exceeds_max_abs_sham`, `sham_comparison_eligible`, and `sham_decision` (`True` / `False` / `None`) including the exact P0-01 case where a nonconverged or unsafe arm has `abs(delta) > sham_limit` (`raw_exceeds_sham_limit == True`, `sham_comparison_eligible == False`, `sham_decision is None`, `exceeds_sham_noise == False`).
   - Test `coupling_scope_disclosure` and `delta_micro_cordon_co2_kg` on `STAGE3A_15MIN_TRAJECTORIES.csv`.
2. In `test_v8_8_stage4.py`:
   - Test `verify_native_co2()` receipt fields (`NOT_CHECKED` vs `VERIFIED_NATIVE` with exact `n_distinct_native_runs`).
   - Test `paired_contrasts`, `plug_in_omega_star`, and `identified_fraction` in `STAGE4_SUSTAINABILITY_LEDGER.json`.
   - Test hardened `audit_claims` rejecting unmapped `+999 kg`, `4/120 events`, `−190×`, `0.999 AUROC`, `+123.2 g/km`, `666 kWh`, `p = 0.0014`, AND rejecting each banned overclaim phrase, while accepting mapped claims and ignoring `PM₂.₅`, `PM₁₀`, `2025–2050`, and `HBEFA4`.
   - Verify Figure 1 delayed cordon accumulation panel (`07:00–10:00`), Figure 5f plug-in diamond + identification %, and Figure 6c simultaneous points with `RendererAgg` zero-overlap/zero-clipping at 100 & 300 DPI on BOTH synthetic and real manifest!

## Required Verification Commands
```powershell
pytest scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py -q
```
