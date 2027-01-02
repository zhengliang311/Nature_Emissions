# Neon Surgical Harness Contract — Stage 3A Scaled Baseline Deadlock & Honest Nonconverged Rendering (`v8_7` & `v8_8`)

## Context & Scientific Motivation
The real 10% Open Berlin MATSim + Berlin-Mitte SUMO Stage 3A experiment (`135` paired arms across behaviors `F`, `R`, `A`, strategies `no_eco`, `tvn_id1_sham`, `glidepath_ead_v8`, `pure_red_v8`, `grg_v8`, `grg_h_v8`, modes `two_way_closed_loop`, `one_way_open_loop`, `feedback_disabled`, seeds `1001..1003`) has revealed two genuine physical outcomes that must be represented honestly and transparently without throwing false `INTEGRITY_HOLD` errors or faking convergence:

1. **Scaled Synthetic Baseline Cordon Collapse (`alpha_sumo != 1.0`)**:
   - At exact unscaled demand (`alpha_sumo == 1.0`, including ALL `no_eco`, `tvn_id1_sham`, `F`, `one_way_open_loop`, and `pass_1` runs), untreated `no_eco` clears 100% (`base_cleared=True`) across all seeds.
   - However, during closed-loop `R`/`A` outer passes (`pass_2+`), MATSim demand perturbations produce synthetic scaled demand (`round(alpha_sumo, 4) != 1.0`, e.g. `0.9942` or `1.0013`) where non-teleporting (`time_to_teleport=-1`) Berlin-Mitte sits so close to its finite-storage deadlock boundary that the matched scaled `no_eco` baseline itself fails to clear (`base_cleared=False`), even when `grg_v8` or `grg_h_v8` still clears (`treatment_cleared=True, treatment_unfinished_veh=0`).
   - `couple()` already breaks immediately on `base_cleared is False` and sets `converged_strict=False`, `sumo_cleared=False`.
   - Currently, `v8_7._panel()` unconditionally raises `ValueError("Uncleared untreated SUMO demand")` for ANY `base_cleared is False` (even when `round(alpha_sumo, 4) != 1.0`), AND its `stopped_on_collapse` check fails to recognize early exit on scaled `base_cleared is False`, triggering `INTEGRITY_HOLD` with empty CSVs.

2. **Physically Nonconverged Focal Arm (`glidepath_ead_v8`) in `v8_8` Figures 1 & 5**:
   - In real Berlin-Mitte, `glidepath_ead_v8` physically triggers permanent cordon gridlock (`F`, `R`, `A`) and 8-pass bistable nonconvergence (`R`, `A`), so `STAGE3A_CORDON_MATSIM_SUMMARY.json` honestly reports `status = "NONCONVERGED"` and `paired_loop_converged = False` for `glidepath_ead_v8`.
   - Furthermore, the 10% Open Berlin MATSim sham-noise envelope (`tvn_id1_sham` vs `no_eco`) is ~`±294 t` full-day in `A` (`±95 t` in `R`), whereas peak-window cordon micro emissions (`micro_cordon`) have `0.0 kg` sham noise and show a massive deterministic `+4,142.5 kg` fixed-route collapse under `glidepath_ead_v8`.
   - Currently, `v8_8.metropolitan()` requires `stage["status"] == "COMPLETE"` and `flag(r["paired_loop_converged"]) == True`, blocking Figure 1 and Figure 5 from rendering the true empirical nonconverged discovery.

## Strict File Whitelist (DO NOT EDIT ANY OTHER FILES)
1. `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`
2. `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py`
3. `scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py`
4. `scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py`
5. `scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py`

## Anti-Drift & Scientific Integrity Constraints
- **NEVER** weaken `0.002` accounting reconciliation, cohort conservation, NCE readback, safety-event auditing, or `alpha == 1.0` untreated `no_eco` clearance checks.
- **NEVER** fake `converged_strict = True`, `paired_loop_converged = True`, `exceeds_sham_noise = True`, or `sumo_all_cleared = True` when any arm failed to converge or failed to clear.
- **NEVER** remove or rename existing CSV/JSON fields or break existing test contracts.
- Maintain strict Python 3.10 syntax compatibility (`ast.parse(..., feature_version=(3, 10))`).
- Reply in English with a concise summary of exact edits and test outcomes.

## Exact Implementation Specifications

