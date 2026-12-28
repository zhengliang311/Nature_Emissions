from __future__ import annotations

import argparse
import csv
import math
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

from pyproj import CRS, Transformer


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_QUEUE = ROOT / "05_experiment_runs" / "phase3_open_berlin_outside_mitte_cutout_queue_v1" / "outside_mitte_cutout_queue_v1.csv"
DEFAULT_NET = ROOT / "05_experiment_runs" / "phase3_open_berlin_outside_mitte_osm_cutout_330951949_v1" / "sumo" / "330951949_osm_derived.net.xml"
DEFAULT_OUTPUT = ROOT / "05_experiment_runs" / "phase3_open_berlin_outside_mitte_osm_cutout_330951949_v1"
WKT_NUMBER_RE = re.compile(r"[-+]?\d+(?:\.\d+)?")


def main() -> None:
    parser = argparse.ArgumentParser(description="QA an OSM-derived SUMO cutout against an Open Berlin MATSim candidate link.")
    parser.add_argument("--candidate-link-id", default="330951949#0")
    parser.add_argument("--queue", type=Path, default=DEFAULT_QUEUE)
    parser.add_argument("--sumo-net", type=Path, default=DEFAULT_NET)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--top-n", type=int, default=30)
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    candidate = read_candidate(args.queue, args.candidate_link_id)
    target_points = parse_linestring(candidate["geometry_wkt"])
    net = parse_sumo_net(args.sumo_net)
    transformer = transformer_from_sumo_location(net["location"])

    rows = []
    for edge in net["edges"]:
        epsg_points = [transformer.transform(x, y) for x, y in edge["shape_abs"]]
        distance = polyline_distance(target_points, epsg_points)
        rows.append(
            {
                "rank": 0,
                "sumo_edge_id": edge["edge_id"],
                "distance_to_matsim_link_m": distance,
                "lane_count": edge["lane_count"],
                "mean_speed_mps": edge["mean_speed_mps"],
                "edge_length_m": edge["edge_length_m"],
                "allow": edge["allow"],
                "disallow": edge["disallow"],
                "from": edge["from"],
                "to": edge["to"],
                "shape_epsg25832_wkt": linestring_wkt(epsg_points),
            }
        )
    rows.sort(key=lambda row: (row["distance_to_matsim_link_m"], -float(row["lane_count"])))
    for rank, row in enumerate(rows, start=1):
        row["rank"] = rank

    top_rows = rows[: args.top_n]
    candidate_safe_id = safe_id(args.candidate_link_id)
    write_csv(args.output_dir / f"osm_cutout_nearest_edges_to_{candidate_safe_id}.csv", format_rows(top_rows))
    write_report(args.output_dir / f"OSM_DERIVED_CUTOUT_{candidate_safe_id}_PARITY_QA_REPORT.md", candidate, args.sumo_net, net, rows)

    nearest = rows[0] if rows else {}
    print(f"candidate={args.candidate_link_id}")
    print(f"osm_edges={len(net['edges'])}")
    print(f"osm_lanes={net['lane_count']}")
    print(f"osm_tls={net['tls_count']}")
    print(f"nearest_edge={nearest.get('sumo_edge_id')}")
    print(f"nearest_distance_m={nearest.get('distance_to_matsim_link_m')}")
    print(f"output={args.output_dir}")


def read_candidate(path: Path, link_id: str) -> dict[str, str]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            if row["matsim_link_id"] == link_id:
                return row
    raise RuntimeError(f"Candidate {link_id} not found in {path}")


