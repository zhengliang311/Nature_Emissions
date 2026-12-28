"""Summarize the Open Berlin multi-bottleneck SUMO-only strategy gate.

This script aggregates candidate-level fixed-route SUMO strategy-gate outputs
into a weighted panel table. The weights come from the Open Berlin bottleneck
panel definition and are normalized over the candidates that have completed
strategy-gate runs.
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from statistics import mean


DEFAULT_PANEL = Path(
    "05_experiment_runs/phase3_open_berlin_multibottleneck_weighted_panel_v1/"
    "open_berlin_multibottleneck_weighted_panel_v1.csv"
)
DEFAULT_GATE_DIR = Path(
    "05_experiment_runs/phase3_open_berlin_multibottleneck_weighted_panel_strategy_gate_v1"
)


@dataclass(frozen=True)
class PanelCandidate:
    matsim_link_id: str
    candidate_id: str
    name: str
    bottleneck_type: str
    mechanism_class: str
    selected_hour_vehicle_count: float
    composite_panel_weight: float


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def parse_float(value: str | None, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    return float(value)


def load_panel(path: Path) -> dict[str, PanelCandidate]:
    candidates: dict[str, PanelCandidate] = {}
    for row in read_csv(path):
        candidates[row["matsim_link_id"]] = PanelCandidate(
            matsim_link_id=row["matsim_link_id"],
            candidate_id=row["candidate_id"],
            name=row["name"],
            bottleneck_type=row["bottleneck_type"],
            mechanism_class=row["mechanism_class"],
            selected_hour_vehicle_count=parse_float(row.get("selected_hour_vehicle_count")),
            composite_panel_weight=parse_float(row.get("composite_panel_weight")),
        )
    return candidates


def infer_candidate_id(run_dir: Path, panel: dict[str, PanelCandidate]) -> str | None:
    for candidate_id in panel:
        if run_dir.name.startswith(candidate_id):
            return candidate_id
    return None


def collect_candidate_rows(
    gate_dir: Path, panel: dict[str, PanelCandidate]
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for run_dir in sorted(path for path in gate_dir.iterdir() if path.is_dir()):
        candidate_id = infer_candidate_id(run_dir, panel)
        if candidate_id is None:
            continue
        delta_path = run_dir / "hybrid_strategy_gate_delta_vs_human.csv"
        if not delta_path.exists():
            continue
        candidate = panel[candidate_id]
        for row in read_csv(delta_path):
            rows.append(
                {
                    "matsim_link_id": candidate.matsim_link_id,
                    "candidate_id": candidate.candidate_id,
                    "name": candidate.name,
                    "bottleneck_type": candidate.bottleneck_type,
                    "mechanism_class": candidate.mechanism_class,
                    "selected_hour_vehicle_count": candidate.selected_hour_vehicle_count,
                    "raw_composite_panel_weight": candidate.composite_panel_weight,
                    "strategy_key": row["strategy_key"],
                    "strategy_spec_key": row["strategy_spec_key"],
                    "penetration_rate": parse_float(row.get("penetration_rate")),
                    "decision_gate": row["decision_gate"],
                    "hybrid_gate_relative": row["hybrid_gate_relative"],
                    "route_slice_delta_CO2_pct_vs_human": parse_float(
                        row.get("route_slice_delta_CO2_pct_vs_human")
                    ),
                    "micro_region_delta_CO2_pct_vs_human": parse_float(
                        row.get("micro_region_delta_CO2_pct_vs_human")
                    ),
                    "outside_route_slice_delta_CO2_pct_vs_human": parse_float(
                        row.get("outside_route_slice_delta_CO2_pct_vs_human")
                    ),
                    "delta_mean_time_loss_s_vs_human": parse_float(
                        row.get("delta_mean_time_loss_s_vs_human")
                    ),
                    "delta_mean_waiting_time_s_vs_human": parse_float(
                        row.get("delta_mean_waiting_time_s_vs_human")
                    ),
                    "delta_cluster_peak_outflow_veh_h_vs_human": parse_float(
                        row.get("delta_cluster_peak_outflow_veh_h_vs_human")
                    ),
                    "delta_fcd_high_vsp_share_ge_9_vs_human": parse_float(
                        row.get("delta_fcd_high_vsp_share_ge_9_vs_human")
                    ),
                    "delta_fcd_idle_share_vs_human": parse_float(
                        row.get("delta_fcd_idle_share_vs_human")
                    ),
                    "equipped_vehicle_count": parse_float(row.get("equipped_vehicle_count")),
                    "total_vehicle_count": parse_float(row.get("total_vehicle_count")),
                }
            )
    completed_candidates = sorted({str(row["matsim_link_id"]) for row in rows})
    completed_weight = sum(panel[candidate].composite_panel_weight for candidate in completed_candidates)
    if completed_weight <= 0:
        return rows
    for row in rows:
        row["normalized_completed_panel_weight"] = (
            parse_float(str(row["raw_composite_panel_weight"])) / completed_weight
        )
    return rows


def aggregate_rows(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        grouped[str(row["strategy_key"])].append(row)

    summary: list[dict[str, object]] = []
    for strategy_key, group in sorted(grouped.items()):
        weights = [float(row["normalized_completed_panel_weight"]) for row in group]

        def weighted(metric: str) -> float:
            return sum(float(row[metric]) * weight for row, weight in zip(group, weights))

        route_values = [float(row["route_slice_delta_CO2_pct_vs_human"]) for row in group]
        micro_values = [float(row["micro_region_delta_CO2_pct_vs_human"]) for row in group]
        clean_count = sum(
            1 for row in group if str(row["hybrid_gate_relative"]) == "clean_fixed_route_candidate"
        )
        co2_reduced_count = sum(1 for value in route_values if value < 0)
        micro_reduced_count = sum(1 for value in micro_values if value < 0)

        summary.append(
            {
                "strategy_key": strategy_key,
                "candidate_count": len(group),
                "clean_candidate_count": clean_count,
                "route_CO2_reduced_candidate_count": co2_reduced_count,
                "micro_CO2_reduced_candidate_count": micro_reduced_count,
                "completed_panel_weight_sum": sum(weights),
                "weighted_route_slice_delta_CO2_pct": weighted(
                    "route_slice_delta_CO2_pct_vs_human"
                ),
                "weighted_micro_region_delta_CO2_pct": weighted(
                    "micro_region_delta_CO2_pct_vs_human"
                ),
                "weighted_outside_route_slice_delta_CO2_pct": weighted(
                    "outside_route_slice_delta_CO2_pct_vs_human"
                ),
                "weighted_delta_mean_time_loss_s": weighted("delta_mean_time_loss_s_vs_human"),
                "weighted_delta_waiting_time_s": weighted("delta_mean_waiting_time_s_vs_human"),
                "weighted_delta_cluster_peak_outflow_veh_h": weighted(
                    "delta_cluster_peak_outflow_veh_h_vs_human"
                ),
                "weighted_delta_high_vsp_share_ge_9": weighted(
                    "delta_fcd_high_vsp_share_ge_9_vs_human"
                ),
                "weighted_delta_idle_share": weighted("delta_fcd_idle_share_vs_human"),
                "mean_route_slice_delta_CO2_pct": mean(route_values),
                "min_route_slice_delta_CO2_pct": min(route_values),
                "max_route_slice_delta_CO2_pct": max(route_values),
                "mean_micro_region_delta_CO2_pct": mean(micro_values),
                "min_micro_region_delta_CO2_pct": min(micro_values),
                "max_micro_region_delta_CO2_pct": max(micro_values),
                "panel_gate_interpretation": interpret_panel_gate(
                    weighted("route_slice_delta_CO2_pct_vs_human"),
                    weighted("micro_region_delta_CO2_pct_vs_human"),
                    clean_count,
                    len(group),
                ),
            }
        )
    return summary


def interpret_panel_gate(
    weighted_route_delta: float,
    weighted_micro_delta: float,
    clean_count: int,
    candidate_count: int,
) -> str:
    if weighted_route_delta < 0 and weighted_micro_delta < 0 and clean_count == candidate_count:
        return "panel_clean_candidate"
    if weighted_route_delta < 0 and clean_count >= max(1, candidate_count // 2 + 1):
        return "panel_partial_candidate_with_heterogeneity"
    if weighted_route_delta < 0:
        return "panel_route_benefit_but_not_micro_clean"
    return "panel_co2_not_reduced"


def render_report(
    output_path: Path,
    candidate_rows: list[dict[str, object]],
    summary_rows: list[dict[str, object]],
) -> None:
    candidate_count = len({row["matsim_link_id"] for row in candidate_rows})
    lines = [
        "# Open Berlin Multi-Bottleneck Weighted Panel Strategy Gate V1",
        "",
        "## Purpose",
        "",
        "This report moves the real-road validation from a single bottleneck to a",
        "weighted panel of ready Open Berlin / Berlin-Mitte bottleneck candidates.",
        "The current panel subset is not yet a full-city census result; it is the",
        "first executable multi-bottleneck SUMO-only gate used to test whether a",
        "candidate low-carbon driving strategy generalizes across bottleneck types.",
        "",
        "## Scope",
        "",
        f"- Completed strategy-gate candidates: {candidate_count}.",
        "- Weights: `composite_panel_weight`, normalized over completed candidates.",
        "- Strategy gate: fixed-route SUMO runs with unchanged route slices.",
        "- Interpretation: micro/route CO2 deltas are local panel signals, not yet",
        "  MATSim city-level AMF results.",
        "",
        "## Weighted Strategy Summary",
        "",
        "| strategy | weighted route CO2 % | weighted micro CO2 % | clean candidates | interpretation |",
        "|---|---:|---:|---:|---|",
    ]
    for row in summary_rows:
        lines.append(
            "| {strategy} | {route:.3f} | {micro:.3f} | {clean}/{count} | {gate} |".format(
                strategy=row["strategy_key"],
                route=float(row["weighted_route_slice_delta_CO2_pct"]),
                micro=float(row["weighted_micro_region_delta_CO2_pct"]),
                clean=int(row["clean_candidate_count"]),
                count=int(row["candidate_count"]),
                gate=row["panel_gate_interpretation"],
            )
        )
    lines.extend(
        [
            "",
            "## Candidate-Level Signal",
            "",
            "| candidate | type | strategy | route CO2 % | micro CO2 % | outside CO2 % | gate |",
            "|---|---|---|---:|---:|---:|---|",
        ]
    )
    for row in sorted(candidate_rows, key=lambda item: (str(item["matsim_link_id"]), str(item["strategy_key"]))):
        lines.append(
            "| {candidate} | {btype} | {strategy} | {route:.3f} | {micro:.3f} | {outside:.3f} | {gate} |".format(
                candidate=row["matsim_link_id"],
                btype=row["bottleneck_type"],
                strategy=row["strategy_key"],
                route=float(row["route_slice_delta_CO2_pct_vs_human"]),
                micro=float(row["micro_region_delta_CO2_pct_vs_human"]),
                outside=float(row["outside_route_slice_delta_CO2_pct_vs_human"]),
                gate=row["hybrid_gate_relative"],
            )
        )
    lines.extend(
        [
            "",
            "## Manuscript-Relevant Finding",
            "",
            "The weighted panel gate confirms that single-bottleneck success is",
            "not a sufficient basis for city-level claims. The same mild eco-driving",
            "profiles that are clean on `60333313` fail or become only partial signals",
            "on other bottleneck types. This supports the paper's central argument:",
            "city-scale preserved benefit requires enough deployment coverage, enough",
            "outside intensity benefit, and low enough exposure/cost rebound; it cannot",
            "be inferred from one clean local case.",
            "",
            "## Next Step",
            "",
            "Use the completed existing-cutout panel as a panel-level boundary input:",
            "carry `trip_wide_mild_eco_weaker` forward as the main heterogeneous",
            "candidate, keep `balanced` as a robustness/adverse-route case, and quantify",
            "how much panel coverage and outside-intensity benefit are required before",
            "any panel-level MATSim reinjection. For broader external validity, start the",
            "outside-Mitte new-cutout queue rather than continuing to tune one corridor.",
        ]
    )
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--panel", type=Path, default=DEFAULT_PANEL)
    parser.add_argument("--gate-dir", type=Path, default=DEFAULT_GATE_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_GATE_DIR)
    args = parser.parse_args()

    panel = load_panel(args.panel)
    candidate_rows = collect_candidate_rows(args.gate_dir, panel)
    if not candidate_rows:
        raise SystemExit(f"No completed candidate rows found under {args.gate_dir}")
    summary_rows = aggregate_rows(candidate_rows)

    write_csv(
        args.output_dir / "weighted_panel_strategy_gate_candidate_rows.csv",
        candidate_rows,
        list(candidate_rows[0].keys()),
    )
    write_csv(
        args.output_dir / "weighted_panel_strategy_gate_summary.csv",
        summary_rows,
        list(summary_rows[0].keys()),
    )
    render_report(
        args.output_dir / "OPEN_BERLIN_WEIGHTED_PANEL_STRATEGY_GATE_V1_REPORT.md",
        candidate_rows,
        summary_rows,
    )
    print(f"candidates={len({row['matsim_link_id'] for row in candidate_rows})}")
    for row in summary_rows:
        print(
            "{strategy}: weighted_route_CO2={route:.3f}% weighted_micro_CO2={micro:.3f}% gate={gate}".format(
                strategy=row["strategy_key"],
                route=float(row["weighted_route_slice_delta_CO2_pct"]),
                micro=float(row["weighted_micro_region_delta_CO2_pct"]),
                gate=row["panel_gate_interpretation"],
            )
        )


if __name__ == "__main__":
    main()
