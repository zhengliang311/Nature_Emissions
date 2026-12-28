from __future__ import annotations

import argparse
import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PANEL_RUN_ROOT = ROOT / "05_experiment_runs" / "phase3_open_berlin_panel_gpu1_b3_20it_v1"
PANEL_INPUT_ROOT = ROOT / "05_experiment_runs" / "phase3_open_berlin_panel_stage2_input_v1"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--panel-run-root", type=Path, default=PANEL_RUN_ROOT)
    parser.add_argument("--panel-input-root", type=Path, default=PANEL_INPUT_ROOT)
    args = parser.parse_args()

    panel_run_root = resolve(args.panel_run_root)
    panel_input_root = resolve(args.panel_input_root)

    city = read_one_csv(panel_run_root / "open_berlin_b3_time_windowed_feedback_20it_city_proxy.csv")
    boundary = read_one_csv(panel_input_root / "panel_stage2_panel_boundary_inputs.csv")
    candidates = read_csv(panel_input_root / "panel_stage2_outside_intensity_boundary_inputs.csv")

    summary = build_summary(city, boundary)
    sweep_rows = build_sweep_rows(city, summary)
    candidate_rows = build_candidate_rows(candidates)

    summary_csv = panel_run_root / "panel_stage2b_outside_intensity_boundary_summary.csv"
    sweep_csv = panel_run_root / "panel_stage2b_outside_intensity_sweep.csv"
    candidate_csv = panel_run_root / "panel_stage2b_candidate_outside_intensity_evidence.csv"
    report_md = panel_run_root / "PANEL_STAGE2B_OUTSIDE_INTENSITY_BOUNDARY_REPORT.md"

    write_csv(summary_csv, [summary])
    write_csv(sweep_csv, sweep_rows)
    write_csv(candidate_csv, candidate_rows)
    write_report(report_md, summary, sweep_rows, candidate_rows)

    print(f"wrote={summary_csv}")
    print(f"wrote={sweep_csv}")
    print(f"wrote={candidate_csv}")
    print(f"wrote={report_md}")


def build_summary(city: dict[str, str], boundary: dict[str, str]) -> dict[str, str]:
    city_delta_g = fnum(city["delta_tailpipe_proxy_g"])
    city_delta_pct = fnum(city["delta_tailpipe_proxy_pct"])
    baseline_tailpipe_g = fnum(city["baseline_tailpipe_proxy_g"])
    corrected_distance_proxy_g = fnum(city["corrected_car_distance_proxy_g"])
    weighted_route_delta_pct = fnum(boundary["weighted_route_slice_delta_CO2_pct"])
    weighted_micro_delta_pct = fnum(boundary["weighted_micro_region_delta_CO2_pct"])
    weighted_outside_delta_pct = fnum(boundary["weighted_outside_route_slice_delta_CO2_pct"])

    required_outside_benefit_pct = city_delta_g / corrected_distance_proxy_g * 100.0
    observed_weighted_outside_benefit_pct = -weighted_outside_delta_pct
    observed_stage2b_delta_g = city_delta_g - corrected_distance_proxy_g * observed_weighted_outside_benefit_pct / 100.0
    observed_stage2b_delta_pct = observed_stage2b_delta_g / baseline_tailpipe_g * 100.0

    candidate_mean_outside_benefit_pct = fnum(boundary["candidate_outside_benefit_pct_mean"])
    candidate_mean_delta_g = city_delta_g - corrected_distance_proxy_g * candidate_mean_outside_benefit_pct / 100.0
    candidate_mean_delta_pct = candidate_mean_delta_g / baseline_tailpipe_g * 100.0

    return {
        "strategy_key": boundary["strategy_key"],
        "candidate_count": boundary["candidate_count"],
        "stage2a_city_delta_g": fmt(city_delta_g),
        "stage2a_city_delta_pct": fmt(city_delta_pct),
        "stage2a_direction": city["cross_scale_direction"],
        "weighted_route_slice_delta_CO2_pct": fmt(weighted_route_delta_pct),
        "weighted_micro_region_delta_CO2_pct": fmt(weighted_micro_delta_pct),
        "weighted_outside_route_slice_delta_CO2_pct": fmt(weighted_outside_delta_pct),
        "observed_weighted_outside_benefit_pct": fmt(observed_weighted_outside_benefit_pct),
        "candidate_mean_outside_benefit_pct": fmt(candidate_mean_outside_benefit_pct),
        "required_outside_benefit_pct_all_corrected_car_km": fmt(required_outside_benefit_pct),
        "observed_minus_required_pct": fmt(observed_weighted_outside_benefit_pct - required_outside_benefit_pct),
        "candidate_mean_minus_required_pct": fmt(candidate_mean_outside_benefit_pct - required_outside_benefit_pct),
        "observed_stage2b_accounting_delta_g": fmt(observed_stage2b_delta_g),
        "observed_stage2b_accounting_delta_pct": fmt(observed_stage2b_delta_pct),
        "observed_stage2b_accounting_direction": direction(observed_stage2b_delta_pct),
        "candidate_mean_stage2b_accounting_delta_pct": fmt(candidate_mean_delta_pct),
        "candidate_mean_stage2b_accounting_direction": direction(candidate_mean_delta_pct),
        "baseline_tailpipe_proxy_g": fmt(baseline_tailpipe_g),
        "corrected_car_distance_proxy_g": fmt(corrected_distance_proxy_g),
        "delta_car_trip_count": city["delta_car_trip_count"],
        "delta_car_distance_km_total": city["delta_car_distance_km_total"],
        "delta_car_distance_pct": city["delta_car_distance_pct"],
        "interpretation": summary_interpretation(
            city["cross_scale_direction"],
            observed_stage2b_delta_pct,
            observed_weighted_outside_benefit_pct,
            required_outside_benefit_pct,
        ),
    }


