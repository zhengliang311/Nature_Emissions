"""Prepare Open Berlin high-coverage bottleneck panel design.

This script upgrades the first link-level Open Berlin bottleneck census into
grouped corridor/junction/area bottleneck units. It does not run SUMO or
MATSim. Its job is to define the next external-validity work queue:

1. group nearby high-ranking link candidates,
2. compute an exposure-oriented screening weight,
3. estimate how much of the ranked bottleneck exposure the current V5 panel
   already covers,
4. identify the additional groups needed for 60/70/80% high-coverage panels,
5. classify each group by SUMO readiness.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
CENSUS_DIR = ROOT / "04_simulation_assets" / "mapping" / "open_berlin_citywide_bottleneck_census"
OUT_DIR = CENSUS_DIR / "high_coverage_panel_v1"

CANDIDATES_CSV = CENSUS_DIR / "open_berlin_citywide_bottleneck_candidates.csv"
V5_TERMS_CSV = ROOT / "06_figures_and_tables" / "fig5_physical_forensics" / "fig5_candidate_tradeoff_input.csv"

GROUPS_OUT = OUT_DIR / "open_berlin_high_coverage_bottleneck_groups.csv"
PANEL_OUT = OUT_DIR / "open_berlin_high_coverage_panel_targets.csv"
CUTOUT_QUEUE_OUT = OUT_DIR / "open_berlin_high_coverage_sumo_cutout_queue.csv"
SUMMARY_OUT = OUT_DIR / "open_berlin_high_coverage_panel_summary.csv"
REPORT_OUT = OUT_DIR / "OPEN_BERLIN_HIGH_COVERAGE_PANEL_DESIGN.md"
PNG_OUT = OUT_DIR / "open_berlin_high_coverage_panel_design.png"
SVG_OUT = OUT_DIR / "open_berlin_high_coverage_panel_design.svg"

GROUP_DISTANCE_M = 300.0
TARGET_COVERAGES = [0.60, 0.70, 0.80]

# V5 main panel plus the reserve adverse bridge/narrow-passage case that was
# already run as supplementary evidence.
EXTRA_COMPLETED_LINKS = {"-1079247911"}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    candidates = pd.read_csv(CANDIDATES_CSV)
    candidates = normalize_candidate_types(candidates)
    completed_links = load_completed_links()

    grouped = build_groups(candidates)
    groups = summarize_groups(grouped, completed_links)
    groups = add_group_weights(groups)
    groups = add_panel_flags(groups)

    panel_targets = build_panel_targets(groups)
    cutout_queue = build_cutout_queue(groups)
    summary = build_summary(groups, panel_targets, cutout_queue)

    groups.to_csv(GROUPS_OUT, index=False)
    panel_targets.to_csv(PANEL_OUT, index=False)
    cutout_queue.to_csv(CUTOUT_QUEUE_OUT, index=False)
    summary.to_csv(SUMMARY_OUT, index=False)

    plot(groups, panel_targets, PNG_OUT)
    plot(groups, panel_targets, SVG_OUT)
    write_report(groups, panel_targets, cutout_queue, summary)

    print(f"groups={len(groups)}")
    print(f"current_v5_coverage={summary.loc[0, 'current_v5_or_completed_group_coverage_pct']:.3f}%")
    print(f"next_missing_groups_for_80pct={summary.loc[0, 'missing_groups_to_80pct']}")
    print(f"wrote={OUT_DIR}")


def normalize_candidate_types(candidates: pd.DataFrame) -> pd.DataFrame:
    candidates = candidates.copy()
    numeric_cols = [
        "screening_score",
        "full_scale_peak_hour_count_equiv",
        "full_scale_total_delay_s_equiv",
        "activity_exposure_count",
        "peak_hour_vc_proxy",
        "midpoint_x",
        "midpoint_y",
    ]
    for col in numeric_cols:
        candidates[col] = pd.to_numeric(candidates[col], errors="coerce").fillna(0.0)
    candidates["inside_existing_berlin_mitte_sumo_cutout"] = (
        candidates["inside_existing_berlin_mitte_sumo_cutout"].astype(str).str.lower() == "true"
    )
    candidates["name"] = candidates["name"].fillna("").astype(str)
    candidates["matsim_link_id"] = candidates["matsim_link_id"].astype(str)
    candidates["candidate_id"] = candidates["candidate_id"].astype(str)
    return candidates


def load_completed_links() -> set[str]:
    completed = set(EXTRA_COMPLETED_LINKS)
    if V5_TERMS_CSV.exists():
        rows = pd.read_csv(V5_TERMS_CSV)
        completed.update(rows["matsim_link_id"].astype(str).tolist())
    return completed


def build_groups(candidates: pd.DataFrame) -> list[pd.DataFrame]:
    rows = candidates.reset_index(drop=True)
    parent = list(range(len(rows)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i: int, j: int) -> None:
        ri = find(i)
        rj = find(j)
        if ri != rj:
            parent[rj] = ri

    for i in range(len(rows)):
        left = rows.iloc[i]
        for j in range(i + 1, len(rows)):
            right = rows.iloc[j]
            if should_connect(left, right):
                union(i, j)

    buckets: dict[int, list[int]] = {}
    for i in range(len(rows)):
        buckets.setdefault(find(i), []).append(i)

    groups = []
    for indices in buckets.values():
        group = rows.iloc[indices].copy()
        group = group.sort_values("screening_score", ascending=False)
        groups.append(group)
    groups.sort(
        key=lambda g: (
            float(g["full_scale_total_delay_s_equiv"].sum()),
            float(g["screening_score"].max()),
        ),
        reverse=True,
    )
    return groups


def should_connect(left: pd.Series, right: pd.Series) -> bool:
    dx = float(left["midpoint_x"]) - float(right["midpoint_x"])
    dy = float(left["midpoint_y"]) - float(right["midpoint_y"])
    distance = (dx * dx + dy * dy) ** 0.5
    if distance > GROUP_DISTANCE_M:
        return False
    if distance <= 80.0:
        return True
    if clean_name(left["name"]) and clean_name(left["name"]) == clean_name(right["name"]):
        return True
    if left["bottleneck_type"] == right["bottleneck_type"] and distance <= 150.0:
        return True
    return False


def clean_name(value: str) -> str:
    return str(value).strip().lower()


def summarize_groups(grouped: list[pd.DataFrame], completed_links: set[str]) -> pd.DataFrame:
    rows = []
    for idx, group in enumerate(grouped, start=1):
        top = group.iloc[0]
        type_counts = Counter(group["bottleneck_type"].astype(str))
        dominant_type, dominant_count = type_counts.most_common(1)[0]
        completed_members = sorted(set(group["matsim_link_id"].astype(str)) & completed_links)
        inside_count = int(group["inside_existing_berlin_mitte_sumo_cutout"].sum())
        member_count = int(len(group))
        readiness = classify_readiness(member_count, inside_count, completed_members)
        rows.append(
            {
                "group_id": f"hc_grp_{idx:04d}",
                "representative_candidate_id": top["candidate_id"],
                "representative_matsim_link_id": top["matsim_link_id"],
                "representative_name": top["name"],
                "dominant_bottleneck_type": dominant_type,
                "type_mix": ";".join(f"{key}:{value}" for key, value in sorted(type_counts.items())),
                "member_count": member_count,
                "max_screening_score": float(group["screening_score"].max()),
                "sum_full_scale_peak_hour_count_equiv": float(group["full_scale_peak_hour_count_equiv"].sum()),
                "sum_full_scale_total_delay_s_equiv": float(group["full_scale_total_delay_s_equiv"].sum()),
                "sum_activity_exposure_count": float(group["activity_exposure_count"].sum()),
                "max_peak_hour_vc_proxy": float(group["peak_hour_vc_proxy"].max()),
                "mean_peak_hour_vc_proxy": float(group["peak_hour_vc_proxy"].mean()),
                "inside_existing_mitte_count": inside_count,
                "inside_existing_mitte_share": inside_count / member_count if member_count else 0.0,
                "completed_v5_or_supplement_count": len(completed_members),
                "completed_v5_or_supplement_links": ";".join(completed_members),
                "sumo_readiness_class": readiness,
                "centroid_x": float(group["midpoint_x"].mean()),
                "centroid_y": float(group["midpoint_y"].mean()),
                "bbox_min_x": float(group["midpoint_x"].min()),
                "bbox_min_y": float(group["midpoint_y"].min()),
                "bbox_max_x": float(group["midpoint_x"].max()),
                "bbox_max_y": float(group["midpoint_y"].max()),
                "member_candidate_ids": ";".join(group["candidate_id"].astype(str)),
                "member_matsim_link_ids": ";".join(group["matsim_link_id"].astype(str)),
            }
        )
    return pd.DataFrame(rows)


def classify_readiness(member_count: int, inside_count: int, completed_members: list[str]) -> str:
    if completed_members:
        return "already_completed_v5_or_supplement"
    if inside_count == member_count and member_count > 0:
        return "existing_berlin_mitte_cutout_ready"
    if inside_count > 0:
        return "mixed_existing_and_new_cutout_needed"
    return "requires_new_sumo_cutout"


def add_group_weights(groups: pd.DataFrame) -> pd.DataFrame:
    groups = groups.copy()
    groups["peak_flow_share"] = share(groups["sum_full_scale_peak_hour_count_equiv"])
    groups["delay_share"] = share(groups["sum_full_scale_total_delay_s_equiv"])
    groups["activity_share"] = share(groups["sum_activity_exposure_count"])
    groups["vc_pressure_raw"] = (
        groups["sum_full_scale_peak_hour_count_equiv"] * groups["max_peak_hour_vc_proxy"].clip(lower=0.0)
    )
    groups["vc_pressure_share"] = share(groups["vc_pressure_raw"])
    groups["normalized_exposure_weight"] = (
        0.30 * groups["peak_flow_share"]
        + 0.40 * groups["delay_share"]
        + 0.20 * groups["activity_share"]
        + 0.10 * groups["vc_pressure_share"]
    )
    groups = groups.sort_values("normalized_exposure_weight", ascending=False).reset_index(drop=True)
    groups.insert(0, "coverage_rank", groups.index + 1)
    groups["cumulative_coverage"] = groups["normalized_exposure_weight"].cumsum()
    groups["cumulative_coverage_pct"] = 100.0 * groups["cumulative_coverage"]
    return groups


def share(series: pd.Series) -> pd.Series:
    values = pd.to_numeric(series, errors="coerce").fillna(0.0)
    total = float(values.sum())
    if total <= 0.0:
        return pd.Series(0.0, index=series.index)
    return values / total


def add_panel_flags(groups: pd.DataFrame) -> pd.DataFrame:
    groups = groups.copy()
    for target in TARGET_COVERAGES:
        col = f"selected_for_{int(target * 100)}pct_panel"
        groups[col] = groups["cumulative_coverage"] <= target
        first_over = groups.index[groups["cumulative_coverage"] >= target]
        if len(first_over):
            groups.loc[first_over[0], col] = True
    groups["already_covered_by_v5_or_supplement"] = groups["completed_v5_or_supplement_count"] > 0
    return groups


def build_panel_targets(groups: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for target in TARGET_COVERAGES:
        selected = groups[groups[f"selected_for_{int(target * 100)}pct_panel"]].copy()
        for row in selected.itertuples():
            rows.append(
                {
                    "coverage_target": f"{int(target * 100)}pct",
                    "coverage_rank": row.coverage_rank,
                    "group_id": row.group_id,
                    "representative_matsim_link_id": row.representative_matsim_link_id,
                    "representative_name": row.representative_name,
                    "dominant_bottleneck_type": row.dominant_bottleneck_type,
                    "normalized_exposure_weight": row.normalized_exposure_weight,
                    "cumulative_coverage_pct": row.cumulative_coverage_pct,
                    "sumo_readiness_class": row.sumo_readiness_class,
                    "already_covered_by_v5_or_supplement": row.already_covered_by_v5_or_supplement,
                    "completed_v5_or_supplement_links": row.completed_v5_or_supplement_links,
                    "next_action": next_action(row.sumo_readiness_class),
                }
            )
    return pd.DataFrame(rows)


def build_cutout_queue(groups: pd.DataFrame) -> pd.DataFrame:
    target80 = groups[groups["selected_for_80pct_panel"]].copy()
    queue = target80[
        ~target80["sumo_readiness_class"].isin(
            ["already_completed_v5_or_supplement", "existing_berlin_mitte_cutout_ready"]
        )
    ].copy()
    queue["cutout_priority_rank"] = range(1, len(queue) + 1)
    queue["cutout_reason"] = queue["sumo_readiness_class"].map(next_action)
    keep = [
        "cutout_priority_rank",
        "coverage_rank",
        "group_id",
        "representative_matsim_link_id",
        "representative_name",
        "dominant_bottleneck_type",
        "normalized_exposure_weight",
        "cumulative_coverage_pct",
        "sum_full_scale_peak_hour_count_equiv",
        "sum_full_scale_total_delay_s_equiv",
        "sumo_readiness_class",
        "cutout_reason",
        "member_matsim_link_ids",
    ]
    return queue[keep]


def next_action(readiness: str) -> str:
    if readiness == "already_completed_v5_or_supplement":
        return "reuse completed SUMO evidence; rerun only if final panel definition changes"
    if readiness == "existing_berlin_mitte_cutout_ready":
        return "trace SUMO route gates in existing Berlin-Mitte cutout"
    if readiness == "mixed_existing_and_new_cutout_needed":
        return "split group into existing-cutout and new-cutout subregions or expand SUMO coverage"
    return "generate new OSM/SUMO cutout and run SUMO smoke gate"


def build_summary(groups: pd.DataFrame, panel_targets: pd.DataFrame, cutout_queue: pd.DataFrame) -> pd.DataFrame:
    completed = groups[groups["already_covered_by_v5_or_supplement"]]
    summary = {
        "candidate_links_used": int(groups["member_count"].sum()),
        "group_count": int(len(groups)),
        "current_v5_or_completed_group_count": int(len(completed)),
        "current_v5_or_completed_group_coverage_pct": float(100.0 * completed["normalized_exposure_weight"].sum()),
        "top_60pct_group_count": count_target(panel_targets, "60pct"),
        "top_70pct_group_count": count_target(panel_targets, "70pct"),
        "top_80pct_group_count": count_target(panel_targets, "80pct"),
        "missing_groups_to_80pct": int(len(cutout_queue)),
        "existing_mitte_ready_groups_to_80pct": int(
            (
                panel_targets[
                    (panel_targets["coverage_target"] == "80pct")
                    & (panel_targets["sumo_readiness_class"] == "existing_berlin_mitte_cutout_ready")
                ]
            ).shape[0]
        ),
        "new_or_mixed_cutout_groups_to_80pct": int(len(cutout_queue)),
    }
    return pd.DataFrame([summary])


def count_target(panel_targets: pd.DataFrame, target: str) -> int:
    return int((panel_targets["coverage_target"] == target).sum())


def plot(groups: pd.DataFrame, panel_targets: pd.DataFrame, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2))
    ax1, ax2 = axes

    top = groups.head(40)
    colors = top["sumo_readiness_class"].map(
        {
            "already_completed_v5_or_supplement": "#2F8F63",
            "existing_berlin_mitte_cutout_ready": "#3B6EA8",
            "mixed_existing_and_new_cutout_needed": "#C07A2D",
            "requires_new_sumo_cutout": "#B4473F",
        }
    )
    ax1.bar(top["coverage_rank"], 100.0 * top["normalized_exposure_weight"], color=colors)
    ax1.set_title("A. Top grouped bottleneck exposure weights")
    ax1.set_xlabel("group rank")
    ax1.set_ylabel("normalized exposure weight (%)")
    ax1.grid(axis="y", alpha=0.25)

    ax2.plot(groups["coverage_rank"], groups["cumulative_coverage_pct"], color="#333333", linewidth=2)
    for target in TARGET_COVERAGES:
        target_pct = 100.0 * target
        subset = groups[groups["cumulative_coverage"] >= target]
        if not subset.empty:
            row = subset.iloc[0]
            ax2.axhline(target_pct, color="#888888", linestyle="--", linewidth=0.8)
            ax2.scatter([row["coverage_rank"]], [row["cumulative_coverage_pct"]], s=45)
            ax2.text(
                row["coverage_rank"],
                row["cumulative_coverage_pct"] + 2,
                f"{int(target_pct)}%: {int(row['coverage_rank'])} groups",
                fontsize=8,
            )
    completed_cov = 100.0 * groups[groups["already_covered_by_v5_or_supplement"]]["normalized_exposure_weight"].sum()
    ax2.axhline(completed_cov, color="#2F8F63", linestyle=":", linewidth=1.2)
    ax2.text(1, completed_cov + 1.5, f"completed coverage {completed_cov:.1f}%", color="#2F8F63", fontsize=8)
    ax2.set_title("B. Cumulative coverage")
    ax2.set_xlabel("group rank")
    ax2.set_ylabel("coverage (%)")
    ax2.set_ylim(0, 105)
    ax2.grid(alpha=0.25)

    handles = [
        plt.Line2D([0], [0], marker="s", color="w", markerfacecolor="#2F8F63", markersize=9, label="completed"),
        plt.Line2D([0], [0], marker="s", color="w", markerfacecolor="#3B6EA8", markersize=9, label="existing cutout"),
        plt.Line2D([0], [0], marker="s", color="w", markerfacecolor="#C07A2D", markersize=9, label="mixed"),
        plt.Line2D([0], [0], marker="s", color="w", markerfacecolor="#B4473F", markersize=9, label="new cutout"),
    ]
    ax1.legend(handles=handles, loc="upper right", fontsize=8)
    fig.suptitle("Open Berlin high-coverage bottleneck panel design", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(path, dpi=220)
    plt.close(fig)


def write_report(groups: pd.DataFrame, panel_targets: pd.DataFrame, cutout_queue: pd.DataFrame, summary: pd.DataFrame) -> None:
    s = summary.iloc[0]
    top10 = groups.head(10)
    top10_rows = "\n".join(
        "| {rank} | `{link}` | {typ} | {weight:.3f}% | {coverage:.2f}% | {readiness} |".format(
            rank=int(row.coverage_rank),
            link=row.representative_matsim_link_id,
            typ=row.dominant_bottleneck_type,
            weight=100.0 * float(row.normalized_exposure_weight),
            coverage=float(row.cumulative_coverage_pct),
            readiness=row.sumo_readiness_class,
        )
        for row in top10.itertuples()
    )
    cutout_rows = "\n".join(
        "| {rank} | `{link}` | {typ} | {weight:.3f}% | {reason} |".format(
            rank=int(row.cutout_priority_rank),
            link=row.representative_matsim_link_id,
            typ=row.dominant_bottleneck_type,
            weight=100.0 * float(row.normalized_exposure_weight),
            reason=row.cutout_reason,
        )
        for row in cutout_queue.head(15).itertuples()
    )
    if not cutout_rows:
        cutout_rows = "| n/a | n/a | n/a | n/a | no missing cutout groups in 80% tier |"

    REPORT_OUT.write_text(
        f"""# Open Berlin High-Coverage Bottleneck Panel Design

