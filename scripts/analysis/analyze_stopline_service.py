"""Identify queued-discharge headway candidates without equating outflow to capacity."""

import argparse
import bisect
import csv
import json
import statistics
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path


def classify_headway(previous, current, times, states, context, index, initial_queue_passes_before_current,
                     startup_vehicles, receiving_gap):
    left = bisect.bisect_left(times, previous)
    right = bisect.bisect_left(times, current)
    interval = times[left:right+1]
    green = all(states[t][index] == "G" for t in interval)
    queued = all(context[(t, index)]["queued_before_step"] >= 1 for t in interval)
    receiving = all(context[(t, index)]["downstream_nearest_stopped_rear_m"] is None
                    or context[(t, index)]["downstream_nearest_stopped_rear_m"] >= receiving_gap for t in interval)
    return {"front_headway_s": current - previous, "continuous_protected_green": green,
            "after_startup": initial_queue_passes_before_current >= startup_vehicles,
            "queued_through_interval": queued, "receiving_space_proxy_clear": receiving,
            "queued_discharge_candidate": green and initial_queue_passes_before_current >= startup_vehicles and queued and receiving}


def initial_queue_cohorts(path, green_onsets):
    requests = defaultdict(list)
    cohorts = {}
    for (index, episode), (onset, lane) in green_onsets.items():
        requests[onset-1].append((index, episode, lane))
        cohorts[(index, episode)] = set()
    events = ET.iterparse(path, events=("start", "end"))
    _, root = next(events)
    for event, element in events:
        if event == "end" and element.tag == "timestep":
            time = float(element.get("time"))
            for index, episode, lane in requests.get(time, []):
                lanes = [lane] if isinstance(lane, str) else lane
                cohorts[(index, episode)] = {vehicle.get("id") for vehicle in element
                    if vehicle.get("lane") in lanes and float(vehicle.get("speed")) < 0.1}
            element.clear()
            root.clear()
    return cohorts


