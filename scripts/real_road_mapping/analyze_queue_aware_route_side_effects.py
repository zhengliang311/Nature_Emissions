from __future__ import annotations

import argparse
import csv
import math
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RUN_DIR = (
    ROOT
    / "05_experiment_runs"
    / "phase3_real_road_literature_eco_controllers_queue_refine_penetration_p025_v1"
)
DEFAULT_STRATEGY = "queue_aware_eco_approach"
DEFAULT_BASELINE = "human_baseline"
POLLUTANT_FIELDS = ("CO2", "CO", "HC", "NOx", "PMx")
ROLE_SCOPES = (
    "route_slice_all",
    "micro_region_all_edges",
    "upstream_approach",
    "bottleneck_core",
    "downstream_context",
    "other_route_slice",
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Diagnose where a queue-aware controller's route-slice CO2 side effect comes from, "
            "using SUMO emission-output samples aggregated by edge role and time bin."
        )
    )
    parser.add_argument("--run-dir", type=Path, default=DEFAULT_RUN_DIR)
    parser.add_argument("--strategy", default=DEFAULT_STRATEGY)
    parser.add_argument("--baseline", default=DEFAULT_BASELINE)
    parser.add_argument("--time-bin-seconds", type=int, default=300)
    parser.add_argument("--top-n", type=int, default=20)
    args = parser.parse_args()

    run_dir = args.run_dir
    output_dir = run_dir / "route_side_effect_diagnostics"
    output_dir.mkdir(parents=True, exist_ok=True)

    edge_roles = load_edge_roles(run_dir / "summary" / "literature_eco_controller_cluster_definition.csv")
    if not edge_roles:
        raise SystemExit(f"No edge-role definition found under {run_dir}")

    baseline_emissions = run_dir / "outputs" / args.baseline / "emissions.xml"
    strategy_emissions = run_dir / "outputs" / args.strategy / "emissions.xml"
    for path in (baseline_emissions, strategy_emissions):
        if not path.exists():
            raise SystemExit(f"Missing emissions.xml: {path}")

    baseline = parse_emissions(baseline_emissions, edge_roles, args.time_bin_seconds)
    strategy = parse_emissions(strategy_emissions, edge_roles, args.time_bin_seconds)

    role_rows = build_delta_rows(
        baseline["roles"],
        strategy["roles"],
        key_fields=("scope",),
        route_delta_g=None,
    )
    route_delta = next(row for row in role_rows if row["scope"] == "route_slice_all")
    route_delta_g = fnum(route_delta["delta_CO2_g_vs_baseline"])
    role_rows = add_route_contribution(role_rows, route_delta_g)

    timebin_rows = build_delta_rows(
        baseline["role_timebins"],
        strategy["role_timebins"],
        key_fields=("scope", "time_bin_start_s", "time_bin_end_s"),
        route_delta_g=route_delta_g,
    )
    edge_rows = build_delta_rows(
        baseline["edges"],
        strategy["edges"],
        key_fields=("edge_id", "edge_role"),
        route_delta_g=route_delta_g,
    )

    edge_timebin_rows = build_delta_rows(
        baseline["edge_timebins"],
        strategy["edge_timebins"],
        key_fields=("edge_id", "edge_role", "time_bin_start_s", "time_bin_end_s"),
        route_delta_g=route_delta_g,
    )

    top_positive_edges = top_rows(edge_rows, "delta_CO2_g_vs_baseline", args.top_n, reverse=True)
    top_negative_edges = top_rows(edge_rows, "delta_CO2_g_vs_baseline", args.top_n, reverse=False)
    top_positive_timebins = top_rows(timebin_rows, "delta_CO2_g_vs_baseline", args.top_n, reverse=True)
    top_positive_edge_timebins = top_rows(edge_timebin_rows, "delta_CO2_g_vs_baseline", args.top_n, reverse=True)

    write_csv(output_dir / "queue_aware_route_side_effect_role_summary.csv", role_rows)
    write_csv(output_dir / "queue_aware_route_side_effect_role_timebins.csv", timebin_rows)
    write_csv(output_dir / "queue_aware_route_side_effect_edge_summary.csv", edge_rows)
    write_csv(output_dir / "queue_aware_route_side_effect_edge_timebins.csv", edge_timebin_rows)
    write_csv(output_dir / "queue_aware_route_side_effect_top_positive_edges.csv", top_positive_edges)
    write_csv(output_dir / "queue_aware_route_side_effect_top_negative_edges.csv", top_negative_edges)
    write_csv(output_dir / "queue_aware_route_side_effect_top_positive_timebins.csv", top_positive_timebins)
    write_csv(output_dir / "queue_aware_route_side_effect_top_positive_edge_timebins.csv", top_positive_edge_timebins)

    write_report(
        output_dir / "QUEUE_AWARE_ROUTE_SIDE_EFFECT_DIAGNOSTIC_REPORT.md",
        args=args,
        edge_roles=edge_roles,
        role_rows=role_rows,
        top_positive_edges=top_positive_edges,
        top_negative_edges=top_negative_edges,
        top_positive_timebins=top_positive_timebins,
        top_positive_edge_timebins=top_positive_edge_timebins,
    )

    micro = find_row(role_rows, "scope", "micro_region_all_edges")
    other = find_row(role_rows, "scope", "other_route_slice")
    print(f"wrote={output_dir / 'QUEUE_AWARE_ROUTE_SIDE_EFFECT_DIAGNOSTIC_REPORT.md'}")
    print(
        "route_delta_CO2="
        f"{route_delta_g:+.3f} g; "
        f"micro_delta={fnum(micro['delta_CO2_g_vs_baseline']):+.3f} g; "
        f"other_route_delta={fnum(other['delta_CO2_g_vs_baseline']):+.3f} g"
    )


