"""Prepare a V5 preservation-inequality decomposition package.

This package turns already completed V5 SUMO/MATSim outputs into a manuscript
bridge between the theory

    B_micro + B_outside + G_policy > R_queue + R_route + R_exposure

and the observed V5 real-road result. It does not run a new simulation.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

FIG5_DIR = ROOT / "06_figures_and_tables" / "fig5_physical_forensics"
LANE_FCD_DIR = ROOT / "06_figures_and_tables" / "fig5_v5_full_panel_lane_fcd_forensics"
OUT_DIR = ROOT / "06_figures_and_tables" / "fig5_preservation_inequality_decomposition"

CANDIDATE_INPUT = FIG5_DIR / "fig5_candidate_tradeoff_input.csv"
BEHAVIOR_INPUT = FIG5_DIR / "fig5_b123_behavior_attribution_input.csv"
OUTSIDE_INPUT = FIG5_DIR / "fig5_outside_intensity_boundary_input.csv"
POLICY_SEED_INPUT = FIG5_DIR / "fig5_policy_cost_seed_input.csv"
LANE_FCD_SUMMARY = LANE_FCD_DIR / "fig5_v5_lane_fcd_forensics_summary.csv"

PNG_OUT = OUT_DIR / "fig5_preservation_inequality_decomposition.png"
SVG_OUT = OUT_DIR / "fig5_preservation_inequality_decomposition.svg"
NOTE_OUT = OUT_DIR / "PRESERVATION_INEQUALITY_DECOMPOSITION_NOTE.md"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    candidates = pd.read_csv(CANDIDATE_INPUT)
    behavior = pd.read_csv(BEHAVIOR_INPUT)
    outside = pd.read_csv(OUTSIDE_INPUT).iloc[0]
    policy_seeds = pd.read_csv(POLICY_SEED_INPUT)
    lane_summary = load_metric_table(LANE_FCD_SUMMARY)

    weighted = build_weighted_micro_summary(candidates, outside)
    waterfall = build_city_waterfall(behavior)
    policy_summary = build_policy_summary(policy_seeds)
    physical_summary = build_physical_summary(candidates, lane_summary, outside)
    term_register = build_term_register(weighted, waterfall, outside, policy_summary, physical_summary)

    weighted.to_csv(OUT_DIR / "v5_weighted_micro_terms.csv", index=False)
    waterfall.to_csv(OUT_DIR / "v5_city_feedback_waterfall.csv", index=False)
    policy_summary.to_csv(OUT_DIR / "v5_policy_seed_boundary_summary.csv", index=False)
    physical_summary.to_csv(OUT_DIR / "v5_physical_rebound_terms.csv", index=False)
    term_register.to_csv(OUT_DIR / "v5_preservation_term_register.csv", index=False)

    plot(weighted, waterfall, outside, policy_summary, physical_summary, PNG_OUT)
    plot(weighted, waterfall, outside, policy_summary, physical_summary, SVG_OUT)
    write_note(weighted, waterfall, outside, policy_summary, physical_summary, term_register)

    print(f"wrote={OUT_DIR}")
    print(f"wrote={PNG_OUT}")
    print(f"wrote={SVG_OUT}")
    print(f"wrote={NOTE_OUT}")


def load_metric_table(path: Path) -> dict[str, float]:
    rows = pd.read_csv(path)
    return {str(row.metric): float(row.value) for row in rows.itertuples()}


def build_weighted_micro_summary(candidates: pd.DataFrame, outside: pd.Series) -> pd.DataFrame:
    rows = []
    for col, label, role in [
        ("weighted_route_slice_delta_CO2_pct", "fixed-route route-slice CO2", "B_micro_route"),
        ("weighted_micro_region_delta_CO2_pct", "fixed-route micro-region CO2", "B_micro_region"),
        ("weighted_outside_route_slice_delta_CO2_pct", "fixed-route outside-route CO2", "B_outside_observed"),
    ]:
        delta = float(outside[col])
        rows.append(
            {
                "term": role,
                "source": label,
                "delta_pct_vs_human": delta,
                "benefit_pct": -delta,
                "direction": "benefit" if delta < 0 else "penalty",
            }
        )

    clean_fixed_route = int((candidates["hybrid_gate_relative"] == "clean_fixed_route_candidate").sum())
    micro_reduced = int((candidates["micro_region_delta_CO2_pct_vs_human"] < 0).sum())
    route_reduced = int((candidates["route_slice_delta_CO2_pct_vs_human"] < 0).sum())
    outflow_preserved = int((candidates["outflow_preservation_veh_h"] >= 0).sum())
    rows.extend(
        [
            {
                "term": "candidate_micro_reduced_count",
                "source": "candidate count",
                "delta_pct_vs_human": micro_reduced,
                "benefit_pct": micro_reduced,
                "direction": f"{micro_reduced}/{len(candidates)}",
            },
            {
                "term": "candidate_route_reduced_count",
                "source": "candidate count",
                "delta_pct_vs_human": route_reduced,
                "benefit_pct": route_reduced,
                "direction": f"{route_reduced}/{len(candidates)}",
            },
            {
                "term": "candidate_outflow_preserved_count",
                "source": "candidate count",
                "delta_pct_vs_human": outflow_preserved,
                "benefit_pct": outflow_preserved,
                "direction": f"{outflow_preserved}/{len(candidates)}",
            },
            {
                "term": "clean_fixed_route_candidate_count",
                "source": "candidate count",
                "delta_pct_vs_human": clean_fixed_route,
                "benefit_pct": clean_fixed_route,
                "direction": f"{clean_fixed_route}/{len(candidates)}",
            },
        ]
    )
    return pd.DataFrame(rows)


def build_city_waterfall(behavior: pd.DataFrame) -> pd.DataFrame:
    by_variant = {row.behavior_variant: row for row in behavior.itertuples()}
    b1 = by_variant["B1"]
    b2 = by_variant["B2"]
    b3 = by_variant["B3"]

    fixed_route_delta = float(b3.micro_route_slice_delta_CO2_pct_vs_human)
    b1_delta = float(b1.delta_tailpipe_proxy_pct)
    b2_delta = float(b2.delta_tailpipe_proxy_pct)
    b3_delta = float(b3.delta_tailpipe_proxy_pct)

    rows = [
        {
            "term": "B_micro_fixed_route",
            "display_label": "SUMO fixed-route benefit",
            "delta_city_pct_component": fixed_route_delta,
            "running_city_delta_pct": fixed_route_delta,
            "term_side": "benefit",
            "interpretation": "Weighted V5 fixed-route route-slice CO2 benefit used as the AMF denominator.",
        },
        {
            "term": "R_route_city_absorption",
            "display_label": "B1 route-choice absorption",
            "delta_city_pct_component": b1_delta - fixed_route_delta,
            "running_city_delta_pct": b1_delta,
            "term_side": "rebound",
            "interpretation": "Change from fixed-route SUMO signal to B1 route-choice city proxy.",
        },
        {
            "term": "R_departure_increment",
            "display_label": "B2 departure-time increment",
            "delta_city_pct_component": b2_delta - b1_delta,
            "running_city_delta_pct": b2_delta,
            "term_side": "rebound",
            "interpretation": "Increment from B1 to B2 after departure-time adaptation.",
        },
        {
            "term": "R_mode_full_behavior_increment",
            "display_label": "B3 mode/full-behavior increment",
            "delta_city_pct_component": b3_delta - b2_delta,
            "running_city_delta_pct": b3_delta,
            "term_side": "rebound",
            "interpretation": "Increment from B2 to B3 after full behavior including mode choice.",
        },
    ]
    rows.append(
        {
            "term": "B3_final_city_proxy",
            "display_label": "Final B3 city proxy",
            "delta_city_pct_component": b3_delta,
            "running_city_delta_pct": b3_delta,
            "term_side": "outcome",
            "interpretation": "Observed V5 B3 city tailpipe-proxy direction.",
        }
    )
    return pd.DataFrame(rows)


def build_policy_summary(policy_seeds: pd.DataFrame) -> pd.DataFrame:
    grouped = []
    for offset, rows in policy_seeds.groupby("offset", sort=True):
        preserved = int((rows["direction"] == "benefit_preserved").sum())
        total = int(len(rows))
        grouped.append(
            {
                "offset": float(offset),
                "seed_count": total,
                "preserved_count": preserved,
                "preserved_fraction": preserved / total if total else 0.0,
                "mean_city_delta_pct": float(rows["city_delta_pct"].mean()),
                "median_city_delta_pct": float(rows["city_delta_pct"].median()),
                "min_city_delta_pct": float(rows["city_delta_pct"].min()),
                "max_city_delta_pct": float(rows["city_delta_pct"].max()),
                "boundary_class": classify_policy_boundary(preserved, total),
            }
        )
    return pd.DataFrame(grouped)


def classify_policy_boundary(preserved: int, total: int) -> str:
    if preserved == total:
        return "all_tested_seed_preserved"
    if preserved > total / 2:
        return "majority_preserved_seed_sensitive"
    if preserved > 0:
        return "minority_preserved_seed_sensitive"
    return "all_tested_seed_reversed"


def build_physical_summary(
    candidates: pd.DataFrame, lane_summary: dict[str, float], outside: pd.Series
) -> pd.DataFrame:
    rows = [
        {
            "term": "R_queue_lane_front_count",
            "value": lane_summary["candidate_count_with_lane_queue_front"],
            "unit": "candidates",
            "side": "R_queue",
            "interpretation": "V5 candidates with lane-level delta(queue proxy) >= 30 s.",
        },
        {
            "term": "R_queue_max_lane_delta",
            "value": lane_summary["max_lane_delta_queue_proxy_s"],
            "unit": "s",
            "side": "R_queue",
            "interpretation": "Maximum lane-level strategy-minus-human queue-front burden.",
        },
        {
            "term": "B_micro_high_vsp_delta",
            "value": lane_summary["weighted_cluster_high_vsp_delta_pp"],
            "unit": "percentage_points",
            "side": "B_micro",
            "interpretation": "Weighted cluster high-VSP share change; negative means smoother/lower-power operation.",
        },
        {
            "term": "R_queue_idle_delta",
            "value": lane_summary["weighted_cluster_idle_delta_pp"],
            "unit": "percentage_points",
            "side": "R_queue",
            "interpretation": "Weighted cluster low-speed/idle share change.",
        },
        {
            "term": "B_micro_speed_delta",
            "value": lane_summary["weighted_cluster_speed_delta_m_s"],
            "unit": "m_per_s",
            "side": "B_micro",
            "interpretation": "Weighted cluster FCD mean-speed change.",
        },
        {
            "term": "B_outside_required",
            "value": float(outside["required_outside_benefit_pct_all_corrected_car_km"]),
            "unit": "pct_CO2_per_km_benefit",
            "side": "B_outside",
            "interpretation": "Break-even outside-route CO2/km benefit required after B3 rebound.",
        },
        {
            "term": "B_outside_observed_weighted",
            "value": float(outside["observed_weighted_outside_benefit_pct"]),
            "unit": "pct_CO2_per_km_benefit",
            "side": "B_outside",
            "interpretation": "Observed weighted outside-route benefit; negative means penalty.",
        },
    ]
    return pd.DataFrame(rows)


def build_term_register(
    weighted: pd.DataFrame,
    waterfall: pd.DataFrame,
    outside: pd.Series,
    policy_summary: pd.DataFrame,
    physical_summary: pd.DataFrame,
) -> pd.DataFrame:
    register = []
    b3 = float(outside["stage2a_city_delta_pct"])
    route_delta = float(outside["weighted_route_slice_delta_CO2_pct"])
    micro_delta = float(outside["weighted_micro_region_delta_CO2_pct"])
    observed_outside = float(outside["observed_weighted_outside_benefit_pct"])
    required_outside = float(outside["required_outside_benefit_pct_all_corrected_car_km"])

    register.extend(
        [
            {
                "inequality_term": "B_micro",
                "measured_proxy": "weighted fixed-route SUMO route and micro CO2",
                "value": f"route benefit {-route_delta:.6f} pct; micro benefit {-micro_delta:.6f} pct",
                "status": "benefit_present_but_not_sufficient",
            },
            {
                "inequality_term": "R_route + R_exposure",
                "measured_proxy": "B1/B2/B3 MATSim city waterfall",
                "value": f"fixed-route {route_delta:.6f} pct -> B3 {b3:.6f} pct",
                "status": "dominates_and_flips_sign",
            },
            {
                "inequality_term": "R_queue",
                "measured_proxy": "lane/FCD queue-front and edgeData proxy evidence",
                "value": physical_summary_to_text(physical_summary),
                "status": "physical_rebound_risk_detected",
            },
            {
                "inequality_term": "B_outside",
                "measured_proxy": "outside-route intensity boundary",
                "value": f"observed {observed_outside:.6f} pct vs required {required_outside:.6f} pct",
                "status": "observed_outside_benefit_below_required",
            },
            {
                "inequality_term": "G_policy",
                "measured_proxy": "policy-cost seed panel",
                "value": policy_boundary_to_text(policy_summary),
                "status": "seed_sensitive_boundary_detected",
            },
        ]
    )
    return pd.DataFrame(register)


def physical_summary_to_text(physical_summary: pd.DataFrame) -> str:
    lookup = {row.term: row.value for row in physical_summary.itertuples()}
    return (
        f"{lookup['R_queue_lane_front_count']:.0f}/9 queue-front candidates; "
        f"max lane queue delta {lookup['R_queue_max_lane_delta']:.2f} s; "
        f"high-VSP {lookup['B_micro_high_vsp_delta']:.3f} pp"
    )


def policy_boundary_to_text(policy_summary: pd.DataFrame) -> str:
    all_preserved = policy_summary[
        policy_summary["boundary_class"] == "all_tested_seed_preserved"
    ].sort_values("offset")
    if all_preserved.empty:
        return "no all-tested-seed preserved offset in current panel"
    first = all_preserved.iloc[0]
    return (
        f"first all-tested-seed preserved offset {first.offset:.4f}; "
        "transition band remains seed-sensitive below this level"
    )


def plot(
    weighted: pd.DataFrame,
    waterfall: pd.DataFrame,
    outside: pd.Series,
    policy_summary: pd.DataFrame,
    physical_summary: pd.DataFrame,
    path: Path,
) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 8.5))
    ax1, ax2, ax3, ax4 = axes.ravel()

    plot_waterfall(ax1, waterfall)
    plot_outside(ax2, outside)
    plot_policy(ax3, policy_summary)
    plot_physical(ax4, physical_summary)

    fig.suptitle("V5 preservation-inequality decomposition", fontsize=15, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(path, dpi=220)
    plt.close(fig)


def plot_waterfall(ax: plt.Axes, waterfall: pd.DataFrame) -> None:
    wf = waterfall[waterfall["term"] != "B3_final_city_proxy"].copy()
    x = range(len(wf))
    colors = ["#2F8F63" if value < 0 else "#B4473F" for value in wf["delta_city_pct_component"]]
    ax.bar(x, wf["delta_city_pct_component"], color=colors)
    ax.axhline(0, color="#333333", linewidth=0.8)
    for i, row in enumerate(wf.itertuples()):
        ax.text(
            i,
            row.delta_city_pct_component + (0.03 if row.delta_city_pct_component >= 0 else -0.06),
            f"{row.delta_city_pct_component:+.3f}",
            ha="center",
            va="bottom" if row.delta_city_pct_component >= 0 else "top",
            fontsize=8,
        )
    final = waterfall[waterfall["term"] == "B3_final_city_proxy"].iloc[0]
    ax.text(
        0.98,
        0.92,
        f"B3 final = {final.running_city_delta_pct:+.3f}%",
        transform=ax.transAxes,
        ha="right",
        fontsize=10,
        fontweight="bold",
        color="#B4473F" if final.running_city_delta_pct > 0 else "#2F8F63",
    )
    ax.set_title("A. City feedback waterfall")
    ax.set_ylabel("city proxy component (pct)")
    ax.set_xticks(list(x))
    ax.set_xticklabels(
        ["SUMO\nbenefit", "B1\nattenuation", "B2\ndeparture", "B3\nmode"],
        fontsize=8,
    )


def plot_outside(ax: plt.Axes, outside: pd.Series) -> None:
    labels = ["required", "observed\nweighted", "candidate\nmean"]
    values = [
        float(outside["required_outside_benefit_pct_all_corrected_car_km"]),
        float(outside["observed_weighted_outside_benefit_pct"]),
        float(outside["candidate_mean_outside_benefit_pct"]),
    ]
    colors = ["#555555", "#B4473F" if values[1] < values[0] else "#2F8F63", "#B4473F"]
    ax.bar(range(3), values, color=colors)
    ax.axhline(0, color="#333333", linewidth=0.8)
    for i, v in enumerate(values):
        ax.text(i, v + (0.1 if v >= 0 else -0.18), f"{v:+.3f}", ha="center", fontsize=8)
    ax.set_title("B. Outside intensity boundary")
    ax.set_ylabel("CO2/km benefit (pct)")
    ax.set_xticks(range(3))
    ax.set_xticklabels(labels, fontsize=8)


def plot_policy(ax: plt.Axes, policy_summary: pd.DataFrame) -> None:
    ax2 = ax.twinx()
    x = policy_summary["offset"]
    ax.plot(x, policy_summary["mean_city_delta_pct"], marker="o", color="#3B6EA8", label="mean city delta")
    ax.axhline(0, color="#333333", linewidth=0.8)
    ax2.bar(x, policy_summary["preserved_fraction"], width=0.0012, color="#9FB8D9", alpha=0.45, label="preserved fraction")
    ax.set_title("C. Policy-cost seed boundary")
    ax.set_xlabel("car utility offset")
    ax.set_ylabel("mean city delta (pct)")
    ax2.set_ylabel("preserved seed fraction")
    ax.tick_params(axis="x", labelrotation=30)
    ax.grid(axis="y", alpha=0.2)


def plot_physical(ax: plt.Axes, physical_summary: pd.DataFrame) -> None:
    lookup = {row.term: row.value for row in physical_summary.itertuples()}
    ax.set_title("D. Physical forensics")
    ax.axis("off")
    lines = [
        ("B_micro", f"high-VSP change: {lookup['B_micro_high_vsp_delta']:+.3f} pp", "#2F8F63"),
        ("B_micro", f"mean speed change: {lookup['B_micro_speed_delta']:+.3f} m/s", "#2F8F63"),
        ("R_queue", f"lane queue-front: {lookup['R_queue_lane_front_count']:.0f}/9 candidates", "#B4473F"),
        ("R_queue", f"max lane queue delta: {lookup['R_queue_max_lane_delta']:.2f} s", "#B4473F"),
        ("R_queue", f"idle/low-speed change: {lookup['R_queue_idle_delta']:+.3f} pp", "#B4473F"),
    ]
    y = 0.86
    for side, text, color in lines:
        ax.text(0.04, y, side, transform=ax.transAxes, color=color, fontweight="bold", fontsize=10)
        ax.text(0.28, y, text, transform=ax.transAxes, color="#222222", fontsize=10)
        y -= 0.15
    ax.text(
        0.04,
        0.08,
        "Trajectory-intensity gains and queue-front risk coexist.",
        transform=ax.transAxes,
        fontsize=9,
        color="#333333",
    )


def write_note(
    weighted: pd.DataFrame,
    waterfall: pd.DataFrame,
    outside: pd.Series,
    policy_summary: pd.DataFrame,
    physical_summary: pd.DataFrame,
    term_register: pd.DataFrame,
) -> None:
    route_benefit = -float(outside["weighted_route_slice_delta_CO2_pct"])
    micro_benefit = -float(outside["weighted_micro_region_delta_CO2_pct"])
    b3_city = float(outside["stage2a_city_delta_pct"])
    required_outside = float(outside["required_outside_benefit_pct_all_corrected_car_km"])
    observed_outside = float(outside["observed_weighted_outside_benefit_pct"])
    first_all = policy_summary[policy_summary["boundary_class"] == "all_tested_seed_preserved"].sort_values("offset").iloc[0]
    lookup = {row.term: row.value for row in physical_summary.itertuples()}

    wf_rows = "\n".join(
        f"- `{row.term}`: `{row.delta_city_pct_component:+.6f}%`, running city delta `{row.running_city_delta_pct:+.6f}%`"
        for row in waterfall.itertuples()
    )
    register_rows = "\n".join(
        f"- `{row.inequality_term}`: {row.value} ({row.status})"
        for row in term_register.itertuples()
    )

    note = f"""# V5 Preservation-Inequality Decomposition

