"""Prepare Fig. 5 lane/FCD physical-forensics evidence.

This package hardens the existing Fig. 5 evidence from edgeData proxies to
lane-level queue-front and vehicle-trajectory signals. It reads completed
SUMO fixed-route outputs and does not run new simulations.

The current input is the Berlin-Mitte five-bottleneck FCD subset from
``phase3_open_berlin_multibottleneck_weighted_panel_strategy_gate_v1``. The
larger V5 panel has edge/emission outputs, but does not retain lane/FCD files.
"""

from __future__ import annotations

import csv
import math
import xml.etree.ElementTree as ET
from pathlib import Path
from textwrap import dedent

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
RAW_ROOT = (
    ROOT
    / "05_experiment_runs"
    / "phase3_open_berlin_multibottleneck_weighted_panel_strategy_gate_v1"
)
PANEL_ROWS = (
    ROOT
    / "05_experiment_runs"
    / "phase3_open_berlin_multibottleneck_weighted_panel_strategy_gate_v5"
    / "weighted_panel_strategy_gate_candidate_rows.csv"
)
OUT_DIR = ROOT / "06_figures_and_tables" / "fig5_lane_fcd_forensics"

HUMAN = "human_baseline"
STRATEGY = "trip_wide_mild_eco_weaker_p100"
MAIN_STRATEGY = STRATEGY

QUEUE_DELTA_ONSET_S = 30.0
LOW_SPEED_M_S = 2.0
HIGH_VSP_PROXY = 9.0
TRACE_WINDOW_S = 120.0

ROLE_ORDER = ["upstream", "cluster", "downstream"]
ROLE_COLORS = {
    "upstream": "#5B84B1",
    "cluster": "#C45A4A",
    "downstream": "#6FA86F",
}
HUMAN_COLOR = "#777777"
STRATEGY_COLOR = "#24734F"
ADVERSE_COLOR = "#B4473F"

PNG_OUT = OUT_DIR / "fig5_lane_fcd_forensics.png"
SVG_OUT = OUT_DIR / "fig5_lane_fcd_forensics.svg"
NOTE_OUT = OUT_DIR / "FIG5_LANE_FCD_FORENSICS_NOTE.md"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    panel_meta = load_panel_meta()
    candidate_dirs = sorted(p for p in RAW_ROOT.iterdir() if p.is_dir())
    availability = audit_availability(candidate_dirs, panel_meta)
    availability.to_csv(OUT_DIR / "fig5_lane_fcd_source_audit.csv", index=False)

    lane_rows = load_lane_rows(candidate_dirs, panel_meta)
    if lane_rows.empty:
        raise RuntimeError(f"No lane rows found under {RAW_ROOT}")
    lane_rows.to_csv(OUT_DIR / "fig5_lane_fcd_lane_rows.csv", index=False)

    lane_delta = compute_lane_delta(lane_rows)
    lane_delta.to_csv(OUT_DIR / "fig5_lane_fcd_lane_delta_rows.csv", index=False)

    queue_front = detect_queue_front(lane_delta)
    queue_front.to_csv(OUT_DIR / "fig5_lane_fcd_queue_front_events.csv", index=False)

    fcd_rows = load_fcd_rows(candidate_dirs, panel_meta)
    if fcd_rows.empty:
        raise RuntimeError(f"No FCD rows found under {RAW_ROOT}")
    fcd_rows.to_csv(OUT_DIR / "fig5_lane_fcd_fcd_rows.csv", index=False)

    fcd_summary = summarize_fcd(fcd_rows)
    fcd_summary.to_csv(OUT_DIR / "fig5_lane_fcd_fcd_summary.csv", index=False)

    patient_zero = locate_patient_zero_vehicles(queue_front, fcd_rows)
    patient_zero.to_csv(OUT_DIR / "fig5_lane_fcd_patient_zero_vehicle_events.csv", index=False)

    traces = extract_patient_zero_traces(patient_zero, fcd_rows)
    traces.to_csv(OUT_DIR / "fig5_lane_fcd_patient_zero_vehicle_traces.csv", index=False)

    summary = build_summary(availability, lane_delta, queue_front, fcd_summary, patient_zero)
    summary.to_csv(OUT_DIR / "fig5_lane_fcd_forensics_summary.csv", index=False)

    plot(lane_delta, queue_front, fcd_summary, patient_zero, PNG_OUT)
    plot(lane_delta, queue_front, fcd_summary, patient_zero, SVG_OUT)
    write_note(summary, availability, queue_front, fcd_summary, patient_zero)

    print(f"wrote={PNG_OUT}")
    print(f"wrote={SVG_OUT}")
    print(f"wrote={NOTE_OUT}")


