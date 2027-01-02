# Neon Surgical Harness — Transparent Safety Failure Reporting in `v8_7` (`evaluate-stage3b`) and `v8_8` (`compute-sustainability-ledger`)

## Context & Observed Scientific Fact
All 960/960 Stage 3B runs (`berlin_mitte_c06`, `berlin_mitte_c01`, `munich_c06`, `munich_c07` × 5 strategies × 3 seeds × 16 conditions) completed with **100% `ACCOUNTING_V2` pass (`within_0_2_percent_v2 = True`, `cohort_conservation_ok = True`, `0` errors)**:
- `no_eco` (192 runs): `0` collisions, `0` teleports
- `grg_v8` (192 runs): `0` collisions, `0` teleports
- `grg_h_v8` (192 runs): `0` collisions, `0` teleports
- `pure_red_v8` (192 runs): `4` runs with `collisions_total=1, teleports_total=1` (all under compliance/latency/noise stress)
- `glidepath_ead_v8` (192 runs): `16` runs with `collisions_total=1, teleports_total=1` (11 under compliance/latency/noise stress + 5 across the 5 BEV profiles of `munich_c07` seed `1001`)

Currently, `v8_7._audit_service()` raises `ValueError("Invalid or unsafe system collisions_total=1")` on ANY run with `collisions_total > 0` or `teleports_total > 0`, which causes `evaluate-stage3b` to emit `status="INTEGRITY_HOLD"` and empty CSV tables — hiding a **real scientific safety failure of `glidepath_ead_v8` and `pure_red_v8`** behind an accounting error!

## Exact Required Changes (Minimal & Surgical)
1. **`scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`**:
   - Keep `INTEGRITY_HOLD` strict for:
     - any negative or non-int `collisions_total`/`teleports_total`/`warmup_collisions_total`/`warmup_teleports_total`
     - any `warmup_collisions_total != 0` or `warmup_teleports_total != 0`
     - any untreated baseline (`strategy == "no_eco"`) with `collisions_total != 0` or `teleports_total != 0`
     - any accounting (`within_0_2_percent_v2`), tripinfo conservation, cohort conservation, or identity/fingerprint failure!
   - For a **treatment run (`strategy != "no_eco"`)** that passes all accounting/conservation/identity checks AND has zero warmup safety events, if `collisions_total > 0` or `teleports_total > 0` (in either `fixed_window` or `complete_clearance`):
     - Do **NOT** raise `ValueError`!
     - Set `row["safety_ok"] = False` (otherwise `True`).
     - In dominance checks (`dominates_no_eco` and `dominates_selected_baselines`), require `row["safety_ok"] is True` (so any unsafe treatment run strictly fails dominance!).
     - In `STAGE3B_FLEET_AND_COMPLIANCE_SUMMARY.json`:
       - Set top-level `safety_ok = all(r["safety_ok"] for r in rows.values())` (so `False` when any treatment collided — NEVER pretend `safety_ok=True`!)
       - Record `safety_events_by_arm = {arm: {"n_unsafe_runs": ..., "collisions_total": ..., "teleports_total": ...}}` and per-condition `n_unsafe_pairs`!
       - Keep `status = "CENSORED_HOLD" if ambiguous else "PASS"` so full accounting-verified tables (`STAGE3B_ELECTRIFICATION_TABLE.csv` & `STAGE3B_COMPLIANCE_TABLE.csv`) are emitted cleanly!
2. **`scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py`**:
   - In `compute()` (around line 808) and `paired_effects()` (around line 506):
     - Require `fleet.get("status", fleet.get("verdict")) == "PASS"` and `not fleet.get("ambiguous_pairs")`, and require every `no_eco` baseline row to have `flag(base["safety_ok"]) is True`!
     - Do **NOT** reject an accounting-reconciled Stage 3B electrification panel merely because a treatment arm (like `glidepath_ead_v8`) had a genuine collision (`safety_ok = False`) — instead, still validate `row["bev_share"] == shares[profile]`, propagate `safety_events_by_arm` / `electrification_unsafe_runs_by_arm` explicitly into `STAGE4_SUSTAINABILITY_LEDGER.json`, and preserve `safety_ok` faithfully in downstream audit/figure data!
     - Keep all existing `test_v8_8_stage4.py` guards intact (verify if any test specifically asserts rejecting `safety_ok=False` on `no_eco` vs treatment; update tests cleanly and add new tests proving treatment `safety_ok=False` fails dominance in `v8_7` AND is faithfully recorded in `v8_8` while `no_eco` `safety_ok=False` still fails closed with `INTEGRITY_HOLD`!).

## File Whitelist
ONLY edit:
- `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`
- `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py`
- `scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py`
- `scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py`

## Verification
1. Run `pytest -q scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py` (100% PASS).
2. Verify Python 3.10 AST compatibility on both modified scripts.
3. Return a concise English summary of the exact diff and test counts.
