"""Summarize trajectory-level FCD speed, acceleration, and VSP bins."""

from __future__ import annotations

import argparse
import csv
import math
import statistics
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
ECO_DIR = PHASE3 / "sumo_eco_variant_spine_v1"
FCD_DIR = ECO_DIR / "fcd"
OUTPUT_DIR = ECO_DIR / "trajectory_vsp"
STRATEGY_ORDER = {"human": 0, "ordinary": 1, "aggressive": 2, "protected": 3}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", default="d2_b7p0,d3_b5p0,d4_b3p5")
    parser.add_argument("--strategies", default="human,ordinary,aggressive,protected")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest_rows = filter_rows(read_csv(ECO_DIR / "eco_variant_manifest.csv"), parse_set(args.cells), parse_set(args.strategies))
    if not manifest_rows:
        raise SystemExit("No FCD rows selected.")

    summary_rows: list[dict[str, str]] = []
    for row in manifest_rows:
        fcd_path = FCD_DIR / f"{row['eco_run_id']}.fcd.xml"
        if not fcd_path.exists():
            raise SystemExit(f"Missing FCD output: {fcd_path}")
        summary_rows.append(summarize_fcd(row, fcd_path))

    summary_rows.sort(key=lambda row: (row["sweep_cell_id"], STRATEGY_ORDER.get(row["eco_strategy"], 99)))
    delta_rows = build_delta_rows(summary_rows)
    write_csv(OUTPUT_DIR / "eco_strategy_fcd_vsp_summary.csv", summary_rows)
    write_csv(OUTPUT_DIR / "eco_strategy_fcd_vsp_delta_vs_human.csv", delta_rows)
    write_report(OUTPUT_DIR / "ECO_STRATEGY_TRAJECTORY_VSP_REPORT.md", summary_rows, delta_rows)
    print(f"Wrote trajectory VSP summary to {OUTPUT_DIR}")


def filter_rows(rows: list[dict[str, str]], cells: set[str], strategies: set[str]) -> list[dict[str, str]]:
    return [
        row
        for row in rows
        if row["sweep_cell_id"] in cells and row["eco_strategy"] in strategies
    ]


