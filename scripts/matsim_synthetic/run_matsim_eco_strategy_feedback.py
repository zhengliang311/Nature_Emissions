"""Run B3 MATSim feedback variants generated from SUMO eco strategy spine."""

from __future__ import annotations

import argparse
import csv
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
ECO_DIR = PHASE3 / "sumo_eco_variant_spine_v1"
RUNTIME_ROOT = SCENARIO / "runtime"
LOG_DIR = PHASE3 / "matsim_eco_strategy_feedback_logs"
STATUS_FILE = PHASE3 / "matsim_eco_strategy_feedback_run_status.csv"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", default="d2_b7p0,d3_b5p0,d4_b3p5")
    parser.add_argument("--strategies", default="human,ordinary,aggressive,protected")
    parser.add_argument("--concurrency", type=int, default=3)
    args = parser.parse_args()

    configs = selected_configs(parse_set(args.cells), parse_set(args.strategies))
    if not configs:
        raise SystemExit("No MATSim eco strategy feedback configs selected.")

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    statuses: list[dict[str, str]] = []
    with ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as executor:
        futures = {executor.submit(run_one, config): config for config in configs}
        for future in as_completed(futures):
            status = future.result()
            statuses.append(status)
            print(f"{status['runtime_dir']}: exit {status['exit_code']} in {status['elapsed_s']} s")

    existing = read_statuses(STATUS_FILE) if STATUS_FILE.exists() else []
    statuses = merge_statuses(existing, statuses)
    write_csv(STATUS_FILE, statuses)
    selected_names = {config.parent.name for config in configs}
    failed = [row for row in statuses if row["runtime_dir"] in selected_names and row["exit_code"] != "0"]
    if failed:
        raise SystemExit(f"{len(failed)} MATSim eco strategy feedback runs failed. See {LOG_DIR}")


def parse_set(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def selected_configs(cells: set[str], strategies: set[str]) -> list[Path]:
    rows = read_csv(ECO_DIR / "eco_variant_manifest.csv")
    configs: list[Path] = []
    for row in rows:
        if row["sweep_cell_id"] not in cells or row["eco_strategy"] not in strategies:
            continue
        suffix = f"sumo_eco_{row['eco_strategy']}_{row['sweep_cell_id']}_twcap_feedback_v1_20it"
        runtime_dir = f"matsim_2025_B3_full_behavior_{suffix}"
        config = RUNTIME_ROOT / runtime_dir / "config.xml"
        if not config.exists():
            raise SystemExit(f"Missing runtime config: {config}")
        configs.append(config)
    return configs


def run_one(config: Path) -> dict[str, str]:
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
    log_file = LOG_DIR / f"{runtime_dir}.log"
    log_file.write_text(result.stdout + ("\nSTDERR:\n" + result.stderr if result.stderr else ""), encoding="utf-8")
    return {
        "runtime_dir": runtime_dir,
        "exit_code": str(result.returncode),
        "elapsed_s": f"{elapsed:.3f}",
        "log_file": log_file.relative_to(ROOT).as_posix(),
    }


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def read_statuses(path: Path) -> list[dict[str, str]]:
    return read_csv(path)


def merge_statuses(existing: list[dict[str, str]], new_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    merged = {row["runtime_dir"]: row for row in existing}
    for row in new_rows:
        merged[row["runtime_dir"]] = row
    return sorted(merged.values(), key=lambda row: row["runtime_dir"])


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()

