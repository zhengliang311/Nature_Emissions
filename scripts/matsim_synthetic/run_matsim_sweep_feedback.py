"""Run selected MATSim SUMO-sweep feedback variants."""

from __future__ import annotations

import argparse
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
RUNTIME_ROOT = SCENARIO / "runtime"
LOG_DIR = PHASE3 / "matsim_sweep_feedback_logs"
VARIANT_IDS = ("B1_route_only", "B2_route_departure", "B3_full_behavior")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", default="d2_b7p0,d3_b5p0,d4_b3p5")
    parser.add_argument("--concurrency", type=int, default=3)
    parser.add_argument("--suffix-template", default="sumo_sweep_{cell}_feedback_v1_20it")
    parser.add_argument("--status-file", default=str((PHASE3 / "matsim_sweep_feedback_run_status.csv").relative_to(ROOT)))
    parser.add_argument("--log-dir", default=str(LOG_DIR.relative_to(ROOT)))
    args = parser.parse_args()

    log_dir = rooted_path(args.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    configs = selected_configs(parse_list(args.cells), args.suffix_template)
    if not configs:
        raise SystemExit("No MATSim sweep feedback configs selected.")

    statuses: list[dict[str, str]] = []
    with ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as executor:
        futures = {executor.submit(run_one, config, log_dir): config for config in configs}
        for future in as_completed(futures):
            status = future.result()
            statuses.append(status)
            print(f"{status['runtime_dir']}: exit {status['exit_code']} in {status['elapsed_s']} s")

    statuses.sort(key=lambda row: row["runtime_dir"])
    write_status(rooted_path(args.status_file), statuses)
    failed = [row for row in statuses if row["exit_code"] != "0"]
    if failed:
        raise SystemExit(f"{len(failed)} MATSim sweep feedback runs failed. See {LOG_DIR}")


def parse_list(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def selected_configs(cells: list[str], suffix_template: str) -> list[Path]:
    configs: list[Path] = []
    for cell_id in cells:
        for variant_id in VARIANT_IDS:
            runtime_dir = f"matsim_2025_{variant_id}_{suffix_template.format(cell=cell_id)}"
            config = RUNTIME_ROOT / runtime_dir / "config.xml"
            if not config.exists():
                raise SystemExit(f"Missing runtime config: {config}")
            configs.append(config)
    return configs


def run_one(config: Path, log_dir: Path) -> dict[str, str]:
    runtime_dir = config.parent.name
    start = time.monotonic()
    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ROOT / "scripts" / "run_matsim_runtime.ps1"),
            "-ConfigPath",
            str(config),
            "-SkipBuild",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    elapsed = time.monotonic() - start
    log_file = log_dir / f"{runtime_dir}.log"
    log_file.write_text(result.stdout + ("\nSTDERR:\n" + result.stderr if result.stderr else ""), encoding="utf-8")
    return {
        "runtime_dir": runtime_dir,
        "exit_code": str(result.returncode),
        "elapsed_s": f"{elapsed:.3f}",
        "log_file": log_file.relative_to(ROOT).as_posix(),
    }


def write_status(path: Path, rows: list[dict[str, str]]) -> None:
    import csv

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
