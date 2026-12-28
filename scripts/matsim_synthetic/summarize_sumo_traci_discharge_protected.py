"""Summarize TraCI discharge-protected SUMO runs against the eco strategy spine."""

from __future__ import annotations

import argparse
import csv
import statistics
import xml.etree.ElementTree as ET
from pathlib import Path

import summarize_sumo_eco_strategy_fcd as fcd_summary
import summarize_sumo_eco_variant_spine as eco_summary


ROOT = Path(__file__).resolve().parents[2]
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
ECO_DIR = PHASE3 / "sumo_eco_variant_spine_v1"
TRACI_DIR = PHASE3 / "sumo_traci_discharge_protected_v1"
RUN_ROOT = PHASE3 / "runs"
OUTPUT_DIR = TRACI_DIR / "summary"
STRATEGY_ORDER = {
    "human": 0,
    "ordinary": 1,
    "aggressive": 2,
    "protected": 3,
    "protected_traci_v1": 4,
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", default="d2_b7p0,d3_b5p0,d4_b3p5")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    selected_cells = parse_set(args.cells)
    traci_rows = [
        row
        for row in read_csv(TRACI_DIR / "traci_discharge_manifest.csv")
        if row["sweep_cell_id"] in selected_cells
    ]
    if not traci_rows:
        raise SystemExit("No TraCI discharge-protected rows selected.")

    roles = eco_summary.load_roles()
    traci_summary_rows = []
    traci_fcd_rows = []
    for row in traci_rows:
        run_dir = RUN_ROOT / f"sumo_traci_{row['traci_run_id']}"
        if not (run_dir / "tripinfo.xml").exists():
            continue
        traci_summary_rows.append(summarize_traci_run(row, run_dir, roles))
        fcd_path = TRACI_DIR / "fcd" / f"{row['traci_run_id']}.fcd.xml"
        if fcd_path.exists():
            traci_fcd_rows.append(fcd_summary.summarize_fcd(normalize_for_fcd(row), fcd_path))

    if not traci_summary_rows:
        raise SystemExit("No completed TraCI discharge-protected runs found.")

    base_summary_rows = load_base_rows(selected_cells)
    combined_rows = sorted(
        base_summary_rows + traci_summary_rows,
        key=lambda row: (row["sweep_cell_id"], STRATEGY_ORDER.get(row["eco_strategy"], 99)),
    )
    combined_delta_rows = eco_summary.build_delta_rows(combined_rows)

    write_csv(OUTPUT_DIR / "traci_discharge_sumo_summary.csv", traci_summary_rows)
    write_csv(OUTPUT_DIR / "combined_sumo_summary_with_traci.csv", combined_rows)
    write_csv(OUTPUT_DIR / "combined_delta_vs_human_with_traci.csv", combined_delta_rows)

    if traci_fcd_rows:
        base_fcd_rows = load_base_fcd_rows(selected_cells)
        combined_fcd_rows = sorted(
            base_fcd_rows + traci_fcd_rows,
            key=lambda row: (row["sweep_cell_id"], STRATEGY_ORDER.get(row["eco_strategy"], 99)),
        )
        combined_fcd_delta = fcd_summary.build_delta_rows(combined_fcd_rows)
        write_csv(OUTPUT_DIR / "traci_discharge_fcd_vsp_summary.csv", traci_fcd_rows)
        write_csv(OUTPUT_DIR / "combined_fcd_vsp_summary_with_traci.csv", combined_fcd_rows)
        write_csv(OUTPUT_DIR / "combined_fcd_vsp_delta_vs_human_with_traci.csv", combined_fcd_delta)
    else:
        combined_fcd_rows = []
        combined_fcd_delta = []

    statuses = read_csv(TRACI_DIR / "traci_discharge_run_status.csv") if (TRACI_DIR / "traci_discharge_run_status.csv").exists() else []
    write_report(
        OUTPUT_DIR / "TRACI_DISCHARGE_PROTECTED_REPORT.md",
        combined_rows,
        combined_delta_rows,
        combined_fcd_rows,
        combined_fcd_delta,
        statuses,
    )
    print(f"Wrote TraCI discharge-protected summary to {OUTPUT_DIR}")


def summarize_traci_run(row: dict[str, str], run_dir: Path, roles: dict[str, str]) -> dict[str, str]:
    trip = eco_summary.summarize_tripinfo(run_dir / "tripinfo.xml")
    edge = eco_summary.summarize_edge_data(run_dir / "edge_60s.xml", roles)
    final = eco_summary.summarize_final_step(run_dir / "summary.xml")
    return {
        "eco_run_id": row["traci_run_id"],
        "sweep_cell_id": row["sweep_cell_id"],
        "demand_multiplier": row["demand_multiplier"],
        "bottleneck_speed_mps": row["bottleneck_speed_mps"],
        "eco_strategy": row["eco_strategy"],
        "eco_strategy_label": row["eco_strategy_label"],
        "accel": row["eco_accel"],
        "decel": row["eco_decel"],
        "sigma": row["eco_sigma"],
        "tau_s": row["eco_tau_s"],
        "min_gap_m": row["eco_min_gap_m"],
        **trip,
        **edge,
        **final,
    }


def normalize_for_fcd(row: dict[str, str]) -> dict[str, str]:
    return {
        "eco_run_id": row["traci_run_id"],
        "sweep_cell_id": row["sweep_cell_id"],
        "demand_multiplier": row["demand_multiplier"],
        "bottleneck_speed_mps": row["bottleneck_speed_mps"],
        "eco_strategy": row["eco_strategy"],
        "eco_strategy_label": row["eco_strategy_label"],
    }


def load_base_rows(selected_cells: set[str]) -> list[dict[str, str]]:
    path = ECO_DIR / "eco_variant_sumo_summary.csv"
    if not path.exists():
        return []
    return [row for row in read_csv(path) if row["sweep_cell_id"] in selected_cells]


def load_base_fcd_rows(selected_cells: set[str]) -> list[dict[str, str]]:
    path = ECO_DIR / "trajectory_vsp" / "eco_strategy_fcd_vsp_summary.csv"
    if not path.exists():
        return []
    return [row for row in read_csv(path) if row["sweep_cell_id"] in selected_cells]


def write_report(
    path: Path,
    rows: list[dict[str, str]],
    delta_rows: list[dict[str, str]],
    fcd_rows: list[dict[str, str]],
    fcd_delta_rows: list[dict[str, str]],
    statuses: list[dict[str, str]],
) -> None:
    lines = [
        "# TraCI Discharge-Protected Eco-Driving Report",
        "",
        "## Scope",
        "",
        "This test replaces the previous static `protected` proxy with a TraCI state controller. Vehicles use ordinary eco-smoothing away from the bottleneck and switch to human-like discharge parameters on `upstream_approach` and `bottleneck` links.",
        "",
        "## SUMO summary",
        "",
        "| cell | strategy | veh | mean time loss (s) | wait (s) | excess VSP % | bottleneck peak outflow (veh/h) | teleports |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            "| {sweep_cell_id} | {eco_strategy} | {vehicle_count} | {mean_time_loss_s} | "
            "{mean_waiting_time_s} | {excess_vsp_proxy_pct_vs_distance} | "
            "{bottleneck_peak_outflow_veh_h} | {final_teleports} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## Delta vs human",
            "",
            "| cell | strategy | d time loss (s) | d wait (s) | d excess VSP pct | d peak outflow (veh/h) |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for row in delta_rows:
        if row["eco_strategy"] == "human":
            continue
        lines.append(
            "| {sweep_cell_id} | {eco_strategy} | {delta_mean_time_loss_vs_human_s} | "
            "{delta_mean_waiting_time_vs_human_s} | {delta_excess_vsp_proxy_pct_vs_human} | "
            "{delta_bottleneck_peak_outflow_vs_human_veh_h} |".format(**row)
        )

    if fcd_rows:
        lines.extend(
            [
                "",
                "## Trajectory VSP summary",
                "",
                "| cell | strategy | mean abs accel | idle share | hard brake | high VSP >=9 |",
                "|---|---:|---:|---:|---:|---:|",
            ]
        )
        for row in fcd_rows:
            lines.append(
                "| {sweep_cell_id} | {eco_strategy} | {mean_abs_accel_mps2} | "
                "{idle_sample_share} | {hard_brake_sample_share} | {high_vsp_share_ge_9} |".format(**row)
            )
        lines.extend(
            [
                "",
                "## Trajectory deltas vs human",
                "",
                "| cell | strategy | d mean abs accel | d idle | d hard brake | d high VSP >=9 |",
                "|---|---:|---:|---:|---:|---:|",
            ]
        )
        for row in fcd_delta_rows:
            if row["eco_strategy"] == "human":
                continue
            lines.append(
                "| {sweep_cell_id} | {eco_strategy} | {delta_mean_abs_accel_mps2_vs_human} | "
                "{delta_idle_sample_share_vs_human} | {delta_hard_brake_sample_share_vs_human} | "
                "{delta_high_vsp_share_ge_9_vs_human} |".format(**row)
            )

    lines.extend(["", "## Controller exposure", ""])
    exposure_rows = [row for row in statuses if row.get("exit_code") == "0"]
    if exposure_rows:
        lines.extend(
            [
                "| run | eco samples | discharge samples | discharge share | control errors |",
                "|---|---:|---:|---:|---:|",
            ]
        )
        for row in exposure_rows:
            eco_samples = safe_float(row.get("eco_samples"))
            discharge_samples = safe_float(row.get("discharge_samples"))
            total = eco_samples + discharge_samples
            lines.append(
                f"| {row['traci_run_id']} | {row.get('eco_samples', '')} | {row.get('discharge_samples', '')} | "
                f"{fmt(discharge_samples / total if total else 0.0)} | {row.get('control_errors', '')} |"
            )
    else:
        lines.append("No successful controller exposure rows were found.")

    lines.extend(["", "## First findings", ""])
    findings = infer_findings(delta_rows, fcd_delta_rows)
    lines.extend(f"- {finding}" for finding in findings)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def infer_findings(delta_rows: list[dict[str, str]], fcd_delta_rows: list[dict[str, str]]) -> list[str]:
    traci_deltas = [row for row in delta_rows if row["eco_strategy"] == "protected_traci_v1"]
    if not traci_deltas:
        return ["No completed TraCI protected rows were available for interpretation."]
    outflow_losses = [
        safe_float(row["delta_bottleneck_peak_outflow_vs_human_veh_h"]) for row in traci_deltas
    ]
    excess_deltas = [safe_float(row["delta_excess_vsp_proxy_pct_vs_human"]) for row in traci_deltas]
    negative_outflow_count = sum(1 for value in outflow_losses if value < -1e-9)
    findings = [
        f"TraCI protected v1 completed {len(traci_deltas)} pressure-cell run(s), allowing the static protected proxy to be replaced by a state-dependent controller test.",
        f"Peak-outflow delta vs human ranges from {fmt(min(outflow_losses))} to {fmt(max(outflow_losses))} veh/h, with {negative_outflow_count} negative cell(s); non-negative values support the discharge-protection premise.",
        f"Mean excess-VSP-proxy delta vs human is {fmt(statistics.fmean(excess_deltas))}; negative values indicate retained microscopic emissions benefit, while positive values indicate delay/idling penalties dominate.",
    ]
    traci_fcd = [row for row in fcd_delta_rows if row["eco_strategy"] == "protected_traci_v1"]
    if traci_fcd:
        accel_deltas = [safe_float(row["delta_mean_abs_accel_mps2_vs_human"]) for row in traci_fcd]
        high_vsp_deltas = [safe_float(row["delta_high_vsp_share_ge_9_vs_human"]) for row in traci_fcd]
        findings.append(
            f"Trajectory deltas show mean absolute-acceleration change {fmt(statistics.fmean(accel_deltas))} and high-VSP-share change {fmt(statistics.fmean(high_vsp_deltas))} vs human."
        )
    return findings


def parse_set(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def safe_float(value: str | None) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def fmt(value: float) -> str:
    return f"{value:.6f}"


if __name__ == "__main__":
    main()
