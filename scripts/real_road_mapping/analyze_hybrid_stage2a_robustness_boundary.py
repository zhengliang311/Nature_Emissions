from __future__ import annotations

import argparse
import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
STAGE2A_ROOT = ROOT / "05_experiment_runs" / "phase3_real_road_hybrid_stage2a_micro_only_v1"
STAGE2_INPUT_ROOT = ROOT / "05_experiment_runs" / "phase3_real_road_hybrid_stage2_input_v1"

SUMMARY_CSV = STAGE2A_ROOT / "hybrid_stage2a_b3_micro_only_summary.csv"
STRATEGY_SELECTION_CSV = STAGE2_INPUT_ROOT / "hybrid_stage2_strategy_selection.csv"
OUTSIDE_BOUNDARY_CSV = STAGE2_INPUT_ROOT / "hybrid_stage2_outside_intensity_boundary_inputs.csv"

CAR_CO2_G_PER_KM = 180.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage2a-root", type=Path, default=STAGE2A_ROOT)
    parser.add_argument("--stage2-input-root", type=Path, default=STAGE2_INPUT_ROOT)
    args = parser.parse_args()

    stage2a_root = resolve(args.stage2a_root)
    stage2_input_root = resolve(args.stage2_input_root)
    summary_csv = stage2a_root / "hybrid_stage2a_b3_micro_only_summary.csv"
    strategy_csv = stage2_input_root / "hybrid_stage2_strategy_selection.csv"
    outside_csv = stage2_input_root / "hybrid_stage2_outside_intensity_boundary_inputs.csv"

    summary_rows = [row for row in read_csv(summary_csv) if row["run_label"].startswith("20it")]
    strategy_rows = {row["strategy_key"]: row for row in read_csv(strategy_csv)}
    outside_rows = {row["strategy_key"]: row for row in read_csv(outside_csv)}
    baseline = load_baseline_city_proxy(stage2a_root)

    panel_rows: list[dict[str, str]] = []
    boundary_rows: list[dict[str, str]] = []
    for row in summary_rows:
        strategy_key = row["strategy_key"]
        strategy = strategy_rows[strategy_key]
        outside = outside_rows[strategy_key]
        city = load_city_proxy_for_strategy(stage2a_root, strategy_key)
        panel = build_panel_row(row, strategy, outside, city, baseline)
        panel_rows.append(panel)
        boundary_rows.append(build_boundary_row(panel))

    panel_csv = stage2a_root / "hybrid_stage2a_robustness_panel.csv"
    boundary_csv = stage2a_root / "hybrid_stage2a_stage2b_break_even_boundary.csv"
    report_md = stage2a_root / "HYBRID_STAGE2A_ROBUSTNESS_BOUNDARY_REPORT.md"
    write_csv(panel_csv, panel_rows)
    write_csv(boundary_csv, boundary_rows)
    write_report(report_md, panel_rows, boundary_rows)
    print(f"wrote={panel_csv}")
    print(f"wrote={boundary_csv}")
    print(f"wrote={report_md}")


