# Neon Surgical Harness Prompt — Fix Stage 2C Untreated-Baseline Bugs (Bologna `utopia` TLS & Multi-Lane `cyc90` Perturbation Shadow)

## 1. Exact Pre-Treatment Untreated-Baseline Forensic Root Causes (ZERO Treatment Exposure)
Inspecting ONLY untreated `no_eco` baselines in Berlin-13 (dev), Munich-24 (blind), and Bologna-12 (blind) before running any Munich/Bologna treatment exposed two verified code bugs in `v8_5_stage2_phase_diagram.py` and `v8_6_stage2c_prospective.py`:

### Bug 1 — Bologna `pred_cov = 0/12` (`KeyError: 'utopia'`)
- In Bologna (`joined/run.sumocfg`), `<additional-files>` includes `joined_tls.add.xml`, which defines all 13 municipal static signal programs (`programID="utopia"`, `type="static"`).
- `v8_2.build_frozen_catchment(net_xml, controlled_edges)` only parses `<tlLogic>` inside `net.xml`, so `net["tls_programs"][tid]` lacks `"utopia"`.
- In `v8_5._observations` (line 466), `program = programs["0" if phase["program"] == "loops" else phase["program"]]` raises `KeyError: 'utopia'`, causing `v8_6.freeze_predictions` to mark all `12/12` Bologna catchments `supported=False`.

### Bug 2 — Multi-Lane Real-City Shadow Storage Blowup (`Pi_3 = 39.7` on `munich_c02`, `Pi_2 = 35.1` on `berlin_sat_c01`) & `K=1` 1-Second Single-Car Discretization
- On multi-lane real networks (Berlin-13 & Munich-24), untreated `no_eco` runs exhibit three compounding artifacts in the single-lane `_shadow_service`:
  1. **Lateral lane-change flux**: On multi-lane approaches (e.g. `munich_c02` `134171421#0_1`: `nVehEntered=441, nVehLeft=441, qx_from=323`), vehicles enter a lane and change lanes before crossing the stop line. Raw E2 `nVehEntered` feeds 118 phantom vehicles into `stock[u]` and `stock[v]` AND double-counts them in `A_observed`.
  2. **Non-stationary hourly turn splits + 1-second phase-drift Lindley ratchet**: Subtracting exogenous real-clock 1-second `downstream_service[v]` with `max(0., stock[v] - n)` against shadow-clock discharge with constant hourly `turns[u][v]` creates a one-sided ratchet (`munich_c15`: balanced `inflow=101, outflow=102, obs_Pi3=1.50` -> `shadow_Pi3=7.88`; `berlin_mitte_c05` benign corridor -> `OLD_sh Pi_3=12.9`).
  3. **1-second passing-car discretization on short `K=1` stubs**: A single car crossing a `10 m` connector (`K = floor(10/7.5) = 1`) at free flow gives 1-second `maxVehicleNumber / K = 1.00`, causing 2%-volume empty corridors (`munich_c06` `Pi_1=0.03`, `munich_c09` `Pi_1=0.02`, `munich_c24` `Pi_1=0.02`) to fail `R_upper95 < 1.0`. Meanwhile, 90-second cycle-mean storage (`stocks[cycle][lane] / (CYCLE * K)`, already computed identically by `v8_5._persistent`) cleanly separates benign Berlin-Mitte (`0.26–0.41`) from critical adverse corridors (`berlin_mitte_c01 = 1.00`, `berlin_sat_c02 = 0.98`, `berlin_sat_c03 = 1.17`) and benign Munich (`0.14–0.68`) from critical/saturated Munich (`munich_c07 = 1.03`, `c21 = 0.99`, `c16/c18 = 0.89`, `c02 = 0.86`).

## 2. Surgical Scope & File Whitelist
ONLY edit:
1. `scripts/stage11_v8_route_d/v8_5_stage2_phase_diagram.py`
2. `scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py`
3. `scripts/stage11_v8_route_d/tests/test_v8_5_phase.py`
4. `scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py`

ZERO other files may be modified. NEVER alter `catchment_sha256` or `v8_2.build_frozen_catchment`.

## 3. Exact Required Implementation

