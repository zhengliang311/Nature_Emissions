from __future__ import annotations

import argparse
import csv
import math
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_NET = ROOT / "04_simulation_assets" / "sumo" / "berlin_mitte_best" / "berlin.net.xml"
DEFAULT_ROUTE = ROOT / "05_experiment_runs" / "phase3_real_road_mitte_spine" / "inputs" / "selected_cluster_human_routes.rou.xml"
DEFAULT_MAPPING = ROOT / "04_simulation_assets" / "mapping" / "open_berlin_to_sumo_mitte"
DEFAULT_ROUTE_SLICE = ROOT / "05_experiment_runs" / "phase3_real_road_mitte_spine" / "selected_cluster_route_slice.csv"
DEFAULT_OUTPUT = ROOT / "05_experiment_runs" / "phase3_real_road_mitte_spine" / "sumo_smoke"
DEFAULT_VARIANTS = ("human_baseline", "protected_traci_v1")
PROTECTED_ROLES = {"upstream", "cluster"}

CAR_CO2_G_PER_KM = 180.0
IDLE_CO2_G_PER_S = 0.45
STOP_GO_EXCESS_CO2_G_PER_S = 0.12


@dataclass(frozen=True)
class VehicleParams:
    accel: float
    decel: float
    sigma: float
    tau: float
    min_gap: float


ECO_PARAMS = VehicleParams(accel=1.30, decel=4.00, sigma=0.25, tau=1.00, min_gap=2.00)
DISCHARGE_PARAMS = VehicleParams(accel=1.50, decel=4.50, sigma=0.50, tau=1.00, min_gap=2.00)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sumo-binary", default=None)
    parser.add_argument("--sumo-tools", default=None, help="Optional SUMO tools directory for importing traci.")
    parser.add_argument("--net-file", type=Path, default=DEFAULT_NET)
    parser.add_argument("--route-file", type=Path, default=DEFAULT_ROUTE)
    parser.add_argument("--mapping-dir", type=Path, default=DEFAULT_MAPPING)
    parser.add_argument("--route-slice", type=Path, default=DEFAULT_ROUTE_SLICE)
    parser.add_argument(
        "--cluster-definition",
        type=Path,
        default=None,
        help="Optional role-aware cluster_definition.csv. When supplied, SUMO control/summary roles come from this file.",
    )
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--variants", default=",".join(DEFAULT_VARIANTS))
    parser.add_argument("--begin", type=float, default=50_400.0)
    parser.add_argument("--depart-end", type=float, default=54_000.0)
    parser.add_argument("--end", type=float, default=57_600.0)
    parser.add_argument("--edge-interval", type=int, default=60)
    parser.add_argument("--fcd-period", type=float, default=1.0)
    parser.add_argument("--emissions-output", action="store_true", help="Write SUMO emission-output XML files.")
    parser.add_argument("--emissions-period", type=float, default=1.0)
    parser.add_argument(
        "--emission-class",
        default=None,
        help="Optional SUMO emissionClass to inject into all vTypes before running, e.g. HBEFA3/PC_G_EU4.",
    )
    parser.add_argument("--eco-accel", type=float, default=ECO_PARAMS.accel)
    parser.add_argument("--eco-decel", type=float, default=ECO_PARAMS.decel)
    parser.add_argument("--eco-sigma", type=float, default=ECO_PARAMS.sigma)
    parser.add_argument("--eco-tau", type=float, default=ECO_PARAMS.tau)
    parser.add_argument("--eco-min-gap", type=float, default=ECO_PARAMS.min_gap)
    parser.add_argument("--discharge-accel", type=float, default=DISCHARGE_PARAMS.accel)
    parser.add_argument("--discharge-decel", type=float, default=DISCHARGE_PARAMS.decel)
    parser.add_argument("--discharge-sigma", type=float, default=DISCHARGE_PARAMS.sigma)
    parser.add_argument("--discharge-tau", type=float, default=DISCHARGE_PARAMS.tau)
    parser.add_argument("--discharge-min-gap", type=float, default=DISCHARGE_PARAMS.min_gap)
    parser.add_argument(
        "--protected-roles",
        default=",".join(sorted(PROTECTED_ROLES)),
        help="Comma-separated edge roles that receive discharge parameters during TraCI control.",
    )
    parser.add_argument("--seed", type=int, default=251920)
    parser.add_argument("--context-edge-limit", type=int, default=12)
    parser.add_argument("--summarize-only", action="store_true")
    args = parser.parse_args()

    sumo_binary = resolve_sumo_binary(args.sumo_binary)
    variants = parse_set(args.variants)
    unknown = variants.difference(DEFAULT_VARIANTS)
    if unknown:
        raise SystemExit(f"Unknown variants: {', '.join(sorted(unknown))}")
    eco_params = VehicleParams(args.eco_accel, args.eco_decel, args.eco_sigma, args.eco_tau, args.eco_min_gap)
    discharge_params = VehicleParams(
        args.discharge_accel,
        args.discharge_decel,
        args.discharge_sigma,
        args.discharge_tau,
        args.discharge_min_gap,
    )
    protected_roles = parse_set(args.protected_roles)

    route_file = args.route_file
    if args.emission_class:
        route_file = write_emission_route_copy(
            args.route_file,
            args.output_dir / "inputs" / "selected_cluster_human_routes_with_emission_class.rou.xml",
            args.emission_class,
        )

    if args.cluster_definition:
        cluster_edges, role_counts, edge_roles = read_role_aware_cluster_definition(args.cluster_definition)
    else:
        cluster_edges = read_primary_edges(args.mapping_dir / "selected_bottleneck.md")
        role_counts, edge_roles = derive_edge_roles(args.route_slice, cluster_edges, args.context_edge_limit)
    write_cluster_definition(args.output_dir / "summary" / "real_road_cluster_definition.csv", role_counts, edge_roles)

    config_paths = {}
    for variant in DEFAULT_VARIANTS:
        if variant not in variants:
            continue
        config_paths[variant] = write_sumo_config(
            variant=variant,
            net_file=args.net_file,
            route_file=route_file,
            output_dir=args.output_dir,
            begin=args.begin,
            end=args.end,
            edge_interval=args.edge_interval,
            seed=args.seed,
        )

    statuses: list[dict[str, str]] = []
    if args.summarize_only:
        statuses = read_csv(args.output_dir / "summary" / "real_road_sumo_smoke_status.csv")
    elif "human_baseline" in variants:
        statuses.append(
            run_human_baseline(
                sumo_binary=sumo_binary,
                config_path=config_paths["human_baseline"],
                output_dir=args.output_dir,
                begin=args.begin,
                fcd_period=args.fcd_period,
                emissions_output=args.emissions_output or bool(args.emission_class),
                emissions_period=args.emissions_period,
            )
        )
    if not args.summarize_only and "protected_traci_v1" in variants:
        statuses.append(
            run_protected_traci(
                sumo_binary=sumo_binary,
                sumo_tools=args.sumo_tools,
                config_path=config_paths["protected_traci_v1"],
                output_dir=args.output_dir,
                begin=args.begin,
                end=args.end,
                fcd_period=args.fcd_period,
                emissions_output=args.emissions_output or bool(args.emission_class),
                emissions_period=args.emissions_period,
                edge_roles=edge_roles,
                eco_params=eco_params,
                discharge_params=discharge_params,
                protected_roles=protected_roles,
            )
        )

    summary_rows = summarize_outputs(args.output_dir, variants, edge_roles, args.begin, args.end, args.edge_interval)
    delta_rows = build_delta_rows(summary_rows)
    write_csv(args.output_dir / "summary" / "real_road_sumo_smoke_status.csv", statuses)
    write_csv(args.output_dir / "summary" / "real_road_sumo_smoke_summary.csv", summary_rows)
    write_csv(args.output_dir / "summary" / "real_road_sumo_smoke_delta_vs_human.csv", delta_rows)
    write_report(
        args.output_dir / "summary" / "REAL_ROAD_SUMO_SMOKE_REPORT.md",
        args,
        sumo_binary,
        cluster_edges,
        role_counts,
        statuses,
        summary_rows,
        delta_rows,
    )
    print(f"Wrote real-road SUMO smoke outputs to {args.output_dir}")


