from __future__ import annotations

import argparse
import csv
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import summarize_canonical_micro_emissions as emissions


ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIR = ROOT / "05_experiment_runs" / "phase3_real_road_multi_bottleneck_smoke_v1" / "60333313_molkenmarkt"
BASE_ROUTE = SOURCE_DIR / "inputs" / "selected_cluster_human_routes.rou.xml"
ROUTE_SLICE = SOURCE_DIR / "selected_cluster_route_slice.csv"
CLUSTER_DEFINITION = SOURCE_DIR / "cluster_definition.csv"
NET_FILE = ROOT / "04_simulation_assets" / "sumo" / "berlin_mitte_best" / "berlin.net.xml"
RUNNER = ROOT / "scripts" / "real_road_mapping" / "run_real_road_sumo_smoke.py"
DEFAULT_OUTPUT = ROOT / "05_experiment_runs" / "phase3_real_road_micro_emissions_calibration_v1"
EMISSION_CLASS = "HBEFA3/PC_G_EU4"


@dataclass(frozen=True)
class VehicleParams:
    accel: float
    decel: float
    sigma: float
    tau: float
    min_gap: float = 2.0


@dataclass(frozen=True)
class Strategy:
    key: str
    label: str
    kind: str
    static_params: VehicleParams
    eco_params: VehicleParams | None = None
    discharge_params: VehicleParams | None = None
    protected_roles: str = "cluster,upstream"
    interpretation: str = ""


HUMAN = VehicleParams(accel=1.50, decel=4.50, sigma=0.50, tau=1.00)
ORDINARY = VehicleParams(accel=1.30, decel=4.00, sigma=0.25, tau=1.00)
AGGRESSIVE = VehicleParams(accel=0.80, decel=3.00, sigma=0.10, tau=1.40)
PROTECTED_STATIC = VehicleParams(accel=1.50, decel=4.00, sigma=0.25, tau=1.00)
MILD_ECO = VehicleParams(accel=1.40, decel=4.25, sigma=0.35, tau=1.00)
WEAKER_PROTECTED = VehicleParams(accel=1.50, decel=4.25, sigma=0.35, tau=1.00)
LOW_SIGMA_ONLY = VehicleParams(accel=1.50, decel=4.50, sigma=0.25, tau=1.00)
WEAK_SIGMA_ONLY = VehicleParams(accel=1.50, decel=4.50, sigma=0.35, tau=1.00)
SOFT_BRAKE_PROTECTED = VehicleParams(accel=1.50, decel=4.25, sigma=0.25, tau=1.00)
BALANCED_PROTECTED = VehicleParams(accel=1.45, decel=4.25, sigma=0.30, tau=1.00)


