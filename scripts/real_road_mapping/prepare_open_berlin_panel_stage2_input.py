"""Prepare a panel-level Stage-2 MATSim input package.

The single-corridor Stage-2 package converts one SUMO strategy-gate directory
into MATSim time-windowed correction candidates. This script applies the same
logic to every completed Open Berlin panel candidate and merges the correction
rows under a common strategy key, so the MATSim runner can inject a multi-
bottleneck signal in one B1/B2/B3 run.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any

import prepare_hybrid_stage2_input_package as single


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PANEL = ROOT / (
    "05_experiment_runs/phase3_open_berlin_multibottleneck_weighted_panel_v1/"
    "open_berlin_multibottleneck_weighted_panel_v1.csv"
)
DEFAULT_GATE_ROOT = ROOT / "05_experiment_runs/phase3_open_berlin_multibottleneck_weighted_panel_strategy_gate_v1"
DEFAULT_PANEL_SUMMARY = DEFAULT_GATE_ROOT / "weighted_panel_strategy_gate_summary.csv"
DEFAULT_OUTPUT = ROOT / "05_experiment_runs/phase3_open_berlin_panel_stage2_input_v1"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--panel", type=Path, default=DEFAULT_PANEL)
    parser.add_argument("--gate-root", type=Path, default=DEFAULT_GATE_ROOT)
    parser.add_argument("--panel-summary", type=Path, default=DEFAULT_PANEL_SUMMARY)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--strategies", default="trip_wide_mild_eco_weaker_p100")
    parser.add_argument("--time-bin-seconds", type=int, default=60)
    parser.add_argument("--emissions-period", type=float, default=1.0)
    parser.add_argument("--min-capacity-multiplier", type=float, default=0.20)
    parser.add_argument("--max-capacity-multiplier", type=float, default=1.50)
    parser.add_argument("--max-speedup-factor", type=float, default=1.25)
    args = parser.parse_args()

    output_dir = resolve(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    strategies = [item.strip() for item in args.strategies.split(",") if item.strip()]
    if not strategies:
        raise SystemExit("No strategies requested.")

    panel_rows = read_csv(resolve(args.panel))
    panel_by_link = {row["matsim_link_id"]: row for row in panel_rows}
    summary_by_strategy = {
        row["strategy_key"]: row for row in read_csv(resolve(args.panel_summary))
    }

    candidate_rows: list[dict[str, Any]] = []
    strategy_rows: list[dict[str, Any]] = []
    edge_rows: list[dict[str, Any]] = []
    region_rows: list[dict[str, Any]] = []
    emission_rows: list[dict[str, Any]] = []
    intensity_rows: list[dict[str, Any]] = []
    boundary_rows: list[dict[str, Any]] = []
    feedback_rows: list[dict[str, Any]] = []
    correction_rows: list[dict[str, Any]] = []

    for candidate in completed_candidate_dirs(resolve(args.gate_root), panel_by_link):
        candidate_id = candidate["matsim_link_id"]
        gate_dir = candidate["gate_dir"]
        begin, end = selected_window(candidate)
        edge_roles = single.load_edge_roles(gate_dir / "summary" / "hybrid_strategy_cluster_definition.csv")
        if not edge_roles:
            raise SystemExit(f"No edge roles found for {candidate_id}: {gate_dir}")
        delta_rows = single.read_csv(gate_dir / "hybrid_strategy_gate_delta_vs_human.csv")
        condition_rows = single.read_csv(gate_dir / "hybrid_strategy_gate_conditions.csv")
        present = {row["strategy_key"] for row in delta_rows}
        selected = [strategy for strategy in strategies if strategy in present]
        if not selected:
            continue
        required_conditions = ["human_baseline", *selected]
        cand_strategy_rows = single.build_strategy_rows(selected, delta_rows, condition_rows)
        cand_edge_rows = single.build_edge_timebin_rows(gate_dir, required_conditions, edge_roles, begin, end)
        cand_region_rows = single.aggregate_region_rows(cand_edge_rows)
        cand_emission_rows = single.build_emission_intensity_rows(
            gate_dir=gate_dir,
            conditions=required_conditions,
            edge_roles=edge_roles,
            time_bin_seconds=args.time_bin_seconds,
            emissions_period=args.emissions_period,
            begin=begin,
            end=end,
        )
        cand_intensity_rows = single.build_intensity_delta_rows(selected, cand_emission_rows)
        cand_boundary_rows = single.build_outside_boundary_rows(
            selected, cand_intensity_rows, cand_strategy_rows
        )
        cand_feedback_rows = single.build_feedback_rows(
            selected=selected,
            region_rows=cand_region_rows,
            emission_rows=cand_emission_rows,
            anchor_link_id=candidate_id,
            anchor_name=candidate.get("name", candidate_id),
            min_capacity_multiplier=args.min_capacity_multiplier,
            max_capacity_multiplier=args.max_capacity_multiplier,
            max_speedup_factor=args.max_speedup_factor,
        )
        for row in cand_feedback_rows:
            row["feedback_id"] = "open_berlin_panel_stage2_input_v1"
        cand_correction_rows = single.build_correction_rows(cand_feedback_rows)

        candidate_rows.append(candidate_summary_row(candidate, gate_dir, selected))
        strategy_rows.extend(with_candidate(candidate, cand_strategy_rows))
        edge_rows.extend(with_candidate(candidate, cand_edge_rows))
        region_rows.extend(with_candidate(candidate, cand_region_rows))
        emission_rows.extend(with_candidate(candidate, cand_emission_rows))
        intensity_rows.extend(with_candidate(candidate, cand_intensity_rows))
        boundary_rows.extend(with_candidate(candidate, cand_boundary_rows))
        feedback_rows.extend(with_candidate(candidate, cand_feedback_rows))
        correction_rows.extend(with_candidate(candidate, cand_correction_rows))

    if not correction_rows:
        raise SystemExit("No panel correction rows were produced.")

    panel_strategy_rows = build_panel_strategy_rows(strategies, summary_by_strategy, strategy_rows)
    panel_boundary_rows = build_panel_boundary_rows(strategies, summary_by_strategy, boundary_rows)
    manifest_rows = build_manifest_rows(strategies, candidate_rows)

    write_csv(output_dir / "panel_stage2_candidate_manifest.csv", candidate_rows)
    write_csv(output_dir / "panel_stage2_candidate_strategy_selection.csv", strategy_rows)
    write_csv(output_dir / "panel_stage2_strategy_selection.csv", panel_strategy_rows)
    write_csv(output_dir / "panel_stage2_edge_timebin_metrics.csv", edge_rows)
    write_csv(output_dir / "panel_stage2_region_timebin_metrics.csv", region_rows)
    write_csv(output_dir / "panel_stage2_emission_intensity_timebin.csv", emission_rows)
    write_csv(output_dir / "panel_stage2_intensity_delta_vs_human.csv", intensity_rows)
    write_csv(output_dir / "panel_stage2_outside_intensity_boundary_inputs.csv", boundary_rows)
    write_csv(output_dir / "panel_stage2_panel_boundary_inputs.csv", panel_boundary_rows)
    write_csv(output_dir / "panel_stage2_interface_timebin_feedback.csv", feedback_rows)
    write_csv(output_dir / "panel_stage2_network_correction_candidates.csv", correction_rows)
    write_csv(output_dir / "panel_stage2_run_manifest.csv", manifest_rows)
    write_report(output_dir / "OPEN_BERLIN_PANEL_STAGE2_INPUT_REPORT.md", candidate_rows, panel_strategy_rows, panel_boundary_rows, correction_rows)

    print(f"wrote={output_dir / 'OPEN_BERLIN_PANEL_STAGE2_INPUT_REPORT.md'}")
    print(f"candidates={len(candidate_rows)} correction_rows={len(correction_rows)}")
    for row in panel_strategy_rows:
        print(
            "{strategy_key}: route={route_slice_delta_CO2_pct_vs_human}% "
            "micro={micro_region_delta_CO2_pct_vs_human}% clean={clean_candidate_count}/{candidate_count}".format(**row)
        )


def completed_candidate_dirs(gate_root: Path, panel_by_link: dict[str, dict[str, str]]) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for run_dir in sorted(path for path in gate_root.iterdir() if path.is_dir()):
        link_id = infer_link_id(run_dir.name, panel_by_link)
        if link_id is None:
            continue
        required = [
            run_dir / "hybrid_strategy_gate_delta_vs_human.csv",
            run_dir / "hybrid_strategy_gate_conditions.csv",
            run_dir / "summary" / "hybrid_strategy_cluster_definition.csv",
        ]
        if not all(path.exists() for path in required):
            continue
        panel = panel_by_link[link_id]
        candidate = dict(panel)
        candidate["gate_dir"] = run_dir
        candidates.append(candidate)
    return candidates


def infer_link_id(run_dir_name: str, panel_by_link: dict[str, dict[str, str]]) -> str | None:
    for link_id in panel_by_link:
        if run_dir_name.startswith(link_id):
            return link_id
    return None


def selected_window(candidate: dict[str, Any]) -> tuple[float, float]:
    hour = int(float(candidate.get("selected_hour") or 0))
    if hour <= 0:
        raise SystemExit(f"Missing selected_hour for {candidate.get('matsim_link_id')}")
    begin = float(hour * 3600)
    return begin, begin + 7200.0


def with_candidate(candidate: dict[str, Any], rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for row in rows:
        enriched = dict(row)
        enriched["panel_candidate_id"] = candidate.get("candidate_id", "")
        enriched["matsim_link_id"] = candidate["matsim_link_id"]
        enriched["bottleneck_type"] = candidate.get("bottleneck_type", "")
        enriched["composite_panel_weight"] = candidate.get("composite_panel_weight", "")
        out.append(enriched)
    return out


def candidate_summary_row(candidate: dict[str, Any], gate_dir: Path, selected: list[str]) -> dict[str, Any]:
    return {
        "candidate_id": candidate.get("candidate_id", ""),
        "matsim_link_id": candidate["matsim_link_id"],
        "nearest_sumo_edge_id": candidate.get("nearest_sumo_edge_id", ""),
        "bottleneck_type": candidate.get("bottleneck_type", ""),
        "name": candidate.get("name", ""),
        "selected_hour": candidate.get("selected_hour", ""),
        "selected_hour_vehicle_count": candidate.get("selected_hour_vehicle_count", ""),
        "composite_panel_weight": candidate.get("composite_panel_weight", ""),
        "gate_dir": slash(gate_dir),
        "selected_strategies": ";".join(selected),
    }


def build_panel_strategy_rows(
    strategies: list[str],
    summary_by_strategy: dict[str, dict[str, str]],
    candidate_strategy_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    by_strategy: dict[str, list[dict[str, Any]]] = {}
    for row in candidate_strategy_rows:
        by_strategy.setdefault(row["strategy_key"], []).append(row)
    rows: list[dict[str, Any]] = []
    for strategy in strategies:
        summary = summary_by_strategy.get(strategy, {})
        members = by_strategy.get(strategy, [])
        first = members[0] if members else {}
        rows.append(
            {
                "strategy_key": strategy,
                "strategy_spec_key": first.get("strategy_spec_key", ""),
                "strategy_family": first.get("strategy_family", ""),
                "stage2_role": "panel_primary_stage2_input",
                "outside_profile": first.get("outside_profile", ""),
                "local_controller": first.get("local_controller", ""),
                "penetration_rate": first.get("penetration_rate", ""),
                "candidate_count": summary.get("candidate_count", len(members)),
                "clean_candidate_count": summary.get("clean_candidate_count", ""),
                "route_CO2_reduced_candidate_count": summary.get("route_CO2_reduced_candidate_count", ""),
                "micro_CO2_reduced_candidate_count": summary.get("micro_CO2_reduced_candidate_count", ""),
                "route_slice_delta_CO2_pct_vs_human": summary.get("weighted_route_slice_delta_CO2_pct", ""),
                "micro_region_delta_CO2_pct_vs_human": summary.get("weighted_micro_region_delta_CO2_pct", ""),
                "outside_route_slice_delta_CO2_pct_vs_human": summary.get("weighted_outside_route_slice_delta_CO2_pct", ""),
                "delta_cluster_peak_outflow_veh_h_vs_human": summary.get("weighted_delta_cluster_peak_outflow_veh_h", ""),
                "delta_mean_time_loss_s_vs_human": summary.get("weighted_delta_mean_time_loss_s", ""),
                "delta_mean_waiting_time_s_vs_human": summary.get("weighted_delta_waiting_time_s", ""),
                "delta_fcd_high_vsp_share_ge_9_vs_human": summary.get("weighted_delta_high_vsp_share_ge_9", ""),
                "hybrid_gate_relative": summary.get("panel_gate_interpretation", ""),
                "stage2_eligibility": "panel_stage2_candidate_from_weighted_sumo_gate",
            }
        )
    return rows


def build_panel_boundary_rows(
    strategies: list[str],
    summary_by_strategy: dict[str, dict[str, str]],
    candidate_boundary_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for strategy in strategies:
        summary = summary_by_strategy.get(strategy, {})
        members = [row for row in candidate_boundary_rows if row["strategy_key"] == strategy]
        rows.append(
            {
                "strategy_key": strategy,
                "candidate_count": summary.get("candidate_count", len(members)),
                "weighted_route_slice_delta_CO2_pct": summary.get("weighted_route_slice_delta_CO2_pct", ""),
                "weighted_micro_region_delta_CO2_pct": summary.get("weighted_micro_region_delta_CO2_pct", ""),
                "weighted_outside_route_slice_delta_CO2_pct": summary.get("weighted_outside_route_slice_delta_CO2_pct", ""),
                "panel_gate_interpretation": summary.get("panel_gate_interpretation", ""),
                "candidate_outside_benefit_pct_mean": mean_number(
                    1.0 * fnum(row.get("fleet_r_outside_observed_pct")) for row in members
                ),
                "candidate_micro_benefit_pct_mean": mean_number(
                    1.0 * fnum(row.get("fleet_r_micro_observed_pct")) for row in members
                ),
                "boundary_interpretation": (
                    "Panel-level Stage 2A input. CO2 fields define boundary/accounting evidence; "
                    "MATSim receives only traffic/cost/capacity correction rows."
                ),
            }
        )
    return rows


def build_manifest_rows(strategies: list[str], candidate_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for strategy in strategies:
        rows.append(
            {
                "stage": "Stage2A",
                "target_behavior_variant": "B3",
                "strategy_key": strategy,
                "candidate_count": len(candidate_rows),
                "status": "panel_input_package_prepared_not_run",
                "next_runtime_step": "Run Open Berlin B3 0it smoke, then B3 20it behavior propagation if the smoke passes.",
            }
        )
    return rows


def write_report(
    path: Path,
    candidate_rows: list[dict[str, Any]],
    panel_strategy_rows: list[dict[str, Any]],
    panel_boundary_rows: list[dict[str, Any]],
    correction_rows: list[dict[str, Any]],
) -> None:
    lines = [
        "# Open Berlin Panel Stage-2 Input Package V1",
        "",
        "Status: prepared multi-bottleneck time-windowed correction inputs for Open Berlin MATSim.",
        "",
        "## Scope",
        "",
        f"- Candidates: {len(candidate_rows)}",
        f"- Correction rows: {len(correction_rows)}",
        "- Default runtime gate: B3 0it smoke, followed by B3 20it if the smoke passes.",
        "",
        "## Panel Strategy Rows",
        "",
        "| strategy | route CO2 % | micro CO2 % | outside CO2 % | clean | interpretation |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for row in panel_strategy_rows:
        lines.append(
            "| {strategy_key} | {route_slice_delta_CO2_pct_vs_human} | {micro_region_delta_CO2_pct_vs_human} | "
            "{outside_route_slice_delta_CO2_pct_vs_human} | {clean_candidate_count}/{candidate_count} | {hybrid_gate_relative} |".format(**row)
        )
    lines.extend(
        [
            "",
            "## Runtime Interpretation",
            "",
            (
                "The MATSim run will receive traffic/cost/capacity correction rows on "
                f"the {len(candidate_rows)} Open Berlin anchor links."
            ),
            "The CO2 columns are not fed into utility; they are retained for Stage 2B accounting and preserved-benefit boundary analysis.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def resolve(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path


def slash(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def fnum(value: object) -> float:
    try:
        if value in ("", None):
            return 0.0
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def mean_number(values: object) -> str:
    numbers = [value for value in values if value == value]
    if not numbers:
        return "0.000000"
    return f"{sum(numbers) / len(numbers):.6f}"


if __name__ == "__main__":
    main()
