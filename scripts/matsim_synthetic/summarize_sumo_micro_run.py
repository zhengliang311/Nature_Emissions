"""Summarize the first SUMO synthetic micro-region run."""

from __future__ import annotations

import argparse
import csv
import statistics
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
RUN_DIR = PHASE3 / "runs" / "sumo_micro_B1_baseline_20it"
OUTPUT_DIR = PHASE3 / "sumo_micro_region"
FEEDBACK_DIR = PHASE3 / "feedback_tables"


SUMO_RUN_IDS = (
    "B1_baseline_20it",
    "B2_baseline_20it",
    "B3_baseline_20it",
    "B1_feedback_mvp_20it",
    "B2_feedback_mvp_20it",
    "B3_feedback_mvp_20it",
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="B1_baseline_20it")
    parser.add_argument("--run-dir", default=str(RUN_DIR.relative_to(ROOT)))
    parser.add_argument("--output-dir", default=str(OUTPUT_DIR.relative_to(ROOT)))
    parser.add_argument("--all", action="store_true", help="Summarize all configured SUMO micro-region runs.")
    args = parser.parse_args()

    output_dir = rooted_path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    FEEDBACK_DIR.mkdir(parents=True, exist_ok=True)

    network = load_network()
    roles = load_roles()

    run_specs = [(run_id, PHASE3 / "runs" / f"sumo_micro_{run_id}") for run_id in SUMO_RUN_IDS]
    if not args.all:
        run_specs = [(args.run_id, rooted_path(args.run_dir))]

    all_summaries: list[dict[str, str]] = []
    all_edge_rows: list[dict[str, str]] = []
    for run_id, run_dir in run_specs:
        trip_summary = summarize_tripinfo(run_id, run_dir / "tripinfo.xml")
        final_step = summarize_final_step(run_dir / "summary.xml")
        edge_rows = summarize_edge_data(run_id, run_dir / "edge_300s.xml", network, roles)
        trip_summary.update(final_step)

        write_csv(output_dir / f"{run_id}_sumo_summary.csv", [trip_summary])
        write_csv(output_dir / f"{run_id}_measured_edge_feedback.csv", edge_rows)
        all_summaries.append(trip_summary)
        all_edge_rows.extend(edge_rows)

    write_csv(output_dir / "all_sumo_micro_run_summary.csv", all_summaries)
    write_csv(output_dir / "all_measured_edge_feedback.csv", all_edge_rows)
    write_csv(FEEDBACK_DIR / "sumo_derived_micro_region_feedback_v1.csv", to_feedback_table(all_edge_rows))
    print(f"Wrote SUMO summaries to {output_dir}")


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def load_network() -> dict[str, dict[str, float]]:
    root = ET.parse(SCENARIO / "inputs" / "network.xml").getroot()
    return {
        link.attrib["id"]: {
            "length": float(link.attrib["length"]),
            "freespeed": float(link.attrib["freespeed"]),
            "freeflow_time_s": float(link.attrib["length"]) / float(link.attrib["freespeed"]),
        }
        for link in root.findall("./links/link")
    }


def load_roles() -> dict[str, str]:
    roles: dict[str, str] = {}
    with (SCENARIO / "mapping" / "micro_region_links.csv").open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            roles[row["matsim_link_id"]] = row["role"]
    return roles


def summarize_tripinfo(run_id: str, path: Path) -> dict[str, str]:
    root = ET.parse(path).getroot()
    trips = root.findall("./tripinfo")
    values = {
        "duration": [float(trip.attrib["duration"]) for trip in trips],
        "routeLength": [float(trip.attrib["routeLength"]) for trip in trips],
        "waitingTime": [float(trip.attrib["waitingTime"]) for trip in trips],
        "timeLoss": [float(trip.attrib["timeLoss"]) for trip in trips],
        "departDelay": [float(trip.attrib["departDelay"]) for trip in trips],
        "depart": [float(trip.attrib["depart"]) for trip in trips],
        "arrival": [float(trip.attrib["arrival"]) for trip in trips],
    }
    return {
        "run_id": run_id,
        "vehicle_count": str(len(trips)),
        "mean_route_length_m": fmt_mean(values["routeLength"]),
        "mean_duration_s": fmt_mean(values["duration"]),
        "mean_speed_mps": fmt(statistics.fmean(values["routeLength"]) / statistics.fmean(values["duration"])),
        "mean_waiting_time_s": fmt_mean(values["waitingTime"]),
        "mean_time_loss_s": fmt_mean(values["timeLoss"]),
        "max_time_loss_s": fmt(max(values["timeLoss"])),
        "mean_depart_delay_s": fmt_mean(values["departDelay"]),
        "first_depart_s": fmt(min(values["depart"])),
        "last_arrival_s": fmt(max(values["arrival"])),
    }


