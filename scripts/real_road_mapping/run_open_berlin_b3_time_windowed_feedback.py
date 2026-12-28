from __future__ import annotations

import argparse
import csv
import statistics
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import run_open_berlin_b123_primary_correction as primary
from run_open_berlin_b3_primary_propagation_pilot import classify_direction


OUTPUT_ROOT = primary.ROOT / "05_experiment_runs" / "phase3_real_road_b123_time_windowed_feedback_v1"
EVENTS_NS = "http://www.matsim.org/files/dtd"
XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"


def main() -> None:
    global OUTPUT_ROOT

    parser = argparse.ArgumentParser()
    parser.add_argument("--strategy", default="protected_static_weaker")
    parser.add_argument("--iterations", type=int, default=0)
    parser.add_argument("--variant", choices=primary.VARIANTS, default="B3")
    parser.add_argument("--correction-source-variant", choices=primary.VARIANTS, default="B3")
    parser.add_argument("--min-factor", type=float, default=0.5)
    parser.add_argument("--max-factor", type=float, default=1.5)
    parser.add_argument("--input-root", type=Path, default=primary.AMF_INPUT_ROOT)
    parser.add_argument("--strategy-selection", type=Path)
    parser.add_argument("--correction-candidates", type=Path)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--baseline-only", action="store_true")
    parser.add_argument("--summarize-only", action="store_true")
    parser.add_argument("--run-tag", default="")
    parser.add_argument("--mode-choice-weight-scale", type=float, default=1.0)
    parser.add_argument(
        "--matsim-random-seed",
        type=int,
        help=(
            "Optional MATSim global random seed for boundary robustness sweeps. "
            "Passed through as --config:global.randomSeed."
        ),
    )
    parser.add_argument(
        "--car-mode-constant-offset",
        type=float,
        default=0.0,
        help=(
            "Utility offset added to the MATSim car mode constant in the Open Berlin wrapper. "
            "Negative values proxy parking/access/pricing generalized-cost support."
        ),
    )
    parser.add_argument(
        "--plans-file",
        type=Path,
        help="Optional MATSim population/plans file override, used for guarded deployment inputs.",
    )
    parser.add_argument(
        "--baseline-output-dir",
        type=Path,
        help="Optional uncorrected MATSim output directory to use for city-proxy comparison.",
    )
    parser.add_argument(
        "--route-slice-co2-delta-override",
        type=float,
        help=(
            "Optional route-slice CO2 delta to use for AMF/reporting. "
            "Use this when a strategy_key represents a weighted panel with multiple candidate rows."
        ),
    )
    parser.add_argument(
        "--micro-region-co2-delta-override",
        type=float,
        help=(
            "Optional micro-region CO2 delta to use in the report. "
            "This does not change the MATSim run, only the accounting denominator/metadata."
        ),
    )
    parser.add_argument(
        "--light-output",
        action="store_true",
        help=(
            "Disable large per-iteration events/snapshots/graphs for long behavior runs. "
            "Plans are still written because Open Berlin's VSP consistency checker aborts on writePlansInterval=0."
        ),
    )
    args = parser.parse_args()

    OUTPUT_ROOT = resolve_repo_path(args.output_root)
    primary.AMF_INPUT_ROOT = resolve_repo_path(args.input_root)
    primary.STRATEGY_SELECTION = resolve_repo_path(
        args.strategy_selection or primary.AMF_INPUT_ROOT / "real_road_amf_strategy_selection.csv"
    )
    primary.CORRECTION_CANDIDATES = resolve_repo_path(
        args.correction_candidates or primary.AMF_INPUT_ROOT / "real_road_amf_network_correction_candidates.csv"
    )

    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    log_dir = OUTPUT_ROOT / "runner_logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    primary.validate_inputs()
    primary.compile_wrapper(log_dir)

    if args.baseline_only:
        status = run_baseline_variant(
            variant=args.variant,
            strategy=args.strategy,
            iterations=args.iterations,
            log_dir=log_dir,
            light_output=args.light_output,
            run_tag=args.run_tag,
            mode_choice_weight_scale=args.mode_choice_weight_scale,
            matsim_random_seed=args.matsim_random_seed,
            car_mode_constant_offset=args.car_mode_constant_offset,
            plans_file=args.plans_file,
        )
        primary.write_csv(
            OUTPUT_ROOT / f"open_berlin_{args.variant.lower()}_time_windowed_baseline_{args.iterations}it_status.csv",
            [status],
        )
        print(
            f"{status['behavior_variant']} uncorrected_baseline exit={status['exit_code']} "
            f"elapsed={status['elapsed_s']} output={status['output_dir']}"
        )
        if status["exit_code"] != "0":
            raise SystemExit("Open Berlin baseline run failed.")
        return

    network_root = primary.load_network(primary.BASE_NETWORK)
    link_index = {link.attrib["id"]: link for link in network_root.findall("./links/link")}
    strategy_row = apply_micro_delta_overrides(
        primary.load_strategy_row(args.strategy),
        route_slice_delta=args.route_slice_co2_delta_override,
        micro_region_delta=args.micro_region_co2_delta_override,
    )
    event_rows = build_time_windowed_events(
        link_index=link_index,
        strategy=args.strategy,
        correction_source_variant=args.correction_source_variant,
        min_factor=args.min_factor,
        max_factor=args.max_factor,
    )
    change_events = (
        OUTPUT_ROOT
        / "network_change_events"
        / (
            f"open_berlin_{run_label(args.strategy, args.run_tag)}_"
            f"{args.correction_source_variant.lower()}_network_change_events.xml"
        )
    )
    write_network_change_events(change_events, event_rows)

    prefix = f"open_berlin_{args.variant.lower()}_time_windowed_feedback_{args.iterations}it"
    if args.run_tag:
        prefix = f"{prefix}_{safe_label(args.run_tag)}"
    primary.write_csv(OUTPUT_ROOT / f"{prefix}_event_summary.csv", event_rows)
    if args.summarize_only:
        output_dir = OUTPUT_ROOT / f"{args.variant}_{args.iterations}it_time_windowed_{run_label(args.strategy, args.run_tag)}"
        if not primary.find_trips_file(output_dir):
            raise SystemExit(f"Missing corrected trips output for summarize-only: {output_dir}")
        status = synthesize_existing_status(
            variant=args.variant,
            strategy=args.strategy,
            iterations=args.iterations,
            output_dir=output_dir,
            change_events=change_events,
            light_output=args.light_output,
            run_tag=args.run_tag,
            mode_choice_weight_scale=args.mode_choice_weight_scale,
            matsim_random_seed=args.matsim_random_seed,
            car_mode_constant_offset=args.car_mode_constant_offset,
            plans_file=args.plans_file,
        )
    else:
        status = run_time_windowed_variant(
            variant=args.variant,
            strategy=args.strategy,
            iterations=args.iterations,
            change_events=change_events,
            log_dir=log_dir,
            light_output=args.light_output,
            run_tag=args.run_tag,
            mode_choice_weight_scale=args.mode_choice_weight_scale,
            matsim_random_seed=args.matsim_random_seed,
            car_mode_constant_offset=args.car_mode_constant_offset,
            plans_file=args.plans_file,
        )

    strategy_settings = []
    city_rows = []
    if status["exit_code"] == "0":
        strategy_settings.extend(primary.extract_strategy_rows(args.variant, Path(status["output_dir"])))
        metric_row = compare_against_available_baseline(
            variant=args.variant,
            strategy=args.strategy,
            iterations=args.iterations,
            corrected_dir=Path(status["output_dir"]),
            run_tag=args.run_tag,
            mode_choice_weight_scale=args.mode_choice_weight_scale,
            matsim_random_seed=args.matsim_random_seed,
            car_mode_constant_offset=args.car_mode_constant_offset,
            baseline_output_dir=args.baseline_output_dir,
            micro_route_delta_pct=args.route_slice_co2_delta_override,
        )
        if metric_row:
            city_rows.append(metric_row)

    primary.write_csv(OUTPUT_ROOT / f"{prefix}_status.csv", [status])
    primary.write_csv(OUTPUT_ROOT / f"{prefix}_strategy_settings.csv", strategy_settings)
    primary.write_csv(OUTPUT_ROOT / f"{prefix}_city_proxy.csv", city_rows)
    report_stem = f"OPEN_BERLIN_{args.variant}_TIME_WINDOWED_FEEDBACK_{args.iterations}IT"
    if args.run_tag:
        report_stem = f"{report_stem}_{safe_label(args.run_tag).upper()}"
    report_path = OUTPUT_ROOT / f"{report_stem}_REPORT.md"
    write_report(
        path=report_path,
        strategy_row=strategy_row,
        event_rows=event_rows,
        status=status,
        city_rows=city_rows,
        change_events=change_events,
        iterations=args.iterations,
        variant=args.variant,
    )

    print(f"wrote={report_path}")
    print(
        f"{status['behavior_variant']} time_windowed_feedback exit={status['exit_code']} "
        f"elapsed={status['elapsed_s']} output={status['output_dir']}"
    )
    if status["exit_code"] != "0":
        raise SystemExit("Open Berlin time-windowed feedback run failed.")


