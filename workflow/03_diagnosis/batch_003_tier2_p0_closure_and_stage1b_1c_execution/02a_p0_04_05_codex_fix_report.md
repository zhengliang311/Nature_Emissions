Implemented P0-04 and P0-05 within the four-file whitelist. **All 242 tests passed.**

### P0-04 — Stage 1C

- Added mechanism-specific eligibility, physical restoration verification, pre-intervention trajectory matching, cumulative-flow checks, paired bootstrap confidence intervals and IDM consistency.
- Added the matched sham, bringing the factorial design to 574 runs including IDM.
- Corrected phase-extension and reservoir-deletion labels.
- Added `build-stage1c-grg-patient-zero` with 10 focal cases and 9 distinct paired baselines.

| Adversarial case | Eligible | Rescue | Passed |
|---|---:|---:|---|
| MAX_OUT → MIN_OUT | 0 | Undefined | False |
| Confirmed gap-out, neutral sham | 3 | 60% | True |
| Confirmed gap-out, 40% sham | 3 | 60% | False |

### P0-05 — Stage 2A/2B

Implemented baseline-driven shadow signal execution, cumulative storage evolution, persistent spillback detection and both 80% boundary gates.

The adversarial regression produced:

| Prediction | p = 0 | p = 1, ε = 0.20 |
|---|---:|---:|
| Actuated Π₄ | 0.100 | 0.565 |
| Upstream Π₂ | 0.000 | 2.4375 |
| Receiving Π₃ | 0.250 | 0.000 |
| Static Π₄ | 0.000 | 0.000 |

Strict increase depends on crossing the gap threshold. A 2.4-second gap expands to 2.88 seconds. The regression includes a 2.5-second gap reaching exactly 3 seconds. Sparse live arrivals can instead extend green.

### Verification

Exact targeted pytest summary:

```text
====================== 9 passed, 39 deselected in 6.76s =======================
```

Full `pytest -v scripts/stage11_v8_route_d/tests`, exit code **0**:

```text
======================= 242 passed in 160.93s (0:02:40) =======================
```

`git diff --check` passed.

**Git status:** The only newly modified files were:

```text
 M scripts/stage11_v8_route_d/tests/test_v8_4_causal.py
 M scripts/stage11_v8_route_d/tests/test_v8_5_phase.py
 M scripts/stage11_v8_route_d/v8_4_stage1c_causal_factorial.py
 M scripts/stage11_v8_route_d/v8_5_stage2_phase_diagram.py
```

Nine unrelated Git status entries existed before implementation and remain unchanged. No V7 or `v8_0`–`v8_3` files were modified. No production sweep or server job was launched.

