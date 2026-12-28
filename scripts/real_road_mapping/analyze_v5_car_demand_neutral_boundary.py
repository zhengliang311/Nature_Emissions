from __future__ import annotations

import argparse
import csv
import gzip
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_ROOT = (
    ROOT / "05_experiment_runs" / "phase3_open_berlin_panel_cpu1_b3_20it_v5_offline_inputs"
)
DEFAULT_RESULT_DIR = (
    ROOT / "05_experiment_runs" / "phase3_open_berlin_panel_cpu1_b3_20it_v5_demand_neutral_boundary"
)

CAR_CO2_G_PER_KM = 180.0
IDLE_CO2_G_PER_S = 0.45
STOP_GO_EXCESS_CO2_G_PER_S = 0.12
FREEFLOW_SPEED_MPS = 13.89


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--baseline-dir", default="B3_20it_uncorrected_baseline")
    parser.add_argument("--corrected-dir", default="B3_20it_time_windowed_trip_wide_mild_eco_weaker_p100")
    parser.add_argument("--strategy-key", default="trip_wide_mild_eco_weaker_p100")
    parser.add_argument("--result-dir", type=Path, default=DEFAULT_RESULT_DIR)
    args = parser.parse_args()

    output_root = resolve(args.output_root)
    result_dir = resolve(args.result_dir)
    result_dir.mkdir(parents=True, exist_ok=True)

    baseline_path = find_trips_file(output_root / args.baseline_dir)
    corrected_path = find_trips_file(output_root / args.corrected_dir)
    if not baseline_path:
        raise SystemExit(f"Missing baseline trips under {output_root / args.baseline_dir}")
    if not corrected_path:
        raise SystemExit(f"Missing corrected trips under {output_root / args.corrected_dir}")

    baseline = load_trips(baseline_path)
    corrected = load_trips(corrected_path)
    rows = analyze_boundary(
        baseline=baseline,
        corrected=corrected,
        strategy_key=args.strategy_key,
        baseline_dir=args.baseline_dir,
        corrected_dir=args.corrected_dir,
    )
    summary = rows["summary"]
    transition_rows = rows["transitions"]
    top_rows = rows["top_induced"]

    write_csv(result_dir / "v5_car_demand_neutral_boundary_summary.csv", [summary])
    write_csv(result_dir / "v5_car_demand_neutral_mode_transitions.csv", transition_rows)
    write_csv(result_dir / "v5_car_demand_neutral_top_induced_trips.csv", top_rows)
    write_report(
        result_dir / "V5_CAR_DEMAND_NEUTRAL_BOUNDARY_REPORT.md",
        summary=summary,
        transition_rows=transition_rows,
        top_rows=top_rows,
        baseline_path=baseline_path,
        corrected_path=corrected_path,
    )
    print(f"wrote={result_dir / 'V5_CAR_DEMAND_NEUTRAL_BOUNDARY_REPORT.md'}")
    print(
        "trip_guard_delta_pct={trip_level_guard_delta_pct} "
        "person_guard_delta_pct={person_level_guard_delta_pct} "
        "observed_delta_pct={observed_delta_pct}".format(**summary)
    )