def build_sweep_rows(city: dict[str, str], summary: dict[str, str]) -> list[dict[str, str]]:
    baseline_tailpipe_g = fnum(summary["baseline_tailpipe_proxy_g"])
    corrected_distance_proxy_g = fnum(summary["corrected_car_distance_proxy_g"])
    city_delta_g = fnum(summary["stage2a_city_delta_g"])
    required = fnum(summary["required_outside_benefit_pct_all_corrected_car_km"])
    observed = fnum(summary["observed_weighted_outside_benefit_pct"])
    candidate_mean = fnum(summary["candidate_mean_outside_benefit_pct"])
    values: list[tuple[float, str]] = []

    def add(value: float, label: str) -> None:
        rounded = round(value, 6)
        if any(abs(existing - rounded) < 1e-9 for existing, _ in values):
            return
        values.append((rounded, label))

    add(0.0, "no_outside_credit")
    add(candidate_mean, "candidate_mean_outside")
    add(observed, "weighted_observed_outside")
    add(required, "exact_break_even")
    for multiplier in [0.25, 0.50, 0.75, 1.00, 1.25, 1.50, 2.00]:
        add(required * multiplier, f"{multiplier:.2f}x_break_even")
    for delta in [-0.100, -0.050, -0.025, 0.025, 0.050, 0.100]:
        add(required + delta, f"break_even_{'plus' if delta > 0 else 'minus'}_{abs(delta):.3f}pp")

    rows: list[dict[str, str]] = []
    for benefit, label in sorted(values, key=lambda item: item[0]):
        outside_credit_g = corrected_distance_proxy_g * benefit / 100.0
        stage2b_delta_g = city_delta_g - outside_credit_g
        stage2b_delta_pct = stage2b_delta_g / baseline_tailpipe_g * 100.0
        rows.append(
            {
                "strategy_key": summary["strategy_key"],
                "assumption_label": label,
                "assumed_outside_benefit_pct": fmt(benefit),
                "stage2a_city_delta_pct": summary["stage2a_city_delta_pct"],
                "stage2b_accounting_delta_g": fmt(stage2b_delta_g),
                "stage2b_accounting_delta_pct": fmt(stage2b_delta_pct),
                "stage2b_accounting_direction": direction(stage2b_delta_pct),
                "outside_credit_g": fmt(outside_credit_g),
                "required_outside_benefit_pct": summary["required_outside_benefit_pct_all_corrected_car_km"],
                "margin_to_required_pct": fmt(benefit - required),
                "delta_car_trip_count": city["delta_car_trip_count"],
                "delta_car_distance_pct": city["delta_car_distance_pct"],
            }
        )
    return rows


