from __future__ import annotations

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TW_ROOT = ROOT / "05_experiment_runs" / "phase3_real_road_b123_time_windowed_feedback_v1"
MICRO_DELTA = (
    ROOT
    / "05_experiment_runs"
    / "phase3_real_road_micro_emissions_calibration_v1"
    / "real_road_micro_emissions_delta_vs_human.csv"
)
ROBUSTNESS = TW_ROOT / "open_berlin_time_windowed_b3_20it_robustness.csv"
OUT_CSV = TW_ROOT / "open_berlin_b3_20it_signal_sufficiency_boundary.csv"
OUT_MD = TW_ROOT / "OPEN_BERLIN_B3_20IT_SIGNAL_SUFFICIENCY_BOUNDARY_REPORT.md"


def main() -> None:
    micro_by_strategy = {row["strategy_key"]: row for row in read_csv(MICRO_DELTA)}
    rows = []
    for robust in read_csv(ROBUSTNESS):
        strategy = robust["strategy_key"]
        micro = micro_by_strategy[strategy]
        city_rebound_g = fnum_from_robust_delta(robust)
        micro_region_delta_g = fnum(micro["micro_region_delta_CO2_g_vs_human"])
        route_slice_delta_g = fnum(micro["route_slice_delta_CO2_g_vs_human"])
        rows.append(
            build_row(
                robust=robust,
                micro=micro,
                city_rebound_g=city_rebound_g,
                micro_delta_g=micro_region_delta_g,
                scope="micro_region",
            )
        )
        rows.append(
            build_row(
                robust=robust,
                micro=micro,
                city_rebound_g=city_rebound_g,
                micro_delta_g=route_slice_delta_g,
                scope="route_slice",
            )
        )

    write_csv(OUT_CSV, rows)
    write_report(OUT_MD, rows)
    print(f"wrote={OUT_CSV}")
    print(f"wrote={OUT_MD}")


def build_row(
    robust: dict[str, str],
    micro: dict[str, str],
    city_rebound_g: float,
    micro_delta_g: float,
    scope: str,
) -> dict[str, str]:
    benefit_g = max(0.0, -micro_delta_g)
    hybrid_delta_g = city_rebound_g + micro_delta_g
    equivalent_count = city_rebound_g / benefit_g if benefit_g > 0 else float("inf")
    rebound_guard = 1.0 - benefit_g / city_rebound_g if city_rebound_g > 0 and benefit_g > 0 else float("nan")
    return {
        "strategy_key": robust["strategy_key"],
        "amf_role": robust["amf_role"],
        "scope": scope,
        "direct_micro_delta_CO2_g": fmt(micro_delta_g),
        "direct_micro_benefit_CO2_g": fmt(benefit_g),
        "matsim_city_proxy_rebound_g": fmt(city_rebound_g),
        "single_bottleneck_hybrid_delta_g_proxy": fmt(hybrid_delta_g),
        "preserved_if_single_bottleneck": str(hybrid_delta_g < 0).lower(),
        "equivalent_independent_bottlenecks_to_break_even": fmt(equivalent_count, 3),
        "current_single_bottleneck_fraction_of_break_even": fmt(1.0 / equivalent_count if equivalent_count > 0 else 0.0, 6),
        "required_rebound_reduction_fraction_for_break_even": fmt(rebound_guard, 6),
        "micro_route_slice_delta_CO2_pct": robust["micro_route_slice_delta_CO2_pct"],
        "city_tailpipe_proxy_delta_pct": robust["city_tailpipe_proxy_delta_pct"],
        "real_road_amf_pct_proxy": robust["real_road_amf_pct_proxy"],
        "delta_car_trip_count": robust["delta_car_trip_count"],
        "delta_car_distance_pct": robust["delta_car_distance_pct"],
        "cross_scale_direction": robust["cross_scale_direction"],
        "interpretation": interpret(scope, equivalent_count, rebound_guard, robust),
    }


def fnum_from_robust_delta(row: dict[str, str]) -> float:
    city_path = TW_ROOT / row["source"]
    city_row = next(iter(read_csv(city_path)))
    return fnum(city_row["delta_tailpipe_proxy_g"])


def interpret(scope: str, equivalent_count: float, rebound_guard: float, robust: dict[str, str]) -> str:
    if equivalent_count == float("inf"):
        return "no_direct_micro_benefit_in_this_scope"
    if scope == "micro_region":
        basis = "micro-region replacement"
    else:
        basis = "route-slice upper-bound benefit"
    if fnum(robust["delta_car_trip_count"]) <= 0:
        mechanism = "route-distance/network-cost rebound dominates over net car-trip induction"
    else:
        mechanism = "mixed induced-car and route-distance/network-cost rebound"
    return (
        f"{basis}: single-bottleneck signal is below break-even; "
        f"needs about {equivalent_count:.1f} equivalent independent signals or "
        f"{rebound_guard:.1%} rebound reduction; {mechanism}"
    )


