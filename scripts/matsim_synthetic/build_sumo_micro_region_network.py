"""Build a minimal SUMO micro-network for the synthetic central region.

The network keeps MATSim link ids as SUMO edge ids so the exported
SUMO-like route demand can be validated and run before real MATSim-SUMO
network matching is introduced.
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
SUMO_HANDOFF_DIR = PHASE3 / "sumo_micro_region"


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
    parser.add_argument("--asset-dir", default=str(SUMO_ASSET.relative_to(ROOT)))
    parser.add_argument("--handoff-dir", default=str(SUMO_HANDOFF_DIR.relative_to(ROOT)))
    args = parser.parse_args()

    asset_dir = rooted_path(args.asset_dir)
    handoff_dir = rooted_path(args.handoff_dir)
    asset_dir.mkdir(parents=True, exist_ok=True)
    (asset_dir / "plain").mkdir(parents=True, exist_ok=True)
    handoff_dir.mkdir(parents=True, exist_ok=True)

    matsim_nodes, matsim_links = load_matsim_network()
    micro_link_rows = load_micro_links()
    micro_link_ids = [row["matsim_link_id"] for row in micro_link_rows]

    write_plain_nodes(asset_dir / "plain" / "nodes.nod.xml", matsim_nodes, matsim_links, micro_link_ids)
    write_plain_edges(asset_dir / "plain" / "edges.edg.xml", matsim_links, micro_link_rows)
    write_manifest(asset_dir, micro_link_rows)
    route_validation = validate_route_files(matsim_links, set(micro_link_ids))
    write_csv(handoff_dir / "route_validation.csv", route_validation)
    write_configs(asset_dir, handoff_dir)

    print(f"Wrote SUMO plain network to {asset_dir / 'plain'}")
    print(f"Wrote route validation to {handoff_dir / 'route_validation.csv'}")


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def load_matsim_network() -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]]:
    root = ET.parse(SCENARIO / "inputs" / "network.xml").getroot()
    nodes = {node.attrib["id"]: node.attrib for node in root.findall("./nodes/node")}
    links = {link.attrib["id"]: link.attrib for link in root.findall("./links/link")}
    return nodes, links


def load_micro_links() -> list[dict[str, str]]:
    with (SCENARIO / "mapping" / "micro_region_links.csv").open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_plain_nodes(
    path: Path,
    matsim_nodes: dict[str, dict[str, str]],
    matsim_links: dict[str, dict[str, str]],
    micro_link_ids: list[str],
) -> None:
    node_ids: set[str] = set()
    for link_id in micro_link_ids:
        link = matsim_links[link_id]
        node_ids.add(link["from"])
        node_ids.add(link["to"])

    nodes = ET.Element("nodes")
    for node_id in sorted(node_ids):
        source = matsim_nodes[node_id]
        ET.SubElement(
            nodes,
            "node",
            {
                "id": node_id,
                "x": source["x"],
                "y": source["y"],
                "type": "priority",
            },
        )
    write_xml(path, nodes)


def write_plain_edges(
    path: Path,
    matsim_links: dict[str, dict[str, str]],
    micro_link_rows: list[dict[str, str]],
) -> None:
    edges = ET.Element("edges")
    for row in micro_link_rows:
        source = matsim_links[row["matsim_link_id"]]
        ET.SubElement(
            edges,
            "edge",
            {
                "id": row["matsim_link_id"],
                "from": source["from"],
                "to": source["to"],
                "priority": edge_priority(row["role"]),
                "numLanes": source.get("permlanes", "1"),
                "speed": source["freespeed"],
            },
        )
    write_xml(path, edges)


def edge_priority(role: str) -> str:
    if role == "bottleneck":
        return "3"
    if role == "internal":
        return "2"
    return "1"


def validate_route_files(
    matsim_links: dict[str, dict[str, str]],
    micro_link_ids: set[str],
) -> list[dict[str, str]]:
    route_files = sorted(TRIP_SLICE_DIR.glob("*_sumo_like_routes.rou.xml"))
    rows: list[dict[str, str]] = []
    for route_file in route_files:
        route_count = 0
        missing_edge_routes = 0
        disconnected_routes = 0
        non_micro_edge_routes = 0
        single_edge_routes = 0
        root = ET.parse(route_file).getroot()
        for vehicle in root.findall("./vehicle"):
            route = vehicle.find("./route")
            if route is None:
                continue
            edges = route.attrib["edges"].split()
            route_count += 1
            if len(edges) == 1:
                single_edge_routes += 1
            missing_edges = [edge for edge in edges if edge not in matsim_links]
            if missing_edges:
                missing_edge_routes += 1
                continue
            if any(edge not in micro_link_ids for edge in edges):
                non_micro_edge_routes += 1
            if not is_connected(edges, matsim_links):
                disconnected_routes += 1
        rows.append(
            {
                "route_file": route_file.relative_to(ROOT).as_posix(),
                "route_count": str(route_count),
                "single_edge_routes": str(single_edge_routes),
                "missing_edge_routes": str(missing_edge_routes),
                "non_micro_edge_routes": str(non_micro_edge_routes),
                "disconnected_routes": str(disconnected_routes),
                "valid_for_micro_network": str(
                    missing_edge_routes == 0 and non_micro_edge_routes == 0 and disconnected_routes == 0
                ).lower(),
            }
        )
    return rows


def is_connected(edges: list[str], matsim_links: dict[str, dict[str, str]]) -> bool:
    for upstream, downstream in zip(edges, edges[1:]):
        if matsim_links[upstream]["to"] != matsim_links[downstream]["from"]:
            return False
    return True


def write_configs(asset_dir: Path, handoff_dir: Path) -> None:
    config_dir = handoff_dir / "configs"
    add_dir = handoff_dir / "additional"
    config_dir.mkdir(parents=True, exist_ok=True)
    add_dir.mkdir(parents=True, exist_ok=True)

    for run_id in SUMO_RUN_IDS:
        route_file = TRIP_SLICE_DIR / f"{run_id}_sumo_like_routes.rou.xml"
        run_dir = PHASE3 / "runs" / f"sumo_micro_{run_id}"
        run_dir.mkdir(parents=True, exist_ok=True)
        add_file = add_dir / f"{run_id}_outputs.add.xml"
        additional = ET.Element("additional")
        ET.SubElement(
            additional,
            "edgeData",
            {
                "id": "edge_300s",
                "file": relative_posix(run_dir / "edge_300s.xml", add_dir),
                "freq": "300",
            },
        )
        write_xml(add_file, additional)

        config = ET.Element("configuration")
        input_element = ET.SubElement(config, "input")
        ET.SubElement(
            input_element,
            "net-file",
            {"value": relative_posix(asset_dir / "synthetic_central_micro_region.net.xml", config_dir)},
        )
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
        write_xml(config_dir / f"{run_id}.sumocfg", config)


def relative_posix(target: Path, start: Path) -> str:
    return os.path.relpath(target, start=start).replace("\\", "/")


def write_manifest(asset_dir: Path, micro_link_rows: list[dict[str, str]]) -> None:
    roles: dict[str, int] = {}
    for row in micro_link_rows:
        roles[row["role"]] = roles.get(row["role"], 0) + 1
    lines = [
        "# Synthetic Central Micro-Region SUMO Network",
        "",
        "Status: plain SUMO network generated; net.xml is produced by netconvert.",
        "",
        "Purpose: minimal SUMO micro-network matching MATSim synthetic central micro-region link ids.",
        "",
        "Files:",
        "",
        "- `plain/nodes.nod.xml`",
        "- `plain/edges.edg.xml`",
        "- `synthetic_central_micro_region.net.xml`",
        "",
        "Counts:",
        "",
        f"- Micro-region directed edges: {len(micro_link_rows)}",
    ]
    for role, count in sorted(roles.items()):
        lines.append(f"- {role}: {count}")
    lines.extend(
        [
            "",
            "Build command:",
            "",
            "```powershell",
            "& 'D:\\Sumo\\bin\\netconvert.exe' --node-files .\\04_simulation_assets\\sumo\\synthetic_central_micro_region_v1\\plain\\nodes.nod.xml --edge-files .\\04_simulation_assets\\sumo\\synthetic_central_micro_region_v1\\plain\\edges.edg.xml --output-file .\\04_simulation_assets\\sumo\\synthetic_central_micro_region_v1\\synthetic_central_micro_region.net.xml",
            "```",
        ]
    )
    (asset_dir / "manifest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_xml(path: Path, root: ET.Element) -> None:
    ET.indent(ET.ElementTree(root), space="  ")
    path.write_text('<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
