from __future__ import annotations

import argparse
import csv
import gzip
import math
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from pyproj import CRS, Transformer


DEFAULT_SUMO_NET = Path("04_simulation_assets/sumo/berlin_mitte_best/berlin.net.xml")
DEFAULT_SUMO_ROUTES = [
    Path("04_simulation_assets/sumo/berlin_mitte_best/mitte.rou.gz"),
    Path("04_simulation_assets/sumo/berlin_mitte_best/mitte_bus.rou.xml"),
]
DEFAULT_MATSIM_NETWORK = Path(
    "05_experiment_runs/phase2_matsim_open_berlin_smoke/"
    "open_berlin_v6p4_1pct_0it/berlin-v6.4.output_network.xml.gz"
)
DEFAULT_OUTPUT = Path("04_simulation_assets/mapping/open_berlin_to_sumo_mitte")


def open_text(path: Path):
    if path.suffix == ".gz":
        return gzip.open(path, "rt", encoding="utf-8")
    return path.open("rt", encoding="utf-8")


def parse_float(value: str | None, default: float = 0.0) -> float:
    if value is None:
        return default
    try:
        return float(value)
    except ValueError:
        return default


def parse_shape(shape: str | None) -> list[tuple[float, float]]:
    if not shape:
        return []
    pts = []
    for token in shape.split():
        x, y = token.split(",", 1)
        pts.append((float(x), float(y)))
    return pts


def wkt_linestring(points: list[tuple[float, float]]) -> str:
    if not points:
        return "LINESTRING EMPTY"
    coords = ", ".join(f"{x:.2f} {y:.2f}" for x, y in points)
    return f"LINESTRING ({coords})"


def route_edge_counts(route_paths: list[Path]) -> tuple[Counter[str], int]:
    counts: Counter[str] = Counter()
    route_count = 0
    for path in route_paths:
        with open_text(path) as f:
            for _event, elem in ET.iterparse(f, events=("end",)):
                if elem.tag.endswith("route"):
                    edges = elem.attrib.get("edges")
                    if edges:
                        route_count += 1
                        counts.update(e for e in edges.split() if e and not e.startswith(":"))
                elem.clear()
    return counts, route_count


def read_sumo_location(net_path: Path) -> tuple[tuple[float, float], str, str]:
    with net_path.open("rb") as f:
        for _event, elem in ET.iterparse(f, events=("end",)):
            if elem.tag == "location":
                offset = elem.attrib["netOffset"]
                off_x, off_y = [float(v) for v in offset.split(",")]
                return (off_x, off_y), elem.attrib["projParameter"], elem.attrib["origBoundary"]
            elem.clear()
    raise RuntimeError("SUMO <location> element not found")


def transform_sumo_points(
    points: list[tuple[float, float]],
    net_offset: tuple[float, float],
    transformer: Transformer,
) -> list[tuple[float, float]]:
    off_x, off_y = net_offset
    transformed = []
    for x, y in points:
        raw_x = x - off_x
        raw_y = y - off_y
        mx, my = transformer.transform(raw_x, raw_y)
        transformed.append((mx, my))
    return transformed


def parse_sumo_edges(
    net_path: Path,
    counts: Counter[str],
    net_offset: tuple[float, float],
    transformer: Transformer,
) -> list[dict[str, object]]:
    rows = []
    active = set(counts)
    with net_path.open("rb") as f:
        for _event, elem in ET.iterparse(f, events=("end",)):
            if elem.tag == "lane":
                continue
            if elem.tag != "edge":
                elem.clear()
                continue
            edge_id = elem.attrib.get("id", "")
            if edge_id not in active or elem.attrib.get("function") == "internal":
                elem.clear()
                continue

            lanes = [child for child in elem if child.tag == "lane"]
            lane = lanes[0] if lanes else None
            shape = elem.attrib.get("shape") or (lane.attrib.get("shape") if lane is not None else None)
            pts = transform_sumo_points(parse_shape(shape), net_offset, transformer)
            if not pts:
                elem.clear()
                continue
            mid_x = sum(x for x, _y in pts) / len(pts)
            mid_y = sum(y for _x, y in pts) / len(pts)
            rows.append(
                {
                    "sumo_edge_id": edge_id,
                    "route_count": counts[edge_id],
                    "from_junction": elem.attrib.get("from", ""),
                    "to_junction": elem.attrib.get("to", ""),
                    "length_m": parse_float(lane.attrib.get("length") if lane is not None else None),
                    "speed_mps": parse_float(lane.attrib.get("speed") if lane is not None else None),
                    "num_lanes": len(lanes),
                    "midpoint_x": mid_x,
                    "midpoint_y": mid_y,
                    "geometry_wkt": wkt_linestring(pts),
                    "inside_micro_region": 1,
                }
            )
            elem.clear()
    return rows


