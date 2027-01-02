# Neon Surgical Harness Contract — Close Tier-L P1-01 & P2-01 (`v8_8` convergence reconciliation + discriminating test)

## Strict File Whitelist (DO NOT EDIT ANY OTHER FILES)
1. `scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py`
2. `scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py`
3. `scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py`

## Exact Fixes Required (from `codex_readonly_audit_v87_v88.md`)
1. **P1-01 (`v8_8_stage4_sustainability_and_figures.py`, `metropolitan()`, lines ~1174–1206)**:
   - Reconcile `stage["status"]` with `stage.get("nonconverged")` bidirectionally:
     - If `status == "COMPLETE"`, require `not stage.get("nonconverged")` (reject `COMPLETE` with a nonempty `nonconverged` list).
     - If `status == "NONCONVERGED"`, require `bool(stage.get("nonconverged"))`.
   - Derive the expected focal convergence per seed from `stage.get("nonconverged", [])`:
     - Any failure entry with `entry["strategy"] == focal` and `str(entry["seed"]) == seed_str` (across `R` or `A`) implies expected `paired_loop_converged` is `False` for that focal seed; otherwise `True`.
     - Check each selected full-day row `r`: `require(flag(r["paired_loop_converged"]) is expected_converged, ...)`! (Preserve legitimate cases where `status == "NONCONVERGED"` because ONLY a non-focal strategy failed while focal converged!)
   - Check every selected trajectory CSV row `r` in `data["stage3a_series"]`: if `"paired_loop_converged"` is present and non-empty (`r.get("paired_loop_converged") not in (None, "")`), verify `flag(r["paired_loop_converged"]) is expected_converged` using `flag()` (reject swapped/contradictory trajectory CSV flags)!
2. **P2-01 (`tests/test_v8_7_stage3.py`)**:
   - Strengthen the scaled-baseline collapse regression test so cleared `F`, `one_way_open_loop` `F`, and the converged `R`/`A` partner have above-sham effects (`abs(delta_kg) > sham_limit_kg`), verifying that the affected seed suppresses `exceeds_sham_noise` to `False` across the paired triple while an unaffected positive-control seed retains `exceeds_sham_noise == True`.
3. **Tests for P1-01 (`tests/test_v8_8_stage4.py`)**:
   - Add unit tests confirming `metropolitan()` rejects:
     (a) `COMPLETE` with a nonempty `nonconverged` list,
     (b) `NONCONVERGED` where a focal `R` failure is listed in `nonconverged` yet full-day `paired_loop_converged=True`,
     (c) trajectory CSV `paired_loop_converged` flag contradicting full-day JSON flag,
     AND accepts the legitimate case where `status == "NONCONVERGED"` due solely to a non-focal strategy (`pure_red_v8`) while focal `glidepath_ead_v8` converged (`paired_loop_converged=True`).

## Verification Commands
Run and confirm 100% pass (and Python 3.10 AST compatibility):
```powershell
pytest scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py -q
```
Reply in English with exact summary and test count.
