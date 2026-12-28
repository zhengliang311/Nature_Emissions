from __future__ import annotations

import csv
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
JAVA = Path(r"D:\PyCharm 2025.2.5\jbr\bin\java.exe")
REPO = ROOT / "04_simulation_assets" / "matsim" / "open_berlin" / "repo"
JAR = REPO / "matsim-berlin-6.4-v6.0-350-g04d23cd.jar"
CLASSES = ROOT / "04_simulation_assets" / "matsim" / "open_berlin" / "cache" / "b123_wrapper_classes"
COMPILE_SCRIPT = ROOT / "scripts" / "real_road_mapping" / "compile_open_berlin_b123_wrapper.ps1"
OUTPUT_ROOT = ROOT / "05_experiment_runs" / "phase3_real_road_b123_wrapper_smoke_v1"
LOCAL_INPUT_ROOT = (
    ROOT
    / "05_experiment_runs"
    / "phase2_matsim_open_berlin_smoke"
    / "open_berlin_v6p4_1pct_0it"
)
VARIANTS = ("B1", "B2", "B3")
LOCAL_INPUTS = {
    "network.inputNetworkFile": LOCAL_INPUT_ROOT / "berlin-v6.4.output_network.xml.gz",
    "plans.inputPlansFile": LOCAL_INPUT_ROOT / "berlin-v6.4.output_plans.xml.gz",
    "facilities.inputFacilitiesFile": LOCAL_INPUT_ROOT / "berlin-v6.4.output_facilities.xml.gz",
    "counts.inputCountsFile": LOCAL_INPUT_ROOT / "berlin-v6.4.output_counts.xml.gz",
    "transit.transitScheduleFile": LOCAL_INPUT_ROOT / "berlin-v6.4.output_transitSchedule.xml.gz",
    "transit.vehiclesFile": LOCAL_INPUT_ROOT / "berlin-v6.4.output_transitVehicles.xml.gz",
    "vehicles.vehiclesFile": REPO / "input" / "v6.4" / "berlin-v6.4-vehicleTypes.xml",
}
CONFIG_OVERRIDES = {
    "controller.overwriteFiles": "deleteDirectoryIfExists",
}


def main() -> None:
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    log_dir = OUTPUT_ROOT / "runner_logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    compile_wrapper(log_dir)
    validate_local_inputs()

    statuses: list[dict[str, str]] = []
    strategy_rows: list[dict[str, str]] = []
    for variant in VARIANTS:
        status = run_variant(variant, log_dir)
        statuses.append(status)
        if status["exit_code"] == "0":
            strategy_rows.extend(extract_strategy_rows(variant, Path(status["output_dir"])))

    write_csv(OUTPUT_ROOT / "open_berlin_b123_wrapper_smoke_status.csv", statuses)
    write_csv(OUTPUT_ROOT / "open_berlin_b123_wrapper_strategy_settings.csv", strategy_rows)
    write_report(OUTPUT_ROOT / "OPEN_BERLIN_B123_WRAPPER_SMOKE_REPORT.md", statuses, strategy_rows)

    failed = [row for row in statuses if row["exit_code"] != "0"]
    print(f"wrote={OUTPUT_ROOT / 'OPEN_BERLIN_B123_WRAPPER_SMOKE_REPORT.md'}")
    for row in statuses:
        print(f"{row['behavior_variant']} exit={row['exit_code']} elapsed={row['elapsed_s']} output={row['output_dir']}")
    if failed:
        raise SystemExit(f"{len(failed)} wrapper smoke runs failed.")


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


def run_variant(variant: str, log_dir: Path) -> dict[str, str]:
    output_dir = OUTPUT_ROOT / f"{variant}_0it"
    local_overrides = [
        f"--config:{key}={value.as_posix()}"
        for key, value in LOCAL_INPUTS.items()
    ]
    config_overrides = [
        f"--config:{key}={value}"
        for key, value in CONFIG_OVERRIDES.items()
    ]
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
            "0",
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
    log_file = log_dir / f"{variant}_0it.log"
    log_file.write_text(result.stdout + ("\nSTDERR:\n" + result.stderr if result.stderr else ""), encoding="utf-8")
    return {
        "behavior_variant": variant,
        "exit_code": str(result.returncode),
        "elapsed_s": f"{elapsed:.3f}",
        "output_dir": str(output_dir),
        "log_file": str(log_file.relative_to(ROOT)).replace("\\", "/"),
        "output_config_found": str(bool(find_output_config(output_dir))).lower(),
        "input_source": "local_phase2_smoke_outputs",
    }