def analyze_boundary(
    baseline: dict[tuple[str, str], dict[str, str]],
    corrected: dict[tuple[str, str], dict[str, str]],
    strategy_key: str,
    baseline_dir: str,
    corrected_dir: str,
) -> dict[str, list[dict[str, str]] | dict[str, str]]:
    baseline_person_has_car = defaultdict(bool)
    for row in baseline.values():
        if row["main_mode"] == "car":
            baseline_person_has_car[row["person"]] = True

    baseline_total = sum(proxy_for(row).total_g for row in baseline.values() if row["main_mode"] == "car")
    corrected_total = sum(proxy_for(row).total_g for row in corrected.values() if row["main_mode"] == "car")
    observed_delta_g = corrected_total - baseline_total
    observed_delta_pct = pct(observed_delta_g, baseline_total)

    transitions: Counter[tuple[str, str]] = Counter()
    transition_proxy = defaultdict(float)
    transition_distance = defaultdict(float)

    trip_level_induced_g = 0.0
    trip_level_induced_km = 0.0
    trip_level_induced_count = 0
    person_level_induced_g = 0.0
    person_level_induced_km = 0.0
    person_level_induced_count = 0
    top_induced: list[dict[str, str]] = []

    all_keys = sorted(set(baseline) | set(corrected))
    for key in all_keys:
        b = baseline.get(key)
        c = corrected.get(key)
        b_mode = b["main_mode"] if b else "missing"
        c_mode = c["main_mode"] if c else "missing"
        transitions[(b_mode, c_mode)] += 1
        if c and c_mode == "car":
            proxy = proxy_for(c)
            transition_proxy[(b_mode, c_mode)] += proxy.total_g
            transition_distance[(b_mode, c_mode)] += proxy.distance_km
            if b_mode != "car":
                trip_level_induced_count += 1
                trip_level_induced_g += proxy.total_g
                trip_level_induced_km += proxy.distance_km
                top_induced.append(induced_row(c, b_mode, proxy, "trip_level_noncar_to_car"))
            if not baseline_person_has_car[c["person"]]:
                person_level_induced_count += 1
                person_level_induced_g += proxy.total_g
                person_level_induced_km += proxy.distance_km

    trip_guard_total = corrected_total - trip_level_induced_g
    person_guard_total = corrected_total - person_level_induced_g
    trip_guard_delta_g = trip_guard_total - baseline_total
    person_guard_delta_g = person_guard_total - baseline_total

    top_induced.sort(key=lambda row: fnum(row["corrected_tailpipe_proxy_g"]), reverse=True)
    top_induced = top_induced[:100]

    summary = {
        "strategy_key": strategy_key,
        "baseline_dir": baseline_dir,
        "corrected_dir": corrected_dir,
        "baseline_trip_count": str(len(baseline)),
        "corrected_trip_count": str(len(corrected)),
        "baseline_car_trip_count": str(sum(1 for row in baseline.values() if row["main_mode"] == "car")),
        "corrected_car_trip_count": str(sum(1 for row in corrected.values() if row["main_mode"] == "car")),
        "observed_delta_car_trip_count": str(
            sum(1 for row in corrected.values() if row["main_mode"] == "car")
            - sum(1 for row in baseline.values() if row["main_mode"] == "car")
        ),
        "baseline_tailpipe_proxy_g": fmt(baseline_total),
        "corrected_tailpipe_proxy_g": fmt(corrected_total),
        "observed_delta_g": fmt(observed_delta_g),
        "observed_delta_pct": fmt(observed_delta_pct),
        "trip_level_induced_car_trip_count": str(trip_level_induced_count),
        "trip_level_induced_car_distance_km": fmt(trip_level_induced_km),
        "trip_level_induced_tailpipe_proxy_g": fmt(trip_level_induced_g),
        "trip_level_induced_share_of_corrected_car_proxy_pct": fmt(pct(trip_level_induced_g, corrected_total)),
        "trip_level_break_even_removal_fraction": fmt(
            observed_delta_g / trip_level_induced_g if trip_level_induced_g else 0.0
        ),
        "trip_level_guarded_corrected_tailpipe_proxy_g": fmt(trip_guard_total),
        "trip_level_guard_delta_g": fmt(trip_guard_delta_g),
        "trip_level_guard_delta_pct": fmt(pct(trip_guard_delta_g, baseline_total)),
        "trip_level_guard_direction": direction(trip_guard_delta_g),
        "person_level_induced_car_trip_count": str(person_level_induced_count),
        "person_level_induced_car_distance_km": fmt(person_level_induced_km),
        "person_level_induced_tailpipe_proxy_g": fmt(person_level_induced_g),
        "person_level_induced_share_of_corrected_car_proxy_pct": fmt(pct(person_level_induced_g, corrected_total)),
        "person_level_break_even_removal_fraction": fmt(
            observed_delta_g / person_level_induced_g if person_level_induced_g else 0.0
        ),
        "person_level_guarded_corrected_tailpipe_proxy_g": fmt(person_guard_total),
        "person_level_guard_delta_g": fmt(person_guard_delta_g),
        "person_level_guard_delta_pct": fmt(pct(person_guard_delta_g, baseline_total)),
        "person_level_guard_direction": direction(person_guard_delta_g),
    }

    transition_rows = []
    for (b_mode, c_mode), count in sorted(transitions.items()):
        transition_rows.append(
            {
                "baseline_mode": b_mode,
                "corrected_mode": c_mode,
                "trip_count": str(count),
                "corrected_car_distance_km": fmt(transition_distance[(b_mode, c_mode)]),
                "corrected_car_tailpipe_proxy_g": fmt(transition_proxy[(b_mode, c_mode)]),
            }
        )

    return {"summary": summary, "transitions": transition_rows, "top_induced": top_induced}


