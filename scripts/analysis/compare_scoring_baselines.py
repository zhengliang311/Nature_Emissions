"""Compare archived mode-utility constants before treating a population as calibrated."""

import argparse
import csv
import json
import xml.etree.ElementTree as ET
from pathlib import Path


def mode_constants(path):
    scoring = ET.parse(path).getroot().find("module[@name='scoring']")
    values = {}
    for setting in scoring.findall("parameterset[@type='scoringParameters']"):
        params = {p.get("name"): p.get("value") for p in setting.findall("param")}
        subpopulation = params.get("subpopulation", "null")
        for mode in setting.findall("parameterset[@type='modeParams']"):
            params = {p.get("name"): p.get("value") for p in mode.findall("param")}
            values[(subpopulation, params["mode"])] = float(params["constant"])
    return values


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference-config", type=Path, required=True)
    parser.add_argument("--project-config", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    reference, project = mode_constants(args.reference_config), mode_constants(args.project_config)
    rows = [{"subpopulation": key[0], "mode": key[1], "reference_constant": reference.get(key),
             "project_constant": project.get(key),
             "project_minus_reference": project[key] - reference[key] if key in reference and key in project else None}
            for key in sorted(reference.keys() | project.keys())]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / "mode_constant_comparison.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    record = {"reference": str(args.reference_config), "project": str(args.project_config),
              "changed_constants": [row for row in rows if row["project_minus_reference"] != 0],
              "interpretation": "Matched initial mode shares do not establish matched calibrated preference parameters.",
              "limits": "This comparison does not identify the causal contribution of a parameter to mode-share drift, "
                        "nor prove that individual plans equal the public reference."}
    (args.output_dir / "scoring_baseline_comparison.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()
