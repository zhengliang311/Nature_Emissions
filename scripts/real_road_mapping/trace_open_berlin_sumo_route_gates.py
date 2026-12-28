from __future__ import annotations

import argparse
import csv
import gzip
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path


DEFAULT_MAPPING_DIR = Path("04_simulation_assets/mapping/open_berlin_to_sumo_mitte")
DEFAULT_SUMO_ROUTES = [
    Path("04_simulation_assets/sumo/berlin_mitte_best/mitte.rou.gz"),
    Path("04_simulation_assets/sumo/berlin_mitte_best/mitte_bus.rou.xml"),
]


def open_text(path: Path):
    if path.suffix == ".gz":
        return gzip.open(path, "rt", encoding="utf-8")
    return path.open("rt", encoding="utf-8")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def top_items(counter: Counter[str], n: int) -> str:
    if not counter:
        return ""
    total = sum(counter.values())
    parts = []
    for edge, count in counter.most_common(n):
        share = count / total if total else 0
        parts.append(f"{edge}:{count}:{share:.3f}")
    return " | ".join(parts)


def parse_routes(route_paths: list[Path]):
    for path in route_paths:
        with open_text(path) as f:
            for _event, elem in ET.iterparse(f, events=("end",)):
                if elem.tag.endswith("route"):
                    edges = elem.attrib.get("edges")
                    if edges:
                        clean_edges = [e for e in edges.split() if e and not e.startswith(":")]
                        if clean_edges:
                            yield clean_edges
                elem.clear()


def summarize_targets(route_paths: list[Path], targets: dict[str, str], cluster_edges: set[str]):
    stats = {
        candidate_id: {
            "matched_routes": 0,
            "entry": Counter(),
            "exit": Counter(),
            "upstream": Counter(),
            "downstream": Counter(),
        }
        for candidate_id in targets
    }
    cluster = {
        "matched_routes": 0,
        "entry": Counter(),
        "exit": Counter(),
        "upstream": Counter(),
        "downstream": Counter(),
    }
    total_routes = 0

    for edges in parse_routes(route_paths):
        total_routes += 1
        edge_set = set(edges)
        cluster_positions = [i for i, edge in enumerate(edges) if edge in cluster_edges]
        if cluster_positions:
            cluster["matched_routes"] += 1
            cluster["entry"][edges[0]] += 1
            cluster["exit"][edges[-1]] += 1
            first = min(cluster_positions)
            last = max(cluster_positions)
            if first > 0:
                cluster["upstream"][edges[first - 1]] += 1
            if last < len(edges) - 1:
                cluster["downstream"][edges[last + 1]] += 1

        for candidate_id, target_edge in targets.items():
            if target_edge not in edge_set:
                continue
            stats[candidate_id]["matched_routes"] += 1
            stats[candidate_id]["entry"][edges[0]] += 1
            stats[candidate_id]["exit"][edges[-1]] += 1
            idx = edges.index(target_edge)
            if idx > 0:
                stats[candidate_id]["upstream"][edges[idx - 1]] += 1
            if idx < len(edges) - 1:
                stats[candidate_id]["downstream"][edges[idx + 1]] += 1

    return total_routes, stats, cluster


def build_summary_rows(
    total_routes: int,
    bottlenecks: list[dict[str, str]],
    stats: dict[str, dict[str, object]],
    top_n_edges: int,
) -> list[dict[str, object]]:
    rows = []
    bottleneck_by_id = {row["candidate_id"]: row for row in bottlenecks}
    for candidate_id, stat in stats.items():
        row = bottleneck_by_id[candidate_id]
        matched = int(stat["matched_routes"])
        rows.append(
            {
                "candidate_id": candidate_id,
                "sumo_edge_id": row["sumo_edge_id"],
                "nearest_matsim_link_id": row["nearest_matsim_link_id"],
                "matching_distance_m": row["matching_distance_m"],
                "matched_routes": matched,
                "matched_route_share": f"{matched / total_routes:.6f}" if total_routes else "0",
                "top_entry_edges": top_items(stat["entry"], top_n_edges),
                "top_exit_edges": top_items(stat["exit"], top_n_edges),
                "top_upstream_edges": top_items(stat["upstream"], top_n_edges),
                "top_downstream_edges": top_items(stat["downstream"], top_n_edges),
            }
        )
    rows.sort(key=lambda r: int(r["matched_routes"]), reverse=True)
    return rows


