from __future__ import annotations

import argparse
import subprocess
import time
from pathlib import Path

import run_open_berlin_b123_primary_correction as primary


OUTPUT_ROOT = primary.OUTPUT_ROOT
DEFAULT_VARIANT = "B3"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strategy", default="protected_static_weaker")
    parser.add_argument("--iterations", type=int, default=3)
    parser.add_argument("--variant", choices=primary.VARIANTS, default=DEFAULT_VARIANT)
    parser.add_argument("--correction-source-variant", choices=primary.VARIANTS, default="B3")
    parser.add_argument("--min-factor", type=float, default=0.5)
    parser.add_argument("--max-factor", type=float, default=1.5)
    args = parser.parse_args()

    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    log_dir = OUTPUT_ROOT / "runner_logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    primary.validate_inputs()
    primary.compile_wrapper(log_dir)

    network_root = primary.load_network(primary.BASE_NETWORK)
    link_index = {link.attrib["id"]: link for link in network_root.findall("./links/link")}
    strategy_row = primary.load_strategy_row(args.strategy)
    correction_rows = primary.build_static_network_corrections(
        link_index=link_index,
        strategy=args.strategy,
        correction_source_variant=args.correction_source_variant,
        min_factor=args.min_factor,
        max_factor=args.max_factor,
    )

    corrected_network = (
        OUTPUT_ROOT
        / "corrected_networks"
        / f"open_berlin_{args.strategy}_static_correction_network.xml.gz"
    )
    primary.write_corrected_network(network_root, correction_rows, corrected_network)

    prefix = f"open_berlin_{args.variant.lower()}_primary_propagation_{args.iterations}it"
    primary.write_csv(OUTPUT_ROOT / f"{prefix}_network_correction_summary.csv", correction_rows)

    baseline_status = run_variant(
        variant=args.variant,
        run_label="uncorrected_baseline",
        strategy=args.strategy,
        iterations=args.iterations,
        network=primary.BASE_NETWORK,
        log_dir=log_dir,
        expected_network=primary.BASE_NETWORK,
        input_source="local_phase2_smoke_outputs_uncorrected_network",
    )
    corrected_status = run_variant(
        variant=args.variant,
        run_label=args.strategy,
        strategy=args.strategy,
        iterations=args.iterations,
        network=corrected_network,
        log_dir=log_dir,
        expected_network=corrected_network,
        input_source="local_phase2_smoke_outputs_plus_static_sumo_correction",
    )
    statuses = [baseline_status, corrected_status]

    strategy_settings = []
    for status in statuses:
        if status["exit_code"] == "0":
            strategy_settings.extend(
                primary.extract_strategy_rows(
                    f"{status['behavior_variant']}_{status['run_label']}",
                    Path(status["output_dir"]),
                )
            )

    city_rows = []
    if baseline_status["exit_code"] == "0" and corrected_status["exit_code"] == "0":
        city_rows.append(
            compare_city_proxy(
                variant=args.variant,
                strategy=args.strategy,
                iterations=args.iterations,
                baseline_dir=Path(baseline_status["output_dir"]),
                corrected_dir=Path(corrected_status["output_dir"]),
            )
        )

    primary.write_csv(OUTPUT_ROOT / f"{prefix}_status.csv", statuses)
    primary.write_csv(OUTPUT_ROOT / f"{prefix}_strategy_settings.csv", strategy_settings)
    primary.write_csv(OUTPUT_ROOT / f"{prefix}_city_proxy.csv", city_rows)
    write_report(
        path=OUTPUT_ROOT / f"OPEN_BERLIN_{args.variant}_PRIMARY_PROPAGATION_{args.iterations}IT_REPORT.md",
        strategy_row=strategy_row,
        correction_rows=correction_rows,
        statuses=statuses,
        city_rows=city_rows,
        iterations=args.iterations,
        variant=args.variant,
    )

    print(f"wrote={OUTPUT_ROOT / f'OPEN_BERLIN_{args.variant}_PRIMARY_PROPAGATION_{args.iterations}IT_REPORT.md'}")
    for status in statuses:
        print(
            f"{status['behavior_variant']} {status['run_label']} exit={status['exit_code']} "
            f"elapsed={status['elapsed_s']} output={status['output_dir']}"
        )
    failed = [row for row in statuses if row["exit_code"] != "0"]
    if failed:
        raise SystemExit(f"{len(failed)} Open Berlin propagation pilot runs failed.")


