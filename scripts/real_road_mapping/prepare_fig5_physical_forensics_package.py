"""Prepare the Fig. 5 physical-forensics evidence package.

The figure package is intentionally built from already completed real-road
Open Berlin / SUMO experiments. It does not run a new simulation. The goal is
to make the physical mechanism evidence auditable:

1. fixed-route multi-bottleneck SUMO signals,
2. MATSim B1/B2/B3 behavior-channel propagation,
3. seed-sensitive policy-cost transition band,
4. outside-route intensity sufficiency boundary.
"""

from __future__ import annotations

from pathlib import Path
from textwrap import dedent

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "06_figures_and_tables" / "fig5_physical_forensics"

PANEL_DIR = ROOT / "05_experiment_runs" / "phase3_open_berlin_multibottleneck_weighted_panel_strategy_gate_v5"
PANEL_ROWS = PANEL_DIR / "weighted_panel_strategy_gate_candidate_rows.csv"
PANEL_SUMMARY = PANEL_DIR / "weighted_panel_strategy_gate_summary.csv"

B123_DIR = ROOT / "05_experiment_runs" / "phase3_open_berlin_panel_cpu1_b3_20it_v5_offline_inputs"
B123_FILES = [
    B123_DIR / "open_berlin_b1_time_windowed_feedback_20it_city_proxy.csv",
    B123_DIR / "open_berlin_b2_time_windowed_feedback_20it_city_proxy.csv",
    B123_DIR / "open_berlin_b3_time_windowed_feedback_20it_city_proxy.csv",
]
P025_FILE = (
    ROOT
    / "05_experiment_runs"
    / "phase3_open_berlin_panel_cpu1_b3_20it_v5_p025"
    / "open_berlin_b3_time_windowed_feedback_20it_p025_city_proxy.csv"
)

POLICY_DIR = ROOT / "05_experiment_runs" / "phase3_open_berlin_panel_cpu1_b3_policy_cost_proxy_seed_sweep_v1"
POLICY_SEEDS = POLICY_DIR / "policy_cost_proxy_seed_sweep_summary.csv"
POLICY_OFFSETS = POLICY_DIR / "policy_cost_proxy_seed_sweep_by_offset.csv"

OUTSIDE_BOUNDARY = B123_DIR / "panel_stage2b_outside_intensity_boundary_summary.csv"

MAIN_STRATEGY = "trip_wide_mild_eco_weaker_p100"
LOW_PENETRATION_STRATEGY = "trip_wide_mild_eco_weaker_p025"

PNG_OUT = OUT_DIR / "fig5_physical_forensics.png"
SVG_OUT = OUT_DIR / "fig5_physical_forensics.svg"
NOTE_OUT = OUT_DIR / "FIG5_PHYSICAL_FORENSICS_NOTE.md"


COLORS = {
    "arterial_corridor": "#3B6EA8",
    "signal_or_intersection_candidate": "#2F8F63",
    "merge_or_ramp_candidate": "#8F5DA8",
    "bridge_or_narrow_passage_candidate": "#C07A2D",
    "commercial_or_activity_center_corridor": "#B94B48",
    "local_or_collector_corridor": "#6E6E6E",
}
PRESERVED = "#24734F"
REVERSED = "#B4473F"
NEUTRAL = "#555555"
KEY_CANDIDATE_LABELS = {"4615457#0", "60333313", "462969550#0", "-159081775", "-24242882"}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    candidate_rows = load_candidate_tradeoff()
    weighted_signature = load_weighted_signature()
    behavior_rows = load_behavior_attribution()
    penetration_rows = load_penetration_sensitivity(behavior_rows)
    policy_seed_rows = pd.read_csv(POLICY_SEEDS)
    policy_offset_rows = pd.read_csv(POLICY_OFFSETS)
    outside_boundary = pd.read_csv(OUTSIDE_BOUNDARY)
    register = build_evidence_register(
        candidate_rows,
        weighted_signature,
        behavior_rows,
        penetration_rows,
        policy_offset_rows,
        outside_boundary,
    )

    candidate_rows.to_csv(OUT_DIR / "fig5_candidate_tradeoff_input.csv", index=False)
    weighted_signature.to_csv(OUT_DIR / "fig5_weighted_physical_signature_input.csv", index=False)
    behavior_rows.to_csv(OUT_DIR / "fig5_b123_behavior_attribution_input.csv", index=False)
    penetration_rows.to_csv(OUT_DIR / "fig5_penetration_sensitivity_input.csv", index=False)
    policy_seed_rows.to_csv(OUT_DIR / "fig5_policy_cost_seed_input.csv", index=False)
    policy_offset_rows.to_csv(OUT_DIR / "fig5_policy_cost_offset_summary_input.csv", index=False)
    outside_boundary.to_csv(OUT_DIR / "fig5_outside_intensity_boundary_input.csv", index=False)
    register.to_csv(OUT_DIR / "fig5_forensic_evidence_register.csv", index=False)

    plot(candidate_rows, behavior_rows, policy_seed_rows, policy_offset_rows, outside_boundary, PNG_OUT)
    plot(candidate_rows, behavior_rows, policy_seed_rows, policy_offset_rows, outside_boundary, SVG_OUT)
    write_note(candidate_rows, weighted_signature, behavior_rows, penetration_rows, policy_offset_rows, outside_boundary, register)

    print(f"wrote={PNG_OUT}")
    print(f"wrote={SVG_OUT}")
    print(f"wrote={NOTE_OUT}")


