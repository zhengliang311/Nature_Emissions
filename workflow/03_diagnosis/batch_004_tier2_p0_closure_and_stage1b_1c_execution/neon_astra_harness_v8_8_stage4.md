# Neon Surgical Harness Prompt — Build Stage 4 (`v8_8_stage4_sustainability_and_figures.py` + `FormalV8RouteDLaws.lean` + Tests)

## Objective
Build the complete Stage 4 synthesis, verification, formal proof, Source Data, and *Nature Sustainability* 6-figure generation suite cleanly in new V8 files — reading **STRICTLY** from reconciled Stage 0B–3B/4 ledgers (ZERO hard-coded scientific outcomes, ZERO clipped adverse outliers, ZERO modifications to frozen `v8_0`–`v8_7`!).

## Strict File Whitelist (DO NOT modify `v8_0`–`v8_7` or any historical files!)
Create ONLY these new files:
1. `scripts/stage11_v8_route_d/lean4/FormalV8RouteDLaws.lean`
2. `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py`
3. `scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py`

*(Read `scripts/stage10_v7_rebirth/FormalV7DischargeInvarianceLaws.lean` and `02_execution_plan/PAPER1_V8_NS_MASTER_PLAN_AND_SLURM_PIPELINE_20261228.md` as references.)*

## Exact Technical & Scientific Specifications

### Part 1 — `scripts/stage11_v8_route_d/lean4/FormalV8RouteDLaws.lean`
Must type-check with **ZERO errors, ZERO `sorry`, ZERO custom axioms** under local `lean.exe` (Lean 4.37.1, pure stdlib — no Mathlib needed, using ordered-field / `RealField` axioms cleanly as in `FormalV7DischargeInvarianceLaws.lean`). Prove these **7 exact algebraic laws** (strictly scoped to exact algebra — never overclaiming empirical simulation properties):
1. `exact_cross_scale_additive_decomposition`:
   $$\Delta E_A = \Delta E_I + (\Delta E_F - \Delta E_I) + (\Delta E_R - \Delta E_F) + (\Delta E_A - \Delta E_R)$$
   and `amf_exact_scaling`: for $\Delta E_I \ne 0$, $\mathrm{AMF} = \Delta E_A / \Delta E_I \implies \mathrm{AMF} \cdot \Delta E_I = \Delta E_A$.
2. `exact_cordon_substitution_identity`:
   With $E_{\mathrm{macro,all}} = E_{\mathrm{macro,outside}} + E_{\mathrm{macro,cordon}}$,
   $$E_{\mathrm{coupled}} := E_{\mathrm{macro,all}} - E_{\mathrm{macro,cordon}} + E_{\mathrm{micro,cordon}} = E_{\mathrm{macro,outside}} + E_{\mathrm{micro,cordon}}.$$
3. `grg_non_acceleration_and_grgh_refinement`:
   For an ordered field, whenever $v_{\mathrm{cmd}} = \min(v, \min(v_{\lim}, \max(v^*, v - b_c \Delta t)))$, prove $v_{\mathrm{cmd}} \le v$ and $v_{\mathrm{cmd}} \le v_{\lim}$; and for binary indicators $g, \ell \in \{0, 1\}$, prove $g \cdot (1 - \ell) \le g$ (`GRG-H` is a strictly conservative multiplicative refinement of `GRG`).
4. `exact_critical_demand_boundary`:
   For $X_0 \ne 0$, $1 + p\epsilon \ne 0$, $1 - \Pi_4 \ne 0$:
   $$X_{\mathrm{eff}}(d) := \frac{X_0 \cdot d \cdot (1 + p\epsilon)}{1 - \Pi_4} = 1 \iff d = \frac{1 - \Pi_4}{X_0 \cdot (1 + p\epsilon)}.$$
5. `exact_breakeven_vulnerable_share`:
   For $b > 0$ and $l > 0$, define $\Delta e(\omega) := -(1 - \omega) b + \omega l$ and $\omega^* := \frac{b}{b + l}$. Prove:
   - $\Delta e(\omega^*) = 0$,
   - $\Delta e(\omega) = (b + l)(\omega - \omega^*)$,
   - $\omega < \omega^* \implies \Delta e(\omega) < 0$ and $\omega > \omega^* \implies \Delta e(\omega) > 0$.
