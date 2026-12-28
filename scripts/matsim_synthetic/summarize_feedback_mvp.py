"""Summarize synthetic outer-loop feedback MVP outputs."""

from __future__ import annotations

import argparse
import csv
import gzip
import statistics
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PHASE2_RUNS = ROOT / "05_experiment_runs" / "phase2_matsim_synthetic_behavior_ablation" / "runs"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
PHASE3_RUNS = PHASE3 / "runs"
FEEDBACK_TABLE = PHASE3 / "feedback_tables" / "synthetic_micro_region_penalty_v1.csv"
SUMMARY = PHASE3 / "summary_feedback_mvp_20it.csv"


VARIANTS = (
    ("B1_route_only", "B1_route_only_20it", "B1_route_only_feedback_mvp_20it"),
    ("B2_route_departure", "B2_route_departure_20it", "B2_route_departure_feedback_mvp_20it"),
    ("B3_full_behavior", "B3_full_behavior_20it", "B3_full_behavior_feedback_mvp_20it"),
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=str(SUMMARY.relative_to(ROOT)))
    args = parser.parse_args()

    output = rooted_path(args.output)
    feedback_links, bottleneck_links = load_feedback_links()
    rows = []
    for variant, baseline_dir, feedback_dir in VARIANTS:
        baseline = summarize_run(PHASE2_RUNS / baseline_dir, feedback_links, bottleneck_links)
        feedback = summarize_run(PHASE3_RUNS / feedback_dir, feedback_links, bottleneck_links)
        rows.append(compare(variant, baseline_dir, feedback_dir, baseline, feedback))

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {output}")


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def load_feedback_links() -> tuple[set[str], set[str]]:
    feedback_links: set[str] = set()
    bottleneck_links: set[str] = set()
    with FEEDBACK_TABLE.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["freespeed_factor"] != "1.000000" or row["capacity_factor"] != "1.000000":
                feedback_links.add(row["matsim_link_id"])
            if row["role"] == "bottleneck":
                bottleneck_links.add(row["matsim_link_id"])
    return feedback_links, bottleneck_links


def summarize_run(run_dir: Path, feedback_links: set[str], bottleneck_links: set[str]) -> dict[str, float | int | str]:
    mode = read_semicolon_csv(run_dir / "modestats.csv")[-1]
    score = read_semicolon_csv(run_dir / "scorestats.csv")[-1]
    distance = read_semicolon_csv(run_dir / "traveldistancestats.csv")[-1]
    trips = read_gzip_semicolon_csv(run_dir / "output_trips.csv.gz")
    links = read_gzip_semicolon_csv(run_dir / "output_links.csv.gz")
    route_stats = summarize_selected_routes(run_dir / "output_plans.xml.gz", feedback_links, bottleneck_links)
    link_stats = summarize_link_volumes(links, feedback_links, bottleneck_links)
    travel_times = [parse_time(row["trav_time"]) for row in trips]
    outbound_deps = [parse_time(row["dep_time"]) for row in trips if row["trip_number"] == "1"]

    return {
        "last_iteration": int(mode["iteration"]),
        "car_share": float(mode["car"]),
        "pt_share": float(mode["pt"]),
        "walk_share": float(mode["walk"]),
        "avg_executed_score": float(score["avg_executed"]),
        "avg_best_score": float(score["avg_best"]),
        "avg_trip_distance_m": float(distance["avg. Average Trip distance"]),
        "mean_trip_travel_time_s": statistics.fmean(travel_times),
        "mean_outbound_dep_time_s": statistics.fmean(outbound_deps),
        **route_stats,
        **link_stats,
    }


def read_semicolon_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter=";"))


def read_gzip_semicolon_csv(path: Path) -> list[dict[str, str]]:
    with gzip.open(path, "rt", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter=";"))


def summarize_selected_routes(
    plans_path: Path,
    feedback_links: set[str],
    bottleneck_links: set[str],
) -> dict[str, int]:
    selected_car_routes = 0
    routes_using_feedback = 0
    routes_using_bottleneck = 0

    with gzip.open(plans_path, "rt", encoding="utf-8") as handle:
        root = ET.parse(handle).getroot()

    for plan in root.findall("./person/plan"):
        if plan.attrib.get("selected") != "yes":
            continue
        for leg in plan.findall("./leg"):
            if leg.attrib.get("mode") != "car":
                continue
            route = leg.find("./route")
            if route is None or not route.text:
                continue
            route_links = set(route.text.split())
            selected_car_routes += 1
            if route_links & feedback_links:
                routes_using_feedback += 1
            if route_links & bottleneck_links:
                routes_using_bottleneck += 1

    return {
        "selected_car_routes": selected_car_routes,
        "selected_car_routes_using_feedback_links": routes_using_feedback,
        "selected_car_routes_using_bottleneck_links": routes_using_bottleneck,
    }


