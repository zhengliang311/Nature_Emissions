from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

try:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


ROOT = Path(__file__).resolve().parents[2]
CENSUS_DIR = ROOT / "04_simulation_assets" / "mapping" / "open_berlin_citywide_bottleneck_census"
HIGH_COVERAGE_DIR = CENSUS_DIR / "high_coverage_panel_v1"
DEFAULT_QUEUE = HIGH_COVERAGE_DIR / "open_berlin_high_coverage_sumo_cutout_queue.csv"
DEFAULT_GROUPS = HIGH_COVERAGE_DIR / "open_berlin_high_coverage_bottleneck_groups.csv"
DEFAULT_CANDIDATES = CENSUS_DIR / "open_berlin_citywide_bottleneck_candidates.csv"
DEFAULT_OUTPUT = CENSUS_DIR / "tier3a_missing_cutout_batch_v1"


TYPE_RADIUS_M = {
    "arterial_corridor": 1800.0,
    "commercial_or_activity_center_corridor": 2000.0,
    "signal_or_intersection_candidate": 1200.0,
    "bridge_or_narrow_passage_candidate": 1200.0,
    "merge_or_ramp_candidate": 2200.0,
    "local_or_collector_corridor": 1500.0,
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Select a practical Tier-3a missing-cutout batch from the Open Berlin high-coverage bottleneck queue."
    )
    parser.add_argument("--queue", type=Path, default=DEFAULT_QUEUE)
    parser.add_argument("--groups", type=Path, default=DEFAULT_GROUPS)
    parser.add_argument("--candidates", type=Path, default=DEFAULT_CANDIDATES)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--batch-size", type=int, default=5)
    parser.add_argument("--reserve-size", type=int, default=15)
    parser.add_argument("--min-centroid-distance-m", type=float, default=1200.0)
    args = parser.parse_args()

    queue = read_csv(resolve(args.queue))
    groups = {row["group_id"]: row for row in read_csv(resolve(args.groups))}
    candidates = {row["matsim_link_id"]: row for row in read_csv(resolve(args.candidates))}
    output_dir = resolve(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    enriched = [enrich_queue_row(row, groups, candidates) for row in queue]
    selected = select_batch(enriched, args.batch_size, args.min_centroid_distance_m)
    reserve = [row for row in enriched if row["group_id"] not in {item["group_id"] for item in selected}][
        : args.reserve_size
    ]

    batch_rows = [build_batch_row(index, row) for index, row in enumerate(selected, start=1)]
    cutout_rows = [build_cutout_queue_row(index, row) for index, row in enumerate(selected, start=1)]
    reserve_rows = [build_batch_row(index, row) for index, row in enumerate(reserve, start=1)]

    batch_csv = output_dir / "open_berlin_tier3a_missing_cutout_batch_v1.csv"
    cutout_csv = output_dir / "open_berlin_tier3a_sumo_cutout_generation_queue_v1.csv"
    reserve_csv = output_dir / "open_berlin_tier3a_reserve_candidates_v1.csv"
    report_path = output_dir / "OPEN_BERLIN_TIER3A_MISSING_CUTOUT_BATCH_V1.md"

    write_csv(batch_csv, batch_rows)
    write_csv(cutout_csv, cutout_rows)
    write_csv(reserve_csv, reserve_rows)
    write_report(report_path, batch_rows, reserve_rows, batch_csv, cutout_csv, reserve_csv, args.min_centroid_distance_m)
    if HAS_MATPLOTLIB:
        plot_batch(
            output_dir / "open_berlin_tier3a_missing_cutout_batch_v1.png",
            output_dir / "open_berlin_tier3a_missing_cutout_batch_v1.svg",
            enriched[:80],
            selected,
        )

    print(f"selected={len(batch_rows)}")
    print(f"reserve={len(reserve_rows)}")
    print(f"wrote={output_dir}")
    for row in batch_rows:
        print(
            "{tier3a_order}: {representative_matsim_link_id} type={dominant_bottleneck_type} "
            "weight={normalized_exposure_weight_pct}% radius={recommended_cutout_radius_m}m".format(**row)
        )


def enrich_queue_row(
    row: dict[str, str],
    groups: dict[str, dict[str, str]],
    candidates: dict[str, dict[str, str]],
) -> dict[str, str]:
    group = groups[row["group_id"]]
    representative = candidates.get(row["representative_matsim_link_id"])
    if representative is None:
        raise RuntimeError(f"Missing representative candidate row for {row['representative_matsim_link_id']}")
    enriched = dict(row)
    for key, value in group.items():
        enriched[f"group_{key}"] = value
    for key, value in representative.items():
        enriched[f"representative_{key}"] = value
    enriched["centroid_x"] = group["centroid_x"]
    enriched["centroid_y"] = group["centroid_y"]
    enriched["recommended_cutout_radius_m"] = fmt(recommended_radius(row, group))
    return enriched


def select_batch(rows: list[dict[str, str]], batch_size: int, min_centroid_distance_m: float) -> list[dict[str, str]]:
    selected: list[dict[str, str]] = []
    for row in rows:
        if len(selected) >= batch_size:
            break
        if is_far_enough(row, selected, min_centroid_distance_m):
            selected.append(row)
    if len(selected) < batch_size:
        used = {row["group_id"] for row in selected}
        for row in rows:
            if row["group_id"] in used:
                continue
            selected.append(row)
            used.add(row["group_id"])
            if len(selected) >= batch_size:
                break
    return selected


def is_far_enough(row: dict[str, str], selected: list[dict[str, str]], min_distance_m: float) -> bool:
    if not selected:
        return True
    x = fnum(row["centroid_x"])
    y = fnum(row["centroid_y"])
    return all(math.dist((x, y), (fnum(item["centroid_x"]), fnum(item["centroid_y"]))) >= min_distance_m for item in selected)


def recommended_radius(queue_row: dict[str, str], group_row: dict[str, str]) -> float:
    base = TYPE_RADIUS_M.get(queue_row["dominant_bottleneck_type"], 1600.0)
    dx = fnum(group_row["bbox_max_x"]) - fnum(group_row["bbox_min_x"])
    dy = fnum(group_row["bbox_max_y"]) - fnum(group_row["bbox_min_y"])
    group_extent = 0.5 * math.hypot(dx, dy) + 600.0
    return min(3000.0, max(base, group_extent))


def build_batch_row(index: int, row: dict[str, str]) -> dict[str, str]:
    return {
        "tier3a_order": str(index),
        "cutout_priority_rank": row["cutout_priority_rank"],
        "coverage_rank": row["coverage_rank"],
        "group_id": row["group_id"],
        "representative_candidate_id": row["representative_candidate_id"],
        "representative_matsim_link_id": row["representative_matsim_link_id"],
        "representative_name": ascii_clean(row.get("representative_name", "")),
        "dominant_bottleneck_type": row["dominant_bottleneck_type"],
        "type_mix": row["group_type_mix"],
        "member_count": row["group_member_count"],
        "member_matsim_link_ids": row["member_matsim_link_ids"],
        "normalized_exposure_weight": row["normalized_exposure_weight"],
        "normalized_exposure_weight_pct": fmt(100.0 * fnum(row["normalized_exposure_weight"])),
        "cumulative_coverage_pct": row["cumulative_coverage_pct"],
        "sum_full_scale_peak_hour_count_equiv": row["sum_full_scale_peak_hour_count_equiv"],
        "sum_full_scale_total_delay_s_equiv": row["sum_full_scale_total_delay_s_equiv"],
        "sumo_readiness_class": row["sumo_readiness_class"],
        "centroid_x": row["centroid_x"],
        "centroid_y": row["centroid_y"],
        "bbox_min_x": row["group_bbox_min_x"],
        "bbox_min_y": row["group_bbox_min_y"],
        "bbox_max_x": row["group_bbox_max_x"],
        "bbox_max_y": row["group_bbox_max_y"],
        "representative_peak_hour": row["representative_peak_hour"],
        "target_time_window_begin_s": str(int(fnum(row["representative_peak_hour"]) * 3600)),
        "target_time_window_end_s": str(int(fnum(row["representative_peak_hour"]) * 3600 + 3600)),
        "recommended_cutout_radius_m": row["recommended_cutout_radius_m"],
        "selection_rationale": selection_rationale(index, row),
        "next_gate": "generate_osm_sumo_cutout_then_geometry_and_route_slice_qa",
    }


def build_cutout_queue_row(index: int, row: dict[str, str]) -> dict[str, str]:
    return {
        "queue_order": str(index),
        "external_panel_rank": row["coverage_rank"],
        "high_coverage_group_id": row["group_id"],
        "candidate_id": row["representative_candidate_id"],
        "matsim_link_id": row["representative_matsim_link_id"],
        "bottleneck_type": row["dominant_bottleneck_type"],
        "road_type": row["representative_road_type"],
        "name": ascii_clean(row.get("representative_name", "")),
        "midpoint_x": row["representative_midpoint_x"],
        "midpoint_y": row["representative_midpoint_y"],
        "geometry_wkt": row["representative_geometry_wkt"],
        "peak_hour": row["representative_peak_hour"],
        "target_time_window_begin_s": str(int(fnum(row["representative_peak_hour"]) * 3600)),
        "target_time_window_end_s": str(int(fnum(row["representative_peak_hour"]) * 3600 + 3600)),
        "full_scale_peak_hour_count_equiv": row["representative_full_scale_peak_hour_count_equiv"],
        "full_scale_total_delay_s_equiv": row["representative_full_scale_total_delay_s_equiv"],
        "peak_hour_vc_proxy": row["representative_peak_hour_vc_proxy"],
        "travel_time_ratio": row["representative_travel_time_ratio"],
        "screening_score": row["representative_screening_score"],
        "score_without_sumo_overlap": row["representative_screening_score"],
        "recommended_cutout_radius_m": row["recommended_cutout_radius_m"],
        "recommended_bbox_width_m": fmt(2.0 * fnum(row["recommended_cutout_radius_m"])),
        "cutout_priority": "Tier_3a_high_coverage_missing_cutout",
        "first_gate": "generate_osm_sumo_cutout_then_geometry_qa",
        "second_gate": "route_gate_trace_and_one_hour_route_slice",
        "third_gate": "human_baseline_sumo_smoke",
        "fourth_gate": "canonical_hybrid_strategy_gate",
        "status": "queued_requires_new_sumo_cutout",
    }


def selection_rationale(index: int, row: dict[str, str]) -> str:
    if index <= 2:
        return "highest missing exposure weight while preserving arterial/activity-center contrast"
    if row["dominant_bottleneck_type"] == "arterial_corridor":
        return "adds geographically separated arterial corridor exposure"
    if row["dominant_bottleneck_type"] == "commercial_or_activity_center_corridor":
        return "adds activity-center bottleneck exposure outside the existing Mitte cutout"
    return "adds missing bottleneck-type coverage from the high-coverage queue"


def plot_batch(path_png: Path, path_svg: Path, all_rows: list[dict[str, str]], selected: list[dict[str, str]]) -> None:
    colors = {
        "arterial_corridor": "#0072B2",
        "commercial_or_activity_center_corridor": "#E69F00",
        "signal_or_intersection_candidate": "#D55E00",
        "local_or_collector_corridor": "#666666",
        "bridge_or_narrow_passage_candidate": "#CC79A7",
        "merge_or_ramp_candidate": "#009E73",
    }
    fig, ax = plt.subplots(figsize=(8.0, 6.0))
    for row in all_rows:
        btype = row["dominant_bottleneck_type"]
        ax.scatter(
            fnum(row["centroid_x"]),
            fnum(row["centroid_y"]),
            s=20 + 1600 * fnum(row["normalized_exposure_weight"]),
            color=colors.get(btype, "#999999"),
            alpha=0.28,
            linewidths=0,
        )
    for row in selected:
        ax.scatter(
            fnum(row["centroid_x"]),
            fnum(row["centroid_y"]),
            s=220,
            facecolors="none",
            edgecolors="#111111",
            linewidths=1.8,
        )
        ax.text(
            fnum(row["centroid_x"]),
            fnum(row["centroid_y"]),
            row["cutout_priority_rank"],
            fontsize=8,
            ha="center",
            va="center",
            color="#111111",
        )
    ax.set_title("Tier-3a missing SUMO cutout batch from Open Berlin census")
    ax.set_xlabel("EPSG:25832 x (m)")
    ax.set_ylabel("EPSG:25832 y (m)")
    ax.grid(alpha=0.2, linewidth=0.5)
    fig.tight_layout()
    fig.savefig(path_png, dpi=220)
    fig.savefig(path_svg)
    plt.close(fig)


def write_report(
    path: Path,
    batch_rows: list[dict[str, str]],
    reserve_rows: list[dict[str, str]],
    batch_csv: Path,
    cutout_csv: Path,
    reserve_csv: Path,
    min_distance_m: float,
) -> None:
    total_weight = sum(fnum(row["normalized_exposure_weight"]) for row in batch_rows)
    lines = [
        "# Open Berlin Tier-3a Missing-Cutout Batch V1",
        "",
        "Status: selected, not yet simulated.",
        "",
        "## Purpose",
        "",
        "This batch is the first practical expansion from the Open Berlin citywide bottleneck census toward a high-coverage SUMO/MATSim micro-macro panel. It does not replace the previous single-bottleneck and V5 panel experiments. Instead, it uses them as calibration evidence and expands the treated bottleneck exposure beyond the existing Berlin-Mitte SUMO cutout.",
        "",
        "## Why The Previous Experiments Still Matter",
        "",
        "- Synthetic-grid experiments established the amplification logic: microscopic benefits can be preserved, attenuated, or reversed once route, departure-time, mode and exposure feedback are allowed.",
        "- The canonical Berlin-Mitte single-bottleneck runs proved the real-road SUMO/MATSim interface, but also showed that one bottleneck is not sufficient for a city-scale preserved-benefit claim.",
        "- The V5 multi-bottleneck panel quantified mixed micro signs and preservation-boundary terms. It is a mechanism and panel-calibration result, not a full-city coverage result.",
        "- The high-coverage census shows that current validated/supplementary groups cover only a limited share of weighted bottleneck exposure; therefore the next evidence must come from additional citywide census-selected micro-regions.",
        "",
        "## Selection Rule",
        "",
        f"The batch is selected from the high-coverage missing-cutout queue by exposure rank, with a minimum centroid spacing target of `{min_distance_m:.0f} m` where possible. This keeps the first expansion scientifically useful rather than merely choosing several adjacent links from the same local cluster.",
        "",
        f"- selected groups: `{len(batch_rows)}`",
        f"- combined normalized exposure weight: `{100.0 * total_weight:.3f}%` of the top-500 grouped census exposure",
        f"- output batch CSV: `{relative(batch_csv)}`",
        f"- SUMO cutout generation queue: `{relative(cutout_csv)}`",
        f"- reserve candidates: `{relative(reserve_csv)}`",
        "",
        "## Selected Batch",
        "",
        "| order | group | representative link | type | exposure weight % | cumulative coverage % | radius m | time window s | rationale |",
        "|---:|---|---|---|---:|---:|---:|---|---|",
    ]
    for row in batch_rows:
        lines.append(
            "| {tier3a_order} | `{group_id}` | `{representative_matsim_link_id}` | `{dominant_bottleneck_type}` | "
            "{normalized_exposure_weight_pct} | {cumulative_coverage_pct} | {recommended_cutout_radius_m} | "
            "{target_time_window_begin_s}-{target_time_window_end_s} | {selection_rationale} |".format(**row)
        )
    lines.extend(
        [
            "",
            "## Execution Gates",
            "",
            "1. Generate an OSM-derived SUMO cutout for each selected representative link.",
            "2. Run geometry parity QA against the Open Berlin MATSim link and group bbox.",
            "3. Build route-gate traces and one-hour route slices using the selected peak-hour window.",
            "4. Run human-baseline SUMO smoke: completion, teleports/collisions, outflow, time loss, waiting, direct CO2.",
            "5. Run the canonical strategy gate only for candidates that pass smoke QA.",
            "6. Add passing candidates to the weighted panel and rerun the preservation-boundary decomposition.",
            "",
            "## Reserve Queue",
            "",
            "| reserve | representative link | type | exposure weight % | radius m |",
            "|---:|---|---|---:|---:|",
        ]
    )
    for row in reserve_rows:
        lines.append(
            "| {tier3a_order} | `{representative_matsim_link_id}` | `{dominant_bottleneck_type}` | "
            "{normalized_exposure_weight_pct} | {recommended_cutout_radius_m} |".format(**row)
        )
    lines.extend(
        [
            "",
            "## Scientific Reading",
            "",
            "The goal is not to hunt for one favorable bottleneck. The goal is to test whether adding high-exposure, census-selected micro-regions changes the city-scale preservation boundary. If these new regions produce clean microscopic benefits, the required outside-intensity credit or route/cost guard should decrease. If the signs remain heterogeneous, that is also useful: it supports the claim that preserved low-carbon benefit is conditional on bottleneck composition, not simply on the presence of an eco-driving controller.",
            "",
            "## Next Action",
            "",
            "Generate the first OSM/SUMO cutout from `open_berlin_tier3a_sumo_cutout_generation_queue_v1.csv`, starting with the first selected representative link. Run geometry QA before any behavior or emissions claim.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return [{key.lstrip("\ufeff"): value for key, value in row.items()} for row in csv.DictReader(handle)]


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        raise RuntimeError(f"No rows to write: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def resolve(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path


def relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def fnum(value: str | int | float | None) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def fmt(value: float) -> str:
    return f"{value:.6f}"


def ascii_clean(value: str) -> str:
    return value.encode("ascii", errors="ignore").decode("ascii").strip()


if __name__ == "__main__":
    main()
