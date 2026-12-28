from __future__ import annotations

import argparse
import csv
import gzip
import os
import re
import shutil
import statistics
import subprocess
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def resolve_java_executable() -> Path:
    candidates: list[Path] = []
    if os.environ.get("MATSIM_JAVA"):
        candidates.append(Path(os.environ["MATSIM_JAVA"]))
    if os.environ.get("JAVA_HOME"):
        suffix = "java.exe" if os.name == "nt" else "java"
        candidates.append(Path(os.environ["JAVA_HOME"]) / "bin" / suffix)
    suffix = "java.exe" if os.name == "nt" else "java"
    candidates.append(ROOT / "tools" / "jbr" / "bin" / suffix)
    candidates.append(Path(r"D:\PyCharm 2025.2.5\jbr\bin\java.exe"))
    path_java = shutil.which("java")
    if path_java:
        candidates.append(Path(path_java))
    for candidate in candidates:
        try:
            exists = candidate.exists()
        except OSError:
            continue
        if exists:
            return candidate
    return candidates[0] if candidates else Path("java")


JAVA = resolve_java_executable()
REPO = ROOT / "04_simulation_assets" / "matsim" / "open_berlin" / "repo"
JAR = REPO / "matsim-berlin-6.4-v6.0-350-g04d23cd.jar"
CLASSES = ROOT / "04_simulation_assets" / "matsim" / "open_berlin" / "cache" / "b123_wrapper_classes"
COMPILE_SCRIPT = ROOT / "scripts" / "real_road_mapping" / "compile_open_berlin_b123_wrapper.ps1"

LOCAL_INPUT_ROOT = (
    ROOT
    / "05_experiment_runs"
    / "phase2_matsim_open_berlin_smoke"
    / "open_berlin_v6p4_1pct_0it"
)
BASELINE_WRAPPER_ROOT = ROOT / "05_experiment_runs" / "phase3_real_road_b123_wrapper_smoke_v1"
AMF_INPUT_ROOT = ROOT / "05_experiment_runs" / "phase3_real_road_b1b2b3_amf_input_v1"
OUTPUT_ROOT = ROOT / "05_experiment_runs" / "phase3_real_road_b123_primary_correction_v1"

STRATEGY_SELECTION = AMF_INPUT_ROOT / "real_road_amf_strategy_selection.csv"
CORRECTION_CANDIDATES = AMF_INPUT_ROOT / "real_road_amf_network_correction_candidates.csv"

VARIANTS = ("B1", "B2", "B3")
BASE_LOCAL_INPUTS = {
    "plans.inputPlansFile": LOCAL_INPUT_ROOT / "berlin-v6.4.output_plans.xml.gz",
    "facilities.inputFacilitiesFile": LOCAL_INPUT_ROOT / "berlin-v6.4.output_facilities.xml.gz",
    "counts.inputCountsFile": LOCAL_INPUT_ROOT / "berlin-v6.4.output_counts.xml.gz",
    "transit.transitScheduleFile": LOCAL_INPUT_ROOT / "berlin-v6.4.output_transitSchedule.xml.gz",
    "transit.vehiclesFile": LOCAL_INPUT_ROOT / "berlin-v6.4.output_transitVehicles.xml.gz",
    "vehicles.vehiclesFile": REPO / "input" / "v6.4" / "berlin-v6.4-vehicleTypes.xml",
}
BASE_NETWORK = LOCAL_INPUT_ROOT / "berlin-v6.4.output_network.xml.gz"
CONFIG_OVERRIDES = {
    "controller.overwriteFiles": "deleteDirectoryIfExists",
}

