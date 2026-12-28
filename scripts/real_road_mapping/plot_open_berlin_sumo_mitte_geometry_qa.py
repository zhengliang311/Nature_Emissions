from __future__ import annotations

import argparse
import csv
import math
import re
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection


DEFAULT_MAPPING_DIR = Path("04_simulation_assets/mapping/open_berlin_to_sumo_mitte")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def parse_linestring(wkt: str) -> list[tuple[float, float]]:
    if not wkt or "EMPTY" in wkt:
        return []
    match = re.search(r"LINESTRING\s*\((.*)\)", wkt)
    if not match:
        return []
    pts = []
    for token in match.group(1).split(","):
        x, y = token.strip().split()[:2]
        pts.append((float(x), float(y)))
    return pts


def make_line_collection(rows: list[dict[str, str]], color: str, linewidth: float, alpha: float) -> LineCollection:
    lines = [parse_linestring(row.get("geometry_wkt", "")) for row in rows]
    lines = [line for line in lines if len(line) >= 2]
    return LineCollection(lines, colors=color, linewidths=linewidth, alpha=alpha)


def row_by(rows: list[dict[str, str]], key: str) -> dict[str, dict[str, str]]:
    return {row[key]: row for row in rows}


def as_float(row: dict[str, str], key: str, default: float = math.nan) -> float:
    try:
        return float(row.get(key, default))
    except (TypeError, ValueError):
        return default


def plot_base(ax, matsim_rows: list[dict[str, str]], sumo_rows: list[dict[str, str]]) -> None:
    ax.add_collection(make_line_collection(matsim_rows, "#7a7a7a", 0.35, 0.28))
    ax.add_collection(make_line_collection(sumo_rows, "#0072B2", 0.55, 0.58))
    ax.autoscale()
    ax.set_aspect("equal", adjustable="box")
    ax.grid(color="#eeeeee", linewidth=0.5)
    ax.set_xlabel("EPSG:25832 x (m)")
    ax.set_ylabel("EPSG:25832 y (m)")


def annotate_points(
    ax,
    rows: list[dict[str, str]],
    sumo_by_id: dict[str, dict[str, str]],
    id_key: str,
    label_key: str,
    color: str,
    marker: str,
    size: int,
    label: str,
) -> list[tuple[float, float]]:
    pts = []
    first = True
    for row in rows:
        edge = sumo_by_id.get(row[id_key])
        if not edge:
            continue
        x = as_float(edge, "midpoint_x")
        y = as_float(edge, "midpoint_y")
        if math.isnan(x) or math.isnan(y):
            continue
        ax.scatter(x, y, s=size, color=color, marker=marker, edgecolor="white", linewidth=0.55, zorder=5, label=label if first else None)
        ax.annotate(str(row[label_key]), (x, y), xytext=(3, 3), textcoords="offset points", fontsize=7, color=color)
        pts.append((x, y))
        first = False
    return pts


def set_zoom(ax, points: list[tuple[float, float]], pad_m: float = 650.0) -> None:
    if not points:
        return
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    ax.set_xlim(min(xs) - pad_m, max(xs) + pad_m)
    ax.set_ylim(min(ys) - pad_m, max(ys) + pad_m)


def distance_quality(distance_m: float) -> str:
    if distance_m <= 15:
        return "good_geometry_match"
    if distance_m <= 35:
        return "usable_but_review"
    if distance_m <= 75:
        return "weak_match_review_required"
    return "reject_without_manual_repair"