### Part A — Additional-File `<tlLogic>` Loading (Without Altering `catchment_sha256`)
1. Add a clean helper (in `v8_5` or `v8_6`, usable by both) `load_additional_tls_programs(sumocfg_path: Path, tls_ids: set[str]) -> dict[str, dict[str, dict]]`:
   - Parse `<additional-files>` from `sumocfg_path` (comma/whitespace separated, resolved relative to `sumocfg_path.parent`, skipping non-existent optional paths safely only if needed — raise on malformed XML).
   - For each additional XML file (supporting `.gz` and plain `.xml`), find every `<tlLogic>` with `id in tls_ids` and parse it using `runner._program(logic)`.
   - Return `{tid: {programID: parsed_program}}`.
2. In `v8_6._network(meta, site)`:
   - Call `net = runner.build_frozen_catchment(meta["net_xml"], site["controlled_edges"])` and check `net["catchment_sha256"] == site["catchment_sha256"]` FIRST (so `catchment_sha256` is 100% unchanged!).
   - If `meta.get("sumocfg")` exists on disk, merge `load_additional_tls_programs(Path(meta["sumocfg"]), net["controlled_tls_ids"])` into `net["tls_programs"]` (without overwriting existing keys unless matching `programID`, or adding new `programID`s such as `"utopia"`!).
   - Also check `v8_6.select_catchments`: merge additional `<tlLogic>` when checking `tls_types` if `args.sumocfg` has `<additional-files>` (preserving Bologna static validation: all Bologna `utopia` plans have `type="static"`).
   - Also in `v8_5._read_runs` (`axis == "berlin"`): merge additional `<tlLogic>` from `cfg["sumocfg"]` after building `berlin_net` so Stage 2B Berlin-Mitte also sees any additional-file TLS plans.

### Part B — Conserved Non-Lateral Demand & Baseline-Anchored `cyc90` Perturbation Shadow for Multi-Lane Real Corridors
1. **Preserve 100% of existing `v8_5` Stage 2A contracts and tests**:
   - Keep `v8_5._shadow_service(ref, factor)` and `obs["Pi_2"]`, `obs["Pi_3"]`, `obs["A_observed"]` completely backward-compatible so every existing test in `test_v8_5_phase.py` passes untouched!
2. **In `v8_5._observations(folder, net, run, baseline=False)`**:
   - You ALREADY parse 1-second E2 `storage.xml.gz` (`nVehEntered`, `nVehLeft`, `meanVehicleNumber`) and compute `storage[lane]` (the list of 90-second cycle-mean storage fractions `stocks[t][lane] / (CYCLE * net["lane_storage_slots"][lane])` for every full `CYCLE` in `[start, end]`, falling back to the window mean `(sum meanVehicleNumber * dt) / ((end - start) * K)` if `end - start < CYCLE`!).
   - Add these exact additional fields to the returned `obs` dict (leaving all existing fields intact!):
     - `Pi_2_cycle90`: `max(max(storage[u]) for u in incoming)` (using the full-cycle 90s mean storage fractions, or window-mean if `end - start < CYCLE`).
     - `Pi_3_cycle90`: `max(max(storage[v]) for v in receiving)`.
     - For `baseline=True`:
       - Compute per-approach non-lateral conservation factor `phi_u` from `Q_x` and E2 `entered`/`left`:
         - `qx_from[u] = sum(cnt for mid, cnt in window["Q_x"].items() if mid.split("|")[0] == u)`
         - `tot_ent[u]`, `tot_lft[u]` from E2 over `[start, end]`.
         - `phi_u[u] = max(0.0, (tot_ent[u] - max(0, tot_lft[u] - qx_from[u])) / tot_ent[u])` if `tot_ent[u] > 0` else `1.0`.
         - Note: on single-lane chains or congested zero-lane-change lanes (`tot_lft[u] <= qx_from[u]`), `phi_u[u] == 1.0` identically!
       - Store `A_conserved = float(sum(tot_ent[u] * phi_u[u] for u in incoming))` in `obs` (equals `A_observed` identically on 1-lane chains!).
       - Store `phi_u` (and per-receiving-lane `psi_v`, `out_scale_v` balancing modeled corridor+cross inflow vs E2 `tot_ent[v]` on `v not in incoming`) inside `obs["shadow"]`.
