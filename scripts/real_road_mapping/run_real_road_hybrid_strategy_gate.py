from __future__ import annotations

import argparse
import csv
import hashlib
import subprocess
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import literature_eco_controllers as controllers
import run_real_road_literature_eco_controllers as lit
import run_real_road_sumo_smoke as smoke


ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIR = ROOT / "05_experiment_runs" / "phase3_real_road_multi_bottleneck_smoke_v1" / "60333313_molkenmarkt"
BASE_ROUTE = SOURCE_DIR / "inputs" / "selected_cluster_human_routes.rou.xml"
ROUTE_SLICE = SOURCE_DIR / "selected_cluster_route_slice.csv"
CLUSTER_DEFINITION = SOURCE_DIR / "cluster_definition.csv"
NET_FILE = ROOT / "04_simulation_assets" / "sumo" / "berlin_mitte_best" / "berlin.net.xml"
DEFAULT_OUTPUT = ROOT / "05_experiment_runs" / "phase3_real_road_hybrid_strategy_gate_v1"
EMISSION_CLASS = "HBEFA3/PC_G_EU4"
DEFAULT_ASSIGNMENT_KEY = "hybrid_strategy_gate_v1_equipped_fleet"


MILD_WEAKER = controllers.VehicleParams(accel=1.50, decel=4.25, sigma=0.35, tau=1.00)
MILD_BALANCED = controllers.VehicleParams(accel=1.45, decel=4.25, sigma=0.30, tau=1.00)

PROFILE_PARAMS: dict[str, controllers.VehicleParams] = {
    "human": controllers.HUMAN,
    "mild_weaker": MILD_WEAKER,
    "mild_balanced": MILD_BALANCED,
}


@dataclass(frozen=True)
class StrategySpec:
    key: str
    family: str
    outside_profile: str
    local_controller: str
    purpose: str
    safety_gated: bool = False


STRATEGY_SPECS: dict[str, StrategySpec] = {
    "human_baseline": StrategySpec(
        key="human_baseline",
        family="baseline",
        outside_profile="human",
        local_controller="",
        purpose="fixed-route human baseline",
    ),
    "trip_wide_mild_eco_weaker": StrategySpec(
        key="trip_wide_mild_eco_weaker",
        family="trip_wide_mild_eco",
        outside_profile="mild_weaker",
        local_controller="",
        purpose="full route mild eco-driving using the weaker calibrated static profile",
    ),
    "trip_wide_mild_eco_balanced": StrategySpec(
        key="trip_wide_mild_eco_balanced",
        family="trip_wide_mild_eco",
        outside_profile="mild_balanced",
        local_controller="",
        purpose="full route mild eco-driving using the balanced calibrated static profile",
    ),
    "local_spat_aware": StrategySpec(
        key="local_spat_aware",
        family="local_literature_controller",
        outside_profile="human",
        local_controller="spat_eco_approach",
        purpose="local SPaT-aware eco-approach in upstream/core control windows only",
    ),
    "local_queue_aware": StrategySpec(
        key="local_queue_aware",
        family="local_literature_controller",
        outside_profile="human",
        local_controller="queue_aware_eco_approach",
        purpose="local queue/discharge-aware eco-approach in upstream/core control windows only",
    ),
    "local_acc_cacc": StrategySpec(
        key="local_acc_cacc",
        family="local_literature_controller",
        outside_profile="human",
        local_controller="acc_cacc_adaptive",
        purpose="local ACC/CACC-inspired adaptive car-following check",
        safety_gated=True,
    ),
    "hybrid_weaker_plus_spat": StrategySpec(
        key="hybrid_weaker_plus_spat",
        family="hybrid_mild_plus_local",
        outside_profile="mild_weaker",
        local_controller="spat_eco_approach",
        purpose="full-route weaker mild eco with local SPaT override",
    ),
    "hybrid_weaker_plus_queue_aware": StrategySpec(
        key="hybrid_weaker_plus_queue_aware",
        family="hybrid_mild_plus_local",
        outside_profile="mild_weaker",
        local_controller="queue_aware_eco_approach",
        purpose="full-route weaker mild eco with local queue/discharge-aware override",
    ),
    "hybrid_weaker_plus_acc_cacc": StrategySpec(
        key="hybrid_weaker_plus_acc_cacc",
        family="hybrid_mild_plus_local",
        outside_profile="mild_weaker",
        local_controller="acc_cacc_adaptive",
        purpose="full-route weaker mild eco with local ACC/CACC override",
        safety_gated=True,
    ),
    "hybrid_balanced_plus_queue_aware": StrategySpec(
        key="hybrid_balanced_plus_queue_aware",
        family="hybrid_mild_plus_local",
        outside_profile="mild_balanced",
        local_controller="queue_aware_eco_approach",
        purpose="full-route balanced mild eco with local queue/discharge-aware override",
    ),
}