def load_panel_meta() -> dict[str, dict[str, str | float]]:
    if not PANEL_ROWS.exists():
        return {}
    rows = pd.read_csv(PANEL_ROWS)
    rows = rows[rows["strategy_key"] == MAIN_STRATEGY].copy()
    out: dict[str, dict[str, str | float]] = {}
    for _, row in rows.iterrows():
        candidate_id = str(row["matsim_link_id"])
        out[candidate_id] = {
            "candidate_id": candidate_id,
            "bottleneck_type": str(row.get("bottleneck_type", "")),
            "mechanism_class": str(row.get("mechanism_class", "")),
            "panel_weight": float(row.get("normalized_completed_panel_weight", 0.0)),
            "micro_delta_co2_pct": float(row.get("micro_region_delta_CO2_pct_vs_human", math.nan)),
            "route_delta_co2_pct": float(row.get("route_slice_delta_CO2_pct_vs_human", math.nan)),
            "outflow_delta_veh_h": float(row.get("delta_cluster_peak_outflow_veh_h_vs_human", math.nan)),
        }
    return out


def audit_availability(candidate_dirs: list[Path], panel_meta: dict[str, dict[str, str | float]]) -> pd.DataFrame:
    rows: list[dict[str, str | int | bool | float]] = []
    for candidate_dir in candidate_dirs:
        candidate_id = infer_candidate_id(candidate_dir.name, panel_meta) or candidate_dir.name.split("_", 1)[0]
        role_path = candidate_dir / "summary" / "hybrid_strategy_cluster_definition.csv"
        role_map = load_role_map(role_path) if role_path.exists() else {}
        for scenario in [HUMAN, STRATEGY]:
            out_dir = candidate_dir / "outputs" / scenario
            rows.append(
                {
                    "candidate_label": candidate_dir.name,
                    "candidate_id": candidate_id,
                    "scenario": scenario,
                    "has_cluster_definition": role_path.exists(),
                    "micro_edge_count": len(role_map),
                    "has_lane_60s": (out_dir / "lane_60s.xml").exists(),
                    "lane_60s_bytes": file_size(out_dir / "lane_60s.xml"),
                    "has_fcd": (out_dir / "fcd.xml").exists(),
                    "fcd_bytes": file_size(out_dir / "fcd.xml"),
                    "has_edge_60s": (out_dir / "edge_60s.xml").exists(),
                    "has_emissions": (out_dir / "emissions.xml").exists(),
                }
            )
    return pd.DataFrame(rows)


def load_lane_rows(candidate_dirs: list[Path], panel_meta: dict[str, dict[str, str | float]]) -> pd.DataFrame:
    rows: list[dict[str, str | float]] = []
    for candidate_dir in candidate_dirs:
        role_path = candidate_dir / "summary" / "hybrid_strategy_cluster_definition.csv"
        if not role_path.exists():
            continue
        role_map = load_role_map(role_path)
        candidate_id = infer_candidate_id(candidate_dir.name, panel_meta) or candidate_dir.name.split("_", 1)[0]
        meta = panel_meta.get(candidate_id, {})
        for scenario in [HUMAN, STRATEGY]:
            lane_path = candidate_dir / "outputs" / scenario / "lane_60s.xml"
            if not lane_path.exists():
                continue
            rows.extend(parse_lane_file(lane_path, candidate_dir.name, candidate_id, scenario, role_map, meta))
    return pd.DataFrame(rows)


def load_fcd_rows(candidate_dirs: list[Path], panel_meta: dict[str, dict[str, str | float]]) -> pd.DataFrame:
    rows: list[dict[str, str | float]] = []
    for candidate_dir in candidate_dirs:
        role_path = candidate_dir / "summary" / "hybrid_strategy_cluster_definition.csv"
        if not role_path.exists():
            continue
        role_map = load_role_map(role_path)
        candidate_id = infer_candidate_id(candidate_dir.name, panel_meta) or candidate_dir.name.split("_", 1)[0]
        meta = panel_meta.get(candidate_id, {})
        for scenario in [HUMAN, STRATEGY]:
            fcd_path = candidate_dir / "outputs" / scenario / "fcd.xml"
            if not fcd_path.exists():
                continue
            rows.extend(parse_fcd_file(fcd_path, candidate_dir.name, candidate_id, scenario, role_map, meta))
    return pd.DataFrame(rows)


