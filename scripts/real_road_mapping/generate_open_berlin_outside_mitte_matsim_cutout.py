from __future__ import annotations

import argparse
import csv
import gzip
import math
import statistics
import subprocess
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_QUEUE = ROOT / "05_experiment_runs" / "phase3_open_berlin_outside_mitte_cutout_queue_v1" / "outside_mitte_cutout_queue_v1.csv"
DEFAULT_OPEN_BERLIN_RUN = ROOT / "05_experiment_runs" / "phase2_matsim_open_berlin_smoke" / "open_berlin_v6p4_1pct_0it"
DEFAULT_ROUTE_PLANS = (
    ROOT
    / "05_experiment_runs"
    / "phase3_open_berlin_panel_stage2a_micro_only_v1"
    / "B3_0it_time_windowed_trip_wide_mild_eco_weaker_p100"
    / "berlin-v6.4.output_plans.xml.gz"
)
DEFAULT_OUTPUT = ROOT / "05_experiment_runs" / "phase3_open_berlin_outside_mitte_cutout_330951949_v1"
ROAD_MODES = {"car", "ride", "truck", "freight"}


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Generate a MATSim-derived SUMO engineering cutout and route-slice input "
            "for the first outside-Mitte Open Berlin bottleneck candidate."
        )
    )
    parser.add_argument("--candidate-link-id", default="330951949#0")
    parser.add_argument("--queue", type=Path, default=DEFAULT_QUEUE)
    parser.add_argument("--open-berlin-run", type=Path, default=DEFAULT_OPEN_BERLIN_RUN)
    parser.add_argument("--route-plans-file", type=Path, default=DEFAULT_ROUTE_PLANS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--netconvert", default="netconvert")
    parser.add_argument("--edge-window", type=int, default=2)
    parser.add_argument("--min-context-share", type=float, default=0.20)
    parser.add_argument("--min-context-count", type=int, default=8)
    parser.add_argument("--max-target-time-s", type=float, default=108_000.0)
    parser.add_argument("--rerun-netconvert", action="store_true")
    args = parser.parse_args()

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "plain").mkdir(parents=True, exist_ok=True)
    (output_dir / "inputs").mkdir(parents=True, exist_ok=True)
    (output_dir / "logs").mkdir(parents=True, exist_ok=True)

    candidate = read_candidate(args.queue, args.candidate_link_id)
    net_file = output_dir / f"{safe_id(args.candidate_link_id)}_matsim_derived_cutout.net.xml"
    plain_prefix = output_dir / "plain" / f"{safe_id(args.candidate_link_id)}_matsim_derived"
    bbox = bbox_from_candidate(candidate)

    if args.rerun_netconvert or not net_file.exists():
        run_netconvert(
            netconvert=args.netconvert,
            network_file=args.open_berlin_run / "berlin-v6.4.output_network.xml.gz",
            bbox=bbox,
            net_file=net_file,
            plain_prefix=plain_prefix,
            log_file=output_dir / "logs" / "netconvert_matsim_derived.log",
        )

    net = read_sumo_net(net_file)
    matsim_lengths, matsim_speeds = read_matsim_link_costs(args.open_berlin_run / "berlin-v6.4.output_network.xml.gz")
    target_events = read_target_events(args.open_berlin_run / "berlin-v6.4.output_events.xml.gz", args.candidate_link_id)
    routes = read_matching_plan_routes(
        plans_file=args.route_plans_file,
        target_edge=args.candidate_link_id,
        target_events=target_events,
        net_edges=set(net["edge_ids"]),
        net_connections=set(net["connections"]),
        net_lengths=net["edge_lengths"],
        net_speeds=net["edge_speeds"],
        matsim_lengths=matsim_lengths,
        matsim_speeds=matsim_speeds,
    )
    routes = [row for row in routes if 0.0 <= float(row["target_left_s"]) <= args.max_target_time_s]
    raw_route_count = len(routes)
    routes, duplicate_route_count = deduplicate_same_vehicle_depart(routes)
    for index, row in enumerate(routes, start=1):
        row["route_instance_id"] = f"{row['vehicle_id']}__cutout_{index:05d}"
    selected = [row for row in routes if float(candidate["target_time_window_begin_s"]) <= row["target_left_s"] < float(candidate["target_time_window_end_s"])]
    selected.sort(key=lambda row: (row["cutout_depart_s"], row["vehicle_id"]))

    cluster_edges, cluster_roles, offset_counts = build_cluster(
        routes=routes,
        target_edge=args.candidate_link_id,
        edge_window=args.edge_window,
        min_context_share=args.min_context_share,
        min_context_count=args.min_context_count,
    )

    write_csv(output_dir / "all_anchor_crossing_routes.csv", route_rows(routes))
    write_csv(output_dir / "selected_cluster_route_slice.csv", route_rows(selected))
    write_csv(output_dir / "route_gate_trace.csv", [route_gate_row(candidate, routes, selected)])
    write_csv(output_dir / "cluster_definition.csv", cluster_definition_rows(cluster_edges, cluster_roles, offset_counts, len(routes)))
    write_route_file(output_dir / "inputs" / "selected_cluster_human_routes.rou.xml", selected)
    write_selected_bottleneck(output_dir / "selected_bottleneck.md", candidate, cluster_edges, routes, selected)
    write_report(
        output_dir / f"OUTSIDE_MITTE_{safe_id(args.candidate_link_id)}_MATSIM_DERIVED_CUTOUT_REPORT.md",
        candidate,
        bbox,
        net_file,
        net,
        routes,
        selected,
        cluster_edges,
        raw_route_count,
        duplicate_route_count,
    )

    print(f"candidate={args.candidate_link_id}")
    print(f"net_edges={len(net['edge_ids'])}")
    print(f"net_lanes={net['lane_count']}")
    print(f"target_exists={args.candidate_link_id in set(net['edge_ids'])}")
    print(f"target_left_events={len(target_events)}")
    print(f"raw_matched_routes={raw_route_count}")
    print(f"deduplicated_routes_removed={duplicate_route_count}")
    print(f"matched_routes={len(routes)}")
    print(f"selected_routes={len(selected)}")
    print(f"cluster_edges={len(cluster_edges)}")
    print(f"output={output_dir}")


