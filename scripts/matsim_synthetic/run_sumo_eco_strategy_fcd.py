"""Run SUMO eco-driving strategy spine with trajectory-level FCD output."""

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
FCD_DIR = ECO_DIR / "fcd"
STATUS_FILE = ECO_DIR / "eco_strategy_fcd_run_status.csv"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sumo-binary", default="sumo")
    parser.add_argument("--cells", default="d2_b7p0,d3_b5p0,d4_b3p5")
    parser.add_argument("--strategies", default="human,ordinary,aggressive,protected")
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--period", type=float, default=1.0)
    parser.add_argument("--begin", type=float, default=28_800.0)
    args = parser.parse_args()

    FCD_DIR.mkdir(parents=True, exist_ok=True)
    rows = filter_rows(read_csv(ECO_DIR / "eco_variant_manifest.csv"), parse_set(args.cells), parse_set(args.strategies))
    if not rows:
        raise SystemExit("No eco strategy FCD runs selected.")

    statuses: list[dict[str, str]] = []
    with ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as executor:
        futures = {
            executor.submit(run_one, args.sumo_binary, row, args.period, args.begin): row
            for row in rows
        }
        for future in as_completed(futures):
            status = future.result()
            statuses.append(status)
            print(f"{status['eco_run_id']}: exit {status['exit_code']} in {status['elapsed_s']} s")

    existing = read_csv(STATUS_FILE) if STATUS_FILE.exists() else []
    statuses = merge_statuses(existing, statuses)
    write_csv(STATUS_FILE, statuses)
    selected = {row["eco_run_id"] for row in rows}
    failed = [row for row in statuses if row["eco_run_id"] in selected and row["exit_code"] != "0"]
    if failed:
        raise SystemExit(f"{len(failed)} SUMO FCD runs failed.")


def filter_rows(rows: list[dict[str, str]], cells: set[str], strategies: set[str]) -> list[dict[str, str]]:
    return [
        row
        for row in rows
        if row["sweep_cell_id"] in cells and row["eco_strategy"] in strategies
    ]


def parse_set(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def run_one(sumo_binary: str, row: dict[str, str], period: float, begin: float) -> dict[str, str]:
    run_id = row["eco_run_id"]
    config = ECO_DIR / "configs" / f"{run_id}.sumocfg"
    output = FCD_DIR / f"{run_id}.fcd.xml"
    start = time.monotonic()
    result = subprocess.run(
        [
            sumo_binary,
            "-c",
            str(config),
            "--fcd-output",
            str(output),
            "--fcd-output.acceleration",
            "--device.fcd.period",
            f"{period:.3f}",
            "--device.fcd.begin",
            f"{begin:.3f}",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    elapsed = time.monotonic() - start
    log_path = ECO_DIR / "logs" / f"{run_id}_fcd.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(result.stdout + ("\nSTDERR:\n" + result.stderr if result.stderr else ""), encoding="utf-8")
    return {
        "eco_run_id": run_id,
        "sweep_cell_id": row["sweep_cell_id"],
        "eco_strategy": row["eco_strategy"],
        "exit_code": str(result.returncode),
        "elapsed_s": f"{elapsed:.3f}",
        "fcd_file": output.relative_to(ROOT).as_posix(),
        "log_file": log_path.relative_to(ROOT).as_posix(),
    }


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def merge_statuses(existing: list[dict[str, str]], new_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    merged = {row["eco_run_id"]: row for row in existing}
    for row in new_rows:
        merged[row["eco_run_id"]] = row
    return sorted(merged.values(), key=lambda row: row["eco_run_id"])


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

