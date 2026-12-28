"""Prepare Fig. 5 v2 temporal-forensics evidence from SUMO edgeData.

This script upgrades the Fig. 5 physical-forensics package from summary-level
tables to time-series evidence. It reads existing fixed-route SUMO edgeData
outputs for the Open Berlin V5 multi-bottleneck panel and produces:

1. production-accumulation/MFD proxy trajectories,
2. first-onset "patient-zero" edge evidence,
3. upstream/core/downstream queue-propagation proxies.

No new simulation is run here. The raw stage2 gate directory is intentionally
treated as an input artifact.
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
RAW_ROOT = ROOT / "05_experiment_runs" / "phase3_open_berlin_multibottleneck_stage2_gate_root_v5"
PANEL_ROWS = (
    ROOT
    / "05_experiment_runs"
    / "phase3_open_berlin_multibottleneck_weighted_panel_strategy_gate_v5"
    / "weighted_panel_strategy_gate_candidate_rows.csv"
)
OUT_DIR = ROOT / "06_figures_and_tables" / "fig5_temporal_forensics"

HUMAN = "human_baseline"
STRATEGY = "trip_wide_mild_eco_weaker_p100"
MAIN_STRATEGY = "trip_wide_mild_eco_weaker_p100"

PNG_OUT = OUT_DIR / "fig5_temporal_forensics.png"
SVG_OUT = OUT_DIR / "fig5_temporal_forensics.svg"
NOTE_OUT = OUT_DIR / "FIG5_TEMPORAL_FORENSICS_NOTE.md"

ROLE_ORDER = ["upstream", "cluster", "downstream", "all_micro"]
ROLE_COLORS = {
    "upstream": "#5B84B1",
    "cluster": "#C45A4A",
    "downstream": "#6FA86F",
    "all_micro": "#202020",
}
HUMAN_COLOR = "#6F6F6F"
STRATEGY_COLOR = "#24734F"
ADVERSE_COLOR = "#B4473F"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    panel_weights = load_panel_weights()
    edge_rows = load_all_edge_rows(panel_weights)

    if edge_rows.empty:
        raise RuntimeError(f"No edgeData rows found under {RAW_ROOT}")

    edge_rows.to_csv(OUT_DIR / "fig5_temporal_edge_rows.csv", index=False)
    scope_ts = aggregate_scope_timeseries(edge_rows)
    scope_ts.to_csv(OUT_DIR / "fig5_temporal_scope_timeseries.csv", index=False)
    panel_ts = aggregate_panel_timeseries(scope_ts)
    panel_ts.to_csv(OUT_DIR / "fig5_temporal_panel_timeseries.csv", index=False)
    delta_ts = compute_delta_timeseries(scope_ts)
    delta_ts.to_csv(OUT_DIR / "fig5_temporal_delta_timeseries.csv", index=False)
    patient_zero = detect_patient_zero(edge_rows)
    patient_zero.to_csv(OUT_DIR / "fig5_temporal_patient_zero_edges.csv", index=False)
    summary = build_summary(scope_ts, panel_ts, delta_ts, patient_zero)
    summary.to_csv(OUT_DIR / "fig5_temporal_forensics_summary.csv", index=False)

    plot(panel_ts, delta_ts, patient_zero, PNG_OUT)
    plot(panel_ts, delta_ts, patient_zero, SVG_OUT)
    write_note(summary, patient_zero)

    print(f"wrote={PNG_OUT}")
    print(f"wrote={SVG_OUT}")
    print(f"wrote={NOTE_OUT}")


def load_panel_weights() -> dict[str, dict[str, str | float]]:
    rows = pd.read_csv(PANEL_ROWS)
    rows = rows[rows["strategy_key"] == MAIN_STRATEGY].copy()
    out: dict[str, dict[str, str | float]] = {}
    for _, row in rows.iterrows():
        candidate_id = str(row["matsim_link_id"])
        out[candidate_id] = {
            "candidate_id": candidate_id,
            "bottleneck_type": str(row["bottleneck_type"]),
            "mechanism_class": str(row["mechanism_class"]),
            "weight": float(row["normalized_completed_panel_weight"]),
            "micro_delta_co2_pct": float(row["micro_region_delta_CO2_pct_vs_human"]),
            "route_delta_co2_pct": float(row["route_slice_delta_CO2_pct_vs_human"]),
            "delta_peak_outflow_veh_h": float(row["delta_cluster_peak_outflow_veh_h_vs_human"]),
        }
    return out


def load_all_edge_rows(panel_weights: dict[str, dict[str, str | float]]) -> pd.DataFrame:
    rows: list[dict[str, str | float]] = []
    for candidate_dir in sorted(p for p in RAW_ROOT.iterdir() if p.is_dir()):
        role_path = candidate_dir / "summary" / "hybrid_strategy_cluster_definition.csv"
        if not role_path.exists():
            continue
        role_map = load_role_map(role_path)
        candidate_id = infer_candidate_id(candidate_dir.name, panel_weights)
        if candidate_id is None:
            continue
        meta = panel_weights[candidate_id]
        for scenario in [HUMAN, STRATEGY]:
            edge_path = candidate_dir / "outputs" / scenario / "edge_60s.xml"
            if not edge_path.exists():
                continue
            rows.extend(parse_edge_file(edge_path, candidate_dir.name, candidate_id, scenario, role_map, meta))
    return pd.DataFrame(rows)


def load_role_map(path: Path) -> dict[str, str]:
    role_map: dict[str, str] = {}
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            edge_id = row["edge_id"]
            role = normalize_role(row.get("trace_role", "cluster"))
            role_map[edge_id] = role
    return role_map


def infer_candidate_id(dirname: str, panel_weights: dict[str, dict[str, str | float]]) -> str | None:
    candidates = sorted(panel_weights, key=len, reverse=True)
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


def parse_edge_file(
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
        elif event == "end" and elem.tag == "edge":
            edge_id = elem.attrib.get("id", "")
            if edge_id not in role_map:
                elem.clear()
                continue
            duration = max(current_end - current_begin, 1.0)
            sampled_seconds = as_float(elem.attrib.get("sampledSeconds"))
            speed = as_float(elem.attrib.get("speed"))
            speed_relative = as_float(elem.attrib.get("speedRelative"))
            waiting = as_float(elem.attrib.get("waitingTime"))
            time_loss = as_float(elem.attrib.get("timeLoss"))
            density = as_float(elem.attrib.get("density"))
            flow = as_float(elem.attrib.get("flow"))
            rows.append(
                {
                    "candidate_label": candidate_label,
                    "candidate_id": candidate_id,
                    "scenario": scenario,
                    "bottleneck_type": str(meta["bottleneck_type"]),
                    "mechanism_class": str(meta["mechanism_class"]),
                    "panel_weight": float(meta["weight"]),
                    "begin_s": current_begin,
                    "end_s": current_end,
                    "time_min_from_start": (current_begin - (run_begin or current_begin)) / 60.0,
                    "duration_s": duration,
                    "edge_id": edge_id,
                    "role": role_map[edge_id],
                    "sampled_seconds": sampled_seconds,
                    "accumulation_proxy_veh": sampled_seconds / duration,
                    "production_proxy": speed * sampled_seconds / duration,
                    "speed_m_s": speed,
                    "speed_relative": speed_relative,
                    "density": density,
                    "flow_veh_h": flow,
                    "waiting_s": waiting,
                    "time_loss_s": time_loss,
                    "queue_proxy_s": waiting + time_loss,
                }
            )
            elem.clear()
        elif event == "end" and elem.tag == "interval":
            elem.clear()
    return rows


def as_float(value: str | None) -> float:
    if value is None or value == "":
        return 0.0
    try:
        return float(value)
    except ValueError:
        return 0.0


def aggregate_scope_timeseries(edge_rows: pd.DataFrame) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    base_keys = [
        "candidate_label",
        "candidate_id",
        "scenario",
        "bottleneck_type",
        "mechanism_class",
        "panel_weight",
        "begin_s",
        "end_s",
        "time_min_from_start",
    ]
    for role in ["upstream", "cluster", "downstream"]:
        part = edge_rows[edge_rows["role"] == role].copy()
        if not part.empty:
            frames.append(aggregate_one_scope(part, base_keys, role))
    frames.append(aggregate_one_scope(edge_rows.copy(), base_keys, "all_micro"))
    return pd.concat(frames, ignore_index=True)


def aggregate_one_scope(rows: pd.DataFrame, base_keys: list[str], scope: str) -> pd.DataFrame:
    grouped = rows.groupby(base_keys, dropna=False)
    out = grouped.agg(
        active_edge_count=("edge_id", "nunique"),
        accumulation_proxy_veh=("accumulation_proxy_veh", "sum"),
        production_proxy=("production_proxy", "sum"),
        total_waiting_s=("waiting_s", "sum"),
        total_time_loss_s=("time_loss_s", "sum"),
        queue_proxy_s=("queue_proxy_s", "sum"),
        mean_density=("density", "mean"),
        total_flow_veh_h=("flow_veh_h", "sum"),
        weighted_speed_num=("production_proxy", "sum"),
        sampled_seconds_sum=("sampled_seconds", "sum"),
    ).reset_index()
    out["scope"] = scope
    out["mean_speed_m_s"] = out.apply(
        lambda row: row["weighted_speed_num"] / max(row["accumulation_proxy_veh"], 1e-9),
        axis=1,
    )
    out = out.drop(columns=["weighted_speed_num", "sampled_seconds_sum"])
    return out


def aggregate_panel_timeseries(scope_ts: pd.DataFrame) -> pd.DataFrame:
    metric_cols = [
        "accumulation_proxy_veh",
        "production_proxy",
        "total_waiting_s",
        "total_time_loss_s",
        "queue_proxy_s",
        "mean_density",
        "total_flow_veh_h",
        "mean_speed_m_s",
    ]
    rows = scope_ts.copy()
    for col in metric_cols:
        rows[f"weighted_{col}"] = rows[col] * rows["panel_weight"]
    grouped = rows.groupby(["scenario", "scope", "time_min_from_start"], dropna=False)
    out = grouped.agg(
        begin_s=("begin_s", "min"),
        end_s=("end_s", "max"),
        **{f"weighted_{col}": (f"weighted_{col}", "sum") for col in metric_cols},
    ).reset_index()
    out = out.rename(columns={f"weighted_{col}": col for col in metric_cols})
    return out


def compute_delta_timeseries(scope_ts: pd.DataFrame) -> pd.DataFrame:
    metric_cols = [
        "accumulation_proxy_veh",
        "production_proxy",
        "total_waiting_s",
        "total_time_loss_s",
        "queue_proxy_s",
        "mean_density",
        "total_flow_veh_h",
        "mean_speed_m_s",
    ]
    keys = [
        "candidate_label",
        "candidate_id",
        "bottleneck_type",
        "mechanism_class",
        "panel_weight",
        "begin_s",
        "end_s",
        "time_min_from_start",
        "scope",
    ]
    human = scope_ts[scope_ts["scenario"] == HUMAN][keys + metric_cols].copy()
    strategy = scope_ts[scope_ts["scenario"] == STRATEGY][keys + metric_cols].copy()
    merged = strategy.merge(human, on=keys, suffixes=("_strategy", "_human"), how="outer").fillna(0.0)
    for col in metric_cols:
        merged[f"delta_{col}"] = merged[f"{col}_strategy"] - merged[f"{col}_human"]
        merged[f"weighted_delta_{col}"] = merged[f"delta_{col}"] * merged["panel_weight"]
    return merged


def detect_patient_zero(edge_rows: pd.DataFrame) -> pd.DataFrame:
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
        "role",
    ]
    metric_cols = [
        "waiting_s",
        "time_loss_s",
        "queue_proxy_s",
        "speed_m_s",
        "speed_relative",
        "density",
        "flow_veh_h",
        "accumulation_proxy_veh",
    ]
    human = edge_rows[edge_rows["scenario"] == HUMAN][keys + metric_cols].copy()
    strategy = edge_rows[edge_rows["scenario"] == STRATEGY][keys + metric_cols].copy()
    merged = strategy.merge(human, on=keys, suffixes=("_strategy", "_human"), how="outer").fillna(0.0)
    for col in metric_cols:
        merged[f"delta_{col}"] = merged[f"{col}_strategy"] - merged[f"{col}_human"]
    merged["adverse_score"] = (
        merged["delta_queue_proxy_s"]
        + 0.5 * merged["delta_accumulation_proxy_veh"]
        + 5.0 * (-merged["delta_speed_relative"]).clip(lower=0.0)
    )
    adverse = merged[
        (merged["delta_queue_proxy_s"] >= 5.0)
        | (merged["delta_waiting_s"] >= 2.0)
        | ((merged["delta_speed_relative"] <= -0.10) & (merged["delta_accumulation_proxy_veh"] >= 0.25))
    ].copy()
    if adverse.empty:
        return pd.DataFrame(
            columns=[
                "candidate_id",
                "candidate_label",
                "bottleneck_type",
                "edge_id",
                "role",
                "first_begin_s",
                "first_time_min_from_start",
                "delta_queue_proxy_s",
                "delta_waiting_s",
                "delta_time_loss_s",
                "delta_speed_relative",
                "delta_accumulation_proxy_veh",
                "adverse_score",
                "onset_class",
            ]
        )
    adverse = adverse.sort_values(["candidate_id", "begin_s", "adverse_score"], ascending=[True, True, False])
    first = adverse.groupby("candidate_id", as_index=False).first()
    first = first.rename(columns={"begin_s": "first_begin_s", "time_min_from_start": "first_time_min_from_start"})
    first["onset_class"] = first["role"].map(
        {
            "upstream": "upstream_first",
            "cluster": "core_first",
            "downstream": "downstream_first",
        }
    ).fillna("unknown_first")
    keep = [
        "candidate_id",
        "candidate_label",
        "bottleneck_type",
        "edge_id",
        "role",
        "first_begin_s",
        "first_time_min_from_start",
        "delta_queue_proxy_s",
        "delta_waiting_s",
        "delta_time_loss_s",
        "delta_speed_relative",
        "delta_accumulation_proxy_veh",
        "adverse_score",
        "onset_class",
    ]
    return first[keep]


def build_summary(
    scope_ts: pd.DataFrame,
    panel_ts: pd.DataFrame,
    delta_ts: pd.DataFrame,
    patient_zero: pd.DataFrame,
) -> pd.DataFrame:
    rows: list[dict[str, str | float]] = []
    panel_all = panel_ts[panel_ts["scope"] == "all_micro"]
    human = panel_all[panel_all["scenario"] == HUMAN].sort_values("begin_s")
    strategy = panel_all[panel_all["scenario"] == STRATEGY].sort_values("begin_s")
    human_area = loop_area(human["accumulation_proxy_veh"], human["production_proxy"])
    strategy_area = loop_area(strategy["accumulation_proxy_veh"], strategy["production_proxy"])
    rows.append(
        {
            "evidence_block": "mfd_proxy_hysteresis",
            "metric": "production_accumulation_loop_area",
            "value": f"human={human_area:.6f}; strategy={strategy_area:.6f}; delta={strategy_area - human_area:.6f}",
            "interpretation": "EdgeData production-accumulation proxy; sign/magnitude is a temporal-state diagnostic, not a calibrated city MFD.",
        }
    )
    panel_delta = delta_ts.groupby(["scope", "time_min_from_start"], dropna=False)[
        ["weighted_delta_queue_proxy_s", "weighted_delta_total_waiting_s", "weighted_delta_total_time_loss_s"]
    ].sum().reset_index()
    for scope in ROLE_ORDER:
        scope_rows = panel_delta[panel_delta["scope"] == scope]
        if scope_rows.empty:
            continue
        peak = scope_rows.loc[scope_rows["weighted_delta_queue_proxy_s"].idxmax()]
        rows.append(
            {
                "evidence_block": "queue_spillback_proxy",
                "metric": f"{scope}_peak_weighted_delta_queue_proxy_s",
                "value": f"{peak['weighted_delta_queue_proxy_s']:.6f} at minute {peak['time_min_from_start']:.1f}",
                "interpretation": "Positive values mark time windows where strategy creates more waiting/time-loss pressure than human.",
            }
        )
    rows.append(
        {
            "evidence_block": "patient_zero",
            "metric": "candidate_count_with_adverse_onset",
            "value": f"{len(patient_zero)}",
            "interpretation": "First edge/time meeting queue, waiting or speed-relative adverse-onset thresholds.",
        }
    )
    if not patient_zero.empty:
        earliest = patient_zero.sort_values(["first_time_min_from_start", "adverse_score"], ascending=[True, False]).iloc[0]
        rows.append(
            {
                "evidence_block": "patient_zero",
                "metric": "earliest_onset",
                "value": (
                    f"{earliest['candidate_id']} edge {earliest['edge_id']} role {earliest['role']} "
                    f"at minute {earliest['first_time_min_from_start']:.1f}"
                ),
                "interpretation": "Earliest detected local adverse physical signal in the fixed-route V5 SUMO panel.",
            }
        )
    return pd.DataFrame(rows)


def loop_area(x: pd.Series, y: pd.Series) -> float:
    xs = list(pd.to_numeric(x, errors="coerce").fillna(0.0))
    ys = list(pd.to_numeric(y, errors="coerce").fillna(0.0))
    if len(xs) < 3:
        return 0.0
    area = 0.0
    for i in range(len(xs)):
        j = (i + 1) % len(xs)
        area += xs[i] * ys[j] - xs[j] * ys[i]
    return abs(area) / 2.0


def plot(panel_ts: pd.DataFrame, delta_ts: pd.DataFrame, patient_zero: pd.DataFrame, path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(13.2, 8.8))
    ax_a, ax_b, ax_c, ax_d = axes.ravel()
    plot_mfd_proxy(ax_a, panel_ts)
    plot_queue_roles(ax_b, delta_ts)
    plot_patient_zero(ax_c, patient_zero)
    plot_delta_phase(ax_d, delta_ts)
    fig.suptitle("Fig. 5 v2 temporal forensics from SUMO edgeData", fontsize=13, y=0.992)
    fig.tight_layout(rect=(0, 0, 1, 0.965))
    fig.savefig(path, dpi=260 if path.suffix.lower() == ".png" else None, bbox_inches="tight")
    plt.close(fig)


def plot_mfd_proxy(ax: plt.Axes, panel_ts: pd.DataFrame) -> None:
    rows = panel_ts[panel_ts["scope"] == "all_micro"].copy()
    for scenario, color, label in [(HUMAN, HUMAN_COLOR, "human"), (STRATEGY, STRATEGY_COLOR, "eco strategy")]:
        part = rows[rows["scenario"] == scenario].sort_values("begin_s")
        ax.plot(part["accumulation_proxy_veh"], part["production_proxy"], color=color, linewidth=1.4, marker="o", markersize=3.2, label=label)
        if len(part) > 2:
            for idx in [0, len(part) // 2, len(part) - 1]:
                row = part.iloc[idx]
                ax.text(row["accumulation_proxy_veh"], row["production_proxy"], f"{row['time_min_from_start']:.0f}m", fontsize=6.5, color=color)
    ax.grid(True, color="#E2E2E2", linewidth=0.7)
    ax.set_title("A. Panel production-accumulation proxy", fontsize=11)
    ax.set_xlabel("Accumulation proxy (veh)")
    ax.set_ylabel("Production proxy (speed-weighted veh)")
    ax.legend(frameon=False, fontsize=8)
    ax.text(0.02, 0.04, "EdgeData proxy over V5 micro-regions;\nused as a temporal-state diagnostic.", transform=ax.transAxes, fontsize=7.4, color="#333333")


def plot_queue_roles(ax: plt.Axes, delta_ts: pd.DataFrame) -> None:
    panel_delta = delta_ts.groupby(["scope", "time_min_from_start"], dropna=False)[
        "weighted_delta_queue_proxy_s"
    ].sum().reset_index()
    for scope in ["upstream", "cluster", "downstream"]:
        part = panel_delta[panel_delta["scope"] == scope].sort_values("time_min_from_start")
        if part.empty:
            continue
        ax.plot(part["time_min_from_start"], part["weighted_delta_queue_proxy_s"], color=ROLE_COLORS[scope], linewidth=1.5, label=scope)
    ax.axhline(0.0, color="#222222", linewidth=0.8)
    ax.grid(True, color="#E2E2E2", linewidth=0.7)
    ax.set_title("B. Weighted queue/spillback pressure by role", fontsize=11)
    ax.set_xlabel("Minutes from SUMO window start")
    ax.set_ylabel("Weighted delta queue proxy (s)")
    ax.legend(frameon=False, fontsize=8)


def plot_patient_zero(ax: plt.Axes, patient_zero: pd.DataFrame) -> None:
    if patient_zero.empty:
        ax.text(0.5, 0.5, "No adverse onset detected", ha="center", va="center")
        ax.set_axis_off()
        return
    rows = patient_zero.sort_values("first_time_min_from_start")
    colors = [ROLE_COLORS.get(role, HUMAN_COLOR) for role in rows["role"]]
    labels = [f"{row.candidate_id}\n{row.edge_id}" for row in rows.itertuples()]
    ax.barh(labels, rows["first_time_min_from_start"], color=colors, height=0.62)
    ax.invert_yaxis()
    ax.grid(True, axis="x", color="#E2E2E2", linewidth=0.7)
    ax.set_title("C. Patient-zero adverse onset", fontsize=11)
    ax.set_xlabel("First adverse minute from SUMO window start")
    ax.tick_params(axis="y", labelsize=7)
    for y, row in enumerate(rows.itertuples()):
        ax.text(row.first_time_min_from_start + 0.6, y, row.role, va="center", fontsize=7)


def plot_delta_phase(ax: plt.Axes, delta_ts: pd.DataFrame) -> None:
    panel_delta = delta_ts[delta_ts["scope"] == "all_micro"].groupby(["time_min_from_start"], dropna=False)[
        ["weighted_delta_accumulation_proxy_veh", "weighted_delta_production_proxy", "weighted_delta_queue_proxy_s"]
    ].sum().reset_index().sort_values("time_min_from_start")
    colors = [ADVERSE_COLOR if q > 0 else STRATEGY_COLOR for q in panel_delta["weighted_delta_queue_proxy_s"]]
    ax.scatter(
        panel_delta["weighted_delta_accumulation_proxy_veh"],
        panel_delta["weighted_delta_production_proxy"],
        s=42,
        c=colors,
        edgecolor="white",
        linewidth=0.6,
    )
    ax.axhline(0.0, color="#222222", linewidth=0.8)
    ax.axvline(0.0, color="#222222", linewidth=0.8)
    ax.grid(True, color="#E2E2E2", linewidth=0.7)
    ax.set_title("D. Strategy-minus-human temporal phase", fontsize=11)
    ax.set_xlabel("Delta accumulation proxy (veh)")
    ax.set_ylabel("Delta production proxy")
    ax.text(0.02, 0.04, "Red points: positive queue proxy.\nGreen points: no added queue pressure.", transform=ax.transAxes, fontsize=7.4, color="#333333")


def write_note(summary: pd.DataFrame, patient_zero: pd.DataFrame) -> None:
    earliest_text = "No adverse onset detected."
    if not patient_zero.empty:
        earliest = patient_zero.sort_values(["first_time_min_from_start", "adverse_score"], ascending=[True, False]).iloc[0]
        earliest_text = (
            f"Earliest detected adverse onset: candidate `{earliest['candidate_id']}`, "
            f"edge `{earliest['edge_id']}`, role `{earliest['role']}`, "
            f"minute `{earliest['first_time_min_from_start']:.1f}`."
        )
    summary_lines = "\n".join(
        f"- `{row.metric}`: {row.value} ({row.interpretation})"
        for row in summary.itertuples()
    )
    header = dedent(
        """
        # Fig. 5 Temporal-Forensics Package

        ## Purpose

        This is the v2 hardening layer for Fig. 5. The previous package showed
        summary-level physical forensics; this package adds time-resolved
        evidence from SUMO `edge_60s.xml` outputs for the V5 multi-bottleneck
        fixed-route panel.

        ## Input Scope

        - Raw input root:
          `05_experiment_runs/phase3_open_berlin_multibottleneck_stage2_gate_root_v5`.
        - Scenarios compared: `human_baseline` versus
          `trip_wide_mild_eco_weaker_p100`.
        - Spatial scope: candidate-specific micro-region edges from
          `summary/hybrid_strategy_cluster_definition.csv`, split into
          upstream, cluster/core and downstream roles.
        - Time normalization: each candidate is indexed by its own first SUMO
          edgeData interval, so patient-zero minutes are comparable within each
          local route-slice window.

        ## What The Proxies Mean

        - Accumulation proxy = edge sampledSeconds / interval duration.
        - Production proxy = speed-weighted accumulation proxy.
        - Queue/spillback proxy = edge waiting time + time loss, aggregated by
          upstream/core/downstream role.
        - Patient-zero edge = first edge/time window where strategy-minus-human
          queue, waiting or speed-relative deterioration exceeds the current
          diagnostic threshold.

        These are edgeData diagnostics, not yet a full lane-level spillback
        front or calibrated city MFD.

        ## Summary
        """
    ).strip()

    footer = dedent(
        f"""
        {earliest_text}

        ## Manuscript Use

        This package supports the physical part of the preservation theory:
        the same microscopic strategy can alter the temporal state of the
        bottleneck panel before MATSim behavior feedback is even considered.
        It gives a reproducible bridge from summary evidence to direct
        temporal-causal evidence.

        ## Outputs

        - `fig5_temporal_forensics.png`
        - `fig5_temporal_forensics.svg`
        - `fig5_temporal_edge_rows.csv`
        - `fig5_temporal_scope_timeseries.csv`
        - `fig5_temporal_panel_timeseries.csv`
        - `fig5_temporal_delta_timeseries.csv`
        - `fig5_temporal_patient_zero_edges.csv`
        - `fig5_temporal_forensics_summary.csv`

        ## Next Hardening

        If publication-grade physical causality is required, add lane-level or
        FCD-based outputs for the same candidates and rerun this package with
        explicit queue-front propagation and vehicle trajectory evidence.
        """
    ).strip()
    note = f"{header}\n\n{summary_lines}\n\n{footer}"
    NOTE_OUT.write_text(note + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
