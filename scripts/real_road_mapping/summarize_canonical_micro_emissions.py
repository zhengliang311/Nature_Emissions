from __future__ import annotations

import argparse
import csv
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


DEFAULT_ROOT = Path("05_experiment_runs/phase3_real_road_canonical_bottleneck_60333313_v1")
DEFAULT_SMOKE_DIR = "sumo_smoke_roleaware_hbefa3pcgeu4_emissions"
DEFAULT_VARIANTS = ("human_baseline", "protected_traci_v1")
POLLUTANT_FIELDS = ("CO2", "CO", "HC", "NOx", "PMx")
RAW_SUM_FIELDS = ("fuel", "electricity")
REGION_ORDER = (
    "route_slice_all",
    "micro_region_all_edges",
    "upstream_approach",
    "bottleneck_core",
    "downstream_context",
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Summarize SUMO emission-output for the canonical real-road bottleneck gate."
    )
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--smoke-dir", default=DEFAULT_SMOKE_DIR)
    parser.add_argument("--time-bin-seconds", type=int, default=60)
    args = parser.parse_args()

    root = args.root
    smoke_dir = root / args.smoke_dir
    definition_path = root / "canonical_bottleneck_definition.csv"
    if not definition_path.exists():
        definition_path = smoke_dir / "summary" / "real_road_cluster_definition.csv"

    edge_roles = load_edge_roles(definition_path)
    if not edge_roles:
        raise RuntimeError(f"No canonical edge roles found in {definition_path}")

    summary_rows: list[dict[str, Any]] = []
    edge_rows: list[dict[str, Any]] = []
    timebin_rows: list[dict[str, Any]] = []

    for variant in DEFAULT_VARIANTS:
        emissions_path = smoke_dir / "outputs" / variant / "emissions.xml"
        if not emissions_path.exists():
            raise RuntimeError(f"Missing emissions output: {emissions_path}")
        parsed = summarize_emissions(
            emissions_path=emissions_path,
            edge_roles=edge_roles,
            time_bin_seconds=args.time_bin_seconds,
        )

        for region in REGION_ORDER:
            row = finalize_stats(parsed["regions"][region])
            row.update(
                {
                    "variant": variant,
                    "scope": region,
                    "source_emissions_xml": str(emissions_path),
                }
            )
            summary_rows.append(ordered_summary_row(row))

        for edge_id in sorted(parsed["edges"]):
            row = finalize_stats(parsed["edges"][edge_id])
            row.update(
                {
                    "variant": variant,
                    "edge_id": edge_id,
                    "canonical_interface_role": edge_roles[edge_id],
                }
            )
            edge_rows.append(ordered_edge_row(row))

        for (region, bin_start), stats in sorted(parsed["timebins"].items()):
            row = finalize_stats(stats)
            row.update(
                {
                    "variant": variant,
                    "scope": region,
                    "time_bin_start_s": bin_start,
                    "time_bin_end_s": bin_start + args.time_bin_seconds,
                }
            )
            timebin_rows.append(ordered_timebin_row(row))

    delta_rows = build_delta_rows(summary_rows)

    write_csv(root / "canonical_micro_emissions_summary.csv", summary_rows)
    write_csv(root / "canonical_micro_emissions_edge_summary.csv", edge_rows)
    write_csv(root / "canonical_micro_emissions_timebin_summary.csv", timebin_rows)
    write_csv(root / "canonical_micro_emissions_delta_vs_human.csv", delta_rows)
    write_report(root / "CANONICAL_MICRO_EMISSIONS_GATE_REPORT.md", summary_rows, delta_rows, args, edge_roles)

    route_delta = find_delta(delta_rows, "route_slice_all")
    micro_delta = find_delta(delta_rows, "micro_region_all_edges")
    print(f"wrote={root / 'CANONICAL_MICRO_EMISSIONS_GATE_REPORT.md'}")
    if route_delta:
        print(
            "route_slice_all "
            f"delta_CO2_g={float(route_delta['delta_CO2_g_vs_human']):.3f} "
            f"pct={float(route_delta['delta_CO2_pct_vs_human']):.3f}"
        )
    if micro_delta:
        print(
            "micro_region_all_edges "
            f"delta_CO2_g={float(micro_delta['delta_CO2_g_vs_human']):.3f} "
            f"pct={float(micro_delta['delta_CO2_pct_vs_human']):.3f}"
        )


def load_edge_roles(path: Path) -> dict[str, str]:
    rows = read_csv(path)
    edge_roles: dict[str, str] = {}
    for row in rows:
        edge_id = row.get("sumo_edge_id") or row.get("edge_id")
        role = row.get("canonical_interface_role") or row.get("control_role") or row.get("trace_role")
        if edge_id and role:
            edge_roles[edge_id] = normalize_role(role)
    return edge_roles


