# Neon Surgical Harness Prompt — Atomic Per-Pass Cache & Verified Recovery for Stage 3A `_macro_pass`

## 1. Objective & Operational Context
Stage 3A (`v8_7_stage3_matsim_and_bev.py`) multi-pass `two_way_closed_loop` arms take ~2.5 hours per 20-iteration 10% Open Berlin MATSim pass (~5–7 hours for 2–3 passes). On HPC nodes where concurrent JVMs trigger transient OOM (`errno=12`) or `RLIMIT_NPROC` (`errno=11`), Scheduleurm auto-requeues the task. Currently `run_cordon_arm` unconditionally deletes ALL `pass_*` directories whenever `arm.json` does not yet exist, destroying already-completed, valid `pass_1` and `pass_2` MATSim runs (5+ hours of compute) and forcing a restart from `pass_1`.

Implement strictly fail-closed, cryptographically verified per-pass caching and completed-pass recovery in `_macro_pass` / `run_cordon_arm` so completed passes are preserved and reused across requeues while incomplete, corrupted, or parameter-mismatched `pass_*` directories are safely wiped and rerun.

## 2. Allowed File Whitelist (STRICT — Do NOT touch any other file)
1. `scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py`
2. `scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py`

## 3. Exact Design Requirements
1. **Deterministic Pass Key (`_macro_pass_key`)**:
   - Compute a SHA-256 hex digest over a canonical JSON payload (`sort_keys=True`) containing:
     - `identity` (the full `run_cordon_arm` identity dict: `cordon_map_sha256`, `micro_cfg`, `iterations`, `hbefa_map`, `inputs`)
     - `behavior` (`args.behavior`)
     - `coupling_mode` (`args.coupling_mode`)
     - `metro_seed` (`seed` passed to `_macro_pass`)
     - `fc` (`repr(float(fc))` / exact float) and `fv` (`repr(float(fv))` / exact float)
     - `expected_nce` (the exact `expected` dict that would be written to `networkChangeEvents.xml`, or `{}` when `coupling_mode == DISABLED`)
   - Note: `expected_nce` can be computed identically whether running fresh or verifying an existing directory (e.g., via a small pure helper or computing `expected` against a temp path / pure helper without mutating an existing valid directory). Make sure `write_v8_network_change_events` is not broken and existing signatures/tests stay 100% compatible.
2. **Verified Cache Hit & Existing Completed-Directory Recovery in `_macro_pass`**:
   - Pass `identity` into `_macro_pass` (default `identity=None` so any existing direct unit-test callers of `_macro_pass` keep working cleanly without breaking backwards compatibility).
   - Inside `_macro_pass(args, offline, classes, links, accountant, directory, seed, fc, fv, *, identity=None)`:
     - Define `cache_path = directory / "macro_pass_cache.json"`.
     - **Path A — Atomic Cache Hit**: If `identity is not None` and `cache_path.is_file()`:
       - Read `cached = _read(cache_path)`.
       - Verify `cached.get("pass_key") == pass_key`, `cached.get("city", {}).get("nce_readback_ok") is True`, and `cached["city"]["service"]["iteration"] == iterations` and `cached["city"]["service"]["behavior_combination"] == combo` and `"n_link_hour_records" in cached["city"]["service"]`.
       - If ALL checks pass, return `cached["city"]` immediately without launching Java!
     - **Path B — Verified Recovery of Already-Completed `pass_N/simulation/` on Disk** (crucial for recovering passes completed before this patch):
       - If `identity is not None` and `(directory / "simulation").is_dir()`:
         - Attempt in a `try ... except Exception:` block to:
           1. Verify `expected` against `directory / "simulation" / "nce_readback_verification.json"` using `verify_nce_readback(...)`.
           2. Re-read `city = macro_totals(directory / "simulation", links, accountant)` and verify `metrics["iteration"] == iterations`, `metrics["behavior_combination"] == combo`, and `"n_link_hour_records" in metrics`.
           3. Also if `args.coupling_mode != DISABLED`, verify `(directory / "networkChangeEvents.xml").is_file()`.
         - If ALL checks succeed: construct `result = dict(city, nce_readback_ok=True)`, atomically write `cache_path` via `_write(cache_path, dict(pass_key=pass_key, city=result))`, and return `result` without re-running Java!
         - If ANY check fails (partial, crashed, mismatched NCE, missing final iteration, unreadable file, etc.): fall through to clean wipe & fresh run!
     - **Path C — Clean Wipe of Stale/Incomplete `directory` & Fresh Run**:
       - If `directory.exists()`, call `shutil.rmtree(directory)` cleanly before `directory.mkdir(parents=True, exist_ok=False)` (never leave partial files or raise `FileExistsError` on an incomplete pass directory).
       - Run Java MATSim, `verify_nce_readback`, `macro_totals`, and service assertions identically to before.
       - Construct `result = dict(city, nce_readback_ok=True)`.
       - If `identity is not None`, atomically persist `_write(cache_path, dict(pass_key=pass_key, city=result))`.
       - Return `result`.
3. **Preserve `arm.json` Idempotency & Clean Up Stale Trailing Passes in `run_cordon_arm`**:
   - Keep `if target.exists(): raise FileExistsError(...)` 100% unchanged!
   - Remove the unconditional upfront `for stale in target.parent.glob("pass_*"): shutil.rmtree(stale)` loop in `run_cordon_arm` (since `_macro_pass` now validates each `pass_{k+1}` individually and wipes it if stale/incomplete!).
   - After `couple(...)` returns `result`, optionally clean up any orphan `pass_{m}` directories with `m > len(result["trace"])` (e.g., if a previous partial run somehow had an orphan higher pass) BEFORE writing `arm.json`.
   - Keep ALL scientific/accounting/safety/convergence gates 100% untouched (`strict_convergence`, `verify_nce_readback`, `account_cordon`, `allow_scaled_no_eco_events`, `evaluate_stage3a`, `MicroCache`, etc.).

## 4. Anti-Drift Ban
- Do NOT modify any scientific thresholds, convergence rules, safety checks, accounting formulas, or Stage 3B / Stage 4 logic.
- Do NOT weaken or delete any existing tests in `test_v8_7_stage3.py`, `test_v8_7_matsim_and_bev.py`, or `test_v8_8_stage4.py`.
- Keep the diff tight, readable, and strictly scoped to the whitelist.

## 5. Required Verification Tests (Must Add & Pass)
Add focused unit tests in `scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py` covering:
1. **Cache hit reuse**: `_macro_pass` writes `macro_pass_cache.json` and a second call with identical `(identity, seed, fc, fv)` returns the cached `city` without invoking `subprocess.run`.
2. **Cache invalidation on parameter mismatch**: Changing `fc`/`fv`, `seed`, or `identity` invalidates the cache, wipes the stale `pass_1` directory, and re-runs `subprocess.run`.
3. **Recovery of pre-existing completed `pass_1/simulation` without `macro_pass_cache.json`**: When `pass_1/simulation` already has valid `nce_readback_verification.json` + valid MATSim outputs matching `expected` & `iterations`, `_macro_pass` recovers it without calling `subprocess.run` and writes `macro_pass_cache.json`.
4. **Incomplete/corrupted `pass_2` wiped & rerun while completed `pass_1` is reused** across a simulated requeue in `run_cordon_arm` (and completed `arm.json` still raises `FileExistsError`).

Run and report exact pass counts for:
```powershell
pytest scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py scripts/stage11_v8_route_d/tests/test_v8_7_matsim_and_bev.py scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py -q
```
Reply in **English** with exact modified line summary, test counts, and confirmation of zero unintended edits.