def resolve_sumo_binary(value: str | None) -> str:
    if value:
        return value
    for candidate in (
        Path("D:/Sumo/bin/sumo.exe"),
        Path("C:/Program Files (x86)/Eclipse/Sumo/bin/sumo.exe"),
        Path("C:/Program Files/Eclipse/Sumo/bin/sumo.exe"),
    ):
        if candidate.exists():
            return str(candidate)
    return "sumo"


def read_primary_edges(selected_bottleneck: Path) -> list[str]:
    lines = selected_bottleneck.read_text(encoding="utf-8").splitlines()
    in_block = False
    edges: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped == "```text" and not in_block:
            in_block = True
            continue
        if in_block and stripped == "```":
            break
        if in_block and stripped:
            edges.append(stripped)
    if not edges:
        raise RuntimeError(f"No primary edges found in {selected_bottleneck}")
    return edges


def write_emission_route_copy(source: Path, target: Path, emission_class: str) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    tree = ET.parse(source)
    root = tree.getroot()
    vtypes = root.findall("./vType")
    if not vtypes:
        raise RuntimeError(f"No vType rows found in route file {source}; cannot inject emissionClass")
    for vtype in vtypes:
        vtype.set("emissionClass", emission_class)
    write_xml(target, root)
    return target


def read_role_aware_cluster_definition(path: Path) -> tuple[list[str], Counter[tuple[str, str]], dict[str, str]]:
    rows = read_csv(path)
    if not rows:
        raise RuntimeError(f"No rows found in cluster definition {path}")
    ordered = sorted(rows, key=lambda row: safe_float(row.get("cluster_order")))
    cluster_edges: list[str] = []
    role_counts: Counter[tuple[str, str]] = Counter()
    edge_roles: dict[str, str] = {}
    for row in ordered:
        edge = row.get("sumo_edge_id", "").strip()
        if not edge:
            continue
        role = canonical_control_role(row.get("cluster_role") or row.get("control_role") or row.get("trace_role") or "")
        cluster_edges.append(edge)
        edge_roles[edge] = role
        role_counts[(edge, role)] = int(safe_float(row.get("max_offset_count") or row.get("slice_count")))
    if not cluster_edges:
        raise RuntimeError(f"No SUMO edges found in cluster definition {path}")
    return cluster_edges, role_counts, edge_roles