CAR_CO2_G_PER_KM = 180.0
IDLE_CO2_G_PER_S = 0.45
STOP_GO_EXCESS_CO2_G_PER_S = 0.12
FREEFLOW_SPEED_MPS = 13.89


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strategy", default="protected_static_weaker")
    parser.add_argument("--iterations", type=int, default=0)
    parser.add_argument("--variant", choices=[*VARIANTS, "all"], default="all")
    parser.add_argument("--correction-source-variant", choices=VARIANTS, default="B3")
    parser.add_argument("--min-factor", type=float, default=0.5)
    parser.add_argument("--max-factor", type=float, default=1.5)
    args = parser.parse_args()

    selected_variants = list(VARIANTS) if args.variant == "all" else [args.variant]
    output_root = OUTPUT_ROOT
    output_root.mkdir(parents=True, exist_ok=True)
    log_dir = output_root / "runner_logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    validate_inputs()
    compile_wrapper(log_dir)

    network_root = load_network(BASE_NETWORK)
    link_index = {link.attrib["id"]: link for link in network_root.findall("./links/link")}
    strategy_row = load_strategy_row(args.strategy)
    correction_rows = build_static_network_corrections(
        link_index=link_index,
        strategy=args.strategy,
        correction_source_variant=args.correction_source_variant,
        min_factor=args.min_factor,
        max_factor=args.max_factor,
    )

    corrected_network = (
        output_root
        / "corrected_networks"
        / f"open_berlin_{args.strategy}_static_correction_network.xml.gz"
    )
    write_corrected_network(network_root, correction_rows, corrected_network)
    write_csv(output_root / "open_berlin_primary_network_correction_summary.csv", correction_rows)

    statuses: list[dict[str, str]] = []
    strategy_settings: list[dict[str, str]] = []
    city_rows: list[dict[str, str]] = []
    for variant in selected_variants:
        status = run_variant(
            variant=variant,
            strategy=args.strategy,
            iterations=args.iterations,
            corrected_network=corrected_network,
            log_dir=log_dir,
        )
        statuses.append(status)
        output_dir = Path(status["output_dir"])
        if status["exit_code"] == "0":
            strategy_settings.extend(extract_strategy_rows(variant, output_dir))
            metric_row = compare_city_proxy_if_possible(
                variant=variant,
                strategy=args.strategy,
                iterations=args.iterations,
                corrected_dir=output_dir,
            )
            if metric_row:
                city_rows.append(metric_row)

    write_csv(output_root / "open_berlin_b123_primary_correction_status.csv", statuses)
    write_csv(output_root / "open_berlin_b123_primary_correction_strategy_settings.csv", strategy_settings)
    write_csv(output_root / "open_berlin_b123_primary_correction_city_proxy.csv", city_rows)
    write_report(
        output_root / "OPEN_BERLIN_B123_PRIMARY_CORRECTION_REPORT.md",
        strategy_row=strategy_row,
        correction_rows=correction_rows,
        statuses=statuses,
        city_rows=city_rows,
        iterations=args.iterations,
    )

    print(f"wrote={output_root / 'OPEN_BERLIN_B123_PRIMARY_CORRECTION_REPORT.md'}")
    for row in statuses:
        print(
            f"{row['behavior_variant']} exit={row['exit_code']} "
            f"elapsed={row['elapsed_s']} output={row['output_dir']}"
        )
    failed = [row for row in statuses if row["exit_code"] != "0"]
    if failed:
        raise SystemExit(f"{len(failed)} corrected Open Berlin wrapper runs failed.")


def validate_inputs() -> None:
    required = {
        "java": JAVA,
        "open_berlin_jar": JAR,
        "wrapper_compile_script": COMPILE_SCRIPT,
        "base_network": BASE_NETWORK,
        "strategy_selection": STRATEGY_SELECTION,
        "correction_candidates": CORRECTION_CANDIDATES,
        **BASE_LOCAL_INPUTS,
    }
    missing = [f"{key}={path}" for key, path in required.items() if not path.exists()]
    if missing:
        raise SystemExit("Missing Open Berlin correction inputs:\n" + "\n".join(missing))


