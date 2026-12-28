#!/usr/bin/env python3
"""Stage 2.1 (Gate 2 / T115): 100%-Scale Corridor SUMO <-> Calibrated Open Berlin MATSim
Dimensionless Outer-Loop Coupling Engine (Portable Multi-Node Version: 311linux / gpu1 / gpu2).

Features:
  - Verified F (R0D0M0), R (R1D0M0), A (R1D1M1) and ALL 8 R/D/M combinations (R0D0M0..R1D1M1)
  - Zero-double-counting micro -> macro dimensionless service perturbation transfer
  - Exact 100%-scale SUMO micro accounting + unified HBEFA4.2 state-dependent MATSim outside accounting
  - Spatial scale partition: Corridor (SUMO 100%) + 3-km Affected Catchment (MATSim) + Rest of Berlin (MATSim)
  - Simultaneous multi-fleet post-evaluation (berlin_2022_official, berlin_2030_bev25, berlin_2035_bev50, bev_only)
  - Kinematic aggregation bias quantification (state-dependent vs constant-average-speed)
  - UBA Germany transit operational CO2 boundary sensitivity (short-run 0 vs long-run 65 g/pkm)
  - Single-corridor AND interacting multi-corridor joint deployment support (--corridor-ids)
"""
from __future__ import annotations

import argparse
import csv
import fcntl
import gzip
import json
import math
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

BEHAVIOR_ALIASES = {
    "F": "R0D0M0",
    "R": "R1D0M0",
    "D": "R0D1M0",
    "M": "R0D0M1",
    "RD": "R1D1M0",
    "RM": "R1D0M1",
    "DM": "R0D1M1",
    "A": "R1D1M1",
}

MULTI_FLEET_PROFILES = ("berlin_2022_official", "berlin_2030_bev25", "berlin_2035_bev50", "bev_only")


class HBEFA42StateAccountant:
    """Fast pre-blended unified HBEFA4.2 outside-region accountant (exact SUMO 1.25.0 emissionsMap)."""

    def __init__(self, map_path: Path, fleet_profile: str, fleet_profiles_dict: dict):
        raw = json.loads(map_path.read_text(encoding="utf-8"))
        self.fleet_profile = fleet_profile
        weights = fleet_profiles_dict[fleet_profile]
        # Pre-blend exact 19-point velocity arrays (0, 2, ..., 36 m/s) for each needed (a, pol)
        self.curves: dict[tuple[str, str], list[float]] = {}
        for pol in ("CO2", "electricity"):
            for a_str in ("0.0", "0.5", "-0.5", "1.5", "-1.5"):
                arr = [0.0] * 19
                for idx in range(19):
                    vkey = f"{idx * 2:.1f},{a_str}"
                    arr[idx] = sum(w * float(raw["classes"][cls]["grid"].get(vkey, {}).get(pol, 0.0)) for w, cls in weights)
                self.curves[(a_str, pol)] = arr
        self.c_idle_co2 = self.curves[("0.0", "CO2")][0]
        self.c_idle_el = self.curves[("0.0", "electricity")][0]
        self.c_cr_co2 = [0.85 * a + 0.075 * b + 0.075 * c for a, b, c in zip(self.curves[("0.0", "CO2")], self.curves[("0.5", "CO2")], self.curves[("-0.5", "CO2")])]
        self.c_sg_dyn_co2 = [0.30 * a + 0.30 * b for a, b in zip(self.curves[("1.5", "CO2")], self.curves[("-1.5", "CO2")])]
        self.c_cr_el = [0.85 * a + 0.075 * b + 0.075 * c for a, b, c in zip(self.curves[("0.0", "electricity")], self.curves[("0.5", "electricity")], self.curves[("-0.5", "electricity")])]
        self.c_sg_dyn_el = [0.30 * a + 0.30 * b for a, b in zip(self.curves[("1.5", "electricity")], self.curves[("-1.5", "electricity")])]
        self.c_const_co2 = self.curves[("0.0", "CO2")]

    @staticmethod
    def _lin(arr: list[float], v: float) -> float:
        if v <= 0.0:
            return arr[0]
        if v >= 36.0:
            return arr[18]
        x = v * 0.5
        i = int(x)
        return arr[i] + (x - i) * (arr[i + 1] - arr[i])

    def link_emissions(
        self,
        count: float,
        length_m: float,
        sum_tt_s: float,
        freespeed_mps: float,
        scale_factor: float,
    ) -> tuple[float, float, float]:
        """Return (state_dependent_co2_kg, constant_speed_co2_kg, state_dependent_elec_kwh)."""
        if count <= 0.0 or sum_tt_s <= 0.0 or length_m <= 0.0:
            return 0.0, 0.0, 0.0
        v_mean = (count * length_m) / sum_tt_s
        if v_mean < 0.5:
            v_mean = 0.5
        elif v_mean > 36.0:
            v_mean = 36.0
        v_free = freespeed_mps if freespeed_mps < 36.0 else 36.0
        if v_free < v_mean:
            v_free = v_mean
        cong = 1.0 - (v_mean / (v_free if v_free > 1.0 else 1.0))
        if cong < 0.0:
            cong = 0.0
        elif cong > 1.0:
            cong = 1.0

        tt_sc = sum_tt_s * scale_factor
        co2_const_mg = tt_sc * self._lin(self.c_const_co2, v_mean)

        w_stopgo = 0.15 + 0.65 * cong
        if w_stopgo > 0.75:
            w_stopgo = 0.75
        w_cruise = 1.0 - w_stopgo
        denom = 1.0 - 0.45 * cong
        v_move = v_mean / (denom if denom > 0.35 else 0.35)
        if v_move > v_free:
            v_move = v_free
        v_dyn = 0.55 * v_move
        if v_dyn < 2.0:
            v_dyn = 2.0

        co2_rate = w_cruise * self._lin(self.c_cr_co2, v_move) + w_stopgo * (0.40 * self.c_idle_co2 + self._lin(self.c_sg_dyn_co2, v_dyn))
        el_rate = w_cruise * self._lin(self.c_cr_el, v_move) + w_stopgo * (0.40 * self.c_idle_el + self._lin(self.c_sg_dyn_el, v_dyn))
        return (tt_sc * co2_rate) * 1e-6, co2_const_mg * 1e-6, (tt_sc * el_rate) * 1e-3


