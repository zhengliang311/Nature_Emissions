"""Inventory signal movements and nearby MATSim activity before demand reconstruction."""

import argparse
import csv
import gzip
import json
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

from pyproj import Transformer
from sumolib import geomhelper
from sumolib.net import readNet


def write_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sumo-net", type=Path, required=True)
    parser.add_argument("--baseline-dir", type=Path, required=True)
    parser.add_argument("--through-mapping", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--tls", default="gneJ7")
    parser.add_argument("--radius", type=float, default=150.0)
    parser.add_argument("--begin", type=float, default=54000.0)
    parser.add_argument("--end", type=float, default=57600.0)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    net = readNet(str(args.sumo_net), withInternal=True)
    controlled = net.getTLS(args.tls).getConnections()
    junctions = {a.getEdge().getToNode().getID(): a.getEdge().getToNode().getCoord()
                 for a, _, _ in controlled}
    offsets = net.getLocationOffset()
    transform = Transformer.from_crs("EPSG:25832", net.getGeoProj().crs, always_xy=True)
    movements = [{"tls_link_index": index, "from_lane": a.getID(), "to_lane": b.getID(),
                  "from_edge": a.getEdge().getID(), "to_edge": b.getEdge().getID(),
                  "junction_id": a.getEdge().getToNode().getID(),
                  "approach_length_m": a.getLength(), "approach_speed_m_s": a.getSpeed()}
                 for a, b, index in controlled]
    write_rows(args.output_dir / "signal_movements.csv", sorted(movements, key=lambda r: r["tls_link_index"]))
    with gzip.open(args.baseline_dir / "berlin-v6.4.output_network.xml.gz", "rb") as handle:
        network = ET.parse(handle).getroot()
    nodes = {}
    for node in network.find("nodes"):
        x, y = transform.transform(float(node.get("x")), float(node.get("y")))
        nodes[node.get("id")] = (x+offsets[0], y+offsets[1])
    edges = {edge.getID(): edge for edge in net.getEdges()}
    links = {}
    for link in network.find("links"):
        if "car" not in link.get("modes", "").split(","):
            continue
        a, b = nodes[link.get("from")], nodes[link.get("to")]
        distance = min(geomhelper.distancePointToPolygon(point, [a, b]) for point in junctions.values())
        if distance > args.radius:
            continue
        same = edges.get(link.get("id"))
        links[link.get("id")] = {"matsim_link_id": link.get("id"), "from_node": link.get("from"),
                                  "to_node": link.get("to"), "length_m": float(link.get("length")),
                                  "freespeed_m_s": float(link.get("freespeed")),
                                  "capacity_veh_h": float(link.get("capacity")),
                                  "lanes": float(link.get("permlanes")), "modes": link.get("modes"),
                                  "distance_to_signal_junction_m": distance,
                                  "sumo_same_id_length_m": same.getLength() if same else ""}
    write_rows(args.output_dir / "nearby_matsim_road_links.csv", list(links.values()))
    with args.through_mapping.open(newline="", encoding="utf-8") as handle:
        through = {row["source_vehicle_id"] for row in csv.DictReader(handle)}
    states, activity, touched, through_touched = {}, defaultdict(Counter), defaultdict(set), defaultdict(set)
    last_entry, active_episodes, episodes, episode_indices = {}, {}, [], Counter()

    def close_episode(vehicle, reason, time):
        episode = active_episodes.pop(vehicle, None)
        if episode is not None:
            episode["end_reason"] = reason
            episode["last_observed_time_s"] = time
            episodes.append(episode)

    def observe_link(vehicle, mode, link, time, kind):
        if vehicle not in active_episodes:
            entry = last_entry.get(vehicle, (time, kind, ""))
            episode_indices[vehicle] += 1
            active_episodes[vehicle] = {"vehicle_id": vehicle, "network_mode": mode,
                                       "local_episode_index": episode_indices[vehicle],
                                       "first_observed_time_s": time, "first_link_entry_time_s": entry[0],
                                       "start_reason": entry[1], "links": [],
                                       "first_link_relative_position": entry[2],
                                       "last_link_relative_position": "",
                                       "first_link_entered_before_window": entry[0] < args.begin}
        episode = active_episodes[vehicle]
        if not episode["links"] or episode["links"][-1] != link:
            episode["links"].append(link)

    with gzip.open(args.baseline_dir / "berlin-v6.4.output_events.xml.gz", "rb") as handle:
        events = ET.iterparse(handle, events=("start", "end"))
        _, root = next(events)
        for event, elem in events:
            if event != "end" or elem.tag != "event":
                continue
            attrs = elem.attrib
            time = float(attrs["time"])
            if time >= args.end:
                break
            vehicle, kind, link = attrs.get("vehicle"), attrs.get("type"), attrs.get("link")
            if kind == "vehicle enters traffic":
                states[vehicle] = attrs.get("networkMode", "unknown")
            if kind in ("vehicle enters traffic", "entered link"):
                last_entry[vehicle] = (time, kind, attrs.get("relativePosition", "0"))
            mode = states.get(vehicle)
            if args.begin <= time and mode and link in links:
                key = (link, mode)
                if kind in ("entered link", "left link", "vehicle enters traffic", "vehicle leaves traffic"):
                    observe_link(vehicle, mode, link, time, kind)
                    activity[key][kind] += 1
                    touched[mode].add(vehicle)
                    if vehicle in through:
                        through_touched[mode].add(vehicle)
            if kind == "entered link" and link not in links:
                close_episode(vehicle, "search_area_exit", time)
            if kind == "vehicle leaves traffic":
                if vehicle in active_episodes:
                    active_episodes[vehicle]["last_link_relative_position"] = attrs.get("relativePosition", "")
                close_episode(vehicle, "traffic_exit", time)
                states.pop(vehicle, None)
                last_entry.pop(vehicle, None)
            elem.clear()
            root.clear()
    for vehicle in list(active_episodes):
        close_episode(vehicle, "end_of_observation_window", args.end)
    pairs = {(r["from_edge"], r["to_edge"]) for r in movements}
    episode_rows = []
    for episode in episodes:
        sequence = episode["links"]
        direct_pairs = [a+" -> "+b for a, b in zip(sequence, sequence[1:]) if (a, b) in pairs]
        episode_rows.append({**episode, "links": " ".join(sequence),
                             "shared_id_signal_pairs": "; ".join(direct_pairs),
                             "retained_in_through_diagnostic": episode["vehicle_id"] in through})
    write_rows(args.output_dir / "nearby_vehicle_link_episodes.csv", episode_rows)
    config = ET.parse(args.baseline_dir / "berlin-v6.4.output_config_reduced.xml").getroot()
    params = {p.get("name"): p.get("value") for p in config.find("module[@name='qsim']").findall("param")}
    factor = float(params["flowCapacityFactor"])
    rows = []
    for (link, mode), counts in sorted(activity.items()):
        rows.append({"matsim_link_id": link, "network_mode": mode,
                     "link_entries": counts["entered link"], "link_exits": counts["left link"],
                     "traffic_starts_in_link": counts["vehicle enters traffic"],
                     "traffic_ends_in_link": counts["vehicle leaves traffic"],
                     "sample_link_exit_rate_veh_h": counts["left link"]*3600/(args.end-args.begin),
                     "car_1pct_expansion_reference_veh_h": counts["left link"]*3600/(args.end-args.begin)/factor
                     if mode == "car" else ""})
    write_rows(args.output_dir / "nearby_mode_link_activity.csv", rows)
    record = {"baseline": str(args.baseline_dir), "tls_id": args.tls,
              "signal_junctions": junctions, "search_radius_m": args.radius,
              "begin_s": args.begin, "end_s": args.end,
              "controlled_lane_movements": len(movements),
              "controlled_incoming_edges": sorted({row["from_edge"] for row in movements}),
              "nearby_road_links": len(links), "flow_capacity_factor": factor,
              "storage_capacity_factor": float(params["storageCapacityFactor"]),
              "observed_vehicle_ids_by_network_mode": {k: len(v) for k, v in touched.items()},
              "retained_through_vehicle_ids_by_network_mode": {k: len(v) for k, v in through_touched.items()},
              "local_road_episodes": len(episode_rows),
              "episodes_with_shared_id_signal_pair": sum(bool(r["shared_id_signal_pairs"]) for r in episode_rows),
              "purpose": "Background completeness and reconstruction preparation from historical neutral events.",
              "limitations": "Proximity defines a search area, not a calibrated SUMO accounting region. "
                             "Shared edge IDs do not imply matching geometry. Network modes are not fleet classes. "
                             "Count expansion is a sampling reference, not reconstructed arrival demand. "
                             "Vehicle IDs can represent repeated trips; no count is interpreted as person trips. "
                             "Local episode sequences retain partial/window-censored traffic; shared-ID movement pairs "
                             "are only mapping candidates, not continuous SUMO routes."}
    (args.output_dir / "background_activity_inventory.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()