def parse_lane_file(
    path: Path,
    candidate_label: str,
    candidate_id: str,
    scenario: str,
    role_map: dict[str, str],
    meta: dict[str, str | float],
) -> list[dict[str, str | float]]:
    rows: list[dict[str, str | float]] = []
    current_begin = 0.0
    current_end = 0.0
    run_begin: float | None = None
    for event, elem in ET.iterparse(path, events=("start", "end")):
        if event == "start" and elem.tag == "interval":
            current_begin = as_float(elem.attrib.get("begin"))
            current_end = as_float(elem.attrib.get("end"))
            if run_begin is None:
                run_begin = current_begin
        elif event == "end" and elem.tag == "lane":
            lane_id = elem.attrib.get("id", "")
            edge_id = lane_to_edge(lane_id)
            if edge_id not in role_map:
                elem.clear()
                continue
            duration = max(current_end - current_begin, 1.0)
            sampled_seconds = as_float(elem.attrib.get("sampledSeconds"))
            waiting = as_float(elem.attrib.get("waitingTime"))
            time_loss = as_float(elem.attrib.get("timeLoss"))
            speed = as_float(elem.attrib.get("speed"))
            speed_relative = as_float(elem.attrib.get("speedRelative"))
            rows.append(
                {
                    "candidate_label": candidate_label,
                    "candidate_id": candidate_id,
                    "scenario": scenario,
                    "bottleneck_type": str(meta.get("bottleneck_type", "")),
                    "mechanism_class": str(meta.get("mechanism_class", "")),
                    "panel_weight": float(meta.get("panel_weight", 0.0)),
                    "begin_s": current_begin,
                    "end_s": current_end,
                    "time_min_from_start": (current_begin - (run_begin or current_begin)) / 60.0,
                    "duration_s": duration,
                    "edge_id": edge_id,
                    "lane_id": lane_id,
                    "role": role_map[edge_id],
                    "sampled_seconds": sampled_seconds,
                    "accumulation_proxy_veh": sampled_seconds / duration,
                    "waiting_s": waiting,
                    "time_loss_s": time_loss,
                    "queue_proxy_s": waiting + time_loss,
                    "speed_m_s": speed,
                    "speed_relative": speed_relative,
                    "density": as_float(elem.attrib.get("density")),
                    "lane_density": as_float(elem.attrib.get("laneDensity")),
                    "occupancy": as_float(elem.attrib.get("occupancy")),
                    "flow_veh_h": as_float(elem.attrib.get("flow")),
                    "left_veh": as_float(elem.attrib.get("left")),
                    "entered_veh": as_float(elem.attrib.get("entered")),
                }
            )
            elem.clear()
        elif event == "end" and elem.tag == "interval":
            elem.clear()
    return rows


def parse_fcd_file(
    path: Path,
    candidate_label: str,
    candidate_id: str,
    scenario: str,
    role_map: dict[str, str],
    meta: dict[str, str | float],
) -> list[dict[str, str | float]]:
    rows: list[dict[str, str | float]] = []
    current_time = 0.0
    run_begin: float | None = None
    for event, elem in ET.iterparse(path, events=("start", "end")):
        if event == "start" and elem.tag == "timestep":
            current_time = as_float(elem.attrib.get("time"))
            if run_begin is None:
                run_begin = current_time
        elif event == "end" and elem.tag == "vehicle":
            lane_id = elem.attrib.get("lane", "")
            edge_id = lane_to_edge(lane_id)
            if edge_id not in role_map:
                elem.clear()
                continue
            speed = as_float(elem.attrib.get("speed"))
            acceleration = as_float(elem.attrib.get("acceleration"))
            vsp_proxy = speed * acceleration
            rows.append(
                {
                    "candidate_label": candidate_label,
                    "candidate_id": candidate_id,
                    "scenario": scenario,
                    "bottleneck_type": str(meta.get("bottleneck_type", "")),
                    "mechanism_class": str(meta.get("mechanism_class", "")),
                    "panel_weight": float(meta.get("panel_weight", 0.0)),
                    "time_s": current_time,
                    "time_min_from_start": (current_time - (run_begin or current_time)) / 60.0,
                    "vehicle_id": elem.attrib.get("id", ""),
                    "vehicle_type": elem.attrib.get("type", ""),
                    "edge_id": edge_id,
                    "lane_id": lane_id,
                    "role": role_map[edge_id],
                    "x": as_float(elem.attrib.get("x")),
                    "y": as_float(elem.attrib.get("y")),
                    "pos": as_float(elem.attrib.get("pos")),
                    "speed_m_s": speed,
                    "acceleration_m_s2": acceleration,
                    "vsp_proxy": vsp_proxy,
                    "is_idle": 1.0 if speed < LOW_SPEED_M_S else 0.0,
                    "is_high_vsp": 1.0 if vsp_proxy >= HIGH_VSP_PROXY else 0.0,
                }
            )
            elem.clear()
        elif event == "end" and elem.tag == "timestep":
            elem.clear()
    return rows


