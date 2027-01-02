# Neon Surgical Harness Prompt — Stage 3A Transparent Safety Reporting for Scaled-Demand (`alpha != 1.0`) Paired `no_eco` Transfer References (`v8_7`)

## Context & Observed Live HPC Failure
In live Stage 3A Berlin-Mitte cordon runs (`stage3a_berlin_mitte_cordon_i20`, 23,000-vehicle real OSM Berlin-Mitte network):
- At baseline demand `alpha == 1.0`, ALL `no_eco` runs across all 3 seeds (`1001, 1002, 1003`) have `0` collisions, `0` teleports, and `100%` clearance (`cleared = True`).
- However, during `pass_2` of two-way closed-loop `R/two_way_closed_loop/{grg_v8,grg_h_v8}/1002`, MATSim adapted cordon demand to `alpha = 0.9910` and `alpha = 0.9874`. On the rescaled 17,650-vehicle OSM Berlin-Mitte schedule (`seed 1002`), SUMO's untreated Krauss `no_eco` transfer reference experienced 1 deterministic scored-window collision/teleport (`collisions_total=1, teleports_total=1`, `0.0056%` of vehicles) while passing 100% of `ACCOUNTING_V2`, `tripinfo_conservation`, `cohort_conservation_ok`, `warmup=0`, and `cleared=True`.
- Because `audit_v8_run`, `_live_bins`, and `couple()` unconditionally crash on `cfg["strategy"] == "no_eco" and any(events.values())` even when `alpha != 1.0`, `t50710` and `t50711` deterministically fail with `INTEGRITY_HOLD: Unsafe no_eco baseline {'collisions_total': 1, 'teleports_total': 1}`!

## Exact Scope & File Whitelist
ONLY edit:
1. `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`
2. `scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py`

DO NOT edit any other file. ALL existing tests in `test_v8_7_matsim_and_bev.py`, `test_v8_7_stage3.py`, and `test_v8_8_stage4.py` MUST pass 100% unchanged!

## Exact Requirements
1. **Preserve STRICT zero-collision enforcement for ALL Stage 3B `no_eco` runs AND ALL Stage 3A `alpha == 1.0` `no_eco` runs (including the `no_eco` arm, `SHAM` arm, and `pass_1` baseline)**:
   - Add an optional keyword parameter `allow_scaled_no_eco_events: bool = False` to `audit_v8_run(run, cfg, *, allow_scaled_no_eco_events=False)` and `_live_bins(cfg, *, allow_scaled_no_eco_events=False)`.
   - When `allow_scaled_no_eco_events` is `False` (the default — used by Stage 3B, direct `_live_bins(cfg)` calls, and Stage 3A whenever `round(alpha, 4) == 1.0`):
     - KEEP `if cfg["strategy"] == "no_eco" and any(events.values()): raise ValueError(...)` strictly intact!
   - When `run_micro(cfg, mask, alpha)` is called with `cfg["strategy"] == "no_eco"` AND `round(alpha, 4) != 1.0`:
     - Pass `allow_scaled_no_eco_events=True` to `_live_bins(...)` (which forwards it to `audit_v8_run(...)`).
     - ALL hard integrity checks (`ACCOUNTING_V2`, `0.2%` reconciliation, `tripinfo_conservation`, `cohort_conservation_ok`, `warmup_collisions_total == 0`, `warmup_teleports_total == 0`, `base_cleared == True`, time-series & bus CO2 reconciliation) REMAIN 100% fail-closed!
2. **Transparently record `base_safety_events` in `couple()` and `evaluate_stage3a()` (100% backward-compatible with all existing `micro/*.json` and `arms/.../arm.json`)**:
   - In `couple()`:
     - Only raise `ValueError("Unsafe Stage 3A no_eco cordon run")` if `round(alpha, 4) == 1.0` and `any(_micro_safety_events(base).values())` (or if `strategy == "no_eco"` or `mode == SHAM`, which always use `alpha == 1.0`).
     - For `round(alpha, 4) != 1.0` on a treatment arm's closed-loop pass, record `base_safety_events=_micro_safety_events(base)` and `base_safety_ok=not any(base_events.values())` in each trace point (when `sim is not None`).
     - Note: `MicroCache` cache-hit check MUST remain backward-compatible with all existing cached `micro/*.json`.
   - In `_stage3a_tables()` (`evaluate_stage3a`):
     - Keep `_arm_safety_events(item)` strictly rejecting ANY collision/teleport on `strategy == "no_eco"` arms!
     - Keep backward compatibility for existing `arm.json` files without `base_safety_events` in `trace` (defaulting `base_safety_events` totals to `{collisions_total: 0, teleports_total: 0}` when absent).
     - Record `base_safety_events` (summed across passes) and `base_safety_ok` in each `summary["service"]` row, and include `base_safety_ok` in top-level `summary["safety_ok"]` (`all(row["sumo_safety_ok"] and row["base_safety_ok"] for row in summary["service"])`) and add `summary["scaled_base_safety_events_by_arm"]` so every single scaled-demand Krauss event is transparently surfaced in the summary ledger!
3. **Regression Tests**:
   - Add focused tests in `scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py` verifying:
     (a) `run_micro` with `strategy="no_eco"` at `alpha=1.0` STILL raises `ValueError("Unsafe no_eco baseline ...")` on collision;
     (b) `run_micro` with `strategy="no_eco"` at `alpha=0.991` succeeds when `ACCOUNTING_V2` & `warmup=0` pass, records `safety_ok=False` and `safety_events`, while warmup collision or `ACCOUNTING_V2` failure STILL raises `ValueError`;
     (c) `couple()` and `evaluate-stage3a` with a scaled-demand `pass_2` `no_eco` collision on a treatment arm succeed with `status="COMPLETE"`, transparently record `base_safety_events`, `base_safety_ok=False`, `safety_ok=False`, and `scaled_base_safety_events_by_arm`, while `no_eco` arm at `alpha=1.0` STILL fails closed with `INTEGRITY_HOLD`.
   - Run full `pytest scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py` and verify 100% PASS and Python 3.10 AST syntax validity.

## Output
Reply in English with exact changed lines, test results, and confirmation that zero unrelated files were modified.
