"""Prepare SUMO eco-driving strategy variants on the selected sweep spine."""

from __future__ import annotations

import argparse
import csv
import os
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

import prepare_sumo_micro_stress_test as stress
import prepare_sumo_micro_sweep as sweep


ROOT = Path(__file__).resolve().parents[2]
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
TRIP_SLICE_DIR = PHASE3 / "matsim_trip_slices"
SWEEP_DIR = PHASE3 / "sumo_micro_region_sweep_v1"
ECO_DIR = PHASE3 / "sumo_eco_variant_spine_v1"

B3_SOURCE_RUN_ID = "B3_baseline_20it"
DEFAULT_CELLS = ("d2_b7p0", "d3_b5p0", "d4_b3p5")


@dataclass(frozen=True)
class EcoStrategy:
    key: str
    label: str
    accel: float
    decel: float
    sigma: float
    tau: float
    min_gap: float
    interpretation: str


STRATEGIES = (
    EcoStrategy(
        key="human",
        label="human_baseline",
        accel=1.50,
        decel=4.50,
        sigma=0.50,
        tau=1.00,
        min_gap=2.00,
        interpretation="Reference human driver behavior.",
    ),
    EcoStrategy(
        key="ordinary",
        label="ordinary_eco_driving",
        accel=1.30,
        decel=4.00,
        sigma=0.25,
        tau=1.00,
        min_gap=2.00,
        interpretation="Mild smoothing without intentional headway expansion.",
    ),
    EcoStrategy(
        key="aggressive",
        label="aggressive_smoothing",
        accel=0.80,
        decel=3.00,
        sigma=0.10,
        tau=1.40,
        min_gap=2.00,
        interpretation="Strong smoothing with slower acceleration and longer reaction headway.",
    ),
    EcoStrategy(
        key="protected",
        label="discharge_protected_static_proxy",
        accel=1.50,
        decel=4.00,
        sigma=0.25,
        tau=1.00,
        min_gap=2.00,
        interpretation=(
            "Static proxy for discharge protection: keeps baseline discharge "
            "acceleration/headway while reducing randomness and braking harshness."
        ),
    ),
)


@dataclass(frozen=True)
class SpineCell:
    cell_id: str
    demand_multiplier: int
    bottleneck_speed: float


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", default=",".join(DEFAULT_CELLS))
    parser.add_argument("--strategies", default=",".join(strategy.key for strategy in STRATEGIES))
    parser.add_argument("--peak-begin", type=float, default=28_800.0)
    parser.add_argument("--peak-duration", type=float, default=3_600.0)
    parser.add_argument("--edge-interval", type=int, default=60)
    args = parser.parse_args()

    for directory in ("routes", "configs", "additional", "logs"):
        (ECO_DIR / directory).mkdir(parents=True, exist_ok=True)

    selected_cells = [cell for cell in parse_cells(args.cells) if cell.cell_id in set(parse_list(args.cells))]
    selected_strategies = [strategy for strategy in STRATEGIES if strategy.key in set(parse_list(args.strategies))]
    if not selected_cells:
        raise SystemExit("No eco spine cells selected.")
    if not selected_strategies:
        raise SystemExit("No eco strategies selected.")

    source_routes = load_source_routes(TRIP_SLICE_DIR / f"{B3_SOURCE_RUN_ID}_sumo_like_routes.rou.xml")
    manifest_rows: list[dict[str, str]] = []
    strategy_rows: list[dict[str, str]] = []
    for strategy in selected_strategies:
        strategy_rows.append(strategy_row(strategy))

    for cell in selected_cells:
        net_file = SWEEP_DIR / "nets" / f"synthetic_central_micro_region_{cell.cell_id}.net.xml"
        if not net_file.exists():
            raise SystemExit(f"Missing SUMO net for {cell.cell_id}: {net_file}")
        for strategy in selected_strategies:
            run_id = f"B3_{strategy.key}_{cell.cell_id}"
            route_file = ECO_DIR / "routes" / f"{run_id}.rou.xml"
            route_stats = write_routes(
                routes=source_routes,
                output_route=route_file,
                run_id=run_id,
                cell=cell,
                strategy=strategy,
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
                    "eco_run_id": run_id,
                    "source_run_id": B3_SOURCE_RUN_ID,
                    "variant_key": "B3",
                    "eco_strategy": strategy.key,
                    "eco_strategy_label": strategy.label,
                    "sweep_cell_id": cell.cell_id,
                    "demand_multiplier": str(cell.demand_multiplier),
                    "bottleneck_speed_mps": fmt(cell.bottleneck_speed),
                    **route_stats,
                    "accel": fmt(strategy.accel),
                    "decel": fmt(strategy.decel),
                    "sigma": fmt(strategy.sigma),
                    "tau_s": fmt(strategy.tau),
                    "min_gap_m": fmt(strategy.min_gap),
                }
            )

    write_csv(ECO_DIR / "eco_strategy_parameters.csv", strategy_rows)
    write_csv(ECO_DIR / "eco_variant_manifest.csv", manifest_rows)
    write_design(args, selected_cells, selected_strategies, manifest_rows)
    print(f"Wrote SUMO eco-driving strategy spine assets to {ECO_DIR}")


