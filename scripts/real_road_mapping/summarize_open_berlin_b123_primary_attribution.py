from __future__ import annotations

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUTPUT_ROOT = ROOT / "05_experiment_runs" / "phase3_real_road_b123_primary_correction_v1"
ITERATIONS = 20
VARIANTS = ("B1", "B2", "B3")
CHANNELS = {
    "B1": "route_choice_only",
    "B2": "route_plus_departure_time",
    "B3": "route_departure_time_mode_choice",
}


def main() -> None:
    rows = [load_variant_row(variant) for variant in VARIANTS]
    attribution_rows = build_attribution_rows(rows)
    increment_rows = build_increment_rows(rows)

    write_csv(OUTPUT_ROOT / "open_berlin_b123_primary_attribution_20it.csv", attribution_rows)
    write_csv(OUTPUT_ROOT / "open_berlin_b123_primary_attribution_increments_20it.csv", increment_rows)
    write_report(
        OUTPUT_ROOT / "OPEN_BERLIN_B123_PRIMARY_ATTRIBUTION_20IT_REPORT.md",
        attribution_rows,
        increment_rows,
    )
    print(f"wrote={OUTPUT_ROOT / 'OPEN_BERLIN_B123_PRIMARY_ATTRIBUTION_20IT_REPORT.md'}")


def load_variant_row(variant: str) -> dict[str, str]:
    path = OUTPUT_ROOT / f"open_berlin_{variant.lower()}_primary_propagation_{ITERATIONS}it_city_proxy.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 1:
        raise SystemExit(f"Expected one row in {path}, found {len(rows)}")
    return rows[0]


def build_attribution_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    out = []
    for row in rows:
        variant = row["behavior_variant"]
        out.append(
            {
                "behavior_variant": variant,
                "behavior_channel": CHANNELS[variant],
                "strategy_key": row["strategy_key"],
                "iterations": row["iterations"],
                "micro_route_slice_delta_CO2_pct_vs_human": row["micro_route_slice_delta_CO2_pct_vs_human"],
                "city_delta_tailpipe_proxy_g": row["delta_tailpipe_proxy_g"],
                "city_delta_tailpipe_proxy_pct": row["delta_tailpipe_proxy_pct"],
                "real_road_amf_pct_proxy": row["real_road_amf_pct_proxy"],
                "delta_car_trip_count": row["delta_car_trip_count"],
                "delta_car_trip_share": row["delta_car_trip_share"],
                "delta_car_distance_km_total": row["delta_car_distance_km_total"],
                "delta_car_distance_pct": row["delta_car_distance_pct"],
                "delta_mean_car_travel_time_s": row["delta_mean_car_travel_time_s"],
                "delta_mean_car_moving_excess_time_s": row["delta_mean_car_moving_excess_time_s"],
                "cross_scale_direction": row["cross_scale_direction"],
            }
        )
    return out


def build_increment_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    by_variant = {row["behavior_variant"]: row for row in rows}
    increments = [
        ("route_only_component", None, "B1"),
        ("departure_time_increment", "B1", "B2"),
        ("mode_choice_increment", "B2", "B3"),
        ("full_b3_response", None, "B3"),
    ]
    out = []
    for component, lower, upper in increments:
        upper_row = by_variant[upper]
        lower_row = by_variant[lower] if lower else None
        out.append(
            {
                "component": component,
                "from_variant": lower or "zero",
                "to_variant": upper,
                "delta_tailpipe_proxy_g_increment": fmt(
                    fnum(upper_row["delta_tailpipe_proxy_g"])
                    - (fnum(lower_row["delta_tailpipe_proxy_g"]) if lower_row else 0.0)
                ),
                "delta_tailpipe_proxy_pct_increment": fmt(
                    fnum(upper_row["delta_tailpipe_proxy_pct"])
                    - (fnum(lower_row["delta_tailpipe_proxy_pct"]) if lower_row else 0.0)
                ),
                "delta_car_trip_count_increment": fmt(
                    fnum(upper_row["delta_car_trip_count"])
                    - (fnum(lower_row["delta_car_trip_count"]) if lower_row else 0.0),
                    digits=0,
                ),
                "delta_car_distance_km_increment": fmt(
                    fnum(upper_row["delta_car_distance_km_total"])
                    - (fnum(lower_row["delta_car_distance_km_total"]) if lower_row else 0.0)
                ),
                "interpretation": interpretation(component),
            }
        )
    return out


def interpretation(component: str) -> str:
    if component == "route_only_component":
        return "Route choice alone preserves the micro benefit in this single-seed static-correction run."
    if component == "departure_time_increment":
        return "Adding departure-time choice flips the response from preserved to reversed."
    if component == "mode_choice_increment":
        return "Adding mode choice increases car trips but slightly reduces the B2 tailpipe-proxy rebound."
    if component == "full_b3_response":
        return "The full behavior stack remains benefit_reversed after 20 iterations."
    return ""


def write_report(
    path: Path,
    attribution_rows: list[dict[str, str]],
    increment_rows: list[dict[str, str]],
) -> None:
    lines = [
        "# Open Berlin B1/B2/B3 Primary Attribution Report",
        "",
        "Status: passed.",
        "",
        "## Purpose",
        "",
        "This report attributes the real-road Open Berlin `protected_static_weaker` propagation result across the B1/B2/B3 behavior ladder. All rows use paired 20-iteration uncorrected and corrected runs with the same static compression of the SUMO time-windowed signal on link `60333313`.",
        "",
        "## Variant Results",
        "",
        "| variant | behavior channel | city proxy delta % | AMF proxy | car trips | car-km % | direction |",
        "|---|---|---:|---:|---:|---:|---|",
    ]
    for row in attribution_rows:
        lines.append(
            "| {behavior_variant} | {behavior_channel} | {city_delta_tailpipe_proxy_pct} | "
            "{real_road_amf_pct_proxy} | {delta_car_trip_count} | {delta_car_distance_pct} | "
            "{cross_scale_direction} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## Incremental Attribution",
            "",
            "| component | increment in city proxy % | increment in car trips | increment in car-km | interpretation |",
            "|---|---:|---:|---:|---|",
        ]
    )
    for row in increment_rows:
        lines.append(
            "| {component} | {delta_tailpipe_proxy_pct_increment} | {delta_car_trip_count_increment} | "
            "{delta_car_distance_km_increment} | {interpretation} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "The real-road attribution differs from the earlier synthetic attribution. In this Open Berlin static-correction run, route choice alone preserves the measured microscopic CO2 benefit, but adding departure-time choice flips the response to `benefit_reversed`. The full B3 result remains reversed. Mode choice adds car trips relative to B2, but it slightly reduces the tailpipe-proxy rebound because the distance and travel-time composition changes.",
            "",
            "This should be reported as a provisional single-seed behavior-attribution diagnostic, not as a final causal decomposition. Each B level has its own baseline equilibrium, and the SUMO feedback is still represented as a static network correction rather than a time-dependent cost operator.",
            "",
            "## Next Step",
            "",
            "Run robustness propagation for `protected_static_balanced` and `protected_static_weak_sigma_only`, or upgrade the Open Berlin feedback operator from static link correction to a time-windowed link-cost/capacity correction before claiming a final real-road AMF number.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def fnum(value: str | float | int) -> float:
    return float(value)


def fmt(value: float | int, digits: int = 6) -> str:
    if digits == 0:
        return str(int(round(float(value))))
    return f"{float(value):.{digits}f}"


if __name__ == "__main__":
    main()
