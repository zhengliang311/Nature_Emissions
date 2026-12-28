"""Prepare Fig. 6 deployment-boundary panel inputs and draft plot."""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[2]
PHASE3 = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
COARSE_DIR = PHASE3 / "d3_feedback_neutral_calibration_sweep_v1"
REFINED_DIR = PHASE3 / "d3_feedback_neutral_calibration_refined_v1"
OUT_DIR = ROOT / "06_figures_and_tables" / "fig6_deployment_boundary_panel"

CELL_LABELS = {
    "d2_b7p0": "Low pressure\n2x demand, 7.0 m/s",
    "d3_b5p0": "Medium pressure\n3x demand, 5.0 m/s",
    "d4_b3p5": "High pressure\n4x demand, 3.5 m/s",
}
CELL_ORDER = ["d2_b7p0", "d3_b5p0", "d4_b3p5"]

STABILITY_STYLE = {
    "none": {"marker": "x", "color": "#A23E48", "label": "no seed preserved"},
    "single_seed": {"marker": "o", "color": "#D08C2C", "label": "single-seed preserved"},
    "majority_seeds": {"marker": "s", "color": "#2F7D59", "label": "majority-seed preserved"},
    "all_seeds": {"marker": "D", "color": "#1F5F99", "label": "all-seed preserved"},
}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    refined = read_csv(REFINED_DIR / "d3_calibration_seed_summary.csv")
    coarse = read_csv(COARSE_DIR / "d3_calibration_amf.csv")
    refined_boundary = read_csv(REFINED_DIR / "d3_calibration_boundary_by_cell.csv")
    coarse_boundary = read_csv(COARSE_DIR / "d3_calibration_boundary_by_cell.csv")

    demand_rows = panel_rows(refined, coarse, axis="demand")
    route_rows = panel_rows(refined, coarse, axis="route")
    comparison_rows = boundary_comparison_rows(coarse_boundary, refined_boundary)

    write_csv(OUT_DIR / "fig6_panel_demand_guard.csv", demand_rows)
    write_csv(OUT_DIR / "fig6_panel_route_guard.csv", route_rows)
    write_csv(OUT_DIR / "fig6_boundary_annotations.csv", comparison_rows)
    write_report(OUT_DIR / "FIG6_DEPLOYMENT_BOUNDARY_PANEL.md", comparison_rows)
    plot_panel(refined, coarse, OUT_DIR / "fig6_deployment_boundary_panel.png")
    plot_panel(refined, coarse, OUT_DIR / "fig6_deployment_boundary_panel.svg")
    print(f"Wrote Fig. 6 deployment-boundary panel assets to {OUT_DIR}")


