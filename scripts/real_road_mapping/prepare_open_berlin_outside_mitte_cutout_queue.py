from __future__ import annotations

import argparse
import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EXTERNAL_PANEL = (
    ROOT
    / "04_simulation_assets"
    / "mapping"
    / "open_berlin_citywide_bottleneck_census"
    / "open_berlin_external_validity_expansion_panel.csv"
)
DEFAULT_OUTPUT = ROOT / "05_experiment_runs" / "phase3_open_berlin_outside_mitte_cutout_queue_v1"


TYPE_RADIUS_M = {
    "arterial_corridor": 1800,
    "merge_or_ramp_candidate": 2200,
    "commercial_or_activity_center_corridor": 2000,
    "signal_or_intersection_candidate": 1200,
    "bridge_or_narrow_passage_candidate": 1200,
    "local_or_collector_corridor": 1500,
}

DEFAULT_CANDIDATE_ORDER = [
    "330951949#0",
    "226972815",
    "322543975",
    "462969550#0",
    "-1079247911",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--external-panel", type=Path, default=DEFAULT_EXTERNAL_PANEL)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--top-n", type=int, default=5)
    parser.add_argument(
        "--candidate-order",
        default=",".join(DEFAULT_CANDIDATE_ORDER),
        help="Comma-separated MATSim link ids. Defaults to the coverage-first order in the panel decision package.",
    )
    args = parser.parse_args()

    external_panel = resolve(args.external_panel)
    output_dir = resolve(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    rows = read_csv(external_panel)
    order = [item.strip() for item in args.candidate_order.split(",") if item.strip()]
    selected = select_candidates(rows, order, args.top_n)
    queue_rows = [build_queue_row(row) for row in selected]
    asset_rows = [build_asset_row(row) for row in queue_rows]

    write_csv(output_dir / "outside_mitte_cutout_queue_v1.csv", queue_rows)
    write_csv(output_dir / "outside_mitte_cutout_asset_requirements_v1.csv", asset_rows)
    write_report(output_dir / "OUTSIDE_MITTE_SUMO_CUTOUT_QUEUE_V1_REPORT.md", queue_rows, asset_rows)

    print(f"wrote={output_dir / 'OUTSIDE_MITTE_SUMO_CUTOUT_QUEUE_V1_REPORT.md'}")
    print(f"candidates={len(queue_rows)}")
    for row in queue_rows:
        print(
            "{queue_order}: {matsim_link_id} type={bottleneck_type} radius={recommended_cutout_radius_m}m "
            "priority={cutout_priority}".format(**row)
        )


def build_queue_row(row: dict[str, str]) -> dict[str, str]:
    btype = row["bottleneck_type"]
    radius = TYPE_RADIUS_M.get(btype, 1500)
    peak_hour = int(fnum(row["peak_hour"]))
    begin_s = peak_hour * 3600
    end_s = begin_s + 3600
    return {
        "queue_order": row.get("queue_order", row["external_panel_rank"]),
        "external_panel_rank": row["external_panel_rank"],
        "candidate_id": row["candidate_id"],
        "matsim_link_id": row["matsim_link_id"],
        "bottleneck_type": btype,
        "road_type": row["road_type"],
        "name": ascii_clean(row.get("name", "")),
        "midpoint_x": row["midpoint_x"],
        "midpoint_y": row["midpoint_y"],
        "geometry_wkt": row["geometry_wkt"],
        "peak_hour": row["peak_hour"],
        "target_time_window_begin_s": str(begin_s),
        "target_time_window_end_s": str(end_s),
        "full_scale_peak_hour_count_equiv": row["full_scale_peak_hour_count_equiv"],
        "full_scale_total_delay_s_equiv": row["full_scale_total_delay_s_equiv"],
        "peak_hour_vc_proxy": row["peak_hour_vc_proxy"],
        "travel_time_ratio": row["travel_time_ratio"],
        "screening_score": row["screening_score"],
        "score_without_sumo_overlap": row.get("score_without_sumo_overlap", row["screening_score"]),
        "recommended_cutout_radius_m": str(radius),
        "recommended_bbox_width_m": str(radius * 2),
        "cutout_priority": cutout_priority(row),
        "first_gate": "generate_sumo_cutout_then_geometry_qa",
        "second_gate": "route_gate_trace_and_one_hour_route_slice",
        "third_gate": "human_baseline_sumo_smoke",
        "fourth_gate": "mixed_fleet_mild_eco_strategy_gate",
        "status": "queued_requires_new_sumo_cutout",
    }


def build_asset_row(row: dict[str, str]) -> dict[str, str]:
    return {
        "candidate_id": row["candidate_id"],
        "matsim_link_id": row["matsim_link_id"],
        "required_asset_or_check": "source_road_graph",
        "minimum_requirement": "OSM-derived or equivalent SUMO network covering the recommended bbox",
        "current_status": "not_yet_generated_in_this_project",
        "blocking_if_missing": "true",
        "notes": "Use Open Berlin coordinate midpoint and recommended radius; preserve CRS alignment with MATSim/SUMO mapping.",
    }


def select_candidates(rows: list[dict[str, str]], order: list[str], top_n: int) -> list[dict[str, str]]:
    by_link = {row["matsim_link_id"]: row for row in rows}
    selected: list[dict[str, str]] = []
    for idx, link_id in enumerate(order, start=1):
        if link_id not in by_link:
            continue
        row = dict(by_link[link_id])
        row["queue_order"] = str(idx)
        selected.append(row)
    if len(selected) < top_n:
        used = {row["matsim_link_id"] for row in selected}
        for row in sorted(rows, key=lambda item: fnum(item.get("external_panel_rank", "999"))):
            if row["matsim_link_id"] in used:
                continue
            enriched = dict(row)
            enriched["queue_order"] = str(len(selected) + 1)
            selected.append(enriched)
            used.add(row["matsim_link_id"])
            if len(selected) >= top_n:
                break
    return selected[:top_n]


def cutout_priority(row: dict[str, str]) -> str:
    rank = int(fnum(row.get("queue_order", row.get("external_panel_rank", "999"))))
    btype = row["bottleneck_type"]
    if rank <= 3:
        return "Tier_A_external_validity"
    if btype in {"signal_or_intersection_candidate", "bridge_or_narrow_passage_candidate"}:
        return "reserve_type_coverage"
    return "reserve_score_coverage"


def write_report(path: Path, queue_rows: list[dict[str, str]], asset_rows: list[dict[str, str]]) -> None:
    lines = [
        "# Outside-Mitte SUMO Cutout Queue V1",
        "",
        "Status: queued, not yet generated.",
        "",
        "## Purpose",
        "",
        "The five-candidate Berlin-Mitte panel is useful but still limited to the existing SUMO cutout. Its B3 micro-only city result remains `benefit_reversed`, and Stage 2B becomes preserved only under outside-intensity accounting. The next external-validity step is therefore to generate SUMO coverage for high-ranking Open Berlin census candidates outside Mitte.",
        "",
        "This queue does not claim new evidence yet. It turns the Open Berlin census shortlist into a concrete asset-generation sequence.",
        "",
        "## Candidate Queue",
        "",
        "| queue | census rank | candidate | MATSim link | type | name | peak hour | flow equiv | delay equiv s | v/c proxy | radius m | priority |",
        "|---:|---:|---|---|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in queue_rows:
        lines.append(
            "| {queue_order} | {external_panel_rank} | {candidate_id} | `{matsim_link_id}` | {bottleneck_type} | "
            "{name} | {peak_hour} | {full_scale_peak_hour_count_equiv} | "
            "{full_scale_total_delay_s_equiv} | {peak_hour_vc_proxy} | "
            "{recommended_cutout_radius_m} | {cutout_priority} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## Execution Gates",
            "",
            "1. Generate or locate a SUMO network cutout around the candidate midpoint and recommended radius.",
            "2. Run geometry QA against the Open Berlin MATSim link and nearby corridor.",
            "3. Trace route gates and extract a one-hour route slice around the candidate's peak hour.",
            "4. Run human baseline SUMO smoke and check completion, teleports/collisions, flow, time loss and waiting.",
            "5. Run the same mixed-fleet mild-eco gate used for the Berlin-Mitte panel.",
            "6. Add passing candidates to a new weighted panel and rerun the panel-level boundary analysis.",
            "",
            "## Asset Requirements",
            "",
            "| candidate | MATSim link | requirement | current status | blocking |",
            "|---|---|---|---|---|",
        ]
    )
    for row in asset_rows:
        lines.append(
            "| {candidate_id} | `{matsim_link_id}` | {minimum_requirement} | "
            "{current_status} | {blocking_if_missing} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## Scientific Reading",
            "",
            "The outside-Mitte queue is a coverage experiment, not a search for a nicer single example. If new cutouts add more clean or near-clean bottleneck exposure, the preserved-benefit boundary should move toward lower outside-intensity or guard requirements. If they add adverse or heterogeneous signs, the paper's boundary claim becomes stronger: citywide preservation depends on bottleneck-type composition and not simply on deploying one calibrated driving style everywhere.",
            "",
            "## Next Action",
            "",
            "Start with Tier A candidates in this order: `330951949#0` for arterial coverage, `226972815` for merge/ramp coverage, and `322543975` for high-flow activity-center coverage. Before running SUMO, confirm the available OSM/SUMO network-generation source and coordinate-system workflow.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        raise ValueError(f"No rows to write: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def resolve(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path


def fnum(value: str | float | int | None) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def ascii_clean(value: str) -> str:
    return value.encode("ascii", errors="ignore").decode("ascii").strip()


if __name__ == "__main__":
    main()
