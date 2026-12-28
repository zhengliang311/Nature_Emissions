"""Summarize quantitative D3 deployment-boundary calibration results."""

from __future__ import annotations

import argparse
import csv
import statistics
from pathlib import Path

import prepare_d3_calibration_sweep as calibration
import summarize_eco_strategy_emissions_amf as static_amf
import summarize_emissions_amf_proxy as emissions


ROOT = Path(__file__).resolve().parents[2]
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
PHASE3_RUNS = PHASE3 / "runs"
ECO_DIR = PHASE3 / "sumo_eco_variant_spine_v1"
TRACI_DIR = PHASE3 / "sumo_traci_discharge_protected_v1"
BOUNDARY_DIR = PHASE3 / "feedback_neutrality_boundary_v1"
OUTPUT_DIR = PHASE3 / "d3_feedback_neutral_calibration_sweep_v1"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", default=",".join(calibration.DEFAULT_CELLS))
    parser.add_argument("--route-guards", default="")
    parser.add_argument("--demand-guards", default="")
    parser.add_argument("--seeds", default="")
    parser.add_argument("--manifest", default=str(calibration.CALIBRATION_MANIFEST.relative_to(ROOT)))
    parser.add_argument("--output-dir", default=str(OUTPUT_DIR.relative_to(ROOT)))
    args = parser.parse_args()

    cells = sorted(parse_set(args.cells))
    route_guards = parse_optional_levels(args.route_guards)
    demand_guards = parse_optional_levels(args.demand_guards)
    seeds = parse_optional_ints(args.seeds)
    manifest_path = rooted_path(args.manifest)
    output_dir = rooted_path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    manifest_rows = [
        row
        for row in read_csv(manifest_path)
        if row["sweep_cell_id"] in cells
        and (route_guards is None or row["route_guard"] in route_guards)
        and (demand_guards is None or row["demand_guard"] in demand_guards)
        and (seeds is None or row.get("random_seed", "") in seeds)
    ]
    if not manifest_rows:
        raise SystemExit("No calibration manifest rows selected.")

    human_sumo = {
        row["sweep_cell_id"]: row
        for row in read_csv(ECO_DIR / "eco_variant_sumo_summary.csv")
        if row["eco_strategy"] == "human" and row["sweep_cell_id"] in cells
    }
    traci_sumo = {
        row["sweep_cell_id"]: row
        for row in read_csv(TRACI_DIR / "summary" / "traci_discharge_sumo_summary.csv")
        if row["sweep_cell_id"] in cells
    }
    boundary = {
        (row["sweep_cell_id"], row["case_id"]): row
        for row in read_csv(BOUNDARY_DIR / "feedback_neutrality_boundary_cases.csv")
        if row["sweep_cell_id"] in cells
    }

    human_city_cache: dict[str, dict[str, float | int | str]] = {}
    city_rows: list[dict[str, str]] = []
    amf_rows: list[dict[str, str]] = []
    for manifest in manifest_rows:
        cell = manifest["sweep_cell_id"]
        human_run = static_amf.feedback_run_name(cell, "human")
        human_city = human_city_cache.setdefault(
            cell,
            emissions.summarize_matsim_run(PHASE3_RUNS / human_run),
        )
        calibration_city = emissions.summarize_matsim_run(PHASE3_RUNS / manifest["output_dir"])
        city_rows.append(city_row(manifest, calibration_city))
        amf_rows.append(
            compare(
                manifest=manifest,
                human_city=human_city,
                calibration_city=calibration_city,
                human_sumo=human_sumo[cell],
                traci_sumo=traci_sumo[cell],
                boundary=boundary,
            )
        )

    amf_rows.sort(
        key=lambda row: (
            row["sweep_cell_id"],
            float(row["route_guard"]),
            float(row["demand_guard"]),
        )
    )
    city_rows.sort(
        key=lambda row: (
            row["sweep_cell_id"],
            float(row["route_guard"]),
            float(row["demand_guard"]),
        )
    )
    seed_summary_rows = aggregate_seed_rows(amf_rows)
    boundary_rows = compute_boundary_rows(seed_summary_rows)

    write_csv(output_dir / "d3_calibration_city_proxy.csv", city_rows)
    write_csv(output_dir / "d3_calibration_amf.csv", amf_rows)
    write_csv(output_dir / "d3_calibration_seed_summary.csv", seed_summary_rows)
    write_csv(output_dir / "d3_calibration_boundary_by_cell.csv", boundary_rows)
    write_report(output_dir / "D3_CALIBRATION_SWEEP_REPORT.md", seed_summary_rows, boundary_rows)
    print(f"Wrote D3 calibration sweep outputs to {output_dir}")


