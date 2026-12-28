"""Extract unambiguous through trips for a common-boundary human model comparison."""

import argparse
import gzip
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from prepare_corridor_path_bridge import LINKS, PATH_EDGES
from run_emissions_interface_study import write_csv


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline-dir", type=Path, required=True)
    parser.add_argument("--path-bridge-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--begin", type=float, default=54000)
    parser.add_argument("--depart-end", type=float, default=57600)
    parser.add_argument("--drain-end", type=float, default=61200)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    bridge = json.loads((args.path_bridge_dir / "candidate_bridge_definition.json").read_text())
    if tuple(bridge["known_connected_path"]) != PATH_EDGES:
        raise ValueError("Unexpected corridor path")
    import csv
    with (args.path_bridge_dir / "candidate_link_path_bridge.csv").open(newline="", encoding="utf-8") as handle:
        segments = list(csv.DictReader(handle))
    states, active, candidates, traversals = {}, {}, [], []

    def close(vehicle, reason):
        trip = active.pop(vehicle, None)
        if trip is not None:
            trip["end_reason"] = reason
            trip["full_through"] = tuple(trip["links"]) == LINKS and reason == "corridor_exit"
            candidates.append(trip)

    with gzip.open(args.baseline_dir / "berlin-v6.4.output_events.xml.gz", "rb") as handle:
        parser_events = ET.iterparse(handle, events=("start", "end"))
        _, root = next(parser_events)
        for event, elem in parser_events:
            if event != "end" or elem.tag != "event":
                continue
            attrs = elem.attrib
            time = float(attrs["time"])
            if time > args.drain_end:
                break
            vehicle = attrs.get("vehicle")
            kind, link = attrs.get("type"), attrs.get("link")
            if kind == "vehicle enters traffic":
                states[vehicle] = {"person_id": attrs.get("person", ""), "mode": attrs.get("networkMode")}
            elif kind == "vehicle leaves traffic":
                close(vehicle, "traffic_exit")
                states.pop(vehicle, None)
            elif states.get(vehicle, {}).get("mode") == "car":
                if kind == "entered link":
                    if link == LINKS[0] and args.begin <= time < args.depart_end:
                        close(vehicle, "reentry")
                        active[vehicle] = {"vehicle_id": vehicle, "person_id": states[vehicle]["person_id"],
                                           "enter_time_s": time, "last_enter_s": time, "links": [], "leave_time_s": None}
                    if vehicle in active:
                        if link in LINKS:
                            active[vehicle]["last_enter_s"] = time
                        else:
                            close(vehicle, "route_left_corridor")
                elif kind == "left link" and vehicle in active and link in LINKS:
                    trip = active[vehicle]
                    trip["links"].append(link)
                    trip["leave_time_s"] = time
                    traversals.append({"vehicle_id": vehicle, "matsim_link_id": link,
                                       "enter_time_s": trip["last_enter_s"], "leave_time_s": time})
                    if link == LINKS[-1]:
                        close(vehicle, "corridor_exit")
            elem.clear()
            root.clear()
    for vehicle in list(active):
        close(vehicle, "unfinished_at_drain")
    full = [r for r in candidates if r["full_through"]]
    write_csv(args.output_dir / "through_trip_candidates.csv",
              [{**r, "links": " ".join(r["links"])} for r in candidates])
    write_csv(args.output_dir / "matsim_link_traversals.csv", traversals)
    routes = ET.Element("routes")
    ET.SubElement(routes, "vType", id="human", accel="1.5", decel="4.5", sigma="0.5", tau="1.0",
                  minGap="2.0", emissionClass="HBEFA3/PC_G_EU4")
    route_rows = []
    for i, trip in enumerate(sorted(full, key=lambda r: r["enter_time_s"])):
        vehicle = ET.SubElement(routes, "vehicle", id=f"bridge_{i}", type="human",
                                depart=str(trip["enter_time_s"]), departLane="best", departSpeed="max",
                                departPos=segments[0]["sumo_start_position_m"],
                                arrivalPos=segments[-1]["sumo_end_position_m"])
        ET.SubElement(vehicle, "route", edges=" ".join(PATH_EDGES))
        route_rows.append({"sumo_vehicle_id": vehicle.get("id"), "source_vehicle_id": trip["vehicle_id"],
                           "source_person_id": trip["person_id"], "matsim_enter_s": trip["enter_time_s"],
                           "matsim_leave_s": trip["leave_time_s"],
                           "matsim_duration_s": trip["leave_time_s"]-trip["enter_time_s"]})
    ET.indent(routes)
    ET.ElementTree(routes).write(args.output_dir / "common_boundary_human.rou.xml", encoding="utf-8", xml_declaration=True)
    write_csv(args.output_dir / "through_trip_mapping.csv", route_rows)
    config = ET.parse(args.baseline_dir / "berlin-v6.4.output_config_reduced.xml").getroot()
    qsim = next(m for m in config.findall("module") if m.get("name") == "qsim")
    capacities = {p.get("name"): p.get("value") for p in qsim.findall("param")
                  if p.get("name") in ("flowCapacityFactor", "storageCapacityFactor")}
    record = {"begin_s": args.begin, "depart_end_s": args.depart_end, "drain_end_s": args.drain_end,
              "matsim_links": LINKS, "sumo_edges": PATH_EDGES, "candidate_count": len(candidates),
              "full_through_count": len(full), "partial_or_unfinished_count": len(candidates)-len(full),
              **capacities, "source": str(args.baseline_dir),
              "purpose": "Matched geometry and through-trip travel-time diagnostic, not a capacity calibration.",
              "limitations": "Sampled MATSim demand on full SUMO lanes; background and route entry-speed information "
                             "are omitted. DepartSpeed=max is an explicit engineering initialization. "
                             "Through-only routes cannot serve as an inventory of all corridor activity."}
    (args.output_dir / "common_demand_definition.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()