6. `exact_signed_net_electricity_conservation`:
   For $W_{\mathrm{gross}} \ge 0, W_{\mathrm{regen}} \ge 0$ and $W_{\mathrm{net}} = W_{\mathrm{gross}} - W_{\mathrm{regen}}$, prove $-(W_{\mathrm{gross}} + W_{\mathrm{regen}}) \le W_{\mathrm{net}} \le W_{\mathrm{gross}} + W_{\mathrm{regen}}$.
7. `exact_scored_cohort_conservation`:
   From $D = N_{\mathrm{due}} - (A_{\mathrm{pre}} + M_{\mathrm{pre}})$ and $D = A + R + W + M$, prove residual $D - (A + R + W + M) = 0$ and $A / D + (R + W + M) / D = 1$ for $D \ne 0$.

### Part 2 — `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py`
Must be 100% Python 3.10+ compatible (`ast.parse(..., feature_version=(3, 10))`). Provide 4 clean CLI subcommands:

1. **`compute-sustainability-ledger`**:
   - Inputs: `--stage0b-exposure`, `--stage1b-summary`, `--stage2c-summary` (optional if pending), `--stage3a-summary` (optional), `--stage3b-summary`, `--out-dir`, `--n-draws` (default `10000`), `--seed` (default `20261229`).
   - Fails closed (`INTEGRITY_HOLD`) if any supplied upstream summary has verdict `INTEGRITY_HOLD` or `CENSORED_HOLD`.
   - Implements the exact Master Plan 2025–2050 equations across 3 transparent EU/EEA/IEA grid-decarbonization pathways (`STEPS_baseline`, `APS_announced`, `NZE_rapid_decarb`) and 3 EV adoption pathways (`low_ev`, `central_ev`, `rapid_ev`), using documented Eurostat/EEA/IEA/EDGAR parameter tables with explicit source citations and uncertainty intervals:
     $$\Delta C_t^{\mathrm{tailpipe}} = 10^{-12} \sum_{c,r} V_{crt} a_{crt} (1 - f_{ct}) \Delta e_{crt}^{\mathrm{ICE}},$$
     $$\Delta W_t^{\mathrm{grid}} = 10^{-9} \sum_{c,r} V_{crt} a_{crt} f_{ct} \frac{\Delta w_{crt}^{\mathrm{BEV}}}{\eta_{ct}},$$
     $$\Delta C_t^{\mathrm{operational}} = \Delta C_t^{\mathrm{tailpipe}} + 10^{-3} \Delta W_t^{\mathrm{grid}} I_t.$$
   - Computes **Partial-Identification Exposure Bounds**: $\Delta C_t^{\min/\max} = \min/\max_{w \in \mathcal{W}_t} \sum_r w_r \Delta e_{rt}$ over the empirical multi-city arterial exposure simplex from `V8_0_MULTICITY_EXPOSURE.json` (Zurich, Berlin, Paris, NYC 5-boroughs — never inventing missing city data!).
   - Computes **Break-Even Vulnerable-Exposure Share** $\omega^* = b / (b + l)$ across 10,000 hierarchical bootstrap draws (for every evaluated controller family: focal adverse original, `pure_red_v8`, `grg_v8`, `grg_h_v8`, and certified deployment), reporting median + 95% CI + exact exceedance probability $\Pr(\omega_{\mathrm{obs}} > \omega^*)$ against the empirical multi-city exposure distributions!
   - Emits `STAGE4_SUSTAINABILITY_LEDGER.json`, `STAGE4_2025_2050_PATHWAYS.csv`, and `STAGE4_BREAKEVEN_OMEGA.csv` atomically.