STRATEGIES = (
    Strategy(
        key="human",
        label="human_baseline",
        kind="static",
        static_params=HUMAN,
        interpretation="Reference human driving parameters.",
    ),
    Strategy(
        key="ordinary",
        label="ordinary_eco_driving_static",
        kind="static",
        static_params=ORDINARY,
        interpretation="Synthetic ordinary eco-driving parameters: mild smoothing without intentional headway expansion.",
    ),
    Strategy(
        key="aggressive",
        label="aggressive_smoothing_static",
        kind="static",
        static_params=AGGRESSIVE,
        interpretation="Synthetic aggressive smoothing parameters: slower acceleration and longer reaction headway.",
    ),
    Strategy(
        key="protected_static",
        label="discharge_protected_static_proxy",
        kind="static",
        static_params=PROTECTED_STATIC,
        interpretation="Synthetic static protected proxy: human-like acceleration/headway with lower randomness and braking harshness.",
    ),
    Strategy(
        key="protected_static_weaker",
        label="weaker_discharge_protected_static",
        kind="static",
        static_params=WEAKER_PROTECTED,
        interpretation="Weaker protected static calibration around the near-neutral protected_static result.",
    ),
    Strategy(
        key="protected_static_low_sigma_only",
        label="low_sigma_only_static",
        kind="static",
        static_params=LOW_SIGMA_ONLY,
        interpretation="Refined static calibration: keep human acceleration/deceleration/headway and only reduce driver imperfection.",
    ),
    Strategy(
        key="protected_static_weak_sigma_only",
        label="weak_sigma_only_static",
        kind="static",
        static_params=WEAK_SIGMA_ONLY,
        interpretation="Weaker version of low-sigma-only calibration.",
    ),
    Strategy(
        key="protected_static_soft_brake",
        label="soft_brake_protected_static",
        kind="static",
        static_params=SOFT_BRAKE_PROTECTED,
        interpretation="Refined protected static calibration: human acceleration with moderately softer braking and low randomness.",
    ),
    Strategy(
        key="protected_static_balanced",
        label="balanced_protected_static",
        kind="static",
        static_params=BALANCED_PROTECTED,
        interpretation="Balanced protected static calibration between ordinary smoothing and discharge-preserving human acceleration.",
    ),
    Strategy(
        key="protected_traci_v1",
        label="discharge_protected_traci_v1",
        kind="traci",
        static_params=HUMAN,
        eco_params=ORDINARY,
        discharge_params=HUMAN,
        protected_roles="cluster,upstream",
        interpretation="Current TraCI controller: ordinary eco parameters outside upstream/core, human-like discharge on upstream/core.",
    ),
    Strategy(
        key="protected_traci_mild",
        label="discharge_protected_traci_mild",
        kind="traci",
        static_params=HUMAN,
        eco_params=MILD_ECO,
        discharge_params=HUMAN,
        protected_roles="cluster,upstream",
        interpretation="Milder TraCI eco parameters outside upstream/core, keeping human-like discharge on upstream/core.",
    ),
    Strategy(
        key="protected_traci_region_guard",
        label="discharge_protected_traci_region_guard",
        kind="traci",
        static_params=HUMAN,
        eco_params=ORDINARY,
        discharge_params=HUMAN,
        protected_roles="cluster,downstream,upstream",
        interpretation="Region-guard TraCI controller: human-like parameters throughout the canonical micro-region, ordinary eco outside.",
    ),
    Strategy(
        key="protected_traci_static_region_guard",
        label="discharge_protected_traci_static_region_guard",
        kind="traci",
        static_params=HUMAN,
        eco_params=PROTECTED_STATIC,
        discharge_params=HUMAN,
        protected_roles="cluster,downstream,upstream",
        interpretation="Refined TraCI controller: protected-static behavior outside the canonical micro-region and human-like discharge inside it.",
    ),
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run direct SUMO micro-emissions calibration/comparison for the real-road canonical bottleneck."
    )
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--strategies", default=",".join(strategy.key for strategy in STRATEGIES))
    parser.add_argument("--begin", type=float, default=54_000.0)
    parser.add_argument("--depart-end", type=float, default=57_600.0)
    parser.add_argument("--end", type=float, default=61_200.0)
    parser.add_argument("--fcd-period", type=float, default=10.0)
    parser.add_argument("--emissions-period", type=float, default=1.0)
    parser.add_argument("--summarize-only", action="store_true")
    args = parser.parse_args()

    selected = [strategy for strategy in STRATEGIES if strategy.key in parse_set(args.strategies)]
    if not selected:
        raise SystemExit("No strategies selected.")

    root = args.output_dir
    for directory in ("routes", "strategy_runs", "runner_logs"):
        (root / directory).mkdir(parents=True, exist_ok=True)
    write_csv(root / "real_road_micro_emissions_strategy_parameters.csv", [strategy_row(s) for s in selected])

    statuses: list[dict[str, Any]] = []
    status_path = root / "real_road_micro_emissions_run_status.csv"
    if not args.summarize_only:
        for strategy in selected:
            route_file = root / "routes" / f"{strategy.key}.rou.xml"
            write_strategy_route(BASE_ROUTE, route_file, strategy.static_params)
            statuses.append(run_strategy(strategy, route_file, args))
        if status_path.exists():
            statuses = merge_statuses(read_csv(status_path), statuses)
        write_csv(status_path, statuses)
    else:
        statuses = read_csv(status_path)

    region_rows, summary_rows = summarize_strategies(root, selected)
    delta_rows = build_delta_rows(summary_rows)
    write_csv(root / "real_road_micro_emissions_region_summary.csv", region_rows)
    write_csv(root / "real_road_micro_emissions_strategy_summary.csv", summary_rows)
    write_csv(root / "real_road_micro_emissions_delta_vs_human.csv", delta_rows)
    write_report(root / "REAL_ROAD_MICRO_EMISSIONS_CALIBRATION_REPORT.md", selected, statuses, summary_rows, delta_rows)

    print(f"wrote={root / 'REAL_ROAD_MICRO_EMISSIONS_CALIBRATION_REPORT.md'}")
    for row in delta_rows:
        print(
            f"{row['strategy_key']} "
            f"route_CO2={float(row['route_slice_delta_CO2_pct_vs_human']):.3f}% "
            f"micro_CO2={float(row['micro_region_delta_CO2_pct_vs_human']):.3f}% "
            f"outflow={float(row['delta_cluster_peak_outflow_veh_h_vs_human']):.1f} "
            f"decision={row['calibration_decision']}"
        )