def city_row(manifest: dict[str, str], summary: dict[str, float | int | str]) -> dict[str, str]:
    return {
        "sweep_cell_id": manifest["sweep_cell_id"],
        "route_guard": manifest["route_guard"],
        "demand_guard": manifest["demand_guard"],
        "random_seed": manifest.get("random_seed", ""),
        "feedback_run": manifest["output_dir"],
        "guarded_noncar_agents": manifest["guarded_noncar_agents"],
        "unguarded_noncar_agents": manifest["unguarded_noncar_agents"],
        **{key: emissions.fmt(value) if isinstance(value, float) else str(value) for key, value in summary.items()},
    }


def compare(
    manifest: dict[str, str],
    human_city: dict[str, float | int | str],
    calibration_city: dict[str, float | int | str],
    human_sumo: dict[str, str],
    traci_sumo: dict[str, str],
    boundary: dict[tuple[str, str], dict[str, str]],
) -> dict[str, str]:
    cell = manifest["sweep_cell_id"]
    route_guard = float(manifest["route_guard"])
    demand_guard = float(manifest["demand_guard"])

    human_total = float(human_city["tailpipe_proxy_g"])
    calibration_total = float(calibration_city["tailpipe_proxy_g"])
    city_delta = calibration_total - human_total
    city_delta_pct = city_delta / human_total if human_total else 0.0

    human_micro = float(human_sumo["excess_vsp_proxy_pct_vs_distance"])
    traci_micro = float(traci_sumo["excess_vsp_proxy_pct_vs_distance"])
    micro_delta = traci_micro - human_micro
    amf = city_delta_pct / micro_delta if micro_delta else 0.0
    direction = static_amf.classify_direction(micro_delta, city_delta_pct)

    human_car_km = float(human_city["car_distance_km_total"])
    calibration_car_km = float(calibration_city["car_distance_km_total"])
    car_km_delta = calibration_car_km - human_car_km
    car_km_delta_pct = car_km_delta / human_car_km if human_car_km else 0.0
    car_share_delta = float(calibration_city["car_trip_share"]) - float(human_city["car_trip_share"])

    accounting = boundary[(cell, "D3_integrated_feedback_neutral")]
    observed = boundary[(cell, "D0_discharge_only_observed")]
    accounting_residual = float(accounting["residual_city_delta_pct"])
    observed_residual = float(observed["residual_city_delta_pct"])
    return {
        "sweep_cell_id": cell,
        "route_guard": calibration.fmt_level(route_guard),
        "demand_guard": calibration.fmt_level(demand_guard),
        "random_seed": manifest.get("random_seed", ""),
        "guard_sum": emissions.fmt(route_guard + demand_guard),
        "guard_max": emissions.fmt(max(route_guard, demand_guard)),
        "guarded_noncar_agents": manifest["guarded_noncar_agents"],
        "unguarded_noncar_agents": manifest["unguarded_noncar_agents"],
        "micro_delta_excess_vsp_pct_vs_human": emissions.fmt(micro_delta),
        "city_tailpipe_proxy_human_g": emissions.fmt(human_total),
        "city_tailpipe_proxy_calibration_g": emissions.fmt(calibration_total),
        "city_delta_tailpipe_proxy_g": emissions.fmt(city_delta),
        "city_delta_tailpipe_proxy_pct": emissions.fmt(city_delta_pct),
        "city_delta_vs_d0_observed_pct": emissions.fmt(city_delta_pct - observed_residual),
        "city_delta_vs_d3_accounting_pct": emissions.fmt(city_delta_pct - accounting_residual),
        "city_car_trip_share_human": emissions.fmt(human_city["car_trip_share"]),
        "city_car_trip_share_calibration": emissions.fmt(calibration_city["car_trip_share"]),
        "city_delta_car_trip_share": emissions.fmt(car_share_delta),
        "city_car_distance_km_human": emissions.fmt(human_car_km),
        "city_car_distance_km_calibration": emissions.fmt(calibration_car_km),
        "city_delta_car_distance_km": emissions.fmt(car_km_delta),
        "city_delta_car_distance_pct": emissions.fmt(car_km_delta_pct),
        "strategy_emissions_amf_pct_proxy": emissions.fmt(amf),
        "cross_scale_direction": direction,
        "avoids_reversal": "true" if direction != "benefit_reversed" else "false",
        "mild_envelope_pass": "true" if car_share_delta <= 0.005 and car_km_delta_pct <= 0.01 else "false",
        "neutral_envelope_pass": "true" if car_share_delta <= 0.0 and car_km_delta_pct <= 0.0 else "false",
    }


