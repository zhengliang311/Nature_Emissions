"""Compare trajectory CO2 with a same-model constant-mean-speed approximation."""

import argparse
import csv
import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from reconcile_emission_trip_boundaries import csv_rounding_error_mg, read_rows
from run_emissions_interface_study import STRATEGIES, write_csv


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--study-dir", type=Path, required=True)
    parser.add_argument("--emissions-tool", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    checks = read_rows(args.study_dir / "accounting_checks.csv")
    rows, totals = [], []
    for check in checks:
        seed, strategy = check["seed"], check["strategy"]
        output = args.study_dir / f"seed_{seed}" / strategy / "outputs" / strategy
        trips = []
        for _, elem in ET.iterparse(output / "tripinfo.xml", events=("end",)):
            if elem.tag == "tripinfo":
                if float(elem.get("arrival")) < 0 or float(elem.get("duration")) <= 0:
                    raise ValueError("This diagnostic requires complete positive-duration trips")
                trips.append({"vehicle_id": elem.get("id"), "duration_s": float(elem.get("duration")),
                              "distance_m": float(elem.get("routeLength")),
                              "direct_CO2_mg": float(elem.find("emissions").get("CO2_abs"))})
                elem.clear()
        query = args.output_dir / f"mean_speed_rate_queries_{seed}_{strategy}.csv"
        with query.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, delimiter=";")
            writer.writerows((i, trip["distance_m"]/trip["duration_s"], 0.0) for i, trip in enumerate(trips))
        prediction = query.with_name(query.stem+"_emissions.csv")
        command = [args.emissions_tool, "--timeline-file", str(query), "--emission-class", "HBEFA3/PC_G_EU4",
                   "--slope", "0", "--output", str(prediction)]
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        query.with_suffix(".log").write_text(result.stdout+result.stderr, encoding="utf-8")
        with prediction.open(encoding="utf-8") as handle:
            rates = [float(r[5]) for r in csv.reader(handle, delimiter=";") if r and not r[0].startswith("#")]
        if len(rates) != len(trips):
            raise ValueError("The emission tool did not return all rate queries")
        group = []
        for trip, rate in zip(trips, rates):
            record = {"seed": seed, "strategy": strategy, **trip,
                      "constant_speed_m_s": trip["distance_m"]/trip["duration_s"],
                      "constant_speed_CO2_mg": rate*trip["duration_s"],
                      "rate_serialization_bound_mg": csv_rounding_error_mg(rate)*trip["duration_s"]}
            rows.append(record); group.append(record)
        direct = sum(r["direct_CO2_mg"] for r in group)/1e6
        coarse = sum(r["constant_speed_CO2_mg"] for r in group)/1e6
        totals.append({"seed": seed, "strategy": strategy, "trip_count": len(group),
                       "direct_CO2_kg": direct, "constant_speed_CO2_kg": coarse,
                       "coarsening_difference_kg": coarse-direct,
                       "coarsening_difference_pct": 100*(coarse-direct)/direct,
                       "rate_serialization_bound_kg": sum(r["rate_serialization_bound_mg"] for r in group)/1e6})
    pairs = []
    for seed in sorted({r["seed"] for r in totals}):
        group = {r["strategy"]: r for r in totals if r["seed"] == seed}
        human, eco = (group[k] for k in STRATEGIES)
        direct = eco["direct_CO2_kg"]-human["direct_CO2_kg"]
        coarse = eco["constant_speed_CO2_kg"]-human["constant_speed_CO2_kg"]
        pairs.append({"seed": seed, "direct_delta_kg": direct, "constant_speed_delta_kg": coarse,
                      "direct_delta_pct": 100*direct/human["direct_CO2_kg"],
                      "constant_speed_delta_pct": 100*coarse/human["constant_speed_CO2_kg"],
                      "effect_approximation_error_kg": coarse-direct})
    write_csv(args.output_dir / "per_trip_mean_speed_comparison.csv", rows)
    write_csv(args.output_dir / "run_mean_speed_comparison.csv", totals)
    write_csv(args.output_dir / "paired_mean_speed_comparison.csv", pairs)
    record = {"purpose": "Development diagnostic of loss of trajectory information, not a calibrated outside-city model.",
              "definition": "Replace each completed trip by constant speed routeLength/duration and zero acceleration, "
                            "with the same HBEFA3/PC_G_EU4 class and flat road. Query rows are independent model states, "
                            "not a physical driving cycle. Multiply each rate by its original duration.",
              "limitations": "A trip-level approximation is not a link-level MATSim emissions model; "
                             "its discrepancy includes omitted stops and dynamics. It does not identify the separate "
                             "contributions of acceleration and idling or validate the Euro-4 fleet for present-day Berlin.",
              "source": "https://sumo.dlr.de/docs/Tools/Emissions.html"}
    (args.output_dir / "mean_speed_diagnostic_definition.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps({"runs": totals, "pairs": pairs}), flush=True)


if __name__ == "__main__":
    main()
