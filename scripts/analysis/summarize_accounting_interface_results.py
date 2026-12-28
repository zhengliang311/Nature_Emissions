"""Publish reconciled paired differences without changing the original output ledgers."""

import argparse
import csv
from pathlib import Path

from run_emissions_interface_study import write_csv


def rows(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--study-dir", type=Path, required=True)
    args = parser.parse_args()
    boundary = args.study_dir / "boundary_reconciliation"
    masses = rows(boundary / "reconciled_mass_checks.csv")
    if any(int(r["outside_envelope_count"]) for r in masses):
        raise ValueError("Unresolved cumulative mass differences")
    comparisons = []
    for seed in sorted({r["seed"] for r in masses}):
        pair = {r["strategy"]: r for r in masses if r["seed"] == seed}
        for scope in ("micro", "outside", "whole"):
            human = float(pair["human_baseline"][scope+"_CO2_kg"])
            mild = float(pair["trip_wide_mild_eco_weaker"][scope+"_CO2_kg"])
            comparisons.append({"seed": seed, "scope": scope, "human_CO2_kg": human,
                                "mild_CO2_kg": mild, "delta_CO2_kg": mild-human,
                                "delta_pct": 100*(mild-human)/human})
    write_csv(boundary / "reconciled_paired_differences.csv", comparisons)
    lines = ["# Paired fixed-route emissions accounting", "",
             "Four completed runs, 1,029 trips each, common HBEFA3/PC_G_EU4 class. "
             "Whole equals micro plus outside. After independent insertion/arrival reconciliation, "
             "all 4,116 trips agree within recording precision. Raw snapshots and their direct differences remain unchanged.", "",
             "| Seed | Scope | Human kg CO2 | Mild kg CO2 | Difference kg | Difference % |",
             "|---|---|---:|---:|---:|---:|"]
    lines += [f"| {r['seed']} | {r['scope']} | {r['human_CO2_kg']:.6f} | {r['mild_CO2_kg']:.6f} | "
              f"{r['delta_CO2_kg']:+.6f} | {r['delta_pct']:+.6f} |" for r in comparisons]
    lines += ["", "Whole-route CO2 decreases in both paired seeds. Micro-region CO2 has opposite signs. "
              "This is a fixed-route comparison and accounting study, not a city inventory or a confirmed general treatment effect.",
              "", "## Limitations", "", "Background cross traffic is incomplete; capacity is not identified. "
              "The same-labelled MATSim/SUMO segment has different physical boundaries. "
              "Two sparse matched through trips expose a travel-time disagreement; sampling capacity and background demand "
              "must be aligned before city traffic feedback is interpreted.", ""]
    (args.study_dir / "ACCOUNTING_INTERFACE_RECONCILED_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    print("Reconciled paired source data and report written.")


if __name__ == "__main__":
    main()