3. **Add a clean zero-ratchet 90-second cycle-mean shadow helper in `v8_5` (e.g., `_shadow_service_cycle90(ref, factor)`)**:
   - Uses the EXACT same `_loop_occupancy` and `_shadow_phases` ring logic as `_shadow_service(ref, factor)` to compute `service_total` (exact same `S_logic` and `Pi_4`!).
   - Scales approach inflows by `phi_u[u]` and receiving inflows/outflows by `psi_v[v]` / `out_scale_v[v]` (defaulting to `1.0` if absent).
   - Tracks receiving lane `stock[v]` (`v not in upstream`) WITHOUT the destructive `max(0., stock - n)` ratchet during time integration (clamping only at readout `max(0., stock[v])`), and aggregates `stock[lane]` over `CYCLE = 90` s bins (or full window if `< 90` s) to return `(service_total, pi2_sh90, pi3_sh90)`.
4. **In `v8_6._shadow(ref, response)`**:
   - Check if `ref` carries real-corridor cycle-90 baseline measurements (`"Pi_2_cycle90" in ref and "Pi_3_cycle90" in ref`):
     - If **NO** (synthetic unit-test fixtures like `reference(x)` in `test_v8_6_prospective.py`): keep existing `_shadow_service(ref, factor)` path 100% unchanged!
     - If **YES** (all real Berlin/Munich/Bologna runs produced by `_observations`):
       - `factor = 1.0 + response`
       - `a_used = ref.get("A_conserved", ref["A_observed"])`
       - Run `(svc_1, p2_sh1, p3_sh1) = phase._shadow_service_cycle90(ref, 1.0)` and `(svc_f, p2_shf, p3_shf) = phase._shadow_service_cycle90(ref, factor)` (note: if `factor == 1.0`, `svc_f == svc_1`, `p2_shf == p2_sh1`, `p3_shf == p3_sh1`).
       - Anchor storage perturbations strictly to the untreated baseline's observed 90s cycle-mean peaks:
         - `pi2 = max(0.0, ref["Pi_2_cycle90"] + (p2_shf - p2_sh1))`
         - `pi3 = max(0.0, ref["Pi_3_cycle90"] + (p3_shf - p3_sh1))`
       - Compute `groups = phase.observables(a_used, sh, min(sh, max(0.01 * sh, svc_f)), pi2, pi3, "actuated" if ref["actuated"] else "static", factor)`.
       - Preserve `R = max(Pi_1, Pi_2, Pi_3, Pi_4)` exactly as before!
   - Also in `v8_6.fit_dev_model` & `freeze_predictions`: for scalar baseline `Pi_1_0`, use `r.get("A_conserved", r["A_observed"]) / r["S_H"]` so the scalar saturation comparator uses the exact same conserved non-lateral signalized demand as `Pi_1` (apples-to-apples fairness!).

### Part C — Regression Tests
Add focused tests in `test_v8_5_phase.py` and `test_v8_6_prospective.py`:
1. Additional-file `<tlLogic programID="utopia" type="static">` loaded via `sumocfg` `<additional-files>` works in `v8_6._network` + `_observations` + `freeze_predictions` WITHOUT altering `catchment_sha256` and yields `supported=True, Pi_4=0.0`.
2. Multi-lane lateral lane-change conservation (`ent=441, lft=441, qx_from=323`) sets `A_conserved = 323` and `phi_u = 323/441`, while single-lane zero-lane-change gives `phi_u = 1.0` identically.
3. Baseline-anchored `cyc90` perturbation shadow gives exact `Pi_2 == Pi_2_cycle90` and `Pi_3 == Pi_3_cycle90` at `response = 0.0` (zero phase-drift ratchet, zero turn-split blowup!), while positive `response > 0` under actuated gap-out strictly increases `Pi_2` and `Pi_4`!

## 4. Verification Commands
Run:
```bash
pytest scripts/stage11_v8_route_d/tests/test_v8_5_phase.py scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py
```
Report exact modified lines and test pass counts in English.
