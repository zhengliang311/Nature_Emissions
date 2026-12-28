"""Compare actual plan choices with a common selected-plan initialization."""

import argparse
import csv
import gzip
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path


def time_seconds(value):
    if value in (None, "undefined"):
        return None
    if ":" not in value:
        return float(value)
    hours, minutes, seconds = value.split(":")
    return 3600 * float(hours) + 60 * float(minutes) + float(seconds)


def plan_choices(plan):
    activities, times, trips = [], [], []
    legs = []
    for element in plan:
        if element.tag == "leg":
            legs.append(element)
        elif element.tag == "activity" and not element.get("type", "").endswith("interaction"):
            if activities:
                modes = {leg.findtext("attributes/attribute[@name='routingMode']") for leg in legs}
                if None in modes or len(modes) != 1:
                    raise ValueError("Each supported trip must have one explicit routingMode")
                paths = []
                for leg in legs:
                    route = leg.find("route")
                    if route is not None and route.get("type") == "links":
                        paths.append((leg.get("mode"), route.get("start_link"),
                                      route.get("end_link"), tuple((route.text or "").split())))
                trips.append((next(iter(modes)), tuple(paths)))
            activities.append(tuple(element.get(key) for key in ("type", "link", "facility", "x", "y")))
            times.append((time_seconds(element.get("end_time")), time_seconds(element.get("max_dur"))))
            legs = []
    return {"activities": tuple(activities), "times": tuple(times), "trips": tuple(trips)}


def differences(initial, current):
    changed_modes = sum(a[0] != b[0] for a, b in zip(initial["trips"], current["trips"]))
    changed_unchanged_mode_paths = sum(a[0] == b[0] and a[1] != b[1]
                                       for a, b in zip(initial["trips"], current["trips"]))
    return {
        "main_activity_anchors_changed": initial["activities"] != current["activities"],
        "trip_count_changed": len(initial["trips"]) != len(current["trips"]),
        "intended_activity_times_changed": initial["times"] != current["times"],
        "trip_modes_changed": changed_modes,
        "unchanged_mode_road_paths_changed": changed_unchanged_mode_paths,
    }


def violates(change, combination, subpopulation="person"):
    route, departure, mode = (combination[i] == "1" for i in (1, 3, 5))
    departure = departure and subpopulation == "person"
    mode = mode and subpopulation == "person"
    return bool(change["main_activity_anchors_changed"] or change["trip_count_changed"]
                or (not departure and change["intended_activity_times_changed"])
                or (not mode and change["trip_modes_changed"])
                or (not route and (change["unchanged_mode_road_paths_changed"]
                                   or change.get("trip_mode_road_path_variants", 0))))


def new_path_versions(trips, observed):
    count = 0
    for index, (mode, path) in enumerate(trips):
        versions = observed.setdefault((index, mode), set())
        count += bool(versions and path not in versions)
        versions.add(path)
    return count


def persons(path):
    with gzip.open(path, "rb") as handle:
        events = ET.iterparse(handle, events=("start", "end"))
        _, root = next(events)
        for event, element in events:
            if event == "end" and element.tag == "person":
                yield element
                element.clear()
                root.clear()


def compare(initial_path, output_path, combination):
    initial = {}
    for person in persons(initial_path):
        plans = person.findall("plan")
        if len(plans) != 1 or plans[0].get("selected") != "yes":
            raise ValueError("All combinations require exactly one initial selected plan per person")
        group = person.findtext("attributes/attribute[@name='subpopulation']", "unspecified")
        initial[person.get("id")] = (group, plan_choices(plans[0]))
    totals, examples, seen = defaultdict(Counter), [], set()
    extra = 0
    for person in persons(output_path):
        identity = person.get("id")
        seen.add(identity)
        if identity not in initial:
            extra += 1
            continue
        group, reference = initial[identity]
        count = totals[group]
        count["persons"] += 1
        selected = 0
        observed_paths = {}
        new_path_versions(reference["trips"], observed_paths)
        for index, plan in enumerate(person.findall("plan")):
            choices = plan_choices(plan)
            change = differences(reference, choices)
            change["trip_mode_road_path_variants"] = new_path_versions(choices["trips"], observed_paths)
            violation = violates(change, combination, group)
            count["plans_checked"] += 1
            count["plans_violating_restrictions"] += violation
            for key, value in change.items():
                count[key] += value
            if plan.get("selected") == "yes":
                selected += 1
                count["selected_plans_violating_restrictions"] += violation
            if violation and len(examples) < 10:
                examples.append({"person": identity, "plan_index": index,
                                 "selected": plan.get("selected"), **change})
        count["invalid_selected_plan_count"] += selected != 1
    missing = len(initial.keys() - seen)
    violations = sum(count["plans_violating_restrictions"] + count["invalid_selected_plan_count"]
                     for count in totals.values())
    return {"initial_plans": str(initial_path), "output_plans": str(output_path),
            "combination": combination, "initial_persons": len(initial),
            "missing_persons": missing, "extra_persons": extra,
            "restrictions_hold": not (violations or missing or extra),
            "subpopulations": {group: dict(count) for group, count in totals.items()},
            "examples": examples,
            "scope": "All saved alternatives and selected plans; trip routingMode, main activity "
                     "anchors/time constraints, initial-mode paths and road-path variants for each trip/mode.",
            "interpretation": "Changed-mode path generation is part of the mode intervention. "
                              "Stage activities, access legs and realized event times are not main choice changes.",
            "limits": "This compares saved plans, not intermediate replanning states, emissions or "
                      "convergence. Timetable/generic transit routes are not evaluated as road link paths."}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--initial-plans", type=Path, required=True)
    parser.add_argument("--output-plans", type=Path, required=True)
    parser.add_argument("--combination", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"R[01]D[01]M[01]", args.combination):
        parser.error("combination must be R0D0M0 through R1D1M1")
    record = compare(args.initial_plans, args.output_plans, args.combination)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "plan_restriction_comparison.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    fields = ["subpopulation", *sorted({key for count in record["subpopulations"].values() for key in count})]
    with (args.output_dir / "plan_restriction_comparison.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for group, count in record["subpopulations"].items():
            writer.writerow({"subpopulation": group, **count})
    print(json.dumps(record), flush=True)
    if not record["restrictions_hold"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
