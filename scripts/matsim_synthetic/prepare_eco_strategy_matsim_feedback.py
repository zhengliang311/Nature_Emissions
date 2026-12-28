"""Prepare MATSim feedback variants from SUMO eco-driving strategy spine."""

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
ECO_DIR = PHASE3 / "sumo_eco_variant_spine_v1"
RUN_ROOT = PHASE3 / "runs"
FEEDBACK_TABLE = PHASE3 / "feedback_tables" / "sumo_eco_strategy_time_windowed_feedback_v1.csv"
CORRECTION_TABLE = PHASE3 / "feedback_tables" / "sumo_eco_strategy_time_windowed_capacity_network_corrections_v1.csv"

DEFAULT_CELLS = ("d2_b7p0", "d3_b5p0", "d4_b3p5")
DEFAULT_STRATEGIES = ("human", "ordinary", "aggressive", "protected")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", default=",".join(DEFAULT_CELLS))
    parser.add_argument("--strategies", default=",".join(DEFAULT_STRATEGIES))
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--window-begin", type=float, default=28_800.0)
    parser.add_argument("--window-end", type=float, default=32_400.0)
    parser.add_argument("--min-freespeed-factor", type=float, default=0.10)
    parser.add_argument("--min-capacity-factor", type=float, default=0.20)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    selected_cells = parse_set(args.cells)
    selected_strategies = parse_set(args.strategies)
    manifest_rows = [
        row
        for row in read_csv(ECO_DIR / "eco_variant_manifest.csv")
        if row["sweep_cell_id"] in selected_cells and row["eco_strategy"] in selected_strategies
    ]
    if not manifest_rows:
        raise SystemExit("No eco strategy manifest rows selected.")

    network_root = ET.parse(SCENARIO / "inputs" / "network.xml").getroot()
    network = load_network(network_root)
    mapping = reinject.load_micro_region_mapping()
    summary_by_run = {row["eco_run_id"]: row for row in read_csv(ECO_DIR / "eco_variant_sumo_summary.csv")}

    feedback_rows: list[dict[str, str]] = []
    correction_rows: list[dict[str, str]] = []
    work_items: list[tuple[reinject.FeedbackSettings, list[dict[str, str]]]] = []

    for manifest in manifest_rows:
        run_id = manifest["eco_run_id"]
        summary = summary_by_run[run_id]
        source_rows = summarize_time_window(
            manifest=manifest,
            summary=summary,
            network=network,
            mapping=mapping,
            window_begin=args.window_begin,
            window_end=args.window_end,
            min_freespeed_factor=args.min_freespeed_factor,
            min_capacity_factor=args.min_capacity_factor,
        )
        feedback_rows.extend(source_rows)

        runtime_suffix = f"sumo_eco_{manifest['eco_strategy']}_{manifest['sweep_cell_id']}_twcap_feedback_v1_20it"
        settings = reinject.FeedbackSettings(
            feedback_table=FEEDBACK_TABLE,
            correction_table=CORRECTION_TABLE,
            runtime_suffix=runtime_suffix,
            variant_sources={"B3": run_id},
            feedback_id="sumo_eco_strategy_time_windowed_capacity_network_corrections_v1",
            note=(
                "Strategy-level SUMO eco-driving feedback; peak-window freespeed correction "
                "and bottleneck capacity factor inferred from observed strategy outflow."
            ),
        )
        rows = to_correction_rows(source_rows, settings.runtime_suffix, settings.feedback_id, settings.note)
        correction_rows.extend(rows)
        work_items.append((settings, rows))

    write_csv(FEEDBACK_TABLE, feedback_rows)
    reinject.write_correction_table(CORRECTION_TABLE, correction_rows)

    for settings, rows in work_items:
        variant = behavior.build_variant(behavior.VARIANTS["B3"], args.iterations, settings.runtime_suffix)
        reinject.write_sumo_derived_variant(network_root, rows, variant, settings, args.force)