def build_time_windowed_events(
    link_index: dict[str, ET.Element],
    strategy: str,
    correction_source_variant: str,
    min_factor: float,
    max_factor: float,
) -> list[dict[str, str]]:
    source_rows = [
        row
        for row in primary.read_csv(primary.CORRECTION_CANDIDATES)
        if row["strategy_key"] == strategy and row["target_behavior_variant"] == correction_source_variant
    ]
    if not source_rows:
        raise SystemExit(
            f"No correction candidate rows found for strategy={strategy}, "
            f"source_variant={correction_source_variant}"
        )

    grouped: dict[tuple[str, str, str], list[dict[str, str]]] = {}
    for row in source_rows:
        key = (row["matsim_anchor_link_id"], row["time_bin_begin_s"], row["time_bin_end_s"])
        grouped.setdefault(key, []).append(row)

    rows: list[dict[str, str]] = []
    for (link_id, begin_s, end_s), members in sorted(grouped.items(), key=lambda item: (float(item[0][1]), item[0][0])):
        link = link_index.get(link_id)
        if link is None:
            continue
        weights = [max(1.0, abs(primary.fnum(row["time_loss_correction_s"]))) for row in members]
        raw_speed_factor = primary.weighted_mean([primary.fnum(row["speed_factor_vs_human"]) for row in members], weights)
        raw_capacity_factor = primary.weighted_mean(
            [primary.fnum(row["capacity_multiplier_vs_human"]) for row in members], weights
        )
        speed_factor = primary.clamp(raw_speed_factor, min_factor, max_factor)
        capacity_factor = primary.clamp(raw_capacity_factor, min_factor, max_factor)
        base_freespeed = primary.fnum(link.attrib["freespeed"])
        base_capacity = primary.fnum(link.attrib["capacity"])
        rows.append(
            {
                "event_kind": "time_bin",
                "strategy_key": strategy,
                "source_behavior_variant": correction_source_variant,
                "matsim_link_id": link_id,
                "sumo_regions": ",".join(sorted({row["sumo_region_id"] for row in members})),
                "time_bin_begin_s": primary.fmt(primary.fnum(begin_s)),
                "time_bin_end_s": primary.fmt(primary.fnum(end_s)),
                "event_start_time": seconds_to_hhmmss(primary.fnum(begin_s)),
                "source_rows": str(len(members)),
                "aggregation": "abs_time_loss_weighted_time_bin",
                "base_freespeed_mps": primary.fmt(base_freespeed),
                "base_capacity_veh_h": primary.fmt(base_capacity),
                "raw_freespeed_factor": primary.fmt(raw_speed_factor),
                "raw_capacity_factor": primary.fmt(raw_capacity_factor),
                "applied_freespeed_factor": primary.fmt(speed_factor),
                "applied_capacity_factor": primary.fmt(capacity_factor),
                "event_freespeed_mps": primary.fmt(base_freespeed * speed_factor),
                "event_capacity_veh_h": primary.fmt(base_capacity * capacity_factor),
                "mean_time_loss_correction_s": primary.fmt(
                    statistics.fmean(primary.fnum(row["time_loss_correction_s"]) for row in members)
                ),
                "weighted_time_loss_correction_s": primary.fmt(
                    primary.weighted_mean([primary.fnum(row["time_loss_correction_s"]) for row in members], weights)
                ),
                "sum_micro_CO2_correction_g": primary.fmt(
                    sum(primary.fnum(row["micro_CO2_correction_g"]) for row in members)
                ),
                "mean_micro_CO2_correction_pct": primary.fmt(
                    statistics.fmean(primary.fnum(row["micro_CO2_correction_pct"]) for row in members)
                ),
            }
        )

    if not rows:
        raise SystemExit("Correction rows exist, but none of their MATSim anchor links were found in the network.")

    final_end_by_link: dict[str, float] = {}
    for row in rows:
        link_id = row["matsim_link_id"]
        final_end_by_link[link_id] = max(final_end_by_link.get(link_id, 0.0), primary.fnum(row["time_bin_end_s"]))
    for link_id, reset_s in sorted(final_end_by_link.items(), key=lambda item: (item[1], item[0])):
        link = link_index[link_id]
        base_freespeed = primary.fnum(link.attrib["freespeed"])
        base_capacity = primary.fnum(link.attrib["capacity"])
        rows.append(
            {
                "event_kind": "reset_to_base",
                "strategy_key": strategy,
                "source_behavior_variant": correction_source_variant,
                "matsim_link_id": link_id,
                "sumo_regions": "reset",
                "time_bin_begin_s": primary.fmt(reset_s),
                "time_bin_end_s": primary.fmt(reset_s),
                "event_start_time": seconds_to_hhmmss(reset_s),
                "source_rows": "0",
                "aggregation": "final_reset",
                "base_freespeed_mps": primary.fmt(base_freespeed),
                "base_capacity_veh_h": primary.fmt(base_capacity),
                "raw_freespeed_factor": "1.000000",
                "raw_capacity_factor": "1.000000",
                "applied_freespeed_factor": "1.000000",
                "applied_capacity_factor": "1.000000",
                "event_freespeed_mps": primary.fmt(base_freespeed),
                "event_capacity_veh_h": primary.fmt(base_capacity),
                "mean_time_loss_correction_s": "0.000000",
                "weighted_time_loss_correction_s": "0.000000",
                "sum_micro_CO2_correction_g": "0.000000",
                "mean_micro_CO2_correction_pct": "0.000000",
            }
        )
    return sorted(rows, key=lambda row: (primary.fnum(row["time_bin_begin_s"]), row["matsim_link_id"], row["event_kind"]))


