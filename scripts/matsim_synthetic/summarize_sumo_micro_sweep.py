"""Summarize SUMO demand/capacity sweep runs and build a feedback table."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import summarize_sumo_micro_run as base_summary


ROOT = Path(__file__).resolve().parents[2]
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
SWEEP_DIR = PHASE3 / "sumo_micro_region_sweep_v1"
FEEDBACK_DIR = PHASE3 / "feedback_tables"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=str(SWEEP_DIR.relative_to(ROOT)))
    args = parser.parse_args()

    output_dir = rooted_path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    FEEDBACK_DIR.mkdir(parents=True, exist_ok=True)

    network = base_summary.load_network()
    roles = base_summary.load_roles()
    manifest_rows = read_manifest()
    metadata_by_run = {row["sweep_run_id"]: row for row in manifest_rows}

    all_summaries: list[dict[str, str]] = []
    all_edge_rows: list[dict[str, str]] = []
    for sweep in manifest_rows:
        run_id = sweep["sweep_run_id"]
        run_dir = PHASE3 / "runs" / f"sumo_sweep_{run_id}"
        trip_summary = base_summary.summarize_tripinfo(run_id, run_dir / "tripinfo.xml")
        final_step = base_summary.summarize_final_step(run_dir / "summary.xml")
        edge_rows = base_summary.summarize_edge_data(run_id, edge_data_path(run_dir), network, roles)
        trip_summary.update(final_step)
        trip_summary.update(sweep_metadata(sweep))
        for edge_row in edge_rows:
            edge_row.update(sweep_metadata(sweep))

        base_summary.write_csv(output_dir / f"{run_id}_sumo_summary.csv", [trip_summary])
        base_summary.write_csv(output_dir / f"{run_id}_measured_edge_feedback.csv", edge_rows)
        all_summaries.append(trip_summary)
        all_edge_rows.extend(edge_rows)

    base_summary.write_csv(output_dir / "all_sweep_sumo_run_summary.csv", all_summaries)
    base_summary.write_csv(output_dir / "all_sweep_measured_edge_feedback.csv", all_edge_rows)
    base_summary.write_csv(
        FEEDBACK_DIR / "sumo_sweep_derived_micro_region_feedback_v1.csv",
        to_sweep_feedback_table(all_edge_rows, metadata_by_run),
    )
    print(f"Wrote SUMO sweep summaries to {output_dir}")


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def read_manifest() -> list[dict[str, str]]:
    with (SWEEP_DIR / "sweep_manifest.csv").open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def edge_data_path(run_dir: Path) -> Path:
    candidates = sorted(run_dir.glob("edge_*s.xml"))
    if len(candidates) != 1:
        raise SystemExit(f"Expected exactly one sweep edgeData file in {run_dir}, found {len(candidates)}")
    return candidates[0]


def sweep_metadata(row: dict[str, str]) -> dict[str, str]:
    keys = (
        "sweep_cell_id",
        "variant_key",
        "source_run_id",
        "demand_multiplier",
        "bottleneck_speed_mps",
        "internal_speed_mps",
        "tau_s",
        "min_gap_m",
    )
    return {f"sweep_{key}": row[key] for key in keys}


def to_sweep_feedback_table(
    rows: list[dict[str, str]],
    metadata_by_run: dict[str, dict[str, str]],
) -> list[dict[str, str]]:
    feedback_rows = base_summary.to_feedback_table(rows)
    for row in feedback_rows:
        metadata = metadata_by_run[row["source_run_id"]]
        row["feedback_id"] = "sumo_sweep_derived_micro_region_feedback_v1"
        row["source"] = "synthetic_sumo_micro_region_sweep_edgeData_60s"
        row["sweep_cell_id"] = metadata["sweep_cell_id"]
        row["variant_key"] = metadata["variant_key"]
        row["baseline_source_run_id"] = metadata["source_run_id"]
        row["demand_multiplier"] = metadata["demand_multiplier"]
        row["bottleneck_speed_mps"] = metadata["bottleneck_speed_mps"]
        row["internal_speed_mps"] = metadata["internal_speed_mps"]
        row["tau_s"] = metadata["tau_s"]
        row["min_gap_m"] = metadata["min_gap_m"]
    return feedback_rows


if __name__ == "__main__":
    main()
