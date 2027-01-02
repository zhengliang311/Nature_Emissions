# Neon Surgical Harness Contract — Resolve Visual QA Major & Minor Defects in `v8_8` Figures 1–6

## Context
An independent visual QA audit of the real 100%-empirical Stage 0B–4 rendered figures (`Fig1`–`Fig6`) identified two `MAJOR_FIX` bugs and several `MINOR_FIX` legend/visibility polish items in `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py`:

1. **MAJOR_FIX — Figure 3 Panels b, c, d (`boundary()`)**:
   - **Panel b (`Collapse probability`)**: When all cells in `axis == "epsilon"` have `collapse_probability == 0` (as in real `stage2a_only_v4`), `pcolormesh` without explicit bounds auto-scales the colorbar to unphysical negative probabilities `[-0.10, +0.10]` and fills the heatmap with medium blue. Fix: pass `vmin=0.0, vmax=1.0` when `pos == 1` (`collapse_probability`) so `0` renders cleanly at the bottom of the probability colorbar `[0.0, 1.0]`.
   - **Panel c (`Analytical and observed onset`)**: On real `stage2a_only_v4`, `0/198` synthetic 1D-chain slices reached full service collapse (`d_crit_anal = None`, `d_crit_emp = None`), leaving Panel c completely empty (`[-0.04, 0.04]`). Fix: keep the `d_crit_anal vs d_crit_emp` scatter whenever at least one slice has both values not `None` (preserving existing synthetic unit tests); when NO slice has both `d_crit_anal` and `d_crit_emp`, render a non-empty, informative panel `"Carbon-reversal onset by signal mode"` plotting `d_zero_CO2` across `p` (`100 * p`, `%` penetration) separated by `mode` (`Actuated` in `RED` vs `Static` in `BLUE`) and corridor chain length (`corridor_id` markers) using the real `contours` rows!
   - **Panel d (`Two distinct boundaries`)**: Only plot and add a legend entry for `"Service"` (`d_crit_anal`) when `d_crit_anal` has at least one non-`None` value (avoiding an orphan blue `"Service"` legend entry with zero points). When `d_crit_anal` is empty across all slices, plot `"Carbon reversal (actuated)"` (`RED`) vs `"Carbon reversal (static)"` (`BLUE`) — or plot `delta_co2_kg` vs demand `d` at `p = 1.0` by mode (`Actuated` vs `Static`, showing nonlinear crossover directly!) so Panel c and Panel d are complementary and non-redundant! Specifically:
     - When `has_onset` (`any(r["d_crit_anal"] is not None and r["d_crit_emp"] is not None for r in contours)`): keep existing Panel c (`"Analytical and observed onset"`) and Panel d (`"Two distinct boundaries"`) behavior unchanged!
     - When `not has_onset`:
       - Panel c (`"Carbon reversal by signal mode"`): plot `d_zero_CO2` vs penetration (`%`) for `Actuated` (`RED`) vs `Static` (`BLUE`) from `contours` (with `legend(ax)`).
       - Panel d (`"High-penetration carbon response"`): plot mean `delta_co2_kg` vs demand multiplier `d` at the highest available penetration `p` from focal `penetration` slices, separated by `Actuated` (`RED`) vs `Static` (`BLUE`) (with horizontal `reference(ax)` and `legend(ax)`), recording those exact plotted rows in the Panel d Source Data worksheet!

2. **MAJOR_FIX — Figure 5 Panels c & d (`climate()`)**:
   - Currently, Panels c (`"Annual operational change"`) and d (`"Cumulative change"`) color curves by `grid` (`STEPS`, `APS`, `NZE`) and style by `ev` (`--`, `-`, `:`). Because ICE tailpipe dominates and `STEPS`/`APS`/`NZE` differ by `< 1%`, `NZE` (green, drawn last) completely overpaints `STEPS` (blue) and `APS` (orange), creating a legend-to-plot mismatch (legend shows blue/orange/green solid lines while the plot shows 3 green lines in dashed/solid/dotted!).
   - Fix: Color Panels c and d by **EV adoption pathway** (`Low`, `Central`, `Rapid` using `COLORS[j]`, matching Panel e `"Signed grid electricity"`!) and differentiate `grid` (`STEPS`, `APS`, `NZE`) by line style `("--", "-", ":")[i]`, placing one clean legend entry per EV pathway (`Low EV`, `Central EV`, `Rapid EV` — `if i == 1: label = ev.split("_")[0].capitalize() + " EV"`) so curve colors match the legend 100% across Panels c, d, and e!
   - IMPORTANT: Preserve all 9 `ax.fill_between` collections on Panel c (axes[2]) and Panel d (axes[3]) so `test_figures_and_source_data` (`assert all(len(fig.fig.axes[i].collections) == 9 for i in (2, 3))`) continues to pass!
   - Also clarify the Figure 5 supxlabel so shading is unambiguous across panels:
     `"Pathways " + stage["basis"] + "   ·   shading: sham (a,g), exposure (c,d), cities (f)"`

