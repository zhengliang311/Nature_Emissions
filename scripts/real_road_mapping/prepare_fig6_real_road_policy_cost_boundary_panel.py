"""Prepare the real-road Fig. 6 policy-cost deployment-boundary panel."""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "06_figures_and_tables" / "fig6_real_road_policy_cost_boundary"
INPUT_CSV = OUT_DIR / "policy_cost_seed_sweep_panel_input.csv"
SUMMARY_CSV = OUT_DIR / "policy_cost_seed_sweep_offset_summary.csv"
PNG_OUT = OUT_DIR / "fig6_real_road_policy_cost_boundary.png"
SVG_OUT = OUT_DIR / "fig6_real_road_policy_cost_boundary.svg"

PRESERVED_COLOR = "#24734F"
REVERSED_COLOR = "#B4473F"
MEAN_COLOR = "#202020"
RANGE_COLOR = "#8A8A8A"
UNSTABLE_FILL = "#F2D8A7"
STABLE_FILL = "#C9DDBF"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = read_rows(INPUT_CSV)
    summary = summarize_by_offset(rows)
    write_csv(SUMMARY_CSV, summary)
    plot(rows, summary, PNG_OUT)
    plot(rows, summary, SVG_OUT)
    print(f"wrote={PNG_OUT}")
    print(f"wrote={SVG_OUT}")
    print(f"wrote={SUMMARY_CSV}")


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def summarize_by_offset(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    groups: dict[float, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        groups[float(row["offset"])].append(row)

    out: list[dict[str, str]] = []
    for offset in sorted(groups, reverse=True):
        members = groups[offset]
        city = [float(row["city_delta_pct"]) for row in members]
        preserved = [row["direction"] == "benefit_preserved" for row in members]
        preserved_count = sum(preserved)
        n = len(members)
        if preserved_count == n:
            stability = "all-tested-seed preserved"
        elif preserved_count > n / 2:
            stability = "majority-preserved seed-unstable"
        elif preserved_count > 0:
            stability = "minority-preserved seed-unstable"
        else:
            stability = "all-tested-seed reversed"
        out.append(
            {
                "offset": f"{offset:.6f}",
                "n_seeds": str(n),
                "mean_city_delta_pct": f"{mean(city):.6f}",
                "median_city_delta_pct": f"{median(city):.6f}",
                "min_city_delta_pct": f"{min(city):.6f}",
                "max_city_delta_pct": f"{max(city):.6f}",
                "preserved_seed_count": str(preserved_count),
                "preserved_seed_share": f"{preserved_count / n:.6f}",
                "stability_class": stability,
            }
        )
    return out


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def plot(rows: list[dict[str, str]], summary: list[dict[str, str]], path: Path) -> None:
    offsets = sorted({float(row["offset"]) for row in rows})
    fig, ax = plt.subplots(figsize=(7.4, 4.6))

    shade_seed_regions(ax, summary)
    ax.axhline(0.0, color="#222222", linewidth=1.0)
    ax.grid(True, axis="y", color="#D8D8D8", linewidth=0.7)
    ax.set_axisbelow(True)

    seed_jitter = {"101": -0.00012, "202": 0.0, "303": 0.00012}
    for row in rows:
        offset = float(row["offset"])
        x = offset + seed_jitter.get(row["seed"], 0.0)
        y = float(row["city_delta_pct"])
        preserved = row["direction"] == "benefit_preserved"
        ax.scatter(
            x,
            y,
            s=54,
            marker="o",
            color=PRESERVED_COLOR if preserved else REVERSED_COLOR,
            edgecolor="white",
            linewidth=0.7,
            zorder=4,
        )
        ax.text(x, y + (0.014 if y >= 0 else -0.018), row["seed"], fontsize=7, ha="center", va="center")

    mean_x: list[float] = []
    mean_y: list[float] = []
    for row in summary:
        x = float(row["offset"])
        y = float(row["mean_city_delta_pct"])
        y_min = float(row["min_city_delta_pct"])
        y_max = float(row["max_city_delta_pct"])
        mean_x.append(x)
        mean_y.append(y)
        ax.vlines(x, y_min, y_max, color=RANGE_COLOR, linewidth=1.2, zorder=2)
        ax.scatter(x, y, s=72, marker="D", color=MEAN_COLOR, edgecolor="white", linewidth=0.8, zorder=5)

    ax.plot(mean_x, mean_y, color=MEAN_COLOR, linewidth=1.3, zorder=3)

    annotate_boundaries(ax, summary)
    ax.set_title("Real-road deployment boundary under MATSim behavioral seeds", fontsize=12, pad=10)
    ax.set_xlabel("Car generalized-cost support offset (utility units; more negative = stronger support)")
    ax.set_ylabel("City emissions-proxy delta (%)")
    ax.set_xticks(offsets)
    ax.set_xticklabels([f"{x:.5f}" for x in offsets], rotation=0)
    ax.set_xlim(max(offsets) + 0.0012, min(offsets) - 0.0012)
    ax.set_ylim(-0.235, 0.18)

    preserved_handle = plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=PRESERVED_COLOR, markeredgecolor="white", markersize=7, label="seed preserved")
    reversed_handle = plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=REVERSED_COLOR, markeredgecolor="white", markersize=7, label="seed reversed")
    mean_handle = plt.Line2D([0], [0], marker="D", color=MEAN_COLOR, markerfacecolor=MEAN_COLOR, markersize=6, label="offset mean")
    ax.legend(handles=[preserved_handle, reversed_handle, mean_handle], frameon=False, loc="lower left", fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=240 if path.suffix.lower() == ".png" else None, bbox_inches="tight")
    plt.close(fig)


def shade_seed_regions(ax, summary: list[dict[str, str]]) -> None:
    unstable_offsets = [float(row["offset"]) for row in summary if "seed-unstable" in row["stability_class"]]
    all_preserved_offsets = [float(row["offset"]) for row in summary if row["stability_class"] == "all-tested-seed preserved"]
    if unstable_offsets:
        ax.axvspan(max(unstable_offsets) + 0.00045, min(unstable_offsets) - 0.00045, color=UNSTABLE_FILL, alpha=0.32, zorder=0)
    if all_preserved_offsets:
        ax.axvspan(max(all_preserved_offsets) + 0.00045, min(all_preserved_offsets) - 0.00045, color=STABLE_FILL, alpha=0.35, zorder=0)


def annotate_boundaries(ax, summary: list[dict[str, str]]) -> None:
    majority = [row for row in summary if row["stability_class"] == "majority-preserved seed-unstable"]
    all_seed = [row for row in summary if row["stability_class"] == "all-tested-seed preserved"]
    if majority:
        rightmost_majority = max(majority, key=lambda row: float(row["offset"]))
        ax.annotate(
            "majority-preserved\nseed-unstable band",
            xy=(float(rightmost_majority["offset"]), float(rightmost_majority["mean_city_delta_pct"])),
            xytext=(-0.0522, 0.13),
            arrowprops={"arrowstyle": "->", "linewidth": 0.8, "color": "#555555"},
            fontsize=8,
            ha="left",
        )
    if all_seed:
        first_all_seed = max(all_seed, key=lambda row: float(row["offset"]))
        ax.annotate(
            "first all-tested-seed\npreserved offset",
            xy=(float(first_all_seed["offset"]), float(first_all_seed["mean_city_delta_pct"])),
            xytext=(-0.0589, -0.19),
            arrowprops={"arrowstyle": "->", "linewidth": 0.8, "color": "#555555"},
            fontsize=8,
            ha="right",
        )


if __name__ == "__main__":
    main()