def summarize_link_volumes(
    rows: list[dict[str, str]],
    feedback_links: set[str],
    bottleneck_links: set[str],
) -> dict[str, int]:
    feedback_volume = 0
    bottleneck_volume = 0
    for row in rows:
        link = row["link"]
        volume = int(float(row["vol_car"]))
        if link in feedback_links:
            feedback_volume += volume
        if link in bottleneck_links:
            bottleneck_volume += volume
    return {
        "output_links_feedback_vol_car": feedback_volume,
        "output_links_bottleneck_vol_car": bottleneck_volume,
    }


def compare(
    variant: str,
    baseline_dir: str,
    feedback_dir: str,
    baseline: dict[str, float | int | str],
    feedback: dict[str, float | int | str],
) -> dict[str, str]:
    return {
        "variant": variant,
        "baseline_run": baseline_dir,
        "feedback_run": feedback_dir,
        "baseline_last_iteration": str(baseline["last_iteration"]),
        "feedback_last_iteration": str(feedback["last_iteration"]),
        "baseline_car_share": fmt(baseline["car_share"]),
        "feedback_car_share": fmt(feedback["car_share"]),
        "delta_car_share": fmt(feedback["car_share"] - baseline["car_share"]),
        "baseline_pt_share": fmt(baseline["pt_share"]),
        "feedback_pt_share": fmt(feedback["pt_share"]),
        "delta_pt_share": fmt(feedback["pt_share"] - baseline["pt_share"]),
        "baseline_walk_share": fmt(baseline["walk_share"]),
        "feedback_walk_share": fmt(feedback["walk_share"]),
        "delta_walk_share": fmt(feedback["walk_share"] - baseline["walk_share"]),
        "baseline_avg_executed_score": fmt(baseline["avg_executed_score"]),
        "feedback_avg_executed_score": fmt(feedback["avg_executed_score"]),
        "delta_avg_executed_score": fmt(feedback["avg_executed_score"] - baseline["avg_executed_score"]),
        "baseline_avg_trip_distance_m": fmt(baseline["avg_trip_distance_m"]),
        "feedback_avg_trip_distance_m": fmt(feedback["avg_trip_distance_m"]),
        "delta_avg_trip_distance_m": fmt(feedback["avg_trip_distance_m"] - baseline["avg_trip_distance_m"]),
        "baseline_mean_trip_travel_time_s": fmt(baseline["mean_trip_travel_time_s"]),
        "feedback_mean_trip_travel_time_s": fmt(feedback["mean_trip_travel_time_s"]),
        "delta_mean_trip_travel_time_s": fmt(feedback["mean_trip_travel_time_s"] - baseline["mean_trip_travel_time_s"]),
        "baseline_mean_outbound_dep_time_s": fmt(baseline["mean_outbound_dep_time_s"]),
        "feedback_mean_outbound_dep_time_s": fmt(feedback["mean_outbound_dep_time_s"]),
        "delta_mean_outbound_dep_time_s": fmt(
            feedback["mean_outbound_dep_time_s"] - baseline["mean_outbound_dep_time_s"]
        ),
        "baseline_selected_car_routes_using_feedback_links": str(
            baseline["selected_car_routes_using_feedback_links"]
        ),
        "feedback_selected_car_routes_using_feedback_links": str(
            feedback["selected_car_routes_using_feedback_links"]
        ),
        "delta_selected_car_routes_using_feedback_links": str(
            feedback["selected_car_routes_using_feedback_links"]
            - baseline["selected_car_routes_using_feedback_links"]
        ),
        "baseline_selected_car_routes_using_bottleneck_links": str(
            baseline["selected_car_routes_using_bottleneck_links"]
        ),
        "feedback_selected_car_routes_using_bottleneck_links": str(
            feedback["selected_car_routes_using_bottleneck_links"]
        ),
        "delta_selected_car_routes_using_bottleneck_links": str(
            feedback["selected_car_routes_using_bottleneck_links"]
            - baseline["selected_car_routes_using_bottleneck_links"]
        ),
        "baseline_output_links_feedback_vol_car": str(baseline["output_links_feedback_vol_car"]),
        "feedback_output_links_feedback_vol_car": str(feedback["output_links_feedback_vol_car"]),
        "delta_output_links_feedback_vol_car": str(
            feedback["output_links_feedback_vol_car"] - baseline["output_links_feedback_vol_car"]
        ),
        "baseline_output_links_bottleneck_vol_car": str(baseline["output_links_bottleneck_vol_car"]),
        "feedback_output_links_bottleneck_vol_car": str(feedback["output_links_bottleneck_vol_car"]),
        "delta_output_links_bottleneck_vol_car": str(
            feedback["output_links_bottleneck_vol_car"] - baseline["output_links_bottleneck_vol_car"]
        ),
    }


def parse_time(value: str) -> int:
    hours, minutes, seconds = value.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + int(seconds)


def fmt(value: float | int | str) -> str:
    if isinstance(value, str):
        return value
    return f"{float(value):.6f}"


if __name__ == "__main__":
    main()