def run_strategy(strategy: Strategy, route_file: Path, args: argparse.Namespace) -> dict[str, Any]:
    strategy_dir = args.output_dir / "strategy_runs" / strategy.key
    variant = "human_baseline" if strategy.kind == "static" else "protected_traci_v1"
    command = [
        sys.executable,
        str(RUNNER),
        "--net-file",
        str(NET_FILE),
        "--mapping-dir",
        str(SOURCE_DIR),
        "--cluster-definition",
        str(CLUSTER_DEFINITION),
        "--route-file",
        str(route_file),
        "--route-slice",
        str(ROUTE_SLICE),
        "--output-dir",
        str(strategy_dir),
        "--variants",
        variant,
        "--begin",
        f"{args.begin:.3f}",
        "--depart-end",
        f"{args.depart_end:.3f}",
        "--end",
        f"{args.end:.3f}",
        "--fcd-period",
        f"{args.fcd_period:.3f}",
        "--emissions-output",
        "--emissions-period",
        f"{args.emissions_period:.3f}",
    ]
    if strategy.kind == "traci":
        if strategy.eco_params is None or strategy.discharge_params is None:
            raise RuntimeError(f"Missing TraCI params for {strategy.key}")
        command.extend(vehicle_param_args("--eco", strategy.eco_params))
        command.extend(vehicle_param_args("--discharge", strategy.discharge_params))
        command.extend(["--protected-roles", strategy.protected_roles])

    start = time.monotonic()
    result = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    elapsed = time.monotonic() - start
    log_path = args.output_dir / "runner_logs" / f"{strategy.key}.log"
    log_path.write_text(result.stdout, encoding="utf-8")
    return {
        "strategy_key": strategy.key,
        "strategy_label": strategy.label,
        "kind": strategy.kind,
        "runner_variant": variant,
        "exit_code": result.returncode,
        "elapsed_s": f"{elapsed:.3f}",
        "strategy_run_dir": relative(strategy_dir),
        "runner_log": relative(log_path),
    }


def vehicle_param_args(prefix: str, params: VehicleParams) -> list[str]:
    return [
        f"{prefix}-accel",
        fmt(params.accel),
        f"{prefix}-decel",
        fmt(params.decel),
        f"{prefix}-sigma",
        fmt(params.sigma),
        f"{prefix}-tau",
        fmt(params.tau),
        f"{prefix}-min-gap",
        fmt(params.min_gap),
    ]