### 1. `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`
1. **Scaled vs. Unscaled `base_cleared=False` Validation in `_panel`**:
   - For `arm in ("no_eco", SHAM)`, OR `p.get("alpha_sumo") is None`, OR `round(p["alpha_sumo"], 4) == 1.0` (including ALL `pass_1`, `F`, and `one_way_open_loop` passes):
     - Retain STRICT fail-closed: if `p.get("base_cleared") is False`, or (`arm in ("no_eco", SHAM)` and `p["sumo_cleared"] is not True`), or (legacy treatment pass with `p["sumo_cleared"] is not True` and not `treatment_only`), raise `ValueError(f"Uncleared untreated SUMO demand in {path}")`.
   - For scaled synthetic demand passes (`mode == CLOSED`, `arm not in ("no_eco", SHAM)`, `p.get("alpha_sumo") is not None`, `round(p["alpha_sumo"], 4) != 1.0`):
     - Allow `p.get("base_cleared") is False` WITHOUT raising `Uncleared untreated SUMO demand`, PROVIDED:
       - `p["sumo_cleared"] is False`,
       - `p is trace[-1]` (because `couple()` breaks immediately on `base_cleared is False`; any earlier non-final pass with `base_cleared is False` must still raise `ValueError`),
       - `item["converged_strict"] is False`.
   - In the nonconvergence early-stop check (`if needs_loop and not item["converged_strict"]:`):
     - Recognize `scaled_base_stop = (last.get("base_cleared") is False and last.get("alpha_sumo") is not None and round(last["alpha_sumo"], 4) != 1.0)`.
     - Allow `len(trace) < 8` when `stopped_on_collapse or scaled_base_stop`.
     - Append `dict(strategy=arm, behavior=beh, seed=seed)` to `failures` so `summary["status"]` is `"NONCONVERGED"`.

2. **Transparent Ledger Accounting in `_stage3a_tables`**:
   - Add `scaled_base_cordon_collapse_by_arm`:
     `{arm: dict(n_uncleared_arms=0, n_treatment_cleared_arms=0, n_both_uncleared_arms=0) for _, arm in cases}` to `summary`.
   - For each `(mode, arm, beh, seed), item`:
     - `last = item["trace"][-1]`
     - `base_cleared = last.get("base_cleared")`
     - `treatment_cleared = last.get("treatment_cleared", last["sumo_cleared"])`
     - `scaled_base_collapsed = mode != DISABLED and any(p.get("base_cleared") is False for p in item["trace"])`
     - `collapsed = mode != DISABLED and treatment_cleared is False` (treatment cordon collapse; preserves legacy behavior when `treatment_cleared` is absent).
     - When `scaled_base_collapsed` is True, update `scaled_base_cordon_collapse_by_arm[arm]`: increment `n_uncleared_arms`, and increment `n_treatment_cleared_arms` if `treatment_cleared is True` else `n_both_uncleared_arms`.
     - When `collapsed` is True, update `cordon_collapse_by_arm[arm]` (`n_uncleared_arms`, `total_unfinished_veh`, `max_unfinished_veh`) as before.
     - Add `base_cleared`, `treatment_cleared`, and `scaled_base_collapsed` to every `summary["service"]` row (preserving all existing fields).
     - Set `summary["sumo_all_cleared"] = not any(row["cordon_collapsed"] or row["scaled_base_collapsed"] for row in summary["service"])`.

3. **Cordon vs. Outside Decomposition Columns in `STAGE3A_CROSS_SCALE_DECOMPOSITION.csv` (`horizons` rows)**:
   - Without removing or renaming ANY existing column, add these fields to every `horizons` row (note: NOT needed on `15min` `series` rows unless clean, keep `series` compact):
     - `micro_cordon_co2_kg`: `account["co2_kg"]["micro_cordon"]`
     - `delta_micro_cordon_co2_kg`: `account["co2_kg"]["micro_cordon"] - baseline["co2_kg"]["micro_cordon"]`
     - `macro_cordon_co2_kg`: `account["co2_kg"]["macro_cordon"]`
     - `delta_macro_cordon_co2_kg`: `account["co2_kg"]["macro_cordon"] - baseline["co2_kg"]["macro_cordon"]`
     - `macro_outside_co2_kg`: `account["co2_kg"]["macro_outside"]`
     - `delta_macro_outside_co2_kg`: `account["co2_kg"]["macro_outside"] - baseline["co2_kg"]["macro_outside"]`
     - `base_cleared`: `item["trace"][-1].get("base_cleared")`
     - `treatment_cleared`: `item["trace"][-1].get("treatment_cleared", item["trace"][-1]["sumo_cleared"])`
     - `treatment_unfinished_veh`: `item["treatment_unfinished_veh"]`
   - Keep `exceeds_sham_noise = qualified and not within` unchanged (`qualified` remains `False` whenever `sumo_cleared is False` or nonconverged).