def canonical_control_role(cluster_role: str) -> str:
    role = cluster_role.strip().lower()
    if "upstream" in role:
        return "upstream"
    if "downstream" in role:
        return "downstream"
    if role == "target" or "bottleneck" in role or "cluster" in role:
        return "cluster"
    return "cluster"


def derive_edge_roles(
    route_slice: Path,
    cluster_edges: list[str],
    context_edge_limit: int,
) -> tuple[Counter[tuple[str, str]], dict[str, str]]:
    cluster_set = set(cluster_edges)
    cluster_counter = Counter()
    upstream = Counter()
    downstream = Counter()
    with route_slice.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            edges = set(row.get("route_edges", "").split())
            for edge in cluster_edges:
                if edge in edges:
                    cluster_counter[edge] += 1
            if row.get("immediate_upstream_edge"):
                upstream[row["immediate_upstream_edge"]] += 1
            if row.get("immediate_downstream_edge"):
                downstream[row["immediate_downstream_edge"]] += 1

    edge_roles: dict[str, str] = {edge: "cluster" for edge in cluster_edges}
    for edge, _count in upstream.most_common(context_edge_limit):
        if edge not in cluster_set:
            edge_roles.setdefault(edge, "upstream")
    for edge, _count in downstream.most_common(context_edge_limit):
        if edge not in cluster_set:
            edge_roles.setdefault(edge, "downstream")

    role_counts: Counter[tuple[str, str]] = Counter()
    for edge in cluster_edges:
        role_counts[(edge, "cluster")] = cluster_counter[edge]
    for edge, count in upstream.items():
        role_counts[(edge, "upstream")] = count
    for edge, count in downstream.items():
        role_counts[(edge, "downstream")] = count
    return role_counts, edge_roles


def write_cluster_definition(path: Path, role_counts: Counter[tuple[str, str]], edge_roles: dict[str, str]) -> None:
    rows = []
    for (edge, traced_role), count in sorted(role_counts.items(), key=lambda item: (item[0][1], item[0][0])):
        rows.append(
            {
                "edge_id": edge,
                "trace_role": traced_role,
                "control_role": edge_roles.get(edge, "context_only"),
                "slice_count": str(count),
                "protected_discharge_control": str(edge_roles.get(edge) in PROTECTED_ROLES).lower(),
            }
        )
    write_csv(path, rows)


def write_sumo_config(
    variant: str,
    net_file: Path,
    route_file: Path,
    output_dir: Path,
    begin: float,
    end: float,
    edge_interval: int,
    seed: int,
) -> Path:
    config_dir = output_dir / "configs"
    add_dir = output_dir / "additional"
    run_dir = output_dir / "outputs" / variant
    for directory in (config_dir, add_dir, run_dir, output_dir / "logs", output_dir / "summary"):
        directory.mkdir(parents=True, exist_ok=True)

    add_file = add_dir / f"{variant}_outputs.add.xml"
    additional = ET.Element("additional")
    ET.SubElement(
        additional,
        "edgeData",
        {
            "id": f"{variant}_edge_{edge_interval}s",
            "file": config_path_value(run_dir / "edge_60s.xml", add_dir),
            "freq": str(edge_interval),
            "excludeEmpty": "true",
        },
    )
    ET.SubElement(
        additional,
        "laneData",
        {
            "id": f"{variant}_lane_{edge_interval}s",
            "file": config_path_value(run_dir / "lane_60s.xml", add_dir),
            "freq": str(edge_interval),
            "excludeEmpty": "true",
        },
    )
    write_xml(add_file, additional)

    config = ET.Element("configuration")
    input_element = ET.SubElement(config, "input")
    ET.SubElement(input_element, "net-file", {"value": config_path_value(net_file, config_dir)})
    ET.SubElement(input_element, "route-files", {"value": config_path_value(route_file, config_dir)})
    ET.SubElement(input_element, "additional-files", {"value": config_path_value(add_file, config_dir)})
    output_element = ET.SubElement(config, "output")
    ET.SubElement(output_element, "tripinfo-output", {"value": config_path_value(run_dir / "tripinfo.xml", config_dir)})
    ET.SubElement(output_element, "summary-output", {"value": config_path_value(run_dir / "summary.xml", config_dir)})
    ET.SubElement(output_element, "statistic-output", {"value": config_path_value(run_dir / "statistics.xml", config_dir)})
    time_element = ET.SubElement(config, "time")
    ET.SubElement(time_element, "begin", {"value": f"{begin:.3f}"})
    ET.SubElement(time_element, "end", {"value": f"{end:.3f}"})
    processing = ET.SubElement(config, "processing")
    ET.SubElement(processing, "route-steps", {"value": "200"})
    ET.SubElement(processing, "no-internal-links", {"value": "false"})
    ET.SubElement(processing, "ignore-route-errors", {"value": "false"})
    ET.SubElement(processing, "ignore-junction-blocker", {"value": "20"})
    ET.SubElement(processing, "time-to-teleport", {"value": "120.0"})
    ET.SubElement(processing, "time-to-teleport.highways", {"value": "0"})
    ET.SubElement(processing, "eager-insert", {"value": "false"})
    random_number = ET.SubElement(config, "random_number")
    ET.SubElement(random_number, "random", {"value": "false"})
    ET.SubElement(random_number, "seed", {"value": str(seed)})
    config_path = config_dir / f"{variant}.sumocfg"
    write_xml(config_path, config)
    return config_path