def load_candidate_tradeoff() -> pd.DataFrame:
    rows = pd.read_csv(PANEL_ROWS)
    rows = rows[rows["strategy_key"] == MAIN_STRATEGY].copy()
    rows["micro_co2_benefit_pct"] = -rows["micro_region_delta_CO2_pct_vs_human"]
    rows["route_co2_benefit_pct"] = -rows["route_slice_delta_CO2_pct_vs_human"]
    rows["outside_co2_benefit_pct"] = -rows["outside_route_slice_delta_CO2_pct_vs_human"]
    rows["outflow_preservation_veh_h"] = rows["delta_cluster_peak_outflow_veh_h_vs_human"]
    rows["high_vsp_delta_pp"] = 100.0 * rows["delta_fcd_high_vsp_share_ge_9_vs_human"]
    rows["idle_delta_pp"] = 100.0 * rows["delta_fcd_idle_share_vs_human"]
    rows["label"] = rows["matsim_link_id"].astype(str)
    keep = [
        "matsim_link_id",
        "candidate_id",
        "label",
        "bottleneck_type",
        "mechanism_class",
        "selected_hour_vehicle_count",
        "normalized_completed_panel_weight",
        "route_slice_delta_CO2_pct_vs_human",
        "micro_region_delta_CO2_pct_vs_human",
        "outside_route_slice_delta_CO2_pct_vs_human",
        "route_co2_benefit_pct",
        "micro_co2_benefit_pct",
        "outside_co2_benefit_pct",
        "delta_mean_time_loss_s_vs_human",
        "delta_mean_waiting_time_s_vs_human",
        "outflow_preservation_veh_h",
        "high_vsp_delta_pp",
        "idle_delta_pp",
        "decision_gate",
        "hybrid_gate_relative",
    ]
    return rows[keep].sort_values("normalized_completed_panel_weight", ascending=False)


def load_weighted_signature() -> pd.DataFrame:
    rows = pd.read_csv(PANEL_SUMMARY)
    rows["route_co2_benefit_pct"] = -rows["weighted_route_slice_delta_CO2_pct"]
    rows["micro_co2_benefit_pct"] = -rows["weighted_micro_region_delta_CO2_pct"]
    rows["outside_co2_benefit_pct"] = -rows["weighted_outside_route_slice_delta_CO2_pct"]
    rows["high_vsp_delta_pp"] = 100.0 * rows["weighted_delta_high_vsp_share_ge_9"]
    rows["idle_delta_pp"] = 100.0 * rows["weighted_delta_idle_share"]
    return rows


def load_behavior_attribution() -> pd.DataFrame:
    rows = pd.concat([pd.read_csv(path) for path in B123_FILES], ignore_index=True)
    keep = [
        "behavior_variant",
        "strategy_key",
        "iterations",
        "micro_route_slice_delta_CO2_pct_vs_human",
        "delta_tailpipe_proxy_g",
        "delta_tailpipe_proxy_pct",
        "real_road_amf_pct_proxy",
        "delta_car_trip_count",
        "delta_car_distance_km_total",
        "delta_car_distance_pct",
        "delta_mean_car_travel_time_s",
        "delta_mean_car_moving_excess_time_s",
        "cross_scale_direction",
    ]
    return rows[keep].copy()