def panel_rows(refined: list[dict[str, str]], coarse: list[dict[str, str]], axis: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for dataset, source in [(coarse, "coarse_single_seed"), (refined, "refined_three_seed")]:
        for row in dataset:
            route_guard = float(row["route_guard"])
            demand_guard = float(row["demand_guard"])
            if axis == "demand" and route_guard != 0.0:
                continue
            if axis == "route" and demand_guard != 0.0:
                continue
            guard_value = demand_guard if axis == "demand" else route_guard
            rows.append(
                {
                    "source": source,
                    "panel_axis": f"{axis}_guard",
                    "sweep_cell_id": row["sweep_cell_id"],
                    "pressure_label": CELL_LABELS[row["sweep_cell_id"]].replace("\n", " "),
                    "guard_value": fmt(guard_value),
                    "route_guard": row["route_guard"],
                    "demand_guard": row["demand_guard"],
                    "city_delta_tailpipe_proxy_pct": row["city_delta_tailpipe_proxy_pct"],
                    "city_delta_tailpipe_proxy_pct_std": row.get("city_delta_tailpipe_proxy_pct_std", ""),
                    "strategy_emissions_amf_pct_proxy": row.get("strategy_emissions_amf_pct_proxy", ""),
                    "preserved_seed_share": row.get("preserved_seed_share", ""),
                    "seed_stability_class": row.get("seed_stability_class", "single_seed" if source.startswith("coarse") else ""),
                    "cross_scale_direction": row["cross_scale_direction"],
                }
            )
    return sorted(rows, key=lambda r: (r["source"], r["sweep_cell_id"], float(r["guard_value"])))


def boundary_comparison_rows(
    coarse_boundary: list[dict[str, str]],
    refined_boundary: list[dict[str, str]],
) -> list[dict[str, str]]:
    coarse_lookup = {
        (row["sweep_cell_id"], row["boundary_type"]): row
        for row in coarse_boundary
        if row["boundary_type"] in {"minimum_composite_guard", "nearest_break_even_grid_point"}
    }
    refined_lookup = {
        (row["sweep_cell_id"], row["boundary_type"]): row
        for row in refined_boundary
        if row["boundary_type"]
        in {
            "minimum_composite_guard",
            "minimum_composite_guard_majority_seed",
            "minimum_composite_guard_all_seed",
            "nearest_break_even_grid_point",
        }
    }
    rows: list[dict[str, str]] = []
    for cell in CELL_ORDER:
        for label, lookup_key in [
            ("coarse_min_guard", "minimum_composite_guard"),
            ("coarse_nearest_break_even", "nearest_break_even_grid_point"),
        ]:
            row = coarse_lookup.get((cell, lookup_key))
            if row:
                rows.append(annotation_row(cell, label, row, "coarse_single_seed"))
        for label, lookup_key in [
            ("refined_mean_min_guard", "minimum_composite_guard"),
            ("refined_majority_min_guard", "minimum_composite_guard_majority_seed"),
            ("refined_all_seed_min_guard", "minimum_composite_guard_all_seed"),
            ("refined_nearest_break_even", "nearest_break_even_grid_point"),
        ]:
            row = refined_lookup.get((cell, lookup_key))
            if row:
                rows.append(annotation_row(cell, label, row, "refined_three_seed"))
    return rows


def annotation_row(cell: str, boundary_label: str, row: dict[str, str], source: str) -> dict[str, str]:
    return {
        "source": source,
        "sweep_cell_id": cell,
        "pressure_label": CELL_LABELS[cell].replace("\n", " "),
        "boundary_label": boundary_label,
        "found_avoids_reversal": row.get("found_avoids_reversal", ""),
        "route_guard": row.get("route_guard", ""),
        "demand_guard": row.get("demand_guard", ""),
        "city_delta_tailpipe_proxy_pct": row.get("city_delta_tailpipe_proxy_pct", ""),
        "city_delta_car_trip_share": row.get("city_delta_car_trip_share", ""),
        "city_delta_car_distance_pct": row.get("city_delta_car_distance_pct", ""),
        "preserved_seed_share": row.get("preserved_seed_share", ""),
        "seed_stability_class": row.get("seed_stability_class", ""),
        "figure_note": figure_note(boundary_label, row),
    }


def figure_note(boundary_label: str, row: dict[str, str]) -> str:
    if boundary_label == "refined_nearest_break_even" and row.get("seed_stability_class") == "single_seed":
        return "near break-even but seed-unstable"
    if boundary_label.endswith("all_seed_min_guard") and row.get("found_avoids_reversal") == "false":
        return "no all-seed boundary in tested grid"
    if boundary_label.endswith("majority_min_guard"):
        return "mean and majority-seed boundary"
    if boundary_label.endswith("mean_min_guard"):
        return "mean boundary"
    return ""


def plot_panel(refined: list[dict[str, str]], coarse: list[dict[str, str]], path: Path) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(13.2, 7.4), sharey=True)
    for col, cell in enumerate(CELL_ORDER):
        plot_axis(axes[0][col], refined, coarse, cell, axis="demand")
        plot_axis(axes[1][col], refined, coarse, cell, axis="route")
        axes[0][col].set_title(CELL_LABELS[cell], fontsize=11)
    axes[0][0].set_ylabel("City emissions-proxy delta (%)")
    axes[1][0].set_ylabel("City emissions-proxy delta (%)")
    for ax in axes[1]:
        ax.set_xlabel("Guard strength")
    axes[0][0].text(-0.13, 1.08, "a", transform=axes[0][0].transAxes, fontweight="bold", fontsize=13)
    axes[1][0].text(-0.13, 1.08, "b", transform=axes[1][0].transAxes, fontweight="bold", fontsize=13)
    handles, labels = legend_handles()
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 0.005), ncol=5, frameon=False, fontsize=8)
    fig.suptitle("Deployment-boundary calibration for discharge-protected eco-driving", y=0.985, fontsize=13)
    fig.tight_layout(rect=(0, 0.08, 1, 0.94))
    fig.savefig(path, dpi=220 if path.suffix.lower() == ".png" else None, bbox_inches="tight")
    plt.close(fig)


