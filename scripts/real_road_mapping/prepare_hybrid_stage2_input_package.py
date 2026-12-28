from __future__ import annotations

import argparse
import csv
import statistics
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GATE_DIR = ROOT / "05_experiment_runs" / "phase3_real_road_hybrid_strategy_gate_v1"
DEFAULT_OUTPUT_DIR = ROOT / "05_experiment_runs" / "phase3_real_road_hybrid_stage2_input_v1"
DEFAULT_ANCHOR_LINK_ID = "60333313"
DEFAULT_ANCHOR_NAME = "Molkenmarkt"
BEHAVIOR_VARIANTS = {
    "B1": "route choice only",
    "B2": "route choice plus departure-time choice",
    "B3": "route choice plus departure-time plus mode choice",
}
REGION_ORDER = (
    "route_slice_all",
    "outside_route_slice",
    "micro_region_all_edges",
    "upstream_approach",
    "bottleneck_core",
    "downstream_context",
)
REINJECTION_REGIONS = {"upstream_approach", "bottleneck_core"}


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Prepare Stage-2 MATSim/SUMO input tables from the SUMO-only mixed-fleet hybrid strategy gate. "
            "The package estimates CO2/km intensity benefits and MATSim-facing micro-region cost/capacity signals."
        )
    )
    parser.add_argument("--gate-dir", type=Path, default=DEFAULT_GATE_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--strategies", default="auto_clean")
    parser.add_argument("--anchor-link-id", default=DEFAULT_ANCHOR_LINK_ID)
    parser.add_argument("--anchor-name", default=DEFAULT_ANCHOR_NAME)
    parser.add_argument("--begin", type=float, default=54_000.0)
    parser.add_argument("--end", type=float, default=61_200.0)
    parser.add_argument("--time-bin-seconds", type=int, default=60)
    parser.add_argument("--emissions-period", type=float, default=1.0)
    parser.add_argument("--min-capacity-multiplier", type=float, default=0.20)
    parser.add_argument("--max-capacity-multiplier", type=float, default=1.50)
    parser.add_argument("--max-speedup-factor", type=float, default=1.25)
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    edge_roles = load_edge_roles(args.gate_dir / "summary" / "hybrid_strategy_cluster_definition.csv")
    if not edge_roles:
        raise SystemExit("No edge roles found for the hybrid gate.")

    delta_rows = read_csv(args.gate_dir / "hybrid_strategy_gate_delta_vs_human.csv")
    condition_rows = read_csv(args.gate_dir / "hybrid_strategy_gate_conditions.csv")
    selected = select_strategies(args.strategies, delta_rows)
    required_conditions = ["human_baseline", *selected]

    strategy_rows = build_strategy_rows(selected, delta_rows, condition_rows)
    edge_rows = build_edge_timebin_rows(args.gate_dir, required_conditions, edge_roles, args.begin, args.end)
    region_rows = aggregate_region_rows(edge_rows)
    emission_rows = build_emission_intensity_rows(
        gate_dir=args.gate_dir,
        conditions=required_conditions,
        edge_roles=edge_roles,
        time_bin_seconds=args.time_bin_seconds,
        emissions_period=args.emissions_period,
        begin=args.begin,
        end=args.end,
    )
    intensity_rows = build_intensity_delta_rows(selected, emission_rows)
    boundary_rows = build_outside_boundary_rows(selected, intensity_rows, strategy_rows)
    feedback_rows = build_feedback_rows(
        selected=selected,
        region_rows=region_rows,
        emission_rows=emission_rows,
        anchor_link_id=args.anchor_link_id,
        anchor_name=args.anchor_name,
        min_capacity_multiplier=args.min_capacity_multiplier,
        max_capacity_multiplier=args.max_capacity_multiplier,
        max_speedup_factor=args.max_speedup_factor,
    )
    correction_rows = build_correction_rows(feedback_rows)
    manifest_rows = build_run_manifest(selected, strategy_rows, args.anchor_link_id)

    write_csv(args.output_dir / "hybrid_stage2_strategy_selection.csv", strategy_rows)
    write_csv(args.output_dir / "hybrid_stage2_edge_timebin_metrics.csv", edge_rows)
    write_csv(args.output_dir / "hybrid_stage2_region_timebin_metrics.csv", region_rows)
    write_csv(args.output_dir / "hybrid_stage2_emission_intensity_timebin.csv", emission_rows)
    write_csv(args.output_dir / "hybrid_stage2_intensity_delta_vs_human.csv", intensity_rows)
    write_csv(args.output_dir / "hybrid_stage2_outside_intensity_boundary_inputs.csv", boundary_rows)
    write_csv(args.output_dir / "hybrid_stage2_interface_timebin_feedback.csv", feedback_rows)
    write_csv(args.output_dir / "hybrid_stage2_network_correction_candidates.csv", correction_rows)
    write_csv(args.output_dir / "hybrid_stage2_run_manifest.csv", manifest_rows)
    write_report(
        path=args.output_dir / "HYBRID_STAGE2_INPUT_PACKAGE_REPORT.md",
        args=args,
        strategy_rows=strategy_rows,
        boundary_rows=boundary_rows,
        feedback_rows=feedback_rows,
        manifest_rows=manifest_rows,
    )

    print(f"wrote={args.output_dir / 'HYBRID_STAGE2_INPUT_PACKAGE_REPORT.md'}")
    for row in boundary_rows:
        print(
            f"{row['strategy_key']} p={float(row['penetration_rate']):.2f} "
            f"r_micro={float(row['fleet_r_micro_observed_pct']):+.3f}% "
            f"r_outside={float(row['fleet_r_outside_observed_pct']):+.3f}% "
            f"stage2={row['stage2_role']}"
        )


def select_strategies(value: str, delta_rows: list[dict[str, str]]) -> list[str]:
    if value != "auto_clean":
        selected = [item.strip() for item in value.split(",") if item.strip()]
        if not selected:
            raise SystemExit("--strategies must contain at least one condition key.")
        return selected
    selected = [
        row["strategy_key"]
        for row in delta_rows
        if row.get("hybrid_gate_relative") == "clean_fixed_route_candidate"
        and row.get("summary_status") == "completed"
    ]
    if not selected:
        raise SystemExit("No clean fixed-route candidate found in hybrid gate delta table.")
    return selected


def build_strategy_rows(
    selected: list[str],
    delta_rows: list[dict[str, str]],
    condition_rows: list[dict[str, str]],
) -> list[dict[str, Any]]:
    delta_by_key = {row["strategy_key"]: row for row in delta_rows}
    condition_by_key = {row["condition_key"]: row for row in condition_rows}
    rows: list[dict[str, Any]] = []
    for strategy in selected:
        delta = delta_by_key[strategy]
        condition = condition_by_key.get(strategy, {})
        stage2_role = stage2_role_for(strategy, condition)
        rows.append(
            {
                "strategy_key": strategy,
                "strategy_spec_key": condition.get("strategy_key", delta.get("strategy_spec_key", "")),
                "strategy_family": condition.get("strategy_family", delta.get("strategy_family", "")),
                "stage2_role": stage2_role,
                "outside_profile": condition.get("outside_profile", delta.get("outside_profile", "")),
                "local_controller": condition.get("local_controller", delta.get("local_controller", "")),
                "penetration_rate": condition.get("penetration_rate", delta.get("penetration_rate", "")),
                "equipped_vehicle_count": condition.get("equipped_vehicle_count", delta.get("equipped_vehicle_count", "")),
                "total_vehicle_count": condition.get("total_vehicle_count", delta.get("total_vehicle_count", "")),
                "route_slice_delta_CO2_pct_vs_human": delta["route_slice_delta_CO2_pct_vs_human"],
                "micro_region_delta_CO2_pct_vs_human": delta["micro_region_delta_CO2_pct_vs_human"],
                "outside_route_slice_delta_CO2_pct_vs_human": delta["outside_route_slice_delta_CO2_pct_vs_human"],
                "delta_cluster_peak_outflow_veh_h_vs_human": delta["delta_cluster_peak_outflow_veh_h_vs_human"],
                "delta_mean_time_loss_s_vs_human": delta["delta_mean_time_loss_s_vs_human"],
                "delta_mean_waiting_time_s_vs_human": delta["delta_mean_waiting_time_s_vs_human"],
                "delta_fcd_high_vsp_share_ge_9_vs_human": delta["delta_fcd_high_vsp_share_ge_9_vs_human"],
                "hybrid_gate_relative": delta["hybrid_gate_relative"],
                "stage2_eligibility": "stage2_candidate_from_clean_fixed_route_sumo_gate",
            }
        )
    return rows


def stage2_role_for(strategy: str, condition: dict[str, str]) -> str:
    if strategy == "trip_wide_mild_eco_weaker_p025":
        return "primary_low_penetration_stage2_input"
    if strategy == "trip_wide_mild_eco_weaker_p100":
        return "primary_full_penetration_stage2_input"
    if strategy == "trip_wide_mild_eco_balanced_p100":
        return "robustness_full_penetration_stage2_input"
    family = condition.get("strategy_family", "")
    if family == "trip_wide_mild_eco":
        return "strict_pass_mild_eco_stage2_input"
    return "strict_pass_stage2_input"


def build_edge_timebin_rows(
    gate_dir: Path,
    strategies: list[str],
    edge_roles: dict[str, str],
    begin: float,
    end: float,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for strategy in strategies:
        path = gate_dir / "outputs" / strategy / "edge_60s.xml"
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


def build_emission_intensity_rows(
    gate_dir: Path,
    conditions: list[str],
    edge_roles: dict[str, str],
    time_bin_seconds: int,
    emissions_period: float,
    begin: float,
    end: float,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for strategy in conditions:
        emissions_path = gate_dir / "outputs" / strategy / "emissions.xml"
        if not emissions_path.exists():
            raise SystemExit(f"Missing emissions output for {strategy}: {emissions_path}")
        parsed = parse_emission_intensity(
            emissions_path=emissions_path,
            edge_roles=edge_roles,
            time_bin_seconds=time_bin_seconds,
            emissions_period=emissions_period,
            begin=begin,
            end=end,
        )
        for scope in REGION_ORDER:
            total = finalize_emission_stats(parsed["regions"][scope])
            total.update({"strategy_key": strategy, "scope": scope, "time_bin_begin_s": "", "time_bin_end_s": ""})
            rows.append(total)
        for (scope, bin_start), stats in sorted(parsed["timebins"].items()):
            row = finalize_emission_stats(stats)
            row.update(
                {
                    "strategy_key": strategy,
                    "scope": scope,
                    "time_bin_begin_s": fmt(float(bin_start)),
                    "time_bin_end_s": fmt(float(bin_start + time_bin_seconds)),
                }
            )
            rows.append(row)
    return order_rows(rows, ["strategy_key", "scope", "time_bin_begin_s", "time_bin_end_s"])


def parse_emission_intensity(
    emissions_path: Path,
    edge_roles: dict[str, str],
    time_bin_seconds: int,
    emissions_period: float,
    begin: float,
    end: float,
) -> dict[str, Any]:
    regions = {scope: new_emission_stats() for scope in REGION_ORDER}
    timebins: dict[tuple[str, int], dict[str, Any]] = {}
    current_time = 0.0
    for event, elem in ET.iterparse(emissions_path, events=("start", "end")):
        if event == "start" and elem.tag == "timestep":
            current_time = fnum(elem.attrib.get("time"))
            continue
        if event != "end" or elem.tag != "vehicle":
            continue
        if current_time < begin or current_time >= end:
            elem.clear()
            continue
        edge_id = edge_from_lane(elem.attrib.get("lane", ""))
        scopes = ["route_slice_all"]
        if edge_id in edge_roles:
            scopes.append("micro_region_all_edges")
            role = edge_roles[edge_id]
            if role == "upstream":
                scopes.append("upstream_approach")
            elif role == "cluster":
                scopes.append("bottleneck_core")
            elif role == "downstream":
                scopes.append("downstream_context")
        else:
            scopes.append("outside_route_slice")
        attrs = elem.attrib
        bin_start = int(current_time // time_bin_seconds) * time_bin_seconds
        for scope in scopes:
            update_emission_stats(regions[scope], attrs, emissions_period)
            key = (scope, bin_start)
            if key not in timebins:
                timebins[key] = new_emission_stats()
            update_emission_stats(timebins[key], attrs, emissions_period)
        elem.clear()
    return {"regions": regions, "timebins": timebins}


def new_emission_stats() -> dict[str, Any]:
    return {
        "sample_count": 0,
        "vehicle_ids": set(),
        "CO2_mg": 0.0,
        "distance_m": 0.0,
        "speed_sum_mps": 0.0,
        "waiting_sum_s": 0.0,
        "idle_sample_count": 0,
    }


def update_emission_stats(stats: dict[str, Any], attrs: dict[str, str], emissions_period: float) -> None:
    stats["sample_count"] += 1
    vehicle_id = attrs.get("id")
    if vehicle_id:
        stats["vehicle_ids"].add(vehicle_id)
    speed = fnum(attrs.get("speed"))
    stats["speed_sum_mps"] += speed
    stats["distance_m"] += speed * emissions_period
    stats["waiting_sum_s"] += fnum(attrs.get("waiting"))
    if speed <= 0.1:
        stats["idle_sample_count"] += 1
    stats["CO2_mg"] += fnum(attrs.get("CO2"))


def finalize_emission_stats(stats: dict[str, Any]) -> dict[str, Any]:
    sample_count = int(stats["sample_count"])
    vehicle_count = len(stats["vehicle_ids"])
    co2_g = stats["CO2_mg"] / 1000.0
    distance_km = stats["distance_m"] / 1000.0
    return {
        "sample_count": str(sample_count),
        "vehicle_count": str(vehicle_count),
        "CO2_g": fmt(co2_g),
        "distance_km": fmt(distance_km),
        "CO2_g_per_km": fmt(co2_g / distance_km if distance_km else 0.0),
        "CO2_g_per_vehicle": fmt(co2_g / vehicle_count if vehicle_count else 0.0),
        "mean_speed_mps": fmt(stats["speed_sum_mps"] / sample_count if sample_count else 0.0),
        "mean_waiting_attr_s": fmt(stats["waiting_sum_s"] / sample_count if sample_count else 0.0),
        "idle_sample_share": fmt(stats["idle_sample_count"] / sample_count if sample_count else 0.0),
    }


def build_intensity_delta_rows(selected: list[str], emission_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    totals = {
        (row["strategy_key"], row["scope"]): row
        for row in emission_rows
        if row["time_bin_begin_s"] == "" and row["time_bin_end_s"] == ""
    }
    rows: list[dict[str, Any]] = []
    for strategy in selected:
        for scope in REGION_ORDER:
            human = totals.get(("human_baseline", scope), {})
            current = totals.get((strategy, scope), {})
            h_co2_km = fnum(human.get("CO2_g_per_km"))
            s_co2_km = fnum(current.get("CO2_g_per_km"))
            h_co2 = fnum(human.get("CO2_g"))
            s_co2 = fnum(current.get("CO2_g"))
            rows.append(
                {
                    "strategy_key": strategy,
                    "scope": scope,
                    "human_CO2_g": human.get("CO2_g", ""),
                    "strategy_CO2_g": current.get("CO2_g", ""),
                    "delta_CO2_g_vs_human": fmt(s_co2 - h_co2),
                    "delta_CO2_pct_vs_human": pct(s_co2 - h_co2, h_co2),
                    "human_distance_km": human.get("distance_km", ""),
                    "strategy_distance_km": current.get("distance_km", ""),
                    "delta_distance_km_vs_human": fmt(fnum(current.get("distance_km")) - fnum(human.get("distance_km"))),
                    "human_CO2_g_per_km": human.get("CO2_g_per_km", ""),
                    "strategy_CO2_g_per_km": current.get("CO2_g_per_km", ""),
                    "fleet_intensity_reduction_pct": fmt((1.0 - s_co2_km / h_co2_km) * 100.0 if h_co2_km else 0.0),
                    "human_vehicle_count": human.get("vehicle_count", ""),
                    "strategy_vehicle_count": current.get("vehicle_count", ""),
                    "human_CO2_g_per_vehicle": human.get("CO2_g_per_vehicle", ""),
                    "strategy_CO2_g_per_vehicle": current.get("CO2_g_per_vehicle", ""),
                    "delta_CO2_g_per_vehicle_vs_human": fmt(
                        fnum(current.get("CO2_g_per_vehicle")) - fnum(human.get("CO2_g_per_vehicle"))
                    ),
                }
            )
    return rows


def build_outside_boundary_rows(
    selected: list[str],
    intensity_rows: list[dict[str, Any]],
    strategy_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    by_key = {(row["strategy_key"], row["scope"]): row for row in intensity_rows}
    strategy_meta = {row["strategy_key"]: row for row in strategy_rows}
    rows: list[dict[str, Any]] = []
    for strategy in selected:
        meta = strategy_meta[strategy]
        p = fnum(meta["penetration_rate"])
        route = by_key[(strategy, "route_slice_all")]
        micro = by_key[(strategy, "micro_region_all_edges")]
        outside = by_key[(strategy, "outside_route_slice")]
        r_route = fnum(route["fleet_intensity_reduction_pct"])
        r_micro = fnum(micro["fleet_intensity_reduction_pct"])
        r_outside = fnum(outside["fleet_intensity_reduction_pct"])
        rows.append(
            {
                "strategy_key": strategy,
                "strategy_spec_key": meta["strategy_spec_key"],
                "stage2_role": meta["stage2_role"],
                "penetration_rate": meta["penetration_rate"],
                "equipped_vehicle_count": meta["equipped_vehicle_count"],
                "total_vehicle_count": meta["total_vehicle_count"],
                "fleet_r_route_observed_pct": fmt(r_route),
                "fleet_r_micro_observed_pct": fmt(r_micro),
                "fleet_r_outside_observed_pct": fmt(r_outside),
                "linear_equipped_r_route_approx_pct": fmt(r_route / p if p else 0.0),
                "linear_equipped_r_micro_approx_pct": fmt(r_micro / p if p else 0.0),
                "linear_equipped_r_outside_approx_pct": fmt(r_outside / p if p else 0.0),
                "route_human_CO2_g_per_km": route["human_CO2_g_per_km"],
                "route_strategy_CO2_g_per_km": route["strategy_CO2_g_per_km"],
                "micro_human_CO2_g_per_km": micro["human_CO2_g_per_km"],
                "micro_strategy_CO2_g_per_km": micro["strategy_CO2_g_per_km"],
                "outside_human_CO2_g_per_km": outside["human_CO2_g_per_km"],
                "outside_strategy_CO2_g_per_km": outside["strategy_CO2_g_per_km"],
                "stage2b_use_note": (
                    "Use fleet_r_outside_observed_pct as the direct mixed-fleet evidence. "
                    "The linear_equipped approximation is a boundary diagnostic only; it assumes dilution by p and ignores interaction effects."
                ),
            }
        )
    return rows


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
        if row["time_bin_begin_s"] != ""
    }
    rows: list[dict[str, Any]] = []
    for strategy in selected:
        for key, human in regions.items():
            human_strategy, begin, end, region = key
            if human_strategy != "human_baseline":
                continue
            current = regions.get((strategy, begin, end, region))
            if not current:
                continue
            human_emissions = emissions_by_key.get(("human_baseline", begin, end, region), {})
            current_emissions = emissions_by_key.get((strategy, begin, end, region), {})
            h_tt = fnum(human["weighted_traveltime_s"])
            s_tt = fnum(current["weighted_traveltime_s"])
            h_out = fnum(human["edge_sum_outflow_veh_h"])
            s_out = fnum(current["edge_sum_outflow_veh_h"])
            h_co2 = fnum(human_emissions.get("CO2_g"))
            s_co2 = fnum(current_emissions.get("CO2_g"))
            travel_time_ratio = s_tt / h_tt if h_tt else 1.0
            speed_factor = clamp(
                1.0 / travel_time_ratio if travel_time_ratio else 1.0,
                1.0 / max_speedup_factor,
                max_speedup_factor,
            )
            capacity_multiplier = clamp(s_out / h_out if h_out else 1.0, min_capacity_multiplier, max_capacity_multiplier)
            rows.append(
                {
                    "feedback_id": "hybrid_stage2_input_v1",
                    "strategy_key": strategy,
                    "matsim_anchor_link_id": anchor_link_id,
                    "anchor_name": anchor_name,
                    "sumo_region_id": region,
                    "time_bin_begin_s": begin,
                    "time_bin_end_s": end,
                    "candidate_for_stage2a_matsim_reinjection": str(region in REINJECTION_REGIONS).lower(),
                    "human_weighted_traveltime_s": human["weighted_traveltime_s"],
                    "strategy_weighted_traveltime_s": current["weighted_traveltime_s"],
                    "delta_weighted_traveltime_s": fmt(s_tt - h_tt),
                    "travel_time_ratio_strategy_vs_human": fmt(travel_time_ratio),
                    "suggested_speed_factor_vs_human": fmt(speed_factor),
                    "human_weighted_time_loss_s": human["weighted_time_loss_s"],
                    "strategy_weighted_time_loss_s": current["weighted_time_loss_s"],
                    "delta_weighted_time_loss_s": fmt(fnum(current["weighted_time_loss_s"]) - fnum(human["weighted_time_loss_s"])),
                    "human_queue_proxy_s": human["queue_proxy_s"],
                    "strategy_queue_proxy_s": current["queue_proxy_s"],
                    "delta_queue_proxy_s": fmt(fnum(current["queue_proxy_s"]) - fnum(human["queue_proxy_s"])),
                    "human_edge_sum_outflow_veh_h": human["edge_sum_outflow_veh_h"],
                    "strategy_edge_sum_outflow_veh_h": current["edge_sum_outflow_veh_h"],
                    "delta_edge_sum_outflow_veh_h": fmt(s_out - h_out),
                    "capacity_multiplier_strategy_vs_human": fmt(capacity_multiplier),
                    "human_CO2_g": fmt(h_co2),
                    "strategy_CO2_g": fmt(s_co2),
                    "delta_CO2_g_vs_human": fmt(s_co2 - h_co2),
                    "delta_CO2_pct_vs_human": pct(s_co2 - h_co2, h_co2),
                    "human_CO2_g_per_km": human_emissions.get("CO2_g_per_km", ""),
                    "strategy_CO2_g_per_km": current_emissions.get("CO2_g_per_km", ""),
                    "fleet_intensity_reduction_pct": fmt(
                        (1.0 - fnum(current_emissions.get("CO2_g_per_km")) / fnum(human_emissions.get("CO2_g_per_km"))) * 100.0
                        if fnum(human_emissions.get("CO2_g_per_km"))
                        else 0.0
                    ),
                    "note": "Stage 2A uses traffic/cost/capacity fields; Stage 2B uses intensity fields. CO2 is not fed directly into MATSim utility.",
                }
            )
    return rows


def build_correction_rows(feedback_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for feedback in feedback_rows:
        if feedback["candidate_for_stage2a_matsim_reinjection"] != "true":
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
                    "implementation_note": (
                        "Candidate Stage 2A time-windowed link/cost correction. "
                        "Traffic/cost fields affect MATSim behavior; CO2 fields are accounting diagnostics."
                    ),
                }
            )
    return rows


def build_run_manifest(
    selected: list[str],
    strategy_rows: list[dict[str, Any]],
    anchor_link_id: str,
) -> list[dict[str, Any]]:
    role_by_strategy = {row["strategy_key"]: row["stage2_role"] for row in strategy_rows}
    rows: list[dict[str, Any]] = []
    for strategy in selected:
        for stage, stage_description in (
            ("Stage2A", "micro-only traffic/cost/capacity propagation; no outside-intensity credit"),
            ("Stage2B", "full-hybrid accounting boundary with bounded outside-intensity benefit"),
        ):
            for variant, behavior_description in BEHAVIOR_VARIANTS.items():
                rows.append(
                    {
                        "stage": stage,
                        "stage_description": stage_description,
                        "target_behavior_variant": variant,
                        "behavior_description": behavior_description,
                        "strategy_key": strategy,
                        "stage2_role": role_by_strategy.get(strategy, ""),
                        "matsim_anchor_link_id": anchor_link_id,
                        "status": "input_package_prepared_not_run",
                        "next_runtime_step": (
                            "Stage2A: feed correction candidates to Open Berlin time-windowed B1/B2/B3 runner. "
                            "Stage2B: apply outside-intensity boundary accounting after or alongside Stage2A city response."
                        ),
                    }
                )
    return rows


def write_report(
    path: Path,
    args: argparse.Namespace,
    strategy_rows: list[dict[str, Any]],
    boundary_rows: list[dict[str, Any]],
    feedback_rows: list[dict[str, Any]],
    manifest_rows: list[dict[str, Any]],
) -> None:
    full_window = summarize_full_window(feedback_rows)
    lines = [
        "# Hybrid Stage-2 Input Package v1",
        "",
        "Status: input package prepared; MATSim Stage 2A/2B runs are not yet executed.",
        "",
        "## Purpose",
        "",
        (
            "This package converts the SUMO-only mixed-fleet hybrid strategy gate into two Stage-2 inputs: "
            "micro-region traffic/cost/capacity corrections for MATSim behavioral propagation, and "
            "CO2/km outside-intensity evidence for full-hybrid emissions accounting."
        ),
        "",
        "## Selected Strategies",
        "",
        "| strategy | role | p | equipped / total | route CO2 | micro CO2 | outside CO2 | gate |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in strategy_rows:
        lines.append(
            f"| `{row['strategy_key']}` | {row['stage2_role']} | {float(row['penetration_rate']):.2f} | "
            f"{row['equipped_vehicle_count']} / {row['total_vehicle_count']} | "
            f"{float(row['route_slice_delta_CO2_pct_vs_human']):+.3f}% | "
            f"{float(row['micro_region_delta_CO2_pct_vs_human']):+.3f}% | "
            f"{float(row['outside_route_slice_delta_CO2_pct_vs_human']):+.3f}% | "
            f"`{row['hybrid_gate_relative']}` |"
        )

    lines.extend(
        [
            "",
            "## CO2/km Boundary Inputs",
            "",
            "| strategy | p | fleet r route | fleet r micro | fleet r outside | approx equipped r outside | outside g/km human -> strategy |",
            "|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    for row in boundary_rows:
        lines.append(
            f"| `{row['strategy_key']}` | {float(row['penetration_rate']):.2f} | "
            f"{float(row['fleet_r_route_observed_pct']):+.3f}% | "
            f"{float(row['fleet_r_micro_observed_pct']):+.3f}% | "
            f"{float(row['fleet_r_outside_observed_pct']):+.3f}% | "
            f"{float(row['linear_equipped_r_outside_approx_pct']):+.3f}% | "
            f"{float(row['outside_human_CO2_g_per_km']):.3f} -> {float(row['outside_strategy_CO2_g_per_km']):.3f} |"
        )

    lines.extend(
        [
            "",
            "Interpretation:",
            "",
            "- `fleet r` is the directly observed mixed-fleet intensity change from SUMO emission-output and distance estimated as speed times emissions period.",
            "- `approx equipped r` divides the fleet result by penetration. It is a boundary diagnostic only because interactions and route-slice traffic changes are not perfectly linear in penetration.",
            "- Stage 2B should use these values as bounded evidence, alongside literature ranges and break-even inversion. It should not apply a free citywide discount.",
            "",
            "## Full-Window Stage-2A Interface Summary",
            "",
            "| strategy | region | d travel time s | d time loss s | d queue proxy s | capacity multiplier | d CO2 % | reinject? |",
            "|---|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    for key in sorted(full_window):
        row = full_window[key]
        lines.append(
            f"| `{row['strategy_key']}` | {row['sumo_region_id']} | "
            f"{float(row['delta_weighted_traveltime_s']):+.3f} | "
            f"{float(row['delta_weighted_time_loss_s']):+.3f} | "
            f"{float(row['delta_queue_proxy_s']):+.3f} | "
            f"{float(row['capacity_multiplier_strategy_vs_human']):.3f} | "
            f"{float(row['delta_CO2_pct_vs_human']):+.3f}% | "
            f"{row['candidate_for_stage2a_matsim_reinjection']} |"
        )

    lines.extend(
        [
            "",
            "## Next Runtime Step",
            "",
            "1. Run Stage 2A first, using `hybrid_stage2_network_correction_candidates.csv` with the existing Open Berlin time-windowed B1/B2/B3 wrapper path.",
            "2. Start with `trip_wide_mild_eco_weaker_p025` and B3 20 iterations, then add `p100` and `balanced_p100` robustness.",
            "3. Run Stage 2B accounting after Stage 2A so the outside-intensity benefit is evaluated against the observed city behavioral response.",
            "",
            "## Outputs",
            "",
            "- `hybrid_stage2_strategy_selection.csv`",
            "- `hybrid_stage2_edge_timebin_metrics.csv`",
            "- `hybrid_stage2_region_timebin_metrics.csv`",
            "- `hybrid_stage2_emission_intensity_timebin.csv`",
            "- `hybrid_stage2_intensity_delta_vs_human.csv`",
            "- `hybrid_stage2_outside_intensity_boundary_inputs.csv`",
            "- `hybrid_stage2_interface_timebin_feedback.csv`",
            "- `hybrid_stage2_network_correction_candidates.csv`",
            "- `hybrid_stage2_run_manifest.csv`",
            "",
            f"Run manifest rows prepared: `{len(manifest_rows)}`.",
            f"Gate source: `{relative_root(args.gate_dir)}`.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def summarize_full_window(feedback_rows: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in feedback_rows:
        grouped[(row["strategy_key"], row["sumo_region_id"])].append(row)
    summary: dict[tuple[str, str], dict[str, Any]] = {}
    for key, rows in grouped.items():
        weights = [max(1.0, abs(fnum(row["delta_weighted_time_loss_s"]))) for row in rows]
        h_co2 = sum(fnum(row["human_CO2_g"]) for row in rows)
        s_co2 = sum(fnum(row["strategy_CO2_g"]) for row in rows)
        summary[key] = {
            "strategy_key": key[0],
            "sumo_region_id": key[1],
            "delta_weighted_traveltime_s": weighted_values(rows, weights, "delta_weighted_traveltime_s"),
            "delta_weighted_time_loss_s": weighted_values(rows, weights, "delta_weighted_time_loss_s"),
            "delta_queue_proxy_s": sum(fnum(row["delta_queue_proxy_s"]) for row in rows),
            "capacity_multiplier_strategy_vs_human": weighted_values(rows, weights, "capacity_multiplier_strategy_vs_human"),
            "delta_CO2_pct_vs_human": (s_co2 - h_co2) / h_co2 * 100.0 if h_co2 else 0.0,
            "candidate_for_stage2a_matsim_reinjection": str(any(row["candidate_for_stage2a_matsim_reinjection"] == "true" for row in rows)).lower(),
        }
    return summary


def weighted_values(rows: list[dict[str, Any]], weights: list[float], field: str) -> float:
    total = sum(weights)
    if total <= 0.0:
        return 0.0
    return sum(weight * fnum(row[field]) for row, weight in zip(rows, weights)) / total


def weighted(rows: list[dict[str, Any]], sampled_total: float, field: str) -> float:
    if sampled_total <= 0.0:
        return 0.0
    return sum(fnum(row["sampled_seconds"]) * fnum(row[field]) for row in rows) / sampled_total


def load_edge_roles(path: Path) -> dict[str, str]:
    rows = read_csv(path)
    roles: dict[str, str] = {}
    for row in rows:
        edge = row.get("edge_id") or row.get("sumo_edge_id")
        role = row.get("control_role") or row.get("trace_role") or row.get("canonical_interface_role")
        if edge and role:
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


def edge_from_lane(lane_id: str) -> str:
    if "_" not in lane_id:
        return lane_id
    edge_id, lane_index = lane_id.rsplit("_", 1)
    if lane_index.isdigit():
        return edge_id
    return lane_id


def order_rows(rows: list[dict[str, Any]], first_fields: list[str]) -> list[dict[str, Any]]:
    ordered: list[dict[str, Any]] = []
    for row in rows:
        new_row = {field: row.get(field, "") for field in first_fields}
        for key, value in row.items():
            if key not in new_row:
                new_row[key] = value
        ordered.append(new_row)
    return ordered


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
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def fmt(value: float) -> str:
    return f"{value:.6f}"


def pct(delta: float, baseline: float) -> str:
    if baseline == 0.0:
        return "0.000000"
    return fmt(100.0 * delta / baseline)


def fnum(value: Any) -> float:
    try:
        if value is None or value == "":
            return 0.0
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def relative_root(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


if __name__ == "__main__":
    main()
