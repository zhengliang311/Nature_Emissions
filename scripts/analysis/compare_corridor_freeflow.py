"""Separate encoded free-flow references from observed human corridor travel times."""

import argparse
import csv
import gzip
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import sumolib

from run_emissions_interface_study import write_csv


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--study-dir", type=Path, required=True)
    parser.add_argument("--matsim-network", type=Path, required=True)
    parser.add_argument("--sumo-network", type=Path, required=True)
    args = parser.parse_args()
    d = args.study_dir
    with (d / "path_bridge/candidate_link_path_bridge.csv").open(newline="", encoding="utf-8") as handle:
        bridge = list(csv.DictReader(handle))
    wanted = {r["matsim_link_id"] for r in bridge}
    links = {}
    with gzip.open(args.matsim_network, "rb") as handle:
        for _, elem in ET.iterparse(handle, events=("end",)):
            if elem.tag == "link" and elem.get("id") in wanted:
                links[elem.get("id")] = dict(elem.attrib)
            elem.clear()
    net = sumolib.net.readNet(str(args.sumo_network))
    rows = []
    for row in bridge:
        path = row["sumo_path_edges"].split()
        reference = 0
        for i, edge_id in enumerate(path):
            edge = net.getEdge(edge_id)
            start = float(row["sumo_start_position_m"]) if i == 0 else 0
            end = float(row["sumo_end_position_m"]) if i == len(path)-1 else edge.getLength()
            speed = max(lane.getSpeed() for lane in edge.getLanes() if lane.allows("passenger"))
            reference += (end-start)/speed
        link = links[row["matsim_link_id"]]
        rows.append({"matsim_link_id": row["matsim_link_id"], "matsim_length_m": float(link["length"]),
                     "matsim_freespeed_mps": float(link["freespeed"]),
                     "matsim_encoded_freeflow_s": float(link["length"])/float(link["freespeed"]),
                     "sumo_external_path_length_m": float(row["sumo_external_path_length_m"]),
                     "sumo_encoded_external_freeflow_s": reference})
    write_csv(d / "common_human_comparison/encoded_freeflow_references.csv", rows)
    mat_reference = sum(r["matsim_encoded_freeflow_s"] for r in rows)
    sumo_reference = sum(r["sumo_encoded_external_freeflow_s"] for r in rows)
    with (d / "common_human_comparison/human_model_duration_comparison.csv").open(encoding="utf-8", newline="") as handle:
        matches = {r["sumo_vehicle_id"]: r for r in csv.DictReader(handle)}
    comparisons = []
    for trip in ET.parse(d / "common_human_comparison/tripinfo.xml").getroot().findall("tripinfo"):
        source = matches[trip.get("id")]
        comparisons.append({"vehicle_id": trip.get("id"), "matsim_duration_s": float(source["matsim_duration_s"]),
                            "matsim_time_above_encoded_freeflow_s": float(source["matsim_duration_s"])-mat_reference,
                            "sumo_duration_s": float(trip.get("duration")),
                            "sumo_time_loss_s": float(trip.get("timeLoss")),
                            "sumo_waiting_time_s": float(trip.get("waitingTime")),
                            "sumo_duration_minus_time_loss_s": float(trip.get("duration"))-float(trip.get("timeLoss"))})
    write_csv(d / "common_human_comparison/freeflow_and_observed_time_diagnostic.csv", comparisons)
    summary = {"matsim_encoded_corridor_freeflow_s": mat_reference,
               "sumo_encoded_external_only_freeflow_s": sumo_reference, "comparisons": comparisons,
               "interpretation": "SUMO external-only reference excludes internal junction distances, acceleration and vehicle "
                                 "speed-factor variation; it is not a matched complete-corridor baseline. Time above encoded "
                                 "free flow and SUMO timeLoss include several processes and are not causal queue effects."}
    (d / "common_human_comparison/freeflow_diagnostic.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
