from __future__ import annotations

import argparse
import csv
import subprocess
import time
from pathlib import Path

import run_open_berlin_b123_primary_correction as primary
import run_open_berlin_b3_time_windowed_feedback as tw
from run_open_berlin_b3_primary_propagation_pilot import classify_direction


OUTPUT_ROOT = tw.OUTPUT_ROOT
VARIANTS = primary.VARIANTS
CHANNELS = {
    "B1": "route_choice_only",
    "B2": "route_plus_departure_time",
    "B3": "route_departure_time_mode_choice",
}
PRIMARY_STRATEGY = "protected_static_weaker"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strategy", default="protected_static_weaker")
    parser.add_argument("--iterations", type=int, default=3)
    parser.add_argument("--variant", choices=[*VARIANTS, "all"], default="all")
    parser.add_argument("--correction-source-variant", choices=VARIANTS, default="B3")
    parser.add_argument("--min-factor", type=float, default=0.5)
    parser.add_argument("--max-factor", type=float, default=1.5)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--summarize-only", action="store_true")
    args = parser.parse_args()

    selected_variants = list(VARIANTS) if args.variant == "all" else [args.variant]
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    log_dir = OUTPUT_ROOT / "runner_logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    primary.validate_inputs()
    primary.compile_wrapper(log_dir)

    network_root = primary.load_network(primary.BASE_NETWORK)
    link_index = {link.attrib["id"]: link for link in network_root.findall("./links/link")}
    strategy_row = primary.load_strategy_row(args.strategy)
    event_rows = tw.build_time_windowed_events(
        link_index=link_index,
        strategy=args.strategy,
        correction_source_variant=args.correction_source_variant,
        min_factor=args.min_factor,
        max_factor=args.max_factor,
    )
    change_events = (
        OUTPUT_ROOT
        / "network_change_events"
        / f"open_berlin_{args.strategy}_{args.correction_source_variant.lower()}_network_change_events.xml"
    )
    tw.write_network_change_events(change_events, event_rows)
    suffix = strategy_suffix(args.strategy)
    prefix = f"open_berlin_b123_time_windowed_attribution_{args.iterations}it{suffix}"
    report_path = OUTPUT_ROOT / f"OPEN_BERLIN_B123_TIME_WINDOWED_ATTRIBUTION_{args.iterations}IT{suffix.upper()}_REPORT.md"
    primary.write_csv(OUTPUT_ROOT / f"{prefix}_event_summary.csv", event_rows)

    statuses: list[dict[str, str]] = []
    city_rows: list[dict[str, str]] = []
    for variant in selected_variants:
        baseline_status = ensure_baseline_status(
            variant=variant,
            strategy=args.strategy,
            iterations=args.iterations,
            log_dir=log_dir,
            force=args.force,
            summarize_only=args.summarize_only,
        )
        corrected_status = ensure_corrected_status(
            variant=variant,
            strategy=args.strategy,
            iterations=args.iterations,
            change_events=change_events,
            log_dir=log_dir,
            force=args.force,
            summarize_only=args.summarize_only,
        )
        statuses.extend([baseline_status, corrected_status])
        if baseline_status["exit_code"] == "0" and corrected_status["exit_code"] == "0":
            row = compare_city_proxy(
                variant=variant,
                strategy=args.strategy,
                iterations=args.iterations,
                baseline_dir=Path(baseline_status["output_dir"]),
                corrected_dir=Path(corrected_status["output_dir"]),
            )
            if row:
                city_rows.append(row)

    increment_rows = build_increment_rows(city_rows)
    primary.write_csv(OUTPUT_ROOT / f"{prefix}_status.csv", statuses)
    primary.write_csv(OUTPUT_ROOT / f"{prefix}_city_proxy.csv", city_rows)
    primary.write_csv(OUTPUT_ROOT / f"{prefix}_increments.csv", increment_rows)
    write_report(
        path=report_path,
        strategy_row=strategy_row,
        statuses=statuses,
        city_rows=city_rows,
        increment_rows=increment_rows,
        iterations=args.iterations,
        change_events=change_events,
    )

    print(f"wrote={report_path}")
    for row in statuses:
        print(
            f"{row['behavior_variant']} {row['run_label']} exit={row['exit_code']} "
            f"elapsed={row['elapsed_s']} output={row['output_dir']}"
        )
    failed = [row for row in statuses if row["exit_code"] != "0"]
    if failed:
        raise SystemExit(f"{len(failed)} Open Berlin time-windowed attribution runs failed.")


