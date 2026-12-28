"""Compute SUMO/MATSim emissions proxy and cross-scale AMF tables.

The proxy is intentionally lightweight and transparent. It converts the
existing travel-time feedback experiments into an emissions-oriented index
without claiming calibrated fuel or CO2 outputs.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import statistics
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PHASE2_RUNS = ROOT / "05_experiment_runs" / "phase2_matsim_synthetic_behavior_ablation" / "runs"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
PHASE3_RUNS = PHASE3 / "runs"
OUTPUT_DIR = PHASE3 / "emissions_proxy"

SUMMARY_SOURCES = (
    ("freespeed_only", PHASE3 / "summary_sumo_sweep_feedback_v1_20it.csv"),
    ("time_windowed_capacity", PHASE3 / "summary_sumo_sweep_twcap_feedback_v1_20it.csv"),
)

CAR_CO2_G_PER_KM = 180.0
IDLE_CO2_G_PER_S = 0.45
STOP_GO_EXCESS_CO2_G_PER_S = 0.12
FREEFLOW_SPEED_MPS = 13.89


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=str(OUTPUT_DIR.relative_to(ROOT)))
    args = parser.parse_args()

    output_dir = rooted_path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    amf_rows: list[dict[str, str]] = []
    matsim_rows_by_run: dict[str, dict[str, str]] = {}
    sumo_rows_by_run: dict[str, dict[str, str]] = {}
    matsim_cache: dict[Path, dict[str, float | int | str]] = {}
    sumo_cache: dict[str, dict[str, float | int | str]] = {}

    for feedback_family, summary_path in SUMMARY_SOURCES:
        for row in read_csv(summary_path):
            source_run_id = row["source_run_id"]
            baseline_dir = PHASE2_RUNS / row["baseline_run"]
            feedback_dir = PHASE3_RUNS / row["sumo_derived_feedback_run"]

            baseline = matsim_cache.setdefault(baseline_dir, summarize_matsim_run(baseline_dir))
            feedback = matsim_cache.setdefault(feedback_dir, summarize_matsim_run(feedback_dir))
            sumo = sumo_cache.setdefault(source_run_id, summarize_sumo_run(source_run_id))

            matsim_rows_by_run[str(baseline_dir.relative_to(ROOT))] = matsim_to_row("baseline", baseline)
            matsim_rows_by_run[str(feedback_dir.relative_to(ROOT))] = matsim_to_row(feedback_family, feedback)
            sumo_rows_by_run[source_run_id] = sumo_to_row(sumo)

            amf_rows.append(compare_emissions_proxy(feedback_family, row, baseline, feedback, sumo))

    sumo_rows = sorted(sumo_rows_by_run.values(), key=lambda item: (item["sweep_cell_id"], item["variant_key"]))
    matsim_rows = sorted(matsim_rows_by_run.values(), key=lambda item: item["run_dir"])
    amf_rows = sorted(amf_rows, key=lambda item: (item["feedback_family"], item["sweep_cell_id"], item["variant"]))

    write_csv(output_dir / "sumo_micro_vsp_proxy_selected_spine.csv", sumo_rows)
    write_csv(output_dir / "matsim_city_emissions_proxy_selected_spine.csv", matsim_rows)
    write_csv(output_dir / "emissions_amf_proxy_selected_spine.csv", amf_rows)
    write_method(output_dir / "EMISSIONS_PROXY_METHOD.md")
    write_report(output_dir / "EMISSIONS_AMF_PROXY_REPORT.md", amf_rows)

    print(f"Wrote emissions proxy outputs to {output_dir}")


def rooted_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def read_gzip_semicolon_csv(path: Path) -> list[dict[str, str]]:
    with gzip.open(path, "rt", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter=";"))


def summarize_matsim_run(run_dir: Path) -> dict[str, float | int | str]:
    trips = read_gzip_semicolon_csv(run_dir / "output_trips.csv.gz")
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
        distance_m = safe_float(row["traveled_distance"])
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
        "run_dir": run_dir.relative_to(ROOT).as_posix(),
        "person_count": person_count,
        "trip_count": trip_count,
        "car_trip_count": car_trip_count,
        "pt_trip_count": mode_counts.get("pt", 0),
        "walk_trip_count": mode_counts.get("walk", 0),
        "car_trip_share": car_trip_count / trip_count if trip_count else 0.0,
        "car_distance_km_total": car_distance_km_total,
        "mean_car_distance_km": safe_mean([safe_float(row["traveled_distance"]) / 1000.0 for row in car_rows]),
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


def summarize_sumo_run(source_run_id: str) -> dict[str, float | int | str]:
    run_dir = PHASE3_RUNS / f"sumo_sweep_{source_run_id}"
    tripinfo_path = run_dir / "tripinfo.xml"
    root = ET.parse(tripinfo_path).getroot()
    trips = root.findall("./tripinfo")

    total_distance_km = 0.0
    distance_proxy = 0.0
    idle_proxy = 0.0
    stop_go_proxy = 0.0
    depart_delay_proxy = 0.0
    total_proxy = 0.0
    durations: list[float] = []
    waiting_times: list[float] = []
    non_wait_loss_times: list[float] = []
    time_losses: list[float] = []
    route_lengths: list[float] = []

    for trip in trips:
        attrs = trip.attrib
        distance_m = safe_float(attrs.get("routeLength", "0"))
        distance_km = distance_m / 1000.0
        waiting_time_s = safe_float(attrs.get("waitingTime", "0"))
        time_loss_s = safe_float(attrs.get("timeLoss", "0"))
        non_wait_loss_s = max(0.0, time_loss_s - waiting_time_s)
        depart_delay_s = safe_float(attrs.get("departDelay", "0"))

        this_distance_proxy = distance_km * CAR_CO2_G_PER_KM
        this_idle_proxy = waiting_time_s * IDLE_CO2_G_PER_S
        this_stop_go_proxy = non_wait_loss_s * STOP_GO_EXCESS_CO2_G_PER_S
        this_depart_delay_proxy = depart_delay_s * IDLE_CO2_G_PER_S

        total_distance_km += distance_km
        distance_proxy += this_distance_proxy
        idle_proxy += this_idle_proxy
        stop_go_proxy += this_stop_go_proxy
        depart_delay_proxy += this_depart_delay_proxy
        total_proxy += this_distance_proxy + this_idle_proxy + this_stop_go_proxy + this_depart_delay_proxy
        durations.append(safe_float(attrs.get("duration", "0")))
        waiting_times.append(waiting_time_s)
        non_wait_loss_times.append(non_wait_loss_s)
        time_losses.append(time_loss_s)
        route_lengths.append(distance_m)

    metadata = load_sweep_metadata(source_run_id)
    vehicle_count = len(trips)
    excess_proxy = total_proxy - distance_proxy
    return {
        "run_id": source_run_id,
        "sweep_cell_id": metadata["sweep_cell_id"],
        "variant_key": metadata["variant_key"],
        "demand_multiplier": metadata["demand_multiplier"],
        "bottleneck_speed_mps": metadata["bottleneck_speed_mps"],
        "vehicle_count": vehicle_count,
        "total_distance_km": total_distance_km,
        "mean_route_length_m": safe_mean(route_lengths),
        "mean_duration_s": safe_mean(durations),
        "mean_waiting_time_s": safe_mean(waiting_times),
        "mean_non_wait_time_loss_s": safe_mean(non_wait_loss_times),
        "mean_time_loss_s": safe_mean(time_losses),
        "distance_proxy_g": distance_proxy,
        "idle_proxy_g": idle_proxy,
        "stop_go_proxy_g": stop_go_proxy,
        "depart_delay_proxy_g": depart_delay_proxy,
        "vsp_proxy_g": total_proxy,
        "excess_vsp_proxy_g": excess_proxy,
        "mean_vsp_proxy_g_per_vehicle": total_proxy / vehicle_count if vehicle_count else 0.0,
        "mean_distance_proxy_g_per_vehicle": distance_proxy / vehicle_count if vehicle_count else 0.0,
        "mean_excess_vsp_proxy_g_per_vehicle": excess_proxy / vehicle_count if vehicle_count else 0.0,
        "excess_vsp_proxy_pct_vs_distance": excess_proxy / distance_proxy if distance_proxy else 0.0,
    }


def load_sweep_metadata(source_run_id: str) -> dict[str, str]:
    manifest = PHASE3 / "sumo_micro_region_sweep_v1" / "sweep_manifest.csv"
    with manifest.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["sweep_run_id"] == source_run_id:
                return row
    raise KeyError(f"Missing sweep metadata for {source_run_id}")


def compare_emissions_proxy(
    feedback_family: str,
    row: dict[str, str],
    baseline: dict[str, float | int | str],
    feedback: dict[str, float | int | str],
    sumo: dict[str, float | int | str],
) -> dict[str, str]:
    baseline_total = float(baseline["tailpipe_proxy_g"])
    feedback_total = float(feedback["tailpipe_proxy_g"])
    city_delta = feedback_total - baseline_total
    city_delta_pct = city_delta / baseline_total if baseline_total else 0.0
    city_delta_per_person = float(feedback["tailpipe_proxy_per_person_g"]) - float(
        baseline["tailpipe_proxy_per_person_g"]
    )
    micro_excess_pct = float(sumo["excess_vsp_proxy_pct_vs_distance"])
    micro_excess_per_vehicle = float(sumo["mean_excess_vsp_proxy_g_per_vehicle"])
    amf_pct = city_delta_pct / micro_excess_pct if micro_excess_pct else 0.0
    amf_g = city_delta_per_person / micro_excess_per_vehicle if micro_excess_per_vehicle else 0.0

    return {
        "feedback_family": feedback_family,
        "sweep_cell_id": row["sweep_cell_id"],
        "demand_multiplier": row["demand_multiplier"],
        "bottleneck_speed_mps": row["bottleneck_speed_mps"],
        "variant": row["variant"],
        "source_run_id": row["source_run_id"],
        "baseline_run": row["baseline_run"],
        "feedback_run": row["sumo_derived_feedback_run"],
        "sumo_vehicle_count": fmt(sumo["vehicle_count"], digits=0),
        "sumo_mean_time_loss_s": fmt(sumo["mean_time_loss_s"]),
        "sumo_mean_waiting_time_s": fmt(sumo["mean_waiting_time_s"]),
        "sumo_mean_excess_vsp_proxy_g_per_vehicle": fmt(micro_excess_per_vehicle),
        "sumo_excess_vsp_proxy_pct_vs_distance": fmt(micro_excess_pct),
        "baseline_city_tailpipe_proxy_g": fmt(baseline_total),
        "feedback_city_tailpipe_proxy_g": fmt(feedback_total),
        "city_delta_tailpipe_proxy_g": fmt(city_delta),
        "city_delta_tailpipe_proxy_pct": fmt(city_delta_pct),
        "baseline_tailpipe_proxy_per_person_g": fmt(baseline["tailpipe_proxy_per_person_g"]),
        "feedback_tailpipe_proxy_per_person_g": fmt(feedback["tailpipe_proxy_per_person_g"]),
        "city_delta_tailpipe_proxy_per_person_g": fmt(city_delta_per_person),
        "baseline_car_trip_share": fmt(baseline["car_trip_share"]),
        "feedback_car_trip_share": fmt(feedback["car_trip_share"]),
        "delta_car_trip_share": fmt(float(feedback["car_trip_share"]) - float(baseline["car_trip_share"])),
        "baseline_car_distance_km_total": fmt(baseline["car_distance_km_total"]),
        "feedback_car_distance_km_total": fmt(feedback["car_distance_km_total"]),
        "delta_car_distance_km_total": fmt(
            float(feedback["car_distance_km_total"]) - float(baseline["car_distance_km_total"])
        ),
        "baseline_mean_car_excess_time_s": fmt(baseline["mean_car_moving_excess_time_s"]),
        "feedback_mean_car_excess_time_s": fmt(feedback["mean_car_moving_excess_time_s"]),
        "emissions_amf_pct_proxy": fmt(amf_pct),
        "emissions_amf_per_person_vs_micro_vehicle_proxy": fmt(amf_g),
        "travel_time_delta_s_from_existing_summary": row["delta_sumo_vs_baseline_mean_trip_travel_time_s"],
        "car_share_delta_from_existing_summary": row["delta_sumo_vs_baseline_car_share"],
    }


def matsim_to_row(source_type: str, summary: dict[str, float | int | str]) -> dict[str, str]:
    row = {"source_type": source_type}
    for key, value in summary.items():
        row[key] = fmt(value) if isinstance(value, float) else str(value)
    return row


def sumo_to_row(summary: dict[str, float | int | str]) -> dict[str, str]:
    return {key: fmt(value) if isinstance(value, float) else str(value) for key, value in summary.items()}


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_method(path: Path) -> None:
    text = f"""# Emissions/VSP proxy method

