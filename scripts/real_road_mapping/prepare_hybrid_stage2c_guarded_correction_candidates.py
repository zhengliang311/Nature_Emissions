from __future__ import annotations

import argparse
import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
STAGE2_INPUT_ROOT = ROOT / "05_experiment_runs" / "phase3_real_road_hybrid_stage2_input_v1"
DEFAULT_OUTPUT_ROOT = ROOT / "05_experiment_runs" / "phase3_real_road_hybrid_stage2c_guard_inputs_v1"

TRAFFIC_COST_FIELDS = (
    "generalized_time_correction_s",
    "time_loss_correction_s",
    "queue_proxy_correction_s",
)
FACTOR_FIELDS = (
    "speed_factor_vs_human",
    "capacity_multiplier_vs_human",
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Create Stage-2C guarded correction-candidate tables. The guard scales only the "
            "MATSim-facing traffic/cost/capacity signal toward neutral while leaving emissions "
            "accounting fields unchanged."
        )
    )
    parser.add_argument("--input-root", type=Path, default=STAGE2_INPUT_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--strategy", default="trip_wide_mild_eco_weaker_p100")
    parser.add_argument("--guard-scale", type=float, default=0.50)
    parser.add_argument("--label", default="")
    args = parser.parse_args()

    if not 0.0 <= args.guard_scale <= 1.0:
        raise SystemExit("--guard-scale must be within [0, 1].")

    input_root = resolve(args.input_root)
    output_root = resolve(args.output_root)
    output_root.mkdir(parents=True, exist_ok=True)

    correction_rows = read_csv(input_root / "hybrid_stage2_network_correction_candidates.csv")
    label = args.label or f"routeguard{int(args.guard_scale * 100):03d}"
    output_csv = output_root / f"hybrid_stage2_network_correction_candidates_{args.strategy}_{label}.csv"
    report_md = output_root / f"STAGE2C_GUARDED_CORRECTION_{args.strategy}_{label}.md"

    guarded_rows = [guard_row(row, args.strategy, args.guard_scale, label) for row in correction_rows]
    write_csv(output_csv, guarded_rows)
    write_report(report_md, args.strategy, args.guard_scale, label, correction_rows, guarded_rows, output_csv)

    print(f"wrote={output_csv}")
    print(f"wrote={report_md}")


def guard_row(row: dict[str, str], strategy: str, scale: float, label: str) -> dict[str, str]:
    out = dict(row)
    if row["strategy_key"] != strategy:
        return out

    for field in TRAFFIC_COST_FIELDS:
        out[field] = fmt(fnum(row[field]) * scale)

    for field in FACTOR_FIELDS:
        out[field] = fmt(1.0 + (fnum(row[field]) - 1.0) * scale)

    note = row.get("implementation_note", "")
    out["implementation_note"] = (
        f"{note} Stage2C {label}: traffic/cost/capacity signal scaled by {scale:.3f} "
        "toward neutral; emissions-accounting fields left unchanged."
    ).strip()
    return out


def write_report(
    path: Path,
    strategy: str,
    scale: float,
    label: str,
    original_rows: list[dict[str, str]],
    guarded_rows: list[dict[str, str]],
    output_csv: Path,
) -> None:
    original = [row for row in original_rows if row["strategy_key"] == strategy]
    guarded = [row for row in guarded_rows if row["strategy_key"] == strategy]
    if not original:
        raise SystemExit(f"No correction rows found for strategy={strategy}")

    lines = [
        f"# Stage 2C Guarded Correction Candidates: {strategy} / {label}",
        "",
        "Status: prepared.",
        "",
        "## Purpose",
        "",
        "This file prepares a behavior-coupled route/cost guard input for Open Berlin. It does not alter the SUMO emissions evidence. It only attenuates the MATSim-facing traffic/cost/capacity signal so that the next B3 run can test whether route-distance and stop-go rebound are driven by an overly attractive local cost signal.",
        "",
        "## Guard Definition",
        "",
        "```text",
        f"guard_scale = {scale:.3f}",
        "speed_factor_guarded = 1 + guard_scale * (speed_factor_original - 1)",
        "capacity_factor_guarded = 1 + guard_scale * (capacity_factor_original - 1)",
        "time_loss / queue / generalized-time corrections = guard_scale * original",
        "micro CO2 correction fields = unchanged",
        "```",
        "",
        f"Output CSV: `{output_csv}`",
        "",
        "## Aggregate Change",
        "",
        "| field | original mean | guarded mean | original min | guarded min | original max | guarded max |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for field in (*TRAFFIC_COST_FIELDS, *FACTOR_FIELDS):
        lines.append(
            "| {field} | {orig_mean:.6f} | {guard_mean:.6f} | {orig_min:.6f} | {guard_min:.6f} | {orig_max:.6f} | {guard_max:.6f} |".format(
                field=field,
                orig_mean=mean(fnum(row[field]) for row in original),
                guard_mean=mean(fnum(row[field]) for row in guarded),
                orig_min=min(fnum(row[field]) for row in original),
                guard_min=min(fnum(row[field]) for row in guarded),
                orig_max=max(fnum(row[field]) for row in original),
                guard_max=max(fnum(row[field]) for row in guarded),
            )
        )

    lines.extend(
        [
            "",
            "## Next Run",
            "",
            "Use this CSV with `run_open_berlin_b3_time_windowed_feedback.py --correction-candidates` and a separate output directory. The first target is a B3 20-iteration behavior-coupled guard check.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        raise ValueError(f"No rows to write: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def resolve(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path


def fnum(value: str | float | int) -> float:
    if isinstance(value, (float, int)):
        return float(value)
    if value == "":
        return 0.0
    return float(value)


def fmt(value: float) -> str:
    return f"{value:.6f}"


def mean(values: object) -> float:
    seq = list(values)
    return sum(seq) / len(seq) if seq else 0.0


if __name__ == "__main__":
    main()
