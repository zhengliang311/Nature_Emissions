from __future__ import annotations

import argparse
import csv
import gzip
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path


DEFAULT_DECISION_SHORTLIST = Path(
    "04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census/open_berlin_panel_decision_shortlist.csv"
)
DEFAULT_ROUTE_FILE = Path("04_simulation_assets/sumo/berlin_mitte_best/mitte.rou.gz")
DEFAULT_OUTPUT_DIR = Path("05_experiment_runs/phase3_real_road_multi_bottleneck_smoke_v1")
DEFAULT_EDGE_WINDOW = 2


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--decision-shortlist", type=Path, default=DEFAULT_DECISION_SHORTLIST)
    parser.add_argument("--route-file", type=Path, default=DEFAULT_ROUTE_FILE)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--edge-window", type=int, default=DEFAULT_EDGE_WINDOW)
    parser.add_argument("--min-context-share", type=float, default=0.20)
    parser.add_argument("--min-context-count", type=int, default=20)
    parser.add_argument(
        "--include-reserve-existing-cutout",
        action="store_true",
        help="Also include immediate Berlin-Mitte reserve candidates with SUMO edge matches.",
    )
    parser.add_argument(
        "--candidate-ids",
        default="",
        help="Optional comma-separated candidate ids or MATSim link ids to keep.",
    )
    args = parser.parse_args()

    candidate_filter = {
        item.strip() for item in args.candidate_ids.split(",") if item.strip()
    }
    anchors = read_immediate_tier_a_anchors(
        args.decision_shortlist,
        include_reserve_existing_cutout=args.include_reserve_existing_cutout,
        candidate_filter=candidate_filter,
    )
    if not anchors:
        raise RuntimeError(f"No immediate Tier-A anchors found in {args.decision_shortlist}")

    traces = {anchor["matsim_link_id"]: AnchorTrace(anchor, edge_window=args.edge_window) for anchor in anchors}
    total_vehicles = parse_routes(args.route_file, traces)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    summary_rows = []
    for trace in traces.values():
        trace.finalize_cluster(
            edge_window=args.edge_window,
            min_context_share=args.min_context_share,
            min_context_count=args.min_context_count,
        )
        candidate_dir = args.output_dir / slug_for_anchor(trace.anchor)
        candidate_dir.mkdir(parents=True, exist_ok=True)
        trace.write_outputs(candidate_dir)
        summary_rows.append(trace.summary_row(total_vehicles, candidate_dir))

    write_csv(args.output_dir / "multi_bottleneck_route_slice_summary.csv", summary_rows)
    write_report(args.output_dir / "MULTI_BOTTLENECK_ROUTE_SLICE_PREP_REPORT.md", summary_rows, args)

    print(f"total_vehicles_scanned={total_vehicles}")
    print(f"anchors={len(traces)}")
    for row in summary_rows:
        print(
            f"{row['matsim_link_id']} matched={row['matched_vehicle_count']} "
            f"hour={row['selected_hour']} selected={row['selected_hour_vehicle_count']} "
            f"cluster_edges={row['cluster_edge_count']}"
        )
    print(f"output={args.output_dir}")