def normalize_role(role: str) -> str:
    if role in {"target", "cluster"}:
        return "cluster"
    if role in {"upstream", "upstream_cluster"}:
        return "upstream"
    if role in {"downstream", "downstream_cluster"}:
        return "downstream"
    return role


def summarize_emissions(
    emissions_path: Path,
    edge_roles: dict[str, str],
    time_bin_seconds: int,
) -> dict[str, Any]:
    regions = {name: new_stats() for name in REGION_ORDER}
    edges = {edge_id: new_stats() for edge_id in edge_roles}
    timebins: dict[tuple[str, int], dict[str, Any]] = {}

    current_time = 0.0
    for event, elem in ET.iterparse(emissions_path, events=("start", "end")):
        if event == "start" and elem.tag == "timestep":
            current_time = parse_float(elem.attrib.get("time"), 0.0)
            continue
        if event != "end" or elem.tag != "vehicle":
            continue

        edge_id = edge_from_lane(elem.attrib.get("lane", ""))
        sample_regions = ["route_slice_all"]
        if edge_id in edge_roles:
            sample_regions.append("micro_region_all_edges")
            role = edge_roles[edge_id]
            if role == "upstream":
                sample_regions.append("upstream_approach")
            elif role == "cluster":
                sample_regions.append("bottleneck_core")
            elif role == "downstream":
                sample_regions.append("downstream_context")
            update_stats(edges[edge_id], elem.attrib)

        for region in sample_regions:
            update_stats(regions[region], elem.attrib)
            bin_start = int(current_time // time_bin_seconds) * time_bin_seconds
            key = (region, bin_start)
            if key not in timebins:
                timebins[key] = new_stats()
            update_stats(timebins[key], elem.attrib)

        elem.clear()

    return {"regions": regions, "edges": edges, "timebins": timebins}


def edge_from_lane(lane_id: str) -> str:
    if "_" not in lane_id:
        return lane_id
    edge_id, lane_index = lane_id.rsplit("_", 1)
    if lane_index.isdigit():
        return edge_id
    return lane_id


def new_stats() -> dict[str, Any]:
    stats: dict[str, Any] = {
        "sample_count": 0,
        "vehicle_ids": set(),
        "speed_sum_mps": 0.0,
        "waiting_sum_s": 0.0,
        "idle_sample_count": 0,
    }
    for field in POLLUTANT_FIELDS:
        stats[f"{field}_mg"] = 0.0
    for field in RAW_SUM_FIELDS:
        stats[f"{field}_sum_raw"] = 0.0
    return stats


def update_stats(stats: dict[str, Any], attrs: dict[str, str]) -> None:
    stats["sample_count"] += 1
    vehicle_id = attrs.get("id")
    if vehicle_id:
        stats["vehicle_ids"].add(vehicle_id)
    speed = parse_float(attrs.get("speed"), 0.0)
    waiting = parse_float(attrs.get("waiting"), 0.0)
    stats["speed_sum_mps"] += speed
    stats["waiting_sum_s"] += waiting
    if speed <= 0.1:
        stats["idle_sample_count"] += 1
    for field in POLLUTANT_FIELDS:
        stats[f"{field}_mg"] += parse_float(attrs.get(field), 0.0)
    for field in RAW_SUM_FIELDS:
        stats[f"{field}_sum_raw"] += parse_float(attrs.get(field), 0.0)


def finalize_stats(stats: dict[str, Any]) -> dict[str, Any]:
    sample_count = int(stats["sample_count"])
    vehicle_count = len(stats["vehicle_ids"])
    row: dict[str, Any] = {
        "sample_count": sample_count,
        "vehicle_count": vehicle_count,
        "mean_speed_mps": safe_div(stats["speed_sum_mps"], sample_count),
        "mean_waiting_attr_s": safe_div(stats["waiting_sum_s"], sample_count),
        "idle_sample_share": safe_div(stats["idle_sample_count"], sample_count),
    }
    for field in POLLUTANT_FIELDS:
        mg = stats[f"{field}_mg"]
        row[f"{field}_mg"] = mg
        row[f"{field}_g"] = mg / 1000.0
    for field in RAW_SUM_FIELDS:
        row[f"{field}_sum_raw"] = stats[f"{field}_sum_raw"]
    row["CO2_g_per_vehicle"] = safe_div(row["CO2_g"], vehicle_count)
    row["CO2_g_per_sample"] = safe_div(row["CO2_g"], sample_count)
    return row


def build_delta_rows(summary_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_scope_variant = {(row["scope"], row["variant"]): row for row in summary_rows}
    rows: list[dict[str, Any]] = []
    for scope in REGION_ORDER:
        human = by_scope_variant.get((scope, "human_baseline"))
        protected = by_scope_variant.get((scope, "protected_traci_v1"))
        if not human or not protected:
            continue
        delta_co2 = float(protected["CO2_g"]) - float(human["CO2_g"])
        delta_pct = safe_div(delta_co2, float(human["CO2_g"])) * 100.0
        row: dict[str, Any] = {
            "variant": "protected_traci_v1",
            "baseline_variant": "human_baseline",
            "scope": scope,
            "human_CO2_g": human["CO2_g"],
            "protected_CO2_g": protected["CO2_g"],
            "delta_CO2_g_vs_human": delta_co2,
            "delta_CO2_pct_vs_human": delta_pct,
            "micro_emissions_decision": co2_decision(delta_co2, delta_pct),
            "delta_vehicle_count_vs_human": int(protected["vehicle_count"]) - int(human["vehicle_count"]),
            "delta_sample_count_vs_human": int(protected["sample_count"]) - int(human["sample_count"]),
            "delta_mean_speed_mps_vs_human": float(protected["mean_speed_mps"]) - float(human["mean_speed_mps"]),
            "delta_idle_sample_share_vs_human": float(protected["idle_sample_share"])
            - float(human["idle_sample_share"]),
        }
        for field in ("CO", "HC", "NOx", "PMx"):
            human_value = float(human[f"{field}_g"])
            protected_value = float(protected[f"{field}_g"])
            row[f"delta_{field}_g_vs_human"] = protected_value - human_value
            row[f"delta_{field}_pct_vs_human"] = safe_div(protected_value - human_value, human_value) * 100.0
        rows.append(ordered_delta_row(row))
    return rows


def co2_decision(delta_g: float, delta_pct: float) -> str:
    if delta_g < 0.0 and delta_pct <= -0.1:
        return "co2_reduced"
    if delta_g > 0.0 and delta_pct >= 0.1:
        return "co2_increased"
    return "near_neutral"


def write_report(
    path: Path,
    summary_rows: list[dict[str, Any]],
    delta_rows: list[dict[str, Any]],
    args: argparse.Namespace,
    edge_roles: dict[str, str],
) -> None:
    route_delta = find_delta(delta_rows, "route_slice_all")
    micro_delta = find_delta(delta_rows, "micro_region_all_edges")
    core_delta = find_delta(delta_rows, "bottleneck_core")
    summary = {row["scope"]: row for row in summary_rows if row["variant"] == "protected_traci_v1"}

    lines = [
        "# Canonical Micro-Emissions Gate Report",
        "",
        "## Purpose",
        "",
        (
            "This gate replaces the earlier VSP-only micro-benefit claim with a direct "
            "SUMO emission-output check for the canonical real-road bottleneck candidate "
            "`60333313 / Molkenmarkt`."
        ),
        "",
        "## Setup",
        "",
        f"- Smoke run: `{args.smoke_dir}`",
        "- Variants: `human_baseline`, `protected_traci_v1`",
        "- Emission source: SUMO `--emission-output`",
        "- Route vehicle type: `emissionClass=\"HBEFA3/PC_G_EU4\"`",
        "- Emission device probability: 1.0",
        "- Emission period: 1 s",
        "- Step-scaled output: true",
        (
            "- Scope: this is a SUMO micro-emission gate. It does not use the Open Berlin "
            "licensed MATSim/HBEFA post-processing resources that require "
            "`MATSIM_DECRYPTION_PASSWORD`."
        ),
        "",
        "## Canonical Region Definition",
        "",
    ]
    for edge_id, role in edge_roles.items():
        lines.append(f"- `{edge_id}`: `{role}`")

    lines.extend(
        [
            "",
            "## Main CO2 Decision",
            "",
        ]
    )
    if route_delta:
        lines.append(format_delta_bullet("Route-slice all", route_delta))
    if micro_delta:
        lines.append(format_delta_bullet("Canonical micro-region", micro_delta))
    if core_delta:
        lines.append(format_delta_bullet("Bottleneck core", core_delta))

    lines.extend(
        [
            "",
            "## Protected Variant Diagnostics",
            "",
        ]
    )
    for scope in REGION_ORDER:
        row = summary.get(scope)
        if not row:
            continue
        lines.append(
            f"- `{scope}`: vehicles={row['vehicle_count']}, samples={row['sample_count']}, "
            f"CO2={float(row['CO2_g']):.3f} g, "
            f"mean_speed={float(row['mean_speed_mps']):.3f} m/s, "
            f"idle_share={float(row['idle_sample_share']):.4f}"
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            (
                "- A negative route-slice CO2 delta supports a vehicle-level micro-emission "
                "benefit over the full selected route slice."
            ),
            (
                "- A negative micro-region CO2 delta supports a local bottleneck-region "
                "emission benefit; a positive value means the controller improves some "
                "smoothness or discharge metrics but has not yet earned a micro-emission "
                "benefit claim for the selected real-road region."
            ),
            (
                "- The downstream MATSim B1/B2/B3 step should therefore propagate the measured "
                "SUMO signal, not an assumed benefit. The paper can report preserved, "
                "weakened, amplified, or reversed city-scale effects conditional on this gate."
            ),
            (
                "- Because the current protected v1 setting increases direct CO2 in both the "
                "route-slice and canonical micro-region scopes, a positive real-road AMF claim "
                "requires a controller calibration/comparison pass first. Otherwise B1/B2/B3 "
                "should be framed as propagation of an adverse or ambiguous micro signal."
            ),
            "",
            "## Outputs",
            "",
            "- `canonical_micro_emissions_summary.csv`",
            "- `canonical_micro_emissions_edge_summary.csv`",
            "- `canonical_micro_emissions_timebin_summary.csv`",
            "- `canonical_micro_emissions_delta_vs_human.csv`",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def format_delta_bullet(label: str, row: dict[str, Any]) -> str:
    return (
        f"- {label}: human={float(row['human_CO2_g']):.3f} g, "
        f"protected={float(row['protected_CO2_g']):.3f} g, "
        f"delta={float(row['delta_CO2_g_vs_human']):.3f} g "
        f"({float(row['delta_CO2_pct_vs_human']):.3f}%), "
        f"decision=`{row['micro_emissions_decision']}`"
    )


def find_delta(delta_rows: list[dict[str, Any]], scope: str) -> dict[str, Any] | None:
    for row in delta_rows:
        if row["scope"] == scope:
            return row
    return None


def ordered_summary_row(row: dict[str, Any]) -> dict[str, Any]:
    keys = [
        "variant",
        "scope",
        "vehicle_count",
        "sample_count",
        "CO2_g",
        "CO2_g_per_vehicle",
        "CO2_g_per_sample",
        "CO2_mg",
        "CO_g",
        "HC_g",
        "NOx_g",
        "PMx_g",
        "fuel_sum_raw",
        "electricity_sum_raw",
        "mean_speed_mps",
        "mean_waiting_attr_s",
        "idle_sample_share",
        "source_emissions_xml",
    ]
    return order_keys(row, keys)


def ordered_edge_row(row: dict[str, Any]) -> dict[str, Any]:
    keys = [
        "variant",
        "edge_id",
        "canonical_interface_role",
        "vehicle_count",
        "sample_count",
        "CO2_g",
        "CO2_g_per_vehicle",
        "CO_g",
        "HC_g",
        "NOx_g",
        "PMx_g",
        "mean_speed_mps",
        "idle_sample_share",
    ]
    return order_keys(row, keys)


def ordered_timebin_row(row: dict[str, Any]) -> dict[str, Any]:
    keys = [
        "variant",
        "scope",
        "time_bin_start_s",
        "time_bin_end_s",
        "vehicle_count",
        "sample_count",
        "CO2_g",
        "CO_g",
        "HC_g",
        "NOx_g",
        "PMx_g",
        "mean_speed_mps",
        "idle_sample_share",
    ]
    return order_keys(row, keys)


def ordered_delta_row(row: dict[str, Any]) -> dict[str, Any]:
    keys = [
        "variant",
        "baseline_variant",
        "scope",
        "human_CO2_g",
        "protected_CO2_g",
        "delta_CO2_g_vs_human",
        "delta_CO2_pct_vs_human",
        "micro_emissions_decision",
        "delta_vehicle_count_vs_human",
        "delta_sample_count_vs_human",
        "delta_mean_speed_mps_vs_human",
        "delta_idle_sample_share_vs_human",
        "delta_CO_g_vs_human",
        "delta_CO_pct_vs_human",
        "delta_HC_g_vs_human",
        "delta_HC_pct_vs_human",
        "delta_NOx_g_vs_human",
        "delta_NOx_pct_vs_human",
        "delta_PMx_g_vs_human",
        "delta_PMx_pct_vs_human",
    ]
    return order_keys(row, keys)


def order_keys(row: dict[str, Any], preferred: list[str]) -> dict[str, Any]:
    ordered = {key: row.get(key, "") for key in preferred if key in row}
    for key, value in row.items():
        if key not in ordered:
            ordered[key] = value
    return ordered


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def parse_float(value: str | None, default: float) -> float:
    if value is None or value == "":
        return default
    return float(value)


def safe_div(numerator: float, denominator: float) -> float:
    if denominator == 0.0:
        return 0.0
    return numerator / denominator


if __name__ == "__main__":
    main()
