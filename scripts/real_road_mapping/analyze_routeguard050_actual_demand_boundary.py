from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
DEFAULT_ROOT = REPO / "05_experiment_runs" / "phase3_remote_gpu1_stage2c_routeguard050_v1"
CITY_CSV = DEFAULT_ROOT / "open_berlin_b3_time_windowed_feedback_20it_trip_wide_mild_eco_weaker_p100_routeguard050_accounting_source_city_proxy.csv"
MASK_PROXY_CSV = DEFAULT_ROOT / "routeguard050_hybrid_mask_proxy_routeguard050_v1.csv"
ACCOUNTING_CSV = DEFAULT_ROOT / "routeguard050_hybrid_accounting_routeguard050_v1.csv"
ACTUAL_DEMAND_DELTA_CSV = (
    DEFAULT_ROOT
    / "actual_demand_sumo_replacement_routeguard050_v1"
    / "actual_demand_sumo_replacement_delta_v1.csv"
)


PRIORITY_SCOPES = (
    "full_corridor_micro_region",
    "core_crossing_micro_region",
    "full_corridor_route_fragment",
    "core_crossing_route_fragment",
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--city-csv", type=Path, default=CITY_CSV)
    parser.add_argument("--mask-proxy-csv", type=Path, default=MASK_PROXY_CSV)
    parser.add_argument("--accounting-csv", type=Path, default=ACCOUNTING_CSV)
    parser.add_argument("--actual-demand-delta-csv", type=Path, default=ACTUAL_DEMAND_DELTA_CSV)
    parser.add_argument("--output-suffix", default="routeguard050_v1")
    args = parser.parse_args()

    output_root = resolve(args.output_root)
    city = read_single(resolve(args.city_csv))
    accounting = read_single(resolve(args.accounting_csv))
    mask_rows = read_csv(resolve(args.mask_proxy_csv))
    actual_rows = read_csv(resolve(args.actual_demand_delta_csv))

    baseline_city_g = fnum(city["baseline_tailpipe_proxy_g"])
    city_proxy_delta_g = fnum(city["delta_tailpipe_proxy_g"])
    baseline_mask = next(row for row in mask_rows if row["run_label"] == "baseline")
    corrected_mask = next(row for row in mask_rows if row["run_label"] == "corrected")
    delta_matsim_mask_proxy_g = fnum(corrected_mask["tailpipe_proxy_g"]) - fnum(baseline_mask["tailpipe_proxy_g"])
    corrected_outside_proxy_g = fnum(accounting["corrected_outside_distance_proxy_g"])
    observed_outside_pct = fnum(accounting["outside_intensity_benefit_pct"])
    observed_outside_credit_g = corrected_outside_proxy_g * observed_outside_pct / 100.0

    boundary_rows: list[dict[str, str]] = []
    sweep_rows: list[dict[str, str]] = []
    for row in actual_rows:
        scope = row["scope"]
        if scope not in PRIORITY_SCOPES:
            continue
        actual_sumo_delta_g = fnum(row["total_delta_CO2_g"])
        hybrid_delta_no_outside_g = city_proxy_delta_g - delta_matsim_mask_proxy_g + actual_sumo_delta_g
        required_outside_pct = max(0.0, hybrid_delta_no_outside_g / corrected_outside_proxy_g * 100.0)
        hybrid_delta_observed_g = hybrid_delta_no_outside_g - observed_outside_credit_g

        boundary_rows.append(
            {
                "strategy_key": row["strategy_key"],
                "replacement_scope": scope,
                "baseline_city_tailpipe_proxy_g": fmt(baseline_city_g),
                "city_proxy_delta_g_before_replacement": fmt(city_proxy_delta_g),
                "city_proxy_delta_pct_before_replacement": fmt(city_proxy_delta_g / baseline_city_g * 100.0),
                "delta_matsim_mask_proxy_removed_g": fmt(delta_matsim_mask_proxy_g),
                "actual_demand_sumo_delta_added_g": fmt(actual_sumo_delta_g),
                "actual_demand_sumo_total_delta_pct_vs_baseline_human": row["total_delta_CO2_pct_vs_baseline_human"],
                "actual_demand_exposure_only_delta_pct": row["exposure_counterfactual_delta_CO2_pct_vs_baseline_human"],
                "actual_demand_strategy_intensity_delta_pct": row["strategy_intensity_delta_CO2_pct_vs_corrected_human"],
                "hybrid_delta_no_outside_credit_g": fmt(hybrid_delta_no_outside_g),
                "hybrid_delta_no_outside_credit_pct": fmt(hybrid_delta_no_outside_g / baseline_city_g * 100.0),
                "direction_no_outside_credit": direction(hybrid_delta_no_outside_g),
                "corrected_outside_distance_proxy_g": fmt(corrected_outside_proxy_g),
                "required_outside_intensity_benefit_pct_for_break_even": fmt(required_outside_pct),
                "observed_outside_intensity_benefit_pct": fmt(observed_outside_pct),
                "observed_outside_intensity_credit_g": fmt(observed_outside_credit_g),
                "hybrid_delta_with_observed_outside_credit_g": fmt(hybrid_delta_observed_g),
                "hybrid_delta_with_observed_outside_credit_pct": fmt(hybrid_delta_observed_g / baseline_city_g * 100.0),
                "direction_with_observed_outside_credit": direction(hybrid_delta_observed_g),
            }
        )

        for pct_value in sweep_values(required_outside_pct, observed_outside_pct):
            credit_g = corrected_outside_proxy_g * pct_value / 100.0
            delta_g = hybrid_delta_no_outside_g - credit_g
            sweep_rows.append(
                {
                    "strategy_key": row["strategy_key"],
                    "replacement_scope": scope,
                    "outside_intensity_benefit_pct": fmt(pct_value),
                    "outside_intensity_credit_g": fmt(credit_g),
                    "hybrid_delta_g": fmt(delta_g),
                    "hybrid_delta_pct": fmt(delta_g / baseline_city_g * 100.0),
                    "direction": direction(delta_g),
                    "is_required_break_even": str(abs(pct_value - required_outside_pct) < 1e-9).lower(),
                    "is_observed_outside_benefit": str(abs(pct_value - observed_outside_pct) < 1e-9).lower(),
                }
            )

    suffix = args.output_suffix
    boundary_csv = output_root / f"routeguard050_actual_demand_boundary_{suffix}.csv"
    sweep_csv = output_root / f"routeguard050_actual_demand_outside_intensity_sweep_{suffix}.csv"
    report_path = output_root / f"ROUTEGUARD050_ACTUAL_DEMAND_BOUNDARY_{suffix.upper()}_REPORT.md"
    write_csv(boundary_csv, boundary_rows)
    write_csv(sweep_csv, sweep_rows)
    write_report(report_path, boundary_rows, sweep_rows, boundary_csv, sweep_csv)
    print(f"wrote {boundary_csv}")
    print(f"wrote {sweep_csv}")
    print(f"wrote {report_path}")


def sweep_values(required_pct: float, observed_pct: float) -> list[float]:
    values = {0.0, required_pct, observed_pct}
    step = 0.025
    current = 0.0
    while current <= 0.5 + 1e-9:
        values.add(round(current, 6))
        current += step
    return sorted(values)


def write_report(
    path: Path,
    boundary_rows: list[dict[str, str]],
    sweep_rows: list[dict[str, str]],
    boundary_csv: Path,
    sweep_csv: Path,
) -> None:
    primary = next(row for row in boundary_rows if row["replacement_scope"] == "full_corridor_micro_region")
    lines = [
        "# Routeguard050 Actual-Demand Boundary",
        "",
        "Status: routeguard050 actual-demand SUMO replacement and outside-intensity break-even analysis complete.",
        "",
        "## Purpose",
        "",
        "This diagnostic upgrades the previous scaled corridor replacement into an actual-demand replacement bridge. The corrected MATSim B3 final behavior state is used to extract the vehicles and route fragments that actually enter the corridor mask, rerun them in SUMO, and insert the resulting direct CO2 delta into the city accounting boundary.",
        "",
        "## Primary Full-Corridor Boundary",
        "",
        "| term | value |",
        "|---|---:|",
        f"| B3 city proxy delta before replacement | {fnum(primary['city_proxy_delta_pct_before_replacement']):+.6f}% |",
        f"| MATSim mask proxy removed | {fnum(primary['delta_matsim_mask_proxy_removed_g']):+.3f} g |",
        f"| actual-demand SUMO delta added | {fnum(primary['actual_demand_sumo_delta_added_g']):+.3f} g |",
        f"| hybrid delta without outside credit | {fnum(primary['hybrid_delta_no_outside_credit_pct']):+.6f}% |",
        f"| required outside intensity benefit | {fnum(primary['required_outside_intensity_benefit_pct_for_break_even']):+.6f}% |",
        f"| observed outside intensity benefit | {fnum(primary['observed_outside_intensity_benefit_pct']):+.6f}% |",
        f"| hybrid delta with observed outside credit | {fnum(primary['hybrid_delta_with_observed_outside_credit_pct']):+.6f}% |",
        "",
        "## Actual-Demand Replacement Scopes",
        "",
        "| scope | SUMO total delta % | exposure-only % | strategy-intensity % | no outside city % | required outside % | observed-credit city % |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in boundary_rows:
        lines.append(
            f"| `{row['replacement_scope']}` | "
            f"{fnum(row['actual_demand_sumo_total_delta_pct_vs_baseline_human']):+.3f}% | "
            f"{fnum(row['actual_demand_exposure_only_delta_pct']):+.3f}% | "
            f"{fnum(row['actual_demand_strategy_intensity_delta_pct']):+.3f}% | "
            f"{fnum(row['hybrid_delta_no_outside_credit_pct']):+.6f}% | "
            f"{fnum(row['required_outside_intensity_benefit_pct_for_break_even']):+.6f}% | "
            f"{fnum(row['hybrid_delta_with_observed_outside_credit_pct']):+.6f}% |"
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "The stricter actual-demand bridge is less optimistic than the earlier scaled replacement. For the full-corridor micro-region scope, corrected exposure grows from the baseline route-fragment demand to a much larger corrected demand, and the direct SUMO replacement delta is positive. The strategy-intensity term is also slightly positive in this actual-demand route-fragment replay, so the replacement itself does not supply a micro-level rescue.",
            "",
            "The city sign is therefore controlled by the outside-intensity boundary. Without outside credit, the routeguard050 deployment remains reversed. The required outside-route CO2/km benefit is small in percentage terms, but it is a real condition: if the observed outside benefit is not accepted or does not generalize, the city-scale sign does not cross zero. With the measured outside-route benefit credited, the result is preserved, but this remains a conditional deployment-accounting result rather than a universal controller claim.",
            "",
            "## Output Tables",
            "",
            f"- `{rel(boundary_csv)}`",
            f"- `{rel(sweep_csv)}`",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def direction(delta_g: float) -> str:
    if delta_g < 0.0:
        return "benefit_preserved"
    if delta_g > 0.0:
        return "benefit_reversed"
    return "break_even"


def read_single(path: Path) -> dict[str, str]:
    rows = read_csv(path)
    if len(rows) != 1:
        raise SystemExit(f"Expected exactly one row in {path}, got {len(rows)}")
    return rows[0]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        raise SystemExit(f"No rows to write: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def resolve(path: Path) -> Path:
    return path if path.is_absolute() else REPO / path


def rel(path: Path) -> str:
    path = resolve(path)
    try:
        return str(path.relative_to(REPO))
    except ValueError:
        return str(path)


def fnum(value: object) -> float:
    if value is None:
        return math.nan
    text = str(value).strip()
    if not text:
        return math.nan
    try:
        return float(text)
    except ValueError:
        return math.nan


def fmt(value: float) -> str:
    if value is None or not math.isfinite(value):
        return ""
    return f"{value:.6f}"


if __name__ == "__main__":
    main()
