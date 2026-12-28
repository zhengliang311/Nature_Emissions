"""Prepare actual TLS states and front-entry detector times for the signal approach."""

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import sumolib


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--net-file", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--tls", required=True)
    parser.add_argument("--approach", required=True)
    parser.add_argument("--outgoing", required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    net = sumolib.net.readNet(str(args.net_file), withInternal=True)
    connections = [c for edge, values in net.getEdge(args.approach).getOutgoing().items()
                   if edge.getID() == args.outgoing for c in values if c.getTLSID() == args.tls]
    if not connections:
        raise ValueError("No matching signal-controlled movement; recheck the physical approach")
    additional = ET.Element("additional")
    ET.SubElement(additional, "timedEvent", type="SaveTLSStates", source=args.tls,
                  dest=str(args.output_dir / "actual_tls_states.xml"))
    definitions = []
    for connection in sorted(connections, key=lambda c: c.getTLLinkIndex()):
        lane = net.getLane(connection.getViaLaneID())
        via_edge = lane.getEdge().getID()
        detector_id = f"front_entry_{args.tls}_{connection.getTLLinkIndex()}"
        ET.SubElement(additional, "instantInductionLoop", id=detector_id, lane=lane.getID(),
                      pos="0.1",
                      file=str(args.output_dir / f"{detector_id}.xml"))
        definitions.append({"detector_id": detector_id, "lane_id": lane.getID(),
                            "position_m": 0.1, "approach_lane": connection.getFromLane().getID(),
                            "tls_link_index": connection.getTLLinkIndex(), "via_edge": via_edge,
                            "to_lane": connection.getToLane().getID()})
    ET.ElementTree(additional).write(args.output_dir / "stopline_outputs.add.xml",
                                    encoding="utf-8", xml_declaration=True)
    record = {"tls_id": args.tls, "approach_edge": args.approach, "outgoing_edge": args.outgoing,
              "detectors": definitions,
              "definition": "Front entry times 0.1 m into the movement-specific internal lane, immediately downstream of the stop line.",
              "headway_rule": "Sort enter timestamps within each lane and actual green episode. Headway is front-to-front time; "
                              "the detector gap field is rear-to-front clearance, not headway.",
              "capacity_requirement": "Queued demand, startup loss and downstream receiving conditions must be recorded "
                                      "before these service headways are interpreted as saturated capacity."}
    (args.output_dir / "measurement_definition.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()
