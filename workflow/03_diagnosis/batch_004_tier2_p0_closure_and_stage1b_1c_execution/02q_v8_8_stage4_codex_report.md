Implemented Stage 4 exclusively in the three whitelisted files. Frozen `v8_0`–`v8_7` remain unchanged.

| Verification | Result |
|---|---|
| [Lean 4.37.1 proofs](scripts/stage11_v8_route_d/lean4/FormalV8RouteDLaws.lean#L13) | Exit 0. All seven laws proved. Zero errors, warnings, `sorry`, or [axiom dependencies](scripts/stage11_v8_route_d/lean4/FormalV8RouteDLaws.lean#L159). |
| [Sustainability ledger](scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L598) | Nine pathways, 10,000 bootstrap draws, exposure bounds and signed electricity verified. |
| [FASTSim 3.1.0](scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L289) | Actual execution against SUMO HBEFA4.2. **10/10 directional comparisons agreed.** Maximum CO₂ spread was 10.724 g. |
| [Figures and Source Data](scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py#L295) | Six XLSX, six PDF and six 300-DPI PNG outputs verified. All 19 arms and 1,235 synthetic observations retained, including the extreme outlier. |
| [Manuscript auditor](scripts/stage11_v8_route_d/v8_8_stage4_sustainability_and_figures.py#L143) | PASS and fail-closed rejection cases verified. |
| [Python 3.10 AST and pytest](scripts/stage11_v8_route_d/tests/test_v8_8_stage4.py#L135) | **25 passed in 18.37 seconds.** |

**Scientific scope.** Figure and pathway verification used synthetic upstream fixtures. The actual Stage 0B exposure file was successfully read. Production estimates require reconciled downstream ledgers and matched vehicle-kilometre denominators. The implementation uses explicitly labelled scenario assumptions and never substitutes invented empirical activity.