def parse_emissions(
    emissions_path: Path,
    edge_roles: dict[str, str],
    time_bin_seconds: int,
) -> dict[str, dict[tuple[Any, ...], dict[str, Any]]]:
    roles: dict[tuple[Any, ...], dict[str, Any]] = defaultdict(new_stats)
    role_timebins: dict[tuple[Any, ...], dict[str, Any]] = defaultdict(new_stats)
    edges: dict[tuple[Any, ...], dict[str, Any]] = defaultdict(new_stats)
    edge_timebins: dict[tuple[Any, ...], dict[str, Any]] = defaultdict(new_stats)

    current_time = 0.0
    for event, elem in ET.iterparse(emissions_path, events=("start", "end")):
        if event == "start" and elem.tag == "timestep":
            current_time = parse_float(elem.attrib.get("time"), 0.0)
            continue
        if event != "end" or elem.tag != "vehicle":
            continue

        edge_id = edge_from_lane(elem.attrib.get("lane", ""))
        edge_role = role_for_edge(edge_id, edge_roles)
        bin_start = int(current_time // time_bin_seconds) * time_bin_seconds
        bin_end = bin_start + time_bin_seconds

        scopes = ["route_slice_all"]
        if edge_role != "other_route_slice":
            scopes.append("micro_region_all_edges")
        scopes.append(edge_role)

        for scope in scopes:
            update_stats(roles[(scope,)], elem.attrib)
            update_stats(role_timebins[(scope, bin_start, bin_end)], elem.attrib)

        update_stats(edges[(edge_id, edge_role)], elem.attrib)
        update_stats(edge_timebins[(edge_id, edge_role, bin_start, bin_end)], elem.attrib)

        elem.clear()

    return {
        "roles": roles,
        "role_timebins": role_timebins,
        "edges": edges,
        "edge_timebins": edge_timebins,
    }


def role_for_edge(edge_id: str, edge_roles: dict[str, str]) -> str:
    role = edge_roles.get(edge_id)
    if role == "upstream":
        return "upstream_approach"
    if role == "cluster":
        return "bottleneck_core"
    if role == "downstream":
        return "downstream_context"
    return "other_route_slice"


def load_edge_roles(path: Path) -> dict[str, str]:
    edge_roles: dict[str, str] = {}
    for row in read_csv(path):
        edge_id = row.get("sumo_edge_id") or row.get("edge_id")
        role = row.get("control_role") or row.get("trace_role") or row.get("canonical_interface_role")
        if edge_id and role:
            edge_roles[edge_id] = normalize_role(role)
    return edge_roles


def normalize_role(role: str) -> str:
    value = role.strip().lower()
    if value in {"target", "cluster", "bottleneck", "core"}:
        return "cluster"
    if "upstream" in value:
        return "upstream"
    if "downstream" in value:
        return "downstream"
    return value


def new_stats() -> dict[str, Any]:
    stats: dict[str, Any] = {
        "sample_count": 0,
        "vehicle_ids": set(),
        "speed_sum_mps": 0.0,
        "waiting_attr_sum_s": 0.0,
        "idle_sample_count": 0,
    }
    for field in POLLUTANT_FIELDS:
        stats[f"{field}_mg"] = 0.0
    return stats


def update_stats(stats: dict[str, Any], attrs: dict[str, str]) -> None:
    stats["sample_count"] += 1
    vehicle_id = attrs.get("id")
    if vehicle_id:
        stats["vehicle_ids"].add(vehicle_id)
    speed = parse_float(attrs.get("speed"), 0.0)
    waiting = parse_float(attrs.get("waiting"), 0.0)
    stats["speed_sum_mps"] += speed
    stats["waiting_attr_sum_s"] += waiting
    if speed <= 0.1:
        stats["idle_sample_count"] += 1
    for field in POLLUTANT_FIELDS:
        stats[f"{field}_mg"] += parse_float(attrs.get(field), 0.0)


def finalize_stats(stats: dict[str, Any]) -> dict[str, Any]:
    sample_count = int(stats["sample_count"])
    vehicle_count = len(stats["vehicle_ids"])
    row: dict[str, Any] = {
        "sample_count": sample_count,
        "vehicle_count": vehicle_count,
        "mean_speed_mps": safe_div(stats["speed_sum_mps"], sample_count),
        "mean_waiting_attr_s": safe_div(stats["waiting_attr_sum_s"], sample_count),
        "idle_sample_share": safe_div(stats["idle_sample_count"], sample_count),
    }
    for field in POLLUTANT_FIELDS:
        row[f"{field}_g"] = stats[f"{field}_mg"] / 1000.0
    row["CO2_g_per_vehicle"] = safe_div(row["CO2_g"], vehicle_count)
    row["CO2_g_per_sample"] = safe_div(row["CO2_g"], sample_count)
    return row


def build_delta_rows(
    baseline: dict[tuple[Any, ...], dict[str, Any]],
    strategy: dict[tuple[Any, ...], dict[str, Any]],
    key_fields: tuple[str, ...],
    route_delta_g: float | None,
) -> list[dict[str, Any]]:
    keys = sorted(set(baseline) | set(strategy))
    rows: list[dict[str, Any]] = []
    for key in keys:
        b = finalize_stats(baseline.get(key, new_stats()))
        s = finalize_stats(strategy.get(key, new_stats()))
        row = {field: key[index] for index, field in enumerate(key_fields)}
        row.update(
            {
                "baseline_CO2_g": fmt(b["CO2_g"]),
                "strategy_CO2_g": fmt(s["CO2_g"]),
                "delta_CO2_g_vs_baseline": fmt(s["CO2_g"] - b["CO2_g"]),
                "delta_CO2_pct_vs_baseline": fmt(safe_div(s["CO2_g"] - b["CO2_g"], b["CO2_g"]) * 100.0),
                "route_delta_contribution_pct": fmt(
                    safe_div(s["CO2_g"] - b["CO2_g"], route_delta_g) * 100.0
                    if route_delta_g is not None
                    else math.nan
                ),
                "baseline_vehicle_count": b["vehicle_count"],
                "strategy_vehicle_count": s["vehicle_count"],
                "delta_vehicle_count": s["vehicle_count"] - b["vehicle_count"],
                "baseline_sample_count": b["sample_count"],
                "strategy_sample_count": s["sample_count"],
                "delta_sample_count": s["sample_count"] - b["sample_count"],
                "baseline_mean_speed_mps": fmt(b["mean_speed_mps"]),
                "strategy_mean_speed_mps": fmt(s["mean_speed_mps"]),
                "delta_mean_speed_mps": fmt(s["mean_speed_mps"] - b["mean_speed_mps"]),
                "baseline_idle_share": fmt(b["idle_sample_share"]),
                "strategy_idle_share": fmt(s["idle_sample_share"]),
                "delta_idle_share": fmt(s["idle_sample_share"] - b["idle_sample_share"]),
                "baseline_CO2_g_per_sample": fmt(b["CO2_g_per_sample"]),
                "strategy_CO2_g_per_sample": fmt(s["CO2_g_per_sample"]),
                "delta_CO2_g_per_sample": fmt(s["CO2_g_per_sample"] - b["CO2_g_per_sample"]),
            }
        )
        rows.append(row)
    return rows


def add_route_contribution(rows: list[dict[str, Any]], route_delta_g: float) -> list[dict[str, Any]]:
    for row in rows:
        row["route_delta_contribution_pct"] = fmt(
            safe_div(fnum(row["delta_CO2_g_vs_baseline"]), route_delta_g) * 100.0
        )
    return rows


def top_rows(rows: list[dict[str, Any]], field: str, count: int, reverse: bool) -> list[dict[str, Any]]:
    candidates = [row for row in rows if math.isfinite(fnum(row.get(field, "")))]
    return sorted(candidates, key=lambda row: fnum(row[field]), reverse=reverse)[:count]


def write_report(
    path: Path,
    args: argparse.Namespace,
    edge_roles: dict[str, str],
    role_rows: list[dict[str, Any]],
    top_positive_edges: list[dict[str, Any]],
    top_negative_edges: list[dict[str, Any]],
    top_positive_timebins: list[dict[str, Any]],
    top_positive_edge_timebins: list[dict[str, Any]],
) -> None:
    route = find_row(role_rows, "scope", "route_slice_all")
    micro = find_row(role_rows, "scope", "micro_region_all_edges")
    upstream = find_row(role_rows, "scope", "upstream_approach")
    core = find_row(role_rows, "scope", "bottleneck_core")
    downstream = find_row(role_rows, "scope", "downstream_context")
    other = find_row(role_rows, "scope", "other_route_slice")

    lines = [
        "# Queue-Aware Route-Side-Effect Diagnostic Report",
        "",
        "## Purpose",
        "",
        (
            "Diagnose why the literature-aligned queue-aware controller can reduce direct "
            "CO2 inside the canonical micro-region while still increasing CO2 over the "
            "full selected SUMO route slice."
        ),
        "",
        "## Setup",
        "",
        f"- Run directory: `{relative(args.run_dir)}`",
        f"- Baseline: `{args.baseline}`",
        f"- Strategy: `{args.strategy}`",
        f"- Time bin: `{args.time_bin_seconds} s`",
        "- Source: SUMO `--emission-output`, HBEFA3/PC_G_EU4 route copy, 1 s emission samples.",
        "",
        "## Role Definition",
        "",
    ]
    for edge, role in edge_roles.items():
        lines.append(f"- `{edge}`: `{role_for_edge(edge, edge_roles)}`")

    lines.extend(
        [
            "",
            "## CO2 Decomposition",
            "",
            "| Scope | Baseline CO2 | Strategy CO2 | Delta | Delta pct | Contribution to route delta |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for row in [route, micro, upstream, core, downstream, other]:
        if row:
            lines.append(
                f"| `{row['scope']}` | {float(row['baseline_CO2_g']):.3f} g | "
                f"{float(row['strategy_CO2_g']):.3f} g | "
                f"{float(row['delta_CO2_g_vs_baseline']):+.3f} g | "
                f"{float(row['delta_CO2_pct_vs_baseline']):+.3f}% | "
                f"{float(row['route_delta_contribution_pct']):+.1f}% |"
            )

    lines.extend(
        [
            "",
            "## Main Finding",
            "",
            (
                f"- The full route-slice delta is `{float(route['delta_CO2_g_vs_baseline']):+.3f} g` "
                f"(`{float(route['delta_CO2_pct_vs_baseline']):+.3f}%`)."
            ),
            (
                f"- The micro-region delta is `{float(micro['delta_CO2_g_vs_baseline']):+.3f} g` "
                f"(`{float(micro['delta_CO2_pct_vs_baseline']):+.3f}%`), so the treated "
                "upstream/core/downstream region is not the source of the positive route-slice sign."
            ),
            (
                f"- The non-micro-region route-slice remainder contributes "
                f"`{float(other['delta_CO2_g_vs_baseline']):+.3f} g`, equal to "
                f"`{float(other['route_delta_contribution_pct']):+.1f}%` of the net positive route delta."
            ),
            "",
            (
                "Interpretation: the current queue-aware controller creates a local micro-region "
                "benefit but also changes route-slice operating conditions outside the treated "
                "edge set. This is a route-side-effect boundary, not a clean positive input for "
                "MATSim AMF propagation."
            ),
            "",
            "## Largest Positive Edge Contributions",
            "",
            "| Edge | Role | Delta CO2 | Contribution | Delta samples | Delta idle share |",
            "|---|---|---:|---:|---:|---:|",
        ]
    )
    for row in top_positive_edges[:10]:
        lines.append(edge_row_md(row))

    lines.extend(
        [
            "",
            "## Largest Negative Edge Contributions",
            "",
            "| Edge | Role | Delta CO2 | Contribution | Delta samples | Delta idle share |",
            "|---|---|---:|---:|---:|---:|",
        ]
    )
    for row in top_negative_edges[:10]:
        lines.append(edge_row_md(row))

    lines.extend(
        [
            "",
            "## Largest Positive Role-Time Bins",
            "",
            "| Scope | Time bin | Delta CO2 | Contribution | Delta samples |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for row in top_positive_timebins[:10]:
        lines.append(
            f"| `{row['scope']}` | {row['time_bin_start_s']}-{row['time_bin_end_s']} s | "
            f"{float(row['delta_CO2_g_vs_baseline']):+.3f} g | "
            f"{float(row['route_delta_contribution_pct']):+.1f}% | "
            f"{int(row['delta_sample_count'])} |"
        )

    lines.extend(
        [
            "",
            "## Largest Positive Edge-Time Bins",
            "",
            "| Edge | Role | Time bin | Delta CO2 | Contribution | Delta samples |",
            "|---|---|---:|---:|---:|---:|",
        ]
    )
    for row in top_positive_edge_timebins[:10]:
        lines.append(
            f"| `{row['edge_id']}` | `{row['edge_role']}` | "
            f"{row['time_bin_start_s']}-{row['time_bin_end_s']} s | "
            f"{float(row['delta_CO2_g_vs_baseline']):+.3f} g | "
            f"{float(row['route_delta_contribution_pct']):+.1f}% | "
            f"{int(row['delta_sample_count'])} |"
        )

    lines.extend(
        [
            "",
            "## Next Step",
            "",
            (
                "The next controller-development step should not be a larger global parameter sweep. "
                "It should inspect the top positive `other_route_slice` edges and time bins, then "
                "restrict upstream command eligibility or add edge/time-bin side-effect guards so that "
                "micro-region gains are not offset by route-slice operating penalties."
            ),
            "",
            "## Outputs",
            "",
            "- `queue_aware_route_side_effect_role_summary.csv`",
            "- `queue_aware_route_side_effect_role_timebins.csv`",
            "- `queue_aware_route_side_effect_edge_summary.csv`",
            "- `queue_aware_route_side_effect_edge_timebins.csv`",
            "- `queue_aware_route_side_effect_top_positive_edges.csv`",
            "- `queue_aware_route_side_effect_top_negative_edges.csv`",
            "- `queue_aware_route_side_effect_top_positive_timebins.csv`",
            "- `queue_aware_route_side_effect_top_positive_edge_timebins.csv`",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def edge_row_md(row: dict[str, Any]) -> str:
    return (
        f"| `{row['edge_id']}` | `{row['edge_role']}` | "
        f"{float(row['delta_CO2_g_vs_baseline']):+.3f} g | "
        f"{float(row['route_delta_contribution_pct']):+.1f}% | "
        f"{int(row['delta_sample_count'])} | "
        f"{float(row['delta_idle_share']):+.4f} |"
    )


def find_row(rows: list[dict[str, Any]], key: str, value: str) -> dict[str, Any]:
    for row in rows:
        if row.get(key) == value:
            return row
    raise KeyError(value)


def edge_from_lane(lane_id: str) -> str:
    if "_" not in lane_id:
        return lane_id
    edge_id, lane_index = lane_id.rsplit("_", 1)
    if lane_index.isdigit():
        return edge_id
    return lane_id


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def parse_float(value: str | None, default: float = math.nan) -> float:
    if value is None or value == "":
        return default
    try:
        return float(value)
    except ValueError:
        return default


def safe_div(numerator: float, denominator: float) -> float:
    if denominator == 0 or not math.isfinite(denominator):
        return 0.0
    return numerator / denominator


def fnum(value: Any) -> float:
    return parse_float(str(value), math.nan)


def fmt(value: float) -> str:
    if not math.isfinite(value):
        return ""
    return f"{value:.6f}"


def relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


if __name__ == "__main__":
    main()
