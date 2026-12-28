"""Check movement detectors against known trips without altering the base run."""

import argparse
import bisect
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path


def signal_for_crossing(times, signal, crossing_time):
    # SUMO 1.25 notifyMove interpolates in (SIMTIME-TS, SIMTIME]; TLS uses SIMTIME.
    return signal[bisect.bisect_left(times, crossing_time)]


def analyze_outputs(source, output_dir):
    expected = {t.get("id"): t for t in ET.parse(source / "tripinfo.xml").getroot().findall("tripinfo")}
    observed = {t.get("id"): t for t in ET.parse(output_dir / "tripinfo.xml").getroot().findall("tripinfo")}
    definition = json.loads((output_dir / "measurement_definition.json").read_text())
    signal = list(ET.parse(output_dir / "actual_tls_states.xml").getroot().findall("tlsState"))
    times = [float(s.get("time")) for s in signal]
    entries = []
    for detector in definition["detectors"]:
        path = output_dir / (detector["detector_id"]+".xml")
        for elem in ET.parse(path).getroot().findall("instantOut"):
            if elem.get("state") == "enter":
                current = signal_for_crossing(times, signal, float(elem.get("time")))
                entries.append({**elem.attrib, "detector_id": detector["detector_id"],
                                "tls_state": current.get("state")[detector["tls_link_index"]],
                                "tls_phase": current.get("phase"), "tls_step_time": current.get("time")})
    counts = Counter(e["vehID"] for e in entries)
    same_traffic = expected.keys() == observed.keys() and all(
        expected[k].get(field) == observed[k].get(field)
        for k in expected for field in ("depart", "arrival", "duration", "routeLength", "waitingTime", "timeLoss"))
    same_emissions = same_traffic and all(expected[k].find("emissions").get("CO2_abs")
                                        == observed[k].find("emissions").get("CO2_abs") for k in expected)
    record = {"expected_vehicles": len(expected), "observed_vehicles": len(observed),
              "one_front_entry_per_vehicle": counts == Counter({k: 1 for k in expected}),
              "traffic_unchanged": same_traffic, "cumulative_CO2_unchanged": same_emissions,
              "actual_tls_records": len(signal), "front_entries": sorted(entries, key=lambda e: float(e["time"])),
              "signal_alignment": "Crossing in (t-step,t] uses SaveTLSStates at t; SUMO 1.25 movement/output convention.",
              "saturated_capacity_identified": False,
              "purpose": "Numerical measurement validation, not treatment replication or capacity estimation."}
    (output_dir / "measurement_validation.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record), flush=True)
    if not (record["one_front_entry_per_vehicle"] and same_traffic and same_emissions):
        raise ValueError("Detector passivity or movement counting failed; retain and inspect this probe")
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--study-dir", type=Path, required=True)
    parser.add_argument("--net-file", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(Path(__file__).with_name("prepare_stopline_outputs.py")),
                    "--net-file", str(args.net_file), "--output-dir", str(args.output_dir),
                    "--tls", "gneJ7", "--approach", "328426208#0", "--outgoing", "23851917#0"], check=True)
    source = args.study_dir / "common_human_comparison"
    command = json.loads((source / "command.json").read_text())
    for flag, filename in (("--tripinfo-output", "tripinfo.xml"), ("--summary-output", "summary.xml")):
        command[command.index(flag)+1] = str(args.output_dir / filename)
    command += ["--additional-files", str(args.output_dir / "stopline_outputs.add.xml")]
    (args.output_dir / "command.json").write_text(json.dumps(command, indent=2), encoding="utf-8")
    with (args.output_dir / "simulation.log").open("w", encoding="utf-8") as handle:
        subprocess.run(command, stdout=handle, stderr=subprocess.STDOUT, check=True)
    analyze_outputs(source, args.output_dir)


if __name__ == "__main__":
    main()
