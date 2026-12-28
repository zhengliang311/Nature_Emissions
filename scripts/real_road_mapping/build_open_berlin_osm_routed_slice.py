from __future__ import annotations

import argparse
import csv
from collections import deque
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import qa_open_berlin_outside_mitte_osm_cutout as qa


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = ROOT / "05_experiment_runs" / "phase3_open_berlin_outside_mitte_osm_cutout_330951949_v1"
DEFAULT_OSM_NET = DEFAULT_OUTPUT / "sumo" / "330951949_osm_derived.net.xml"
DEFAULT_MATSIM_DERIVED_NET = ROOT / "05_experiment_runs" / "phase3_open_berlin_outside_mitte_cutout_330951949_v1" / "330951949_0_matsim_derived_cutout.net.xml"
DEFAULT_ROUTE_SLICE = ROOT / "05_experiment_runs" / "phase3_open_berlin_outside_mitte_cutout_330951949_v1" / "selected_cluster_route_slice.csv"
DEFAULT_NEAREST = DEFAULT_OUTPUT / "osm_cutout_nearest_edges_to_330951949.csv"


def main() -> None:
    parser = argparse.ArgumentParser(description="Map the MATSim-derived outside-Mitte route slice to OSM/SUMO and route it.")
    parser.add_argument("--target-matsim-link-id", default="330951949#0")
    parser.add_argument("--osm-target-edge-id", default="")
    parser.add_argument("--osm-net", type=Path, default=DEFAULT_OSM_NET)
    parser.add_argument("--matsim-derived-net", type=Path, default=DEFAULT_MATSIM_DERIVED_NET)
    parser.add_argument("--route-slice", type=Path, default=DEFAULT_ROUTE_SLICE)
    parser.add_argument("--nearest-table", type=Path, default=DEFAULT_NEAREST)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--duarouter", default="duarouter")
    parser.add_argument(
        "--route-scope",
        choices=["anchor", "local_target_window"],
        default="anchor",
        help=(
            "anchor maps MATSim route anchors to OSM and may traverse a large OSM subnetwork. "
            "local_target_window gates vehicles through the immediate target-edge micro-window."
        ),
    )
    parser.add_argument("--local-upstream-osm-edge", default="4453036#0")
    parser.add_argument("--local-downstream-osm-edge", default="1454229218#3")
    parser.add_argument(
        "--target-only-sink-osm-edge",
        default="1454229218#3",
        help=(
            "Local downstream OSM/SUMO edge used when a MATSim cutout route contains only the "
            "target link. This avoids inventing a long arbitrary destination for target-only trips."
        ),
    )
    args = parser.parse_args()

    (args.output_dir / "routes").mkdir(parents=True, exist_ok=True)
    (args.output_dir / "logs").mkdir(parents=True, exist_ok=True)

    osm_target = args.osm_target_edge_id or read_nearest_target(args.nearest_table)
    osm_edges = parse_osm_edges(args.osm_net)
    osm_connections = parse_osm_connections(args.osm_net)
    target_only_sink = resolve_target_only_sink(osm_target, args.target_only_sink_osm_edge, osm_edges, osm_connections)
    if args.route_scope == "local_target_window":
        local_upstream = resolve_required_reachable(
            args.local_upstream_osm_edge, osm_target, osm_edges, osm_connections, "local upstream"
        )
        local_downstream = resolve_required_reachable(
            osm_target, args.local_downstream_osm_edge, osm_edges, osm_connections, "local downstream"
        )
    else:
        local_upstream = args.local_upstream_osm_edge
        local_downstream = args.local_downstream_osm_edge
    matsim_edges = parse_matsim_derived_edges(args.matsim_derived_net)
    route_rows = read_csv(args.route_slice)

    needed_matsim_edges = sorted({edge for row in route_rows for edge in route_anchors(row, args.target_matsim_link_id)})
    mapping_rows = []
    edge_mapping: dict[str, str] = {}
    for edge_id in needed_matsim_edges:
        if edge_id == args.target_matsim_link_id:
            edge_mapping[edge_id] = osm_target
            distance = 0.0
        else:
            shape = matsim_edges.get(edge_id)
            if not shape:
                continue
            nearest_edge, distance = nearest_osm_edge(shape, osm_edges)
            edge_mapping[edge_id] = nearest_edge
        mapping_rows.append(
            {
                "matsim_edge_id": edge_id,
                "osm_edge_id": edge_mapping[edge_id],
                "distance_m": f"{distance:.6f}",
                "mapping_role": "target" if edge_id == args.target_matsim_link_id else "route_anchor",
            }
        )

    trips = []
    for row in route_rows:
        edges = row["route_edges"].split()
        source_matsim = choose_source(edges, args.target_matsim_link_id)
        target_matsim = choose_sink(edges, args.target_matsim_link_id)
        source_osm = edge_mapping.get(source_matsim, osm_target)
        sink_osm = edge_mapping.get(target_matsim, osm_target)
        is_target_only = source_osm == sink_osm == osm_target
        if args.route_scope == "local_target_window":
            source_osm = local_upstream if source_matsim != args.target_matsim_link_id else osm_target
            sink_osm = local_downstream
        elif source_osm == sink_osm == osm_target:
            sink_osm = target_only_sink
        trips.append(
            {
                "route_instance_id": row["route_instance_id"],
                "source_vehicle_id": row["vehicle_id"],
                "depart": row["cutout_depart_s"],
                "from": source_osm,
                "to": sink_osm,
                "via": osm_target,
                "source_matsim_edge": source_matsim,
                "sink_matsim_edge": target_matsim,
                "is_target_only": str(is_target_only).lower(),
                "route_scope": args.route_scope,
            }
        )

    suffix = "" if args.route_scope == "anchor" else f"_{args.route_scope}"
    write_csv(args.output_dir / f"osm_route_anchor_mapping{suffix}.csv", mapping_rows)
    write_csv(args.output_dir / f"osm_routed_trip_requests{suffix}.csv", trips)
    trips_file = args.output_dir / "routes" / f"selected_cluster_osm_trip_requests{suffix}.trips.xml"
    routed_file = args.output_dir / "routes" / f"selected_cluster_osm_routed_human{suffix}.rou.xml"
    write_trips_xml(trips_file, trips)
    run_duarouter(args.duarouter, args.osm_net, trips_file, routed_file, args.output_dir / "logs" / "duarouter_osm_route_slice.log")
    routed_count = count_vehicles(routed_file)

    write_report(
        args.output_dir / f"OSM_DERIVED_ROUTE_GATE_{safe_id(args.target_matsim_link_id)}_REPORT.md",
        args.target_matsim_link_id,
        osm_target,
        target_only_sink,
        args.route_scope,
        local_upstream,
        local_downstream,
        mapping_rows,
        trips,
        routed_file,
        routed_count,
    )
    print(f"osm_target_edge={osm_target}")
    print(f"route_scope={args.route_scope}")
    print(f"target_only_sink_edge={target_only_sink}")
    print(f"local_upstream_edge={local_upstream}")
    print(f"local_downstream_edge={local_downstream}")
    print(f"trip_requests={len(trips)}")
    print(f"routed_vehicles={routed_count}")
    print(f"output={args.output_dir}")