def build_candidate_rows(candidates: list[dict[str, str]]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for row in candidates:
        outside_benefit = fnum(row["fleet_r_outside_observed_pct"])
        route_benefit = fnum(row["fleet_r_route_observed_pct"])
        micro_benefit = fnum(row["fleet_r_micro_observed_pct"])
        rows.append(
            {
                "panel_candidate_id": row["panel_candidate_id"],
                "matsim_link_id": row["matsim_link_id"],
                "bottleneck_type": row["bottleneck_type"],
                "composite_panel_weight": row["composite_panel_weight"],
                "total_vehicle_count": row["total_vehicle_count"],
                "route_benefit_pct_positive_is_benefit": fmt(route_benefit),
                "micro_benefit_pct_positive_is_benefit": fmt(micro_benefit),
                "outside_benefit_pct_positive_is_benefit": fmt(outside_benefit),
                "outside_sign": "beneficial" if outside_benefit > 0 else "adverse_or_neutral",
                "route_human_CO2_g_per_km": row["route_human_CO2_g_per_km"],
                "route_strategy_CO2_g_per_km": row["route_strategy_CO2_g_per_km"],
                "outside_human_CO2_g_per_km": row["outside_human_CO2_g_per_km"],
                "outside_strategy_CO2_g_per_km": row["outside_strategy_CO2_g_per_km"],
            }
        )
    rows.sort(key=lambda item: fnum(item["composite_panel_weight"]), reverse=True)
    return rows


def write_report(
    path: Path,
    summary: dict[str, str],
    sweep_rows: list[dict[str, str]],
    candidate_rows: list[dict[str, str]],
) -> None:
    observed = next(row for row in sweep_rows if row["assumption_label"] == "weighted_observed_outside")
    candidate_mean = next(row for row in sweep_rows if row["assumption_label"] == "candidate_mean_outside")
    candidate_count = summary["candidate_count"]
    if summary["observed_stage2b_accounting_direction"] == "benefit_preserved":
        observed_sentence = (
            f"The break-even outside-route benefit is `{summary['required_outside_benefit_pct_all_corrected_car_km']}%` "
            f"when credited to corrected car-km exposure. The weighted panel outside-route SUMO evidence is "
            f"`{summary['observed_weighted_outside_benefit_pct']}%`, which exceeds the break-even threshold and would "
            f"move the accounting sign to `{observed['stage2b_accounting_delta_pct']}%`."
        )
    else:
        observed_sentence = (
            f"The break-even outside-route benefit is `{summary['required_outside_benefit_pct_all_corrected_car_km']}%` "
            f"when credited to corrected car-km exposure. The weighted panel outside-route SUMO evidence is "
            f"`{summary['observed_weighted_outside_benefit_pct']}%`, which is below the break-even threshold and gives "
            f"`{observed['stage2b_accounting_delta_pct']}%`. Negative outside benefit means the non-micro route-slice "
            "evidence is adverse rather than a rescue credit."
        )
    if summary["candidate_mean_stage2b_accounting_direction"] == "benefit_preserved":
        candidate_sentence = (
            f"The unweighted candidate-mean outside benefit is `{summary['candidate_mean_outside_benefit_pct']}%`, "
            f"giving `{candidate_mean['stage2b_accounting_delta_pct']}%`. This is also preserved, but the candidate-level "
            "table shows strong heterogeneity."
        )
    else:
        candidate_sentence = (
            f"The unweighted candidate-mean outside benefit is `{summary['candidate_mean_outside_benefit_pct']}%`, "
            f"giving `{candidate_mean['stage2b_accounting_delta_pct']}%`. This is not enough to preserve the city-level "
            "benefit, and it shows that candidate-level outside evidence is adverse or too weak on average."
        )
    lines = [
        "# Panel Stage 2B Outside-Intensity Boundary",
        "",
        "Status: complete.",
        "",
        "## Purpose",
        "",
        f"This diagnostic converts the {candidate_count}-candidate Open Berlin panel B3 20-iteration result into an accounting-only Stage 2B boundary. The MATSim behavior run already completed; this step does not rerun MATSim. It asks whether the measured outside-route CO2/km benefit from the SUMO panel is large enough to offset the observed city-level rebound.",
        "",
        "The accounting identity is:",
        "",
        "```text",
        "Stage 2A city delta = MATSim B3 city tailpipe proxy with panel traffic/cost feedback",
        "Stage 2B city delta = Stage 2A city delta - outside_intensity_credit",
        "outside_intensity_credit = corrected car-distance proxy * outside-route CO2/km benefit",
        "```",
        "",
        "Positive outside-benefit percentages mean lower CO2/km relative to the human baseline. The panel input stores weighted outside-route CO2 as a delta, where negative is beneficial; this report converts it to a positive benefit for boundary accounting.",
        "",
        "## Headline Boundary",
        "",
        "| metric | value |",
        "|---|---:|",
        f"| Stage 2A B3 city delta | `{summary['stage2a_city_delta_pct']}%` |",
        f"| Stage 2A direction | `{summary['stage2a_direction']}` |",
        f"| route-slice SUMO CO2 delta | `{summary['weighted_route_slice_delta_CO2_pct']}%` |",
        f"| micro-region SUMO CO2 delta | `{summary['weighted_micro_region_delta_CO2_pct']}%` |",
        f"| outside-route SUMO CO2 delta | `{summary['weighted_outside_route_slice_delta_CO2_pct']}%` |",
        f"| required outside benefit | `{summary['required_outside_benefit_pct_all_corrected_car_km']}%` |",
        f"| observed weighted outside benefit | `{summary['observed_weighted_outside_benefit_pct']}%` |",
        f"| observed minus required | `{summary['observed_minus_required_pct']} percentage points` |",
        f"| observed Stage 2B city delta | `{summary['observed_stage2b_accounting_delta_pct']}%` |",
        f"| observed Stage 2B direction | `{summary['observed_stage2b_accounting_direction']}` |",
        "",
        "## Candidate Outside Evidence",
        "",
        "| candidate | link | type | weight | vehicles | outside benefit % | route benefit % | micro benefit % | sign |",
        "|---|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in candidate_rows:
        lines.append(
            "| {panel_candidate_id} | `{matsim_link_id}` | {bottleneck_type} | "
            "{composite_panel_weight} | {total_vehicle_count} | "
            "{outside_benefit_pct_positive_is_benefit} | {route_benefit_pct_positive_is_benefit} | "
            "{micro_benefit_pct_positive_is_benefit} | {outside_sign} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## Sweep Reading",
            "",
            "| assumption | outside benefit % | Stage 2B city delta % | sign | margin to required pp |",
            "|---|---:|---:|---|---:|",
        ]
    )
    for row in sweep_rows:
        if row["assumption_label"] in {
            "no_outside_credit",
            "candidate_mean_outside",
            "exact_break_even",
            "weighted_observed_outside",
            "0.50x_break_even",
            "1.50x_break_even",
            "2.00x_break_even",
        }:
            lines.append(
                "| {assumption_label} | {assumed_outside_benefit_pct} | "
                "{stage2b_accounting_delta_pct} | {stage2b_accounting_direction} | "
                "{margin_to_required_pct} |".format(**row)
            )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            f"The panel Stage 2A behavior run remains `benefit_reversed` at `{summary['stage2a_city_delta_pct']}%`, even though the weighted SUMO route-slice and micro-region CO2 signals are negative. This confirms that broader bottleneck coverage is still not enough by itself to guarantee a preserved city-scale benefit.",
            "",
            observed_sentence,
            "",
            candidate_sentence,
            "",
            "Manuscript-safe wording:",
            "",
            f"> In the {candidate_count}-bottleneck Open Berlin panel, the direct SUMO route and micro-region signals are beneficial on average, but the B3 city behavior response still reverses the micro-only accounting. The outside-route evidence is not automatically beneficial; it can be adverse once the panel includes more bottleneck types and local-window connectors. This is therefore a conditional deployment boundary, not a universal eco-driving effect: preservation requires sufficient outside-route intensity benefit, enough treated exposure, and control of route/cost and demand rebound across a heterogeneous bottleneck panel.",
            "",
            "## Next Step",
            "",
            "The next scientific step is to decide whether to add the remaining bridge/narrow-passage cutout before another panel-level B3 run, or to run B1/B2 attribution on the current panel if the manuscript needs to decompose the B3 rebound into route, departure-time and mode-choice components. The boundary table should also be used to design any later deployment guard: a negative observed outside benefit cannot be credited as a preservation mechanism.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def summary_interpretation(
    stage2a_direction: str,
    observed_stage2b_delta_pct: float,
    observed_benefit_pct: float,
    required_benefit_pct: float,
) -> str:
    if stage2a_direction == "benefit_preserved":
        return "Stage 2A already preserved; outside-intensity credit is a sensitivity, not a necessary rescue."
    if observed_stage2b_delta_pct < 0:
        return (
            "Stage 2A reverses, but observed weighted outside-route benefit exceeds the break-even boundary. "
            "This is conditional accounting preservation, not a behavior-coupled proof."
        )
    if observed_benefit_pct < required_benefit_pct:
        return "Observed outside-route benefit is below break-even; broader coverage or stronger guards are needed."
    return "Needs review: sign does not match boundary arithmetic."


def direction(delta_pct: float) -> str:
    return "benefit_preserved" if delta_pct < 0 else "benefit_reversed"


def read_one_csv(path: Path) -> dict[str, str]:
    rows = read_csv(path)
    if len(rows) != 1:
        raise SystemExit(f"Expected exactly one row in {path}, found {len(rows)}")
    return rows[0]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        raise ValueError(f"No rows to write: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def resolve(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path


def fnum(value: str | float | int | None) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def fmt(value: float | str, digits: int = 6) -> str:
    if isinstance(value, str):
        return value
    return f"{value:.{digits}f}"


if __name__ == "__main__":
    main()
