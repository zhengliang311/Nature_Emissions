"""Run a longer neutral Open Berlin baseline from the unchanged human inputs."""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/real_road_mapping"))
import run_open_berlin_b123_primary_correction as berlin


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--source-config", type=Path, required=True)
    parser.add_argument("--java-home", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--seed", type=int, default=1001)
    parser.add_argument("--threads", type=int, default=8)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    simulation = args.output_dir / "simulation"
    if simulation.exists():
        raise ValueError("A simulation directory already exists; preserve it instead of restarting")
    java, javac = (args.java_home / "bin" / name for name in ("java", "javac"))
    classes = args.output_dir / "classes"
    classes.mkdir(exist_ok=True)
    compile_command = [str(javac), "--release", "21", "-cp", str(berlin.JAR), "-d", str(classes),
                       str(ROOT / "scripts/real_road_mapping/java/OpenBerlinB123Scenario.java"),
                       str(ROOT / "scripts/real_road_mapping/java/NeutralBaselineScenario.java")]
    compile_result = subprocess.run(compile_command, capture_output=True, text=True)
    (args.output_dir / "compile.log").write_text(compile_result.stdout+compile_result.stderr, encoding="utf-8")
    compile_result.check_returncode()
    paths = {key: args.input_dir / name for key, name in {
        "plans.inputPlansFile": "berlin-v6.4.output_plans.xml.gz",
        "facilities.inputFacilitiesFile": "berlin-v6.4.output_facilities.xml.gz",
        "counts.inputCountsFile": "berlin-v6.4.output_counts.xml.gz",
        "transit.transitScheduleFile": "berlin-v6.4.output_transitSchedule.xml.gz",
        "transit.vehiclesFile": "berlin-v6.4.output_transitVehicles.xml.gz",
        "vehicles.vehiclesFile": "berlin-v6.4-vehicleTypes.xml",
    }.items()}
    inputs = berlin.local_inputs_with_offline_vehicle_definitions(
        args.input_dir / "berlin-v6.4.output_network.xml.gz", args.output_dir, paths)
    command = [str(java), "-Xmx12g", "-Djava.awt.headless=true", "-cp", os.pathsep.join((str(classes), str(berlin.JAR))),
               "NeutralBaselineScenario", "--config", str(args.source_config), "--behavior-variant", "B3",
               "--mode-choice-weight-scale", "1", "--car-mode-constant-offset", "0", "--1pct",
               "--iterations", str(args.iterations), "--output", str(simulation), "--post-processing", "disabled",
               *[f"--config:{key}={value}" for key, value in inputs.items()],
               f"--config:global.randomSeed={args.seed}", f"--config:global.numberOfThreads={args.threads}",
               f"--config:qsim.numberOfThreads={args.threads}",
               "--config:controller.overwriteFiles=failIfDirectoryExists",
               "--config:controller.writeEventsInterval=100", "--config:controller.writePlansInterval=100",
               "--config:replanning.fractionOfIterationsToDisableInnovation=0.8",
               "--config:scoring.fractionOfIterationsToStartScoreMSA=0.8", "run"]
    manifest = {"command": command, "compile_command": compile_command, "input_dir": str(args.input_dir),
                "activity_scope": "road_car_excluding_transit_vehicles",
                "source_config": str(args.source_config), "seed": args.seed, "iterations": args.iterations,
                "purpose": "Neutral baseline convergence and sampling-scale diagnostic; no eco-driving or new policy.",
                "limits": "One 1% development run does not establish calibrated city effects; terminal activity and "
                          "traffic-count errors will be assessed before further coupling."}
    (args.output_dir / "run_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    started = time.monotonic()
    with (args.output_dir / "matsim.log").open("w", encoding="utf-8") as handle:
        result = subprocess.run(command, cwd=ROOT / "04_simulation_assets/matsim/open_berlin/repo",
                                stdout=handle, stderr=subprocess.STDOUT)
    completion = {"exit_code": result.returncode, "elapsed_s": time.monotonic()-started}
    (args.output_dir / "completion.json").write_text(json.dumps(completion), encoding="utf-8")
    print(json.dumps(completion), flush=True)
    result.check_returncode()


if __name__ == "__main__":
    main()