def build_catchment_links(net_xml_gz: Path, corridor_link_ids: set[str], radius_m: float = 3000.0) -> set[str]:
    """Identify all MATSim links within radius_m of any corridor link midpoint (excluding corridor links)."""
    nodes: dict[str, tuple[float, float]] = {}
    link_mid: dict[str, tuple[float, float]] = {}
    with gzip.open(net_xml_gz, "rb") as fh:
        for _, elem in ET.iterparse(fh, events=("end",)):
            tag = elem.tag.split("}")[-1]
            if tag == "node":
                nodes[elem.attrib["id"]] = (float(elem.attrib["x"]), float(elem.attrib["y"]))
                elem.clear()
            elif tag == "link":
                lid = elem.attrib["id"]
                p1 = nodes.get(elem.attrib["from"])
                p2 = nodes.get(elem.attrib["to"])
                if p1 and p2:
                    link_mid[lid] = (0.5 * (p1[0] + p2[0]), 0.5 * (p1[1] + p2[1]))
                elem.clear()
    corr_pts = [link_mid[lid] for lid in corridor_link_ids if lid in link_mid]
    if not corr_pts:
        return set()
    cx = sum(p[0] for p in corr_pts) / len(corr_pts)
    cy = sum(p[1] for p in corr_pts) / len(corr_pts)
    r2 = radius_m * radius_m
    catch = set()
    for lid, (x, y) in link_mid.items():
        if lid in corridor_link_ids:
            continue
        if (x - cx) ** 2 + (y - cy) ** 2 <= r2:
            catch.add(lid)
    return catch


def write_network_change_events(
    out_path: Path,
    corridor_changes: list[tuple[list[str], float, float]],
    start_hms: str = "06:30:00",
    end_hms: str = "09:00:00",
) -> None:
    """Write MATSim v2 networkChangeEvents.xml.
    Verified against MATSim bytecode (VariableIntervalTimeVariantAttribute.recalc):
    scaleFactor multiplies the PREVIOUS value, so 1.0/factor at end_hms restores exact base capacity!
    """
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<networkChangeEvents xmlns="http://www.matsim.org/files/dtd" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xsi:schemaLocation="http://www.matsim.org/files/dtd http://www.matsim.org/files/dtd/networkChangeEvents.xsd">',
    ]
    for matsim_link_ids, flow_cap_factor, freespeed_factor in corridor_changes:
        if abs(flow_cap_factor - 1.0) > 1e-4 or abs(freespeed_factor - 1.0) > 1e-4:
            lines.append(f'  <networkChangeEvent startTime="{start_hms}">')
            for lid in matsim_link_ids:
                lines.append(f'    <link refId="{lid}"/>')
            if abs(flow_cap_factor - 1.0) > 1e-4:
                lines.append(f'    <flowCapacity type="scaleFactor" value="{flow_cap_factor:.5f}"/>')
            if abs(freespeed_factor - 1.0) > 1e-4:
                lines.append(f'    <freespeed type="scaleFactor" value="{freespeed_factor:.5f}"/>')
            lines.append("  </networkChangeEvent>")
            lines.append(f'  <networkChangeEvent startTime="{end_hms}">')
            for lid in matsim_link_ids:
                lines.append(f'    <link refId="{lid}"/>')
            if abs(flow_cap_factor - 1.0) > 1e-4:
                lines.append(f'    <flowCapacity type="scaleFactor" value="{1.0 / flow_cap_factor:.5f}"/>')
            if abs(freespeed_factor - 1.0) > 1e-4:
                lines.append(f'    <freespeed type="scaleFactor" value="{1.0 / freespeed_factor:.5f}"/>')
            lines.append("  </networkChangeEvent>")
    lines.append("</networkChangeEvents>")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def prepare_shared_offline_matsim_inputs(
    repo: Path, sample: str, cache_dir: Path, berlin_helper
) -> tuple[Path, dict[str, Path], float, Path]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    if sample == "1pct":
        in_dir = repo / "04_simulation_assets" / "matsim" / "open_berlin" / "official_calibrated_1pct_013"
        src_cfg = in_dir / "013.output_config.xml"
        prefix = "013.output_"
        scale_factor = 100.0
        paths = {
            "plans.inputPlansFile": in_dir / f"{prefix}plans.xml.gz",
            "facilities.inputFacilitiesFile": in_dir / f"{prefix}facilities.xml.gz",
            "counts.inputCountsFile": in_dir / f"{prefix}counts.xml.gz",
            "transit.transitScheduleFile": in_dir / f"{prefix}transitSchedule.xml.gz",
            "transit.vehiclesFile": in_dir / f"{prefix}transitVehicles.xml.gz",
            "vehicles.vehiclesFile": in_dir / f"{prefix}vehicles.xml.gz",
        }
        net_file = in_dir / f"{prefix}network.xml.gz"
    else:
        in_dir = repo / "04_simulation_assets" / "matsim" / "open_berlin" / "v6p4_10pct"
        src_cfg = in_dir / "berlin-v6.4.output_config.xml"
        scale_factor = 10.0
        paths = {
            "plans.inputPlansFile": in_dir / "berlin-v6.4.output_plans.xml.gz",
            "facilities.inputFacilitiesFile": in_dir / "berlin-v6.4.output_facilities.xml.gz",
            "counts.inputCountsFile": in_dir / "berlin-v6.4-counts-vmz.xml.gz",
            "transit.transitScheduleFile": in_dir / "berlin-v6.4.output_transitSchedule.xml.gz",
            "transit.vehiclesFile": in_dir / "berlin-v6.4.output_transitVehicles.xml.gz",
            "vehicles.vehiclesFile": in_dir / "berlin-v6.4.output_vehicles.xml.gz",
        }
        net_file = in_dir / "berlin-v6.4.output_network.xml.gz"

    marker = cache_dir / "offline_inputs_manifest.json"
    if marker.exists():
        saved = json.loads(marker.read_text(encoding="utf-8"))
        inp = {k: Path(v) for k, v in saved["inputs"].items()}
        if all(p.exists() for p in inp.values()) and Path(saved["source_config"]).exists():
            return Path(saved["source_config"]), inp, scale_factor, net_file

    inputs = berlin_helper.local_inputs_with_offline_vehicle_definitions(net_file, cache_dir, paths)
    marker.write_text(json.dumps({
        "source_config": str(src_cfg),
        "inputs": {k: str(v) for k, v in inputs.items()},
    }, indent=2), encoding="utf-8")
    return src_cfg, inputs, scale_factor, net_file