def build_panel_row(
    summary: dict[str, str],
    strategy: dict[str, str],
    outside: dict[str, str],
    city: dict[str, str] | None,
    baseline: dict[str, float],
) -> dict[str, str]:
    strategy_key = summary["strategy_key"]
    penetration = fnum(strategy["penetration_rate"])
    route_delta_pct = fnum(strategy["route_slice_delta_CO2_pct_vs_human"])
    micro_delta_pct = fnum(strategy["micro_region_delta_CO2_pct_vs_human"])
    outside_delta_pct = fnum(strategy["outside_route_slice_delta_CO2_pct_vs_human"])
    observed_outside_benefit_pct = fnum(outside["fleet_r_outside_observed_pct"])

    city_delta_pct = fnum(summary["delta_tailpipe_proxy_pct"])
    if city:
        city_delta_g = fnum(city["delta_tailpipe_proxy_g"])
        baseline_tailpipe_g = fnum(city["baseline_tailpipe_proxy_g"])
        baseline_distance_proxy_g = fnum(city["baseline_car_distance_proxy_g"])
        corrected_distance_proxy_g = fnum(city["corrected_car_distance_proxy_g"])
        delta_distance_proxy_g = corrected_distance_proxy_g - baseline_distance_proxy_g
        delta_stop_go_proxy_g = fnum(city["corrected_car_stop_go_proxy_g"]) - fnum(city["baseline_car_stop_go_proxy_g"])
    else:
        baseline_tailpipe_g = baseline["tailpipe_proxy_g"]
        baseline_distance_proxy_g = baseline["car_distance_proxy_g"]
        city_delta_g = baseline_tailpipe_g * city_delta_pct / 100.0
        delta_distance_proxy_g = fnum(summary["delta_car_distance_km_total"]) * CAR_CO2_G_PER_KM
        corrected_distance_proxy_g = baseline_distance_proxy_g + delta_distance_proxy_g
        delta_stop_go_proxy_g = city_delta_g - delta_distance_proxy_g

    required_outside_pct = required_benefit_pct(city_delta_g, corrected_distance_proxy_g)
    observed_outside_credit_g = corrected_distance_proxy_g * observed_outside_benefit_pct / 100.0
    stage2b_observed_delta_g = city_delta_g - observed_outside_credit_g
    stage2b_observed_delta_pct = stage2b_observed_delta_g / baseline_tailpipe_g * 100.0

    distance_share = delta_distance_proxy_g / city_delta_g if city_delta_g else 0.0
    positive_distance_delta = max(0.0, delta_distance_proxy_g)
    required_car_km_guard = city_delta_g / positive_distance_delta if city_delta_g > 0 and positive_distance_delta else 0.0

    return {
        "strategy_key": strategy_key,
        "strategy_family": strategy["strategy_family"],
        "penetration_rate": fmt(penetration),
        "stage2_role": strategy["stage2_role"],
        "stage2a_direction": summary["cross_scale_direction"],
        "stage2a_city_delta_pct": fmt(city_delta_pct),
        "stage2a_city_delta_g": fmt(city_delta_g),
        "stage2a_amf_proxy": summary["amf_proxy"],
        "sumo_route_slice_delta_pct": fmt(route_delta_pct),
        "sumo_micro_region_delta_pct": fmt(micro_delta_pct),
        "sumo_outside_route_slice_delta_pct": fmt(outside_delta_pct),
        "observed_outside_intensity_benefit_pct": fmt(observed_outside_benefit_pct),
        "delta_car_trip_count": summary["delta_car_trip_count"],
        "delta_car_distance_km_total": summary["delta_car_distance_km_total"],
        "delta_car_distance_pct": summary["delta_car_distance_pct"],
        "delta_distance_proxy_g": fmt(delta_distance_proxy_g),
        "delta_stop_go_proxy_g": fmt(delta_stop_go_proxy_g),
        "distance_proxy_share_of_city_delta": fmt(distance_share),
        "required_car_km_guard_fraction_if_no_outside_credit": fmt(required_car_km_guard),
        "required_outside_intensity_benefit_pct_all_corrected_car_km": fmt(required_outside_pct),
        "observed_outside_minus_required_pct": fmt(observed_outside_benefit_pct - required_outside_pct),
        "stage2b_observed_outside_credit_g": fmt(observed_outside_credit_g),
        "stage2b_accounting_delta_g_if_observed_outside_credit": fmt(stage2b_observed_delta_g),
        "stage2b_accounting_delta_pct_if_observed_outside_credit": fmt(stage2b_observed_delta_pct),
        "stage2b_accounting_direction_if_observed_outside_credit": classify(stage2b_observed_delta_pct, route_delta_pct),
        "dominant_rebound_channel": dominant_channel(summary, delta_distance_proxy_g, delta_stop_go_proxy_g),
        "interpretation": interpret(summary, observed_outside_benefit_pct, required_outside_pct, stage2b_observed_delta_pct),
    }


def build_boundary_row(panel: dict[str, str]) -> dict[str, str]:
    return {
        "strategy_key": panel["strategy_key"],
        "penetration_rate": panel["penetration_rate"],
        "stage2a_direction": panel["stage2a_direction"],
        "stage2a_city_delta_pct": panel["stage2a_city_delta_pct"],
        "required_outside_intensity_benefit_pct_all_corrected_car_km": panel[
            "required_outside_intensity_benefit_pct_all_corrected_car_km"
        ],
        "observed_outside_intensity_benefit_pct": panel["observed_outside_intensity_benefit_pct"],
        "observed_outside_minus_required_pct": panel["observed_outside_minus_required_pct"],
        "stage2b_accounting_delta_pct_if_observed_outside_credit": panel[
            "stage2b_accounting_delta_pct_if_observed_outside_credit"
        ],
        "stage2b_accounting_direction_if_observed_outside_credit": panel[
            "stage2b_accounting_direction_if_observed_outside_credit"
        ],
        "required_car_km_guard_fraction_if_no_outside_credit": panel[
            "required_car_km_guard_fraction_if_no_outside_credit"
        ],
        "dominant_rebound_channel": panel["dominant_rebound_channel"],
        "boundary_reading": boundary_reading(panel),
    }


