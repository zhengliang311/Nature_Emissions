"""Prepare MATSim variants for selected SUMO sweep feedback cells."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from xml.etree import ElementTree as ET

import prepare_matsim2025_behavior_checks as behavior
import prepare_sumo_derived_feedback_mvp as reinject


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
RUN_ROOT = PHASE3 / "runs"
SWEEP_DIR = PHASE3 / "sumo_micro_region_sweep_v1"
FEEDBACK_TABLE = PHASE3 / "feedback_tables" / "sumo_sweep_derived_micro_region_feedback_v1.csv"
CORRECTION_TABLE = PHASE3 / "feedback_tables" / "sumo_sweep_network_corrections_v1.csv"

DEFAULT_CELLS = ("d2_b7p0", "d3_b5p0", "d4_b3p5")
BASELINE_RUN_IDS = {
    "B1": "B1_baseline_20it",
    "B2": "B2_baseline_20it",
    "B3": "B3_baseline_20it",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", default=",".join(DEFAULT_CELLS))
    parser.add_argument("--variant", choices=[*BASELINE_RUN_IDS.keys(), "all"], default="all")
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--min-freespeed-factor", type=float, default=0.10)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    selected_cells = parse_list(args.cells)
    selected_variants = list(BASELINE_RUN_IDS) if args.variant == "all" else [args.variant]
    manifest_by_run = read_sweep_manifest()
    network_root = ET.parse(SCENARIO / "inputs" / "network.xml").getroot()
    mapping = reinject.load_micro_region_mapping()

    all_rows: list[dict[str, str]] = []
    work_items: list[tuple[str, str, reinject.FeedbackSettings, list[dict[str, str]]]] = []

    for cell_id in selected_cells:
        for key in selected_variants:
            source_run_id = source_run_for(key, cell_id)
            metadata = manifest_by_run[source_run_id]
            runtime_suffix = f"sumo_sweep_{cell_id}_feedback_v1_20it"
            settings = reinject.FeedbackSettings(
                feedback_table=FEEDBACK_TABLE,
                correction_table=CORRECTION_TABLE,
                runtime_suffix=runtime_suffix,
                variant_sources={key: source_run_id},
                feedback_id="sumo_sweep_network_corrections_v1",
                note="Measured SUMO sweep edgeData travel-time correction; capacity unchanged in first sweep reinjection.",
            )
            rows = reinject.build_correction_rows(
                network_root=network_root,
                mapping=mapping,
                settings=settings,
                target_variant=key,
                source_run_id=source_run_id,
                min_freespeed_factor=args.min_freespeed_factor,
            )
            for row in rows:
                row["sweep_cell_id"] = cell_id
                row["demand_multiplier"] = metadata["demand_multiplier"]
                row["bottleneck_speed_mps"] = metadata["bottleneck_speed_mps"]
                row["internal_speed_mps"] = metadata["internal_speed_mps"]
                row["tau_s"] = metadata["tau_s"]
                row["min_gap_m"] = metadata["min_gap_m"]
            all_rows.extend(rows)
            work_items.append((key, cell_id, settings, rows))

    reinject.write_correction_table(CORRECTION_TABLE, all_rows)
    for key, _cell_id, settings, rows in work_items:
        variant = behavior.build_variant(
            behavior.VARIANTS[key],
            args.iterations,
            settings.runtime_suffix,
        )
        reinject.write_sumo_derived_variant(network_root, rows, variant, settings, args.force)


def parse_list(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def read_sweep_manifest() -> dict[str, dict[str, str]]:
    with (SWEEP_DIR / "sweep_manifest.csv").open(newline="", encoding="utf-8") as handle:
        return {row["sweep_run_id"]: row for row in csv.DictReader(handle)}


def source_run_for(key: str, cell_id: str) -> str:
    return f"{BASELINE_RUN_IDS[key]}_sweep_{cell_id}_tau2p5_gap8p0"


if __name__ == "__main__":
    main()
