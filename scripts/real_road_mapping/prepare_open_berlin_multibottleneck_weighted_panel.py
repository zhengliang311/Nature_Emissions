from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
CENSUS_ROOT = REPO / "04_simulation_assets" / "mapping" / "open_berlin_citywide_bottleneck_census"
SMOKE_ROOT = REPO / "05_experiment_runs" / "phase3_real_road_multi_bottleneck_smoke_v1"
EXPANSION_SMOKE_ROOT = REPO / "05_experiment_runs" / "phase3_open_berlin_multibottleneck_panel_expansion_v1"
DEFAULT_OUTPUT = REPO / "05_experiment_runs" / "phase3_open_berlin_multibottleneck_weighted_panel_v1"

REPRESENTATIVE_PANEL_CSV = CENSUS_ROOT / "open_berlin_representative_bottleneck_panel.csv"
DECISION_SHORTLIST_CSV = CENSUS_ROOT / "open_berlin_panel_decision_shortlist.csv"
EXTERNAL_PANEL_CSV = CENSUS_ROOT / "open_berlin_external_validity_expansion_panel.csv"
SMOKE_DECISION_CSV = SMOKE_ROOT / "multi_bottleneck_sumo_smoke_decision_fcd10.csv"
EXPANSION_SMOKE_DECISION_CSV = EXPANSION_SMOKE_ROOT / "multi_bottleneck_sumo_smoke_decision_fcd10.csv"