def compute_lane_delta(lane_rows: pd.DataFrame) -> pd.DataFrame:
    keys = [
        "candidate_label",
        "candidate_id",
        "bottleneck_type",
        "mechanism_class",
        "panel_weight",
        "begin_s",
        "end_s",
        "time_min_from_start",
        "edge_id",
        "lane_id",
        "role",
    ]
    metrics = [
        "queue_proxy_s",
        "waiting_s",
        "time_loss_s",
        "accumulation_proxy_veh",
        "speed_m_s",
        "speed_relative",
        "density",
        "occupancy",
        "flow_veh_h",
        "left_veh",
    ]
    human = lane_rows[lane_rows["scenario"] == HUMAN][keys + metrics].copy()
    strategy = lane_rows[lane_rows["scenario"] == STRATEGY][keys + metrics].copy()
    merged = strategy.merge(human, on=keys, suffixes=("_strategy", "_human"))
    for metric in metrics:
        merged[f"delta_{metric}"] = merged[f"{metric}_strategy"] - merged[f"{metric}_human"]
    merged["adverse_queue_front"] = merged["delta_queue_proxy_s"] >= QUEUE_DELTA_ONSET_S
    merged["role_rank"] = merged["role"].map({role: idx for idx, role in enumerate(ROLE_ORDER)}).fillna(99)
    return merged.sort_values(["candidate_id", "begin_s", "role_rank", "lane_id"]).reset_index(drop=True)


def detect_queue_front(lane_delta: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, str | float | bool]] = []
    for candidate_id, group in lane_delta.groupby("candidate_id"):
        candidate_label = str(group["candidate_label"].iloc[0])
        meta_cols = {
            "candidate_label": candidate_label,
            "candidate_id": candidate_id,
            "bottleneck_type": str(group["bottleneck_type"].iloc[0]),
            "mechanism_class": str(group["mechanism_class"].iloc[0]),
            "panel_weight": float(group["panel_weight"].iloc[0]),
        }
        adverse = group[group["adverse_queue_front"]].copy()
        if adverse.empty:
            peak = group.sort_values("delta_queue_proxy_s", ascending=False).iloc[0]
            rows.append(
                {
                    **meta_cols,
                    "has_adverse_queue_front": False,
                    "onset_min": math.nan,
                    "onset_role": "",
                    "onset_edge_id": "",
                    "onset_lane_id": "",
                    "onset_delta_queue_proxy_s": math.nan,
                    "peak_role": str(peak["role"]),
                    "peak_edge_id": str(peak["edge_id"]),
                    "peak_lane_id": str(peak["lane_id"]),
                    "peak_min": float(peak["time_min_from_start"]),
                    "peak_delta_queue_proxy_s": float(peak["delta_queue_proxy_s"]),
                    "peak_delta_speed_m_s": float(peak["delta_speed_m_s"]),
                    "peak_delta_accumulation_proxy_veh": float(peak["delta_accumulation_proxy_veh"]),
                }
            )
            continue
        adverse = adverse.sort_values(["begin_s", "role_rank", "delta_queue_proxy_s"], ascending=[True, True, False])
        onset = adverse.iloc[0]
        peak = group.sort_values("delta_queue_proxy_s", ascending=False).iloc[0]
        rows.append(
            {
                **meta_cols,
                "has_adverse_queue_front": True,
                "onset_min": float(onset["time_min_from_start"]),
                "onset_role": str(onset["role"]),
                "onset_edge_id": str(onset["edge_id"]),
                "onset_lane_id": str(onset["lane_id"]),
                "onset_delta_queue_proxy_s": float(onset["delta_queue_proxy_s"]),
                "peak_role": str(peak["role"]),
                "peak_edge_id": str(peak["edge_id"]),
                "peak_lane_id": str(peak["lane_id"]),
                "peak_min": float(peak["time_min_from_start"]),
                "peak_delta_queue_proxy_s": float(peak["delta_queue_proxy_s"]),
                "peak_delta_speed_m_s": float(peak["delta_speed_m_s"]),
                "peak_delta_accumulation_proxy_veh": float(peak["delta_accumulation_proxy_veh"]),
            }
        )
    return pd.DataFrame(rows).sort_values(["has_adverse_queue_front", "onset_min"], ascending=[False, True])


def summarize_fcd(fcd_rows: pd.DataFrame) -> pd.DataFrame:
    grouped = (
        fcd_rows.groupby(["candidate_label", "candidate_id", "scenario", "role"], as_index=False)
        .agg(
            panel_weight=("panel_weight", "first"),
            samples=("vehicle_id", "size"),
            unique_vehicles=("vehicle_id", "nunique"),
            mean_speed_m_s=("speed_m_s", "mean"),
            mean_acceleration_m_s2=("acceleration_m_s2", "mean"),
            mean_vsp_proxy=("vsp_proxy", "mean"),
            high_vsp_share=("is_high_vsp", "mean"),
            idle_share=("is_idle", "mean"),
        )
        .reset_index(drop=True)
    )
    keys = ["candidate_label", "candidate_id", "panel_weight", "role"]
    metrics = ["mean_speed_m_s", "mean_vsp_proxy", "high_vsp_share", "idle_share", "unique_vehicles"]
    human = grouped[grouped["scenario"] == HUMAN][keys + metrics].copy()
    strategy = grouped[grouped["scenario"] == STRATEGY][keys + metrics].copy()
    merged = strategy.merge(human, on=keys, suffixes=("_strategy", "_human"))
    for metric in metrics:
        merged[f"delta_{metric}"] = merged[f"{metric}_strategy"] - merged[f"{metric}_human"]
    return merged.sort_values(["candidate_id", "role"]).reset_index(drop=True)


