"""Prepare SUMO micro-region stress-test routes and configs.

The stress test keeps the existing synthetic micro-region topology but creates a
controlled high-pressure case:

- compress MATSim-exported baseline micro-region demand into a one-hour peak,
- multiply the demand,
- use larger car-following headways as a discharge-capacity stressor,
- reduce bottleneck lane speed in a separate SUMO net file.
"""

from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
SUMO_ASSET = ROOT / "04_simulation_assets" / "sumo" / "synthetic_central_micro_region_v1"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
TRIP_SLICE_DIR = PHASE3 / "matsim_trip_slices"
STRESS_DIR = PHASE3 / "sumo_micro_region_stress"

BASELINE_RUN_IDS = (
    "B1_baseline_20it",
    "B2_baseline_20it",
    "B3_baseline_20it",
)

STRESS_TAG = "stress_d4_peak1h_tau2p5_gap8_bneck5"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--demand-multiplier", type=int, default=4)
    parser.add_argument("--peak-begin", type=float, default=28_800.0)
    parser.add_argument("--peak-duration", type=float, default=3_600.0)
    parser.add_argument("--tau", type=float, default=2.5)
    parser.add_argument("--min-gap", type=float, default=8.0)
    parser.add_argument("--bottleneck-speed", type=float, default=5.0)
    parser.add_argument("--internal-speed", type=float, default=8.0)
    parser.add_argument("--edge-interval", type=int, default=60)
    args = parser.parse_args()

    STRESS_DIR.mkdir(parents=True, exist_ok=True)
    (STRESS_DIR / "routes").mkdir(parents=True, exist_ok=True)
    (STRESS_DIR / "configs").mkdir(parents=True, exist_ok=True)
    (STRESS_DIR / "additional").mkdir(parents=True, exist_ok=True)

    roles = load_roles()
    stress_net = STRESS_DIR / "synthetic_central_micro_region_stress.net.xml"
    write_stress_network(
        source_net=SUMO_ASSET / "synthetic_central_micro_region.net.xml",
        output_net=stress_net,
        roles=roles,
        bottleneck_speed=args.bottleneck_speed,
        internal_speed=args.internal_speed,
    )

    manifest_rows = []
    for baseline_run_id in BASELINE_RUN_IDS:
        stress_run_id = stress_run_id_for(baseline_run_id)
        route_file = STRESS_DIR / "routes" / f"{stress_run_id}.rou.xml"
        route_stats = write_stress_routes(
            source_route=TRIP_SLICE_DIR / f"{baseline_run_id}_sumo_like_routes.rou.xml",
            output_route=route_file,
            stress_run_id=stress_run_id,
            demand_multiplier=args.demand_multiplier,
            peak_begin=args.peak_begin,
            peak_duration=args.peak_duration,
            tau=args.tau,
            min_gap=args.min_gap,
        )
        write_config(
            stress_net=stress_net,
            route_file=route_file,
            stress_run_id=stress_run_id,
            edge_interval=args.edge_interval,
        )
        manifest_rows.append(
            {
                "stress_run_id": stress_run_id,
                "source_run_id": baseline_run_id,
                **route_stats,
            }
        )

    write_csv(STRESS_DIR / "stress_manifest.csv", manifest_rows)
    write_manifest(args, manifest_rows)
    print(f"Wrote SUMO stress-test assets to {STRESS_DIR}")


def load_roles() -> dict[str, str]:
    roles: dict[str, str] = {}
    with (SCENARIO / "mapping" / "micro_region_links.csv").open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            roles[row["matsim_link_id"]] = row["role"]
    return roles


def stress_run_id_for(baseline_run_id: str) -> str:
    return f"{baseline_run_id}_{STRESS_TAG}"


def write_stress_network(
    source_net: Path,
    output_net: Path,
    roles: dict[str, str],
    bottleneck_speed: float,
    internal_speed: float,
) -> None:
    root = ET.parse(source_net).getroot()
    for edge in root.findall("./edge"):
        edge_id = edge.attrib.get("id", "")
        role = roles.get(edge_id)
        if role == "bottleneck":
            set_lane_speed(edge, bottleneck_speed)
        elif role == "internal":
            set_lane_speed(edge, internal_speed)
    ET.indent(ET.ElementTree(root), space="    ")
    output_net.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        + '<!-- Generated stress-test SUMO net; bottleneck/internal speeds reduced. -->\n'
        + ET.tostring(root, encoding="unicode")
        + "\n",
        encoding="utf-8",
    )


def set_lane_speed(edge: ET.Element, speed: float) -> None:
    for lane in edge.findall("./lane"):
        lane.set("speed", f"{speed:.2f}")


