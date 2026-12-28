"""Extract evidence for an unmatched MATSim/SUMO turn without changing the network."""

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path


def inspect(network, incoming, outgoing):
    edges, junctions, connections, build_options = {}, {}, [], {}
    context = ET.iterparse(network, events=("start", "end", "comment"))
    root = None
    for event, element in context:
        if event == "comment":
            text = element.text or ""
            begin = text.find("<neteditConfiguration")
            finish = text.find("</neteditConfiguration>")
            if begin >= 0 and finish >= 0:
                config = ET.fromstring(text[begin:finish + len("</neteditConfiguration>")])
                option = config.find("junctions/no-turnarounds")
                if option is not None:
                    build_options["no-turnarounds"] = option.get("value")
            continue
        if event == "start":
            if root is None:
                root = element
            continue
        if element.tag == "edge" and element.get("id") in (incoming, outgoing):
            edges[element.get("id")] = {
                "attributes": dict(element.attrib),
                "lanes": [dict(lane.attrib) for lane in element.findall("lane")],
            }
        elif element.tag == "junction" and any(
            element.get("id") in (edge["attributes"].get("from"), edge["attributes"].get("to"))
            for edge in edges.values()
        ):
            junctions[element.get("id")] = dict(element.attrib)
        elif element.tag == "connection" and element.get("from") == incoming:
            connections.append(dict(element.attrib))
        if element.tag in ("edge", "junction", "connection", "tlLogic", "type", "location"):
            element.clear()
            root.clear()
    same_junction = edges[incoming]["attributes"]["to"] == edges[outgoing]["attributes"]["from"]
    return {
        "source_network": str(network), "incoming": incoming, "outgoing": outgoing,
        "same_junction": same_junction,
        "direct_connection_present": any(row.get("to") == outgoing for row in connections),
        "recorded_build_options": build_options, "edges": edges, "junctions": junctions,
        "existing_outgoing_connections": connections,
        "interpretation": "The file's generation settings and topology are model evidence, not observed turn legality. "
                          "No connection is added, vehicle omitted or alternative route substituted.",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--network", type=Path, required=True)
    parser.add_argument("--incoming", required=True)
    parser.add_argument("--outgoing", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    record = inspect(args.network, args.incoming, args.outgoing)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps({key: record[key] for key in (
        "same_junction", "direct_connection_present", "recorded_build_options")}), flush=True)


if __name__ == "__main__":
    main()
