#!/usr/bin/env python3
"""Stage 8 (Panel R2.6) — Complete-Boundary Full-City Cross-City Validation:
Ingolstadt (InTAS 12/12) & Luxembourg (LuST 8/8, native_fixed vs actuated_minmax).

Closes the internal-junction-lane & service-accounting gaps across BOTH external
100%-scale SUMO cities:
  - Enables `withInternal="true"` on BOTH edgeData XML files (emissions + traffic).
  - Builds exact 4-way non-overlapping spatial partition from `.net.xml`
    `<connection from via>` topology:
      1. controlled_normal
      2. controlled_internal (internal lanes whose upstream `from` edge is controlled)
      3. buffer_normal       (rest of city normal edges)
      4. buffer_internal     (rest of city internal lanes)
  - Live 0.5-s TraCI vehicle subscription across ALL vehicles (passenger/bus/delivery/truck)
    for independent XML-vs-TraCI CO2 reconciliation (<0.5% audit) and true on-road halting
    counts (speed < 0.1 m/s) strictly separated from `waiting_insert_end` and `teleports`.
  - Direct actuated TLS phase durations & termination classification
    (`early_gap_out` / `min_green_end` / `max_out`) on controlled corridor signals.
  - Strictly preserves shared `no_eco` baselines per (city, signal_mode, behavior, seed).
  - Shardable and atomically resumable with per-shard JSON receipts.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage8_complete_micro_runner as s8


def build_lust_actuated_minmax_tll(scen_dir: Path, out_tll: Path) -> Path:
    if out_tll.exists() and out_tll.stat().st_size > 1000:
        return out_tll
    out_tll.parent.mkdir(parents=True, exist_ok=True)
    net_p = scen_dir / "lust.net.xml"
    lines = ["<additional>"]
    for _, el in ET.iterparse(str(net_p), events=("end",)):
        if el.tag == "tlLogic":
            tid = el.attrib["id"]
            off = el.attrib.get("offset", "0")
            lines.append(f'  <tlLogic id="{tid}" type="actuated" programID="act_minmax" offset="{off}">')
            lines.append('    <param key="max-gap" value="3.0"/>')
            lines.append('    <param key="detector-gap" value="2.0"/>')
            lines.append('    <param key="show-detectors" value="false"/>')
            for ph in el.findall("phase"):
                st = ph.attrib["state"]
                dur = float(ph.attrib["duration"])
                is_green = ("G" in st or "g" in st) and ("y" not in st and "Y" not in st and "u" not in st)
                if is_green and dur >= 10.0:
                    d_min = max(5, int(round(0.4 * dur)))
                    d_max = max(int(round(dur)) + 15, int(round(1.6 * dur)))
                    lines.append(f'    <phase duration="{int(round(dur))}" minDur="{d_min}" maxDur="{d_max}" state="{st}"/>')
                else:
                    lines.append(f'    <phase duration="{ph.attrib["duration"]}" state="{st}"/>')
            lines.append("  </tlLogic>")
            el.clear()
    lines.append("</additional>\n")
    tmp = out_tll.with_suffix(".xml.tmp")
    tmp.write_text("\n".join(lines), encoding="utf-8")
    os.replace(tmp, out_tll)
    return out_tll


def extract_controlled_internal_edges(net_path: Path, controlled_edges: set[str]) -> set[str]:
    """Extract unique `:junction` internal edge IDs entered from controlled_edges via .net.xml <connection>."""
    import gzip
    out: set[str] = set()
    opener = gzip.open if str(net_path).endswith(".gz") else open
    with opener(str(net_path), "rb") as fh:
        for _, elem in ET.iterparse(fh, events=("end",)):
            if elem.tag == "connection":
                frm = elem.attrib.get("from", "")
                via = elem.attrib.get("via", "")
                if via and frm in controlled_edges:
                    ie = via.rsplit("_", 1)[0] if "_" in via else via
                    if ie.startswith(":"):
                        out.add(ie)
                elem.clear()
    return out


def parse_tls_specs_from_files(xml_paths: list[Path]) -> dict[str, dict[str, Any]]:
    import gzip
    specs: dict[str, dict[str, Any]] = {}
    for p in xml_paths:
        if not p.exists():
            continue
        opener = gzip.open if str(p).endswith(".gz") else open
        with opener(str(p), "rb") as fh:
            for _, elem in ET.iterparse(fh, events=("end",)):
                if elem.tag == "tlLogic":
                    tid = elem.attrib["id"]
                    ttype = elem.attrib.get("type", "static")
                    phases = []
                    for ph in elem.findall("phase"):
                        dur = float(ph.attrib.get("duration", 0.0))
                        mn = float(ph.attrib.get("minDur", dur))
                        mx = float(ph.attrib.get("maxDur", dur))
                        phases.append({"duration": dur, "minDur": mn, "maxDur": mx, "state": ph.attrib.get("state", "")})
                    specs[tid] = {"type": ttype, "phases": phases}
                    elem.clear()
    return specs


def run_city_case(job: dict[str, Any]) -> dict[str, Any]:
    import traci
    import traci.constants as tc_const

    repo = Path(job["repo_root"]).resolve()
    sumo_bin = str(job["sumo_bin"])
    sys.path.insert(0, str(repo / "scripts" / "stage7_ns_hardcore"))
    import stage7_controllers as s7

    s12 = s7.load_frozen_stage1_2(repo)
    out_dir = Path(job["output_dir"]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    sp = out_dir / "city_run_summary_v5.json"
    if sp.exists() and not job.get("force", False):
        try:
            d = json.loads(sp.read_text(encoding="utf-8"))
            if d.get("stage8_schema") == 1:
                return {"status": "cached", "result": d}
        except Exception:
            pass

    city = str(job["city"])  # "Ingolstadt_InTAS" or "Luxembourg_LuST"
    cid = str(job["corridor_id"])
    sig_mode = str(job.get("signal_mode", "native"))
    behavior = str(job["behavior"])
    strategy = str(job["strategy"])
    seed = int(job["seed"])
    controlled_edges = set(job["controlled_edges"])

    dt = 0.5
    begin_s, eval_begin, end_s = 23400.0, 25200.0, 28800.0
    lookahead_m = 350.0 if strategy.startswith("eco_glosa_") else 240.0

    ed_em = out_dir / "ed_em_with_internal.xml"
    ed_tr = out_dir / "ed_tr_with_internal.xml"
    ed_add = out_dir / "ed.add.xml"
    stat_xml = out_dir / "stats.xml"
    trip_xml = out_dir / "tripinfo.xml"
    ed_add.write_text(
        "<additional>\n"
        f'  <edgeData id="ed_em" type="emissions" file="{ed_em}" begin="{eval_begin}" end="{end_s}" withInternal="true" excludeEmpty="true"/>\n'
        f'  <edgeData id="ed_tr" file="{ed_tr}" begin="{eval_begin}" end="{end_s}" withInternal="true" excludeEmpty="true"/>\n'
        "</additional>\n",
        encoding="utf-8",
    )

    tls_spec_files: list[Path] = []
    if city == "Ingolstadt_InTAS":
        cfg_path = Path(job["sumocfg"]).resolve()
        cfg_root = ET.parse(cfg_path).getroot()
        net_rel = cfg_root.find(".//net-file").attrib["value"]
        net_p = Path(net_rel) if Path(net_rel).is_absolute() else (cfg_path.parent / net_rel).resolve()
        tls_spec_files.append(net_p)
        add_files = []
        af = cfg_root.find(".//additional-files")
        if af is not None and af.attrib.get("value"):
            for item in af.attrib["value"].split(","):
                item = item.strip()
                if item:
                    pp = Path(item)
                    pp = pp if pp.is_absolute() else (cfg_path.parent / pp).resolve()
                    add_files.append(str(pp))
                    tls_spec_files.append(pp)
        add_files.append(str(ed_add))
        sumo_cmd = [
            sumo_bin, "-c", str(cfg_path),
            "--begin", str(begin_s), "--end", str(end_s), "--step-length", str(dt),
            "--seed", str(seed),
            "--additional-files", ",".join(add_files),
            "--device.emissions.probability", "1.0",
            "--statistic-output", str(stat_xml),
            "--tripinfo-output", str(trip_xml),
            "--tripinfo-output.write-unfinished", "true",
            "--no-step-log", "true", "--no-warnings", "true",
        ]
        if behavior == "F":
            sumo_cmd.extend(["--device.rerouting.probability", "0.0"])
        else:
            sumo_cmd.extend([
                "--device.rerouting.probability", "1.0",
                "--device.rerouting.period", "60",
                "--device.rerouting.pre-period", "60",
                "--device.rerouting.adaptation-interval", "10",
            ])
    elif city == "Luxembourg_LuST":
        scen_dir = repo / "04_simulation_assets/sumo/lust/LuSTScenario-master/scenario"
        net_p = scen_dir / "lust.net.xml"
        tls_spec_files.append(net_p)
        routes = [
            str(scen_dir / "buslines.rou.xml"),
            str(scen_dir / "DUERoutes" / "local.actuated.0.rou.xml"),
            str(scen_dir / "DUERoutes" / "local.actuated.1.rou.xml"),
            str(scen_dir / "DUERoutes" / "local.actuated.2.rou.xml"),
            str(scen_dir / "transit.rou.xml"),
        ]
        adds = [str(scen_dir / "vtypes.add.xml"), str(scen_dir / "busstops.add.xml")]
        if sig_mode == "actuated_minmax":
            tll_p = build_lust_actuated_minmax_tll(
                scen_dir, repo / "05_experiment_runs/stage8_v5_remediation_20261220/r2_6_crosscity/_tll_cache/tll.actuated_minmax.xml"
            )
            adds.append(str(tll_p))
            tls_spec_files.append(tll_p)
        elif sig_mode == "static":
            st_p = scen_dir / "tll.static.xml"
            adds.append(str(st_p))
            tls_spec_files.append(st_p)
        elif sig_mode != "native_fixed":
            raise ValueError(f"Unsupported LuST signal_mode: {sig_mode}")
        adds.append(str(ed_add))
        sumo_cmd = [
            sumo_bin, "-n", str(net_p), "-r", ",".join(routes),
            "-a", ",".join(adds),
            "--begin", str(begin_s), "--end", str(end_s), "--step-length", str(dt),
            "--route-steps", "300", "--seed", str(seed),
            "--ignore-junction-blocker", "20", "--time-to-teleport", "600",
            "--max-depart-delay", "600", "--ignore-route-errors", "true",
            "--device.emissions.probability", "1.0",
            "--statistic-output", str(stat_xml),
            "--tripinfo-output", str(trip_xml),
            "--tripinfo-output.write-unfinished", "true",
            "--no-step-log", "true", "--no-warnings", "true",
        ]
        if behavior == "F":
            sumo_cmd.extend(["--device.rerouting.probability", "0.0"])
        else:
            sumo_cmd.extend([
                "--device.rerouting.probability", "1.0",
                "--device.rerouting.period", "60", "--device.rerouting.pre-period", "60",
            ])
    else:
        raise ValueError(f"Unknown city: {city}")

    # Build exact controlled internal edges from .net.xml <connection from via>
    controlled_internal_edges = extract_controlled_internal_edges(net_p, controlled_edges)
    tls_specs = parse_tls_specs_from_files(tls_spec_files)

    t0 = time.monotonic()
    label = f"s8city_{os.getpid()}_{int(t0 * 1000) % 1000000}"
    for att in range(8):
        port = s7.find_free_port()
        try:
            traci.start(sumo_cmd, port=port, label=label)
            conn = traci.getConnection(label)
            break
        except Exception:
            if att == 7:
                raise
            time.sleep(0.5 + 0.5 * att)

    tls_phases: dict[str, list[tuple[float, str]]] = {}
    for tid in conn.trafficlight.getIDList():
        try:
            lgs = conn.trafficlight.getAllProgramLogics(tid)
            if lgs:
                tls_phases[tid] = [(float(p.duration), str(p.state)) for p in lgs[0].phases]
        except Exception:
            pass

    def est_timing(tid: str, tidx: int, cur_st: str, now_s: float) -> tuple[float, float]:
        rem = max(float(conn.trafficlight.getNextSwitch(tid)) - now_s, 0.0)
        ph = tls_phases.get(tid)
        if not ph:
            return rem, 30.0
        try:
            cp = int(conn.trafficlight.getPhase(tid))
        except Exception:
            return rem, 30.0
        want_g = cur_st in ("r", "y", "Y", "u")
        np_ = len(ph)
        acc = rem
        flip = None
        for stp in range(1, np_):
            dur, ss = ph[(cp + stp) % np_]
            if tidx < len(ss):
                ch = ss[tidx]
                if want_g and ch in ("G", "g"):
                    return acc, 0.0
                if (not want_g) and ch not in ("G", "g"):
                    flip = stp
                    break
            acc += dur
        if flip is None:
            return acc, 30.0
        r_acc = 0.0
        for stp in range(flip, flip + np_):
            dur, ss = ph[(cp + stp) % np_]
            if tidx < len(ss) and ss[tidx] in ("G", "g"):
                break
            r_acc += dur
        return acc, r_acc

    # Map controlled TLS lanes for direct G, T, and actuated termination tracking
    ctrl_lane_set = {l for l in conn.lane.getIDList() if conn.lane.getEdgeID(l) in controlled_edges}
    tls_map: dict[str, tuple[str, int]] = {}
    ctrl_tls_ids: set[str] = set()
    for tid in conn.trafficlight.getIDList():
        for idx, grp in enumerate(conn.trafficlight.getControlledLinks(tid)):
            for c_it in grp:
                if len(c_it) >= 2 and c_it[0] in ctrl_lane_set and c_it[0] not in tls_map:
                    tls_map[c_it[0]] = (tid, idx)
                    ctrl_tls_ids.add(tid)

    green_start: dict[str, float] = {}
    last_green_start: dict[str, float] = {}
    green_durs: list[float] = []
    cycle_durs: list[float] = []
    tls_cur_phase: dict[str, int] = {}
    tls_phase_start: dict[str, float] = {}
    act_term_counts: dict[str, int] = defaultdict(int)

    vcls_cache: dict[str, str] = {}
    commanded: set[str] = set()
    equipped_seen: set[str] = set()
    mode_counts: dict[str, int] = defaultdict(int)
    leakage = 0

    sub_vars = [tc_const.VAR_SPEED, tc_const.VAR_CO2EMISSION, tc_const.VAR_NOXEMISSION, tc_const.VAR_ROAD_ID]
    cls_co2_mg: dict[str, float] = defaultdict(float)
    cls_nox_mg: dict[str, float] = defaultdict(float)
    cls_vkt_m: dict[str, float] = defaultdict(float)
    reg_live_co2_mg: dict[str, float] = defaultdict(float)
    step_whole_halting: list[int] = []
    step_ctrl_halting: list[int] = []

    try:
        while conn.simulation.getMinExpectedNumber() > 0:
            now = float(conn.simulation.getTime())
            if now >= end_s:
                break

            for vid in conn.simulation.getArrivedIDList():
                commanded.discard(vid)
                vcls_cache.pop(vid, None)

            for vid in conn.simulation.getDepartedIDList():
                vc = conn.vehicle.getVehicleClass(vid)
                vcls_cache[vid] = vc
                if vc == "passenger":
                    conn.vehicle.setEmissionClass(vid, s12.assign_passenger_emission_class(vid, "berlin_2022_official"))
                elif vc == "bus":
                    conn.vehicle.setEmissionClass(vid, "HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C")
                elif vc == "delivery":
                    conn.vehicle.setEmissionClass(vid, "HBEFA4/LCV_diesel_N1-III_Euro-6ab")
                elif vc in ("truck", "trailer"):
                    conn.vehicle.setEmissionClass(vid, "HBEFA4/RT_gt14-20t_Euro-VI_A-C")
                conn.vehicle.subscribe(vid, sub_vars)

            if strategy != "no_eco":
                curr_in: set[str] = set()
                for eid in controlled_edges:
                    for vid in conn.edge.getLastStepVehicleIDs(eid):
                        curr_in.add(vid)
                for vid in list(commanded - curr_in):
                    try:
                        conn.vehicle.setSpeed(vid, -1)
                    except traci.TraCIException:
                        pass
                    commanded.discard(vid)

                for vid in curr_in:
                    vc = vcls_cache.get(vid)
                    if vc is None:
                        vc = conn.vehicle.getVehicleClass(vid)
                        vcls_cache[vid] = vc
                    if vc != "passenger":
                        continue
                    equipped_seen.add(vid)
                    upc = conn.vehicle.getNextTLS(vid)
                    sig, rem_s, next_red = None, 0.0, 30.0
                    if upc:
                        cand = [x for x in upc if 0.0 <= x[2] <= lookahead_m]
                        if cand:
                            sig = min(cand, key=lambda x: x[2])
                            rem_s, next_red = est_timing(sig[0], sig[1], sig[3], now)
                    v_now = conn.vehicle.getSpeed(vid)
                    v_max = conn.vehicle.getAllowedSpeed(vid)
                    ldr = conn.vehicle.getLeader(vid, 120.0)
                    lg = float(ldr[1]) if (ldr and ldr[0]) else None
                    ls = float(conn.vehicle.getSpeed(ldr[0])) if (ldr and ldr[0]) else None
                    v_cmd, mtag = s8.compute_eco_speed_stage8(
                        s12, strategy, v_now, v_max, dt, sig, rem_s, next_red, lg, ls
                    )
                    mode_counts[mtag] += 1
                    if v_cmd is not None:
                        conn.vehicle.setSpeed(vid, v_cmd)
                        commanded.add(vid)
                    elif vid in commanded:
                        conn.vehicle.setSpeed(vid, -1)
                        commanded.discard(vid)
                if commanded - curr_in:
                    leakage += len(commanded - curr_in)

            conn.simulationStep()
            st_t = float(conn.simulation.getTime())
            if st_t >= eval_begin:
                n_hw = 0
                n_hc = 0
                for vid, sv in conn.vehicle.getAllSubscriptionResults().items():
                    vc = vcls_cache.get(vid, "other")
                    bk = (
                        "passenger" if vc == "passenger" else
                        "bus" if vc == "bus" else
                        "delivery" if vc == "delivery" else
                        "truck" if vc in ("truck", "trailer") else "other"
                    )
                    spd = float(sv[tc_const.VAR_SPEED])
                    cm = float(sv[tc_const.VAR_CO2EMISSION])
                    nm = float(sv[tc_const.VAR_NOXEMISSION])
                    rid = str(sv[tc_const.VAR_ROAD_ID])
                    if rid.startswith(":"):
                        rk = "controlled_internal" if rid in controlled_internal_edges else "buffer_internal"
                    else:
                        rk = "controlled_normal" if rid in controlled_edges else "buffer_normal"
                    if spd < 0.1:
                        n_hw += 1
                        if rk in ("controlled_normal", "controlled_internal"):
                            n_hc += 1
                    if cm > -1e8:
                        cls_co2_mg[bk] += cm * dt
                        reg_live_co2_mg[rk] += cm * dt
                    if nm > -1e8:
                        cls_nox_mg[bk] += nm * dt
                    cls_vkt_m[bk] += max(0.0, spd) * dt

                step_whole_halting.append(n_hw)
                step_ctrl_halting.append(n_hc)

                for tid in ctrl_tls_ids:
                    try:
                        pi = int(conn.trafficlight.getPhase(tid))
                    except Exception:
                        continue
                    if tid not in tls_cur_phase:
                        tls_cur_phase[tid] = pi
                        tls_phase_start[tid] = st_t - dt
                    elif tls_cur_phase[tid] != pi:
                        old_pi = tls_cur_phase[tid]
                        dur_real = (st_t - dt) - tls_phase_start[tid]
                        spec = tls_specs.get(tid)
                        if spec and 0 <= old_pi < len(spec["phases"]):
                            ph_sp = spec["phases"][old_pi]
                            ss = ph_sp["state"]
                            is_g = ("G" in ss or "g" in ss) and ("y" not in ss and "Y" not in ss and "u" not in ss)
                            if is_g and spec["type"] == "actuated" and ph_sp["maxDur"] > ph_sp["minDur"] + 0.5:
                                if dur_real >= ph_sp["maxDur"] - 0.5:
                                    act_term_counts["max_out"] += 1
                                elif dur_real <= ph_sp["minDur"] + 0.5:
                                    act_term_counts["min_green_end"] += 1
                                else:
                                    act_term_counts["early_gap_out"] += 1
                        tls_cur_phase[tid] = pi
                        tls_phase_start[tid] = st_t - dt

                for lid, (tid, tidx) in tls_map.items():
                    ryg = conn.trafficlight.getRedYellowGreenState(tid)
                    ch = ryg[tidx] if tidx < len(ryg) else "r"
                    if ch in ("G", "g"):
                        if lid not in green_start:
                            gs = st_t - dt
                            green_start[lid] = gs
                            if lid in last_green_start:
                                cd = gs - last_green_start[lid]
                                if 20.0 <= cd <= 240.0:
                                    cycle_durs.append(cd)
                            last_green_start[lid] = gs
                    elif lid in green_start:
                        green_durs.append(st_t - green_start.pop(lid))
    finally:
        try:
            conn.close()
        except Exception:
            pass

    wall_s = round(time.monotonic() - t0, 2)
    stats = {}
    if stat_xml.exists():
        rt = ET.parse(stat_xml).getroot()
        stats = {
            t: dict(rt.find(t).attrib)
            for t in ("vehicles", "teleports", "safety", "vehicleTripStatistics")
            if rt.find(t) is not None
        }

    # Finished vs unfinished tripinfo ledger
    n_fin = n_unfin = bus_fin = bus_unfin = 0
    bus_fin_tl = bus_unfin_tl = 0.0
    if trip_xml.exists():
        for _, el in ET.iterparse(str(trip_xml), events=("end",)):
            if el.tag == "tripinfo":
                is_f = float(el.attrib.get("arrival", -1.0)) >= 0.0
                if is_f:
                    n_fin += 1
                else:
                    n_unfin += 1
                vt = el.attrib.get("vType", "").lower()
                vid_t = el.attrib.get("id", "").lower()
                if "bus" in vt or vid_t.startswith("bus") or "pt_" in vid_t:
                    tl = float(el.attrib.get("timeLoss", 0.0))
                    if is_f:
                        bus_fin += 1
                        bus_fin_tl += tl
                    else:
                        bus_unfin += 1
                        bus_unfin_tl += tl
                el.clear()

    part4 = s8.parse_edgedata_4way(ed_em, ed_tr, controlled_edges, controlled_internal_edges)
    live_whole_co2_kg = sum(reg_live_co2_mg.values()) / 1e6
    xml_whole_co2_kg = part4["co2_whole_with_internal_kg"]
    rel_diff = abs(xml_whole_co2_kg - live_whole_co2_kg) / max(live_whole_co2_kg, 1e-6)

    vkt_nrm = (
        part4["regions"]["controlled_normal"]["vkt_km"]
        + part4["regions"]["buffer_normal"]["vkt_km"]
    )
    gpkm_int = (xml_whole_co2_kg * 1000.0 / part4["vkt_whole_with_internal_km"]) if part4["vkt_whole_with_internal_km"] > 0 else None
    gpkm_nrm = (part4["co2_whole_normal_only_kg"] * 1000.0 / vkt_nrm) if vkt_nrm > 0 else None

    n_act_tot = sum(act_term_counts.values())
    res = {
        "stage8_schema": 1,
        "city": city,
        "corridor_id": cid,
        "signal_mode": sig_mode,
        "behavior": behavior,
        "strategy": strategy,
        "seed": seed,
        "wall_s": wall_s,
        "leakage": leakage,
        "equipped_seen": len(equipped_seen),
        "collisions": int(stats.get("safety", {}).get("collisions", -1)),
        "teleports": int(stats.get("teleports", {}).get("total", -1)),
        "waiting_insert_end": int(stats.get("vehicles", {}).get("waiting", -1)),
        "inserted": int(stats.get("vehicles", {}).get("inserted", -1)),
        "onroad_queue": {
            "whole_mean_halting_veh": round(float(np.mean(step_whole_halting)), 3) if step_whole_halting else 0.0,
            "whole_p95_halting_veh": round(float(np.percentile(step_whole_halting, 95)), 2) if step_whole_halting else 0.0,
            "whole_max_halting_veh": int(max(step_whole_halting)) if step_whole_halting else 0,
            "ctrl_mean_halting_veh": round(float(np.mean(step_ctrl_halting)), 3) if step_ctrl_halting else 0.0,
            "ctrl_max_halting_veh": int(max(step_ctrl_halting)) if step_ctrl_halting else 0,
        },
        "trip_service": {
            "finished_trips": n_fin,
            "unfinished_trips": n_unfin,
            "bus_finished_trips": bus_fin,
            "bus_unfinished_trips": bus_unfin,
            "bus_finished_mean_timeloss_s": round(bus_fin_tl / bus_fin, 3) if bus_fin > 0 else None,
            "bus_total_timeloss_veh_s": round(bus_fin_tl + bus_unfin_tl, 2),
        },
        "signal_metrics": {
            "mean_green_s": round(float(np.mean(green_durs)), 4) if green_durs else None,
            "mean_cycle_T_s": round(float(np.mean(cycle_durs)), 4) if cycle_durs else None,
            "n_green_eps": len(green_durs),
            "act_phase_total": n_act_tot,
            "act_early_gap_out": act_term_counts["early_gap_out"],
            "act_min_green_end": act_term_counts["min_green_end"],
            "act_max_out": act_term_counts["max_out"],
            "act_early_termination_frac": round(
                (act_term_counts["early_gap_out"] + act_term_counts["min_green_end"]) / n_act_tot, 4
            ) if n_act_tot > 0 else None,
        },
        "co2_gpkm_with_internal": round(gpkm_int, 5) if gpkm_int is not None else None,
        "co2_gpkm_normal_only": round(gpkm_nrm, 5) if gpkm_nrm is not None else None,
        "partition_4way": part4,
        "reconciliation": {
            "xml_whole_with_internal_co2_kg": xml_whole_co2_kg,
            "traci_live_whole_co2_kg": round(live_whole_co2_kg, 5),
            "co2_rel_diff": round(rel_diff, 6),
            "traci_by_region_co2_kg": {k: round(v / 1e6, 5) for k, v in reg_live_co2_mg.items()},
        },
        "by_vclass": {
            bk: {
                "co2_kg": round(cls_co2_mg[bk] / 1e6, 5),
                "nox_g": round(cls_nox_mg[bk] / 1e3, 4),
                "vkt_km": round(cls_vkt_m[bk] / 1000.0, 5),
            }
            for bk in ("passenger", "bus", "delivery", "truck", "other")
        },
        "mode_counts": dict(mode_counts),
    }

    tmp = out_dir / "city_run_summary_v5.json.tmp"
    tmp.write_text(json.dumps(res, indent=2), encoding="utf-8")
    os.replace(tmp, sp)
    for xp in (ed_em, ed_tr, ed_add, stat_xml, trip_xml):
        try:
            if xp.exists():
                xp.unlink()
        except OSError:
            pass
    return {"status": "ok", "result": res}


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 8 Panel R2.6 complete-boundary InTAS & LuST runner")
    ap.add_argument("--city", choices=["intas", "lust"], required=True)
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--sumo-bin", required=True)
    ap.add_argument("--behaviors", default="F,R")
    ap.add_argument("--strategies", default="no_eco,eco_ead,eco_2ch_pure_red,eco_3ch_protected,eco_glosa_opt")
    ap.add_argument("--signal-modes", default="native_fixed,actuated_minmax", help="For LuST only")
    ap.add_argument("--seeds", default="1001,1002,1003")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--shard-index", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=1)
    ap.add_argument("--output-dir", default="05_experiment_runs/stage8_v5_remediation_20261220/r2_6_crosscity")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    out_root = (repo / args.output_dir / args.city).resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    behs = [x.strip() for x in args.behaviors.split(",") if x.strip()]
    strats = [x.strip() for x in args.strategies.split(",") if x.strip()]
    seeds = [int(x.strip()) for x in args.seeds.split(",") if x.strip()]

    jobs = []
    if args.city == "intas":
        reg = json.loads((repo / "05_experiment_runs/stage2_breakthrough_20261204/intas_corridor_registry.json").read_text(encoding="utf-8"))
        cmap = {c["corridor_id"]: c for c in reg["corridors"]}
        cids = sorted(cmap.keys())
        intas_dir = repo / "04_simulation_assets/sumo/intas"
        cfg_hits = sorted(intas_dir.rglob("*.sumocfg"))
        cfg_path = next((p for p in cfg_hits if p.name.lower() == "intas.sumocfg"), cfg_hits[0])
        for beh in behs:
            for sd in seeds:
                if "no_eco" in strats:
                    jobs.append({
                        "repo_root": str(repo), "sumo_bin": args.sumo_bin,
                        "city": "Ingolstadt_InTAS", "corridor_id": "ALL_BASELINE",
                        "signal_mode": "native", "behavior": beh, "strategy": "no_eco", "seed": sd,
                        "controlled_edges": cmap[cids[0]].get("controlled_edges", cmap[cids[0]].get("edges", [])),
                        "sumocfg": str(cfg_path),
                        "output_dir": str(out_root / "_shared_baseline" / beh / "no_eco" / f"seed_{sd}"),
                        "force": args.force,
                    })
                for cid in cids:
                    edges = cmap[cid].get("controlled_edges", cmap[cid].get("edges", []))
                    for st in strats:
                        if st == "no_eco":
                            continue
                        jobs.append({
                            "repo_root": str(repo), "sumo_bin": args.sumo_bin,
                            "city": "Ingolstadt_InTAS", "corridor_id": cid,
                            "signal_mode": "native", "behavior": beh, "strategy": st, "seed": sd,
                            "controlled_edges": edges, "sumocfg": str(cfg_path),
                            "output_dir": str(out_root / cid / beh / st / f"seed_{sd}"),
                            "force": args.force,
                        })
    else:
        reg = json.loads((repo / "05_experiment_runs/stage7_ns_hardcore_20261208/w4_1a_lust/lust_corridor_registry.json").read_text(encoding="utf-8"))
        smodes = [x.strip() for x in args.signal_modes.split(",") if x.strip()]
        for sm in smodes:
            for beh in behs:
                for sd in seeds:
                    if "no_eco" in strats:
                        jobs.append({
                            "repo_root": str(repo), "sumo_bin": args.sumo_bin,
                            "city": "Luxembourg_LuST", "corridor_id": "ALL_BASELINE",
                            "signal_mode": sm, "behavior": beh, "strategy": "no_eco", "seed": sd,
                            "controlled_edges": reg["corridors"][0]["controlled_edges"],
                            "output_dir": str(out_root / "_shared_baseline" / sm / beh / "no_eco" / f"seed_{sd}"),
                            "force": args.force,
                        })
                    for c in reg["corridors"]:
                        for st in strats:
                            if st == "no_eco":
                                continue
                            jobs.append({
                                "repo_root": str(repo), "sumo_bin": args.sumo_bin,
                                "city": "Luxembourg_LuST", "corridor_id": c["corridor_id"],
                                "signal_mode": sm, "behavior": beh, "strategy": st, "seed": sd,
                                "controlled_edges": c["controlled_edges"],
                                "output_dir": str(out_root / c["corridor_id"] / sm / beh / st / f"seed_{sd}"),
                                "force": args.force,
                            })

    my_jobs = [j for i, j in enumerate(jobs) if i % args.num_shards == args.shard_index]
    print(f"[Stage8 R2.6 {args.city}] shard {args.shard_index}/{args.num_shards}: {len(my_jobs)}/{len(jobs)} jobs (workers={args.workers})", flush=True)
    t0 = time.monotonic()
    res = []
    failed = 0
    errors = []
    max_rd = 0.0
    with ProcessPoolExecutor(max_workers=max(1, min(args.workers, max(1, len(my_jobs))))) as ex:
        futs = {ex.submit(run_city_case, j): j for j in my_jobs}
        for i, f in enumerate(as_completed(futs), 1):
            j = futs[f]
            try:
                rec = f.result()
                r = rec["result"]
                res.append(r)
                rd = float(r["reconciliation"]["co2_rel_diff"])
                max_rd = max(max_rd, rd)
                if i <= 6 or i % 10 == 0 or i == len(my_jobs):
                    print(
                        f"  [{i:03d}/{len(my_jobs):03d}] {r['corridor_id']:12s} {r['signal_mode']:15s} {r['behavior']} "
                        f"{r['strategy']:17s} s={r['seed']} | co2_int={r['partition_4way']['co2_whole_with_internal_kg']:.1f} "
                        f"(norm={r['partition_4way']['co2_whole_normal_only_kg']:.1f}, diff={rd*100:.3f}%) "
                        f"tp={r['teleports']} halt_max={r['onroad_queue']['whole_max_halting_veh']} "
                        f"G={r['signal_metrics']['mean_green_s']} ({rec['status'][:3]})",
                        flush=True,
                    )
            except Exception as exc:
                failed += 1
                errors.append({"job": j.get("output_dir"), "error": repr(exc)})
                print(f"  [FAIL] {j['corridor_id']} {j['strategy']}: {exc}", flush=True)

    rdir = out_root / "_shard_receipts"
    rdir.mkdir(parents=True, exist_ok=True)
    rpath = rdir / f"{args.city}_shard_{args.shard_index:03d}_of_{args.num_shards:03d}.json"
    receipt = {
        "city": args.city,
        "shard_index": args.shard_index,
        "num_shards": args.num_shards,
        "n_assigned": len(my_jobs),
        "n_ok": len(res),
        "failed": failed,
        "max_xml_vs_traci_co2_rel_diff": round(max_rd, 6),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "errors": errors,
        "runs": res,
    }
    tmp = rpath.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    os.replace(tmp, rpath)
    print(f"[Stage8 R2.6 {args.city}] Shard {args.shard_index}/{args.num_shards} DONE: ok={len(res)}/{len(my_jobs)} failed={failed} max_diff={max_rd*100:.3f}%", flush=True)
    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