def validate_local_inputs() -> None:
    missing = [f"{key}={value}" for key, value in LOCAL_INPUTS.items() if not value.exists()]
    if missing:
        raise SystemExit("Missing local Open Berlin smoke inputs:\n" + "\n".join(missing))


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


def find_output_config(output_dir: Path) -> Path | None:
    matches = sorted(output_dir.glob("*.output_config.xml"))
    if matches:
        return matches[0]
    matches = sorted(output_dir.glob("*output_config.xml"))
    return matches[0] if matches else None


def write_report(path: Path, statuses: list[dict[str, str]], strategy_rows: list[dict[str, str]]) -> None:
    person_rows = [row for row in strategy_rows if row["subpopulation"] == "person"]
    expected = {
        "B1": {"ChangeExpBeta", "ReRoute"},
        "B2": {"ChangeExpBeta", "ReRoute", "TimeAllocationMutator"},
        "B3": {"ChangeExpBeta", "ReRoute", "TimeAllocationMutator", "SubtourModeChoice"},
    }
    observed = {
        variant: {row["strategyName"] for row in person_rows if row["behavior_variant"] == variant}
        for variant in VARIANTS
    }
    passed = all(status["exit_code"] == "0" for status in statuses) and all(
        expected[variant].issubset(observed.get(variant, set()))
        and "SubtourModeChoice" not in observed.get("B1", set())
        and "TimeAllocationMutator" not in observed.get("B1", set())
        and "SubtourModeChoice" not in observed.get("B2", set())
        for variant in VARIANTS
    )
    lines = [
        "# Open Berlin B1/B2/B3 Wrapper Smoke Report",
        "",
        f"Status: {'passed' if passed else 'needs review'}.",
        "",
        "## Purpose",
        "",
        "This smoke verifies that the tracked `OpenBerlinB123Scenario` wrapper can run Open Berlin and expose behavior-ablation variants before real-road AMF reinjection.",
        "",
        "## Local Input Contract",
        "",
        "The smoke uses local assets emitted by the earlier Open Berlin `v6.4 / 1pct / 0it` run, not remote VSP SVN inputs. This keeps the wrapper test reproducible in a network-restricted workspace.",
        "",
        "Local overrides include network, plans, facilities, counts, transit schedule, transit vehicles, and vehicle types. Output directories are overwritten with `controller.overwriteFiles=deleteDirectoryIfExists` because this is a deterministic smoke gate.",
        "",
        "## Run Status",
        "",
        "| variant | exit | elapsed s | output config |",
        "|---|---:|---:|---|",
    ]
    for row in statuses:
        lines.append(
            f"| {row['behavior_variant']} | {row['exit_code']} | {float(row['elapsed_s']):.1f} | {row['output_config_found']} |"
        )
    lines.extend(
        [
            "",
            "## Person-Level Strategy Settings",
            "",
            "| variant | observed person strategies | expected ablation |",
            "|---|---|---|",
        ]
    )
    for variant in VARIANTS:
        lines.append(
            f"| {variant} | `{', '.join(sorted(observed.get(variant, set())))}` | `{', '.join(sorted(expected[variant]))}` |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- B1 should retain route choice through `ReRoute` but remove departure-time mutation and mode choice for `person` agents.",
            "- B2 should retain route choice plus `TimeAllocationMutator` but remove `SubtourModeChoice`.",
            "- B3 should retain the full person-level behavior set.",
            "- Freight and commercial subpopulations are left on the normal Open Berlin route-choice settings; the B1/B2/B3 ablation targets passenger behavioral feedback.",
            "- The smoke is a behavior-isolation/runtime gate only. It does not yet apply SUMO-derived link/time-window corrections and it is not a citywide AMF result.",
            "- Runtime is non-trivial even for 0 iterations because Open Berlin loads the full 1% network, plans, facilities, transit schedule, counts and output stack.",
            "",
            "## Next Step",
            "",
            "Apply the prepared real-road link/time-window correction candidates to this wrapper and run the primary AMF case: `protected_static_weaker` under B1, B2 and B3.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        if path.exists():
            path.unlink()
        return
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
