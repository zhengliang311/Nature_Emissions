"""Finish input retrieval, check the official continuation, then launch two neutral seeds."""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / "05_experiment_runs/phase7_official_calibrated_baseline_20261004"
INPUTS = ROOT / "04_simulation_assets/matsim/open_berlin/official_calibrated_1pct_013"
COORDINATOR = ROOT / "scripts/analysis/coordinate_official_calibrated_baseline.py"


def command(record, iterations, seed, threads):
    return [sys.executable, str(COORDINATOR), "--input-dir", str(INPUTS),
            "--record-dir", str(record), "--iterations", str(iterations),
            "--seed", str(seed), "--threads", str(threads)]


def main(record, zero):
    record.mkdir(parents=True, exist_ok=True)
    preparation = json.loads((RECORD / "input_preparation_process.json").read_text())
    while not (INPUTS / "official_input_sources.json").exists():
        if not Path("/proc", str(preparation["pid"])).exists():
            raise RuntimeError("Official input retrieval stopped; inspect input_preparation.log")
        time.sleep(30)
    zero.mkdir(exist_ok=True)
    with (zero / "coordinator.log").open("w") as log:
        outcome = subprocess.run(command(zero, 0, 4711, 4), stdin=subprocess.DEVNULL,
                                 stdout=log, stderr=subprocess.STDOUT)
    completion_path = zero / "node_completion.json"
    if outcome.returncode or not completion_path.exists():
        raise RuntimeError("The official initial continuation did not complete; inspect its coordinator.log")
    completion = json.loads(completion_path.read_text())
    if completion.get("exit_code") != 0 or not completion.get("calibration_preserved"):
        raise RuntimeError("Official configuration changed or startup failed; do not launch longer baselines")
    jobs = []
    for seed in (1001, 1002):
        seed_record = ROOT / f"05_experiment_runs/phase7_official_calibrated_200it_seed{seed}_20261004"
        seed_record.mkdir(exist_ok=True)
        launch_path = seed_record / "coordinator_process.json"
        if launch_path.exists():
            raise RuntimeError(f"Observe the existing coordinator for seed {seed}")
        args = command(seed_record, 200, seed, 8)
        with (seed_record / "coordinator.log").open("w") as log:
            process = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=log,
                                       stderr=subprocess.STDOUT, start_new_session=True)
        job = {"pid": process.pid, "command": args, "seed": seed, "iterations": 200}
        launch_path.write_text(json.dumps(job, indent=2), encoding="utf-8")
        jobs.append(job)
    (record / "continuation_dispatched.json").write_text(json.dumps({
        "initial_check": completion, "jobs": jobs,
        "purpose": "Two neutral repetitions preserving official 0.9 innovation and score-MSA fractions.",
        "terminal_windows": "181-190 and 191-200; convergence assessed after actual completion.",
        "limits": "Neither dispatch nor configuration preservation establishes city emissions effects."
    }, indent=2), encoding="utf-8")
    print(json.dumps({"neutral_jobs_dispatched": jobs}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--record-dir", type=Path, default=RECORD)
    parser.add_argument("--initial-check-dir", type=Path, default=
                        ROOT / "05_experiment_runs/phase7_official_calibrated_0it_seed4711_20261004")
    args = parser.parse_args()
    try:
        main(args.record_dir, args.initial_check_dir)
    except Exception as error:
        args.record_dir.mkdir(parents=True, exist_ok=True)
        (args.record_dir / "continuation_failure.json").write_text(json.dumps({
            "error_type": type(error).__name__, "error": str(error),
            "action": "Preserve outputs; inspect the failed stage before further simulations."
        }, indent=2), encoding="utf-8")
        raise
