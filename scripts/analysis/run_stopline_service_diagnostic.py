"""Passively record service and queue context on an existing fixed human slice."""

import argparse
import csv
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import traci


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--study-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    if args.output_dir.exists():
        raise ValueError("Preserve an existing measurement run instead of overwriting it")
    args.output_dir.mkdir(parents=True)
    run = next(row for row in json.loads((args.study_dir / "run_manifest.json").read_text())
               if row["seed"] == 1001 and row["strategy"] == "human_baseline")
    command = list(run["command"])
    source_config = Path(command[command.index("-c") + 1])
    config = ET.parse(source_config)
    net = Path(config.getroot().find("input/net-file").get("value"))
    subprocess.run([sys.executable, str(Path(__file__).with_name("prepare_stopline_outputs.py")),
                    "--net-file", str(net), "--output-dir", str(args.output_dir),
                    "--tls", "gneJ7", "--approach", "328426208#0", "--outgoing", "23851917#0"], check=True)
    definition = json.loads((args.output_dir / "measurement_definition.json").read_text())
    additional = ET.parse(args.output_dir / "stopline_outputs.add.xml")
    for filename in config.getroot().find("input/additional-files").get("value").split(","):
        for element in ET.parse(filename).getroot():
            if element.tag not in ("edgeData", "laneData"):
                raise ValueError("Review a non-observational additional definition before extending this probe")
            element.set("file", str(args.output_dir / Path(element.get("file")).name))
            additional.getroot().append(element)
    additional.write(args.output_dir / "stopline_outputs.add.xml", encoding="utf-8", xml_declaration=True)
    config.getroot().find("input/additional-files").set("value", str(args.output_dir / "stopline_outputs.add.xml"))
    for element in config.getroot().find("output"):
        element.set("value", str(args.output_dir / Path(element.get("value")).name))
    config.write(args.output_dir / "measurement.sumocfg", encoding="utf-8", xml_declaration=True)
    command[command.index("-c") + 1] = str(args.output_dir / "measurement.sumocfg")
    for flag in ("--fcd-output", "--emission-output"):
        command[command.index(flag) + 1] = str(args.output_dir / Path(command[command.index(flag) + 1]).name)
    (args.output_dir / "command.json").write_text(json.dumps(command, indent=2), encoding="utf-8")
    end = float(config.getroot().find("time/end").get("value"))
    fields = ["movement_step_time", "approach_lane", "to_lane", "tls_link_index",
              "queued_before_step", "vehicles_before_step", "downstream_halted_before_step",
              "downstream_nearest_rear_m", "state_after_step"]
    with (args.output_dir / "simulation.log").open("w", encoding="utf-8") as log:
        traci.start(command, stdout=log)
        connection = traci.getConnection("default")
        with (args.output_dir / "service_context.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            while connection.simulation.getTime() < end:
                step_time = connection.simulation.getTime()
                rows = []
                for detector in definition["detectors"]:
                    lane, downstream = detector["approach_lane"], detector["to_lane"]
                    vehicles = connection.lane.getLastStepVehicleIDs(downstream)
                    rear = min((connection.vehicle.getLanePosition(v) - connection.vehicle.getLength(v)
                                for v in vehicles), default=None)
                    rows.append({"approach_lane": lane, "to_lane": downstream,
                                 "tls_link_index": detector["tls_link_index"],
                                 "queued_before_step": connection.lane.getLastStepHaltingNumber(lane),
                                 "vehicles_before_step": connection.lane.getLastStepVehicleNumber(lane),
                                 "downstream_halted_before_step": connection.lane.getLastStepHaltingNumber(downstream),
                                 "downstream_nearest_rear_m": rear})
                connection.simulationStep()
                state = connection.trafficlight.getRedYellowGreenState(definition["tls_id"])
                for row in rows:
                    row["movement_step_time"] = step_time
                    row["state_after_step"] = state[row["tls_link_index"]]
                writer.writerows(rows)
        connection.close()
    original = Path(run["run_dir"]) / "outputs/human_baseline/tripinfo.xml"
    previous = {row.get("id"): row for row in ET.parse(original).getroot().findall("tripinfo")}
    observed = {row.get("id"): row for row in ET.parse(args.output_dir / "tripinfo.xml").getroot().findall("tripinfo")}
    same = previous.keys() == observed.keys() and all(
        previous[k].get(field) == observed[k].get(field) for k in previous
        for field in ("depart", "arrival", "duration", "routeLength", "waitingTime", "timeLoss"))
    same_co2 = same and all(previous[k].find("emissions").get("CO2_abs")
                           == observed[k].find("emissions").get("CO2_abs") for k in previous)
    entries = sum(element.get("state") == "enter" for detector in definition["detectors"]
                  for element in ET.parse(args.output_dir / (detector["detector_id"] + ".xml")).getroot())
    final = ET.parse(args.output_dir / "summary.xml").getroot().findall("step")[-1]
    record = {"source": str(original), "expected_vehicles": run["expected_vehicle_count"],
              "observed_vehicles": len(observed), "traffic_unchanged": same,
              "cumulative_CO2_unchanged": same_co2, "movement_front_entries": entries,
              "final_summary": final.attrib,
              "purpose": "Service-measurement development using unchanged fixed routes and incomplete background.",
              "limits": "Headways require continuous queued demand and receiving-space assessment. "
                        "This run does not establish calibrated real-junction capacity or city effects."}
    (args.output_dir / "service_measurement_validation.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record), flush=True)
    if not (same and same_co2):
        raise ValueError("Passive measurements changed the reference traffic or accumulated emissions")


if __name__ == "__main__":
    main()
