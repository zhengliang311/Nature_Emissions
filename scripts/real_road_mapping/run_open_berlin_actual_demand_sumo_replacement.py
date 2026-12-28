from __future__ import annotations

import argparse
import csv
import math
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any


REPO = Path(__file__).resolve().parents[2]
T30A_ROOT = REPO / "05_experiment_runs" / "phase3_real_road_b123_time_windowed_feedback_v1"
EPISODES_CSV = T30A_ROOT / "open_berlin_corridor_actual_demand_episodes_v1.csv"
SOURCE_DIR = REPO / "05_experiment_runs" / "phase3_real_road_multi_bottleneck_smoke_v1" / "60333313_molkenmarkt"
ROUTE_TEMPLATE_CSV = SOURCE_DIR / "selected_cluster_route_slice.csv"
CLUSTER_DEFINITION = SOURCE_DIR / "cluster_definition.csv"
NET_FILE = REPO / "04_simulation_assets" / "sumo" / "berlin_mitte_best" / "berlin.net.xml"
RUNNER = REPO / "scripts" / "real_road_mapping" / "run_real_road_sumo_smoke.py"
DEFAULT_OUTPUT = REPO / "05_experiment_runs" / "phase3_real_road_actual_demand_sumo_replacement_v2"
EMISSION_CLASS = "HBEFA3/PC_G_EU4"

POLLUTANT_FIELDS = ("CO2", "CO", "HC", "NOx", "PMx")
RUNNER_VARIANT = "human_baseline"
CORE_EDGE = "60333313"
EXTRA_DOWNSTREAM_EDGE = "289966097"
WINDOW_BEGIN_S = 54_240.0
WINDOW_END_S = 58_020.0


@dataclass(frozen=True)
class VehicleParams:
    accel: float
    decel: float
    sigma: float
    tau: float
    min_gap: float = 2.0


@dataclass(frozen=True)
class Condition:
    condition_key: str
    demand_run_key: str
    demand_label: str
    strategy_key: str
    vehicle_params_key: str
    vehicle_params: VehicleParams
    comparison_role: str


@dataclass(frozen=True)
class Episode:
    run_key: str
    run_label: str
    strategy_key: str
    person_id: str
    vehicle_id: str
    episode_index: int
    enter_time_s: float
    leave_time_s: float
    coverage_class: str
    crosses_core: bool
    first_matsim_link_id: str
    last_matsim_link_id: str
    first_sumo_edge_id: str
    last_sumo_edge_id: str
    matsim_link_sequence: str
    sumo_edge_sequence: str


HUMAN = VehicleParams(accel=1.50, decel=4.50, sigma=0.50, tau=1.00)
WEAKER_PROTECTED = VehicleParams(accel=1.50, decel=4.25, sigma=0.35, tau=1.00)
WEAK_SIGMA_ONLY = VehicleParams(accel=1.50, decel=4.50, sigma=0.35, tau=1.00)
BALANCED_PROTECTED = VehicleParams(accel=1.45, decel=4.25, sigma=0.30, tau=1.00)

STRATEGY_PARAMS = {
    "human": HUMAN,
    "protected_static_weaker": WEAKER_PROTECTED,
    "protected_static_balanced": BALANCED_PROTECTED,
    "protected_static_weak_sigma_only": WEAK_SIGMA_ONLY,
    "trip_wide_mild_eco_weaker_p025": WEAKER_PROTECTED,
    "trip_wide_mild_eco_weaker_p100": WEAKER_PROTECTED,
    "trip_wide_mild_eco_balanced_p100": BALANCED_PROTECTED,
}