def locate_patient_zero_vehicles(queue_front: pd.DataFrame, fcd_rows: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, str | float | bool]] = []
    strategy_fcd = fcd_rows[fcd_rows["scenario"] == STRATEGY].copy()
    human_fcd = fcd_rows[fcd_rows["scenario"] == HUMAN].copy()
    for _, event in queue_front.iterrows():
        candidate_id = str(event["candidate_id"])
        has_front = bool(event["has_adverse_queue_front"])
        lane_id = str(event["onset_lane_id"] if has_front else event["peak_lane_id"])
        begin_min = float(event["onset_min"] if has_front else event["peak_min"])
        begin_s = begin_min * 60.0
        subset = strategy_fcd[
            (strategy_fcd["candidate_id"] == candidate_id)
            & (strategy_fcd["lane_id"] == lane_id)
            & (strategy_fcd["time_min_from_start"] >= begin_min)
            & (strategy_fcd["time_min_from_start"] <= begin_min + 1.0)
        ].copy()
        stopped = subset[subset["speed_m_s"] < LOW_SPEED_M_S].copy()
        source = stopped if not stopped.empty else subset
        if source.empty:
            rows.append(
                {
                    "candidate_id": candidate_id,
                    "candidate_label": str(event["candidate_label"]),
                    "has_patient_zero_vehicle": False,
                    "queue_event_type": "onset" if has_front else "peak_only",
                    "event_min": begin_min,
                    "event_lane_id": lane_id,
                    "vehicle_id": "",
                    "strategy_speed_m_s": math.nan,
                    "human_speed_same_vehicle_time_m_s": math.nan,
                    "speed_delta_strategy_minus_human_m_s": math.nan,
                    "strategy_acceleration_m_s2": math.nan,
                    "strategy_vsp_proxy": math.nan,
                }
            )
            continue
        source = source.sort_values(["time_s", "speed_m_s"]).iloc[0]
        same_human = human_fcd[
            (human_fcd["candidate_id"] == candidate_id)
            & (human_fcd["vehicle_id"] == source["vehicle_id"])
            & (human_fcd["time_s"] == source["time_s"])
        ]
        human_speed = float(same_human["speed_m_s"].iloc[0]) if not same_human.empty else math.nan
        rows.append(
            {
                "candidate_id": candidate_id,
                "candidate_label": str(event["candidate_label"]),
                "has_patient_zero_vehicle": True,
                "queue_event_type": "onset" if has_front else "peak_only",
                "event_min": begin_min,
                "event_s_from_start": begin_s,
                "event_lane_id": lane_id,
                "event_edge_id": str(event["onset_edge_id"] if has_front else event["peak_edge_id"]),
                "event_role": str(event["onset_role"] if has_front else event["peak_role"]),
                "event_delta_queue_proxy_s": float(
                    event["onset_delta_queue_proxy_s"] if has_front else event["peak_delta_queue_proxy_s"]
                ),
                "vehicle_id": str(source["vehicle_id"]),
                "vehicle_type": str(source["vehicle_type"]),
                "strategy_time_s": float(source["time_s"]),
                "strategy_time_min_from_start": float(source["time_min_from_start"]),
                "strategy_pos": float(source["pos"]),
                "strategy_speed_m_s": float(source["speed_m_s"]),
                "human_speed_same_vehicle_time_m_s": human_speed,
                "speed_delta_strategy_minus_human_m_s": (
                    float(source["speed_m_s"]) - human_speed if not math.isnan(human_speed) else math.nan
                ),
                "strategy_acceleration_m_s2": float(source["acceleration_m_s2"]),
                "strategy_vsp_proxy": float(source["vsp_proxy"]),
            }
        )
    return pd.DataFrame(rows).sort_values(["has_patient_zero_vehicle", "event_min"], ascending=[False, True])


