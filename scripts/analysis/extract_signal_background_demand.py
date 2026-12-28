"""Retain all local vehicle episodes intersecting a signal evaluation period."""

import argparse
import csv
import gzip
import json
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path


def extract(events, local_links, transit_ids, begin, end, drain_end):
    states, active, indices, completed = {}, {}, Counter(), []
    last_time, reached_drain = None, False

    def open_local(vehicle, attrs, time):
        if attrs.get("link") not in local_links or time >= end or vehicle in active:
            return
        state = states[vehicle]
        indices[vehicle] += 1
        active[vehicle] = {
            "vehicle_id": vehicle, "person_id": state["person"], "network_mode": state["mode"],
            "service_category": "public_transit" if vehicle in transit_ids else "road_" + state["mode"],
            "local_episode_index": indices[vehicle], "entry_time_s": time,
            "entry_reason": attrs["type"], "entry_relative_position": attrs.get("relativePosition", "0"),
            "links": [], "traversals": [], "stuck_observed": False,
        }

    def finish_link(vehicle, attrs, time):
        state = states.get(vehicle)
        episode = active.get(vehicle)
        if not state or not episode or state.get("link") is None:
            return
        if state["link"] != attrs.get("link"):
            raise ValueError("Link exit differs from the active link: " + vehicle)
        episode["traversals"].append({
            "link": state["link"], "enter_time_s": state["link_enter"], "leave_time_s": time,
            "entry_relative_position": state["link_position"],
            "exit_relative_position": attrs.get("relativePosition", "1"),
        })
        state["link"] = None

    def close_local(vehicle, reason, time, position=""):
        episode = active.pop(vehicle, None)
        if episode is not None and time > begin:
            episode.update(exit_time_s=time, exit_reason=reason, exit_relative_position=position,
                           present_at_evaluation_start=episode["entry_time_s"] < begin,
                           time_censored=reason in ("drain_end", "event_stream_end"))
            completed.append(episode)

    for attrs in events:
        time = float(attrs["time"])
        if time > drain_end:
            reached_drain = True
            break
        last_time = time
        kind, vehicle, link = attrs.get("type"), attrs.get("vehicle"), attrs.get("link")
        if kind == "vehicle enters traffic":
            if vehicle in active:
                raise ValueError("Vehicle reused before its prior local episode closed: " + vehicle)
            states[vehicle] = {"mode": attrs.get("networkMode", "unknown"),
                               "person": attrs.get("person", ""), "link": None}
        if kind in ("vehicle enters traffic", "entered link") and vehicle in states:
            if link not in local_links:
                close_local(vehicle, "spatial_exit", time)
            else:
                open_local(vehicle, attrs, time)
                if vehicle in active:
                    active[vehicle]["links"].append(link)
            states[vehicle].update(link=link, link_enter=time,
                                   link_position=attrs.get("relativePosition", "0"))
        elif kind in ("left link", "vehicle leaves traffic"):
            finish_link(vehicle, attrs, time)
            if kind == "vehicle leaves traffic":
                close_local(vehicle, "traffic_exit", time, attrs.get("relativePosition", ""))
                states.pop(vehicle, None)
        elif kind == "stuckAndAbort":
            for identity, episode in active.items():
                if attrs.get("person") == episode["person_id"]:
                    episode["stuck_observed"] = True
    observed_end = drain_end if reached_drain else (min(drain_end, last_time) if last_time is not None else begin)
    for vehicle in list(active):
        close_local(vehicle, "drain_end" if observed_end == drain_end else "event_stream_end", observed_end)
    return completed


def event_stream(path):
    with gzip.open(path, "rb") as handle:
        parser = ET.iterparse(handle, events=("start", "end"))
        _, root = next(parser)
        for event, element in parser:
            if event == "end" and element.tag == "event":
                yield element.attrib
                element.clear()
                root.clear()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", type=Path, required=True)
    parser.add_argument("--transit-vehicles", type=Path, required=True)
    parser.add_argument("--local-link-table", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--begin", type=float, default=54000)
    parser.add_argument("--end", type=float, default=57600)
    parser.add_argument("--drain-end", type=float, default=61200)
    args = parser.parse_args()
    with args.local_link_table.open(newline="") as handle:
        local_links = {row["matsim_link_id"] for row in csv.DictReader(handle)}
    with gzip.open(args.transit_vehicles, "rb") as handle:
        transit_ids = {element.get("id") for _, element in ET.iterparse(handle) if element.tag == "vehicle"}
    episodes = extract(event_stream(args.events), local_links, transit_ids, args.begin, args.end, args.drain_end)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "local_vehicle_episodes.json").write_text(json.dumps(episodes, indent=2), encoding="utf-8")
    keys = ["vehicle_id", "person_id", "network_mode", "service_category", "local_episode_index",
            "entry_time_s", "entry_reason", "entry_relative_position", "exit_time_s", "exit_reason",
            "exit_relative_position", "present_at_evaluation_start", "time_censored", "stuck_observed", "links"]
    with (args.output_dir / "local_vehicle_episodes.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys)
        writer.writeheader()
        writer.writerows({**{key: episode[key] for key in keys}, "links": " ".join(episode["links"])}
                         for episode in episodes)
    categories = {}
    for category in sorted({episode["service_category"] for episode in episodes}):
        rows = [episode for episode in episodes if episode["service_category"] == category]
        categories[category] = {"episodes": len(rows), "vehicle_ids": len({r["vehicle_id"] for r in rows}),
                                "present_at_start": sum(r["present_at_evaluation_start"] for r in rows),
                                "time_censored": sum(r["time_censored"] for r in rows),
                                "local_traffic_starts": sum(r["entry_reason"] == "vehicle enters traffic" for r in rows),
                                "local_traffic_ends": sum(r["exit_reason"] == "traffic_exit" for r in rows)}
    summary = {"events": str(args.events), "transit_vehicles": str(args.transit_vehicles),
               "local_link_table": str(args.local_link_table), "begin_s": args.begin, "end_s": args.end,
               "drain_end_s": args.drain_end, "episode_count": len(episodes), "categories": categories,
               "exit_reasons": dict(Counter(r["exit_reason"] for r in episodes)),
               "purpose": "Historical all-direction demand preparation, not calibrated SUMO arrivals or emissions.",
               "limits": "Search links are not an emissions boundary. Earlier link entry is not a position at the evaluation start. "
                         "Road modes are not emission classes. Fleet expansion, geometry mapping, boundary speed and upstream "
                         "initialization remain required; no unobserved vehicles or emission factors are imputed."}
    (args.output_dir / "demand_extraction_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
