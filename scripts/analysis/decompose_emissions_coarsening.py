"""Decompose emissions information loss; substitutions are not physical interventions."""

import argparse
import csv
import json
import subprocess
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from reconcile_emission_trip_boundaries import csv_rounding_error_mg, read_rows
from run_emissions_interface_study import STRATEGIES, write_csv


def trip_states(folder):
    trips = {}
    for _, element in ET.iterparse(folder / "tripinfo.xml", events=("end",)):
        if element.tag == "tripinfo":
            trips[element.get("id")] = {
                "depart": float(element.get("depart")), "duration": float(element.get("duration")),
                "distance": float(element.get("routeLength")), "arrival_speed": float(element.get("arrivalSpeed")),
                "CO2_mg": float(element.find("emissions").get("CO2_abs")),
                "steps": 0, "slow_steps": 0, "slow_speed_sum": 0.0,
            }
            element.clear()
    histogram = Counter()

    def add(vehicle, speed):
        trip = trips[vehicle]
        histogram[speed] += 1
        trip["steps"] += 1
        if speed < 0.1:
            trip["slow_steps"] += 1
            trip["slow_speed_sum"] += speed

    events = ET.iterparse(folder / "emissions.xml", events=("start", "end"))
    _, root = next(events)
    for event, element in events:
        if event == "end" and element.tag == "timestep":
            time = float(element.get("time"))
            for vehicle in element:
                if time != trips[vehicle.get("id")]["depart"]:
                    add(vehicle.get("id"), float(vehicle.get("speed")))
            element.clear()
            root.clear()
    for vehicle, trip in trips.items():
        add(vehicle, trip["arrival_speed"])
        if trip["steps"] != trip["duration"]:
            raise ValueError("The movement-step histogram does not cover the completed one-second trip")
    return trips, histogram


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--study-dir", type=Path, required=True)
    parser.add_argument("--emissions-tool", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    mean_rows = read_rows(args.study_dir / "mean_speed_coarsening/run_mean_speed_comparison.csv")
    means = {(r["seed"], r["strategy"]): r for r in mean_rows}
    totals = []
    for check in read_rows(args.study_dir / "accounting_checks.csv"):
        seed, strategy = check["seed"], check["strategy"]
        folder = args.study_dir / f"seed_{seed}" / strategy / "outputs" / strategy
        trips, histogram = trip_states(folder)
        two_state = Counter()
        for trip in trips.values():
            slow, moving = trip["slow_steps"], trip["steps"] - trip["slow_steps"]
            if moving <= 0:
                raise ValueError("A complete positive-distance trip lacks moving observations")
            if slow:
                two_state[trip["slow_speed_sum"] / slow] += slow
            moving_speed = (trip["distance"] - trip["slow_speed_sum"]) / moving
            two_state[moving_speed] += moving
        speeds = sorted(histogram.keys() | two_state.keys())
        query = args.output_dir / f"zero_acceleration_states_{seed}_{strategy}.csv"
        with query.open("w", newline="", encoding="utf-8") as handle:
            csv.writer(handle, delimiter=";").writerows((i, v, 0) for i, v in enumerate(speeds))
        prediction = query.with_name(query.stem + "_emissions.csv")
        result = subprocess.run([args.emissions_tool, "--timeline-file", str(query),
                                 "--emission-class", "HBEFA3/PC_G_EU4", "--slope", "0",
                                 "--output", str(prediction)], capture_output=True, text=True, check=True)
        query.with_suffix(".log").write_text(result.stdout + result.stderr, encoding="utf-8")
        with prediction.open(encoding="utf-8") as handle:
            rates = [float(r[5]) for r in csv.reader(handle, delimiter=";") if r and not r[0].startswith("#")]
        if len(rates) != len(speeds):
            raise ValueError("The emission tool did not return every requested state")
        rates = dict(zip(speeds, rates))
        direct = sum(t["CO2_mg"] for t in trips.values()) / 1e6
        hist = sum(rates[v] * n for v, n in histogram.items()) / 1e6
        two = sum(rates[v] * n for v, n in two_state.items()) / 1e6
        mean = float(means[(seed, strategy)]["constant_speed_CO2_kg"])
        totals.append({"seed": seed, "strategy": strategy, "trip_count": len(trips),
                       "movement_seconds": sum(histogram.values()),
                       "slow_seconds": sum(t["slow_steps"] for t in trips.values()),
                       "trajectory_CO2_kg": direct, "zero_accel_speed_histogram_CO2_kg": hist,
                       "two_state_CO2_kg": two, "constant_mean_speed_CO2_kg": mean,
                       "acceleration_associated_component_kg": direct - hist,
                       "within_state_speed_distribution_component_kg": hist - two,
                       "slow_state_separation_component_kg": two - mean,
                       "histogram_csv_serialization_bound_kg": sum(csv_rounding_error_mg(rates[v]) * n
                                                                   for v, n in histogram.items()) / 1e6,
                       "two_state_csv_serialization_bound_kg": sum(csv_rounding_error_mg(rates[v]) * n
                                                                  for v, n in two_state.items()) / 1e6,
                       "histogram_speed_integral_minus_trip_distance_m": sum(v * n for v, n in histogram.items())
                           - sum(t["distance"] for t in trips.values())})
        print(json.dumps(totals[-1]), flush=True)
    components = ["acceleration_associated_component_kg", "within_state_speed_distribution_component_kg",
                  "slow_state_separation_component_kg"]
    pairs = []
    for seed in sorted({r["seed"] for r in totals}):
        group = {r["strategy"]: r for r in totals if r["seed"] == seed}
        human, eco = (group[k] for k in STRATEGIES)
        row = {"seed": seed}
        for key in ["trajectory_CO2_kg", "zero_accel_speed_histogram_CO2_kg", "two_state_CO2_kg",
                    "constant_mean_speed_CO2_kg", *components]:
            row[key.replace("_kg", "_delta_kg")] = eco[key] - human[key]
        row["mean_speed_effect_error_kg"] = row["constant_mean_speed_CO2_delta_kg"] - row["trajectory_CO2_delta_kg"]
        row["decomposition_closure_kg"] = row["mean_speed_effect_error_kg"] + sum(
            row[k.replace("_kg", "_delta_kg")] for k in components)
        pairs.append(row)
    write_csv(args.output_dir / "run_kinematic_coarsening.csv", totals)
    write_csv(args.output_dir / "paired_kinematic_coarsening.csv", pairs)
    definition = {
        "purpose": "Emission-information diagnostic on development fixed-route trajectories.",
        "units_and_model": "kg CO2; HBEFA3/PC_G_EU4, flat roads, one-second completed movement steps.",
        "steps": "Remove insertion snapshot and include recorded arrival speed, matching completed trip duration.",
        "two_state": "For each trip, retain seconds below 0.1 m/s and their mean speed; use a constant moving speed "
                     "preserving trip distance and duration. Both states set acceleration to zero.",
        "histogram": "Retain the full recorded speed histogram, but query each state at zero acceleration.",
        "decomposition": "E_trajectory-E_mean = (E_trajectory-E_histogram_a0) + "
                         "(E_histogram_a0-E_two_state) + (E_two_state-E_mean).",
        "limitations": "Signed, ordered model-information substitutions, not causal traffic interventions or a "
                       "physical zero-acceleration driving cycle. The middle term includes speed sampling versus "
                       "trip-distance representation. CSV bounds exclude unrecorded kinematic detail. "
                       "This does not validate a city outside-region emission model or the present-day fleet.",
    }
    (args.output_dir / "kinematic_coarsening_definition.json").write_text(json.dumps(definition, indent=2))
    print(json.dumps({"pairs": pairs}), flush=True)


if __name__ == "__main__":
    main()
