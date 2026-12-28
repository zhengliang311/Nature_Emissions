"""Run generated SUMO micro-region sweep configs with bounded parallelism."""

from __future__ import annotations

import argparse
import csv
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
SWEEP_DIR = PHASE3 / "sumo_micro_region_sweep_v1"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sumo-binary", default="sumo")
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--cells", help="Comma-separated sweep cell ids to run.")
    parser.add_argument("--variants", help="Comma-separated variant keys to run, e.g. B1,B2,B3.")
    args = parser.parse_args()

    logs_dir = SWEEP_DIR / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    rows = filter_rows(read_manifest(), args.cells, args.variants)
    if not rows:
        raise SystemExit("No sweep rows selected.")

    statuses: list[dict[str, str]] = []
    with ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as executor:
        futures = {executor.submit(run_one, args.sumo_binary, row, logs_dir): row for row in rows}
        for future in as_completed(futures):
            status = future.result()
            statuses.append(status)
            print(f"{status['sweep_run_id']}: exit {status['exit_code']} in {status['elapsed_s']} s")

    statuses.sort(key=lambda row: row["sweep_run_id"])
    write_csv(SWEEP_DIR / "sweep_run_status.csv", statuses)
    failed = [row for row in statuses if row["exit_code"] != "0"]
    if failed:
        raise SystemExit(f"{len(failed)} SUMO sweep runs failed. See {logs_dir}")


def read_manifest() -> list[dict[str, str]]:
    with (SWEEP_DIR / "sweep_manifest.csv").open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def filter_rows(rows: list[dict[str, str]], cells: str | None, variants: str | None) -> list[dict[str, str]]:
    selected_cells = parse_set(cells)
    selected_variants = parse_set(variants)
    return [
        row
        for row in rows
        if (not selected_cells or row["sweep_cell_id"] in selected_cells)
        and (not selected_variants or row["variant_key"] in selected_variants)
    ]


def parse_set(value: str | None) -> set[str]:
    if not value:
        return set()
    return {item.strip() for item in value.split(",") if item.strip()}


def run_one(sumo_binary: str, row: dict[str, str], logs_dir: Path) -> dict[str, str]:
    run_id = row["sweep_run_id"]
    config = SWEEP_DIR / "configs" / f"{run_id}.sumocfg"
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
    (logs_dir / f"{run_id}.log").write_text(log_text, encoding="utf-8")
    return {
        "sweep_run_id": run_id,
        "sweep_cell_id": row["sweep_cell_id"],
        "variant_key": row["variant_key"],
        "exit_code": str(result.returncode),
        "elapsed_s": f"{elapsed:.3f}",
        "log_file": (logs_dir / f"{run_id}.log").relative_to(ROOT).as_posix(),
    }


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