def load_penetration_sensitivity(behavior_rows: pd.DataFrame) -> pd.DataFrame:
    p025 = pd.read_csv(P025_FILE)
    rows = pd.concat([behavior_rows[behavior_rows["behavior_variant"] == "B3"], p025], ignore_index=True)
    rows["penetration_rate"] = rows["strategy_key"].map(
        {
            MAIN_STRATEGY: 1.0,
            LOW_PENETRATION_STRATEGY: 0.25,
        }
    )
    keep = [
        "behavior_variant",
        "strategy_key",
        "penetration_rate",
        "micro_route_slice_delta_CO2_pct_vs_human",
        "delta_tailpipe_proxy_pct",
        "real_road_amf_pct_proxy",
        "delta_car_trip_count",
        "delta_car_distance_pct",
        "delta_mean_car_moving_excess_time_s",
        "cross_scale_direction",
    ]
    return rows[keep].sort_values("penetration_rate")


def build_evidence_register(
    candidate_rows: pd.DataFrame,
    weighted_signature: pd.DataFrame,
    behavior_rows: pd.DataFrame,
    penetration_rows: pd.DataFrame,
    policy_offset_rows: pd.DataFrame,
    outside_boundary: pd.DataFrame,
) -> pd.DataFrame:
    main_weighted = weighted_signature[weighted_signature["strategy_key"] == MAIN_STRATEGY].iloc[0]
    b1 = behavior_rows[behavior_rows["behavior_variant"] == "B1"].iloc[0]
    b2 = behavior_rows[behavior_rows["behavior_variant"] == "B2"].iloc[0]
    b3 = behavior_rows[behavior_rows["behavior_variant"] == "B3"].iloc[0]
    p025 = penetration_rows[penetration_rows["penetration_rate"] == 0.25].iloc[0]
    p100 = penetration_rows[penetration_rows["penetration_rate"] == 1.0].iloc[0]
    stable = policy_offset_rows[policy_offset_rows["boundary_class"] == "all_seed_preserved"].iloc[0]
    unstable = policy_offset_rows[policy_offset_rows["boundary_class"].str.contains("seed_unstable")]
    outside = outside_boundary.iloc[0]

    co2_reduced = int((candidate_rows["micro_region_delta_CO2_pct_vs_human"] < 0).sum())
    discharge_preserved = int((candidate_rows["outflow_preservation_veh_h"] >= 0).sum())
    both = int(
        (
            (candidate_rows["micro_region_delta_CO2_pct_vs_human"] < 0)
            & (candidate_rows["outflow_preservation_veh_h"] >= 0)
        ).sum()
    )

    rows = [
        {
            "evidence_block": "bottleneck_type_heterogeneity",
            "finding": "The same low-carbon driving profile does not produce a uniform micro signal across bottleneck types.",
            "primary_metric": "micro-region CO2 reduced candidates",
            "value": f"{co2_reduced}/{len(candidate_rows)}",
            "manuscript_use": "Supports the claim that city deployment must be conditioned on bottleneck composition, not averaged blindly.",
        },
        {
            "evidence_block": "capacity_smoothness_tradeoff",
            "finding": "Some candidates reduce CO2 while preserving or improving discharge, but several reduce neither; discharge protection is conditional.",
            "primary_metric": "micro CO2 reduced and peak outflow non-negative",
            "value": f"{both}/{len(candidate_rows)}",
            "manuscript_use": "Turns capacity-smoothness from a slogan into a measured candidate-level interface test.",
        },
        {
            "evidence_block": "weighted_panel_micro_signal",
            "finding": "The V5 weighted panel has a negative fixed-route SUMO signal but remains physically mixed.",
            "primary_metric": "route CO2 / micro CO2 / outside-route CO2 delta",
            "value": (
                f"{main_weighted['weighted_route_slice_delta_CO2_pct']:.6f}% / "
                f"{main_weighted['weighted_micro_region_delta_CO2_pct']:.6f}% / "
                f"{main_weighted['weighted_outside_route_slice_delta_CO2_pct']:.6f}%"
            ),
            "manuscript_use": "Defines the micro input to the city-scale AMF experiment.",
        },
        {
            "evidence_block": "behavior_feedback_source",
            "finding": "Route-only feedback preserves the benefit; departure-time choice erodes it; full mode-choice feedback reverses it.",
            "primary_metric": "B1 / B2 / B3 city proxy delta",
            "value": (
                f"{b1['delta_tailpipe_proxy_pct']:.6f}% / "
                f"{b2['delta_tailpipe_proxy_pct']:.6f}% / "
                f"{b3['delta_tailpipe_proxy_pct']:.6f}%"
            ),
            "manuscript_use": "Identifies exposure rebound as the city-layer mechanism.",
        },
        {
            "evidence_block": "penetration_nonmonotonicity",
            "finding": "Lower penetration is not sufficient by itself; p=0.25 still reverses and can be worse than p=1.00.",
            "primary_metric": "p025 / p100 B3 city proxy delta",
            "value": f"{p025['delta_tailpipe_proxy_pct']:.6f}% / {p100['delta_tailpipe_proxy_pct']:.6f}%",
            "manuscript_use": "Prevents a simplistic penetration-only interpretation of the deployment boundary.",
        },
        {
            "evidence_block": "seed_sensitive_transition",
            "finding": "The policy-cost boundary contains a seed-sensitive transition band before all tested seeds preserve the benefit.",
            "primary_metric": "first all-tested-seed preserved offset",
            "value": f"{stable['offset']:.6f}",
            "manuscript_use": "Supports the three-zone theory: low leverage, critical transition, preserved region.",
        },
        {
            "evidence_block": "outside_intensity_sufficiency",
            "finding": "Observed outside-route intensity is below the break-even requirement for city preservation.",
            "primary_metric": "observed outside benefit / required benefit",
            "value": (
                f"{outside['observed_weighted_outside_benefit_pct']:.6f}% / "
                f"{outside['required_outside_benefit_pct_all_corrected_car_km']:.6f}%"
            ),
            "manuscript_use": "Shows why single-panel micro gains alone do not automatically become city-scale preserved benefit.",
        },
    ]
    return pd.DataFrame(rows)


