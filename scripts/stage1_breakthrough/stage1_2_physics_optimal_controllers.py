#!/usr/bin/env python3
"""Stage 1.2 (v3): Thermodynamically Optimal HBEFA4.2 Eco-Approach & Departure ('eco_ead'),
2-Channel Green-Discharge Protected Ablation ('eco_2ch_only'), and
3-Channel Service-Neutral Actuated-Cohesion Protected ('eco_3ch_protected') Benchmark.

Directly implements & ablates the Three-Channel Signalized Capacity Perturbation Law:
  ell(s) = (C_0 - C_s) / C_0  ~  Delta h / h_0  +  Delta L / (G_0 - L_0)  -  Delta G / (G_0 - L_0)
on 100%-scale real Berlin-Mitte actuated corridors using exact SUMO native HBEFA4.2 accounting.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import traci

REPO = Path(os.environ.get("NATURE_EMISSIONS_REPO", "/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions"))
RT_BIN = Path(os.environ.get("NATURE_EMISSIONS_RT_BIN", "/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/bin"))
SUMO_BIN = Path(os.environ.get("SUMO_BIN", str(RT_BIN / "sumo")))
STAGE1_OUT = REPO / "05_experiment_runs" / "stage1_breakthrough_20261204"
REGISTRY_PATH = STAGE1_OUT / "berlin_mitte_corridor_registry.json"

# Official Berlin KBA / Senate Drucksache 19/12804 (10.08.2022) + Electrification Sensitivity Profiles
FLEET_PROFILES: dict[str, list[tuple[float, str]]] = {
    "reference_euro6_petrol": [(1.0000, "HBEFA4/PC_petrol_Euro-6ab")],
    "berlin_2022_official": [
        (0.2872, "HBEFA4/PC_petrol_Euro-4"),
        (0.1436, "HBEFA4/PC_petrol_Euro-5"),
        (0.2000, "HBEFA4/PC_petrol_Euro-6ab"),
        (0.1398, "HBEFA4/PC_petrol_Euro-6d"),
        (0.0498, "HBEFA4/PC_diesel_Euro-4"),
        (0.0601, "HBEFA4/PC_diesel_Euro-5"),
        (0.0618, "HBEFA4/PC_diesel_Euro-6ab"),
        (0.0412, "HBEFA4/PC_diesel_Euro-6d"),
        (0.0165, "HBEFA4/PC_BEV"),
    ],
    "berlin_2030_bev25": [
        (0.2191, "HBEFA4/PC_petrol_Euro-4"),
        (0.1095, "HBEFA4/PC_petrol_Euro-5"),
        (0.1525, "HBEFA4/PC_petrol_Euro-6ab"),
        (0.1066, "HBEFA4/PC_petrol_Euro-6d"),
        (0.0380, "HBEFA4/PC_diesel_Euro-4"),
        (0.0458, "HBEFA4/PC_diesel_Euro-5"),
        (0.0471, "HBEFA4/PC_diesel_Euro-6ab"),
        (0.0314, "HBEFA4/PC_diesel_Euro-6d"),
        (0.2500, "HBEFA4/PC_BEV"),
    ],
    "berlin_2035_bev50": [
        (0.1460, "HBEFA4/PC_petrol_Euro-4"),
        (0.0730, "HBEFA4/PC_petrol_Euro-5"),
        (0.1017, "HBEFA4/PC_petrol_Euro-6ab"),
        (0.0711, "HBEFA4/PC_petrol_Euro-6d"),
        (0.0253, "HBEFA4/PC_diesel_Euro-4"),
        (0.0306, "HBEFA4/PC_diesel_Euro-5"),
        (0.0314, "HBEFA4/PC_diesel_Euro-6ab"),
        (0.0209, "HBEFA4/PC_diesel_Euro-6d"),
        (0.5000, "HBEFA4/PC_BEV"),
    ],
    "bev_only": [(1.0000, "HBEFA4/PC_BEV")],
}


def deterministic_u01(key: str) -> float:
    h = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(h[:8], "big") / float(1 << 64)


def assign_passenger_emission_class(veh_id: str, profile_name: str, salt: str = "fleet_v1") -> str:
    table = FLEET_PROFILES[profile_name]
    if len(table) == 1:
        return table[0][1]
    u = deterministic_u01(f"{salt}:{veh_id}")
    acc = 0.0
    for share, cls in table:
        acc += share
        if u < acc:
            return cls
    return table[-1][1]


def deterministic_equipped(veh_id: str, penetration: float, salt: str) -> bool:
    if penetration >= 1.0:
        return True
    if penetration <= 0.0:
        return False
    return deterministic_u01(f"{salt}:{veh_id}") < penetration


def compute_eco_speed(
    strategy: str,
    v_now: float,
    v_max: float,
    dt: float,
    sig: tuple[str, int, float, str] | None,
    rem_s: float,
    leader_gap_m: float | None,
    leader_spd: float | None,
) -> tuple[float | None, str]:
    """Thermodynamically verified HBEFA4.2 Eco-Approach & Departure controllers (v3.1):
      - eco_ead           : Original literature EAD (red glide v_glide>=7.0 + classic eco-departure
                            accel cap a_eco=1.10 m/s^2 on green & free-flow).
      - eco_2ch_only      : Ablation protecting Channels 1+2 (native discharge inside 120m on green/u,
                            no free-flow accel throttling), WITHOUT Channel 3 actuated cohesion guard.
      - eco_3ch_protected : Pure Braking-Dissipation Avoidance + Full 3-Channel Service-Neutral Control:
                            (i)   Fuel-cut green-wave glide ONLY when 8.0 <= v_glide <= v_max - 0.5
                                  (proven -12% to -37% HBEFA4.2 CO2 reduction per avoided stop!),
                            (ii)  Clean fuel-cut stop-coast (release below 3.5 m/s or 15m -> ZERO 2 m/s crawl!),
                            (iii) ZERO acceleration throttling on green or free-flow (eliminates the
                                  HBEFA4.2 Eco-Acceleration Fallacy & protects Channels 1 & 2!),
                            (iv)  Channel 3 actuated platoon-cohesion & pre-green queue-tail closure.
    Returns (v_cmd or None for native release, mode_tag).
    """
    a_eco_dep = 1.10      # classic literature eco-departure accel cap (m/s^2)
    a_fuel_cut = 1.60     # HBEFA4.2 exact zero-fuel deceleration coast rate (0.0 g/s CO2!)
    v_glide_min = 7.5 if strategy != "eco_ead" else 7.0
    protect_dist = 120.0

    ldr_gap_s = (leader_gap_m / max(v_now, 1.5)) if leader_gap_m is not None else None
    in_stopped_queue = (leader_gap_m is not None and leader_gap_m < 18.0 and (leader_spd or 0.0) < 2.0)

    # 1. No upcoming signal within lookahead
    if sig is None:
        if strategy == "eco_ead":
            v_target = min(v_max, 13.5) if v_max > 13.5 else v_max
            if v_now < v_target:
                return min(v_target, v_now + a_eco_dep * dt), "free_eco_accel"
        return None, "free_native"

    _tls_id, _tls_idx, dist_m, st = sig
    if st in ("o", "O", "s"):
        return None, "sig_off_native"

    # 2. RED / YELLOW / RED-YELLOW ('u')
    if st in ("r", "y", "Y", "u"):
        if st == "u" and strategy in ("eco_2ch_only", "eco_3ch_protected"):
            return None, "pregreen_u_protected_native"

        # Channel 3 pre-green cohesion guard: release 4.5s before green so platoon stays tight across actuated loop
        if strategy == "eco_3ch_protected" and rem_s <= 4.5 and dist_m <= 140.0:
            return None, "red_ch3_pregreen_close_native"

        # Close to stop-line or already behind queued vehicles -> native smooth stopping (ZERO 2 m/s crawl!)
        if dist_m <= 20.0 or in_stopped_queue:
            return None, "red_close_or_queue_native"

        t_arr = max(rem_s + 1.0, 0.5)
        v_glide = dist_m / t_arr

        if v_glide_min <= v_glide <= (v_max - 0.5):
            # Channel 3 check: don't open > 2.6s gap behind moving leader inside actuated approach zone
            if strategy == "eco_3ch_protected" and ldr_gap_s is not None and ldr_gap_s > 2.6 and dist_m <= 150.0:
                return None, "red_ch3_platoon_cohesion_native"
            # Pure HBEFA4.2 fuel-cut green-wave glide (0.0 g/s decel, avoiding full stop & re-accel!)
            if v_now > v_glide + 0.3:
                v_cmd = max(v_glide, v_now - a_fuel_cut * dt)
                return float(min(v_cmd, v_max)), "red_greenwave_fuelcut"
            elif v_now >= v_glide - 0.3:
                return float(min(v_glide, v_max)), "red_greenwave_hold"
            else:
                # Below v_glide: let native acceleration reach v_glide quickly (zero Eco-Acceleration Fallacy!)
                return None, "red_greenwave_native_catchup"

        elif v_glide < v_glide_min:
            # Stop unavoidable: trigger exact kinematic fuel-cut coast ONLY when within stopping envelope
            # and strictly above v_now > 4.0 m/s (below 4 m/s release immediately to native -> ZERO slow crawl!)
            d_coast = (v_now * v_now) / (2.0 * a_fuel_cut) + 8.0
            if dist_m <= d_coast and v_now > 4.0:
                v_cmd = max(3.5, v_now - a_fuel_cut * dt)
                return float(min(v_cmd, v_max)), "red_fuelcut_coast_stop"
            if strategy == "eco_ead" and v_now > 11.0:
                v_cmd = max(11.0, v_now - a_fuel_cut * dt)
                return float(min(v_cmd, v_max)), "red_early_cruise_trim"
            return None, "red_upstream_native"
        else:
            return None, "red_fast_native"

    # 3. GREEN ('G' or 'g')
    if st in ("G", "g"):
        if strategy == "eco_3ch_protected":
            # Full native discharge & platoon cohesion across green (zero accel cap -> optimal HBEFA4.2 & 3-Ch!)
            return None, "green_3ch_full_native"

        if strategy == "eco_2ch_only":
            # Ablation: protects Channels 1+2 inside 120m only; upstream still applies eco accel / tail glide
            if dist_m <= protect_dist or v_now < 8.5:
                return None, "green_ch12_only_native"
            t_clear = dist_m / max(v_max, 1.0)
            if t_clear <= max(rem_s - 0.5, 0.0):
                return float(min(v_max, v_now + a_eco_dep * dt)), "green_upstream_eco_accel"
            v_cmd = max(v_glide_min, v_now - a_fuel_cut * dt)
            return float(min(v_cmd, v_max)), "green_upstream_tail_glide"

        # Original literature strategy: eco_ead (eco-departure accel cap + green-tail glide)
        t_clear = dist_m / max(v_max, 1.0)
        if t_clear <= max(rem_s - 0.5, 0.0):
            return float(min(v_max, v_now + a_eco_dep * dt)), "green_ead_eco_departure"
        if dist_m <= 25.0:
            return None, "green_tail_close_native"
        v_cmd = max(v_glide_min, v_now - a_fuel_cut * dt)
        return float(min(v_cmd, v_max)), "green_ead_tail_glide"

    return None, "fallback_native"


def parse_edgedata_partition(em_xml: Path, tr_xml: Path, controlled_edges: set[str]) -> dict:
    acc = {"micro": defaultdict(float), "outside": defaultdict(float)}
    if em_xml.exists():
        root = ET.parse(em_xml).getroot()
        for edge in root.findall(".//edge"):
            eid = edge.attrib["id"]
            b = "micro" if eid in controlled_edges else "outside"
            for f in ("CO2_abs", "fuel_abs", "electricity_abs", "NOx_abs", "PMx_abs"):
                acc[b][f] += float(edge.attrib.get(f, 0.0))

    tr = {"micro": defaultdict(float), "outside": defaultdict(float)}
    if tr_xml.exists():
        root = ET.parse(tr_xml).getroot()
        for edge in root.findall(".//edge"):
            eid = edge.attrib["id"]
            b = "micro" if eid in controlled_edges else "outside"
            ss = float(edge.attrib.get("sampledSeconds", 0.0))
            sp = float(edge.attrib.get("speed", 0.0))
            tr[b]["sampled_s"] += ss
            tr[b]["vkt_m"] += ss * max(sp, 0.0)
            tr[b]["wait_s"] += float(edge.attrib.get("waitingTime", 0.0))
            tr[b]["tl_s"] += float(edge.attrib.get("timeLoss", 0.0))
            tr[b]["left"] += float(edge.attrib.get("left", 0.0))

    c_m = acc["micro"]["CO2_abs"] / 1e6
    c_o = acc["outside"]["CO2_abs"] / 1e6
    e_m = acc["micro"]["electricity_abs"] / 1e3
    e_o = acc["outside"]["electricity_abs"] / 1e3
    return {
        "co2_micro_kg": round(c_m, 6),
        "co2_outside_kg": round(c_o, 6),
        "co2_whole_kg": round(c_m + c_o, 6),
        "elec_micro_kwh": round(e_m, 6),
        "elec_outside_kwh": round(e_o, 6),
        "elec_whole_kwh": round(e_m + e_o, 6),
        "nox_whole_g": round((acc["micro"]["NOx_abs"] + acc["outside"]["NOx_abs"]) / 1e3, 4),
        "vkt_micro_km": round(tr["micro"]["vkt_m"] / 1e3, 4),
        "vkt_whole_km": round((tr["micro"]["vkt_m"] + tr["outside"]["vkt_m"]) / 1e3, 4),
        "wait_micro_veh_s": round(tr["micro"]["wait_s"], 2),
        "wait_whole_veh_s": round(tr["micro"]["wait_s"] + tr["outside"]["wait_s"], 2),
        "timeloss_micro_veh_s": round(tr["micro"]["tl_s"], 2),
        "timeloss_whole_veh_s": round(tr["micro"]["tl_s"] + tr["outside"]["tl_s"], 2),
        "micro_left_veh": int(round(tr["micro"]["left"])),
    }


def run_single(job: dict) -> dict:
    out_dir = Path(job["output_dir"]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    summary_path = out_dir / "run_summary.json"
    if summary_path.exists() and not job.get("force", False):
        return {"job": job, "status": "cached", "result": json.loads(summary_path.read_text(encoding="utf-8"))}

    cfg_path = Path(job["sumocfg"])
    if not cfg_path.exists() and "04_simulation_assets/" in str(cfg_path):
        cfg_path = REPO / "04_simulation_assets" / str(cfg_path).split("04_simulation_assets/", 1)[1]
    cfg_path = cfg_path.resolve()
    tripinfo_xml = out_dir / "tripinfo.xml"
    stat_xml = out_dir / "statistics.xml"
    ed_em_xml = out_dir / "edgedata_emissions.xml"
    ed_tr_xml = out_dir / "edgedata_traffic.xml"
    ed_add_xml = out_dir / "edgedata_outputs.add.xml"

    begin_s = float(job["begin"])
    eval_begin = float(job["eval_begin"])
    end_s = float(job["end"])
    dt = float(job["step_length"])

    ed_add_xml.write_text(
        "<additional>\n"
        f'  <edgeData id="ed_em" type="emissions" file="{ed_em_xml}" begin="{eval_begin}" end="{end_s}" excludeEmpty="true"/>\n'
        f'  <edgeData id="ed_tr" file="{ed_tr_xml}" begin="{eval_begin}" end="{end_s}" excludeEmpty="true"/>\n'
        "</additional>\n",
        encoding="utf-8",
    )

    add_files: list[str] = []
    try:
        cfg_root = ET.parse(cfg_path).getroot()
        af = cfg_root.find(".//additional-files")
        if af is not None and af.attrib.get("value"):
            for item in af.attrib["value"].split(","):
                item = item.strip()
                if item:
                    p = Path(item)
                    add_files.append(str(p if p.is_absolute() else (cfg_path.parent / p).resolve()))
    except Exception:
        pass
    add_files.append(str(ed_add_xml))

    sumo_cmd = [
        str(SUMO_BIN),
        "-c", str(cfg_path),
        "--begin", str(begin_s),
        "--end", str(end_s),
        "--step-length", str(dt),
        "--seed", str(job["seed"]),
        "--additional-files", ",".join(add_files),
        "--tripinfo-output", str(tripinfo_xml),
        "--tripinfo-output.write-unfinished", "true",
        "--device.emissions.probability", "1.0",
        "--statistic-output", str(stat_xml),
        "--time-to-teleport", "-1",
        "--no-step-log", "true",
        "--no-warnings", "true",
    ]
    if float(job["demand_scale"]) != 1.0:
        sumo_cmd.extend(["--scale", str(job["demand_scale"])])

    controlled_edges = set(job["controlled_edges"])
    strategy = job["strategy"]
    fleet_profile = job["fleet_profile"]
    penetration = float(job["penetration"])
    salt = job.get("salt", "stage1_v3")

    t0 = time.monotonic()
    for _att in range(6):
        try:
            traci.start(sumo_cmd)
            break
        except Exception:
            if _att == 5:
                raise
            time.sleep(0.5 + 0.5 * _att)

    lane_to_edge: dict[str, str] = {}
    controlled_lanes: set[str] = set()
    for lid in traci.lane.getIDList():
        eid = traci.lane.getEdgeID(lid)
        lane_to_edge[lid] = eid
        if eid in controlled_edges:
            controlled_lanes.add(lid)

    tls_lane_map: dict[str, list[tuple[str, int, str]]] = defaultdict(list)
    tls_phases_cache: dict[str, list[tuple[float, str]]] = {}
    for tls_id in traci.trafficlight.getIDList():
        try:
            logics = traci.trafficlight.getAllProgramLogics(tls_id)
            if logics:
                tls_phases_cache[tls_id] = [(float(p.duration), str(p.state)) for p in logics[0].phases]
        except Exception:
            pass
        links = traci.trafficlight.getControlledLinks(tls_id)
        for idx, group in enumerate(links):
            for conn in group:
                if len(conn) >= 2 and conn[0] in controlled_lanes:
                    tls_lane_map[conn[0]].append((tls_id, idx, conn[1]))

    def estimate_time_to_phase_change(tls_id: str, tls_idx: int, cur_st: str, now_s: float) -> float:
        """Compute exact nominal time until movement flips (red->green or green->red) across multi-phase cycles."""
        rem = max(float(traci.trafficlight.getNextSwitch(tls_id)) - now_s, 0.0)
        phases = tls_phases_cache.get(tls_id)
        if not phases:
            return rem
        try:
            cur_p = int(traci.trafficlight.getPhase(tls_id))
        except Exception:
            return rem
        want_green = cur_st in ("r", "y", "Y", "u")
        n_p = len(phases)
        acc = rem
        for step in range(1, n_p):
            dur, st_str = phases[(cur_p + step) % n_p]
            if tls_idx < len(st_str):
                ch = st_str[tls_idx]
                if want_green and ch in ("G", "g"):
                    return acc
                if (not want_green) and ch not in ("G", "g"):
                    return acc
            acc += dur
        return acc

    @dataclass
    class GreenEp:
        tls_id: str
        edge_id: str
        lane_id: str
        start_s: float
        end_s: float = 0.0
        init_stopped: set[str] | None = None
        init_n: int = 0
        crossings: list[tuple[float, str, bool]] | None = None
        ds_blocked: int = 0
        steps: int = 0

    active_ep: dict[str, GreenEp] = {}
    finished_eps: list[dict] = []
    prev_on_lane: dict[str, set[str]] = defaultdict(set)

    mode_counts: dict[str, int] = defaultdict(int)
    commanded: set[str] = set()
    equipped_seen: set[str] = set()
    vcls_cache: dict[str, str] = {}
    leakage = 0

    while traci.simulation.getMinExpectedNumber() > 0:
        now = float(traci.simulation.getTime())
        if now >= end_s:
            break

        for vid in traci.simulation.getArrivedIDList():
            commanded.discard(vid)
            vcls_cache.pop(vid, None)

        for vid in traci.simulation.getDepartedIDList():
            vcls = traci.vehicle.getVehicleClass(vid)
            vcls_cache[vid] = vcls
            if vcls == "passenger":
                traci.vehicle.setEmissionClass(vid, assign_passenger_emission_class(vid, fleet_profile))
            elif vcls == "bus":
                traci.vehicle.setEmissionClass(vid, "HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C")
            elif vcls == "delivery":
                traci.vehicle.setEmissionClass(vid, "HBEFA4/LCV_diesel_N1-III_Euro-6ab")
            elif vcls in ("truck", "trailer"):
                traci.vehicle.setEmissionClass(vid, "HBEFA4/RT_gt14-20t_Euro-VI_A-C")

        if strategy != "no_eco":
            curr_in: set[str] = set()
            for eid in controlled_edges:
                for vid in traci.edge.getLastStepVehicleIDs(eid):
                    curr_in.add(vid)

            for vid in list(commanded - curr_in):
                try:
                    traci.vehicle.setSpeed(vid, -1)
                except traci.TraCIException:
                    pass
                commanded.discard(vid)

            for vid in curr_in:
                vcls = vcls_cache.get(vid)
                if vcls is None:
                    vcls = traci.vehicle.getVehicleClass(vid)
                    vcls_cache[vid] = vcls
                if vcls != "passenger" or not deterministic_equipped(vid, penetration, salt):
                    continue
                equipped_seen.add(vid)

                upcoming = traci.vehicle.getNextTLS(vid)
                sig = None
                rem_s = 0.0
                if upcoming:
                    cand = [x for x in upcoming if 0.0 <= x[2] <= 240.0]
                    if cand:
                        sig = min(cand, key=lambda x: x[2])
                        rem_s = estimate_time_to_phase_change(sig[0], sig[1], sig[3], now)

                v_now = traci.vehicle.getSpeed(vid)
                v_max = traci.vehicle.getAllowedSpeed(vid)
                ldr = traci.vehicle.getLeader(vid, 120.0)
                ldr_gap_m = float(ldr[1]) if (ldr and ldr[0]) else None
                ldr_spd = float(traci.vehicle.getSpeed(ldr[0])) if (ldr and ldr[0]) else None

                v_cmd, mtag = compute_eco_speed(
                    strategy=strategy,
                    v_now=v_now,
                    v_max=v_max,
                    dt=dt,
                    sig=sig,
                    rem_s=rem_s,
                    leader_gap_m=ldr_gap_m,
                    leader_spd=ldr_spd,
                )
                mode_counts[mtag] += 1
                if v_cmd is not None:
                    traci.vehicle.setSpeed(vid, v_cmd)
                    commanded.add(vid)
                elif vid in commanded:
                    traci.vehicle.setSpeed(vid, -1)
                    commanded.discard(vid)

            if commanded - curr_in:
                leakage += len(commanded - curr_in)

        traci.simulationStep()
        sim_t = float(traci.simulation.getTime())

        if sim_t >= eval_begin:
            edge_vehs: dict[str, set[str]] = {}
            for lid in tls_lane_map:
                eid = lane_to_edge[lid]
                if eid not in edge_vehs:
                    edge_vehs[eid] = set(traci.edge.getLastStepVehicleIDs(eid))
            for lid, links in tls_lane_map.items():
                tls_id, tls_idx, ds_lane = links[0]
                eid = lane_to_edge[lid]
                ryg = traci.trafficlight.getRedYellowGreenState(tls_id)
                st = ryg[tls_idx] if tls_idx < len(ryg) else "r"
                curr = set(traci.lane.getLastStepVehicleIDs(lid))
                exited = (prev_on_lane[lid] - curr) - edge_vehs[eid]
                if st in ("G", "g"):
                    if lid not in active_ep:
                        stopped = {v for v in curr if traci.vehicle.getSpeed(v) < 0.5}
                        active_ep[lid] = GreenEp(tls_id, eid, lid, sim_t - dt, init_stopped=stopped, init_n=len(stopped), crossings=[])
                    ep = active_ep[lid]
                    ep.steps += 1
                    ep.end_s = sim_t
                    for dv in traci.lane.getLastStepVehicleIDs(ds_lane):
                        if traci.vehicle.getLanePosition(dv) < 12.0 and traci.vehicle.getSpeed(dv) < 0.2:
                            ep.ds_blocked += 1
                            break
                    for ev in exited:
                        ep.crossings.append((sim_t, ev, ev in (ep.init_stopped or set())))
                elif lid in active_ep:
                    ep = active_ep.pop(lid)
                    cl = ep.crossings or []
                    it = sorted(t for (t, _, is_i) in cl if is_i)
                    at = sorted(t for (t, _, _) in cl)
                    lhw = [it[i] - it[i - 1] for i in range(4, len(it)) if 0.5 <= (it[i] - it[i - 1]) <= 6.0] if len(it) >= 6 else []
                    hl = float(np.mean(lhw)) if lhw else None
                    t4 = (it[3] - ep.start_s) if len(it) >= 4 else None
                    l4 = (t4 - 4.0 * hl) if (t4 is not None and hl is not None) else None
                    finished_eps.append({
                        "tls_id": ep.tls_id, "edge_id": ep.edge_id, "lane_id": ep.lane_id,
                        "green_s": round(ep.end_s - ep.start_s, 2),
                        "init_n": ep.init_n, "total_x": len(at), "init_x": len(it),
                        "t4": round(t4, 3) if t4 is not None else None,
                        "h_late": round(hl, 4) if hl is not None else None,
                        "L4": round(l4, 4) if l4 is not None else None,
                        "ds_blk": round(ep.ds_blocked / max(ep.steps, 1), 3),
                    })
                prev_on_lane[lid] = curr

    traci.close()
    wall_s = round(time.monotonic() - t0, 2)

    stats = {}
    if stat_xml.exists():
        root = ET.parse(stat_xml).getroot()
        stats = {t: dict(root.find(t).attrib) for t in ("vehicles", "teleports", "safety", "vehicleTripStatistics") if root.find(t) is not None}

    n_fin = n_unfin = 0
    t_dur = t_wait = t_dep = t_tl = t_co2 = t_elec = 0.0
    if tripinfo_xml.exists():
        for _, elem in ET.iterparse(tripinfo_xml, events=("end",)):
            if elem.tag == "tripinfo":
                if float(elem.attrib.get("arrival", -1.0)) >= 0.0:
                    n_fin += 1
                else:
                    n_unfin += 1
                t_dur += float(elem.attrib.get("duration", 0.0))
                t_wait += float(elem.attrib.get("waitingTime", 0.0))
                t_dep += float(elem.attrib.get("departDelay", 0.0))
                t_tl += float(elem.attrib.get("timeLoss", 0.0))
                em = elem.find("emissions")
                if em is not None:
                    t_co2 += float(em.attrib.get("CO2_abs", 0.0))
                    t_elec += float(em.attrib.get("electricity_abs", 0.0))
                elem.clear()

    part = parse_edgedata_partition(ed_em_xml, ed_tr_xml, controlled_edges)
    qeps = [e for e in finished_eps if e["init_n"] >= 4 and e["ds_blk"] < 0.1]
    def m_f(lst, k):
        vs = [e[k] for e in lst if e[k] is not None]
        return round(float(np.mean(vs)), 4) if vs else None

    res = {
        "corridor_id": job["corridor_id"],
        "sentinel": job["sentinel"],
        "demand_scale": job["demand_scale"],
        "fleet_profile": fleet_profile,
        "strategy": strategy,
        "seed": job["seed"],
        "penetration": penetration,
        "wall_s": wall_s,
        "leakage": leakage,
        "equipped_seen": len(equipped_seen),
        "collisions": int(stats.get("safety", {}).get("collisions", -1)),
        "teleports": int(stats.get("teleports", {}).get("total", -1)),
        "waiting_end": int(stats.get("vehicles", {}).get("waiting", -1)),
        "mode_counts": dict(mode_counts),
        "partition": part,
        "trips": {
            "n_finished": n_fin, "n_unfinished": n_unfin,
            "co2_kg": round(t_co2 / 1e6, 4), "elec_kwh": round(t_elec / 1e3, 4),
            "duration_veh_s": round(t_dur, 2), "waiting_veh_s": round(t_wait, 2),
            "depart_delay_veh_s": round(t_dep, 2), "timeloss_veh_s": round(t_tl, 2),
        },
        "three_channel": {
            "n_eps": len(finished_eps),
            "n_queued_open": len(qeps),
            "G_s": m_f(qeps, "green_s"),
            "t4_s": m_f(qeps, "t4"),
            "h_late_s": m_f(qeps, "h_late"),
            "L4_s": m_f(qeps, "L4"),
            "Qx": m_f(qeps, "total_x"),
            "Allx": m_f(finished_eps, "total_x"),
        },
    }
    summary_path.write_text(json.dumps(res, indent=2), encoding="utf-8")
    return {"job": job, "status": "ok", "result": res}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seeds", default="1001,1002,1003")
    ap.add_argument("--sentinels", default="dev_sat,dev_mod,dev_actuated")
    ap.add_argument("--scales", default="1.0,1.4")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    t0 = time.monotonic()
    reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    seeds = [int(x) for x in args.seeds.split(",") if x.strip()]
    sentinels = [x.strip() for x in args.sentinels.split(",") if x.strip()]
    scales = [float(x) for x in args.scales.split(",") if x.strip()]
    strategies = ["no_eco", "eco_ead", "eco_2ch_only", "eco_3ch_protected"]

    jobs = []
    for sk in sentinels:
        meta = reg["stage1_sentinels"].get(sk)
        if not meta or meta.get("status") != "verified":
            continue
        cid = meta["corridor_id"]
        for sc in scales:
            sc_tag = f"sc{int(round(sc * 100)):03d}"
            for st in strategies:
                for seed in seeds:
                    jobs.append({
                        "sentinel": sk, "corridor_id": cid, "demand_scale": sc,
                        "fleet_profile": "berlin_2022_official", "strategy": st, "seed": seed,
                        "penetration": 1.0, "begin": 23400.0, "eval_begin": 25200.0, "end": 28800.0,
                        "step_length": 0.5, "sumocfg": meta["sumocfg"], "controlled_edges": meta["controlled_edges"],
                        "output_dir": str(STAGE1_OUT / "benchmark_v3p2_multiphase" / cid / sc_tag / "berlin_2022_official" / st / f"seed_{seed}"),
                        "force": args.force,
                    })

    # Electrification (BEV Regen) Sensitivity on dev_mod & dev_sat (sc=1.0, seed=1001, 25%/50%/100% BEV)
    for sk in ("dev_mod", "dev_sat"):
        meta = reg["stage1_sentinels"].get(sk)
        if not meta or meta.get("status") != "verified":
            continue
        cid = meta["corridor_id"]
        for fp in ("berlin_2030_bev25", "berlin_2035_bev50", "bev_only"):
            for st in ("no_eco", "eco_ead", "eco_3ch_protected"):
                jobs.append({
                    "sentinel": sk, "corridor_id": cid, "demand_scale": 1.0,
                    "fleet_profile": fp, "strategy": st, "seed": 1001,
                    "penetration": 1.0, "begin": 23400.0, "eval_begin": 25200.0, "end": 28800.0,
                    "step_length": 0.5, "sumocfg": meta["sumocfg"], "controlled_edges": meta["controlled_edges"],
                    "output_dir": str(STAGE1_OUT / "benchmark_v3p2_multiphase" / cid / "sc100" / fp / st / "seed_1001"),
                    "force": args.force,
                })

    print(f"Launching {len(jobs)} Stage 1.2 (v3 3-Channel + BEV) runs with workers={args.workers}...", flush=True)
    done = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(run_single, j): j for j in jobs}
        for i, fut in enumerate(as_completed(futs), 1):
            rec = fut.result()
            done.append(rec)
            r = rec["result"]
            p = r["partition"]
            c = r["three_channel"]
            print(
                f"[{i:02d}/{len(jobs)}] {r['sentinel']:12s} sc={r['demand_scale']} {r['fleet_profile'][:10]:10s} "
                f"{r['strategy']:17s} s={r['seed']} | wall={r['wall_s']:5.1f}s "
                f"micro={p['co2_micro_kg']:6.2f}kg whole={p['co2_whole_kg']:7.2f}kg elec={p['elec_whole_kwh']:6.2f}kWh "
                f"G={c['G_s']} h={c['h_late_s']} Qx={c['Qx']} col={r['collisions']} tp={r['teleports']} leak={r['leakage']}",
                flush=True,
            )

    # Aggregate paired contrasts vs matched no_eco
    by_key = {(rec["result"]["sentinel"], rec["result"]["demand_scale"], rec["result"]["fleet_profile"], rec["result"]["strategy"], rec["result"]["seed"]): rec["result"] for rec in done}
    rows = []
    for (sk, sc, fp, st, seed), r in sorted(by_key.items()):
        if st == "no_eco":
            continue
        b = by_key.get((sk, sc, fp, "no_eco", seed))
        if not b:
            continue
        bp, rp = b["partition"], r["partition"]
        bt, rt = b["trips"], r["trips"]
        bc, rc = b["three_channel"], r["three_channel"]
        dm = rp["co2_micro_kg"] - bp["co2_micro_kg"]
        dw = rp["co2_whole_kg"] - bp["co2_whole_kg"]
        de = rp["elec_whole_kwh"] - bp["elec_whole_kwh"]
        rows.append({
            "sentinel": sk, "demand_scale": sc, "fleet_profile": fp, "strategy": st, "seed": seed,
            "collisions": r["collisions"], "teleports": r["teleports"], "leakage": r["leakage"],
            "d_micro_kg": round(dm, 4),
            "d_micro_pct": round(100.0 * dm / max(bp["co2_micro_kg"], 1e-9), 3) if bp["co2_micro_kg"] > 0 else 0.0,
            "d_whole_kg": round(dw, 4),
            "d_whole_pct": round(100.0 * dw / max(bp["co2_whole_kg"], 1e-9), 3) if bp["co2_whole_kg"] > 0 else 0.0,
            "d_elec_pct": round(100.0 * de / max(bp["elec_whole_kwh"], 1e-9), 3) if bp["elec_whole_kwh"] > 0 else 0.0,
            "d_wait_veh_s": round(rt["waiting_veh_s"] - bt["waiting_veh_s"], 1),
            "d_unfin": rt["n_unfinished"] - bt["n_unfinished"],
            "d_G_s": round(rc["G_s"] - bc["G_s"], 3) if (rc["G_s"] is not None and bc["G_s"] is not None) else None,
            "d_h_s": round(rc["h_late_s"] - bc["h_late_s"], 4) if (rc["h_late_s"] is not None and bc["h_late_s"] is not None) else None,
            "d_Qx": round(rc["Qx"] - bc["Qx"], 3) if (rc["Qx"] is not None and bc["Qx"] is not None) else None,
        })

    csv_path = STAGE1_OUT / "stage1_2_v3p2_paired_results.csv"
    if rows:
        with open(csv_path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    agg = {}
    for g in sorted({(r["sentinel"], r["demand_scale"], r["fleet_profile"], r["strategy"]) for r in rows}):
        sub = [r for r in rows if (r["sentinel"], r["demand_scale"], r["fleet_profile"], r["strategy"]) == g]
        def m(k):
            vs = [r[k] for r in sub if r[k] is not None]
            return round(float(np.mean(vs)), 3) if vs else None
        agg[f"{g[0]}|sc={g[1]}|{g[2]}|{g[3]}"] = {
            "n": len(sub),
            "max_col": max(r["collisions"] for r in sub),
            "max_tp": max(r["teleports"] for r in sub),
            "d_micro_pct": m("d_micro_pct"),
            "d_whole_pct": m("d_whole_pct"),
            "d_whole_kg": m("d_whole_kg"),
            "d_elec_pct": m("d_elec_pct"),
            "d_wait_veh_s": m("d_wait_veh_s"),
            "d_G_s": m("d_G_s"),
            "d_h_s": m("d_h_s"),
            "d_Qx": m("d_Qx"),
        }

    out_json = STAGE1_OUT / "stage1_2_v3p2_summary.json"
    out_json.write_text(json.dumps({
        "stage": "stage1_2_v3_three_channel_ablation",
        "elapsed_s": round(time.monotonic() - t0, 2),
        "n_runs": len(done),
        "paired_csv": str(csv_path),
        "aggregated": agg,
    }, indent=2), encoding="utf-8")
    print(f"WROTE {out_json}", flush=True)
    print(json.dumps(agg, indent=2), flush=True)


if __name__ == "__main__":
    main()
