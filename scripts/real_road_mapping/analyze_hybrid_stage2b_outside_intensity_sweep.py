from __future__ import annotations

import argparse
import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
STAGE2A_ROOT = ROOT / "05_experiment_runs" / "phase3_real_road_hybrid_stage2a_micro_only_v1"
PANEL_CSV = STAGE2A_ROOT / "hybrid_stage2a_robustness_panel.csv"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage2a-root", type=Path, default=STAGE2A_ROOT)
    args = parser.parse_args()

    stage2a_root = resolve(args.stage2a_root)
    panel_csv = stage2a_root / "hybrid_stage2a_robustness_panel.csv"
    panel_rows = read_csv(panel_csv)

    sweep_rows: list[dict[str, str]] = []
    summary_rows: list[dict[str, str]] = []
    for row in panel_rows:
        inferred = infer_accounting_denominators(row)
        values = build_sweep_values(row)
        row_results = [build_sweep_row(row, inferred, value, label) for value, label in values]
        sweep_rows.extend(row_results)
        summary_rows.append(build_summary_row(row, inferred, row_results))

    sweep_csv = stage2a_root / "hybrid_stage2b_outside_intensity_sweep.csv"
    summary_csv = stage2a_root / "hybrid_stage2b_outside_intensity_sweep_summary.csv"
    report_md = stage2a_root / "HYBRID_STAGE2B_OUTSIDE_INTENSITY_SWEEP_REPORT.md"
    write_csv(sweep_csv, sweep_rows)
    write_csv(summary_csv, summary_rows)
    write_report(report_md, sweep_rows, summary_rows)

    print(f"wrote={sweep_csv}")
    print(f"wrote={summary_csv}")
    print(f"wrote={report_md}")


def infer_accounting_denominators(row: dict[str, str]) -> dict[str, float | str]:
    city_delta_pct = fnum(row["stage2a_city_delta_pct"])
    city_delta_g = fnum(row["stage2a_city_delta_g"])
    required_pct = fnum(row["required_outside_intensity_benefit_pct_all_corrected_car_km"])
    observed_pct = fnum(row["observed_outside_intensity_benefit_pct"])
    observed_credit_g = fnum(row["stage2b_observed_outside_credit_g"])

    if abs(city_delta_pct) < 1e-12:
        raise ValueError(f"Cannot infer baseline tailpipe proxy for {row['strategy_key']}")
    baseline_tailpipe_g = city_delta_g / (city_delta_pct / 100.0)

    if required_pct > 0 and city_delta_g > 0:
        outside_credit_base_g = city_delta_g / (required_pct / 100.0)
        source = "stage2a_break_even"
    elif abs(observed_pct) > 1e-12:
        outside_credit_base_g = observed_credit_g / (observed_pct / 100.0)
        source = "observed_outside_credit"
    else:
        outside_credit_base_g = 0.0
        source = "not_available"

    return {
        "baseline_tailpipe_g": baseline_tailpipe_g,
        "outside_credit_base_g": outside_credit_base_g,
        "denominator_source": source,
    }


def build_sweep_values(row: dict[str, str]) -> list[tuple[float, str]]:
    required = fnum(row["required_outside_intensity_benefit_pct_all_corrected_car_km"])
    observed = fnum(row["observed_outside_intensity_benefit_pct"])
    values: list[tuple[float, str]] = []

    def add(value: float, label: str) -> None:
        rounded = round(value, 6)
        if any(abs(existing - rounded) < 1e-9 for existing, _ in values):
            return
        values.append((rounded, label))

    add(0.0, "no_outside_credit")
    add(observed, "observed_sumo_outside")
    add(required, "exact_break_even")

    if required > 0:
        for multiplier in [0.25, 0.50, 0.75, 1.00, 1.25, 1.50, 2.00]:
            add(required * multiplier, f"{multiplier:.2f}x_break_even")
        for delta in [-0.10, -0.05, -0.025, 0.025, 0.05, 0.10]:
            candidate = required + delta
            if candidate >= 0:
                sign = "plus" if delta > 0 else "minus"
                add(candidate, f"break_even_{sign}_{abs(delta):.3f}pp")
    else:
        for value in [0.025, 0.050, 0.100, 0.250, 0.500]:
            add(value, f"positive_sensitivity_{value:.3f}pct")

    values.sort(key=lambda item: item[0])
    return values


