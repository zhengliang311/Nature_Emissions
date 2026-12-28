"""Summarize synthetic MATSim behavior ablation outputs."""

from __future__ import annotations

import argparse
import csv
import gzip
import statistics
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RUN_ROOT = ROOT / "05_experiment_runs" / "phase2_matsim_synthetic_behavior_ablation" / "runs"
DEFAULT_OUTPUT = ROOT / "05_experiment_runs" / "phase2_matsim_synthetic_behavior_ablation" / "summary_20it.csv"


VARIANTS = (
    ("B0_no_feedback", "B0_no_feedback_20it", 20),
    ("B1_route_only", "B1_route_only_20it", 20),
    ("B2_route_departure", "B2_route_departure_20it", 20),
    ("B3_full_behavior", "B3_full_behavior_20it", 20),
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", default=str(DEFAULT_RUN_ROOT.relative_to(ROOT)))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT.relative_to(ROOT)))
    args = parser.parse_args()

    run_root = rooted_path(args.run_root)
    output = rooted_path(args.output)
    rows = [summarize_variant(name, run_root / directory, expected) for name, directory, expected in VARIANTS]

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {output}")


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def summarize_variant(name: str, run_dir: Path, expected_iteration: int) -> dict[str, object]:
    mode_rows = read_semicolon_csv(run_dir / "modestats.csv")
    score_rows = read_semicolon_csv(run_dir / "scorestats.csv")
    distance_rows = read_semicolon_csv(run_dir / "traveldistancestats.csv")
    trip_rows = read_gzip_semicolon_csv(run_dir / "output_trips.csv.gz")

    initial_mode = mode_rows[0]
    final_mode = mode_rows[-1]
    final_score = score_rows[-1]
    final_distance = distance_rows[-1]
    trip_stats = summarize_trips(trip_rows)

    last_iteration = int(final_mode["iteration"])
    return {
        "variant": name,
        "run_dir": run_dir.relative_to(ROOT).as_posix(),
        "expected_iteration": expected_iteration,
        "last_iteration": last_iteration,
        "completed_expected_iteration": str(last_iteration >= expected_iteration).lower(),
        "initial_car_share": initial_mode["car"],
        "initial_pt_share": initial_mode["pt"],
        "initial_walk_share": initial_mode["walk"],
        "final_car_share": final_mode["car"],
        "final_pt_share": final_mode["pt"],
        "final_walk_share": final_mode["walk"],
        "delta_car_share": f"{float(final_mode['car']) - float(initial_mode['car']):.6f}",
        "delta_pt_share": f"{float(final_mode['pt']) - float(initial_mode['pt']):.6f}",
        "delta_walk_share": f"{float(final_mode['walk']) - float(initial_mode['walk']):.6f}",
        "final_avg_executed_score": final_score["avg_executed"],
        "final_avg_best_score": final_score["avg_best"],
        "final_avg_trip_distance_m": final_distance["avg. Average Trip distance"],
        **trip_stats,
    }


def read_semicolon_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter=";"))


def read_gzip_semicolon_csv(path: Path) -> list[dict[str, str]]:
    with gzip.open(path, "rt", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter=";"))


def summarize_trips(rows: list[dict[str, str]]) -> dict[str, object]:
    travel_times = [parse_time(row["trav_time"]) for row in rows]
    outbound_deps = [parse_time(row["dep_time"]) for row in rows if row["trip_number"] == "1"]
    return_deps = [parse_time(row["dep_time"]) for row in rows if row["trip_number"] == "2"]
    mode_counts: dict[str, int] = {}
    for row in rows:
        mode = row["main_mode"]
        mode_counts[mode] = mode_counts.get(mode, 0) + 1

    return {
        "trip_count": len(rows),
        "car_trip_count": mode_counts.get("car", 0),
        "pt_trip_count": mode_counts.get("pt", 0),
        "walk_trip_count": mode_counts.get("walk", 0),
        "mean_trip_travel_time_s": f"{statistics.fmean(travel_times):.3f}",
        "mean_outbound_dep_time_s": f"{statistics.fmean(outbound_deps):.3f}",
        "std_outbound_dep_time_s": f"{safe_stdev(outbound_deps):.3f}",
        "mean_return_dep_time_s": f"{statistics.fmean(return_deps):.3f}",
        "std_return_dep_time_s": f"{safe_stdev(return_deps):.3f}",
    }


def parse_time(value: str) -> int:
    hours, minutes, seconds = value.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + int(seconds)


def safe_stdev(values: list[int]) -> float:
    if len(values) < 2:
        return 0.0
    return statistics.stdev(values)


if __name__ == "__main__":
    main()
