"""Run a short selected-plan human check before behavioral effect experiments."""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from compare_behavior_plan_restrictions import compare


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/real_road_mapping"))
import run_open_berlin_b123_primary_correction as berlin


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--source-config", type=Path, required=True)
    parser.add_argument("--selected-plans", type=Path, required=True)
    parser.add_argument("--java-home", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--iterations", type=int, default=3)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--seed", type=int, default=1001)
    parser.add_argument("--combination", choices=tuple(f"R{r}D{d}M{m}" for r in (0, 1)
                                                       for d in (0, 1) for m in (0, 1)), default="R1D0M0")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    simulation = args.output_dir / "simulation"
    if simulation.exists():
        raise ValueError("An existing check must be observed, not restarted")
    # These short human checks verify implementation, not behavioral treatment effects.
    scenario_class = "RestrictedBehaviorScenario"
    classes = args.output_dir / "classes"
    classes.mkdir(exist_ok=True)
    sources = [ROOT / "scripts/real_road_mapping/java" / name for name in
               ("OpenBerlinB123Scenario.java", "NeutralBaselineScenario.java", "RestrictedBehaviorScenario.java")]
    compilation = subprocess.run([str(args.java_home / "bin/javac"), "--release", "21", "-cp",
                                  str(berlin.JAR), "-d", str(classes), *map(str, sources)],
                                 capture_output=True, text=True)
    (args.output_dir / "compile.log").write_text(compilation.stdout + compilation.stderr, encoding="utf-8")
    compilation.check_returncode()
    paths = {key: args.input_dir / name for key, name in {
        "facilities.inputFacilitiesFile": "berlin-v6.4.output_facilities.xml.gz",
        "counts.inputCountsFile": "berlin-v6.4.output_counts.xml.gz",
        "transit.transitScheduleFile": "berlin-v6.4.output_transitSchedule.xml.gz",
        "transit.vehiclesFile": "berlin-v6.4.output_transitVehicles.xml.gz",
        "vehicles.vehiclesFile": "berlin-v6.4-vehicleTypes.xml",
    }.items()}
    paths["plans.inputPlansFile"] = args.selected_plans
    inputs = berlin.local_inputs_with_offline_vehicle_definitions(
        args.input_dir / "berlin-v6.4.output_network.xml.gz", args.output_dir, paths)
    initial = Path(inputs["plans.inputPlansFile"])
    command = [str(args.java_home / "bin/java"), "-Xmx12g", "-Djava.awt.headless=true", "-cp",
               os.pathsep.join((str(classes), str(berlin.JAR))), scenario_class,
               "--config", str(args.source_config), "--behavior-variant", "B3", "--1pct",
               "--behavior-combination", args.combination,
               "--mode-choice-weight-scale", "1", "--car-mode-constant-offset", "0",
               "--iterations", str(args.iterations), "--output", str(simulation),
               "--post-processing", "disabled", *[f"--config:{key}={value}" for key, value in inputs.items()],
               f"--config:global.randomSeed={args.seed}", f"--config:global.numberOfThreads={args.threads}",
               f"--config:qsim.numberOfThreads={args.threads}",
               "--config:controller.overwriteFiles=failIfDirectoryExists",
               "--config:controller.writeEventsInterval=100", "--config:controller.writePlansInterval=100",
               "--config:replanning.fractionOfIterationsToDisableInnovation=1.0", "run"]
    (args.output_dir / "run_manifest.json").write_text(json.dumps({
        "command": command, "initial_plans": str(initial), "combination": args.combination,
        "purpose": "Human selected-plan restriction check; no eco-driving or added policy.",
        "expected": "M/D innovation is permitted only for person in M1/D1; road-route innovation "
                    "only in R1. R0M1 retains each trip/mode's road geometry after its first use.",
        "limits": "This is not behavioral convergence, calibrated traffic, emissions attribution or the full factorial.",
    }, indent=2), encoding="utf-8")
    started = time.monotonic()
    with (args.output_dir / "matsim.log").open("w", encoding="utf-8") as log:
        result = subprocess.run(command, cwd=ROOT / "04_simulation_assets/matsim/open_berlin/repo",
                                stdout=log, stderr=subprocess.STDOUT)
    completion = {"simulation_exit_code": result.returncode, "elapsed_s": time.monotonic() - started}
    if result.returncode == 0:
        output_plans = simulation / "berlin-v6.4.output_plans.xml.gz"
        record = compare(initial, output_plans, args.combination)
        (args.output_dir / "plan_restriction_comparison.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
        completion["restrictions_hold"] = record["restrictions_hold"]
        completion["exit_code"] = 0 if record["restrictions_hold"] else 1
    else:
        completion["exit_code"] = result.returncode
    (args.output_dir / "completion.json").write_text(json.dumps(completion, indent=2), encoding="utf-8")
    print(json.dumps(completion), flush=True)
    raise SystemExit(completion["exit_code"])


if __name__ == "__main__":
    main()
