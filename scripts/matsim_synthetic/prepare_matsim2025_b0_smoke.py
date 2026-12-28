"""Prepare a MATSim-2025 runtime smoke-test copy of the synthetic B0 scenario."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
RUNTIME = SCENARIO / "runtime" / "matsim_2025_B0_smoke"
OUTPUT_DIR = ROOT / "05_experiment_runs" / "phase2_matsim_synthetic_smoke" / "runs" / "B0_0it"


MODE_MAP = {
    "car": "car",
    "pt": "pt",
    "walk_bike": "walk",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Overwrite existing runtime files.")
    args = parser.parse_args()

    expected_outputs = [
        RUNTIME / "network.xml",
        RUNTIME / "plans.xml",
        RUNTIME / "config.xml",
        RUNTIME / "runtime_manifest.md",
    ]
    existing = [path for path in expected_outputs if path.exists()]
    if existing and not args.force:
        formatted = "\n".join(f"  {path}" for path in existing)
        raise SystemExit("Runtime smoke files already exist. Use --force to overwrite:\n" + formatted)

    RUNTIME.mkdir(parents=True, exist_ok=True)
    write_network_runtime_copy()
    mode_counts = write_plans_runtime_copy()
    write_config_runtime_copy()
    write_manifest(mode_counts)

    print(f"Runtime smoke files written to {RUNTIME}")
    for key, value in mode_counts.items():
        print(f"{key}: {value}")


def write_network_runtime_copy() -> None:
    root = ET.parse(SCENARIO / "inputs" / "network.xml").getroot()
    write_xml(
        RUNTIME / "network.xml",
        root,
        '<!DOCTYPE network SYSTEM "http://www.matsim.org/files/dtd/network_v2.dtd">',
    )


def write_plans_runtime_copy() -> dict[str, int]:
    source_root = ET.parse(SCENARIO / "inputs" / "population.xml").getroot()
    plans = ET.Element("plans", {"name": "synthetic_high_density_grid_v1_B0_smoke"})
    mode_counts = {"car": 0, "pt": 0, "walk": 0}

    for source_person in source_root.findall("./person"):
        source_plan = source_person.find("./plan")
        if source_plan is None:
            continue

        initial_mode = source_person.get("initial_mode", "car")
        runtime_mode = MODE_MAP.get(initial_mode, "walk")
        mode_counts[runtime_mode] = mode_counts.get(runtime_mode, 0) + 1

        person = ET.SubElement(
            plans,
            "person",
            {
                "id": source_person.attrib["id"],
                "car_avail": source_person.get("car_availability", "sometimes"),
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

    write_xml(
        RUNTIME / "plans.xml",
        plans,
        '<!DOCTYPE plans SYSTEM "http://www.matsim.org/files/dtd/plans_v4.dtd">',
    )
    return mode_counts


def write_config_runtime_copy() -> None:
    config = ET.Element("config")

    module(config, "global", {"coordinateSystem": "EPSG:3857", "randomSeed": "251920"})
    module(
        config,
        "network",
        {"inputNetworkFile": "network.xml"},
    )
    module(
        config,
        "plans",
        {"inputPlansFile": "plans.xml"},
    )
    module(
        config,
        "controller",
        {
            "outputDirectory": relative_from_root(OUTPUT_DIR),
            "firstIteration": "0",
            "lastIteration": "0",
            "overwriteFiles": "deleteDirectoryIfExists",
        },
    )
    module(
        config,
        "qsim",
        {
            "startTime": "00:00:00",
            "endTime": "24:00:00",
            "flowCapacityFactor": "1.0",
            "storageCapacityFactor": "1.0",
        },
    )

    scoring = ET.SubElement(config, "module", {"name": "scoring"})
    parameter_set(
        scoring,
        "activityParams",
        {
            "activityType": "home",
            "typicalDuration": "12:00:00",
        },
    )
    parameter_set(
        scoring,
        "activityParams",
        {
            "activityType": "work",
            "typicalDuration": "08:00:00",
        },
    )

    routing = ET.SubElement(config, "module", {"name": "routing"})
    add_param(routing, "networkModes", "car")
    parameter_set(
        routing,
        "teleportedModeParameters",
        {
            "mode": "pt",
            "teleportedModeSpeed": "6.0",
        },
    )
    parameter_set(
        routing,
        "teleportedModeParameters",
        {
            "mode": "walk",
            "teleportedModeSpeed": "1.34",
        },
    )

    strategy = ET.SubElement(config, "module", {"name": "replanning"})
    add_param(strategy, "maxAgentPlanMemorySize", "1")
    parameter_set(
        strategy,
        "strategysettings",
        {
            "strategyName": "KeepLastSelected",
            "weight": "1.0",
        },
    )

    write_xml(
        RUNTIME / "config.xml",
        config,
        '<!DOCTYPE config SYSTEM "http://www.matsim.org/files/dtd/config_v2.dtd">',
    )


def module(parent: ET.Element, name: str, params: dict[str, str]) -> ET.Element:
    element = ET.SubElement(parent, "module", {"name": name})
    for key, value in params.items():
        add_param(element, key, value)
    return element


def parameter_set(parent: ET.Element, set_type: str, params: dict[str, str]) -> ET.Element:
    element = ET.SubElement(parent, "parameterset", {"type": set_type})
    for key, value in params.items():
        add_param(element, key, value)
    return element


def add_param(parent: ET.Element, name: str, value: str) -> None:
    ET.SubElement(parent, "param", {"name": name, "value": value})


def relative_from_runtime(path: Path) -> str:
    return os.path.relpath(path, RUNTIME).replace("\\", "/")


def relative_from_root(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def write_xml(path: Path, root: ET.Element, doctype: str) -> None:
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    body = ET.tostring(root, encoding="unicode")
    path.write_text(f'<?xml version="1.0" encoding="utf-8"?>\n{doctype}\n{body}\n', encoding="utf-8")


def write_manifest(mode_counts: dict[str, int]) -> None:
    lines = [
        "# MATSim 2025 B0 Smoke Runtime Copy",
        "",
        "Status: generated runtime-validation copy for a zero-iteration MATSim smoke test.",
        "",
        "Source scenario:",
        "",
        "- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/inputs/network.xml`",
        "- `04_simulation_assets/matsim/synthetic_high_density_grid_v1/inputs/population.xml`",
        "",
        "Runtime changes:",
        "",
        "- Added MATSim DTD declarations required by the MATSim 2025 XML readers.",
        "- Converted root `population` to MATSim `plans`.",
        "- Removed design-only person/activity attributes from plans.",
        "- Mapped `walk_bike` to MATSim runtime mode `walk`.",
        "- Kept `pt` as a teleported mode for smoke validation; no transit schedule is claimed.",
        "- Set controller to iteration `0` only.",
        "",
        "Mode counts:",
        "",
    ]
    for key, value in mode_counts.items():
        lines.append(f"- {key}: {value}")
    lines.extend(
        [
            "",
            "Expected output directory:",
            "",
            "- `05_experiment_runs/phase2_matsim_synthetic_smoke/runs/B0_0it`",
            "",
            "This runtime copy is not the final behavior-feedback configuration.",
        ]
    )
    (RUNTIME / "runtime_manifest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