def plot(
    candidate_rows: pd.DataFrame,
    behavior_rows: pd.DataFrame,
    policy_seed_rows: pd.DataFrame,
    policy_offset_rows: pd.DataFrame,
    outside_boundary: pd.DataFrame,
    path: Path,
) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(13.4, 8.8))
    ax_a, ax_b, ax_c, ax_d = axes.ravel()

    plot_candidate_tradeoff(ax_a, candidate_rows)
    plot_behavior_attribution(ax_b, behavior_rows)
    plot_policy_transition(ax_c, policy_seed_rows, policy_offset_rows)
    plot_outside_boundary(ax_d, outside_boundary)

    fig.suptitle("Fig. 5 physical forensics: why micro benefits do or do not survive city feedback", fontsize=12.5, y=0.992)
    fig.tight_layout(rect=(0, 0, 1, 0.965))
    fig.savefig(path, dpi=260 if path.suffix.lower() == ".png" else None, bbox_inches="tight")
    plt.close(fig)


def plot_candidate_tradeoff(ax: plt.Axes, rows: pd.DataFrame) -> None:
    ax.axhline(0.0, color="#222222", linewidth=0.8)
    ax.axvline(0.0, color="#222222", linewidth=0.8)
    ax.grid(True, color="#E2E2E2", linewidth=0.7)
    ax.set_axisbelow(True)

    for btype, group in rows.groupby("bottleneck_type"):
        sizes = 1200.0 * group["normalized_completed_panel_weight"].astype(float) + 35.0
        ax.scatter(
            group["outflow_preservation_veh_h"],
            group["micro_region_delta_CO2_pct_vs_human"],
            s=sizes,
            color=COLORS.get(btype, NEUTRAL),
            alpha=0.88,
            edgecolor="white",
            linewidth=0.8,
            label=short_bottleneck_type(btype),
        )
        for _, row in group.iterrows():
            if str(row["matsim_link_id"]) not in KEY_CANDIDATE_LABELS:
                continue
            dx, dy = label_offset(str(row["matsim_link_id"]))
            ax.text(
                row["outflow_preservation_veh_h"] + dx,
                row["micro_region_delta_CO2_pct_vs_human"] + dy,
                str(row["matsim_link_id"]),
                fontsize=6.4,
                ha="center",
                va="bottom",
            )

    ax.set_title("A. Candidate-level capacity-smoothness trade-off", fontsize=11)
    ax.set_xlabel("Peak outflow change (veh/h; right = discharge preserved)")
    ax.set_ylabel("Micro-region CO2 delta (%)")
    ax.legend(frameon=False, fontsize=6.8, loc="lower right", ncol=1)
    ax.text(
        0.02,
        0.04,
        "Lower-left: cleaner but lower discharge\nLower-right: cleaner and discharge-protected",
        transform=ax.transAxes,
        fontsize=7.4,
        color="#333333",
    )


