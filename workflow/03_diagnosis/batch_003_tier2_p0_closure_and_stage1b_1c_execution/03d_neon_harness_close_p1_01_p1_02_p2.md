# Neon Surgical Harness Prompt — Close Tier-L Audit Findings `P1-01`, `P1-02`, and `P2`

## 1. Exact Scope from `03c_codex_readonly_audit_c9bcab0.md` (`P0 = 0`, `P1 = 2`, `P2 = 1`)
Fix all three findings cleanly without breaking any existing test or altering `catchment_sha256` or legacy Stage 2A `_shadow_service`:

### Fix 1 — `P1-01`: Interior Receiving-Approach Lateral Transfer Duplication (`v8_5_stage2_phase_diagram.py`)
- When an interior lane `v` is in `upstream & receiving` (e.g., Berlin-Mitte `-33231769#1_0`), upstream shadow discharge from `u` enters `v`, while vehicles changing lanes laterally from `v` to adjacent external approach lane `v'` (`-33231769#1_1`, not in `receiving`) are already counted once in `arrivals[v'] * phi_u[v']`.
- In `_shadow_steps(..., conserved=True)`:
  - When routing corridor discharge `discharge * share` or `other_inflow[v]` into an interior lane `v in upstream` (i.e. `v in upstream & receiving`), scale by `phi_u.get(v, 1.0)` (leaving `v not in upstream` scaled by `psi_v.get(v, 1.0)` as before!).
  - Verify on the exact one-vehicle counterexample (`u` -> interior `v` with `phi_u[v] = 0`, lateral transfer into adjacent `v'` with `phi_u[v'] = 1`): combined shadow stock is **1 vehicle** (NOT 2!), and `v` emits zero fictitious downstream discharge!
  - Verify legacy `conserved=False` (`_shadow_service`) remains 100% unchanged!
- Add a connected two-approach interior-lane-change regression test in `scripts/stage11_v8_route_d/tests/test_v8_5_phase.py`.

### Fix 2 — `P1-02`: Enforce Feature-Basis Match Between `fit-dev-model` and `freeze-predictions` (`v8_6_stage2c_prospective.py`)
- Define explicit feature basis constants: `"cycle90_conserved"` (when observations carry `Pi_2_cycle90` and `Pi_3_cycle90`) vs `"legacy_instantaneous"` (for synthetic fixtures lacking cycle-90 fields).
- In `fit_dev_model`:
  - Verify ALL 13 Berlin corridors share ONE consistent feature basis (raise `ValueError` on mixed bases!).
  - Record `"feature_basis": basis` in `STAGE2C_DEV_MODEL.json` (included in `model_sha256`!).
- In `freeze_predictions`:
  - Read `expected_basis = model.get("feature_basis", "legacy_instantaneous")`.
  - Verify every supported prospective baseline observation matches `expected_basis` (raise `ValueError("Feature basis mismatch between dev model and prospective baselines")` if a legacy model is passed with `cycle90_conserved` observations or vice versa!).
- Update the Bologna regression test in `scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py` so it fits a matching `cycle90_conserved` dev model AND add a negative test proving that passing a legacy dev model with `cycle90_conserved` baselines raises `ValueError`!

### Fix 3 — `P2`: Eliminate Duplicate `test_v8_7_matsim_and_bev.py` Basename
- Move the live bus regression test from `tests/stage11_v8_route_d/test_v8_7_matsim_and_bev.py` into `scripts/stage11_v8_route_d/tests/test_v8_7_live_bus_bins.py` and delete `tests/stage11_v8_route_d/test_v8_7_matsim_and_bev.py` (and remove empty `tests/stage11_v8_route_d/` if empty).

## 2. File Whitelist
ONLY modify/move:
1. `scripts/stage11_v8_route_d/v8_5_stage2_phase_diagram.py`
2. `scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py`
3. `scripts/stage11_v8_route_d/tests/test_v8_5_phase.py`
4. `scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py`
5. `scripts/stage11_v8_route_d/tests/test_v8_7_live_bus_bins.py` (and delete `tests/stage11_v8_route_d/test_v8_7_matsim_and_bev.py`)

## 3. Verification
Run plain default `pytest` (WITHOUT `--import-mode=importlib`!):
```bash
pytest scripts/stage11_v8_route_d/tests/test_v8_5_phase.py scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py scripts/stage11_v8_route_d/tests/test_v8_7_live_bus_bins.py
```
Report exact modified lines and pass counts in English.
