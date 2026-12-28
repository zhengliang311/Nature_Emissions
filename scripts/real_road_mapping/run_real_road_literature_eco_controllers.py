from __future__ import annotations

import argparse
import csv
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from dataclasses import asdict
from pathlib import Path
from typing import Any

import literature_eco_controllers as controllers
import run_real_road_sumo_smoke as smoke
import summarize_canonical_micro_emissions as emissions


ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIR = ROOT / "05_experiment_runs" / "phase3_real_road_multi_bottleneck_smoke_v1" / "60333313_molkenmarkt"
BASE_ROUTE = SOURCE_DIR / "inputs" / "selected_cluster_human_routes.rou.xml"
ROUTE_SLICE = SOURCE_DIR / "selected_cluster_route_slice.csv"
CLUSTER_DEFINITION = SOURCE_DIR / "cluster_definition.csv"
NET_FILE = ROOT / "04_simulation_assets" / "sumo" / "berlin_mitte_best" / "berlin.net.xml"
DEFAULT_OUTPUT = ROOT / "05_experiment_runs" / "phase3_real_road_literature_eco_controllers_v1"
EMISSION_CLASS = "HBEFA3/PC_G_EU4"
DEFAULT_STRATEGIES = (
    "human_baseline",
    "spat_eco_approach",
    "queue_aware_eco_approach",
    "acc_cacc_adaptive",
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Run literature-aligned eco-driving controllers on the real-road canonical SUMO slice. "
            "The script implements SPaT-aware, queue-aware/discharge-aware and ACC/CACC-inspired "
            "TraCI controllers while preserving the existing direct-CO2 reporting path."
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
    parser.add_argument("--begin", type=float, default=54_000.0)
    parser.add_argument("--depart-end", type=float, default=57_600.0)
    parser.add_argument("--end", type=float, default=61_200.0)
    parser.add_argument("--edge-interval", type=int, default=60)
    parser.add_argument("--fcd-period", type=float, default=1.0)
    parser.add_argument("--emissions-period", type=float, default=1.0)
    parser.add_argument("--penetration-rate", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=251920)
    parser.add_argument("--control-period-s", type=float, default=1.0)
    parser.add_argument("--command-duration-s", type=float, default=4.0)
    parser.add_argument(
        "--controlled-roles",
        default="upstream,cluster",
        help="Comma-separated SUMO edge roles where TraCI eco-driving is allowed. Default keeps control local.",
    )
    parser.add_argument(
        "--discharge-guard-roles",
        default="upstream,cluster",
        help="Comma-separated roles where queue-aware control switches to discharge-preserving parameters only.",
    )
    parser.add_argument("--lookahead-m", type=float, default=260.0)
    parser.add_argument("--min-guidance-speed-mps", type=float, default=3.0)
    parser.add_argument("--close-signal-no-command-m", type=float, default=25.0)
    parser.add_argument("--max-hold-for-green-s", type=float, default=45.0)
    parser.add_argument("--max-speed-drop-per-command-mps", type=float, default=1.5)
    parser.add_argument("--queue-lookahead-m", type=float, default=180.0)
    parser.add_argument("--saturation-headway-s", type=float, default=2.0)
    parser.add_argument("--startup-lost-time-s", type=float, default=2.0)
    parser.add_argument("--discharge-distance-m", type=float, default=90.0)
    parser.add_argument("--cacc-follow-distance-m", type=float, default=45.0)
    parser.add_argument("--no-control-trace", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="Write routes/configs/reports but do not run SUMO.")
    parser.add_argument("--summarize-only", action="store_true")
    args = parser.parse_args()

    selected = parse_strategies(args.strategies)
    output_dir = args.output_dir
    for child in ("routes", "configs", "additional", "outputs", "logs", "summary", "runner_logs", "control_traces"):
        (output_dir / child).mkdir(parents=True, exist_ok=True)

    sumo_binary = smoke.resolve_sumo_binary(args.sumo_binary)
    cluster_edges, role_counts, edge_roles = smoke.read_role_aware_cluster_definition(args.cluster_definition)
    smoke.write_cluster_definition(output_dir / "summary" / "literature_eco_controller_cluster_definition.csv", role_counts, edge_roles)

    parameter_rows = build_parameter_rows(selected, args)
    write_csv(output_dir / "literature_eco_controller_parameters.csv", parameter_rows)

    route_files: dict[str, Path] = {}
    config_paths: dict[str, Path] = {}
    for strategy in selected:
        route_file = output_dir / "routes" / f"{strategy}.rou.xml"
        write_route_with_params(args.base_route, route_file, controllers.HUMAN)
        route_files[strategy] = route_file
        config_paths[strategy] = smoke.write_sumo_config(
            variant=strategy,
            net_file=args.net_file,
            route_file=route_file,
            output_dir=output_dir,
            begin=args.begin,
            end=args.end,
            edge_interval=args.edge_interval,
            seed=args.seed,
        )

    status_path = output_dir / "literature_eco_controller_run_status.csv"
    if args.summarize_only:
        status_rows = read_csv(status_path)
    elif args.dry_run:
        status_rows = [
            {
                "variant": strategy,
                "strategy_key": strategy,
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
            for strategy in selected
        ]
        write_csv(status_path, status_rows)
    else:
        status_rows = run_selected_strategies(
            selected=selected,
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

    summary_rows = summarize_strategy_outputs(output_dir, selected, edge_roles, args)
    region_rows = summarize_strategy_emissions(output_dir, selected, edge_roles, args.edge_interval)
    delta_rows = build_delta_rows(summary_rows)
    write_csv(output_dir / "literature_eco_strategy_summary.csv", summary_rows)
    write_csv(output_dir / "literature_eco_strategy_region_emissions.csv", region_rows)
    write_csv(output_dir / "literature_eco_strategy_delta_vs_human.csv", delta_rows)
    write_report(
        output_dir / "LITERATURE_ECO_CONTROLLER_PACKAGE_REPORT.md",
        args=args,
        sumo_binary=sumo_binary,
        selected=selected,
        cluster_edges=cluster_edges,
        status_rows=status_rows,
        summary_rows=summary_rows,
        delta_rows=delta_rows,
    )

    print(f"wrote={output_dir / 'LITERATURE_ECO_CONTROLLER_PACKAGE_REPORT.md'}")
    if args.dry_run:
        print("dry_run=true; SUMO was not executed")
    for row in delta_rows:
        print(
            f"{row['strategy_key']} route_CO2={float(row['route_slice_delta_CO2_pct_vs_human']):+.3f}% "
            f"micro_CO2={float(row['micro_region_delta_CO2_pct_vs_human']):+.3f}% "
            f"outflow={float(row['delta_cluster_peak_outflow_veh_h_vs_human']):+.1f}"
        )


def run_selected_strategies(
    selected: list[str],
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

    statuses: list[dict[str, str]] = []
    for strategy in selected:
        run_dir = output_dir / "outputs" / strategy
        fcd_path = run_dir / "fcd.xml"
        emission_path = run_dir / "emissions.xml"
        command = smoke.build_sumo_command(
            sumo_binary=sumo_binary,
            config_path=config_paths[strategy],
            fcd_path=fcd_path,
            begin=begin,
            fcd_period=fcd_period,
            emission_path=emission_path,
            emissions_period=emissions_period,
        )
        if strategy == "human_baseline":
            statuses.append(run_plain_sumo(strategy, command, output_dir))
            continue
        config = build_controller_config(strategy, args)
        statuses.append(
            controllers.run_literature_controller(
                traci_module=traci,
                command=command,
                variant=strategy,
                output_dir=output_dir,
                begin=begin,
                end=end,
                edge_roles=edge_roles,
                config=config,
            )
        )
    return statuses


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


def build_controller_config(strategy: str, args: argparse.Namespace) -> controllers.ControllerConfig:
    return controllers.ControllerConfig(
        strategy_key=strategy,
        penetration_rate=args.penetration_rate,
        seed=args.seed,
        control_period_s=args.control_period_s,
        command_duration_s=args.command_duration_s,
        controlled_roles=parse_controlled_roles(args.controlled_roles),
        discharge_guard_roles=parse_controlled_roles(args.discharge_guard_roles),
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


def summarize_strategy_outputs(
    output_dir: Path,
    selected: list[str],
    edge_roles: dict[str, str],
    args: argparse.Namespace,
) -> list[dict[str, Any]]:
    emission_by_strategy = emission_region_lookup(output_dir, selected, edge_roles, args.edge_interval)
    rows: list[dict[str, Any]] = []
    for strategy in selected:
        run_dir = output_dir / "outputs" / strategy
        tripinfo = run_dir / "tripinfo.xml"
        if not tripinfo.exists():
            rows.append({"strategy_key": strategy, "status": "missing_tripinfo"})
            continue
        row: dict[str, Any] = {
            "strategy_key": strategy,
            "status": "completed",
            **smoke.summarize_tripinfo(tripinfo),
            **smoke.summarize_edge_data(run_dir / "edge_60s.xml", edge_roles, args.begin, args.end, args.edge_interval),
            **smoke.summarize_final_step(run_dir / "summary.xml"),
        }
        fcd_path = run_dir / "fcd.xml"
        if fcd_path.exists():
            row.update(smoke.summarize_fcd(fcd_path, edge_roles))
        for scope in emissions.REGION_ORDER:
            stats = emission_by_strategy.get((strategy, scope))
            if stats:
                row[f"{scope}_CO2_g"] = stats["CO2_g"]
                row[f"{scope}_idle_share"] = stats["idle_sample_share"]
                row[f"{scope}_vehicle_count"] = stats["vehicle_count"]
        row["route_slice_CO2_g"] = row.get("route_slice_all_CO2_g", "")
        row["micro_region_CO2_g"] = row.get("micro_region_all_edges_CO2_g", "")
        row["upstream_CO2_g"] = row.get("upstream_approach_CO2_g", "")
        row["bottleneck_core_CO2_g"] = row.get("bottleneck_core_CO2_g", "")
        row["downstream_CO2_g"] = row.get("downstream_context_CO2_g", "")
        rows.append(row)
    return rows


def summarize_strategy_emissions(
    output_dir: Path,
    selected: list[str],
    edge_roles: dict[str, str],
    time_bin_seconds: int,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for strategy in selected:
        emissions_path = output_dir / "outputs" / strategy / "emissions.xml"
        if not emissions_path.exists():
            rows.append({"strategy_key": strategy, "scope": "missing_emissions", "status": "missing_emissions"})
            continue
        parsed = emissions.summarize_emissions(emissions_path, edge_roles, time_bin_seconds)
        for scope in emissions.REGION_ORDER:
            row = emissions.finalize_stats(parsed["regions"][scope])
            row.update({"strategy_key": strategy, "scope": scope, "status": "completed"})
            rows.append(row)
    return rows


def emission_region_lookup(
    output_dir: Path,
    selected: list[str],
    edge_roles: dict[str, str],
    time_bin_seconds: int,
) -> dict[tuple[str, str], dict[str, Any]]:
    lookup: dict[tuple[str, str], dict[str, Any]] = {}
    for strategy in selected:
        emissions_path = output_dir / "outputs" / strategy / "emissions.xml"
        if not emissions_path.exists():
            continue
        parsed = emissions.summarize_emissions(emissions_path, edge_roles, time_bin_seconds)
        for scope in emissions.REGION_ORDER:
            lookup[(strategy, scope)] = emissions.finalize_stats(parsed["regions"][scope])
    return lookup


def build_delta_rows(summary_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    human = next((row for row in summary_rows if row.get("strategy_key") == "human_baseline" and row.get("status") == "completed"), None)
    if human is None:
        return []
    rows: list[dict[str, Any]] = []
    for row in summary_rows:
        if row.get("strategy_key") == "human_baseline" or row.get("status") != "completed":
            continue
        delta = {
            "strategy_key": row["strategy_key"],
            "strategy_final_collisions": row.get("final_collisions", ""),
            "human_final_collisions": human.get("final_collisions", ""),
            "strategy_final_teleports": row.get("final_teleports", ""),
            "human_final_teleports": human.get("final_teleports", ""),
            "delta_final_collisions_vs_human": fdelta(row, human, "final_collisions"),
            "delta_final_teleports_vs_human": fdelta(row, human, "final_teleports"),
            "route_slice_delta_CO2_g_vs_human": fdelta(row, human, "route_slice_CO2_g"),
            "route_slice_delta_CO2_pct_vs_human": fpct(row, human, "route_slice_CO2_g"),
            "micro_region_delta_CO2_g_vs_human": fdelta(row, human, "micro_region_CO2_g"),
            "micro_region_delta_CO2_pct_vs_human": fpct(row, human, "micro_region_CO2_g"),
            "upstream_delta_CO2_pct_vs_human": fpct(row, human, "upstream_CO2_g"),
            "bottleneck_core_delta_CO2_pct_vs_human": fpct(row, human, "bottleneck_core_CO2_g"),
            "downstream_delta_CO2_pct_vs_human": fpct(row, human, "downstream_CO2_g"),
            "delta_mean_time_loss_s_vs_human": fdelta(row, human, "mean_time_loss_s"),
            "delta_mean_waiting_time_s_vs_human": fdelta(row, human, "mean_waiting_time_s"),
            "delta_cluster_peak_outflow_veh_h_vs_human": fdelta(row, human, "cluster_peak_outflow_veh_h"),
            "delta_fcd_high_vsp_share_ge_9_vs_human": fdelta(row, human, "fcd_high_vsp_share_ge_9"),
            "delta_fcd_idle_share_vs_human": fdelta(row, human, "fcd_idle_share"),
            "decision_gate": "",
        }
        delta["decision_gate"] = decision_gate(delta)
        rows.append(delta)
    return rows


def decision_gate(row: dict[str, Any]) -> str:
    collisions = float(row["delta_final_collisions_vs_human"])
    teleports = float(row["delta_final_teleports_vs_human"])
    strategy_collisions = float(row["strategy_final_collisions"])
    strategy_teleports = float(row["strategy_final_teleports"])
    if collisions > 0.0 or teleports > 0.0 or strategy_collisions > 0.0 or strategy_teleports > 0.0:
        return "safety_gate_failed_collision_or_teleport"
    route_co2 = float(row["route_slice_delta_CO2_pct_vs_human"])
    micro_co2 = float(row["micro_region_delta_CO2_pct_vs_human"])
    outflow = float(row["delta_cluster_peak_outflow_veh_h_vs_human"])
    time_loss = float(row["delta_mean_time_loss_s_vs_human"])
    if route_co2 < -0.1 and micro_co2 < -0.1 and outflow >= 0.0 and time_loss <= 5.0:
        return "direct_co2_candidate_with_discharge_preserved"
    if route_co2 < -0.1 and micro_co2 < -0.1:
        return "direct_co2_candidate_with_flow_tradeoff"
    if route_co2 < -0.1 or micro_co2 < -0.1:
        return "partial_micro_co2_benefit"
    if abs(route_co2) < 0.1 and abs(micro_co2) < 0.1:
        return "near_neutral"
    return "direct_co2_not_reduced"


def build_parameter_rows(selected: list[str], args: argparse.Namespace) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for key, params in controllers.PARAMETER_PRESETS.items():
        row = {"row_type": "vehicle_params", "key": key, **asdict(params)}
        rows.append(row)
    for strategy in selected:
        if strategy == "human_baseline":
            rows.append(
                {
                    "row_type": "strategy",
                    "key": strategy,
                    "label": "human baseline",
                    "literature_anchor": "reference condition",
                    "penetration_rate": "0",
                }
            )
            continue
        metadata = controllers.STRATEGY_METADATA[strategy]
        config = build_controller_config(strategy, args)
        rows.append(
            {
                "row_type": "strategy",
                "key": strategy,
                **metadata,
                "penetration_rate": f"{config.penetration_rate:.6f}",
                "lookahead_m": f"{config.lookahead_m:.3f}",
                "controlled_roles": ",".join(config.controlled_roles),
                "discharge_guard_roles": ",".join(config.discharge_guard_roles),
                "command_duration_s": f"{config.command_duration_s:.3f}",
                "min_guidance_speed_mps": f"{config.min_guidance_speed_mps:.3f}",
                "close_signal_no_command_m": f"{config.close_signal_no_command_m:.3f}",
                "max_hold_for_green_s": f"{config.max_hold_for_green_s:.3f}",
                "max_speed_drop_per_command_mps": f"{config.max_speed_drop_per_command_mps:.3f}",
                "queue_lookahead_m": f"{config.queue_lookahead_m:.3f}",
                "saturation_headway_s": f"{config.saturation_headway_s:.3f}",
                "startup_lost_time_s": f"{config.startup_lost_time_s:.3f}",
                "discharge_distance_m": f"{config.discharge_distance_m:.3f}",
                "cacc_follow_distance_m": f"{config.cacc_follow_distance_m:.3f}",
            }
        )
    return rows


def write_route_with_params(source: Path, target: Path, params: controllers.VehicleParams) -> None:
    ET.register_namespace("xsi", "http://www.w3.org/2001/XMLSchema-instance")
    target.parent.mkdir(parents=True, exist_ok=True)
    root = ET.parse(source).getroot()
    vtypes = root.findall("./vType")
    if not vtypes:
        raise RuntimeError(f"No vType found in {source}")
    for vtype in vtypes:
        vtype.set("accel", fmt(params.accel))
        vtype.set("decel", fmt(params.decel))
        vtype.set("sigma", fmt(params.sigma))
        vtype.set("tau", fmt(params.tau))
        vtype.set("minGap", fmt(params.min_gap))
        vtype.set("emissionClass", EMISSION_CLASS)
    ET.indent(root, space="    ")
    ET.ElementTree(root).write(target, encoding="utf-8", xml_declaration=True)


def write_report(
    path: Path,
    args: argparse.Namespace,
    sumo_binary: str,
    selected: list[str],
    cluster_edges: list[str],
    status_rows: list[dict[str, Any]],
    summary_rows: list[dict[str, Any]],
    delta_rows: list[dict[str, Any]],
) -> None:
    status_by_key = {row.get("strategy_key") or row.get("variant"): row for row in status_rows}
    lines = [
        "# Literature-Aligned Eco-Driving Controller Package",
        "",
        "## Purpose",
        "",
        (
            "This package adds literature-aligned controller implementations to the real-road SUMO "
            "pipeline. The earlier `protected_static_weaker` and `protected_static_balanced` variants "
            "remain mechanism probes; the controllers here provide SPaT-aware, queue-aware and "
            "ACC/CACC-style strategy classes for later publication-grade sensitivity experiments."
        ),
        "",
        "## Inputs",
        "",
        f"- SUMO binary: `{sumo_binary}`",
        f"- SUMO net: `{relative_root(args.net_file)}`",
        f"- base route: `{relative_root(args.base_route)}`",
        f"- cluster definition: `{relative_root(args.cluster_definition)}`",
        f"- simulation window: `{args.begin:.0f}-{args.end:.0f} s`",
        f"- penetration rate for controlled strategies: `{args.penetration_rate:.3f}`",
        f"- controlled SUMO roles: `{args.controlled_roles}`",
        f"- dry run: `{str(args.dry_run).lower()}`",
        "",
        "Primary cluster:",
        "",
        "```text",
        "\n".join(cluster_edges),
        "```",
        "",
        "## Implemented Strategy Logic",
        "",
        "| strategy | literature anchor | implemented control law | manuscript role |",
        "|---|---|---|---|",
    ]
    rows = strategy_logic_rows()
    for row in rows:
        lines.append(
            f"| `{row['strategy']}` | {row['literature_anchor']} | {row['implemented_control_law']} | "
            f"{row['manuscript_role']} |"
        )

    lines.extend(
        [
            "",
            "## Run Status",
            "",
            "| strategy | exit | elapsed s | controlled vehicles | control samples | speed commands | control errors |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for strategy in selected:
        status = status_by_key.get(strategy, {})
        lines.append(
            f"| `{strategy}` | {status.get('exit_code', '')} | {status.get('elapsed_s', '')} | "
            f"{status.get('unique_vehicles_controlled', '')} | {status.get('control_samples', '')} | "
            f"{status.get('commanded_speed_samples', '')} | {status.get('control_errors', '')} |"
        )

    lines.extend(
        [
            "",
            "## Direct CO2 And Interface Gates",
            "",
            "| strategy | route CO2 delta | micro-region CO2 delta | outflow delta | time-loss delta | collisions | teleports | decision |",
            "|---|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    if delta_rows:
        for row in delta_rows:
            lines.append(
                f"| `{row['strategy_key']}` | {float(row['route_slice_delta_CO2_pct_vs_human']):+.3f}% | "
                f"{float(row['micro_region_delta_CO2_pct_vs_human']):+.3f}% | "
                f"{float(row['delta_cluster_peak_outflow_veh_h_vs_human']):+.1f} veh/h | "
                f"{float(row['delta_mean_time_loss_s_vs_human']):+.3f} s | "
                f"{float(row.get('strategy_final_collisions', 0.0)):.0f} | "
                f"{float(row.get('strategy_final_teleports', 0.0)):.0f} | `{row['decision_gate']}` |"
            )
    else:
        lines.append("| not available |  |  |  |  |  |  | dry-run or missing SUMO outputs |")

    lines.extend(
        [
            "",
            "## Notes For Later Experiments",
            "",
            "- These are executable literature-aligned controllers, not claims of exact reproduction of every paper-specific optimizer.",
            "- The canonical gate keeps TraCI intervention local to the selected upstream/core control window by default; this avoids turning a bottleneck strategy into an all-route speed penalty.",
            "- Speed guidance is safety bounded: the controller only reduces speed, caps per-command speed drops, avoids forcing crawl near a non-passable signal, and leaves infeasible green windows to SUMO's native car-following response.",
            "- Collision and teleport QA is a hard gate. A controller with apparent CO2 gains is not eligible for MATSim reinjection if the gains are accompanied by additional collision/teleport artifacts.",
            "- `spat_eco_approach` is the cleanest SPaT/GLOSA baseline: it uses predicted green windows and speed guidance only.",
            "- `queue_aware_eco_approach` is the closest to the paper's discharge-protection thesis: it adds same-lane queue-delay prediction and protects upstream/core discharge.",
            "- `acc_cacc_adaptive` tests whether adaptive longitudinal control can smooth motion without losing bottleneck capacity; its `tau=0.90` CACC setting should be monitored for teleport/collision QA.",
            "- A strategy should enter MATSim B1/B2/B3 only after it passes the SUMO direct-CO2 and discharge gates on at least the canonical bottleneck, and later on the weighted multi-bottleneck panel.",
            "",
            "## Outputs",
            "",
            "- `literature_eco_controller_parameters.csv`",
            "- `literature_eco_controller_run_status.csv`",
            "- `literature_eco_strategy_summary.csv`",
            "- `literature_eco_strategy_region_emissions.csv`",
            "- `literature_eco_strategy_delta_vs_human.csv`",
            "- `control_traces/*_control_trace.csv` if control tracing is enabled",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def strategy_logic_rows() -> list[dict[str, str]]:
    return [
        {
            "strategy": "spat_eco_approach",
            "literature_anchor": "SPaT eco-approach / multi-signal eco-driving",
            "implemented_control_law": (
                "predict next passable green window from TraCI TLS program; compute a target arrival time; "
                "issue `slowDown` speed guidance when the vehicle would otherwise arrive too early; apply mild "
                "low-randomness longitudinal parameters"
            ),
            "manuscript_role": "classic signal-aware eco-driving baseline",
        },
        {
            "strategy": "queue_aware_eco_approach",
            "literature_anchor": "queue-discharge prediction eco-approach",
            "implemented_control_law": (
                "estimate same-lane queue ahead; convert queue count to discharge delay using startup lost time "
                "and saturation headway; delay green-window arrival if needed; switch to human-like discharge "
                "parameters in upstream/core protected windows"
            ),
            "manuscript_role": "primary literature-aligned discharge-aware strategy",
        },
        {
            "strategy": "acc_cacc_adaptive",
            "literature_anchor": "traffic-adaptive ACC/CACC congestion-avoidance control",
            "implemented_control_law": (
                "deterministically select equipped vehicles by penetration rate; adapt `tau`, `sigma`, acceleration "
                "and deceleration by traffic state; use low-randomness short-headway following when a leader is close "
                "and stable; use discharge parameters in upstream/core windows"
            ),
            "manuscript_role": "connected/adaptive longitudinal-control robustness class",
        },
    ]


def parse_strategies(value: str) -> list[str]:
    selected = [item.strip() for item in value.split(",") if item.strip()]
    allowed = {"human_baseline", *controllers.STRATEGY_METADATA.keys()}
    unknown = sorted(set(selected).difference(allowed))
    if unknown:
        raise SystemExit(f"Unknown strategies: {', '.join(unknown)}")
    return selected


def parse_controlled_roles(value: str) -> tuple[str, ...]:
    roles = tuple(item.strip() for item in value.split(",") if item.strip())
    if not roles:
        raise SystemExit("--controlled-roles must contain at least one role")
    allowed = {"upstream", "cluster", "downstream", "internal", "other"}
    unknown = sorted(set(roles).difference(allowed))
    if unknown:
        raise SystemExit(f"Unknown controlled roles: {', '.join(unknown)}")
    return roles


def fdelta(row: dict[str, Any], baseline: dict[str, Any], key: str) -> str:
    return fmt(safe_float(row.get(key)) - safe_float(baseline.get(key)))


def fpct(row: dict[str, Any], baseline: dict[str, Any], key: str) -> str:
    base = safe_float(baseline.get(key))
    if base == 0.0:
        return "0.000000"
    return fmt(100.0 * (safe_float(row.get(key)) - base) / base)


def fmt(value: float) -> str:
    return f"{value:.6f}"


def safe_float(value: Any) -> float:
    try:
        if value is None or value == "":
            return 0.0
        return float(value)
    except (TypeError, ValueError):
        return 0.0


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


def relative_root(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


if __name__ == "__main__":
    main()
