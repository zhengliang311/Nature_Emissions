"""Prepare a compact SUMO demand/capacity sweep for the synthetic micro-region."""

from __future__ import annotations

import argparse
import csv
import os
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

import prepare_sumo_micro_stress_test as stress


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
SUMO_ASSET = ROOT / "04_simulation_assets" / "sumo" / "synthetic_central_micro_region_v1"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
TRIP_SLICE_DIR = PHASE3 / "matsim_trip_slices"
SWEEP_DIR = PHASE3 / "sumo_micro_region_sweep_v1"

BASELINE_RUN_IDS = {
    "B1": "B1_baseline_20it",
    "B2": "B2_baseline_20it",
    "B3": "B3_baseline_20it",
}


@dataclass(frozen=True)
class SweepCell:
    demand_multiplier: int
    bottleneck_speed: float
    internal_speed: float
    tau: float
    min_gap: float

    @property
    def cell_id(self) -> str:
        return f"d{self.demand_multiplier}_b{float_token(self.bottleneck_speed)}"

    @property
    def run_tag(self) -> str:
        return f"sweep_{self.cell_id}_tau{float_token(self.tau)}_gap{float_token(self.min_gap)}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--demand-multipliers", default="2,3,4")
    parser.add_argument("--bottleneck-speeds", default="7.0,5.0,3.5")
    parser.add_argument("--internal-speed", type=float, default=8.0)
    parser.add_argument("--peak-begin", type=float, default=28_800.0)
    parser.add_argument("--peak-duration", type=float, default=3_600.0)
    parser.add_argument("--tau", type=float, default=2.5)
    parser.add_argument("--min-gap", type=float, default=8.0)
    parser.add_argument("--edge-interval", type=int, default=60)
    args = parser.parse_args()

    for directory in ("routes", "configs", "additional", "nets"):
        (SWEEP_DIR / directory).mkdir(parents=True, exist_ok=True)

    cells = [
        SweepCell(
            demand_multiplier=demand_multiplier,
            bottleneck_speed=bottleneck_speed,
            internal_speed=args.internal_speed,
            tau=args.tau,
            min_gap=args.min_gap,
        )
        for demand_multiplier in parse_ints(args.demand_multipliers)
        for bottleneck_speed in parse_floats(args.bottleneck_speeds)
    ]

    roles = stress.load_roles()
    nets_by_cell = write_sweep_networks(cells, roles)

    manifest_rows: list[dict[str, str]] = []
    for cell in cells:
        for variant_key, baseline_run_id in BASELINE_RUN_IDS.items():
            sweep_run_id = f"{baseline_run_id}_{cell.run_tag}"
            route_file = SWEEP_DIR / "routes" / f"{sweep_run_id}.rou.xml"
            route_stats = write_sweep_routes(
                source_route=TRIP_SLICE_DIR / f"{baseline_run_id}_sumo_like_routes.rou.xml",
                output_route=route_file,
                sweep_run_id=sweep_run_id,
                cell=cell,
                peak_begin=args.peak_begin,
                peak_duration=args.peak_duration,
            )
            write_config(
                net_file=nets_by_cell[cell.cell_id],
                route_file=route_file,
                sweep_run_id=sweep_run_id,
                edge_interval=args.edge_interval,
            )
            manifest_rows.append(
                {
                    "sweep_run_id": sweep_run_id,
                    "sweep_cell_id": cell.cell_id,
                    "variant_key": variant_key,
                    "source_run_id": baseline_run_id,
                    **route_stats,
                    "bottleneck_speed_mps": fmt(cell.bottleneck_speed),
                    "internal_speed_mps": fmt(cell.internal_speed),
                    "tau_s": fmt(cell.tau),
                    "min_gap_m": fmt(cell.min_gap),
                }
            )

    write_csv(SWEEP_DIR / "sweep_manifest.csv", manifest_rows)
    write_design(args, cells, manifest_rows)
    print(f"Wrote SUMO micro-region sweep assets to {SWEEP_DIR}")


def parse_ints(value: str) -> list[int]:
    return [int(item.strip()) for item in value.split(",") if item.strip()]


def parse_floats(value: str) -> list[float]:
    return [float(item.strip()) for item in value.split(",") if item.strip()]


def float_token(value: float) -> str:
    return f"{value:.1f}".replace(".", "p")


