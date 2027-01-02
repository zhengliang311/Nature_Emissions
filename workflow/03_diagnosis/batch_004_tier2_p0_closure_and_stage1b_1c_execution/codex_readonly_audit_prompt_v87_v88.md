Perform an independent read-only Tier-L forensic audit of the uncommitted git diff in:
- scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py
- scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py
- scripts/stage11_v8_route_d/tests/test_v8_7_stage3.py
- scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py

Inspect `git diff` and the surrounding functions carefully. Check specifically for:
1. Any weakening of unscaled (`alpha == 1.0`, `no_eco`, `SHAM`, `pass_1`) untreated clearance or safety/reconciliation integrity holds.
2. Any edge case where `base_cleared=False` on a non-final pass, or `scaled_base_collapsed` vs `cordon_collapsed` double-counting / under-counting, could misreport collapse or safety status.
3. Any subtle bug in `qualified` / `exceeds_sham_noise` / `paired_loop_converged` (specifically check whether adding `converged is not False` to `qualified` affects `F` or `one_way_open_loop` rows in an unintended way, OR whether nonconverged arms could ever falsely mark `exceeds_sham_noise=True`).
4. Any edge case in `v8_8.metropolitan()`, `metropolitan_panel()`, `cross_scale()`, or `climate()` — e.g., empty `macro` list, missing `sham_limit_kg`, string `"False"` vs bool `False`, clipped axis ranges, or inconsistent `COMPLETE` vs `NONCONVERGED` states.
5. Python 3.10 syntax compatibility and test coverage gaps.

Reply strictly in English. List findings classified as P0 (must fix before HPC sync / production eval), P1 (recommended), or P2 (minor/info), or state explicitly `P0 = 0 (PASS)` if no P0 defects exist. Do NOT edit any files.
