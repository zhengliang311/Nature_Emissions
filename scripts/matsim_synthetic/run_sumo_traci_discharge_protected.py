"""Run the TraCI discharge-protected eco-driving controller."""

from __future__ import annotations

import argparse
import csv
import sys
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
TRACI_DIR = PHASE3 / "sumo_traci_discharge_protected_v1"
RUN_ROOT = PHASE3 / "runs"
PROTECTED_ROLES = {"upstream_approach", "bottleneck"}


@dataclass(frozen=True)
class VehicleParams:
    accel: float
    decel: float
    sigma: float
    tau: float
    min_gap: float


ECO_PARAMS = VehicleParams(accel=1.30, decel=4.00, sigma=0.25, tau=1.00, min_gap=2.00)
DISCHARGE_PARAMS = VehicleParams(accel=1.50, decel=4.50, sigma=0.50, tau=1.00, min_gap=2.00)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sumo-binary", default="sumo")
    parser.add_argument("--sumo-tools", default=None, help="Optional SUMO tools directory for importing traci.")
    parser.add_argument("--cells", default="d2_b7p0,d3_b5p0,d4_b3p5")
    parser.add_argument("--period", type=float, default=1.0)
    parser.add_argument("--fcd-begin", type=float, default=28_800.0)
    args = parser.parse_args()

    maybe_add_sumo_tools(args.sumo_tools)
    import traci  # type: ignore[import-not-found]

    selected_cells = parse_set(args.cells)
    rows = [row for row in read_csv(TRACI_DIR / "traci_discharge_manifest.csv") if row["sweep_cell_id"] in selected_cells]
    if not rows:
        raise SystemExit("No TraCI discharge-protected runs selected.")

    roles = load_roles()
    statuses: list[dict[str, str]] = []
    for row in rows:
        status = run_one(traci, args.sumo_binary, row, roles, args.period, args.fcd_begin)
        statuses.append(status)
        print(f"{status['traci_run_id']}: exit {status['exit_code']} in {status['elapsed_s']} s")

    status_path = TRACI_DIR / "traci_discharge_run_status.csv"
    existing = read_csv(status_path) if status_path.exists() else []
    statuses = merge_statuses(existing, statuses)
    write_csv(status_path, statuses)
    selected = {row["traci_run_id"] for row in rows}
    failed = [row for row in statuses if row["traci_run_id"] in selected and row["exit_code"] != "0"]
    if failed:
        raise SystemExit(f"{len(failed)} TraCI discharge-protected runs failed.")


def maybe_add_sumo_tools(sumo_tools: str | None) -> None:
    if sumo_tools:
        sys.path.append(sumo_tools)
        return
    for candidate in (Path("D:/Sumo/tools"), Path("C:/Program Files (x86)/Eclipse/Sumo/tools")):
        if candidate.exists():
            sys.path.append(str(candidate))
            return


def run_one(
    traci_module: object,
    sumo_binary: str,
    row: dict[str, str],
    roles: dict[str, str],
    period: float,
    fcd_begin: float,
) -> dict[str, str]:
    run_id = row["traci_run_id"]
    config = TRACI_DIR / "configs" / f"{run_id}.sumocfg"
    run_dir = RUN_ROOT / f"sumo_traci_{run_id}"
    fcd_path = TRACI_DIR / "fcd" / f"{run_id}.fcd.xml"
    log_path = TRACI_DIR / "logs" / f"{run_id}.log"
    fcd_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    command = [
        sumo_binary,
        "-c",
        str(config),
        "--fcd-output",
        str(fcd_path),
        "--fcd-output.acceleration",
        "--device.fcd.period",
        f"{period:.3f}",
        "--device.fcd.begin",
        f"{fcd_begin:.3f}",
        "--no-step-log",
        "true",
    ]
    counters: Counter[str] = Counter()
    unique_vehicles: set[str] = set()
    error_messages: list[str] = []
    start = time.monotonic()
    exit_code = 0
    try:
        traci_module.start(command)
        while traci_module.simulation.getMinExpectedNumber() > 0:
            traci_module.simulationStep()
            for vehicle_id in traci_module.vehicle.getIDList():
                unique_vehicles.add(vehicle_id)
                edge_id = traci_module.vehicle.getRoadID(vehicle_id)
                role = roles.get(edge_id, "unmapped_or_internal")
                if role in PROTECTED_ROLES:
                    params = DISCHARGE_PARAMS
                    mode = "discharge"
                else:
                    params = ECO_PARAMS
                    mode = "eco"
                counters[f"{mode}_samples"] += 1
                counters[f"role_{role}_samples"] += 1
                counters["control_samples"] += 1
                apply_params(traci_module, vehicle_id, params, counters, error_messages)
    except Exception as exc:  # pragma: no cover - exercised by external SUMO runtime
        exit_code = 1
        error_messages.append(f"{type(exc).__name__}: {exc}")
    finally:
        try:
            traci_module.close()
        except Exception as exc:  # pragma: no cover
            error_messages.append(f"close error: {type(exc).__name__}: {exc}")

    elapsed = time.monotonic() - start
    log_lines = [
        f"command: {' '.join(command)}",
        f"elapsed_s: {elapsed:.3f}",
        f"exit_code: {exit_code}",
        f"unique_vehicles: {len(unique_vehicles)}",
    ]
    for key in sorted(counters):
        log_lines.append(f"{key}: {counters[key]}")
    if error_messages:
        log_lines.extend(["errors:", *error_messages[:20]])
    log_path.write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    return {
        "traci_run_id": run_id,
        "sweep_cell_id": row["sweep_cell_id"],
        "eco_strategy": row["eco_strategy"],
        "exit_code": str(exit_code),
        "elapsed_s": f"{elapsed:.3f}",
        "unique_vehicles_controlled": str(len(unique_vehicles)),
        "control_samples": str(counters["control_samples"]),
        "eco_samples": str(counters["eco_samples"]),
        "discharge_samples": str(counters["discharge_samples"]),
        "control_errors": str(counters["control_errors"]),
        "run_dir": run_dir.relative_to(ROOT).as_posix(),
        "fcd_file": fcd_path.relative_to(ROOT).as_posix(),
        "log_file": log_path.relative_to(ROOT).as_posix(),
    }


def apply_params(
    traci_module: object,
    vehicle_id: str,
    params: VehicleParams,
    counters: Counter[str],
    error_messages: list[str],
) -> None:
    try:
        traci_module.vehicle.setAccel(vehicle_id, params.accel)
        traci_module.vehicle.setDecel(vehicle_id, params.decel)
        traci_module.vehicle.setImperfection(vehicle_id, params.sigma)
        traci_module.vehicle.setTau(vehicle_id, params.tau)
        traci_module.vehicle.setMinGap(vehicle_id, params.min_gap)
    except Exception as exc:  # pragma: no cover - depends on SUMO vehicle lifecycle edge cases
        counters["control_errors"] += 1
        if len(error_messages) < 20:
            error_messages.append(f"{vehicle_id}: {type(exc).__name__}: {exc}")


def load_roles() -> dict[str, str]:
    roles: dict[str, str] = {}
    with (SCENARIO / "mapping" / "micro_region_links.csv").open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            roles[row["matsim_link_id"]] = row["role"]
    return roles


def parse_set(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def merge_statuses(existing: list[dict[str, str]], new_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    merged = {row["traci_run_id"]: row for row in existing}
    for row in new_rows:
        merged[row["traci_run_id"]] = row
    return sorted(merged.values(), key=lambda row: row["traci_run_id"])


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
