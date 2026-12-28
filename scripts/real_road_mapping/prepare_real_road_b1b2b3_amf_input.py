from __future__ import annotations

import argparse
import csv
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from typing import Any

import summarize_canonical_micro_emissions as emissions


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CALIBRATION_DIR = ROOT / "05_experiment_runs" / "phase3_real_road_micro_emissions_calibration_v1"
DEFAULT_OUTPUT_DIR = ROOT / "05_experiment_runs" / "phase3_real_road_b1b2b3_amf_input_v1"
DEFAULT_STRATEGIES = (
    "protected_static_weaker",
    "protected_static_balanced",
    "protected_static_weak_sigma_only",
)
BEHAVIOR_VARIANTS = {
    "B1": "route choice only",
    "B2": "route choice plus departure-time choice",
    "B3": "route choice plus departure-time plus mode choice",
}
REGION_ORDER = (
    "route_slice_all",
    "micro_region_all_edges",
    "upstream_approach",
    "bottleneck_core",
    "downstream_context",
)
REINJECTION_REGIONS = {"upstream_approach", "bottleneck_core"}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prepare a real-road B1/B2/B3 AMF input package from direct-SUMO micro-emissions calibration."
    )
    parser.add_argument("--calibration-dir", type=Path, default=DEFAULT_CALIBRATION_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--strategies", default=",".join(DEFAULT_STRATEGIES))
    parser.add_argument("--anchor-link-id", default="60333313")
    parser.add_argument("--anchor-name", default="Molkenmarkt")
    parser.add_argument("--begin", type=float, default=54_000.0)
    parser.add_argument("--end", type=float, default=61_200.0)
    parser.add_argument("--time-bin-seconds", type=int, default=60)
    parser.add_argument("--min-capacity-multiplier", type=float, default=0.20)
    parser.add_argument("--max-capacity-multiplier", type=float, default=1.50)
    parser.add_argument("--max-speedup-factor", type=float, default=1.25)
    args = parser.parse_args()

    selected = [item.strip() for item in args.strategies.split(",") if item.strip()]
    if not selected:
        raise SystemExit("No strategies selected.")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    cluster_definition = args.calibration_dir / "strategy_runs" / "human" / "summary" / "real_road_cluster_definition.csv"
    edge_roles = load_edge_roles(cluster_definition)
    if not edge_roles:
        raise SystemExit(f"No edge roles found in {cluster_definition}")

    strategy_summary = {row["strategy_key"]: row for row in read_csv(args.calibration_dir / "real_road_micro_emissions_strategy_summary.csv")}
    delta_summary = {row["strategy_key"]: row for row in read_csv(args.calibration_dir / "real_road_micro_emissions_delta_vs_human.csv")}
    parameters = {row["strategy_key"]: row for row in read_csv(args.calibration_dir / "real_road_micro_emissions_strategy_parameters.csv")}

    missing = [strategy for strategy in selected if strategy not in delta_summary]
    if missing:
        raise SystemExit(f"Missing selected strategies in delta table: {', '.join(missing)}")

    strategy_rows = build_strategy_selection_rows(selected, strategy_summary, delta_summary, parameters)
    edge_rows = build_edge_timebin_rows(args.calibration_dir, ["human", *selected], edge_roles, args.begin, args.end)
    region_rows = aggregate_region_rows(edge_rows)

    emission_timebin_rows = build_emission_timebin_rows(
        args.calibration_dir,
        selected,
        edge_roles,
        args.time_bin_seconds,
        args.begin,
        args.end,
    )
    feedback_rows = build_feedback_rows(
        selected,
        region_rows,
        emission_timebin_rows,
        args.anchor_link_id,
        args.anchor_name,
        args.min_capacity_multiplier,
        args.max_capacity_multiplier,
        args.max_speedup_factor,
    )
    correction_rows = build_correction_rows(feedback_rows)
    manifest_rows = build_run_manifest(selected, strategy_rows, args.anchor_link_id)

    write_csv(args.output_dir / "real_road_amf_strategy_selection.csv", strategy_rows)
    write_csv(args.output_dir / "real_road_amf_edge_timebin_metrics.csv", edge_rows)
    write_csv(args.output_dir / "real_road_amf_region_timebin_metrics.csv", region_rows)
    write_csv(args.output_dir / "real_road_amf_emissions_timebin_metrics.csv", emission_timebin_rows)
    write_csv(args.output_dir / "real_road_amf_interface_timebin_feedback.csv", feedback_rows)
    write_csv(args.output_dir / "real_road_amf_network_correction_candidates.csv", correction_rows)
    write_csv(args.output_dir / "real_road_amf_run_manifest.csv", manifest_rows)
    write_report(args.output_dir / "REAL_ROAD_B1B2B3_AMF_INPUT_PACKAGE_REPORT.md", strategy_rows, feedback_rows, manifest_rows, args)

    print(f"wrote={args.output_dir / 'REAL_ROAD_B1B2B3_AMF_INPUT_PACKAGE_REPORT.md'}")
    for row in strategy_rows:
        print(
            f"{row['strategy_key']} role={row['amf_role']} "
            f"route_CO2={float(row['route_slice_delta_CO2_pct_vs_human']):.3f}% "
            f"micro_CO2={float(row['micro_region_delta_CO2_pct_vs_human']):.3f}% "
            f"outflow={float(row['delta_cluster_peak_outflow_veh_h_vs_human']):.1f}"
        )


def load_edge_roles(path: Path) -> dict[str, str]:
    rows = read_csv(path)
    roles: dict[str, str] = {}
    for row in rows:
        edge = row.get("edge_id") or row.get("sumo_edge_id")
        role = row.get("control_role") or row.get("trace_role") or row.get("canonical_interface_role")
        if not edge or not role:
            continue
        roles[edge] = normalize_role(role)
    return roles


def normalize_role(role: str) -> str:
    value = role.strip().lower()
    if value in {"cluster", "target", "bottleneck", "core"}:
        return "cluster"
    if "upstream" in value:
        return "upstream"
    if "downstream" in value:
        return "downstream"
    return value


def build_strategy_selection_rows(
    selected: list[str],
    strategy_summary: dict[str, dict[str, str]],
    delta_summary: dict[str, dict[str, str]],
    parameters: dict[str, dict[str, str]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for index, strategy in enumerate(selected):
        summary = strategy_summary[strategy]
        delta = delta_summary[strategy]
        params = parameters.get(strategy, {})
        if strategy == "protected_static_weaker":
            role = "primary_micro_benefit_input"
            rationale = "largest route-slice direct CO2 reduction among strict-pass candidates, with no peak-outflow loss"
        elif strategy == "protected_static_balanced":
            role = "robustness_discharge_positive"
            rationale = "smaller route-slice CO2 benefit but stronger high-VSP reduction and positive peak-outflow margin"
        elif strategy == "protected_static_weak_sigma_only":
            role = "robustness_minimal_behavior_change"
            rationale = "minimal static intervention: human acceleration, braking and headway retained; only driver imperfection is reduced"
        else:
            role = f"selected_{index + 1}"
            rationale = "selected strict-pass micro-emissions candidate"
        rows.append(
            {
                "strategy_key": strategy,
                "strategy_label": summary.get("strategy_label", ""),
                "amf_role": role,
                "kind": summary.get("kind", ""),
                "route_slice_delta_CO2_pct_vs_human": delta["route_slice_delta_CO2_pct_vs_human"],
                "micro_region_delta_CO2_pct_vs_human": delta["micro_region_delta_CO2_pct_vs_human"],
                "delta_cluster_peak_outflow_veh_h_vs_human": delta["delta_cluster_peak_outflow_veh_h_vs_human"],
                "delta_fcd_high_vsp_share_ge_9_vs_human": delta["delta_fcd_high_vsp_share_ge_9_vs_human"],
                "delta_mean_time_loss_s_vs_human": delta["delta_mean_time_loss_s_vs_human"],
                "delta_mean_waiting_time_s_vs_human": delta["delta_mean_waiting_time_s_vs_human"],
                "calibration_decision": delta["calibration_decision"],
                "accel": params.get("static_accel", params.get("accel", "")),
                "decel": params.get("static_decel", params.get("decel", "")),
                "sigma": params.get("static_sigma", params.get("sigma", "")),
                "tau": params.get("static_tau", params.get("tau", "")),
                "rationale": rationale,
            }
        )
    return rows


def build_edge_timebin_rows(
    calibration_dir: Path,
    strategies: list[str],
    edge_roles: dict[str, str],
    begin: float,
    end: float,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for strategy in strategies:
        path = strategy_output_file(calibration_dir, strategy, "edge_60s.xml")
        if not path.exists():
            raise SystemExit(f"Missing edgeData output for {strategy}: {path}")
        rows.extend(parse_edge_timebins(path, strategy, edge_roles, begin, end))
    return rows


def parse_edge_timebins(
    path: Path,
    strategy: str,
    edge_roles: dict[str, str],
    begin: float,
    end: float,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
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
        edge_id = elem.attrib.get("id", "")
        if edge_id not in edge_roles or current_begin < begin or current_end > end:
            elem.clear()
            continue
        duration = max(1.0, current_end - current_begin)
        sampled = fnum(elem.attrib.get("sampledSeconds"))
        speed_relative = fnum(elem.attrib.get("speedRelative"))
        rows.append(
            {
                "strategy_key": strategy,
                "time_bin_begin_s": fmt(current_begin),
                "time_bin_end_s": fmt(current_end),
                "time_bin_duration_s": fmt(duration),
                "sumo_edge_id": edge_id,
                "interface_role": edge_roles[edge_id],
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
                "queue_proxy_low_speed_sampled_s": fmt(sampled if 0.0 < speed_relative < 0.30 else 0.0),
            }
        )
        elem.clear()
    return rows


def aggregate_region_rows(edge_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in edge_rows:
        for region in regions_for_role(str(row["interface_role"])):
            key = (str(row["strategy_key"]), str(row["time_bin_begin_s"]), str(row["time_bin_end_s"]), region)
            groups[key].append(row)

    rows: list[dict[str, Any]] = []
    for (strategy, begin, end, region), members in sorted(groups.items()):
        sampled_total = sum(fnum(row["sampled_seconds"]) for row in members)
        duration = fnum(members[0]["time_bin_duration_s"])
        left_sum = sum(fnum(row["left"]) for row in members)
        entered_sum = sum(fnum(row["entered"]) for row in members)
        rows.append(
            {
                "strategy_key": strategy,
                "time_bin_begin_s": begin,
                "time_bin_end_s": end,
                "time_bin_duration_s": fmt(duration),
                "region_id": region,
                "edge_count_observed": str(len(members)),
                "entered_edge_sum": fmt(entered_sum),
                "left_edge_sum": fmt(left_sum),
                "edge_sum_outflow_veh_h": fmt(left_sum * 3600.0 / duration if duration else 0.0),
                "sampled_seconds": fmt(sampled_total),
                "weighted_traveltime_s": fmt(weighted(members, sampled_total, "traveltime_s")),
                "weighted_time_loss_s": fmt(weighted(members, sampled_total, "time_loss_s")),
                "weighted_speed_mps": fmt(weighted(members, sampled_total, "speed_mps")),
                "weighted_speed_relative": fmt(weighted(members, sampled_total, "speed_relative")),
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


def build_emission_timebin_rows(
    calibration_dir: Path,
    selected: list[str],
    edge_roles: dict[str, str],
    time_bin_seconds: int,
    begin: float,
    end: float,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for strategy in ["human", *selected]:
        emissions_path = strategy_output_file(calibration_dir, strategy, "emissions.xml")
        if not emissions_path.exists():
            raise SystemExit(f"Missing emissions output for {strategy}: {emissions_path}")
        parsed = emissions.summarize_emissions(emissions_path, edge_roles, time_bin_seconds)
        for (region, bin_start), stats in sorted(parsed["timebins"].items()):
            if bin_start < begin or bin_start + time_bin_seconds > end:
                continue
            finalized = emissions.finalize_stats(stats)
            rows.append(
                {
                    "strategy_key": strategy,
                    "scope": region,
                    "time_bin_begin_s": fmt(float(bin_start)),
                    "time_bin_end_s": fmt(float(bin_start + time_bin_seconds)),
                    "vehicle_count": finalized["vehicle_count"],
                    "sample_count": finalized["sample_count"],
                    "CO2_g": fmt(float(finalized["CO2_g"])),
                    "CO_g": fmt(float(finalized["CO_g"])),
                    "HC_g": fmt(float(finalized["HC_g"])),
                    "NOx_g": fmt(float(finalized["NOx_g"])),
                    "PMx_g": fmt(float(finalized["PMx_g"])),
                    "mean_speed_mps": fmt(float(finalized["mean_speed_mps"])),
                    "idle_sample_share": fmt(float(finalized["idle_sample_share"])),
                }
            )
    return rows


def strategy_output_file(calibration_dir: Path, strategy: str, filename: str) -> Path:
    output_root = calibration_dir / "strategy_runs" / strategy / "outputs"
    direct = output_root / filename
    if direct.exists():
        return direct
    matches = sorted(output_root.glob(f"*/{filename}"))
    if len(matches) == 1:
        return matches[0]
    if not matches:
        return direct
    raise SystemExit(f"Ambiguous output files for {strategy}/{filename}: {matches}")


def build_feedback_rows(
    selected: list[str],
    region_rows: list[dict[str, Any]],
    emission_rows: list[dict[str, Any]],
    anchor_link_id: str,
    anchor_name: str,
    min_capacity_multiplier: float,
    max_capacity_multiplier: float,
    max_speedup_factor: float,
) -> list[dict[str, Any]]:
    regions = {
        (row["strategy_key"], row["time_bin_begin_s"], row["time_bin_end_s"], row["region_id"]): row
        for row in region_rows
    }
    emissions_by_key = {
        (row["strategy_key"], row["time_bin_begin_s"], row["time_bin_end_s"], row["scope"]): row
        for row in emission_rows
    }
    rows: list[dict[str, Any]] = []
    for strategy in selected:
        for key, human in regions.items():
            human_strategy, begin, end, region = key
            if human_strategy != "human":
                continue
            protected = regions.get((strategy, begin, end, region))
            if not protected:
                continue
            human_emissions = emissions_by_key.get(("human", begin, end, region), {})
            protected_emissions = emissions_by_key.get((strategy, begin, end, region), {})
            h_tt = fnum(human["weighted_traveltime_s"])
            p_tt = fnum(protected["weighted_traveltime_s"])
            h_out = fnum(human["edge_sum_outflow_veh_h"])
            p_out = fnum(protected["edge_sum_outflow_veh_h"])
            h_co2 = fnum(human_emissions.get("CO2_g"))
            p_co2 = fnum(protected_emissions.get("CO2_g"))
            travel_time_ratio = p_tt / h_tt if h_tt else 1.0
            speed_factor = clamp(1.0 / travel_time_ratio if travel_time_ratio else 1.0, 1.0 / max_speedup_factor, max_speedup_factor)
            capacity_multiplier = clamp(p_out / h_out if h_out else 1.0, min_capacity_multiplier, max_capacity_multiplier)
            rows.append(
                {
                    "feedback_id": "real_road_60333313_b1b2b3_amf_input_v1",
                    "strategy_key": strategy,
                    "matsim_anchor_link_id": anchor_link_id,
                    "anchor_name": anchor_name,
                    "sumo_region_id": region,
                    "time_bin_begin_s": begin,
                    "time_bin_end_s": end,
                    "candidate_for_matsim_reinjection": str(region in REINJECTION_REGIONS).lower(),
                    "human_weighted_traveltime_s": human["weighted_traveltime_s"],
                    "strategy_weighted_traveltime_s": protected["weighted_traveltime_s"],
                    "delta_weighted_traveltime_s": fmt(p_tt - h_tt),
                    "travel_time_ratio_strategy_vs_human": fmt(travel_time_ratio),
                    "suggested_speed_factor_vs_human": fmt(speed_factor),
                    "human_weighted_time_loss_s": human["weighted_time_loss_s"],
                    "strategy_weighted_time_loss_s": protected["weighted_time_loss_s"],
                    "delta_weighted_time_loss_s": fmt(fnum(protected["weighted_time_loss_s"]) - fnum(human["weighted_time_loss_s"])),
                    "human_queue_proxy_s": human["queue_proxy_s"],
                    "strategy_queue_proxy_s": protected["queue_proxy_s"],
                    "delta_queue_proxy_s": fmt(fnum(protected["queue_proxy_s"]) - fnum(human["queue_proxy_s"])),
                    "human_edge_sum_outflow_veh_h": human["edge_sum_outflow_veh_h"],
                    "strategy_edge_sum_outflow_veh_h": protected["edge_sum_outflow_veh_h"],
                    "delta_edge_sum_outflow_veh_h": fmt(p_out - h_out),
                    "capacity_multiplier_strategy_vs_human": fmt(capacity_multiplier),
                    "human_CO2_g": fmt(h_co2),
                    "strategy_CO2_g": fmt(p_co2),
                    "delta_CO2_g_vs_human": fmt(p_co2 - h_co2),
                    "delta_CO2_pct_vs_human": fmt((p_co2 - h_co2) / h_co2 * 100.0 if h_co2 else 0.0),
                    "human_idle_sample_share": human_emissions.get("idle_sample_share", ""),
                    "strategy_idle_sample_share": protected_emissions.get("idle_sample_share", ""),
                    "delta_idle_sample_share": fmt(
                        fnum(protected_emissions.get("idle_sample_share")) - fnum(human_emissions.get("idle_sample_share"))
                    ),
                    "note": "Interface signal from direct-SUMO real-road micro-emissions calibration; SUMO supplies micro-physical deltas, MATSim should propagate behavioral response.",
                }
            )
    return rows


def build_correction_rows(feedback_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for feedback in feedback_rows:
        if feedback["candidate_for_matsim_reinjection"] != "true":
            continue
        for variant, description in BEHAVIOR_VARIANTS.items():
            rows.append(
                {
                    "target_behavior_variant": variant,
                    "behavior_description": description,
                    "target_runtime_status": "prepared_not_run",
                    "feedback_id": feedback["feedback_id"],
                    "strategy_key": feedback["strategy_key"],
                    "matsim_anchor_link_id": feedback["matsim_anchor_link_id"],
                    "sumo_region_id": feedback["sumo_region_id"],
                    "time_bin_begin_s": feedback["time_bin_begin_s"],
                    "time_bin_end_s": feedback["time_bin_end_s"],
                    "generalized_time_correction_s": feedback["delta_weighted_traveltime_s"],
                    "time_loss_correction_s": feedback["delta_weighted_time_loss_s"],
                    "queue_proxy_correction_s": feedback["delta_queue_proxy_s"],
                    "speed_factor_vs_human": feedback["suggested_speed_factor_vs_human"],
                    "capacity_multiplier_vs_human": feedback["capacity_multiplier_strategy_vs_human"],
                    "micro_CO2_correction_g": feedback["delta_CO2_g_vs_human"],
                    "micro_CO2_correction_pct": feedback["delta_CO2_pct_vs_human"],
                    "implementation_note": "Use this as a candidate time-windowed link/cost correction. Open Berlin strategy toggles still require a dedicated B1/B2/B3 run wrapper.",
                }
            )
    return rows


def build_run_manifest(selected: list[str], strategy_rows: list[dict[str, Any]], anchor_link_id: str) -> list[dict[str, Any]]:
    role_by_strategy = {row["strategy_key"]: row["amf_role"] for row in strategy_rows}
    rows: list[dict[str, Any]] = []
    for strategy in selected:
        for variant, description in BEHAVIOR_VARIANTS.items():
            rows.append(
                {
                    "target_behavior_variant": variant,
                    "behavior_description": description,
                    "strategy_key": strategy,
                    "amf_role": role_by_strategy.get(strategy, ""),
                    "matsim_anchor_link_id": anchor_link_id,
                    "status": "input_package_prepared_not_run",
                    "required_runtime_step": "build Open Berlin wrapper/config that can isolate B1/B2/B3 behavior and apply time-windowed link corrections",
                    "expected_amf_question": "Will the direct-SUMO micro CO2 benefit be preserved, attenuated, amplified, or reversed after MATSim behavioral feedback?",
                }
            )
    return rows


def weighted(rows: list[dict[str, Any]], sampled_total: float, field: str) -> float:
    if sampled_total <= 0.0:
        return 0.0
    return sum(fnum(row["sampled_seconds"]) * fnum(row[field]) for row in rows) / sampled_total


def write_report(
    path: Path,
    strategy_rows: list[dict[str, Any]],
    feedback_rows: list[dict[str, Any]],
    manifest_rows: list[dict[str, Any]],
    args: argparse.Namespace,
) -> None:
    full_window = summarize_full_window(feedback_rows)
    lines = [
        "# Real-Road B1/B2/B3 AMF Input Package",
        "",
        "Status: input package prepared; MATSim B1/B2/B3 runs are not yet executed.",
        "",
        "## Purpose",
        "",
        (
            "This package converts the real-road SUMO direct-emissions calibration for the "
            "`60333313` / Molkenmarkt canonical bottleneck into MATSim-facing interface "
            "signals. It is the bridge between the micro-emissions gate and the real-road "
            "B1/B2/B3 AMF test."
        ),
        "",
        "## Selected Micro-Benefit Inputs",
        "",
        "| strategy | AMF role | route CO2 delta | micro-region CO2 delta | peak outflow delta | high-VSP delta |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for row in strategy_rows:
        lines.append(
            "| `{}` | {} | {:.3f}% | {:.3f}% | {:.1f} veh/h | {:.6f} |".format(
                row["strategy_key"],
                row["amf_role"],
                float(row["route_slice_delta_CO2_pct_vs_human"]),
                float(row["micro_region_delta_CO2_pct_vs_human"]),
                float(row["delta_cluster_peak_outflow_veh_h_vs_human"]),
                float(row["delta_fcd_high_vsp_share_ge_9_vs_human"]),
            )
        )
    lines.extend(
        [
            "",
            "Interpretation:",
            "",
            "- `protected_static_weaker` is the primary AMF input because it has the clearest route-slice CO2 reduction while preserving peak outflow.",
            "- `protected_static_balanced` is a discharge-positive robustness input because it has smaller route CO2 benefit but stronger high-VSP and outflow margins.",
            "- `protected_static_weak_sigma_only` is a minimal-change robustness input. It keeps human acceleration, braking and headway, and only reduces driver imperfection (`sigma`), so it tests whether small variance reduction alone can survive city feedback.",
            "- None of these replaces the final state-dependent TraCI controller claim; they are calibrated static micro-benefit inputs for the next AMF step.",
            "",
            "## Full-Window Interface Summary",
            "",
            "| strategy | region | d travel time s | d time loss s | d queue proxy s | capacity multiplier | d CO2 % | reinject? |",
            "|---|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    for key in sorted(full_window):
        row = full_window[key]
        lines.append(
            "| `{}` | {} | {:.3f} | {:.3f} | {:.3f} | {:.3f} | {:.3f}% | {} |".format(
                row["strategy_key"],
                row["sumo_region_id"],
                row["delta_weighted_traveltime_s"],
                row["delta_weighted_time_loss_s"],
                row["delta_queue_proxy_s"],
                row["capacity_multiplier_strategy_vs_human"],
                row["delta_CO2_pct_vs_human"],
                row["candidate_for_matsim_reinjection"],
            )
        )
    lines.extend(
        [
            "",
            "## B1/B2/B3 Run Manifest",
            "",
            f"- prepared rows: `{len(manifest_rows)}`",
            "- B1: route choice only.",
            "- B2: route choice plus departure-time choice.",
            "- B3: route choice plus departure-time plus mode choice.",
            "",
            "The Open Berlin jar currently adds route, departure-time and subtour-mode-choice strategies in code. A dedicated wrapper is available as `scripts/real_road_mapping/java/OpenBerlinB123Scenario.java` with compile helper `scripts/real_road_mapping/compile_open_berlin_b123_wrapper.ps1`. The wrapper exposes `--behavior-variant B1|B2|B3` and removes person-level strategies after the normal Open Berlin scenario preparation. The remaining engineering step is to apply these time-windowed link/cost corrections during wrapper runs.",
            "",
            "## Outputs",
            "",
            "- `real_road_amf_strategy_selection.csv`",
            "- `real_road_amf_edge_timebin_metrics.csv`",
            "- `real_road_amf_region_timebin_metrics.csv`",
            "- `real_road_amf_emissions_timebin_metrics.csv`",
            "- `real_road_amf_interface_timebin_feedback.csv`",
            "- `real_road_amf_network_correction_candidates.csv`",
            "- `real_road_amf_run_manifest.csv`",
            "",
            "## Next Step",
            "",
            "Run a small 0-iteration wrapper smoke for B1/B2/B3, then connect the prepared link/time-window correction candidates to the wrapper. The first full AMF run should use `protected_static_weaker`; robustness runs should then use `protected_static_balanced` and `protected_static_weak_sigma_only`.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def summarize_full_window(feedback_rows: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in feedback_rows:
        groups[(row["strategy_key"], row["sumo_region_id"])].append(row)
    output: dict[tuple[str, str], dict[str, Any]] = {}
    for key, rows in groups.items():
        sampled_weight = len(rows)
        strategy, region = key
        output[key] = {
            "strategy_key": strategy,
            "sumo_region_id": region,
            "candidate_for_matsim_reinjection": rows[0]["candidate_for_matsim_reinjection"],
            "delta_weighted_traveltime_s": sum(fnum(row["delta_weighted_traveltime_s"]) for row in rows) / sampled_weight,
            "delta_weighted_time_loss_s": sum(fnum(row["delta_weighted_time_loss_s"]) for row in rows) / sampled_weight,
            "delta_queue_proxy_s": sum(fnum(row["delta_queue_proxy_s"]) for row in rows),
            "capacity_multiplier_strategy_vs_human": sum(fnum(row["capacity_multiplier_strategy_vs_human"]) for row in rows)
            / sampled_weight,
            "delta_CO2_pct_vs_human": aggregate_pct(rows, "strategy_CO2_g", "human_CO2_g"),
        }
    return output


def aggregate_pct(rows: list[dict[str, Any]], numerator_field: str, denominator_field: str) -> float:
    numerator = sum(fnum(row[numerator_field]) for row in rows)
    denominator = sum(fnum(row[denominator_field]) for row in rows)
    if denominator == 0.0:
        return 0.0
    return (numerator - denominator) / denominator * 100.0


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def fnum(value: object) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def fmt(value: float) -> str:
    return f"{value:.6f}"


def clamp(value: float, low: float, high: float) -> float:
    return min(high, max(low, value))


if __name__ == "__main__":
    main()