def read_nearest_target(path: Path) -> str:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        row = next(csv.DictReader(handle))
        return row["sumo_edge_id"]


def parse_osm_edges(path: Path) -> dict[str, list[tuple[float, float]]]:
    net = qa.parse_sumo_net(path)
    transformer = qa.transformer_from_sumo_location(net["location"])
    edges = {}
    for edge in net["edges"]:
        edges[edge["edge_id"]] = [transformer.transform(x, y) for x, y in edge["shape_abs"]]
    return edges


def parse_osm_connections(path: Path) -> dict[str, set[str]]:
    connections: dict[str, set[str]] = {}
    for _, elem in ET.iterparse(path, events=("end",)):
        if elem.tag == "connection":
            from_edge = elem.get("from", "")
            to_edge = elem.get("to", "")
            if from_edge and to_edge and not from_edge.startswith(":") and not to_edge.startswith(":"):
                connections.setdefault(from_edge, set()).add(to_edge)
        elem.clear()
    return connections


def parse_matsim_derived_edges(path: Path) -> dict[str, list[tuple[float, float]]]:
    root = ET.parse(path).getroot()
    location = root.find("location").attrib if root.find("location") is not None else {}
    offset = location.get("netOffset", "0,0").split(",")
    offset_x = qa.fnum(offset[0], 0.0)
    offset_y = qa.fnum(offset[1], 0.0)
    edges = {}
    for edge in root.findall("edge"):
        if edge.get("function"):
            continue
        lane = edge.find("lane")
        if lane is None:
            continue
        local = qa.parse_shape(lane.get("shape", ""))
        edges[edge.get("id", "")] = [(x - offset_x, y - offset_y) for x, y in local]
    return edges


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def route_anchors(row: dict[str, str], target: str) -> list[str]:
    edges = row["route_edges"].split()
    return [choose_source(edges, target), target, choose_sink(edges, target)]


def choose_source(edges: list[str], target: str) -> str:
    target_index = edges.index(target)
    if target_index > 0:
        return edges[0]
    return target


def choose_sink(edges: list[str], target: str) -> str:
    target_index = edges.index(target)
    if target_index + 1 < len(edges):
        return edges[-1]
    return target


def nearest_osm_edge(shape: list[tuple[float, float]], osm_edges: dict[str, list[tuple[float, float]]]) -> tuple[str, float]:
    best_id = ""
    best_distance = float("inf")
    for edge_id, osm_shape in osm_edges.items():
        distance = qa.polyline_distance(shape, osm_shape)
        if distance < best_distance:
            best_id = edge_id
            best_distance = distance
    return best_id, best_distance


