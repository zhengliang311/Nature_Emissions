from __future__ import annotations

import argparse
import csv
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

try:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection

    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


DEFAULT_CENSUS_DIR = Path("04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census")
DEFAULT_MAPPING_DIR = Path("04_simulation_assets/mapping/open_berlin_to_sumo_mitte")
WKT_RE = re.compile(r"LINESTRING\s*\((.*)\)", re.IGNORECASE)
TYPE_COLORS = {
    "signal_or_intersection_candidate": "#D55E00",
    "arterial_corridor": "#0072B2",
    "merge_or_ramp_candidate": "#009E73",
    "bridge_or_narrow_passage_candidate": "#CC79A7",
    "commercial_or_activity_center_corridor": "#E69F00",
    "local_or_collector_corridor": "#666666",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--census-dir", type=Path, default=DEFAULT_CENSUS_DIR)
    parser.add_argument("--mapping-dir", type=Path, default=DEFAULT_MAPPING_DIR)
    parser.add_argument("--top-n", type=int, default=100)
    parser.add_argument("--panel-size", type=int, default=10)
    parser.add_argument("--nearby-distance-m", type=float, default=300.0)
    args = parser.parse_args()

    census_dir = args.census_dir
    candidates = read_csv(census_dir / "open_berlin_citywide_bottleneck_candidates.csv")
    panel = read_csv(census_dir / "open_berlin_representative_bottleneck_panel.csv")
    sumo_edges = read_csv(args.mapping_dir / "sumo_edges_inside_mitte.csv")

    top_rows = candidates[: args.top_n]
    top_plus_panel = add_missing_panel_rows(top_rows, panel)
    groups = build_corridor_groups(top_plus_panel, connect_distance_m=args.nearby_distance_m)
    group_by_link = {member["matsim_link_id"]: group for group in groups for member in group["members"]}
    sumo_edges_by_id = {row["sumo_edge_id"]: row for row in sumo_edges}

    panel_qa = build_panel_qa(panel, top_plus_panel, group_by_link, sumo_edges, args.nearby_distance_m)
    group_rows = summarize_groups(groups)
    expansion_panel = select_external_validity_expansion_panel(candidates, args.panel_size)

    write_csv(census_dir / "open_berlin_bottleneck_panel_qa.csv", panel_qa)
    write_csv(census_dir / "open_berlin_candidate_corridor_groups.csv", group_rows)
    write_csv(census_dir / "open_berlin_external_validity_expansion_panel.csv", expansion_panel)
    write_report(
        census_dir / "OPEN_BERLIN_BOTTLENECK_PANEL_QA_REPORT.md",
        args,
        candidates,
        panel_qa,
        group_rows,
        expansion_panel,
    )
    if HAS_MATPLOTLIB:
        plot_top_panel(
            census_dir / "open_berlin_panel_qa_top100.png",
            census_dir / "open_berlin_panel_qa_top100.svg",
            top_plus_panel,
            panel_qa,
            sumo_edges,
        )
        plot_panel_zoom_grid(
            census_dir / "open_berlin_panel_qa_zoom_grid.png",
            census_dir / "open_berlin_panel_qa_zoom_grid.svg",
            panel_qa,
            top_plus_panel,
            sumo_edges_by_id,
        )

    print(f"top_rows={len(top_rows)}")
    print(f"top_plus_panel_rows={len(top_plus_panel)}")
    print(f"corridor_groups={len(group_rows)}")
    print(f"panel_qa_rows={len(panel_qa)}")
    print(f"external_expansion_panel={len(expansion_panel)}")
    print(f"plots={'yes' if HAS_MATPLOTLIB else 'skipped_no_matplotlib'}")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return [normalize_row(row) for row in csv.DictReader(handle)]


def normalize_row(row: dict[str, str]) -> dict[str, str]:
    return {key.lstrip("\ufeff"): value for key, value in row.items()}


def add_missing_panel_rows(top_rows: list[dict[str, str]], panel: list[dict[str, str]]) -> list[dict[str, str]]:
    output = list(top_rows)
    seen = {row["matsim_link_id"] for row in output}
    for row in panel:
        if row["matsim_link_id"] not in seen:
            output.append(row)
            seen.add(row["matsim_link_id"])
    return output


def build_corridor_groups(rows: list[dict[str, str]], connect_distance_m: float) -> list[dict[str, object]]:
    parent = {row["matsim_link_id"]: row["matsim_link_id"] for row in rows}

    def find(item: str) -> str:
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    def union(left: str, right: str) -> None:
        root_left = find(left)
        root_right = find(right)
        if root_left != root_right:
            parent[root_right] = root_left

    for i, left in enumerate(rows):
        for right in rows[i + 1 :]:
            if should_connect(left, right, connect_distance_m):
                union(left["matsim_link_id"], right["matsim_link_id"])

    members_by_root: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        members_by_root[find(row["matsim_link_id"])].append(row)

    groups: list[dict[str, object]] = []
    sorted_groups = sorted(
        members_by_root.values(),
        key=lambda members: (len(members), max(safe_float(row["screening_score"]) for row in members)),
        reverse=True,
    )
    for index, members in enumerate(sorted_groups, start=1):
        members.sort(key=lambda row: safe_float(row["screening_score"]), reverse=True)
        groups.append({"group_id": f"ob_grp_{index:03d}", "members": members})
    return groups


def should_connect(left: dict[str, str], right: dict[str, str], connect_distance_m: float) -> bool:
    distance = midpoint_distance(left, right)
    if distance > connect_distance_m:
        return False
    if distance <= 80:
        return True
    if shares_node(left, right):
        return True
    if clean_name(left.get("name", "")) and clean_name(left.get("name", "")) == clean_name(right.get("name", "")):
        return True
    return left.get("bottleneck_type") == right.get("bottleneck_type") and distance <= 150


def shares_node(left: dict[str, str], right: dict[str, str]) -> bool:
    left_nodes = {left.get("from_node", ""), left.get("to_node", "")}
    right_nodes = {right.get("from_node", ""), right.get("to_node", "")}
    return bool((left_nodes - {""}) & (right_nodes - {""}))


def clean_name(value: str) -> str:
    return value.strip().lower()


def midpoint_distance(left: dict[str, str], right: dict[str, str]) -> float:
    return math.dist((safe_float(left["midpoint_x"]), safe_float(left["midpoint_y"])), (safe_float(right["midpoint_x"]), safe_float(right["midpoint_y"])))


def build_panel_qa(
    panel: list[dict[str, str]],
    top_rows: list[dict[str, str]],
    group_by_link: dict[str, dict[str, object]],
    sumo_edges: list[dict[str, str]],
    nearby_distance_m: float,
) -> list[dict[str, str]]:
    output = []
    for index, row in enumerate(panel, start=1):
        group = group_by_link.get(row["matsim_link_id"], {"group_id": "outside_top_n", "members": [row]})
        members = group["members"]
        nearby = [
            candidate
            for candidate in top_rows
            if candidate["matsim_link_id"] != row["matsim_link_id"] and midpoint_distance(row, candidate) <= nearby_distance_m
        ]
        nearest_edge, nearest_distance = nearest_sumo_edge(row, sumo_edges)
        inside = row["inside_existing_berlin_mitte_sumo_cutout"] == "true"
        action = recommend_action(inside, nearest_distance)
        output.append(
            {
                "panel_rank": str(index),
                "candidate_id": row["candidate_id"],
                "matsim_link_id": row["matsim_link_id"],
                "bottleneck_type": row["bottleneck_type"],
                "road_type": row["road_type"],
                "name": row["name"],
                "screening_score": row["screening_score"],
                "score_without_sumo_overlap": fmt(score_without_sumo_overlap(row)),
                "peak_hour_count": row["peak_hour_count"],
                "full_scale_peak_hour_count_equiv": row.get("full_scale_peak_hour_count_equiv", ""),
                "peak_hour_vc_proxy": row["peak_hour_vc_proxy"],
                "mean_delay_s": row["mean_delay_s"],
                "full_scale_total_delay_s_equiv": row.get("full_scale_total_delay_s_equiv", ""),
                "activity_exposure_count": row["activity_exposure_count"],
                "inside_existing_berlin_mitte_sumo_cutout": str(inside).lower(),
                "nearest_sumo_edge_id": nearest_edge.get("sumo_edge_id", ""),
                "nearest_sumo_edge_route_count": nearest_edge.get("route_count", ""),
                "nearest_sumo_edge_distance_m": fmt(nearest_distance),
                "sumo_match_quality": distance_quality(nearest_distance),
                "corridor_group_id": str(group["group_id"]),
                "corridor_group_size_top_n": str(len(members)),
                "corridor_group_top_candidate": members[0]["candidate_id"],
                "nearby_top_n_count": str(len(nearby)),
                "nearby_top_n_candidates": ";".join(candidate["candidate_id"] for candidate in nearby[:12]),
                "midpoint_x": row["midpoint_x"],
                "midpoint_y": row["midpoint_y"],
                "geometry_wkt": row["geometry_wkt"],
                "panel_qa_recommendation": action,
                "next_action": next_action(action),
            }
        )
    return output


def nearest_sumo_edge(row: dict[str, str], sumo_edges: list[dict[str, str]]) -> tuple[dict[str, str], float]:
    x = safe_float(row["midpoint_x"])
    y = safe_float(row["midpoint_y"])
    best_edge: dict[str, str] = {}
    best_distance = math.inf
    for edge in sumo_edges:
        distance = math.dist((x, y), (safe_float(edge["midpoint_x"]), safe_float(edge["midpoint_y"])))
        if distance < best_distance:
            best_edge = edge
            best_distance = distance
    return best_edge, best_distance


def recommend_action(inside_existing_cutout: bool, nearest_distance_m: float) -> str:
    if inside_existing_cutout and nearest_distance_m <= 120:
        return "immediate_berlin_mitte_sumo_candidate_after_gate_trace"
    if inside_existing_cutout:
        return "existing_cutout_geometry_review_before_sumo"
    return "requires_new_sumo_cutout_or_expanded_coverage"


def next_action(action: str) -> str:
    if action == "immediate_berlin_mitte_sumo_candidate_after_gate_trace":
        return "trace SUMO route gates and prepare human/protected smoke"
    if action == "existing_cutout_geometry_review_before_sumo":
        return "inspect local geometry and choose nearest SUMO edge/corridor manually"
    return "generate new SUMO cutout or expand SUMO coverage before micro simulation"


def summarize_groups(groups: list[dict[str, object]]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for group in groups:
        members = group["members"]
        xs = [safe_float(row["midpoint_x"]) for row in members]
        ys = [safe_float(row["midpoint_y"]) for row in members]
        type_counts = Counter(row["bottleneck_type"] for row in members)
        inside_count = sum(1 for row in members if row["inside_existing_berlin_mitte_sumo_cutout"] == "true")
        top = members[0]
        rows.append(
            {
                "corridor_group_id": str(group["group_id"]),
                "member_count_top_n": str(len(members)),
                "top_candidate_id": top["candidate_id"],
                "top_matsim_link_id": top["matsim_link_id"],
                "top_name": top.get("name", ""),
                "top_bottleneck_type": top["bottleneck_type"],
                "top_screening_score": top["screening_score"],
                "type_mix": ";".join(f"{key}:{value}" for key, value in type_counts.most_common()),
                "inside_existing_berlin_mitte_count": str(inside_count),
                "inside_existing_berlin_mitte_share": fmt(inside_count / len(members)),
                "centroid_x": fmt(sum(xs) / len(xs)),
                "centroid_y": fmt(sum(ys) / len(ys)),
                "bbox_min_x": fmt(min(xs)),
                "bbox_min_y": fmt(min(ys)),
                "bbox_max_x": fmt(max(xs)),
                "bbox_max_y": fmt(max(ys)),
                "member_candidate_ids": ";".join(row["candidate_id"] for row in members),
                "member_matsim_link_ids": ";".join(row["matsim_link_id"] for row in members),
                "sum_full_scale_peak_hour_count_equiv": fmt(sum(safe_float(row.get("full_scale_peak_hour_count_equiv")) for row in members)),
                "sum_full_scale_total_delay_s_equiv": fmt(sum(safe_float(row.get("full_scale_total_delay_s_equiv")) for row in members)),
                "panel_interpretation": group_interpretation(inside_count, len(members)),
            }
        )
    return rows


def group_interpretation(inside_count: int, total: int) -> str:
    if inside_count == total:
        return "immediate_existing_cutout_group"
    if inside_count > 0:
        return "mixed_existing_and_new_cutout_group"
    return "new_cutout_group"


def select_external_validity_expansion_panel(candidates: list[dict[str, str]], panel_size: int) -> list[dict[str, str]]:
    outside = [dict(row) for row in candidates if row["inside_existing_berlin_mitte_sumo_cutout"] != "true"]
    for row in outside:
        row["score_without_sumo_overlap"] = fmt(score_without_sumo_overlap(row))
        row["panel_reason"] = ""
        row["panel_role"] = "external_validity_expansion_candidate"
        row["next_action"] = "requires new SUMO cutout or expanded SUMO coverage"
    outside.sort(key=lambda row: safe_float(row["score_without_sumo_overlap"]), reverse=True)

    panel: list[dict[str, str]] = []
    used_links: set[str] = set()
    wanted_types = [
        "signal_or_intersection_candidate",
        "arterial_corridor",
        "merge_or_ramp_candidate",
        "bridge_or_narrow_passage_candidate",
        "commercial_or_activity_center_corridor",
        "local_or_collector_corridor",
    ]
    for bottleneck_type in wanted_types:
        for row in outside:
            if row["matsim_link_id"] in used_links:
                continue
            if row["bottleneck_type"] == bottleneck_type:
                row = dict(row)
                row["panel_reason"] = f"top outside-Mitte {bottleneck_type} by no-overlap score"
                panel.append(row)
                used_links.add(row["matsim_link_id"])
                break
    for row in outside:
        if len(panel) >= panel_size:
            break
        if row["matsim_link_id"] in used_links:
            continue
        row = dict(row)
        row["panel_reason"] = "top outside-Mitte remaining no-overlap score"
        panel.append(row)
        used_links.add(row["matsim_link_id"])
    for index, row in enumerate(panel, start=1):
        row["external_panel_rank"] = str(index)
    return panel[:panel_size]


def score_without_sumo_overlap(row: dict[str, str]) -> float:
    return (
        0.30 * safe_float(row.get("score_flow_component"))
        + 0.35 * safe_float(row.get("score_delay_component"))
        + 0.15 * safe_float(row.get("score_vc_component"))
        + 0.10 * safe_float(row.get("score_activity_component"))
    )


def write_report(
    path: Path,
    args: argparse.Namespace,
    candidates: list[dict[str, str]],
    panel_qa: list[dict[str, str]],
    group_rows: list[dict[str, str]],
    expansion_panel: list[dict[str, str]],
) -> None:
    action_counts = Counter(row["panel_qa_recommendation"] for row in panel_qa)
    panel_overlap = sum(1 for row in panel_qa if row["inside_existing_berlin_mitte_sumo_cutout"] == "true")
    candidate_overlap = sum(1 for row in candidates if row["inside_existing_berlin_mitte_sumo_cutout"] == "true")
    lines = [
        "# Open Berlin Bottleneck Panel QA Report",
        "",
        "Status: first QA pass from link-level citywide census toward representative corridor/junction/area panels.",
        "",
        "## Scope",
        "",
        "This QA pass starts from the Open Berlin citywide census. It does not claim that a link-level candidate is already a final bottleneck. It checks whether candidates form interpretable local groups, whether they overlap the existing Berlin-Mitte SUMO cutout, and whether a separate outside-Mitte expansion panel is needed for citywide external validity.",
        "",
        "## Summary",
        "",
        f"- candidate rows available: `{len(candidates)}`",
        f"- candidates inside existing Berlin-Mitte SUMO cutout: `{candidate_overlap}`",
        f"- top rows used for local grouping: `{args.top_n}` plus any preliminary panel rows outside that top-N window",
        f"- corridor/junction groups found in top rows: `{len(group_rows)}`",
        f"- preliminary panel rows QA'd: `{len(panel_qa)}`",
        f"- preliminary panel rows inside existing Berlin-Mitte cutout: `{panel_overlap}`",
        f"- panel QA action counts: `{dict(action_counts)}`",
        f"- outside-Mitte expansion panel rows: `{len(expansion_panel)}`",
        "",
        "## Preliminary Panel QA",
        "",
        "| panel | link | type | score | no-overlap score | group | group size | nearest SUMO edge | dist m | QA action |",
        "|---:|---|---|---:|---:|---|---:|---|---:|---|",
    ]
    for row in panel_qa:
        lines.append(
            f"| {row['panel_rank']} | `{row['matsim_link_id']}` | {row['bottleneck_type']} | {row['screening_score']} | "
            f"{row['score_without_sumo_overlap']} | {row['corridor_group_id']} | {row['corridor_group_size_top_n']} | "
            f"`{row['nearest_sumo_edge_id']}` | {row['nearest_sumo_edge_distance_m']} | {row['panel_qa_recommendation']} |"
        )

    lines.extend(
        [
            "",
            "## Top Corridor/Junction Groups",
            "",
            "| group | members | top link | type mix | inside-Mitte share | interpretation |",
            "|---|---:|---|---|---:|---|",
        ]
    )
    for row in group_rows[:15]:
        lines.append(
            f"| {row['corridor_group_id']} | {row['member_count_top_n']} | `{row['top_matsim_link_id']}` | "
            f"{row['type_mix']} | {row['inside_existing_berlin_mitte_share']} | {row['panel_interpretation']} |"
        )

    lines.extend(
        [
            "",
            "## Outside-Mitte Expansion Panel",
            "",
            "The preliminary panel is intentionally useful for immediate SUMO testing, but it is biased toward the existing Berlin-Mitte cutout because the census score includes a SUMO-overlap term. For Nature-level external validity, this outside-Mitte panel marks candidates that would require new SUMO cutouts or expanded coverage.",
            "",
            "| rank | link | type | score without overlap | peak hour equiv | mean delay s | next action |",
            "|---:|---|---|---:|---:|---:|---|",
        ]
    )
    for row in expansion_panel:
        lines.append(
            f"| {row['external_panel_rank']} | `{row['matsim_link_id']}` | {row['bottleneck_type']} | "
            f"{row['score_without_sumo_overlap']} | {row.get('full_scale_peak_hour_count_equiv', '')} | "
            f"{row['mean_delay_s']} | {row['next_action']} |"
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- The link-level census has successfully produced a citywide parent population, but final bottleneck units should be corridors, junctions or areas rather than isolated links.",
            "- The preliminary 10-link panel is dominated by existing Berlin-Mitte candidates. That is useful for immediate engineering progress, but it should not be presented as an unbiased citywide representative panel.",
            "- The outside-Mitte expansion panel is therefore retained as a separate planning product. It protects the external-validity route from being limited by the current SUMO asset footprint.",
            "- Before MATSim B1/B2/B3 reinjection on real roads, at least one chosen candidate should go through route-gate tracing, SUMO human/protected smoke, teleport QA and background-demand/stress-boundary review.",
            "",
            "## Next Step",
            "",
            "Create a concrete panel decision package: choose 2-3 immediate Berlin-Mitte candidates for near-term SUMO smoke and 2-3 outside-Mitte candidates for new-cutout feasibility. Then decide whether the next experiment should clean the existing single-bottleneck smoke or generate the first new SUMO cutout.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def plot_top_panel(
    png_path: Path,
    svg_path: Path,
    top_rows: list[dict[str, str]],
    panel_qa: list[dict[str, str]],
    sumo_edges: list[dict[str, str]],
) -> None:
    panel_links = {row["matsim_link_id"] for row in panel_qa}
    fig, ax = plt.subplots(figsize=(10.5, 8.0), dpi=180)
    ax.add_collection(make_line_collection(sumo_edges, "#8db6d8", 0.35, 0.18))
    for bottleneck_type, color in TYPE_COLORS.items():
        rows = [row for row in top_rows if row["bottleneck_type"] == bottleneck_type]
        ax.add_collection(make_line_collection(rows, color, 1.05, 0.62, label=bottleneck_type))
    panel_rows = [row for row in top_rows if row["matsim_link_id"] in panel_links]
    ax.add_collection(make_line_collection(panel_rows, "#000000", 2.1, 0.98))
    for row in panel_qa:
        ax.annotate(
            row["panel_rank"],
            (safe_float(row["midpoint_x"]), safe_float(row["midpoint_y"])),
            xytext=(3, 3),
            textcoords="offset points",
            fontsize=8,
            color="#000000",
        )
    ax.autoscale()
    ax.set_aspect("equal", adjustable="box")
    ax.grid(color="#eeeeee", linewidth=0.45)
    ax.set_title("Open Berlin citywide bottleneck census: top-100 and preliminary panel")
    ax.set_xlabel("EPSG:25832 x (m)")
    ax.set_ylabel("EPSG:25832 y (m)")
    handles, labels = ax.get_legend_handles_labels()
    by_label = dict(zip(labels, handles))
    ax.legend(by_label.values(), by_label.keys(), fontsize=7, loc="best")
    fig.tight_layout()
    fig.savefig(png_path)
    fig.savefig(svg_path)
    plt.close(fig)


def plot_panel_zoom_grid(
    png_path: Path,
    svg_path: Path,
    panel_qa: list[dict[str, str]],
    top_rows: list[dict[str, str]],
    sumo_edges_by_id: dict[str, dict[str, str]],
) -> None:
    fig, axes = plt.subplots(2, 5, figsize=(16, 6.5), dpi=180)
    axes_flat = list(axes.flat)
    top_by_link = {row["matsim_link_id"]: row for row in top_rows}
    for ax, qa in zip(axes_flat, panel_qa):
        center = top_by_link.get(qa["matsim_link_id"])
        if not center:
            ax.axis("off")
            continue
        cx = safe_float(center["midpoint_x"])
        cy = safe_float(center["midpoint_y"])
        nearby = [row for row in top_rows if math.dist((cx, cy), (safe_float(row["midpoint_x"]), safe_float(row["midpoint_y"]))) <= 650]
        ax.add_collection(make_line_collection(nearby, "#9a9a9a", 0.75, 0.45))
        ax.add_collection(make_line_collection([center], "#D55E00", 2.4, 1.0))
        nearest = sumo_edges_by_id.get(qa["nearest_sumo_edge_id"])
        if nearest:
            ax.add_collection(make_line_collection([nearest], "#0072B2", 2.0, 0.85))
        ax.set_xlim(cx - 750, cx + 750)
        ax.set_ylim(cy - 750, cy + 750)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(color="#eeeeee", linewidth=0.35)
        ax.set_title(f"{qa['panel_rank']}: {qa['matsim_link_id']}", fontsize=8)
    for ax in axes_flat[len(panel_qa) :]:
        ax.axis("off")
    fig.suptitle("Preliminary panel local QA: MATSim candidate (orange), nearest SUMO edge (blue)")
    fig.tight_layout()
    fig.savefig(png_path)
    fig.savefig(svg_path)
    plt.close(fig)


def make_line_collection(rows: list[dict[str, str]], color: str, linewidth: float, alpha: float, label: str | None = None) -> LineCollection:
    lines = [parse_linestring(row.get("geometry_wkt", "")) for row in rows]
    lines = [line for line in lines if len(line) >= 2]
    return LineCollection(lines, colors=color, linewidths=linewidth, alpha=alpha, label=label)


def parse_linestring(wkt: str) -> list[tuple[float, float]]:
    if not wkt or "EMPTY" in wkt:
        return []
    match = WKT_RE.search(wkt)
    if not match:
        return []
    points = []
    for token in match.group(1).split(","):
        parts = token.strip().split()
        if len(parts) >= 2:
            points.append((float(parts[0]), float(parts[1])))
    return points


def distance_quality(distance_m: float) -> str:
    if distance_m <= 35:
        return "good_or_close_sumo_match"
    if distance_m <= 120:
        return "usable_existing_cutout_match_review"
    if distance_m <= 300:
        return "weak_match_requires_manual_corridor_review"
    return "no_local_sumo_match"


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def safe_float(value: str | None) -> float:
    if value in (None, ""):
        return 0.0
    try:
        return float(value)
    except ValueError:
        return 0.0


def fmt(value: float) -> str:
    if not math.isfinite(value):
        return "0.000000"
    return f"{value:.6f}"


if __name__ == "__main__":
    main()
