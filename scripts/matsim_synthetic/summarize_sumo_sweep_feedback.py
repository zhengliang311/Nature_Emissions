"""Summarize selected MATSim feedback runs from SUMO sweep cells."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import summarize_feedback_mvp as feedback_summary
import summarize_sumo_derived_feedback as derived_summary


ROOT = Path(__file__).resolve().parents[2]
PHASE2_RUNS = ROOT / "05_experiment_runs" / "phase2_matsim_synthetic_behavior_ablation" / "runs"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
PHASE3_RUNS = PHASE3 / "runs"
CORRECTION_TABLE = PHASE3 / "feedback_tables" / "sumo_sweep_network_corrections_v1.csv"
SUMMARY = PHASE3 / "summary_sumo_sweep_feedback_v1_20it.csv"

BASELINE_DIRS = {
    "B1": ("B1_route_only", "B1_route_only_20it", "B1_route_only_feedback_mvp_20it"),
    "B2": ("B2_route_departure", "B2_route_departure_20it", "B2_route_departure_feedback_mvp_20it"),
    "B3": ("B3_full_behavior", "B3_full_behavior_20it", "B3_full_behavior_feedback_mvp_20it"),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--correction-table", default=str(CORRECTION_TABLE.relative_to(ROOT)))
    parser.add_argument("--output", default=str(SUMMARY.relative_to(ROOT)))
    args = parser.parse_args()

    correction_table = rooted_path(args.correction_table)
    rows = []
    for combo in load_combos(correction_table):
        feedback_links, bottleneck_links = load_feedback_links(correction_table, combo)
        variant_label, baseline_dir, static_dir = BASELINE_DIRS[combo["target_variant"]]
        sweep_dir = f"{variant_label}_{combo['target_runtime_suffix']}"
        baseline = feedback_summary.summarize_run(PHASE2_RUNS / baseline_dir, feedback_links, bottleneck_links)
        static = feedback_summary.summarize_run(PHASE3_RUNS / static_dir, feedback_links, bottleneck_links)
        sweep = feedback_summary.summarize_run(PHASE3_RUNS / sweep_dir, feedback_links, bottleneck_links)
        row = derived_summary.compare_three(variant_label, baseline_dir, static_dir, sweep_dir, baseline, static, sweep)
        row.update(
            {
                "sweep_cell_id": combo["sweep_cell_id"],
                "demand_multiplier": combo["demand_multiplier"],
                "bottleneck_speed_mps": combo["bottleneck_speed_mps"],
                "source_run_id": combo["source_run_id"],
            }
        )
        rows.append(row)

    output = rooted_path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        fieldnames = ["sweep_cell_id", "demand_multiplier", "bottleneck_speed_mps", "source_run_id"]
        fieldnames += [key for key in rows[0] if key not in fieldnames]
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {output}")


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def load_combos(correction_table: Path) -> list[dict[str, str]]:
    combos: dict[tuple[str, str, str], dict[str, str]] = {}
    with correction_table.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = (row["target_variant"], row["target_runtime_suffix"], row["source_run_id"])
            combos.setdefault(
                key,
                {
                    "target_variant": row["target_variant"],
                    "target_runtime_suffix": row["target_runtime_suffix"],
                    "source_run_id": row["source_run_id"],
                    "sweep_cell_id": row["sweep_cell_id"],
                    "demand_multiplier": row["demand_multiplier"],
                    "bottleneck_speed_mps": row["bottleneck_speed_mps"],
                },
            )
    return sorted(combos.values(), key=lambda row: (row["sweep_cell_id"], row["target_variant"]))


def load_feedback_links(correction_table: Path, combo: dict[str, str]) -> tuple[set[str], set[str]]:
    feedback_links: set[str] = set()
    bottleneck_links: set[str] = set()
    with correction_table.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["target_variant"] != combo["target_variant"]:
                continue
            if row["target_runtime_suffix"] != combo["target_runtime_suffix"]:
                continue
            if row["source_run_id"] != combo["source_run_id"]:
                continue
            if row["freespeed_factor"] != "1.000000" or row["capacity_factor"] != "1.000000":
                feedback_links.add(row["matsim_link_id"])
            if row["role"] == "bottleneck":
                bottleneck_links.add(row["matsim_link_id"])
    return feedback_links, bottleneck_links


if __name__ == "__main__":
    main()