def read_candidate(path: Path, link_id: str) -> dict[str, str]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            if row["matsim_link_id"] == link_id:
                return row
    raise RuntimeError(f"Candidate link {link_id} not found in {path}")


def bbox_from_candidate(row: dict[str, str]) -> tuple[float, float, float, float]:
    x = float(row["midpoint_x"])
    y = float(row["midpoint_y"])
    radius = float(row["recommended_cutout_radius_m"])
    return (x - radius, y - radius, x + radius, y + radius)


def run_netconvert(
    netconvert: str,
    network_file: Path,
    bbox: tuple[float, float, float, float],
    net_file: Path,
    plain_prefix: Path,
    log_file: Path,
) -> None:
    boundary = ",".join(fmt(value) for value in bbox)
    command = [
        netconvert,
        "--matsim-files",
        str(network_file),
        "--matsim.keep-length",
        "--matsim.lanes-from-capacity",
        "--dismiss-vclasses",
        "--keep-edges.in-boundary",
        boundary,
        "--remove-edges.isolated",
        "--keep-edges.components",
        "1",
        "--output-file",
        str(net_file),
        "--plain-output-prefix",
        str(plain_prefix),
    ]
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    log_file.write_text(
        "COMMAND\n" + " ".join(command) + "\n\nSTDOUT\n" + result.stdout + "\n\nSTDERR\n" + result.stderr,
        encoding="utf-8",
    )
    if result.returncode != 0:
        raise RuntimeError(f"netconvert failed with exit {result.returncode}; see {log_file}")