STRATEGY_ALIASES = {
    "protected_static_weaker": "weaker",
    "protected_static_balanced": "balanced",
    "protected_static_weak_sigma_only": "weak_sigma",
    "trip_wide_mild_eco_weaker_p025": "weaker_p025",
    "trip_wide_mild_eco_weaker_p100": "weaker_p100",
    "trip_wide_mild_eco_balanced_p100": "balanced_p100",
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Regenerate SUMO route fragments from actual MATSim corridor exposure and rerun direct CO2."
    )
    parser.add_argument("--episodes-csv", type=Path, default=EPISODES_CSV)
    parser.add_argument("--route-template-csv", type=Path, default=ROUTE_TEMPLATE_CSV)
    parser.add_argument("--cluster-definition", type=Path, default=CLUSTER_DEFINITION)
    parser.add_argument("--net-file", type=Path, default=NET_FILE)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--begin", type=float, default=WINDOW_BEGIN_S - 120.0)
    parser.add_argument("--end", type=float, default=WINDOW_END_S + 900.0)
    parser.add_argument("--fcd-period", type=float, default=1.0)
    parser.add_argument("--emissions-period", type=float, default=1.0)
    parser.add_argument("--summarize-only", action="store_true")
    args = parser.parse_args()

    output_dir = resolve(args.output_dir)
    for child in ("routes", "sumo_runs", "runner_logs"):
        (output_dir / child).mkdir(parents=True, exist_ok=True)

    episodes = read_episodes(resolve(args.episodes_csv))
    template_routes = read_template_routes(resolve(args.route_template_csv))
    edge_roles = read_edge_roles(resolve(args.cluster_definition))
    edge_roles[EXTRA_DOWNSTREAM_EDGE] = "downstream"

    conditions = build_conditions(episodes)
    write_csv(output_dir / "actual_demand_sumo_replacement_conditions_v1.csv", [condition_to_row(c) for c in conditions])

    route_mapping_rows: list[dict[str, Any]] = []
    route_files: dict[str, Path] = {}
    for condition in conditions:
        demand_episodes = [episode for episode in episodes if episode.run_key == condition.demand_run_key]
        route_file = output_dir / "routes" / f"{condition.condition_key}.rou.xml"
        mapping_rows = write_condition_route(
            route_file=route_file,
            condition=condition,
            episodes=demand_episodes,
            template_routes=template_routes,
        )
        route_files[condition.condition_key] = route_file
        route_mapping_rows.extend(mapping_rows)
    write_csv(output_dir / "actual_demand_sumo_route_fragment_mapping_v1.csv", route_mapping_rows)

    status_rows: list[dict[str, Any]] = []
    if not args.summarize_only:
        for condition in conditions:
            status_rows.append(run_condition(condition, route_files[condition.condition_key], args))
        write_csv(output_dir / "actual_demand_sumo_replacement_run_status_v1.csv", status_rows)
    else:
        status_path = output_dir / "actual_demand_sumo_replacement_run_status_v1.csv"
        status_rows = read_csv(status_path) if status_path.exists() else []

    summary_rows = []
    edge_rows = []
    for condition in conditions:
        run_dir = output_dir / "sumo_runs" / condition.condition_key
        emissions_path = run_dir / "outputs" / RUNNER_VARIANT / "emissions.xml"
        condition_mapping = [row for row in route_mapping_rows if row["condition_key"] == condition.condition_key]
        if not emissions_path.exists():
            summary_rows.append(
                {
                    "condition_key": condition.condition_key,
                    "demand_run_key": condition.demand_run_key,
                    "strategy_key": condition.strategy_key,
                    "vehicle_params_key": condition.vehicle_params_key,
                    "scope": "missing_emissions",
                    "status": "missing_emissions",
                }
            )
            continue
        condition_summary, condition_edges = summarize_condition_emissions(
            condition=condition,
            emissions_path=emissions_path,
            edge_roles=edge_roles,
            route_mapping_rows=condition_mapping,
        )
        summary_rows.extend(condition_summary)
        edge_rows.extend(condition_edges)
    write_csv(output_dir / "actual_demand_sumo_replacement_summary_v1.csv", summary_rows)
    write_csv(output_dir / "actual_demand_sumo_replacement_edge_summary_v1.csv", edge_rows)

    delta_rows = build_delta_rows(summary_rows)
    write_csv(output_dir / "actual_demand_sumo_replacement_delta_v1.csv", delta_rows)
    write_report(
        output_dir / "ACTUAL_DEMAND_SUMO_REPLACEMENT_V1_REPORT.md",
        status_rows=status_rows,
        route_mapping_rows=route_mapping_rows,
        summary_rows=summary_rows,
        delta_rows=delta_rows,
    )

    print(f"wrote={output_dir / 'ACTUAL_DEMAND_SUMO_REPLACEMENT_V1_REPORT.md'}")
    for row in delta_rows:
        if row["scope"] in {"full_corridor_micro_region", "core_crossing_micro_region"}:
            print(
                f"{row['strategy_key']} {row['scope']} "
                f"total={fnum(row['total_delta_CO2_pct_vs_baseline_human']):+.3f}% "
                f"exposure={fnum(row['exposure_counterfactual_delta_CO2_pct_vs_baseline_human']):+.3f}% "
                f"intensity={fnum(row['strategy_intensity_delta_CO2_pct_vs_corrected_human']):+.3f}%"
            )