def receiving_stopped_rears(path, detectors, vehicle_length):
    lane_indices = {d["to_lane"]: d["tls_link_index"] for d in detectors}
    observations = {}
    events = ET.iterparse(path, events=("start", "end"))
    _, root = next(events)
    for event, element in events:
        if event == "end" and element.tag == "timestep":
            row = {index: None for index in lane_indices.values()}
            for vehicle in element:
                lane = vehicle.get("lane")
                if lane in lane_indices and float(vehicle.get("speed")) < 0.1:
                    index = lane_indices[lane]
                    rear = float(vehicle.get("pos")) - vehicle_length
                    row[index] = rear if row[index] is None else min(row[index], rear)
            # FCD records the completed movement step; the next TraCI context precedes the following step.
            observations[float(element.get("time")) + 1] = row
            element.clear()
            root.clear()
    return observations


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--measurement-dir", type=Path, required=True)
    parser.add_argument("--startup-vehicles", type=int, default=4)
    parser.add_argument("--receiving-gap-m", type=float, required=True)
    parser.add_argument("--vehicle-length-m", type=float, required=True)
    args = parser.parse_args()
    folder = args.measurement_dir
    validation = json.loads((folder / "service_measurement_validation.json").read_text())
    if validation.get("purpose") in ("controlled_human_loading", "controlled_queued_service"):
        if not validation["measurement_conditions_hold"]:
            raise ValueError("Controlled loading or signal replay failed its measurement conditions")
    elif not (validation["traffic_unchanged"] and validation["cumulative_CO2_unchanged"]):
        raise ValueError("The passive service probe does not reproduce its source traffic")
    definition = json.loads((folder / "measurement_definition.json").read_text())
    signals = ET.parse(folder / "actual_tls_states.xml").getroot().findall("tlsState")
    states = {float(row.get("time")): row.get("state") for row in signals}
    times = sorted(states)
    if any(b-a != 1 for a, b in zip(times, times[1:])):
        raise ValueError("This measurement estimator requires the recorded 1 s movement steps")
    context = {}
    stopped_rears = receiving_stopped_rears(folder / "fcd.xml", definition["detectors"], args.vehicle_length_m)
    with (folder / "service_context.csv").open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            time, index = float(row["movement_step_time"]), int(row["tls_link_index"])
            if row["state_after_step"] != states[time][index]:
                raise ValueError("TraCI context and saved TLS movement-step labels disagree")
            context[(time, index)] = {
                "queued_before_step": int(row["queued_before_step"]),
                "downstream_nearest_rear_m": float(row["downstream_nearest_rear_m"])
                    if row["downstream_nearest_rear_m"] else None,
                "downstream_nearest_stopped_rear_m": stopped_rears[time][index] if time != times[0] else None,
            }
    green_onsets = {}
    episode_maps = {}
    for detector in definition["detectors"]:
        index = detector["tls_link_index"]
        episodes = {}
        episode = 0
        preceding_green = False
        for time in times:
            green = states[time][index] == "G"
            if green and not preceding_green:
                episode += 1
                green_onsets[(index, episode)] = (time, detector.get("queue_observation_lanes", detector["approach_lane"]))
            episodes[time] = episode if green else None
            preceding_green = green
        episode_maps[index] = episodes
    cohorts = initial_queue_cohorts(folder / "fcd.xml", green_onsets)
    headways, lane_summary, episode_rows = [], [], []
    for detector in definition["detectors"]:
        index = detector["tls_link_index"]
        episodes = episode_maps[index]
        entries = sorted((float(row.get("time")), row.get("vehID"))
                         for row in ET.parse(folder / (detector["detector_id"] + ".xml")).getroot()
                         if row.get("state") == "enter")
        ordinals = Counter()
        initial_queue_passes = Counter()
        last = {}
        lane_rows = []
        for time, vehicle in entries:
            step = times[bisect.bisect_left(times, time)]
            group = episodes[step]
            if group is None:
                continue
            ordinals[group] += 1
            queued_passes_before_current = initial_queue_passes[group]
            if group in last:
                previous_time, previous_vehicle = last[group]
                change = classify_headway(previous_time, time, times, states, context, index,
                                          queued_passes_before_current, args.startup_vehicles, args.receiving_gap_m)
                initial_cohort = vehicle in cohorts[(index, group)] and previous_vehicle in cohorts[(index, group)]
                change["both_in_initial_stopped_queue"] = initial_cohort
                change["initial_queue_cohort_candidate"] = (initial_cohort and change["continuous_protected_green"]
                    and change["after_startup"] and change["receiving_space_proxy_clear"])
                lane_rows.append({"detector_id": detector["detector_id"], "approach_lane": detector["approach_lane"],
                                  "green_episode": group, "passage_ordinal": ordinals[group],
                                  "initial_stopped_queue_size": len(cohorts[(index, group)]),
                                  "initial_queue_passes_before_current": queued_passes_before_current,
                                  "vehicle_id": vehicle, "previous_vehicle_id": previous_vehicle,
                                  "crossing_time_s": time, "previous_crossing_time_s": previous_time, **change})
            if vehicle in cohorts[(index, group)]:
                initial_queue_passes[group] += 1
            last[group] = (time, vehicle)
        headways.extend(lane_rows)
        green_durations = Counter(group for group in episodes.values() if group is not None)
        for (idx, group), (onset, _) in green_onsets.items():
            if idx == index:
                episode_rows.append({"approach_lane": detector["approach_lane"], "green_episode": group,
                                     "green_first_movement_step_label": onset,
                                     "protected_green_duration_s": green_durations[group],
                                     "initial_stopped_queue_size": len(cohorts[(index, group)]),
                                     "front_entries_in_protected_green": ordinals[group]})
        candidates = [row for row in lane_rows if row["queued_discharge_candidate"]]
        cohort_candidates = [row for row in lane_rows if row["initial_queue_cohort_candidate"]]
        queue_sizes = [len(cohort) for (idx, _), cohort in cohorts.items() if idx == index]
        lane_summary.append({"approach_lane": detector["approach_lane"], "front_entries": len(entries),
                             "protected_green_episodes": len(queue_sizes), "same_green_headways": len(lane_rows),
                             "queued_discharge_candidates": len(candidates),
                             "candidate_episodes": len({row["green_episode"] for row in candidates}),
                             "mean_candidate_headway_s": statistics.mean(row["front_headway_s"] for row in candidates)
                                if candidates else None,
                             "max_initial_stopped_queue": max(queue_sizes),
                             "green_onsets_with_queue_beyond_startup": sum(size > args.startup_vehicles for size in queue_sizes),
                             "initial_queue_cohort_candidates": len(cohort_candidates),
                             "initial_cohort_episodes": len({row["green_episode"] for row in cohort_candidates}),
                             "mean_initial_cohort_headway_s": statistics.mean(row["front_headway_s"] for row in cohort_candidates)
                                if cohort_candidates else None})
    record = {"measurement_dir": str(folder), "startup_vehicles_excluded": args.startup_vehicles,
              "startup_reference": "Initially stopped vehicles already passed in this movement's green episode; "
                                   "moving arrivals at green onset are not counted as stopped-queue startup vehicles.",
              "receiving_gap_m": args.receiving_gap_m, "movement_step_context_matches_TLS": True,
              "receiving_vehicle_length_m": args.vehicle_length_m,
              "receiving_proxy": "No stopped receiving vehicle (speed < 0.1 m/s) has its rear within the entry buffer. "
                                  "Normal moving-platoon occupancy is not treated as downstream blockage.",
              "lanes": lane_summary, "saturated_city_capacity_identified": False,
              "interpretation": "Front-to-front spacing within an actual protected-green episode. "
                                "Both screens exclude startup passes and use a receiving-space proxy. The continuous-halt "
                                "screen requires a stopped vehicle throughout the interval. The initial-cohort screen "
                                "tracks vehicles already stopped at green onset; their subsequent movement is not queue disappearance.",
              "limits": definition.get("measurement_limits", "The 48.2 m approach can omit an upstream queue. Queue snapshots are lane-level, "
                        "not movement-specific. Background and sampling scale are incomplete. A candidate "
                        "headway does not establish calibrated capacity; unmet conditions are retained.")}
    (folder / "queued_service_summary.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    with (folder / "queued_service_episodes.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(episode_rows[0]))
        writer.writeheader()
        writer.writerows(episode_rows)
    if headways:
        with (folder / "queued_service_headways.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(headways[0]))
            writer.writeheader()
            writer.writerows(headways)
    print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()
