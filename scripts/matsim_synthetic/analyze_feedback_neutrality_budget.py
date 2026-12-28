"""Compute rebound budgets for feedback-neutrality boundary tests."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
ATTRIBUTION_DIR = PHASE3 / "traci_protected_behavior_attribution_v1"
OUTPUT_DIR = PHASE3 / "feedback_neutrality_boundary_v1"

SUMMARY_CSV = ATTRIBUTION_DIR / "traci_protected_behavior_attribution_summary.csv"
INCREMENTS_CSV = ATTRIBUTION_DIR / "traci_protected_behavior_attribution_increments.csv"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary-csv", default=str(SUMMARY_CSV.relative_to(ROOT)))
    parser.add_argument("--increments-csv", default=str(INCREMENTS_CSV.relative_to(ROOT)))
    parser.add_argument("--output-dir", default=str(OUTPUT_DIR.relative_to(ROOT)))
    args = parser.parse_args()

    summary_rows = read_csv(rooted_path(args.summary_csv))
    increment_rows = read_csv(rooted_path(args.increments_csv))
    output_dir = rooted_path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    budget_rows = build_budget_rows(summary_rows, increment_rows)
    boundary_rows = build_boundary_rows(budget_rows)
    write_csv(output_dir / "feedback_neutrality_rebound_budget.csv", budget_rows)
    write_csv(output_dir / "feedback_neutrality_boundary_cases.csv", boundary_rows)
    write_report(output_dir / "FEEDBACK_NEUTRALITY_REBOUND_BUDGET_REPORT.md", budget_rows)
    write_boundary_report(output_dir / "FEEDBACK_NEUTRALITY_BOUNDARY_CASES_REPORT.md", boundary_rows)
    write_design(output_dir / "FEEDBACK_NEUTRALITY_BOUNDARY_EXPERIMENT_DESIGN.md")
    print(f"Wrote feedback-neutrality boundary outputs to {output_dir}")


def build_budget_rows(summary_rows: list[dict[str, str]], increment_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    summary = {(row["sweep_cell_id"], row["behavior_variant"]): row for row in summary_rows}
    increments = {(row["sweep_cell_id"], row["component"]): row for row in increment_rows}
    cells = sorted({row["sweep_cell_id"] for row in summary_rows})

    rows: list[dict[str, str]] = []
    for cell in cells:
        b2 = summary[(cell, "B2")]
        b3 = summary[(cell, "B3")]
        route = increments[(cell, "route_only_component")]
        departure = increments[(cell, "departure_time_increment")]
        mode = increments[(cell, "mode_choice_increment")]

        total = as_float(b3["city_delta_tailpipe_proxy_pct"])
        route_component = as_float(route["delta_city_tailpipe_proxy_pct"])
        departure_component = as_float(departure["delta_city_tailpipe_proxy_pct"])
        mode_component = as_float(mode["delta_city_tailpipe_proxy_pct"])
        demand_neutral_residual = as_float(b2["city_delta_tailpipe_proxy_pct"])
        network_neutral_residual = departure_component + mode_component

        rows.append(
            {
                "sweep_cell_id": cell,
                "observed_b3_rebound_pct": fmt(total),
                "break_even_reduction_needed_pct": fmt(max(total, 0.0)),
                "route_only_component_pct": fmt(route_component),
                "departure_increment_pct": fmt(departure_component),
                "mode_choice_increment_pct": fmt(mode_component),
                "route_share_of_observed_rebound": fmt(component_share(route_component, total)),
                "departure_share_of_observed_rebound": fmt(component_share(departure_component, total)),
                "mode_share_of_observed_rebound": fmt(component_share(mode_component, total)),
                "demand_neutral_residual_pct": fmt(demand_neutral_residual),
                "network_neutral_accounting_residual_pct": fmt(network_neutral_residual),
                "demand_neutral_alone_breaks_even": str(demand_neutral_residual <= 0.0),
                "network_neutral_accounting_alone_breaks_even": str(network_neutral_residual <= 0.0),
                "b3_car_trip_share_delta": fmt(as_float(b3["city_delta_car_trip_share"])),
                "b3_car_distance_delta_km": fmt(as_float(b3["city_delta_car_distance_km_total"])),
                "interpretation": classify(route_component, departure_component, mode_component),
            }
        )
    return rows


def build_boundary_rows(budget_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for budget in budget_rows:
        cell = budget["sweep_cell_id"]
        total = as_float(budget["observed_b3_rebound_pct"])
        route = as_float(budget["route_only_component_pct"])
        departure = as_float(budget["departure_increment_pct"])
        mode = as_float(budget["mode_choice_increment_pct"])
        cases = [
            (
                "D0_discharge_only_observed",
                "Observed protected_traci_v1 B3 response",
                total,
                "none",
                "Current discharge-protected controller with full city behavior.",
            ),
            (
                "D1_network_neutral_only",
                "Offset route-only network redistribution",
                departure + mode,
                "route_only_component",
                "Accounting bound for deployment that avoids additional VKT, detours, or route-cost redistribution, while leaving demand feedback active.",
            ),
            (
                "D2_demand_neutral_only",
                "Offset mode-choice car-demand rebound",
                route + departure,
                "mode_choice_increment",
                "Accounting bound for deployment paired with demand management, while leaving network redistribution active.",
            ),
            (
                "D3_integrated_feedback_neutral",
                "Offset both route redistribution and mode-demand rebound",
                departure,
                "route_only_component+mode_choice_increment",
                "Integrated accounting boundary; only departure-time residual remains.",
            ),
        ]
        for index, (case_id, case_label, residual, removed_components, interpretation) in enumerate(cases):
            rows.append(
                {
                    "sweep_cell_id": cell,
                    "case_id": case_id,
                    "case_order": str(index),
                    "case_label": case_label,
                    "residual_city_delta_pct": fmt(residual),
                    "offset_required_to_break_even_pct": fmt(max(residual, 0.0)),
                    "offset_applied_pct": fmt(total - residual),
                    "residual_share_of_observed_rebound": fmt(component_share(residual, total)),
                    "removed_components": removed_components,
                    "boundary_classification": classify_boundary(residual),
                    "interpretation": interpretation,
                }
            )
    return rows


def classify(route_component: float, departure_component: float, mode_component: float) -> str:
    components = {
        "route": abs(route_component),
        "departure": abs(departure_component),
        "mode": abs(mode_component),
    }
    dominant = max(components, key=components.get)
    if dominant == "mode" and route_component > 0:
        return "mode_dominant_with_positive_route_residual"
    if dominant == "route":
        return "route_dominant"
    if dominant == "departure":
        return "departure_dominant"
    return "mode_dominant"


def classify_boundary(residual: float, tolerance: float = 0.0001) -> str:
    if residual > tolerance:
        return "still_reversed"
    if residual < -tolerance:
        return "benefit_preserved_under_boundary"
    return "near_break_even_boundary"


def write_report(path: Path, rows: list[dict[str, str]]) -> None:
    lines = [
        "# Feedback-Neutrality Rebound Budget Report",
        "",
        "## Scope",
        "",
        "This report converts the TraCI protected B1/B2/B3 behavior-attribution result into a rebound budget. "
        "It does not claim that a vehicle controller can directly constrain route choice or mode share. "
        "It asks what network-neutral or demand-neutral boundary conditions would be required for the microscopic benefit to break even at city scale.",
        "",
        "## Rebound budget",
        "",
        "| cell | observed B3 rebound pct | route component | departure component | mode component | mode share of rebound | demand-neutral residual | car-share delta | car-km delta |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            "| {sweep_cell_id} | {observed_b3_rebound_pct} | {route_only_component_pct} | "
            "{departure_increment_pct} | {mode_choice_increment_pct} | {mode_share_of_observed_rebound} | "
            "{demand_neutral_residual_pct} | {b3_car_trip_share_delta} | {b3_car_distance_delta_km} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- The break-even budget is the full observed B3 city emissions-proxy increase; any deployment design must offset this much rebound before it can be called city-scale beneficial.",
            "- Mode choice is the dominant amplification channel in all three cells, but route-only redistribution is still positive in all three cells.",
            "- A demand-neutral accounting bound that removes the B3-minus-B2 mode-choice increment still leaves the B2 residual positive in all three cells.",
            "- A network-neutral accounting bound that removes only the route-only component but leaves departure and mode feedback active also remains positive in all three cells.",
            "- Therefore the next experiment should compare D0-D3 boundary cases rather than present a stronger discharge controller as a guaranteed solution.",
            "",
            "## Decision use",
            "",
            "If a future `protected_v2` or deployment package remains `benefit_reversed` after these budgets are applied, the paper should state that vehicle-level eco-driving cannot guarantee city-scale emissions benefits without broader demand-management policy. "
            "If the rebound is attenuated or crosses break-even, the result should be reported as a conditional deployment boundary, not a universal fix.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_boundary_report(path: Path, rows: list[dict[str, str]]) -> None:
    lines = [
        "# Feedback-Neutrality Boundary Cases Report",
        "",
        "## Scope",
        "",
        "This report turns the rebound budget into four explicit accounting-boundary cases. "
        "These are not new MATSim equilibria yet; they are reproducible break-even tests derived from the completed B1/B2/B3 attribution. "
        "Their purpose is to define what a later runnable deployment package would have to beat.",
        "",
        "## Boundary cases",
        "",
        "| cell | case | residual city delta pct | offset required | residual share | classification |",
        "|---|---|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append(
            "| {sweep_cell_id} | {case_id} | {residual_city_delta_pct} | "
            "{offset_required_to_break_even_pct} | {residual_share_of_observed_rebound} | "
            "{boundary_classification} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## Reading the cases",
            "",
            "- `D0_discharge_only_observed` is the current full-behavior result after TraCI discharge protection.",
            "- `D1_network_neutral_only` subtracts the route-only component but leaves departure and mode feedback active.",
            "- `D2_demand_neutral_only` subtracts the mode-choice increment but leaves route and departure feedback active.",
            "- `D3_integrated_feedback_neutral` subtracts both route-only and mode-choice components; only the departure-time increment remains.",
            "",
            "## Main finding",
            "",
            "D1 and D2 remain `still_reversed` in all three cells. D3 reaches only a near-break-even accounting boundary, because the remaining departure-time increment is tiny rather than meaningfully negative. "
            "This means the data support a conditional deployment-boundary claim, not a universal claim that discharge-protected eco-driving by itself produces city-scale emissions benefits.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_design(path: Path) -> None:
    lines = [
        "# Feedback-Neutrality Boundary Experiment Design",
        "",
        "## Scientific purpose",
        "",
        "The next step is not to design a `protected_v2` controller that is assumed to succeed. "
        "The purpose is to test boundary conditions under which a discharge-protected microscopic benefit can survive city-scale MATSim behavioral feedback.",
        "",
        "## Boundary conditions",
        "",
        "| label | meaning | realistic interpretation | status |",
        "|---|---|---|---|",
        "| D0 discharge-only | Current `protected_traci_v1` result | Vehicle/controller layer protects bottleneck discharge | Completed; still `benefit_reversed` |",
        "| D1 network-neutral accounting bound | Remove or offset route-only redistribution | Deployment avoids increasing VKT, detours, or moving congestion to other links | Computed as boundary case |",
        "| D2 demand-neutral accounting bound | Remove or offset mode-choice car-demand rebound | Deployment is paired with pricing, parking, transit priority, fleet caps, or other demand management | Computed as boundary case |",
        "| D3 integrated feedback-neutral boundary | Apply both network-neutral and demand-neutral accounting assumptions | Tests whether both conditions are jointly necessary for break-even | Computed as boundary case; next step is a real deployment package |",
        "",
        "## Falsifiability",
        "",
        "The experiment is falsifiable in both directions. If D3 still reverses the benefit, the conclusion is that discharge-protected eco-driving is insufficient as a standalone climate strategy in this setup. "
        "If D3 attenuates or preserves the benefit, the conclusion is conditional: city-scale benefit requires deployment constraints, not just smoother vehicle trajectories.",
        "",
        "## Metrics",
        "",
        "- SUMO microscopic excess-VSP and high-VSP-share deltas.",
        "- Bottleneck peak outflow and time-windowed capacity factor.",
        "- MATSim city emissions proxy delta.",
        "- Car-trip share delta.",
        "- Car-km / VKT delta.",
        "- Route-only, departure-time, and mode-choice attribution increments.",
        "",
        "## Next executable step",
        "",
        "Translate the D3 accounting boundary into a concrete deployment package, such as a protected controller plus an explicit demand-management or cost-neutrality scenario. "
        "Do not claim success unless that package is evaluated against the same B3 full-behavior AMF interface.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def as_float(value: str) -> float:
    return float(value)


def component_share(component: float, total: float) -> float:
    if abs(total) < 1e-12:
        return 0.0
    return component / total


def fmt(value: float) -> str:
    return f"{value:.6f}"


if __name__ == "__main__":
    main()