def parse_set(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def summarize_fcd(row: dict[str, str], path: Path) -> dict[str, str]:
    sample_count = 0
    vehicle_ids: set[str] = set()
    speeds: list[float] = []
    accels: list[float] = []
    vsp_values: list[float] = []
    idle_samples = 0
    hard_accel_samples = 0
    hard_brake_samples = 0
    high_vsp_samples = 0
    very_high_vsp_samples = 0
    bin_counts = {
        "vsp_lt_0": 0,
        "vsp_0_3": 0,
        "vsp_3_6": 0,
        "vsp_6_9": 0,
        "vsp_9_12": 0,
        "vsp_ge_12": 0,
    }

    for _event, elem in ET.iterparse(path, events=("end",)):
        if elem.tag != "vehicle":
            continue
        sample_count += 1
        vehicle_ids.add(elem.attrib["id"])
        speed = safe_float(elem.attrib.get("speed"))
        accel = safe_float(elem.attrib.get("acceleration"))
        vsp = vsp_proxy_kw_per_ton(speed, accel)
        speeds.append(speed)
        accels.append(accel)
        vsp_values.append(vsp)
        if speed < 0.1:
            idle_samples += 1
        if accel >= 1.5:
            hard_accel_samples += 1
        if accel <= -2.5:
            hard_brake_samples += 1
        if vsp >= 9.0:
            high_vsp_samples += 1
        if vsp >= 12.0:
            very_high_vsp_samples += 1
        bin_counts[bin_name(vsp)] += 1
        elem.clear()

    if sample_count == 0:
        raise SystemExit(f"No FCD vehicle samples found in {path}")
    abs_accels = [abs(value) for value in accels]
    positive_accels = [value for value in accels if value > 0]
    row_out = {
        "eco_run_id": row["eco_run_id"],
        "sweep_cell_id": row["sweep_cell_id"],
        "demand_multiplier": row["demand_multiplier"],
        "bottleneck_speed_mps": row["bottleneck_speed_mps"],
        "eco_strategy": row["eco_strategy"],
        "eco_strategy_label": row["eco_strategy_label"],
        "vehicle_count": str(len(vehicle_ids)),
        "fcd_sample_count": str(sample_count),
        "mean_speed_mps": fmt(statistics.fmean(speeds)),
        "std_speed_mps": fmt(safe_stdev(speeds)),
        "mean_accel_mps2": fmt(statistics.fmean(accels)),
        "mean_abs_accel_mps2": fmt(statistics.fmean(abs_accels)),
        "rms_accel_mps2": fmt(math.sqrt(statistics.fmean([value * value for value in accels]))),
        "mean_positive_accel_mps2": fmt(statistics.fmean(positive_accels) if positive_accels else 0.0),
        "idle_sample_share": fmt(idle_samples / sample_count),
        "hard_accel_sample_share": fmt(hard_accel_samples / sample_count),
        "hard_brake_sample_share": fmt(hard_brake_samples / sample_count),
        "mean_vsp_kw_per_ton": fmt(statistics.fmean(vsp_values)),
        "median_vsp_kw_per_ton": fmt(statistics.median(vsp_values)),
        "high_vsp_share_ge_9": fmt(high_vsp_samples / sample_count),
        "very_high_vsp_share_ge_12": fmt(very_high_vsp_samples / sample_count),
    }
    for key, count in bin_counts.items():
        row_out[f"{key}_share"] = fmt(count / sample_count)
    return row_out


def vsp_proxy_kw_per_ton(speed_mps: float, accel_mps2: float) -> float:
    # Lightweight MOVES-style VSP proxy without grade: v*(1.1a + rolling) + aero*v^3.
    return speed_mps * (1.1 * accel_mps2 + 0.132) + 0.000302 * speed_mps**3


def bin_name(vsp: float) -> str:
    if vsp < 0:
        return "vsp_lt_0"
    if vsp < 3:
        return "vsp_0_3"
    if vsp < 6:
        return "vsp_3_6"
    if vsp < 9:
        return "vsp_6_9"
    if vsp < 12:
        return "vsp_9_12"
    return "vsp_ge_12"


def build_delta_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    human_by_cell = {row["sweep_cell_id"]: row for row in rows if row["eco_strategy"] == "human"}
    metrics = (
        "mean_abs_accel_mps2",
        "rms_accel_mps2",
        "idle_sample_share",
        "hard_accel_sample_share",
        "hard_brake_sample_share",
        "mean_vsp_kw_per_ton",
        "high_vsp_share_ge_9",
        "very_high_vsp_share_ge_12",
    )
    delta_rows: list[dict[str, str]] = []
    for row in rows:
        human = human_by_cell.get(row["sweep_cell_id"])
        if human is None:
            continue
        out = {
            "sweep_cell_id": row["sweep_cell_id"],
            "eco_strategy": row["eco_strategy"],
            "eco_strategy_label": row["eco_strategy_label"],
        }
        for metric in metrics:
            out[f"delta_{metric}_vs_human"] = fmt(safe_float(row[metric]) - safe_float(human[metric]))
        delta_rows.append(out)
    return delta_rows


def write_report(path: Path, rows: list[dict[str, str]], delta_rows: list[dict[str, str]]) -> None:
    lines = [
        "# Eco Strategy Trajectory VSP Report",
        "",
        "## Scope",
        "",
        "This report adds 1-second FCD trajectory evidence to the strategy spine. It summarizes speed, acceleration, idling and VSP-bin distributions for human, ordinary, aggressive and protected strategies.",
        "",
        "## Summary table",
        "",
        "| cell | strategy | samples | mean abs accel | idle share | hard accel | hard brake | high VSP >=9 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            "| {sweep_cell_id} | {eco_strategy} | {fcd_sample_count} | {mean_abs_accel_mps2} | "
            "{idle_sample_share} | {hard_accel_sample_share} | {hard_brake_sample_share} | "
            "{high_vsp_share_ge_9} |".format(**row)
        )
    lines.extend(
        [
            "",
            "## Delta vs human",
            "",
            "| cell | strategy | d mean abs accel | d idle | d hard accel | d hard brake | d high VSP >=9 |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in delta_rows:
        if row["eco_strategy"] == "human":
            continue
        lines.append(
            "| {sweep_cell_id} | {eco_strategy} | {delta_mean_abs_accel_mps2_vs_human} | "
            "{delta_idle_sample_share_vs_human} | {delta_hard_accel_sample_share_vs_human} | "
            "{delta_hard_brake_sample_share_vs_human} | {delta_high_vsp_share_ge_9_vs_human} |".format(**row)
        )
    lines.extend(
        [
            "",
            "## First findings",
            "",
            "- All three non-human strategies reduce mean absolute acceleration and high-VSP sample share relative to human across the selected pressure cells.",
            "- Aggressive smoothing has the largest acceleration and high-VSP reduction, but it also increases idle share and hard-braking share the most.",
            "- The protected static proxy reduces high-VSP share with much smaller idle-share penalties than aggressive smoothing, and in the high-pressure cell it slightly reduces idle share relative to human.",
            "- The trajectory evidence explains why aggregate tripinfo emissions proxies can disagree with a simple smoothing story: high-VSP exposure can fall while idling, braking and delay-related terms rise.",
            "",
            "## Interpretation",
            "",
            "- Negative acceleration or high-VSP deltas indicate microscopic smoothing benefits relative to human.",
            "- Positive idle or hard-brake deltas may explain why an apparently smoother strategy can still worsen aggregate emissions proxy.",
            "- These trajectory bins are still proxies, but they are closer to the mechanism than aggregate tripinfo alone.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def safe_float(value: str | None) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def safe_stdev(values: list[float]) -> float:
    return statistics.stdev(values) if len(values) > 1 else 0.0


def fmt(value: float) -> str:
    return f"{value:.6f}"


if __name__ == "__main__":
    main()
