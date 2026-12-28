# Fig. 6 Deployment-Boundary Panel Draft

## Intended Message

Discharge-protected eco-driving can preserve microscopic VSP and discharge benefits, but it is not a standalone city-scale guarantee. Fig. 6 should show the deployment boundary: how much induced-demand or route-side-effect control is needed before the city emissions proxy stops reversing.

## Panel Layout

- Fig. 6a: demand-guard sweep. X-axis is `demand_guard`; Y-axis is city emissions-proxy delta relative to the human baseline. Points are split by low, medium and high pressure.
- Fig. 6b: route-guard sweep. X-axis is `route_guard`; Y-axis is the same city emissions-proxy delta. The high-pressure `route_guard = 0.45` point should be labelled as near-zero but seed-unstable.
- Coarse grid points are shown as grey reference markers; refined three-seed points carry error bars and seed-stability markers.

## Boundary Annotations

| cell | label | route guard | demand guard | city delta pct | preserved seed share | note |
|---|---|---:|---:|---:|---:|---|
| d2_b7p0 | refined_mean_min_guard | 0.00 | 0.15 | -0.019705 | 0.666667 | mean boundary |
| d2_b7p0 | refined_majority_min_guard | 0.00 | 0.15 | -0.019705 | 0.666667 | mean and majority-seed boundary |
| d2_b7p0 | refined_all_seed_min_guard | 0.00 | 0.25 | -0.064144 | 1.000000 |  |
| d2_b7p0 | refined_nearest_break_even | 0.00 | 0.10 | 0.000609 | 0.333333 | near break-even but seed-unstable |
| d3_b5p0 | refined_mean_min_guard | 0.00 | 0.15 | -0.011142 | 0.666667 | mean boundary |
| d3_b5p0 | refined_majority_min_guard | 0.00 | 0.15 | -0.011142 | 0.666667 | mean and majority-seed boundary |
| d3_b5p0 | refined_all_seed_min_guard |  |  |  |  | no all-seed boundary in tested grid |
| d3_b5p0 | refined_nearest_break_even | 0.00 | 0.10 | 0.006357 | 0.333333 | near break-even but seed-unstable |
| d4_b3p5 | refined_mean_min_guard | 0.00 | 0.15 | -0.039755 | 1.000000 | mean boundary |
| d4_b3p5 | refined_majority_min_guard | 0.00 | 0.15 | -0.039755 | 1.000000 | mean and majority-seed boundary |
| d4_b3p5 | refined_all_seed_min_guard | 0.00 | 0.15 | -0.039755 | 1.000000 |  |
| d4_b3p5 | refined_nearest_break_even | 0.45 | 0.00 | -0.000904 | 0.333333 | near break-even but seed-unstable |

## Manuscript Caption Seed

> Deployment-boundary calibration for the TraCI discharge-protected strategy. The city-scale emissions proxy is plotted against induced-demand guards and route-side-effect guards under low, medium and high pressure. Negative values indicate that the microscopic benefit is preserved after MATSim behavioral feedback; positive values indicate benefit reversal. Marker style indicates seed stability. Mean and majority-seed boundaries occur at `demand_guard = 0.15` for low and medium pressure, while high pressure reaches an all-seed boundary at `demand_guard = 0.15`. The route-only high-pressure near-break-even point is seed-unstable and is therefore treated as a boundary marker rather than a robust policy threshold.

## Medium-Pressure Robustness Note

After the panel was generated, a targeted 10-seed robustness sweep was run for the medium-pressure cell at `demand_guard = 0.15, 0.20, 0.25, 0.30`. It confirms that `0.15` is a mean-plus-majority boundary (`8/10` seeds preserved, city delta `-0.020570`), but no all-seed threshold appears even at `0.30`. The figure caption should therefore describe the medium-pressure result as a probabilistic deployment boundary rather than a deterministic all-seed policy threshold.

## Generated Assets

- `fig6_deployment_boundary_panel.png`
- `fig6_deployment_boundary_panel.svg`
- `fig6_panel_demand_guard.csv`
- `fig6_panel_route_guard.csv`
- `fig6_boundary_annotations.csv`