def summarize_final_step(path: Path) -> dict[str, str]:
    final_attrs: dict[str, str] | None = None
    for _event, elem in ET.iterparse(path, events=("end",)):
        if elem.tag == "step":
            final_attrs = dict(elem.attrib)
            elem.clear()
    if final_attrs is None:
        return {}
    return {
        "final_loaded": final_attrs.get("loaded", ""),
        "final_inserted": final_attrs.get("inserted", ""),
        "final_running": final_attrs.get("running", ""),
        "final_waiting": final_attrs.get("waiting", ""),
        "final_arrived": final_attrs.get("arrived", ""),
        "final_collisions": final_attrs.get("collisions", ""),
        "final_teleports": final_attrs.get("teleports", ""),
        "final_halting": final_attrs.get("halting", ""),
    }


def summarize_edge_data(
    run_id: str,
    path: Path,
    network: dict[str, dict[str, float]],
    roles: dict[str, str],
) -> list[dict[str, str]]:
    aggregates: dict[str, dict[str, float]] = {}
    for _event, elem in ET.iterparse(path, events=("end",)):
        if elem.tag != "edge":
            continue
        edge_id = elem.attrib["id"]
        row = aggregates.setdefault(
            edge_id,
            {
                "sampledSeconds": 0.0,
                "entered": 0.0,
                "left": 0.0,
                "departed": 0.0,
                "arrived": 0.0,
                "weightedTraveltime": 0.0,
                "weightedTimeLoss": 0.0,
                "weightedSpeed": 0.0,
            },
        )
        sampled = float(elem.attrib.get("sampledSeconds", "0"))
        row["sampledSeconds"] += sampled
        for key in ("entered", "left", "departed", "arrived"):
            row[key] += float(elem.attrib.get(key, "0"))
        if sampled > 0:
            row["weightedTraveltime"] += sampled * float(elem.attrib.get("traveltime", "0"))
            row["weightedTimeLoss"] += sampled * float(elem.attrib.get("timeLoss", "0"))
            row["weightedSpeed"] += sampled * float(elem.attrib.get("speed", "0"))
        elem.clear()

    rows: list[dict[str, str]] = []
    for edge_id, data in sorted(aggregates.items()):
        sampled = data["sampledSeconds"]
        base = network.get(edge_id, {"freeflow_time_s": 0.0, "length": 0.0})
        mean_traveltime = data["weightedTraveltime"] / sampled if sampled > 0 else 0.0
        mean_time_loss = data["weightedTimeLoss"] / sampled if sampled > 0 else 0.0
        mean_speed = data["weightedSpeed"] / sampled if sampled > 0 else 0.0
        freeflow_time = base["freeflow_time_s"]
        rows.append(
            {
                "run_id": run_id,
                "edge_id": edge_id,
                "role": roles.get(edge_id, ""),
                "entered": str(int(data["entered"])),
                "left": str(int(data["left"])),
                "departed": str(int(data["departed"])),
                "arrived": str(int(data["arrived"])),
                "sampled_seconds": fmt(sampled),
                "base_freeflow_time_s": fmt(freeflow_time),
                "sumo_mean_traveltime_s": fmt(mean_traveltime),
                "sumo_mean_time_loss_s": fmt(mean_time_loss),
                "sumo_mean_speed_mps": fmt(mean_speed),
                "traveltime_ratio_vs_matsim_freeflow": fmt(mean_traveltime / freeflow_time if freeflow_time else 0.0),
                "candidate_for_feedback": str(sampled > 0).lower(),
            }
        )
    return rows


def to_feedback_table(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    feedback_rows: list[dict[str, str]] = []
    for row in rows:
        candidate = row["candidate_for_feedback"] == "true"
        ratio = float(row["traveltime_ratio_vs_matsim_freeflow"])
        suggested_freespeed_factor = 1.0 / ratio if candidate and ratio > 0 else 1.0
        feedback_rows.append(
            {
                "feedback_id": "sumo_derived_micro_region_feedback_v1",
                "source_run_id": row["run_id"],
                "micro_region_id": "central_bottleneck_corridor",
                "matsim_link_id": row["edge_id"],
                "role": row["role"],
                "source": "synthetic_sumo_micro_region_edgeData_300s",
                "entered": row["entered"],
                "left": row["left"],
                "departed": row["departed"],
                "arrived": row["arrived"],
                "sampled_seconds": row["sampled_seconds"],
                "base_freeflow_time_s": row["base_freeflow_time_s"],
                "sumo_mean_traveltime_s": row["sumo_mean_traveltime_s"],
                "sumo_mean_time_loss_s": row["sumo_mean_time_loss_s"],
                "traveltime_ratio_vs_matsim_freeflow": row["traveltime_ratio_vs_matsim_freeflow"],
                "suggested_freespeed_factor": fmt(min(1.0, max(0.05, suggested_freespeed_factor))),
                "candidate_for_matsim_feedback": str(candidate).lower(),
            }
        )
    return feedback_rows


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def fmt_mean(values: list[float]) -> str:
    return fmt(statistics.fmean(values) if values else 0.0)


def fmt(value: float) -> str:
    return f"{value:.6f}"


if __name__ == "__main__":
    main()
