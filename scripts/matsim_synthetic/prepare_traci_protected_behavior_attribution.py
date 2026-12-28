"""Prepare behavior-attribution MATSim runs for TraCI protected feedback."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from xml.etree import ElementTree as ET

import prepare_eco_strategy_matsim_feedback as eco_feedback
import prepare_matsim2025_behavior_checks as behavior
import prepare_sumo_derived_feedback_mvp as reinject
import prepare_traci_protected_matsim_feedback as traci_feedback


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
TRACI_DIR = PHASE3 / "sumo_traci_discharge_protected_v1"
FEEDBACK_TABLE = PHASE3 / "feedback_tables" / "sumo_traci_protected_behavior_attribution_feedback_v1.csv"
CORRECTION_TABLE = PHASE3 / "feedback_tables" / "sumo_traci_protected_behavior_attribution_corrections_v1.csv"

DEFAULT_CELLS = ("d2_b7p0", "d3_b5p0", "d4_b3p5")
DEFAULT_VARIANTS = ("B1", "B2", "B3")
RUNTIME_TAG = "twcap_behavior_attribution_v1_20it"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", default=",".join(DEFAULT_CELLS))
    parser.add_argument("--variants", default=",".join(DEFAULT_VARIANTS))
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--window-begin", type=float, default=28_800.0)
    parser.add_argument("--window-end", type=float, default=32_400.0)
    parser.add_argument("--min-freespeed-factor", type=float, default=0.10)
    parser.add_argument("--min-capacity-factor", type=float, default=0.20)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    selected_cells = parse_set(args.cells)
    selected_variants = parse_set(args.variants)
    unknown = selected_variants.difference(behavior.VARIANTS)
    if unknown:
        raise SystemExit(f"Unknown behavior variants: {', '.join(sorted(unknown))}")

    manifest_rows = [
        traci_feedback.normalize_manifest(row)
        for row in read_csv(TRACI_DIR / "traci_discharge_manifest.csv")
        if row["sweep_cell_id"] in selected_cells
    ]
    if not manifest_rows:
        raise SystemExit("No TraCI protected manifest rows selected.")

    network_root = ET.parse(SCENARIO / "inputs" / "network.xml").getroot()
    network = eco_feedback.load_network(network_root)
    mapping = reinject.load_micro_region_mapping()
    summary_by_run = {
        row["eco_run_id"]: row
        for row in read_csv(TRACI_DIR / "summary" / "traci_discharge_sumo_summary.csv")
    }

    feedback_rows: list[dict[str, str]] = []
    correction_rows: list[dict[str, str]] = []
    work_items: list[tuple[str, reinject.FeedbackSettings, list[dict[str, str]]]] = []

    for manifest in manifest_rows:
        run_id = manifest["eco_run_id"]
        summary = summary_by_run[run_id]
        source_rows = eco_feedback.summarize_time_window(
            manifest=manifest,
            summary=summary,
            network=network,
            mapping=mapping,
            window_begin=args.window_begin,
            window_end=args.window_end,
            min_freespeed_factor=args.min_freespeed_factor,
            min_capacity_factor=args.min_capacity_factor,
            run_dir_name=f"sumo_traci_{run_id}",
            feedback_id="sumo_traci_protected_behavior_attribution_feedback_v1",
            source_label="synthetic_sumo_traci_protected_edgeData_60s_peak_window",
        )
        feedback_rows.extend(source_rows)

        for variant_key in sorted(selected_variants):
            runtime_suffix = runtime_suffix_for(manifest["sweep_cell_id"])
            settings = reinject.FeedbackSettings(
                feedback_table=FEEDBACK_TABLE,
                correction_table=CORRECTION_TABLE,
                runtime_suffix=runtime_suffix,
                variant_sources={variant_key: run_id},
                feedback_id="sumo_traci_protected_behavior_attribution_corrections_v1",
                note=(
                    "Behavior-attribution MATSim reinjection for TraCI discharge-protected SUMO feedback; "
                    "same micro signal applied to B1/B2/B3 behavior variants."
                ),
            )
            rows = eco_feedback.to_correction_rows(
                source_rows,
                settings.runtime_suffix,
                settings.feedback_id,
                settings.note,
                target_variant=variant_key,
            )
            correction_rows.extend(rows)
            work_items.append((variant_key, settings, rows))

    eco_feedback.write_csv(FEEDBACK_TABLE, feedback_rows)
    reinject.write_correction_table(CORRECTION_TABLE, correction_rows)

    for variant_key, settings, rows in work_items:
        variant = behavior.build_variant(behavior.VARIANTS[variant_key], args.iterations, settings.runtime_suffix)
        reinject.write_sumo_derived_variant(network_root, rows, variant, settings, args.force)


def runtime_suffix_for(cell: str) -> str:
    return f"sumo_eco_protected_traci_v1_{cell}_{RUNTIME_TAG}"


def parse_set(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


if __name__ == "__main__":
    main()
