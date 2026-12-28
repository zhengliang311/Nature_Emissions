from __future__ import annotations

import argparse
import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
STAGE2A_ROOT = ROOT / "05_experiment_runs" / "phase3_real_road_hybrid_stage2a_micro_only_v1"

CAR_CO2_G_PER_KM = 180.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage2a-root", type=Path, default=STAGE2A_ROOT)
    args = parser.parse_args()

    stage2a_root = resolve(args.stage2a_root)
    panel_rows = read_csv(stage2a_root / "hybrid_stage2a_robustness_panel.csv")

    boundary_rows: list[dict[str, str]] = []
    for panel in panel_rows:
        city = load_city_proxy_for_strategy(stage2a_root, panel["strategy_key"])
        components = decompose_rebound(panel, city)
        boundary_rows.append(build_boundary_row(panel, components, scenario="stage2a_micro_only", outside_credit_g=0.0))
        boundary_rows.append(
            build_boundary_row(
                panel,
                components,
                scenario="stage2b_observed_outside_credit",
                outside_credit_g=fnum(panel["stage2b_observed_outside_credit_g"]),
            )
        )

    output_csv = stage2a_root / "hybrid_stage2c_route_demand_guard_boundary.csv"
    report_md = stage2a_root / "HYBRID_STAGE2C_ROUTE_DEMAND_GUARD_BOUNDARY_REPORT.md"
    write_csv(output_csv, boundary_rows)
    write_report(report_md, boundary_rows)
    print(f"wrote={output_csv}")
    print(f"wrote={report_md}")


def decompose_rebound(panel: dict[str, str], city: dict[str, str]) -> dict[str, float]:
    delta_car_trips = fnum(panel["delta_car_trip_count"])
    delta_car_distance_km = fnum(panel["delta_car_distance_km_total"])
    baseline_mean_car_distance_km = fnum(city["baseline_mean_car_distance_km"])

    induced_distance_km = max(0.0, delta_car_trips) * baseline_mean_car_distance_km
    positive_distance_km = max(0.0, delta_car_distance_km)
    route_residual_distance_km = max(0.0, positive_distance_km - induced_distance_km)

    induced_demand_g = induced_distance_km * CAR_CO2_G_PER_KM
    route_residual_g = route_residual_distance_km * CAR_CO2_G_PER_KM
    positive_distance_g = positive_distance_km * CAR_CO2_G_PER_KM
    stop_go_g = max(0.0, fnum(panel["delta_stop_go_proxy_g"]))

    return {
        "baseline_mean_car_distance_km": baseline_mean_car_distance_km,
        "positive_distance_g": positive_distance_g,
        "induced_demand_distance_g": induced_demand_g,
        "route_residual_distance_g": route_residual_g,
        "stop_go_g": stop_go_g,
        "all_positive_rebound_g": positive_distance_g + stop_go_g,
    }


def build_boundary_row(
    panel: dict[str, str],
    components: dict[str, float],
    scenario: str,
    outside_credit_g: float,
) -> dict[str, str]:
    stage2a_delta_g = fnum(panel["stage2a_city_delta_g"])
    stage2a_delta_pct = fnum(panel["stage2a_city_delta_pct"])
    baseline_tailpipe_g = stage2a_delta_g / (stage2a_delta_pct / 100.0)
    residual_delta_g = stage2a_delta_g - outside_credit_g
    residual_delta_pct = residual_delta_g / baseline_tailpipe_g * 100.0

    return {
        "strategy_key": panel["strategy_key"],
        "penetration_rate": panel["penetration_rate"],
        "scenario": scenario,
        "city_delta_pct_after_outside_credit": fmt(residual_delta_pct),
        "city_delta_g_after_outside_credit": fmt(residual_delta_g),
        "outside_credit_g": fmt(outside_credit_g),
        "direction_before_guard": direction(residual_delta_pct),
        "positive_distance_rebound_g": fmt(components["positive_distance_g"]),
        "induced_demand_distance_g": fmt(components["induced_demand_distance_g"]),
        "route_residual_distance_g": fmt(components["route_residual_distance_g"]),
        "stop_go_rebound_g": fmt(components["stop_go_g"]),
        "all_positive_rebound_g": fmt(components["all_positive_rebound_g"]),
        "distance_guard_required_fraction": fmt(required_guard_fraction(residual_delta_g, components["positive_distance_g"])),
        "demand_guard_required_fraction": fmt(
            required_guard_fraction(residual_delta_g, components["induced_demand_distance_g"])
        ),
        "route_residual_guard_required_fraction": fmt(
            required_guard_fraction(residual_delta_g, components["route_residual_distance_g"])
        ),
        "stop_go_guard_required_fraction": fmt(required_guard_fraction(residual_delta_g, components["stop_go_g"])),
        "all_positive_rebound_guard_required_fraction": fmt(
            required_guard_fraction(residual_delta_g, components["all_positive_rebound_g"])
        ),
        "guard_feasibility_reading": guard_reading(residual_delta_g, components),
    }


