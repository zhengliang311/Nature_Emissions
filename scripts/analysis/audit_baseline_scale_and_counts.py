"""Compare baseline sampled car exits with available counts; inspect terminal adaptation."""

import argparse
import csv
import gzip
import json
import statistics
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from run_emissions_interface_study import write_csv


def parameters(config, name):
    module = next(m for m in config.findall("module") if m.get("name") == name)
    return {p.get("name"): p.get("value") for p in module.findall("param")}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline-dir", type=Path, required=True)
    parser.add_argument("--counts-file", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--sample-rate", type=float, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with gzip.open(args.counts_file, "rb") as handle:
        counts = ET.parse(handle).getroot()
    observations = []
    for station in counts.findall("{*}location"):
        for measurement in station.findall("{*}measurements"):
            if measurement.get("networkMode") == "car" and measurement.get("type") == "volumes":
                if float(measurement.get("interval")) != 3600:
                    raise ValueError("Expected the existing hourly observations")
                observations.extend({"link_id": station.get("refId"), "station_name": station.get("name"),
                                     "hour": int(float(v.get("t"))/3600), "observed_veh_per_hour": float(v.get("val"))}
                                    for v in measurement.findall("{*}value"))
    links = {r["link_id"] for r in observations}
    network_links = set()
    with gzip.open(args.baseline_dir / "berlin-v6.4.output_network.xml.gz", "rb") as handle:
        for _, elem in ET.iterparse(handle, events=("end",)):
            if elem.tag == "link" and elem.get("id") in links:
                network_links.add(elem.get("id"))
            elem.clear()
    simulated, modes = Counter(), {}
    with gzip.open(args.baseline_dir / "berlin-v6.4.output_events.xml.gz", "rb") as handle:
        events = ET.iterparse(handle, events=("start", "end"))
        _, root = next(events)
        for event, elem in events:
            if event == "end" and elem.tag == "event":
                kind, vehicle = elem.get("type"), elem.get("vehicle")
                if kind == "vehicle enters traffic":
                    modes[vehicle] = elem.get("networkMode")
                elif kind == "vehicle leaves traffic":
                    modes.pop(vehicle, None)
                elif kind == "left link" and modes.get(vehicle) == "car" and elem.get("link") in links:
                    simulated[(elem.get("link"), int(float(elem.get("time"))/3600))] += 1
                elem.clear()
                root.clear()
    rows = []
    for observed in observations:
        count = simulated[(observed["link_id"], observed["hour"])]
        full_estimate = count/args.sample_rate
        rows.append({**observed, "simulated_sample_exits": count, "sample_rate": args.sample_rate,
                     "link_in_network": observed["link_id"] in network_links,
                     "expanded_veh_per_hour": full_estimate,
                     "difference_veh_per_hour": full_estimate-observed["observed_veh_per_hour"]})
    write_csv(args.output_dir / "baseline_hourly_counts_diagnostic.csv", rows)
    config = ET.parse(args.baseline_dir / "berlin-v6.4.output_config_reduced.xml").getroot()
    controller, qsim, replanning = (parameters(config, name) for name in ("controller", "qsim", "replanning"))
    last = int(controller["lastIteration"])
    first_terminal = int(last*float(replanning["fractionOfIterationsToDisableInnovation"]))+1
    terminal = []
    with (args.baseline_dir / "berlin-v6.4.modestats.csv").open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle, delimiter=";"):
            if int(row["iteration"]) >= first_terminal:
                terminal.append(float(row["car"]))
    record = {"count_year": counts.get("year"), "count_description": counts.get("description"),
              "station_links": len(links), "hourly_cells": len(rows),
              "matched_station_links": len(network_links), "unmapped_station_links": sorted(links-network_links),
              "sample_rate": args.sample_rate,
              "flow_capacity_factor": qsim["flowCapacityFactor"],
              "storage_capacity_factor": qsim["storageCapacityFactor"],
              "last_iteration": last, "first_noninnovative_iteration": first_terminal,
              "available_terminal_car_share_rows": len(terminal),
              "terminal_car_share_range": max(terminal)-min(terminal) if terminal else None,
              "mean_absolute_hourly_difference": statistics.mean(abs(r["difference_veh_per_hour"]) for r in rows
                                                                      if r["link_in_network"]),
              "limitations": "Existing count stations may have been used to calibrate Open Berlin; this is an in-sample "
                             "diagnostic until their use is established. Expanded 1% counts have sampling variation. "
                             "Two terminal observations do not establish convergence; terminal car share is not car VKT."}
    (args.output_dir / "baseline_diagnostic_summary.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()