This folder contains an emissions-oriented proxy for the current MATSim-SUMO
outer-loop experiments. The output is a proxy, not a calibrated emissions
inventory.

## Constants

- Distance tailpipe factor: `{CAR_CO2_G_PER_KM:.1f} g/km`
- Idling factor: `{IDLE_CO2_G_PER_S:.2f} g/s`
- Stop-go excess time factor: `{STOP_GO_EXCESS_CO2_G_PER_S:.2f} g/s`
- MATSim freeflow reference speed: `{FREEFLOW_SPEED_MPS:.2f} m/s`

## SUMO micro-region proxy

For each SUMO vehicle:

`vsp_proxy = route_length_km * distance_factor + waiting_time * idle_factor + max(0, timeLoss - waiting_time) * stop_go_factor + departDelay * idle_factor`

The microscopic signal used for AMF is the excess proxy above the
distance-only component:

`micro_excess_pct = (vsp_proxy - route_length_km * distance_factor) / (route_length_km * distance_factor)`

## MATSim city proxy

For each MATSim car trip:

`city_proxy = traveled_distance_km * distance_factor + wait_time * idle_factor + max(0, trav_time - wait_time - traveled_distance / freeflow_speed) * stop_go_factor`

Non-car modes are assigned zero tailpipe emissions in this proxy. Therefore
mode-choice changes affect the city proxy through the number and distance of
car trips.

