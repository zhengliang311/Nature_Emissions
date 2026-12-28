from __future__ import annotations

import argparse
import csv
import gzip
import math
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path


DEFAULT_MAPPING_DIR = Path("04_simulation_assets/mapping/open_berlin_to_sumo_mitte")
DEFAULT_ROUTE_FILE = Path("04_simulation_assets/sumo/berlin_mitte_best/mitte.rou.gz")
DEFAULT_OUTPUT_DIR = Path("05_experiment_runs/phase3_real_road_mitte_spine")


def open_text(path: Path):
    if path.suffix == ".gz":
        return gzip.open(path, "rt", encoding="utf-8")
    return path.open("rt", encoding="utf-8")


def read_primary_edges(selected_bottleneck: Path) -> list[str]:
    lines = selected_bottleneck.read_text(encoding="utf-8").splitlines()
    in_block = False
    edges = []
    for line in lines:
        if line.strip() == "```text" and not in_block:
            in_block = True
            continue
        if in_block and line.strip() == "```":
            break
        if in_block and line.strip():
            edges.append(line.strip())
    if not edges:
        raise RuntimeError("No primary edges found in selected_bottleneck.md")
    return edges


def parse_cluster_vehicles(route_file: Path, primary_edges: set[str]) -> list[dict[str, object]]:
    vehicles = []
    with open_text(route_file) as f:
        for _event, elem in ET.iterparse(f, events=("end",)):
            if elem.tag == "route":
                continue
            if elem.tag != "vehicle":
                elem.clear()
                continue
            route = elem.find("route")
            if route is None or not route.attrib.get("edges"):
                elem.clear()
                continue
            edges = [e for e in route.attrib["edges"].split() if e and not e.startswith(":")]
            hit_positions = [i for i, edge in enumerate(edges) if edge in primary_edges]
            if not hit_positions:
                elem.clear()
                continue
            depart = float(elem.attrib.get("depart", "0"))
            first = min(hit_positions)
            last = max(hit_positions)
            vehicles.append(
                {
                    "vehicle_id": elem.attrib.get("id", ""),
                    "depart_s": depart,
                    "depart_hour": int(depart // 3600),
                    "type": elem.attrib.get("type", ""),
                    "first_cluster_edge": edges[first],
                    "last_cluster_edge": edges[last],
                    "entry_edge": edges[0],
                    "exit_edge": edges[-1],
                    "immediate_upstream_edge": edges[first - 1] if first > 0 else "",
                    "immediate_downstream_edge": edges[last + 1] if last < len(edges) - 1 else "",
                    "route_edge_count": len(edges),
                    "route_edges": " ".join(edges),
                }
            )
            elem.clear()
    return vehicles


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_route_file(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write('<routes xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/routes_file.xsd">\n')
        f.write('    <vType id="DefaultVehicle" length="5.00" minGap="2.00" maxSpeed="50.00" accel="1.50" decel="4.50" sigma="0.50" tau="1.00"/>\n')
        for row in rows:
            attrs = [
                f'id="{row["vehicle_id"]}"',
                'type="DefaultVehicle"',
                f'depart="{float(row["depart_s"]):.2f}"',
            ]
            f.write(f"    <vehicle {' '.join(attrs)}>\n")
            f.write(f'        <route edges="{row["route_edges"]}"/>\n')
            f.write("    </vehicle>\n")
        f.write("</routes>\n")


def top_edges(rows: list[dict[str, object]], key: str, n: int = 8) -> str:
    counter = Counter(str(row[key]) for row in rows if row.get(key))
    total = sum(counter.values())
    return " | ".join(f"{edge}:{count}:{count / total:.3f}" for edge, count in counter.most_common(n))


def write_design(
    output_dir: Path,
    primary_edges: list[str],
    all_rows: list[dict[str, object]],
    selected_rows: list[dict[str, object]],
    selected_hour: int,
) -> None:
    hour_counts = Counter(int(row["depart_hour"]) for row in all_rows)
    begin = selected_hour * 3600
    end = begin + 3600
    lines = [
        "# Real-Road Demand Slice Design",
        "",
        "Status: design package for first SUMO-only human/protected smoke around the selected Open Berlin/SUMO Berlin-Mitte bottleneck.",
        "",
        "## Selected Bottleneck",
        "",
        "Primary cluster SUMO edges:",
        "",
        "```text",
        "\n".join(primary_edges),
        "```",
        "",
        "## Demand Window",
        "",
        f"Selected window: `{begin}-{end} s` (`hour {selected_hour}`), chosen as the busiest hour among passenger vehicle routes crossing the primary cluster.",
        "",
        f"Cluster-crossing vehicle records across full day: `{len(all_rows)}`",
        f"Cluster-crossing vehicle records in selected hour: `{len(selected_rows)}`",
        "",
        "Hourly cluster-crossing demand:",
        "",
        "| hour | vehicles |",
        "|---:|---:|",
    ]
    for hour, count in sorted(hour_counts.items()):
        lines.append(f"| {hour} | {count} |")

    lines.extend(
        [
            "",
            "## Route-Gate Signals In Selected Hour",
            "",
            "| signal | top edges `edge:count:share-within-signal` |",
            "|---|---|",
            f"| entry | {top_edges(selected_rows, 'entry_edge')} |",
            f"| exit | {top_edges(selected_rows, 'exit_edge')} |",
            f"| immediate upstream | {top_edges(selected_rows, 'immediate_upstream_edge')} |",
            f"| immediate downstream | {top_edges(selected_rows, 'immediate_downstream_edge')} |",
            "",
            "## Generated Inputs",
            "",
            "```text",
            "selected_cluster_route_slice.csv",
            "inputs/selected_cluster_human_routes.rou.xml",
            "human_vs_protected_smoke_plan.md",
            "```",
            "",
            "## Interpretation Boundary",
            "",
            "This slice is a micro smoke input, not a calibrated full Berlin-Mitte demand scenario. It intentionally isolates trips crossing the selected corridor so that the first real-road human/protected comparison tests controller mechanics and bottleneck signals before full background traffic is added.",
            "",
        ]
    )
    (output_dir / "REAL_ROAD_DEMAND_SLICE_DESIGN.md").write_text("\n".join(lines), encoding="utf-8")

    plan = [
        "# Human Vs Protected Smoke Plan",
        "",
        "Status: planned, not executed.",
        "",
        "## Goal",
        "",
        "Run a small SUMO-only real-road smoke for the selected Berlin-Mitte bottleneck cluster before any MATSim reinjection.",
        "",
        "## Variants",
        "",
        "| variant | role | expected output |",
        "|---|---|---|",
        "| `human_baseline` | normal SUMO vehicle behavior using selected route slice | tripinfo, edgeData, queue/waiting signals |",
        "| `protected_traci_v1` | state-dependent eco/protected controller adapted to selected cluster | same outputs plus control diagnostics |",
        "",
        "## Success Criteria",
        "",
        "- both variants complete with zero or explainable teleports/collisions;",
        "- selected cluster receives enough vehicles to estimate outflow and delay;",
        "- protected controller can identify upstream/cluster/downstream links from `selected_bottleneck.md`;",
        "- outputs can be converted into the existing AMF interface later.",
        "",
        "## Next Engineering Step",
        "",
        "Adapt the existing `protected_traci_v1` runner from the synthetic spine to accept an external cluster definition and route file.",
        "",
    ]
    (output_dir / "human_vs_protected_smoke_plan.md").write_text("\n".join(plan), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mapping-dir", type=Path, default=DEFAULT_MAPPING_DIR)
    parser.add_argument("--route-file", type=Path, default=DEFAULT_ROUTE_FILE)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    primary_edges = read_primary_edges(args.mapping_dir / "selected_bottleneck.md")
    rows = parse_cluster_vehicles(args.route_file, set(primary_edges))
    if not rows:
        raise RuntimeError("No route records crossed selected primary edges")

    hour_counts = Counter(int(row["depart_hour"]) for row in rows)
    selected_hour, _count = max(hour_counts.items(), key=lambda item: item[1])
    selected_rows = [row for row in rows if int(row["depart_hour"]) == selected_hour]
    selected_rows.sort(key=lambda row: (float(row["depart_s"]), str(row["vehicle_id"])))

    fieldnames = [
        "vehicle_id",
        "depart_s",
        "depart_hour",
        "type",
        "first_cluster_edge",
        "last_cluster_edge",
        "entry_edge",
        "exit_edge",
        "immediate_upstream_edge",
        "immediate_downstream_edge",
        "route_edge_count",
        "route_edges",
    ]
    write_csv(args.output_dir / "selected_cluster_route_slice.csv", selected_rows, fieldnames)
    write_route_file(args.output_dir / "inputs" / "selected_cluster_human_routes.rou.xml", selected_rows)
    write_design(args.output_dir, primary_edges, rows, selected_rows, selected_hour)

    print(f"cluster_crossing_routes={len(rows)}")
    print(f"selected_hour={selected_hour}")
    print(f"selected_hour_routes={len(selected_rows)}")
    print(f"output={args.output_dir}")


if __name__ == "__main__":
    main()
