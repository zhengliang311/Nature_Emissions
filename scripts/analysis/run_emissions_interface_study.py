"""Run the four paired 60333313 accounting checks on the analysis server."""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "real_road_mapping"))
import run_real_road_hybrid_strategy_gate as hybrid
import run_real_road_sumo_smoke as smoke


STRATEGIES = ("human_baseline", "trip_wide_mild_eco_weaker")
SCOPES = ("micro", "outside", "whole")


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def network_ownership(path: Path) -> tuple[dict[str, str], dict[str, set[str]]]:
    lane_edges: dict[str, str] = {}
    connections: list[tuple[str, str, str]] = []
    for event, elem in ET.iterparse(path, events=("end",)):
        if elem.tag == "edge":
            for lane in elem.findall("lane"):
                lane_edges[lane.attrib["id"]] = elem.attrib["id"]
            elem.clear()
        elif elem.tag == "connection":
            if elem.get("via"):
                connections.append((elem.attrib["from"], elem.get("fromLane", "0"), elem.attrib["via"]))
            elem.clear()
    owners: dict[str, set[str]] = defaultdict(set)
    for from_edge, _, via in connections:
        if not from_edge.startswith(":"):
            owners[via].add(from_edge)
    # Additional internal links inherit the external approach of their preceding lane.
    changed = True
    while changed:
        changed = False
        for from_edge, from_lane, via in connections:
            if not from_edge.startswith(":"):
                continue
            source = owners.get(f"{from_edge}_{from_lane}", set())
            before = len(owners[via])
            owners[via].update(source)
            changed |= len(owners[via]) != before
    return lane_edges, owners


def new_stats() -> dict:
    return {"CO2_mg": 0.0, "samples": 0, "vehicle_seconds": 0.0,
            "distance_from_speed_m": 0.0, "idle_vehicle_seconds": 0.0, "vehicles": set()}


def emissions_ledger(path: Path, micro_edges: set[str], lane_edges: dict[str, str],
                     owners: dict[str, set[str]], step_s: float) -> tuple[dict, list[dict], dict]:
    stats = {scope: new_stats() for scope in SCOPES}
    vehicle_mass: dict[str, dict[str, float]] = defaultdict(lambda: dict.fromkeys(SCOPES, 0.0))
    unknown_lanes: set[str] = set()
    unresolved_internal: set[str] = set()
    mixed_internal: set[str] = set()
    internal_mg = 0.0
    times: list[float] = []
    parser = ET.iterparse(path, events=("start", "end"))
    _, root = next(parser)
    for event, elem in parser:
        if event != "end" or elem.tag != "timestep":
            continue
        times.append(float(elem.attrib["time"]))
        for vehicle in elem:
            attrs = vehicle.attrib
            lane = attrs["lane"]
            edge = lane_edges.get(lane)
            if edge is None:
                unknown_lanes.add(lane)
            in_micro = edge in micro_edges
            if edge and edge.startswith(":"):
                internal_mg += float(attrs["CO2"])
                approaches = owners.get(lane, set())
                if not approaches:
                    unresolved_internal.add(lane)
                elif len({owner in micro_edges for owner in approaches}) > 1:
                    mixed_internal.add(lane)
                else:
                    in_micro = next(iter(approaches)) in micro_edges
            scope = "micro" if in_micro else "outside"
            mass_mg = float(attrs["CO2"])
            vehicle_id = attrs["id"]
            speed = float(attrs["speed"])
            for selected in (scope, "whole"):
                group = stats[selected]
                group["CO2_mg"] += mass_mg
                group["samples"] += 1
                group["vehicle_seconds"] += step_s
                group["distance_from_speed_m"] += speed * step_s
                group["idle_vehicle_seconds"] += step_s if speed <= 0.1 else 0.0
                group["vehicles"].add(vehicle_id)
                vehicle_mass[vehicle_id][selected] += mass_mg
        elem.clear()
        root.clear()
    periods = [right-left for left, right in zip(times, times[1:])]
    diagnostics = {
        "unknown_lanes": sorted(unknown_lanes),
        "unresolved_internal_lanes": sorted(unresolved_internal),
        "mixed_ownership_internal_lanes": sorted(mixed_internal),
        "all_internal_CO2_kg": internal_mg / 1e6,
        "output_period_matches_step": bool(periods) and all(abs(p-step_s) < 1e-6 for p in periods),
    }
    rows = [{"vehicle_id": key, **{f"{scope}_CO2_kg": values[scope]/1e6 for scope in SCOPES}}
            for key, values in sorted(vehicle_mass.items())]
    return stats, rows, diagnostics