def plot_axis(ax, refined: list[dict[str, str]], coarse: list[dict[str, str]], cell: str, axis: str) -> None:
    ax.axhline(0, color="#222222", linewidth=0.9)
    ax.grid(True, axis="y", color="#D9D9D9", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_title("Demand guard" if axis == "demand" else "Route guard", loc="left", fontsize=9)
    coarse_points = select_axis_rows(coarse, cell, axis)
    if coarse_points:
        ax.plot(
            [guard_value(row, axis) for row in coarse_points],
            [pct(row) for row in coarse_points],
            linestyle="--",
            color="#8B8B8B",
            marker="o",
            markerfacecolor="white",
            markeredgecolor="#8B8B8B",
            linewidth=1.0,
            markersize=4.5,
            label="coarse grid",
        )
    refined_points = select_axis_rows(refined, cell, axis)
    if refined_points:
        ax.plot(
            [guard_value(row, axis) for row in refined_points],
            [pct(row) for row in refined_points],
            color="#2F2F2F",
            linewidth=1.1,
            alpha=0.75,
        )
        for row in refined_points:
            style = STABILITY_STYLE.get(row.get("seed_stability_class", "none"), STABILITY_STYLE["none"])
            ax.errorbar(
                guard_value(row, axis),
                pct(row),
                yerr=float(row.get("city_delta_tailpipe_proxy_pct_std", "0") or 0.0) * 100.0,
                fmt=style["marker"],
                color=style["color"],
                ecolor="#777777",
                elinewidth=0.7,
                capsize=2,
                markersize=5.0,
            )
    if cell == "d4_b3p5" and axis == "route":
        ax.annotate(
            "near zero,\nseed-unstable",
            xy=(0.45, -0.0904),
            xytext=(0.47, -3.9),
            fontsize=8,
            arrowprops={"arrowstyle": "->", "linewidth": 0.8, "color": "#555555"},
        )
    ax.set_ylim(-8.0, 7.0)
    ax.set_xlim(-0.02, 0.32 if axis == "demand" else 0.95)


def legend_handles():
    handles = [
        plt.Line2D([0], [0], color="#8B8B8B", linestyle="--", marker="o", markerfacecolor="white", label="coarse grid")
    ]
    labels = ["coarse grid"]
    for key in ["none", "single_seed", "majority_seeds", "all_seeds"]:
        style = STABILITY_STYLE[key]
        handles.append(
            plt.Line2D([0], [0], color=style["color"], marker=style["marker"], linestyle="", label=style["label"])
        )
        labels.append(style["label"])
    return handles, labels


def select_axis_rows(rows: list[dict[str, str]], cell: str, axis: str) -> list[dict[str, str]]:
    selected = []
    for row in rows:
        if row["sweep_cell_id"] != cell:
            continue
        if axis == "demand" and float(row["route_guard"]) == 0.0:
            selected.append(row)
        if axis == "route" and float(row["demand_guard"]) == 0.0:
            selected.append(row)
    return sorted(selected, key=lambda row: guard_value(row, axis))


def guard_value(row: dict[str, str], axis: str) -> float:
    return float(row["demand_guard"] if axis == "demand" else row["route_guard"])


def pct(row: dict[str, str]) -> float:
    return float(row["city_delta_tailpipe_proxy_pct"]) * 100.0


def write_report(path: Path, comparison_rows: list[dict[str, str]]) -> None:
    lines = [
        "# Fig. 6 Deployment-Boundary Panel Draft",
        "",
        "## Intended Message",
        "",
        "Discharge-protected eco-driving can preserve microscopic VSP and discharge benefits, but it is not a standalone city-scale guarantee. Fig. 6 should show the deployment boundary: how much induced-demand or route-side-effect control is needed before the city emissions proxy stops reversing.",
        "",
        "## Panel Layout",
        "",
        "- Fig. 6a: demand-guard sweep. X-axis is `demand_guard`; Y-axis is city emissions-proxy delta relative to the human baseline. Points are split by low, medium and high pressure.",
        "- Fig. 6b: route-guard sweep. X-axis is `route_guard`; Y-axis is the same city emissions-proxy delta. The high-pressure `route_guard = 0.45` point should be labelled as near-zero but seed-unstable.",
        "- Coarse grid points are shown as grey reference markers; refined three-seed points carry error bars and seed-stability markers.",
        "",
        "## Boundary Annotations",
        "",
        "| cell | label | route guard | demand guard | city delta pct | preserved seed share | note |",
        "|---|---|---:|---:|---:|---:|---|",
    ]
    for row in comparison_rows:
        if not row["boundary_label"].startswith("refined"):
            continue
        lines.append(
            "| {sweep_cell_id} | {boundary_label} | {route_guard} | {demand_guard} | "
            "{city_delta_tailpipe_proxy_pct} | {preserved_seed_share} | {figure_note} |".format(**row)
        )
    lines.extend(
        [
            "",
            "## Manuscript Caption Seed",
            "",
            "> Deployment-boundary calibration for the TraCI discharge-protected strategy. The city-scale emissions proxy is plotted against induced-demand guards and route-side-effect guards under low, medium and high pressure. Negative values indicate that the microscopic benefit is preserved after MATSim behavioral feedback; positive values indicate benefit reversal. Marker style indicates seed stability. Mean and majority-seed boundaries occur at `demand_guard = 0.15` for low and medium pressure, while high pressure reaches an all-seed boundary at `demand_guard = 0.15`. The route-only high-pressure near-break-even point is seed-unstable and is therefore treated as a boundary marker rather than a robust policy threshold.",
            "",
            "## Generated Assets",
            "",
            "- `fig6_deployment_boundary_panel.png`",
            "- `fig6_deployment_boundary_panel.svg`",
            "- `fig6_panel_demand_guard.csv`",
            "- `fig6_panel_route_guard.csv`",
            "- `fig6_boundary_annotations.csv`",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def fmt(value: float) -> str:
    return f"{value:.2f}"


if __name__ == "__main__":
    main()