class AnchorTrace:
    def __init__(self, anchor: dict[str, str], edge_window: int) -> None:
        self.anchor = anchor
        self.edge_window = edge_window
        self.target_edge = anchor["nearest_sumo_edge_id"]
        self.matched_rows: list[dict[str, object]] = []
        self.offset_counts: dict[int, Counter[str]] = defaultdict(Counter)
        self.entry = Counter()
        self.exit = Counter()
        self.immediate_upstream = Counter()
        self.immediate_downstream = Counter()
        self.hour_counts = Counter()
        self.cluster_edges: list[str] = []
        self.cluster_roles: dict[str, str] = {}

    def add_vehicle(self, vehicle: dict[str, object], edges: list[str], target_index: int) -> None:
        vehicle["first_cluster_edge"] = self.target_edge
        vehicle["last_cluster_edge"] = self.target_edge
        vehicle["immediate_upstream_edge"] = edges[target_index - 1] if target_index > 0 else ""
        vehicle["immediate_downstream_edge"] = edges[target_index + 1] if target_index < len(edges) - 1 else ""
        self.matched_rows.append(vehicle)
        self.hour_counts[int(vehicle["depart_hour"])] += 1
        self.entry[str(vehicle["entry_edge"])] += 1
        self.exit[str(vehicle["exit_edge"])] += 1
        if target_index > 0:
            self.immediate_upstream[edges[target_index - 1]] += 1
        if target_index < len(edges) - 1:
            self.immediate_downstream[edges[target_index + 1]] += 1
        for offset in range(-self.edge_window, self.edge_window + 1):
            position = target_index + offset
            if 0 <= position < len(edges):
                self.offset_counts[offset][edges[position]] += 1

    def finalize_cluster(self, edge_window: int, min_context_share: float, min_context_count: int) -> None:
        matched = len(self.matched_rows)
        edge_roles: dict[str, str] = {self.target_edge: "target"}
        ordered: list[str] = []
        for offset in range(-edge_window, edge_window + 1):
            counter = self.offset_counts.get(offset, Counter())
            if offset == 0:
                edge = self.target_edge
                if edge not in ordered:
                    ordered.append(edge)
                continue
            for edge, count in counter.most_common(3):
                threshold = max(min_context_count, int(matched * min_context_share))
                if count < threshold:
                    continue
                role = "upstream_cluster" if offset < 0 else "downstream_cluster"
                edge_roles.setdefault(edge, role)
                if edge not in ordered:
                    ordered.append(edge)
        if self.target_edge not in ordered:
            ordered.insert(0, self.target_edge)
        self.cluster_edges = ordered
        self.cluster_roles = edge_roles

    def selected_hour(self) -> int:
        if not self.hour_counts:
            return 0
        return max(self.hour_counts.items(), key=lambda item: (item[1], -item[0]))[0]

    def selected_rows(self) -> list[dict[str, object]]:
        hour = self.selected_hour()
        rows = [row for row in self.matched_rows if int(row["depart_hour"]) == hour]
        rows.sort(key=lambda row: (float(row["depart_s"]), str(row["vehicle_id"])))
        return rows

    def write_outputs(self, candidate_dir: Path) -> None:
        selected = self.selected_rows()
        write_csv(candidate_dir / "all_anchor_crossing_routes.csv", self.matched_rows)
        write_csv(candidate_dir / "selected_cluster_route_slice.csv", selected)
        write_csv(candidate_dir / "route_gate_trace.csv", [self.route_gate_row()])
        write_csv(candidate_dir / "cluster_definition.csv", self.cluster_definition_rows())
        write_route_file(candidate_dir / "inputs" / "selected_cluster_human_routes.rou.xml", selected)
        self.write_selected_bottleneck(candidate_dir / "selected_bottleneck.md", selected)
        self.write_design_note(candidate_dir / "ROUTE_SLICE_DESIGN.md", selected)

    def route_gate_row(self) -> dict[str, object]:
        matched = len(self.matched_rows)
        return {
            "candidate_id": self.anchor["candidate_id"],
            "matsim_link_id": self.anchor["matsim_link_id"],
            "nearest_sumo_edge_id": self.target_edge,
            "bottleneck_type": self.anchor["bottleneck_type"],
            "name": self.anchor.get("name", ""),
            "matched_vehicle_count": matched,
            "top_entry_edges": top_items(self.entry),
            "top_exit_edges": top_items(self.exit),
            "top_immediate_upstream_edges": top_items(self.immediate_upstream),
            "top_immediate_downstream_edges": top_items(self.immediate_downstream),
            "hourly_demand": " | ".join(f"{hour}:{count}" for hour, count in sorted(self.hour_counts.items())),
            "selected_hour": self.selected_hour(),
            "selected_hour_vehicle_count": len(self.selected_rows()),
        }

    def cluster_definition_rows(self) -> list[dict[str, object]]:
        rows = []
        matched = max(1, len(self.matched_rows))
        for order, edge in enumerate(self.cluster_edges, start=1):
            offset_counts = []
            for offset, counter in sorted(self.offset_counts.items()):
                if counter.get(edge, 0):
                    offset_counts.append(f"{offset}:{counter[edge]}")
            count = max((counter.get(edge, 0) for counter in self.offset_counts.values()), default=0)
            rows.append(
                {
                    "cluster_order": order,
                    "sumo_edge_id": edge,
                    "cluster_role": self.cluster_roles.get(edge, "context"),
                    "max_offset_count": count,
                    "max_offset_share": f"{count / matched:.6f}",
                    "offset_counts": " | ".join(offset_counts),
                    "protected_discharge_control": str(self.cluster_roles.get(edge) in {"target", "upstream_cluster"}).lower(),
                }
            )
        return rows

    def write_selected_bottleneck(self, path: Path, selected: list[dict[str, object]]) -> None:
        lines = [
            "# Selected Multi-Bottleneck Candidate",
            "",
            "Status: route-gated candidate prepared from Open Berlin census-first anchor.",
            "",
            "## Anchor",
            "",
            f"- MATSim link: `{self.anchor['matsim_link_id']}`",
            f"- nearest SUMO edge: `{self.target_edge}`",
            f"- bottleneck type: `{self.anchor['bottleneck_type']}`",
            f"- name: `{self.anchor.get('name', '')}`",
            "",
            "## SUMO Cluster Edges",
            "",
            "```text",
            "\n".join(self.cluster_edges),
            "```",
            "",
            "## Demand Slice",
            "",
            f"- all-day anchor-crossing vehicles: `{len(self.matched_rows)}`",
            f"- selected hour: `{self.selected_hour()}`",
            f"- selected-hour vehicles: `{len(selected)}`",
            "",
            "## Route-Gate Trace",
            "",
            "| signal | top edges `edge:count:share-within-signal` |",
            "|---|---|",
            f"| entry | {top_items(self.entry)} |",
            f"| exit | {top_items(self.exit)} |",
            f"| immediate upstream | {top_items(self.immediate_upstream)} |",
            f"| immediate downstream | {top_items(self.immediate_downstream)} |",
            "",
            "## Interpretation",
            "",
            "This is a prepared SUMO smoke candidate, not yet a validated formal Layer 1 case. It must still pass human/protected SUMO smoke quality checks before promotion.",
            "",
        ]
        path.write_text("\n".join(lines), encoding="utf-8")

    def write_design_note(self, path: Path, selected: list[dict[str, object]]) -> None:
        lines = [
            "# Route Slice Design",
            "",
            "Status: route-slice input generated for multi-bottleneck Berlin-Mitte SUMO smoke v1.",
            "",
            "## Files",
            "",
            "- `selected_bottleneck.md`: cluster edge definition and route-gate trace.",
            "- `cluster_definition.csv`: edge roles for protected TraCI control.",
            "- `all_anchor_crossing_routes.csv`: all routes crossing the anchor SUMO edge.",
            "- `selected_cluster_route_slice.csv`: busiest-hour route slice.",
            "- `inputs/selected_cluster_human_routes.rou.xml`: SUMO route file for human/protected smoke.",
            "",
            "## Smoke Boundary",
            "",
            "This input isolates vehicles crossing the candidate anchor edge. It is suitable for smoke testing controller mechanics and micro signals. It is not a full-background Berlin-Mitte simulation and should not be treated as citywide evidence.",
            "",
            "## Promotion Rule",
            "",
            "After human/protected smoke, compare completion, teleports/collisions, delay, waiting, outflow, VSP proxy and queue proxy. The cleanest candidate can be promoted to the formal Layer 1 canonical bottleneck.",
            "",
        ]
        path.write_text("\n".join(lines), encoding="utf-8")

    def summary_row(self, total_vehicles: int, candidate_dir: Path) -> dict[str, object]:
        selected = self.selected_rows()
        return {
            "candidate_id": self.anchor["candidate_id"],
            "matsim_link_id": self.anchor["matsim_link_id"],
            "nearest_sumo_edge_id": self.target_edge,
            "bottleneck_type": self.anchor["bottleneck_type"],
            "name": self.anchor.get("name", ""),
            "matched_vehicle_count": len(self.matched_rows),
            "matched_vehicle_share": f"{len(self.matched_rows) / total_vehicles:.6f}" if total_vehicles else "0.000000",
            "selected_hour": self.selected_hour(),
            "selected_hour_vehicle_count": len(selected),
            "cluster_edge_count": len(self.cluster_edges),
            "cluster_edges": " ".join(self.cluster_edges),
            "top_upstream": top_items(self.immediate_upstream, 3),
            "top_downstream": top_items(self.immediate_downstream, 3),
            "candidate_dir": relative_posix(candidate_dir),
            "selected_route_file": relative_posix(candidate_dir / "inputs" / "selected_cluster_human_routes.rou.xml"),
            "selected_bottleneck_file": relative_posix(candidate_dir / "selected_bottleneck.md"),
        }