def resolve_target_only_sink(
    osm_target: str,
    requested_sink: str,
    osm_edges: dict[str, list[tuple[float, float]]],
    osm_connections: dict[str, set[str]],
) -> str:
    if requested_sink and requested_sink in osm_edges and requested_sink != osm_target:
        if is_reachable(osm_target, requested_sink, osm_connections, max_depth=8):
            return requested_sink
        raise ValueError(f"target-only sink {requested_sink} is not reachable from OSM target {osm_target}")
    for candidate in sorted(osm_edges):
        if candidate != osm_target and is_reachable(osm_target, candidate, osm_connections, max_depth=3):
            return candidate
    raise ValueError(f"could not find a reachable target-only sink from OSM target {osm_target}")


def resolve_required_reachable(
    source: str,
    sink: str,
    osm_edges: dict[str, list[tuple[float, float]]],
    osm_connections: dict[str, set[str]],
    label: str,
) -> str:
    if source not in osm_edges:
        raise ValueError(f"{label} source edge {source} is not present in the OSM/SUMO net")
    if sink not in osm_edges:
        raise ValueError(f"{label} sink edge {sink} is not present in the OSM/SUMO net")
    if not is_reachable(source, sink, osm_connections, max_depth=8):
        raise ValueError(f"{label} edge pair {source}->{sink} is not reachable in the OSM/SUMO net")
    return source if label == "local upstream" else sink


def is_reachable(source: str, sink: str, connections: dict[str, set[str]], max_depth: int) -> bool:
    queue: deque[tuple[str, int]] = deque([(source, 0)])
    seen = {source}
    while queue:
        edge, depth = queue.popleft()
        if depth >= max_depth:
            continue
        for successor in connections.get(edge, set()):
            if successor == sink:
                return True
            if successor not in seen:
                seen.add(successor)
                queue.append((successor, depth + 1))
    return False


def write_trips_xml(path: Path, trips: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        handle.write('<routes xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/routes_file.xsd">\n')
        handle.write('    <vType id="DefaultVehicle" vClass="passenger" carFollowModel="Krauss" accel="2.6" decel="4.5" sigma="0.5" tau="1.0" minGap="2.5"/>\n')
        for trip in trips:
            handle.write(
                f'    <trip id="{trip["route_instance_id"]}" type="DefaultVehicle" depart="{float(trip["depart"]):.2f}" '
                f'from="{trip["from"]}" to="{trip["to"]}" via="{trip["via"]}"/>\n'
            )
        handle.write("</routes>\n")


def run_duarouter(duarouter: str, net_file: Path, trips_file: Path, routed_file: Path, log_file: Path) -> None:
    command = [
        duarouter,
        "-n",
        str(net_file),
        "-r",
        str(trips_file),
        "-o",
        str(routed_file),
        "--ignore-errors",
        "--no-step-log",
        "true",
    ]
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    log_file.write_text(
        "COMMAND\n" + " ".join(command) + "\n\nSTDOUT\n" + result.stdout + "\n\nSTDERR\n" + result.stderr,
        encoding="utf-8",
    )
    if result.returncode != 0:
        raise RuntimeError(f"duarouter failed with exit {result.returncode}; see {log_file}")


def count_vehicles(path: Path) -> int:
    count = 0
    for _, elem in ET.iterparse(path, events=("end",)):
        if elem.tag == "vehicle":
            count += 1
        elem.clear()
    return count


def write_report(
    path: Path,
    target_matsim_link_id: str,
    osm_target: str,
    target_only_sink: str,
    route_scope: str,
    local_upstream: str,
    local_downstream: str,
    mapping_rows: list[dict[str, str]],
    trips: list[dict[str, str]],
    routed_file: Path,
    routed_count: int,
) -> None:
    distances = [float(row["distance_m"]) for row in mapping_rows if row["mapping_role"] != "target"]
    target_only_count = sum(1 for trip in trips if trip.get("is_target_only") == "true")
    lines = [
        f"# OSM-Derived Route Gate {target_matsim_link_id} Report",
        "",
        "Status: OSM/SUMO route requests generated from the MATSim-derived selected route slice and routed with duarouter.",
        "",
        f"- OSM target edge: `{osm_target}`",
        f"- route scope: `{route_scope}`",
        f"- local upstream gate: `{local_upstream}`",
        f"- local downstream gate: `{local_downstream}`",
        f"- target-only local sink edge: `{target_only_sink}`",
        f"- target-only route requests repaired locally: `{target_only_count}`",
        f"- route requests: `{len(trips)}`",
        f"- routed vehicles: `{routed_count}`",
        f"- non-target anchor mappings: `{len(distances)}`",
        f"- max non-target mapping distance: `{max(distances) if distances else 0:.3f} m`",
        f"- routed route file: `{qa.relative(routed_file)}`",
        "",
        "Interpretation: this OSM-derived route-gate bridge uses nearest-edge mapping for route anchors and forces the route through the OSM target edge via `duarouter`. Target-only MATSim cutout routes are mapped to a local downstream sink instead of an arbitrary distant edge, because they do not contain enough information to define a city-scale destination. The `anchor` scope preserves broader MATSim route anchors and may expose unrelated downstream intersections; the `local_target_window` scope isolates the target-edge micro-window for clean single-bottleneck mechanism testing. It should be followed by a human SUMO smoke before any strategy comparison.",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def safe_id(value: str) -> str:
    return value.replace("#", "_").replace("-", "m")


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
