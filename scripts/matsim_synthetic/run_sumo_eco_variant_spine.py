"""Run SUMO eco-driving strategy spine configs with bounded parallelism."""

from __future__ import annotations

import argparse
import csv
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
ECO_DIR = PHASE3 / "sumo_eco_variant_spine_v1"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sumo-binary", default="sumo")
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--cells", help="Comma-separated cell ids, e.g. d3_b5p0.")
    parser.add_argument("--strategies", help="Comma-separated strategy keys, e.g. human,ordinary.")
    args = parser.parse_args()

    rows = filter_rows(read_manifest(), args.cells, args.strategies)
    if not rows:
        raise SystemExit("No eco strategy runs selected.")

    logs_dir = ECO_DIR / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    statuses: list[dict[str, str]] = []
    with ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as executor:
        futures = {executor.submit(run_one, args.sumo_binary, row, logs_dir): row for row in rows}
        for future in as_completed(futures):
            status = future.result()
            statuses.append(status)
            print(f"{status['eco_run_id']}: exit {status['exit_code']} in {status['elapsed_s']} s")

    statuses.sort(key=lambda row: row["eco_run_id"])
    status_path = ECO_DIR / "eco_variant_run_status.csv"
    if status_path.exists():
        statuses = merge_statuses(read_csv(status_path), statuses)
    write_csv(status_path, statuses)
    failed = [row for row in statuses if row["exit_code"] != "0"]
    if failed:
        raise SystemExit(f"{len(failed)} SUMO eco strategy runs failed. See {logs_dir}")


def read_manifest() -> list[dict[str, str]]:
    return read_csv(ECO_DIR / "eco_variant_manifest.csv")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def filter_rows(rows: list[dict[str, str]], cells: str | None, strategies: str | None) -> list[dict[str, str]]:
    selected_cells = parse_set(cells)
    selected_strategies = parse_set(strategies)
    return [
        row
        for row in rows
        if (not selected_cells or row["sweep_cell_id"] in selected_cells)
        and (not selected_strategies or row["eco_strategy"] in selected_strategies)
    ]


def parse_set(value: str | None) -> set[str]:
    if not value:
        return set()
    return {item.strip() for item in value.split(",") if item.strip()}


def run_one(sumo_binary: str, row: dict[str, str], logs_dir: Path) -> dict[str, str]:
    run_id = row["eco_run_id"]
    config = ECO_DIR / "configs" / f"{run_id}.sumocfg"
    start = time.monotonic()
    result = subprocess.run(
        [sumo_binary, "-c", str(config)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    elapsed = time.monotonic() - start
    log_text = result.stdout + ("\nSTDERR:\n" + result.stderr if result.stderr else "")
    log_path = logs_dir / f"{run_id}.log"
    log_path.write_text(log_text, encoding="utf-8")
    return {
        "eco_run_id": run_id,
        "sweep_cell_id": row["sweep_cell_id"],
        "eco_strategy": row["eco_strategy"],
        "exit_code": str(result.returncode),
        "elapsed_s": f"{elapsed:.3f}",
        "log_file": log_path.relative_to(ROOT).as_posix(),
    }


def merge_statuses(existing: list[dict[str, str]], new_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    merged = {row["eco_run_id"]: row for row in existing}
    for row in new_rows:
        merged[row["eco_run_id"]] = row
    return sorted(merged.values(), key=lambda row: row["eco_run_id"])


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()

