Implemented all requested fixes in the two whitelisted files.

- **Figure 3:** Fixed probability limits to `[0, 1]`. Added the no-onset fallback with 32 observed carbon-reversal points and 22 verified high-penetration means in Source Data. Preserved the original onset panels when paired observations exist.
- **Figure 5:** Corrected EV pathway colors, grid line styles, legends and shading description. Preserved all nine uncertainty bands in both panels.
- **Figures 1–6:** Completed the requested legend, visibility and drawing-order improvements.

### Verification

| Check | Result |
|---|---|
| Pytest | **90 passed in 41.00s** |
| Python 3.10 AST compatibility | Passed |
| Real-manifest build | 18/18 files generated |
| RendererAgg at 100 and 300 dpi | Zero text overlaps |
| Clipped text and data ranges | Zero |
| UserWarnings | Zero |

Added the focused `test_figure3_no_observed_onset` regression and Figure 5 color/style assertions.

The empirical verification used a temporary directory. Existing published figures and source data remain untouched. Only the two authorized Python files were modified.