def strategy_suffix(strategy: str) -> str:
    return "" if strategy == PRIMARY_STRATEGY else f"_{strategy}"


def ensure_baseline_status(
    variant: str,
    strategy: str,
    iterations: int,
    log_dir: Path,
    force: bool,
    summarize_only: bool,
) -> dict[str, str]:
    status_path = OUTPUT_ROOT / f"open_berlin_{variant.lower()}_time_windowed_baseline_{iterations}it_status.csv"
    output_dir = OUTPUT_ROOT / f"{variant}_{iterations}it_uncorrected_baseline"
    if not force:
        existing = load_status(status_path)
        if existing:
            existing["strategy_key"] = strategy
            return existing
        if primary.find_trips_file(output_dir):
            status = synthesize_existing_status(
                variant=variant,
                run_label="uncorrected_baseline",
                strategy=strategy,
                iterations=iterations,
                output_dir=output_dir,
                network=primary.BASE_NETWORK,
                change_events=None,
                input_source="existing_time_windowed_attribution_uncorrected_baseline",
            )
            primary.write_csv(status_path, [status])
            return status
        shared_baseline = primary.OUTPUT_ROOT / f"{variant}_{iterations}it_uncorrected_baseline"
        if primary.find_trips_file(shared_baseline):
            status = synthesize_existing_status(
                variant=variant,
                run_label="uncorrected_baseline",
                strategy=strategy,
                iterations=iterations,
                output_dir=shared_baseline,
                network=primary.BASE_NETWORK,
                change_events=None,
                input_source="existing_static_primary_uncorrected_baseline",
            )
            primary.write_csv(status_path, [status])
            return status
    if summarize_only:
        raise SystemExit(f"Missing baseline status/output for {variant} {iterations}it: {status_path}")

    status = run_baseline_variant(variant, strategy, iterations, log_dir)
    primary.write_csv(status_path, [status])
    return status


def ensure_corrected_status(
    variant: str,
    strategy: str,
    iterations: int,
    change_events: Path,
    log_dir: Path,
    force: bool,
    summarize_only: bool,
) -> dict[str, str]:
    status_path = (
        OUTPUT_ROOT
        / f"open_berlin_{variant.lower()}_time_windowed_feedback_{iterations}it{strategy_suffix(strategy)}_status.csv"
    )
    output_dir = OUTPUT_ROOT / f"{variant}_{iterations}it_time_windowed_{strategy}"
    if not force:
        existing = load_status(status_path)
        if existing:
            return existing
        if primary.find_trips_file(output_dir):
            status = synthesize_existing_status(
                variant=variant,
                run_label=f"time_windowed_{strategy}",
                strategy=strategy,
                iterations=iterations,
                output_dir=output_dir,
                network=primary.BASE_NETWORK,
                change_events=change_events,
                input_source="existing_time_windowed_feedback",
            )
            primary.write_csv(status_path, [status])
            return status
    if summarize_only:
        raise SystemExit(f"Missing corrected status/output for {variant} {iterations}it: {status_path}")

    status = tw.run_time_windowed_variant(
        variant=variant,
        strategy=strategy,
        iterations=iterations,
        change_events=change_events,
        log_dir=log_dir,
    )
    primary.write_csv(status_path, [status])
    return status