PANEL_SELECTION = [
    {
        "matsim_link_id": "60333313",
        "panel_role": "validated_existing_sumo_anchor",
        "readiness": "ready_for_panel_strategy_gate",
        "next_action": "Run mixed-fleet SUMO-only strategy gate and prepare weighted replacement term.",
    },
    {
        "matsim_link_id": "-24242882",
        "panel_role": "validated_existing_sumo_supplement",
        "readiness": "ready_for_low_volume_sensitivity",
        "next_action": "Run mixed-fleet SUMO-only strategy gate, but report as low-volume supplementary panel member.",
    },
    {
        "matsim_link_id": "-159081775",
        "panel_role": "validated_existing_sumo_tradeoff_case",
        "readiness": "ready_for_tradeoff_sensitivity",
        "next_action": "Run mixed-fleet SUMO-only strategy gate and retain as capacity-smoothness trade-off case.",
    },
    {
        "matsim_link_id": "4615457#0",
        "panel_role": "immediate_existing_sumo_expansion",
        "readiness": "ready_for_panel_strategy_gate",
        "next_action": "Run mixed-fleet SUMO-only strategy gate and retain as an arterial expansion case.",
    },
    {
        "matsim_link_id": "-4399488",
        "panel_role": "immediate_existing_sumo_expansion",
        "readiness": "ready_for_panel_strategy_gate",
        "next_action": "Run mixed-fleet SUMO-only strategy gate and retain as a local/collector adverse-transfer case.",
    },
    {
        "matsim_link_id": "330951949#0",
        "panel_role": "outside_mitte_new_cutout_queue",
        "readiness": "needs_new_sumo_cutout",
        "next_action": "Generate or locate SUMO cutout; then trace route gates and smoke-test.",
    },
    {
        "matsim_link_id": "226972815",
        "panel_role": "outside_mitte_new_cutout_queue",
        "readiness": "needs_new_sumo_cutout",
        "next_action": "Generate or locate SUMO cutout; then trace route gates and smoke-test.",
    },
    {
        "matsim_link_id": "322543975",
        "panel_role": "outside_mitte_new_cutout_queue",
        "readiness": "needs_new_sumo_cutout",
        "next_action": "Generate or locate SUMO cutout; then trace route gates and smoke-test.",
    },
    {
        "matsim_link_id": "462969550#0",
        "panel_role": "outside_mitte_new_cutout_queue",
        "readiness": "needs_new_sumo_cutout",
        "next_action": "Generate or locate SUMO cutout; then trace route gates and smoke-test.",
    },
    {
        "matsim_link_id": "-1079247911",
        "panel_role": "outside_mitte_new_cutout_queue",
        "readiness": "needs_new_sumo_cutout",
        "next_action": "Generate or locate SUMO cutout; then trace route gates and smoke-test.",
    },
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    output_dir = resolve(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    representative = by_link(read_csv(REPRESENTATIVE_PANEL_CSV))
    shortlist = by_link(read_csv(DECISION_SHORTLIST_CSV))
    external = by_link(read_csv(EXTERNAL_PANEL_CSV))
    smoke = by_link(read_csv(SMOKE_DECISION_CSV))
    if EXPANSION_SMOKE_DECISION_CSV.exists():
        smoke.update(by_link(read_csv(EXPANSION_SMOKE_DECISION_CSV)))

    rows = []
    for index, item in enumerate(PANEL_SELECTION, start=1):
        link_id = item["matsim_link_id"]
        source = representative.get(link_id) or external.get(link_id) or shortlist.get(link_id)
        if source is None:
            raise SystemExit(f"Missing panel source row for {link_id}")
        decision = shortlist.get(link_id, {})
        smoke_row = smoke.get(link_id, {})
        rows.append(build_row(index, item, source, decision, smoke_row))

    add_weights(rows)
    run_rows = build_run_manifest(rows)

    panel_csv = output_dir / "open_berlin_multibottleneck_weighted_panel_v1.csv"
    run_manifest_csv = output_dir / "open_berlin_multibottleneck_weighted_panel_run_manifest_v1.csv"
    report_path = output_dir / "OPEN_BERLIN_MULTIBOTTLENECK_WEIGHTED_PANEL_V1_REPORT.md"

    write_csv(panel_csv, rows)
    write_csv(run_manifest_csv, run_rows)
    write_report(report_path, rows, run_rows, panel_csv, run_manifest_csv)

    print(f"wrote {panel_csv}")
    print(f"wrote {run_manifest_csv}")
    print(f"wrote {report_path}")


def build_row(
    index: int,
    item: dict[str, str],
    source: dict[str, str],
    decision: dict[str, str],
    smoke: dict[str, str],
) -> dict[str, str]:
    link_id = item["matsim_link_id"]
    smoke_clean = (
        smoke.get("human_exit_code") == "0"
        and smoke.get("protected_exit_code") == "0"
        and fnum(smoke.get("combined_teleports")) == 0.0
        and fnum(smoke.get("combined_collisions")) == 0.0
    )
    return {
        "panel_order": str(index),
        "candidate_id": source.get("candidate_id", decision.get("candidate_id", smoke.get("candidate_id", ""))),
        "matsim_link_id": link_id,
        "nearest_sumo_edge_id": decision.get("nearest_sumo_edge_id", smoke.get("nearest_sumo_edge_id", "")),
        "bottleneck_type": source.get("bottleneck_type", decision.get("bottleneck_type", smoke.get("bottleneck_type", ""))),
        "name": source.get("name", decision.get("name", smoke.get("name", ""))),
        "panel_role": item["panel_role"],
        "readiness": item["readiness"],
        "next_action": item["next_action"],
        "inside_existing_berlin_mitte_sumo_cutout": source.get("inside_existing_berlin_mitte_sumo_cutout", ""),
        "sumo_micro_region_status": source.get("sumo_micro_region_status", ""),
        "screening_score": fmt(fnum(source.get("screening_score", decision.get("score_without_sumo_overlap", "")))),
        "full_scale_peak_hour_count_equiv": fmt(fnum(source.get("full_scale_peak_hour_count_equiv", decision.get("full_scale_peak_hour_count_equiv", "")))),
        "full_scale_total_delay_s_equiv": fmt(fnum(source.get("full_scale_total_delay_s_equiv"))),
        "mean_delay_s": fmt(fnum(source.get("mean_delay_s", decision.get("mean_delay_s", "")))),
        "activity_exposure_count": fmt(fnum(source.get("activity_exposure_count"))),
        "smoke_completed": str(bool(smoke)).lower(),
        "smoke_clean": str(smoke_clean).lower() if smoke else "false",
        "selected_hour": smoke.get("selected_hour", ""),
        "selected_hour_vehicle_count": smoke.get("selected_hour_vehicle_count", ""),
        "volume_class": smoke.get("volume_class", ""),
        "mechanism_class": smoke.get("mechanism_class", ""),
        "layer1_decision": smoke.get("layer1_decision", ""),
        "delta_mean_time_loss_s_vs_human": smoke.get("delta_mean_time_loss_s_vs_human", ""),
        "delta_cluster_peak_outflow_veh_h_vs_human": smoke.get("delta_cluster_peak_outflow_veh_h_vs_human", ""),
        "delta_fcd_high_vsp_share_ge_9_vs_human": smoke.get("delta_fcd_high_vsp_share_ge_9_vs_human", ""),
    }


def add_weights(rows: list[dict[str, str]]) -> None:
    flow_sum = sum(nonnegative(fnum(row["full_scale_peak_hour_count_equiv"])) for row in rows)
    delay_sum = sum(nonnegative(fnum(row["full_scale_total_delay_s_equiv"])) for row in rows)
    score_sum = sum(nonnegative(fnum(row["screening_score"])) for row in rows)

    for row in rows:
        flow = nonnegative(fnum(row["full_scale_peak_hour_count_equiv"]))
        delay = nonnegative(fnum(row["full_scale_total_delay_s_equiv"]))
        score = nonnegative(fnum(row["screening_score"]))
        flow_w = flow / flow_sum if flow_sum else 0.0
        delay_w = delay / delay_sum if delay_sum else 0.0
        score_w = score / score_sum if score_sum else 0.0
        composite = 0.4 * flow_w + 0.4 * delay_w + 0.2 * score_w
        row["flow_weight"] = fmt(flow_w)
        row["delay_weight"] = fmt(delay_w)
        row["screening_weight"] = fmt(score_w)
        row["composite_panel_weight"] = fmt(composite)


def build_run_manifest(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    run_rows: list[dict[str, str]] = []
    for row in rows:
        if row["readiness"].startswith("ready_for"):
            run_rows.append(
                {
                    "matsim_link_id": row["matsim_link_id"],
                    "panel_role": row["panel_role"],
                    "run_stage": "panel_sumo_strategy_gate",
                    "run_priority": "now",
                    "required_inputs": "existing route slice, cluster definition, SUMO cutout",
                    "strategy_set": "human_baseline;trip_wide_mild_eco_weaker_p025;trip_wide_mild_eco_weaker_p100;trip_wide_mild_eco_balanced_p100",
                    "outputs_needed": "direct CO2 by route/micro/outside scope; outflow; time loss; FCD high-VSP; safety QA",
                }
            )
        elif "existing_sumo" in row["panel_role"]:
            run_rows.append(
                {
                    "matsim_link_id": row["matsim_link_id"],
                    "panel_role": row["panel_role"],
                    "run_stage": "route_gate_and_smoke",
                    "run_priority": "next",
                    "required_inputs": "route-gate trace and selected one-hour route slice",
                    "strategy_set": "human_baseline;protected_traci_v1 smoke first",
                    "outputs_needed": "completion; teleports/collisions; time loss; outflow; VSP proxy",
                }
            )
        else:
            run_rows.append(
                {
                    "matsim_link_id": row["matsim_link_id"],
                    "panel_role": row["panel_role"],
                    "run_stage": "new_cutout_feasibility",
                    "run_priority": "asset_generation_queue",
                    "required_inputs": "new SUMO cutout or expanded SUMO coverage; route-gate trace",
                    "strategy_set": "human_baseline;protected_traci_v1 smoke after cutout exists",
                    "outputs_needed": "cutout geometry QA; route slice; smoke QA",
                }
            )
    return run_rows


def write_report(path: Path, rows: list[dict[str, str]], run_rows: list[dict[str, str]], panel_csv: Path, run_manifest_csv: Path) -> None:
    ready = [row for row in rows if row["readiness"].startswith("ready_for")]
    existing_next = [row for row in rows if "existing_sumo" in row["panel_role"] and not row["readiness"].startswith("ready_for")]
    outside = [row for row in rows if row["panel_role"] == "outside_mitte_new_cutout_queue"]
    lines = [
        "# Open Berlin Multi-Bottleneck Weighted Panel V1",
        "",
        "Status: panel manifest generated from the Open Berlin citywide bottleneck census, the Berlin-Mitte panel decision package, and completed existing-cutout SUMO smoke results.",
        "",
        "## Purpose",
        "",
        "This panel is the next step after the single-bottleneck boundary result. It prevents the paper from treating one corridor as a city deployment. The panel separates immediately runnable Berlin-Mitte SUMO cases from outside-Mitte candidates that protect external validity but require new SUMO cutouts.",
        "",
        "## Panel Members",
        "",
        "| order | link | type | role | readiness | weight | smoke | next action |",
        "|---:|---|---|---|---|---:|---|---|",
    ]
    for row in rows:
        smoke_state = "clean" if row["smoke_clean"] == "true" else ("pending" if row["smoke_completed"] == "false" else "needs review")
        lines.append(
            f"| {row['panel_order']} | `{row['matsim_link_id']}` | `{row['bottleneck_type']}` | "
            f"`{row['panel_role']}` | `{row['readiness']}` | {fnum(row['composite_panel_weight']):.4f} | "
            f"{smoke_state} | {row['next_action']} |"
        )

    lines.extend(
        [
            "",
            "## Execution Split",
            "",
            f"- Ready for immediate panel strategy gate: {len(ready)} candidates.",
            f"- Existing Berlin-Mitte expansion candidates needing route-gate/smoke work: {len(existing_next)} candidates.",
            f"- Outside-Mitte external-validity candidates needing new cutouts: {len(outside)} candidates.",
            "",
            "The first executable experiment should run the mixed-fleet SUMO-only strategy gate on the three ready candidates, using the same strategy set already used for the single-corridor hybrid gate. That gives per-bottleneck `r_micro`, `r_route`, and `r_outside` estimates before MATSim reinjection.",
            "",
            "The second track should prepare two existing-cutout expansion candidates. The outside-Mitte candidates should stay in an asset-generation queue until a new cutout exists and passes the same smoke-test gate.",
            "",
            "## Weighting",
            "",
            "The composite panel weight is a transparent planning weight, not a final emissions inventory weight:",
            "",
            "```text",
            "0.4 * normalized full-scale peak-hour flow",
            "+ 0.4 * normalized full-scale total delay",
            "+ 0.2 * normalized census screening score",
            "```",
            "",
            "This keeps the panel tied to city exposure while avoiding a pure volume ranking that would collapse the bottleneck-type diversity.",
            "",
            "## Outputs",
            "",
            f"- `{rel(panel_csv)}`",
            f"- `{rel(run_manifest_csv)}`",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def by_link(rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    return {row["matsim_link_id"]: row for row in rows if row.get("matsim_link_id")}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        raise SystemExit(f"No rows to write: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def resolve(path: Path) -> Path:
    return path if path.is_absolute() else REPO / path


def rel(path: Path) -> str:
    path = resolve(path)
    try:
        return str(path.relative_to(REPO))
    except ValueError:
        return str(path)


def fnum(value: object) -> float:
    if value is None:
        return math.nan
    text = str(value).strip()
    if not text:
        return math.nan
    try:
        return float(text)
    except ValueError:
        return math.nan


def nonnegative(value: float) -> float:
    return value if math.isfinite(value) and value > 0.0 else 0.0


def fmt(value: float) -> str:
    if value is None or not math.isfinite(value):
        return ""
    return f"{value:.6f}"


if __name__ == "__main__":
    main()