def run_matsim_step(
    run_dir: Path,
    java_bin: Path,
    classes_dir: Path,
    matsim_jar: Path,
    src_cfg: Path,
    offline_inputs: dict[str, Path],
    behavior_combo: str,
    iterations: int,
    seed: int,
    threads: int,
    xmx_gb: int,
    change_events_xml: Path | None,
) -> dict:
    run_dir.mkdir(parents=True, exist_ok=True)
    sim_dir = run_dir / "simulation"
    metrics_json = sim_dir / "final_system_metrics.json"
    link_csv_gz = sim_dir / "final_link_hourly_car.csv.gz"
    if metrics_json.exists() and link_csv_gz.exists():
        return {"status": "cached", "sim_dir": str(sim_dir), "metrics": json.loads(metrics_json.read_text(encoding="utf-8"))}

    lock_path = run_dir / ".matsim_run.lock"
    with lock_path.open("w", encoding="utf-8") as lockf:
        fcntl.flock(lockf.fileno(), fcntl.LOCK_EX)
        if metrics_json.exists() and link_csv_gz.exists():
            return {"status": "cached", "sim_dir": str(sim_dir), "metrics": json.loads(metrics_json.read_text(encoding="utf-8"))}
        return _exec_matsim_locked(
            run_dir, sim_dir, metrics_json, java_bin, classes_dir, matsim_jar, src_cfg,
            offline_inputs, behavior_combo, iterations, seed, threads, xmx_gb, change_events_xml,
        )


def _exec_matsim_locked(
    run_dir: Path,
    sim_dir: Path,
    metrics_json: Path,
    java_bin: Path,
    classes_dir: Path,
    matsim_jar: Path,
    src_cfg: Path,
    offline_inputs: dict[str, Path],
    behavior_combo: str,
    iterations: int,
    seed: int,
    threads: int,
    xmx_gb: int,
    change_events_xml: Path | None,
) -> dict:

    cmd = [
        str(java_bin), f"-Xmx{xmx_gb}g", "-Djava.awt.headless=true",
        "-cp", os.pathsep.join((str(classes_dir), str(matsim_jar))),
        "CoupledOfficialRestrictedScenario",
        "--behavior-combination", behavior_combo,
        "--config", str(src_cfg),
        "--iterations", str(iterations),
        "--output", str(sim_dir),
        "--post-processing", "disabled",
        *[f"--config:{k}={v}" for k, v in offline_inputs.items()],
        f"--config:global.randomSeed={seed}",
        f"--config:global.numberOfThreads={threads}",
        f"--config:qsim.numberOfThreads={min(threads, 12)}",
        "--config:controller.writeEventsInterval=0",
        "--config:controller.writePlansInterval=0",
        "--config:controller.dumpDataAtEnd=false",
        "--config:vspExperimental.vspDefaultsCheckingLevel=warn",
        "--config:controller.overwriteFiles=deleteDirectoryIfExists",
    ]
    if change_events_xml is not None:
        cmd.extend([
            "--config:network.timeVariantNetwork=true",
            f"--config:network.inputChangeEventsFile={change_events_xml}",
        ])
    cmd.append("run")

    t0 = time.monotonic()
    step_timeout = int(os.environ.get("MATSIM_STEP_TIMEOUT_S", "43200"))
    with (run_dir / "matsim.log").open("w", encoding="utf-8") as logf:
        p = subprocess.run(cmd, cwd=str(matsim_jar.parent), stdout=logf, stderr=subprocess.STDOUT, timeout=step_timeout)
    wall = round(time.monotonic() - t0, 2)
    if p.returncode != 0 or not metrics_json.exists():
        log_tail = (run_dir / "matsim.log").read_text(encoding="utf-8", errors="ignore")[-1200:]
        return {"status": "failed", "rc": p.returncode, "wall_s": wall, "log_tail": log_tail}
    return {
        "status": "ok",
        "wall_s": wall,
        "sim_dir": str(sim_dir),
        "metrics": json.loads(metrics_json.read_text(encoding="utf-8")),
    }


