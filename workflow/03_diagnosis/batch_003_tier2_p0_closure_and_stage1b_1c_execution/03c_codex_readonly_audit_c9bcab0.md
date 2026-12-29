# Tier-L forensic audit — `5954341` and `c9bcab0`

**Verdict — FIX_REQUIRED**

**P0 = 0 · P1 = 2 · P2 = 1**

Audited the exact `c4d7fef..c9bcab0` diff, including all four modified source modules, three test files, and their relevant callers. Both material findings concern Stage 2C.

## P1 — Material findings

### P1-01. Interior lane changes can still duplicate vehicles in the shadow

**Evidence:** [v8_5:418–435](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_5_stage2_phase_diagram.py#L418), [v8_5:930–954](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_5_stage2_phase_diagram.py#L930).

The new conservation factors correctly handle external approach entries. An interior receiving lane, however, receives upstream shadow discharge without applying `phi_u`. A vehicle changing laterally into an adjacent lane that is classified as an external approach can consequently enter the shadow twice.

I reproduced this with the actual Berlin-Mitte lane topology.

- `188866874#1_0` feeds `-33231769#1_0`.
- Vehicles turning left must transfer to `-33231769#1_1` before entering `4686099#1_1`.
- The local route archive contains **509** such route sequences, including **21** scheduled peak-hour departures.

The in-memory one-vehicle counterexample produced:

| Quantity | Result |
|---|---:|
| `phi` on the original interior lane | 0 |
| `phi` on the adjacent lane | 1 |
| Combined shadow stock at second 17 | **2 vehicles** |
| Actual vehicle count in the fixture | **1 vehicle** |

The duplicate subsequently produces fictitious downstream discharge. Baseline anchoring removes the absolute error at zero response, but the perturbation remains contaminated because the error changes with the response factor.

The relevant topology is present in [berlin.net.xml:1004648–1004649](E:/papers/Nature_Emissions/04_simulation_assets/sumo/berlin_mitte_best/berlin.net.xml#L1004648) and [line 1056005](E:/papers/Nature_Emissions/04_simulation_assets/sumo/berlin_mitte_best/berlin.net.xml#L1056005).

**Required correction:** Account for interior lateral transfers exactly once and add a connected, two-approach regression covering this movement.

### P1-02. Legacy Berlin models can silently consume incompatible new features

**Evidence:** [v8_6:333–339](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py#L333), [377–397](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py#L377), [501–530](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py#L501), [619–653](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_6_stage2c_prospective.py#L619).

The feature definitions changed while their recorded names remained identical.

| Feature | Legacy fitting | New prediction |
|---|---|---|
| Demand | Raw E2 arrivals | Conserved arrivals |
| Storage | Instantaneous shadow peaks | Anchored 90-second means |
| Scalar comparator | Raw saturation | Conserved saturation |

I reproduced acceptance of a model fitted using the `c4d7fef` implementation by the `c9bcab0` prediction function. Both the legacy and updated models passed validation and achieved 100% synthetic prediction coverage despite materially different predictions.

The new Bologna regression itself exercises this mismatch through its legacy [development fixture](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py#L110) and [new cycle-based observations](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/tests/test_v8_6_prospective.py#L918).

**Required correction:** Require consistent feature definitions across fitting and prediction. Recompute Berlin development features and refit using the retained baseline measurements before freezing prospective predictions.

## P2 — Test collection defect

The new [live bus regression](E:/papers/Nature_Emissions/tests/stage11_v8_route_d/test_v8_7_matsim_and_bev.py#L1) duplicates the existing test module's basename in a separate directory.

- Default combined pytest collection reproduced an import mismatch, exit **2**.
- `--import-mode=importlib` collected all **80** bus-suite tests, exit **0**.

Use a unique test-module name or consolidate the regression into the existing suite.

## Confirmed correct

| Audit item | Assessment |
|---|---|
| All three live bus CO₂ posting paths | **PASS** — [v8_2:1555](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1555), [1640](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1640), [1846](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_2_catchment_observer_and_runner.py#L1846) |
| `bin_15m` freshness | **PASS** — original movement clock is restored before deferred postings. No stale-bin path found. |
| Cordon boundary splitting | **PASS** — prorated lane durations, single core/ring inclusion, single subtraction. |
| System bus reconciliation | **PASS** — both windows checked within `1e-6 kg`, with finite and non-negative residual checks. [v8_7:502–548](E:/papers/Nature_Emissions/scripts/stage11_v8_route_d/v8_7_stage3_matsim_and_bev.py#L502) |
| `catchment_sha256` preservation | **PASS** — identical for fixed controlled edges. Additional programs merge after physical identity verification. |
| Bologna static eligibility | **PASS** — both newly added actuated programs and actuated program-ID overrides were rejected by candidate selection. |
| Stage 2C treatment leakage | **PASS** — no Munich/Bologna treatment outcome enters `_shadow`. Mixed baseline roots are rejected before shadow computation. Arm responses originate from qualification data. |
| `phi_u`, `psi_v`, `out_scale_v` | **PASS** for finite non-negative input counts and matched single-lane flows. All three factors remain within `[0,1]`. P1-01 concerns their application. |
| Zero-response anchoring | **PASS** — exact recovery of both observed cycle-mean storage peaks. |
| Legacy Stage 2A preservation | **PASS** — all 288 differential synthetic cases reproduced the original triples exactly. Cycle-90 service totals also matched exactly. |

The single-lane identity requires an important distinction. A balanced one-vehicle fixture returned identical service of `45`, but instantaneous storage peaks of `(1, 1)` and cycle-mean peaks of `(1/60, 1/36)`. This difference is mathematically intentional.

## Verification boundary

Strictly read-only. No files modified, simulations launched, server jobs submitted, or held-out treatment results accessed. Targeted in-memory probes included the bus accounting paths, TLS eligibility, conservation factors, legacy differential comparisons, and model compatibility. The bus probe matched analytical expectations within `1e-15 kg`.

The full native SUMO suites and actual Munich/Bologna prediction coverage were not independently rerun. The two P1 findings establish reachable implementation defects. Their realized city-level numerical impact remains unmeasured.

**Final verdict — FIX_REQUIRED. Resolve both P1 findings before freezing Stage 2C predictions. P0 = 0.**