def extract_patient_zero_traces(patient_zero: pd.DataFrame, fcd_rows: pd.DataFrame) -> pd.DataFrame:
    rows: list[pd.DataFrame] = []
    for _, event in patient_zero[patient_zero["has_patient_zero_vehicle"]].iterrows():
        candidate_id = str(event["candidate_id"])
        vehicle_id = str(event["vehicle_id"])
        event_time = float(event["strategy_time_s"])
        trace = fcd_rows[
            (fcd_rows["candidate_id"] == candidate_id)
            & (fcd_rows["vehicle_id"] == vehicle_id)
            & (fcd_rows["time_s"] >= event_time - TRACE_WINDOW_S)
            & (fcd_rows["time_s"] <= event_time + TRACE_WINDOW_S)
        ].copy()
        if trace.empty:
            continue
        trace["patient_zero_event_time_s"] = event_time
        trace["time_s_relative_to_event"] = trace["time_s"] - event_time
        rows.append(trace)
    if not rows:
        return pd.DataFrame()
    return pd.concat(rows, ignore_index=True).sort_values(
        ["candidate_id", "vehicle_id", "scenario", "time_s_relative_to_event"]
    )


def build_summary(
    availability: pd.DataFrame,
    lane_delta: pd.DataFrame,
    queue_front: pd.DataFrame,
    fcd_summary: pd.DataFrame,
    patient_zero: pd.DataFrame,
) -> pd.DataFrame:
    available_candidates = int(
        availability.groupby("candidate_id")[["has_lane_60s", "has_fcd"]].all().all(axis=1).sum()
    )
    adverse_candidates = int(queue_front["has_adverse_queue_front"].sum())
    patient_zero_candidates = int(patient_zero["has_patient_zero_vehicle"].sum())
    peak_delta = lane_delta.sort_values("delta_queue_proxy_s", ascending=False).iloc[0]
    cluster_fcd = fcd_summary[fcd_summary["role"] == "cluster"]
    high_vsp_delta_pp = 100.0 * weighted_mean(cluster_fcd, "delta_high_vsp_share")
    idle_delta_pp = 100.0 * weighted_mean(cluster_fcd, "delta_idle_share")
    speed_delta = weighted_mean(cluster_fcd, "delta_mean_speed_m_s")
    return pd.DataFrame(
        [
            {
                "metric": "lane_fcd_candidate_count",
                "value": available_candidates,
                "interpretation": "Berlin-Mitte FCD subset with complete human and strategy lane/FCD outputs.",
            },
            {
                "metric": "candidate_count_with_lane_queue_front",
                "value": adverse_candidates,
                "interpretation": f"Lane-level delta queue proxy exceeds {QUEUE_DELTA_ONSET_S:g} s.",
            },
            {
                "metric": "candidate_count_with_patient_zero_vehicle",
                "value": patient_zero_candidates,
                "interpretation": "Vehicle trajectory found on the lane/time where queue-front evidence appears.",
            },
            {
                "metric": "max_lane_delta_queue_proxy_s",
                "value": float(peak_delta["delta_queue_proxy_s"]),
                "interpretation": (
                    f"Strongest lane queue-front increase: candidate {peak_delta['candidate_id']}, "
                    f"lane {peak_delta['lane_id']}, role {peak_delta['role']}."
                ),
            },
            {
                "metric": "weighted_cluster_high_vsp_delta_pp",
                "value": high_vsp_delta_pp,
                "interpretation": "Weighted strategy-minus-human change in cluster high-VSP share.",
            },
            {
                "metric": "weighted_cluster_idle_delta_pp",
                "value": idle_delta_pp,
                "interpretation": "Weighted strategy-minus-human change in cluster low-speed/idle share.",
            },
            {
                "metric": "weighted_cluster_speed_delta_m_s",
                "value": speed_delta,
                "interpretation": "Weighted strategy-minus-human change in cluster FCD mean speed.",
            },
        ]
    )


