"""Prepare one common selected-plan input for prospective behavior interventions."""

import argparse
import gzip
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import XMLGenerator


def retain_selected_plan(person):
    plans = person.findall("plan")
    selected = [plan for plan in plans if plan.get("selected") == "yes"]
    if len(selected) != 1:
        raise ValueError(f"Person {person.get('id')} does not have exactly one selected plan")
    for plan in plans:
        if plan is not selected[0]:
            person.remove(plan)
    return len(plans)-1


def write_population(source, output, dtd):
    stats = Counter()
    if output.exists():
        raise ValueError("The selected-plan population already exists; preserve it")
    output.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(source, "rb") as src, gzip.open(output, "wt", encoding="utf-8") as dst:
        events = ET.iterparse(src, events=("start", "end"))
        _, root = next(events)
        writer = XMLGenerator(dst, encoding="utf-8")
        writer.startDocument()
        dst.write(f'<!DOCTYPE population SYSTEM "{dtd.resolve().as_uri()}">\n')
        writer.startElement(root.tag, root.attrib)
        depth = 1
        for event, elem in events:
            if event == "start":
                depth += 1
            else:
                if depth == 2:
                    if elem.tag == "person":
                        stats["persons"] += 1
                        stats["removed_unselected_plans"] += retain_selected_plan(elem)
                        stats["retained_plans"] += 1
                    dst.write(ET.tostring(elem, encoding="unicode"))
                    elem.clear(); root.clear()
                depth -= 1
        writer.endElement(root.tag)
        writer.endDocument()
    return dict(stats)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-plans", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "real_road_mapping"))
    from run_open_berlin_b123_primary_correction import extract_local_dtd_file
    args.output_dir.mkdir(parents=True, exist_ok=True)
    dtd = extract_local_dtd_file(args.output_dir / "dtd", "population_v6.dtd")
    output = args.output_dir / "selected_plan_population.xml.gz"
    stats = write_population(args.source_plans, output, dtd)
    record = {"source": str(args.source_plans), "output": str(output), **stats,
              "purpose": "Common initial selected plans for all prospective route/departure/mode interventions.",
              "preserved": "Persons, attributes, selected plan, routes, activity times and availability are unchanged.",
              "interpretation": "This is experimental initialization, not a demand-management policy. "
                                "All choice combinations start from this same population; permitted innovation generates "
                                "new alternatives subsequently. The ongoing calibration baseline is not modified.",
              "remaining_validation": "Compile and run a later matched behavior check: intended main modes and "
                                      "planned activity end times stay fixed when disabled, while realized times "
                                      "may still change with traffic. Mechanical routing needed for new modes is "
                                      "distinguished from adaptive route choice."}
    (args.output_dir / "selected_plan_input.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()