def run_baseline_variant(variant: str, strategy: str, iterations: int, log_dir: Path) -> dict[str, str]:
    output_dir = OUTPUT_ROOT / f"{variant}_{iterations}it_uncorrected_baseline"
    local_inputs = {
        "network.inputNetworkFile": primary.BASE_NETWORK,
        **primary.BASE_LOCAL_INPUTS,
    }
    local_overrides = [f"--config:{key}={value.as_posix()}" for key, value in local_inputs.items()]
    config_overrides = [f"--config:{key}={value}" for key, value in primary.CONFIG_OVERRIDES.items()]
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
            "--1pct",
            "--iterations",
            str(iterations),
            "--output",
            str(output_dir),
            "--post-processing",
            "disabled",
            *local_overrides,
            *config_overrides,
            "run",
        ],
        cwd=primary.REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    elapsed = time.monotonic() - start
    log_file = log_dir / f"{variant}_{iterations}it_uncorrected_baseline.log"
    log_file.write_text(result.stdout + ("\nSTDERR:\n" + result.stderr if result.stderr else ""), encoding="utf-8")
    output_config = primary.find_output_config(output_dir)
    return {
        "behavior_variant": variant,
        "run_label": "uncorrected_baseline",
        "strategy_key": strategy,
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
        "time_variant_network_in_config": str(tw.config_has_time_variant_network(output_config)).lower(),
        "input_source": "local_phase2_smoke_outputs_uncorrected_network",
    }


def synthesize_existing_status(
    variant: str,
    run_label: str,
    strategy: str,
    iterations: int,
    output_dir: Path,
    network: Path,
    change_events: Path | None,
    input_source: str,
) -> dict[str, str]:
    output_config = primary.find_output_config(output_dir)
    return {
        "behavior_variant": variant,
        "run_label": run_label,
        "strategy_key": strategy,
        "iterations": str(iterations),
        "exit_code": "0",
        "elapsed_s": "0.000",
        "output_dir": str(output_dir),
        "log_file": "",
        "output_config_found": str(bool(output_config)).lower(),
        "network": str(network.relative_to(primary.ROOT)).replace("\\", "/"),
        "base_network_in_config": str(primary.config_mentions_path(output_config, network)).lower(),
        "change_events": str(change_events.relative_to(primary.ROOT)).replace("\\", "/") if change_events else "",
        "change_events_in_config": str(primary.config_mentions_path(output_config, change_events)).lower()
        if change_events
        else "false",
        "time_variant_network_in_config": str(tw.config_has_time_variant_network(output_config)).lower(),
        "input_source": input_source,
    }


