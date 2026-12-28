"""Compare completed through-trip duration on the aligned corridor boundary."""

import argparse
import csv
import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from run_emissions_interface_study import write_csv


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demand-dir", type=Path, required=True)
    parser.add_argument("--net-file", type=Path, required=True)
    parser.add_argument("--sumo-binary", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    demand = json.loads((args.demand_dir / "common_demand_definition.json").read_text())
    if demand["full_through_count"] == 0:
        raise ValueError("No complete through trips for this comparison")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.demand_dir / "through_trip_mapping.csv").open(newline="", encoding="utf-8") as handle:
        mapping = {r["sumo_vehicle_id"]: r for r in csv.DictReader(handle)}
    command = [args.sumo_binary, "--net-file", str(args.net_file), "--route-files",
               str(args.demand_dir / "common_boundary_human.rou.xml"),
               "--begin", str(demand["begin_s"]), "--end", str(demand["drain_end_s"]),
               "--step-length", "1", "--seed", "1001", "--precision", "6",
               "--emission-output.precision", "6", "--device.emissions.probability", "1",
               "--tripinfo-output", str(args.output_dir / "tripinfo.xml"),
               "--summary-output", str(args.output_dir / "summary.xml"),
               "--tripinfo-output.write-unfinished", "true", "--no-step-log", "true"]
    with (args.output_dir / "simulation.log").open("w", encoding="utf-8") as handle:
        result = subprocess.run(command, stdout=handle, stderr=subprocess.STDOUT, check=False)
    (args.output_dir / "command.json").write_text(json.dumps(command, indent=2), encoding="utf-8")
    if result.returncode:
        raise RuntimeError("SUMO failed; inspect the diagnostic simulation log")
    rows = []
    for trip in ET.parse(args.output_dir / "tripinfo.xml").getroot().findall("tripinfo"):
        source = mapping[trip.get("id")]
        rows.append({**source, "sumo_duration_s": float(trip.get("duration")),
                     "duration_difference_s": float(trip.get("duration"))-float(source["matsim_duration_s"]),
                     "sumo_route_length_m": float(trip.get("routeLength")),
                     "sumo_CO2_kg": float(trip.find("emissions").get("CO2_abs"))/1e6,
                     "sumo_arrived": float(trip.get("arrival")) >= 0,
                     "sumo_depart_delay_s": float(trip.get("departDelay"))})
    write_csv(args.output_dir / "human_model_duration_comparison.csv", rows)
    final = ET.parse(args.output_dir / "summary.xml").getroot().findall("step")[-1].attrib
    print(json.dumps({"matched_trips": len(rows), "final": final,
                      "limits": demand["limitations"], "comparisons": rows}), flush=True)


if __name__ == "__main__":
    main()