def write_sweep_networks(cells: list[SweepCell], roles: dict[str, str]) -> dict[str, Path]:
    outputs: dict[str, Path] = {}
    for cell in cells:
        output = SWEEP_DIR / "nets" / f"synthetic_central_micro_region_{cell.cell_id}.net.xml"
        if cell.cell_id in outputs:
            continue
        stress.write_stress_network(
            source_net=SUMO_ASSET / "synthetic_central_micro_region.net.xml",
            output_net=output,
            roles=roles,
            bottleneck_speed=cell.bottleneck_speed,
            internal_speed=cell.internal_speed,
        )
        outputs[cell.cell_id] = output
    return outputs


def write_sweep_routes(
    source_route: Path,
    output_route: Path,
    sweep_run_id: str,
    cell: SweepCell,
    peak_begin: float,
    peak_duration: float,
) -> dict[str, str]:
    root = ET.parse(source_route).getroot()
    vehicles = root.findall("./vehicle")
    expanded_routes: list[str] = []
    for _copy in range(cell.demand_multiplier):
        for vehicle in vehicles:
            route = vehicle.find("./route")
            if route is not None:
                expanded_routes.append(route.attrib["edges"])

    routes = ET.Element("routes")
    ET.SubElement(
        routes,
        "vType",
        {
            "id": "sweep_passenger",
            "vClass": "passenger",
            "accel": "1.2",
            "decel": "3.5",
            "sigma": "0.2",
            "tau": fmt(cell.tau),
            "minGap": fmt(cell.min_gap),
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
                "id": f"{sweep_run_id}.{index:06d}",
                "type": "sweep_passenger",
                "depart": f"{depart:.3f}",
                "departLane": "best",
                "departSpeed": "max",
            },
        )
        ET.SubElement(vehicle, "route", {"edges": edges})

    stress.write_xml(output_route, routes)
    return {
        "source_vehicle_count": str(len(vehicles)),
        "sweep_vehicle_count": str(len(expanded_routes)),
        "demand_multiplier": str(cell.demand_multiplier),
        "peak_begin_s": f"{peak_begin:.3f}",
        "peak_end_s": f"{peak_begin + peak_duration:.3f}",
        "peak_duration_s": f"{peak_duration:.3f}",
    }


def write_config(
    net_file: Path,
    route_file: Path,
    sweep_run_id: str,
    edge_interval: int,
) -> None:
    config_dir = SWEEP_DIR / "configs"
    add_dir = SWEEP_DIR / "additional"
    run_dir = PHASE3 / "runs" / f"sumo_sweep_{sweep_run_id}"
    run_dir.mkdir(parents=True, exist_ok=True)

    add_file = add_dir / f"{sweep_run_id}_outputs.add.xml"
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
    stress.write_xml(config_dir / f"{sweep_run_id}.sumocfg", config)


def write_design(args: argparse.Namespace, cells: list[SweepCell], rows: list[dict[str, str]]) -> None:
    lines = [
        "# SUMO Micro-Region Demand/Capacity Sweep v1",
        "",
        "Status: generated but not necessarily run.",
        "",
        "Purpose: turn the single measured-feedback stress point into a compact surface over demand and bottleneck severity.",
        "",
        "Common settings:",
        "",
        f"- Peak window: {args.peak_begin:.0f}-{args.peak_begin + args.peak_duration:.0f} s",
        f"- Car-following tau: {args.tau:.2f} s",
        f"- Car-following minGap: {args.min_gap:.2f} m",
        f"- Internal lane speed: {args.internal_speed:.2f} m/s",
        f"- edgeData interval: {args.edge_interval} s",
        "",
        "Sweep cells:",
        "",
    ]
    for cell in cells:
        lines.append(
            f"- `{cell.cell_id}`: demand {cell.demand_multiplier}x, bottleneck speed {cell.bottleneck_speed:.2f} m/s"
        )
    lines.extend(["", f"Generated SUMO runs: {len(rows)}", ""])
    (SWEEP_DIR / "SWEEP_DESIGN.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def relative_posix(target: Path, start: Path) -> str:
    return os.path.relpath(target, start=start).replace("\\", "/")


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def fmt(value: float) -> str:
    return f"{value:.3f}"


if __name__ == "__main__":
    main()