def write_report(path: Path, rows: list[dict[str, str]]) -> None:
    micro_rows = [row for row in rows if row["scope"] == "micro_region"]
    route_rows = [row for row in rows if row["scope"] == "route_slice"]
    lines = [
        "# Open Berlin B3 20it Signal-Sufficiency Boundary",
        "",
        "Status: diagnostic complete.",
        "",
        "## Purpose",
        "",
        "This diagnostic asks whether the single canonical bottleneck signal is large enough to produce a city-scale preserved benefit. It treats the Open Berlin B3 20it city proxy increase as the outside-network rebound term and compares it with the direct SUMO micro benefit.",
        "",
        "The intended accounting identity is:",
        "",
        "```text",
        "Delta E_city = Delta E_SUMO_micro_region + Delta E_MATSim_outside_micro_region",
        "```",
        "",
        "A preserved benefit requires:",
        "",
        "```text",
        "Delta E_SUMO_micro_region + Delta E_MATSim_outside_micro_region < 0",
        "```",
        "",
        "Current caveat: this is a proxy break-even diagnostic, not the final replacement-style hybrid emissions inventory. `Delta E_MATSim_outside_micro_region` is approximated by the paired MATSim B3 city tailpipe-proxy change. The final accounting step should mask the micro-region from the MATSim emissions table and replace it with SUMO direct emissions.",
        "",
        "## Micro-Region Replacement Diagnostic",
        "",
        "| strategy | micro benefit g | city rebound g | single-bottleneck delta g | equivalent bottlenecks | rebound reduction needed | mechanism |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in micro_rows:
        lines.append(table_row(row))
    lines.extend(
        [
            "",
            "## Route-Slice Upper-Bound Diagnostic",
            "",
            "The route-slice scope is less conservative because it credits CO2 changes over the whole selected route slice, not only the micro-region. It is useful as an upper-bound sensitivity check.",
            "",
            "| strategy | route-slice benefit g | city rebound g | single-slice delta g | equivalent slices | rebound reduction needed | mechanism |",
            "|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    for row in route_rows:
        lines.append(table_row(row))
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "All three strict-pass strategies remain above break-even at the single-bottleneck scale. The direct SUMO benefit is real but too small relative to the city proxy rebound. Under the micro-region replacement scope, the current single bottleneck supplies only a small fraction of the break-even signal.",
            "",
            "This adds a second mechanism to the paper. The first mechanism is behavioral rebound: route, departure-time or mode choice can change the sign of an intervention. The second is exposure or signal sufficiency: even when the microscopic sign is beneficial, a single local benefit may be too small to overcome outside-network changes.",
            "",
            "Manuscript-safe conclusion:",
            "",
            "> A city-scale preserved benefit requires both a negative microscopic emission signal and sufficient exposure. In the Open Berlin single-bottleneck bridge, the micro benefit is directionally correct but not large enough to offset the outside-network rebound. Preserved benefit therefore becomes a boundary problem over bottleneck coverage, penetration, micro-effect size, route/cost side effects and demand-management constraints.",
            "",
            "## Next Step",
            "",
            "Convert this diagnostic into a boundary experiment design: vary bottleneck coverage, penetration/effect scaling, route-cost side-effect guards and demand-management guards, then identify the combinations that cross the preserved-benefit boundary. The final version should use replacement-style hybrid emissions accounting rather than the proxy city rebound used here.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def table_row(row: dict[str, str]) -> str:
    return (
        f"| `{row['strategy_key']}` | {row['direct_micro_benefit_CO2_g']} | "
        f"{row['matsim_city_proxy_rebound_g']} | {row['single_bottleneck_hybrid_delta_g_proxy']} | "
        f"{row['equivalent_independent_bottlenecks_to_break_even']} | "
        f"{pct(row['required_rebound_reduction_fraction_for_break_even'])} | "
        f"{mechanism_label(row)} |"
    )


def mechanism_label(row: dict[str, str]) -> str:
    return "route/cost" if fnum(row["delta_car_trip_count"]) <= 0 else "mixed demand + route/cost"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        raise SystemExit("No rows to write.")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def fnum(value: str) -> float:
    return float(value) if value not in ("", "inf", "nan") else 0.0


def fmt(value: float, digits: int = 6) -> str:
    if value == float("inf"):
        return "inf"
    return f"{value:.{digits}f}"


def pct(value: str) -> str:
    return f"{fnum(value) * 100:.1f}%"


if __name__ == "__main__":
    main()
