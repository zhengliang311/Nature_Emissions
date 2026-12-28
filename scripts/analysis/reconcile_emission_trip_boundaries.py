"""Independently reconcile insertion/arrival sampling with SUMO trip emissions."""

import argparse
import csv
import json
import math
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from run_emissions_interface_study import network_ownership, write_csv


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def csv_rounding_error_mg(value):
    # The 1.25.0 timeline CSV writer uses six significant digits, not --precision.
    return 0.5*10**(math.floor(math.log10(abs(value)))-5) if value else 0.0


def endpoints(path):
    samples = {}
    parser = ET.iterparse(path, events=("start", "end"))
    _, root = next(parser)
    for event, elem in parser:
        if event == "end" and elem.tag == "timestep":
            time = float(elem.get("time"))
            for vehicle in elem:
                record = {**vehicle.attrib, "time": time}
                key = vehicle.get("id")
                if key not in samples:
                    samples[key] = {"first": record, "last": record, "count": 1}
                else:
                    samples[key]["last"] = record
                    samples[key]["count"] += 1
            elem.clear()
            root.clear()
    return samples


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--study-dir", type=Path, required=True)
    parser.add_argument("--net-file", type=Path, required=True)
    parser.add_argument("--cluster-definition", type=Path, required=True)
    parser.add_argument("--emissions-tool", required=True)
    args = parser.parse_args()
    out = args.study_dir / "boundary_reconciliation"
    out.mkdir(exist_ok=True)
    lane_edges, owners = network_ownership(args.net_file)
    micro = {r["sumo_edge_id"] for r in read_rows(args.cluster_definition)}

    def scope(lane):
        edge = lane_edges[lane]
        if edge.startswith(":"):
            membership = {e in micro for e in owners[lane]}
            if len(membership) != 1:
                raise ValueError(f"Unresolved boundary lane {lane}")
            return "micro" if membership.pop() else "outside"
        return "micro" if edge in micro else "outside"

    # This derivation uses a one-second, two-dimensional, completed-trip study.
    for _, elem in ET.iterparse(args.net_file, events=("end",)):
        if elem.tag == "lane" and any(len(p.split(",")) != 2 for p in elem.get("shape", "").split()):
            raise ValueError("Nonzero-grade geometry requires explicit arrival slope")
        if elem.tag == "edge":
            elem.clear()
    checks = read_rows(args.study_dir / "accounting_checks.csv")
    vehicle_ledger = read_rows(args.study_dir / "vehicle_mass_ledger.csv")
    summaries, vehicle_checks = [], []
    for check in checks:
        seed, strategy = check["seed"], check["strategy"]
        run = args.study_dir / f"seed_{seed}" / strategy / "outputs" / strategy
        boundary = endpoints(run / "emissions.xml")
        trips = {}
        for _, elem in ET.iterparse(run / "tripinfo.xml", events=("end",)):
            if elem.tag == "tripinfo":
                trips[elem.get("id")] = dict(elem.attrib)
                elem.clear()
        selected = [r for r in vehicle_ledger if r["seed"] == seed and r["strategy"] == strategy]
        states = []
        for row in selected:
            key = row["vehicle_id"]
            first, last = boundary[key]["first"], boundary[key]["last"]
            trip = trips[key]
            if first["eclass"] != "HBEFA3/PC_G_EU4":
                raise ValueError("This reconstruction requires the declared common emission class")
            if not (first["time"] == float(trip["depart"]) and last["time"]+1 == float(trip["arrival"])
                    and boundary[key]["count"] == int(float(trip["duration"]))
                    and trip.get("vaporized", "") in ("", "false", "0")):
                raise ValueError(f"Trip {key} does not satisfy the completed one-second timeline")
            speed = float(trip["arrivalSpeed"])
            acceleration = speed-float(last["speed"])
            states.extend([(speed, acceleration), *[(max(0, speed+dv), acceleration+da)
                          for dv in (-0.5e-6, 0.5e-6) for da in (-1e-6, 1e-6)]])
        timeline = out / f"arrival_states_{seed}_{strategy}.csv"
        with timeline.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, delimiter=";")
            writer.writerows((i, speed, acceleration) for i, (speed, acceleration) in enumerate(states))
        prediction = timeline.with_name(timeline.stem+"_emissions.csv")
        result = subprocess.run([args.emissions_tool, "--timeline-file", str(timeline),
                                 "--emission-class", "HBEFA3/PC_G_EU4", "--precision", "9",
                                 "--output", str(prediction)], capture_output=True, text=True, check=True)
        timeline.with_suffix(".log").write_text(result.stdout+result.stderr, encoding="utf-8")
        with prediction.open(encoding="utf-8") as handle:
            values = [float(r[5]) for r in csv.reader(handle, delimiter=";") if r and not r[0].startswith("#")]
        if len(values) != len(states):
            raise ValueError("Arrival emission tool did not return every supplied state")
        regional = {s: float(check[f"{s}_CO2_kg"])*1e6 for s in ("whole", "micro", "outside")}
        for i, row in enumerate(selected):
            key = row["vehicle_id"]
            first = boundary[key]["first"]
            insertion = float(first["CO2"])
            arrival = values[5*i]
            error = float(row["whole_CO2_kg"])*1e6-insertion+arrival-float(row["trip_CO2_kg"])*1e6
            quantization = (boundary[key]["count"]+2)*0.5e-6
            envelope = max(abs(v-arrival)+csv_rounding_error_mg(v)
                           for v in values[5*i:5*i+5])+quantization+1e-6
            for region, mass in ((scope(first["lane"]), -insertion), (scope(trips[key]["arrivalLane"]), arrival)):
                regional[region] += mass
                regional["whole"] += mass
            vehicle_checks.append({"seed": seed, "strategy": strategy, "vehicle_id": key,
                                   "insertion_CO2_mg": insertion, "arrival_CO2_mg": arrival,
                                   "reconciled_difference_mg": error, "rounding_envelope_mg": envelope,
                                   "within_envelope": abs(error) <= envelope})
        selected_checks = [r for r in vehicle_checks if r["seed"] == seed and r["strategy"] == strategy]
        summaries.append({"seed": seed, "strategy": strategy,
                          **{f"{s}_CO2_kg": v/1e6 for s, v in regional.items()},
                          "trip_CO2_kg": float(check["trip_CO2_mg"])/1e6,
                          "reconciled_difference_mg": regional["whole"]-float(check["trip_CO2_mg"]),
                          "max_vehicle_difference_mg": max(abs(r["reconciled_difference_mg"]) for r in selected_checks),
                          "outside_envelope_count": sum(not r["within_envelope"] for r in selected_checks)})
    write_csv(out / "vehicle_boundary_checks.csv", vehicle_checks)
    write_csv(out / "reconciled_mass_checks.csv", summaries)
    (out / "boundary_convention.json").write_text(json.dumps({
        "rule": "Subtract insertion snapshot; add independently modelled arrival movement step.",
        "sources": ["https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/output/MSEmissionExport.cpp",
                    "https://github.com/eclipse-sumo/sumo/blob/v1_25_0/src/microsim/devices/MSDevice_Emissions.cpp"],
        "arrival_model": "SUMO emissionsDrivingCycle HBEFA3/PC_G_EU4; acceleration from consecutive speeds; flat network",
        "uncertainty": "Six-decimal input rounding propagated through the independent arrival emission calculation; "
                       "timeline CSV six-significant-digit serialization included."
    }, indent=2), encoding="utf-8")
    for row in summaries:
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