Status: generated from the existing Open Berlin link-level bottleneck census.

This is a panel-design artifact, not a new simulation result. It upgrades the
link-level census into grouped corridor/junction/area bottleneck units and
identifies the next SUMO cutout queue for higher citywide coverage.

## Method

Input:

- `open_berlin_citywide_bottleneck_candidates.csv`
- completed V5 / supplementary SUMO anchors from Fig. 5 physical-forensics

Grouping rule:

- nearby candidates are grouped when midpoints are within `{GROUP_DISTANCE_M:.0f} m`
  and either very close, on the same named road, or the same bottleneck type.

Exposure-coverage weight:

```text
composite_exposure_weight =
  0.30 * peak-flow share
+ 0.40 * delay share
+ 0.20 * activity-exposure share
+ 0.10 * v/c-pressure share

v/c-pressure share =
  group peak flow * group max v/c
  divided by the same quantity summed over all groups
```

This is not a final emissions inventory weight. It is a high-coverage panel
selection weight for deciding which bottleneck groups need SUMO micro-regions
next.

## Summary

- candidate links used: `{int(s.candidate_links_used)}`
- grouped bottleneck units: `{int(s.group_count)}`
- current V5/supplement completed groups: `{int(s.current_v5_or_completed_group_count)}`
- current completed coverage: `{float(s.current_v5_or_completed_group_coverage_pct):.3f}%`
- groups needed for 60% panel: `{int(s.top_60pct_group_count)}`
- groups needed for 70% panel: `{int(s.top_70pct_group_count)}`
- groups needed for 80% panel: `{int(s.top_80pct_group_count)}`
- new or mixed SUMO cutout groups inside 80% panel: `{int(s.new_or_mixed_cutout_groups_to_80pct)}`