def evaluate_matsim_emissions_and_corridor_demand(
    sim_dir: Path,
    corridor_link_map: dict[str, set[str]],
    catchment_link_ids: set[str],
    accountants: dict[str, HBEFA42StateAccountant],
    primary_fleet: str,
    scale_factor: float,
    peak_hour: int = 7,
) -> dict:
    """Parse final_link_hourly_car.csv.gz + executed_car_activity.csv + final_system_metrics.json."""
    link_csv_gz = sim_dir / "final_link_hourly_car.csv.gz"
    sys_metrics = json.loads((sim_dir / "final_system_metrics.json").read_text(encoding="utf-8"))

    car_act = {}
    act_csv = sim_dir / "executed_car_activity.csv"
    if act_csv.exists():
        rows = list(csv.DictReader(act_csv.open("r", encoding="utf-8")))
        if rows:
            car_act = rows[-1]

    all_corr_links: set[str] = set().union(*corridor_link_map.values())
    per_corr = {cid: {"peak_traversals": 0.0, "peak_vkt_km": 0.0, "peak_tt_s": 0.0} for cid in corridor_link_map}

    # Accumulators per fleet profile
    fl_acc = {
        fp: {
            "catch_peak_co2_kg": 0.0, "catch_peak_elec_kwh": 0.0,
            "catch_day_co2_kg": 0.0, "catch_day_elec_kwh": 0.0,
            "out_peak_co2_state_kg": 0.0, "out_peak_co2_const_kg": 0.0, "out_peak_elec_kwh": 0.0,
            "out_day_co2_state_kg": 0.0, "out_day_co2_const_kg": 0.0, "out_day_elec_kwh": 0.0,
        }
        for fp in accountants
    }
    catch_peak_vkt_km = 0.0
    out_peak_vkt_km = 0.0
    out_peak_vht_h = 0.0
    day_total_vkt_km = 0.0
    day_total_vht_h = 0.0

    with gzip.open(link_csv_gz, "rt", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            lid = r["link_id"]
            hr = int(r["hour"])
            cnt = float(r["count"])
            sum_tt = float(r["sum_tt_s"])
            length_m = float(r["length_m"])
            fs = float(r["freespeed_mps"])
            vkt_km = (cnt * length_m * scale_factor) / 1000.0
            vht_h = (sum_tt * scale_factor) / 3600.0
            day_total_vkt_km += vkt_km
            day_total_vht_h += vht_h

            if hr == peak_hour and lid in all_corr_links:
                for cid, lset in corridor_link_map.items():
                    if lid in lset:
                        per_corr[cid]["peak_traversals"] += cnt * scale_factor
                        per_corr[cid]["peak_vkt_km"] += vkt_km
                        per_corr[cid]["peak_tt_s"] += sum_tt * scale_factor
                continue  # EXCLUDED from outside accounting -> replaced by exact 100% SUMO micro!

            in_catch = lid in catchment_link_ids
            if hr == peak_hour:
                out_peak_vkt_km += vkt_km
                out_peak_vht_h += vht_h
                if in_catch:
                    catch_peak_vkt_km += vkt_km

            for fp, acc_obj in accountants.items():
                c_st, c_cn, el_kwh = acc_obj.link_emissions(cnt, length_m, sum_tt, fs, scale_factor)
                d = fl_acc[fp]
                d["out_day_co2_state_kg"] += c_st
                d["out_day_co2_const_kg"] += c_cn
                d["out_day_elec_kwh"] += el_kwh
                if in_catch:
                    d["catch_day_co2_kg"] += c_st
                    d["catch_day_elec_kwh"] += el_kwh
                if hr == peak_hour:
                    d["out_peak_co2_state_kg"] += c_st
                    d["out_peak_co2_const_kg"] += c_cn
                    d["out_peak_elec_kwh"] += el_kwh
                    if in_catch:
                        d["catch_peak_co2_kg"] += c_st
                        d["catch_peak_elec_kwh"] += el_kwh

    pt_pkm_day = (float(sys_metrics.get("pt_total_travel_s", 0.0)) * 6.111 * scale_factor) / 1000.0
    pt_co2_uba_longrun_kg = pt_pkm_day * 0.065  # 65 g CO2/pkm UBA weighted urban bus+rail

    p0 = fl_acc[primary_fleet]
    total_corr_trav = sum(v["peak_traversals"] for v in per_corr.values())
    total_corr_vkt = sum(v["peak_vkt_km"] for v in per_corr.values())
    total_corr_tt = sum(v["peak_tt_s"] for v in per_corr.values())

    return {
        "corridor_peak_car_traversals": round(total_corr_trav, 1),
        "corridor_peak_vkt_km": round(total_corr_vkt, 3),
        "corridor_peak_mean_speed_kmh": round(3.6 * (total_corr_vkt * 1000.0) / max(total_corr_tt, 1.0), 2),
        "per_corridor_peak": {
            cid: {
                "peak_traversals": round(v["peak_traversals"], 1),
                "peak_vkt_km": round(v["peak_vkt_km"], 3),
                "peak_mean_speed_kmh": round(3.6 * (v["peak_vkt_km"] * 1000.0) / max(v["peak_tt_s"], 1.0), 2),
            }
            for cid, v in per_corr.items()
        },
        "catchment_3km_peak_co2_state_kg": round(p0["catch_peak_co2_kg"], 4),
        "catchment_3km_peak_elec_kwh": round(p0["catch_peak_elec_kwh"], 4),
        "catchment_3km_peak_vkt_km": round(catch_peak_vkt_km, 2),
        "catchment_3km_day_co2_state_kg": round(p0["catch_day_co2_kg"], 4),
        "outside_peak_co2_state_kg": round(p0["out_peak_co2_state_kg"], 4),
        "outside_peak_co2_const_kg": round(p0["out_peak_co2_const_kg"], 4),
        "outside_peak_kinematic_bias_kg": round(p0["out_peak_co2_state_kg"] - p0["out_peak_co2_const_kg"], 4),
        "outside_peak_elec_kwh": round(p0["out_peak_elec_kwh"], 4),
        "outside_peak_vkt_km": round(out_peak_vkt_km, 2),
        "outside_peak_vht_h": round(out_peak_vht_h, 2),
        "outside_day_co2_state_kg": round(p0["out_day_co2_state_kg"], 4),
        "outside_day_co2_const_kg": round(p0["out_day_co2_const_kg"], 4),
        "outside_day_elec_kwh": round(p0["out_day_elec_kwh"], 4),
        "city_day_total_vkt_km": round(day_total_vkt_km, 2),
        "city_day_total_vht_h": round(day_total_vht_h, 2),
        "pt_day_pkm": round(pt_pkm_day, 2),
        "pt_day_co2_shortrun_kg": 0.0,
        "pt_day_co2_uba_longrun_kg": round(pt_co2_uba_longrun_kg, 4),
        "mode_legs": sys_metrics.get("mode_legs", {}),
        "car_activity": car_act,
        "multi_fleet_outside": {
            fp: {k: round(v, 4) for k, v in d.items()} for fp, d in fl_acc.items()
        },
    }


def extract_dimensionless_service_transfer(base_sumo: dict, strat_sumo: dict) -> dict:
    """Zero-double-counting micro -> macro dimensionless service perturbation transfer (collapse-safe)."""
    bc, sc = base_sumo["three_channel"], strat_sumo["three_channel"]
    bp, sp = base_sumo["partition"], strat_sumo["partition"]

    if (bc["n_queued_open"] or 0) >= 5 and bc["Qx"] and bc["Qx"] > 0:
        if sc["Qx"] is not None and sc["Qx"] > 0:
            raw_ratio = sc["Qx"] / bc["Qx"]
            mode = "flow_capacity_Qx_ratio"
        else:
            raw_ratio = min(0.55, sp["micro_left_veh"] / max(bp["micro_left_veh"], 1))
            mode = "flow_capacity_collapse_throughput"
        cap_ratio = float(np.clip(raw_ratio, 0.35, 1.10))
        return {
            "transfer_mode": mode,
            "flow_cap_factor": round(cap_ratio, 5),
            "freespeed_factor": 1.0,
            "ell_obs": round(1.0 - cap_ratio, 5),
            "base_Qx": bc["Qx"],
            "strat_Qx": sc["Qx"],
            "micro_left_ratio": round(sp["micro_left_veh"] / max(bp["micro_left_veh"], 1), 4),
        }

    v0 = (bp["vkt_micro_km"] * 1000.0) / max(bp["timeloss_micro_veh_s"] + bp["vkt_micro_km"] * 75.0, 1.0)
    vs = (sp["vkt_micro_km"] * 1000.0) / max(sp["timeloss_micro_veh_s"] + sp["vkt_micro_km"] * 75.0, 1.0)
    spd_ratio = float(np.clip(vs / max(v0, 1e-6), 0.70, 1.10))
    return {
        "transfer_mode": "freespeed_only_uncongested",
        "flow_cap_factor": 1.0,
        "freespeed_factor": round(spd_ratio, 5),
        "ell_obs": 0.0,
        "base_Qx": bc["Qx"],
        "strat_Qx": sc["Qx"],
        "micro_left_ratio": round(sp["micro_left_veh"] / max(bp["micro_left_veh"], 1), 4),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corridor-id", default="", help="Single corridor ID")
    ap.add_argument("--corridor-ids", default="", help="Comma-separated corridor IDs (overrides --corridor-id)")
    ap.add_argument("--strategies", default="no_eco,eco_ead,eco_3ch_protected")
    ap.add_argument("--behaviors", default="F,R,A")
    ap.add_argument("--matsim-sample", default="1pct", choices=["1pct", "10pct"])
    ap.add_argument("--matsim-iterations", type=int, default=20)
    ap.add_argument("--max-outer-iters", type=int, default=3)
    ap.add_argument("--fleet-profile", default="berlin_2022_official")
    ap.add_argument("--penetration", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=1001)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--xmx-gb", type=int, default=12)
    ap.add_argument("--output-tag", default="t115_coupled_v2")
    ap.add_argument("--repo-root", default=os.environ.get("NATURE_EMISSIONS_REPO", "/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions"))
    ap.add_argument("--java-bin", default=os.environ.get("JAVA_BIN", "/home/zhengliang/Nature_Emissions_Central/runtime/java21/zulu21.52.203-ca-jdk21.0.12.1-linux_x64/bin/java"))
    ap.add_argument("--sumo-bin", default=os.environ.get("SUMO_BIN", "/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/bin/sumo"))
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    os.environ["NATURE_EMISSIONS_REPO"] = str(repo)
    os.environ["SUMO_BIN"] = str(args.sumo_bin)
    sys.path.insert(0, str(repo / "scripts" / "real_road_mapping"))
    sys.path.insert(0, str(repo / "scripts" / "stage1_breakthrough"))

    import run_open_berlin_b123_primary_correction as berlin_helper
    import stage1_2_physics_optimal_controllers as s12

    java_bin = Path(args.java_bin)
    matsim_jar = repo / "04_simulation_assets" / "matsim" / "open_berlin" / "repo" / "matsim-berlin-6.4-v6.0-350-g04d23cd.jar"
    classes_dir = repo / "scripts" / "stage2_breakthrough" / "classes"
    hbefa4_map_path = repo / "04_simulation_assets" / "emissions" / "hbefa42_exact_emissions_map.json"
    corridor_map_path = repo / "05_experiment_runs" / "stage2_breakthrough_20261204" / "berlin_sumo_to_matsim_corridor_map.json"
    stage2_out = repo / "05_experiment_runs" / "stage2_breakthrough_20261204"

    cids = [x.strip() for x in (args.corridor_ids or args.corridor_id).split(",") if x.strip()]
    if not cids:
        raise ValueError("Provide --corridor-id or --corridor-ids")
    unit_name = cids[0] if len(cids) == 1 else "joint_" + "_".join(c.replace("berlin_mitte_", "") for c in cids)

    t0 = time.monotonic()
    cmap = json.loads(corridor_map_path.read_text(encoding="utf-8"))
    c_manifests: dict[str, dict] = {}
    corridor_link_map: dict[str, set[str]] = {}
    for cid in cids:
        mp = repo / "04_simulation_assets" / "sumo" / "berlin_mitte_corridors_100pct" / cid / "corridor_manifest.json"
        c_manifests[cid] = json.loads(mp.read_text(encoding="utf-8"))["extraction"]
        links = cmap["corridors"][cid]["matsim_link_ids"]
        if not links:
            raise RuntimeError(f"No MATSim links mapped for {cid}")
        corridor_link_map[cid] = set(links)

    run_root = stage2_out / args.output_tag / unit_name / f"seed_{args.seed}"
    run_root.mkdir(parents=True, exist_ok=True)
    cache_dir = stage2_out / f"offline_matsim_cache_{args.matsim_sample}"
    src_cfg, offline_inputs, scale_factor, net_file = prepare_shared_offline_matsim_inputs(
        repo, args.matsim_sample, cache_dir, berlin_helper
    )
    all_corr_links = set().union(*corridor_link_map.values())
    catchment_links = build_catchment_links(net_file, all_corr_links, radius_m=3000.0)
    print(f"Unit={unit_name} ({len(cids)} corridors, {len(all_corr_links)} corr MATSim links, {len(catchment_links)} 3-km catchment links)", flush=True)

    accountants = {fp: HBEFA42StateAccountant(hbefa4_map_path, fp, s12.FLEET_PROFILES) for fp in MULTI_FLEET_PROFILES}
    strategies = [s.strip() for s in args.strategies.split(",") if s.strip()]
    behaviors = [b.strip() for b in args.behaviors.split(",") if b.strip()]

    # Step 1: Initial alpha=1.0 100%-scale SUMO runs for every corridor x strategy
    sumo_init: dict[str, dict[str, dict]] = {st: {} for st in strategies}
    for st in strategies:
        for cid in cids:
            print(f"[SUMO init alpha=1.0] {cid} {st}...", flush=True)
            cman = c_manifests[cid]
            rec = s12.run_single({
                "sentinel": cid, "corridor_id": cid, "demand_scale": 1.0,
                "fleet_profile": args.fleet_profile, "strategy": st, "seed": args.seed,
                "penetration": args.penetration, "begin": 23400.0, "eval_begin": 25200.0, "end": 28800.0,
                "step_length": 0.5, "sumocfg": cman["sumocfg"], "controlled_edges": cman["controlled_edges"],
                "output_dir": str(run_root / "sumo_init" / cid / st),
            })
            sumo_init[st][cid] = rec["result"]

    results_by_beh: dict = {}
    for beh_label in behaviors:
        combo = BEHAVIOR_ALIASES.get(beh_label, beh_label)
        iters = 0 if combo == "R0D0M0" else args.matsim_iterations
        beh_res = {}

        # Matched no_eco reference under this behavior condition (reuses shared cache across corridors!)
        base_m_dir = run_root / beh_label / "no_eco" / "outer_0"
        shared_no_eco_dir = stage2_out / f"shared_no_eco_{args.matsim_sample}_it{iters}_s{args.seed}" / combo
        c01_no_eco_dir = stage2_out / "t115_coupled_v2" / "berlin_mitte_c01" / f"seed_{args.seed}" / beh_label / "no_eco" / "outer_0"
        chosen_base_dir = base_m_dir
        for cand_dir in (base_m_dir, shared_no_eco_dir, c01_no_eco_dir):
            if (cand_dir / "simulation" / "final_system_metrics.json").exists() and (cand_dir / "simulation" / "final_link_hourly_car.csv.gz").exists():
                chosen_base_dir = cand_dir
                break
        if chosen_base_dir == base_m_dir and not (base_m_dir / "simulation" / "final_system_metrics.json").exists():
            chosen_base_dir = shared_no_eco_dir
        print(f"[MATSim {beh_label} ({combo}, it={iters}, Xmx={args.xmx_gb}g)] no_eco reference (dir={chosen_base_dir.name})...", flush=True)
        base_m = run_matsim_step(
            chosen_base_dir, java_bin, classes_dir, matsim_jar, src_cfg, offline_inputs,
            combo, iters, args.seed, args.threads, args.xmx_gb, None,
        )
        if base_m["status"] not in ("ok", "cached"):
            raise RuntimeError(f"MATSim failed on {beh_label} no_eco: {base_m.get('log_tail', '')[-600:]}")
        base_eval = evaluate_matsim_emissions_and_corridor_demand(
            Path(base_m["sim_dir"]), corridor_link_map, catchment_links, accountants, args.fleet_profile, scale_factor
        )
        d0_per_c = {cid: max(base_eval["per_corridor_peak"][cid]["peak_traversals"], 1.0) for cid in cids}
        e_mic_0 = sum(sumo_init["no_eco"][cid]["partition"]["co2_micro_kg"] for cid in cids)
        e_loc_0 = sum(sumo_init["no_eco"][cid]["partition"]["co2_whole_kg"] for cid in cids)
        beh_res["no_eco"] = {
            "outer_iters": 1,
            "alphas_final": {cid: 1.0 for cid in cids},
            "alpha_final": 1.0,
            "converged": True,
            "sumo_final_by_corridor": sumo_init["no_eco"],
            "matsim_eval": base_eval,
            "E_micro_peak_kg": round(e_mic_0, 4),
            "E_sumo_local_whole_kg": round(e_loc_0, 4),
            "E_catchment_3km_peak_kg": round(e_mic_0 + base_eval["catchment_3km_peak_co2_state_kg"], 4),
            "E_outside_peak_kg": base_eval["outside_peak_co2_state_kg"],
            "E_whole_peak_kg": round(e_mic_0 + base_eval["outside_peak_co2_state_kg"], 4),
            "E_whole_day_kg": round(e_mic_0 + base_eval["outside_day_co2_state_kg"], 4),
            "E_whole_day_with_uba_pt_kg": round(e_mic_0 + base_eval["outside_day_co2_state_kg"] + base_eval["pt_day_co2_uba_longrun_kg"], 4),
        }

        # Treatment strategies with damped fixed-point outer-loop convergence
        for st in strategies:
            if st == "no_eco":
                continue
            alphas = {cid: 1.0 for cid in cids}
            cur_sumo = dict(sumo_init[st])
            trace = []
            converged = False
            max_k = 1 if combo == "R0D0M0" else args.max_outer_iters
            last_eval = None

            for k in range(max_k):
                xfers = {cid: extract_dimensionless_service_transfer(sumo_init["no_eco"][cid], cur_sumo[cid]) for cid in cids}
                ce_xml = run_root / beh_label / st / f"outer_{k}" / "networkChangeEvents.xml"
                ce_xml.parent.mkdir(parents=True, exist_ok=True)
                write_network_change_events(
                    ce_xml,
                    [(sorted(corridor_link_map[cid]), xfers[cid]["flow_cap_factor"], xfers[cid]["freespeed_factor"]) for cid in cids],
                )

                caps_str = {cid: xfers[cid]["flow_cap_factor"] for cid in cids}
                spds_str = {cid: xfers[cid]["freespeed_factor"] for cid in cids}
                print(f"[MATSim {beh_label} outer_{k}] {st} alphas={alphas} caps={caps_str} spds={spds_str}...", flush=True)
                no_change = all(abs(xfers[cid]["flow_cap_factor"] - 1.0) <= 1e-4 and abs(xfers[cid]["freespeed_factor"] - 1.0) <= 1e-4 for cid in cids)
                if no_change:
                    mres = {"status": "cached", "wall_s": 0.0, "sim_dir": base_m["sim_dir"], "metrics": base_m["metrics"]}
                else:
                    mres = run_matsim_step(
                        run_root / beh_label / st / f"outer_{k}", java_bin, classes_dir, matsim_jar, src_cfg,
                        offline_inputs, combo, iters, args.seed, args.threads, args.xmx_gb, ce_xml,
                    )
                if mres["status"] not in ("ok", "cached"):
                    raise RuntimeError(f"MATSim failed on {beh_label} {st} outer_{k}: {mres.get('log_tail', '')[-600:]}")
                meval = evaluate_matsim_emissions_and_corridor_demand(
                    Path(mres["sim_dir"]), corridor_link_map, catchment_links, accountants, args.fleet_profile, scale_factor
                )
                alphas_next = {
                    cid: float(np.clip(meval["per_corridor_peak"][cid]["peak_traversals"] / d0_per_c[cid], 0.50, 1.50))
                    for cid in cids
                }
                max_d_alpha = max(abs(alphas_next[cid] - alphas[cid]) for cid in cids)
                trace.append({
                    "outer_k": k,
                    "alphas_in": {cid: round(v, 5) for cid, v in alphas.items()},
                    "alphas_out": {cid: round(v, 5) for cid, v in alphas_next.items()},
                    "max_abs_delta_alpha": round(max_d_alpha, 5),
                    "transfers": xfers,
                    "matsim_wall_s": mres.get("wall_s"),
                    "corridor_peak_traversals": meval["corridor_peak_car_traversals"],
                })
                last_eval = meval

                if combo == "R0D0M0":
                    converged = True
                    alphas = {cid: 1.0 for cid in cids}
                    break
                if max_d_alpha < 0.01:
                    converged = True
                    alphas = alphas_next
                    break
                alphas = {cid: 0.5 * alphas[cid] + 0.5 * alphas_next[cid] for cid in cids}
                if k + 1 < max_k:
                    for cid in cids:
                        cman = c_manifests[cid]
                        print(f"[SUMO outer_{k+1}] {cid} {st} at alpha={alphas[cid]:.4f}...", flush=True)
                        cur_sumo[cid] = s12.run_single({
                            "sentinel": cid, "corridor_id": cid, "demand_scale": round(alphas[cid], 4),
                            "fleet_profile": args.fleet_profile, "strategy": st, "seed": args.seed,
                            "penetration": args.penetration, "begin": 23400.0, "eval_begin": 25200.0, "end": 28800.0,
                            "step_length": 0.5, "sumocfg": cman["sumocfg"], "controlled_edges": cman["controlled_edges"],
                            "output_dir": str(run_root / beh_label / st / f"sumo_outer_{k+1}" / cid),
                        })["result"]

            # Final exact 100%-scale SUMO evaluation at converged adapted demand alpha*
            for cid in cids:
                last_in = trace[-1]["alphas_in"][cid] if trace else 1.0
                if abs(alphas[cid] - 1.0) > 0.005 and abs(alphas[cid] - last_in) > 0.005:
                    cman = c_manifests[cid]
                    print(f"[SUMO FINAL adapted] {cid} {st} at alpha*={alphas[cid]:.4f}...", flush=True)
                    cur_sumo[cid] = s12.run_single({
                        "sentinel": cid, "corridor_id": cid, "demand_scale": round(alphas[cid], 4),
                        "fleet_profile": args.fleet_profile, "strategy": st, "seed": args.seed,
                        "penetration": args.penetration, "begin": 23400.0, "eval_begin": 25200.0, "end": 28800.0,
                        "step_length": 0.5, "sumocfg": cman["sumocfg"], "controlled_edges": cman["controlled_edges"],
                        "output_dir": str(run_root / beh_label / st / "sumo_final_adapted" / cid),
                    })["result"]

            e_mic = sum(cur_sumo[cid]["partition"]["co2_micro_kg"] for cid in cids)
            e_loc = sum(cur_sumo[cid]["partition"]["co2_whole_kg"] for cid in cids)
            e_out_pk = last_eval["outside_peak_co2_state_kg"]
            e_out_day = last_eval["outside_day_co2_state_kg"]
            beh_res[st] = {
                "outer_iters": len(trace),
                "alphas_final": {cid: round(v, 5) for cid, v in alphas.items()},
                "alpha_final": round(float(np.mean(list(alphas.values()))), 5),
                "converged": converged,
                "outer_trace": trace,
                "sumo_final_by_corridor": cur_sumo,
                "matsim_eval": last_eval,
                "E_micro_peak_kg": round(e_mic, 4),
                "E_sumo_local_whole_kg": round(e_loc, 4),
                "E_catchment_3km_peak_kg": round(e_mic + last_eval["catchment_3km_peak_co2_state_kg"], 4),
                "E_outside_peak_kg": round(e_out_pk, 4),
                "E_whole_peak_kg": round(e_mic + e_out_pk, 4),
                "E_whole_day_kg": round(e_mic + e_out_day, 4),
                "E_whole_day_with_uba_pt_kg": round(e_mic + e_out_day + last_eval["pt_day_co2_uba_longrun_kg"], 4),
            }

        results_by_beh[beh_label] = beh_res

    contrasts = {}
    for beh_label, bdict in results_by_beh.items():
        b0 = bdict["no_eco"]
        c_b = {}
        for st in strategies:
            if st == "no_eco":
                continue
            bs = bdict[st]
            c_b[st] = {
                "alpha_final": bs["alpha_final"],
                "converged": bs["converged"],
                "dE_micro_peak_kg": round(bs["E_micro_peak_kg"] - b0["E_micro_peak_kg"], 4),
                "dE_sumo_local_whole_kg": round(bs["E_sumo_local_whole_kg"] - b0["E_sumo_local_whole_kg"], 4),
                "dE_catchment_3km_peak_kg": round(bs["E_catchment_3km_peak_kg"] - b0["E_catchment_3km_peak_kg"], 4),
                "dE_whole_peak_kg": round(bs["E_whole_peak_kg"] - b0["E_whole_peak_kg"], 4),
                "dE_whole_day_kg": round(bs["E_whole_day_kg"] - b0["E_whole_day_kg"], 4),
                "dE_whole_day_with_uba_pt_kg": round(bs["E_whole_day_with_uba_pt_kg"] - b0["E_whole_day_with_uba_pt_kg"], 4),
                "d_city_vkt_km": round(bs["matsim_eval"]["city_day_total_vkt_km"] - b0["matsim_eval"]["city_day_total_vkt_km"], 2),
                "d_pt_pkm": round(bs["matsim_eval"]["pt_day_pkm"] - b0["matsim_eval"]["pt_day_pkm"], 2),
            }
        if "eco_ead" in bdict and "eco_3ch_protected" in bdict:
            c_b["R3_I_sumo_local_kg"] = round(bdict["eco_ead"]["E_sumo_local_whole_kg"] - bdict["eco_3ch_protected"]["E_sumo_local_whole_kg"], 4)
            c_b["R3_N_sumo_local_kg"] = round(b0["E_sumo_local_whole_kg"] - bdict["eco_3ch_protected"]["E_sumo_local_whole_kg"], 4)
            c_b["R3_I_catchment_3km_kg"] = round(bdict["eco_ead"]["E_catchment_3km_peak_kg"] - bdict["eco_3ch_protected"]["E_catchment_3km_peak_kg"], 4)
            c_b["R3_N_catchment_3km_kg"] = round(b0["E_catchment_3km_peak_kg"] - bdict["eco_3ch_protected"]["E_catchment_3km_peak_kg"], 4)
            c_b["R3_I_peak_kg_Ee_minus_Em"] = round(bdict["eco_ead"]["E_whole_peak_kg"] - bdict["eco_3ch_protected"]["E_whole_peak_kg"], 4)
            c_b["R3_N_peak_kg_E0_minus_Em"] = round(b0["E_whole_peak_kg"] - bdict["eco_3ch_protected"]["E_whole_peak_kg"], 4)
            c_b["R3_I_day_kg_Ee_minus_Em"] = round(bdict["eco_ead"]["E_whole_day_kg"] - bdict["eco_3ch_protected"]["E_whole_day_kg"], 4)
            c_b["R3_N_day_kg_E0_minus_Em"] = round(b0["E_whole_day_kg"] - bdict["eco_3ch_protected"]["E_whole_day_kg"], 4)
        contrasts[beh_label] = c_b

    summary = {
        "stage": "stage2_1_berlin_outer_loop_t115",
        "unit_name": unit_name,
        "corridor_ids": cids,
        "matsim_sample": args.matsim_sample,
        "matsim_iterations": args.matsim_iterations,
        "fleet_profile": args.fleet_profile,
        "penetration": args.penetration,
        "seed": args.seed,
        "n_mapped_matsim_links": len(all_corr_links),
        "n_catchment_3km_links": len(catchment_links),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "contrasts": contrasts,
        "results_by_behavior": results_by_beh,
    }
    out_path = run_root / "t115_coupled_summary.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"WROTE {out_path}", flush=True)
    print(json.dumps(contrasts, indent=2), flush=True)


if __name__ == "__main__":
    main()