def build_conditions(episodes: list[Episode]) -> list[Condition]:
    run_keys = sorted({episode.run_key for episode in episodes})
    if "baseline_B3_20it" not in run_keys:
        raise SystemExit("Missing baseline_B3_20it episodes.")
    conditions = [
        Condition(
            condition_key="baseline_human",
            demand_run_key="baseline_B3_20it",
            demand_label="baseline_actual_exposure",
            strategy_key="human_baseline",
            vehicle_params_key="human",
            vehicle_params=HUMAN,
            comparison_role="baseline_human",
        )
    ]
    for run_key in run_keys:
        if run_key == "baseline_B3_20it":
            continue
        strategy = run_key.replace("_B3_20it", "")
        if strategy not in STRATEGY_PARAMS:
            raise SystemExit(f"Missing vehicle parameters for strategy: {strategy}")
        alias = STRATEGY_ALIASES.get(strategy, strategy)
        conditions.append(
            Condition(
                condition_key=f"{alias}_human_cf",
                demand_run_key=run_key,
                demand_label="corrected_actual_exposure",
                strategy_key=strategy,
                vehicle_params_key="human",
                vehicle_params=HUMAN,
                comparison_role="corrected_demand_human_counterfactual",
            )
        )
        conditions.append(
            Condition(
                condition_key=f"{alias}_strategy",
                demand_run_key=run_key,
                demand_label="corrected_actual_exposure",
                strategy_key=strategy,
                vehicle_params_key=strategy,
                vehicle_params=STRATEGY_PARAMS[strategy],
                comparison_role="corrected_demand_strategy",
            )
        )
    return conditions


def write_condition_route(
    route_file: Path,
    condition: Condition,
    episodes: list[Episode],
    template_routes: list[list[str]],
) -> list[dict[str, Any]]:
    root = ET.Element(
        "routes",
        {
            "xmlns:xsi": "http://www.w3.org/2001/XMLSchema-instance",
            "xsi:noNamespaceSchemaLocation": "http://sumo.dlr.de/xsd/routes_file.xsd",
        },
    )
    params = condition.vehicle_params
    ET.SubElement(
        root,
        "vType",
        {
            "id": "DefaultVehicle",
            "length": "5.00",
            "minGap": fmt(params.min_gap),
            "maxSpeed": "50.00",
            "accel": fmt(params.accel),
            "decel": fmt(params.decel),
            "sigma": fmt(params.sigma),
            "tau": fmt(params.tau),
            "emissionClass": EMISSION_CLASS,
        },
    )

    mapping_rows: list[dict[str, Any]] = []
    for index, episode in enumerate(sorted(episodes, key=lambda item: (item.enter_time_s, item.vehicle_id)), start=1):
        first_edge, last_edge = route_fragment_endpoints(episode)
        fragment = select_route_fragment(template_routes, first_edge, last_edge)
        generated_id = safe_vehicle_id(f"{condition.condition_key}_{index}_{episode.vehicle_id}")
        vehicle = ET.SubElement(
            root,
            "vehicle",
            {
                "id": generated_id,
                "type": "DefaultVehicle",
                "depart": fmt(episode.enter_time_s),
                "departLane": "best",
                "departSpeed": "max",
            },
        )
        ET.SubElement(vehicle, "route", {"edges": " ".join(fragment)})
        mapping_rows.append(
            {
                "condition_key": condition.condition_key,
                "demand_run_key": condition.demand_run_key,
                "strategy_key": condition.strategy_key,
                "vehicle_params_key": condition.vehicle_params_key,
                "comparison_role": condition.comparison_role,
                "generated_vehicle_id": generated_id,
                "source_person_id": episode.person_id,
                "source_vehicle_id": episode.vehicle_id,
                "source_episode_index": episode.episode_index,
                "depart_s": fmt(episode.enter_time_s),
                "source_leave_time_s": fmt(episode.leave_time_s),
                "coverage_class": episode.coverage_class,
                "crosses_bottleneck_core": str(episode.crosses_core).lower(),
                "source_matsim_link_sequence": episode.matsim_link_sequence,
                "source_sumo_edge_sequence": episode.sumo_edge_sequence,
                "fragment_first_edge": first_edge,
                "fragment_last_edge": last_edge,
                "fragment_edge_count": str(len(fragment)),
                "fragment_edges": " ".join(fragment),
                "route_mapping_status": "template_fragment_selected",
            }
        )

    indent_xml(root)
    route_file.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(route_file, encoding="utf-8", xml_declaration=True)
    return mapping_rows