class Proxy:
    def __init__(self, distance_km: float, wait_s: float, travel_s: float) -> None:
        self.distance_km = distance_km
        self.wait_s = wait_s
        self.travel_s = travel_s
        freeflow_s = (distance_km * 1000.0) / FREEFLOW_SPEED_MPS if FREEFLOW_SPEED_MPS else 0.0
        self.moving_excess_s = max(0.0, travel_s - wait_s - freeflow_s)
        self.distance_g = distance_km * CAR_CO2_G_PER_KM
        self.idle_g = wait_s * IDLE_CO2_G_PER_S
        self.stop_go_g = self.moving_excess_s * STOP_GO_EXCESS_CO2_G_PER_S
        self.total_g = self.distance_g + self.idle_g + self.stop_go_g


def proxy_for(row: dict[str, str]) -> Proxy:
    distance_km = fnum(row["traveled_distance"]) / 1000.0
    wait_s = parse_time(row["wait_time"])
    travel_s = parse_time(row["trav_time"])
    return Proxy(distance_km, wait_s, travel_s)


def induced_row(row: dict[str, str], baseline_mode: str, proxy: Proxy, boundary: str) -> dict[str, str]:
    return {
        "boundary": boundary,
        "person": row["person"],
        "trip_number": row["trip_number"],
        "trip_id": row["trip_id"],
        "baseline_mode": baseline_mode,
        "corrected_mode": row["main_mode"],
        "dep_time": row["dep_time"],
        "corrected_distance_km": fmt(proxy.distance_km),
        "corrected_travel_time_s": fmt(proxy.travel_s),
        "corrected_wait_time_s": fmt(proxy.wait_s),
        "corrected_moving_excess_s": fmt(proxy.moving_excess_s),
        "corrected_tailpipe_proxy_g": fmt(proxy.total_g),
        "start_activity_type": row.get("start_activity_type", ""),
        "end_activity_type": row.get("end_activity_type", ""),
        "start_link": row.get("start_link", ""),
        "end_link": row.get("end_link", ""),
    }