def bbox(rows: list[dict[str, object]], buffer_m: float) -> tuple[float, float, float, float]:
    xs = [float(r["midpoint_x"]) for r in rows]
    ys = [float(r["midpoint_y"]) for r in rows]
    return min(xs) - buffer_m, min(ys) - buffer_m, max(xs) + buffer_m, max(ys) + buffer_m


def parse_matsim_links(network_path: Path, region_bbox: tuple[float, float, float, float]) -> list[dict[str, object]]:
    min_x, min_y, max_x, max_y = region_bbox
    nodes: dict[str, tuple[float, float]] = {}
    links = []

    with gzip.open(network_path, "rt", encoding="utf-8") as f:
        for _event, elem in ET.iterparse(f, events=("end",)):
            if elem.tag == "node":
                nodes[elem.attrib["id"]] = (float(elem.attrib["x"]), float(elem.attrib["y"]))
            elif elem.tag == "link":
                from_id = elem.attrib.get("from")
                to_id = elem.attrib.get("to")
                if from_id not in nodes or to_id not in nodes:
                    elem.clear()
                    continue
                x1, y1 = nodes[from_id]
                x2, y2 = nodes[to_id]
                mid_x = (x1 + x2) / 2
                mid_y = (y1 + y2) / 2
                if min_x <= mid_x <= max_x and min_y <= mid_y <= max_y:
                    links.append(
                        {
                            "matsim_link_id": elem.attrib.get("id", ""),
                            "from_node": from_id,
                            "to_node": to_id,
                            "length_m": elem.attrib.get("length", ""),
                            "capacity": elem.attrib.get("capacity", ""),
                            "freespeed": elem.attrib.get("freespeed", ""),
                            "permlanes": elem.attrib.get("permlanes", ""),
                            "modes": elem.attrib.get("modes", ""),
                            "midpoint_x": mid_x,
                            "midpoint_y": mid_y,
                            "geometry_wkt": wkt_linestring([(x1, y1), (x2, y2)]),
                            "inside_micro_region": 1,
                        }
                    )
            elem.clear()
    return links


def nearest_matsim_link(
    x: float, y: float, matsim_links: list[dict[str, object]]
) -> tuple[str, float]:
    road_links = [
        row
        for row in matsim_links
        if "car" in str(row.get("modes", "")) or "truck" in str(row.get("modes", ""))
    ]
    candidates = road_links if road_links else matsim_links
    best_id = ""
    best_dist = math.inf
    for row in candidates:
        dx = float(row["midpoint_x"]) - x
        dy = float(row["midpoint_y"]) - y
        dist = math.hypot(dx, dy)
        if dist < best_dist:
            best_id = str(row["matsim_link_id"])
            best_dist = dist
    return best_id, best_dist


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def boundary_rows(
    sumo_edges: list[dict[str, object]],
    matsim_links: list[dict[str, object]],
    region_bbox: tuple[float, float, float, float],
    margin_m: float,
    limit: int,
) -> list[dict[str, object]]:
    min_x, min_y, max_x, max_y = region_bbox
    candidates = []
    for row in sumo_edges:
        x = float(row["midpoint_x"])
        y = float(row["midpoint_y"])
        sides = [
            ("west", abs(x - min_x)),
            ("east", abs(x - max_x)),
            ("south", abs(y - min_y)),
            ("north", abs(y - max_y)),
        ]
        side, dist_to_boundary = min(sides, key=lambda item: item[1])
        if dist_to_boundary <= margin_m:
            link_id, dist = nearest_matsim_link(x, y, matsim_links)
            candidates.append(
                {
                    "gate_id": f"gate_{len(candidates) + 1:03d}",
                    "direction": side,
                    "sumo_edge_id": row["sumo_edge_id"],
                    "matsim_link_id": link_id,
                    "matching_distance_m": f"{dist:.2f}",
                    "matching_confidence": "low_preliminary" if dist > 100 else "medium_preliminary",
                    "route_count": row["route_count"],
                    "notes": "boundary inferred from SUMO route-footprint bbox; requires geometry QA",
                }
            )
    candidates.sort(key=lambda r: int(r["route_count"]), reverse=True)
    return candidates[:limit]


