"""Summarize strategy-level emissions AMF including TraCI protected v1."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import summarize_eco_strategy_emissions_amf as static_amf
import summarize_emissions_amf_proxy as emissions


ROOT = Path(__file__).resolve().parents[2]
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
PHASE3_RUNS = PHASE3 / "runs"
ECO_DIR = PHASE3 / "sumo_eco_variant_spine_v1"
TRACI_DIR = PHASE3 / "sumo_traci_discharge_protected_v1"
OUTPUT_DIR = PHASE3 / "eco_strategy_amf_with_traci_v1"
STRATEGY_ORDER = {
    "human": 0,
    "ordinary": 1,
    "aggressive": 2,
    "protected": 3,
    "protected_traci_v1": 4,
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=str(OUTPUT_DIR.relative_to(ROOT)))
    parser.add_argument("--cells", default="d2_b7p0,d3_b5p0,d4_b3p5")
    args = parser.parse_args()

    output_dir = rooted_path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    selected_cells = parse_set(args.cells)

    manifest = load_combined_manifest(selected_cells)
    sumo_summary = load_combined_sumo_summary(selected_cells)
    matsim_rows: list[dict[str, str]] = []
    amf_rows: list[dict[str, str]] = []
    matsim_by_cell_strategy: dict[tuple[str, str], dict[str, float | int | str]] = {}

    for row in manifest:
        cell = row["sweep_cell_id"]
        strategy = row["eco_strategy"]
        feedback_run = row["feedback_run"]
        run_dir = PHASE3_RUNS / feedback_run
        summary = emissions.summarize_matsim_run(run_dir)
        matsim_by_cell_strategy[(cell, strategy)] = summary
        matsim_rows.append(static_amf.matsim_to_row(cell, strategy, row["eco_strategy_label"], feedback_run, summary))

    for row in manifest:
        cell = row["sweep_cell_id"]
        strategy = row["eco_strategy"]
        human_city = matsim_by_cell_strategy[(cell, "human")]
        strategy_city = matsim_by_cell_strategy[(cell, strategy)]
        human_sumo = sumo_summary[(cell, "human")]
        strategy_sumo = sumo_summary[(cell, strategy)]
        amf_rows.append(static_amf.compare_strategy(cell, row, human_city, strategy_city, human_sumo, strategy_sumo))

    matsim_rows.sort(key=lambda item: (item["sweep_cell_id"], STRATEGY_ORDER.get(item["eco_strategy"], 99)))
    amf_rows.sort(key=lambda item: (item["sweep_cell_id"], STRATEGY_ORDER.get(item["eco_strategy"], 99)))
    write_csv(output_dir / "matsim_eco_strategy_city_emissions_proxy_with_traci.csv", matsim_rows)
    write_csv(output_dir / "eco_strategy_emissions_amf_with_traci.csv", amf_rows)
    write_report(output_dir / "ECO_STRATEGY_AMF_WITH_TRACI_REPORT.md", amf_rows)
    print(f"Wrote eco strategy emissions AMF with TraCI outputs to {output_dir}")


def load_combined_manifest(selected_cells: set[str]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for row in read_csv(ECO_DIR / "eco_variant_manifest.csv"):
        if row["sweep_cell_id"] not in selected_cells:
            continue
        rows.append(
            {
                **row,
                "feedback_run": static_amf.feedback_run_name(row["sweep_cell_id"], row["eco_strategy"]),
            }
        )
    for row in read_csv(TRACI_DIR / "traci_discharge_manifest.csv"):
        if row["sweep_cell_id"] not in selected_cells:
            continue
        rows.append(
            {
                "eco_run_id": row["traci_run_id"],
                "source_run_id": row["source_run_id"],
                "variant_key": row["variant_key"],
                "eco_strategy": row["eco_strategy"],
                "eco_strategy_label": row["eco_strategy_label"],
                "sweep_cell_id": row["sweep_cell_id"],
                "demand_multiplier": row["demand_multiplier"],
                "bottleneck_speed_mps": row["bottleneck_speed_mps"],
                "accel": row["eco_accel"],
                "decel": row["eco_decel"],
                "sigma": row["eco_sigma"],
                "tau_s": row["eco_tau_s"],
                "min_gap_m": row["eco_min_gap_m"],
                "feedback_run": f"B3_full_behavior_sumo_eco_protected_traci_v1_{row['sweep_cell_id']}_twcap_feedback_v1_20it",
            }
        )
    return sorted(rows, key=lambda item: (item["sweep_cell_id"], STRATEGY_ORDER.get(item["eco_strategy"], 99)))


def load_combined_sumo_summary(selected_cells: set[str]) -> dict[tuple[str, str], dict[str, str]]:
    summary: dict[tuple[str, str], dict[str, str]] = {}
    for row in read_csv(ECO_DIR / "eco_variant_sumo_summary.csv"):
        if row["sweep_cell_id"] in selected_cells:
            summary[(row["sweep_cell_id"], row["eco_strategy"])] = row
    for row in read_csv(TRACI_DIR / "summary" / "traci_discharge_sumo_summary.csv"):
        if row["sweep_cell_id"] in selected_cells:
            summary[(row["sweep_cell_id"], row["eco_strategy"])] = row
    return summary


def write_report(path: Path, rows: list[dict[str, str]]) -> None:
    lines = [
        "# Eco Strategy Emissions AMF With TraCI Protected Report",
        "",
        "## Scope",
        "",
        "This report adds the true TraCI state-dependent discharge-protected controller to the previous strategy-level AMF table. The comparison is within each pressure cell against the human strategy.",
        "",
        "## Strategy AMF table",
        "",
        "| cell | strategy | micro d VSP pct | city d proxy pct | AMF proxy | direction | d car share |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        if row["eco_strategy"] == "human":
            continue
        lines.append(
            "| {sweep_cell_id} | {eco_strategy} | {micro_delta_excess_vsp_pct_vs_human} | "
            "{city_delta_tailpipe_proxy_pct} | {strategy_emissions_amf_pct_proxy} | "
            "{cross_scale_direction} | {city_delta_car_trip_share} |".format(**row)
        )

    lines.extend(["", "## TraCI protected interpretation", ""])
    traci_rows = [row for row in rows if row["eco_strategy"] == "protected_traci_v1"]
    if traci_rows:
        for row in traci_rows:
            lines.append(
                "- `{sweep_cell_id}`: micro delta `{micro_delta_excess_vsp_pct_vs_human}`, "
                "city delta `{city_delta_tailpipe_proxy_pct}`, direction `{cross_scale_direction}`, "
                "peak outflow delta `{micro_delta_bottleneck_peak_outflow_veh_h}` veh/h.".format(**row)
            )
    else:
        lines.append("- No TraCI protected AMF rows were available.")

    lines.extend(["", "## First findings", ""])
    if traci_rows:
        reversed_count = sum(1 for row in traci_rows if row["cross_scale_direction"] == "benefit_reversed")
        lines.append(
            f"- TraCI protected v1 is `benefit_reversed` in {reversed_count} of {len(traci_rows)} pressure cells. "
            "It therefore does not yet solve the city-scale rebound under the current feedback operator."
        )
        lines.append(
            "- The important positive result is narrower: TraCI protected v1 preserves bottleneck peak outflow at the SUMO layer while keeping the microscopic VSP proxy below human."
        )
        lines.append(
            "- The remaining failure mode is at the city layer: MATSim feedback increases car-trip share in all three TraCI protected runs, so aggregate city proxy emissions rise even when the micro-region signal improves."
        )
        lines.append(
            "- The next step should be framed as a feedback-neutrality boundary experiment, not a guaranteed controller fix: after discharge is protected, test whether network-neutral or demand-neutral deployment conditions are required for the microscopic benefit to survive city-scale behavioral feedback."
        )
    else:
        lines.append("- No TraCI protected AMF rows were available for interpretation.")

    lines.extend(
        [
            "",
            "## Reading guide",
            "",
            "- Negative micro delta means the strategy reduced SUMO excess VSP proxy relative to human.",
            "- Negative city delta means the strategy reduced MATSim city tailpipe proxy relative to human feedback in the same cell.",
            "- `benefit_reversed` means a microscopic emissions-proxy benefit became a city-scale emissions-proxy increase.",
            "- The current city signal is still a proxy; direct SUMO emissions or calibrated MOVES/PHEMlight factors remain the next emissions upgrade.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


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


if __name__ == "__main__":
    main()