def load_trips(path: Path) -> dict[tuple[str, str], dict[str, str]]:
    rows: dict[tuple[str, str], dict[str, str]] = {}
    with gzip.open(path, "rt", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        for row in reader:
            key = (row["person"], row["trip_number"])
            rows[key] = row
    return rows


def find_trips_file(run_dir: Path) -> Path | None:
    matches = sorted(run_dir.glob("*.output_trips.csv.gz"))
    if not matches:
        matches = sorted(run_dir.glob("*output_trips.csv.gz"))
    return matches[0] if matches else None


def write_report(
    path: Path,
    summary: dict[str, str],
    transition_rows: list[dict[str, str]],
    top_rows: list[dict[str, str]],
    baseline_path: Path,
    corrected_path: Path,
) -> None:
    lines = [
        "# V5 Car-Demand-Neutral Boundary Report",
        "",
        "## Scope",
        "",
        f"- baseline trips: `{baseline_path}`",
        f"- corrected trips: `{corrected_path}`",
        f"- strategy: `{summary['strategy_key']}`",
        "",
        "## Main Result",
        "",
        "| boundary | induced car trips removed | induced proxy removed | city delta after boundary | direction |",
        "|---|---:|---:|---:|---|",
        (
            "| observed B3 | `0` | `0 g` | "
            f"`{summary['observed_delta_pct']}%` | `benefit_reversed` |"
        ),
        (
            "| trip-level non-car-to-car neutral | "
            f"`{summary['trip_level_induced_car_trip_count']}` | "
            f"`{summary['trip_level_induced_tailpipe_proxy_g']} g` | "
            f"`{summary['trip_level_guard_delta_pct']}%` | "
            f"`{summary['trip_level_guard_direction']}` |"
        ),
        (
            "| person-level baseline-zero-car neutral | "
            f"`{summary['person_level_induced_car_trip_count']}` | "
            f"`{summary['person_level_induced_tailpipe_proxy_g']} g` | "
            f"`{summary['person_level_guard_delta_pct']}%` | "
            f"`{summary['person_level_guard_direction']}` |"
        ),
        "",
        "## Key Numbers",
        "",
        f"- observed city proxy delta: `{summary['observed_delta_pct']}%`",
        f"- observed car-trip change: `{summary['observed_delta_car_trip_count']}`",
        f"- trip-level induced car trips: `{summary['trip_level_induced_car_trip_count']}`",
        f"- trip-level break-even removal fraction: `{summary['trip_level_break_even_removal_fraction']}`",
        f"- person-level induced car trips: `{summary['person_level_induced_car_trip_count']}`",
        f"- person-level break-even removal fraction: `{summary['person_level_break_even_removal_fraction']}`",
        "",
        "## Mode Transitions",
        "",
        "| baseline mode | corrected mode | trips | corrected car proxy |",
        "|---|---|---:|---:|",
    ]
    for row in transition_rows:
        if row["corrected_mode"] == "car" or row["baseline_mode"] == "car":
            lines.append(
                "| {baseline_mode} | {corrected_mode} | {trip_count} | {corrected_car_tailpipe_proxy_g} |".format(
                    **row
                )
            )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This is an accounting boundary, not a rerun of MATSim. It asks what the V5 B3 city proxy would become if induced non-car-to-car car exposure were disallowed after the fact.",
            "",
            "The trip-level boundary is stricter at the trip transition level: any baseline non-car trip that becomes a corrected car trip is removed from corrected car emissions. The person-level boundary is narrower: only corrected car trips from people with no baseline car trips are removed.",
            "",
            "A deployment run would need to enforce the same boundary inside replanning. This accounting result is the minimum diagnostic before building that heavier runtime constraint.",
            "",
            "## Largest Trip-Level Induced Car Trips",
            "",
            "| person | trip | baseline mode | distance km | proxy g | OD activity |",
            "|---|---:|---|---:|---:|---|",
        ]
    )
    for row in top_rows[:20]:
        lines.append(
            "| {person} | {trip_number} | {baseline_mode} | {corrected_distance_km} | "
            "{corrected_tailpipe_proxy_g} | {start_activity_type}->{end_activity_type} |".format(**row)
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_csv(path: Path, rows: Iterable[dict[str, str]]) -> None:
    rows = list(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def parse_time(value: str) -> float:
    if not value:
        return 0.0
    parts = value.split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    return fnum(value)


def pct(delta: float, base: float) -> float:
    return delta / base * 100.0 if base else 0.0


def direction(delta_g: float) -> str:
    return "benefit_preserved" if delta_g < 0 else "benefit_reversed"


def fnum(value: str | float | int) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def fmt(value: float, digits: int = 6) -> str:
    return f"{value:.{digits}f}"


def resolve(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path


if __name__ == "__main__":
    main()
