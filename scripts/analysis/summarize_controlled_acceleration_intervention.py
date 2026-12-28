"""Pair whole-route mass and matched green-episode service in the acceleration experiment."""

import argparse
import csv
import json
import statistics
from pathlib import Path

from run_emissions_interface_study import write_csv


def read_episodes(folder):
    with (folder / "late_service_episodes.csv").open(newline="") as handle:
        return {(row["approach_lane"], int(row["green_episode"])): row for row in csv.DictReader(handle)
                if row["complete_window"] == "True"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--study-dir", type=Path, required=True)
    args = parser.parse_args()
    root = args.study_dir
    protocol = json.loads((root / "controlled_acceleration_intervention_protocol.json").read_text())
    summaries, episodes = {}, {}
    for seed in protocol["seeds"]:
        for condition in protocol["conditions"]:
            name = "controlled_human_dense_service_seed" if condition == "human" else f"controlled_{condition}_service_seed"
            folder = root / (name + str(seed))
            validation = json.loads((folder / "service_measurement_validation.json").read_text())
            if not validation["measurement_conditions_hold"]:
                raise ValueError(f"Unmet measurement conditions: {folder}")
            summaries[(seed, condition)] = json.loads((folder / "late_service_summary.json").read_text())
            episodes[(seed, condition)] = read_episodes(folder)
    pairs, matched = [], []
    fields = ("full_window_mean_s", "early_window_mean_s", "late_window_mean_s",
              "front_entries_in_protected_green", "protected_green_duration_s")
    for seed in protocol["seeds"]:
        human = summaries[(seed, "human")]
        base = episodes[(seed, "human")]
        for condition in protocol["conditions"][1:]:
            treatment = summaries[(seed, condition)]
            other = episodes[(seed, condition)]
            joint = sorted(set(base) & set(other))
            records = []
            for key in joint:
                h, t = base[key], other[key]
                row = {"seed": seed, "condition": condition, "approach_lane": key[0], "green_episode": key[1]}
                for field in fields:
                    row["human_" + field], row["treatment_" + field] = float(h[field]), float(t[field])
                    row["delta_" + field] = float(t[field]) - float(h[field])
                if h["startup_prefix_observed"] == t["startup_prefix_observed"] == "True":
                    row["delta_startup_excess_s"] = (float(t["startup_excess_relative_to_late_s"])
                                                      - float(h["startup_excess_relative_to_late_s"]))
                    row["delta_elapsed_to_startup_reference_s"] = (float(t["elapsed_to_startup_reference_s"])
                                                                  - float(h["elapsed_to_startup_reference_s"]))
                    row["startup_reference_delta_headway_s"] = row["delta_full_window_mean_s"]
                else:
                    row["delta_startup_excess_s"] = None
                    row["delta_elapsed_to_startup_reference_s"] = None
                    row["startup_reference_delta_headway_s"] = None
                records.append(row)
            matched.extend(records)
            pair = {"seed": seed, "condition": condition,
                    "completed_trip_count": human["completed_trips"],
                    "human_CO2_kg": human["whole_route_CO2_kg"], "treatment_CO2_kg": treatment["whole_route_CO2_kg"],
                    "delta_CO2_kg": treatment["whole_route_CO2_kg"] - human["whole_route_CO2_kg"],
                    "delta_CO2_pct": (treatment["whole_route_CO2_kg"] / human["whole_route_CO2_kg"] - 1)*100,
                    "delta_mean_duration_s": treatment["mean_duration_s"] - human["mean_duration_s"],
                    "delta_mean_waiting_s": treatment["mean_waiting_s"] - human["mean_waiting_s"],
                    "delta_mean_insertion_delay_s": treatment["mean_insertion_delay_s"] - human["mean_insertion_delay_s"],
                    "delta_mean_requested_to_arrival_s": (treatment["mean_duration_s"] + treatment["mean_insertion_delay_s"]
                                                           - human["mean_duration_s"] - human["mean_insertion_delay_s"]),
                    "delta_pending_vehicle_h": human["completed_trips"] * (
                        treatment["mean_insertion_delay_s"] - human["mean_insertion_delay_s"]) / 3600,
                    "human_complete_windows": len(base), "treatment_complete_windows": len(other), "matched_windows": len(joint)}
            for field in fields:
                pair["matched_mean_delta_" + field] = statistics.mean(row["delta_" + field] for row in records) if records else None
            startup = [row["delta_startup_excess_s"] for row in records if row["delta_startup_excess_s"] is not None]
            pair["matched_mean_delta_startup_excess_s"] = statistics.mean(startup) if startup else None
            prefix = [row for row in records if row["delta_startup_excess_s"] is not None]
            pair["matched_startup_prefix_episodes"] = len(prefix)
            for field in ("delta_elapsed_to_startup_reference_s", "startup_reference_delta_headway_s"):
                pair["matched_mean_" + field] = statistics.mean(row[field] for row in prefix) if prefix else None
            pairs.append(pair)
    target = root / "controlled_acceleration_intervention_summary"
    target.mkdir(exist_ok=True)
    write_csv(target / "paired_seed_effects.csv", pairs)
    write_csv(target / "matched_green_episode_effects.csv", matched)
    record = {"protocol": str(root / "controlled_acceleration_intervention_protocol.json"),
              "interpretation": "Whole-route CO2 pairs include every completed simulated trip. Service contrasts use common "
                                "lane/green episodes with complete fixed windows; unmatched and insufficient queues remain in "
                                "each measurement's episode table. Origins with delayed insertion have no simulated engine emissions. "
                                "Results identify this acceleration intervention under the controlled signal, not a complete literature "
                                "algorithm, urban benefit, or independent-site generalization.", "paired_results": pairs}
    (target / "intervention_summary.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()