def parse_sumo_net(path: Path) -> dict[str, object]:
    root = ET.parse(path).getroot()
    location = root.find("location").attrib if root.find("location") is not None else {}
    edges = []
    lane_count = 0
    permission_counter: Counter[str] = Counter()
    for edge in root.findall("edge"):
        if edge.get("function"):
            continue
        lanes = edge.findall("lane")
        if not lanes:
            continue
        lane_count += len(lanes)
        shapes = []
        speeds = []
        lengths = []
        allow_values = set()
        disallow_values = set()
        for lane in lanes:
            shape = parse_shape(lane.get("shape", ""))
            if shape:
                shapes.append(shape)
            speeds.append(fnum(lane.get("speed"), 0.0))
            lengths.append(fnum(lane.get("length"), 0.0))
            allow = lane.get("allow", "")
            disallow = lane.get("disallow", "")
            allow_values.add(allow)
            disallow_values.add(disallow)
            permission_counter[f"allow={allow}|disallow={disallow}"] += 1
        shape_local = shapes[0] if shapes else []
        shape_abs = local_to_abs(shape_local, location)
        edges.append(
            {
                "edge_id": edge.get("id", ""),
                "from": edge.get("from", ""),
                "to": edge.get("to", ""),
                "lane_count": len(lanes),
                "mean_speed_mps": safe_mean(speeds),
                "edge_length_m": safe_mean(lengths),
                "allow": "|".join(sorted(allow_values)),
                "disallow": "|".join(sorted(disallow_values)),
                "shape_abs": shape_abs,
            }
        )
    return {
        "location": location,
        "edges": edges,
        "lane_count": lane_count,
        "junction_count": len(root.findall("junction")),
        "tls_count": len(root.findall("tlLogic")),
        "permission_counter": permission_counter,
    }


def transformer_from_sumo_location(location: dict[str, str]) -> Transformer:
    proj = location.get("projParameter", "")
    if not proj or proj == "!":
        raise RuntimeError(f"Cannot transform SUMO coordinates without projParameter: {location}")
    source = CRS.from_proj4(proj)
    target = CRS.from_epsg(25832)
    return Transformer.from_crs(source, target, always_xy=True)


def local_to_abs(points: list[tuple[float, float]], location: dict[str, str]) -> list[tuple[float, float]]:
    offset = location.get("netOffset", "0,0").split(",")
    offset_x = fnum(offset[0], 0.0)
    offset_y = fnum(offset[1], 0.0)
    return [(x - offset_x, y - offset_y) for x, y in points]


def parse_linestring(wkt: str) -> list[tuple[float, float]]:
    values = [float(value) for value in WKT_NUMBER_RE.findall(wkt)]
    return list(zip(values[::2], values[1::2]))


def parse_shape(shape: str) -> list[tuple[float, float]]:
    points = []
    for item in shape.split():
        if "," not in item:
            continue
        x, y = item.split(",")[:2]
        points.append((fnum(x, 0.0), fnum(y, 0.0)))
    return points


def polyline_distance(a: list[tuple[float, float]], b: list[tuple[float, float]]) -> float:
    if len(a) < 2 or len(b) < 2:
        return math.inf
    best = math.inf
    for i in range(len(a) - 1):
        for j in range(len(b) - 1):
            best = min(best, segment_distance(a[i], a[i + 1], b[j], b[j + 1]))
    return best


def segment_distance(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float], d: tuple[float, float]) -> float:
    if segments_intersect(a, b, c, d):
        return 0.0
    return min(point_segment_distance(a, c, d), point_segment_distance(b, c, d), point_segment_distance(c, a, b), point_segment_distance(d, a, b))


def point_segment_distance(p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    px, py = p
    ax, ay = a
    bx, by = b
    dx = bx - ax
    dy = by - ay
    denom = dx * dx + dy * dy
    if denom == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / denom))
    x = ax + t * dx
    y = ay + t * dy
    return math.hypot(px - x, py - y)