def local_inputs_with_offline_vehicle_definitions(
    network_file: Path, output_root: Path, input_paths: dict[str, Path] | None = None,
) -> dict[str, Path]:
    inputs = BASE_LOCAL_INPUTS if input_paths is None else input_paths
    local_inputs = {
        "network.inputNetworkFile": write_offline_dtd_xml(
            network_file,
            output_root / "local_xml_overrides" / "berlin-v6.4.output_network.offline.xml.gz",
            root_name="network",
            dtd_filename="network_v2.dtd",
        ),
        **inputs,
    }
    local_inputs["plans.inputPlansFile"] = write_offline_dtd_xml(
        inputs["plans.inputPlansFile"],
        output_root / "local_xml_overrides" / "berlin-v6.4.output_plans.offline.xml.gz",
        root_name="population",
        dtd_filename="population_v6.dtd",
    )
    local_inputs["facilities.inputFacilitiesFile"] = write_offline_dtd_xml(
        inputs["facilities.inputFacilitiesFile"],
        output_root / "local_xml_overrides" / "berlin-v6.4.output_facilities.offline.xml.gz",
        root_name="facilities",
        dtd_filename="facilities_v2.dtd",
    )
    local_inputs["transit.transitScheduleFile"] = write_offline_dtd_xml(
        inputs["transit.transitScheduleFile"],
        output_root / "local_xml_overrides" / "berlin-v6.4.output_transitSchedule.offline.xml.gz",
        root_name="transitSchedule",
        dtd_filename="transitSchedule_v2.dtd",
    )
    local_inputs["counts.inputCountsFile"] = write_offline_counts_xml(
        inputs["counts.inputCountsFile"],
        output_root / "local_xml_overrides" / "berlin-v6.4.output_counts.offline.xml.gz",
    )
    local_inputs["vehicles.vehiclesFile"] = write_offline_vehicle_xml(
        inputs["vehicles.vehiclesFile"],
        output_root / "local_xml_overrides" / "berlin-v6.4-vehicleTypes.offline.xml",
    )
    local_inputs["transit.vehiclesFile"] = write_offline_vehicle_xml(
        inputs["transit.vehiclesFile"],
        output_root / "local_xml_overrides" / "berlin-v6.4.output_transitVehicles.offline.xml",
    )
    return local_inputs


def read_xml_text(source: Path) -> str:
    if source.suffix == ".gz":
        with gzip.open(source, "rt", encoding="utf-8") as handle:
            return handle.read()
    return source.read_text(encoding="utf-8")


def write_xml_text(destination: Path, text: str) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.suffix == ".gz":
        with gzip.open(destination, "wt", encoding="utf-8") as handle:
            handle.write(text)
    else:
        destination.write_text(text, encoding="utf-8")


def write_offline_dtd_xml(source: Path, destination: Path, root_name: str, dtd_filename: str) -> Path:
    text = read_xml_text(source)
    dtd = extract_local_dtd_file(destination.parent / "dtd", dtd_filename)
    doctype = f'<!DOCTYPE {root_name} SYSTEM "{dtd.resolve().as_uri()}">'
    text, replacements = re.subn(
        rf'<!DOCTYPE\s+{re.escape(root_name)}\s+SYSTEM\s+"[^"]+"\s*>',
        doctype,
        text,
        count=1,
    )
    if replacements == 0:
        text = re.sub(r"(<\?xml[^>]*\?>\s*)", rf"\1{doctype}\n", text, count=1)
    write_xml_text(destination, text)
    return destination


def write_offline_counts_xml(source: Path, destination: Path) -> Path:
    text = read_xml_text(source)
    schema = extract_local_counts_schema_bundle(destination.parent / "dtd")
    schema_location = f"http://www.matsim.org/files/dtd {schema.resolve().as_uri()}"
    if "xsi:schemaLocation" in text:
        text = re.sub(r'xsi:schemaLocation="[^"]+"', f'xsi:schemaLocation="{schema_location}"', text, count=1)
    write_xml_text(destination, text)
    return destination


def write_offline_vehicle_xml(source: Path, destination: Path) -> Path:
    text = read_xml_text(source)

    schema = extract_local_vehicle_schema_bundle(destination.parent / "dtd")
    schema_location = f"http://www.matsim.org/files/dtd {schema.resolve().as_uri()}"
    if "xsi:schemaLocation" in text:
        text = re.sub(r'xsi:schemaLocation="[^"]+"', f'xsi:schemaLocation="{schema_location}"', text, count=1)
    else:
        text = text.replace(
            '<vehicleDefinitions xmlns="http://www.matsim.org/files/dtd"',
            (
                '<vehicleDefinitions xmlns="http://www.matsim.org/files/dtd" '
                'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
                f'xsi:schemaLocation="{schema_location}"'
            ),
            1,
        )
    write_xml_text(destination, text)
    return destination


def extract_local_dtd_file(destination: Path, dtd_filename: str) -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(JAR) as jar:
        text = jar.read(f"dtd/{dtd_filename}").decode("utf-8")
    path = destination / dtd_filename
    path.write_text(text, encoding="utf-8")
    return path


def extract_local_counts_schema_bundle(destination: Path) -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    schema_files = {
        "dtd/counts_v2.xsd": "counts_v2.xsd",
        "dtd/matsimCommon.xsd": "matsimCommon.xsd",
    }
    with zipfile.ZipFile(JAR) as jar:
        for member, filename in schema_files.items():
            text = jar.read(member).decode("utf-8")
            if filename == "counts_v2.xsd":
                text = text.replace("http://www.matsim.org/files/dtd/matsimCommon.xsd", "matsimCommon.xsd")
            (destination / filename).write_text(text, encoding="utf-8")
    return destination / "counts_v2.xsd"