def parse_list(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def parse_cells(value: str) -> list[SpineCell]:
    selected = set(parse_list(value))
    cells: list[SpineCell] = []
    for cell_id in DEFAULT_CELLS:
        demand_token, speed_token = cell_id.split("_")
        demand_multiplier = int(demand_token.removeprefix("d"))
        bottleneck_speed = float(speed_token.removeprefix("b").replace("p", "."))
        if cell_id in selected:
            cells.append(SpineCell(cell_id, demand_multiplier, bottleneck_speed))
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
    strategy: EcoStrategy,
    peak_begin: float,
    peak_duration: float,
) -> dict[str, str]:
    expanded_routes = routes * cell.demand_multiplier
    root = ET.Element("routes")
    ET.SubElement(
        root,
        "vType",
        {
            "id": "eco_passenger",
            "vClass": "passenger",
            "accel": fmt(strategy.accel),
            "decel": fmt(strategy.decel),
            "sigma": fmt(strategy.sigma),
            "tau": fmt(strategy.tau),
            "minGap": fmt(strategy.min_gap),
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
                "type": "eco_passenger",
                "depart": f"{depart:.3f}",
                "departLane": "best",
                "departSpeed": "max",
            },
        )
        ET.SubElement(vehicle, "route", {"edges": edges})

    stress.write_xml(output_route, root)
    return {
        "source_vehicle_count": str(len(routes)),
        "eco_vehicle_count": str(len(expanded_routes)),
        "peak_begin_s": f"{peak_begin:.3f}",
        "peak_end_s": f"{peak_begin + peak_duration:.3f}",
        "peak_duration_s": f"{peak_duration:.3f}",
    }


def write_config(net_file: Path, route_file: Path, run_id: str, edge_interval: int) -> None:
    config_dir = ECO_DIR / "configs"
    add_dir = ECO_DIR / "additional"
    run_dir = PHASE3 / "runs" / f"sumo_eco_{run_id}"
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


def strategy_row(strategy: EcoStrategy) -> dict[str, str]:
    return {
        "eco_strategy": strategy.key,
        "eco_strategy_label": strategy.label,
        "accel": fmt(strategy.accel),
        "decel": fmt(strategy.decel),
        "sigma": fmt(strategy.sigma),
        "tau_s": fmt(strategy.tau),
        "min_gap_m": fmt(strategy.min_gap),
        "interpretation": strategy.interpretation,
    }


def write_design(
    args: argparse.Namespace,
    cells: list[SpineCell],
    strategies: list[EcoStrategy],
    rows: list[dict[str, str]],
) -> None:
    lines = [
        "# SUMO Eco-Driving Variant Spine v1",
        "",
        "Status: generated for strategy-level SUMO smoke and spine tests.",
        "",
        "Purpose: start testing whether ordinary smoothing, aggressive smoothing, and a discharge-protected proxy produce different microscopic emissions/capacity signals under the same B3 full-behavior demand slice.",
        "",
        "Important limitation: `protected` is a static proxy, not a TraCI state controller. It preserves baseline discharge acceleration and headway while reducing randomness/braking harshness. A true discharge-protected controller still needs state-dependent TraCI logic.",
        "",
        "Common settings:",
        "",
        f"- Source demand: `{B3_SOURCE_RUN_ID}` MATSim micro-region trip slice",
        f"- Peak window: {args.peak_begin:.0f}-{args.peak_begin + args.peak_duration:.0f} s",
        f"- edgeData interval: {args.edge_interval} s",
        "",
        "Cells:",
        "",
    ]
    for cell in cells:
        lines.append(f"- `{cell.cell_id}`: demand {cell.demand_multiplier}x, bottleneck speed {cell.bottleneck_speed:.2f} m/s")
    lines.extend(["", "Strategies:", ""])
    for strategy in strategies:
        lines.append(
            f"- `{strategy.key}`: accel={strategy.accel:.2f}, decel={strategy.decel:.2f}, "
            f"sigma={strategy.sigma:.2f}, tau={strategy.tau:.2f}, minGap={strategy.min_gap:.2f}. "
            f"{strategy.interpretation}"
        )
    lines.extend(["", f"Generated SUMO runs: {len(rows)}", ""])
    (ECO_DIR / "ECO_VARIANT_SPINE_DESIGN.md").write_text("\n".join(lines), encoding="utf-8")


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