def read_immediate_tier_a_anchors(
    path: Path,
    include_reserve_existing_cutout: bool = False,
    candidate_filter: set[str] | None = None,
) -> list[dict[str, str]]:
    rows = read_csv(path)
    anchors = []
    for row in rows:
        if row.get("decision_panel") != "immediate_berlin_mitte":
            continue
        if not row.get("nearest_sumo_edge_id"):
            continue
        is_tier_a = row.get("priority") == "TierA"
        is_reserve = row.get("priority") == "reserve"
        if not is_tier_a and not (include_reserve_existing_cutout and is_reserve):
            continue
        if candidate_filter and row.get("candidate_id") not in candidate_filter and row.get("matsim_link_id") not in candidate_filter:
            continue
        anchors.append(row)
    return anchors


def parse_routes(route_file: Path, traces: dict[str, AnchorTrace]) -> int:
    target_to_trace = {trace.target_edge: trace for trace in traces.values()}
    total = 0
    with open_text(route_file) as handle:
        for _event, elem in ET.iterparse(handle, events=("end",)):
            if elem.tag == "route":
                continue
            if elem.tag != "vehicle":
                elem.clear()
                continue
            route = elem.find("route")
            if route is None or not route.attrib.get("edges"):
                elem.clear()
                continue
            total += 1
            edges = [edge for edge in route.attrib["edges"].split() if edge and not edge.startswith(":")]
            edge_positions = {edge: index for index, edge in enumerate(edges)}
            vehicle = vehicle_row(elem, edges)
            for target_edge, trace in target_to_trace.items():
                if target_edge in edge_positions:
                    trace.add_vehicle(dict(vehicle), edges, edge_positions[target_edge])
            elem.clear()
    return total


