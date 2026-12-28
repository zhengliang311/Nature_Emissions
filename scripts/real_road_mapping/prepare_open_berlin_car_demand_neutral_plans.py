from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import xml.etree.ElementTree as ET
from pathlib import Path

import run_open_berlin_b123_primary_correction as primary


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RUN_ROOT = (
    ROOT / "05_experiment_runs" / "phase3_open_berlin_panel_cpu1_b3_20it_v5_offline_inputs"
)
DEFAULT_RESULT_DIR = (
    ROOT / "05_experiment_runs" / "phase3_open_berlin_panel_cpu1_b3_20it_v5_car_demand_neutral_runtime"
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline-run-dir", type=Path, default=DEFAULT_RUN_ROOT / "B3_20it_uncorrected_baseline")
    parser.add_argument("--input-plans", type=Path)
    parser.add_argument("--baseline-trips", type=Path)
    parser.add_argument("--output-plans", type=Path)
    parser.add_argument("--result-dir", type=Path, default=DEFAULT_RESULT_DIR)
    parser.add_argument(
        "--guard-scope",
        choices=["person_baseline_zero_car"],
        default="person_baseline_zero_car",
        help=(
            "Runtime MVP policy boundary. Passenger persons with no baseline car trips are kept from "
            "being newly attracted to car by forcing carAvail=never and removing car-containing plan alternatives."
        ),
    )
    parser.add_argument("--keep-license", action="store_true")
    parser.add_argument(
        "--guard-fraction",
        type=float,
        default=1.0,
        help=(
            "Fraction of baseline-zero-car passenger persons to guard. Values below 1.0 implement "
            "a deterministic partial-compliance deployment boundary."
        ),
    )
    parser.add_argument(
        "--guard-seed",
        default="v5_partial_compliance_v1",
        help="Stable hash seed used to select guarded persons when --guard-fraction is below 1.0.",
    )
    args = parser.parse_args()
    if not 0.0 <= args.guard_fraction <= 1.0:
        raise SystemExit(f"--guard-fraction must be within [0, 1], got {args.guard_fraction}")

    result_dir = resolve(args.result_dir)
    result_dir.mkdir(parents=True, exist_ok=True)

    baseline_run_dir = resolve(args.baseline_run_dir)
    input_plans = resolve(args.input_plans) if args.input_plans else find_plans_file(baseline_run_dir)
    baseline_trips = resolve(args.baseline_trips) if args.baseline_trips else find_trips_file(baseline_run_dir)
    output_plans = (
        resolve(args.output_plans)
        if args.output_plans
        else result_dir / "guarded_inputs" / "berlin-v6.4.output_plans.car_demand_neutral.xml.gz"
    )

    if input_plans is None or not input_plans.exists():
        raise SystemExit(f"Missing input plans: {input_plans}")
    if baseline_trips is None or not baseline_trips.exists():
        raise SystemExit(f"Missing baseline trips: {baseline_trips}")

    baseline_car_users = load_baseline_car_users(baseline_trips)
    dtd = primary.extract_local_dtd_file(output_plans.parent / "dtd", "population_v6.dtd")
    summary = write_guarded_population(
        input_plans=input_plans,
        output_plans=output_plans,
        baseline_car_users=baseline_car_users,
        dtd_file=dtd,
        force_no_license=not args.keep_license,
        guard_fraction=args.guard_fraction,
        guard_seed=args.guard_seed,
    )
    summary.update(
        {
            "guard_scope": args.guard_scope,
            "requested_guard_fraction": fmt(args.guard_fraction),
            "guard_seed": args.guard_seed,
            "baseline_run_dir": rel(baseline_run_dir),
            "input_plans": rel(input_plans),
            "baseline_trips": rel(baseline_trips),
            "output_plans": rel(output_plans),
        }
    )

    write_csv(result_dir / "car_demand_neutral_guarded_plans_summary.csv", [summary])
    write_report(result_dir / "CAR_DEMAND_NEUTRAL_RUNTIME_INPUT_REPORT.md", summary)
    print(f"wrote={output_plans}")
    print(
        "guarded_persons={guarded_person_count} removed_car_plans={removed_car_plan_count} "
        "eligible_unguarded={eligible_unguarded_person_count} "
        "actual_guard_fraction={actual_guard_fraction}".format(**summary)
    )


def write_guarded_population(
    input_plans: Path,
    output_plans: Path,
    baseline_car_users: set[str],
    dtd_file: Path,
    force_no_license: bool,
    guard_fraction: float,
    guard_seed: str,
) -> dict[str, str]:
    output_plans.parent.mkdir(parents=True, exist_ok=True)
    stats = {
        "population_person_count": 0,
        "passenger_person_count": 0,
        "baseline_car_user_count": len(baseline_car_users),
        "eligible_baseline_zero_car_person_count": 0,
        "eligible_unguarded_person_count": 0,
        "guarded_person_count": 0,
        "guarded_persons_with_noncar_plan": 0,
        "guarded_persons_without_noncar_plan": 0,
        "removed_car_plan_count": 0,
        "forced_car_avail_never_count": 0,
        "forced_has_license_no_count": 0,
    }

    with open_text(input_plans, "rt") as src, open_text(output_plans, "wt") as dst:
        block: list[str] | None = None
        for line in src:
            stripped = line.lstrip()
            if block is None and stripped.startswith("<!DOCTYPE population"):
                dst.write(f'<!DOCTYPE population SYSTEM "{dtd_file.resolve().as_uri()}">\n')
                continue
            if block is None and stripped.startswith("<person "):
                block = [line]
                if "</person>" in line:
                    dst.write(
                        process_person_block(
                            "".join(block),
                            baseline_car_users,
                            stats,
                            force_no_license,
                            guard_fraction,
                            guard_seed,
                        )
                    )
                    block = None
                continue
            if block is not None:
                block.append(line)
                if stripped.startswith("</person>") or "</person>" in line:
                    dst.write(
                        process_person_block(
                            "".join(block),
                            baseline_car_users,
                            stats,
                            force_no_license,
                            guard_fraction,
                            guard_seed,
                        )
                    )
                    block = None
                continue
            dst.write(line)

        if block is not None:
            raise SystemExit("Input population ended inside a <person> block.")

    actual_fraction = (
        stats["guarded_person_count"] / stats["eligible_baseline_zero_car_person_count"]
        if stats["eligible_baseline_zero_car_person_count"]
        else 0.0
    )
    rows = {key: str(value) for key, value in stats.items()}
    rows["actual_guard_fraction"] = fmt(actual_fraction)
    return rows


def process_person_block(
    text: str,
    baseline_car_users: set[str],
    stats: dict[str, int],
    force_no_license: bool,
    guard_fraction: float,
    guard_seed: str,
) -> str:
    person = ET.fromstring(text)
    person_id = person.attrib["id"]
    stats["population_person_count"] += 1
    if direct_attribute(person, "subpopulation") != "person":
        return ET.tostring(person, encoding="unicode") + "\n"

    stats["passenger_person_count"] += 1
    if person_id in baseline_car_users:
        return ET.tostring(person, encoding="unicode") + "\n"

    stats["eligible_baseline_zero_car_person_count"] += 1
    if not should_guard_person(person_id, guard_fraction, guard_seed):
        stats["eligible_unguarded_person_count"] += 1
        return ET.tostring(person, encoding="unicode") + "\n"

    stats["guarded_person_count"] += 1
    set_direct_attribute(person, "carAvail", "java.lang.String", "never")
    stats["forced_car_avail_never_count"] += 1
    if force_no_license:
        set_direct_attribute(person, "hasLicense", "java.lang.String", "no")
        stats["forced_has_license_no_count"] += 1
    set_direct_attribute(person, "demandManagementGuard", "java.lang.String", "person_baseline_zero_car")

    plans = list(person.findall("plan"))
    non_car_plans = [plan for plan in plans if not plan_has_car(plan)]
    if non_car_plans:
        stats["guarded_persons_with_noncar_plan"] += 1
        selected_kept = False
        for plan in plans:
            if plan not in non_car_plans:
                person.remove(plan)
                stats["removed_car_plan_count"] += 1
            elif plan.attrib.get("selected") == "yes" and not selected_kept:
                selected_kept = True
            elif plan.attrib.get("selected") == "yes":
                plan.attrib["selected"] = "no"
        if not selected_kept and non_car_plans:
            for plan in person.findall("plan"):
                plan.attrib["selected"] = "no"
            non_car_plans[0].attrib["selected"] = "yes"
    else:
        stats["guarded_persons_without_noncar_plan"] += 1

    return ET.tostring(person, encoding="unicode") + "\n"


def should_guard_person(person_id: str, guard_fraction: float, guard_seed: str) -> bool:
    if guard_fraction >= 1.0:
        return True
    if guard_fraction <= 0.0:
        return False
    digest = hashlib.sha256(f"{guard_seed}:{person_id}".encode("utf-8")).digest()
    value = int.from_bytes(digest[:8], "big") / float(2**64 - 1)
    return value < guard_fraction


def plan_has_car(plan: ET.Element) -> bool:
    for leg in plan.findall("leg"):
        if leg.attrib.get("mode") == "car":
            return True
        attrs = leg.find("attributes")
        if attrs is not None:
            for attr in attrs.findall("attribute"):
                if attr.attrib.get("name") == "routingMode" and (attr.text or "").strip() == "car":
                    return True
    return False


def direct_attribute(element: ET.Element, name: str) -> str:
    attrs = element.find("attributes")
    if attrs is None:
        return ""
    for attr in attrs.findall("attribute"):
        if attr.attrib.get("name") == name:
            return (attr.text or "").strip()
    return ""


def set_direct_attribute(element: ET.Element, name: str, class_name: str, value: str) -> None:
    attrs = element.find("attributes")
    if attrs is None:
        attrs = ET.Element("attributes")
        element.insert(0, attrs)
    for attr in attrs.findall("attribute"):
        if attr.attrib.get("name") == name:
            attr.attrib["class"] = class_name
            attr.text = value
            return
    attr = ET.SubElement(attrs, "attribute", {"name": name, "class": class_name})
    attr.text = value


def load_baseline_car_users(path: Path) -> set[str]:
    users: set[str] = set()
    with gzip.open(path, "rt", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        for row in reader:
            if row.get("main_mode") == "car":
                users.add(row["person"])
    return users


def find_plans_file(run_dir: Path) -> Path | None:
    matches = sorted(run_dir.glob("*.output_plans.xml.gz"))
    if not matches:
        matches = sorted(run_dir.glob("*output_plans.xml.gz"))
    return matches[0] if matches else None


def find_trips_file(run_dir: Path) -> Path | None:
    matches = sorted(run_dir.glob("*.output_trips.csv.gz"))
    if not matches:
        matches = sorted(run_dir.glob("*output_trips.csv.gz"))
    return matches[0] if matches else None


def open_text(path: Path, mode: str):
    if path.suffix == ".gz":
        return gzip.open(path, mode, encoding="utf-8", newline="")
    return path.open(mode, encoding="utf-8", newline="")


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_report(path: Path, summary: dict[str, str]) -> None:
    lines = [
        "# Car-Demand-Neutral Runtime Input Report",
        "",
        "## Purpose",
        "",
        "This input package turns the V5 accounting boundary into a runnable MATSim deployment guard. It does not scale a replanning weight. Instead, it applies a policy-legible condition: passenger persons with no baseline car trips are prevented from being newly attracted into car, while baseline car users remain behaviorally adaptive.",
        "",
        "## Implementation",
        "",
        "- The baseline user set is read from the uncorrected B3 `output_trips.csv.gz`.",
        "- Passenger persons with at least one baseline car trip are left unchanged.",
        "- Passenger persons with zero baseline car trips receive `carAvail=never`; by default `hasLicense=no` is also set as a conservative runtime guard.",
        "- Car-containing alternative plans are removed for guarded persons so `ChangeExpBeta` cannot reselect an existing car plan.",
        "- The resulting population is intended for the corrected B3 deployment run, compared against the original uncorrected B3 baseline.",
        "",
        "## Summary",
        "",
        "| metric | value |",
        "|---|---:|",
    ]
    for key in [
        "population_person_count",
        "passenger_person_count",
        "baseline_car_user_count",
        "eligible_baseline_zero_car_person_count",
        "eligible_unguarded_person_count",
        "guarded_person_count",
        "guarded_persons_with_noncar_plan",
        "guarded_persons_without_noncar_plan",
        "removed_car_plan_count",
        "forced_car_avail_never_count",
        "forced_has_license_no_count",
        "requested_guard_fraction",
        "actual_guard_fraction",
    ]:
        lines.append(f"| {key} | `{summary[key]}` |")
    lines.extend(
        [
            "",
            "## Scientific Interpretation",
            "",
            "This is stronger and more policy-legible than the failed soft mode-choice-weight sweep. It represents access, parking, pricing or eligibility conditions that prevent induced car adoption among baseline non-car users. If the runtime run still reverses benefits, the remaining rebound is not simply non-car-to-car induced demand; it must come from route, timing, existing-car exposure or insufficient micro-region coverage.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def resolve(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path


def rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def fmt(value: float, digits: int = 6) -> str:
    return f"{value:.{digits}f}"


if __name__ == "__main__":
    main()