def write_stress_routes(
    source_route: Path,
    output_route: Path,
    stress_run_id: str,
    demand_multiplier: int,
    peak_begin: float,
    peak_duration: float,
    tau: float,
    min_gap: float,
) -> dict[str, str]:
    root = ET.parse(source_route).getroot()
    vehicles = root.findall("./vehicle")
    expanded_routes: list[str] = []
    for _copy in range(demand_multiplier):
        for vehicle in vehicles:
            route = vehicle.find("./route")
            if route is not None:
                expanded_routes.append(route.attrib["edges"])

    routes = ET.Element("routes")
    ET.SubElement(
        routes,
        "vType",
        {
            "id": "stress_passenger",
            "vClass": "passenger",
            "accel": "1.2",
            "decel": "3.5",
            "sigma": "0.2",
            "tau": f"{tau:.2f}",
            "minGap": f"{min_gap:.2f}",
            "length": "5.0",
            "maxSpeed": "13.89",
        },
    )

    denominator = max(1, len(expanded_routes) - 1)
    for index, edges in enumerate(expanded_routes):
        depart = peak_begin + peak_duration * index / denominator
        vehicle = ET.SubElement(
            routes,
            "vehicle",
            {
                "id": f"{stress_run_id}.{index:06d}",
                "type": "stress_passenger",
                "depart": f"{depart:.3f}",
                "departLane": "best",
                "departSpeed": "max",
            },
        )
        ET.SubElement(vehicle, "route", {"edges": edges})

    write_xml(output_route, routes)
    return {
        "source_vehicle_count": str(len(vehicles)),
        "stress_vehicle_count": str(len(expanded_routes)),
        "demand_multiplier": str(demand_multiplier),
        "peak_begin_s": f"{peak_begin:.3f}",
        "peak_end_s": f"{peak_begin + peak_duration:.3f}",
        "peak_duration_s": f"{peak_duration:.3f}",
        "tau_s": f"{tau:.3f}",
        "min_gap_m": f"{min_gap:.3f}",
    }


def write_config(
    stress_net: Path,
    route_file: Path,
    stress_run_id: str,
    edge_interval: int,
) -> None:
    config_dir = STRESS_DIR / "configs"
    add_dir = STRESS_DIR / "additional"
    run_dir = PHASE3 / "runs" / f"sumo_stress_{stress_run_id}"
    run_dir.mkdir(parents=True, exist_ok=True)

    add_file = add_dir / f"{stress_run_id}_outputs.add.xml"
    additional = ET.Element("additional")
    ET.SubElement(
        additional,
        "edgeData",
        {
            "id": f"edge_{edge_interval}s",
            "file": relative_posix(run_dir / f"edge_{edge_interval}s.xml", add_dir),
            "freq": str(edge_interval),
        },
    )
    write_xml(add_file, additional)

    config = ET.Element("configuration")
    input_element = ET.SubElement(config, "input")
    ET.SubElement(input_element, "net-file", {"value": relative_posix(stress_net, config_dir)})
    ET.SubElement(input_element, "route-files", {"value": relative_posix(route_file, config_dir)})
    ET.SubElement(input_element, "additional-files", {"value": relative_posix(add_file, config_dir)})
    output_element = ET.SubElement(config, "output")
    ET.SubElement(output_element, "tripinfo-output", {"value": relative_posix(run_dir / "tripinfo.xml", config_dir)})
    ET.SubElement(output_element, "summary-output", {"value": relative_posix(run_dir / "summary.xml", config_dir)})
    ET.SubElement(output_element, "vehroute-output", {"value": relative_posix(run_dir / "vehroute.xml", config_dir)})
    time_element = ET.SubElement(config, "time")
    ET.SubElement(time_element, "begin", {"value": "0"})
    ET.SubElement(time_element, "end", {"value": "86400"})
    processing = ET.SubElement(config, "processing")
    ET.SubElement(processing, "ignore-route-errors", {"value": "false"})
    ET.SubElement(processing, "time-to-teleport", {"value": "-1"})
    write_xml(config_dir / f"{stress_run_id}.sumocfg", config)


def write_manifest(args: argparse.Namespace, rows: list[dict[str, str]]) -> None:
    lines = [
        "# SUMO Micro-Region Stress Test",
        "",
        "Status: generated but not necessarily run.",
        "",
        "Purpose: create a measured-feedback stress case with stronger queue and capacity signals than the first mild SUMO-derived feedback batch.",
        "",
        "Design:",
        "",
        f"- Demand multiplier: {args.demand_multiplier}",
        f"- Peak window: {args.peak_begin:.0f}-{args.peak_begin + args.peak_duration:.0f} s",
        f"- Car-following tau: {args.tau:.2f} s",
        f"- Car-following minGap: {args.min_gap:.2f} m",
        f"- Bottleneck lane speed: {args.bottleneck_speed:.2f} m/s",
        f"- Internal lane speed: {args.internal_speed:.2f} m/s",
        f"- edgeData interval: {args.edge_interval} s",
        "",
        "Generated stress runs:",
        "",
    ]
    for row in rows:
        lines.append(f"- `{row['stress_run_id']}`: {row['stress_vehicle_count']} vehicles from {row['source_run_id']}")
    (STRESS_DIR / "STRESS_TEST_DESIGN.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def relative_posix(target: Path, start: Path) -> str:
    return os.path.relpath(target, start=start).replace("\\", "/")


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_xml(path: Path, root: ET.Element) -> None:
    ET.indent(ET.ElementTree(root), space="  ")
    path.write_text('<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