def segments_intersect(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float], d: tuple[float, float]) -> bool:
    def orient(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    o1 = orient(a, b, c)
    o2 = orient(a, b, d)
    o3 = orient(c, d, a)
    o4 = orient(c, d, b)
    return (o1 == 0 or o2 == 0 or o1 * o2 < 0) and (o3 == 0 or o4 == 0 or o3 * o4 < 0)


def write_report(path: Path, candidate: dict[str, str], net_file: Path, net: dict[str, object], rows: list[dict[str, object]]) -> None:
    nearest = rows[0]
    within_5 = sum(1 for row in rows if float(row["distance_to_matsim_link_m"]) <= 5.0)
    within_15 = sum(1 for row in rows if float(row["distance_to_matsim_link_m"]) <= 15.0)
    within_30 = sum(1 for row in rows if float(row["distance_to_matsim_link_m"]) <= 30.0)
    permission_summary = "; ".join(f"{key}:{value}" for key, value in net["permission_counter"].most_common(8))
    candidate_safe_id = safe_id(candidate["matsim_link_id"])
    lines = [
        f"# OSM-Derived Cutout {candidate['matsim_link_id']} Parity QA Report",
        "",
        "Status: OSM-derived SUMO cutout downloaded, converted and geometry-QA'd against the Open Berlin outside-Mitte candidate.",
        "",
        "## Candidate",
        "",
        f"- candidate: `{candidate['candidate_id']}` / `{candidate['matsim_link_id']}`",
        f"- type/name: `{candidate['bottleneck_type']}` / `{candidate.get('name', '')}`",
        f"- MATSim target geometry: `{candidate['geometry_wkt']}`",
        "",
        "## OSM/SUMO Network",
        "",
        f"- net: `{relative(net_file)}`",
        f"- ordinary edges: `{len(net['edges'])}`",
        f"- lanes: `{net['lane_count']}`",
        f"- junctions: `{net['junction_count']}`",
        f"- traffic-light logics: `{net['tls_count']}`",
        f"- lane permission summary: `{permission_summary}`",
        f"- SUMO location: `{net['location']}`",
        "",
        "## Nearest-Edge QA",
        "",
        f"- nearest OSM/SUMO edge: `{nearest['sumo_edge_id']}`",
        f"- nearest distance to MATSim target link: `{float(nearest['distance_to_matsim_link_m']):.3f} m`",
        f"- nearest edge lane count: `{nearest['lane_count']}`",
        f"- nearest edge mean speed: `{float(nearest['mean_speed_mps']):.3f} m/s`",
        f"- OSM/SUMO edges within 5 m of MATSim line: `{within_5}`",
        f"- OSM/SUMO edges within 15 m of MATSim line: `{within_15}`",
        f"- OSM/SUMO edges within 30 m of MATSim line: `{within_30}`",
        "",
        "## Interpretation",
        "",
        "The OSM-derived cutout is the preferred micro-physics asset because it carries OSM road geometry, lane counts, junctions, restrictions and traffic-light logic that the MATSim-derived skeleton cannot recover. The nearest-edge distance gate checks whether the Open Berlin MATSim bottleneck has a credible OSM/SUMO counterpart before route-gate remapping.",
        "",
        "This QA does not yet prove that the MATSim route slice can run on the OSM-derived network. The next gate is to map the MATSim-derived route-slice entry/target/exit geometry to OSM/SUMO edges, build a small routed trip set with the nearest OSM target edge, and run an OSM-derived human smoke.",
        "",
        "## Outputs",
        "",
        f"- OSM source file under `osm/` for `{candidate['matsim_link_id']}`",
        f"- SUMO net under `sumo/` for `{candidate['matsim_link_id']}`",
        f"- `osm_cutout_nearest_edges_to_{candidate_safe_id}.csv`",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def safe_id(value: str) -> str:
    return value.replace("#", "_").replace("-", "m")


def format_rows(rows: list[dict[str, object]]) -> list[dict[str, str]]:
    output = []
    for row in rows:
        output.append(
            {
                "rank": str(row["rank"]),
                "sumo_edge_id": str(row["sumo_edge_id"]),
                "distance_to_matsim_link_m": f"{float(row['distance_to_matsim_link_m']):.6f}",
                "lane_count": str(row["lane_count"]),
                "mean_speed_mps": f"{float(row['mean_speed_mps']):.6f}",
                "edge_length_m": f"{float(row['edge_length_m']):.6f}",
                "allow": str(row["allow"]),
                "disallow": str(row["disallow"]),
                "from": str(row["from"]),
                "to": str(row["to"]),
                "shape_epsg25832_wkt": str(row["shape_epsg25832_wkt"]),
            }
        )
    return output


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def linestring_wkt(points: list[tuple[float, float]]) -> str:
    return "LINESTRING(" + ", ".join(f"{x:.3f} {y:.3f}" for x, y in points) + ")"


def safe_mean(values: list[float]) -> float:
    values = [value for value in values if not math.isnan(value)]
    return sum(values) / len(values) if values else 0.0


def fnum(value: object, default: float = math.nan) -> float:
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default


def relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


if __name__ == "__main__":
    main()
