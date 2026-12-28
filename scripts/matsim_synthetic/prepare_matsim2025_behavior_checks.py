"""Prepare MATSim-2025 runtime configs for synthetic behavior variants."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
RUN_ROOT = ROOT / "05_experiment_runs" / "phase2_matsim_synthetic_smoke" / "runs"


MODE_MAP = {
    "car": "car",
    "pt": "pt",
    "walk_bike": "walk",
}


@dataclass(frozen=True)
class RuntimeVariant:
    variant_id: str
    runtime_dir: str
    output_dir: str
    label: str
    iterations: int
    strategy_weights: tuple[tuple[str, float], ...]
    max_plan_memory_size: int = 5
    enable_time_mutation: bool = False
    enable_mode_choice: bool = False


VARIANTS = {
    "B0": RuntimeVariant(
        variant_id="B0_no_feedback",
        runtime_dir="matsim_2025_B0_no_feedback_check",
        output_dir="B0_no_feedback_3it",
        label="no behavior replanning",
        iterations=3,
        strategy_weights=(("KeepLastSelected", 1.0),),
        max_plan_memory_size=1,
    ),
    "B1": RuntimeVariant(
        variant_id="B1_route_only",
        runtime_dir="matsim_2025_B1_route_only_check",
        output_dir="B1_route_only_3it",
        label="route choice only",
        iterations=3,
        strategy_weights=(("ChangeExpBeta", 0.8), ("ReRoute", 0.2)),
    ),
    "B2": RuntimeVariant(
        variant_id="B2_route_departure",
        runtime_dir="matsim_2025_B2_route_departure_check",
        output_dir="B2_route_departure_3it",
        label="route choice plus departure-time mutation",
        iterations=3,
        strategy_weights=(
            ("ChangeExpBeta", 0.7),
            ("ReRoute", 0.15),
            ("TimeAllocationMutator_ReRoute", 0.15),
        ),
        enable_time_mutation=True,
    ),
    "B3": RuntimeVariant(
        variant_id="B3_full_behavior",
        runtime_dir="matsim_2025_B3_full_behavior_check",
        output_dir="B3_full_behavior_3it",
        label="route, departure-time and mode choice",
        iterations=3,
        strategy_weights=(
            ("ChangeExpBeta", 0.55),
            ("ReRoute", 0.1),
            ("TimeAllocationMutator_ReRoute", 0.15),
            ("SubtourModeChoice", 0.2),
        ),
        enable_time_mutation=True,
        enable_mode_choice=True,
    ),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--variant",
        choices=[*VARIANTS.keys(), "all"],
        default="all",
        help="Runtime behavior variant to generate.",
    )
    parser.add_argument("--force", action="store_true", help="Overwrite existing runtime files.")
    parser.add_argument(
        "--iterations",
        type=int,
        default=None,
        help="Override lastIteration for all selected variants.",
    )
    parser.add_argument(
        "--runtime-suffix",
        default="",
        help="Generate runtime/output names as matsim_2025_<variant_id>_<suffix>.",
    )
    parser.add_argument(
        "--run-root",
        default=str(RUN_ROOT.relative_to(ROOT)),
        help="Root directory for MATSim output directories, relative to the project root unless absolute.",
    )
    args = parser.parse_args()

    run_root = rooted_path(args.run_root)
    selected = list(VARIANTS.values()) if args.variant == "all" else [VARIANTS[args.variant]]
    for variant in selected:
        write_variant(
            build_variant(variant, args.iterations, args.runtime_suffix),
            run_root=run_root,
            force=args.force,
        )


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def build_variant(
    variant: RuntimeVariant,
    iterations: int | None,
    runtime_suffix: str,
) -> RuntimeVariant:
    updates: dict[str, object] = {}
    if iterations is not None:
        updates["iterations"] = iterations
    if runtime_suffix:
        updates["runtime_dir"] = f"matsim_2025_{variant.variant_id}_{runtime_suffix}"
        updates["output_dir"] = f"{variant.variant_id}_{runtime_suffix}"
    return replace(variant, **updates)


def write_variant(variant: RuntimeVariant, run_root: Path, force: bool) -> None:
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
        raise SystemExit(
            f"Runtime files already exist for {variant.variant_id}. Use --force to overwrite:\n"
            + formatted
        )

    runtime.mkdir(parents=True, exist_ok=True)
    write_network(runtime)
    mode_counts = write_plans(runtime, variant)
    write_config(runtime, variant, run_root)
    write_manifest(runtime, variant, run_root, mode_counts)

    print(f"{variant.variant_id}: runtime files written to {runtime}")
    for key, value in mode_counts.items():
        print(f"  {key}: {value}")


def write_network(runtime: Path) -> None:
    root = ET.parse(SCENARIO / "inputs" / "network.xml").getroot()
    write_xml(
        runtime / "network.xml",
        root,
        '<!DOCTYPE network SYSTEM "http://www.matsim.org/files/dtd/network_v2.dtd">',
    )


def write_plans(runtime: Path, variant: RuntimeVariant) -> dict[str, int]:
    source_root = ET.parse(SCENARIO / "inputs" / "population.xml").getroot()
    plans = ET.Element("plans", {"name": f"synthetic_high_density_grid_v1_{variant.variant_id}"})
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
        runtime / "plans.xml",
        plans,
        '<!DOCTYPE plans SYSTEM "http://www.matsim.org/files/dtd/plans_v4.dtd">',
    )
    return mode_counts


def write_config(runtime: Path, variant: RuntimeVariant, run_root: Path) -> None:
    config = ET.Element("config")

    module(config, "global", {"coordinateSystem": "EPSG:3857", "randomSeed": "251920"})
    module(config, "network", {"inputNetworkFile": "network.xml"})
    module(config, "plans", {"inputPlansFile": "plans.xml"})
    module(
        config,
        "controller",
        {
            "outputDirectory": (run_root / variant.output_dir).relative_to(ROOT).as_posix(),
            "firstIteration": "0",
            "lastIteration": str(variant.iterations),
            "overwriteFiles": "deleteDirectoryIfExists",
            "createGraphsInterval": "0",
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
    write_scoring(config)
    write_routing(config)
    write_replanning(config, variant)
    if variant.enable_time_mutation:
        module(
            config,
            "timeAllocationMutator",
            {
                "latestActivityEndTime": "86400.0",
                "mutateAroundInitialEndTimeOnly": "false",
                "mutationAffectsDuration": "true",
                "mutationRange": "1800.0",
                "mutationRangeStep": "1.0",
            },
        )
    if variant.enable_mode_choice:
        module(
            config,
            "subtourModeChoice",
            {
                "behavior": "fromSpecifiedModesToSpecifiedModes",
                "chainBasedModes": "car",
                "considerCarAvailability": "false",
                "coordDistance": "0.0",
                "modes": "car,pt,walk",
                "probaForRandomSingleTripMode": "0.25",
            },
        )

    write_xml(
        runtime / "config.xml",
        config,
        '<!DOCTYPE config SYSTEM "http://www.matsim.org/files/dtd/config_v2.dtd">',
    )


def write_scoring(config: ET.Element) -> None:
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
            "openingTime": "08:00:00",
            "closingTime": "18:00:00",
        },
    )


def write_routing(config: ET.Element) -> None:
    routing = ET.SubElement(config, "module", {"name": "routing"})
    add_param(routing, "networkModes", "car")
    add_param(routing, "clearDefaultTeleportedModeParams", "true")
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


def write_replanning(config: ET.Element, variant: RuntimeVariant) -> None:
    replanning = ET.SubElement(config, "module", {"name": "replanning"})
    add_param(replanning, "maxAgentPlanMemorySize", str(variant.max_plan_memory_size))
    add_param(replanning, "fractionOfIterationsToDisableInnovation", "1.0")
    for strategy_name, weight in variant.strategy_weights:
        parameter_set(
            replanning,
            "strategysettings",
            {
                "strategyName": strategy_name,
                "weight": f"{weight:.2f}",
            },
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


def write_xml(path: Path, root: ET.Element, doctype: str) -> None:
    ET.indent(ET.ElementTree(root), space="  ")
    body = ET.tostring(root, encoding="unicode")
    path.write_text(f'<?xml version="1.0" encoding="utf-8"?>\n{doctype}\n{body}\n', encoding="utf-8")


def write_manifest(
    runtime: Path,
    variant: RuntimeVariant,
    run_root: Path,
    mode_counts: dict[str, int],
) -> None:
    lines = [
        f"# MATSim 2025 {variant.variant_id} Runtime Config",
        "",
        "Status: generated for a synthetic behavior run.",
        "",
        f"Behavior layer: {variant.label}",
        f"Iterations: 0-{variant.iterations}",
        "",
        "Strategies:",
        "",
    ]
    for strategy_name, weight in variant.strategy_weights:
        lines.append(f"- {strategy_name}: {weight:.2f}")
    lines.extend(
        [
            "",
            "Mode counts in initial plans:",
            "",
        ]
    )
    for key, value in mode_counts.items():
        lines.append(f"- {key}: {value}")
    lines.extend(
        [
            "",
            "Important limitations:",
            "",
            "- This is still a runtime check, not a calibrated behavior experiment.",
            "- `pt` is teleported; no transit schedule is claimed.",
            "- Opening and closing times are added only to make departure-time mutation identifiable.",
            "",
            "Expected output directory:",
            "",
            f"- `{(run_root / variant.output_dir).relative_to(ROOT).as_posix()}`",
        ]
    )
    (runtime / "runtime_manifest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