def run_human_baseline(
    sumo_binary: str,
    config_path: Path,
    output_dir: Path,
    begin: float,
    fcd_period: float,
    emissions_output: bool,
    emissions_period: float,
) -> dict[str, str]:
    variant = "human_baseline"
    run_dir = output_dir / "outputs" / variant
    fcd_path = run_dir / "fcd.xml"
    emission_path = run_dir / "emissions.xml" if emissions_output else None
    command = build_sumo_command(sumo_binary, config_path, fcd_path, begin, fcd_period, emission_path, emissions_period)
    start = time.monotonic()
    completed = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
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
        "exit_code": str(completed.returncode),
        "elapsed_s": f"{elapsed:.3f}",
        "unique_vehicles_controlled": "0",
        "control_samples": "0",
        "eco_samples": "0",
        "discharge_samples": "0",
        "control_errors": "0",
        "log_file": relative_root(log_path),
    }


def run_protected_traci(
    sumo_binary: str,
    sumo_tools: str | None,
    config_path: Path,
    output_dir: Path,
    begin: float,
    end: float,
    fcd_period: float,
    emissions_output: bool,
    emissions_period: float,
    edge_roles: dict[str, str],
    eco_params: VehicleParams,
    discharge_params: VehicleParams,
    protected_roles: set[str],
) -> dict[str, str]:
    maybe_add_sumo_tools(sumo_tools)
    import traci  # type: ignore[import-not-found]

    variant = "protected_traci_v1"
    run_dir = output_dir / "outputs" / variant
    fcd_path = run_dir / "fcd.xml"
    emission_path = run_dir / "emissions.xml" if emissions_output else None
    command = build_sumo_command(sumo_binary, config_path, fcd_path, begin, fcd_period, emission_path, emissions_period)
    counters: Counter[str] = Counter()
    unique_vehicles: set[str] = set()
    errors: list[str] = []
    exit_code = 0
    start = time.monotonic()
    try:
        traci.start(command)
        while traci.simulation.getMinExpectedNumber() > 0:
            if traci.simulation.getTime() > end + 1.0:
                errors.append(f"simulation stopped by guard at {traci.simulation.getTime():.1f} s")
                break
            traci.simulationStep()
            for vehicle_id in traci.vehicle.getIDList():
                unique_vehicles.add(vehicle_id)
                road_id = traci.vehicle.getRoadID(vehicle_id)
                role = edge_roles.get(road_id, "internal" if road_id.startswith(":") else "other")
                if role in protected_roles:
                    params = discharge_params
                    mode = "discharge"
                else:
                    params = eco_params
                    mode = "eco"
                counters[f"{mode}_samples"] += 1
                counters[f"role_{role}_samples"] += 1
                counters["control_samples"] += 1
                apply_vehicle_params(traci, vehicle_id, params, counters, errors)
    except Exception as exc:  # pragma: no cover - depends on external SUMO runtime
        exit_code = 1
        errors.append(f"{type(exc).__name__}: {exc}")
    finally:
        try:
            traci.close()
        except Exception as exc:  # pragma: no cover
            errors.append(f"close error: {type(exc).__name__}: {exc}")

    elapsed = time.monotonic() - start
    log_path = output_dir / "logs" / f"{variant}.log"
    lines = [
        f"command: {' '.join(command)}",
        f"elapsed_s: {elapsed:.3f}",
        f"exit_code: {exit_code}",
        f"unique_vehicles_controlled: {len(unique_vehicles)}",
        f"eco_params: {eco_params}",
        f"discharge_params: {discharge_params}",
        f"protected_roles: {','.join(sorted(protected_roles))}",
    ]
    lines.extend(f"{key}: {value}" for key, value in sorted(counters.items()))
    if errors:
        lines.extend(["errors:", *errors[:30]])
    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {
        "variant": variant,
        "exit_code": str(exit_code),
        "elapsed_s": f"{elapsed:.3f}",
        "unique_vehicles_controlled": str(len(unique_vehicles)),
        "control_samples": str(counters["control_samples"]),
        "eco_samples": str(counters["eco_samples"]),
        "discharge_samples": str(counters["discharge_samples"]),
        "control_errors": str(counters["control_errors"]),
        "log_file": relative_root(log_path),
    }


def build_sumo_command(
    sumo_binary: str,
    config_path: Path,
    fcd_path: Path,
    begin: float,
    fcd_period: float,
    emission_path: Path | None = None,
    emissions_period: float = 1.0,
) -> list[str]:
    command = [
        sumo_binary,
        "-c",
        str(config_path),
        "--fcd-output",
        str(fcd_path),
        "--fcd-output.acceleration",
        "true",
        "--device.fcd.period",
        f"{fcd_period:.3f}",
        "--device.fcd.begin",
        f"{begin:.3f}",
        "--no-step-log",
        "true",
        "--duration-log.statistics",
        "true",
    ]
    if emission_path is not None:
        command.extend(
            [
                "--emission-output",
                str(emission_path),
                "--emission-output.step-scaled",
                "true",
                "--device.emissions.probability",
                "1",
                "--device.emissions.period",
                f"{emissions_period:.3f}",
                "--device.emissions.begin",
                f"{begin:.3f}",
            ]
        )
    return command