def required_guard_fraction(residual_delta_g: float, component_g: float) -> float:
    if residual_delta_g <= 0:
        return 0.0
    if component_g <= 0:
        return 999.0
    return residual_delta_g / component_g


def guard_reading(residual_delta_g: float, components: dict[str, float]) -> str:
    if residual_delta_g <= 0:
        return "already_preserved_before_guard"
    all_fraction = required_guard_fraction(residual_delta_g, components["all_positive_rebound_g"])
    distance_fraction = required_guard_fraction(residual_delta_g, components["positive_distance_g"])
    demand_fraction = required_guard_fraction(residual_delta_g, components["induced_demand_distance_g"])
    if all_fraction <= 1.0:
        if distance_fraction <= 1.0:
            return "distance_or_combined_guard_can_cross_boundary"
        if demand_fraction <= 1.0:
            return "demand_guard_can_cross_boundary"
        return "requires_combined_route_cost_and_stop_go_guard"
    return "guard_components_insufficient_without_more_outside_benefit_or_coverage"


def load_city_proxy_for_strategy(stage2a_root: Path, strategy_key: str) -> dict[str, str]:
    if strategy_key == "trip_wide_mild_eco_weaker_p025":
        path = stage2a_root / "open_berlin_b3_time_windowed_feedback_20it_city_proxy.csv"
    else:
        path = stage2a_root / f"open_berlin_b3_time_windowed_feedback_20it_{strategy_key}_city_proxy.csv"
    if not path.exists():
        raise FileNotFoundError(path)
    return read_csv(path)[0]


def direction(delta_pct: float) -> str:
    return "benefit_preserved" if delta_pct < 0 else "benefit_reversed"


def write_report(path: Path, rows: list[dict[str, str]]) -> None:
    lines = [
        "# Hybrid Stage 2C Route/Cost and Demand Guard Boundary",
        "",
        "Status: diagnostic complete.",
        "",
        "## Purpose",
        "",
        "This diagnostic translates the Stage 2A/2B results into guard requirements. It does not rerun MATSim and it is not a policy simulation. It asks how much of the positive rebound components would have to be removed for a full-penetration cell to cross the preserved-benefit boundary.",
        "",
        "The decomposition uses three accounting components:",
        "",
        "```text",
        "positive car-km distance rebound",
        "  = max(0, Delta car-km) * 180 g/km",
        "",
        "induced-demand distance proxy",
        "  = max(0, Delta car trips) * baseline mean car distance * 180 g/km",
        "",
        "route-residual distance proxy",
        "  = positive car-km distance rebound - induced-demand distance proxy",
        "```",
        "",
        "Stop-go rebound is taken from the existing city proxy. Guard fractions greater than 1 mean that the component alone cannot offset the residual city rebound.",
        "",
        "## Boundary Table",
        "",
        "| strategy | scenario | city delta % | distance guard | demand guard | route residual guard | stop-go guard | combined positive guard | reading |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append(
            "| `{strategy_key}` | {scenario} | {city_delta_pct_after_outside_credit} | "
            "{distance_guard_required_fraction} | {demand_guard_required_fraction} | "
            "{route_residual_guard_required_fraction} | {stop_go_guard_required_fraction} | "
            "{all_positive_rebound_guard_required_fraction} | {guard_feasibility_reading} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- Low-penetration `weaker_p025` is already preserved, so guard fractions are zero in both Stage 2A and observed Stage 2B accounting.",
            "- `balanced_p100` is mainly an induced-car-demand plus small route-distance case. Without outside benefit, even the positive distance component alone is slightly insufficient; with adverse observed outside evidence, the required guard becomes infeasible without stronger outside benefit or broader coverage.",
            "- `weaker_p100` is mainly a route-distance and stop-go rebound case. Without outside benefit, it would require nearly complete combined control of positive distance and stop-go rebound. With observed outside-intensity credit, it is already accounting-preserved, but behavior-coupled deployment still needs route/cost side-effect checks.",
            "",
            "## Next Step",
            "",
            "Use this diagnostic to design a small behavior-coupled guard experiment. The scientific target is not to force a positive result; it is to quantify whether realistic demand-management or route-cost-neutral deployment constraints can reduce the relevant rebound channels enough to preserve the measured micro/outside benefits.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        raise ValueError(f"No rows to write: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def resolve(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path


def fnum(value: str | float | int) -> float:
    if isinstance(value, (float, int)):
        return float(value)
    if value == "":
        return 0.0
    return float(value)


def fmt(value: float) -> str:
    return f"{value:.6f}"


if __name__ == "__main__":
    main()