def extract_local_vehicle_schema_bundle(destination: Path) -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    schema_files = {
        "dtd/vehicleDefinitions_v2.0.xsd": "vehicleDefinitions_v2.0.xsd",
        "dtd/matsimCommon.xsd": "matsimCommon.xsd",
        "dtd/vehicleDefinitionsEnumTypes.xsd": "vehicleDefinitionsEnumTypes.xsd",
    }
    with zipfile.ZipFile(JAR) as jar:
        for member, filename in schema_files.items():
            text = jar.read(member).decode("utf-8")
            if filename == "vehicleDefinitions_v2.0.xsd":
                text = text.replace("http://www.matsim.org/files/dtd/matsimCommon.xsd", "matsimCommon.xsd")
                text = text.replace(
                    "http://www.matsim.org/files/dtd/vehicleDefinitionsEnumTypes.xsd",
                    "vehicleDefinitionsEnumTypes.xsd",
                )
            (destination / filename).write_text(text, encoding="utf-8")
    return destination / "vehicleDefinitions_v2.0.xsd"


def extract_local_network_change_events_schema_bundle(destination: Path) -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    schema_files = {
        "dtd/networkChangeEvents.xsd": "networkChangeEvents.xsd",
        "dtd/matsimCommon.xsd": "matsimCommon.xsd",
    }
    with zipfile.ZipFile(JAR) as jar:
        for member, filename in schema_files.items():
            text = jar.read(member).decode("utf-8")
            if filename == "networkChangeEvents.xsd":
                text = text.replace("http://www.matsim.org/files/dtd/matsimCommon.xsd", "matsimCommon.xsd")
            (destination / filename).write_text(text, encoding="utf-8")
    return destination / "networkChangeEvents.xsd"


def compile_wrapper(log_dir: Path) -> None:
    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(COMPILE_SCRIPT),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    (log_dir / "compile_wrapper.log").write_text(
        result.stdout + ("\nSTDERR:\n" + result.stderr if result.stderr else ""),
        encoding="utf-8",
    )
    if result.returncode != 0:
        raise SystemExit("Wrapper compilation failed; see runner_logs/compile_wrapper.log")


def load_network(path: Path) -> ET.Element:
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        return ET.parse(handle).getroot()


def load_strategy_row(strategy: str) -> dict[str, str]:
    rows = [row for row in read_csv(STRATEGY_SELECTION) if row["strategy_key"] == strategy]
    if not rows:
        raise SystemExit(f"Strategy not found in {STRATEGY_SELECTION}: {strategy}")
    return rows[0]


