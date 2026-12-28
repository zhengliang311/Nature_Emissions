"""Inspect local route connectivity and boundary geometry without rerouting demand."""

import argparse
import csv
import gzip
import json
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from pyproj import Transformer
from sumolib import geomhelper
from sumolib.net import readNet


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--episodes", type=Path, required=True)
    parser.add_argument("--matsim-network", type=Path, required=True)
    parser.add_argument("--sumo-network", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--link-paths", type=Path)
    parser.add_argument("--tls", default="gneJ7")
    args = parser.parse_args()
    episodes = json.loads(args.episodes.read_text())
    net = readNet(str(args.sumo_network), withInternal=True)
    edges = {edge.getID(): edge for edge in net.getEdges()}
    mapping = json.loads(args.link_paths.read_text())["link_paths"] if args.link_paths else {}
    with gzip.open(args.matsim_network, "rb") as handle:
        network = ET.parse(handle).getroot()
    transform = Transformer.from_crs("EPSG:25832", net.getGeoProj().crs, always_xy=True)
    offset = net.getLocationOffset()
    nodes = {}
    for node in network.find("nodes"):
        x, y = transform.transform(float(node.get("x")), float(node.get("y")))
        nodes[node.get("id")] = (x + offset[0], y + offset[1])
    links = {link.get("id"): link.attrib for link in network.find("links")}
    movements = {}
    for incoming, outgoing, index in net.getTLS(args.tls).getConnections():
        pair = (incoming.getEdge().getID(), outgoing.getEdge().getID())
        movements.setdefault(pair, []).append(index)

    def boundary(link_id, fraction):
        link = links[link_id]
        a, b = nodes[link["from"]], nodes[link["to"]]
        point = tuple(a[i] + fraction * (b[i] - a[i]) for i in (0, 1))
        candidates = [edges[key].getLane(0) for key in mapping.get(link_id, [link_id])]
        lane = min(candidates, key=lambda item: geomhelper.distancePointToPolygon(point, item.getShape()))
        shape = lane.getShape()
        position = geomhelper.polygonOffsetWithMinimumDistanceToPoint(point, shape)
        return (lane.getEdge().getID(), position / geomhelper.polyLength(shape) * lane.getLength(),
                geomhelper.distancePointToPolygon(point, shape))

    rows, turn_counts = [], Counter()
    for episode in episodes:
        sequence = episode["links"]
        missing = [link for link in sequence if link not in edges]
        disconnected = [a + " -> " + b for a, b in zip(sequence, sequence[1:])
                        if a in edges and b in edges and edges[b] not in edges[a].getOutgoing()]
        mapped = []
        for link in sequence:
            for edge in mapping.get(link, [link]):
                if not mapped or mapped[-1] != edge:
                    mapped.append(edge)
        mapped_missing = [edge for edge in mapped if edge not in edges]
        mapped_disconnected = [a + " -> " + b for a, b in zip(mapped, mapped[1:])
                               if a in edges and b in edges and edges[b] not in edges[a].getOutgoing()]
        turns = [pair for pair in zip(mapped, mapped[1:]) if pair in movements]
        turn_counts.update(turns)
        row = {"vehicle_id": episode["vehicle_id"], "local_episode_index": episode["local_episode_index"],
               "service_category": episode["service_category"], "entry_time_s": episode["entry_time_s"],
               "exit_time_s": episode["exit_time_s"], "entry_reason": episode["entry_reason"],
               "exit_reason": episode["exit_reason"], "matsim_links": " ".join(sequence),
               "missing_same_id_edges": " ".join(missing), "disconnected_same_id_pairs": "; ".join(disconnected),
               "continuous_same_id_path": not missing and not disconnected,
               "sumo_edges": " ".join(mapped),
               "mapped_missing_edges": " ".join(mapped_missing),
               "mapped_disconnected_pairs": "; ".join(mapped_disconnected),
               "continuous_mapped_path": not mapped_missing and not mapped_disconnected,
               "signal_pairs": "; ".join(a + " -> " + b for a, b in turns),
               "tls_indices_for_candidate_pairs": " ".join(str(i) for pair in turns for i in movements[pair]),
               "first_projected_edge": None, "first_lane_projected_position_m": None, "first_boundary_offset_m": None,
               "last_projected_edge": None, "last_lane_projected_position_m": None, "last_boundary_offset_m": None}
        for vehicle_class in ("passenger", "truck", "delivery"):
            conflicts = [edge for edge in mapped if edge in edges and not edges[edge].allows(vehicle_class)]
            for a, b in zip(mapped, mapped[1:]):
                if a not in edges or b not in edges or edges[b] not in edges[a].getOutgoing():
                    continue
                connections = edges[a].getOutgoing()[edges[b]]
                allowed = [connection for connection in connections
                           if connection.getFromLane().allows(vehicle_class)
                           and connection.getToLane().allows(vehicle_class)
                           and (not connection.getViaLaneID()
                                or net.getLane(connection.getViaLaneID()).allows(vehicle_class))]
                if not allowed:
                    conflicts.append(a + " -> " + b)
            row[vehicle_class + "_permission_conflicts"] = "; ".join(conflicts)
        if all(edge in edges for edge in mapping.get(sequence[0], [sequence[0]])):
            row["first_projected_edge"], row["first_lane_projected_position_m"], row["first_boundary_offset_m"] = boundary(
                sequence[0], float(episode["entry_relative_position"]))
        if all(edge in edges for edge in mapping.get(sequence[-1], [sequence[-1]])) and not episode["time_censored"]:
            fraction = float(episode["exit_relative_position"]) if episode["exit_reason"] == "traffic_exit" else 1
            row["last_projected_edge"], row["last_lane_projected_position_m"], row["last_boundary_offset_m"] = boundary(sequence[-1], fraction)
        rows.append(row)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / "background_route_candidates.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    offsets = [r[k] for r in rows for k in ("first_boundary_offset_m", "last_boundary_offset_m") if r[k] is not None]
    mapped_geometry = []
    for key, path in mapping.items():
        start_edge, start_position, start_error = boundary(key, 0)
        end_edge, end_position, end_error = boundary(key, 1)
        mapped_geometry.append({"matsim_link": key, "sumo_path": path,
                                "start_edge": start_edge, "start_position_m": start_position,
                                "end_edge": end_edge, "end_position_m": end_position,
                                "start_offset_m": start_error, "end_offset_m": end_error})
    summary = {"episodes": str(args.episodes), "matsim_network": str(args.matsim_network),
               "sumo_network": str(args.sumo_network), "episode_count": len(rows),
               "continuous_same_id_paths": sum(r["continuous_same_id_path"] for r in rows),
               "missing_same_id_paths": sum(bool(r["missing_same_id_edges"]) for r in rows),
               "disconnected_same_id_paths": sum(bool(r["disconnected_same_id_pairs"]) for r in rows),
               "link_path_definition": str(args.link_paths) if args.link_paths else None,
               "declared_mapping_geometry": mapped_geometry,
               "continuous_mapped_paths": sum(r["continuous_mapped_path"] for r in rows),
               "mapped_missing_paths": sum(bool(r["mapped_missing_edges"]) for r in rows),
               "mapped_disconnected_paths": sum(bool(r["mapped_disconnected_pairs"]) for r in rows),
               "candidate_vehicle_class_conflicts": {
                   kind: sum(bool(r[kind + "_permission_conflicts"]) for r in rows)
                   for kind in ("passenger", "truck", "delivery")},
               "source_categories": dict(Counter(r["service_category"] for r in rows)),
               "signal_turns": [{"from_edge": a, "to_edge": b, "episodes": count,
                                  "candidate_lane_indices": movements[(a, b)]} for (a, b), count in turn_counts.items()],
               "boundary_offset_range_m": [min(offsets), max(offsets)],
               "purpose": "Connectivity and representative lane-boundary preparation; no demand rerouting or simulation.",
               "limits": "Neither shared-ID nor declared geometry connectivity establishes common physical boundaries or calibrated travel costs. "
                         "Projected positions use lane 0 and straight MATSim node geometry, not observed lane or entry speed. "
                         "Vehicle-class permission checks are candidates, not fleet assignments or full lane-changing feasibility. "
                         "Fleet factors, vehicle permissions, sampling expansion and all-direction initialization remain unresolved."}
    (args.output_dir / "background_bridge_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