def write_network_change_events(path: Path, event_rows: list[dict[str, str]]) -> None:
    ET.register_namespace("", EVENTS_NS)
    ET.register_namespace("xsi", XSI_NS)
    schema = primary.extract_local_network_change_events_schema_bundle(path.parent / "dtd")
    root = ET.Element(
        f"{{{EVENTS_NS}}}networkChangeEvents",
        {f"{{{XSI_NS}}}schemaLocation": f"{EVENTS_NS} {schema.resolve().as_uri()}"},
    )
    for row in event_rows:
        event = ET.SubElement(root, f"{{{EVENTS_NS}}}networkChangeEvent", {"startTime": row["event_start_time"]})
        ET.SubElement(event, f"{{{EVENTS_NS}}}link", {"refId": row["matsim_link_id"]})
        ET.SubElement(event, f"{{{EVENTS_NS}}}flowCapacity", {"type": "absolute", "value": row["event_capacity_veh_h"]})
        ET.SubElement(event, f"{{{EVENTS_NS}}}freespeed", {"type": "absolute", "value": row["event_freespeed_mps"]})
    ET.indent(root, space="  ")
    path.parent.mkdir(parents=True, exist_ok=True)
    tree = ET.ElementTree(root)
    tree.write(path, encoding="utf-8", xml_declaration=True)


