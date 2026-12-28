"""Compare baseline, static-feedback, and SUMO-derived MATSim feedback runs."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import summarize_feedback_mvp as feedback_summary


ROOT = Path(__file__).resolve().parents[2]
PHASE2_RUNS = ROOT / "05_experiment_runs" / "phase2_matsim_synthetic_behavior_ablation" / "runs"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
PHASE3_RUNS = PHASE3 / "runs"
FEEDBACK_TABLES = {
    "measured": PHASE3 / "feedback_tables" / "sumo_derived_network_corrections_v1.csv",
    "stress": PHASE3 / "feedback_tables" / "sumo_stress_network_corrections_v1.csv",
}
SUMMARY_FILES = {
    "measured": PHASE3 / "summary_sumo_derived_feedback_v1_20it.csv",
    "stress": PHASE3 / "summary_sumo_stress_feedback_v1_20it.csv",
}

VARIANTS = {
    "measured": (
        (
            "B1_route_only",
            "B1_route_only_20it",
            "B1_route_only_feedback_mvp_20it",
            "B1_route_only_sumo_derived_feedback_v1_20it",
        ),
        (
            "B2_route_departure",
            "B2_route_departure_20it",
            "B2_route_departure_feedback_mvp_20it",
            "B2_route_departure_sumo_derived_feedback_v1_20it",
        ),
        (
            "B3_full_behavior",
            "B3_full_behavior_20it",
            "B3_full_behavior_feedback_mvp_20it",
            "B3_full_behavior_sumo_derived_feedback_v1_20it",
        ),
    ),
    "stress": (
        (
            "B1_route_only",
            "B1_route_only_20it",
            "B1_route_only_feedback_mvp_20it",
            "B1_route_only_sumo_stress_feedback_v1_20it",
        ),
        (
            "B2_route_departure",
            "B2_route_departure_20it",
            "B2_route_departure_feedback_mvp_20it",
            "B2_route_departure_sumo_stress_feedback_v1_20it",
        ),
        (
            "B3_full_behavior",
            "B3_full_behavior_20it",
            "B3_full_behavior_feedback_mvp_20it",
            "B3_full_behavior_sumo_stress_feedback_v1_20it",
        ),
    ),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--comparison", choices=sorted(VARIANTS), default="measured")
    parser.add_argument("--output")
    args = parser.parse_args()

    default_output = SUMMARY_FILES[args.comparison].relative_to(ROOT)
    output = rooted_path(args.output or str(default_output))
    feedback_links, bottleneck_links = load_sumo_derived_links(FEEDBACK_TABLES[args.comparison])
    rows = []
    for variant, baseline_dir, static_dir, sumo_dir in VARIANTS[args.comparison]:
        baseline = feedback_summary.summarize_run(PHASE2_RUNS / baseline_dir, feedback_links, bottleneck_links)
        static = feedback_summary.summarize_run(PHASE3_RUNS / static_dir, feedback_links, bottleneck_links)
        sumo = feedback_summary.summarize_run(PHASE3_RUNS / sumo_dir, feedback_links, bottleneck_links)
        rows.append(compare_three(variant, baseline_dir, static_dir, sumo_dir, baseline, static, sumo))

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {output}")


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def load_sumo_derived_links(correction_table: Path) -> tuple[set[str], set[str]]:
    feedback_links: set[str] = set()
    bottleneck_links: set[str] = set()
    with correction_table.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["freespeed_factor"] != "1.000000" or row["capacity_factor"] != "1.000000":
                feedback_links.add(row["matsim_link_id"])
            if row["role"] == "bottleneck":
                bottleneck_links.add(row["matsim_link_id"])
    return feedback_links, bottleneck_links


def compare_three(
    variant: str,
    baseline_dir: str,
    static_dir: str,
    sumo_dir: str,
    baseline: dict[str, float | int | str],
    static: dict[str, float | int | str],
    sumo: dict[str, float | int | str],
) -> dict[str, str]:
    metrics = [
        "car_share",
        "pt_share",
        "walk_share",
        "avg_executed_score",
        "avg_trip_distance_m",
        "mean_trip_travel_time_s",
        "mean_outbound_dep_time_s",
        "selected_car_routes_using_feedback_links",
        "selected_car_routes_using_bottleneck_links",
        "output_links_feedback_vol_car",
        "output_links_bottleneck_vol_car",
    ]
    row = {
        "variant": variant,
        "baseline_run": baseline_dir,
        "static_feedback_run": static_dir,
        "sumo_derived_feedback_run": sumo_dir,
        "baseline_last_iteration": str(baseline["last_iteration"]),
        "static_last_iteration": str(static["last_iteration"]),
        "sumo_last_iteration": str(sumo["last_iteration"]),
    }
    for metric in metrics:
        base_value = baseline[metric]
        static_value = static[metric]
        sumo_value = sumo[metric]
        row[f"baseline_{metric}"] = feedback_summary.fmt(base_value)
        row[f"static_{metric}"] = feedback_summary.fmt(static_value)
        row[f"sumo_{metric}"] = feedback_summary.fmt(sumo_value)
        row[f"delta_static_vs_baseline_{metric}"] = feedback_summary.fmt(float(static_value) - float(base_value))
        row[f"delta_sumo_vs_baseline_{metric}"] = feedback_summary.fmt(float(sumo_value) - float(base_value))
        row[f"delta_sumo_vs_static_{metric}"] = feedback_summary.fmt(float(sumo_value) - float(static_value))
    return row


if __name__ == "__main__":
    main()