def read_sumo_net(path: Path) -> dict[str, object]:
    root = ET.parse(path).getroot()
    edge_ids: list[str] = []
    edge_lengths: dict[str, float] = {}
    edge_speeds: dict[str, float] = {}
    permission_counter: Counter[str] = Counter()
    connections: set[tuple[str, str]] = set()
    for edge in root.findall("edge"):
        if edge.get("function"):
            continue
        edge_id = edge.get("id", "")
        if not edge_id:
            continue
        edge_ids.append(edge_id)
        lanes = edge.findall("lane")
        if lanes:
            lane = lanes[0]
            edge_lengths[edge_id] = fnum(lane.get("length"), 0.0)
            edge_speeds[edge_id] = fnum(lane.get("speed"), 0.0)
            for lane in lanes:
                allow = lane.get("allow", "")
                disallow = lane.get("disallow", "")
                permission_counter[f"allow={allow}|disallow={disallow}"] += 1
    for connection in root.findall("connection"):
        from_edge = connection.get("from", "")
        to_edge = connection.get("to", "")
        if from_edge and to_edge:
            connections.add((from_edge, to_edge))
    return {
        "edge_ids": edge_ids,
        "connections": connections,
        "edge_lengths": edge_lengths,
        "edge_speeds": edge_speeds,
        "lane_count": len(root.findall(".//lane")),
        "junction_count": len(root.findall("junction")),
        "permission_counter": permission_counter,
        "location": root.find("location").attrib if root.find("location") is not None else {},
    }


def read_matsim_link_costs(path: Path) -> tuple[dict[str, float], dict[str, float]]:
    lengths: dict[str, float] = {}
    speeds: dict[str, float] = {}
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for _, elem in ET.iterparse(handle, events=("end",)):
            if elem.tag == "link":
                link_id = elem.get("id", "")
                if link_id:
                    lengths[link_id] = fnum(elem.get("length"), 0.0)
                    speeds[link_id] = fnum(elem.get("freespeed"), 0.0)
            elem.clear()
    return lengths, speeds


def read_target_events(path: Path, target_edge: str) -> dict[str, dict[str, float]]:
    events: dict[str, dict[str, float]] = defaultdict(dict)
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for _, elem in ET.iterparse(handle, events=("end",)):
            if elem.tag == "event" and elem.get("link") == target_edge:
                vehicle = elem.get("vehicle", "")
                if vehicle:
                    event_type = elem.get("type", "")
                    if event_type == "entered link":
                        events[vehicle]["target_enter_s"] = fnum(elem.get("time"), math.nan)
                    elif event_type == "left link":
                        events[vehicle]["target_left_s"] = fnum(elem.get("time"), math.nan)
            elem.clear()
    return {
        vehicle: times
        for vehicle, times in events.items()
        if not math.isnan(times.get("target_left_s", math.nan))
    }


