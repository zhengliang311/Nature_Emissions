"""Summarize adjacent non-innovative baseline windows without declaring calibration."""

import argparse
import csv
import json
import statistics
import xml.etree.ElementTree as ET
from pathlib import Path


def read_rows(path, delimiter):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))


def parameters(config, name):
    module = config.find(f"module[@name='{name}']")
    return {p.get("name"): p.get("value") for p in module.findall("param")}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--simulation-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--window", type=int, default=10)
    parser.add_argument("--run-id", default="berlin-v6.4")
    parser.add_argument("--activity-scope", choices=("network_mode_car", "road_car"), default="network_mode_car")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    d = args.simulation_dir
    config = ET.parse(d / f"{args.run_id}.output_config_reduced.xml").getroot()
    controller = parameters(config, "controller")
    last = int(controller["lastIteration"])
    fraction = float(parameters(config, "replanning")["fractionOfIterationsToDisableInnovation"])
    first_terminal = int(last*fraction)+1
    activity = {int(r["iteration"]): r for r in read_rows(d / "executed_car_activity.csv", ",")}
    modes = {int(r["iteration"]): r for r in read_rows(d / f"{args.run_id}.modestats.csv", ";")}
    scores = {int(r["iteration"]): r for r in read_rows(d / f"{args.run_id}.scorestats.csv", ";")}
    score_key = next(k for k in scores[last] if "executed" in k.lower())
    indices = list(range(last-2*args.window+1, last+1))
    if indices[0] < first_terminal or any(i not in activity or i not in modes or i not in scores for i in indices):
        raise ValueError("The requested adjacent terminal windows are not available")
    merged = []
    for i in indices:
        a = activity[i]
        merged.append({"iteration": i, "car_mode_share": float(modes[i]["car"]),
                       "executed_score": float(scores[i][score_key]),
                       **{key: float(a[key]) for key in ("executed_car_km", "mean_ended_car_time_s",
                                                        "started_car_episodes", "ended_car_episodes",
                                                        "active_car_episodes_at_end", "car_stuck_events", "all_stuck_events")}})
    rows = []
    for key in merged[0]:
        if key == "iteration":
            continue
        first = [r[key] for r in merged[:args.window]]
        second = [r[key] for r in merged[args.window:]]
        mean1, mean2 = statistics.mean(first), statistics.mean(second)
        values = first+second
        xmean, ymean = statistics.mean(indices), statistics.mean(values)
        slope = sum((i-xmean)*(v-ymean) for i, v in zip(indices, values))/sum((i-xmean)**2 for i in indices)
        metric = key
        if args.activity_scope == "network_mode_car" and key not in ("car_mode_share", "executed_score", "all_stuck_events"):
            metric = key.replace("car", "network_mode_car")
        rows.append({"metric": metric, "first_window_mean": mean1, "second_window_mean": mean2,
                     "window_mean_difference": mean2-mean1,
                     "relative_mean_difference": (mean2-mean1)/abs(ymean) if ymean else None,
                     "terminal_sample_sd": statistics.stdev(values), "linear_slope_per_iteration": slope})
    with (args.output_dir / "terminal_window_diagnostics.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    record = {"last_iteration": last, "first_terminal_iteration": first_terminal,
              "first_window": indices[:args.window], "second_window": indices[args.window:],
              "sample_rate": 0.01,
              "activity_scope": args.activity_scope,
              "interpretation": "Descriptive temporal diagnostics, not independent-seed uncertainty or observed-traffic calibration.",
              "activity_definition": "Distance uses traffic entry/exit positions and link transitions. "
                                     "The original network_mode_car listener includes transit services whose events use car. "
                                     "Only the corrected road_car listener excludes transit vehicle IDs. "
                                     "Traffic exits are not automatically successful person arrivals; stuck events and active episodes are separate.",
              "remaining_validation": "Compare drift to replicate baseline variability, inspect corridor times, and calibrate counts "
                                      "and sampling-scale sensitivity before city-effect experiments."}
    (args.output_dir / "convergence_diagnostic.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps({"record": record, "metrics": rows}), flush=True)


if __name__ == "__main__":
    main()