def plot_behavior_attribution(ax: plt.Axes, rows: pd.DataFrame) -> None:
    order = ["B1", "B2", "B3"]
    rows = rows.set_index("behavior_variant").loc[order].reset_index()
    colors = [PRESERVED if v < 0 else REVERSED for v in rows["delta_tailpipe_proxy_pct"]]
    ax.axhline(0.0, color="#222222", linewidth=0.9)
    ax.grid(True, axis="y", color="#E2E2E2", linewidth=0.7)
    bars = ax.bar(rows["behavior_variant"], rows["delta_tailpipe_proxy_pct"], color=colors, width=0.58)
    ax.set_title("B. Behavior-channel propagation", fontsize=11)
    ax.set_ylabel("City emissions-proxy delta (%)")
    ax.set_xlabel("Active MATSim behavior layer")

    for bar, (_, row) in zip(bars, rows.iterrows()):
        y = bar.get_height()
        if abs(y) > 0.05:
            text_y = y * 0.58
            text_color = "white"
            va = "center"
        else:
            text_y = y - 0.028 if y < 0 else y + 0.028
            text_color = "#222222"
            va = "top" if y < 0 else "bottom"
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            text_y,
            f"car trips {int(row['delta_car_trip_count']):+d}\ncar-km {row['delta_car_distance_pct']:+.3f}%",
            ha="center",
            va=va,
            fontsize=7.4,
            color=text_color,
        )
    ax.text(
        0.02,
        0.88,
        "Route feedback preserves; full mode/exposure feedback reverses.",
        transform=ax.transAxes,
        fontsize=7.7,
        va="top",
        color="#333333",
    )
    ax.set_ylim(-0.18, 0.20)


def plot_policy_transition(ax: plt.Axes, seeds: pd.DataFrame, offsets: pd.DataFrame) -> None:
    ax.axhline(0.0, color="#222222", linewidth=0.9)
    ax.grid(True, axis="y", color="#E2E2E2", linewidth=0.7)
    unstable = offsets[offsets["boundary_class"].str.contains("seed_unstable")]
    stable = offsets[offsets["boundary_class"] == "all_seed_preserved"]
    if not unstable.empty:
        ax.axvspan(unstable["offset"].max() + 0.00045, unstable["offset"].min() - 0.00045, color="#F2D8A7", alpha=0.36)
    if not stable.empty:
        ax.axvspan(stable["offset"].max() + 0.00045, stable["offset"].min() - 0.00045, color="#C9DDBF", alpha=0.36)

    jitter = {101: -0.00011, 202: 0.0, 303: 0.00011}
    for _, row in seeds.iterrows():
        x = row["offset"] + jitter.get(int(row["seed"]), 0.0)
        y = row["city_delta_pct"]
        color = PRESERVED if row["direction"] == "benefit_preserved" else REVERSED
        ax.scatter(x, y, s=38, color=color, edgecolor="white", linewidth=0.6, zorder=4)

    ax.plot(offsets["offset"], offsets["mean_city_delta_pct"], color="#202020", marker="D", markersize=4.8, linewidth=1.1)
    for _, row in offsets.iterrows():
        ax.vlines(row["offset"], row["min_city_delta_pct"], row["max_city_delta_pct"], color="#777777", linewidth=1.0)
    ax.set_xlim(seeds["offset"].max() + 0.0011, seeds["offset"].min() - 0.0011)
    ax.set_title("C. Seed-sensitive deployment boundary", fontsize=11)
    ax.set_xlabel("Car generalized-cost support offset")
    ax.set_ylabel("City emissions-proxy delta (%)")
    ax.text(
        0.02,
        0.04,
        "Critical band: same policy strength can preserve or reverse\nunder different MATSim behavioral seeds.",
        transform=ax.transAxes,
        fontsize=7.4,
        color="#333333",
    )