def compare_city_proxy(
    variant: str,
    strategy: str,
    iterations: int,
    baseline_dir: Path,
    corrected_dir: Path,
) -> dict[str, str]:
    if not primary.find_trips_file(baseline_dir) or not primary.find_trips_file(corrected_dir):
        return {}
    baseline = primary.summarize_matsim_city_proxy(baseline_dir)
    corrected = primary.summarize_matsim_city_proxy(corrected_dir)
    micro_delta_pct = float(primary.load_strategy_row(strategy)["route_slice_delta_CO2_pct_vs_human"])
    city_delta_pct = (float(corrected["tailpipe_proxy_g"]) - float(baseline["tailpipe_proxy_g"])) / float(
        baseline["tailpipe_proxy_g"]
    ) * 100.0
    amf = city_delta_pct / micro_delta_pct if micro_delta_pct else 0.0
    return {
        "behavior_variant": variant,
        "behavior_channel": CHANNELS[variant],
        "strategy_key": strategy,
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


def build_increment_rows(city_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    by_variant = {row["behavior_variant"]: row for row in city_rows}
    if not all(variant in by_variant for variant in VARIANTS):
        return []
    increments = [
        ("route_only_component", None, "B1"),
        ("departure_time_increment", "B1", "B2"),
        ("mode_choice_increment", "B2", "B3"),
        ("full_b3_response", None, "B3"),
    ]
    out = []
    for component, lower, upper in increments:
        upper_row = by_variant[upper]
        lower_row = by_variant[lower] if lower else None
        out.append(
            {
                "component": component,
                "from_variant": lower or "zero",
                "to_variant": upper,
                "delta_tailpipe_proxy_pct_increment": primary.fmt(
                    primary.fnum(upper_row["delta_tailpipe_proxy_pct"])
                    - (primary.fnum(lower_row["delta_tailpipe_proxy_pct"]) if lower_row else 0.0)
                ),
                "delta_car_trip_count_increment": primary.fmt(
                    primary.fnum(upper_row["delta_car_trip_count"])
                    - (primary.fnum(lower_row["delta_car_trip_count"]) if lower_row else 0.0),
                    digits=0,
                ),
                "delta_car_distance_km_increment": primary.fmt(
                    primary.fnum(upper_row["delta_car_distance_km_total"])
                    - (primary.fnum(lower_row["delta_car_distance_km_total"]) if lower_row else 0.0)
                ),
                "interpretation": interpretation(component),
            }
        )
    return out


def write_report(
    path: Path,
    strategy_row: dict[str, str],
    statuses: list[dict[str, str]],
    city_rows: list[dict[str, str]],
    increment_rows: list[dict[str, str]],
    iterations: int,
    change_events: Path,
) -> None:
    passed = all(row["exit_code"] == "0" for row in statuses)
    lines = [
        f"# Open Berlin B1/B2/B3 Time-Windowed Attribution {iterations}it",
        "",
        f"Status: {'passed' if passed else 'needs review'}.",
        "",
        "## Purpose",
        "",
        "This run extends the Open Berlin dynamic feedback operator from the B3 pilot to the B1/B2/B3 behavior-attribution ladder. It uses MATSim-native `networkChangeEvents`, preserving the one-minute SUMO-derived speed and capacity signal instead of compressing it into one static all-day network correction.",
        "",
        "## Input",
        "",
        f"- strategy: `{strategy_row['strategy_key']}` / `{strategy_row['strategy_label']}`",
        f"- route-slice direct CO2 delta: `{strategy_row['route_slice_delta_CO2_pct_vs_human']}%`",
        f"- micro-region direct CO2 delta: `{strategy_row['micro_region_delta_CO2_pct_vs_human']}%`",
        f"- change-events file: `{change_events.relative_to(primary.ROOT).as_posix()}`",
        "",
        "## Variant Results",
        "",
        "| variant | behavior channel | city proxy delta % | AMF proxy | car trips | car-km % | direction |",
        "|---|---|---:|---:|---:|---:|---|",
    ]
    for row in sorted(city_rows, key=lambda item: item["behavior_variant"]):
        lines.append(
            "| {behavior_variant} | {behavior_channel} | {delta_tailpipe_proxy_pct} | "
            "{real_road_amf_pct_proxy} | {delta_car_trip_count} | {delta_car_distance_pct} | "
            "{cross_scale_direction} |".format(**row)
        )
    if increment_rows:
        lines.extend(
            [
                "",
                "## Incremental Attribution",
                "",
                "| component | increment in city proxy % | increment in car trips | increment in car-km | interpretation |",
                "|---|---:|---:|---:|---|",
            ]
        )
        for row in increment_rows:
            lines.append(
                "| {component} | {delta_tailpipe_proxy_pct_increment} | {delta_car_trip_count_increment} | "
                "{delta_car_distance_km_increment} | {interpretation} |".format(**row)
            )

    if iterations < 20:
        interpretation_text = (
            "This is a short dynamic-feedback attribution pilot. It is designed to identify whether the sign-changing "
            "channel appears under a time-windowed operator before spending the runtime on 20-iteration dynamic runs. "
            "It should not replace the final converged real-road AMF."
        )
    else:
        interpretation_text = (
            "This run is closer to a real-road AMF result because it allows longer behavioral adaptation, but it remains "
            "single-seed and should still be checked against robustness inputs."
        )
    if iterations >= 20 and len(city_rows) == 1 and city_rows[0]["behavior_variant"] == "B3":
        next_step = (
            "Compare this B3 long-adaptation result against the other strict-pass micro-benefit inputs. "
            "Run dynamic B1/B2 20it only if the manuscript needs a long-adaptation attribution ladder."
        )
    else:
        next_step = (
            "If the B1/B2/B3 pattern materially differs from the static-correction attribution, prioritize a "
            "20-iteration dynamic B3 check and then complete dynamic B1/B2 only if needed for the main text."
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            interpretation_text,
            "",
            "## Next Step",
            "",
            next_step,
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def interpretation(component: str) -> str:
    if component == "route_only_component":
        return "Route choice component under the time-windowed feedback operator."
    if component == "departure_time_increment":
        return "Additional change after allowing departure-time mutation."
    if component == "mode_choice_increment":
        return "Additional change after allowing subtour mode choice."
    if component == "full_b3_response":
        return "Full route, departure-time, and mode-choice response."
    return ""


def load_status(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    return rows[0] if rows else {}


if __name__ == "__main__":
    main()
