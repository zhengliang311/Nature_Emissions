"""Identify existing plan alternatives that can bypass an innovation-only ablation."""

import argparse
import gzip
import json
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plans", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    totals = defaultdict(Counter)
    with gzip.open(args.plans, "rb") as handle:
        events = ET.iterparse(handle, events=("start", "end"))
        _, root = next(events)
        for event, elem in events:
            if event != "end" or elem.tag != "person":
                continue
            attribute = elem.find("attributes/attribute[@name='subpopulation']")
            group = attribute.text if attribute is not None else "unspecified"
            count = totals[group]
            plans = elem.findall("plan")
            car = {any(leg.get("mode") == "car" for leg in p.findall("leg")) for p in plans}
            departure = {tuple(act.get("end_time", "") for act in p.findall("activity")
                               if not act.get("type", "").endswith("interaction")) for p in plans}
            selected = next((p for p in plans if p.get("selected") == "yes"), None)
            count["persons"] += 1
            count["plans"] += len(plans)
            count["multiple_plans"] += len(plans) > 1
            count["both_car_and_noncar_plans"] += len(car) > 1
            count["different_activity_end_times"] += len(departure) > 1
            if selected is not None:
                selected_car = any(leg.get("mode") == "car" for leg in selected.findall("leg"))
                count["selected_car_with_noncar_alternative"] += selected_car and False in car
                count["selected_noncar_with_car_alternative"] += not selected_car and True in car
            else:
                count["missing_selected_plan"] += 1
            elem.clear(); root.clear()
    record = {"source": str(args.plans), "subpopulations": {k: dict(v) for k, v in totals.items()},
              "interpretation": "Disabling an innovation strategy does not remove existing selectable plans. "
                                "A candidate-set audit identifies whether choice restrictions need explicit plan filtering.",
              "limitations": "Car presence is a plan-level diagnostic, not a trip-level mode classifier. "
                             "Activity end-time differences are recorded within the same serialized input. "
                             "This audit does not attribute an observed urban emissions response."}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()
