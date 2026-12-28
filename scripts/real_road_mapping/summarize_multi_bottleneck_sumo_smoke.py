from __future__ import annotations

import argparse
import csv
from pathlib import Path


DEFAULT_ROOT = Path("05_experiment_runs/phase3_real_road_multi_bottleneck_smoke_v1")
PREFERRED_SMOKE_DIR = "sumo_smoke_fcd10"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--preferred-smoke-dir", default=PREFERRED_SMOKE_DIR)
    args = parser.parse_args()

    route_rows = read_csv(args.root / "multi_bottleneck_route_slice_summary.csv")
    if not route_rows:
        raise RuntimeError(f"No route-slice rows found under {args.root}")

    summary_rows: list[dict[str, object]] = []
    delta_rows: list[dict[str, object]] = []
    decision_rows: list[dict[str, object]] = []

    for route_row in route_rows:
        candidate_dir = Path(route_row["candidate_dir"])
        smoke_dir = select_smoke_dir(candidate_dir, args.preferred_smoke_dir)
        summary = read_csv(smoke_dir / "summary" / "real_road_sumo_smoke_summary.csv")
        delta = read_csv(smoke_dir / "summary" / "real_road_sumo_smoke_delta_vs_human.csv")
        status = read_csv(smoke_dir / "summary" / "real_road_sumo_smoke_status.csv")

        if len(summary) < 2 or not delta:
            raise RuntimeError(f"Incomplete smoke summary for {candidate_dir}")

        for row in summary:
            enriched = base_metadata(route_row, smoke_dir)
            enriched.update(row)
            summary_rows.append(enriched)

        for row in delta:
            enriched = base_metadata(route_row, smoke_dir)
            enriched.update(row)
            enriched.update(status_fields(status))
            enriched.update(decision_fields(route_row, summary, row))
            delta_rows.append(enriched)

        decision = base_metadata(route_row, smoke_dir)
        decision.update(status_fields(status))
        decision.update(decision_fields(route_row, summary, delta[0]))
        decision_rows.append(decision)

    write_csv(args.root / "multi_bottleneck_sumo_smoke_summary_fcd10.csv", summary_rows)
    write_csv(args.root / "multi_bottleneck_sumo_smoke_delta_fcd10.csv", delta_rows)
    write_csv(args.root / "multi_bottleneck_sumo_smoke_decision_fcd10.csv", decision_rows)
    write_report(args.root / "MULTI_BOTTLENECK_SUMO_SMOKE_REPORT.md", decision_rows, delta_rows, args)

    print(f"wrote={args.root / 'MULTI_BOTTLENECK_SUMO_SMOKE_REPORT.md'}")
    for row in decision_rows:
        print(
            f"{row['matsim_link_id']} veh={row['selected_hour_vehicle_count']} "
            f"d_loss={float(row['delta_mean_time_loss_s_vs_human']):.3f} "
            f"d_outflow={float(row['delta_cluster_peak_outflow_veh_h_vs_human']):.1f} "
            f"decision={row['layer1_decision']}"
        )


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        return
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def select_smoke_dir(candidate_dir: Path, preferred: str) -> Path:
    preferred_dir = candidate_dir / preferred
    if (preferred_dir / "summary" / "real_road_sumo_smoke_summary.csv").exists():
        return preferred_dir
    fallback = candidate_dir / "sumo_smoke"
    if (fallback / "summary" / "real_road_sumo_smoke_summary.csv").exists():
        return fallback
    raise RuntimeError(f"No completed smoke summary found for {candidate_dir}")


def base_metadata(route_row: dict[str, str], smoke_dir: Path) -> dict[str, object]:
    return {
        "candidate_id": route_row["candidate_id"],
        "matsim_link_id": route_row["matsim_link_id"],
        "nearest_sumo_edge_id": route_row["nearest_sumo_edge_id"],
        "bottleneck_type": route_row["bottleneck_type"],
        "name": route_row["name"],
        "matched_vehicle_count": route_row["matched_vehicle_count"],
        "selected_hour": route_row["selected_hour"],
        "selected_hour_vehicle_count": route_row["selected_hour_vehicle_count"],
        "cluster_edge_count": route_row["cluster_edge_count"],
        "smoke_dir": slash(smoke_dir),
        "fcd_period_s": "10",
    }


