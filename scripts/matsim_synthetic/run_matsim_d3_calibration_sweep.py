"""Run MATSim variants for the D3 mild/neutral calibration sweep."""

from __future__ import annotations

import argparse
import csv
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import prepare_d3_calibration_sweep as calibration


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
RUNTIME_ROOT = SCENARIO / "runtime"
LOG_DIR = PHASE3 / "matsim_d3_calibration_sweep_logs"
STATUS_FILE = PHASE3 / "matsim_d3_calibration_sweep_run_status.csv"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", default=",".join(calibration.DEFAULT_CELLS))
    parser.add_argument("--route-guards", default="")
    parser.add_argument("--demand-guards", default="")
    parser.add_argument("--seeds", default="")
    parser.add_argument("--manifest", default=str(calibration.CALIBRATION_MANIFEST.relative_to(ROOT)))
    parser.add_argument("--log-dir", default=str(LOG_DIR.relative_to(ROOT)))
    parser.add_argument("--status-file", default=str(STATUS_FILE.relative_to(ROOT)))
    parser.add_argument("--concurrency", type=int, default=6)
    args = parser.parse_args()

    manifest_path = rooted_path(args.manifest)
    log_dir = rooted_path(args.log_dir)
    status_file = rooted_path(args.status_file)
    configs = selected_configs(
        manifest_path=manifest_path,
        cells=parse_set(args.cells),
        route_guards=parse_optional_levels(args.route_guards),
        demand_guards=parse_optional_levels(args.demand_guards),
        seeds=parse_optional_ints(args.seeds),
    )
    if not configs:
        raise SystemExit("No D3 calibration MATSim configs selected.")

    log_dir.mkdir(parents=True, exist_ok=True)
    statuses: list[dict[str, str]] = []
    with ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as executor:
        futures = {executor.submit(run_one, config, log_dir): config for config in configs}
        for future in as_completed(futures):
            status = future.result()
            statuses.append(status)
            print(f"{status['runtime_dir']}: exit {status['exit_code']} in {status['elapsed_s']} s")

    existing = read_csv(status_file) if status_file.exists() else []
    statuses = merge_statuses(existing, statuses)
    write_csv(status_file, statuses)
    selected_names = {config.parent.name for config in configs}
    failed = [row for row in statuses if row["runtime_dir"] in selected_names and row["exit_code"] != "0"]
    if failed:
        raise SystemExit(f"{len(failed)} D3 calibration MATSim runs failed. See {log_dir}")


def selected_configs(
    manifest_path: Path,
    cells: set[str],
    route_guards: set[str] | None,
    demand_guards: set[str] | None,
    seeds: set[str] | None,
) -> list[Path]:
    if not manifest_path.exists():
        raise SystemExit(f"Missing calibration manifest: {manifest_path}")
    configs: list[Path] = []
    for row in read_csv(manifest_path):
        if row["sweep_cell_id"] not in cells:
            continue
        if route_guards is not None and row["route_guard"] not in route_guards:
            continue
        if demand_guards is not None and row["demand_guard"] not in demand_guards:
            continue
        if seeds is not None and row.get("random_seed", "") not in seeds:
            continue
        config = RUNTIME_ROOT / row["runtime_dir"] / "config.xml"
        if not config.exists():
            raise SystemExit(f"Missing runtime config: {config}")
        configs.append(config)
    return sorted(configs)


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


def parse_set(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def parse_optional_levels(value: str) -> set[str] | None:
    if not value.strip():
        return None
    return {calibration.fmt_level(float(item.strip())) for item in value.split(",") if item.strip()}


def parse_optional_ints(value: str) -> set[str] | None:
    if not value.strip():
        return None
    return {str(int(item.strip())) for item in value.split(",") if item.strip()}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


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