## Top 10 Grouped Bottleneck Units

| rank | representative link | dominant type | weight | cumulative coverage | SUMO readiness |
|---:|---|---|---:|---:|---|
{top10_rows}

## Cutout Queue for 80% Panel

| priority | representative link | type | weight | reason |
|---:|---|---|---:|---|
{cutout_rows}

## Interpretation

The current V5 panel is a strong representative-panel stage, but it does not
cover enough of the ranked citywide bottleneck exposure to be treated as an
all-city bottleneck deployment. The next external-validity step should select
the high-weight missing grouped units from this queue, generate OSM/SUMO
cutouts where needed, and rerun the SUMO micro gate only for those missing
groups.

This directly addresses the all-bottleneck question: the manuscript should use
Open Berlin as the citywide census parent population, then expand SUMO
micro-regions by ranked exposure coverage instead of claiming that the current
V5 panel represents all city bottlenecks.

## Outputs

- `open_berlin_high_coverage_bottleneck_groups.csv`
- `open_berlin_high_coverage_panel_targets.csv`
- `open_berlin_high_coverage_sumo_cutout_queue.csv`
- `open_berlin_high_coverage_panel_summary.csv`
- `open_berlin_high_coverage_panel_design.png`
- `open_berlin_high_coverage_panel_design.svg`
""",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