def read_matching_plan_routes(
    plans_file: Path,
    target_edge: str,
    target_events: dict[str, dict[str, float]],
    net_edges: set[str],
    net_connections: set[tuple[str, str]],
    net_lengths: dict[str, float],
    net_speeds: dict[str, float],
    matsim_lengths: dict[str, float],
    matsim_speeds: dict[str, float],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    current_plan_selected = False
    current_leg_mode = ""
    current_leg_dep_time = "0"
    with gzip.open(plans_file, "rt", encoding="utf-8") as handle:
        for event, elem in ET.iterparse(handle, events=("start", "end")):
            if event == "start" and elem.tag == "plan":
                current_plan_selected = elem.get("selected", "no") == "yes"
                continue
            if event == "end" and elem.tag == "plan":
                current_plan_selected = False
                current_leg_mode = ""
                current_leg_dep_time = "0"
                elem.clear()
                continue
            if event == "start" and elem.tag == "leg":
                if not current_plan_selected:
                    continue
                current_leg_mode = elem.get("mode", "")
                current_leg_dep_time = elem.get("dep_time", "0")
                continue
            if event == "end" and elem.tag == "leg":
                current_leg_mode = ""
                current_leg_dep_time = "0"
                elem.clear()
                continue
            if event != "end" or elem.tag != "route":
                continue
            if not current_plan_selected:
                elem.clear()
                continue
            if current_leg_mode not in ROAD_MODES or elem.get("type") != "links":
                elem.clear()
                continue
            vehicle_id = elem.get("vehicleRefId", "")
            full_edges = [edge for edge in (elem.text or "").split() if edge and not edge.startswith(":")]
            if target_edge not in full_edges:
                elem.clear()
                continue
            segment = cutout_segment(full_edges, target_edge, net_edges, net_connections)
            if not segment:
                elem.clear()
                continue
            target_index = segment.index(target_edge)
            leg_dep_s = parse_time_s(current_leg_dep_time)
            full_target_index = full_edges.index(target_edge)
            if vehicle_id in target_events:
                target_enter_s = target_events[vehicle_id].get("target_enter_s", target_events[vehicle_id]["target_left_s"])
                target_left_s = target_events[vehicle_id]["target_left_s"]
                timing_source = "event_matched"
            else:
                target_enter_s = leg_dep_s + freeflow_time(full_edges[:full_target_index], matsim_lengths, matsim_speeds)
                target_left_s = target_enter_s + freeflow_time([target_edge], matsim_lengths, matsim_speeds)
                timing_source = "plan_freeflow_estimated"
            cutout_depart_s = target_enter_s - freeflow_time(segment[:target_index], net_lengths, net_speeds)
            rows.append(
                {
                    "vehicle_id": vehicle_id,
                    "mode": current_leg_mode,
                    "timing_source": timing_source,
                    "leg_dep_s": leg_dep_s,
                    "target_enter_s": target_enter_s,
                    "target_left_s": target_left_s,
                    "cutout_depart_s": max(0.0, cutout_depart_s),
                    "entry_edge": segment[0],
                    "exit_edge": segment[-1],
                    "target_offset": target_index,
                    "route_edge_count": len(segment),
                    "route_edges": " ".join(segment),
                    "full_route_edge_count": len(full_edges),
                    "pre_cutout_edge_count": full_edges.index(segment[0]),
                    "post_cutout_edge_count": len(full_edges) - full_edges.index(segment[-1]) - 1,
                }
            )
            elem.clear()
    return rows


def cutout_segment(
    full_edges: list[str],
    target_edge: str,
    net_edges: set[str],
    net_connections: set[tuple[str, str]],
) -> list[str]:
    target_index = full_edges.index(target_edge)
    start = target_index
    while (
        start > 0
        and full_edges[start - 1] in net_edges
        and (full_edges[start - 1], full_edges[start]) in net_connections
    ):
        start -= 1
    end = target_index
    while (
        end + 1 < len(full_edges)
        and full_edges[end + 1] in net_edges
        and (full_edges[end], full_edges[end + 1]) in net_connections
    ):
        end += 1
    return full_edges[start : end + 1]


def deduplicate_same_vehicle_depart(routes: list[dict[str, object]]) -> tuple[list[dict[str, object]], int]:
    grouped: dict[tuple[str, str], list[dict[str, object]]] = defaultdict(list)
    for row in routes:
        key = (str(row["vehicle_id"]), f"{float(row['cutout_depart_s']):.3f}")
        grouped[key].append(row)

    deduplicated: list[dict[str, object]] = []
    duplicate_count = 0
    for group in grouped.values():
        if len(group) > 1:
            duplicate_count += len(group) - 1
        deduplicated.append(
            max(
                group,
                key=lambda row: (
                    int(row["route_edge_count"]),
                    int(row["post_cutout_edge_count"]),
                    str(row["route_edges"]),
                ),
            )
        )
    deduplicated.sort(key=lambda row: (float(row["target_left_s"]), str(row["vehicle_id"]), float(row["cutout_depart_s"])))
    return deduplicated, duplicate_count


def freeflow_time(edges: list[str], lengths: dict[str, float], speeds: dict[str, float]) -> float:
    total = 0.0
    for edge in edges:
        speed = speeds.get(edge, 0.0)
        if speed > 0:
            total += lengths.get(edge, 0.0) / speed
    return total


def build_cluster(
    routes: list[dict[str, object]],
    target_edge: str,
    edge_window: int,
    min_context_share: float,
    min_context_count: int,
) -> tuple[list[str], dict[str, str], dict[int, Counter[str]]]:
    offset_counts: dict[int, Counter[str]] = defaultdict(Counter)
    for row in routes:
        edges = str(row["route_edges"]).split()
        target_index = edges.index(target_edge)
        for offset in range(-edge_window, edge_window + 1):
            index = target_index + offset
            if 0 <= index < len(edges):
                offset_counts[offset][edges[index]] += 1

    matched = max(1, len(routes))
    roles = {target_edge: "target"}
    ordered: list[str] = []
    for offset in range(-edge_window, edge_window + 1):
        if offset == 0:
            if target_edge not in ordered:
                ordered.append(target_edge)
            continue
        threshold = max(min_context_count, int(matched * min_context_share))
        for edge, count in offset_counts[offset].most_common(3):
            if count < threshold:
                continue
            roles.setdefault(edge, "upstream_cluster" if offset < 0 else "downstream_cluster")
            if edge not in ordered:
                ordered.append(edge)
    return ordered, roles, offset_counts


def route_rows(routes: list[dict[str, object]]) -> list[dict[str, object]]:
    fields = [
        "route_instance_id",
        "vehicle_id",
        "mode",
        "timing_source",
        "leg_dep_s",
        "target_enter_s",
        "target_left_s",
        "cutout_depart_s",
        "entry_edge",
        "exit_edge",
        "target_offset",
        "route_edge_count",
        "full_route_edge_count",
        "pre_cutout_edge_count",
        "post_cutout_edge_count",
        "route_edges",
    ]
    return [{field: row[field] for field in fields} for row in routes]


def route_gate_row(candidate: dict[str, str], routes: list[dict[str, object]], selected: list[dict[str, object]]) -> dict[str, object]:
    hour_counts = Counter(int(float(row["target_left_s"]) // 3600) for row in routes)
    entry = Counter(str(row["entry_edge"]) for row in routes)
    exit_counter = Counter(str(row["exit_edge"]) for row in routes)
    selected_begin = int(float(candidate["target_time_window_begin_s"]) // 3600)
    return {
        "candidate_id": candidate["candidate_id"],
        "matsim_link_id": candidate["matsim_link_id"],
        "nearest_sumo_edge_id": candidate["matsim_link_id"],
        "bottleneck_type": candidate["bottleneck_type"],
        "name": candidate.get("name", ""),
        "matched_vehicle_count": len(routes),
        "target_hour_counts": " | ".join(f"{hour}:{count}" for hour, count in sorted(hour_counts.items())),
        "selected_hour": selected_begin,
        "selected_hour_vehicle_count": len(selected),
        "top_entry_edges": top_items(entry),
        "top_exit_edges": top_items(exit_counter),
    }


def cluster_definition_rows(
    cluster_edges: list[str],
    roles: dict[str, str],
    offset_counts: dict[int, Counter[str]],
    matched_count: int,
) -> list[dict[str, object]]:
    matched = max(1, matched_count)
    rows = []
    for order, edge in enumerate(cluster_edges, start=1):
        count = max((counter.get(edge, 0) for counter in offset_counts.values()), default=0)
        rows.append(
            {
                "cluster_order": order,
                "sumo_edge_id": edge,
                "cluster_role": roles.get(edge, "context"),
                "max_offset_count": count,
                "max_offset_share": f"{count / matched:.6f}",
                "offset_counts": " | ".join(
                    f"{offset}:{counter[edge]}" for offset, counter in sorted(offset_counts.items()) if counter.get(edge, 0)
                ),
                "protected_discharge_control": str(roles.get(edge) in {"target", "upstream_cluster"}).lower(),
            }
        )
    return rows


def write_route_file(path: Path, routes: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        handle.write('<routes xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/routes_file.xsd">\n')
        handle.write('    <vType id="DefaultVehicle" vClass="passenger" carFollowModel="Krauss" accel="2.6" decel="4.5" sigma="0.5" tau="1.0" minGap="2.5"/>\n')
        for row in routes:
            handle.write(f'    <vehicle id="{row["route_instance_id"]}" type="DefaultVehicle" depart="{float(row["cutout_depart_s"]):.2f}">\n')
            handle.write(f'        <route edges="{row["route_edges"]}"/>\n')
            handle.write("    </vehicle>\n")
        handle.write("</routes>\n")


def write_selected_bottleneck(path: Path, candidate: dict[str, str], cluster_edges: list[str], routes: list[dict[str, object]], selected: list[dict[str, object]]) -> None:
    lines = [
        "# Outside-Mitte Selected Bottleneck",
        "",
        "Status: MATSim-derived SUMO engineering cutout and route-slice gate prepared.",
        "",
        "Important limitation: this is not yet an OSM-derived publication micro-network. It is a geometry/interface cutout generated from the Open Berlin MATSim network with vehicle-class restrictions dismissed so that SUMO can load road-mode routes.",
        "",
        "## Anchor",
        "",
        f"- MATSim link / SUMO edge: `{candidate['matsim_link_id']}`",
        f"- candidate id: `{candidate['candidate_id']}`",
        f"- type: `{candidate['bottleneck_type']}`",
        f"- name: `{candidate.get('name', '')}`",
        f"- target time window: `{candidate['target_time_window_begin_s']}-{candidate['target_time_window_end_s']} s`",
        "",
        "## Cluster Edges",
        "",
        "```text",
        "\n".join(cluster_edges),
        "```",
        "",
        "## Route Slice",
        "",
        f"- all-day MATSim plan routes crossing the target edge: `{len(routes)}`",
        f"- selected target-hour vehicles: `{len(selected)}`",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_report(
    path: Path,
    candidate: dict[str, str],
    bbox: tuple[float, float, float, float],
    net_file: Path,
    net: dict[str, object],
    routes: list[dict[str, object]],
    selected: list[dict[str, object]],
    cluster_edges: list[str],
    raw_route_count: int,
    duplicate_route_count: int,
) -> None:
    left_times = [float(row["target_left_s"]) for row in routes]
    cutout_lengths = [int(row["route_edge_count"]) for row in routes]
    selected_lengths = [int(row["route_edge_count"]) for row in selected]
    timing_sources = Counter(str(row["timing_source"]) for row in routes)
    permission_summary = "; ".join(f"{key}:{value}" for key, value in net["permission_counter"].most_common())
    smoke_summary = read_optional_first_csv(path.parent / "sumo_human_smoke_summary.csv")
    if not smoke_summary:
        smoke_summary = read_optional_first_csv(
            path.parent / "sumo_human_smoke" / "summary" / "real_road_sumo_smoke_summary.csv"
        )
    status = "first outside-Mitte engineering cutout generated and route-gated."
    if smoke_summary:
        status = "first outside-Mitte engineering cutout generated, route-gated, and human-smoke tested."
    lines = [
        f"# Outside-Mitte {candidate['matsim_link_id']} MATSim-Derived SUMO Cutout Report",
        "",
        f"Status: {status}",
        "",
        "## What Was Generated",
        "",
        f"- candidate: `{candidate['candidate_id']}` / `{candidate['matsim_link_id']}`",
        f"- type/name: `{candidate['bottleneck_type']}` / `{candidate.get('name', '')}`",
        f"- source network: Open Berlin MATSim output network",
        f"- SUMO net: `{relative(net_file)}`",
        f"- bbox EPSG:25832: `{fmt(bbox[0])},{fmt(bbox[1])},{fmt(bbox[2])},{fmt(bbox[3])}`",
        f"- target time window: `{candidate['target_time_window_begin_s']}-{candidate['target_time_window_end_s']} s`",
        "",
        "## Geometry And Network QA",
        "",
        f"- ordinary edges: `{len(net['edge_ids'])}`",
        f"- lanes: `{net['lane_count']}`",
        f"- junctions: `{net['junction_count']}`",
        f"- target edge exists: `{candidate['matsim_link_id'] in set(net['edge_ids'])}`",
        f"- ordinary-edge lane permission summary: `{permission_summary}`",
        "",
        "## Route-Gate QA",
        "",
        f"- raw selected-plan route matches crossing the target edge: `{raw_route_count}`",
        f"- duplicate same-vehicle/same-depart matches removed: `{duplicate_route_count}`",
        f"- all-day MATSim plan routes crossing the target edge: `{len(routes)}`",
        f"- selected target-hour routes: `{len(selected)}`",
        f"- timing sources: `{'; '.join(f'{key}:{value}' for key, value in timing_sources.most_common())}`",
        f"- target-left time range: `{fmt(min(left_times))}-{fmt(max(left_times))} s`" if left_times else "- target-left time range: `NA`",
        f"- median cutout route length: `{statistics.median(cutout_lengths) if cutout_lengths else 0}` edges",
        f"- median selected cutout route length: `{statistics.median(selected_lengths) if selected_lengths else 0}` edges",
        f"- cluster edge count: `{len(cluster_edges)}`",
        "",
    ]
    if smoke_summary:
        lines.extend(
            [
                "## SUMO Human Smoke",
                "",
                f"- route instances inserted: `{smoke_value(smoke_summary, 'inserted', 'final_inserted', 'vehicle_count')}`",
                f"- arrived: `{smoke_value(smoke_summary, 'arrived', 'final_arrived')}`",
                f"- collisions: `{smoke_value(smoke_summary, 'collisions', 'final_collisions')}`",
                f"- teleports: `{smoke_value(smoke_summary, 'teleports', 'final_teleports')}`",
                f"- mean route length: `{smoke_summary.get('mean_route_length_m', '')} m`",
                f"- mean duration: `{smoke_summary.get('mean_duration_s', '')} s`",
                f"- mean waiting time: `{smoke_summary.get('mean_waiting_time_s', '')} s`",
                f"- mean time loss: `{smoke_summary.get('mean_time_loss_s', '')} s`",
                f"- mean depart delay: `{smoke_summary.get('mean_depart_delay_s', '')} s`",
                f"- direct SUMO CO2: `{smoke_value(smoke_summary, 'CO2_g', default='not_available')} g`",
                "",
            ]
        )
    lines.extend(
        [
        "## Interpretation",
        "",
        "This completes the first outside-Mitte cutout/interface gate, but only as a MATSim-derived engineering asset. The route slice is now constrained to MATSim selected plans and removes duplicate same-vehicle/same-depart matches, so it better represents actual behavior-realized exposure rather than plan-choice alternatives. It is good enough to test ID alignment, route slicing, candidate exposure, SUMO loading and fixed-route baseline feasibility. It is not yet a final micro-physics network because it does not recover OSM lane tags, signal plans, turn lanes, bus stops or detailed junction control.",
        "",
        "If the human smoke is clean, the same mixed-fleet mild-eco strategy gate can be attempted. For publication-grade external validity, an OSM-derived cutout for this bbox should still be generated or located and compared against this MATSim-derived skeleton.",
        "",
        "## Outputs",
        "",
        "- `selected_bottleneck.md`",
        "- `route_gate_trace.csv`",
        "- `cluster_definition.csv`",
        "- `all_anchor_crossing_routes.csv`",
        "- `selected_cluster_route_slice.csv`",
        "- `inputs/selected_cluster_human_routes.rou.xml`",
        "- `sumo_human_smoke_summary.csv`",
    ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def read_optional_first_csv(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        return next(reader, {})


def smoke_value(row: dict[str, str], *keys: str, default: str = "") -> str:
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            return value
    return default


def top_items(counter: Counter[str], limit: int = 5) -> str:
    total = sum(counter.values())
    return " | ".join(f"{key}:{value}:{value / total:.3f}" for key, value in counter.most_common(limit)) if total else ""


def parse_time_s(value: str) -> float:
    text = (value or "0").strip()
    if ":" not in text:
        return fnum(text, 0.0)
    parts = [float(part) for part in text.split(":")]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    return parts[0] if parts else 0.0


def fnum(value: object, default: float = math.nan) -> float:
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default


def fmt(value: float) -> str:
    return f"{value:.6f}"


def safe_id(value: str) -> str:
    return value.replace("#", "_").replace("-", "m")


def relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


if __name__ == "__main__":
    main()