def bottleneck_rows(
    sumo_edges: list[dict[str, object]],
    matsim_links: list[dict[str, object]],
    limit: int,
) -> list[dict[str, object]]:
    rows = []
    for row in sumo_edges:
        lanes = max(1, int(row["num_lanes"]))
        speed = max(0.1, float(row["speed_mps"]))
        exposure = int(row["route_count"])
        score = exposure / (lanes * speed)
        link_id, dist = nearest_matsim_link(float(row["midpoint_x"]), float(row["midpoint_y"]), matsim_links)
        rows.append(
            {
                "candidate_id": f"bn_{len(rows) + 1:04d}",
                "sumo_edge_id": row["sumo_edge_id"],
                "nearest_matsim_link_id": link_id,
                "matching_distance_m": f"{dist:.2f}",
                "flow_score": exposure,
                "delay_score": "",
                "spillback_score": "",
                "screening_score": f"{score:.6f}",
                "selected_for_smoke": 0,
                "notes": "first-pass score = route_count / (speed * lanes); replace with observed delay/spillback after real run",
            }
        )
    rows.sort(key=lambda r: float(r["screening_score"]), reverse=True)
    for idx, row in enumerate(rows[:limit], start=1):
        row["candidate_id"] = f"bn_{idx:04d}"
    return rows[:limit]


