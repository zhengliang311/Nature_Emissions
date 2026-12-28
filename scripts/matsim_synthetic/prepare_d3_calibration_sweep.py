"""Prepare a quantitative D3 deployment-boundary calibration sweep.

The sweep relaxes the strict D3 deployment MVP into two explicit guard
dimensions:

- route_guard: fraction of SUMO-derived network side effect neutralized.
  0 keeps the original TraCI protected MATSim network correction, 1 fully
  neutralizes the correction to baseline.
- demand_guard: fraction of initially non-car agents covered by an
  induced-demand guard. Guarded non-car agents get car_avail=never;
  unguarded agents remain allowed to choose car.

This creates a measurable deployment envelope instead of a qualitative policy
label.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path
from xml.etree import ElementTree as ET

import prepare_d3_feedback_neutral_deployment as strict_d3
import prepare_matsim2025_behavior_checks as behavior
import prepare_sumo_derived_feedback_mvp as reinject


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
RUN_ROOT = PHASE3 / "runs"
SOURCE_CORRECTION_TABLE = (
    PHASE3 / "feedback_tables" / "sumo_traci_protected_behavior_attribution_corrections_v1.csv"
)
CALIBRATION_CORRECTION_TABLE = (
    PHASE3 / "feedback_tables" / "sumo_traci_protected_d3_calibration_corrections_v1.csv"
)
CALIBRATION_MANIFEST = PHASE3 / "d3_feedback_neutral_calibration_sweep_v1" / "d3_calibration_manifest.csv"

DEFAULT_CELLS = ("d2_b7p0", "d3_b5p0", "d4_b3p5")
DEFAULT_ROUTE_GUARDS = (0.0, 0.25, 0.5, 0.75, 1.0)
DEFAULT_DEMAND_GUARDS = (0.0, 0.25, 0.5, 0.75, 1.0)
DEFAULT_SEEDS = (251920,)
RUNTIME_TAG = "d3_calibration_v1_20it"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", default=",".join(DEFAULT_CELLS))
    parser.add_argument("--route-guards", default=",".join(fmt_level(value) for value in DEFAULT_ROUTE_GUARDS))
    parser.add_argument("--demand-guards", default=",".join(fmt_level(value) for value in DEFAULT_DEMAND_GUARDS))
    parser.add_argument("--seeds", default=",".join(str(value) for value in DEFAULT_SEEDS))
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--runtime-tag", default=RUNTIME_TAG)
    parser.add_argument("--manifest", default=str(CALIBRATION_MANIFEST.relative_to(ROOT)))
    parser.add_argument("--correction-table", default=str(CALIBRATION_CORRECTION_TABLE.relative_to(ROOT)))
    parser.add_argument("--append", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    cells = sorted(parse_set(args.cells))
    route_guards = parse_levels(args.route_guards)
    demand_guards = parse_levels(args.demand_guards)
    seeds = parse_ints(args.seeds)
    manifest_path = rooted_path(args.manifest)
    correction_table = rooted_path(args.correction_table)
    include_seed_in_runtime = len(seeds) > 1
    network_root = ET.parse(SCENARIO / "inputs" / "network.xml").getroot()
    source_rows = [
        row
        for row in read_csv(SOURCE_CORRECTION_TABLE)
        if row["target_variant"] == "B3" and row["sweep_cell_id"] in cells
    ]
    if not source_rows:
        raise SystemExit("No B3 TraCI protected correction rows selected.")

    all_correction_rows: list[dict[str, str]] = []
    manifest_rows: list[dict[str, str]] = []
    for cell in cells:
        cell_rows = [row for row in source_rows if row["sweep_cell_id"] == cell]
        if not cell_rows:
            raise SystemExit(f"No TraCI protected correction rows for {cell}")
        for route_guard in route_guards:
            for demand_guard in demand_guards:
                for seed in seeds:
                    runtime_suffix = runtime_suffix_for(
                        cell,
                        route_guard,
                        demand_guard,
                        seed=seed if include_seed_in_runtime else None,
                        runtime_tag=args.runtime_tag,
                    )
                    correction_rows = [
                        calibrate_correction_row(row, runtime_suffix, route_guard, demand_guard, seed)
                        for row in cell_rows
                    ]
                    all_correction_rows.extend(correction_rows)

                    variant = behavior.build_variant(behavior.VARIANTS["B3"], args.iterations, runtime_suffix)
                    mode_counts = write_calibration_variant(
                        network_root=network_root,
                        correction_rows=correction_rows,
                        variant=variant,
                        force=args.force,
                        route_guard=route_guard,
                        demand_guard=demand_guard,
                        random_seed=seed,
                    )
                    manifest_rows.append(
                        {
                            "sweep_cell_id": cell,
                            "route_guard": fmt_level(route_guard),
                            "demand_guard": fmt_level(demand_guard),
                            "random_seed": str(seed),
                            "runtime_suffix": runtime_suffix,
                            "runtime_dir": variant.runtime_dir,
                            "output_dir": variant.output_dir,
                            "iterations": str(args.iterations),
                            "initial_car_agents": str(mode_counts["car"]),
                            "initial_pt_agents": str(mode_counts["pt"]),
                            "initial_walk_agents": str(mode_counts["walk"]),
                            "guarded_noncar_agents": str(mode_counts["guarded_noncar"]),
                            "unguarded_noncar_agents": str(mode_counts["unguarded_noncar"]),
                            "deployment_family": "D3_mild_neutral_calibration",
                        }
                    )

    if args.append:
        all_correction_rows = merge_rows(read_csv(correction_table), all_correction_rows, "target_runtime_suffix", "matsim_link_id")
        manifest_rows = merge_rows(read_csv(manifest_path), manifest_rows, "runtime_dir")
    write_csv(correction_table, all_correction_rows)
    write_csv(manifest_path, manifest_rows)
    print(f"D3 calibration correction table written to {correction_table}")
    print(f"D3 calibration manifest written to {manifest_path}")


def runtime_suffix_for(
    cell: str,
    route_guard: float,
    demand_guard: float,
    seed: int | None = None,
    runtime_tag: str = RUNTIME_TAG,
) -> str:
    seed_part = f"_s{seed}" if seed is not None else ""
    return (
        f"sumo_eco_protected_traci_v1_{cell}_"
        f"rg{level_code(route_guard)}_dg{level_code(demand_guard)}{seed_part}_{runtime_tag}"
    )


def calibrate_correction_row(
    row: dict[str, str],
    runtime_suffix: str,
    route_guard: float,
    demand_guard: float,
    random_seed: int,
) -> dict[str, str]:
    base_tt = float(row["base_freeflow_travel_time_s"])
    original_freespeed_factor = float(row["freespeed_factor"])
    original_capacity_factor = float(row.get("capacity_factor", "1.0"))
    freespeed_factor = interpolate_to_neutral(original_freespeed_factor, route_guard)
    capacity_factor = interpolate_to_neutral(original_capacity_factor, route_guard)
    corrected_tt = base_tt / freespeed_factor if freespeed_factor > 0 else base_tt

    calibrated = dict(row)
    calibrated["feedback_id"] = "sumo_traci_protected_d3_calibration_corrections_v1"
    calibrated["target_variant"] = "B3_D3_calibration"
    calibrated["target_runtime_suffix"] = runtime_suffix
    calibrated["deployment_package"] = "D3_mild_neutral_calibration"
    calibrated["route_guard"] = fmt_level(route_guard)
    calibrated["demand_guard"] = fmt_level(demand_guard)
    calibrated["random_seed"] = str(random_seed)
    calibrated["original_freespeed_factor"] = row["freespeed_factor"]
    calibrated["original_capacity_factor"] = row["capacity_factor"]
    calibrated["original_added_freeflow_penalty_s"] = row["added_freeflow_penalty_s"]
    calibrated["freespeed_factor"] = behavior_fmt(freespeed_factor)
    calibrated["capacity_factor"] = behavior_fmt(capacity_factor)
    calibrated["corrected_freeflow_travel_time_s"] = behavior_fmt(corrected_tt)
    calibrated["added_freeflow_penalty_s"] = behavior_fmt(corrected_tt - base_tt)
    calibrated["cost_neutrality_action"] = f"route_side_effect_neutralized_fraction_{fmt_level(route_guard)}"
    calibrated["demand_management_action"] = f"noncar_induced_demand_guard_fraction_{fmt_level(demand_guard)}"
    calibrated["note"] = (
        "D3 calibration sweep: interpolate TraCI protected network correction toward baseline "
        "and apply a fractional induced-demand guard to initially non-car agents."
    )
    return calibrated


def interpolate_to_neutral(original_factor: float, guard: float) -> float:
    guard = min(1.0, max(0.0, guard))
    return min(1.0, max(0.01, original_factor + guard * (1.0 - original_factor)))


def write_calibration_variant(
    network_root: ET.Element,
    correction_rows: list[dict[str, str]],
    variant: behavior.RuntimeVariant,
    force: bool,
    route_guard: float,
    demand_guard: float,
    random_seed: int,
) -> dict[str, int]:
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
    reinject.write_corrected_network(network_root, correction_rows, runtime / "network.xml")
    mode_counts = write_calibration_plans(runtime, variant, demand_guard, random_seed)
    behavior.write_config(runtime, variant, RUN_ROOT)
    apply_random_seed_config(runtime / "config.xml", random_seed)
    strict_d3.apply_demand_management_config(runtime / "config.xml", "car,pt,walk")
    behavior.write_manifest(runtime, variant, RUN_ROOT, mode_counts)
    append_calibration_manifest(runtime, variant, correction_rows, route_guard, demand_guard, random_seed, mode_counts)
    print(
        f"{variant.variant_id}: D3 calibration runtime written to {runtime} "
        f"(route_guard={fmt_level(route_guard)}, demand_guard={fmt_level(demand_guard)})"
    )
    return mode_counts


def write_calibration_plans(
    runtime: Path,
    variant: behavior.RuntimeVariant,
    demand_guard: float,
    random_seed: int,
) -> dict[str, int]:
    source_root = ET.parse(SCENARIO / "inputs" / "population.xml").getroot()
    plans = ET.Element("plans", {"name": f"synthetic_high_density_grid_v1_{variant.variant_id}_d3_calibration"})
    mode_counts = {
        "car": 0,
        "pt": 0,
        "walk": 0,
        "guarded_noncar": 0,
        "unguarded_noncar": 0,
    }

    for source_person in source_root.findall("./person"):
        source_plan = source_person.find("./plan")
        if source_plan is None:
            continue

        initial_mode = source_person.get("initial_mode", "car")
        runtime_mode = behavior.MODE_MAP.get(initial_mode, "walk")
        mode_counts[runtime_mode] = mode_counts.get(runtime_mode, 0) + 1
        initial_car = runtime_mode == "car"
        guarded_noncar = (not initial_car) and is_guarded(source_person.attrib["id"], demand_guard, random_seed)
        if initial_car:
            car_avail = "always"
        elif guarded_noncar:
            car_avail = "never"
            mode_counts["guarded_noncar"] += 1
        else:
            car_avail = "always"
            mode_counts["unguarded_noncar"] += 1

        person = ET.SubElement(
            plans,
            "person",
            {
                "id": source_person.attrib["id"],
                "car_avail": car_avail,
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


def is_guarded(person_id: str, demand_guard: float, random_seed: int) -> bool:
    if demand_guard <= 0:
        return False
    if demand_guard >= 1:
        return True
    digest = hashlib.sha1(f"{person_id}:{random_seed}".encode("utf-8")).hexdigest()
    value = int(digest[:12], 16) / float(0xFFFFFFFFFFFF)
    return value < demand_guard


def apply_random_seed_config(config_path: Path, random_seed: int) -> None:
    tree = ET.parse(config_path)
    root = tree.getroot()
    global_module = root.find("./module[@name='global']")
    if global_module is None:
        raise SystemExit(f"Missing global module in {config_path}")
    strict_d3.set_param(global_module, "randomSeed", str(random_seed))
    behavior.write_xml(
        config_path,
        root,
        '<!DOCTYPE config SYSTEM "http://www.matsim.org/files/dtd/config_v2.dtd">',
    )


def append_calibration_manifest(
    runtime: Path,
    variant: behavior.RuntimeVariant,
    correction_rows: list[dict[str, str]],
    route_guard: float,
    demand_guard: float,
    random_seed: int,
    mode_counts: dict[str, int],
) -> None:
    original_factors = [float(row["original_freespeed_factor"]) for row in correction_rows]
    calibrated_factors = [float(row["freespeed_factor"]) for row in correction_rows]
    manifest = runtime / "runtime_manifest.md"
    text = manifest.read_text(encoding="utf-8")
    text += "\nD3 mild/neutral calibration package:\n\n"
    text += "- Deployment label: `D3_mild_neutral_calibration`\n"
    text += f"- Route guard: `{fmt_level(route_guard)}`\n"
    text += f"- Demand guard: `{fmt_level(demand_guard)}`\n"
    text += f"- Random seed: `{random_seed}`\n"
    text += "- SUMO micro signal: TraCI `protected_traci_v1` retained for AMF comparison.\n"
    text += "- Network package: TraCI protected correction interpolated toward baseline according to `route_guard`.\n"
    text += (
        f"- Original freespeed factor min/mean/max: "
        f"{min(original_factors):.3f}/{sum(original_factors) / len(original_factors):.3f}/{max(original_factors):.3f}\n"
    )
    text += (
        f"- Calibrated freespeed factor min/mean/max: "
        f"{min(calibrated_factors):.3f}/{sum(calibrated_factors) / len(calibrated_factors):.3f}/{max(calibrated_factors):.3f}\n"
    )
    text += "- Demand package: a deterministic fraction of initially non-car agents is assigned `car_avail=never`.\n"
    text += f"- Guarded non-car agents: {mode_counts['guarded_noncar']}\n"
    text += f"- Unguarded non-car agents: {mode_counts['unguarded_noncar']}\n"
    text += "- Interpretation: quantitative deployment-boundary calibration, not a vehicle-controller-only result.\n"
    text += f"- Output variant: `{variant.output_dir}`\n"
    manifest.write_text(text, encoding="utf-8")


def parse_set(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def parse_ints(value: str) -> list[int]:
    return sorted({int(item.strip()) for item in value.split(",") if item.strip()})


def parse_levels(value: str) -> list[float]:
    levels = sorted({round(float(item.strip()), 4) for item in value.split(",") if item.strip()})
    bad = [level for level in levels if level < 0 or level > 1]
    if bad:
        raise SystemExit(f"Guard levels must be in [0, 1], got: {bad}")
    return levels


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def merge_rows(existing: list[dict[str, str]], new_rows: list[dict[str, str]], *keys: str) -> list[dict[str, str]]:
    merged: dict[tuple[str, ...], dict[str, str]] = {}
    for row in [*existing, *new_rows]:
        merged[tuple(row[key] for key in keys)] = row
    return sorted(merged.values(), key=lambda row: tuple(row[key] for key in keys))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def level_code(value: float) -> str:
    return fmt_level(value).replace(".", "p")


def fmt_level(value: float) -> str:
    return f"{value:.2f}"


def behavior_fmt(value: float) -> str:
    return f"{value:.6f}"


if __name__ == "__main__":
    main()