def plot_outside_boundary(ax: plt.Axes, outside_boundary: pd.DataFrame) -> None:
    row = outside_boundary.iloc[0]
    labels = ["observed outside", "candidate mean", "required break-even"]
    values = [
        row["observed_weighted_outside_benefit_pct"],
        row["candidate_mean_outside_benefit_pct"],
        row["required_outside_benefit_pct_all_corrected_car_km"],
    ]
    colors = [REVERSED if values[0] < 0 else PRESERVED, REVERSED if values[1] < 0 else PRESERVED, "#202020"]
    ax.axvline(0.0, color="#222222", linewidth=0.9)
    ax.grid(True, axis="x", color="#E2E2E2", linewidth=0.7)
    ax.barh(labels, values, color=colors, height=0.54)
    ax.set_title("D. Outside-intensity sufficiency test", fontsize=11)
    ax.set_xlabel("Outside-route intensity benefit (%)")
    for y, value in enumerate(values):
        if value < 0:
            text_x = value + 0.08
            text_ha = "left"
            text_color = "white"
        else:
            text_x = value + 0.06
            text_ha = "left"
            text_color = "#222222"
        ax.text(
            text_x,
            y,
            f"{value:+.3f}%",
            va="center",
            ha=text_ha,
            fontsize=8,
            color=text_color,
            clip_on=False,
        )
    ax.text(
        0.02,
        0.94,
        "City preservation requires outside benefit above break-even;\nobserved outside-route signal is below it.",
        transform=ax.transAxes,
        fontsize=7.4,
        va="top",
        color="#333333",
    )
    ax.tick_params(axis="y", labelsize=9)
    ax.set_xlim(-3.7, 0.38)


def short_bottleneck_type(value: str) -> str:
    mapping = {
        "arterial_corridor": "arterial",
        "signal_or_intersection_candidate": "signal/intersection",
        "merge_or_ramp_candidate": "merge/ramp",
        "bridge_or_narrow_passage_candidate": "bridge/narrow",
        "commercial_or_activity_center_corridor": "activity center",
        "local_or_collector_corridor": "local/collector",
    }
    return mapping.get(value, value)


def label_offset(link_id: str) -> tuple[float, float]:
    offsets = {
        "4615457#0": (-1.8, 0.22),
        "60333313": (1.5, -0.10),
        "462969550#0": (1.6, 0.14),
        "-159081775": (0.0, 0.22),
        "-24242882": (0.0, 0.22),
        "330951949#0": (-1.7, 0.28),
        "322543975": (-1.8, 0.22),
        "226972815": (1.9, 0.22),
        "-4399488": (0.0, 0.18),
    }
    return offsets.get(link_id, (0.0, 0.2))