def load_baseline_city_proxy(stage2a_root: Path) -> dict[str, float]:
    candidates = [
        stage2a_root / "open_berlin_b3_time_windowed_feedback_20it_trip_wide_mild_eco_weaker_p100_city_proxy.csv",
        stage2a_root / "open_berlin_b3_time_windowed_feedback_20it_trip_wide_mild_eco_balanced_p100_city_proxy.csv",
        stage2a_root / "open_berlin_b3_time_windowed_feedback_20it_city_proxy.csv",
    ]
    for path in candidates:
        if path.exists():
            row = read_one_csv(path)
            return {
                "tailpipe_proxy_g": fnum(row["baseline_tailpipe_proxy_g"]),
                "car_distance_proxy_g": fnum(row["baseline_car_distance_proxy_g"]),
                "car_stop_go_proxy_g": fnum(row["baseline_car_stop_go_proxy_g"]),
            }
    raise SystemExit(f"No city proxy file found under {stage2a_root}")


def load_city_proxy_for_strategy(stage2a_root: Path, strategy_key: str) -> dict[str, str] | None:
    path = stage2a_root / f"open_berlin_b3_time_windowed_feedback_20it_{strategy_key}_city_proxy.csv"
    if path.exists():
        return read_one_csv(path)
    return None


def required_benefit_pct(delta_g: float, denominator_g: float) -> float:
    if delta_g <= 0 or denominator_g <= 0:
        return 0.0
    return delta_g / denominator_g * 100.0


def dominant_channel(summary: dict[str, str], distance_delta_g: float, stop_go_delta_g: float) -> str:
    car_trips = fnum(summary["delta_car_trip_count"])
    if distance_delta_g < 0 and stop_go_delta_g > 0:
        return "car_km_reduction_offsets_stop_go_penalty"
    if distance_delta_g < 0 and stop_go_delta_g <= 0:
        return "exposure_reduction"
    if car_trips > 0 and distance_delta_g > 0:
        return "mixed_induced_car_and_route_distance"
    if distance_delta_g > 0 and stop_go_delta_g > 0:
        return "route_distance_plus_stop_go"
    if distance_delta_g > 0:
        return "route_distance"
    if stop_go_delta_g > 0:
        return "stop_go_delay"
    return "exposure_reduction"


def interpret(
    summary: dict[str, str],
    observed_outside_benefit_pct: float,
    required_outside_benefit_pct: float,
    stage2b_delta_pct: float,
) -> str:
    if summary["cross_scale_direction"] == "benefit_preserved":
        return "Stage 2A is already preserved under micro-only behavior feedback; Stage 2B is a bounded accounting sensitivity, not needed for sign preservation."
    if observed_outside_benefit_pct >= required_outside_benefit_pct and stage2b_delta_pct < 0:
        return "Stage 2A reverses, but observed outside-intensity evidence is large enough to cross break-even under accounting-only Stage 2B; this requires explicit deployment accounting and should not be read as behavior rebound disappearing."
    return "Stage 2A reverses and observed outside-intensity evidence is insufficient under accounting-only Stage 2B; boundary work should focus on exposure, route-cost and demand guards."


def boundary_reading(panel: dict[str, str]) -> str:
    if panel["stage2a_direction"] == "benefit_preserved":
        return "low-penetration micro-only preserved point"
    if fnum(panel["observed_outside_minus_required_pct"]) >= 0:
        return "accounting-only Stage 2B could preserve if outside benefit is credited to exposed equipped car-km"
    return "requires route/cost guard, demand guard, stronger outside benefit, or broader bottleneck coverage"


def classify(city_delta_pct: float, micro_delta_pct: float) -> str:
    if micro_delta_pct < 0 and city_delta_pct < 0:
        return "benefit_preserved"
    if micro_delta_pct < 0 and city_delta_pct > 0:
        return "benefit_reversed"
    if micro_delta_pct > 0 and city_delta_pct < 0:
        return "harm_mitigated"
    return "harm_preserved"


