"""Prepare D3 feedback-neutral deployment MATSim runtimes.

This is a concrete deployment-package MVP, not a claim that the vehicle
controller alone fixes city-scale rebound. It keeps the TraCI protected SUMO
micro signal for AMF, while testing a MATSim-side deployment condition:
cost-neutral network feedback plus a car-demand cap.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from xml.etree import ElementTree as ET

import prepare_matsim2025_behavior_checks as behavior
import prepare_sumo_derived_feedback_mvp as reinject
import prepare_traci_protected_behavior_attribution as attribution


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
TRACI_DIR = PHASE3 / "sumo_traci_discharge_protected_v1"
RUN_ROOT = PHASE3 / "runs"
SOURCE_CORRECTION_TABLE = PHASE3 / "feedback_tables" / "sumo_traci_protected_behavior_attribution_corrections_v1.csv"
DEPLOYMENT_CORRECTION_TABLE = (
    PHASE3 / "feedback_tables" / "sumo_traci_protected_d3_feedback_neutral_deployment_corrections_v1.csv"
)

DEFAULT_CELLS = ("d2_b7p0", "d3_b5p0", "d4_b3p5")
RUNTIME_TAG = "d3_feedback_neutral_deployment_v1_20it"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", default=",".join(DEFAULT_CELLS))
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--force", action="store_true")
    parser.add_argument(
        "--mode-choice-modes",
        default="pt,walk",
        help="SubtourModeChoice modes for the demand-management package. Default prevents new car-mode innovations.",
    )
    args = parser.parse_args()

    cells = sorted(parse_set(args.cells))
    network_root = ET.parse(SCENARIO / "inputs" / "network.xml").getroot()
    source_rows = [
        row
        for row in read_csv(SOURCE_CORRECTION_TABLE)
        if row["target_variant"] == "B3" and row["sweep_cell_id"] in cells
    ]
    if not source_rows:
        raise SystemExit("No B3 TraCI protected source correction rows selected.")

    neutral_rows: list[dict[str, str]] = []
    for cell in cells:
        cell_rows = [row for row in source_rows if row["sweep_cell_id"] == cell]
        if not cell_rows:
            raise SystemExit(f"No TraCI protected correction rows for {cell}")
        runtime_suffix = runtime_suffix_for(cell)
        neutral_cell_rows = [neutralize_row(row, runtime_suffix) for row in cell_rows]
        neutral_rows.extend(neutral_cell_rows)

        variant = behavior.build_variant(behavior.VARIANTS["B3"], args.iterations, runtime_suffix)
        write_deployment_variant(
            network_root=network_root,
            correction_rows=neutral_cell_rows,
            variant=variant,
            force=args.force,
            mode_choice_modes=args.mode_choice_modes,
        )

    write_csv(DEPLOYMENT_CORRECTION_TABLE, neutral_rows)
    print(f"D3 feedback-neutral deployment correction table written to {DEPLOYMENT_CORRECTION_TABLE}")


def runtime_suffix_for(cell: str) -> str:
    return f"sumo_eco_protected_traci_v1_{cell}_{RUNTIME_TAG}"


def neutralize_row(row: dict[str, str], runtime_suffix: str) -> dict[str, str]:
    neutral = dict(row)
    neutral["feedback_id"] = "sumo_traci_protected_d3_feedback_neutral_deployment_corrections_v1"
    neutral["target_variant"] = "B3_D3_feedback_neutral_deployment"
    neutral["target_runtime_suffix"] = runtime_suffix
    neutral["deployment_package"] = "D3_integrated_feedback_neutral_deployment_mvp"
    neutral["original_freespeed_factor"] = row["freespeed_factor"]
    neutral["original_capacity_factor"] = row["capacity_factor"]
    neutral["original_added_freeflow_penalty_s"] = row["added_freeflow_penalty_s"]
    neutral["freespeed_factor"] = "1.000000"
    neutral["capacity_factor"] = "1.000000"
    neutral["corrected_freeflow_travel_time_s"] = row["base_freeflow_travel_time_s"]
    neutral["added_freeflow_penalty_s"] = "0.000000"
    neutral["cost_neutrality_action"] = "network_cost_neutralized_to_baseline"
    neutral["demand_management_action"] = "car_demand_cap_via_mode_choice_modes"
    neutral["note"] = (
        "Concrete D3 deployment MVP: keep TraCI protected SUMO micro signal for AMF; "
        "neutralize MATSim network-cost feedback and cap car-demand attraction through deployment constraints."
    )
    return neutral


def write_deployment_variant(
    network_root: ET.Element,
    correction_rows: list[dict[str, str]],
    variant: behavior.RuntimeVariant,
    force: bool,
    mode_choice_modes: str,
) -> None:
    runtime = SCENARIO / "runtime" / variant.runtime_dir
    expected_outputs = [
        runtime / "network.xml",
        runtime / "plans.xml",
        runtime / "config.xml",
        runtime / "runtime_manifest.md",
    ]
    existing = [path for path in expected_outputs if path.exists()]
    if existing and not force:
        formatted = "\n".join(f"  {path}" for path in existing)
        raise SystemExit(f"Runtime files already exist. Use --force to overwrite:\n{formatted}")

    runtime.mkdir(parents=True, exist_ok=True)
    behavior.write_xml(
        runtime / "network.xml",
        ET.fromstring(ET.tostring(network_root, encoding="unicode")),
        '<!DOCTYPE network SYSTEM "http://www.matsim.org/files/dtd/network_v2.dtd">',
    )
    mode_counts = write_demand_managed_plans(runtime, variant)
    behavior.write_config(runtime, variant, RUN_ROOT)
    apply_demand_management_config(runtime / "config.xml", mode_choice_modes)
    behavior.write_manifest(runtime, variant, RUN_ROOT, mode_counts)
    append_deployment_manifest(runtime, variant, correction_rows, mode_choice_modes)
    print(f"{variant.variant_id}: D3 deployment runtime files written to {runtime}")


def write_demand_managed_plans(runtime: Path, variant: behavior.RuntimeVariant) -> dict[str, int]:
    source_root = ET.parse(SCENARIO / "inputs" / "population.xml").getroot()
    plans = ET.Element("plans", {"name": f"synthetic_high_density_grid_v1_{variant.variant_id}_d3_deployment"})
    mode_counts = {"car": 0, "pt": 0, "walk": 0}

    for source_person in source_root.findall("./person"):
        source_plan = source_person.find("./plan")
        if source_plan is None:
            continue
        initial_mode = source_person.get("initial_mode", "car")
        runtime_mode = behavior.MODE_MAP.get(initial_mode, "walk")
        mode_counts[runtime_mode] = mode_counts.get(runtime_mode, 0) + 1
        person = ET.SubElement(
            plans,
            "person",
            {
                "id": source_person.attrib["id"],
                "car_avail": "always" if runtime_mode == "car" else "never",
            },
        )
        plan = ET.SubElement(person, "plan", {"selected": "yes"})
        for child in source_plan:
            if child.tag == "act":
                attrs = {
                    "type": child.attrib["type"],
                    "x": child.attrib["x"],
                    "y": child.attrib["y"],
                }
                if "end_time" in child.attrib:
                    attrs["end_time"] = child.attrib["end_time"]
                ET.SubElement(plan, "act", attrs)
            elif child.tag == "leg":
                ET.SubElement(plan, "leg", {"mode": runtime_mode})

    behavior.write_xml(
        runtime / "plans.xml",
        plans,
        '<!DOCTYPE plans SYSTEM "http://www.matsim.org/files/dtd/plans_v4.dtd">',
    )
    return mode_counts


def apply_demand_management_config(config_path: Path, mode_choice_modes: str) -> None:
    tree = ET.parse(config_path)
    root = tree.getroot()
    subtour = root.find("./module[@name='subtourModeChoice']")
    if subtour is None:
        raise SystemExit(f"Missing subtourModeChoice module in {config_path}")
    set_param(subtour, "considerCarAvailability", "true")
    set_param(subtour, "modes", mode_choice_modes)
    set_param(subtour, "probaForRandomSingleTripMode", "0.10")
    behavior.write_xml(
        config_path,
        root,
        '<!DOCTYPE config SYSTEM "http://www.matsim.org/files/dtd/config_v2.dtd">',
    )


def set_param(module: ET.Element, name: str, value: str) -> None:
    param = module.find(f"./param[@name='{name}']")
    if param is None:
        ET.SubElement(module, "param", {"name": name, "value": value})
    else:
        param.set("value", value)


def append_deployment_manifest(
    runtime: Path,
    variant: behavior.RuntimeVariant,
    correction_rows: list[dict[str, str]],
    mode_choice_modes: str,
) -> None:
    manifest = runtime / "runtime_manifest.md"
    text = manifest.read_text(encoding="utf-8")
    original_factors = [float(row["original_freespeed_factor"]) for row in correction_rows]
    text += "\nD3 feedback-neutral deployment package:\n\n"
    text += "- Deployment label: `D3_integrated_feedback_neutral_deployment_mvp`\n"
    text += "- SUMO micro signal: TraCI `protected_traci_v1` retained for AMF comparison.\n"
    text += "- MATSim network package: cost-neutral network, with freespeed/capacity factors set to 1.0 in the runtime network.\n"
    text += f"- Original TraCI feedback links neutralized: {len(correction_rows)}\n"
    text += (
        f"- Original freespeed factor min/mean/max before neutralization: "
        f"{min(original_factors):.3f}/{sum(original_factors) / len(original_factors):.3f}/{max(original_factors):.3f}\n"
    )
    text += "- Demand-management package: non-car initial agents have `car_avail=never`; subtour mode choice respects car availability.\n"
    text += f"- Subtour mode-choice innovation modes: `{mode_choice_modes}`\n"
    text += "- Interpretation: concrete deployment package, not a vehicle-controller-only result.\n"
    text += f"- Output variant: `{variant.output_dir}`\n"
    manifest.write_text(text, encoding="utf-8")


def parse_set(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
