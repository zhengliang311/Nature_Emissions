"""Prepare SUMO assets for TraCI discharge-protected eco-driving v1."""

from __future__ import annotations

import argparse
import csv
import os
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

import prepare_sumo_micro_stress_test as stress


ROOT = Path(__file__).resolve().parents[2]
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
TRIP_SLICE_DIR = PHASE3 / "matsim_trip_slices"
SWEEP_DIR = PHASE3 / "sumo_micro_region_sweep_v1"
TRACI_DIR = PHASE3 / "sumo_traci_discharge_protected_v1"

B3_SOURCE_RUN_ID = "B3_baseline_20it"
DEFAULT_CELLS = ("d2_b7p0", "d3_b5p0", "d4_b3p5")


@dataclass(frozen=True)
class SpineCell:
    cell_id: str
    demand_multiplier: int
    bottleneck_speed: float


@dataclass(frozen=True)
class ControlMode:
    key: str
    accel: float
    decel: float
    sigma: float
    tau: float
    min_gap: float


ECO_MODE = ControlMode(
    key="eco_smoothing",
    accel=1.30,
    decel=4.00,
    sigma=0.25,
    tau=1.00,
    min_gap=2.00,
)
DISCHARGE_MODE = ControlMode(
    key="discharge_protected",
    accel=1.50,
    decel=4.50,
    sigma=0.50,
    tau=1.00,
    min_gap=2.00,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", default=",".join(DEFAULT_CELLS))
    parser.add_argument("--peak-begin", type=float, default=28_800.0)
    parser.add_argument("--peak-duration", type=float, default=3_600.0)
    parser.add_argument("--edge-interval", type=int, default=60)
    args = parser.parse_args()

    for directory in ("routes", "configs", "additional", "logs", "fcd"):
        (TRACI_DIR / directory).mkdir(parents=True, exist_ok=True)

    selected_cells = parse_cells(args.cells)
    if not selected_cells:
        raise SystemExit("No TraCI discharge-protected cells selected.")

    source_routes = load_source_routes(TRIP_SLICE_DIR / f"{B3_SOURCE_RUN_ID}_sumo_like_routes.rou.xml")
    manifest_rows: list[dict[str, str]] = []

    for cell in selected_cells:
        net_file = SWEEP_DIR / "nets" / f"synthetic_central_micro_region_{cell.cell_id}.net.xml"
        if not net_file.exists():
            raise SystemExit(f"Missing SUMO net for {cell.cell_id}: {net_file}")
        run_id = f"B3_protected_traci_v1_{cell.cell_id}"
        route_file = TRACI_DIR / "routes" / f"{run_id}.rou.xml"
        route_stats = write_routes(
            routes=source_routes,
            output_route=route_file,
            run_id=run_id,
            cell=cell,
            peak_begin=args.peak_begin,
            peak_duration=args.peak_duration,
        )
        write_config(
            net_file=net_file,
            route_file=route_file,
            run_id=run_id,
            edge_interval=args.edge_interval,
        )
        manifest_rows.append(
            {
                "traci_run_id": run_id,
                "source_run_id": B3_SOURCE_RUN_ID,
                "variant_key": "B3",
                "eco_strategy": "protected_traci_v1",
                "eco_strategy_label": "discharge_protected_traci_v1",
                "sweep_cell_id": cell.cell_id,
                "demand_multiplier": str(cell.demand_multiplier),
                "bottleneck_speed_mps": fmt(cell.bottleneck_speed),
                **route_stats,
                "eco_accel": fmt(ECO_MODE.accel),
                "eco_decel": fmt(ECO_MODE.decel),
                "eco_sigma": fmt(ECO_MODE.sigma),
                "eco_tau_s": fmt(ECO_MODE.tau),
                "eco_min_gap_m": fmt(ECO_MODE.min_gap),
                "discharge_accel": fmt(DISCHARGE_MODE.accel),
                "discharge_decel": fmt(DISCHARGE_MODE.decel),
                "discharge_sigma": fmt(DISCHARGE_MODE.sigma),
                "discharge_tau_s": fmt(DISCHARGE_MODE.tau),
                "discharge_min_gap_m": fmt(DISCHARGE_MODE.min_gap),
            }
        )

    write_csv(TRACI_DIR / "traci_discharge_manifest.csv", manifest_rows)
    write_control_parameters()
    write_design(args, selected_cells, manifest_rows)
    print(f"Wrote TraCI discharge-protected assets to {TRACI_DIR}")


def parse_cells(value: str) -> list[SpineCell]:
    selected = {item.strip() for item in value.split(",") if item.strip()}
    cells: list[SpineCell] = []
    for cell_id in DEFAULT_CELLS:
        if cell_id not in selected:
            continue
        demand_token, speed_token = cell_id.split("_")
        cells.append(
            SpineCell(
                cell_id=cell_id,
                demand_multiplier=int(demand_token.removeprefix("d")),
                bottleneck_speed=float(speed_token.removeprefix("b").replace("p", ".")),
            )
        )
    return cells


def load_source_routes(source_route: Path) -> list[str]:
    root = ET.parse(source_route).getroot()
    routes: list[str] = []
    for vehicle in root.findall("./vehicle"):
        route = vehicle.find("./route")
        if route is not None:
            routes.append(route.attrib["edges"])
    return routes


def write_routes(
    routes: list[str],
    output_route: Path,
    run_id: str,
    cell: SpineCell,
    peak_begin: float,
    peak_duration: float,
) -> dict[str, str]:
    expanded_routes = routes * cell.demand_multiplier
    root = ET.Element("routes")
    ET.SubElement(
        root,
        "vType",
        {
            "id": "traci_protected_passenger",
            "vClass": "passenger",
            "accel": fmt(ECO_MODE.accel),
            "decel": fmt(ECO_MODE.decel),
            "sigma": fmt(ECO_MODE.sigma),
            "tau": fmt(ECO_MODE.tau),
            "minGap": fmt(ECO_MODE.min_gap),
            "length": "5.0",
            "maxSpeed": "13.89",
        },
    )

    denominator = max(1, len(expanded_routes) - 1)
    for index, edges in enumerate(expanded_routes):
        depart = peak_begin + peak_duration * index / denominator
        vehicle = ET.SubElement(
            root,
            "vehicle",
            {
                "id": f"{run_id}.{index:06d}",
                "type": "traci_protected_passenger",
                "depart": f"{depart:.3f}",
                "departLane": "best",
                "departSpeed": "max",
            },
        )
        ET.SubElement(vehicle, "route", {"edges": edges})

    stress.write_xml(output_route, root)
    return {
        "source_vehicle_count": str(len(routes)),
        "traci_vehicle_count": str(len(expanded_routes)),
        "peak_begin_s": f"{peak_begin:.3f}",
        "peak_end_s": f"{peak_begin + peak_duration:.3f}",
        "peak_duration_s": f"{peak_duration:.3f}",
    }


def write_config(net_file: Path, route_file: Path, run_id: str, edge_interval: int) -> None:
    config_dir = TRACI_DIR / "configs"
    add_dir = TRACI_DIR / "additional"
    run_dir = PHASE3 / "runs" / f"sumo_traci_{run_id}"
    run_dir.mkdir(parents=True, exist_ok=True)

    add_file = add_dir / f"{run_id}_outputs.add.xml"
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
    stress.write_xml(add_file, additional)

    config = ET.Element("configuration")
    input_element = ET.SubElement(config, "input")
    ET.SubElement(input_element, "net-file", {"value": relative_posix(net_file, config_dir)})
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
    stress.write_xml(config_dir / f"{run_id}.sumocfg", config)


def write_control_parameters() -> None:
    rows = [
        {
            "mode": ECO_MODE.key,
            "role_condition": "all non-protected links",
            "accel": fmt(ECO_MODE.accel),
            "decel": fmt(ECO_MODE.decel),
            "sigma": fmt(ECO_MODE.sigma),
            "tau_s": fmt(ECO_MODE.tau),
            "min_gap_m": fmt(ECO_MODE.min_gap),
        },
        {
            "mode": DISCHARGE_MODE.key,
            "role_condition": "upstream_approach or bottleneck links",
            "accel": fmt(DISCHARGE_MODE.accel),
            "decel": fmt(DISCHARGE_MODE.decel),
            "sigma": fmt(DISCHARGE_MODE.sigma),
            "tau_s": fmt(DISCHARGE_MODE.tau),
            "min_gap_m": fmt(DISCHARGE_MODE.min_gap),
        },
    ]
    write_csv(TRACI_DIR / "traci_control_parameters.csv", rows)


def write_design(args: argparse.Namespace, cells: list[SpineCell], rows: list[dict[str, str]]) -> None:
    lines = [
        "# TraCI Discharge-Protected Eco-Driving v1",
        "",
        "Status: generated for a state-dependent protected-controller test.",
        "",
        "Purpose: replace the previous static `protected` proxy with a TraCI controller that changes vehicle parameters according to the currently occupied micro-region link role.",
        "",
        "Controller rule:",
        "",
        "- `upstream_approach` and `bottleneck`: use human-like discharge parameters to protect saturation flow.",
        "- all other links: use ordinary eco-smoothing parameters to reduce high-VSP exposure.",
        "",
        "Common settings:",
        "",
        f"- Source demand: `{B3_SOURCE_RUN_ID}` MATSim micro-region trip slice",
        f"- Peak window: {args.peak_begin:.0f}-{args.peak_begin + args.peak_duration:.0f} s",
        f"- edgeData interval: {args.edge_interval} s",
        "- FCD output is produced by the TraCI run script with 1-second acceleration samples.",
        "",
        "Cells:",
        "",
    ]
    for cell in cells:
        lines.append(f"- `{cell.cell_id}`: demand {cell.demand_multiplier}x, bottleneck speed {cell.bottleneck_speed:.2f} m/s")
    lines.extend(["", f"Generated SUMO runs: {len(rows)}", ""])
    (TRACI_DIR / "TRACI_DISCHARGE_PROTECTED_DESIGN.md").write_text("\n".join(lines), encoding="utf-8")


def relative_posix(target: Path, start: Path) -> str:
    return os.path.relpath(target, start=start).replace("\\", "/")


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def fmt(value: float) -> str:
    return f"{value:.3f}"


if __name__ == "__main__":
    main()
