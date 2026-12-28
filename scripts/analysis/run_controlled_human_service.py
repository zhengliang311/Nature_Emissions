"""Measure queued human discharge with controlled loading and recorded TLS replay."""

import argparse
import copy
import csv
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import sumolib
import traci


def acceleration_command(condition, distance_m, protected_green):
    if condition == "human":
        return 1.5
    if condition == "acceleration_limited_discharge_protected" and distance_m is not None and distance_m <= 90 and protected_green:
        return 1.5
    return 1.3


def extend_protected_green(history, begin, end, indices, minimum_seconds, minimum_red_seconds=0):
    states = [history[t] for t in sorted(history) if t >= begin]
    required = int(end - begin)
    output, cursor = [], 0

    def service_state(state):
        if all(state[i] == "G" for i in indices):
            return "green"
        return "red" if all(state[i] == "r" for i in indices) else "transition"

    while cursor < len(states) and len(output) < required:
        phase = service_state(states[cursor])
        start = len(output)
        while (cursor < len(states) and len(output) < required
               and service_state(states[cursor]) == phase):
            output.append(states[cursor])
            cursor += 1
        minimum = minimum_seconds if phase == "green" else minimum_red_seconds if phase == "red" else 0
        hold = max(0, minimum - (len(output) - start))
        output.extend([output[-1]] * min(hold, required - len(output)))
    if len(output) != required:
        raise ValueError("Signal history does not cover the declared extended-service observation")
    return {begin + i: state for i, state in enumerate(output)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--study-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=1001)
    parser.add_argument("--per-lane-period-s", type=float, default=2)
    parser.add_argument("--loading-seconds", type=int, default=600)
    parser.add_argument("--drain-seconds", type=int, default=600)
    parser.add_argument("--minimum-green-seconds", type=int, default=0)
    parser.add_argument("--minimum-red-seconds", type=int, default=0)
    parser.add_argument("--depart-speed", choices=("0", "max"), default="0")
    parser.add_argument("--driving-condition", choices=("human", "acceleration_limited",
                        "acceleration_limited_discharge_protected"), default="human")
    args = parser.parse_args()
    if args.output_dir.exists():
        raise ValueError("Preserve an existing measurement instead of overwriting it")
    args.output_dir.mkdir(parents=True)
    baseline = next(row for row in json.loads((args.study_dir / "run_manifest.json").read_text())
                    if row["seed"] == 1001 and row["strategy"] == "human_baseline")
    source = ET.parse(baseline["command"][baseline["command"].index("-c") + 1]).getroot()
    net_path = Path(source.find("input/net-file").get("value"))
    net = sumolib.net.readNet(str(net_path), withInternal=True)
    source_routes = ET.parse(source.find("input/route-files").get("value")).getroot()
    vehicle_type = copy.deepcopy(source_routes.find("vType"))
    if vehicle_type is None:
        raise ValueError("The source human type is missing")
    source_human_type = dict(vehicle_type.attrib)
    if args.driving_condition != "human":
        vehicle_type.set("accel", "1.30")
    route = ["304627753", "328426208#0", "23851917#0"]
    for left, right in zip(route, route[1:]):
        links = net.getEdge(left).getOutgoing().get(net.getEdge(right), [])
        for lane in range(4):
            if not any(c.getFromLane().getIndex() == lane and c.getToLane().getIndex() == lane
                       for c in links):
                raise ValueError(f"No continuous same-lane movement for {left}/{right}/{lane}")
    begin = float(source.find("time/begin").get("value"))
    end = begin + args.loading_seconds + args.drain_seconds + 5
    history_path = args.study_dir / "fixed_slice_service_probe_1001/actual_tls_states.xml"
    history = {float(row.get("time")): row.get("state")
               for row in ET.parse(history_path).getroot().findall("tlsState")}
    if any(t not in history for t in range(int(begin), int(end))):
        raise ValueError("Recorded signal history does not cover the controlled experiment")
    if args.minimum_green_seconds or args.minimum_red_seconds:
        history = extend_protected_green(history, begin, end, (10, 11, 12, 13),
                                        args.minimum_green_seconds, args.minimum_red_seconds)
    routes = ET.Element("routes")
    routes.append(vehicle_type)
    ET.SubElement(routes, "route", id="measured_corridor", edges=" ".join(route))
    expected = 0
    time = begin + 5
    while time < begin + 5 + args.loading_seconds:
        for lane in range(4):
            vehicle = f"loading_{lane}_{expected}"
            ET.SubElement(routes, "vehicle", id=vehicle, type=vehicle_type.get("id"),
                          route="measured_corridor", depart=f"{time:.6f}", departLane=str(lane),
                          departPos="base", departSpeed=args.depart_speed, arrivalLane=str(lane))
            expected += 1
        time += args.per_lane_period_s
    ET.ElementTree(routes).write(args.output_dir / "controlled_routes.rou.xml",
                                encoding="utf-8", xml_declaration=True)
    subprocess.run([sys.executable, str(Path(__file__).with_name("prepare_stopline_outputs.py")),
                    "--net-file", str(net_path), "--output-dir", str(args.output_dir),
                    "--tls", "gneJ7", "--approach", route[1], "--outgoing", route[2]], check=True)
    definition = json.loads((args.output_dir / "measurement_definition.json").read_text())
    for detector in definition["detectors"]:
        lane = detector["approach_lane"].rsplit("_", 1)[1]
        definition_lane = [f"{route[0]}_{lane}", f":3352479291_0_{lane}", detector["approach_lane"]]
        detector["queue_observation_lanes"] = definition_lane
    definition["queue_observation"] = "Upstream 144.09 m, internal connector 7.65 m, approach 48.20 m per lane."
    definition["measurement_limits"] = ("Controlled passenger-car loading, fixed lanes and replayed signal; "
                                         "transparent exit after the 297.17 m receiving edge. "
                                         "Not calibrated real background or city capacity.")
    (args.output_dir / "measurement_definition.json").write_text(json.dumps(definition, indent=2))
    config = ET.Element("configuration")
    inputs = ET.SubElement(config, "input")
    for tag, value in (("net-file", net_path), ("route-files", args.output_dir / "controlled_routes.rou.xml"),
                       ("additional-files", args.output_dir / "stopline_outputs.add.xml")):
        ET.SubElement(inputs, tag, value=str(value))
    times = ET.SubElement(config, "time")
    ET.SubElement(times, "begin", value=str(begin))
    ET.SubElement(times, "end", value=str(end))
    output = ET.SubElement(config, "output")
    for tag, filename in (("tripinfo-output", "tripinfo.xml"), ("summary-output", "summary.xml"),
                          ("fcd-output", "fcd.xml")):
        ET.SubElement(output, tag, value=str(args.output_dir / filename))
    ET.ElementTree(config).write(args.output_dir / "controlled.sumocfg", encoding="utf-8", xml_declaration=True)
    command = [baseline["command"][0], "-c", str(args.output_dir / "controlled.sumocfg"),
               "--seed", str(args.seed), "--step-length", "1", "--precision", "6",
               "--device.emissions.probability", "1", "--tripinfo-output.write-unfinished", "true",
               "--no-step-log", "true", "--duration-log.statistics", "true"]
    (args.output_dir / "controlled_loading_definition.json").write_text(json.dumps({
        "command": command, "source_human_type": source_human_type,
        "initial_vehicle_type": dict(vehicle_type.attrib), "driving_condition": args.driving_condition,
        "discharge_protection": "Only acceleration is restored to 1.50 m/s2 within 90 m before the measured "
                                "stop line during the current protected green; other parameters remain unchanged.",
        "signal_history": str(history_path),
        "route": route, "planned_vehicles": expected, "per_lane_requested_veh_h": 3600 / args.per_lane_period_s,
        "lane_change_mode": 512, "loading_seconds": args.loading_seconds, "drain_seconds": args.drain_seconds,
        "minimum_protected_green_seconds": args.minimum_green_seconds,
        "minimum_red_seconds": args.minimum_red_seconds,
        "departure_speed": args.depart_speed,
        "signal_sequence": "Recorded states, with simultaneous protected straight-through green or red extended "
                           "at its end when a minimum duration is requested. Other state transitions retain their order.",
        "purpose": "Controlled service measurement and acceleration intervention; not reconstructed real demand.",
        "sources": ["https://sumo.dlr.de/docs/TraCI/Change_Vehicle_State.html#lane_change_mode_0xb6",
                    "https://sumo.dlr.de/docs/Simulation/Traffic_Lights.html#setting_the_state"],
    }, indent=2))
    fields = ["movement_step_time", "approach_lane", "to_lane", "tls_link_index", "queued_before_step",
              "vehicles_before_step", "downstream_halted_before_step", "downstream_nearest_rear_m", "state_after_step"]
    collisions, teleports, lane_mismatches = set(), set(), set()
    guard_vehicle_steps = 0
    applied_accel, accel_changes = {}, []
    acceleration_command_mismatches = 0
    connector = ":3352479291_0"
    approach_length = net.getEdge(route[1]).getLength()
    upstream_length = net.getEdge(route[0]).getLength()
    connector_length = net.getEdge(connector).getLength()
    with (args.output_dir / "simulation.log").open("w") as log:
        traci.start(command, stdout=log)
        connection = traci.getConnection("default")
        with (args.output_dir / "service_context.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            while connection.simulation.getTime() < end:
                step = connection.simulation.getTime()
                connection.trafficlight.setRedYellowGreenState("gneJ7", history[step])
                if args.driving_condition == "acceleration_limited_discharge_protected":
                    for vehicle in connection.vehicle.getIDList():
                        road = connection.vehicle.getRoadID(vehicle)
                        position = connection.vehicle.getLanePosition(vehicle)
                        distance = None
                        if road == route[0]:
                            distance = upstream_length - position + connector_length + approach_length
                        elif road == connector:
                            distance = connector_length - position + approach_length
                        elif road == route[1]:
                            distance = approach_length - position
                        lane_index = int(vehicle.split("_")[1])
                        accel = acceleration_command(args.driving_condition, distance, history[step][10 + lane_index] == "G")
                        previous = applied_accel.get(vehicle, 1.3)
                        if accel != previous:
                            connection.vehicle.setAccel(vehicle, accel)
                            observed_accel = connection.vehicle.getAccel(vehicle)
                            acceleration_command_mismatches += abs(observed_accel - accel) > 1e-6
                            accel_changes.append({"movement_step_time": step, "vehicle_id": vehicle,
                                                  "distance_to_stop_line_m": distance,
                                                  "protected_green": history[step][10 + lane_index] == "G",
                                                  "previous_accel_m_s2": previous,
                                                  "requested_accel_m_s2": accel, "observed_accel_m_s2": observed_accel})
                            applied_accel[vehicle] = accel
                        guard_vehicle_steps += accel == 1.5
                rows = []
                for detector in definition["detectors"]:
                    observed_lanes, downstream = detector["queue_observation_lanes"], detector["to_lane"]
                    vehicles = connection.lane.getLastStepVehicleIDs(downstream)
                    rear = min((connection.vehicle.getLanePosition(v) - connection.vehicle.getLength(v)
                                for v in vehicles), default=None)
                    rows.append({"approach_lane": detector["approach_lane"], "to_lane": downstream,
                                 "tls_link_index": detector["tls_link_index"],
                                 "queued_before_step": sum(connection.lane.getLastStepHaltingNumber(l) for l in observed_lanes),
                                 "vehicles_before_step": sum(connection.lane.getLastStepVehicleNumber(l) for l in observed_lanes),
                                 "downstream_halted_before_step": connection.lane.getLastStepHaltingNumber(downstream),
                                 "downstream_nearest_rear_m": rear})
                connection.simulationStep()
                for vehicle in connection.simulation.getDepartedIDList():
                    connection.vehicle.setLaneChangeMode(vehicle, 512)
                collisions.update(connection.simulation.getCollidingVehiclesIDList())
                teleports.update(connection.simulation.getStartingTeleportIDList())
                for vehicle in connection.vehicle.getIDList():
                    lane = connection.vehicle.getLaneID(vehicle)
                    if lane.rsplit("_", 1)[-1] != vehicle.split("_")[1]:
                        lane_mismatches.add(vehicle)
                state = connection.trafficlight.getRedYellowGreenState("gneJ7")
                for row in rows:
                    row["movement_step_time"] = step
                    row["state_after_step"] = state[row["tls_link_index"]]
                writer.writerows(rows)
        connection.close()
    observed_history = {float(row.get("time")): row.get("state")
                        for row in ET.parse(args.output_dir / "actual_tls_states.xml").getroot().findall("tlsState")}
    tls_matches = all(history[t] == state for t, state in observed_history.items())
    trips = ET.parse(args.output_dir / "tripinfo.xml").getroot().findall("tripinfo")
    final = ET.parse(args.output_dir / "summary.xml").getroot().findall("step")[-1].attrib
    complete = (len(trips) == expected and all(float(t.get("arrival")) >= 0 and not t.get("vaporized") for t in trips)
                and int(final["running"]) == 0 and int(final["waiting"]) == 0)
    validation = {"purpose": "controlled_queued_service", "driving_condition": args.driving_condition,
                  "protected_acceleration_vehicle_steps": guard_vehicle_steps,
                  "acceleration_parameter_changes": len(accel_changes),
                  "acceleration_command_mismatches": acceleration_command_mismatches,
                  "planned_vehicles": expected, "observed_vehicles": len(trips),
                  "all_planned_arrived": complete, "signal_sequence_matches": tls_matches,
                  "minimum_protected_green_seconds": args.minimum_green_seconds,
                  "minimum_red_seconds": args.minimum_red_seconds,
                  "collision_vehicle_count": len(collisions), "teleport_vehicle_count": len(teleports),
                  "lane_mismatch_vehicle_count": len(lane_mismatches), "final_summary": final,
                  "requested_vs_actual_departure_delay_mean_s": sum(float(t.get("departDelay")) for t in trips) / len(trips)}
    validation["measurement_conditions_hold"] = (complete and tls_matches and not collisions and not teleports
                                                  and not lane_mismatches and not acceleration_command_mismatches)
    if accel_changes:
        with (args.output_dir / "acceleration_changes.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(accel_changes[0]))
            writer.writeheader()
            writer.writerows(accel_changes)
    (args.output_dir / "service_measurement_validation.json").write_text(json.dumps(validation, indent=2))
    print(json.dumps(validation), flush=True)
    if not validation["measurement_conditions_hold"]:
        raise ValueError("Controlled measurement conditions failed; retain diagnostics and resolve before interpretation")


if __name__ == "__main__":
    main()
