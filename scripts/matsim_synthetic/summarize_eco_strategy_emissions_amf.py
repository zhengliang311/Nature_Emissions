"""Summarize strategy-level emissions AMF from eco SUMO feedback MATSim runs."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import summarize_emissions_amf_proxy as emissions


ROOT = Path(__file__).resolve().parents[2]
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
PHASE3_RUNS = PHASE3 / "runs"
ECO_DIR = PHASE3 / "sumo_eco_variant_spine_v1"
OUTPUT_DIR = PHASE3 / "eco_strategy_amf_v1"
STRATEGY_ORDER = {"human": 0, "ordinary": 1, "aggressive": 2, "protected": 3}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=str(OUTPUT_DIR.relative_to(ROOT)))
    args = parser.parse_args()

    output_dir = rooted_path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    manifest = read_csv(ECO_DIR / "eco_variant_manifest.csv")
    sumo_summary = {(row["sweep_cell_id"], row["eco_strategy"]): row for row in read_csv(ECO_DIR / "eco_variant_sumo_summary.csv")}
    matsim_rows: list[dict[str, str]] = []
    amf_rows: list[dict[str, str]] = []
    matsim_by_cell_strategy: dict[tuple[str, str], dict[str, float | int | str]] = {}

    for row in manifest:
        cell = row["sweep_cell_id"]
        strategy = row["eco_strategy"]
        feedback_run = feedback_run_name(cell, strategy)
        run_dir = PHASE3_RUNS / feedback_run
        summary = emissions.summarize_matsim_run(run_dir)
        matsim_by_cell_strategy[(cell, strategy)] = summary
        matsim_rows.append(matsim_to_row(cell, strategy, row["eco_strategy_label"], feedback_run, summary))

    for row in manifest:
        cell = row["sweep_cell_id"]
        strategy = row["eco_strategy"]
        human_city = matsim_by_cell_strategy[(cell, "human")]
        strategy_city = matsim_by_cell_strategy[(cell, strategy)]
        human_sumo = sumo_summary[(cell, "human")]
        strategy_sumo = sumo_summary[(cell, strategy)]
        amf_rows.append(compare_strategy(cell, row, human_city, strategy_city, human_sumo, strategy_sumo))

    matsim_rows.sort(key=lambda item: (item["sweep_cell_id"], STRATEGY_ORDER.get(item["eco_strategy"], 99)))
    amf_rows.sort(key=lambda item: (item["sweep_cell_id"], STRATEGY_ORDER.get(item["eco_strategy"], 99)))
    write_csv(output_dir / "matsim_eco_strategy_city_emissions_proxy.csv", matsim_rows)
    write_csv(output_dir / "eco_strategy_emissions_amf.csv", amf_rows)
    write_report(output_dir / "ECO_STRATEGY_AMF_REPORT.md", amf_rows)
    print(f"Wrote eco strategy emissions AMF outputs to {output_dir}")


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def feedback_run_name(cell: str, strategy: str) -> str:
    return f"B3_full_behavior_sumo_eco_{strategy}_{cell}_twcap_feedback_v1_20it"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def matsim_to_row(
    cell: str,
    strategy: str,
    label: str,
    feedback_run: str,
    summary: dict[str, float | int | str],
) -> dict[str, str]:
    return {
        "sweep_cell_id": cell,
        "eco_strategy": strategy,
        "eco_strategy_label": label,
        "feedback_run": feedback_run,
        **{key: emissions.fmt(value) if isinstance(value, float) else str(value) for key, value in summary.items()},
    }


def compare_strategy(
    cell: str,
    manifest: dict[str, str],
    human_city: dict[str, float | int | str],
    strategy_city: dict[str, float | int | str],
    human_sumo: dict[str, str],
    strategy_sumo: dict[str, str],
) -> dict[str, str]:
    strategy = manifest["eco_strategy"]
    human_total = float(human_city["tailpipe_proxy_g"])
    strategy_total = float(strategy_city["tailpipe_proxy_g"])
    city_delta = strategy_total - human_total
    city_delta_pct = city_delta / human_total if human_total else 0.0

    human_micro = float(human_sumo["excess_vsp_proxy_pct_vs_distance"])
    strategy_micro = float(strategy_sumo["excess_vsp_proxy_pct_vs_distance"])
    micro_delta = strategy_micro - human_micro
    micro_delta_rel = micro_delta / human_micro if human_micro else 0.0

    human_outflow = float(human_sumo["bottleneck_peak_outflow_veh_h"])
    strategy_outflow = float(strategy_sumo["bottleneck_peak_outflow_veh_h"])
    outflow_delta = strategy_outflow - human_outflow
    outflow_delta_pct = outflow_delta / human_outflow if human_outflow else 0.0

    amf = city_delta_pct / micro_delta if micro_delta else 0.0
    direction = classify_direction(micro_delta, city_delta_pct)
    return {
        "sweep_cell_id": cell,
        "demand_multiplier": manifest["demand_multiplier"],
        "bottleneck_speed_mps": manifest["bottleneck_speed_mps"],
        "eco_strategy": strategy,
        "eco_strategy_label": manifest["eco_strategy_label"],
        "micro_excess_vsp_pct_human": emissions.fmt(human_micro),
        "micro_excess_vsp_pct_strategy": emissions.fmt(strategy_micro),
        "micro_delta_excess_vsp_pct_vs_human": emissions.fmt(micro_delta),
        "micro_delta_excess_vsp_rel_vs_human": emissions.fmt(micro_delta_rel),
        "micro_mean_time_loss_human_s": human_sumo["mean_time_loss_s"],
        "micro_mean_time_loss_strategy_s": strategy_sumo["mean_time_loss_s"],
        "micro_delta_mean_time_loss_s": emissions.fmt(
            float(strategy_sumo["mean_time_loss_s"]) - float(human_sumo["mean_time_loss_s"])
        ),
        "micro_bottleneck_peak_outflow_human_veh_h": human_sumo["bottleneck_peak_outflow_veh_h"],
        "micro_bottleneck_peak_outflow_strategy_veh_h": strategy_sumo["bottleneck_peak_outflow_veh_h"],
        "micro_delta_bottleneck_peak_outflow_veh_h": emissions.fmt(outflow_delta),
        "micro_delta_bottleneck_peak_outflow_pct": emissions.fmt(outflow_delta_pct),
        "city_tailpipe_proxy_human_g": emissions.fmt(human_total),
        "city_tailpipe_proxy_strategy_g": emissions.fmt(strategy_total),
        "city_delta_tailpipe_proxy_g": emissions.fmt(city_delta),
        "city_delta_tailpipe_proxy_pct": emissions.fmt(city_delta_pct),
        "city_car_trip_share_human": emissions.fmt(human_city["car_trip_share"]),
        "city_car_trip_share_strategy": emissions.fmt(strategy_city["car_trip_share"]),
        "city_delta_car_trip_share": emissions.fmt(
            float(strategy_city["car_trip_share"]) - float(human_city["car_trip_share"])
        ),
        "strategy_emissions_amf_pct_proxy": emissions.fmt(amf),
        "cross_scale_direction": direction,
    }


def classify_direction(micro_delta: float, city_delta_pct: float) -> str:
    if abs(micro_delta) < 1e-12:
        return "human_reference"
    if micro_delta < 0 and city_delta_pct < 0:
        return "benefit_preserved"
    if micro_delta < 0 and city_delta_pct > 0:
        return "benefit_reversed"
    if micro_delta > 0 and city_delta_pct > 0:
        return "harm_preserved"
    if micro_delta > 0 and city_delta_pct < 0:
        return "harm_mitigated_by_behavior"
    return "neutral"


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_report(path: Path, rows: list[dict[str, str]]) -> None:
    lines = [
        "# Eco Strategy Emissions AMF Report",
        "",
        "## Scope",
        "",
        "This report compares strategy-level MATSim feedback runs against the human strategy within the same pressure cell. The micro signal comes from SUMO excess VSP proxy; the city signal comes from MATSim city tailpipe proxy.",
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
    lines.extend(
        [
            "",
            "## Reading guide",
            "",
            "- Negative micro delta means the strategy reduced SUMO excess VSP proxy relative to human.",
            "- Negative city delta means the strategy reduced MATSim city tailpipe proxy relative to human feedback in the same cell.",
            "- Positive AMF with negative micro/city deltas means the microscopic benefit survived city feedback.",
            "- Negative AMF means a microscopic benefit or harm reversed after city-scale behavior feedback.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