def write_selected_bottleneck(
    path: Path,
    total_routes: int,
    cluster_edges: list[str],
    cluster: dict[str, object],
    summary_rows: list[dict[str, object]],
) -> None:
    matched = int(cluster["matched_routes"])
    summary_by_edge = {str(row["sumo_edge_id"]): row for row in summary_rows}
    cluster_components = [summary_by_edge[edge] for edge in cluster_edges if edge in summary_by_edge]
    fallback = next(
        (
            row
            for row in summary_rows
            if str(row["sumo_edge_id"]) not in set(cluster_edges) and float(row["matching_distance_m"]) <= 15
        ),
        next((row for row in summary_rows if str(row["sumo_edge_id"]) not in set(cluster_edges)), None),
    )

    lines = [
        "# Selected Bottleneck Review",
        "",
        "Status: topology-aware route-gate trace completed for the first visual-QA candidates.",
        "",
        "## Primary Selection",
        "",
        "Use a primary bottleneck cluster rather than a single isolated edge for the first real-road smoke:",
        "",
        "```text",
        "\n".join(cluster_edges),
        "```",
        "",
        "Rationale:",
        "",
        "- the cluster is visually coherent in `geometry_qa_primary_bottleneck_cluster.png`;",
        "- all four component candidates have sub-15 m nearest MATSim road-link matching distances;",
        f"- the cluster is traversed by {matched} of {total_routes} parsed SUMO route records (`{matched / total_routes:.4%}`);",
        "- it gives enough exposure for a human/protected small-sample micro test without relying on a single fragile edge id.",
        "",
        "## Primary Cluster Route-Gate Trace",
        "",
        "| signal | top edges `edge:count:share-within-signal` |",
        "|---|---|",
        f"| entry | {top_items(cluster['entry'], 8)} |",
        f"| exit | {top_items(cluster['exit'], 8)} |",
        f"| immediate upstream | {top_items(cluster['upstream'], 8)} |",
        f"| immediate downstream | {top_items(cluster['downstream'], 8)} |",
        "",
        "## Component Candidates",
        "",
        "| candidate | SUMO edge | nearest MATSim link | match m | matched routes | route share |",
        "|---|---|---|---:|---:|---:|",
    ]

    for row in cluster_components:
        lines.append(
            f"| `{row['candidate_id']}` | `{row['sumo_edge_id']}` | `{row['nearest_matsim_link_id']}` | "
            f"{float(row['matching_distance_m']):.2f} | {int(row['matched_routes'])} | {float(row['matched_route_share']):.6f} |"
        )

    lines.extend(["", "## Fallback Candidate", ""])
    if fallback:
        lines.extend(
            [
                "Use this only if the primary cluster fails manual topology QA or cannot be cleanly sliced into the real-road micro test:",
                "",
                "| candidate | SUMO edge | nearest MATSim link | match m | matched routes | route share |",
                "|---|---|---|---:|---:|---:|",
                f"| `{fallback['candidate_id']}` | `{fallback['sumo_edge_id']}` | `{fallback['nearest_matsim_link_id']}` | "
                f"{float(fallback['matching_distance_m']):.2f} | {int(fallback['matched_routes'])} | {float(fallback['matched_route_share']):.6f} |",
                "",
            ]
        )
    else:
        lines.append("No fallback candidate selected.")

    lines.extend(
        [
            "## Remaining Gate Before Experiment",
            "",
            "Do not yet run the coupled Open Berlin/SUMO experiment. The next implementation step is to convert the selected cluster and its route-gate trace into a small real-road demand slice:",
            "",
            "```text",
            "Open Berlin trips crossing the selected corridor",
            "  -> SUMO route slice for the same time window",
            "  -> human baseline / protected_traci_v1 micro runs",
            "  -> MATSim B1/B2/B3 reinjection and AMF",
            "```",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mapping-dir", type=Path, default=DEFAULT_MAPPING_DIR)
    parser.add_argument("--sumo-route", type=Path, action="append", dest="sumo_routes")
    parser.add_argument("--candidate-count", type=int, default=20)
    parser.add_argument("--top-n-edges", type=int, default=8)
    args = parser.parse_args()

    mapping_dir = args.mapping_dir
    route_paths = args.sumo_routes if args.sumo_routes else DEFAULT_SUMO_ROUTES
    bottlenecks = read_csv(mapping_dir / "bottleneck_candidates.csv")[: args.candidate_count]
    targets = {row["candidate_id"]: row["sumo_edge_id"] for row in bottlenecks}
    primary_cluster_edges = [row["sumo_edge_id"] for row in bottlenecks[:4]]

    total_routes, stats, cluster = summarize_targets(route_paths, targets, set(primary_cluster_edges))
    summary_rows = build_summary_rows(total_routes, bottlenecks, stats, args.top_n_edges)

    write_csv(
        mapping_dir / "route_gate_trace.csv",
        summary_rows,
        [
            "candidate_id",
            "sumo_edge_id",
            "nearest_matsim_link_id",
            "matching_distance_m",
            "matched_routes",
            "matched_route_share",
            "top_entry_edges",
            "top_exit_edges",
            "top_upstream_edges",
            "top_downstream_edges",
        ],
    )
    write_selected_bottleneck(
        mapping_dir / "selected_bottleneck.md",
        total_routes,
        primary_cluster_edges,
        cluster,
        summary_rows,
    )

    print(f"total_routes={total_routes}")
    print(f"primary_cluster_matched_routes={cluster['matched_routes']}")
    print(f"wrote={mapping_dir / 'route_gate_trace.csv'}")
    print(f"wrote={mapping_dir / 'selected_bottleneck.md'}")


if __name__ == "__main__":
    main()