def plot(
    lane_delta: pd.DataFrame,
    queue_front: pd.DataFrame,
    fcd_summary: pd.DataFrame,
    patient_zero: pd.DataFrame,
    out_path: Path,
) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(13, 8), constrained_layout=True)
    fig.suptitle("Fig. 5 hardening: lane queue-front and FCD patient-zero evidence", fontsize=13)

    ax = axes[0, 0]
    peak = (
        lane_delta.groupby(["candidate_id", "role"], as_index=False)["delta_queue_proxy_s"]
        .max()
        .sort_values(["candidate_id", "role"])
    )
    x_labels = sorted(peak["candidate_id"].unique())
    width = 0.25
    x_pos = list(range(len(x_labels)))
    for idx, role in enumerate(ROLE_ORDER):
        role_rows = peak[peak["role"] == role].set_index("candidate_id")
        vals = [float(role_rows.loc[cid, "delta_queue_proxy_s"]) if cid in role_rows.index else 0.0 for cid in x_labels]
        ax.bar([x + (idx - 1) * width for x in x_pos], vals, width=width, label=role, color=ROLE_COLORS[role])
    ax.axhline(QUEUE_DELTA_ONSET_S, color=ADVERSE_COLOR, linestyle="--", linewidth=1, label="queue-front threshold")
    ax.set_xticks(x_pos)
    ax.set_xticklabels(x_labels, rotation=30, ha="right")
    ax.set_ylabel("Peak lane delta queue proxy (s)")
    ax.set_title("A. Lane-level queue-front signal")
    ax.legend(fontsize=8)

    ax = axes[0, 1]
    qf = queue_front.copy()
    colors = [ROLE_COLORS.get(str(role), "#888888") for role in qf["onset_role"].replace("", "cluster")]
    ax.scatter(qf["onset_min"].fillna(qf["peak_min"]), qf["peak_delta_queue_proxy_s"], s=80, c=colors)
    for _, row in qf.iterrows():
        x = float(row["onset_min"]) if not pd.isna(row["onset_min"]) else float(row["peak_min"])
        ax.text(x, float(row["peak_delta_queue_proxy_s"]), str(row["candidate_id"]), fontsize=8, va="bottom")
    ax.axhline(QUEUE_DELTA_ONSET_S, color=ADVERSE_COLOR, linestyle="--", linewidth=1)
    ax.set_xlabel("Onset or peak time from run start (min)")
    ax.set_ylabel("Peak delta queue proxy (s)")
    ax.set_title("B. Onset timing and patient-zero search window")

    ax = axes[1, 0]
    cluster = fcd_summary[fcd_summary["role"] == "cluster"].copy()
    cluster["delta_high_vsp_pp"] = 100.0 * cluster["delta_high_vsp_share"]
    cluster["delta_idle_pp"] = 100.0 * cluster["delta_idle_share"]
    cluster = cluster.sort_values("candidate_id")
    xpos = list(range(len(cluster)))
    ax.bar([x - 0.18 for x in xpos], cluster["delta_high_vsp_pp"], width=0.36, label="high VSP", color="#8063A6")
    ax.bar([x + 0.18 for x in xpos], cluster["delta_idle_pp"], width=0.36, label="idle", color="#D08C3F")
    ax.axhline(0, color="#333333", linewidth=0.8)
    ax.set_xticks(xpos)
    ax.set_xticklabels(cluster["candidate_id"], rotation=30, ha="right")
    ax.set_ylabel("Strategy - human (percentage points)")
    ax.set_title("C. FCD micro-intensity diagnostics in cluster")
    ax.legend(fontsize=8)

    ax = axes[1, 1]
    pz = patient_zero[patient_zero["has_patient_zero_vehicle"]].copy()
    if not pz.empty:
        pz = pz.sort_values(["strategy_time_min_from_start", "candidate_id"]).reset_index(drop=True)
        ax.scatter(
            pz["strategy_time_min_from_start"],
            pz["strategy_speed_m_s"],
            s=80,
            c=[ROLE_COLORS.get(str(role), "#888888") for role in pz["event_role"]],
        )
        for idx, row in pz.iterrows():
            ax.annotate(
                str(row["candidate_id"]),
                xy=(float(row["strategy_time_min_from_start"]), float(row["strategy_speed_m_s"])),
                xytext=(4 + 10 * (idx % 2), 6 + 8 * (idx % 3)),
                textcoords="offset points",
                fontsize=8,
            )
    ax.axhline(LOW_SPEED_M_S, color=ADVERSE_COLOR, linestyle="--", linewidth=1)
    ax.set_xlabel("Vehicle event time from run start (min)")
    ax.set_ylabel("Strategy vehicle speed (m/s)")
    ax.set_title("D. Patient-zero vehicle candidates")

    fig.savefig(out_path, dpi=220 if out_path.suffix.lower() == ".png" else None)
    plt.close(fig)


