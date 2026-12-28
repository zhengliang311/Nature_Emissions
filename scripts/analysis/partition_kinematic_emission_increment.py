"""Locate signed emissions-model increments in observed acceleration states."""

import argparse
import csv
import json
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

from reconcile_emission_trip_boundaries import read_rows
from run_emissions_interface_study import write_csv


def timesteps(path):
    events = ET.iterparse(path, events=("start", "end"))
    _, root = next(events)
    for event, element in events:
        if event == "end" and element.tag == "timestep":
            yield float(element.get("time")), {v.get("id"): dict(v.attrib) for v in element}
            element.clear()
            root.clear()


def paired_states(rows):
    pairs = []
    for seed in sorted({r["seed"] for r in rows}):
        for state in ("accelerating", "decelerating", "near_constant"):
            selected = {r["strategy"]: r for r in rows if r["seed"] == seed and r["acceleration_state"] == state}
            human, eco = selected["human_baseline"], selected["trip_wide_mild_eco_weaker"]
            pairs.append({"seed": seed, "acceleration_state": state,
                          "movement_seconds_delta": int(eco["movement_seconds"]) - int(human["movement_seconds"]),
                          "observed_CO2_delta_kg": float(eco["observed_CO2_kg"]) - float(human["observed_CO2_kg"]),
                          "zero_accel_CO2_delta_kg": float(eco["zero_accel_CO2_kg"]) - float(human["zero_accel_CO2_kg"]),
                          "associated_increment_delta_kg": float(eco["acceleration_associated_increment_kg"])
                              - float(human["acceleration_associated_increment_kg"])})
    return pairs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--study-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    source = args.study_dir / "kinematic_coarsening"
    arrivals = {(r["seed"], r["strategy"], r["vehicle_id"]): float(r["arrival_CO2_mg"])
                for r in read_rows(args.study_dir / "boundary_reconciliation/vehicle_boundary_checks.csv")}
    output = []
    for run in read_rows(source / "run_kinematic_coarsening.csv"):
        seed, strategy = run["seed"], run["strategy"]
        query = source / f"zero_acceleration_states_{seed}_{strategy}.csv"
        prediction = query.with_name(query.stem + "_emissions.csv")
        with query.open() as handle:
            speeds = [float(r[1]) for r in csv.reader(handle, delimiter=";")]
        with prediction.open() as handle:
            rates = [float(r[5]) for r in csv.reader(handle, delimiter=";") if r and not r[0].startswith("#")]
        rates = dict(zip(speeds, rates))
        folder = args.study_dir / f"seed_{seed}" / strategy / "outputs" / strategy
        trips = {}
        for _, row in ET.iterparse(folder / "tripinfo.xml", events=("end",)):
            if row.tag == "tripinfo":
                trips[row.get("id")] = dict(row.attrib)
                row.clear()
        totals = defaultdict(lambda: {"seconds": 0, "observed_mg": 0.0, "zero_accel_mg": 0.0, "speed_sum": 0.0})
        last_speed = {}

        def add(speed, acceleration, mass):
            state = "accelerating" if acceleration > 0.1 else "decelerating" if acceleration < -0.1 else "near_constant"
            row = totals[state]
            row["seconds"] += 1
            row["observed_mg"] += mass
            row["zero_accel_mg"] += rates[speed]
            row["speed_sum"] += speed

        for (time, emissions), (fcd_time, fcd) in zip(timesteps(folder / "emissions.xml"), timesteps(folder / "fcd.xml"), strict=True):
            if time != fcd_time or emissions.keys() != fcd.keys():
                raise ValueError("FCD accelerations and emission records do not refer to the same movement states")
            for vehicle, state in emissions.items():
                speed = float(state["speed"])
                if time != float(trips[vehicle]["depart"]):
                    add(speed, float(fcd[vehicle]["acceleration"]), float(state["CO2"]))
                last_speed[vehicle] = speed
        for vehicle, trip in trips.items():
            speed = float(trip["arrivalSpeed"])
            add(speed, speed - last_speed[vehicle], arrivals[(seed, strategy, vehicle)])
        if sum(r["seconds"] for r in totals.values()) != int(run["movement_seconds"]):
            raise ValueError("Acceleration-state partition omits completed movement steps")
        for state, row in totals.items():
            output.append({"seed": seed, "strategy": strategy, "acceleration_state": state,
                           "movement_seconds": row["seconds"], "mean_speed_m_s": row["speed_sum"] / row["seconds"],
                           "observed_CO2_kg": row["observed_mg"] / 1e6,
                           "zero_accel_CO2_kg": row["zero_accel_mg"] / 1e6,
                           "acceleration_associated_increment_kg": (row["observed_mg"] - row["zero_accel_mg"]) / 1e6})
    write_csv(args.output_dir / "acceleration_state_emissions.csv", output)
    pairs = paired_states(output)
    write_csv(args.output_dir / "paired_acceleration_state_increments.csv", pairs)
    (args.output_dir / "acceleration_state_definition.json").write_text(json.dumps({
        "source": str(source), "classification": "FCD acceleration > +0.1, < -0.1, or within +/-0.1 m/s2.",
        "arrival": "Final movement acceleration is reconstructed from consecutive recorded speeds at the 1 s step.",
        "increment": "Observed movement CO2 minus the same-model zero-acceleration rate at the recorded speed.",
        "interpretation": "Signed model-information increments, not separate causal emissions sources. "
                          "A positive change can reflect altered acceleration burden or reduced deceleration-related credit.",
    }, indent=2))
    print(json.dumps({"paired_increments": pairs}), flush=True)


if __name__ == "__main__":
    main()
