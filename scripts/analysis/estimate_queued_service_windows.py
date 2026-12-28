"""Estimate a common late-discharge window and retain incomplete queue episodes."""

import argparse
import csv
import json
import statistics
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

from run_emissions_interface_study import write_csv


def episode_windows(rows, episode_inventory, first, split, last):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["approach_lane"], int(row["green_episode"]))].append(row)
    results = []
    for inventory in episode_inventory:
        lane, episode = inventory["approach_lane"], int(inventory["green_episode"])
        values = groups[(lane, episode)]
        eligible = [row for row in values if all(row[key] == "True" for key in (
            "both_in_initial_stopped_queue", "continuous_protected_green", "receiving_space_proxy_clear"))]
        window = {int(row["initial_queue_passes_before_current"]) + 1: float(row["front_headway_s"])
                  for row in eligible if first <= int(row["initial_queue_passes_before_current"]) + 1 <= last}
        initial_size = int(inventory["initial_stopped_queue_size"])
        complete = initial_size >= last and set(window) == set(range(first, last + 1))
        record = {"approach_lane": lane, "green_episode": episode, "initial_stopped_queue_size": initial_size,
                  "protected_green_duration_s": float(inventory["protected_green_duration_s"]),
                  "front_entries_in_protected_green": int(inventory["front_entries_in_protected_green"]),
                  "initial_queue_covers_window": initial_size >= last,
                  "qualified_headways_in_window": len(window), "complete_window": complete,
                  "early_window_mean_s": None, "late_window_mean_s": None, "full_window_mean_s": None,
                  "late_minus_early_s": None, "startup_prefix_observed": False,
                  "elapsed_to_startup_reference_s": None, "startup_excess_relative_to_late_s": None}
        if complete:
            early = statistics.mean(window[i] for i in range(first, split + 1))
            late = statistics.mean(window[i] for i in range(split + 1, last + 1))
            record.update(early_window_mean_s=early, late_window_mean_s=late,
                          full_window_mean_s=statistics.mean(window.values()), late_minus_early_s=late-early)
            prefix = {int(row["initial_queue_passes_before_current"]) + 1: row for row in eligible
                      if 2 <= int(row["initial_queue_passes_before_current"]) + 1 < first}
            if set(prefix) == set(range(2, first)) and all(
                    int(row["passage_ordinal"]) == ordinal for ordinal, row in prefix.items()):
                # A saved TLS label t covers the detector's movement interval (t-1, t].
                green_start = float(inventory["green_first_movement_step_label"]) - 1
                elapsed = float(prefix[first-1]["crossing_time_s"]) - green_start
                record.update(startup_prefix_observed=True, elapsed_to_startup_reference_s=elapsed,
                              startup_excess_relative_to_late_s=elapsed - (first-1)*record["full_window_mean_s"])
        results.append(record)
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--measurement-dir", type=Path, required=True)
    parser.add_argument("--first-ordinal", type=int, default=13)
    parser.add_argument("--split-ordinal", type=int, default=20)
    parser.add_argument("--last-ordinal", type=int, default=28)
    args = parser.parse_args()
    folder = args.measurement_dir
    validation = json.loads((folder / "service_measurement_validation.json").read_text())
    if not validation["measurement_conditions_hold"]:
        raise ValueError("Incomplete demand or unsafe operation cannot support the paired service estimate")
    with (folder / "queued_service_headways.csv").open(newline="") as handle:
        headways = list(csv.DictReader(handle))
    with (folder / "queued_service_episodes.csv").open(newline="") as handle:
        rows = episode_windows(headways, list(csv.DictReader(handle)), args.first_ordinal, args.split_ordinal, args.last_ordinal)
    write_csv(folder / "late_service_episodes.csv", rows)
    lanes = []
    for lane in sorted({row["approach_lane"] for row in rows}):
        all_rows = [row for row in rows if row["approach_lane"] == lane]
        selected = [row for row in all_rows if row["complete_window"]]
        means = [row["full_window_mean_s"] for row in selected]
        early = [row["early_window_mean_s"] for row in selected]
        late = [row["late_window_mean_s"] for row in selected]
        startup = [row["startup_excess_relative_to_late_s"] for row in selected if row["startup_prefix_observed"]]
        lanes.append({"approach_lane": lane, "observed_green_episodes": len(all_rows),
                      "initial_queue_too_short": sum(not r["initial_queue_covers_window"] for r in all_rows),
                      "complete_window_episodes": len(selected),
                      "equal_episode_mean_headway_s": statistics.mean(means) if means else None,
                      "episode_mean_sd_s": statistics.stdev(means) if len(means) > 1 else None,
                      "early_window_mean_s": statistics.mean(early) if early else None,
                      "late_window_mean_s": statistics.mean(late) if late else None,
                      "late_minus_early_s": statistics.mean(late)-statistics.mean(early) if means else None,
                      "startup_prefix_episodes": len(startup),
                      "mean_startup_excess_relative_to_late_s": statistics.mean(startup) if startup else None,
                      "mean_protected_green_entries": statistics.mean(r["front_entries_in_protected_green"] for r in selected) if selected else None,
                      "mean_protected_green_duration_s": statistics.mean(r["protected_green_duration_s"] for r in selected) if selected else None})
    definition = json.loads((folder / "controlled_loading_definition.json").read_text())
    trips = ET.parse(folder / "tripinfo.xml").getroot().findall("tripinfo")
    result = {"measurement_dir": str(folder), "condition": definition.get("driving_condition", "human"),
              "first_ordinal": args.first_ordinal, "split_ordinal": args.split_ordinal, "last_ordinal": args.last_ordinal,
              "completed_trips": len(trips), "whole_route_CO2_kg": sum(float(t.find("emissions").get("CO2_abs")) for t in trips)/1e6,
              "mean_duration_s": statistics.mean(float(t.get("duration")) for t in trips),
              "mean_waiting_s": statistics.mean(float(t.get("waitingTime")) for t in trips),
              "mean_time_loss_s": statistics.mean(float(t.get("timeLoss")) for t in trips),
              "mean_insertion_delay_s": statistics.mean(float(t.get("departDelay")) for t in trips),
              "lanes": lanes,
              "interpretation": "Episode-weighted late service under the declared controlled signal, fixed lanes and open exit. "
                                f"Startup excess is time to initial passage {args.first_ordinal-1} minus "
                                f"{args.first_ordinal-1} late-window headways, "
                                "only when the complete initial prefix precedes all moving arrivals. Incomplete windows remain in the episode table. "
                                "These are not independent urban sites or calibrated city capacity; uninserted origin backlog emissions are not simulated."}
    (folder / "late_service_summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