def write_notes(
    out_dir: Path,
    route_count: int,
    active_edge_count: int,
    sumo_rows: list[dict[str, object]],
    matsim_rows: list[dict[str, object]],
    region_bbox: tuple[float, float, float, float],
    orig_boundary: str,
    sumo_proj: str,
) -> None:
    min_x, min_y, max_x, max_y = region_bbox
    to_wgs84 = Transformer.from_crs("EPSG:25832", "EPSG:4326", always_xy=True)
    west, south = to_wgs84.transform(min_x, min_y)
    east, north = to_wgs84.transform(max_x, max_y)

    (out_dir / "coordinate_system_notes.md").write_text(
        "\n".join(
            [
                "# Coordinate System Notes",
                "",
                "Status: first-pass coordinate alignment for Open Berlin to SUMO Berlin-Mitte mapping.",
                "",
                "Open Berlin emitted MATSim network CRS:",
                "",
                "```text",
                "EPSG:25832",
                "```",
                "",
                "SUMO net location:",
                "",
                "```text",
                f"projParameter={sumo_proj}",
                f"origBoundary={orig_boundary}",
                "```",
                "",
                "The mapping script transforms SUMO network coordinates by removing SUMO `netOffset`, interpreting the result in the SUMO UTM Zone 33 WGS84 projection, then transforming to MATSim EPSG:25832.",
                "",
                "This is suitable for first-pass candidate screening. Final boundary gates still require visual QA or a stricter geometry matcher.",
                "",
            ]
        ),
        encoding="utf-8",
    )

    (out_dir / "micro_region_definition.md").write_text(
        "\n".join(
            [
                "# Open Berlin To SUMO Berlin-Mitte Micro-Region Definition",
                "",
                "Status: first-pass footprint from local Berlin-Mitte SUMO route assets.",
                "",
                "Definition used in this version:",
                "",
                "```text",
                "micro_region = transformed footprint of SUMO edges used by mitte.rou.gz and mitte_bus.rou.xml",
                "buffer = 250 m around transformed active-edge midpoints",
                "```",
                "",
                "This is not yet the final publication micro-region. It is a reproducible engineering footprint for matching Open Berlin links to the local SUMO cutout.",
                "",
                "EPSG:25832 bounding box:",
                "",
                "```text",
                f"min_x={min_x:.2f}",
                f"min_y={min_y:.2f}",
                f"max_x={max_x:.2f}",
                f"max_y={max_y:.2f}",
                "```",
                "",
                "Approximate WGS84 bounding box:",
                "",
                "```text",
                f"west={west:.6f}",
                f"south={south:.6f}",
                f"east={east:.6f}",
                f"north={north:.6f}",
                "```",
                "",
                "Current counts:",
                "",
                f"- SUMO route records parsed: {route_count}",
                f"- active SUMO edges with geometry: {len(sumo_rows)} / {active_edge_count}",
                f"- Open Berlin MATSim links inside first-pass bbox: {len(matsim_rows)}",
                "",
            ]
        ),
        encoding="utf-8",
    )

    (out_dir / "mapping_validation_report.md").write_text(
        "\n".join(
            [
                "# Mapping Validation Report",
                "",
                "Status: skeleton plus first-pass coordinate screening.",
                "",
                "What passed:",
                "",
                "- Open Berlin MATSim network and SUMO Berlin-Mitte route footprint can be placed in a common EPSG:25832 coordinate frame.",
                "- The script generated candidate SUMO edges, MATSim links, boundary gates, and bottleneck rows.",
                "- Nearest MATSim matches prioritize `car`/`truck` links to avoid snapping SUMO road edges to PT-only links.",
                "- The output is reproducible from local-only raw assets and tracked script/config notes.",
                "",
                "What is not yet validated:",
                "",
                "- nearest-link matches are geometric proximity only, not topology-aware conflation;",
                "- boundary gate directions are inferred from a bounding box, not from route entry/exit events;",
                "- bottleneck candidates use exposure and static speed/lane metadata, not observed Open Berlin delay or SUMO spillback;",
                "- no visual overlay has been checked yet.",
                "",
                "Next validation step:",
                "",
                "Run a small geometry QA pass: plot transformed SUMO edges and selected MATSim links, then manually inspect the top boundary gates and bottleneck candidates before any coupled experiment.",
                "",
            ]
        ),
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sumo-net", type=Path, default=DEFAULT_SUMO_NET)
    parser.add_argument("--sumo-route", type=Path, action="append", dest="sumo_routes")
    parser.add_argument("--matsim-network", type=Path, default=DEFAULT_MATSIM_NETWORK)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--buffer-m", type=float, default=250.0)
    parser.add_argument("--boundary-margin-m", type=float, default=750.0)
    parser.add_argument("--boundary-limit", type=int, default=100)
    parser.add_argument("--bottleneck-limit", type=int, default=100)
    args = parser.parse_args()

    route_paths = args.sumo_routes if args.sumo_routes else DEFAULT_SUMO_ROUTES
    args.output.mkdir(parents=True, exist_ok=True)

    counts, route_count = route_edge_counts(route_paths)
    net_offset, sumo_proj, orig_boundary = read_sumo_location(args.sumo_net)
    transformer = Transformer.from_crs(CRS.from_proj4(sumo_proj), "EPSG:25832", always_xy=True)
    sumo_rows = parse_sumo_edges(args.sumo_net, counts, net_offset, transformer)
    region_bbox = bbox(sumo_rows, args.buffer_m)
    matsim_rows = parse_matsim_links(args.matsim_network, region_bbox)

    sumo_rows.sort(key=lambda r: int(r["route_count"]), reverse=True)
    matsim_rows.sort(key=lambda r: str(r["matsim_link_id"]))

    write_csv(
        args.output / "sumo_edges_inside_mitte.csv",
        sumo_rows,
        [
            "sumo_edge_id",
            "route_count",
            "from_junction",
            "to_junction",
            "length_m",
            "speed_mps",
            "num_lanes",
            "midpoint_x",
            "midpoint_y",
            "geometry_wkt",
            "inside_micro_region",
        ],
    )
    write_csv(
        args.output / "matsim_links_inside_mitte.csv",
        matsim_rows,
        [
            "matsim_link_id",
            "from_node",
            "to_node",
            "length_m",
            "capacity",
            "freespeed",
            "permlanes",
            "modes",
            "midpoint_x",
            "midpoint_y",
            "geometry_wkt",
            "inside_micro_region",
        ],
    )

    gates = boundary_rows(sumo_rows, matsim_rows, region_bbox, args.boundary_margin_m, args.boundary_limit)
    write_csv(
        args.output / "boundary_gates.csv",
        gates,
        [
            "gate_id",
            "direction",
            "sumo_edge_id",
            "matsim_link_id",
            "matching_distance_m",
            "matching_confidence",
            "route_count",
            "notes",
        ],
    )

    bottlenecks = bottleneck_rows(sumo_rows, matsim_rows, args.bottleneck_limit)
    write_csv(
        args.output / "bottleneck_candidates.csv",
        bottlenecks,
        [
            "candidate_id",
            "sumo_edge_id",
            "nearest_matsim_link_id",
            "matching_distance_m",
            "flow_score",
            "delay_score",
            "spillback_score",
            "screening_score",
            "selected_for_smoke",
            "notes",
        ],
    )

    write_notes(
        args.output,
        route_count,
        len(counts),
        sumo_rows,
        matsim_rows,
        region_bbox,
        orig_boundary,
        sumo_proj,
    )

    print(f"route_records={route_count}")
    print(f"active_sumo_edges_with_geometry={len(sumo_rows)}")
    print(f"matsim_links_inside_bbox={len(matsim_rows)}")
    print(f"output={args.output}")


if __name__ == "__main__":
    main()