### 2. `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py`
1. **Honest Nonconverged Support in `metropolitan(data, focal)`**:
   - Accept `stage["status"] in ("COMPLETE", "NONCONVERGED")` (raise `ValueError` for any other status).
   - Enforce strict cross-field honesty:
     - If `stage["status"] == "COMPLETE"`, require `all(flag(r["paired_loop_converged"]) for r in rows)` (reject contradictory `COMPLETE` + `paired_loop_converged=False`).
     - If `stage["status"] == "NONCONVERGED"`, require `bool(stage.get("nonconverged"))` (reject empty failure list).
   - Keep ALL existing completeness and reconciliation checks strictly enforced (`seeds`, additive `delta_i/network/rerouting/departure_mode` residual `< 1e-6`, `AMF * delta_i == delta_a` within `1e-6`, all `144` bins per seed, 15-min sum `== delta_a_kg` within `1e-6`).
   - Preserve `paired_loop_converged` verbatim on every row passed into Figure 1 and Figure 5 Source Data worksheets.

2. **Transparent Visual Representation in `cross_scale()` (Fig. 1) & `climate()` (Fig. 5)**:
   - Let `all_converged = all(flag(r["paired_loop_converged"]) for r in macro)` (evaluates to `True` if `macro` is empty or all rows converged).
   - **Fig. 1 Panel 1 (`cross_scale`)**:
     - Title: `"Matched metropolitan effects"` if `all_converged` else `"Matched metropolitan effects (nonconverged)"`.
     - If `any(r.get("sham_limit_kg") not in (None, "") for r in macro)`: compute `limit = max(number(r["sham_limit_kg"]) for r in macro if r.get("sham_limit_kg") not in (None, ""))`; if `limit > 0`, draw `ax.axhspan(-limit, limit, color=INK, alpha=.08, zorder=0)`.
     - Plot each seed `r`: if `flag(r["paired_loop_converged"])`, plot solid `"o-"` as before; otherwise plot dashed hollow `"o--"` with `mfc="white"`, `mec=BLUE`.
   - **Fig. 5 Panel 0 (`climate`)**:
     - Title: `"Additive contributions"` if `all_converged` else `"Additive contributions (nonconverged)"`.
     - If `any(r.get("sham_limit_kg") not in (None, "") for r in macro)`: compute `limit = max(number(r["sham_limit_kg"]) for r in macro if r.get("sham_limit_kg") not in (None, ""))`; if `limit > 0`, draw `ax.axhspan(-limit, limit, color=INK, alpha=.08, zorder=0)`.
     - For nonconverged seeds, draw hollow markers (`facecolors="white"`, `edgecolors=INK`) while keeping converged seeds solid `color=INK` (preserve `ax.bar` bars).
   - Verify NO text overlap, NO clipped `dataLim` range (`Figure.save()`), NO Matplotlib `UserWarning`, and NO break to any panel title substring checked in `test_v8_8_stage4.py`!

### 3. Tests (`test_v8_7_stage3.py` & `test_v8_8_stage4.py`)
1. In `test_v8_7_stage3.py`:
   - Add tests verifying scaled `base_cleared=False` at `alpha_sumo != 1.0` for BOTH cases (`treatment_cleared=True, treatment_unfinished_veh=0` AND `treatment_cleared=False, treatment_unfinished_veh>0`):
     - `evaluate-stage3a` returns `1` with `status == "NONCONVERGED"` (NOT `INTEGRITY_HOLD`), writes full `STAGE3A_CROSS_SCALE_DECOMPOSITION.csv` and `STAGE3A_15MIN_TRAJECTORIES.csv`, populates `scaled_base_cordon_collapse_by_arm` accurately, distinguishes `cordon_collapse_by_arm` vs `scaled_base_cordon_collapse_by_arm`, sets `sumo_all_cleared=False`, sets `paired_loop_converged=False` and `exceeds_sham_noise=False`, and exports `micro_cordon_co2_kg` & `delta_micro_cordon_co2_kg` accurately.
   - Verify fail-closed `INTEGRITY_HOLD` STILL triggers when `base_cleared=False` happens on: (a) `alpha_sumo == 1.0` (e.g. `pass_1` or `F`), (b) `no_eco` or `tvn_id1_sham`, or (c) a non-final pass (`pass_2` followed by `pass_3`).
2. In `test_v8_8_stage4.py`:
   - Add tests verifying `metropolitan()` and `build-source-data-and-figures` with genuinely `NONCONVERGED` focal Stage 3A data (including `sham_limit_kg`):
     - `FIGURES_BUILT` with zero text overlaps (`RendererAgg`), zero `UserWarning`s, zero clipped ranges;
     - `Source_Data_Fig1.xlsx` and `Source_Data_Fig5.xlsx` preserve `paired_loop_converged == False`;
     - Titles reflect `(nonconverged)` cleanly without overlap.
   - Verify fail-closed rejections in `metropolitan()`:
     - `status == "COMPLETE"` with `paired_loop_converged == False` raises `ValueError`;
     - `status == "NONCONVERGED"` with empty `nonconverged` list raises `ValueError`;
     - unknown status raises `ValueError`.

## Required Verification Commands
Run and confirm 100% pass:
```powershell
pytest scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py -q
```
Also verify Python 3.10 AST syntax and `git diff --stat` confirming ONLY whitelisted files were touched.
