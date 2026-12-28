"""Summarize SUMO eco-driving strategy spine outputs."""

from __future__ import annotations

import argparse
import csv
import statistics
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
ECO_DIR = PHASE3 / "sumo_eco_variant_spine_v1"
RUN_ROOT = PHASE3 / "runs"

CAR_CO2_G_PER_KM = 180.0
IDLE_CO2_G_PER_S = 0.45
STOP_GO_EXCESS_CO2_G_PER_S = 0.12
STRATEGY_ORDER = {"human": 0, "ordinary": 1, "aggressive": 2, "protected": 3}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", help="Comma-separated cell ids to summarize.")
    parser.add_argument("--strategies", help="Comma-separated strategy keys to summarize.")
    args = parser.parse_args()

    rows = filter_rows(read_csv(ECO_DIR / "eco_variant_manifest.csv"), args.cells, args.strategies)
    if not rows:
        raise SystemExit("No eco strategy runs selected for summary.")

    roles = load_roles()
    summary_rows = []
    for row in rows:
        run_dir = RUN_ROOT / f"sumo_eco_{row['eco_run_id']}"
        if not (run_dir / "tripinfo.xml").exists():
            continue
        summary = summarize_run(row, run_dir, roles)
        summary_rows.append(summary)
        write_csv(ECO_DIR / f"{row['eco_run_id']}_sumo_summary.csv", [summary])

    summary_rows.sort(key=lambda item: (item["sweep_cell_id"], STRATEGY_ORDER.get(item["eco_strategy"], 99)))
    delta_rows = build_delta_rows(summary_rows)
    write_csv(ECO_DIR / "eco_variant_sumo_summary.csv", summary_rows)
    write_csv(ECO_DIR / "eco_variant_delta_vs_human.csv", delta_rows)
    write_report(ECO_DIR / "ECO_VARIANT_SPINE_SUMO_REPORT.md", summary_rows, delta_rows)
    print(f"Wrote eco strategy SUMO summary to {ECO_DIR}")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def filter_rows(rows: list[dict[str, str]], cells: str | None, strategies: str | None) -> list[dict[str, str]]:
    selected_cells = parse_set(cells)
    selected_strategies = parse_set(strategies)
    return [
        row
        for row in rows
        if (not selected_cells or row["sweep_cell_id"] in selected_cells)
        and (not selected_strategies or row["eco_strategy"] in selected_strategies)
    ]


def parse_set(value: str | None) -> set[str]:
    if not value:
        return set()
    return {item.strip() for item in value.split(",") if item.strip()}


def load_roles() -> dict[str, str]:
    roles: dict[str, str] = {}
    with (SCENARIO / "mapping" / "micro_region_links.csv").open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            roles[row["matsim_link_id"]] = row["role"]
    return roles


def summarize_run(row: dict[str, str], run_dir: Path, roles: dict[str, str]) -> dict[str, str]:
    trip = summarize_tripinfo(run_dir / "tripinfo.xml")
    edge = summarize_edge_data(run_dir / "edge_60s.xml", roles)
    final = summarize_final_step(run_dir / "summary.xml")
    summary = {
        "eco_run_id": row["eco_run_id"],
        "sweep_cell_id": row["sweep_cell_id"],
        "demand_multiplier": row["demand_multiplier"],
        "bottleneck_speed_mps": row["bottleneck_speed_mps"],
        "eco_strategy": row["eco_strategy"],
        "eco_strategy_label": row["eco_strategy_label"],
        "accel": row["accel"],
        "decel": row["decel"],
        "sigma": row["sigma"],
        "tau_s": row["tau_s"],
        "min_gap_m": row["min_gap_m"],
        **trip,
        **edge,
        **final,
    }
    return summary


