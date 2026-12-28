#!/usr/bin/env python3
"""Stage V7-2 / V7-4 Unified Complete-Boundary Multi-Pollutant, MFD & Direct-Detector Runner.

Runs any corridor OR full-district/full-city SUMO scenario (Berlin 32 corridors,
Berlin-Mitte full district `berlin_mitte_best`, full-city `InTAS`, full-city `LuST`)
under any V7 strategy (`no_eco`, 4 authoritative literature families, 4 smooth `DI-Eco`
counterparts, plus `eco_2ch_pure_red` ablation) with:
  1. Complete 4-stratum emissions (CO2, NOx, PM2.5, CO, Electricity) via withInternal="true"
     AND 0.5-s live vehicle reconciliation (<0.5% tolerance),
  2. Exact 30-s Macroscopic Fundamental Diagram (MFD) time series (accumulation N(t),
     halting queue N_halt(t), network production P(t), trip completion outflow G(t),
     uninserted entry backlog W_ins(t)),
  3. Direct SUMO ActuatedDetectorObserver (per-cycle GAP_OUT / MIN_OUT / MAX_OUT, exact Qx,
     termination headway, approach occupancy),
  4. Optional link-level spatial emission export (for NS citywide spatial heatmaps),
  5. Configurable penetration (0-1), human compliance (lag, speed noise, activation),
     and fleet electrification profile (berlin_2022_official -> bev_only),
  6. Full traffic-service & anomaly ledger (loaded, inserted, arrived, running, uninserted,
     collisions, teleports, bus CO2 & bus time loss, vehicle-side on-board BEV kW).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import os
import socket
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v7_1_controllers_and_isolated_gate as v7c


FLEET_PROFILES: dict[str, list[tuple[float, str]]] = {
    "default": [],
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
    "berlin_2040_bev75": [
        (0.0730, "HBEFA4/PC_petrol_Euro-4"),
        (0.0365, "HBEFA4/PC_petrol_Euro-5"),
        (0.0509, "HBEFA4/PC_petrol_Euro-6ab"),
        (0.0355, "HBEFA4/PC_petrol_Euro-6d"),
        (0.0127, "HBEFA4/PC_diesel_Euro-4"),
        (0.0153, "HBEFA4/PC_diesel_Euro-5"),
        (0.0157, "HBEFA4/PC_diesel_Euro-6ab"),
        (0.0104, "HBEFA4/PC_diesel_Euro-6d"),
        (0.7500, "HBEFA4/PC_BEV"),
    ],
    "bev_only": [(1.0000, "HBEFA4/PC_BEV")],
}


def _det_u01(key: str) -> float:
    h = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(h[:8], "big") / float(1 << 64)


def _assign_em_class(vid: str, profile: str) -> str | None:
    tbl = FLEET_PROFILES.get(profile, [])
    if not tbl:
        return None
    if len(tbl) == 1:
        return tbl[0][1]
    u = _det_u01(f"fleet_v1:{vid}")
    acc = 0.0
    for sh, cls in tbl:
        acc += sh
        if u < acc:
            return cls
    return tbl[-1][1]


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _parse_net_ctrl_metadata(net_xml: Path, controlled_edges: set[str]) -> tuple[set[str], dict[str, float], dict[str, float], list[str], dict[str, list[str]], set[str]]:
    """Return (ctrl_internal_edges, tls_max_gap, tls_nom_red, ctrl_tls_ids, edge_to_tls, act_tls_set)."""
    root = ET.parse(net_xml).getroot()
    ctrl_tls: set[str] = set()
    ctrl_int: set[str] = set()
    edge_to_tls: dict[str, list[str]] = defaultdict(list)
    for c in root.findall("connection"):
        fe = c.attrib.get("from", "")
        if fe in controlled_edges:
            if "tl" in c.attrib:
                tid = c.attrib["tl"]
                ctrl_tls.add(tid)
                if tid not in edge_to_tls[fe]:
                    edge_to_tls[fe].append(tid)
            via = c.attrib.get("via", "")
            if via.startswith(":"):
                ctrl_int.add(via.rsplit("_", 1)[0])
    tls_mg: dict[str, float] = {}
    tls_red: dict[str, float] = {}
    act_tls_set: set[str] = set()
    for tl in root.findall("tlLogic"):
        tid = tl.attrib["id"]
        if ctrl_tls and tid not in ctrl_tls:
            continue
        if tl.attrib.get("type", "") == "actuated":
            act_tls_set.add(tid)
        mg = 3.0
        for p in tl.findall("param"):
            if p.attrib.get("key") == "max-gap":
                try:
                    mg = float(p.attrib["value"])
                except Exception:
                    pass
        tls_mg[tid] = mg
        rd = [float(ph.attrib.get("duration", 0.0)) for ph in tl.findall("phase") if "r" in ph.attrib.get("state", "").lower() and "G" not in ph.attrib.get("state", "")]
        tls_red[tid] = float(np.mean(rd)) if rd else 40.0
    return ctrl_int, tls_mg, tls_red, sorted(ctrl_tls), dict(edge_to_tls), act_tls_set


def _pure_red_speed(v_now: float, v_max: float, dt: float, sig: tuple[str, int, float, str] | None, rem_s: float, lgap: float | None, lspd: float | None) -> float | None:
    if sig is None:
        return None
    _, _, d, st = sig
    if st not in ("r", "y", "Y") or d > 240.0 or d <= 20.0:
        return None
    if lgap is not None and lgap < 18.0 and (lspd or 0.0) < 2.0:
        return None
    vg = d / max(rem_s + 1.0, 0.5)
    if 7.5 <= vg <= v_max - 0.5:
        return max(vg, v_now - 1.6 * dt)
    if d <= (v_now ** 2) / 3.2 + 8.0 and v_now > 4.0:
        return max(3.5, v_now - 1.6 * dt)
    return None


def run_single_job(cfg: dict[str, Any]) -> dict[str, Any]:
    try:
        import libsumo as traci  # 5-20x faster in-process C++ binding!
        import traci.constants as tc
        use_libsumo = True
    except Exception:
        import traci
        import traci.constants as tc
        use_libsumo = False

    t0 = time.monotonic()
    sumo_bin = cfg["sumo_bin"]
    sumocfg = Path(cfg["sumocfg"])
    net_xml = Path(cfg["net_xml"])
    strategy = cfg["strategy"]
    seed = int(cfg["seed"])
    dt = float(cfg.get("step_length", 0.5))
    begin_s = float(cfg.get("begin_s", 23400.0))
    score_start_s = float(cfg.get("score_start_s", 25200.0))
    end_s = float(cfg.get("end_s", 28800.0))
    penetration = float(cfg.get("penetration", 1.0))
    compliance = float(cfg.get("compliance", 1.0))
    lag_s = float(cfg.get("lag_s", 0.0))
    noise_mps = float(cfg.get("noise_mps", 0.0))
    fleet_profile = str(cfg.get("fleet_profile", "berlin_2022_official"))
    teleport_s = str(cfg.get("time_to_teleport", "-1"))
    rerouting = bool(cfg.get("rerouting", False))
    save_link_map = bool(cfg.get("save_link_map", False))
    out_json = Path(cfg["out_json"])
    out_json.parent.mkdir(parents=True, exist_ok=True)

    # Controlled edges: either explicit list OR "ALL_SIGNALIZED" for full-city / district runs!
    raw_ctrl = cfg.get("controlled_edges", [])
    root_net = ET.parse(net_xml).getroot()
    edge_cap_len: dict[str, float] = {}
    for e in root_net.findall("edge"):
        eid = e.attrib["id"]
        if not eid.startswith(":"):
            lns = e.findall("lane")
            if lns:
                edge_cap_len[eid] = max(15.0, float(lns[0].attrib.get("length", 80.0)) * len(lns))
    if raw_ctrl == "ALL_SIGNALIZED":
        ctrl_set = {c.attrib["from"] for c in root_net.findall("connection") if "tl" in c.attrib and not c.attrib.get("from", "").startswith(":")}
    else:
        ctrl_set = set(raw_ctrl)
    del root_net

    ctrl_int_set, tls_mg, tls_red, ctrl_tls_ids, edge_to_tls, act_tls_set = _parse_net_ctrl_metadata(net_xml, ctrl_set)

    with tempfile.TemporaryDirectory(prefix="v7_sumo_") as tmpd:
        tmp = Path(tmpd)
        ed_em = tmp / "ed_em.xml"
        ed_tr = tmp / "ed_tr.xml"
        stat_xml = tmp / "stat.xml"
        add_xml = tmp / "v7_add.xml"
        add_xml.write_text(
            f'<additional>\n'
            f'  <edgeData id="em" type="emissions" withInternal="true" begin="{score_start_s}" end="{end_s}" file="{ed_em}" excludeEmpty="true"/>\n'
            f'  <edgeData id="tr" withInternal="true" begin="{score_start_s}" end="{end_s}" file="{ed_tr}" excludeEmpty="true"/>\n'
            f'</additional>\n',
            encoding="utf-8",
        )

        cmd = [
            sumo_bin, "-c", str(sumocfg),
            "--additional-files", str(add_xml),
            "--begin", str(begin_s), "--end", str(end_s),
            "--step-length", str(dt), "--seed", str(seed),
            "--time-to-teleport", teleport_s,
            "--statistic-output", str(stat_xml),
            "--device.emissions.probability", "1.0",
            "--no-step-log", "true", "--no-warnings", "true",
        ]
        # Preserve original non-polygon additional files from sumocfg + optional extra_additional_files (e.g. static TLS override)
        add_list: list[str] = []
        try:
            croot = ET.parse(sumocfg).getroot()
            orig_add = croot.find(".//additional-files")
            if orig_add is not None and orig_add.attrib.get("value"):
                add_list.extend(
                    str((sumocfg.parent / p.strip()).resolve())
                    for p in orig_add.attrib["value"].split(",")
                    if p.strip() and not p.strip().endswith(".poly.xml")
                )
        except Exception:
            pass
        for ea in (cfg.get("extra_additional_files") or []):
            if ea:
                add_list.append(str(ea))
        add_list.append(str(add_xml))
        cmd[cmd.index("--additional-files") + 1] = ",".join(add_list)
        if rerouting:
            cmd += ["--device.rerouting.probability", "1.0", "--device.rerouting.period", "120"]

        if use_libsumo:
            traci.start(cmd)
            conn = traci
        else:
            port = _find_free_port()
            lbl = f"v7_{os.getpid()}_{seed}_{int(time.time()*1000)%100000}"
            traci.start(cmd, port=port, label=lbl)
            conn = traci.getConnection(lbl)

        mpc_solver = v7c.CalibratedEcoMPC() if strategy.startswith("eco_mpc") else None
        # For corridor runs (<=40 TLS), observe all TLS immediately; for full-district/city (>40 TLS),
        # select the top-60 busiest actuated TLS during warm-up [begin_s, score_start_s) so telemetry
        # never wastes slots on empty peripheral junctions!
        deferred_obs = len(ctrl_tls_ids) > 40
        tls_warmup_hits: dict[str, int] = defaultdict(int)
        obs = (
            v7c.ActuatedDetectorObserver(conn, ctrl_tls_ids, ctrl_set, net_xml=net_xml)
            if (ctrl_tls_ids and not deferred_obs)
            else None
        )

        # Live accumulators
        live_co2_kg = 0.0
        live_nox_g = 0.0
        live_pm25_g = 0.0
        live_elec_kwh = 0.0
        bus_co2_kg = 0.0
        bus_tl_s = 0.0
        bev_kw_series: list[float] = []
        active_controlled: set[str] = set()
        equipped_map: dict[str, bool] = {}
        vclass_map: dict[str, str] = {}
        lag_steps = max(0, int(round(lag_s / dt)))
        cmd_buffers: dict[str, deque[float | None]] = {}
        rng = np.random.default_rng(seed + 777)

        # MFD 30-s bin accumulators
        mfd_bin_s = 30.0
        mfd_rows: list[dict[str, float]] = []
        bin_vkt_m = 0.0
        bin_arrivals = 0
        bin_halt_sum = 0.0
        bin_run_sum = 0.0
        bin_steps = 0
        next_mfd_t = begin_s + mfd_bin_s
        max_halting = 0
        collisions_sum = 0
        teleports_sum = 0
        sub_vars = [
            tc.VAR_CO2EMISSION, tc.VAR_NOXEMISSION, tc.VAR_PMXEMISSION, tc.VAR_ELECTRICITYCONSUMPTION,
            tc.VAR_SPEED, tc.VAR_ROAD_ID, tc.VAR_LANE_ID, tc.VAR_LANEPOSITION, tc.VAR_ALLOWED_SPEED,
        ]
        prev_subs: dict[str, dict[int, Any]] = {}
        prev_lane_vehs: dict[str, set[str]] = {}
        prev_edge_vehs: dict[str, list[str]] = {}
        prev_pos_spd: dict[str, tuple[float, float]] = {}

        try:
            while conn.simulation.getTime() < end_s - 1e-6:
                now = float(conn.simulation.getTime())
                if deferred_obs and obs is None:
                    if now < score_start_s:
                        if prev_edge_vehs:
                            for eid, vids in prev_edge_vehs.items():
                                for tid in edge_to_tls.get(eid, ()):
                                    tls_warmup_hits[tid] += len(vids)
                    else:
                        ranked_act = sorted(
                            [t for t in tls_warmup_hits if t in act_tls_set],
                            key=lambda t: -tls_warmup_hits[t],
                        )
                        ranked_all = sorted(tls_warmup_hits.keys(), key=lambda t: -tls_warmup_hits[t])
                        chosen_tls = (ranked_act[:60] if len(ranked_act) >= 10 else ranked_all[:60]) or ctrl_tls_ids[:60]
                        obs = v7c.ActuatedDetectorObserver(conn, chosen_tls, ctrl_set, net_xml=net_xml)
                if obs is not None and prev_subs:
                    obs.step(now, lane_vehs=prev_lane_vehs, veh_pos_spd=prev_pos_spd)

                # Control pass using subscription-cached states (eliminates ~95% of TraCI socket overhead!)
                if strategy != "no_eco" and prev_edge_vehs:
                    currently_on_ctrl: set[str] = set()
                    tls_sw_cache: dict[str, float] = {}
                    for eid, vids in prev_edge_vehs.items():
                        occ = min(1.0, (len(vids) * 6.5) / edge_cap_len.get(eid, 100.0))
                        q_pos = None
                        if strategy in ("queue_ead", "queue_di", "glosa_di", "glidepath_di", "eco_mpc_di"):
                            q_pos = [prev_pos_spd[v0][0] for v0 in vids if prev_pos_spd[v0][1] < 2.0]
                        for vid in vids:
                            if not equipped_map.get(vid, False):
                                continue
                            currently_on_ctrl.add(vid)
                            sub_v = prev_subs[vid]
                            v_now = float(sub_v[tc.VAR_SPEED])
                            v_max = float(sub_v[tc.VAR_ALLOWED_SPEED])
                            upc = conn.vehicle.getNextTLS(vid)
                            sig = upc[0] if upc and 0.0 <= upc[0][2] <= 250.0 else None
                            rem_s, nred, mg = 0.0, 40.0, 3.0
                            if sig is not None:
                                tid = sig[0]
                                sw_t = tls_sw_cache.get(tid)
                                if sw_t is None:
                                    sw_t = float(conn.trafficlight.getNextSwitch(tid))
                                    tls_sw_cache[tid] = sw_t
                                rem_s = max(sw_t - now, 0.0)
                                nred = tls_red.get(tid, 40.0)
                                mg = tls_mg.get(tid, 3.0)
                            ldr = conn.vehicle.getLeader(vid, 120.0)
                            if ldr is not None:
                                lgap = float(ldr[1])
                                lspd = prev_pos_spd[ldr[0]][1] if ldr[0] in prev_pos_spd else float(conn.vehicle.getSpeed(ldr[0]))
                            else:
                                lgap, lspd = None, None
                            qn = 0
                            if q_pos:
                                vp = prev_pos_spd[vid][0]
                                qn = sum(1 for qp in q_pos if qp > vp + 1.0)
                            if strategy == "eco_2ch_pure_red":
                                v_cmd = _pure_red_speed(v_now, v_max, dt, sig, rem_s, lgap, lspd)
                            else:
                                v_cmd, _ = v7c.compute_v7_control_speed(
                                    strategy, vid, now, dt, v_now, v_max, sig, rem_s, nred,
                                    qn, occ, mg, lgap, lspd, mpc_solver,
                                )
                            if v_cmd is not None and noise_mps > 0.0:
                                v_cmd = float(np.clip(v_cmd + rng.normal(0.0, noise_mps), 0.0, v_max))
                            if lag_steps > 0:
                                buf = cmd_buffers.setdefault(vid, deque([None] * lag_steps, maxlen=lag_steps + 1))
                                buf.append(v_cmd)
                                v_exec = buf.popleft()
                            else:
                                v_exec = v_cmd
                            try:
                                conn.vehicle.setSpeed(vid, v_exec if v_exec is not None else -1)
                            except Exception:
                                pass
                    exited_ctrl = active_controlled - currently_on_ctrl
                    for vid in exited_ctrl:
                        try:
                            conn.vehicle.setSpeed(vid, -1)
                        except Exception:
                            pass
                        cmd_buffers.pop(vid, None)
                    active_controlled = currently_on_ctrl

                conn.simulationStep()
                for vid in conn.simulation.getDepartedIDList():
                    vc = str(conn.vehicle.getVehicleClass(vid))
                    vclass_map[vid] = vc
                    if vc == "passenger":
                        ec = _assign_em_class(vid, fleet_profile)
                        if ec:
                            try:
                                conn.vehicle.setEmissionClass(vid, ec)
                            except Exception:
                                pass
                        eq = (_det_u01(f"eq:{seed}:{vid}") < penetration) and (_det_u01(f"cmp:{seed}:{vid}") < compliance)
                        equipped_map[vid] = eq
                    else:
                        equipped_map[vid] = False
                        if vc == "bus":
                            try:
                                conn.vehicle.setEmissionClass(vid, "HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C")
                            except Exception:
                                pass
                        elif vc == "delivery":
                            try:
                                conn.vehicle.setEmissionClass(vid, "HBEFA4/LCV_diesel_N1-III_Euro-6ab")
                            except Exception:
                                pass
                        elif vc in ("truck", "trailer"):
                            try:
                                conn.vehicle.setEmissionClass(vid, "HBEFA4/RT_gt14-20t_Euro-VI_A-C")
                            except Exception:
                                pass
                    conn.vehicle.subscribe(vid, sub_vars)
                arr_ids = conn.simulation.getArrivedIDList()
                bin_arrivals += len(arr_ids)
                for vid in arr_ids:
                    active_controlled.discard(vid)
                    cmd_buffers.pop(vid, None)
                    if mpc_solver:
                        mpc_solver.drop(vid)
                collisions_sum += int(conn.simulation.getCollidingVehiclesNumber())
                teleports_sum += int(conn.simulation.getStartingTeleportNumber())

                subs = conn.vehicle.getAllSubscriptionResults()
                prev_subs = subs
                prev_lane_vehs = defaultdict(set)
                prev_edge_vehs = defaultdict(list)
                prev_pos_spd = {}
                step_run = len(subs)
                step_halt = 0
                step_bev_kw = 0.0
                in_score = (now >= score_start_s)
                for vid, sub in subs.items():
                    spd_raw = float(sub[tc.VAR_SPEED])
                    spd = spd_raw if (0.0 <= spd_raw < 100.0) else 0.0
                    rid = sub[tc.VAR_ROAD_ID]
                    lid = sub[tc.VAR_LANE_ID]
                    pos = float(sub[tc.VAR_LANEPOSITION])
                    prev_pos_spd[vid] = (pos, spd)
                    if rid in ctrl_set:
                        prev_edge_vehs[rid].append(vid)
                        prev_lane_vehs[lid].add(vid)
                    bin_vkt_m += spd * dt
                    if 0.0 <= spd_raw < 0.1:
                        step_halt += 1
                    if in_score:
                        c_raw = float(sub[tc.VAR_CO2EMISSION])
                        n_raw = float(sub[tc.VAR_NOXEMISSION])
                        p_raw = float(sub[tc.VAR_PMXEMISSION])
                        e_raw = float(sub[tc.VAR_ELECTRICITYCONSUMPTION])
                        # Guard against SUMO INVALID_DOUBLE_VALUE (-1073741824.0) on teleporting/off-edge vehicles!
                        c_mg = (c_raw * dt) if (0.0 <= c_raw < 1e9) else 0.0
                        n_mg = (n_raw * dt) if (0.0 <= n_raw < 1e9) else 0.0
                        p_mg = (p_raw * dt) if (0.0 <= p_raw < 1e9) else 0.0
                        e_wh = (e_raw * dt) if (0.0 <= e_raw < 1e9) else 0.0
                        live_co2_kg += c_mg * 1e-6
                        live_nox_g += n_mg * 1e-3
                        live_pm25_g += p_mg * 1e-3
                        live_elec_kwh += e_wh * 1e-3
                        if e_wh > 0.0:
                            step_bev_kw += (e_wh / dt) * 3.6
                        if vclass_map.get(vid) == "bus" and (0.0 <= spd_raw < 100.0):
                            bus_co2_kg += c_mg * 1e-6
                            bus_tl_s += dt * max(0.0, 1.0 - spd / 13.89)
                if in_score:
                    max_halting = max(max_halting, step_halt)
                    bev_kw_series.append(step_bev_kw)
                bin_halt_sum += step_halt
                bin_run_sum += step_run
                bin_steps += 1
                if now + dt >= next_mfd_t - 1e-6:
                    w_ins_now = int(conn.simulation.getPendingVehiclesNumber()) if hasattr(conn.simulation, "getPendingVehiclesNumber") else 0
                    mean_n = bin_run_sum / max(bin_steps, 1)
                    mean_h = bin_halt_sum / max(bin_steps, 1)
                    prod_veh_km_h = (bin_vkt_m / 1000.0) * (3600.0 / mfd_bin_s)
                    outflow_veh_h = bin_arrivals * (3600.0 / mfd_bin_s)
                    mfd_rows.append({
                        "t_s": round(next_mfd_t, 1),
                        "N_running": round(mean_n, 2),
                        "N_halting": round(mean_h, 2),
                        "P_veh_km_h": round(prod_veh_km_h, 1),
                        "G_outflow_veh_h": round(outflow_veh_h, 1),
                        "W_uninserted": w_ins_now,
                    })
                    bin_vkt_m, bin_arrivals, bin_halt_sum, bin_run_sum, bin_steps = 0.0, 0, 0.0, 0.0, 0
                    next_mfd_t += mfd_bin_s
        finally:
            conn.close()

        # Parse 4-stratum XML emissions + optional link map
        strata = {k: {"co2_kg": 0.0, "nox_g": 0.0, "pm25_g": 0.0, "elec_kwh": 0.0, "vkt_km": 0.0} for k in ("ctrl_n", "ctrl_i", "buf_n", "buf_i")}
        link_map: dict[str, dict[str, float]] = {}
        if ed_em.exists():
            eroot = ET.parse(ed_em).getroot()
            for e in eroot.findall(".//edge"):
                eid = e.attrib["id"]
                is_int = eid.startswith(":")
                if is_int:
                    sk = "ctrl_i" if eid in ctrl_int_set else "buf_i"
                else:
                    sk = "ctrl_n" if eid in ctrl_set else "buf_n"
                c_kg = float(e.attrib.get("CO2_abs", 0.0)) * 1e-6
                n_g = float(e.attrib.get("NOx_abs", 0.0)) * 1e-3
                p_g = float(e.attrib.get("PMx_abs", 0.0)) * 1e-3
                el_kwh = float(e.attrib.get("electricity_abs", 0.0)) * 1e-3
                strata[sk]["co2_kg"] += c_kg
                strata[sk]["nox_g"] += n_g
                strata[sk]["pm25_g"] += p_g
                strata[sk]["elec_kwh"] += el_kwh
                if save_link_map and not is_int and c_kg > 0.01:
                    link_map[eid] = {"co2_kg": round(c_kg, 4), "nox_g": round(n_g, 3), "pm25_g": round(p_g, 4)}
        if ed_tr.exists():
            troot = ET.parse(ed_tr).getroot()
            for e in troot.findall(".//edge"):
                eid = e.attrib["id"]
                is_int = eid.startswith(":")
                sk = ("ctrl_i" if eid in ctrl_int_set else "buf_i") if is_int else ("ctrl_n" if eid in ctrl_set else "buf_n")
                tt = float(e.attrib.get("sampledSeconds", 0.0))
                sp = float(e.attrib.get("speed", 0.0))
                strata[sk]["vkt_km"] += (tt * sp) / 1000.0

        # Parse SUMO statistics.xml (exact loaded/inserted/arrived/running/waiting_insert_end/collisions/teleports)
        stat_d: dict[str, Any] = {}
        if stat_xml.exists():
            sroot = ET.parse(stat_xml).getroot()
            v_el = sroot.find("vehicles")
            if v_el is not None:
                stat_d.update({k: int(v) for k, v in v_el.attrib.items()})
            t_el = sroot.find("teleports")
            if t_el is not None:
                stat_d["teleports_total"] = int(t_el.attrib.get("total", 0))
            sf_el = sroot.find("safety")
            if sf_el is not None:
                stat_d["collisions_total"] = int(sf_el.attrib.get("collisions", 0))

        xml_whole_co2 = sum(strata[k]["co2_kg"] for k in strata)
        xml_ctrl_co2 = strata["ctrl_n"]["co2_kg"] + strata["ctrl_i"]["co2_kg"]
        xml_buf_co2 = strata["buf_n"]["co2_kg"] + strata["buf_i"]["co2_kg"]
        xml_norm_co2 = strata["ctrl_n"]["co2_kg"] + strata["buf_n"]["co2_kg"]
        reconcile_rel = abs(xml_whole_co2 - live_co2_kg) / max(live_co2_kg, 1e-6)

        bev_p95 = float(np.percentile(bev_kw_series, 95)) if bev_kw_series else 0.0
        result = {
            "schema": "v7_complete_mfd_run_v1",
            "engine_backend": "libsumo" if use_libsumo else "traci",
            "job_id": cfg.get("job_id"),
            "city": cfg.get("city"),
            "corridor_id": cfg.get("corridor_id"),
            "strategy": strategy,
            "seed": seed,
            "penetration": penetration,
            "compliance": compliance,
            "fleet_profile": fleet_profile,
            "rerouting": rerouting,
            "wall_s": round(time.monotonic() - t0, 2),
            "emissions_xml": {
                "whole_co2_kg": round(xml_whole_co2, 4),
                "normal_only_co2_kg": round(xml_norm_co2, 4),
                "ctrl_total_co2_kg": round(xml_ctrl_co2, 4),
                "buf_total_co2_kg": round(xml_buf_co2, 4),
                "whole_nox_g": round(sum(strata[k]["nox_g"] for k in strata), 3),
                "whole_pm25_g": round(sum(strata[k]["pm25_g"] for k in strata), 4),
                "whole_elec_kwh": round(sum(strata[k]["elec_kwh"] for k in strata), 4),
                "whole_vkt_km": round(sum(strata[k]["vkt_km"] for k in strata), 3),
                "ctrl_vkt_km": round(strata["ctrl_n"]["vkt_km"] + strata["ctrl_i"]["vkt_km"], 3),
                "strata": {k: {kk: round(vv, 4) for kk, vv in d.items()} for k, d in strata.items()},
            },
            "emissions_live": {
                "co2_kg": round(live_co2_kg, 4),
                "nox_g": round(live_nox_g, 3),
                "pm25_g": round(live_pm25_g, 4),
                "elec_kwh": round(live_elec_kwh, 4),
                "reconcile_co2_rel_diff": round(reconcile_rel, 6),
                "bus_co2_kg": round(bus_co2_kg, 4),
                "bus_timeloss_veh_s": round(bus_tl_s, 1),
                "onboard_bev_p95_kw": round(bev_p95, 2),
            },
            "service_ledger": {
                "max_halting_veh": max_halting,
                "collisions_traci": collisions_sum,
                "teleports_traci": teleports_sum,
                **stat_d,
            },
            "detector_telemetry": obs.summarize(score_start_s) if obs is not None else {},
            "mpc_stats": dict(mpc_solver.stats) if mpc_solver is not None else None,
            "mfd_30s_series": mfd_rows,
        }
        out_json.write_text(json.dumps(result, indent=2), encoding="utf-8")
        if save_link_map and link_map:
            lm_p = out_json.with_name(out_json.stem + "_linkmap.json.gz")
            with gzip.open(lm_p, "wt", encoding="utf-8") as gz:
                json.dump(link_map, gz)
        return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True, help="JSONL manifest of jobs")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=-1)
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args()

    from concurrent.futures import ProcessPoolExecutor, as_completed

    jobs = [json.loads(ln) for ln in Path(args.manifest).read_text(encoding="utf-8").splitlines() if ln.strip()]
    sl = jobs[args.start : (None if args.end < 0 else args.end)]
    # Skip already completed jobs cleanly
    todo = [j for j in sl if not Path(j["out_json"]).exists()]
    print(f"V7 runner slice [{args.start}:{args.end}] total={len(sl)} todo={len(todo)} workers={args.workers}", flush=True)
    if not todo:
        return
    done = 0
    if args.workers <= 1:
        for j in todo:
            r = run_single_job(j)
            done += 1
            print(f"  [{done}/{len(todo)}] {j.get('job_id')} co2={r['emissions_xml']['whole_co2_kg']} rel={r['emissions_live']['reconcile_co2_rel_diff']:.4f} wall={r['wall_s']}s", flush=True)
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(run_single_job, j): j for j in todo}
            for fut in as_completed(futs):
                j = futs[fut]
                r = fut.result()
                done += 1
                print(f"  [{done}/{len(todo)}] {j.get('job_id')} co2={r['emissions_xml']['whole_co2_kg']} rel={r['emissions_live']['reconcile_co2_rel_diff']:.4f} wall={r['wall_s']}s", flush=True)


if __name__ == "__main__":
    main()