def route_fragment_endpoints(episode: Episode) -> tuple[str, str]:
    first = episode.first_sumo_edge_id
    last = episode.last_sumo_edge_id
    # The MATSim corridor mask includes link 289966097; the SUMO template has
    # the same route edge just after 60333311#1, so include it for full-corridor
    # route fragments while keeping canonical/core scopes separate downstream.
    if episode.last_matsim_link_id == EXTRA_DOWNSTREAM_EDGE:
        last = EXTRA_DOWNSTREAM_EDGE
    return first, last


def select_route_fragment(template_routes: list[list[str]], first_edge: str, last_edge: str) -> list[str]:
    if first_edge == last_edge:
        return [first_edge]
    candidates: list[list[str]] = []
    for edges in template_routes:
        first_positions = [i for i, edge in enumerate(edges) if edge == first_edge]
        last_positions = [i for i, edge in enumerate(edges) if edge == last_edge]
        for start in first_positions:
            for stop in last_positions:
                if stop >= start:
                    candidates.append(edges[start : stop + 1])
    if not candidates:
        raise SystemExit(f"No SUMO route template contains ordered fragment {first_edge} -> {last_edge}")
    return min(candidates, key=lambda fragment: (len(fragment), " ".join(fragment)))


def run_condition(condition: Condition, route_file: Path, args: argparse.Namespace) -> dict[str, Any]:
    run_dir = resolve(args.output_dir) / "sumo_runs" / condition.condition_key
    command = [
        sys.executable,
        str(RUNNER),
        "--net-file",
        str(resolve(args.net_file)),
        "--mapping-dir",
        str(SOURCE_DIR),
        "--cluster-definition",
        str(resolve(args.cluster_definition)),
        "--route-file",
        str(route_file),
        "--route-slice",
        str(ROUTE_TEMPLATE_CSV),
        "--output-dir",
        str(run_dir),
        "--variants",
        RUNNER_VARIANT,
        "--begin",
        fmt(args.begin),
        "--depart-end",
        fmt(args.end),
        "--end",
        fmt(args.end),
        "--fcd-period",
        fmt(args.fcd_period),
        "--emissions-output",
        "--emissions-period",
        fmt(args.emissions_period),
    ]
    start = time.monotonic()
    completed = subprocess.run(command, cwd=REPO, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    elapsed = time.monotonic() - start
    log_path = resolve(args.output_dir) / "runner_logs" / f"{condition.condition_key}.log"
    log_path.write_text(completed.stdout, encoding="utf-8")
    return {
        "condition_key": condition.condition_key,
        "demand_run_key": condition.demand_run_key,
        "strategy_key": condition.strategy_key,
        "vehicle_params_key": condition.vehicle_params_key,
        "comparison_role": condition.comparison_role,
        "exit_code": str(completed.returncode),
        "elapsed_s": fmt(elapsed),
        "route_file": rel(route_file),
        "sumo_run_dir": rel(run_dir),
        "runner_log": rel(log_path),
    }


def summarize_condition_emissions(
    condition: Condition,
    emissions_path: Path,
    edge_roles: dict[str, str],
    route_mapping_rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    core_vehicle_ids = {
        row["generated_vehicle_id"] for row in route_mapping_rows if str(row["crosses_bottleneck_core"]).lower() == "true"
    }
    all_vehicle_ids = {row["generated_vehicle_id"] for row in route_mapping_rows}
    stats = {
        "full_corridor_route_fragment": new_stats(),
        "full_corridor_micro_region": new_stats(),
        "full_corridor_upstream": new_stats(),
        "full_corridor_bottleneck_core": new_stats(),
        "full_corridor_downstream": new_stats(),
        "core_crossing_route_fragment": new_stats(),
        "core_crossing_micro_region": new_stats(),
        "core_crossing_bottleneck_core": new_stats(),
    }
    edge_stats: dict[str, dict[str, Any]] = {edge: new_stats() for edge in edge_roles}

    current_time = 0.0
    for event, elem in ET.iterparse(emissions_path, events=("start", "end")):
        if event == "start" and elem.tag == "timestep":
            current_time = fnum(elem.attrib.get("time"))
            continue
        if event != "end" or elem.tag != "vehicle":
            continue
        vehicle_id = elem.attrib.get("id", "")
        if vehicle_id not in all_vehicle_ids:
            elem.clear()
            continue
        edge_id = edge_from_lane(elem.attrib.get("lane", ""))
        update_stats(stats["full_corridor_route_fragment"], elem.attrib, current_time)
        if edge_id in edge_roles:
            update_stats(stats["full_corridor_micro_region"], elem.attrib, current_time)
            update_stats(edge_stats[edge_id], elem.attrib, current_time)
            role = edge_roles[edge_id]
            if role == "upstream":
                update_stats(stats["full_corridor_upstream"], elem.attrib, current_time)
            elif role == "cluster":
                update_stats(stats["full_corridor_bottleneck_core"], elem.attrib, current_time)
            elif role == "downstream":
                update_stats(stats["full_corridor_downstream"], elem.attrib, current_time)
        if vehicle_id in core_vehicle_ids:
            update_stats(stats["core_crossing_route_fragment"], elem.attrib, current_time)
            if edge_id in edge_roles:
                update_stats(stats["core_crossing_micro_region"], elem.attrib, current_time)
                if edge_roles[edge_id] == "cluster":
                    update_stats(stats["core_crossing_bottleneck_core"], elem.attrib, current_time)
        elem.clear()

    summary_rows = [condition_scope_row(condition, scope, finalize_stats(scope_stats)) for scope, scope_stats in stats.items()]
    edge_rows = [
        condition_edge_row(condition, edge_id, edge_roles[edge_id], finalize_stats(edge_stats[edge_id]))
        for edge_id in sorted(edge_stats)
    ]
    return summary_rows, edge_rows


def build_delta_rows(summary_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    baseline_conditions = [row for row in summary_rows if row["comparison_role"] == "baseline_human"]
    if not baseline_conditions:
        raise SystemExit("Missing baseline human summary rows.")
    scopes = sorted({row["scope"] for row in summary_rows})
    baseline_by_scope = {row["scope"]: row for row in baseline_conditions}
    strategy_keys = sorted({row["strategy_key"] for row in summary_rows if row["comparison_role"] == "corrected_demand_strategy"})
    rows: list[dict[str, Any]] = []
    for strategy in strategy_keys:
        corrected_human_by_scope = {
            row["scope"]: row
            for row in summary_rows
            if row["strategy_key"] == strategy and row["comparison_role"] == "corrected_demand_human_counterfactual"
        }
        corrected_strategy_by_scope = {
            row["scope"]: row
            for row in summary_rows
            if row["strategy_key"] == strategy and row["comparison_role"] == "corrected_demand_strategy"
        }
        for scope in scopes:
            baseline = baseline_by_scope.get(scope)
            corrected_human = corrected_human_by_scope.get(scope)
            corrected_strategy = corrected_strategy_by_scope.get(scope)
            if not baseline or not corrected_human or not corrected_strategy:
                continue
            baseline_co2 = fnum(baseline["CO2_g"])
            corrected_human_co2 = fnum(corrected_human["CO2_g"])
            corrected_strategy_co2 = fnum(corrected_strategy["CO2_g"])
            rows.append(
                {
                    "strategy_key": strategy,
                    "scope": scope,
                    "baseline_human_condition": baseline["condition_key"],
                    "corrected_human_condition": corrected_human["condition_key"],
                    "corrected_strategy_condition": corrected_strategy["condition_key"],
                    "baseline_human_vehicle_count": baseline["vehicle_count"],
                    "corrected_human_vehicle_count": corrected_human["vehicle_count"],
                    "corrected_strategy_vehicle_count": corrected_strategy["vehicle_count"],
                    "baseline_human_CO2_g": fmt(baseline_co2),
                    "corrected_human_CO2_g": fmt(corrected_human_co2),
                    "corrected_strategy_CO2_g": fmt(corrected_strategy_co2),
                    "exposure_counterfactual_delta_CO2_g": fmt(corrected_human_co2 - baseline_co2),
                    "exposure_counterfactual_delta_CO2_pct_vs_baseline_human": fmt(
                        pct(corrected_human_co2 - baseline_co2, baseline_co2)
                    ),
                    "strategy_intensity_delta_CO2_g": fmt(corrected_strategy_co2 - corrected_human_co2),
                    "strategy_intensity_delta_CO2_pct_vs_corrected_human": fmt(
                        pct(corrected_strategy_co2 - corrected_human_co2, corrected_human_co2)
                    ),
                    "total_delta_CO2_g": fmt(corrected_strategy_co2 - baseline_co2),
                    "total_delta_CO2_pct_vs_baseline_human": fmt(
                        pct(corrected_strategy_co2 - baseline_co2, baseline_co2)
                    ),
                    "replacement_direction": classify_delta(corrected_strategy_co2 - baseline_co2, baseline_co2),
                    "decomposition": "corrected_strategy - baseline_human = exposure_counterfactual + strategy_intensity",
                }
            )
    return rows


def condition_scope_row(condition: Condition, scope: str, row: dict[str, Any]) -> dict[str, Any]:
    return {
        "condition_key": condition.condition_key,
        "demand_run_key": condition.demand_run_key,
        "demand_label": condition.demand_label,
        "strategy_key": condition.strategy_key,
        "vehicle_params_key": condition.vehicle_params_key,
        "comparison_role": condition.comparison_role,
        "scope": scope,
        **row,
    }


def condition_edge_row(condition: Condition, edge_id: str, role: str, row: dict[str, Any]) -> dict[str, Any]:
    return {
        "condition_key": condition.condition_key,
        "demand_run_key": condition.demand_run_key,
        "strategy_key": condition.strategy_key,
        "vehicle_params_key": condition.vehicle_params_key,
        "comparison_role": condition.comparison_role,
        "edge_id": edge_id,
        "edge_role": role,
        **row,
    }


def new_stats() -> dict[str, Any]:
    stats: dict[str, Any] = {
        "sample_count": 0,
        "vehicle_ids": set(),
        "speed_sum_mps": 0.0,
        "idle_sample_count": 0,
        "first_time_s": math.nan,
        "last_time_s": math.nan,
    }
    for field in POLLUTANT_FIELDS:
        stats[f"{field}_mg"] = 0.0
    return stats


def update_stats(stats: dict[str, Any], attrs: dict[str, str], current_time: float) -> None:
    stats["sample_count"] += 1
    vehicle_id = attrs.get("id")
    if vehicle_id:
        stats["vehicle_ids"].add(vehicle_id)
    speed = fnum(attrs.get("speed"))
    stats["speed_sum_mps"] += speed
    if speed <= 0.1:
        stats["idle_sample_count"] += 1
    if not math.isfinite(stats["first_time_s"]):
        stats["first_time_s"] = current_time
    stats["last_time_s"] = current_time
    for field in POLLUTANT_FIELDS:
        stats[f"{field}_mg"] += fnum(attrs.get(field))


def finalize_stats(stats: dict[str, Any]) -> dict[str, Any]:
    sample_count = int(stats["sample_count"])
    vehicle_count = len(stats["vehicle_ids"])
    row: dict[str, Any] = {
        "status": "completed",
        "sample_count": str(sample_count),
        "vehicle_count": str(vehicle_count),
        "mean_speed_mps": fmt(stats["speed_sum_mps"] / sample_count if sample_count else 0.0),
        "idle_sample_share": fmt(stats["idle_sample_count"] / sample_count if sample_count else 0.0),
        "first_sample_time_s": fmt(stats["first_time_s"]),
        "last_sample_time_s": fmt(stats["last_time_s"]),
    }
    for field in POLLUTANT_FIELDS:
        grams = stats[f"{field}_mg"] / 1000.0
        row[f"{field}_g"] = fmt(grams)
        row[f"{field}_g_per_vehicle"] = fmt(grams / vehicle_count if vehicle_count else 0.0)
    return row


def write_report(
    path: Path,
    status_rows: list[dict[str, Any]],
    route_mapping_rows: list[dict[str, Any]],
    summary_rows: list[dict[str, Any]],
    delta_rows: list[dict[str, Any]],
) -> None:
    failed = [row for row in status_rows if str(row.get("exit_code")) != "0"]
    mapping_by_condition: dict[str, list[dict[str, Any]]] = {}
    for row in route_mapping_rows:
        mapping_by_condition.setdefault(row["condition_key"], []).append(row)
    lines = [
        "# Actual-Demand SUMO Replacement Rerun V1",
        "",
        "Status: T30b route-regeneration and direct-SUMO rerun smoke complete." if not failed else "Status: incomplete.",
        "",
        "## Purpose",
        "",
        "This step converts T30a actual Open Berlin corridor episodes into SUMO route fragments, reruns direct SUMO emissions for baseline/corrected exposed demand, and decomposes the result into exposure and strategy-intensity terms.",
        "",
        "This remains a route-regeneration bridge, not the final citywide inventory. It uses actual MATSim exposure episodes but local SUMO route fragments without full Berlin-Mitte background traffic.",
        "",
        "## Run QA",
        "",
        "| condition | role | demand run | vehicle params | exit | generated vehicles | route signatures |",
        "|---|---|---|---|---:|---:|---:|",
    ]
    for status in status_rows:
        rows = mapping_by_condition.get(status["condition_key"], [])
        signatures = {row["fragment_edges"] for row in rows}
        lines.append(
            f"| `{status['condition_key']}` | `{status['comparison_role']}` | `{status['demand_run_key']}` | "
            f"`{status['vehicle_params_key']}` | {status['exit_code']} | {len(rows)} | {len(signatures)} |"
        )

    lines.extend(
        [
            "",
            "## Replacement Delta Decomposition",
            "",
            "| strategy | scope | total delta % | exposure-only delta % | strategy-intensity delta % | direction |",
            "|---|---|---:|---:|---:|---|",
        ]
    )
    priority_scopes = (
        "full_corridor_micro_region",
        "core_crossing_micro_region",
        "full_corridor_route_fragment",
        "core_crossing_route_fragment",
    )
    for row in delta_rows:
        if row["scope"] not in priority_scopes:
            continue
        lines.append(
            f"| `{row['strategy_key']}` | `{row['scope']}` | "
            f"{fnum(row['total_delta_CO2_pct_vs_baseline_human']):+.3f}% | "
            f"{fnum(row['exposure_counterfactual_delta_CO2_pct_vs_baseline_human']):+.3f}% | "
            f"{fnum(row['strategy_intensity_delta_CO2_pct_vs_corrected_human']):+.3f}% | "
            f"`{row['replacement_direction']}` |"
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "The rerun bridge separates two effects. First, the corrected MATSim B3 equilibrium changes how many vehicles and which corridor fragments are exposed. This is the exposure-counterfactual term, computed by running the corrected demand with human vehicle parameters. Second, the selected low-carbon strategy changes vehicle-level SUMO emissions under the same corrected exposure. This is the strategy-intensity term.",
            "",
            "Because this V1 uses only actual exposed route fragments, it should be interpreted as a clean route-regeneration and accounting smoke. It is deliberately weaker than the final inventory target: it does not replay full-background traffic, queue spillback arriving from outside the corridor, or multi-bottleneck coverage. The value of the result is that the route template bridge, direct SUMO CO2 calculation, full-corridor/core-crossing split, and exposure-vs-intensity decomposition are now executable.",
            "",
            "The two reported layers should remain separate in the manuscript workflow. `full_corridor_*` is the no-double-counting accounting boundary. `core_crossing_*` is the cleaner mechanism subset for the bottleneck-core intervention.",
            "",
            "The short bottleneck-core edge is retained in the edge summary for QA, but it is not used as a headline emissions scope in this report. With one-second SUMO emission sampling, very short edge traversals can be sparsely sampled or missed, so the stable interpretation should use the corridor micro-region and route-fragment scopes.",
            "",
            "## Output Tables",
            "",
            "- `actual_demand_sumo_replacement_conditions_v1.csv`",
            "- `actual_demand_sumo_route_fragment_mapping_v1.csv`",
            "- `actual_demand_sumo_replacement_run_status_v1.csv`",
            "- `actual_demand_sumo_replacement_summary_v1.csv`",
            "- `actual_demand_sumo_replacement_edge_summary_v1.csv`",
            "- `actual_demand_sumo_replacement_delta_v1.csv`",
            "",
            "## Next Step",
            "",
            "Use this bridge to decide the final strict rerun design: either add full-background Berlin-Mitte traffic around the actual exposed demand or move to a multi-bottleneck weighted panel where each selected core bottleneck has its own actual-demand route-regeneration package.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_episodes(path: Path) -> list[Episode]:
    episodes: list[Episode] = []
    for row in read_csv(path):
        episodes.append(
            Episode(
                run_key=row["run_key"],
                run_label=row["run_label"],
                strategy_key=row["strategy_key"],
                person_id=row["person_id"],
                vehicle_id=row["vehicle_id"],
                episode_index=int(fnum(row["episode_index"])),
                enter_time_s=fnum(row["enter_time_s"]),
                leave_time_s=fnum(row["leave_time_s"]),
                coverage_class=row["coverage_class"],
                crosses_core=row["crosses_bottleneck_core"].lower() == "true",
                first_matsim_link_id=row["first_matsim_link_id"],
                last_matsim_link_id=row["last_matsim_link_id"],
                first_sumo_edge_id=row["first_sumo_edge_id"],
                last_sumo_edge_id=row["last_sumo_edge_id"],
                matsim_link_sequence=row["matsim_link_sequence"],
                sumo_edge_sequence=row["sumo_edge_sequence"],
            )
        )
    return episodes


def read_template_routes(path: Path) -> list[list[str]]:
    routes: list[list[str]] = []
    for row in read_csv(path):
        edges = row.get("route_edges", "").split()
        if edges:
            routes.append(edges)
    if not routes:
        raise SystemExit(f"No route templates found in {path}")
    return routes


def read_edge_roles(path: Path) -> dict[str, str]:
    roles: dict[str, str] = {}
    for row in read_csv(path):
        edge_id = row.get("sumo_edge_id", "")
        role = row.get("cluster_role", "")
        if not edge_id:
            continue
        if "upstream" in role:
            roles[edge_id] = "upstream"
        elif "downstream" in role:
            roles[edge_id] = "downstream"
        else:
            roles[edge_id] = "cluster"
    return roles


def condition_to_row(condition: Condition) -> dict[str, Any]:
    return {
        "condition_key": condition.condition_key,
        "demand_run_key": condition.demand_run_key,
        "demand_label": condition.demand_label,
        "strategy_key": condition.strategy_key,
        "vehicle_params_key": condition.vehicle_params_key,
        "comparison_role": condition.comparison_role,
        "accel": fmt(condition.vehicle_params.accel),
        "decel": fmt(condition.vehicle_params.decel),
        "sigma": fmt(condition.vehicle_params.sigma),
        "tau": fmt(condition.vehicle_params.tau),
        "min_gap": fmt(condition.vehicle_params.min_gap),
        "emission_class": EMISSION_CLASS,
    }


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise SystemExit(f"No rows to write: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def edge_from_lane(lane_id: str) -> str:
    if "_" not in lane_id:
        return lane_id
    edge_id, lane_index = lane_id.rsplit("_", 1)
    if lane_index.isdigit():
        return edge_id
    return lane_id


def safe_vehicle_id(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.:-]", "_", value)


def classify_delta(delta_g: float, baseline_g: float) -> str:
    delta_pct = pct(delta_g, baseline_g)
    if delta_pct < -0.1:
        return "co2_reduced"
    if delta_pct > 0.1:
        return "co2_increased"
    return "near_neutral"


def pct(delta: float, baseline: float) -> float:
    return delta / baseline * 100.0 if baseline else math.nan


def fnum(value: object) -> float:
    if value is None:
        return math.nan
    text = str(value).strip()
    if not text:
        return math.nan
    try:
        return float(text)
    except ValueError:
        return math.nan


def fmt(value: float) -> str:
    if value is None or not math.isfinite(value):
        return ""
    return f"{value:.6f}"


def resolve(path: Path) -> Path:
    return path if path.is_absolute() else REPO / path


def rel(path: Path) -> str:
    path = resolve(path)
    try:
        return str(path.relative_to(REPO))
    except ValueError:
        return str(path)


def indent_xml(element: ET.Element) -> None:
    indent = getattr(ET, "indent", None)
    if indent is not None:
        indent(element, space="    ")


if __name__ == "__main__":
    main()