def summarize_tripinfo(path: Path) -> dict[str, str]:
    root = ET.parse(path).getroot()
    trips = root.findall("./tripinfo")
    durations: list[float] = []
    route_lengths: list[float] = []
    waiting_times: list[float] = []
    time_losses: list[float] = []
    depart_delays: list[float] = []
    distance_proxy = 0.0
    idle_proxy = 0.0
    stop_go_proxy = 0.0
    depart_delay_proxy = 0.0

    for trip in trips:
        attrs = trip.attrib
        distance_m = safe_float(attrs.get("routeLength"))
        distance_km = distance_m / 1000.0
        waiting_time_s = safe_float(attrs.get("waitingTime"))
        time_loss_s = safe_float(attrs.get("timeLoss"))
        non_wait_loss_s = max(0.0, time_loss_s - waiting_time_s)
        depart_delay_s = safe_float(attrs.get("departDelay"))

        durations.append(safe_float(attrs.get("duration")))
        route_lengths.append(distance_m)
        waiting_times.append(waiting_time_s)
        time_losses.append(time_loss_s)
        depart_delays.append(depart_delay_s)
        distance_proxy += distance_km * CAR_CO2_G_PER_KM
        idle_proxy += waiting_time_s * IDLE_CO2_G_PER_S
        stop_go_proxy += non_wait_loss_s * STOP_GO_EXCESS_CO2_G_PER_S
        depart_delay_proxy += depart_delay_s * IDLE_CO2_G_PER_S

    total_proxy = distance_proxy + idle_proxy + stop_go_proxy + depart_delay_proxy
    excess_proxy = total_proxy - distance_proxy
    vehicle_count = len(trips)
    return {
        "vehicle_count": str(vehicle_count),
        "mean_route_length_m": fmt_mean(route_lengths),
        "mean_duration_s": fmt_mean(durations),
        "mean_speed_mps": fmt(safe_mean(route_lengths) / safe_mean(durations) if safe_mean(durations) else 0.0),
        "mean_waiting_time_s": fmt_mean(waiting_times),
        "mean_time_loss_s": fmt_mean(time_losses),
        "max_time_loss_s": fmt(max(time_losses) if time_losses else 0.0),
        "mean_depart_delay_s": fmt_mean(depart_delays),
        "vsp_proxy_g": fmt(total_proxy),
        "excess_vsp_proxy_g": fmt(excess_proxy),
        "mean_vsp_proxy_g_per_vehicle": fmt(total_proxy / vehicle_count if vehicle_count else 0.0),
        "mean_excess_vsp_proxy_g_per_vehicle": fmt(excess_proxy / vehicle_count if vehicle_count else 0.0),
        "excess_vsp_proxy_pct_vs_distance": fmt(excess_proxy / distance_proxy if distance_proxy else 0.0),
    }


def summarize_edge_data(path: Path, roles: dict[str, str]) -> dict[str, str]:
    interval_bottleneck_left: dict[tuple[float, float], float] = {}
    total_bottleneck_left = 0.0
    total_bottleneck_entered = 0.0
    weighted_bottleneck_time_loss = 0.0
    weighted_bottleneck_travel_time = 0.0
    sampled_bottleneck_seconds = 0.0
    peak_begin = 28_800.0
    peak_end = 32_400.0
    current_interval = (0.0, 0.0)

    for event, elem in ET.iterparse(path, events=("start", "end")):
        if event == "start" and elem.tag == "interval":
            current_interval = (safe_float(elem.attrib.get("begin")), safe_float(elem.attrib.get("end")))
            continue
        if event == "end" and elem.tag == "interval":
            elem.clear()
            continue
        if event != "end" or elem.tag != "edge":
            continue
        begin, end = current_interval
        edge_id = elem.attrib.get("id", "")
        if begin < peak_begin or end > peak_end or roles.get(edge_id) != "bottleneck":
            elem.clear()
            continue

        left = safe_float(elem.attrib.get("left"))
        entered = safe_float(elem.attrib.get("entered"))
        sampled = safe_float(elem.attrib.get("sampledSeconds"))
        total_bottleneck_left += left
        total_bottleneck_entered += entered
        interval_bottleneck_left[current_interval] = interval_bottleneck_left.get(current_interval, 0.0) + left
        sampled_bottleneck_seconds += sampled
        if sampled > 0:
            weighted_bottleneck_time_loss += sampled * safe_float(elem.attrib.get("timeLoss"))
            weighted_bottleneck_travel_time += sampled * safe_float(elem.attrib.get("traveltime"))
        elem.clear()

    peak_interval_left = max(interval_bottleneck_left.values()) if interval_bottleneck_left else 0.0
    interval_duration = 60.0
    return {
        "bottleneck_peak_window_entered": fmt(total_bottleneck_entered),
        "bottleneck_peak_window_left": fmt(total_bottleneck_left),
        "bottleneck_peak_outflow_veh_h": fmt(peak_interval_left * 3600.0 / interval_duration),
        "bottleneck_avg_outflow_veh_h": fmt(total_bottleneck_left * 3600.0 / max(1.0, peak_end - peak_begin)),
        "bottleneck_mean_time_loss_s": fmt(
            weighted_bottleneck_time_loss / sampled_bottleneck_seconds if sampled_bottleneck_seconds else 0.0
        ),
        "bottleneck_mean_traveltime_s": fmt(
            weighted_bottleneck_travel_time / sampled_bottleneck_seconds if sampled_bottleneck_seconds else 0.0
        ),
    }


def summarize_final_step(path: Path) -> dict[str, str]:
    final_attrs: dict[str, str] | None = None
    for _event, elem in ET.iterparse(path, events=("end",)):
        if elem.tag == "step":
            final_attrs = dict(elem.attrib)
            elem.clear()
    if final_attrs is None:
        return {}
    return {
        "final_inserted": final_attrs.get("inserted", ""),
        "final_arrived": final_attrs.get("arrived", ""),
        "final_running": final_attrs.get("running", ""),
        "final_waiting": final_attrs.get("waiting", ""),
        "final_collisions": final_attrs.get("collisions", ""),
        "final_teleports": final_attrs.get("teleports", ""),
        "final_halting": final_attrs.get("halting", ""),
    }