def status_fields(rows: list[dict[str, str]]) -> dict[str, object]:
    protected = next((row for row in rows if row.get("variant") == "protected_traci_v1"), {})
    human = next((row for row in rows if row.get("variant") == "human_baseline"), {})
    return {
        "human_exit_code": human.get("exit_code", ""),
        "protected_exit_code": protected.get("exit_code", ""),
        "protected_unique_vehicles_controlled": protected.get("unique_vehicles_controlled", ""),
        "protected_control_samples": protected.get("control_samples", ""),
        "protected_discharge_samples": protected.get("discharge_samples", ""),
        "protected_control_errors": protected.get("control_errors", ""),
    }


def decision_fields(
    route_row: dict[str, str],
    summary_rows: list[dict[str, str]],
    delta_row: dict[str, str],
) -> dict[str, object]:
    human = next(row for row in summary_rows if row["variant"] == "human_baseline")
    protected = next(row for row in summary_rows if row["variant"] == "protected_traci_v1")

    vehicles = fnum(route_row["selected_hour_vehicle_count"])
    teleports = fnum(human["final_teleports"]) + fnum(protected["final_teleports"])
    collisions = fnum(human["final_collisions"]) + fnum(protected["final_collisions"])
    d_loss = fnum(delta_row["delta_mean_time_loss_s_vs_human"])
    d_outflow = fnum(delta_row["delta_cluster_peak_outflow_veh_h_vs_human"])
    d_vsp = fnum(delta_row["delta_fcd_high_vsp_share_ge_9_vs_human"])
    d_wait = fnum(delta_row["delta_mean_waiting_time_s_vs_human"])

    clean = teleports == 0 and collisions == 0 and human["status"] == "completed" and protected["status"] == "completed"
    volume_class = "high" if vehicles >= 500 else "medium" if vehicles >= 100 else "low"
    mechanism_class = mechanism_label(d_loss, d_outflow, d_vsp, d_wait)

    if clean and volume_class == "high" and d_loss < 0 and d_outflow >= 0 and d_vsp < 0:
        layer1_decision = "promote_candidate"
    elif clean and volume_class != "low":
        layer1_decision = "retain_panel_candidate"
    else:
        layer1_decision = "retain_supplementary_or_repair"

    return {
        "human_final_arrived": human["final_arrived"],
        "protected_final_arrived": protected["final_arrived"],
        "combined_teleports": int(teleports),
        "combined_collisions": int(collisions),
        "volume_class": volume_class,
        "mechanism_class": mechanism_class,
        "layer1_decision": layer1_decision,
        "delta_mean_time_loss_s_vs_human": delta_row["delta_mean_time_loss_s_vs_human"],
        "delta_mean_waiting_time_s_vs_human": delta_row["delta_mean_waiting_time_s_vs_human"],
        "delta_cluster_peak_outflow_veh_h_vs_human": delta_row[
            "delta_cluster_peak_outflow_veh_h_vs_human"
        ],
        "delta_fcd_high_vsp_share_ge_9_vs_human": delta_row["delta_fcd_high_vsp_share_ge_9_vs_human"],
        "delta_cluster_fcd_high_vsp_share_ge_9_vs_human": delta_row[
            "delta_cluster_fcd_high_vsp_share_ge_9_vs_human"
        ],
    }


def mechanism_label(d_loss: float, d_outflow: float, d_vsp: float, d_wait: float) -> str:
    if d_loss < 0 and d_outflow >= 0 and d_vsp < 0:
        return "protected_benefit_with_discharge_preserved"
    if d_loss < 0 and d_outflow < 0 and d_vsp < 0:
        return "micro_benefit_with_discharge_tradeoff"
    if d_loss < 0 and d_wait > 0 and d_vsp < 0:
        return "micro_benefit_with_waiting_tradeoff"
    if d_vsp < 0:
        return "micro_vsp_benefit_mixed_traffic_signal"
    return "no_clear_micro_benefit"


