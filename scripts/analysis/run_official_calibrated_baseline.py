"""Continue from the full published calibration without re-preparing its parameters."""

import argparse
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/real_road_mapping"))
import run_open_berlin_b123_primary_correction as berlin


RUNTIME_PARAMS = {
    "controller": {"lastIteration", "outputDirectory", "overwriteFiles"},
    "global": {"randomSeed", "numberOfThreads"},
    "qsim": {"numberOfThreads"},
    "network": {"inputNetworkFile"},
    "plans": {"inputPlansFile"},
    "facilities": {"inputFacilitiesFile"},
    "counts": {"inputCountsFile"},
    "transit": {"transitScheduleFile", "vehiclesFile"},
    "vehicles": {"vehiclesFile"},
}


def normalized_value(value):
    try:
        return str(Decimal(value).normalize())
    except InvalidOperation:
        return value


def config_snapshot(path):
    def contents(element, ignored=()):
        params = {p.get("name"): normalized_value(p.get("value"))
                  for p in element.findall("param") if p.get("name") not in ignored}
        children = [{"type": p.get("type"), **contents(p)} for p in element.findall("parameterset")]
        return {"params": params, "sets": sorted(children, key=lambda p: json.dumps(p, sort_keys=True))}
    return {m.get("name"): contents(m, RUNTIME_PARAMS.get(m.get("name"), ()))
            for m in ET.parse(path).getroot().findall("module")}


def audit_preparation(source, executed):
    before, after = config_snapshot(source), config_snapshot(executed)
    changed = [key for key in before if before[key] != after.get(key)]
    return {"source_config": str(source), "executed_config": str(executed),
            "changed_source_modules": changed,
            "runtime_parameter_exclusions": {k: sorted(v) for k, v in RUNTIME_PARAMS.items()},
            "calibration_preserved": not changed}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--java-home", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--iterations", type=int, default=0)
    parser.add_argument("--seed", type=int, default=4711)
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    simulation = args.output_dir / "simulation"
    if simulation.exists():
        raise ValueError("Preserve the existing simulation; choose a new output directory")
    classes = args.output_dir / "classes"
    classes.mkdir(exist_ok=True)
    sources = [ROOT / "scripts/real_road_mapping/java" / f"{name}.java" for name in
               ("OpenBerlinB123Scenario", "NeutralBaselineScenario", "OfficialCalibratedBaselineScenario")]
    compile_command = [str(args.java_home / "bin/javac"), "--release", "21", "-cp", str(berlin.JAR),
                       "-d", str(classes), *map(str, sources)]
    compiled = subprocess.run(compile_command, capture_output=True, text=True)
    (args.output_dir / "compile.log").write_text(compiled.stdout + compiled.stderr, encoding="utf-8")
    compiled.check_returncode()
    source_config = args.input_dir / "013.output_config.xml"
    paths = {key: args.input_dir / f"013.output_{name}.xml.gz" for key, name in {
        "plans.inputPlansFile": "plans", "facilities.inputFacilitiesFile": "facilities",
        "counts.inputCountsFile": "counts", "transit.transitScheduleFile": "transitSchedule",
        "transit.vehiclesFile": "transitVehicles", "vehicles.vehiclesFile": "vehicles",
    }.items()}
    inputs = berlin.local_inputs_with_offline_vehicle_definitions(
        args.input_dir / "013.output_network.xml.gz", args.output_dir, paths)
    command = [str(args.java_home / "bin/java"), "-Xmx12g", "-Djava.awt.headless=true",
               "-cp", os.pathsep.join((str(classes), str(berlin.JAR))), "OfficialCalibratedBaselineScenario",
               "--config", str(source_config), "--iterations", str(args.iterations),
               "--output", str(simulation), "--post-processing", "disabled",
               *[f"--config:{key}={value}" for key, value in inputs.items()],
               f"--config:global.randomSeed={args.seed}", f"--config:global.numberOfThreads={args.threads}",
               f"--config:qsim.numberOfThreads={args.threads}",
               "--config:controller.overwriteFiles=failIfDirectoryExists", "run"]
    manifest = {"command": command, "compile_command": compile_command,
                "source_config": str(source_config), "input_dir": str(args.input_dir),
                "activity_scope": "road_car_excluding_transit_vehicles", "seed": args.seed,
                "iterations": args.iterations,
                "purpose": "Neutral continuation from the published calibrated endpoint; no eco or policy.",
                "limits": "Not original private calibration replay, independent validation or a city eco effect."}
    (args.output_dir / "run_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    started = time.monotonic()
    with (args.output_dir / "matsim.log").open("w", encoding="utf-8") as handle:
        result = subprocess.run(command, cwd=berlin.JAR.parent, stdout=handle, stderr=subprocess.STDOUT)
    completion = {"simulation_exit_code": result.returncode, "elapsed_s": time.monotonic() - started}
    if result.returncode == 0:
        audit = audit_preparation(source_config, simulation / "013.output_config.xml")
        (args.output_dir / "calibration_config_comparison.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
        completion["calibration_preserved"] = audit["calibration_preserved"]
        completion["exit_code"] = 0 if audit["calibration_preserved"] else 1
    else:
        completion["exit_code"] = result.returncode
    (args.output_dir / "completion.json").write_text(json.dumps(completion, indent=2), encoding="utf-8")
    print(json.dumps(completion), flush=True)
    if completion["exit_code"]:
        raise SystemExit(completion["exit_code"])


if __name__ == "__main__":
    main()