def aggregate_seed_rows(amf_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    grouped: dict[tuple[str, str, str], list[dict[str, str]]] = {}
    for row in amf_rows:
        key = (row["sweep_cell_id"], row["route_guard"], row["demand_guard"])
        grouped.setdefault(key, []).append(row)

    summary_rows: list[dict[str, str]] = []
    for (cell, route_guard, demand_guard), rows in grouped.items():
        city_values = [float(row["city_delta_tailpipe_proxy_pct"]) for row in rows]
        car_share_values = [float(row["city_delta_car_trip_share"]) for row in rows]
        car_km_values = [float(row["city_delta_car_distance_pct"]) for row in rows]
        preserved_count = sum(1 for row in rows if row["avoids_reversal"] == "true")
        city_mean = statistics.fmean(city_values)
        car_share_mean = statistics.fmean(car_share_values)
        car_km_mean = statistics.fmean(car_km_values)
        direction = "benefit_preserved" if city_mean < 0 else "benefit_reversed"
        route_value = float(route_guard)
        demand_value = float(demand_guard)
        first = rows[0]
        summary_rows.append(
            {
                "sweep_cell_id": cell,
                "route_guard": route_guard,
                "demand_guard": demand_guard,
                "guard_sum": emissions.fmt(route_value + demand_value),
                "guard_max": emissions.fmt(max(route_value, demand_value)),
                "seed_count": str(len(rows)),
                "preserved_seed_count": str(preserved_count),
                "preserved_seed_share": emissions.fmt(preserved_count / len(rows) if rows else 0.0),
                "majority_seeds_avoid_reversal": "true" if preserved_count > len(rows) / 2 else "false",
                "mean_and_majority_avoid_reversal": (
                    "true" if city_mean < 0 and preserved_count > len(rows) / 2 else "false"
                ),
                "guarded_noncar_agents": first["guarded_noncar_agents"],
                "unguarded_noncar_agents": first["unguarded_noncar_agents"],
                "micro_delta_excess_vsp_pct_vs_human": first["micro_delta_excess_vsp_pct_vs_human"],
                "city_delta_tailpipe_proxy_pct": emissions.fmt(city_mean),
                "city_delta_tailpipe_proxy_pct_std": emissions.fmt(sample_std(city_values)),
                "city_delta_tailpipe_proxy_pct_min": emissions.fmt(min(city_values)),
                "city_delta_tailpipe_proxy_pct_max": emissions.fmt(max(city_values)),
                "city_delta_car_trip_share": emissions.fmt(car_share_mean),
                "city_delta_car_trip_share_std": emissions.fmt(sample_std(car_share_values)),
                "city_delta_car_distance_pct": emissions.fmt(car_km_mean),
                "city_delta_car_distance_pct_std": emissions.fmt(sample_std(car_km_values)),
                "strategy_emissions_amf_pct_proxy": emissions.fmt(
                    statistics.fmean([float(row["strategy_emissions_amf_pct_proxy"]) for row in rows])
                ),
                "cross_scale_direction": direction,
                "avoids_reversal": "true" if city_mean < 0 else "false",
                "all_seeds_avoid_reversal": "true" if preserved_count == len(rows) else "false",
                "seed_stability_class": seed_stability_class(preserved_count, len(rows)),
                "mild_envelope_pass": "true" if car_share_mean <= 0.005 and car_km_mean <= 0.01 else "false",
                "neutral_envelope_pass": "true" if car_share_mean <= 0.0 and car_km_mean <= 0.0 else "false",
            }
        )
    return sorted(summary_rows, key=lambda row: (row["sweep_cell_id"], float(row["route_guard"]), float(row["demand_guard"])))


def seed_stability_class(preserved_count: int, seed_count: int) -> str:
    if seed_count <= 0 or preserved_count == 0:
        return "none"
    if preserved_count == seed_count:
        return "all_seeds"
    if preserved_count > seed_count / 2:
        return "majority_seeds"
    return "single_seed"


def sample_std(values: list[float]) -> float:
    return statistics.stdev(values) if len(values) > 1 else 0.0


def compute_boundary_rows(amf_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    cells = sorted({row["sweep_cell_id"] for row in amf_rows})
    for cell in cells:
        cell_rows = [row for row in amf_rows if row["sweep_cell_id"] == cell]
        preserved = [row for row in cell_rows if row["avoids_reversal"] == "true"]
        majority_preserved = [
            row
            for row in preserved
            if row.get("mean_and_majority_avoid_reversal") == "true"
        ]
        all_seed_preserved = [
            row
            for row in preserved
            if row.get("all_seeds_avoid_reversal") == "true"
        ]
        selected = select_minimum_guard(preserved)
        selected_majority = select_minimum_guard(majority_preserved)
        selected_all = select_minimum_guard(all_seed_preserved)
        nearest_break_even = min(
            cell_rows,
            key=lambda row: (
                abs(float(row["city_delta_tailpipe_proxy_pct"])),
                float(row["guard_sum"]),
            ),
        )
        for route_guard in sorted({row["route_guard"] for row in cell_rows}, key=float):
            candidates = [
                row
                for row in cell_rows
                if row["route_guard"] == route_guard and row["avoids_reversal"] == "true"
            ]
            route_boundary = select_minimum_guard(candidates, demand_only=True)
            rows.append(
                boundary_row(
                    cell=cell,
                    boundary_type=f"min_demand_given_route_{route_guard}",
                    selected=route_boundary,
                    nearest=nearest_break_even,
                )
            )
        rows.append(
            boundary_row(
                cell=cell,
                boundary_type="minimum_composite_guard",
                selected=selected,
                nearest=nearest_break_even,
            )
        )
        rows.append(
            boundary_row(
                cell=cell,
                boundary_type="minimum_composite_guard_majority_seed",
                selected=selected_majority,
                nearest=nearest_break_even,
            )
        )
        rows.append(
            boundary_row(
                cell=cell,
                boundary_type="minimum_composite_guard_all_seed",
                selected=selected_all,
                nearest=nearest_break_even,
            )
        )
        rows.append(
            boundary_row(
                cell=cell,
                boundary_type="nearest_break_even_grid_point",
                selected=nearest_break_even,
                nearest=nearest_break_even,
            )
        )
    return rows


def select_minimum_guard(
    rows: list[dict[str, str]],
    demand_only: bool = False,
) -> dict[str, str] | None:
    if not rows:
        return None
    if demand_only:
        return min(
            rows,
            key=lambda row: (
                float(row["demand_guard"]),
                abs(float(row["city_delta_tailpipe_proxy_pct"])),
            ),
        )
    return min(
        rows,
        key=lambda row: (
            float(row["guard_sum"]),
            float(row["guard_max"]),
            abs(float(row["city_delta_tailpipe_proxy_pct"])),
        ),
    )


def boundary_row(
    cell: str,
    boundary_type: str,
    selected: dict[str, str] | None,
    nearest: dict[str, str],
) -> dict[str, str]:
    if selected is None:
        return {
            "sweep_cell_id": cell,
            "boundary_type": boundary_type,
            "found_avoids_reversal": "false",
            "route_guard": "",
            "demand_guard": "",
            "city_delta_tailpipe_proxy_pct": "",
            "cross_scale_direction": "",
            "city_delta_car_trip_share": "",
            "city_delta_car_distance_pct": "",
            "nearest_break_even_route_guard": nearest["route_guard"],
            "nearest_break_even_demand_guard": nearest["demand_guard"],
            "nearest_break_even_city_delta_pct": nearest["city_delta_tailpipe_proxy_pct"],
            "seed_count": "",
            "preserved_seed_share": "",
            "majority_seeds_avoid_reversal": "",
            "mean_and_majority_avoid_reversal": "",
            "all_seeds_avoid_reversal": "",
            "seed_stability_class": "",
        }
    return {
        "sweep_cell_id": cell,
        "boundary_type": boundary_type,
        "found_avoids_reversal": selected["avoids_reversal"],
        "route_guard": selected["route_guard"],
        "demand_guard": selected["demand_guard"],
        "city_delta_tailpipe_proxy_pct": selected["city_delta_tailpipe_proxy_pct"],
        "cross_scale_direction": selected["cross_scale_direction"],
        "city_delta_car_trip_share": selected["city_delta_car_trip_share"],
        "city_delta_car_distance_pct": selected["city_delta_car_distance_pct"],
        "nearest_break_even_route_guard": nearest["route_guard"],
        "nearest_break_even_demand_guard": nearest["demand_guard"],
        "nearest_break_even_city_delta_pct": nearest["city_delta_tailpipe_proxy_pct"],
        "seed_count": selected.get("seed_count", ""),
        "preserved_seed_share": selected.get("preserved_seed_share", ""),
        "majority_seeds_avoid_reversal": selected.get("majority_seeds_avoid_reversal", ""),
        "mean_and_majority_avoid_reversal": selected.get("mean_and_majority_avoid_reversal", ""),
        "all_seeds_avoid_reversal": selected.get("all_seeds_avoid_reversal", ""),
        "seed_stability_class": selected.get("seed_stability_class", ""),
    }


def write_report(path: Path, amf_rows: list[dict[str, str]], boundary_rows: list[dict[str, str]]) -> None:
    one_dimensional_rows = compute_one_dimensional_thresholds(amf_rows)
    lines = [
        "# D3 Mild/Neutral Calibration Sweep Report",
        "",
        "## Scope",
        "",
        "This report quantifies the deployment boundary for TraCI `protected_traci_v1`. "
        "It scans two guard dimensions: `route_guard`, the fraction of SUMO-derived network side effect neutralized, "
        "and `demand_guard`, the fraction of initially non-car agents protected from induced car demand. "
        "The target is the weakest guard combination that avoids `benefit_reversed`, not the largest policy-dominated reduction.",
        "",
        f"The summary below aggregates `{sum(int(row['seed_count']) for row in amf_rows)}` MATSim B3 runs "
        f"into `{len(amf_rows)}` guard points. Mean-based boundaries use the cross-seed mean city proxy. "
        "Seed-stable boundaries additionally require a majority or all stochastic seeds to avoid reversal.",
        "",
        "## Boundary summary",
        "",
        "| cell | boundary | found | route guard | demand guard | city d proxy pct | direction | d car share | d car-km pct | seeds | preserved seed share | seed stability |",
        "|---|---|---|---:|---:|---:|---|---:|---:|---:|---:|---|",
    ]
    for row in boundary_rows:
        if row["boundary_type"] not in {
            "minimum_composite_guard",
            "minimum_composite_guard_majority_seed",
            "minimum_composite_guard_all_seed",
            "nearest_break_even_grid_point",
        }:
            continue
        lines.append(
            "| {sweep_cell_id} | {boundary_type} | {found_avoids_reversal} | {route_guard} | {demand_guard} | "
            "{city_delta_tailpipe_proxy_pct} | {cross_scale_direction} | {city_delta_car_trip_share} | "
            "{city_delta_car_distance_pct} | {seed_count} | {preserved_seed_share} | {seed_stability_class} |".format(**row)
        )
    lines.extend(
        [
            "",
            "## One-dimensional guard thresholds",
            "",
            "| cell | no-guard city d pct | demand mean threshold | demand majority threshold | demand all-seed threshold | route mean threshold | route majority threshold | route all-seed threshold | nearest mean-preserved point |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for row in one_dimensional_rows:
        lines.append(
            "| {sweep_cell_id} | {no_guard_city_delta_pct} | {demand_mean_threshold} | "
            "{demand_majority_threshold} | {demand_all_seed_threshold} | {route_mean_threshold} | "
            "{route_majority_threshold} | {route_all_seed_threshold} | "
            "{nearest_preserved_point} |".format(**row)
        )
    lines.extend(
        [
            "",
            "## Key reading",
            "",
            "- The boundary is empirical and grid-based. MATSim replanning can be non-monotone, so these values should be read as calibrated deployment-envelope points rather than a smooth closed-form policy curve.",
            "- Mean-based sign changes and seed-stable sign changes are reported separately. A near-break-even mean can still be seed-unstable, and should not be used as a final policy-equivalent threshold without that caveat.",
            "- The refined grid should therefore be read as a deployment-envelope calibration: it identifies candidate guard strengths and exposes where more seeds or a narrower local grid are still needed.",
            "- The strict D3 MVP is therefore an upper-bound package. The calibration sweep identifies weaker candidate packages that are closer to the desired deployment boundary.",
            "",
            "## Interpretation rules",
            "",
            "- `route_guard = 0` keeps the original TraCI protected network feedback; `route_guard = 1` neutralizes the route-cost side effect to baseline.",
            "- `demand_guard = 0` leaves initially non-car agents eligible to choose car; `demand_guard = 1` applies the strict induced-demand cap to all initially non-car agents.",
            "- `mild_envelope_pass` means `Delta car share <= +0.5 percentage point` and `Delta car-km <= +1%`.",
            "- `neutral_envelope_pass` means `Delta car share <= 0` and `Delta car-km <= 0`.",
            "- Boundary rows labelled `majority_seed` require the cross-seed mean to avoid reversal and more than half of stochastic seeds to avoid reversal. `all_seed` means every tested seed avoids reversal.",
            "- Because this is a synthetic mechanism model, the guard values should be interpreted as deployment-envelope strength, not as directly calibrated toll dollars or parking prices.",
            "",
            "## Output tables",
            "",
            "- `d3_calibration_amf.csv`",
            "- `d3_calibration_seed_summary.csv`",
            "- `d3_calibration_city_proxy.csv`",
            "- `d3_calibration_boundary_by_cell.csv`",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def compute_one_dimensional_thresholds(amf_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for cell in sorted({row["sweep_cell_id"] for row in amf_rows}):
        cell_rows = [row for row in amf_rows if row["sweep_cell_id"] == cell]
        no_guard = find_exact(cell_rows, "0.00", "0.00")
        demand_only_candidates = [
            row for row in cell_rows if row["route_guard"] == "0.00" and row["avoids_reversal"] == "true"
        ]
        route_only_candidates = [
            row for row in cell_rows if row["demand_guard"] == "0.00" and row["avoids_reversal"] == "true"
        ]
        demand_only_majority = [
            row for row in demand_only_candidates if row["mean_and_majority_avoid_reversal"] == "true"
        ]
        route_only_majority = [
            row for row in route_only_candidates if row["mean_and_majority_avoid_reversal"] == "true"
        ]
        demand_only_all = [
            row for row in demand_only_candidates if row["all_seeds_avoid_reversal"] == "true"
        ]
        route_only_all = [
            row for row in route_only_candidates if row["all_seeds_avoid_reversal"] == "true"
        ]
        preserved = [row for row in cell_rows if row["avoids_reversal"] == "true"]
        demand_only = min(demand_only_candidates, key=lambda row: float(row["demand_guard"]), default=None)
        route_only = min(route_only_candidates, key=lambda row: float(row["route_guard"]), default=None)
        demand_majority = min(demand_only_majority, key=lambda row: float(row["demand_guard"]), default=None)
        route_majority = min(route_only_majority, key=lambda row: float(row["route_guard"]), default=None)
        demand_all = min(demand_only_all, key=lambda row: float(row["demand_guard"]), default=None)
        route_all = min(route_only_all, key=lambda row: float(row["route_guard"]), default=None)
        nearest_preserved = min(
            preserved,
            key=lambda row: (
                abs(float(row["city_delta_tailpipe_proxy_pct"])),
                float(row["guard_sum"]),
            ),
            default=None,
        )
        rows.append(
            {
                "sweep_cell_id": cell,
                "no_guard_city_delta_pct": no_guard["city_delta_tailpipe_proxy_pct"] if no_guard else "",
                "demand_mean_threshold": demand_only["demand_guard"] if demand_only else "",
                "demand_majority_threshold": demand_majority["demand_guard"] if demand_majority else "",
                "demand_all_seed_threshold": demand_all["demand_guard"] if demand_all else "",
                "route_mean_threshold": route_only["route_guard"] if route_only else "",
                "route_majority_threshold": route_majority["route_guard"] if route_majority else "",
                "route_all_seed_threshold": route_all["route_guard"] if route_all else "",
                "nearest_preserved_point": format_point(nearest_preserved),
            }
        )
    return rows


def find_exact(rows: list[dict[str, str]], route_guard: str, demand_guard: str) -> dict[str, str] | None:
    for row in rows:
        if row["route_guard"] == route_guard and row["demand_guard"] == demand_guard:
            return row
    return None


def format_point(row: dict[str, str] | None) -> str:
    if row is None:
        return ""
    return (
        f"rg={row['route_guard']}, dg={row['demand_guard']}, "
        f"d={row['city_delta_tailpipe_proxy_pct']}"
    )


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def parse_set(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def parse_optional_levels(value: str) -> set[str] | None:
    if not value.strip():
        return None
    return {calibration.fmt_level(float(item.strip())) for item in value.split(",") if item.strip()}


def parse_optional_ints(value: str) -> set[str] | None:
    if not value.strip():
        return None
    return {str(int(item.strip())) for item in value.split(",") if item.strip()}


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


if __name__ == "__main__":
    main()
