from __future__ import annotations

import argparse
import csv
import statistics
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_DIR = ROOT / "05_experiment_runs" / "phase3_real_road_canonical_bottleneck_60333313_v1"
DEFAULT_SMOKE_DIR = DEFAULT_OUTPUT_DIR / "sumo_smoke_roleaware_fcd10"
DEFAULT_SOURCE_DIR = (
    ROOT / "05_experiment_runs" / "phase3_real_road_multi_bottleneck_smoke_v1" / "60333313_molkenmarkt"
)
DEFAULT_SHORTLIST = (
    ROOT
    / "04_simulation_assets"
    / "mapping"
    / "open_berlin_citywide_bottleneck_census"
    / "open_berlin_panel_decision_shortlist.csv"
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--smoke-dir", type=Path, default=DEFAULT_SMOKE_DIR)
    parser.add_argument("--source-dir", type=Path, default=DEFAULT_SOURCE_DIR)
    parser.add_argument("--shortlist", type=Path, default=DEFAULT_SHORTLIST)
    parser.add_argument("--anchor-link-id", default="60333313")
    parser.add_argument("--begin", type=float, default=54_000.0)
    parser.add_argument("--end", type=float, default=61_200.0)
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)

    source_definition = read_csv(args.source_dir / "cluster_definition.csv")
    smoke_definition = read_csv(args.smoke_dir / "summary" / "real_road_cluster_definition.csv")
    summary_rows = read_csv(args.smoke_dir / "summary" / "real_road_sumo_smoke_summary.csv")
    delta_rows = read_csv(args.smoke_dir / "summary" / "real_road_sumo_smoke_delta_vs_human.csv")
    status_rows = read_csv(args.smoke_dir / "summary" / "real_road_sumo_smoke_status.csv")
    anchor = read_anchor(args.shortlist, args.anchor_link_id)

    definition_rows = canonical_definition_rows(source_definition, smoke_definition, anchor)
    edge_rows = []
    for variant in ("human_baseline", "protected_traci_v1"):
        edge_rows.extend(
            parse_edge_timebins(
                args.smoke_dir / "outputs" / variant / "edge_60s.xml",
                variant,
                definition_rows,
                args.begin,
                args.end,
            )
        )
    region_rows = aggregate_region_rows(edge_rows)
    correction_rows = build_correction_rows(region_rows, anchor)

    write_csv(args.output_dir / "canonical_bottleneck_definition.csv", definition_rows)
    write_csv(args.output_dir / "canonical_variant_summary.csv", summary_rows)
    write_csv(args.output_dir / "canonical_delta_vs_human.csv", delta_rows)
    write_csv(args.output_dir / "canonical_run_status.csv", status_rows)
    write_csv(args.output_dir / "canonical_edge_timebin_metrics.csv", edge_rows)
    write_csv(args.output_dir / "canonical_region_timebin_metrics.csv", region_rows)
    write_csv(args.output_dir / "canonical_interface_correction_table.csv", correction_rows)
    write_report(
        args.output_dir / "CANONICAL_BOTTLENECK_VALIDATION_REPORT.md",
        definition_rows,
        summary_rows,
        delta_rows,
        status_rows,
        region_rows,
        correction_rows,
        anchor,
        args,
    )

    print(f"wrote={args.output_dir / 'CANONICAL_BOTTLENECK_VALIDATION_REPORT.md'}")
    protected_delta = delta_rows[0]
    print(
        "canonical_delta "
        f"time_loss={float(protected_delta['delta_mean_time_loss_s_vs_human']):.3f} "
        f"wait={float(protected_delta['delta_mean_waiting_time_s_vs_human']):.3f} "
        f"cluster_outflow={float(protected_delta['delta_cluster_peak_outflow_veh_h_vs_human']):.1f} "
        f"high_vsp={float(protected_delta['delta_fcd_high_vsp_share_ge_9_vs_human']):.6f}"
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


def read_anchor(path: Path, anchor_link_id: str) -> dict[str, str]:
    for row in read_csv(path):
        if row.get("matsim_link_id") == anchor_link_id and row.get("decision_panel") == "immediate_berlin_mitte":
            return row
    return {"matsim_link_id": anchor_link_id, "nearest_sumo_edge_id": anchor_link_id, "name": "Molkenmarkt"}


def canonical_definition_rows(
    source_rows: list[dict[str, str]],
    smoke_rows: list[dict[str, str]],
    anchor: dict[str, str],
) -> list[dict[str, object]]:
    smoke_by_edge = {row["edge_id"]: row for row in smoke_rows}
    rows: list[dict[str, object]] = []
    for row in sorted(source_rows, key=lambda item: float(item["cluster_order"])):
        edge = row["sumo_edge_id"]
        smoke = smoke_by_edge.get(edge, {})
        canonical_role = smoke.get("control_role", role_from_source(row["cluster_role"]))
        rows.append(
            {
                "canonical_case_id": "real_road_canonical_60333313_molkenmarkt_v1",
                "matsim_anchor_link_id": anchor.get("matsim_link_id", "60333313"),
                "nearest_sumo_edge_id": anchor.get("nearest_sumo_edge_id", "60333313"),
                "name": anchor.get("name", "Molkenmarkt"),
                "bottleneck_type": anchor.get("bottleneck_type", "arterial_corridor"),
                "cluster_order": row["cluster_order"],
                "sumo_edge_id": edge,
                "source_cluster_role": row["cluster_role"],
                "canonical_interface_role": canonical_role,
                "protected_discharge_control": smoke.get(
                    "protected_discharge_control", row.get("protected_discharge_control", "")
                ),
                "slice_count": smoke.get("slice_count", row.get("max_offset_count", "")),
                "note": "role-aware canonical definition; downstream edges are retained as context, not discharge-control edges",
            }
        )
    return rows


def role_from_source(role: str) -> str:
    value = role.lower()
    if "upstream" in value:
        return "upstream"
    if "downstream" in value:
        return "downstream"
    return "cluster"


def parse_edge_timebins(
    path: Path,
    variant: str,
    definition_rows: list[dict[str, object]],
    begin: float,
    end: float,
) -> list[dict[str, object]]:
    role_by_edge = {str(row["sumo_edge_id"]): str(row["canonical_interface_role"]) for row in definition_rows}
    control_by_edge = {str(row["sumo_edge_id"]): str(row["protected_discharge_control"]) for row in definition_rows}
    rows: list[dict[str, object]] = []
    current_begin = 0.0
    current_end = 0.0
    for event, elem in ET.iterparse(path, events=("start", "end")):
        if event == "start" and elem.tag == "interval":
            current_begin = fnum(elem.attrib.get("begin"))
            current_end = fnum(elem.attrib.get("end"))
            continue
        if event == "end" and elem.tag == "interval":
            elem.clear()
            continue
        if event != "end" or elem.tag != "edge":
            continue
        edge = elem.attrib.get("id", "")
        if edge not in role_by_edge or current_begin < begin or current_end > end:
            elem.clear()
            continue
        duration = max(1.0, current_end - current_begin)
        sampled = fnum(elem.attrib.get("sampledSeconds"))
        speed_relative = fnum(elem.attrib.get("speedRelative"))
        rows.append(
            {
                "variant": variant,
                "time_bin_begin_s": fmt(current_begin),
                "time_bin_end_s": fmt(current_end),
                "time_bin_duration_s": fmt(duration),
                "sumo_edge_id": edge,
                "canonical_interface_role": role_by_edge[edge],
                "protected_discharge_control": control_by_edge[edge],
                "entered": fmt(fnum(elem.attrib.get("entered"))),
                "left": fmt(fnum(elem.attrib.get("left"))),
                "outflow_veh_h": fmt(fnum(elem.attrib.get("left")) * 3600.0 / duration),
                "sampled_seconds": fmt(sampled),
                "traveltime_s": fmt(fnum(elem.attrib.get("traveltime"))),
                "time_loss_s": fmt(fnum(elem.attrib.get("timeLoss"))),
                "waiting_time_s": fmt(fnum(elem.attrib.get("waitingTime"))),
                "speed_mps": fmt(fnum(elem.attrib.get("speed"))),
                "speed_relative": fmt(speed_relative),
                "density": fmt(fnum(elem.attrib.get("density"))),
                "occupancy": fmt(fnum(elem.attrib.get("occupancy"))),
                "queue_proxy_low_speed_sampled_s": fmt(sampled if speed_relative and speed_relative < 0.30 else 0.0),
            }
        )
        elem.clear()
    return rows


def aggregate_region_rows(edge_rows: list[dict[str, object]]) -> list[dict[str, object]]:
    groups: dict[tuple[str, str, str, str], list[dict[str, object]]] = defaultdict(list)
    for row in edge_rows:
        for region in regions_for_role(str(row["canonical_interface_role"])):
            key = (str(row["variant"]), str(row["time_bin_begin_s"]), str(row["time_bin_end_s"]), region)
            groups[key].append(row)

    rows: list[dict[str, object]] = []
    for (variant, begin, end, region), members in sorted(groups.items()):
        sampled_total = sum(fnum(row["sampled_seconds"]) for row in members)
        duration = fnum(members[0]["time_bin_duration_s"])
        left_sum = sum(fnum(row["left"]) for row in members)
        entered_sum = sum(fnum(row["entered"]) for row in members)
        weighted = weighted_metrics(members, sampled_total)
        rows.append(
            {
                "variant": variant,
                "time_bin_begin_s": begin,
                "time_bin_end_s": end,
                "time_bin_duration_s": fmt(duration),
                "region_id": region,
                "edge_count_observed": str(len(members)),
                "entered_edge_sum": fmt(entered_sum),
                "left_edge_sum": fmt(left_sum),
                "edge_sum_outflow_veh_h": fmt(left_sum * 3600.0 / duration if duration else 0.0),
                "sampled_seconds": fmt(sampled_total),
                "weighted_traveltime_s": fmt(weighted["traveltime_s"]),
                "weighted_time_loss_s": fmt(weighted["time_loss_s"]),
                "weighted_speed_mps": fmt(weighted["speed_mps"]),
                "weighted_speed_relative": fmt(weighted["speed_relative"]),
                "waiting_time_sum_s": fmt(sum(fnum(row["waiting_time_s"]) for row in members)),
                "queue_proxy_s": fmt(
                    sum(fnum(row["waiting_time_s"]) + fnum(row["queue_proxy_low_speed_sampled_s"]) for row in members)
                ),
                "max_edge_outflow_veh_h": fmt(max(fnum(row["outflow_veh_h"]) for row in members)),
                "max_density": fmt(max(fnum(row["density"]) for row in members)),
                "max_occupancy": fmt(max(fnum(row["occupancy"]) for row in members)),
                "edge_ids": " ".join(str(row["sumo_edge_id"]) for row in members),
            }
        )
    return rows


def regions_for_role(role: str) -> list[str]:
    regions = ["micro_region_all_edges"]
    if role == "cluster":
        regions.append("bottleneck_core")
    elif role == "upstream":
        regions.append("upstream_approach")
    elif role == "downstream":
        regions.append("downstream_context")
    return regions


def weighted_metrics(rows: list[dict[str, object]], sampled_total: float) -> dict[str, float]:
    metrics = {"traveltime_s": 0.0, "time_loss_s": 0.0, "speed_mps": 0.0, "speed_relative": 0.0}
    if sampled_total <= 0:
        return metrics
    for metric in metrics:
        metrics[metric] = sum(fnum(row["sampled_seconds"]) * fnum(row[metric]) for row in rows) / sampled_total
    return metrics


def build_correction_rows(region_rows: list[dict[str, object]], anchor: dict[str, str]) -> list[dict[str, object]]:
    by_key = {
        (row["variant"], row["time_bin_begin_s"], row["time_bin_end_s"], row["region_id"]): row for row in region_rows
    }
    rows: list[dict[str, object]] = []
    for key, human in by_key.items():
        variant, begin, end, region = key
        if variant != "human_baseline":
            continue
        protected = by_key.get(("protected_traci_v1", begin, end, region))
        if protected is None:
            continue
        h_tt = fnum(human["weighted_traveltime_s"])
        p_tt = fnum(protected["weighted_traveltime_s"])
        h_loss = fnum(human["weighted_time_loss_s"])
        p_loss = fnum(protected["weighted_time_loss_s"])
        h_queue = fnum(human["queue_proxy_s"])
        p_queue = fnum(protected["queue_proxy_s"])
        h_out = fnum(human["edge_sum_outflow_veh_h"])
        p_out = fnum(protected["edge_sum_outflow_veh_h"])
        rows.append(
            {
                "feedback_id": "real_road_60333313_roleaware_canonical_v1",
                "matsim_anchor_link_id": anchor.get("matsim_link_id", "60333313"),
                "nearest_sumo_edge_id": anchor.get("nearest_sumo_edge_id", "60333313"),
                "region_id": region,
                "time_bin_begin_s": begin,
                "time_bin_end_s": end,
                "human_weighted_traveltime_s": human["weighted_traveltime_s"],
                "protected_weighted_traveltime_s": protected["weighted_traveltime_s"],
                "delta_weighted_traveltime_s": fmt(p_tt - h_tt),
                "human_weighted_time_loss_s": human["weighted_time_loss_s"],
                "protected_weighted_time_loss_s": protected["weighted_time_loss_s"],
                "delta_weighted_time_loss_s": fmt(p_loss - h_loss),
                "delta_queue_proxy_s": fmt(p_queue - h_queue),
                "delta_edge_sum_outflow_veh_h": fmt(p_out - h_out),
                "traveltime_ratio_protected_vs_human": fmt(p_tt / h_tt if h_tt else 1.0),
                "candidate_for_matsim_reinjection": str(region in {"bottleneck_core", "upstream_approach"}).lower(),
                "note": "role-aware SUMO signal; downstream context retained for diagnostics, not direct reinjection",
            }
        )
    return rows


def write_report(
    path: Path,
    definition_rows: list[dict[str, object]],
    summary_rows: list[dict[str, str]],
    delta_rows: list[dict[str, str]],
    status_rows: list[dict[str, str]],
    region_rows: list[dict[str, object]],
    correction_rows: list[dict[str, object]],
    anchor: dict[str, str],
    args: argparse.Namespace,
) -> None:
    human = next(row for row in summary_rows if row["variant"] == "human_baseline")
    protected = next(row for row in summary_rows if row["variant"] == "protected_traci_v1")
    delta = delta_rows[0]
    protected_status = next(row for row in status_rows if row["variant"] == "protected_traci_v1")
    clean = (
        human["final_teleports"] == "0"
        and protected["final_teleports"] == "0"
        and human["final_collisions"] == "0"
        and protected["final_collisions"] == "0"
        and protected_status["control_errors"] == "0"
    )
    aggregate = aggregate_full_window(region_rows)
    lines = [
        "# Canonical Bottleneck Validation Package: 60333313 / Molkenmarkt",
        "",
        "Status: focused role-aware SUMO validation completed; interface metrics exported for MATSim reinjection preparation.",
        "",
        "## Canonical Definition",
        "",
        f"- MATSim anchor link: `{anchor.get('matsim_link_id', '60333313')}`",
        f"- nearest SUMO edge: `{anchor.get('nearest_sumo_edge_id', '60333313')}`",
        f"- bottleneck type: `{anchor.get('bottleneck_type', 'arterial_corridor')}`",
        f"- selected route slice: `15:00-16:00`, `{human['vehicle_count']}` completed vehicles",
        "- role-aware rule: upstream and target edges receive discharge protection; downstream edges are retained as observation/context edges.",
        "",
        "| order | SUMO edge | interface role | discharge control | slice count |",
        "|---:|---|---|---|---:|",
    ]
    for row in definition_rows:
        lines.append(
            f"| {row['cluster_order']} | `{row['sumo_edge_id']}` | {row['canonical_interface_role']} | {row['protected_discharge_control']} | {row['slice_count']} |"
        )
    lines.extend(
        [
            "",
            "## Run QA",
            "",
            f"- clean run: `{str(clean).lower()}`",
            f"- human arrivals / teleports / collisions: `{human['final_arrived']}` / `{human['final_teleports']}` / `{human['final_collisions']}`",
            f"- protected arrivals / teleports / collisions: `{protected['final_arrived']}` / `{protected['final_teleports']}` / `{protected['final_collisions']}`",
            f"- protected controlled vehicles / discharge samples / errors: `{protected_status['unique_vehicles_controlled']}` / `{protected_status['discharge_samples']}` / `{protected_status['control_errors']}`",
            "",
            "## Human Vs Protected",
            "",
            "| metric | delta protected - human | interpretation |",
            "|---|---:|---|",
            f"| mean duration | {float(delta['delta_mean_duration_s_vs_human']):.3f} s | lower is better |",
            f"| mean waiting | {float(delta['delta_mean_waiting_time_s_vs_human']):.3f} s | positive means slightly more waiting |",
            f"| mean time loss | {float(delta['delta_mean_time_loss_s_vs_human']):.3f} s | lower is better |",
            f"| target/core peak outflow | {float(delta['delta_cluster_peak_outflow_veh_h_vs_human']):.1f} veh/h | positive means discharge preserved/improved |",
            f"| route-slice high-VSP share | {float(delta['delta_fcd_high_vsp_share_ge_9_vs_human']):.6f} | lower supports micro emissions proxy benefit |",
            f"| excess proxy pct vs distance | {float(delta['delta_excess_vsp_proxy_pct_vs_distance_vs_human']):.6f} | trip-level proxy can diverge from FCD high-VSP due waiting/delay terms |",
            "",
            "## Full-Window Interface Summary",
            "",
            "| region | d travel time s | d time loss s | d queue proxy s | d outflow veh/h | reinjection role |",
            "|---|---:|---:|---:|---:|---|",
        ]
    )
    for region, row in aggregate.items():
        lines.append(
            "| {} | {:.3f} | {:.3f} | {:.3f} | {:.3f} | {} |".format(
                region,
                row["delta_weighted_traveltime_s"],
                row["delta_weighted_time_loss_s"],
                row["delta_queue_proxy_s"],
                row["delta_edge_sum_outflow_veh_h"],
                "candidate" if region in {"bottleneck_core", "upstream_approach"} else "diagnostic",
            )
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- The role-aware canonical run preserves the main mechanism signal: protected v1 reduces mean time loss and high-VSP share while increasing target/core peak outflow.",
            "- Waiting time and the simple trip-level excess proxy rise slightly, so this is not a universal emissions win; it is a clean micro-physical interface signal that still requires MATSim behavioral AMF.",
            "- Target-edge FCD samples are sparse because the target SUMO edge is very short. Use route-slice FCD, edgeData outflow/time-loss, and region-level interface metrics for reinjection decisions rather than target-only FCD as a standalone emissions claim.",
            "- This package is still route-slice SUMO-only. It is ready for MATSim B1/B2/B3 feedback construction, not yet a citywide emissions conclusion.",
            "",
            "## Outputs",
            "",
            f"- canonical definition: `{slash(args.output_dir / 'canonical_bottleneck_definition.csv')}`",
            f"- variant summary: `{slash(args.output_dir / 'canonical_variant_summary.csv')}`",
            f"- delta table: `{slash(args.output_dir / 'canonical_delta_vs_human.csv')}`",
            f"- edge time-bin metrics: `{slash(args.output_dir / 'canonical_edge_timebin_metrics.csv')}`",
            f"- region time-bin metrics: `{slash(args.output_dir / 'canonical_region_timebin_metrics.csv')}`",
            f"- interface correction table: `{slash(args.output_dir / 'canonical_interface_correction_table.csv')}`",
            "",
            "## Next Step",
            "",
            "Build the real-road MATSim reinjection package from `canonical_interface_correction_table.csv`: start with B1 route-only, then B2 route+departure, then B3 full behavior. The emissions result should use the existing AMF logic first, then move to replacement-style hybrid accounting.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def aggregate_full_window(region_rows: list[dict[str, object]]) -> dict[str, dict[str, float]]:
    by_region_variant: dict[tuple[str, str], list[dict[str, object]]] = defaultdict(list)
    for row in region_rows:
        by_region_variant[(str(row["region_id"]), str(row["variant"]))].append(row)
    output: dict[str, dict[str, float]] = {}
    for (region, variant), rows in by_region_variant.items():
        if variant != "human_baseline":
            continue
        protected = by_region_variant.get((region, "protected_traci_v1"), [])
        if not protected:
            continue
        human_agg = summarize_region_window(rows)
        protected_agg = summarize_region_window(protected)
        output[region] = {
            "delta_weighted_traveltime_s": protected_agg["weighted_traveltime_s"] - human_agg["weighted_traveltime_s"],
            "delta_weighted_time_loss_s": protected_agg["weighted_time_loss_s"] - human_agg["weighted_time_loss_s"],
            "delta_queue_proxy_s": protected_agg["queue_proxy_s"] - human_agg["queue_proxy_s"],
            "delta_edge_sum_outflow_veh_h": protected_agg["edge_sum_outflow_veh_h"]
            - human_agg["edge_sum_outflow_veh_h"],
        }
    return output


def summarize_region_window(rows: list[dict[str, object]]) -> dict[str, float]:
    sampled = sum(fnum(row["sampled_seconds"]) for row in rows)
    duration = sum(fnum(row["time_bin_duration_s"]) for row in rows)
    return {
        "weighted_traveltime_s": weighted_across_time(rows, sampled, "weighted_traveltime_s"),
        "weighted_time_loss_s": weighted_across_time(rows, sampled, "weighted_time_loss_s"),
        "queue_proxy_s": sum(fnum(row["queue_proxy_s"]) for row in rows),
        "edge_sum_outflow_veh_h": sum(fnum(row["left_edge_sum"]) for row in rows) * 3600.0 / duration
        if duration
        else 0.0,
    }


def weighted_across_time(rows: list[dict[str, object]], sampled: float, field: str) -> float:
    if sampled <= 0:
        return 0.0
    return sum(fnum(row["sampled_seconds"]) * fnum(row[field]) for row in rows) / sampled


def fnum(value: object) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def fmt(value: float) -> str:
    return f"{value:.6f}"


def slash(path: Path) -> str:
    return str(path).replace("\\", "/")


if __name__ == "__main__":
    main()
