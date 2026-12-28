"""Summarize D3 feedback-neutral deployment AMF results."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import prepare_d3_feedback_neutral_deployment as deployment
import summarize_eco_strategy_emissions_amf as static_amf
import summarize_emissions_amf_proxy as emissions


ROOT = Path(__file__).resolve().parents[2]
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
PHASE3_RUNS = PHASE3 / "runs"
ECO_DIR = PHASE3 / "sumo_eco_variant_spine_v1"
TRACI_DIR = PHASE3 / "sumo_traci_discharge_protected_v1"
BOUNDARY_DIR = PHASE3 / "feedback_neutrality_boundary_v1"
OUTPUT_DIR = PHASE3 / "d3_feedback_neutral_deployment_v1"

DEFAULT_CELLS = ("d2_b7p0", "d3_b5p0", "d4_b3p5")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", default=",".join(DEFAULT_CELLS))
    parser.add_argument("--output-dir", default=str(OUTPUT_DIR.relative_to(ROOT)))
    args = parser.parse_args()

    cells = sorted(parse_set(args.cells))
    output_dir = rooted_path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    human_sumo = {
        row["sweep_cell_id"]: row
        for row in read_csv(ECO_DIR / "eco_variant_sumo_summary.csv")
        if row["eco_strategy"] == "human" and row["sweep_cell_id"] in cells
    }
    traci_sumo = {
        row["sweep_cell_id"]: row
        for row in read_csv(TRACI_DIR / "summary" / "traci_discharge_sumo_summary.csv")
        if row["sweep_cell_id"] in cells
    }
    boundary = {
        (row["sweep_cell_id"], row["case_id"]): row
        for row in read_csv(BOUNDARY_DIR / "feedback_neutrality_boundary_cases.csv")
        if row["sweep_cell_id"] in cells
    }

    matsim_rows: list[dict[str, str]] = []
    amf_rows: list[dict[str, str]] = []
    for cell in cells:
        human_run = static_amf.feedback_run_name(cell, "human")
        deployment_run = f"B3_full_behavior_{deployment.runtime_suffix_for(cell)}"
        human_city = emissions.summarize_matsim_run(PHASE3_RUNS / human_run)
        deployment_city = emissions.summarize_matsim_run(PHASE3_RUNS / deployment_run)
        matsim_rows.append(city_row(cell, "human_reference", human_run, human_city))
        matsim_rows.append(city_row(cell, "d3_feedback_neutral_deployment", deployment_run, deployment_city))
        amf_rows.append(compare(cell, human_city, deployment_city, human_sumo[cell], traci_sumo[cell], boundary))

    write_csv(output_dir / "d3_feedback_neutral_deployment_city_proxy.csv", matsim_rows)
    write_csv(output_dir / "d3_feedback_neutral_deployment_amf.csv", amf_rows)
    write_report(output_dir / "D3_FEEDBACK_NEUTRAL_DEPLOYMENT_REPORT.md", amf_rows)
    print(f"Wrote D3 feedback-neutral deployment outputs to {output_dir}")


def city_row(cell: str, package: str, run: str, summary: dict[str, float | int | str]) -> dict[str, str]:
    return {
        "sweep_cell_id": cell,
        "deployment_package": package,
        "feedback_run": run,
        **{key: emissions.fmt(value) if isinstance(value, float) else str(value) for key, value in summary.items()},
    }


def compare(
    cell: str,
    human_city: dict[str, float | int | str],
    deployment_city: dict[str, float | int | str],
    human_sumo: dict[str, str],
    traci_sumo: dict[str, str],
    boundary: dict[tuple[str, str], dict[str, str]],
) -> dict[str, str]:
    human_total = float(human_city["tailpipe_proxy_g"])
    deployment_total = float(deployment_city["tailpipe_proxy_g"])
    city_delta = deployment_total - human_total
    city_delta_pct = city_delta / human_total if human_total else 0.0

    human_micro = float(human_sumo["excess_vsp_proxy_pct_vs_distance"])
    traci_micro = float(traci_sumo["excess_vsp_proxy_pct_vs_distance"])
    micro_delta = traci_micro - human_micro
    amf = city_delta_pct / micro_delta if micro_delta else 0.0

    observed = boundary[(cell, "D0_discharge_only_observed")]
    accounting = boundary[(cell, "D3_integrated_feedback_neutral")]
    observed_residual = float(observed["residual_city_delta_pct"])
    accounting_residual = float(accounting["residual_city_delta_pct"])
    direction = static_amf.classify_direction(micro_delta, city_delta_pct)
    return {
        "sweep_cell_id": cell,
        "deployment_package": "D3_integrated_feedback_neutral_deployment_mvp",
        "micro_excess_vsp_pct_human": emissions.fmt(human_micro),
        "micro_excess_vsp_pct_protected_traci": emissions.fmt(traci_micro),
        "micro_delta_excess_vsp_pct_vs_human": emissions.fmt(micro_delta),
        "micro_bottleneck_peak_outflow_human_veh_h": human_sumo["bottleneck_peak_outflow_veh_h"],
        "micro_bottleneck_peak_outflow_protected_traci_veh_h": traci_sumo["bottleneck_peak_outflow_veh_h"],
        "micro_delta_bottleneck_peak_outflow_veh_h": emissions.fmt(
            float(traci_sumo["bottleneck_peak_outflow_veh_h"]) - float(human_sumo["bottleneck_peak_outflow_veh_h"])
        ),
        "city_tailpipe_proxy_human_g": emissions.fmt(human_total),
        "city_tailpipe_proxy_deployment_g": emissions.fmt(deployment_total),
        "city_delta_tailpipe_proxy_g": emissions.fmt(city_delta),
        "city_delta_tailpipe_proxy_pct": emissions.fmt(city_delta_pct),
        "city_car_trip_share_human": emissions.fmt(human_city["car_trip_share"]),
        "city_car_trip_share_deployment": emissions.fmt(deployment_city["car_trip_share"]),
        "city_delta_car_trip_share": emissions.fmt(
            float(deployment_city["car_trip_share"]) - float(human_city["car_trip_share"])
        ),
        "city_car_distance_km_human": emissions.fmt(human_city["car_distance_km_total"]),
        "city_car_distance_km_deployment": emissions.fmt(deployment_city["car_distance_km_total"]),
        "city_delta_car_distance_km": emissions.fmt(
            float(deployment_city["car_distance_km_total"]) - float(human_city["car_distance_km_total"])
        ),
        "strategy_emissions_amf_pct_proxy": emissions.fmt(amf),
        "cross_scale_direction": direction,
        "d0_observed_residual_pct": emissions.fmt(observed_residual),
        "d3_accounting_residual_pct": emissions.fmt(accounting_residual),
        "deployment_minus_d0_residual_pct": emissions.fmt(city_delta_pct - observed_residual),
        "deployment_minus_d3_accounting_pct": emissions.fmt(city_delta_pct - accounting_residual),
        "deployment_boundary_assessment": classify_deployment(direction, city_delta_pct, accounting_residual),
    }


def classify_deployment(direction: str, city_delta_pct: float, accounting_residual: float) -> str:
    if direction == "benefit_preserved":
        if city_delta_pct < accounting_residual - 0.05:
            return "conditional_benefit_preserved_policy_dominated"
        return "conditional_benefit_preserved"
    if abs(city_delta_pct - accounting_residual) < 0.002:
        return "matches_near_break_even_boundary"
    if city_delta_pct > 0:
        return "still_reversed_under_deployment"
    return "conditional_benefit_attenuated"


def write_report(path: Path, rows: list[dict[str, str]]) -> None:
    lines = [
        "# D3 Feedback-Neutral Deployment Report",
        "",
        "## Scope",
        "",
        "This report tests a concrete deployment-package MVP derived from the D3 accounting boundary. "
        "It keeps the TraCI `protected_traci_v1` SUMO micro signal, but evaluates a MATSim B3 deployment package with network cost-neutrality and a car-demand cap. "
        "This is not a vehicle-controller-only result and should be read as a conditional deployment test.",
        "",
        "## Deployment AMF table",
        "",
        "| cell | micro d VSP pct | city d proxy pct | AMF proxy | direction | d car share | d car km | vs D3 accounting | deployment assessment |",
        "|---|---:|---:|---:|---|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append(
            "| {sweep_cell_id} | {micro_delta_excess_vsp_pct_vs_human} | {city_delta_tailpipe_proxy_pct} | "
            "{strategy_emissions_amf_pct_proxy} | {cross_scale_direction} | {city_delta_car_trip_share} | "
            "{city_delta_car_distance_km} | {deployment_minus_d3_accounting_pct} | "
            "{deployment_boundary_assessment} |".format(**row)
        )
    preserved = sum(1 for row in rows if row["cross_scale_direction"] == "benefit_preserved")
    reversed_count = sum(1 for row in rows if row["cross_scale_direction"] == "benefit_reversed")
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            f"- `benefit_preserved`: {preserved} of {len(rows)} cells.",
            f"- `benefit_reversed`: {reversed_count} of {len(rows)} cells.",
            "- The current MVP overshoots the near-break-even D3 accounting boundary: the deployment package reduces car share and car-km below the human reference, so the preserved benefit is policy-dominated rather than a pure controller effect.",
            "- If the deployment package avoids reversal, the conclusion is conditional on cost-neutral and demand-management deployment constraints.",
            "- If it remains reversed, the conclusion is that even the integrated boundary package is insufficient in this synthetic setup.",
            "- Compare `deployment_minus_d3_accounting_pct` in the CSV to see how closely the real MATSim deployment tracks the D3 accounting boundary.",
            "",
            "## Output tables",
            "",
            "- `d3_feedback_neutral_deployment_city_proxy.csv`",
            "- `d3_feedback_neutral_deployment_amf.csv`",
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