def write_note(
    candidate_rows: pd.DataFrame,
    weighted_signature: pd.DataFrame,
    behavior_rows: pd.DataFrame,
    penetration_rows: pd.DataFrame,
    policy_offset_rows: pd.DataFrame,
    outside_boundary: pd.DataFrame,
    register: pd.DataFrame,
) -> None:
    main_weighted = weighted_signature[weighted_signature["strategy_key"] == MAIN_STRATEGY].iloc[0]
    b1 = behavior_rows[behavior_rows["behavior_variant"] == "B1"].iloc[0]
    b2 = behavior_rows[behavior_rows["behavior_variant"] == "B2"].iloc[0]
    b3 = behavior_rows[behavior_rows["behavior_variant"] == "B3"].iloc[0]
    stable = policy_offset_rows[policy_offset_rows["boundary_class"] == "all_seed_preserved"].iloc[0]
    outside = outside_boundary.iloc[0]
    co2_reduced = int((candidate_rows["micro_region_delta_CO2_pct_vs_human"] < 0).sum())
    discharge_preserved = int((candidate_rows["outflow_preservation_veh_h"] >= 0).sum())
    both = int(
        (
            (candidate_rows["micro_region_delta_CO2_pct_vs_human"] < 0)
            & (candidate_rows["outflow_preservation_veh_h"] >= 0)
        ).sum()
    )

    note = dedent(
        f"""
        # Fig. 5 Physical-Forensics Package

        ## Purpose

        This package turns the current Open Berlin / SUMO-MATSim real-road evidence into a
        figure-ready physical-forensics panel. It is not a new simulation run. It is a
        reproducible synthesis of completed results used to support the paper's central
        mechanism claim: microscopic low-carbon benefits are filtered by bottleneck physics
        and city-scale behavior feedback before they become, or fail to become, city-scale
        emissions reductions.

        ## Inputs

        - Multi-bottleneck fixed-route SUMO gate:
          `05_experiment_runs/phase3_open_berlin_multibottleneck_weighted_panel_strategy_gate_v5`.
        - B1/B2/B3 time-windowed MATSim feedback:
          `05_experiment_runs/phase3_open_berlin_panel_cpu1_b3_20it_v5_offline_inputs`.
        - Policy-cost seed sweep:
          `05_experiment_runs/phase3_open_berlin_panel_cpu1_b3_policy_cost_proxy_seed_sweep_v1`.
        - Outside-intensity sufficiency boundary:
          `panel_stage2b_outside_intensity_boundary_summary.csv`.

        ## Main Figure Logic

        Panel A shows the candidate-level capacity-smoothness trade-off for
        `{MAIN_STRATEGY}`. Among the nine real-road bottleneck candidates, `{co2_reduced}/9`
        reduce micro-region CO2, `{discharge_preserved}/9` preserve or improve peak outflow,
        and `{both}/9` do both simultaneously. This is the current real-road evidence that
        discharge protection is not automatic; it depends on bottleneck type and local
        traffic state.

        Panel B shows the behavior-channel propagation. The same weighted SUMO panel input
        has route-slice CO2 delta `{main_weighted['weighted_route_slice_delta_CO2_pct']:.6f}%`
        and micro-region CO2 delta `{main_weighted['weighted_micro_region_delta_CO2_pct']:.6f}%`.
        Under MATSim B1, the city proxy changes by `{b1['delta_tailpipe_proxy_pct']:.6f}%`;
        under B2, by `{b2['delta_tailpipe_proxy_pct']:.6f}%`; under full B3, by
        `{b3['delta_tailpipe_proxy_pct']:.6f}%`. Thus the sign change appears when the
        full behavior layer, including mode/exposure adjustment, is active.

        Panel C shows that the deployment support boundary is a transition band, not a
        deterministic point. The first all-tested-seed preserved policy-cost offset is
        `{stable['offset']:.6f}`, while weaker offsets in the tested range are
        majority-preserved but seed-unstable.

        Panel D shows the outside-intensity sufficiency check. The observed outside-route
        benefit is `{outside['observed_weighted_outside_benefit_pct']:.6f}%`, while the
        break-even requirement is `{outside['required_outside_benefit_pct_all_corrected_car_km']:.6f}%`.
        This explains why single-panel microscopic benefits do not automatically produce
        city-scale preserved benefit.

        ## Manuscript-Safe Interpretation

        The evidence supports a conditional preservation law rather than a universal
        eco-driving claim:

        `B_micro + B_outside + G_policy > R_queue + R_route + R_exposure`

        The real-road panel already has a negative fixed-route SUMO CO2 signal, but B3 can
        reverse it through exposure rebound. The current boundary experiments show how much
        deployment support is required before the city signal becomes preserved across tested
        behavioral seeds.

        ## Outputs

        - `fig5_physical_forensics.png`
        - `fig5_physical_forensics.svg`
        - `fig5_candidate_tradeoff_input.csv`
        - `fig5_weighted_physical_signature_input.csv`
        - `fig5_b123_behavior_attribution_input.csv`
        - `fig5_penetration_sensitivity_input.csv`
        - `fig5_policy_cost_seed_input.csv`
        - `fig5_policy_cost_offset_summary_input.csv`
        - `fig5_outside_intensity_boundary_input.csv`
        - `fig5_forensic_evidence_register.csv`

        ## Remaining Hardening Step

        This package uses completed summary-level physical signals. The next hardening layer
        should add direct time-series for MFD/proxy production-accumulation, patient-zero
        link onset, and queue/spillback front propagation from SUMO edge/lane/FCD outputs.
        That will convert the current forensic summary into a full temporal-causal
        mechanism figure.
        """
    ).strip()

    NOTE_OUT.write_text(note + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