This package turns the V5 real-road panel into the paper's core
theory-to-results bridge:

```text
B_micro + B_outside + G_policy
>
R_queue + R_route + R_exposure
```

It uses already completed SUMO, MATSim, outside-intensity, policy-cost and
lane/FCD outputs. No new simulation was run.

## Main Result

The V5 fixed-route SUMO signal is beneficial:

- weighted route-slice CO2 benefit: `{route_benefit:.6f}%`;
- weighted micro-region CO2 benefit: `{micro_benefit:.6f}%`.

But the full MATSim B3 city response is reversed:

- B3 city tailpipe-proxy delta: `{b3_city:+.6f}%`.

The additive city waterfall is:

{wf_rows}

This means the micro benefit is present, but the city transforms it through
behavior and exposure into a positive city emissions proxy.

## Physical Mechanism

The V5 lane/FCD forensics show that the trajectory-intensity signal and
queue-risk signal coexist:

- lane queue-front candidates: `{lookup['R_queue_lane_front_count']:.0f}/9`;
- maximum lane-level queue proxy increase: `{lookup['R_queue_max_lane_delta']:.2f} s`;
- weighted cluster high-VSP change: `{lookup['B_micro_high_vsp_delta']:+.3f}` percentage points;
- weighted cluster idle/low-speed change: `{lookup['R_queue_idle_delta']:+.3f}` percentage points.