def run_variant(
    variant: str,
    run_label: str,
    strategy: str,
    iterations: int,
    network: Path,
    log_dir: Path,
    expected_network: Path,
    input_source: str,
) -> dict[str, str]:
    output_dir = OUTPUT_ROOT / f"{variant}_{iterations}it_{run_label}"
    local_inputs = {
        "network.inputNetworkFile": network,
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
    log_file = log_dir / f"{variant}_{iterations}it_{run_label}.log"
    log_file.write_text(result.stdout + ("\nSTDERR:\n" + result.stderr if result.stderr else ""), encoding="utf-8")
    output_config = primary.find_output_config(output_dir)
    return {
        "behavior_variant": variant,
        "run_label": run_label,
        "strategy_key": strategy,
        "iterations": str(iterations),
        "exit_code": str(result.returncode),
        "elapsed_s": f"{elapsed:.3f}",
        "output_dir": str(output_dir),
        "log_file": str(log_file.relative_to(primary.ROOT)).replace("\\", "/"),
        "output_config_found": str(bool(output_config)).lower(),
        "network": str(network.relative_to(primary.ROOT)).replace("\\", "/"),
        "expected_network_in_config": str(primary.config_mentions_path(output_config, expected_network)).lower(),
        "input_source": input_source,
    }


def compare_city_proxy(
    variant: str,
    strategy: str,
    iterations: int,
    baseline_dir: Path,
    corrected_dir: Path,
) -> dict[str, str]:
    baseline = primary.summarize_matsim_city_proxy(baseline_dir)
    corrected = primary.summarize_matsim_city_proxy(corrected_dir)
    micro_delta_pct = float(primary.load_strategy_row(strategy)["route_slice_delta_CO2_pct_vs_human"])
    city_delta_pct = (float(corrected["tailpipe_proxy_g"]) - float(baseline["tailpipe_proxy_g"])) / float(
        baseline["tailpipe_proxy_g"]
    ) * 100.0
    amf = city_delta_pct / micro_delta_pct if micro_delta_pct else 0.0
    return {
        "behavior_variant": variant,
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


def classify_direction(micro_delta_pct: float, city_delta_pct: float) -> str:
    if micro_delta_pct < 0 and city_delta_pct < 0:
        return "benefit_preserved"
    if micro_delta_pct < 0 and city_delta_pct == 0:
        return "benefit_neutralized"
    if micro_delta_pct < 0 and city_delta_pct > 0:
        return "benefit_reversed"
    if micro_delta_pct > 0 and city_delta_pct > 0:
        return "harm_preserved"
    if micro_delta_pct > 0 and city_delta_pct < 0:
        return "harm_mitigated_by_behavior"
    return "near_zero_or_unclassified"


def write_report(
    path: Path,
    strategy_row: dict[str, str],
    correction_rows: list[dict[str, str]],
    statuses: list[dict[str, str]],
    city_rows: list[dict[str, str]],
    iterations: int,
    variant: str,
) -> None:
    correction = correction_rows[0]
    passed = all(row["exit_code"] == "0" and row["expected_network_in_config"] == "true" for row in statuses)
    run_kind = "Primary Propagation Run" if iterations >= 20 else "Primary Propagation Pilot"
    if iterations >= 20:
        purpose = (
            f"This run compares an equal-iteration uncorrected baseline and corrected Open Berlin {variant} "
            "case after behavior replanning is allowed. It is a substantive real-road AMF propagation check "
            "for the primary strict-pass SUMO micro-benefit input."
        )
        interpretation = (
            f"This 20-iteration {variant} result is still not a final manuscript number because it uses a static "
            "compression of a time-windowed SUMO signal and only one stochastic realization. It is, however, "
            "part of the first real-road propagation attribution ladder and should be interpreted together "
            "with the matched B1/B2/B3 rows."
        )
    else:
        purpose = (
            "This pilot runs an equal-iteration uncorrected baseline and corrected Open Berlin case so the "
            "primary real-road SUMO micro-benefit can be interpreted after MATSim replanning begins."
        )
        interpretation = (
            f"This is a {iterations}-iteration pilot, not a converged manuscript result. It is the first "
            "real-road check with replanning enabled and should be used to decide whether the full "
            "20-iteration B3 run is worth executing before B1/B2 attribution."
        )
    lines = [
        f"# Open Berlin {variant} {run_kind}",
        "",
        f"Status: {'passed' if passed else 'needs review'}.",
        "",
        "## Purpose",
        "",
        purpose,
        "",
        "## Micro Input And Static Correction",
        "",
        f"- strategy: `{strategy_row['strategy_key']}` / `{strategy_row['strategy_label']}`",
        f"- route-slice direct CO2 delta: `{strategy_row['route_slice_delta_CO2_pct_vs_human']}%`",
        f"- anchor link: `{correction['matsim_link_id']}`",
        f"- applied freespeed factor: `{correction['applied_freespeed_factor']}`",
        f"- applied capacity factor: `{correction['applied_capacity_factor']}`",
        "",
        "## Run Status",
        "",
        "| run | variant | iterations | exit | elapsed s | network in config |",
        "|---|---|---:|---:|---:|---|",
    ]
    for row in statuses:
        lines.append(
            "| {run_label} | {behavior_variant} | {iterations} | {exit_code} | {elapsed_s} | "
            "{expected_network_in_config} |".format(**row)
        )
    if city_rows:
        row = city_rows[0]
        lines.extend(
            [
                "",
                "## City Response",
                "",
                "| metric | delta |",
                "|---|---:|",
                f"| city tailpipe proxy | `{row['delta_tailpipe_proxy_pct']}%` |",
                f"| car trips | `{row['delta_car_trip_count']}` |",
                f"| car-km | `{row['delta_car_distance_pct']}%` |",
                f"| mean car travel time | `{row['delta_mean_car_travel_time_s']} s` |",
                f"| AMF proxy | `{row['real_road_amf_pct_proxy']}` |",
                f"| classification | `{row['cross_scale_direction']}` |",
            ]
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            interpretation,
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
