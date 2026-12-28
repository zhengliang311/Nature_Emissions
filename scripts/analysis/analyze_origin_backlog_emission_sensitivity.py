"""Quantify unmodeled source-waiting sensitivity without assuming engines are active."""

import argparse
import csv
import json
from pathlib import Path

from run_emissions_interface_study import write_csv


def augmented_difference(delta_kg, delta_pending_h, emitting_share, idle_kg_h):
    return delta_kg + emitting_share * idle_kg_h * delta_pending_h


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--study-dir", type=Path, required=True)
    args = parser.parse_args()
    root = args.study_dir
    source = root / "kinematic_coarsening"
    query = source / "zero_acceleration_states_1001_human_baseline.csv"
    emissions = source / "zero_acceleration_states_1001_human_baseline_emissions.csv"
    with query.open() as qh, emissions.open() as eh:
        queries = csv.reader(qh, delimiter=";")
        rates = (row for row in csv.reader(eh, delimiter=";") if row and not row[0].startswith("#"))
        stationary = next(float(b[5]) for a, b in zip(queries, rates) if float(a[1]) == float(a[2]) == 0)
    idle = stationary * 3600 / 1e6
    folder = root / "controlled_acceleration_intervention_summary"
    with (folder / "paired_seed_effects.csv").open(newline="") as handle:
        pairs = list(csv.DictReader(handle))
    boundaries, sensitivity = [], []
    for row in pairs:
        delta = float(row["delta_CO2_kg"])
        hours = float(row["delta_pending_vehicle_h"])
        boundary = {"seed": int(row["seed"]), "condition": row["condition"], "simulated_delta_CO2_kg": delta,
                    "delta_pending_vehicle_h": hours, "stationary_model_kg_CO2_per_vehicle_h": idle,
                    "break_even_emitting_share": -delta/(idle*hours),
                    "break_even_emission_rate_kg_per_vehicle_h": -delta/hours,
                    "fully_emitting_delta_CO2_kg": augmented_difference(delta, hours, 1, idle)}
        boundaries.append(boundary)
        for fraction in (0, 0.1, 0.25, 0.5, 1):
            sensitivity.append({"seed": boundary["seed"], "condition": row["condition"],
                                "common_emitting_share": fraction,
                                "augmented_delta_CO2_kg": augmented_difference(delta, hours, fraction, idle)})
    write_csv(folder / "source_backlog_break_even.csv", boundaries)
    write_csv(folder / "source_backlog_sensitivity.csv", sensitivity)
    definition = {"idle_rate_query": str(query), "idle_rate_output": str(emissions),
                  "stationary_model_rate_mg_CO2_s": stationary, "emission_class": "HBEFA3/PC_G_EU4", "slope": 0,
                  "equation": "Delta E_augmented(f) = Delta E_simulated + f*r_idle*Delta H_pending",
                  "scope": "f is a common emitting fraction of source waiting time in human and control. It is not "
                           "measured penetration, policy compliance, or a fitted correction. f=0 represents engine-off "
                           "waiting before a modeled trip; f=1 represents an already-active upstream queue at the stated "
                           "stationary model rate. Only unmodeled source waiting is added; in-route waiting is already included.",
                  "limits": "This is a boundary sensitivity, not an observed upstream emissions inventory. The specified "
                            "model rate is not a calibrated Berlin fleet idle rate. Moving upstream traffic, starts, stop-start "
                            "operation and scenario-specific emitting fractions require their own observations/model.",
                  "boundaries": boundaries}
    (folder / "source_backlog_definition.json").write_text(json.dumps(definition, indent=2), encoding="utf-8")
    print(json.dumps(definition), flush=True)


if __name__ == "__main__":
    main()