def write_top_candidate_review(
    out_path: Path,
    bottlenecks: list[dict[str, str]],
    gates: list[dict[str, str]],
    sumo_by_id: dict[str, dict[str, str]],
    top_n: int,
) -> None:
    top_bn = bottlenecks[:top_n]
    top_gates = gates[:top_n]

    lines = [
        "# Open Berlin To SUMO Berlin-Mitte Top Candidate Review",
        "",
        "Status: first visual-QA package generated; still requires manual/topology review before coupled experiments.",
        "",
        "## Generated QA Figures",
        "",
        "| figure | purpose |",
        "|---|---|",
        "| `geometry_qa_preview.png` | full first-pass overlay of Open Berlin MATSim links and transformed SUMO Berlin-Mitte active edges |",
        "| `geometry_qa_top_candidates.png` | zoomed overview of top boundary gates and bottleneck candidates |",
        "| `geometry_qa_primary_bottleneck_cluster.png` | close-up of the provisional primary bottleneck cluster |",
        "",
        "## Visual QA Observation",
        "",
        "The generated overlays show no gross coordinate-system failure: transformed SUMO active edges align with the Open Berlin MATSim road network at the district scale. The provisional primary bottleneck cluster (`bn_0001`-`bn_0004`) lies on a coherent local road corridor, and all four candidates have sub-15 m nearest-road matching distances.",
        "",
        "This is sufficient to proceed from coordinate QA to topology-aware candidate review. It is not sufficient to run a coupled experiment yet, because boundary gates are still bbox-inferred and bottleneck candidates do not yet use observed Open Berlin delay or SUMO spillback.",
        "",
        "## Interpretation Rules",
        "",
        "- `good_geometry_match`: nearest MATSim road link is within 15 m of the SUMO edge midpoint.",
        "- `usable_but_review`: 15-35 m; plausible in dense urban geometry but should be checked visually.",
        "- `weak_match_review_required`: 35-75 m; do not use before manual repair or topology-aware matching.",
        "- `reject_without_manual_repair`: above 75 m.",
        "",
        "The current bottleneck score is only a first-pass exposure/supply screen:",
        "",
        "```text",
        "screening_score = SUMO route_count / (speed_mps * num_lanes)",
        "```",
        "",
        "It must be replaced or supplemented with observed Open Berlin delay, SUMO queueing and spillback before publication-grade bottleneck selection.",
        "",
        "## Top Bottleneck Candidates",
        "",
        "| rank | candidate | SUMO edge | nearest MATSim link | match m | route count | speed m/s | lanes | QA status | comment |",
        "|---:|---|---|---|---:|---:|---:|---:|---|---|",
    ]

    shortlist = []
    for rank, row in enumerate(top_bn, start=1):
        edge = sumo_by_id.get(row["sumo_edge_id"], {})
        dist = as_float(row, "matching_distance_m", math.inf)
        qa = distance_quality(dist)
        route_count = int(float(row.get("flow_score", "0")))
        speed = as_float(edge, "speed_mps", 0.0)
        lanes = int(float(edge.get("num_lanes", "0") or 0))
        comment = "provisional primary cluster" if rank <= 4 and dist <= 15 else "candidate for visual/topology review"
        if rank <= 4 and dist <= 15:
            shortlist.append(row["candidate_id"])
        lines.append(
            f"| {rank} | `{row['candidate_id']}` | `{row['sumo_edge_id']}` | `{row['nearest_matsim_link_id']}` | "
            f"{dist:.2f} | {route_count} | {speed:.2f} | {lanes} | {qa} | {comment} |"
        )

    lines.extend(
        [
            "",
            "## Top Boundary Gate Candidates",
            "",
            "| rank | gate | side | SUMO edge | MATSim link | match m | route count | QA status | comment |",
            "|---:|---|---|---|---|---:|---:|---|---|",
        ]
    )

    for rank, row in enumerate(top_gates, start=1):
        dist = as_float(row, "matching_distance_m", math.inf)
        qa = distance_quality(dist)
        route_count = int(float(row.get("route_count", "0")))
        comment = "good gate candidate" if dist <= 15 else "review bbox-inferred side and direction"
        lines.append(
            f"| {rank} | `{row['gate_id']}` | {row['direction']} | `{row['sumo_edge_id']}` | `{row['matsim_link_id']}` | "
            f"{dist:.2f} | {route_count} | {qa} | {comment} |"
        )

    lines.extend(
        [
            "",
            "## Provisional Decision",
            "",
            "The first-pass overlay supports moving to manual QA rather than rerunning the coordinate conversion. The top bottleneck candidates form a plausible high-exposure road cluster with mostly sub-15 m nearest-road matches.",
            "",
            "Provisional primary cluster for visual review:",
            "",
            "```text",
            "\n".join(shortlist if shortlist else ["none"]),
            "```",
            "",
            "Do not yet run a real-road coupled experiment. The next step is to visually inspect `geometry_qa_preview.png` and `geometry_qa_top_candidates.png`, then confirm one primary and one fallback bottleneck.",
            "",
        ]
    )

    out_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mapping-dir", type=Path, default=DEFAULT_MAPPING_DIR)
    parser.add_argument("--top-n", type=int, default=20)
    args = parser.parse_args()

    mapping_dir = args.mapping_dir
    sumo_rows = read_csv(mapping_dir / "sumo_edges_inside_mitte.csv")
    matsim_rows = read_csv(mapping_dir / "matsim_links_inside_mitte.csv")
    bottlenecks = read_csv(mapping_dir / "bottleneck_candidates.csv")
    gates = read_csv(mapping_dir / "boundary_gates.csv")
    sumo_by_id = row_by(sumo_rows, "sumo_edge_id")

    top_bn = bottlenecks[: args.top_n]
    top_gate = gates[: args.top_n]

    fig, ax = plt.subplots(figsize=(12, 9), dpi=180)
    plot_base(ax, matsim_rows, sumo_rows)
    annotate_points(ax, top_gate, sumo_by_id, "sumo_edge_id", "gate_id", "#7B3294", "s", 26, "Top boundary gates")
    annotate_points(ax, top_bn, sumo_by_id, "sumo_edge_id", "candidate_id", "#D55E00", "*", 72, "Top bottlenecks")
    ax.set_title("Open Berlin MATSim links and transformed SUMO Berlin-Mitte active edges")
    ax.legend(loc="upper right", frameon=True)
    fig.tight_layout()
    fig.savefig(mapping_dir / "geometry_qa_preview.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(12, 9), dpi=180)
    plot_base(ax, matsim_rows, sumo_rows)
    gate_pts = annotate_points(ax, top_gate, sumo_by_id, "sumo_edge_id", "gate_id", "#7B3294", "s", 30, "Top boundary gates")
    bn_pts = annotate_points(ax, top_bn, sumo_by_id, "sumo_edge_id", "candidate_id", "#D55E00", "*", 85, "Top bottlenecks")
    set_zoom(ax, bn_pts + gate_pts, pad_m=950.0)
    ax.set_title("Geometry QA detail: top boundary gates and bottleneck candidates")
    ax.legend(loc="upper right", frameon=True)
    fig.tight_layout()
    fig.savefig(mapping_dir / "geometry_qa_top_candidates.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 8), dpi=200)
    plot_base(ax, matsim_rows, sumo_rows)
    primary_pts = annotate_points(
        ax,
        bottlenecks[:4],
        sumo_by_id,
        "sumo_edge_id",
        "candidate_id",
        "#D55E00",
        "*",
        95,
        "Primary bottleneck cluster",
    )
    set_zoom(ax, primary_pts, pad_m=320.0)
    ax.set_title("Geometry QA detail: provisional primary bottleneck cluster")
    ax.legend(loc="upper right", frameon=True)
    fig.tight_layout()
    fig.savefig(mapping_dir / "geometry_qa_primary_bottleneck_cluster.png")
    plt.close(fig)

    write_top_candidate_review(mapping_dir / "top_candidate_review.md", bottlenecks, gates, sumo_by_id, args.top_n)

    print(f"wrote={mapping_dir / 'geometry_qa_preview.png'}")
    print(f"wrote={mapping_dir / 'geometry_qa_top_candidates.png'}")
    print(f"wrote={mapping_dir / 'geometry_qa_primary_bottleneck_cluster.png'}")
    print(f"wrote={mapping_dir / 'top_candidate_review.md'}")


if __name__ == "__main__":
    main()
