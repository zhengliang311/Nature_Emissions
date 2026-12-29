# Independent Read-Only Forensic Audit — `v8_7_stage3_matsim_and_bev.py` & `CoupledV8CordonScenario.java`

You are an independent **read-only** forensic auditor (`gpt-6.3-astra @ ultra`). Do NOT modify any files or run any simulations.

Audit these newly built Stage 3A/3B files against `workflow/03_diagnosis/batch_004_tier2_p0_closure_and_stage1b_1c_execution/neon_astra_harness_v8_7_stage3.md` and `02_execution_plan/PAPER1_V8_NS_MASTER_PLAN_AND_SLURM_PIPELINE_20261228.md`:
1. `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`
2. `scripts/stage11_v8_route_d/java/CoupledV8CordonScenario.java`
3. `scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py`

## Check Strictly (Line-by-Line + In-Memory Adversarial Probes)
1. **Exact `07:00–08:00` Window & Absolute Restoration**: Does `write_v8_network_change_events` and `CoupledV8CordonScenario.java` apply exact `type="absolute"` capacity & freespeed at `07:00:00` and exact `100%` restoration at `08:00:00`? Can `verify_nce_readback` be fooled by partial links, wrong timestamps, or `scaleFactor` drift? Check MATSim `flowCapacity` units (veh/h vs veh/s in XML vs `Link.getFlowCapacityPerSec`)!
2. **Two-Way Undamped Convergence**: Does `strict_convergence` genuinely require 2 consecutive passes with undamped link-group demand / TT / capacity residual `< 2%` and aggregate demand residual `< 1%`? Can damped updates, NaNs, or `k < 3` fake convergence?
3. **Zero-Double-Counting Substitution & Additive Decomposition**: Verify `E_coupled = E_macro_all - E_macro_cordon(07:00-08:00) + E_micro_cordon` has zero double-counting or omitted cordon/outside bins (including `00:00–36:00` post-midnight clearance and 15-min bins `28..31` = `07:00–08:00`) and exact additive $\Delta E_A = \Delta E_I + (\Delta E_F-\Delta E_I) + (\Delta E_R-\Delta E_F) + (\Delta E_A-\Delta E_R)$. Check demand scaling in `scaled_schedule` (does it preserve vehicle types, routes, buses, stops, and exact departure window `[begin, end)` without corrupting Berlin flows?).
4. **Sham-Noise Envelope & Ablations**: Verify `tvn_id1_sham` runs identically through `timeVariantNetwork=true` with `fc=1, fv=1`, that `exceeds_sham_noise` cannot pass with missing/single sham seeds, and that `one_way_ablation` and `feedback_disabled_ablation` are cleanly isolated.
5. **Stage 3B Electrification & Compliance Evaluator**: Verify signed net/gross/regen EV kWh accounting, `ACCOUNTING_V2` + cohort conservation + paired demand equality + fail-closed `INTEGRITY_HOLD` on missing/corrupt runs.
6. **Python 3.10 Compatibility & Frozen-File Integrity**: Verify zero edits to `v8_0`–`v8_6` and strict Python 3.10 grammar/stdlib compatibility.

Classify every genuine issue cleanly as **P0** (scientific/mathematical/integrity blocker), **P1** (important edge case/guard), or **P2** (minor hygiene). Reply concisely in English with exact line citations.