This is the physical reason the paper should not claim that smoother
trajectories scale linearly to city emissions. `B_micro` and `R_queue` can move
in opposite directions at the same time.

## Outside-Intensity Boundary

The outside-route condition is not satisfied in V5:

- required outside-route CO2/km benefit: `{required_outside:+.6f}%`;
- observed weighted outside-route benefit: `{observed_outside:+.6f}%`.

The observed value is negative, so the outside-region term behaves as a penalty
rather than as a deployment benefit in the current V5 panel.

## Policy-Cost Boundary

The policy-cost seed panel should be written as a stochastic stability
boundary:

- first all-tested-seed preserved offset: `{first_all.offset:.4f}`;
- preserved seed fraction at that offset: `{first_all.preserved_count:.0f}/{first_all.seed_count:.0f}`;
- mean city delta at that offset: `{first_all.mean_city_delta_pct:+.6f}%`.

This is `G_policy`: the deployment support needed to bound exposure rebound. It
is not a claim that eco-driving automatically succeeds.

## Term Register

{register_rows}

## Manuscript Use

Use this package as the bridge between the theory figure and the empirical
V5/Fig. 5/Fig. 6 results. It supports the statement:

> The V5 panel contains a real fixed-route microscopic emissions benefit, but
> city behavior turns it into a reversed B3 outcome unless outside intensity and
> deployment support are strong enough to overcome queue, route and exposure
> rebound.

## Outputs

- `v5_weighted_micro_terms.csv`
- `v5_city_feedback_waterfall.csv`
- `v5_policy_seed_boundary_summary.csv`
- `v5_physical_rebound_terms.csv`
- `v5_preservation_term_register.csv`
- `fig5_preservation_inequality_decomposition.png`
- `fig5_preservation_inequality_decomposition.svg`
"""
    NOTE_OUT.write_text(note, encoding="utf-8")


if __name__ == "__main__":
    main()
