"""Retrieve the published calibrated 1% endpoint directly to the central server."""

import argparse
import datetime
import gzip
import json
import shutil
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path


BASE_URL = ("https://svn.vsp.tu-berlin.de/repos/public-svn/matsim/scenarios/"
            "countries/de/berlin/berlin-v6.4/output/berlin-v6.4-1pct/")
FILES = ("013.output_config.xml", "013.output_plans.xml.gz", "013.output_network.xml.gz",
         "013.output_facilities.xml.gz", "013.output_counts.xml.gz",
         "013.output_transitSchedule.xml.gz", "013.output_transitVehicles.xml.gz",
         "013.output_vehicles.xml.gz")


def population_inventory(path):
    totals = Counter()
    groups = Counter()
    selected_modes = Counter()
    with gzip.open(path, "rb") as handle:
        parser = ET.iterparse(handle, events=("start", "end"))
        _, root = next(parser)
        for event, element in parser:
            if event != "end" or element.tag != "person":
                continue
            plans = element.findall("plan")
            selected = [p for p in plans if p.get("selected") == "yes"]
            if len(selected) != 1:
                raise ValueError(f"Person {element.get('id')} has {len(selected)} selected plans")
            group = element.findtext("attributes/attribute[@name='subpopulation']", "unspecified")
            groups[group] += 1
            totals["persons"] += 1
            totals["saved_plans"] += len(plans)
            if group == "person":
                for leg in selected[0].findall("leg"):
                    mode = leg.findtext("attributes/attribute[@name='routingMode']")
                    if mode is not None:
                        selected_modes[mode] += 1
            element.clear()
            root.clear()
    return {**dict(totals), "subpopulations": dict(groups),
            "selected_leg_routing_modes": dict(selected_modes)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    sources = []
    for name in FILES:
        destination = args.output_dir / name
        metadata = {"url": BASE_URL + name, "file": name}
        if not destination.exists():
            temporary = destination.with_name(name + ".downloading")
            with urllib.request.urlopen(metadata["url"], timeout=180) as response:
                metadata["last_modified"] = response.headers.get("Last-Modified")
                with temporary.open("wb") as target:
                    shutil.copyfileobj(response, target)
            temporary.replace(destination)
            print(f"Downloaded {name}: {destination.stat().st_size} bytes", flush=True)
        metadata["bytes"] = destination.stat().st_size
        sources.append(metadata)
    config = ET.parse(args.output_dir / FILES[0]).getroot()
    strategies = [{p.get("name"): p.get("value") for p in s.findall("param")}
                  for s in config.findall("module[@name='replanning']/parameterset")]
    record = {"retrieved_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "sources": sources, "population": population_inventory(args.output_dir / FILES[1]),
              "strategy_settings": strategies,
              "role": "Published calibrated endpoint used as a common neutral starting state.",
              "limits": "The original run started from private run 011 plans. This package is not "
                        "a replay of that entire calibration history or independent observed validation."}
    (args.output_dir / "official_input_sources.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps({"population": record["population"], "strategy_count": len(strategies)}), flush=True)


if __name__ == "__main__":
    main()