def trip_inventory(path: Path) -> tuple[dict, dict[str, float]]:
    totals = {"trip_count": 0, "completed_count": 0, "unfinished_count": 0,
              "vaporized_count": 0, "missing_emissions_count": 0,
              "trip_CO2_mg": 0.0, "route_length_m": 0.0}
    masses: dict[str, float] = {}
    for event, elem in ET.iterparse(path, events=("end",)):
        if elem.tag != "tripinfo":
            continue
        totals["trip_count"] += 1
        completed = float(elem.get("arrival", "-1")) >= 0
        totals["completed_count" if completed else "unfinished_count"] += 1
        totals["vaporized_count"] += elem.get("vaporized", "") not in ("", "false", "0")
        totals["route_length_m"] += float(elem.get("routeLength", "0"))
        emission = elem.find("emissions")
        if emission is None:
            totals["missing_emissions_count"] += 1
        else:
            mass = float(emission.attrib["CO2_abs"])
            masses[elem.attrib["id"]] = mass
            totals["trip_CO2_mg"] += mass
        elem.clear()
    return totals, masses


def summarize(output: Path, conditions: list[dict], micro_edges: set[str],
              lane_edges: dict[str, str], owners: dict[str, set[str]]) -> list[dict]:
    rows = []
    region_rows = []
    all_vehicle_rows = []
    diagnostics = {}
    for condition in conditions:
        run_dir = Path(condition["run_dir"])
        stats, vehicles, diagnostic = emissions_ledger(
            run_dir / "outputs" / condition["strategy"] / "emissions.xml",
            micro_edges, lane_edges, owners, 1.0,
        )
        trips, trip_masses = trip_inventory(run_dir / "outputs" / condition["strategy"] / "tripinfo.xml")
        final = ET.parse(run_dir / "outputs" / condition["strategy"] / "summary.xml").getroot().findall("step")[-1].attrib
        closure = stats["whole"]["CO2_mg"] - stats["micro"]["CO2_mg"] - stats["outside"]["CO2_mg"]
        accumulated_error = stats["whole"]["CO2_mg"] - trips["trip_CO2_mg"]
        # Both outputs use six decimals; this bound covers independent decimal rounding.
        rounding_bound_mg = (stats["whole"]["samples"] + trips["trip_count"]) * 0.5e-6 + 1e-3
        sample_masses = {r["vehicle_id"]: r["whole_CO2_kg"] * 1e6 for r in vehicles}
        vehicle_errors = [abs(sample_masses[key]-trip_masses[key]) for key in sample_masses.keys() & trip_masses.keys()]
        row = {
            "seed": condition["seed"], "strategy": condition["strategy"],
            "expected_vehicle_count": condition["expected_vehicle_count"],
            "observed_vehicle_count": len(stats["whole"]["vehicles"]),
            **trips, "whole_CO2_kg": stats["whole"]["CO2_mg"]/1e6,
            "micro_CO2_kg": stats["micro"]["CO2_mg"]/1e6,
            "outside_CO2_kg": stats["outside"]["CO2_mg"]/1e6,
            "partition_closure_mg": closure,
            "cumulative_difference_mg": accumulated_error,
            "cumulative_rounding_bound_mg": rounding_bound_mg,
            "max_vehicle_cumulative_difference_mg": max(vehicle_errors, default=0.0),
            "vehicle_id_mismatch_count": len(sample_masses.keys() ^ trip_masses.keys()),
            "partition_closed": abs(closure) < 1e-3,
            "cumulative_agrees": abs(accumulated_error) <= rounding_bound_mg,
            "all_expected_vehicles_completed": trips["completed_count"] == condition["expected_vehicle_count"],
            "final_running": int(final.get("running", "0")),
            "final_waiting": int(final.get("waiting", "0")),
            "final_teleports": int(final.get("teleports", "0")),
            "final_collisions": int(final.get("collisions", "0")),
            "spatial_ownership_resolved": not any(diagnostic[k] for k in (
                "unknown_lanes", "unresolved_internal_lanes", "mixed_ownership_internal_lanes")),
            "output_period_matches_step": diagnostic["output_period_matches_step"],
        }
        rows.append(row)
        diagnostics[f"{condition['seed']}_{condition['strategy']}"] = diagnostic
        for scope in SCOPES:
            group = stats[scope]
            region_rows.append({"seed": condition["seed"], "strategy": condition["strategy"],
                                "scope": scope, **{k: v for k, v in group.items() if k != "vehicles"},
                                "CO2_kg": group["CO2_mg"]/1e6, "vehicle_count": len(group["vehicles"])})
        for vehicle in vehicles:
            total = vehicle["whole_CO2_kg"] * 1e6
            trip_mass = trip_masses.get(vehicle["vehicle_id"])
            all_vehicle_rows.append({"seed": condition["seed"], "strategy": condition["strategy"],
                                     **vehicle, "trip_CO2_kg": trip_mass/1e6 if trip_mass is not None else "",
                                     "cumulative_difference_mg": total-trip_mass if trip_mass is not None else ""})
    write_csv(output / "accounting_checks.csv", rows)
    write_csv(output / "regional_mass_ledger.csv", region_rows)
    write_csv(output / "vehicle_mass_ledger.csv", all_vehicle_rows)
    (output / "spatial_diagnostics.json").write_text(json.dumps(diagnostics, indent=2), encoding="utf-8")
    delta_rows = []
    for seed in sorted({row["seed"] for row in rows}):
        paired = {row["strategy"]: row for row in rows if row["seed"] == seed}
        human, mild = (paired[key] for key in STRATEGIES)
        for scope in SCOPES:
            baseline = human[f"{scope}_CO2_kg"]
            delta = mild[f"{scope}_CO2_kg"] - baseline
            delta_rows.append({"seed": seed, "scope": scope, "human_CO2_kg": baseline,
                               "mild_CO2_kg": mild[f"{scope}_CO2_kg"], "delta_CO2_kg": delta,
                               "delta_pct": 100*delta/baseline if baseline else ""})
    write_csv(output / "paired_mass_differences.csv", delta_rows)
    lines = ["# Emissions accounting interface study", "",
             "Fixed-route 60333313 method check, not a city benefit estimate.", "",
             "Micro scope includes the listed external edges and internal connections owned by their external approach. "
             "Each sampled activity belongs to exactly one micro/outside compartment. "
             "CO2 output is step-scaled at every 1 s step; accumulated trip emissions are independently compared.", "",
             "| Seed | Strategy | Whole kg CO2 | Micro kg CO2 | Completed / expected | Partition | Cumulative |",
             "|---|---|---:|---:|---|---|---|"]
    lines.extend(f"| {r['seed']} | {r['strategy']} | {r['whole_CO2_kg']:.6f} | {r['micro_CO2_kg']:.6f} | "
                 f"{r['completed_count']}/{r['expected_vehicle_count']} | {r['partition_closed']} | {r['cumulative_agrees']} |"
                 for r in rows)
    lines += ["", "## Limitations", "",
              "These four runs test accounting. The source slice omits unrelated background traffic. "
              "Regional distance from speed integration is an activity approximation; trip routeLength is retained separately. "
              "Inter-model traffic and emissions bridging remains a separate comparison. "
              "Safety incidents, missing demand and unresolved spatial ownership are listed in the machine-readable checks.", ""]
    (output / "ACCOUNTING_INTERFACE_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--net-file", type=Path, required=True)
    parser.add_argument("--sumo-binary", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--seeds", default="1001,1002")
    parser.add_argument("--summarize-only", action="store_true")
    args = parser.parse_args()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    source = args.input_dir / "inputs" / "selected_cluster_human_routes.rou.xml"
    _, _, roles = smoke.read_role_aware_cluster_definition(args.input_dir / "cluster_definition.csv")
    lane_edges, owners = network_ownership(args.net_file)
    if args.summarize_only:
        conditions = json.loads((output / "run_manifest.json").read_text(encoding="utf-8"))
    else:
        conditions = []
        for seed in (int(value) for value in args.seeds.split(",")):
            for strategy in STRATEGIES:
                run_dir = output / f"seed_{seed}" / strategy
                route = run_dir / "routes" / "fixed_routes.rou.xml"
                assigned = hybrid.write_mixed_route(source, route, hybrid.STRATEGY_SPECS[strategy], 1.0, seed,
                                                   "accounting_interface_60333313")
                write_csv(run_dir / "equipment_assignment.csv", assigned)
                config = smoke.write_sumo_config(strategy, args.net_file, route, run_dir, 54000, 61200, 60, seed)
                command = smoke.build_sumo_command(args.sumo_binary, config,
                    run_dir / "outputs" / strategy / "fcd.xml", 54000, 1.0,
                    run_dir / "outputs" / strategy / "emissions.xml", 1.0)
                command += ["--step-length", "1", "--precision", "6", "--emission-output.precision", "6",
                            "--tripinfo-output.write-unfinished", "true"]
                started = time.monotonic()
                with (run_dir / "logs" / "simulation.log").open("w", encoding="utf-8") as handle:
                    result = subprocess.run(command, stdout=handle, stderr=subprocess.STDOUT, check=False)
                condition = {"seed": seed, "strategy": strategy, "run_dir": str(run_dir),
                             "expected_vehicle_count": len(assigned), "command": command,
                             "exit_code": result.returncode, "elapsed_s": time.monotonic()-started}
                conditions.append(condition)
                (output / "run_manifest.json").write_text(json.dumps(conditions, indent=2), encoding="utf-8")
                print(json.dumps({k: v for k, v in condition.items() if k != "command"}), flush=True)
                if result.returncode:
                    raise RuntimeError(f"SUMO failed; inspect {run_dir / 'logs' / 'simulation.log'}")
    rows = summarize(output, conditions, set(roles), lane_edges, owners)
    for row in rows:
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