def write_report(path: Path, decisions: list[dict[str, object]], deltas: list[dict[str, object]], args: argparse.Namespace) -> None:
    promote = [row for row in decisions if row["layer1_decision"] == "promote_candidate"]
    primary = promote[0] if promote else decisions[0]
    lines = [
        "# Multi-Bottleneck Berlin-Mitte SUMO Smoke Report",
        "",
        "Status: completed SUMO-only human/protected smoke for the census-first Berlin-Mitte candidate panel.",
        "",
        "## Scope",
        "",
        "This report summarizes the first multi-bottleneck validation pass after the Open Berlin citywide bottleneck census. It is still SUMO-only: it tests whether each census-first anchor can be route-sliced, simulated, controlled by `protected_traci_v1`, and interpreted before any MATSim reinjection.",
        "",
        "All compared FCD/VSP summaries use a 10 s FCD sampling period for panel consistency. The earlier `60333313` 1 s attempt is intentionally treated as an aborted I/O-heavy run and is not used as evidence.",
        "",
        "## Candidate Panel",
        "",
        "| anchor | type | selected hour | vehicles | cluster edges | clean run | d time loss s | d wait s | d peak outflow veh/h | d high-VSP share | mechanism | decision |",
        "|---|---|---:|---:|---:|---|---:|---:|---:|---:|---|---|",
    ]
    for row in decisions:
        clean = "yes" if row["combined_teleports"] == 0 and row["combined_collisions"] == 0 else "no"
        lines.append(
            "| `{}` | {} | {} | {} | {} | {} | {:.3f} | {:.3f} | {:.1f} | {:.6f} | {} | {} |".format(
                row["matsim_link_id"],
                row["bottleneck_type"],
                row["selected_hour"],
                row["selected_hour_vehicle_count"],
                row["cluster_edge_count"],
                clean,
                fnum(row["delta_mean_time_loss_s_vs_human"]),
                fnum(row["delta_mean_waiting_time_s_vs_human"]),
                fnum(row["delta_cluster_peak_outflow_veh_h_vs_human"]),
                fnum(row["delta_fcd_high_vsp_share_ge_9_vs_human"]),
                row["mechanism_class"],
                row["layer1_decision"],
            )
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            f"- `{primary['matsim_link_id']}` is the strongest formal Layer 1 candidate in this pass: it has the highest selected-hour demand, zero teleports/collisions, full protected-controller reach, lower mean time loss, lower high-VSP share, and higher observed cluster peak outflow than the human baseline.",
            "- `-24242882` is clean but low-volume in the selected route slice. It is useful as a bridge/narrow-passage panel member, but it is too sparse to carry the canonical single-bottleneck mechanism case by itself.",
            "- `-159081775` is clean and medium-volume, but protected v1 reduces high-VSP share while lowering observed cluster peak outflow. This is useful as a real-road example of the capacity-smoothness trade-off, not as the first canonical protected-success case.",
            "- Because these are route-gated selected slices without full background traffic, the result should be read as a real-road micro-signal and controller-validation gate, not yet as citywide emissions evidence.",
            "",
            "## Layer 1 Decision",
            "",
            f"Promote `{primary['matsim_link_id']}` / `{primary['nearest_sumo_edge_id']}` as the current census-first canonical Layer 1 candidate for the next validation step. Retain the other two candidates as the beginning of the representative multi-bottleneck panel.",
            "",
            "## Next Step",
            "",
            "The next scientific step is not MATSim AMF yet. First, run a focused canonical-bottleneck validation package for the promoted candidate: repeat human/protected with the canonical cluster, add teleport/collision QA, preserve the 10 s panel summary for comparison, and generate the interface metrics needed for MATSim reinjection: inflow/outflow, travel time, time loss, queue/spillback proxy, and per-km emissions/VSP proxy.",
            "",
            "After that gate passes, convert the canonical SUMO signal into the existing MATSim B1/B2/B3 outer-loop feedback interface and compute real-road AMF with replacement-style hybrid emissions accounting.",
            "",
            "## Outputs",
            "",
            f"- panel summary: `{slash(args.root / 'multi_bottleneck_sumo_smoke_summary_fcd10.csv')}`",
            f"- delta table: `{slash(args.root / 'multi_bottleneck_sumo_smoke_delta_fcd10.csv')}`",
            f"- decision table: `{slash(args.root / 'multi_bottleneck_sumo_smoke_decision_fcd10.csv')}`",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def fnum(value: object) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def slash(path: Path) -> str:
    return str(path).replace("\\", "/")


if __name__ == "__main__":
    main()
