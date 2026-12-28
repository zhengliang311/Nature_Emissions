"""Trace unclosed car traffic episodes and stuck events in a completed iteration."""

import argparse
import csv
import gzip
import json
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path


def audit(events_file, transit_vehicles, link_lengths):
    active, last_person_event, stuck = {}, {}, []
    counts = Counter()
    road = Counter()
    transit_drivers = set()
    overwritten = []
    last_time = 0.0
    with gzip.open(events_file, "rb") as handle:
        events = ET.iterparse(handle, events=("start", "end"))
        _, root = next(events)
        for event, element in events:
            if event != "end" or element.tag != "event":
                continue
            row = element.attrib
            kind, time = row["type"], float(row["time"])
            last_time = max(last_time, time)
            vehicle, person = row.get("vehicle"), row.get("person")
            if kind == "vehicle enters traffic" and vehicle in transit_vehicles:
                transit_drivers.add(person)
            if kind == "vehicle enters traffic" and row["networkMode"] == "car":
                counts["started_car_episodes"] += 1
                is_transit = vehicle in transit_vehicles
                if not is_transit:
                    road["started_car_episodes"] += 1
                if vehicle in active:
                    overwritten.append(dict(active[vehicle]))
                active[vehicle] = {"vehicle": vehicle, "person": person, "start_time_s": time,
                                   "start_link": row["link"], "last_traffic_event": kind,
                                   "last_traffic_time_s": time, "last_link": row["link"],
                                   "is_transit_vehicle": is_transit, "distance_link": row["link"],
                                   "relative_position": float(row["relativePosition"])}
            elif kind == "vehicle leaves traffic" and vehicle in active:
                counts["ended_car_episodes"] += 1
                trip = active[vehicle]
                if not trip["is_transit_vehicle"]:
                    road["ended_car_episodes"] += 1
                    road["ended_car_time_s"] += time - trip["start_time_s"]
                    if trip["distance_link"] is not None:
                        road["executed_car_km"] += link_lengths[row["link"]] * (
                            float(row["relativePosition"]) - trip["relative_position"]) / 1000
                del active[vehicle]
            elif kind in ("entered link", "left link") and vehicle in active:
                trip = active[vehicle]
                if kind == "entered link" and row["link"] != trip["distance_link"]:
                    trip.update(distance_link=row["link"], relative_position=0)
                elif kind == "left link":
                    if not trip["is_transit_vehicle"]:
                        road["executed_car_km"] += link_lengths[row["link"]] * (1-trip["relative_position"]) / 1000
                    trip.update(distance_link=None, relative_position=0)
                trip.update(last_traffic_event=kind, last_traffic_time_s=time, last_link=row["link"])
            if kind == "stuckAndAbort":
                counts["all_stuck_events"] += 1
                if row.get("legMode") == "car":
                    counts["car_stuck_events"] += 1
                    stuck.append(dict(row))
                    if person not in transit_drivers:
                        road["car_stuck_events"] += 1
            if person is not None and kind in ("departure", "arrival", "stuckAndAbort"):
                last_person_event[person] = dict(row)
            element.clear()
            root.clear()
    car_stuck_persons = {row["person"] for row in stuck}
    residuals = []
    for vehicle, row in sorted(active.items()):
        row = dict(row)
        row["person_has_car_stuck_event"] = row["person"] in car_stuck_persons
        row["last_person_event"] = last_person_event.get(row["person"])
        residuals.append(row)
    counts["active_car_episodes_at_end"] = len(active)
    road["active_car_episodes_at_end"] = sum(not row["is_transit_vehicle"] for row in active.values())
    road["mean_ended_car_time_s"] = road["ended_car_time_s"] / road["ended_car_episodes"]
    return {"counts": dict(counts), "last_event_time_s": last_time,
            "count_scope": "Unfiltered networkMode car, including transit services",
            "road_car_activity": dict(road),
            "unclosed_car_episodes": residuals, "car_stuck_events": stuck,
            "overwritten_unclosed_episodes": overwritten}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", type=Path, required=True)
    parser.add_argument("--activity-csv", type=Path, required=True)
    parser.add_argument("--transit-vehicles", type=Path, required=True)
    parser.add_argument("--network", type=Path, required=True)
    parser.add_argument("--iteration", type=int, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    with gzip.open(args.transit_vehicles, "rb") as handle:
        transit = {v.get("id") for v in ET.parse(handle).getroot()
                   if v.tag.rsplit("}", 1)[-1] == "vehicle"}
    with gzip.open(args.network, "rb") as handle:
        lengths = {v.get("id"): float(v.get("length")) for v in ET.parse(handle).getroot().find("links")}
    result = audit(args.events, transit, lengths)
    with args.activity_csv.open(newline="") as handle:
        expected = next(row for row in csv.DictReader(handle) if int(row["iteration"]) == args.iteration)
    result["matches_iteration_activity_counts"] = all(
        result["counts"].get(key, 0) == int(expected[key]) for key in (
            "started_car_episodes", "ended_car_episodes", "active_car_episodes_at_end",
            "car_stuck_events", "all_stuck_events"))
    result["sources"] = {"events": str(args.events), "activity_csv": str(args.activity_csv),
                         "transit_vehicles": str(args.transit_vehicles), "network": str(args.network),
                         "iteration": args.iteration}
    result["interpretation"] = ("Road-car activity excludes IDs in the transit vehicle definitions, even if "
                                "their event networkMode is car. Unclosed vehicle traffic episodes are separate from person stuck events. "
                                "A traffic exit is not proof of successful arrival. No distance or emissions "
                                "are imputed to unfinished movement by this event audit.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "terminal_car_activity_audit.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