def build_sweep_row(
    row: dict[str, str],
    inferred: dict[str, float | str],
    assumed_outside_benefit_pct: float,
    assumption_label: str,
) -> dict[str, str]:
    city_delta_g = fnum(row["stage2a_city_delta_g"])
    city_delta_pct = fnum(row["stage2a_city_delta_pct"])
    baseline_tailpipe_g = float(inferred["baseline_tailpipe_g"])
    outside_credit_base_g = float(inferred["outside_credit_base_g"])
    outside_credit_g = outside_credit_base_g * assumed_outside_benefit_pct / 100.0
    stage2b_delta_g = city_delta_g - outside_credit_g
    stage2b_delta_pct = stage2b_delta_g / baseline_tailpipe_g * 100.0
    required = fnum(row["required_outside_intensity_benefit_pct_all_corrected_car_km"])
    observed = fnum(row["observed_outside_intensity_benefit_pct"])

    return {
        "strategy_key": row["strategy_key"],
        "penetration_rate": row["penetration_rate"],
        "assumption_label": assumption_label,
        "assumed_outside_intensity_benefit_pct": fmt(assumed_outside_benefit_pct),
        "stage2a_city_delta_pct": fmt(city_delta_pct),
        "stage2b_accounting_city_delta_pct": fmt(stage2b_delta_pct),
        "stage2b_accounting_city_delta_g": fmt(stage2b_delta_g),
        "outside_credit_g": fmt(outside_credit_g),
        "stage2b_accounting_direction": direction(stage2b_delta_pct),
        "required_outside_intensity_benefit_pct": fmt(required),
        "observed_outside_intensity_benefit_pct": fmt(observed),
        "margin_to_required_pct": fmt(assumed_outside_benefit_pct - required),
        "denominator_source": str(inferred["denominator_source"]),
        "interpretation": interpret_sweep_row(row, assumed_outside_benefit_pct, stage2b_delta_pct),
    }


def build_summary_row(
    row: dict[str, str],
    inferred: dict[str, float | str],
    sweep_rows: list[dict[str, str]],
) -> dict[str, str]:
    preserved = [item for item in sweep_rows if item["stage2b_accounting_direction"] == "benefit_preserved"]
    first_preserved = min(preserved, key=lambda item: fnum(item["assumed_outside_intensity_benefit_pct"])) if preserved else None
    observed_row = next(item for item in sweep_rows if item["assumption_label"] == "observed_sumo_outside")
    required = fnum(row["required_outside_intensity_benefit_pct_all_corrected_car_km"])
    observed = fnum(row["observed_outside_intensity_benefit_pct"])

    return {
        "strategy_key": row["strategy_key"],
        "penetration_rate": row["penetration_rate"],
        "stage2a_direction": row["stage2a_direction"],
        "stage2a_city_delta_pct": row["stage2a_city_delta_pct"],
        "required_outside_intensity_benefit_pct": fmt(required),
        "observed_outside_intensity_benefit_pct": fmt(observed),
        "observed_stage2b_accounting_delta_pct": observed_row["stage2b_accounting_city_delta_pct"],
        "observed_stage2b_accounting_direction": observed_row["stage2b_accounting_direction"],
        "lowest_swept_preserved_outside_benefit_pct": first_preserved["assumed_outside_intensity_benefit_pct"] if first_preserved else "",
        "outside_credit_base_g": fmt(float(inferred["outside_credit_base_g"])),
        "denominator_source": str(inferred["denominator_source"]),
        "summary_reading": summary_reading(row, observed_row),
    }


