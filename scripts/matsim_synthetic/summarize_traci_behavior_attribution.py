"""Summarize B1/B2/B3 behavior attribution for TraCI protected feedback."""

from __future__ import annotations

import argparse
import csv
import statistics
from pathlib import Path

import prepare_matsim2025_behavior_checks as behavior
import prepare_traci_protected_behavior_attribution as attribution
import summarize_emissions_amf_proxy as emissions


ROOT = Path(__file__).resolve().parents[2]
PHASE2_RUNS = ROOT / "05_experiment_runs" / "phase2_matsim_synthetic_behavior_ablation" / "runs"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
PHASE3_RUNS = PHASE3 / "runs"
TRACI_DIR = PHASE3 / "sumo_traci_discharge_protected_v1"
OUTPUT_DIR = PHASE3 / "traci_protected_behavior_attribution_v1"

DEFAULT_CELLS = ("d2_b7p0", "d3_b5p0", "d4_b3p5")
DEFAULT_VARIANTS = ("B1", "B2", "B3")
BASELINE_RUNS = {
    "B1": "B1_route_only_20it",
    "B2": "B2_route_departure_20it",
    "B3": "B3_full_behavior_20it",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", default=",".join(DEFAULT_CELLS))
    parser.add_argument("--variants", default=",".join(DEFAULT_VARIANTS))
    parser.add_argument("--output-dir", default=str(OUTPUT_DIR.relative_to(ROOT)))
    args = parser.parse_args()

    cells = sorted(parse_set(args.cells))
    variants = sorted(parse_set(args.variants))
    output_dir = rooted_path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    micro_by_cell = load_micro_deltas()
    rows: list[dict[str, str]] = []
    for cell in cells:
        for variant_key in variants:
            rows.append(summarize_cell_variant(cell, variant_key, micro_by_cell[cell]))

    increments = build_increments(rows)
    write_csv(output_dir / "traci_protected_behavior_attribution_summary.csv", rows)
    write_csv(output_dir / "traci_protected_behavior_attribution_increments.csv", increments)
    write_report(output_dir / "TRACI_PROTECTED_BEHAVIOR_ATTRIBUTION_REPORT.md", rows, increments)
    print(f"Wrote TraCI protected behavior attribution outputs to {output_dir}")


def summarize_cell_variant(cell: str, variant_key: str, micro: dict[str, str]) -> dict[str, str]:
    baseline_dir = PHASE2_RUNS / BASELINE_RUNS[variant_key]
    suffix = attribution.runtime_suffix_for(cell)
    feedback_run = f"{behavior.VARIANTS[variant_key].variant_id}_{suffix}"
    feedback_dir = PHASE3_RUNS / feedback_run

    baseline = emissions.summarize_matsim_run(baseline_dir)
    feedback = emissions.summarize_matsim_run(feedback_dir)
    city_delta = float(feedback["tailpipe_proxy_g"]) - float(baseline["tailpipe_proxy_g"])
    baseline_total = float(baseline["tailpipe_proxy_g"])
    city_delta_pct = city_delta / baseline_total if baseline_total else 0.0
    micro_delta = safe_float(micro["delta_excess_vsp_proxy_pct_vs_human"])
    return {
        "sweep_cell_id": cell,
        "behavior_variant": variant_key,
        "behavior_label": behavior.VARIANTS[variant_key].label,
        "baseline_run": baseline_dir.relative_to(ROOT).as_posix(),
        "feedback_run": feedback_dir.relative_to(ROOT).as_posix(),
        "micro_delta_excess_vsp_pct_vs_human": micro["delta_excess_vsp_proxy_pct_vs_human"],
        "micro_delta_high_vsp_share_vs_human": micro.get("delta_high_vsp_share_ge_9_vs_human", ""),
        "micro_delta_bottleneck_peak_outflow_veh_h": micro["delta_bottleneck_peak_outflow_vs_human_veh_h"],
        "baseline_tailpipe_proxy_g": emissions.fmt(baseline_total),
        "feedback_tailpipe_proxy_g": emissions.fmt(feedback["tailpipe_proxy_g"]),
        "city_delta_tailpipe_proxy_g": emissions.fmt(city_delta),
        "city_delta_tailpipe_proxy_pct": emissions.fmt(city_delta_pct),
        "baseline_car_trip_share": emissions.fmt(baseline["car_trip_share"]),
        "feedback_car_trip_share": emissions.fmt(feedback["car_trip_share"]),
        "city_delta_car_trip_share": emissions.fmt(
            float(feedback["car_trip_share"]) - float(baseline["car_trip_share"])
        ),
        "baseline_car_distance_km_total": emissions.fmt(baseline["car_distance_km_total"]),
        "feedback_car_distance_km_total": emissions.fmt(feedback["car_distance_km_total"]),
        "city_delta_car_distance_km_total": emissions.fmt(
            float(feedback["car_distance_km_total"]) - float(baseline["car_distance_km_total"])
        ),
        "baseline_mean_car_wait_time_s": emissions.fmt(baseline["mean_car_wait_time_s"]),
        "feedback_mean_car_wait_time_s": emissions.fmt(feedback["mean_car_wait_time_s"]),
        "city_delta_mean_car_wait_time_s": emissions.fmt(
            float(feedback["mean_car_wait_time_s"]) - float(baseline["mean_car_wait_time_s"])
        ),
        "baseline_mean_car_excess_time_s": emissions.fmt(baseline["mean_car_moving_excess_time_s"]),
        "feedback_mean_car_excess_time_s": emissions.fmt(feedback["mean_car_moving_excess_time_s"]),
        "city_delta_mean_car_excess_time_s": emissions.fmt(
            float(feedback["mean_car_moving_excess_time_s"]) - float(baseline["mean_car_moving_excess_time_s"])
        ),
        "cross_scale_direction": classify_direction(micro_delta, city_delta_pct),
    }


def load_micro_deltas() -> dict[str, dict[str, str]]:
    rows = read_csv(TRACI_DIR / "summary" / "combined_delta_vs_human_with_traci.csv")
    fcd_rows = {
        row["sweep_cell_id"]: row
        for row in read_csv(TRACI_DIR / "summary" / "combined_fcd_vsp_delta_vs_human_with_traci.csv")
        if row["eco_strategy"] == "protected_traci_v1"
    }
    out: dict[str, dict[str, str]] = {}
    for row in rows:
        if row["eco_strategy"] != "protected_traci_v1":
            continue
        out[row["sweep_cell_id"]] = {**row, **fcd_rows.get(row["sweep_cell_id"], {})}
    return out


def build_increments(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    by_cell_variant = {(row["sweep_cell_id"], row["behavior_variant"]): row for row in rows}
    out: list[dict[str, str]] = []
    for cell in sorted({row["sweep_cell_id"] for row in rows}):
        b1 = by_cell_variant.get((cell, "B1"))
        b2 = by_cell_variant.get((cell, "B2"))
        b3 = by_cell_variant.get((cell, "B3"))
        if not (b1 and b2 and b3):
            continue
        out.extend(
            [
                increment_row(cell, "route_only_component", None, b1),
                increment_row(cell, "departure_time_increment", b1, b2),
                increment_row(cell, "mode_choice_increment", b2, b3),
            ]
        )
    return out


def increment_row(
    cell: str,
    component: str,
    lower: dict[str, str] | None,
    upper: dict[str, str],
) -> dict[str, str]:
    return {
        "sweep_cell_id": cell,
        "component": component,
        "delta_city_tailpipe_proxy_pct": emissions.fmt(
            safe_float(upper["city_delta_tailpipe_proxy_pct"])
            - (safe_float(lower["city_delta_tailpipe_proxy_pct"]) if lower else 0.0)
        ),
        "delta_car_trip_share": emissions.fmt(
            safe_float(upper["city_delta_car_trip_share"])
            - (safe_float(lower["city_delta_car_trip_share"]) if lower else 0.0)
        ),
        "delta_car_distance_km_total": emissions.fmt(
            safe_float(upper["city_delta_car_distance_km_total"])
            - (safe_float(lower["city_delta_car_distance_km_total"]) if lower else 0.0)
        ),
        "delta_mean_car_wait_time_s": emissions.fmt(
            safe_float(upper["city_delta_mean_car_wait_time_s"])
            - (safe_float(lower["city_delta_mean_car_wait_time_s"]) if lower else 0.0)
        ),
        "delta_mean_car_excess_time_s": emissions.fmt(
            safe_float(upper["city_delta_mean_car_excess_time_s"])
            - (safe_float(lower["city_delta_mean_car_excess_time_s"]) if lower else 0.0)
        ),
    }


def write_report(path: Path, rows: list[dict[str, str]], increments: list[dict[str, str]]) -> None:
    lines = [
        "# TraCI Protected Behavior Attribution Report",
        "",
        "## Scope",
        "",
        "This report applies the same `protected_traci_v1` SUMO feedback to B1, B2, and B3 MATSim behavior variants. It asks whether the city-scale reversal is already present under route choice, added by departure-time adaptation, or added by mode choice.",
        "",
        "## Attribution summary",
        "",
        "| cell | behavior | city d proxy pct | d car share | d car km | direction |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            "| {sweep_cell_id} | {behavior_variant} | {city_delta_tailpipe_proxy_pct} | "
            "{city_delta_car_trip_share} | {city_delta_car_distance_km_total} | "
            "{cross_scale_direction} |".format(**row)
        )
    lines.extend(
        [
            "",
            "## Component increments",
            "",
            "| cell | component | d city proxy pct | d car share | d car km | d wait | d excess time |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in increments:
        lines.append(
            "| {sweep_cell_id} | {component} | {delta_city_tailpipe_proxy_pct} | "
            "{delta_car_trip_share} | {delta_car_distance_km_total} | "
            "{delta_mean_car_wait_time_s} | {delta_mean_car_excess_time_s} |".format(**row)
        )

    lines.extend(["", "## First findings", ""])
    lines.extend(f"- {finding}" for finding in infer_findings(rows, increments))
    lines.extend(
        [
            "",
            "## Interpretation guardrail",
            "",
            "These findings should not be read as evidence that a vehicle-level controller can directly control route choice or mode share. "
            "The realistic interpretation is a deployment-boundary question: after bottleneck discharge has been protected, what network-neutral "
            "or demand-neutral conditions would be required, if any, for the microscopic VSP benefit to survive city-scale behavioral feedback? "
            "In this framing, `protected_v2` is a falsifiable boundary experiment, not a guaranteed fix.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def infer_findings(rows: list[dict[str, str]], increments: list[dict[str, str]]) -> list[str]:
    findings: list[str] = []
    by_variant = group_by(rows, "behavior_variant")
    reversed_counts: dict[str, tuple[int, int]] = {}
    for variant in ("B1", "B2", "B3"):
        variant_rows = by_variant.get(variant, [])
        reversed_count = sum(1 for row in variant_rows if row["cross_scale_direction"] == "benefit_reversed")
        reversed_counts[variant] = (reversed_count, len(variant_rows))
        findings.append(f"`{variant}` is benefit_reversed in {reversed_count} of {len(variant_rows)} completed pressure cells.")
    if reversed_counts.get("B1", (0, 0))[0] == reversed_counts.get("B1", (0, 1))[1]:
        findings.append(
            "Route choice alone is sufficient to reverse the microscopic benefit in this setup, even with no mode-share change."
        )

    mode_rows = [row for row in increments if row["component"] == "mode_choice_increment"]
    if mode_rows:
        mean_mode_city = statistics.fmean(safe_float(row["delta_city_tailpipe_proxy_pct"]) for row in mode_rows)
        mean_mode_share = statistics.fmean(safe_float(row["delta_car_trip_share"]) for row in mode_rows)
        findings.append(
            f"The mean B3-minus-B2 mode-choice increment is {emissions.fmt(mean_mode_city)} in city proxy pct and {emissions.fmt(mean_mode_share)} in car-trip share."
        )
        if mean_mode_city > 0:
            findings.append("Mode choice is the dominant amplification channel for the size of the city-scale rebound.")
    dep_rows = [row for row in increments if row["component"] == "departure_time_increment"]
    if dep_rows:
        mean_dep_city = statistics.fmean(safe_float(row["delta_city_tailpipe_proxy_pct"]) for row in dep_rows)
        findings.append(f"The mean B2-minus-B1 departure-time increment is {emissions.fmt(mean_dep_city)} in city proxy pct.")
        if abs(mean_dep_city) < 0.0001:
            findings.append("Departure-time feedback is negligible in this attribution batch.")
    return findings


def classify_direction(micro_delta: float, city_delta_pct: float) -> str:
    if abs(micro_delta) < 1e-12:
        return "micro_neutral"
    if micro_delta < 0 and city_delta_pct < 0:
        return "benefit_preserved"
    if micro_delta < 0 and city_delta_pct > 0:
        return "benefit_reversed"
    if micro_delta > 0 and city_delta_pct > 0:
        return "harm_preserved"
    if micro_delta > 0 and city_delta_pct < 0:
        return "harm_mitigated_by_behavior"
    return "neutral"


def group_by(rows: list[dict[str, str]], key: str) -> dict[str, list[dict[str, str]]]:
    grouped: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        grouped.setdefault(row[key], []).append(row)
    return grouped


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def parse_set(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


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


def safe_float(value: str | None) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


if __name__ == "__main__":
    main()