def run_time_windowed_variant(
    variant: str,
    strategy: str,
    iterations: int,
    change_events: Path,
    log_dir: Path,
    light_output: bool = False,
    run_tag: str = "",
    mode_choice_weight_scale: float = 1.0,
    matsim_random_seed: int | None = None,
    car_mode_constant_offset: float = 0.0,
    plans_file: Path | None = None,
) -> dict[str, str]:
    label = run_label(strategy, run_tag)
    output_dir = OUTPUT_ROOT / f"{variant}_{iterations}it_time_windowed_{label}"
    local_inputs = primary.local_inputs_with_offline_vehicle_definitions(primary.BASE_NETWORK, OUTPUT_ROOT)
    apply_plans_override(local_inputs, plans_file)
    local_overrides = [f"--config:{key}={value.as_posix()}" for key, value in local_inputs.items()]
    dynamic_overrides = [
        "--config:network.timeVariantNetwork=true",
        f"--config:network.inputChangeEventsFile={change_events.as_posix()}",
    ]
    config_overrides = [f"--config:{key}={value}" for key, value in primary.CONFIG_OVERRIDES.items()]
    if matsim_random_seed is not None:
        config_overrides.append(f"--config:global.randomSeed={matsim_random_seed}")
    light_overrides = []
    if light_output:
        light_overrides = [
            "--config:controller.writeEventsInterval=0",
            "--config:controller.writeSnapshotsInterval=0",
            "--config:controller.createGraphsInterval=0",
        ]
    start = time.monotonic()
    result = subprocess.run(
        [
            str(primary.JAVA),
            "-Xmx8g",
            "-cp",
            f"{primary.CLASSES};{primary.JAR}",
            "OpenBerlinB123Scenario",
            "--behavior-variant",
            variant,
            "--mode-choice-weight-scale",
            str(mode_choice_weight_scale),
            "--car-mode-constant-offset",
            str(car_mode_constant_offset),
            "--1pct",
            "--iterations",
            str(iterations),
            "--output",
            str(output_dir),
            "--post-processing",
            "disabled",
            *local_overrides,
            *dynamic_overrides,
            *config_overrides,
            *light_overrides,
            "run",
        ],
        cwd=primary.REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    elapsed = time.monotonic() - start
    log_file = log_dir / f"{variant}_{iterations}it_time_windowed_{label}.log"
    log_file.write_text(result.stdout + ("\nSTDERR:\n" + result.stderr if result.stderr else ""), encoding="utf-8")
    output_config = primary.find_output_config(output_dir)
    return {
        "behavior_variant": variant,
        "run_label": f"time_windowed_{label}",
        "strategy_key": strategy,
        "run_tag": run_tag,
        "mode_choice_weight_scale": f"{mode_choice_weight_scale:.6f}",
        "matsim_random_seed": str(matsim_random_seed) if matsim_random_seed is not None else "",
        "car_mode_constant_offset": f"{car_mode_constant_offset:.6f}",
        "iterations": str(iterations),
        "exit_code": str(result.returncode),
        "elapsed_s": f"{elapsed:.3f}",
        "output_dir": str(output_dir),
        "log_file": str(log_file.relative_to(primary.ROOT)).replace("\\", "/"),
        "output_config_found": str(bool(output_config)).lower(),
        "network": str(primary.BASE_NETWORK.relative_to(primary.ROOT)).replace("\\", "/"),
        "base_network_in_config": str(primary.config_mentions_path(output_config, primary.BASE_NETWORK)).lower(),
        "change_events": str(change_events.relative_to(primary.ROOT)).replace("\\", "/"),
        "change_events_in_config": str(primary.config_mentions_path(output_config, change_events)).lower(),
        "time_variant_network_in_config": str(config_has_time_variant_network(output_config)).lower(),
        "input_source": "local_phase2_smoke_outputs_plus_time_windowed_sumo_network_change_events",
        "plans_file": rel_or_blank(local_inputs.get("plans.inputPlansFile")),
        "light_output": str(light_output).lower(),
    }


def run_baseline_variant(
    variant: str,
    strategy: str,
    iterations: int,
    log_dir: Path,
    light_output: bool = False,
    run_tag: str = "",
    mode_choice_weight_scale: float = 1.0,
    matsim_random_seed: int | None = None,
    car_mode_constant_offset: float = 0.0,
    plans_file: Path | None = None,
) -> dict[str, str]:
    label = run_label("uncorrected_baseline", run_tag)
    output_dir = OUTPUT_ROOT / f"{variant}_{iterations}it_{label}"
    local_inputs = primary.local_inputs_with_offline_vehicle_definitions(primary.BASE_NETWORK, OUTPUT_ROOT)
    apply_plans_override(local_inputs, plans_file)
    local_overrides = [f"--config:{key}={value.as_posix()}" for key, value in local_inputs.items()]
    config_overrides = [f"--config:{key}={value}" for key, value in primary.CONFIG_OVERRIDES.items()]
    if matsim_random_seed is not None:
        config_overrides.append(f"--config:global.randomSeed={matsim_random_seed}")
    light_overrides = []
    if light_output:
        light_overrides = [
            "--config:controller.writeEventsInterval=0",
            "--config:controller.writeSnapshotsInterval=0",
            "--config:controller.createGraphsInterval=0",
        ]
    start = time.monotonic()
    result = subprocess.run(
        [
            str(primary.JAVA),
            "-Xmx8g",
            "-cp",
            f"{primary.CLASSES};{primary.JAR}",
            "OpenBerlinB123Scenario",
            "--behavior-variant",
            variant,
            "--mode-choice-weight-scale",
            str(mode_choice_weight_scale),
            "--car-mode-constant-offset",
            str(car_mode_constant_offset),
            "--1pct",
            "--iterations",
            str(iterations),
            "--output",
            str(output_dir),
            "--post-processing",
            "disabled",
            *local_overrides,
            *config_overrides,
            *light_overrides,
            "run",
        ],
        cwd=primary.REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    elapsed = time.monotonic() - start
    log_file = log_dir / f"{variant}_{iterations}it_{label}.log"
    log_file.write_text(result.stdout + ("\nSTDERR:\n" + result.stderr if result.stderr else ""), encoding="utf-8")
    output_config = primary.find_output_config(output_dir)
    return {
        "behavior_variant": variant,
        "run_label": "uncorrected_baseline",
        "strategy_key": strategy,
        "run_tag": run_tag,
        "mode_choice_weight_scale": f"{mode_choice_weight_scale:.6f}",
        "matsim_random_seed": str(matsim_random_seed) if matsim_random_seed is not None else "",
        "car_mode_constant_offset": f"{car_mode_constant_offset:.6f}",
        "iterations": str(iterations),
        "exit_code": str(result.returncode),
        "elapsed_s": f"{elapsed:.3f}",
        "output_dir": str(output_dir),
        "log_file": str(log_file.relative_to(primary.ROOT)).replace("\\", "/"),
        "output_config_found": str(bool(output_config)).lower(),
        "network": str(primary.BASE_NETWORK.relative_to(primary.ROOT)).replace("\\", "/"),
        "base_network_in_config": str(primary.config_mentions_path(output_config, primary.BASE_NETWORK)).lower(),
        "change_events": "",
        "change_events_in_config": "false",
        "time_variant_network_in_config": str(config_has_time_variant_network(output_config)).lower(),
        "input_source": "local_phase2_smoke_outputs_uncorrected_network",
        "plans_file": rel_or_blank(local_inputs.get("plans.inputPlansFile")),
        "light_output": str(light_output).lower(),
    }


def synthesize_existing_status(
    variant: str,
    strategy: str,
    iterations: int,
    output_dir: Path,
    change_events: Path,
    light_output: bool = False,
    run_tag: str = "",
    mode_choice_weight_scale: float = 1.0,
    matsim_random_seed: int | None = None,
    car_mode_constant_offset: float = 0.0,
    plans_file: Path | None = None,
) -> dict[str, str]:
    output_config = primary.find_output_config(output_dir)
    return {
        "behavior_variant": variant,
        "run_label": f"time_windowed_{strategy}",
        "strategy_key": strategy,
        "run_tag": run_tag,
        "mode_choice_weight_scale": f"{mode_choice_weight_scale:.6f}",
        "matsim_random_seed": str(matsim_random_seed) if matsim_random_seed is not None else "",
        "car_mode_constant_offset": f"{car_mode_constant_offset:.6f}",
        "iterations": str(iterations),
        "exit_code": "0",
        "elapsed_s": "0.000",
        "output_dir": str(output_dir),
        "log_file": "",
        "output_config_found": str(bool(output_config)).lower(),
        "network": str(primary.BASE_NETWORK.relative_to(primary.ROOT)).replace("\\", "/"),
        "base_network_in_config": str(primary.config_mentions_path(output_config, primary.BASE_NETWORK)).lower(),
        "change_events": str(change_events.relative_to(primary.ROOT)).replace("\\", "/"),
        "change_events_in_config": str(primary.config_mentions_path(output_config, change_events)).lower(),
        "time_variant_network_in_config": str(config_has_time_variant_network(output_config)).lower(),
        "input_source": "existing_time_windowed_feedback",
        "plans_file": rel_or_blank(resolve_repo_path(plans_file)) if plans_file else "",
        "light_output": str(light_output).lower(),
    }


def compare_against_available_baseline(
    variant: str,
    strategy: str,
    iterations: int,
    corrected_dir: Path,
    run_tag: str = "",
    mode_choice_weight_scale: float = 1.0,
    matsim_random_seed: int | None = None,
    car_mode_constant_offset: float = 0.0,
    baseline_output_dir: Path | None = None,
    micro_route_delta_pct: float | None = None,
) -> dict[str, str]:
    baseline_candidates = [
        resolve_repo_path(baseline_output_dir) if baseline_output_dir else None,
        primary.BASELINE_WRAPPER_ROOT / f"{variant}_{iterations}it",
        OUTPUT_ROOT / f"{variant}_{iterations}it_uncorrected_baseline",
        primary.OUTPUT_ROOT / f"{variant}_{iterations}it_uncorrected_baseline",
    ]
    baseline_dir = next(
        (path for path in baseline_candidates if path is not None and path.exists() and primary.find_trips_file(path)),
        None,
    )
    if baseline_dir is None or not primary.find_trips_file(corrected_dir):
        return {}

    baseline = primary.summarize_matsim_city_proxy(baseline_dir)
    corrected = primary.summarize_matsim_city_proxy(corrected_dir)
    micro_delta_pct = (
        micro_route_delta_pct
        if micro_route_delta_pct is not None
        else float(primary.load_strategy_row(strategy)["route_slice_delta_CO2_pct_vs_human"])
    )
    city_delta_pct = (float(corrected["tailpipe_proxy_g"]) - float(baseline["tailpipe_proxy_g"])) / float(
        baseline["tailpipe_proxy_g"]
    ) * 100.0
    amf = city_delta_pct / micro_delta_pct if micro_delta_pct else 0.0
    return {
        "behavior_variant": variant,
        "strategy_key": strategy,
        "run_tag": run_tag,
        "mode_choice_weight_scale": f"{mode_choice_weight_scale:.6f}",
        "matsim_random_seed": str(matsim_random_seed) if matsim_random_seed is not None else "",
        "car_mode_constant_offset": f"{car_mode_constant_offset:.6f}",
        "iterations": str(iterations),
        "baseline_run_dir": str(baseline_dir.relative_to(primary.ROOT)).replace("\\", "/"),
        "corrected_run_dir": str(corrected_dir.relative_to(primary.ROOT)).replace("\\", "/"),
        **primary.prefixed("baseline", baseline),
        **primary.prefixed("corrected", corrected),
        "micro_route_slice_delta_CO2_pct_vs_human": primary.fmt(micro_delta_pct),
        "delta_tailpipe_proxy_g": primary.fmt(float(corrected["tailpipe_proxy_g"]) - float(baseline["tailpipe_proxy_g"])),
        "delta_tailpipe_proxy_pct": primary.fmt(city_delta_pct),
        "real_road_amf_pct_proxy": primary.fmt(amf),
        "delta_car_trip_count": primary.fmt(
            float(corrected["car_trip_count"]) - float(baseline["car_trip_count"]), digits=0
        ),
        "delta_car_trip_share": primary.fmt(float(corrected["car_trip_share"]) - float(baseline["car_trip_share"])),
        "delta_car_distance_km_total": primary.fmt(
            float(corrected["car_distance_km_total"]) - float(baseline["car_distance_km_total"])
        ),
        "delta_car_distance_pct": primary.pct(corrected["car_distance_km_total"], baseline["car_distance_km_total"]),
        "delta_mean_car_travel_time_s": primary.fmt(
            float(corrected["mean_car_travel_time_s"]) - float(baseline["mean_car_travel_time_s"])
        ),
        "delta_mean_car_wait_time_s": primary.fmt(
            float(corrected["mean_car_wait_time_s"]) - float(baseline["mean_car_wait_time_s"])
        ),
        "delta_mean_car_moving_excess_time_s": primary.fmt(
            float(corrected["mean_car_moving_excess_time_s"])
            - float(baseline["mean_car_moving_excess_time_s"])
        ),
        "cross_scale_direction": classify_direction(micro_delta_pct, city_delta_pct),
    }


def apply_micro_delta_overrides(
    strategy_row: dict[str, str],
    route_slice_delta: float | None = None,
    micro_region_delta: float | None = None,
) -> dict[str, str]:
    row = dict(strategy_row)
    if route_slice_delta is not None:
        row["route_slice_delta_CO2_pct_vs_human"] = primary.fmt(route_slice_delta)
    if micro_region_delta is not None:
        row["micro_region_delta_CO2_pct_vs_human"] = primary.fmt(micro_region_delta)
    return row


def write_report(
    path: Path,
    strategy_row: dict[str, str],
    event_rows: list[dict[str, str]],
    status: dict[str, str],
    city_rows: list[dict[str, str]],
    change_events: Path,
    iterations: int,
    variant: str,
) -> None:
    time_bin_rows = [row for row in event_rows if row["event_kind"] == "time_bin"]
    passed = (
        status["exit_code"] == "0"
        and status["change_events_in_config"] == "true"
        and status["time_variant_network_in_config"] == "true"
    )
    lines = [
        f"# Open Berlin {variant} Time-Windowed Feedback Report",
        "",
        f"Status: {'passed' if passed else 'needs review'}.",
        "",
        "## Purpose",
        "",
        "This run upgrades the Open Berlin feedback operator from a static network correction to MATSim-native time-dependent network change events. It uses the same SUMO-derived 60 s correction table as the static B1/B2/B3 runs, but preserves the temporal structure through `network.inputChangeEventsFile` and `network.timeVariantNetwork=true`.",
        "",
        "## Micro Input",
        "",
        f"- strategy: `{strategy_row['strategy_key']}` / `{strategy_label(strategy_row)}`",
        f"- route-slice direct CO2 delta: `{strategy_row['route_slice_delta_CO2_pct_vs_human']}%`",
        f"- micro-region direct CO2 delta: `{strategy_row['micro_region_delta_CO2_pct_vs_human']}%`",
        f"- change-events file: `{change_events.relative_to(primary.ROOT).as_posix()}`",
        f"- time-bin events: `{len(time_bin_rows)}` plus `{len(event_rows) - len(time_bin_rows)}` reset event(s)",
        "",
        "## Event Summary",
        "",
        "| link | begin-end s | freespeed factor | capacity factor | event freespeed | event capacity | regions |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    preview_rows = time_bin_rows[:8]
    for row in preview_rows:
        lines.append(
            "| {matsim_link_id} | {time_bin_begin_s}-{time_bin_end_s} | {applied_freespeed_factor} | "
            "{applied_capacity_factor} | {event_freespeed_mps} | {event_capacity_veh_h} | "
            "{sumo_regions} |".format(**row)
        )
    if len(time_bin_rows) > len(preview_rows):
        lines.append(f"| ... | ... | ... | ... | ... | ... | {len(time_bin_rows) - len(preview_rows)} more bins |")

    lines.extend(
        [
            "",
            "## Run Status",
            "",
            "| variant | iterations | seed | exit | elapsed s | mode-choice scale | car utility offset | change events in config | time variant network |",
            "|---|---:|---:|---:|---:|---:|---:|---|---|",
            "| {behavior_variant} | {iterations} | {matsim_random_seed} | {exit_code} | {elapsed_s} | {mode_choice_weight_scale} | {car_mode_constant_offset} | {change_events_in_config} | {time_variant_network_in_config} |".format(
                **status
            ),
        ]
    )

    if city_rows:
        lines.extend(
            [
                "",
                "## City Proxy Delta Against Available Uncorrected Baseline",
                "",
                "| variant | seed | delta tailpipe proxy % | AMF proxy | delta car trips | delta car-km % | direction |",
                "|---|---:|---:|---:|---:|---:|---|",
            ]
        )
        for row in city_rows:
            lines.append(
                "| {behavior_variant} | {matsim_random_seed} | {delta_tailpipe_proxy_pct} | {real_road_amf_pct_proxy} | "
                "{delta_car_trip_count} | {delta_car_distance_pct} | {cross_scale_direction} |".format(**row)
            )

    if iterations == 0:
        interpretation = (
            "This is a dynamic-feedback operator smoke. It verifies whether Open Berlin accepts the time-windowed "
            "SUMO signal as MATSim network change events and whether QSim can complete with those events. It is "
            "not yet a behavioral AMF result because no replanning iterations are allowed."
        )
    else:
        interpretation = (
            "This is a behavioral propagation pilot with a time-dependent feedback operator. It should be compared "
            "against the earlier static correction before treating either result as the real-road AMF baseline."
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            interpretation,
            "",
            "The scientific distinction is important: the earlier static correction asked whether the measured SUMO signal can be injected into Open Berlin at all; this operator preserves when the bottleneck signal occurs, so it is closer to spillback/capacity-aware coupling. The next decision is whether the dynamic operator changes the B3 sign or magnitude relative to the static B3 result.",
            "",
            "## Next Step",
            "",
            "If this smoke passes, run the same time-windowed operator with a small replanning budget, then repeat B1/B2/B3 only if the B3 pilot materially differs from the static correction.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def config_has_time_variant_network(config: Path | None) -> bool:
    if config is None:
        return False
    text = config.read_text(encoding="utf-8", errors="ignore")
    return 'name="timeVariantNetwork" value="true"' in text or "timeVariantNetwork=true" in text


def seconds_to_hhmmss(seconds: float) -> str:
    total = int(round(seconds))
    hours = total // 3600
    minutes = (total % 3600) // 60
    secs = total % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def strategy_label(strategy_row: dict[str, str]) -> str:
    return (
        strategy_row.get("strategy_label")
        or strategy_row.get("strategy_spec_key")
        or strategy_row.get("stage2_role")
        or strategy_row.get("amf_role")
        or strategy_row["strategy_key"]
    )


def safe_label(value: str) -> str:
    safe = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in value.strip())
    return safe.strip("_")


def run_label(strategy: str, tag: str) -> str:
    safe_tag = safe_label(tag)
    return f"{strategy}_{safe_tag}" if safe_tag else strategy


def apply_plans_override(local_inputs: dict[str, Path], plans_file: Path | None) -> None:
    if plans_file is None:
        return
    resolved = resolve_repo_path(plans_file)
    if not resolved.exists():
        raise SystemExit(f"Missing plans override: {resolved}")
    local_inputs["plans.inputPlansFile"] = resolved


def resolve_repo_path(path: Path) -> Path:
    return path if path.is_absolute() else primary.ROOT / path


def rel_or_blank(path: Path | None) -> str:
    if path is None:
        return ""
    try:
        return str(path.resolve().relative_to(primary.ROOT)).replace("\\", "/")
    except ValueError:
        return str(path)


if __name__ == "__main__":
    main()
