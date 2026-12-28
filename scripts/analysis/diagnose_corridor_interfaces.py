"""Record comparable topology fields before transferring corridor effects."""

import argparse
import gzip
import json
import xml.etree.ElementTree as ET
from pathlib import Path


def read_sumo(path: Path, wanted: set[str]) -> dict:
    data = {"source": str(path), "edges": {}, "junctions": {}, "connections": []}
    for _, elem in ET.iterparse(path, events=("end",)):
        if elem.tag == "location":
            data["location"] = dict(elem.attrib)
        elif elem.tag == "edge":
            if elem.get("id") in wanted:
                data["edges"][elem.attrib["id"]] = {
                    **elem.attrib, "lanes": [dict(lane.attrib) for lane in elem.findall("lane")],
                }
            elem.clear()
        elif elem.tag == "junction":
            data["junctions"][elem.attrib["id"]] = dict(elem.attrib)
            elem.clear()
        elif elem.tag == "connection":
            if elem.get("from") in wanted:
                data["connections"].append(dict(elem.attrib))
            elem.clear()
    nodes = {edge[key] for edge in data["edges"].values() for key in ("from", "to")}
    data["junctions"] = {key: value for key, value in data["junctions"].items() if key in nodes}
    return data


def read_matsim(path: Path, wanted: set[str]) -> dict:
    data = {"source": str(path), "links": {}, "nodes": {}}
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rb") as handle:
        for _, elem in ET.iterparse(handle, events=("end",)):
            if elem.tag == "node":
                data["nodes"][elem.attrib["id"]] = dict(elem.attrib)
            elif elem.tag == "link" and elem.get("id") in wanted:
                data["links"][elem.attrib["id"]] = dict(elem.attrib)
            elem.clear()
    nodes = {link[key] for link in data["links"].values() for key in ("from", "to")}
    data["nodes"] = {key: value for key, value in data["nodes"].items() if key in nodes}
    return data


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sumo-network", type=Path, required=True)
    parser.add_argument("--matsim-network", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ids", default="60333313,23851917#0,23851922,328426208#0,82654055#0,60333311#0,60333311#1,289966097")
    args = parser.parse_args()
    wanted = set(args.ids.split(","))
    data = {"sumo": read_sumo(args.sumo_network, wanted), "matsim": read_matsim(args.matsim_network, wanted)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2), encoding="utf-8")
    for key in sorted(wanted):
        edge = data["sumo"]["edges"].get(key)
        link = data["matsim"]["links"].get(key)
        print(json.dumps({"id": key,
                          "sumo_lane_lengths_m": [float(lane["length"]) for lane in edge["lanes"]] if edge else None,
                          "matsim_length_m": float(link["length"]) if link else None}), flush=True)


if __name__ == "__main__":
    main()