def write_note(
    summary: pd.DataFrame,
    availability: pd.DataFrame,
    queue_front: pd.DataFrame,
    fcd_summary: pd.DataFrame,
    patient_zero: pd.DataFrame,
) -> None:
    value = dict(zip(summary["metric"], summary["value"]))
    available_candidates = int(value["lane_fcd_candidate_count"])
    adverse_candidates = int(value["candidate_count_with_lane_queue_front"])
    patient_zero_candidates = int(value["candidate_count_with_patient_zero_vehicle"])
    max_queue = float(value["max_lane_delta_queue_proxy_s"])
    high_vsp_delta = float(value["weighted_cluster_high_vsp_delta_pp"])
    idle_delta = float(value["weighted_cluster_idle_delta_pp"])
    speed_delta = float(value["weighted_cluster_speed_delta_m_s"])
    first_front = queue_front[queue_front["has_adverse_queue_front"]].sort_values("onset_min").head(1)
    if first_front.empty:
        first_text = "No lane crossed the adverse queue-front threshold."
    else:
        row = first_front.iloc[0]
        first_text = (
            f"The earliest lane queue-front signal appears at {row['onset_min']:.1f} min "
            f"on candidate {row['candidate_id']} ({row['onset_role']} lane {row['onset_lane_id']}), "
            f"with delta queue proxy {row['onset_delta_queue_proxy_s']:.2f} s."
        )
    NOTE_OUT.write_text(
        dedent(
            f"""\
            # Fig. 5 Lane/FCD Forensics Note

            ## Purpose

            This package upgrades the Fig. 5 physical-mechanism evidence from edgeData-only
            proxies to lane-level and vehicle-trajectory evidence. It uses existing SUMO
            fixed-route outputs and does not run a new simulation.

            ## Source Scope

            - Source root: `{RAW_ROOT.relative_to(ROOT)}`
            - Human baseline: `{HUMAN}`
            - Strategy: `{STRATEGY}`
            - Complete lane/FCD candidate count: {available_candidates}
            - Important scope note: this is the Berlin-Mitte five-bottleneck FCD subset.
              The later V5 nine-candidate panel retained edge/emission outputs but not
              lane/FCD files, so this package is a mechanism-hardening subset rather than
              the final full-panel lane/FCD census.

            ## Main Lane/FCD Findings

            - {adverse_candidates} of {available_candidates} candidates show a lane-level
              adverse queue-front signal using the threshold
              `delta(queue proxy) >= {QUEUE_DELTA_ONSET_S:.0f} s`.
            - {patient_zero_candidates} candidates have a matching FCD vehicle on the
              onset/peak lane and time window, allowing a patient-zero trajectory trace.
            - The maximum lane-level strategy-minus-human queue proxy increase is
              {max_queue:.2f} s.
            - Weighted cluster FCD changes are: high-VSP share {high_vsp_delta:.3f}
              percentage points, idle/low-speed share {idle_delta:.3f} percentage points,
              and mean speed {speed_delta:.3f} m/s.
            - {first_text}

            ## Interpretation For The Manuscript

            These results make the physical claim sharper: the adverse city-scale outcome
            is not only a MATSim behavioral artifact and not only an edgeData aggregation
            artifact. In at least part of the real-road SUMO evidence, the strategy changes
            lane-resolved queue burden and produces identifiable vehicle-level low-speed
            events near the onset/peak lane. This supports the forensic chain:

            `micro control -> lane queue-front / discharge disturbance -> link cost signal
            -> route/mode/exposure response -> city-scale AMF`.

            The result should still be worded carefully. It is a hardening subset, not a
            final full-city lane/FCD proof. The full Nature-grade version should regenerate
            lane/FCD outputs for the nine-candidate V5 panel or for the final Open Berlin
            bottleneck census panel.

            ## Outputs

            - `fig5_lane_fcd_source_audit.csv`
            - `fig5_lane_fcd_lane_rows.csv`
            - `fig5_lane_fcd_lane_delta_rows.csv`
            - `fig5_lane_fcd_queue_front_events.csv`
            - `fig5_lane_fcd_fcd_rows.csv`
            - `fig5_lane_fcd_fcd_summary.csv`
            - `fig5_lane_fcd_patient_zero_vehicle_events.csv`
            - `fig5_lane_fcd_patient_zero_vehicle_traces.csv`
            - `fig5_lane_fcd_forensics.png`
            - `fig5_lane_fcd_forensics.svg`
            """
        ),
        encoding="utf-8",
    )


def load_role_map(path: Path) -> dict[str, str]:
    role_map: dict[str, str] = {}
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            edge_id = row["edge_id"]
            role_map[edge_id] = normalize_role(row.get("trace_role", "cluster"))
    return role_map


def infer_candidate_id(dirname: str, panel_meta: dict[str, dict[str, str | float]]) -> str | None:
    candidates = sorted(panel_meta, key=len, reverse=True)
    for candidate_id in candidates:
        if dirname.startswith(candidate_id):
            return candidate_id
    return None


def normalize_role(role: str) -> str:
    role = (role or "cluster").strip().lower()
    if "upstream" in role:
        return "upstream"
    if "downstream" in role:
        return "downstream"
    return "cluster"


def lane_to_edge(lane_id: str) -> str:
    if "_" not in lane_id:
        return lane_id
    return lane_id.rsplit("_", 1)[0]


def as_float(value: str | None) -> float:
    if value is None or value == "":
        return 0.0
    try:
        return float(value)
    except ValueError:
        return 0.0


def file_size(path: Path) -> int:
    return path.stat().st_size if path.exists() else 0


def weighted_mean(rows: pd.DataFrame, column: str) -> float:
    if rows.empty:
        return math.nan
    weights = rows["panel_weight"].astype(float)
    if weights.sum() <= 0:
        return float(rows[column].mean())
    return float((rows[column].astype(float) * weights).sum() / weights.sum())


if __name__ == "__main__":
    main()
