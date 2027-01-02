**Tier-2 offline closure completed.** All four whitelisted files were updated. Archived results remain unchanged, and no new empirical simulations were launched.

### Implemented changes

- **P0-01 / P0-02** — Separated raw sham exceedance, eligibility and decisions. Added coupling-scope disclosure and 15-minute micro-cordon emissions and paired deltas.
- **P0-03 / P0-04** — Distinguished isolated and simultaneous deployments and added explicit native-verification receipts.
- **Stage 4** — Added paired climate contrasts, plug-in ω* and identification fractions.
- **Figures 1, 2, 5 and 6** — Implemented the requested plotting and Source Data upgrades.
- **Claim auditor** — Added quantitative units, fractions, statistical expressions and all six prohibited phrases.

### Verification

| Test file | Passed |
|---|---:|
| `test_v8_7_stage3.py` | 56 |
| `test_v8_7_matsim_and_bev.py` | 82 |
| `test_v8_8_stage4.py` | 127 |
| **Total** | **265** |

**0 failed, 0 skipped.** Three unrelated SWIG deprecation warnings remain.

- Python 3.10 AST compatibility passed.
- All 499 original assertions preserved.
- Synthetic and real-data RendererAgg checks at 100 and 300 DPI passed with **zero text overlaps, clipping or Matplotlib UserWarnings**.

### Reproduced Berlin-4 results

| Metric | Verified result |
|---|---:|
| GRG-H − GlidePath, APS central EV | −11.18 kt CO₂e |
| 95% paired bootstrap interval | [−21.58, −1.85] kt |
| Favorable pathways | 9/9 |
| GRG-H plug-in ω* | 10.66% |
| Conditional bootstrap median | 45.26% |
| Identification fraction | 37.29% |
| GlidePath excess after 08:00 | 95.00% |

**Evidence limitations.** The archived trajectory CSV predates the new fields, so upgraded real-data verification used exact matched differences reconstructed temporarily. Two Munich certified deployment shares are unavailable and appear as N/A. Native verification receipts accurately reflect the locally available evidence.