def build_delta_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    baseline_by_cell = {row["sweep_cell_id"]: row for row in rows if row["eco_strategy"] == "human"}
    delta_rows: list[dict[str, str]] = []
    for row in rows:
        human = baseline_by_cell.get(row["sweep_cell_id"])
        if human is None:
            continue
        delta_rows.append(
            {
                "sweep_cell_id": row["sweep_cell_id"],
                "eco_strategy": row["eco_strategy"],
                "eco_strategy_label": row["eco_strategy_label"],
                "delta_mean_time_loss_vs_human_s": fmt(
                    safe_float(row["mean_time_loss_s"]) - safe_float(human["mean_time_loss_s"])
                ),
                "delta_mean_waiting_time_vs_human_s": fmt(
                    safe_float(row["mean_waiting_time_s"]) - safe_float(human["mean_waiting_time_s"])
                ),
                "delta_excess_vsp_proxy_pct_vs_human": fmt(
                    safe_float(row["excess_vsp_proxy_pct_vs_distance"])
                    - safe_float(human["excess_vsp_proxy_pct_vs_distance"])
                ),
                "delta_mean_excess_vsp_proxy_g_per_vehicle_vs_human": fmt(
                    safe_float(row["mean_excess_vsp_proxy_g_per_vehicle"])
                    - safe_float(human["mean_excess_vsp_proxy_g_per_vehicle"])
                ),
                "delta_bottleneck_peak_outflow_vs_human_veh_h": fmt(
                    safe_float(row["bottleneck_peak_outflow_veh_h"])
                    - safe_float(human["bottleneck_peak_outflow_veh_h"])
                ),
                "delta_bottleneck_avg_outflow_vs_human_veh_h": fmt(
                    safe_float(row["bottleneck_avg_outflow_veh_h"])
                    - safe_float(human["bottleneck_avg_outflow_veh_h"])
                ),
                "final_teleports": row["final_teleports"],
                "final_collisions": row["final_collisions"],
            }
        )
    return delta_rows


def write_report(path: Path, rows: list[dict[str, str]], delta_rows: list[dict[str, str]]) -> None:
    lines = [
        "# SUMO Eco-Driving Variant Spine Report",
        "",
        "## Scope",
        "",
        "This is the first strategy-level SUMO spine for B3 full-behavior demand. It compares human baseline, ordinary eco-driving, aggressive smoothing, and a static discharge-protected proxy.",
        "",
        "Important limitation: `protected` is a static proxy, not a true TraCI state-dependent discharge-protected controller.",
        "",
        "## Summary table",
        "",
        "| cell | strategy | veh | mean time loss (s) | wait (s) | excess VSP % | bottleneck peak outflow (veh/h) | arrived | teleports |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            "| {sweep_cell_id} | {eco_strategy} | {vehicle_count} | {mean_time_loss_s} | "
            "{mean_waiting_time_s} | {excess_vsp_proxy_pct_vs_distance} | "
            "{bottleneck_peak_outflow_veh_h} | {final_arrived} | {final_teleports} |".format(**row)
        )
    lines.extend(
        [
            "",
            "## Delta vs human baseline",
            "",
            "| cell | strategy | d time loss (s) | d wait (s) | d excess VSP pct | d peak outflow (veh/h) |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for row in delta_rows:
        if row["eco_strategy"] == "human":
            continue
        lines.append(
            "| {sweep_cell_id} | {eco_strategy} | {delta_mean_time_loss_vs_human_s} | "
            "{delta_mean_waiting_time_vs_human_s} | {delta_excess_vsp_proxy_pct_vs_human} | "
            "{delta_bottleneck_peak_outflow_vs_human_veh_h} |".format(**row)
        )
    lines.extend(
        [
            "",
            "## First findings",
            "",
            "- Ordinary eco-driving reduces the excess VSP proxy in all three pressure cells and does not reduce the observed peak bottleneck outflow in this static-vType spine.",
            "- Aggressive smoothing increases excess VSP proxy and mean time loss in all three pressure cells; in the medium-pressure cell it also lowers peak bottleneck outflow from the human baseline.",
            "- The static discharge-protected proxy gives the lowest excess VSP proxy in all three pressure cells while preserving peak bottleneck outflow in this first spine.",
            "- This is promising but still preliminary: the protected strategy is not yet a true state-dependent TraCI controller, and the current proxy does not yet use trajectory-level acceleration/VSP bins.",
            "",
            "## Interpretation guide",
            "",
            "- Lower excess VSP proxy suggests a microscopic emissions benefit.",
            "- Lower bottleneck outflow or higher time loss suggests a capacity penalty.",
            "- A useful discharge-protected strategy should retain part of the emissions benefit while avoiding the aggressive-smoothing capacity penalty.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def safe_float(value: str | None) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def safe_mean(values: list[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def fmt_mean(values: list[float]) -> str:
    return fmt(safe_mean(values))


def fmt(value: float) -> str:
    return f"{value:.6f}"


if __name__ == "__main__":
    main()