DEFAULT_STRATEGIES = (
    "human_baseline",
    "trip_wide_mild_eco_weaker",
    "trip_wide_mild_eco_balanced",
    "local_queue_aware",
    "hybrid_weaker_plus_queue_aware",
    "hybrid_balanced_plus_queue_aware",
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Run the real-road SUMO-only hybrid strategy gate on a fixed Berlin-Mitte route slice. "
            "The gate separates trip-wide mild eco-driving from local bottleneck/signal/queue control "
            "before any MATSim reinjection."
        )
    )
    parser.add_argument("--sumo-binary", default=None)
    parser.add_argument("--sumo-tools", default=None)
    parser.add_argument("--net-file", type=Path, default=NET_FILE)
    parser.add_argument("--base-route", type=Path, default=BASE_ROUTE)
    parser.add_argument("--route-slice", type=Path, default=ROUTE_SLICE)
    parser.add_argument("--cluster-definition", type=Path, default=CLUSTER_DEFINITION)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--strategies", default=",".join(DEFAULT_STRATEGIES))
    parser.add_argument("--penetration-rates", default="0.25,1.00")
    parser.add_argument("--assignment-key", default=DEFAULT_ASSIGNMENT_KEY)
    parser.add_argument("--include-safety-gated", action="store_true")
    parser.add_argument("--begin", type=float, default=54_000.0)
    parser.add_argument("--end", type=float, default=61_200.0)
    parser.add_argument("--edge-interval", type=int, default=60)
    parser.add_argument("--fcd-period", type=float, default=1.0)
    parser.add_argument("--emissions-period", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=251920)
    parser.add_argument("--control-period-s", type=float, default=1.0)
    parser.add_argument("--command-duration-s", type=float, default=6.0)
    parser.add_argument("--controlled-roles", default="upstream,cluster")
    parser.add_argument("--discharge-guard-roles", default="cluster")
    parser.add_argument("--lookahead-m", type=float, default=260.0)
    parser.add_argument("--min-guidance-speed-mps", type=float, default=4.0)
    parser.add_argument("--close-signal-no-command-m", type=float, default=40.0)
    parser.add_argument("--max-hold-for-green-s", type=float, default=20.0)
    parser.add_argument("--max-speed-drop-per-command-mps", type=float, default=0.5)
    parser.add_argument("--queue-lookahead-m", type=float, default=180.0)
    parser.add_argument("--saturation-headway-s", type=float, default=2.0)
    parser.add_argument("--startup-lost-time-s", type=float, default=2.0)
    parser.add_argument("--discharge-distance-m", type=float, default=90.0)
    parser.add_argument("--cacc-follow-distance-m", type=float, default=45.0)
    parser.add_argument("--no-control-trace", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--summarize-only", action="store_true")
    args = parser.parse_args()

    selected_specs = parse_strategy_specs(args.strategies, args.include_safety_gated)
    penetration_rates = parse_penetration_rates(args.penetration_rates)
    conditions = build_conditions(selected_specs, penetration_rates)

    output_dir = args.output_dir
    for child in ("routes", "configs", "additional", "outputs", "logs", "summary", "runner_logs", "control_traces"):
        (output_dir / child).mkdir(parents=True, exist_ok=True)

    sumo_binary = smoke.resolve_sumo_binary(args.sumo_binary)
    cluster_edges, role_counts, edge_roles = smoke.read_role_aware_cluster_definition(args.cluster_definition)
    smoke.write_cluster_definition(output_dir / "summary" / "hybrid_strategy_cluster_definition.csv", role_counts, edge_roles)

    condition_rows: list[dict[str, Any]] = []
    assignment_rows: list[dict[str, Any]] = []
    route_files: dict[str, Path] = {}
    config_paths: dict[str, Path] = {}
    for condition in conditions:
        spec = condition["spec"]
        condition_key = condition["condition_key"]
        route_file = output_dir / "routes" / f"{condition_key}.rou.xml"
        assigned = write_mixed_route(
            source=args.base_route,
            target=route_file,
            spec=spec,
            penetration_rate=condition["penetration_rate"],
            seed=args.seed,
            assignment_key=args.assignment_key,
        )
        route_files[condition_key] = route_file
        config_paths[condition_key] = smoke.write_sumo_config(
            variant=condition_key,
            net_file=args.net_file,
            route_file=route_file,
            output_dir=output_dir,
            begin=args.begin,
            end=args.end,
            edge_interval=args.edge_interval,
            seed=args.seed,
        )
        condition_rows.append(
            {
                "condition_key": condition_key,
                "strategy_key": spec.key,
                "strategy_family": spec.family,
                "outside_profile": spec.outside_profile,
                "local_controller": spec.local_controller or "none",
                "penetration_rate": f"{condition['penetration_rate']:.6f}",
                "equipped_vehicle_count": str(sum(1 for row in assigned if row["equipped"] == "true")),
                "total_vehicle_count": str(len(assigned)),
                "purpose": spec.purpose,
                "route_file": relative_root(route_file),
            }
        )
        assignment_rows.extend({"condition_key": condition_key, **row} for row in assigned)

    write_csv(output_dir / "hybrid_strategy_gate_conditions.csv", condition_rows)
    write_csv(output_dir / "hybrid_strategy_vehicle_assignment.csv", assignment_rows)
    write_csv(output_dir / "hybrid_strategy_parameter_profiles.csv", parameter_profile_rows())

    status_path = output_dir / "hybrid_strategy_gate_run_status.csv"
    selected_condition_keys = [condition["condition_key"] for condition in conditions]
    if args.summarize_only:
        status_rows = read_csv(status_path)
    elif args.dry_run:
        status_rows = [
            {
                "variant": key,
                "strategy_key": key,
                "controller_key": "",
                "exit_code": "not_run_dry_run",
                "elapsed_s": "0.000",
                "unique_vehicles_seen": "0",
                "unique_vehicles_controlled": "0",
                "control_samples": "0",
                "control_errors": "0",
                "commanded_speed_samples": "0",
                "trace_file": "",
                "log_file": "",
            }
            for key in selected_condition_keys
        ]
        write_csv(status_path, status_rows)
    else:
        status_rows = run_conditions(
            conditions=conditions,
            sumo_binary=sumo_binary,
            sumo_tools=args.sumo_tools,
            config_paths=config_paths,
            output_dir=output_dir,
            begin=args.begin,
            end=args.end,
            fcd_period=args.fcd_period,
            emissions_period=args.emissions_period,
            edge_roles=edge_roles,
            args=args,
        )
        write_csv(status_path, status_rows)

    summary_rows = lit.summarize_strategy_outputs(output_dir, selected_condition_keys, edge_roles, args)
    region_rows = lit.summarize_strategy_emissions(output_dir, selected_condition_keys, edge_roles, args.edge_interval)
    summary_rows = enrich_summary_rows(summary_rows, condition_rows, region_rows)
    delta_rows = enrich_delta_rows(lit.build_delta_rows(summary_rows), condition_rows, summary_rows, region_rows)
    write_csv(output_dir / "hybrid_strategy_gate_summary.csv", summary_rows)
    write_csv(output_dir / "hybrid_strategy_gate_region_emissions.csv", region_rows)
    write_csv(output_dir / "hybrid_strategy_gate_delta_vs_human.csv", delta_rows)
    write_report(
        output_dir / "HYBRID_STRATEGY_GATE_REPORT.md",
        args=args,
        sumo_binary=sumo_binary,
        cluster_edges=cluster_edges,
        condition_rows=condition_rows,
        status_rows=status_rows,
        delta_rows=delta_rows,
    )

    print(f"wrote={output_dir / 'HYBRID_STRATEGY_GATE_REPORT.md'}")
    if args.dry_run:
        print("dry_run=true; SUMO was not executed")
    for row in delta_rows:
        print(
            f"{row['strategy_key']} p={float(row['penetration_rate']):.2f} "
            f"route_CO2={float(row['route_slice_delta_CO2_pct_vs_human']):+.3f}% "
            f"micro_CO2={float(row['micro_region_delta_CO2_pct_vs_human']):+.3f}% "
            f"outside_CO2={float(row['outside_route_slice_delta_CO2_pct_vs_human']):+.3f}% "
            f"gate={row['hybrid_gate_relative']}"
        )


def run_conditions(
    conditions: list[dict[str, Any]],
    sumo_binary: str,
    sumo_tools: str | None,
    config_paths: dict[str, Path],
    output_dir: Path,
    begin: float,
    end: float,
    fcd_period: float,
    emissions_period: float,
    edge_roles: dict[str, str],
    args: argparse.Namespace,
) -> list[dict[str, str]]:
    smoke.maybe_add_sumo_tools(sumo_tools)
    import traci  # type: ignore[import-not-found]

    rows: list[dict[str, str]] = []
    for condition in conditions:
        spec = condition["spec"]
        condition_key = condition["condition_key"]
        run_dir = output_dir / "outputs" / condition_key
        command = smoke.build_sumo_command(
            sumo_binary=sumo_binary,
            config_path=config_paths[condition_key],
            fcd_path=run_dir / "fcd.xml",
            begin=begin,
            fcd_period=fcd_period,
            emission_path=run_dir / "emissions.xml",
            emissions_period=emissions_period,
        )
        if not spec.local_controller:
            status = run_plain_sumo(condition_key, command, output_dir)
        else:
            config = build_controller_config(spec.local_controller, condition["penetration_rate"], args)
            status = controllers.run_literature_controller(
                traci_module=traci,
                command=command,
                variant=condition_key,
                output_dir=output_dir,
                begin=begin,
                end=end,
                edge_roles=edge_roles,
                config=config,
            )
            status["controller_key"] = status.get("strategy_key", "")
            status["strategy_key"] = condition_key
        status["strategy_spec_key"] = spec.key
        status["penetration_rate"] = f"{condition['penetration_rate']:.6f}"
        rows.append(status)
    return rows


def run_plain_sumo(variant: str, command: list[str], output_dir: Path) -> dict[str, str]:
    start = time.monotonic()
    completed = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    elapsed = time.monotonic() - start
    log_path = output_dir / "logs" / f"{variant}.log"
    log_path.write_text(
        "\n".join(
            [
                f"command: {' '.join(command)}",
                f"elapsed_s: {elapsed:.3f}",
                f"exit_code: {completed.returncode}",
                "",
                completed.stdout,
            ]
        ),
        encoding="utf-8",
    )
    return {
        "variant": variant,
        "strategy_key": variant,
        "controller_key": "",
        "exit_code": str(completed.returncode),
        "elapsed_s": f"{elapsed:.3f}",
        "unique_vehicles_seen": "0",
        "unique_vehicles_controlled": "0",
        "control_samples": "0",
        "control_errors": "0",
        "commanded_speed_samples": "0",
        "trace_file": "",
        "log_file": relative_root(log_path),
    }


def build_controller_config(
    local_controller: str,
    penetration_rate: float,
    args: argparse.Namespace,
) -> controllers.ControllerConfig:
    return controllers.ControllerConfig(
        strategy_key=local_controller,
        penetration_rate=penetration_rate,
        seed=args.seed,
        assignment_key=args.assignment_key,
        control_period_s=args.control_period_s,
        command_duration_s=args.command_duration_s,
        controlled_roles=lit.parse_controlled_roles(args.controlled_roles),
        discharge_guard_roles=lit.parse_controlled_roles(args.discharge_guard_roles),
        lookahead_m=args.lookahead_m,
        min_guidance_speed_mps=args.min_guidance_speed_mps,
        close_signal_no_command_m=args.close_signal_no_command_m,
        max_hold_for_green_s=args.max_hold_for_green_s,
        max_speed_drop_per_command_mps=args.max_speed_drop_per_command_mps,
        queue_lookahead_m=args.queue_lookahead_m,
        saturation_headway_s=args.saturation_headway_s,
        startup_lost_time_s=args.startup_lost_time_s,
        discharge_distance_m=args.discharge_distance_m,
        cacc_follow_distance_m=args.cacc_follow_distance_m,
        trace_controls=not args.no_control_trace,
    )


def write_mixed_route(
    source: Path,
    target: Path,
    spec: StrategySpec,
    penetration_rate: float,
    seed: int,
    assignment_key: str,
) -> list[dict[str, str]]:
    ET.register_namespace("xsi", "http://www.w3.org/2001/XMLSchema-instance")
    target.parent.mkdir(parents=True, exist_ok=True)
    root = ET.parse(source).getroot()
    for vtype in list(root.findall("./vType")):
        root.remove(vtype)
    for index, (profile_key, params) in enumerate(PROFILE_PARAMS.items()):
        root.insert(index, vtype_element(profile_key, params))

    assignment_rows: list[dict[str, str]] = []
    for vehicle in root.findall("./vehicle"):
        vehicle_id = vehicle.get("id", "")
        equipped = is_equipped_vehicle(vehicle_id, penetration_rate, seed, assignment_key)
        profile_key = spec.outside_profile if equipped else "human"
        if spec.key == "human_baseline":
            equipped = False
            profile_key = "human"
        vehicle.set("type", profile_key)
        assignment_rows.append(
            {
                "vehicle_id": vehicle_id,
                "equipped": str(equipped).lower(),
                "vtype_profile": profile_key,
                "outside_profile_for_equipped": spec.outside_profile,
                "local_controller": spec.local_controller or "none",
            }
        )
    ET.indent(root, space="    ")
    ET.ElementTree(root).write(target, encoding="utf-8", xml_declaration=True)
    return assignment_rows


def vtype_element(profile_key: str, params: controllers.VehicleParams) -> ET.Element:
    return ET.Element(
        "vType",
        {
            "id": profile_key,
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


def is_equipped_vehicle(vehicle_id: str, penetration_rate: float, seed: int, assignment_key: str) -> bool:
    if penetration_rate >= 1.0:
        return True
    if penetration_rate <= 0.0:
        return False
    text = f"{seed}:{assignment_key}:{vehicle_id}"
    digest = hashlib.sha1(text.encode("utf-8")).hexdigest()
    bucket = int(digest[:12], 16) / float(0xFFFFFFFFFFFF)
    return bucket < penetration_rate


def parse_strategy_specs(value: str, include_safety_gated: bool) -> list[StrategySpec]:
    selected = [item.strip() for item in value.split(",") if item.strip()]
    if not selected:
        raise SystemExit("--strategies must contain at least one strategy")
    unknown = sorted(set(selected).difference(STRATEGY_SPECS))
    if unknown:
        raise SystemExit(f"Unknown strategies: {', '.join(unknown)}")
    specs = [STRATEGY_SPECS[key] for key in selected]
    blocked = [spec.key for spec in specs if spec.safety_gated and not include_safety_gated]
    if blocked:
        raise SystemExit(
            "Safety-gated ACC/CACC variants require --include-safety-gated: " + ", ".join(blocked)
        )
    if "human_baseline" not in selected:
        specs.insert(0, STRATEGY_SPECS["human_baseline"])
    return specs


def parse_penetration_rates(value: str) -> list[float]:
    rates = []
    for item in value.split(","):
        stripped = item.strip()
        if not stripped:
            continue
        rate = float(stripped)
        if rate < 0.0 or rate > 1.0:
            raise SystemExit(f"Penetration rate outside [0,1]: {rate}")
        rates.append(rate)
    if not rates:
        raise SystemExit("--penetration-rates must contain at least one value")
    return sorted(set(rates))


def build_conditions(specs: list[StrategySpec], penetration_rates: list[float]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for spec in specs:
        rates = [0.0] if spec.key == "human_baseline" else penetration_rates
        for rate in rates:
            rows.append(
                {
                    "condition_key": condition_key(spec.key, rate),
                    "strategy_key": spec.key,
                    "penetration_rate": rate,
                    "spec": spec,
                }
            )
    return rows


def condition_key(strategy_key: str, penetration_rate: float) -> str:
    if strategy_key == "human_baseline":
        return "human_baseline"
    return f"{strategy_key}_p{int(round(penetration_rate * 100)):03d}"


def enrich_summary_rows(
    summary_rows: list[dict[str, Any]],
    condition_rows: list[dict[str, Any]],
    region_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    condition_by_key = {row["condition_key"]: row for row in condition_rows}
    region_by_key = {(row["strategy_key"], row["scope"]): row for row in region_rows if row.get("status") == "completed"}
    for row in summary_rows:
        key = row.get("strategy_key", "")
        condition = condition_by_key.get(key, {})
        row["condition_key"] = key
        row["strategy_spec_key"] = condition.get("strategy_key", "")
        for meta_key in (
            "strategy_family",
            "outside_profile",
            "local_controller",
            "penetration_rate",
            "equipped_vehicle_count",
            "total_vehicle_count",
            "purpose",
        ):
            row[meta_key] = condition.get(meta_key, "")
        route = region_by_key.get((key, "route_slice_all"), {})
        micro = region_by_key.get((key, "micro_region_all_edges"), {})
        row["route_slice_sample_count"] = route.get("sample_count", "")
        row["micro_region_sample_count"] = micro.get("sample_count", "")
        row["outside_route_slice_CO2_g"] = fmt(safe_float(route.get("CO2_g")) - safe_float(micro.get("CO2_g")))
        row["outside_route_slice_sample_count"] = fmt(safe_float(route.get("sample_count")) - safe_float(micro.get("sample_count")))
        row["route_slice_CO2_g_per_vehicle"] = route.get("CO2_g_per_vehicle", "")
        row["micro_region_CO2_g_per_vehicle"] = micro.get("CO2_g_per_vehicle", "")
    return summary_rows


def enrich_delta_rows(
    delta_rows: list[dict[str, Any]],
    condition_rows: list[dict[str, Any]],
    summary_rows: list[dict[str, Any]],
    region_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    condition_by_key = {row["condition_key"]: row for row in condition_rows}
    summary_by_key = {row.get("strategy_key"): row for row in summary_rows}
    region_by_key = {(row["strategy_key"], row["scope"]): row for row in region_rows if row.get("status") == "completed"}
    human_route = region_by_key.get(("human_baseline", "route_slice_all"), {})
    human_micro = region_by_key.get(("human_baseline", "micro_region_all_edges"), {})
    human_outside = safe_float(human_route.get("CO2_g")) - safe_float(human_micro.get("CO2_g"))
    for row in delta_rows:
        key = row["strategy_key"]
        condition = condition_by_key.get(key, {})
        row["condition_key"] = key
        row["strategy_spec_key"] = condition.get("strategy_key", "")
        for meta_key in (
            "strategy_family",
            "outside_profile",
            "local_controller",
            "penetration_rate",
            "equipped_vehicle_count",
            "total_vehicle_count",
            "purpose",
        ):
            row[meta_key] = condition.get(meta_key, "")
        route = region_by_key.get((key, "route_slice_all"), {})
        micro = region_by_key.get((key, "micro_region_all_edges"), {})
        outside = safe_float(route.get("CO2_g")) - safe_float(micro.get("CO2_g"))
        row["outside_route_slice_CO2_g"] = fmt(outside)
        row["outside_route_slice_delta_CO2_g_vs_human"] = fmt(outside - human_outside)
        row["outside_route_slice_delta_CO2_pct_vs_human"] = pct(outside - human_outside, human_outside)
        row["route_slice_CO2_g_per_vehicle"] = route.get("CO2_g_per_vehicle", "")
        row["micro_region_CO2_g_per_vehicle"] = micro.get("CO2_g_per_vehicle", "")
        row["route_slice_sample_count"] = route.get("sample_count", "")
        row["micro_region_sample_count"] = micro.get("sample_count", "")
        row["outside_route_slice_sample_count"] = fmt(
            safe_float(route.get("sample_count")) - safe_float(micro.get("sample_count"))
        )
        row["hybrid_gate_relative"] = hybrid_gate_relative(row)
        row["summary_status"] = summary_by_key.get(key, {}).get("status", "")
    return delta_rows


def hybrid_gate_relative(row: dict[str, Any]) -> str:
    if safe_float(row.get("delta_final_collisions_vs_human")) > 0.0 or safe_float(row.get("delta_final_teleports_vs_human")) > 0.0:
        return "relative_safety_failed_more_artifacts_than_human"
    route = safe_float(row.get("route_slice_delta_CO2_pct_vs_human"))
    micro = safe_float(row.get("micro_region_delta_CO2_pct_vs_human"))
    outside = safe_float(row.get("outside_route_slice_delta_CO2_pct_vs_human"))
    outflow = safe_float(row.get("delta_cluster_peak_outflow_veh_h_vs_human"))
    time_loss = safe_float(row.get("delta_mean_time_loss_s_vs_human"))
    if route < -0.1 and micro < -0.1 and outside <= 0.1 and outflow >= 0.0 and time_loss <= 5.0:
        return "clean_fixed_route_candidate"
    if route < -0.1 and micro < -0.1 and outside <= 0.1:
        return "co2_candidate_with_interface_tradeoff"
    if route < -0.1 or micro < -0.1 or outside < -0.1:
        return "partial_co2_signal"
    if abs(route) < 0.1 and abs(micro) < 0.1 and abs(outside) < 0.1:
        return "near_neutral"
    return "co2_not_reduced"


def parameter_profile_rows() -> list[dict[str, Any]]:
    rows = []
    for key, params in PROFILE_PARAMS.items():
        rows.append({"profile_key": key, **params.__dict__})
    for key, params in controllers.PARAMETER_PRESETS.items():
        rows.append({"profile_key": f"local_controller_{key}", **params.__dict__})
    return rows


def write_report(
    path: Path,
    args: argparse.Namespace,
    sumo_binary: str,
    cluster_edges: list[str],
    condition_rows: list[dict[str, Any]],
    status_rows: list[dict[str, Any]],
    delta_rows: list[dict[str, Any]],
) -> None:
    status_by_key = {row.get("variant") or row.get("strategy_key"): row for row in status_rows}
    lines = [
        "# SUMO-Only Hybrid Strategy Gate v1",
        "",
        "## Purpose",
        "",
        (
            "This gate tests whether literature-aligned eco-driving deployment packages produce a clean fixed-route "
            "emissions signal before MATSim reinjection. It deliberately holds vehicles and routes fixed so that "
            "the result reflects control physics rather than route, departure-time or mode-choice feedback."
        ),
        "",
        "## Inputs",
        "",
        f"- SUMO binary: `{sumo_binary}`",
        f"- SUMO net: `{relative_root(args.net_file)}`",
        f"- base route slice: `{relative_root(args.base_route)}`",
        f"- route-slice metadata: `{relative_root(args.route_slice)}`",
        f"- cluster definition: `{relative_root(args.cluster_definition)}`",
        f"- simulation window: `{args.begin:.0f}-{args.end:.0f} s`",
        f"- penetration rates: `{args.penetration_rates}`",
        f"- assignment key: `{args.assignment_key}`",
        f"- controlled roles: `{args.controlled_roles}`",
        f"- discharge guard roles: `{args.discharge_guard_roles}`",
        "",
        "Primary cluster:",
        "",
        "```text",
        "\n".join(cluster_edges),
        "```",
        "",
        "## Strategy Design",
        "",
        "| condition | strategy | p | equipped / total | outside micro-region | bottleneck/signal/queue zone | purpose |",
        "|---|---|---:|---:|---|---|---|",
    ]
    for row in condition_rows:
        lines.append(
            f"| `{row['condition_key']}` | `{row['strategy_key']}` | {float(row['penetration_rate']):.2f} | "
            f"{row['equipped_vehicle_count']} / {row['total_vehicle_count']} | `{row['outside_profile']}` | "
            f"`{row['local_controller']}` | {row['purpose']} |"
        )

    lines.extend(
        [
            "",
            "## Run Status",
            "",
            "| condition | exit | elapsed s | controlled vehicles | control samples | speed commands | errors |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in condition_rows:
        status = status_by_key.get(row["condition_key"], {})
        lines.append(
            f"| `{row['condition_key']}` | {status.get('exit_code', '')} | {status.get('elapsed_s', '')} | "
            f"{status.get('unique_vehicles_controlled', '')} | {status.get('control_samples', '')} | "
            f"{status.get('commanded_speed_samples', '')} | {status.get('control_errors', '')} |"
        )

    lines.extend(
        [
            "",
            "## Fixed-Route CO2 Gate",
            "",
            "| condition | p | route CO2 | micro CO2 | outside-slice CO2 | outflow | time loss | relative gate |",
            "|---|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    if delta_rows:
        for row in delta_rows:
            lines.append(
                f"| `{row['strategy_key']}` | {float(row['penetration_rate']):.2f} | "
                f"{float(row['route_slice_delta_CO2_pct_vs_human']):+.3f}% | "
                f"{float(row['micro_region_delta_CO2_pct_vs_human']):+.3f}% | "
                f"{float(row['outside_route_slice_delta_CO2_pct_vs_human']):+.3f}% | "
                f"{float(row['delta_cluster_peak_outflow_veh_h_vs_human']):+.1f} veh/h | "
                f"{float(row['delta_mean_time_loss_s_vs_human']):+.3f} s | `{row['hybrid_gate_relative']}` |"
            )
    else:
        lines.append("| not available |  |  |  |  |  |  | dry-run or missing SUMO outputs |")

    lines.extend(
        [
            "",
            "## Interpretation Rules",
            "",
            "- `route CO2` is the direct SUMO emission signal over the fixed route slice.",
            "- `micro CO2` is the SUMO signal inside the selected bottleneck/control-region edges.",
            "- `outside-slice CO2` equals route-slice CO2 minus micro-region CO2. In this v1 gate it is a fixed-route outside-control diagnostic, not yet a MATSim citywide outside-network emission estimate.",
            "- A clean candidate must reduce route and micro CO2 without increasing outside-slice CO2, without extra collisions/teleports relative to human, and without losing bottleneck outflow.",
            "- Passing this SUMO-only gate is necessary but not sufficient for city-level preserved benefit. The next MATSim stage must still test route, departure-time and mode-choice feedback, plus replacement hybrid accounting.",
            "",
            "## Outputs",
            "",
            "- `hybrid_strategy_gate_conditions.csv`",
            "- `hybrid_strategy_vehicle_assignment.csv`",
            "- `hybrid_strategy_parameter_profiles.csv`",
            "- `hybrid_strategy_gate_run_status.csv`",
            "- `hybrid_strategy_gate_summary.csv`",
            "- `hybrid_strategy_gate_region_emissions.csv`",
            "- `hybrid_strategy_gate_delta_vs_human.csv`",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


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


def safe_float(value: Any) -> float:
    try:
        if value is None or value == "":
            return 0.0
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def relative_root(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


if __name__ == "__main__":
    main()