def write_report(path: Path, panel_rows: list[dict[str, str]], boundary_rows: list[dict[str, str]]) -> None:
    lines = [
        "# Hybrid Stage 2A Robustness Boundary Panel",
        "",
        "Status: complete.",
        "",
        "## Purpose",
        "",
        "This panel consolidates the real-road Open Berlin B3 20-iteration Stage 2A results for the strict-pass mixed-fleet mild-eco candidates. Stage 2A is the micro-only line: SUMO-derived traffic/cost/capacity signals are fed into MATSim, but no outside-region mild-eco emissions-intensity benefit is credited.",
        "",
        "The diagnostic then computes a first Stage 2B break-even number: the minimum outside-region CO2/km benefit that would be needed to offset the observed Stage 2A city rebound if it were credited to the corrected run's car-km distance proxy. This is an accounting boundary, not a behavior-coupled deployment claim.",
        "",
        "## Stage 2A Robustness Panel",
        "",
        "| strategy | p | SUMO route CO2 % | SUMO micro CO2 % | Stage 2A city % | AMF | car trips | car-km % | direction | rebound channel |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for row in panel_rows:
        lines.append(
            "| `{strategy_key}` | {penetration_rate} | {sumo_route_slice_delta_pct} | "
            "{sumo_micro_region_delta_pct} | {stage2a_city_delta_pct} | {stage2a_amf_proxy} | "
            "{delta_car_trip_count} | {delta_car_distance_pct} | {stage2a_direction} | "
            "{dominant_rebound_channel} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## Stage 2B Break-Even Boundary",
            "",
            "| strategy | required outside benefit % | observed outside benefit % | observed - required % | accounting delta % if observed credited | reading |",
            "|---|---:|---:|---:|---:|---|",
        ]
    )
    for row in boundary_rows:
        lines.append(
            "| `{strategy_key}` | {required_outside_intensity_benefit_pct_all_corrected_car_km} | "
            "{observed_outside_intensity_benefit_pct} | {observed_outside_minus_required_pct} | "
            "{stage2b_accounting_delta_pct_if_observed_outside_credit} | {boundary_reading} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## Key Findings",
            "",
            "1. The low-penetration case `trip_wide_mild_eco_weaker_p025` is preserved in Stage 2A. Its city proxy falls even without outside-region emissions-intensity credit, because car trips and car-km both fall.",
            "2. Both full-penetration robustness cases reverse in Stage 2A. `trip_wide_mild_eco_balanced_p100` reverses through a mixed channel: car trips and car-km rise. `trip_wide_mild_eco_weaker_p100` reverses even though car trips fall, because car-km and distance exposure rise enough to dominate.",
            "3. Stronger microscopic benefit is not sufficient. `trip_wide_mild_eco_weaker_p100` has the strongest route-slice and micro-region SUMO CO2 benefit, but its Stage 2A city proxy still increases.",
            "4. Stage 2B should be treated as a boundary experiment. The observed outside-route intensity benefit is enough to offset the `weaker_p100` Stage 2A rebound only under an accounting-only assumption that applies the measured outside benefit to exposed corrected car-km. The balanced p100 case has adverse outside evidence and remains reversed under that accounting.",
            "",
            "## Manuscript Interpretation",
            "",
            "These results support a two-part scale-transition mechanism. First, city behavior feedback can change exposure: route choice, mode choice and generalized-cost changes alter car trips, car-km and moving-excess time. Second, even when SUMO reports a beneficial micro signal, the signal may be too small or too spatially narrow relative to the outside-network exposure term. A preserved city benefit is therefore a boundary condition over penetration, bottleneck coverage, route-cost side effects, demand response and outside-region emissions intensity.",
            "",
            "Manuscript-safe wording:",
            "",
            "> In the real-road Open Berlin bridge, a low-penetration micro-only signal is preserved after B3 behavioral feedback, but full-penetration robustness cases reverse despite measured SUMO micro CO2 reductions. The reversal is not a failure of microscopic emissions measurement; it is an exposure problem. Higher penetration changes the traffic-cost signal seen by MATSim, and the resulting car-km redistribution can exceed the local emissions benefit. City-scale preservation therefore requires not only a negative micro-region CO2 signal but also sufficient coverage and bounded route/demand side effects.",
            "",
            "## Next Experiment",
            "",
            "The next executable experiment should be Stage 2B accounting boundary, not another full B3 run. Use the observed `r_outside` values from the SUMO route-slice evidence and sweep a narrow range around the break-even values reported here. Keep it explicitly labelled as accounting-only. After that, run a route/cost and demand-guard boundary only for cells where Stage 2B remains reversed or policy interpretation is ambiguous.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_one_csv(path: Path) -> dict[str, str]:
    rows = read_csv(path)
    if len(rows) != 1:
        raise SystemExit(f"Expected exactly one row in {path}, found {len(rows)}")
    return rows[0]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        raise SystemExit(f"No rows to write: {path}")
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