3. **MINOR_FIX Polish Across Figures 1, 2, 4, 5, 6 (Zero Text Overlaps, Zero Clipped Ranges, Zero UserWarnings)**:
   - **Fig. 1b (`cross_scale`)**: Add a concise legend (`"Paired seeds"` + `"A sham band"` if sham band drawn) using `legend(ax, 2)`.
   - **Fig. 1e (`basemap`)**: Draw layers with increasing `zorder` and thicker linewidth (`lw=1.6`) for `"Controlled approaches"` / smaller focal layers (order layers from largest row count to smallest row count so the citywide background draws first at `lw=.5, alpha=.45`, cordon draws second at `lw=1.1`, and `"Controlled approaches"` draws ON TOP at `lw=1.8, zorder=4` — fully visible!).
   - **Fig. 1h (`mfd_panel`)**: Add concise legend by `seed` (`f"Seed {s}"`, `legend(ax, 2)` or `3` if <=4 seeds).
   - **Fig. 2g (`detector_panel`)**: Draw `"Other endings"` (`False`, `BLUE`, `alpha=.35`, `zorder=2`) FIRST and `"Confirmed gap-out"` (`True`, `RED`, `alpha=.85`, `zorder=4`) SECOND ON TOP so all 889 confirmed gap-outs are clearly visible!
   - **Fig. 4c (`Complete survival curves`)**: Add a concise 4-entry legend (`"GRG-H"`, `"GRG"`, `"Withholding"`, `"Other arms"` — attach label once per highlighted arm and once for the first gray curve) via `legend(ax, 2)`.
   - **Fig. 4e (`Human tracking sensitivity`)**: Add concise legend identifying strategies (`arm_name(arm)`) via `legend(ax, 2)` (use `2` or `3` cols so zero overlap!).
   - **Fig. 5g (`time_course`)**: Label the `07:00–08:00` highlight band (`"07:00–08:00"`), gray band (`"Sham"`), and trajectory (`"Adapted"`) in `legend(ax, 3)`.
   - **Fig. 6c (`Network · deployment alternatives`)**: Add concise 2-entry legend (`"Certified"`, `"Uncertified"`) via `legend(ax, 2)`.

## Strict File Whitelist (DO NOT EDIT ANY OTHER FILES)
1. `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py`
2. `scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py`

## Hard Guardrails
- Keep 100% Python 3.10 AST compatibility.
- Keep ALL existing `test_v8_8_stage4.py` assertions passing (including `RendererAgg` zero-overlap & zero-clipping checks, `UserWarning` as error, exact collection/line/text counts on `fig.i == 1, 4, 5, 6`, and exact Source Data worksheet checks!).
- Add a focused test in `test_v8_8_stage4.py` covering the `no_observed_onset` (`d_crit_anal = None, d_crit_emp = None, collapse_probability = 0`) Fig. 3 path verifying: (a) Panel b colorbar limits `[0, 1]`, (b) Panel c & d are non-empty with real data, (c) zero text overlaps / zero `UserWarning`s / zero clipped ranges!
- Also run `v8_8 build-source-data-and-figures` on the real manifest `workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_results/STAGE4_FIGURE_INPUTS.json` into a temp directory (or directly verify `RendererAgg` zero-overlap on the REAL figures!) to guarantee ZERO text overlaps on the actual empirical data!

## Verification Commands
```powershell
pytest scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py -q
```
Reply in English with exact summary and test count.