def build_static_network_corrections(
    link_index: dict[str, ET.Element],
    strategy: str,
    correction_source_variant: str,
    min_factor: float,
    max_factor: float,
) -> list[dict[str, str]]:
    source_rows = [
        row
        for row in read_csv(CORRECTION_CANDIDATES)
        if row["strategy_key"] == strategy and row["target_behavior_variant"] == correction_source_variant
    ]
    if not source_rows:
        raise SystemExit(
            f"No correction candidate rows found for strategy={strategy}, "
            f"source_variant={correction_source_variant}"
        )

    grouped: dict[str, list[dict[str, str]]] = {}
    for row in source_rows:
        grouped.setdefault(row["matsim_anchor_link_id"], []).append(row)

    rows: list[dict[str, str]] = []
    for link_id, members in sorted(grouped.items()):
        link = link_index.get(link_id)
        if link is None:
            continue
        weights = [max(1.0, abs(fnum(row["time_loss_correction_s"]))) for row in members]
        raw_speed_factor = weighted_mean([fnum(row["speed_factor_vs_human"]) for row in members], weights)
        raw_capacity_factor = weighted_mean([fnum(row["capacity_multiplier_vs_human"]) for row in members], weights)
        speed_factor = clamp(raw_speed_factor, min_factor, max_factor)
        capacity_factor = clamp(raw_capacity_factor, min_factor, max_factor)
        base_freespeed = fnum(link.attrib["freespeed"])
        base_capacity = fnum(link.attrib["capacity"])
        time_begins = [fnum(row["time_bin_begin_s"]) for row in members]
        time_ends = [fnum(row["time_bin_end_s"]) for row in members]
        rows.append(
            {
                "strategy_key": strategy,
                "source_behavior_variant": correction_source_variant,
                "matsim_link_id": link_id,
                "sumo_regions": ",".join(sorted({row["sumo_region_id"] for row in members})),
                "time_window_begin_s": fmt(min(time_begins)),
                "time_window_end_s": fmt(max(time_ends)),
                "source_rows": str(len(members)),
                "aggregation": "abs_time_loss_weighted_static_compression",
                "base_freespeed_mps": fmt(base_freespeed),
                "base_capacity_veh_h": fmt(base_capacity),
                "raw_freespeed_factor": fmt(raw_speed_factor),
                "raw_capacity_factor": fmt(raw_capacity_factor),
                "applied_freespeed_factor": fmt(speed_factor),
                "applied_capacity_factor": fmt(capacity_factor),
                "corrected_freespeed_mps": fmt(base_freespeed * speed_factor),
                "corrected_capacity_veh_h": fmt(base_capacity * capacity_factor),
                "mean_time_loss_correction_s": fmt(statistics.fmean(fnum(row["time_loss_correction_s"]) for row in members)),
                "weighted_time_loss_correction_s": fmt(
                    weighted_mean([fnum(row["time_loss_correction_s"]) for row in members], weights)
                ),
                "sum_micro_CO2_correction_g": fmt(sum(fnum(row["micro_CO2_correction_g"]) for row in members)),
                "mean_micro_CO2_correction_pct": fmt(
                    statistics.fmean(fnum(row["micro_CO2_correction_pct"]) for row in members)
                ),
                "note": (
                    "Static compression of the prepared time-windowed SUMO signal. "
                    "This is a correction-application gate, not the final time-dependent coupling."
                ),
            }
        )
    if not rows:
        raise SystemExit("Correction rows exist, but none of their MATSim anchor links were found in the network.")
    return rows


def write_corrected_network(network_root: ET.Element, correction_rows: list[dict[str, str]], output: Path) -> None:
    root = ET.fromstring(ET.tostring(network_root, encoding="unicode"))
    corrections = {row["matsim_link_id"]: row for row in correction_rows}
    changed = 0
    for link in root.findall("./links/link"):
        row = corrections.get(link.attrib["id"])
        if not row:
            continue
        link.set("freespeed", fmt(fnum(link.attrib["freespeed"]) * fnum(row["applied_freespeed_factor"])))
        link.set("capacity", fmt(fnum(link.attrib["capacity"]) * fnum(row["applied_capacity_factor"])))
        changed += 1
    if changed != len(corrections):
        raise SystemExit(f"Expected to change {len(corrections)} links, changed {changed}.")

    output.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(output, "wt", encoding="utf-8", newline="") as handle:
        handle.write('<?xml version="1.0" encoding="utf-8"?>\n')
        handle.write('<!DOCTYPE network SYSTEM "http://www.matsim.org/files/dtd/network_v2.dtd">\n')
        ET.ElementTree(root).write(handle, encoding="unicode", short_empty_elements=True)
        handle.write("\n")