def vehicle_row(elem: ET.Element, edges: list[str]) -> dict[str, object]:
    depart = float(elem.attrib.get("depart", "0"))
    return {
        "vehicle_id": elem.attrib.get("id", ""),
        "depart_s": depart,
        "depart_hour": int(depart // 3600),
        "type": elem.attrib.get("type", ""),
        "entry_edge": edges[0] if edges else "",
        "exit_edge": edges[-1] if edges else "",
        "route_edge_count": len(edges),
        "route_edges": " ".join(edges),
    }


def write_route_file(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        handle.write('<routes xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/routes_file.xsd">\n')
        handle.write('    <vType id="DefaultVehicle" length="5.00" minGap="2.00" maxSpeed="50.00" accel="1.50" decel="4.50" sigma="0.50" tau="1.00"/>\n')
        for row in rows:
            handle.write(
                f'    <vehicle id="{row["vehicle_id"]}" type="DefaultVehicle" depart="{float(row["depart_s"]):.2f}">\n'
            )
            handle.write(f'        <route edges="{row["route_edges"]}"/>\n')
            handle.write("    </vehicle>\n")
        handle.write("</routes>\n")


def write_report(path: Path, summary_rows: list[dict[str, object]], args: argparse.Namespace) -> None:
    lines = [
        "# Multi-Bottleneck Berlin-Mitte Route Slice Prep Report",
        "",
        "Status: route-gated SUMO smoke inputs generated from census-first anchor links.",
        "",
        "## Scope",
        "",
        "This is the preparation step for `multi-bottleneck Berlin-Mitte SUMO smoke v1`. It does not run SUMO yet. It converts each selected MATSim anchor link into a SUMO target edge, a small cluster definition, a busiest-hour route slice, and a SUMO route file.",
        "",
        "## Input Settings",
        "",
        f"- decision shortlist: `{args.decision_shortlist.as_posix()}`",
        f"- route file: `{args.route_file.as_posix()}`",
        f"- context edge window: `{args.edge_window}`",
        f"- minimum context share: `{args.min_context_share}`",
        f"- minimum context count: `{args.min_context_count}`",
        "",
        "## Candidate Summary",
        "",
        "| anchor | SUMO edge | type | all-day vehicles | selected hour | selected vehicles | cluster edges | directory |",
        "|---|---|---|---:|---:|---:|---:|---|",
    ]
    for row in summary_rows:
        lines.append(
            f"| `{row['matsim_link_id']}` | `{row['nearest_sumo_edge_id']}` | {row['bottleneck_type']} | "
            f"{row['matched_vehicle_count']} | {row['selected_hour']} | {row['selected_hour_vehicle_count']} | "
            f"{row['cluster_edge_count']} | `{row['candidate_dir']}` |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- These are candidate smoke inputs, not validated bottlenecks yet.",
            "- The old four-edge cluster remains an early engineering gate.",
            "- After SUMO human/protected smoke, the cleanest of these census-first candidates should be promoted to the formal Layer 1 canonical bottleneck.",
            "- Candidates that do not run cleanly should either be repaired at the route-gate/cluster-definition level or retained only as panel candidates, not as the canonical case.",
            "",
            "## Next Step",
            "",
            "Run human/protected TraCI smoke for these prepared route slices, using each candidate's `selected_bottleneck.md`, `cluster_definition.csv`, and `inputs/selected_cluster_human_routes.rou.xml`.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = []
        for row in rows:
            for key in row:
                if key not in fieldnames:
                    fieldnames.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def open_text(path: Path):
    if path.suffix == ".gz":
        return gzip.open(path, "rt", encoding="utf-8")
    return path.open("rt", encoding="utf-8")


def top_items(counter: Counter[str], n: int = 8) -> str:
    total = sum(counter.values())
    if total == 0:
        return ""
    return " | ".join(f"{edge}:{count}:{count / total:.3f}" for edge, count in counter.most_common(n))


def slug_for_anchor(anchor: dict[str, str]) -> str:
    link = re.sub(r"[^A-Za-z0-9#-]+", "_", anchor["matsim_link_id"])
    name = re.sub(r"[^A-Za-z0-9]+", "_", anchor.get("name", "")).strip("_").lower()
    if name:
        return f"{link}_{name}"
    return link


def relative_posix(path: Path) -> str:
    try:
        return path.relative_to(Path.cwd()).as_posix()
    except ValueError:
        return path.as_posix()


if __name__ == "__main__":
    main()