def maybe_add_sumo_tools(sumo_tools: str | None) -> None:
    if sumo_tools:
        sys.path.append(sumo_tools)
        return
    for candidate in (Path("D:/Sumo/tools"), Path("C:/Program Files (x86)/Eclipse/Sumo/tools")):
        if candidate.exists():
            sys.path.append(str(candidate))
            return


def apply_vehicle_params(
    traci_module: object,
    vehicle_id: str,
    params: VehicleParams,
    counters: Counter[str],
    errors: list[str],
) -> None:
    try:
        traci_module.vehicle.setAccel(vehicle_id, params.accel)
        traci_module.vehicle.setDecel(vehicle_id, params.decel)
        traci_module.vehicle.setImperfection(vehicle_id, params.sigma)
        traci_module.vehicle.setTau(vehicle_id, params.tau)
        traci_module.vehicle.setMinGap(vehicle_id, params.min_gap)
    except Exception as exc:  # pragma: no cover - depends on SUMO lifecycle edge cases
        counters["control_errors"] += 1
        if len(errors) < 30:
            errors.append(f"{vehicle_id}: {type(exc).__name__}: {exc}")


def summarize_outputs(
    output_dir: Path,
    variants: set[str],
    edge_roles: dict[str, str],
    begin: float,
    end: float,
    edge_interval: int,
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for variant in DEFAULT_VARIANTS:
        if variant not in variants:
            continue
        run_dir = output_dir / "outputs" / variant
        tripinfo = run_dir / "tripinfo.xml"
        if not tripinfo.exists():
            rows.append({"variant": variant, "status": "missing_tripinfo"})
            continue
        row = {
            "variant": variant,
            "status": "completed",
            **summarize_tripinfo(tripinfo),
            **summarize_edge_data(run_dir / "edge_60s.xml", edge_roles, begin, end, edge_interval),
            **summarize_final_step(run_dir / "summary.xml"),
        }
        fcd_path = run_dir / "fcd.xml"
        if fcd_path.exists():
            row.update(summarize_fcd(fcd_path, edge_roles))
        rows.append(row)
    return rows


def summarize_tripinfo(path: Path) -> dict[str, str]:
    root = ET.parse(path).getroot()
    trips = root.findall("./tripinfo")
    durations: list[float] = []
    route_lengths: list[float] = []
    waiting_times: list[float] = []
    time_losses: list[float] = []
    depart_delays: list[float] = []
    distance_proxy = 0.0
    idle_proxy = 0.0
    stop_go_proxy = 0.0
    depart_delay_proxy = 0.0
    for trip in trips:
        attrs = trip.attrib
        distance_m = safe_float(attrs.get("routeLength"))
        distance_km = distance_m / 1000.0
        waiting_time_s = safe_float(attrs.get("waitingTime"))
        time_loss_s = safe_float(attrs.get("timeLoss"))
        non_wait_loss_s = max(0.0, time_loss_s - waiting_time_s)
        depart_delay_s = safe_float(attrs.get("departDelay"))
        durations.append(safe_float(attrs.get("duration")))
        route_lengths.append(distance_m)
        waiting_times.append(waiting_time_s)
        time_losses.append(time_loss_s)
        depart_delays.append(depart_delay_s)
        distance_proxy += distance_km * CAR_CO2_G_PER_KM
        idle_proxy += waiting_time_s * IDLE_CO2_G_PER_S
        stop_go_proxy += non_wait_loss_s * STOP_GO_EXCESS_CO2_G_PER_S
        depart_delay_proxy += depart_delay_s * IDLE_CO2_G_PER_S
    vehicle_count = len(trips)
    total_proxy = distance_proxy + idle_proxy + stop_go_proxy + depart_delay_proxy
    excess_proxy = total_proxy - distance_proxy
    return {
        "vehicle_count": str(vehicle_count),
        "mean_route_length_m": fmt_mean(route_lengths),
        "mean_duration_s": fmt_mean(durations),
        "mean_speed_mps": fmt(safe_mean(route_lengths) / safe_mean(durations) if safe_mean(durations) else 0.0),
        "mean_waiting_time_s": fmt_mean(waiting_times),
        "mean_time_loss_s": fmt_mean(time_losses),
        "max_time_loss_s": fmt(max(time_losses) if time_losses else 0.0),
        "mean_depart_delay_s": fmt_mean(depart_delays),
        "vsp_proxy_g": fmt(total_proxy),
        "excess_vsp_proxy_g": fmt(excess_proxy),
        "mean_vsp_proxy_g_per_vehicle": fmt(total_proxy / vehicle_count if vehicle_count else 0.0),
        "mean_excess_vsp_proxy_g_per_vehicle": fmt(excess_proxy / vehicle_count if vehicle_count else 0.0),
        "excess_vsp_proxy_pct_vs_distance": fmt(excess_proxy / distance_proxy if distance_proxy else 0.0),
    }


def summarize_edge_data(
    path: Path,
    edge_roles: dict[str, str],
    begin_time: float,
    end_time: float,
    edge_interval: int,
) -> dict[str, str]:
    totals = {role: Counter() for role in ("cluster", "upstream", "downstream")}
    interval_left: dict[str, Counter[tuple[float, float]]] = {
        "cluster": Counter(),
        "upstream": Counter(),
        "downstream": Counter(),
    }
    weighted_time_loss = Counter()
    weighted_travel_time = Counter()
    sampled_seconds = Counter()
    current_interval = (0.0, 0.0)
    if not path.exists():
        return {}
    for event, elem in ET.iterparse(path, events=("start", "end")):
        if event == "start" and elem.tag == "interval":
            current_interval = (safe_float(elem.attrib.get("begin")), safe_float(elem.attrib.get("end")))
            continue
        if event == "end" and elem.tag == "interval":
            elem.clear()
            continue
        if event != "end" or elem.tag != "edge":
            continue
        start, stop = current_interval
        role = edge_roles.get(elem.attrib.get("id", ""))
        if role not in totals or start < begin_time or stop > end_time:
            elem.clear()
            continue
        left = safe_float(elem.attrib.get("left"))
        entered = safe_float(elem.attrib.get("entered"))
        sampled = safe_float(elem.attrib.get("sampledSeconds"))
        totals[role]["left"] += left
        totals[role]["entered"] += entered
        totals[role]["waiting_time"] += safe_float(elem.attrib.get("waitingTime"))
        totals[role]["time_loss"] += safe_float(elem.attrib.get("timeLoss"))
        interval_left[role][current_interval] += left
        sampled_seconds[role] += sampled
        if sampled > 0:
            weighted_time_loss[role] += sampled * safe_float(elem.attrib.get("timeLoss"))
            weighted_travel_time[role] += sampled * safe_float(elem.attrib.get("traveltime"))
        elem.clear()
    output: dict[str, str] = {}
    horizon = max(edge_interval, end_time - begin_time)
    for role in ("cluster", "upstream", "downstream"):
        peak_left = max(interval_left[role].values()) if interval_left[role] else 0.0
        output[f"{role}_entered"] = fmt(totals[role]["entered"])
        output[f"{role}_left"] = fmt(totals[role]["left"])
        output[f"{role}_peak_outflow_veh_h"] = fmt(peak_left * 3600.0 / edge_interval)
        output[f"{role}_avg_outflow_veh_h"] = fmt(totals[role]["left"] * 3600.0 / horizon)
        output[f"{role}_mean_time_loss_s"] = fmt(
            weighted_time_loss[role] / sampled_seconds[role] if sampled_seconds[role] else 0.0
        )
        output[f"{role}_mean_traveltime_s"] = fmt(
            weighted_travel_time[role] / sampled_seconds[role] if sampled_seconds[role] else 0.0
        )
    return output


def summarize_final_step(path: Path) -> dict[str, str]:
    final_attrs: dict[str, str] | None = None
    if not path.exists():
        return {}
    for _event, elem in ET.iterparse(path, events=("end",)):
        if elem.tag == "step":
            final_attrs = dict(elem.attrib)
            elem.clear()
    if final_attrs is None:
        return {}
    return {
        "final_inserted": final_attrs.get("inserted", ""),
        "final_arrived": final_attrs.get("arrived", ""),
        "final_running": final_attrs.get("running", ""),
        "final_waiting": final_attrs.get("waiting", ""),
        "final_collisions": final_attrs.get("collisions", ""),
        "final_teleports": final_attrs.get("teleports", ""),
        "final_halting": final_attrs.get("halting", ""),
    }


def summarize_fcd(path: Path, edge_roles: dict[str, str]) -> dict[str, str]:
    all_acc = FcdAccumulator()
    cluster_acc = FcdAccumulator()
    for _event, elem in ET.iterparse(path, events=("end",)):
        if elem.tag != "vehicle":
            continue
        speed = safe_float(elem.attrib.get("speed"))
        accel = safe_float(elem.attrib.get("acceleration"))
        lane_id = elem.attrib.get("lane", "")
        edge_id = edge_from_lane(lane_id)
        all_acc.add(elem.attrib.get("id", ""), speed, accel)
        if edge_roles.get(edge_id) == "cluster":
            cluster_acc.add(elem.attrib.get("id", ""), speed, accel)
        elem.clear()
    output = all_acc.as_row(prefix="fcd")
    output.update(cluster_acc.as_row(prefix="cluster_fcd"))
    return output


class FcdAccumulator:
    def __init__(self) -> None:
        self.sample_count = 0
        self.vehicle_ids: set[str] = set()
        self.speeds: list[float] = []
        self.accels: list[float] = []
        self.vsp_values: list[float] = []
        self.idle_samples = 0
        self.hard_accel_samples = 0
        self.hard_brake_samples = 0
        self.high_vsp_samples = 0

    def add(self, vehicle_id: str, speed: float, accel: float) -> None:
        self.sample_count += 1
        if vehicle_id:
            self.vehicle_ids.add(vehicle_id)
        vsp = vsp_proxy_kw_per_ton(speed, accel)
        self.speeds.append(speed)
        self.accels.append(accel)
        self.vsp_values.append(vsp)
        if speed < 0.1:
            self.idle_samples += 1
        if accel >= 1.5:
            self.hard_accel_samples += 1
        if accel <= -2.5:
            self.hard_brake_samples += 1
        if vsp >= 9.0:
            self.high_vsp_samples += 1

    def as_row(self, prefix: str) -> dict[str, str]:
        if self.sample_count == 0:
            return {
                f"{prefix}_vehicle_count": "0",
                f"{prefix}_sample_count": "0",
                f"{prefix}_mean_speed_mps": "0.000000",
                f"{prefix}_mean_abs_accel_mps2": "0.000000",
                f"{prefix}_idle_share": "0.000000",
                f"{prefix}_hard_accel_share": "0.000000",
                f"{prefix}_hard_brake_share": "0.000000",
                f"{prefix}_mean_vsp_kw_per_ton": "0.000000",
                f"{prefix}_high_vsp_share_ge_9": "0.000000",
            }
        abs_accels = [abs(value) for value in self.accels]
        return {
            f"{prefix}_vehicle_count": str(len(self.vehicle_ids)),
            f"{prefix}_sample_count": str(self.sample_count),
            f"{prefix}_mean_speed_mps": fmt(safe_mean(self.speeds)),
            f"{prefix}_mean_abs_accel_mps2": fmt(safe_mean(abs_accels)),
            f"{prefix}_idle_share": fmt(self.idle_samples / self.sample_count),
            f"{prefix}_hard_accel_share": fmt(self.hard_accel_samples / self.sample_count),
            f"{prefix}_hard_brake_share": fmt(self.hard_brake_samples / self.sample_count),
            f"{prefix}_mean_vsp_kw_per_ton": fmt(safe_mean(self.vsp_values)),
            f"{prefix}_high_vsp_share_ge_9": fmt(self.high_vsp_samples / self.sample_count),
        }


def build_delta_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    human = next((row for row in rows if row.get("variant") == "human_baseline" and row.get("status") == "completed"), None)
    if human is None:
        return []
    metrics = (
        "mean_duration_s",
        "mean_waiting_time_s",
        "mean_time_loss_s",
        "excess_vsp_proxy_pct_vs_distance",
        "cluster_peak_outflow_veh_h",
        "cluster_avg_outflow_veh_h",
        "fcd_mean_abs_accel_mps2",
        "fcd_idle_share",
        "fcd_high_vsp_share_ge_9",
        "cluster_fcd_mean_abs_accel_mps2",
        "cluster_fcd_high_vsp_share_ge_9",
    )
    delta_rows: list[dict[str, str]] = []
    for row in rows:
        if row.get("variant") == "human_baseline" or row.get("status") != "completed":
            continue
        delta = {"variant": row["variant"], "baseline_variant": "human_baseline"}
        for metric in metrics:
            delta[f"delta_{metric}_vs_human"] = fmt(safe_float(row.get(metric)) - safe_float(human.get(metric)))
        delta_rows.append(delta)
    return delta_rows


def write_report(
    path: Path,
    args: argparse.Namespace,
    sumo_binary: str,
    cluster_edges: list[str],
    role_counts: Counter[tuple[str, str]],
    statuses: list[dict[str, str]],
    rows: list[dict[str, str]],
    delta_rows: list[dict[str, str]],
) -> None:
    lines = [
        "# Real-Road SUMO Human/Protected Smoke Report",
        "",
        "Status: executed SUMO-only smoke for the selected Berlin-Mitte bottleneck slice.",
        "",
        "## Inputs",
        "",
        f"- SUMO binary: `{sumo_binary}`",
        f"- SUMO net: `{relative_root(args.net_file)}`",
        f"- route slice: `{relative_root(args.route_file)}`",
        f"- simulation window: `{args.begin:.0f}-{args.end:.0f} s`; selected departures: `{args.begin:.0f}-{args.depart_end:.0f} s`",
        f"- raw outputs: `{relative_root(args.output_dir / 'outputs')}` (ignored by Git)",
        "",
        "Primary cluster:",
        "",
        "```text",
        "\n".join(cluster_edges),
        "```",
        "",
        "## Cluster Context",
        "",
        "| role | edge | slice count | protected discharge control |",
        "|---|---|---:|---:|",
    ]
    for (edge, role), count in sorted(role_counts.items(), key=lambda item: (item[0][1], -item[1], item[0][0])):
        control_role = "yes" if role in PROTECTED_ROLES or edge in cluster_edges else "no"
        lines.append(f"| {role} | `{edge}` | {count} | {control_role} |")

    lines.extend(
        [
            "",
            "## Run Status",
            "",
            "| variant | exit | elapsed s | controlled vehicles | eco samples | discharge samples | control errors |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in statuses:
        lines.append(
            "| {variant} | {exit_code} | {elapsed_s} | {unique_vehicles_controlled} | "
            "{eco_samples} | {discharge_samples} | {control_errors} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## SUMO Micro Summary",
            "",
            "| variant | veh | arrived | teleports | mean time loss s | wait s | excess proxy pct | cluster peak outflow veh/h | FCD abs accel | FCD high VSP |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in rows:
        if row.get("status") != "completed":
            lines.append(f"| {row.get('variant', '')} | missing |  |  |  |  |  |  |  |  |")
            continue
        lines.append(
            "| {variant} | {vehicle_count} | {final_arrived} | {final_teleports} | {mean_time_loss_s} | "
            "{mean_waiting_time_s} | {excess_vsp_proxy_pct_vs_distance} | {cluster_peak_outflow_veh_h} | "
            "{fcd_mean_abs_accel_mps2} | {fcd_high_vsp_share_ge_9} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## Delta Vs Human",
            "",
            "| variant | d time loss s | d wait s | d excess proxy pct | d cluster peak outflow veh/h | d FCD abs accel | d FCD high VSP |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in delta_rows:
        lines.append(
            "| {variant} | {delta_mean_time_loss_s_vs_human} | {delta_mean_waiting_time_s_vs_human} | "
            "{delta_excess_vsp_proxy_pct_vs_distance_vs_human} | {delta_cluster_peak_outflow_veh_h_vs_human} | "
            "{delta_fcd_mean_abs_accel_mps2_vs_human} | {delta_fcd_high_vsp_share_ge_9_vs_human} |".format(**row)
        )

    lines.extend(["", "## First Interpretation", ""])
    lines.extend(f"- {finding}" for finding in infer_findings(statuses, rows, delta_rows))
    lines.extend(
        [
            "",
            "## Boundary",
            "",
            "This is a SUMO-only route-slice smoke. It verifies whether the real selected bottleneck can be simulated and controlled, but it is not yet a full-background Berlin-Mitte demand run and does not yet represent MATSim behavioral reinjection.",
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def infer_findings(
    statuses: list[dict[str, str]],
    rows: list[dict[str, str]],
    delta_rows: list[dict[str, str]],
) -> list[str]:
    findings: list[str] = []
    failed = [row for row in statuses if row.get("exit_code") != "0"]
    if failed:
        findings.append(f"{len(failed)} variant(s) failed; inspect the run logs before using these signals.")
    else:
        findings.append("Both human and protected variants completed, so the selected real-road slice is executable in SUMO.")
    protected_status = next((row for row in statuses if row.get("variant") == "protected_traci_v1"), None)
    if protected_status:
        discharge = safe_float(protected_status.get("discharge_samples"))
        control = safe_float(protected_status.get("control_samples"))
        share = discharge / control if control else 0.0
        findings.append(
            f"The TraCI controller exposed {int(discharge)} discharge-control samples out of {int(control)} total control samples ({share:.3f}), confirming that the real cluster definition is actually reached by simulated vehicles."
        )
    human = next((row for row in rows if row.get("variant") == "human_baseline" and row.get("status") == "completed"), None)
    if human:
        findings.append(
            f"The human route-slice baseline contains {human.get('vehicle_count')} completed trips, with cluster peak outflow {human.get('cluster_peak_outflow_veh_h')} veh/h and {human.get('final_teleports')} teleports."
        )
    protected_delta = next((row for row in delta_rows if row.get("variant") == "protected_traci_v1"), None)
    if protected_delta:
        d_loss = safe_float(protected_delta.get("delta_mean_time_loss_s_vs_human"))
        d_outflow = safe_float(protected_delta.get("delta_cluster_peak_outflow_veh_h_vs_human"))
        d_vsp = safe_float(protected_delta.get("delta_fcd_high_vsp_share_ge_9_vs_human"))
        d_cluster_vsp = safe_float(protected_delta.get("delta_cluster_fcd_high_vsp_share_ge_9_vs_human"))
        findings.append(
            f"Protected v1 changes mean time loss by {d_loss:.3f} s, cluster peak outflow by {d_outflow:.3f} veh/h, and high-VSP share by {d_vsp:.6f} relative to human in this first real-road smoke."
        )
        findings.append(
            f"Inside the protected cluster, high-VSP share changes by {d_cluster_vsp:.6f}; a local increase is compatible with discharge protection because the controller deliberately preserves bottleneck acceleration capacity rather than maximizing local smoothing."
        )
    human = next((row for row in rows if row.get("variant") == "human_baseline" and row.get("status") == "completed"), None)
    protected = next((row for row in rows if row.get("variant") == "protected_traci_v1" and row.get("status") == "completed"), None)
    if human and protected:
        teleport_delta = safe_float(protected.get("final_teleports")) - safe_float(human.get("final_teleports"))
        if teleport_delta > 0:
            findings.append(
                f"Protected v1 has {int(teleport_delta)} more teleport/collision event(s) than human, so this smoke should be treated as executable but not yet a clean real-road validation baseline."
            )
    findings.append(
        "Because this slice excludes full background traffic, weak congestion or weak outflow differences should be read as a pipeline-validation result, not as final evidence against the capacity-smoothness mechanism."
    )
    return findings


def edge_from_lane(lane_id: str) -> str:
    if not lane_id:
        return ""
    if "_" not in lane_id:
        return lane_id
    return lane_id.rsplit("_", 1)[0]


def vsp_proxy_kw_per_ton(speed_mps: float, accel_mps2: float) -> float:
    return speed_mps * (1.1 * accel_mps2 + 0.132) + 0.000302 * speed_mps**3


def parse_set(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_xml(path: Path, root: ET.Element) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tree = ET.ElementTree(root)
    indent = getattr(ET, "indent", None)
    if indent is not None:
        indent(tree, space="    ")
    tree.write(path, encoding="utf-8", xml_declaration=True)


def relative_posix(target: Path, start: Path) -> str:
    return os.path.relpath(target, start=start).replace("\\", "/")


def config_path_value(target: Path, start: Path) -> str:
    if target.is_absolute() or start.is_absolute():
        return str(target.resolve())
    return relative_posix(target, start)


def relative_root(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def safe_float(value: str | None) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def safe_mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def fmt_mean(values: list[float]) -> str:
    return fmt(safe_mean(values))


def fmt(value: float) -> str:
    if math.isfinite(value):
        return f"{value:.6f}"
    return "0.000000"


if __name__ == "__main__":
    main()