def run_variant(
    variant: str,
    strategy: str,
    iterations: int,
    corrected_network: Path,
    log_dir: Path,
) -> dict[str, str]:
    output_dir = OUTPUT_ROOT / f"{variant}_{iterations}it_{strategy}"
    local_inputs = local_inputs_with_offline_vehicle_definitions(corrected_network, OUTPUT_ROOT)
    local_overrides = [f"--config:{key}={value.as_posix()}" for key, value in local_inputs.items()]
    config_overrides = [f"--config:{key}={value}" for key, value in CONFIG_OVERRIDES.items()]
    start = time.monotonic()
    result = subprocess.run(
        [
            str(JAVA),
            "-Xmx8g",
            "-cp",
            f"{CLASSES};{JAR}",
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
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    elapsed = time.monotonic() - start
    log_file = log_dir / f"{variant}_{iterations}it_{strategy}.log"
    log_file.write_text(result.stdout + ("\nSTDERR:\n" + result.stderr if result.stderr else ""), encoding="utf-8")
    output_config = find_output_config(output_dir)
    return {
        "behavior_variant": variant,
        "strategy_key": strategy,
        "iterations": str(iterations),
        "exit_code": str(result.returncode),
        "elapsed_s": f"{elapsed:.3f}",
        "output_dir": str(output_dir),
        "log_file": str(log_file.relative_to(ROOT)).replace("\\", "/"),
        "output_config_found": str(bool(output_config)).lower(),
        "corrected_network": str(corrected_network.relative_to(ROOT)).replace("\\", "/"),
        "corrected_network_in_config": str(config_mentions_path(output_config, corrected_network)).lower(),
        "input_source": "local_phase2_smoke_outputs_plus_static_sumo_correction",
    }


def extract_strategy_rows(variant: str, output_dir: Path) -> list[dict[str, str]]:
    config = find_output_config(output_dir)
    if config is None:
        return []
    root = ET.parse(config).getroot()
    rows: list[dict[str, str]] = []
    for parameterset in root.findall(".//parameterset"):
        params = {param.attrib.get("name", ""): param.attrib.get("value", "") for param in parameterset.findall("param")}
        strategy = params.get("strategyName")
        if not strategy:
            continue
        rows.append(
            {
                "behavior_variant": variant,
                "subpopulation": params.get("subpopulation", ""),
                "strategyName": strategy,
                "weight": params.get("weight", ""),
                "output_config": str(config.relative_to(ROOT)).replace("\\", "/"),
            }
        )
    return rows


def compare_city_proxy_if_possible(
    variant: str,
    strategy: str,
    iterations: int,
    corrected_dir: Path,
) -> dict[str, str]:
    baseline_dir = BASELINE_WRAPPER_ROOT / f"{variant}_{iterations}it"
    if not baseline_dir.exists():
        return {}
    if not find_trips_file(baseline_dir) or not find_trips_file(corrected_dir):
        return {}

    baseline = summarize_matsim_city_proxy(baseline_dir)
    corrected = summarize_matsim_city_proxy(corrected_dir)
    return {
        "behavior_variant": variant,
        "strategy_key": strategy,
        "iterations": str(iterations),
        "baseline_run_dir": str(baseline_dir.relative_to(ROOT)).replace("\\", "/"),
        "corrected_run_dir": str(corrected_dir.relative_to(ROOT)).replace("\\", "/"),
        **prefixed("baseline", baseline),
        **prefixed("corrected", corrected),
        "delta_tailpipe_proxy_g": fmt(corrected["tailpipe_proxy_g"] - baseline["tailpipe_proxy_g"]),
        "delta_tailpipe_proxy_pct": pct(corrected["tailpipe_proxy_g"], baseline["tailpipe_proxy_g"]),
        "delta_car_trip_count": fmt(corrected["car_trip_count"] - baseline["car_trip_count"], digits=0),
        "delta_car_trip_share": fmt(corrected["car_trip_share"] - baseline["car_trip_share"]),
        "delta_car_distance_km_total": fmt(corrected["car_distance_km_total"] - baseline["car_distance_km_total"]),
        "delta_car_distance_pct": pct(corrected["car_distance_km_total"], baseline["car_distance_km_total"]),
        "delta_mean_car_travel_time_s": fmt(corrected["mean_car_travel_time_s"] - baseline["mean_car_travel_time_s"]),
        "delta_mean_car_wait_time_s": fmt(corrected["mean_car_wait_time_s"] - baseline["mean_car_wait_time_s"]),
        "delta_mean_car_moving_excess_time_s": fmt(
            corrected["mean_car_moving_excess_time_s"] - baseline["mean_car_moving_excess_time_s"]
        ),
    }


def summarize_matsim_city_proxy(run_dir: Path) -> dict[str, float | int | str]:
    trips_file = find_trips_file(run_dir)
    if not trips_file:
        raise SystemExit(f"Missing output trips file in {run_dir}")
    trips = read_gzip_semicolon_csv(trips_file)
    persons = {row["person"] for row in trips}
    car_rows = [row for row in trips if row["main_mode"] == "car"]
    mode_counts: dict[str, int] = {}
    for row in trips:
        mode = row["main_mode"]
        mode_counts[mode] = mode_counts.get(mode, 0) + 1

    car_distance_proxy = 0.0
    car_idle_proxy = 0.0
    car_stop_go_proxy = 0.0
    car_total_proxy = 0.0
    car_distance_km_total = 0.0
    car_travel_times: list[float] = []
    car_wait_times: list[float] = []
    car_moving_excess_times: list[float] = []

    for row in car_rows:
        distance_m = fnum(row["traveled_distance"])
        distance_km = distance_m / 1000.0
        travel_time_s = parse_time(row["trav_time"])
        wait_time_s = parse_time(row.get("wait_time", "00:00:00"))
        freeflow_time_s = distance_m / FREEFLOW_SPEED_MPS if distance_m > 0 else 0.0
        moving_excess_s = max(0.0, travel_time_s - wait_time_s - freeflow_time_s)

        distance_proxy = distance_km * CAR_CO2_G_PER_KM
        idle_proxy = wait_time_s * IDLE_CO2_G_PER_S
        stop_go_proxy = moving_excess_s * STOP_GO_EXCESS_CO2_G_PER_S

        car_distance_proxy += distance_proxy
        car_idle_proxy += idle_proxy
        car_stop_go_proxy += stop_go_proxy
        car_total_proxy += distance_proxy + idle_proxy + stop_go_proxy
        car_distance_km_total += distance_km
        car_travel_times.append(travel_time_s)
        car_wait_times.append(wait_time_s)
        car_moving_excess_times.append(moving_excess_s)

    trip_count = len(trips)
    car_trip_count = len(car_rows)
    person_count = len(persons)
    return {
        "person_count": person_count,
        "trip_count": trip_count,
        "car_trip_count": car_trip_count,
        "pt_trip_count": mode_counts.get("pt", 0),
        "walk_trip_count": mode_counts.get("walk", 0),
        "car_trip_share": car_trip_count / trip_count if trip_count else 0.0,
        "car_distance_km_total": car_distance_km_total,
        "mean_car_distance_km": safe_mean([fnum(row["traveled_distance"]) / 1000.0 for row in car_rows]),
        "mean_car_travel_time_s": safe_mean(car_travel_times),
        "mean_car_wait_time_s": safe_mean(car_wait_times),
        "mean_car_moving_excess_time_s": safe_mean(car_moving_excess_times),
        "car_distance_proxy_g": car_distance_proxy,
        "car_idle_proxy_g": car_idle_proxy,
        "car_stop_go_proxy_g": car_stop_go_proxy,
        "tailpipe_proxy_g": car_total_proxy,
        "tailpipe_proxy_per_person_g": car_total_proxy / person_count if person_count else 0.0,
        "tailpipe_proxy_per_trip_g": car_total_proxy / trip_count if trip_count else 0.0,
        "tailpipe_proxy_per_car_trip_g": car_total_proxy / car_trip_count if car_trip_count else 0.0,
    }


def write_report(
    path: Path,
    strategy_row: dict[str, str],
    correction_rows: list[dict[str, str]],
    statuses: list[dict[str, str]],
    city_rows: list[dict[str, str]],
    iterations: int,
) -> None:
    passed = all(row["exit_code"] == "0" for row in statuses) and all(
        row["corrected_network_in_config"] == "true" for row in statuses
    )
    correction = correction_rows[0]
    lines = [
        "# Open Berlin B1/B2/B3 Primary Correction Report",
        "",
        f"Status: {'passed' if passed else 'needs review'}.",
        "",
        "## Purpose",
        "",
        "This run applies the primary strict-pass SUMO micro-benefit input to the Open Berlin B1/B2/B3 wrapper. It tests whether the measured real-road signal can be converted into a MATSim-facing network correction and executed under the behavior-ablation ladder.",
        "",
        "## Micro Input",
        "",
        f"- strategy: `{strategy_row['strategy_key']}` / `{strategy_row['strategy_label']}`",
        f"- route-slice direct CO2 delta: `{strategy_row['route_slice_delta_CO2_pct_vs_human']}%`",
        f"- micro-region direct CO2 delta: `{strategy_row['micro_region_delta_CO2_pct_vs_human']}%`",
        f"- peak outflow delta: `{strategy_row['delta_cluster_peak_outflow_veh_h_vs_human']} veh/h`",
        f"- high-VSP share delta: `{strategy_row['delta_fcd_high_vsp_share_ge_9_vs_human']}`",
        "",
        "## Correction Applied",
        "",
        "| link | source rows | time window s | freespeed factor | capacity factor | micro CO2 correction g |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in correction_rows:
        lines.append(
            "| {matsim_link_id} | {source_rows} | {time_window_begin_s}-{time_window_end_s} | "
            "{applied_freespeed_factor} | {applied_capacity_factor} | {sum_micro_CO2_correction_g} |".format(**row)
        )
    lines.extend(
        [
            "",
            "The prepared correction table is time-windowed, but the current Open Berlin wrapper does not yet inject time-dependent link costs. This first implementation compresses the time-windowed signal into a static network correction using absolute time-loss weights. It is therefore a correction-application gate, not the final time-dependent coupling.",
            "",
            "## Run Status",
            "",
            "| variant | iterations | exit | elapsed s | corrected network in config |",
            "|---|---:|---:|---:|---|",
        ]
    )
    for row in statuses:
        lines.append(
            "| {behavior_variant} | {iterations} | {exit_code} | {elapsed_s} | {corrected_network_in_config} |".format(
                **row
            )
        )
    if city_rows:
        lines.extend(
            [
                "",
                "## City Proxy Delta Against Uncorrected Wrapper Smoke",
                "",
                "| variant | delta tailpipe proxy % | delta car trips | delta car-km % | delta mean car travel time s |",
                "|---|---:|---:|---:|---:|",
            ]
        )
        for row in city_rows:
            lines.append(
                "| {behavior_variant} | {delta_tailpipe_proxy_pct} | {delta_car_trip_count} | "
                "{delta_car_distance_pct} | {delta_mean_car_travel_time_s} |".format(**row)
            )

    if iterations == 0:
        interpretation = (
            "Because this run uses 0 MATSim iterations, it should be read as a technical injection and "
            "QSim-response smoke. It can verify that the corrected network enters Open Berlin and changes "
            "the simulated travel conditions, but it cannot yet measure route, departure-time, or mode-choice "
            "adaptation. A real AMF result requires multi-iteration B1/B2/B3 runs using the same correction path."
        )
    else:
        interpretation = (
            "This run allows behavioral replanning and can be compared across B1/B2/B3, but convergence and "
            "seed robustness still need to be assessed before treating it as a manuscript AMF number."
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            interpretation,
            "",
            "## Next Step",
            "",
            "Run the same correction path with a multi-iteration budget, ideally starting with B3 as the full-behavior propagation case and then completing B1/B2 for attribution. After that, robustness should use `protected_static_balanced` and `protected_static_weak_sigma_only`.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def find_output_config(output_dir: Path) -> Path | None:
    matches = sorted(output_dir.glob("*.output_config.xml"))
    if matches:
        return matches[0]
    matches = sorted(output_dir.glob("*output_config.xml"))
    return matches[0] if matches else None


def find_trips_file(output_dir: Path) -> Path | None:
    matches = sorted(output_dir.glob("*.output_trips.csv.gz"))
    if matches:
        return matches[0]
    matches = sorted(output_dir.glob("*output_trips.csv.gz"))
    return matches[0] if matches else None


def config_mentions_path(config: Path | None, path: Path) -> bool:
    if config is None:
        return False
    text = config.read_text(encoding="utf-8", errors="ignore")
    candidates = {
        str(path),
        str(path).replace("\\", "/"),
        path.as_posix(),
        path.name,
    }
    return any(candidate in text for candidate in candidates)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def read_gzip_semicolon_csv(path: Path) -> list[dict[str, str]]:
    with gzip.open(path, "rt", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter=";"))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def prefixed(prefix: str, values: dict[str, float | int | str]) -> dict[str, str]:
    return {f"{prefix}_{key}": fmt(value) for key, value in values.items()}


def parse_time(value: str) -> float:
    if not value:
        return 0.0
    parts = value.split(":")
    if len(parts) != 3:
        return fnum(value)
    hours, minutes, seconds = parts
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def weighted_mean(values: list[float], weights: list[float]) -> float:
    denominator = sum(weights)
    if denominator == 0:
        return statistics.fmean(values) if values else 0.0
    return sum(value * weight for value, weight in zip(values, weights)) / denominator


def safe_mean(values: list[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def clamp(value: float, lower: float, upper: float) -> float:
    return min(upper, max(lower, value))


def pct(value: float | int | str, baseline: float | int | str) -> str:
    base = fnum(baseline)
    if base == 0:
        return "0.000000"
    return fmt((fnum(value) - base) / base * 100.0)


def fnum(value: str | float | int | None) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def fmt(value: float | int | str, digits: int = 6) -> str:
    if isinstance(value, str):
        return value
    if digits == 0:
        return str(int(round(float(value))))
    return f"{float(value):.{digits}f}"


if __name__ == "__main__":
    main()
