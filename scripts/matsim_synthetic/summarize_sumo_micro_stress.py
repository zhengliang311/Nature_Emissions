"""Summarize SUMO micro-region stress-test runs."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import summarize_sumo_micro_run as base_summary


ROOT = Path(__file__).resolve().parents[2]
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
STRESS_DIR = PHASE3 / "sumo_micro_region_stress"
FEEDBACK_DIR = PHASE3 / "feedback_tables"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=str(STRESS_DIR.relative_to(ROOT)))
    args = parser.parse_args()

    output_dir = rooted_path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    FEEDBACK_DIR.mkdir(parents=True, exist_ok=True)

    network = base_summary.load_network()
    roles = base_summary.load_roles()
    stress_rows = read_stress_manifest()

    all_summaries: list[dict[str, str]] = []
    all_edge_rows: list[dict[str, str]] = []
    for stress in stress_rows:
        run_id = stress["stress_run_id"]
        run_dir = PHASE3 / "runs" / f"sumo_stress_{run_id}"
        trip_summary = base_summary.summarize_tripinfo(run_id, run_dir / "tripinfo.xml")
        final_step = base_summary.summarize_final_step(run_dir / "summary.xml")
        edge_rows = base_summary.summarize_edge_data(run_id, edge_data_path(run_dir), network, roles)
        trip_summary.update(final_step)
        trip_summary.update({f"stress_{key}": value for key, value in stress.items() if key != "stress_run_id"})

        base_summary.write_csv(output_dir / f"{run_id}_sumo_summary.csv", [trip_summary])
        base_summary.write_csv(output_dir / f"{run_id}_measured_edge_feedback.csv", edge_rows)
        all_summaries.append(trip_summary)
        all_edge_rows.extend(edge_rows)

    base_summary.write_csv(output_dir / "all_stress_sumo_run_summary.csv", all_summaries)
    base_summary.write_csv(output_dir / "all_stress_measured_edge_feedback.csv", all_edge_rows)
    base_summary.write_csv(
        FEEDBACK_DIR / "sumo_stress_derived_micro_region_feedback_v1.csv",
        to_stress_feedback_table(all_edge_rows),
    )
    print(f"Wrote SUMO stress summaries to {output_dir}")


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def read_stress_manifest() -> list[dict[str, str]]:
    with (STRESS_DIR / "stress_manifest.csv").open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def edge_data_path(run_dir: Path) -> Path:
    candidates = sorted(run_dir.glob("edge_*s.xml"))
    if len(candidates) != 1:
        raise SystemExit(f"Expected exactly one stress edgeData file in {run_dir}, found {len(candidates)}")
    return candidates[0]


def to_stress_feedback_table(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    feedback_rows = base_summary.to_feedback_table(rows)
    for row in feedback_rows:
        row["feedback_id"] = "sumo_stress_derived_micro_region_feedback_v1"
        row["source"] = "synthetic_sumo_micro_region_stress_edgeData_60s"
    return feedback_rows


if __name__ == "__main__":
    main()
