"""Extract MATSim trips that cross the synthetic central micro-region.

The output is an intermediate handoff for the next outer-loop stage:

MATSim selected plans -> micro-region trip slices -> SUMO-like route demand.

The generated route XML deliberately keeps MATSim link ids as edge ids. It is a
handoff artifact, not yet a complete runnable SUMO scenario.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import statistics
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
PHASE2_RUNS = ROOT / "05_experiment_runs" / "phase2_matsim_synthetic_behavior_ablation" / "runs"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
PHASE3_RUNS = PHASE3 / "runs"
OUTPUT_DIR = PHASE3 / "matsim_trip_slices"


@dataclass(frozen=True)
class RunSpec:
    run_id: str
    source_stage: str
    run_dir: Path


RUN_SPECS = (
    RunSpec("B1_baseline_20it", "phase2_behavior_ablation", PHASE2_RUNS / "B1_route_only_20it"),
    RunSpec("B2_baseline_20it", "phase2_behavior_ablation", PHASE2_RUNS / "B2_route_departure_20it"),
    RunSpec("B3_baseline_20it", "phase2_behavior_ablation", PHASE2_RUNS / "B3_full_behavior_20it"),
    RunSpec("B1_feedback_mvp_20it", "phase3_static_feedback_mvp", PHASE3_RUNS / "B1_route_only_feedback_mvp_20it"),
    RunSpec("B2_feedback_mvp_20it", "phase3_static_feedback_mvp", PHASE3_RUNS / "B2_route_departure_feedback_mvp_20it"),
    RunSpec("B3_feedback_mvp_20it", "phase3_static_feedback_mvp", PHASE3_RUNS / "B3_full_behavior_feedback_mvp_20it"),
)


TRIP_FIELDS = [
    "run_id",
    "source_stage",
    "person_id",
    "leg_index",
    "vehicle_id",
    "leg_departure_time_s",
    "estimated_micro_entry_time_s",
    "estimated_micro_exit_time_s",
    "mode",
    "full_route_link_count",
    "micro_segment_link_count",
    "first_micro_index",
    "last_micro_index",
    "entry_link_id",
    "exit_link_id",
    "entry_gate_type",
    "exit_gate_type",
    "uses_feedback_link",
    "uses_bottleneck_link",
    "micro_segment_freeflow_time_s",
    "full_route_distance_m",
    "micro_segment_distance_m",
    "micro_segment_links",
    "full_route_links",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=str(OUTPUT_DIR.relative_to(ROOT)))
    args = parser.parse_args()

    output_dir = rooted_path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    network = load_network()
    micro_links, feedback_links, bottleneck_links = load_micro_region_sets()
    gate_types = load_gate_types()

    summary_rows = []
    all_slice_rows: list[dict[str, str]] = []
    for spec in RUN_SPECS:
        rows, stats = extract_run(spec, network, micro_links, feedback_links, bottleneck_links, gate_types)
        write_csv(output_dir / f"{spec.run_id}_micro_region_trips.csv", TRIP_FIELDS, rows)
        write_sumo_like_routes(output_dir / f"{spec.run_id}_sumo_like_routes.rou.xml", spec, rows)
        summary_rows.append(stats)
        all_slice_rows.extend(rows)

    write_csv(output_dir / "micro_region_trip_slice_summary.csv", list(summary_rows[0].keys()), summary_rows)
    write_csv(output_dir / "all_micro_region_trips.csv", TRIP_FIELDS, all_slice_rows)
    print(f"Wrote trip-slice artifacts to {output_dir}")


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def load_network() -> dict[str, dict[str, float | str]]:
    root = ET.parse(SCENARIO / "inputs" / "network.xml").getroot()
    links: dict[str, dict[str, float | str]] = {}
    for link in root.findall("./links/link"):
        links[link.attrib["id"]] = {
            "from": link.attrib["from"],
            "to": link.attrib["to"],
            "length": float(link.attrib["length"]),
            "freespeed": float(link.attrib["freespeed"]),
        }
    return links


def load_micro_region_sets() -> tuple[set[str], set[str], set[str]]:
    micro_links: set[str] = set()
    feedback_links: set[str] = set()
    with (SCENARIO / "mapping" / "micro_region_links.csv").open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            link_id = row["matsim_link_id"]
            micro_links.add(link_id)
            if row["role"] != "downstream_exit":
                feedback_links.add(link_id)

    bottleneck_links: set[str] = set()
    with (SCENARIO / "mapping" / "bottleneck_links.csv").open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            bottleneck_links.add(row["matsim_link_id"])
    return micro_links, feedback_links, bottleneck_links


def load_gate_types() -> dict[str, str]:
    gate_types: dict[str, str] = {}
    with (SCENARIO / "mapping" / "boundary_gates.csv").open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            gate_types[row["matsim_link_id"]] = row["gate_type"]
    return gate_types


def extract_run(
    spec: RunSpec,
    network: dict[str, dict[str, float | str]],
    micro_links: set[str],
    feedback_links: set[str],
    bottleneck_links: set[str],
    gate_types: dict[str, str],
) -> tuple[list[dict[str, str]], dict[str, str]]:
    plans_path = spec.run_dir / "output_plans.xml.gz"
    if not plans_path.exists():
        raise FileNotFoundError(plans_path)

    rows: list[dict[str, str]] = []
    selected_car_legs = 0

    with gzip.open(plans_path, "rt", encoding="utf-8") as handle:
        root = ET.parse(handle).getroot()

    for person in root.findall("./person"):
        person_id = person.attrib["id"]
        selected_plan = next((plan for plan in person.findall("./plan") if plan.attrib.get("selected") == "yes"), None)
        if selected_plan is None:
            continue
        leg_index = 0
        for leg in selected_plan.findall("./leg"):
            if leg.attrib.get("mode") != "car":
                continue
            leg_index += 1
            selected_car_legs += 1
            route = leg.find("./route")
            if route is None or not route.text:
                continue
            route_links = route.text.split()
            blocks = contiguous_micro_blocks(route_links, micro_links)
            if not blocks:
                continue
            first_idx, last_idx = select_block(blocks)
            micro_segment = route_links[first_idx : last_idx + 1]
            leg_dep = parse_time(leg.attrib.get("dep_time", "00:00:00"))
            entry_time = leg_dep + route_time(route_links[:first_idx], network)
            micro_time = route_time(micro_segment, network)
            full_distance = route_distance(route_links, network)
            micro_distance = route_distance(micro_segment, network)

            rows.append(
                {
                    "run_id": spec.run_id,
                    "source_stage": spec.source_stage,
                    "person_id": person_id,
                    "leg_index": str(leg_index),
                    "vehicle_id": route.attrib.get("vehicleRefId", person_id),
                    "leg_departure_time_s": f"{leg_dep:.3f}",
                    "estimated_micro_entry_time_s": f"{entry_time:.3f}",
                    "estimated_micro_exit_time_s": f"{entry_time + micro_time:.3f}",
                    "mode": "car",
                    "full_route_link_count": str(len(route_links)),
                    "micro_segment_link_count": str(len(micro_segment)),
                    "first_micro_index": str(first_idx),
                    "last_micro_index": str(last_idx),
                    "entry_link_id": micro_segment[0],
                    "exit_link_id": micro_segment[-1],
                    "entry_gate_type": gate_types.get(micro_segment[0], "internal"),
                    "exit_gate_type": gate_types.get(micro_segment[-1], "internal"),
                    "uses_feedback_link": str(bool(set(micro_segment) & feedback_links)).lower(),
                    "uses_bottleneck_link": str(bool(set(micro_segment) & bottleneck_links)).lower(),
                    "micro_segment_freeflow_time_s": f"{micro_time:.3f}",
                    "full_route_distance_m": f"{full_distance:.3f}",
                    "micro_segment_distance_m": f"{micro_distance:.3f}",
                    "micro_segment_links": " ".join(micro_segment),
                    "full_route_links": " ".join(route_links),
                }
            )

    summary = summarize(spec, selected_car_legs, rows)
    return rows, summary


def contiguous_micro_blocks(route_links: list[str], micro_links: set[str]) -> list[tuple[int, int]]:
    blocks: list[tuple[int, int]] = []
    start: int | None = None
    for index, link_id in enumerate(route_links):
        if link_id in micro_links:
            if start is None:
                start = index
        elif start is not None:
            blocks.append((start, index - 1))
            start = None
    if start is not None:
        blocks.append((start, len(route_links) - 1))
    return blocks


def select_block(blocks: list[tuple[int, int]]) -> tuple[int, int]:
    return max(blocks, key=lambda block: (block[1] - block[0] + 1, -block[0]))


def route_time(route_links: list[str], network: dict[str, dict[str, float | str]]) -> float:
    total = 0.0
    for link_id in route_links:
        link = network.get(link_id)
        if not link:
            continue
        total += float(link["length"]) / float(link["freespeed"])
    return total


def route_distance(route_links: list[str], network: dict[str, dict[str, float | str]]) -> float:
    return sum(float(network[link_id]["length"]) for link_id in route_links if link_id in network)


def summarize(spec: RunSpec, selected_car_legs: int, rows: list[dict[str, str]]) -> dict[str, str]:
    using_feedback = [row for row in rows if row["uses_feedback_link"] == "true"]
    using_bottleneck = [row for row in rows if row["uses_bottleneck_link"] == "true"]
    micro_counts = [int(row["micro_segment_link_count"]) for row in rows]
    micro_times = [float(row["micro_segment_freeflow_time_s"]) for row in rows]
    entry_times = [float(row["estimated_micro_entry_time_s"]) for row in rows]
    unique_micro_routes = {row["micro_segment_links"] for row in rows}
    return {
        "run_id": spec.run_id,
        "source_stage": spec.source_stage,
        "selected_car_legs": str(selected_car_legs),
        "micro_region_trip_slices": str(len(rows)),
        "share_car_legs_crossing_micro_region": fmt_ratio(len(rows), selected_car_legs),
        "slices_using_feedback_links": str(len(using_feedback)),
        "slices_using_bottleneck_links": str(len(using_bottleneck)),
        "unique_micro_segment_routes": str(len(unique_micro_routes)),
        "mean_micro_segment_link_count": fmt_mean(micro_counts),
        "mean_micro_segment_freeflow_time_s": fmt_mean(micro_times),
        "first_estimated_entry_time_s": f"{min(entry_times):.3f}" if entry_times else "",
        "last_estimated_entry_time_s": f"{max(entry_times):.3f}" if entry_times else "",
    }


def write_sumo_like_routes(path: Path, spec: RunSpec, rows: list[dict[str, str]]) -> None:
    routes = ET.Element("routes")
    ET.SubElement(
        routes,
        "vType",
        {
            "id": "passenger",
            "vClass": "passenger",
            "accel": "2.6",
            "decel": "4.5",
            "sigma": "0.5",
            "length": "5.0",
            "maxSpeed": "13.89",
        },
    )
    for index, row in enumerate(sorted(rows, key=lambda item: float(item["estimated_micro_entry_time_s"]))):
        vehicle = ET.SubElement(
            routes,
            "vehicle",
            {
                "id": f"{spec.run_id}.{index:06d}.{row['person_id']}.{row['leg_index']}",
                "type": "passenger",
                "depart": row["estimated_micro_entry_time_s"],
                "departLane": "best",
                "departSpeed": "max",
            },
        )
        ET.SubElement(vehicle, "route", {"edges": row["micro_segment_links"]})

    ET.indent(ET.ElementTree(routes), space="  ")
    body = ET.tostring(routes, encoding="unicode")
    path.write_text('<?xml version="1.0" encoding="utf-8"?>\n' + body + "\n", encoding="utf-8")


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def parse_time(value: str) -> float:
    hours, minutes, seconds = value.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def fmt_ratio(numerator: int, denominator: int) -> str:
    if denominator == 0:
        return "0.000000"
    return f"{numerator / denominator:.6f}"


def fmt_mean(values: list[int] | list[float]) -> str:
    if not values:
        return ""
    return f"{statistics.fmean(values):.6f}"


if __name__ == "__main__":
    main()