2. **`verify-fastsim-drive-cycles`**:
   - Uses actual **NREL FASTSim** (`fastsim` Python package if installed; check actual `fastsim 3.x` API directly — do NOT guess legacy 2.x API!) on paired urban signalized approach drive cycles (untreated stop-and-go vs smooth gliding vs congested double-stop, for both ICE passenger vehicle and BEV passenger vehicle).
   - Cross-checks directional fuel/CO₂ and signed traction-vs-regen electrical energy changes against SUMO HBEFA4.2 (`hbefa42_exact_emissions_map.json` when supplied, or standalone HBEFA/cycle comparison), verifying sign concordance and quantifying quantitative spread transparently.
   - Emits `STAGE4_FASTSIM_VERIFICATION.json`.

3. **`build-source-data-and-figures`**:
   - Reads strictly from reconciled Stage 0B–4 JSON/CSV inputs (`--inputs-json` mapping ledger paths to files; ZERO hard-coded experimental numbers in plotting code!).
   - Enforces **anti-clipping / anti-omission invariants**:
     - Every plotted arm in Stage 1B (all 19 arms!) is present in Source Data & Fig. 4 — ZERO omitted arms!
     - Axis limits are computed strictly from full unclipped data ranges (with callout inset / broken axis ONLY if explicitly annotated with true min/max values, NEVER dropping outliers!).
   - Generates:
     - `Source_Data_Fig1.xlsx` .. `Source_Data_Fig6.xlsx` (`openpyxl`, structured multi-sheet Excel workbooks matching *Nature Sustainability* Source Data guidelines, one sheet per panel!).
     - Publication-grade **300-DPI PDF + PNG** Figures 1–6 (`Fig1_cross_scale_reversal.pdf/.png` .. `Fig6_network_certification_framework.pdf/.png`) using Okabe–Ito colorblind-safe palette, clean Nature sans-serif typography (`Arial`/`DejaVu Sans`, 7–8 pt panel text, bold lowercase panel letters `a, b, c...`, top/right spines removed, zero overlapping labels!).

4. **`audit-manuscript-claims`**:
   - Automated **Claim-to-Ledger Forensic Auditor** (closing V7 P0-6!):
     - Takes `--manuscript-md`, `--ledger-map-json` (mapping claim IDs to `(json_path, dotted_field_path, expected_scale, abs_tol, rel_tol, required_denominator_phrase)`), and `--out-json`.
     - Verifies:
       1. Every referenced claim ID appears in the manuscript with numeric value matching the actual reconciled ledger within tolerance.
       2. Zero `INTEGRITY_HOLD` or `CENSORED_HOLD` upstream ledgers referenced.
       3. Zero forbidden internal code/jargon tokens (`v8_`, `t503`, `run-shard`, `pytest`, `slurm_node`, `within_0_2_percent`, `cohort_conservation_ok`, etc.) in manuscript prose.
       4. Zero HBEFA4 `PM2.5` / `PM₂.₅` mislabeling when referencing SUMO `PMx_abs` (must be `PM10` / `PM₁₀`).
     - Returns exit code `0` (`AUDIT_PASS`) or non-zero (`AUDIT_FAIL` with exact line/claim report).

## Verification Requirements
1. Run `lean scripts/stage11_v8_route_d/lean4/FormalV8RouteDLaws.lean` and confirm **exit code 0, zero errors, zero `sorry`, zero warnings/axioms**!
2. Verify actual `fastsim` 3.x execution in `verify-fastsim-drive-cycles` test (if `fastsim` installed) and test full `compute-sustainability-ledger`, `build-source-data-and-figures` (verifying all 6 `.xlsx` Source Data workbooks + all 6 `.pdf`/`.png` figures render cleanly from synthetic fixture ledgers with zero clipped outliers & zero omitted arms!), and `audit-manuscript-claims` (testing both PASS and fail-closed rejection on wrong number, PM2.5 mislabeling, code jargon, and `INTEGRITY_HOLD` ledger!).
3. Strict Python 3.10 AST grammar check (`ast.parse(..., feature_version=(3, 10))`).
4. Run `pytest -q scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py` and confirm 100% PASS!
5. Reply concisely in English with exact line citations, Lean 4 verification result, FASTSim version/result, and pytest summary.