## Emissions AMF proxy

Two AMF-like quantities are reported:

- `emissions_amf_pct_proxy = city_delta_tailpipe_proxy_pct / sumo_excess_vsp_proxy_pct_vs_distance`
- `emissions_amf_per_person_vs_micro_vehicle_proxy = city_delta_tailpipe_proxy_per_person_g / sumo_mean_excess_vsp_proxy_g_per_vehicle`

The first is dimensionless and is the preferred proxy. The second preserves
grams-equivalent intuition but compares per-person city response with per-vehicle
micro signal, so it should be read only as a directional diagnostic.
"""
    path.write_text(text, encoding="utf-8")


def write_report(path: Path, rows: list[dict[str, str]]) -> None:
    b3_rows = [row for row in rows if row["variant"] == "B3_full_behavior"]
    lines = [
        "# Emissions AMF proxy report",
        "",
        "## What changed",
        "",
        "This step converts the previous travel-time AMF proxy into an emissions-oriented proxy. It does not yet use a calibrated SUMO emissions model, but it gives the paper a consistent first emissions metric across the SUMO micro-region and MATSim city layers.",
        "",
        "## Key B3 full-behavior rows",
        "",
        "| feedback | cell | SUMO excess VSP % | city proxy delta % | emissions AMF % proxy | car-trip-share delta |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in b3_rows:
        lines.append(
            "| {feedback_family} | {sweep_cell_id} | {sumo_excess_vsp_proxy_pct_vs_distance} | "
            "{city_delta_tailpipe_proxy_pct} | {emissions_amf_pct_proxy} | {delta_car_trip_share} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- Positive city proxy delta means the reinjected SUMO signal increased city-scale tailpipe proxy relative to the matched MATSim baseline.",
            "- Negative city proxy delta means behavior feedback or route/distance changes reduced city-scale tailpipe proxy despite a positive microscopic congestion signal.",
            "- The percentage AMF proxy compares the city-scale percentage change with the microscopic excess-VSP percentage.",
            "- This is the correct next bridge from the previous travel-time AMF proxy toward the paper's final emissions AMF, but it should remain labelled as a proxy until direct emissions/VSP outputs are added.",
            "",
            "## Output tables",
            "",
            "- `sumo_micro_vsp_proxy_selected_spine.csv`",
            "- `matsim_city_emissions_proxy_selected_spine.csv`",
            "- `emissions_amf_proxy_selected_spine.csv`",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_time(value: str) -> float:
    if not value:
        return 0.0
    parts = value.split(":")
    if len(parts) != 3:
        return safe_float(value)
    hours, minutes, seconds = parts
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def safe_float(value: str | float | int | None) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def safe_mean(values: list[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def fmt(value: float | int | str, digits: int = 6) -> str:
    if isinstance(value, str):
        return value
    if digits == 0:
        return str(int(round(float(value))))
    return f"{float(value):.{digits}f}"


if __name__ == "__main__":
    main()