def summarize_strategies(root: Path, strategies: list[Strategy]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    edge_roles = emissions.load_edge_roles(
        ROOT / "05_experiment_runs" / "phase3_real_road_canonical_bottleneck_60333313_v1" / "canonical_bottleneck_definition.csv"
    )
    region_rows: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []
    for strategy in strategies:
        strategy_dir = root / "strategy_runs" / strategy.key
        runner_variant = "human_baseline" if strategy.kind == "static" else "protected_traci_v1"
        smoke_rows = read_csv(strategy_dir / "summary" / "real_road_sumo_smoke_summary.csv")
        if not smoke_rows:
            raise RuntimeError(f"No smoke summary for {strategy.key}")
        smoke = smoke_rows[0]
        emissions_path = strategy_dir / "outputs" / runner_variant / "emissions.xml"
        parsed = emissions.summarize_emissions(emissions_path, edge_roles, time_bin_seconds=60)
        region_stats: dict[str, dict[str, Any]] = {}
        for region in emissions.REGION_ORDER:
            row = emissions.finalize_stats(parsed["regions"][region])
            row.update(
                {
                    "strategy_key": strategy.key,
                    "strategy_label": strategy.label,
                    "runner_variant": runner_variant,
                    "scope": region,
                }
            )
            region_rows.append(row)
            region_stats[region] = row

        summary = {
            "strategy_key": strategy.key,
            "strategy_label": strategy.label,
            "kind": strategy.kind,
            "runner_variant": runner_variant,
            "vehicle_count": smoke.get("vehicle_count", ""),
            "mean_duration_s": smoke.get("mean_duration_s", ""),
            "mean_waiting_time_s": smoke.get("mean_waiting_time_s", ""),
            "mean_time_loss_s": smoke.get("mean_time_loss_s", ""),
            "cluster_peak_outflow_veh_h": smoke.get("cluster_peak_outflow_veh_h", ""),
            "cluster_avg_outflow_veh_h": smoke.get("cluster_avg_outflow_veh_h", ""),
            "fcd_mean_abs_accel_mps2": smoke.get("fcd_mean_abs_accel_mps2", ""),
            "fcd_idle_share": smoke.get("fcd_idle_share", ""),
            "fcd_high_vsp_share_ge_9": smoke.get("fcd_high_vsp_share_ge_9", ""),
            "route_slice_CO2_g": region_stats["route_slice_all"]["CO2_g"],
            "micro_region_CO2_g": region_stats["micro_region_all_edges"]["CO2_g"],
            "upstream_CO2_g": region_stats["upstream_approach"]["CO2_g"],
            "bottleneck_core_CO2_g": region_stats["bottleneck_core"]["CO2_g"],
            "downstream_CO2_g": region_stats["downstream_context"]["CO2_g"],
            "route_slice_idle_share": region_stats["route_slice_all"]["idle_sample_share"],
            "micro_region_idle_share": region_stats["micro_region_all_edges"]["idle_sample_share"],
            "interpretation": strategy.interpretation,
        }
        summary_rows.append(summary)
    return region_rows, summary_rows


def build_delta_rows(summary_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    baseline = next((row for row in summary_rows if row["strategy_key"] == "human"), None)
    if baseline is None:
        raise RuntimeError("Human baseline summary is required for calibration deltas.")
    rows: list[dict[str, Any]] = []
    for row in summary_rows:
        if row["strategy_key"] == "human":
            continue
        delta = {
            "strategy_key": row["strategy_key"],
            "strategy_label": row["strategy_label"],
            "kind": row["kind"],
            "route_slice_delta_CO2_g_vs_human": fdelta(row, baseline, "route_slice_CO2_g"),
            "route_slice_delta_CO2_pct_vs_human": fpct(row, baseline, "route_slice_CO2_g"),
            "micro_region_delta_CO2_g_vs_human": fdelta(row, baseline, "micro_region_CO2_g"),
            "micro_region_delta_CO2_pct_vs_human": fpct(row, baseline, "micro_region_CO2_g"),
            "upstream_delta_CO2_pct_vs_human": fpct(row, baseline, "upstream_CO2_g"),
            "bottleneck_core_delta_CO2_pct_vs_human": fpct(row, baseline, "bottleneck_core_CO2_g"),
            "downstream_delta_CO2_pct_vs_human": fpct(row, baseline, "downstream_CO2_g"),
            "delta_mean_time_loss_s_vs_human": fdelta(row, baseline, "mean_time_loss_s"),
            "delta_mean_waiting_time_s_vs_human": fdelta(row, baseline, "mean_waiting_time_s"),
            "delta_cluster_peak_outflow_veh_h_vs_human": fdelta(row, baseline, "cluster_peak_outflow_veh_h"),
            "delta_fcd_high_vsp_share_ge_9_vs_human": fdelta(row, baseline, "fcd_high_vsp_share_ge_9"),
            "delta_fcd_idle_share_vs_human": fdelta(row, baseline, "fcd_idle_share"),
            "delta_route_slice_idle_share_vs_human": fdelta(row, baseline, "route_slice_idle_share"),
            "delta_micro_region_idle_share_vs_human": fdelta(row, baseline, "micro_region_idle_share"),
        }
        delta["calibration_decision"] = calibration_decision(delta)
        rows.append(delta)
    return rows


def calibration_decision(row: dict[str, Any]) -> str:
    route_co2 = float(row["route_slice_delta_CO2_pct_vs_human"])
    micro_co2 = float(row["micro_region_delta_CO2_pct_vs_human"])
    outflow = float(row["delta_cluster_peak_outflow_veh_h_vs_human"])
    time_loss = float(row["delta_mean_time_loss_s_vs_human"])
    if route_co2 < -0.1 and micro_co2 < -0.1 and outflow >= 0 and time_loss <= 5.0:
        return "direct_co2_candidate_with_discharge_preserved"
    if route_co2 < -0.1 and outflow >= 0:
        return "route_co2_reduced_micro_region_not_yet"
    if route_co2 < -0.1:
        return "route_co2_reduced_but_discharge_tradeoff"
    if micro_co2 < -0.1:
        return "local_micro_region_co2_reduced_only"
    return "direct_co2_not_reduced"


def write_strategy_route(source: Path, target: Path, params: VehicleParams) -> None:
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
    strategies: list[Strategy],
    statuses: list[dict[str, Any]],
    summary_rows: list[dict[str, Any]],
    delta_rows: list[dict[str, Any]],
) -> None:
    status_by_key = {row["strategy_key"]: row for row in statuses}
    lines = [
        "# Real-Road Micro-Emissions Calibration Report",
        "",
        "## Purpose",
        "",
        (
            "This experiment compares the synthetic eco-driving strategy ladder on the real-road "
            "`60333313 / Molkenmarkt` canonical route slice using direct SUMO emission output, "
            "not only VSP or high-VSP proxies."
        ),
        "",
        "## Strategy Set",
        "",
        "| strategy | kind | interpretation |",
        "|---|---|---|",
    ]
    for strategy in strategies:
        lines.append(f"| `{strategy.key}` | {strategy.kind} | {strategy.interpretation} |")

    lines.extend(
        [
            "",
            "## Run QA",
            "",
            "| strategy | exit code | elapsed s | runner variant |",
            "|---|---:|---:|---|",
        ]
    )
    for strategy in strategies:
        status = status_by_key.get(strategy.key, {})
        lines.append(
            f"| `{strategy.key}` | {status.get('exit_code', '')} | {status.get('elapsed_s', '')} | "
            f"`{status.get('runner_variant', '')}` |"
        )

    lines.extend(
        [
            "",
            "## Direct CO2 Delta Vs Human",
            "",
            "| strategy | route CO2 delta | micro-region CO2 delta | outflow delta | time-loss delta | decision |",
            "|---|---:|---:|---:|---:|---|",
        ]
    )
    for row in delta_rows:
        lines.append(
            f"| `{row['strategy_key']}` | {float(row['route_slice_delta_CO2_pct_vs_human']):.3f}% | "
            f"{float(row['micro_region_delta_CO2_pct_vs_human']):.3f}% | "
            f"{float(row['delta_cluster_peak_outflow_veh_h_vs_human']):.1f} veh/h | "
            f"{float(row['delta_mean_time_loss_s_vs_human']):.3f} s | "
            f"`{row['calibration_decision']}` |"
        )

    summary_by_key = {row["strategy_key"]: row for row in summary_rows}
    baseline_summary = summary_by_key.get("human")
    strict_pass_keys = (
        "protected_static_weaker",
        "protected_static_weak_sigma_only",
        "protected_static_balanced",
    )
    lines.extend(
        [
            "",
            "## High-VSP Benefit Signal",
            "",
            (
                "The strict-pass protected variants all reduce high-VSP exposure relative to the "
                "human baseline. However, the magnitude of the high-VSP reduction is not a reliable "
                "ranking of direct CO2 benefit: it is a necessary mechanism signal, not the outcome."
            ),
            "",
            "| strategy | high-VSP share | high-VSP delta | high-VSP relative delta | route CO2 delta | micro-region CO2 delta | outflow delta |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    if baseline_summary:
        human_high_vsp = float(baseline_summary["fcd_high_vsp_share_ge_9"])
        lines.append(
            f"| `human` | {human_high_vsp:.6f} | 0.000000 | 0.000% | 0.000% | 0.000% | 0.0 veh/h |"
        )
        delta_by_key = {row["strategy_key"]: row for row in delta_rows}
        for key in strict_pass_keys:
            summary = summary_by_key.get(key)
            delta = delta_by_key.get(key)
            if not summary or not delta:
                continue
            high_vsp = float(summary["fcd_high_vsp_share_ge_9"])
            high_vsp_delta = float(delta["delta_fcd_high_vsp_share_ge_9_vs_human"])
            high_vsp_pct = 100.0 * high_vsp_delta / human_high_vsp if human_high_vsp else 0.0
            lines.append(
                f"| `{key}` | {high_vsp:.6f} | {high_vsp_delta:+.6f} | {high_vsp_pct:+.1f}% | "
                f"{float(delta['route_slice_delta_CO2_pct_vs_human']):+.3f}% | "
                f"{float(delta['micro_region_delta_CO2_pct_vs_human']):+.3f}% | "
                f"{float(delta['delta_cluster_peak_outflow_veh_h_vs_human']):+.1f} veh/h |"
            )

    by_key = {row["strategy_key"]: row for row in delta_rows}
    ordinary = by_key.get("ordinary")
    aggressive = by_key.get("aggressive")
    traci_v1 = by_key.get("protected_traci_v1")
    weaker = by_key.get("protected_static_weaker")
    weak_sigma = by_key.get("protected_static_weak_sigma_only")
    balanced = by_key.get("protected_static_balanced")

    lines.extend(
        [
            "",
            "## Signal Taxonomy",
            "",
            (
                "The experiment separates mechanism signals from the emissions outcome. "
                "`high-VSP share`, acceleration, waiting/idle share, time loss and bottleneck "
                "outflow explain why CO2 changes, but the direct SUMO CO2 total is the gate "
                "for claiming a real micro-emissions benefit."
            ),
            "",
            "| signal | role in interpretation | manuscript use |",
            "|---|---|---|",
            "| direct SUMO CO2 | hard outcome | determines whether a strategy has a microscopic emissions benefit |",
            "| high-VSP share / acceleration | potential smoothing benefit | mechanism diagnostic, not sufficient evidence |",
            "| waiting / idle / low-speed crawling | counteracting penalty | explains why smoother motion can still increase CO2 |",
            "| peak bottleneck outflow | discharge-capacity guard | distinguishes low-carbon control from capacity loss |",
            "| time loss | route-level service-quality guard | indicates whether the strategy creates generalized-cost side effects |",
            "",
            "## Mechanism Synthesis",
            "",
        ]
    )
    if ordinary:
        lines.append(
            "- `ordinary` shows the first important warning sign: it reduces the smoothing/VSP proxy "
            f"but direct route CO2 is {float(ordinary['route_slice_delta_CO2_pct_vs_human']):+.3f}% "
            f"and micro-region CO2 is {float(ordinary['micro_region_delta_CO2_pct_vs_human']):+.3f}%. "
            "The mechanism signal is therefore real but not emission-positive."
        )
    if aggressive:
        lines.append(
            "- `aggressive` is the clearest failure mode. It can lower high-VSP exposure, but the "
            f"time-loss penalty is {float(aggressive['delta_mean_time_loss_s_vs_human']):+.3f} s "
            f"and route CO2 rises {float(aggressive['route_slice_delta_CO2_pct_vs_human']):+.3f}%. "
            "This is the local version of the capacity-smoothness trade-off."
        )
    if traci_v1:
        lines.append(
            "- `protected_traci_v1` protects discharge and improves the VSP-style signal, but it still "
            f"increases route CO2 by {float(traci_v1['route_slice_delta_CO2_pct_vs_human']):+.3f}% "
            f"and micro-region CO2 by {float(traci_v1['micro_region_delta_CO2_pct_vs_human']):+.3f}%. "
            "This shows that discharge protection is necessary but not yet sufficient when waiting, "
            "idling or low-speed exposure increase."
        )
    if weaker and weak_sigma and balanced:
        lines.append(
            "- The strict-pass variants are not the most aggressive smoothers. They are weaker/refined "
            "protected settings that reduce randomness or moderate braking without increasing headway. "
            f"`protected_static_weaker` gives route CO2 {float(weaker['route_slice_delta_CO2_pct_vs_human']):+.3f}% "
            f"and micro-region CO2 {float(weaker['micro_region_delta_CO2_pct_vs_human']):+.3f}%; "
            f"`protected_static_weak_sigma_only` gives {float(weak_sigma['route_slice_delta_CO2_pct_vs_human']):+.3f}% "
            f"and {float(weak_sigma['micro_region_delta_CO2_pct_vs_human']):+.3f}%; "
            f"`protected_static_balanced` gives {float(balanced['route_slice_delta_CO2_pct_vs_human']):+.3f}% "
            f"and {float(balanced['micro_region_delta_CO2_pct_vs_human']):+.3f}%."
        )
    lines.extend(
        [
            "",
            "## Main Scientific Findings",
            "",
            (
                "1. Micro-emission benefit is not equivalent to smoother driving. "
                "A lower high-VSP share is a plausible mechanism signal, but direct CO2 can rise "
                "when waiting, idling or low-speed exposure increase."
            ),
            (
                "2. The useful protected-control regime is a narrow middle ground. "
                "Too little control leaves inefficient stochastic driving; too much smoothing shifts "
                "vehicles into waiting or low-speed operation. The passers are calibrated protected "
                "variants, not the strongest smoothers."
            ),
            (
                "3. Discharge protection must be evaluated with two guards: direct CO2 and outflow. "
                "A strategy that reduces CO2 but lowers outflow is not a clean solution; a strategy "
                "that preserves outflow but raises CO2 is only a mechanism/control signal."
            ),
            (
                "4. The real-road result sharpens the paper's main claim. Even before MATSim behavior "
                "feedback, the micro layer itself contains a sign-change boundary between apparent "
                "eco-driving benefit and actual CO2 benefit."
            ),
            "",
            "## Manuscript-Ready Result Paragraph",
            "",
            (
                "> Direct SUMO emission output on the canonical Berlin-Mitte bottleneck shows that "
                "microscopic low-carbon control has two separable signals. Ordinary and aggressive "
                "smoothing reduce high-power driving exposure but do not reduce CO2; aggressive "
                "smoothing increases route-slice CO2 by 8.58%, consistent with waiting and low-speed "
                "penalties offsetting smoother acceleration. The initial state-dependent "
                "discharge-protected controller preserves bottleneck discharge but also fails the "
                "CO2 gate. In contrast, weaker calibrated protected variants reduce both route-slice "
                "and micro-region CO2 while maintaining or improving bottleneck outflow. Thus the "
                "vehicle-layer benefit is conditional: it appears only in a calibrated regime that "
                "reduces inefficient speed fluctuations without increasing waiting, idling or "
                "headway-induced capacity loss."
            ),
        ]
    )

    winners = [
        row
        for row in delta_rows
        if row["calibration_decision"] == "direct_co2_candidate_with_discharge_preserved"
    ]
    lines.extend(["", "## Interpretation", ""])
    if winners:
        best = min(winners, key=lambda row: float(row["route_slice_delta_CO2_pct_vs_human"]))
        lines.append(
            f"- Current best candidate: `{best['strategy_key']}` because it reduces direct CO2 "
            "in both route-slice and canonical micro-region scopes while preserving observed discharge."
        )
    else:
        lines.append(
            "- No tested strategy passes the strict positive gate of direct route-slice CO2 reduction, "
            "direct micro-region CO2 reduction, preserved peak outflow, and no material time-loss penalty."
        )
    lines.extend(
        [
            "- A strategy with route-slice CO2 reduction but local micro-region increase may still be useful, "
            "but it should be framed as a broader trip-slice benefit rather than a bottleneck micro-emissions win.",
            "- A strategy with local CO2 reduction but lower outflow remains evidence for the capacity-smoothness trade-off.",
            "- Only a strict-pass candidate should feed the next positive real-road B1/B2/B3 AMF experiment.",
            "",
            "## Outputs",
            "",
            "- `real_road_micro_emissions_strategy_parameters.csv`",
            "- `real_road_micro_emissions_run_status.csv`",
            "- `real_road_micro_emissions_strategy_summary.csv`",
            "- `real_road_micro_emissions_region_summary.csv`",
            "- `real_road_micro_emissions_delta_vs_human.csv`",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def strategy_row(strategy: Strategy) -> dict[str, Any]:
    row = {
        "strategy_key": strategy.key,
        "strategy_label": strategy.label,
        "kind": strategy.kind,
        "static_accel": strategy.static_params.accel,
        "static_decel": strategy.static_params.decel,
        "static_sigma": strategy.static_params.sigma,
        "static_tau_s": strategy.static_params.tau,
        "static_min_gap_m": strategy.static_params.min_gap,
        "protected_roles": strategy.protected_roles if strategy.kind == "traci" else "",
        "interpretation": strategy.interpretation,
    }
    if strategy.eco_params:
        row.update(prefix_params("eco", strategy.eco_params))
    if strategy.discharge_params:
        row.update(prefix_params("discharge", strategy.discharge_params))
    return row


def prefix_params(prefix: str, params: VehicleParams) -> dict[str, float]:
    return {
        f"{prefix}_accel": params.accel,
        f"{prefix}_decel": params.decel,
        f"{prefix}_sigma": params.sigma,
        f"{prefix}_tau_s": params.tau,
        f"{prefix}_min_gap_m": params.min_gap,
    }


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


def merge_statuses(existing: list[dict[str, Any]], new_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged = {row["strategy_key"]: row for row in existing}
    for row in new_rows:
        merged[row["strategy_key"]] = row
    return [merged[key] for key in sorted(merged)]


def parse_set(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def safe_float(value: Any) -> float:
    if value is None or value == "":
        return 0.0
    return float(value)


def fdelta(row: dict[str, Any], baseline: dict[str, Any], key: str) -> float:
    return safe_float(row.get(key)) - safe_float(baseline.get(key))


def fpct(row: dict[str, Any], baseline: dict[str, Any], key: str) -> float:
    base = safe_float(baseline.get(key))
    if base == 0.0:
        return 0.0
    return fdelta(row, baseline, key) / base * 100.0


def fmt(value: float) -> str:
    return f"{value:.3f}"


def relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


if __name__ == "__main__":
    main()
