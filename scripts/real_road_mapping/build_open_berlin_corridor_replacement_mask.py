from __future__ import annotations

import argparse
import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
DEFAULT_MAPPING_DIR = REPO / "04_simulation_assets" / "mapping" / "open_berlin_to_sumo_mitte"
DEFAULT_CLUSTER_DIR = (
    REPO
    / "05_experiment_runs"
    / "phase3_real_road_multi_bottleneck_smoke_v1"
    / "60333313_molkenmarkt"
)
DEFAULT_OUTPUT_DIR = REPO / "04_simulation_assets" / "mapping" / "open_berlin_corridor_replacement_masks"
WKT_NUMBER_RE = re.compile(r"[-+]?\d+(?:\.\d+)?")


@dataclass(frozen=True)
class LinkGeom:
    link_id: str
    length_m: float
    freespeed_mps: float
    capacity_veh_h: float
    lanes: float
    modes: str
    midpoint: tuple[float, float]
    points: tuple[tuple[float, float], ...]
    bearing: tuple[float, float]


@dataclass(frozen=True)
class ClusterEdge:
    edge_id: str
    cluster_role: str
    sumo_region_id: str
    protected_discharge_control: str
    points: tuple[tuple[float, float], ...]
    bearing: tuple[float, float]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mapping-dir", type=Path, default=DEFAULT_MAPPING_DIR)
    parser.add_argument("--cluster-dir", type=Path, default=DEFAULT_CLUSTER_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--anchor-link-id", default="60333313")
    parser.add_argument("--max-distance-m", type=float, default=35.0)
    parser.add_argument("--min-same-direction-cos", type=float, default=0.70)
    parser.add_argument("--near-miss-distance-m", type=float, default=80.0)
    args = parser.parse_args()

    mapping_dir = resolve(args.mapping_dir)
    cluster_dir = resolve(args.cluster_dir)
    output_dir = resolve(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    sumo_edges = read_sumo_edges(mapping_dir / "sumo_edges_inside_mitte.csv")
    matsim_links = read_matsim_links(mapping_dir / "matsim_links_inside_mitte.csv")
    cluster_edges = read_cluster_edges(cluster_dir / "cluster_definition.csv", sumo_edges)
    mask_rows, near_miss_rows = build_mask(
        matsim_links=matsim_links,
        cluster_edges=cluster_edges,
        anchor_link_id=args.anchor_link_id,
        max_distance_m=args.max_distance_m,
        min_same_direction_cos=args.min_same_direction_cos,
        near_miss_distance_m=args.near_miss_distance_m,
    )

    mask_csv = output_dir / f"{args.anchor_link_id}_corridor_replacement_mask.csv"
    near_csv = output_dir / f"{args.anchor_link_id}_corridor_replacement_near_misses.csv"
    report = output_dir / f"{args.anchor_link_id}_CORRIDOR_REPLACEMENT_MASK_REPORT.md"
    write_csv(mask_csv, mask_rows)
    write_csv(near_csv, near_miss_rows)
    write_report(report, args, cluster_edges, mask_rows, near_miss_rows, mask_csv, near_csv)
    print(f"mask_links={len(mask_rows)}")
    print(f"mask={mask_csv}")
    print(f"near_misses={near_csv}")
    print(f"report={report}")


def read_sumo_edges(path: Path) -> dict[str, LinkGeom]:
    rows: dict[str, LinkGeom] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for raw in csv.DictReader(handle):
            points = parse_wkt_points(raw["geometry_wkt"])
            rows[raw["sumo_edge_id"]] = LinkGeom(
                link_id=raw["sumo_edge_id"],
                length_m=fnum(raw["length_m"]),
                freespeed_mps=fnum(raw["speed_mps"]),
                capacity_veh_h=math.nan,
                lanes=fnum(raw["num_lanes"]),
                modes="car",
                midpoint=(fnum(raw["midpoint_x"]), fnum(raw["midpoint_y"])),
                points=points,
                bearing=bearing(points),
            )
    return rows


def read_matsim_links(path: Path) -> list[LinkGeom]:
    rows: list[LinkGeom] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for raw in csv.DictReader(handle):
            modes = raw.get("modes", "")
            if "car" not in {mode.strip() for mode in modes.split(",")}:
                continue
            points = parse_wkt_points(raw["geometry_wkt"])
            rows.append(
                LinkGeom(
                    link_id=raw["matsim_link_id"],
                    length_m=fnum(raw["length_m"]),
                    freespeed_mps=fnum(raw["freespeed"]),
                    capacity_veh_h=fnum(raw["capacity"]),
                    lanes=fnum(raw["permlanes"]),
                    modes=modes,
                    midpoint=(fnum(raw["midpoint_x"]), fnum(raw["midpoint_y"])),
                    points=points,
                    bearing=bearing(points),
                )
            )
    return rows


def read_cluster_edges(path: Path, sumo_edges: dict[str, LinkGeom]) -> list[ClusterEdge]:
    edges: list[ClusterEdge] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for raw in csv.DictReader(handle):
            edge_id = raw["sumo_edge_id"]
            if edge_id not in sumo_edges:
                raise SystemExit(f"Cluster edge {edge_id} is missing from SUMO edge table")
            sumo = sumo_edges[edge_id]
            edges.append(
                ClusterEdge(
                    edge_id=edge_id,
                    cluster_role=raw["cluster_role"],
                    sumo_region_id=role_to_region(raw["cluster_role"]),
                    protected_discharge_control=raw.get("protected_discharge_control", ""),
                    points=sumo.points,
                    bearing=sumo.bearing,
                )
            )
    return edges


def build_mask(
    matsim_links: list[LinkGeom],
    cluster_edges: list[ClusterEdge],
    anchor_link_id: str,
    max_distance_m: float,
    min_same_direction_cos: float,
    near_miss_distance_m: float,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    mask_rows: list[dict[str, str]] = []
    near_rows: list[dict[str, str]] = []
    for link in matsim_links:
        candidates = []
        for edge in cluster_edges:
            distance = point_to_polyline_distance(link.midpoint, edge.points)
            direction_cos = dot(link.bearing, edge.bearing)
            exact_id_priority = 0 if link.link_id == edge.edge_id else 1
            candidates.append((exact_id_priority, distance, -direction_cos, edge, direction_cos))
        _exact_priority, distance, _neg_cos, edge, direction_cos = min(
            candidates, key=lambda item: (item[0], item[1], item[2])
        )
        abs_direction_cos = abs(direction_cos)
        same_direction = direction_cos >= min_same_direction_cos
        within_distance = distance <= max_distance_m
        selected = within_distance and same_direction
        base_row = {
            "anchor_matsim_link_id": anchor_link_id,
            "mask_scope": "corridor_micro_region",
            "sumo_edge_id": edge.edge_id,
            "sumo_cluster_role": edge.cluster_role,
            "sumo_region_id": edge.sumo_region_id,
            "protected_discharge_control": edge.protected_discharge_control,
            "matsim_link_id": link.link_id,
            "match_distance_m": fmt(distance),
            "direction_cosine": fmt(direction_cos),
            "abs_direction_cosine": fmt(abs_direction_cos),
            "matsim_length_m": fmt(link.length_m),
            "matsim_freespeed_mps": fmt(link.freespeed_mps),
            "matsim_capacity_veh_h": fmt(link.capacity_veh_h),
            "matsim_lanes": fmt(link.lanes),
            "matsim_modes": link.modes,
            "selection_rule": f"distance<={max_distance_m:g}m and same-direction cosine>={min_same_direction_cos:g}",
        }
        if selected:
            mask_rows.append({**base_row, "match_status": "selected"})
        elif distance <= near_miss_distance_m:
            if within_distance:
                reason = "opposite_or_cross_direction"
            elif same_direction:
                reason = "same_direction_but_outside_distance"
            else:
                reason = "outside_distance_or_direction"
            near_rows.append({**base_row, "match_status": reason})

    mask_rows = sorted(mask_rows, key=lambda row: (int(role_order(row["sumo_cluster_role"])), fnum(row["match_distance_m"])))
    near_rows = sorted(near_rows, key=lambda row: (fnum(row["match_distance_m"]), row["matsim_link_id"]))
    return mask_rows, near_rows


def role_to_region(role: str) -> str:
    if role == "upstream_cluster":
        return "upstream_approach"
    if role == "target":
        return "bottleneck_core"
    if role == "downstream_cluster":
        return "downstream_context"
    return role


def role_order(role: str) -> str:
    return {"upstream_cluster": "1", "target": "2", "downstream_cluster": "3"}.get(role, "9")


def write_report(
    path: Path,
    args: argparse.Namespace,
    cluster_edges: list[ClusterEdge],
    mask_rows: list[dict[str, str]],
    near_rows: list[dict[str, str]],
    mask_csv: Path,
    near_csv: Path,
) -> None:
    by_region: dict[str, list[dict[str, str]]] = {}
    for row in mask_rows:
        by_region.setdefault(row["sumo_region_id"], []).append(row)
    total_length = sum(fnum(row["matsim_length_m"]) for row in mask_rows)
    lines = [
        "# Open Berlin Corridor Replacement Mask",
        "",
        "Status: T29 corridor/micro-region mask v1 generated.",
        "",
        "## Purpose",
        "",
        "This mask upgrades replacement-style hybrid accounting from a single anchor MATSim link to a corridor/micro-region boundary for the current `60333313` / Molkenmarkt canonical bottleneck.",
        "",
        "The mask is still an accounting boundary, not a new SUMO run. It defines which Open Berlin MATSim links should be removed from the MATSim emissions/proxy table before adding the SUMO micro-region replacement term.",
        "",
        "## Method",
        "",
        f"- anchor MATSim link: `{args.anchor_link_id}`",
        f"- max selected geometry distance: `{args.max_distance_m:g} m`",
        f"- minimum same-direction cosine: `{args.min_same_direction_cos:g}`",
        "- matching uses MATSim link midpoint distance to each route-gated SUMO cluster edge, with exact link-id matches taking priority;",
        "- links are selected only when the nearest cluster edge is both close and directionally consistent;",
        "- opposite-direction and near-distance candidates are retained in the near-miss table for QA, but excluded from the mask.",
        "",
        "## SUMO Cluster",
        "",
        "| order | SUMO edge | role | replacement region | discharge control |",
        "|---:|---|---|---|---|",
    ]
    for index, edge in enumerate(cluster_edges, start=1):
        lines.append(
            f"| {index} | `{edge.edge_id}` | `{edge.cluster_role}` | `{edge.sumo_region_id}` | `{edge.protected_discharge_control}` |"
        )
    lines.extend(
        [
            "",
            "## Selected MATSim Mask",
            "",
            f"- selected MATSim links: `{len(mask_rows)}`",
            f"- total selected MATSim length: `{total_length:.2f} m`",
            f"- near-miss QA links: `{len(near_rows)}`",
            "",
            "| region | selected links | length m | links |",
            "|---|---:|---:|---|",
        ]
    )
    for region in ("upstream_approach", "bottleneck_core", "downstream_context"):
        rows = by_region.get(region, [])
        ids = ", ".join(f"`{row['matsim_link_id']}`" for row in rows)
        length = sum(fnum(row["matsim_length_m"]) for row in rows)
        lines.append(f"| `{region}` | {len(rows)} | {length:.2f} | {ids} |")
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This mask is wider than the previous anchor-link v0 and is therefore a better boundary for hybrid accounting. It is still conservative: it keeps the direction of the SUMO route-gated micro-region and excludes opposite-direction links even when they are spatially close.",
            "",
            "The next step is to rerun replacement-style hybrid accounting with this mask. If the mask exposure remains small or unstable, the result should still be treated as an accounting/boundary diagnostic rather than final citywide emissions evidence.",
            "",
            f"Mask CSV: `{mask_csv.relative_to(REPO)}`",
            f"Near-miss QA CSV: `{near_csv.relative_to(REPO)}`",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_wkt_points(wkt: str) -> tuple[tuple[float, float], ...]:
    values = [float(value) for value in WKT_NUMBER_RE.findall(wkt)]
    return tuple(zip(values[::2], values[1::2]))


def bearing(points: tuple[tuple[float, float], ...]) -> tuple[float, float]:
    if len(points) < 2:
        return (0.0, 0.0)
    x1, y1 = points[0]
    x2, y2 = points[-1]
    dx = x2 - x1
    dy = y2 - y1
    norm = math.hypot(dx, dy)
    if norm == 0:
        return (0.0, 0.0)
    return (dx / norm, dy / norm)


def polyline_distance(
    a_points: tuple[tuple[float, float], ...],
    b_points: tuple[tuple[float, float], ...],
) -> float:
    distances = []
    for point in a_points:
        distances.append(point_to_polyline_distance(point, b_points))
    for point in b_points:
        distances.append(point_to_polyline_distance(point, a_points))
    return min(distances) if distances else math.inf


def point_to_polyline_distance(point: tuple[float, float], line: tuple[tuple[float, float], ...]) -> float:
    if len(line) == 1:
        return math.hypot(point[0] - line[0][0], point[1] - line[0][1])
    return min(point_to_segment_distance(point, start, end) for start, end in zip(line, line[1:]))


def point_to_segment_distance(
    point: tuple[float, float],
    start: tuple[float, float],
    end: tuple[float, float],
) -> float:
    px, py = point
    ax, ay = start
    bx, by = end
    dx = bx - ax
    dy = by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def dot(a: tuple[float, float], b: tuple[float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1]


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        raise SystemExit(f"No rows to write: {path}")
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def fnum(value: object) -> float:
    if value is None:
        return math.nan
    text = str(value).strip()
    if text == "":
        return math.nan
    try:
        return float(text)
    except ValueError:
        return math.nan


def fmt(value: float) -> str:
    if not math.isfinite(value):
        return ""
    return f"{value:.6f}"


def resolve(path: Path) -> Path:
    return path if path.is_absolute() else REPO / path


if __name__ == "__main__":
    main()