def interpret_sweep_row(row: dict[str, str], assumed_outside_benefit_pct: float, delta_pct: float) -> str:
    if row["stage2a_direction"] == "benefit_preserved" and delta_pct < 0:
        return "preserved even without outside-credit dependence"
    if delta_pct < 0:
        return "preserved under accounting-only outside-intensity credit"
    required = fnum(row["required_outside_intensity_benefit_pct_all_corrected_car_km"])
    if required > 0 and assumed_outside_benefit_pct < required:
        return "below break-even; needs more outside benefit or lower rebound"
    return "not preserved; inspect denominator and rebound assumptions"


def summary_reading(row: dict[str, str], observed_row: dict[str, str]) -> str:
    if row["stage2a_direction"] == "benefit_preserved":
        return "Stage 2A already preserved; Stage 2B is a sensitivity rather than a required rescue."
    if observed_row["stage2b_accounting_direction"] == "benefit_preserved":
        return "Observed SUMO outside-route benefit is sufficient in accounting-only Stage 2B, but behavior-coupled deployment remains unproven."
    return "Observed outside-route evidence is insufficient; route/cost guard, demand guard, broader coverage or stronger outside benefit is needed."


def direction(delta_pct: float) -> str:
    return "benefit_preserved" if delta_pct < 0 else "benefit_reversed"


def write_report(path: Path, sweep_rows: list[dict[str, str]], summary_rows: list[dict[str, str]]) -> None:
    lines = [
        "# Hybrid Stage 2B Outside-Intensity Accounting Sweep",
        "",
        "Status: complete.",
        "",
        "## Purpose",
        "",
        "This report turns the Stage 2A robustness panel into a Stage 2B accounting-only outside-intensity sweep. It asks how much outside-region CO2/km benefit would need to be credited to the corrected car-km exposure for the Open Berlin B3 city proxy to become preserved.",
        "",
        "This is not a behavior-coupled deployment result. It does not change MATSim route, departure-time or mode choice. It only tests the emissions accounting boundary:",
        "",
        "```text",
        "E_city = E_SUMO_or_proxy_micro_signal + E_MATSim_outside_region - outside_intensity_credit",
        "```",
        "",
        "## Summary",
        "",
        "| strategy | p | Stage 2A city % | required outside benefit % | observed outside benefit % | observed Stage 2B city % | observed sign | reading |",
        "|---|---:|---:|---:|---:|---:|---|---|",
    ]
    for row in summary_rows:
        lines.append(
            "| `{strategy_key}` | {penetration_rate} | {stage2a_city_delta_pct} | "
            "{required_outside_intensity_benefit_pct} | {observed_outside_intensity_benefit_pct} | "
            "{observed_stage2b_accounting_delta_pct} | {observed_stage2b_accounting_direction} | "
            "{summary_reading} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## Boundary Interpretation",
            "",
            "- `trip_wide_mild_eco_weaker_p025` is already preserved in Stage 2A. Outside-intensity credit is not required for its sign.",
            "- `trip_wide_mild_eco_balanced_p100` is not rescued by observed outside evidence because the observed outside-route intensity signal is adverse. It needs either a positive outside benefit, lower route/cost rebound, demand management, or broader bottleneck coverage.",
            "- `trip_wide_mild_eco_weaker_p100` crosses the accounting boundary if its observed outside-route benefit is credited. This is a useful deployment-boundary candidate, but it is still an accounting result until the outside-region benefit and behavior side effects are represented together.",
            "",
            "## Manuscript-Safe Finding",
            "",
            "The Stage 2B accounting sweep shows that city-scale preservation is not determined by the micro-region benefit alone. It depends on whether the outside-network intensity benefit and the route/demand exposure term jointly cross the break-even boundary. This supports a conditional deployment framing: preserved benefit is possible, but only under quantified outside-intensity, route-cost and demand-response conditions.",
            "",
            "## Next Step",
            "",
            "The next executable step should be a route/cost and demand-guard boundary test for the full-penetration cases. `balanced_p100` needs a guard or stronger outside benefit; `weaker_p100` should be tested as an accounting-preserved candidate under explicit outside-benefit credit, then checked against route/cost side effects.",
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


if __name__ == "__main__":
    main()