def parse_set(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load_network(network_root: ET.Element) -> dict[str, dict[str, float]]:
    return {
        link.attrib["id"]: {
            "length": float(link.attrib["length"]),
            "freespeed": float(link.attrib["freespeed"]),
            "capacity": float(link.attrib["capacity"]),
            "freeflow_time_s": float(link.attrib["length"]) / float(link.attrib["freespeed"]),
        }
        for link in network_root.findall("./links/link")
    }


def summarize_time_window(
    manifest: dict[str, str],
    summary: dict[str, str],
    network: dict[str, dict[str, float]],
    mapping: dict[str, dict[str, str]],
    window_begin: float,
    window_end: float,
    min_freespeed_factor: float,
    min_capacity_factor: float,
    run_dir_name: str | None = None,
    feedback_id: str = "sumo_eco_strategy_time_windowed_feedback_v1",
    source_label: str = "synthetic_sumo_eco_strategy_edgeData_60s_peak_window",
) -> list[dict[str, str]]:
    run_id = manifest["eco_run_id"]
    edge_path = RUN_ROOT / (run_dir_name or f"sumo_eco_{run_id}") / "edge_60s.xml"
    current_interval = (0.0, 0.0)
    aggregates: dict[str, dict[str, float]] = {}

    for event, elem in ET.iterparse(edge_path, events=("start", "end")):
        if event == "start" and elem.tag == "interval":
            current_interval = (float(elem.attrib["begin"]), float(elem.attrib["end"]))
            continue
        if event == "end" and elem.tag == "interval":
            elem.clear()
            continue
        if event != "end" or elem.tag != "edge":
            continue
        begin, end = current_interval
        if begin < window_begin or end > window_end:
            elem.clear()
            continue
        edge_id = elem.attrib["id"]
        row = aggregates.setdefault(
            edge_id,
            {
                "interval_count": 0.0,
                "active_interval_count": 0.0,
                "sampledSeconds": 0.0,
                "entered": 0.0,
                "left": 0.0,
                "departed": 0.0,
                "arrived": 0.0,
                "weightedTraveltime": 0.0,
                "weightedTimeLoss": 0.0,
                "maxTraveltime": 0.0,
                "maxTimeLoss": 0.0,
                "maxLeft": 0.0,
                "intervalDuration": end - begin,
            },
        )
        sampled = float(elem.attrib.get("sampledSeconds", "0"))
        left = float(elem.attrib.get("left", "0"))
        traveltime = float(elem.attrib.get("traveltime", "0"))
        time_loss = float(elem.attrib.get("timeLoss", "0"))
        row["interval_count"] += 1
        row["sampledSeconds"] += sampled
        row["entered"] += float(elem.attrib.get("entered", "0"))
        row["left"] += left
        row["departed"] += float(elem.attrib.get("departed", "0"))
        row["arrived"] += float(elem.attrib.get("arrived", "0"))
        row["maxLeft"] = max(row["maxLeft"], left)
        if sampled > 0:
            row["active_interval_count"] += 1
            row["weightedTraveltime"] += sampled * traveltime
            row["weightedTimeLoss"] += sampled * time_loss
            row["maxTraveltime"] = max(row["maxTraveltime"], traveltime)
            row["maxTimeLoss"] = max(row["maxTimeLoss"], time_loss)
        elem.clear()

    rows: list[dict[str, str]] = []
    for edge_id, data in sorted(aggregates.items()):
        base = network[edge_id]
        link_mapping = mapping.get(edge_id, {})
        sampled = data["sampledSeconds"]
        mean_traveltime = data["weightedTraveltime"] / sampled if sampled > 0 else 0.0
        mean_time_loss = data["weightedTimeLoss"] / sampled if sampled > 0 else 0.0
        freeflow_time = base["freeflow_time_s"]
        candidate = sampled > 0
        ratio = mean_traveltime / freeflow_time if candidate and freeflow_time else 0.0
        freespeed_factor = min(1.0, max(min_freespeed_factor, 1.0 / ratio)) if ratio > 0 else 1.0
        role = link_mapping.get("role", "")
        observed_outflow_factor = (
            float(summary["bottleneck_peak_outflow_veh_h"]) / base["capacity"] if base["capacity"] else 1.0
        )
        if role == "bottleneck" and candidate:
            capacity_factor = min(1.0, max(min_capacity_factor, observed_outflow_factor))
        else:
            capacity_factor = 1.0
        rows.append(
            {
                "feedback_id": feedback_id,
                "source": source_label,
                "source_run_id": run_id,
                "variant_key": manifest["variant_key"],
                "eco_strategy": manifest["eco_strategy"],
                "eco_strategy_label": manifest["eco_strategy_label"],
                "sweep_cell_id": manifest["sweep_cell_id"],
                "demand_multiplier": manifest["demand_multiplier"],
                "bottleneck_speed_mps": manifest["bottleneck_speed_mps"],
                "accel": manifest["accel"],
                "decel": manifest["decel"],
                "sigma": manifest["sigma"],
                "tau_s": manifest["tau_s"],
                "min_gap_m": manifest["min_gap_m"],
                "window_begin_s": fmt(window_begin),
                "window_end_s": fmt(window_end),
                "matsim_link_id": edge_id,
                "role": role,
                "direction": link_mapping.get("direction", ""),
                "interval_count": str(int(data["interval_count"])),
                "active_interval_count": str(int(data["active_interval_count"])),
                "entered": str(int(data["entered"])),
                "left": str(int(data["left"])),
                "departed": str(int(data["departed"])),
                "arrived": str(int(data["arrived"])),
                "sampled_seconds": fmt(sampled),
                "base_freespeed_mps": fmt(base["freespeed"]),
                "base_capacity_veh_h": fmt(base["capacity"]),
                "base_freeflow_time_s": fmt(freeflow_time),
                "window_mean_traveltime_s": fmt(mean_traveltime),
                "window_mean_time_loss_s": fmt(mean_time_loss),
                "window_max_traveltime_s": fmt(data["maxTraveltime"]),
                "window_max_time_loss_s": fmt(data["maxTimeLoss"]),
                "window_max_left_per_interval": fmt(data["maxLeft"]),
                "strategy_bottleneck_peak_outflow_veh_h": summary["bottleneck_peak_outflow_veh_h"],
                "observed_outflow_capacity_factor": fmt(observed_outflow_factor),
                "suggested_freespeed_factor": fmt(freespeed_factor),
                "suggested_capacity_factor": fmt(capacity_factor),
                "candidate_for_matsim_feedback": str(candidate).lower(),
            }
        )
    return rows


def to_correction_rows(
    source_rows: list[dict[str, str]],
    runtime_suffix: str,
    feedback_id: str,
    note: str,
    target_variant: str = "B3",
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for source in source_rows:
        if source["candidate_for_matsim_feedback"] != "true":
            continue
        base_freespeed = float(source["base_freespeed_mps"])
        base_capacity = float(source["base_capacity_veh_h"])
        base_tt = float(source["base_freeflow_time_s"])
        freespeed_factor = float(source["suggested_freespeed_factor"])
        capacity_factor = float(source["suggested_capacity_factor"])
        corrected_tt = base_tt / freespeed_factor
        row = {
            "feedback_id": feedback_id,
            "target_variant": target_variant,
            "target_runtime_suffix": runtime_suffix,
            "source_run_id": source["source_run_id"],
            "micro_region_id": "central_bottleneck_corridor",
            "matsim_link_id": source["matsim_link_id"],
            "role": source["role"],
            "direction": source["direction"],
            "source": source["source"],
            "entered": source["entered"],
            "left": source["left"],
            "sampled_seconds": source["sampled_seconds"],
            "base_freespeed_mps": fmt(base_freespeed),
            "base_capacity_veh_h": fmt(base_capacity),
            "freespeed_factor": fmt(freespeed_factor),
            "capacity_factor": fmt(capacity_factor),
            "base_freeflow_travel_time_s": fmt(base_tt),
            "sumo_mean_traveltime_s": source["window_mean_traveltime_s"],
            "sumo_mean_time_loss_s": source["window_mean_time_loss_s"],
            "traveltime_ratio_vs_matsim_freeflow": fmt(corrected_tt / base_tt if base_tt else 0.0),
            "corrected_freeflow_travel_time_s": fmt(corrected_tt),
            "added_freeflow_penalty_s": fmt(corrected_tt - base_tt),
            "note": note,
            "eco_strategy": source["eco_strategy"],
            "eco_strategy_label": source["eco_strategy_label"],
            "sweep_cell_id": source["sweep_cell_id"],
            "demand_multiplier": source["demand_multiplier"],
            "bottleneck_speed_mps": source["bottleneck_speed_mps"],
            "accel": source["accel"],
            "decel": source["decel"],
            "sigma": source["sigma"],
            "tau_s": source["tau_s"],
            "min_gap_m": source["min_gap_m"],
            "window_begin_s": source["window_begin_s"],
            "window_end_s": source["window_end_s"],
            "strategy_bottleneck_peak_outflow_veh_h": source["strategy_bottleneck_peak_outflow_veh_h"],
            "observed_outflow_capacity_factor": source["observed_outflow_capacity_factor"],
        }
        rows.append(row)
    if not rows:
        raise SystemExit("No correction rows produced.")
    return rows


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def fmt(value: float) -> str:
    return f"{value:.6f}"


if __name__ == "__main__":
    main()
