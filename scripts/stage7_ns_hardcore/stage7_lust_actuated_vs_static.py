#!/usr/bin/env python3
"""Stage 7 (Wave 4.1A) — Third 100%-Scale Microscopic SUMO City: Luxembourg (LuSTScenario, MIT)
with Direct Counterfactual Causal Difference-in-Differences (Actuated vs Static Signals!).

Uses the EXACT same road network (lust.net.xml) and EXACT same calibrated 100%-scale demand
(buslines + DUERoutes/local.actuated.{0,1,2} + transit), toggling ONLY `tll.static.xml` so that:
  - `static`   : Fixed-time signals -> Channel 3 (Delta G / (G0 - L0)) === 0 identically!
  - `actuated` : Loop-actuated signals -> Channel 3 endogenous gap-out switches ON!

Two modes:
  1. `--discover`: Runs uncontrolled baseline (`no_eco`, `actuated`) over 06:30-08:00 and extracts
     up to 8 spatially independent actuated multi-signal arterial corridors ranked strictly by max_rho0.
  2. `--run`: Executes shardable, atomically resumable paired counterfactual DiD matrix across
     signal_mode in {actuated, static} x behavior in {F, R} x strategies x seeds (shared no_eco baselines!).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

for _env_k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_env_k, "1")

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage7_controllers as s7


def _ang_diff(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def _bearing(edge) -> float:
    sh = edge.getShape()
    return math.degrees(math.atan2(sh[-1][1] - sh[0][1], sh[-1][0] - sh[0][0])) % 360.0


def build_actuated_minmax_tll(scen_dir: Path, out_tll: Path) -> Path:
    """Create genuine SUMO actuated tlLogic override for LuST with standard gap-out bounds.

    Native `lust.net.xml` marks 201 tlLogics as `type="actuated"` WITHOUT `minDur`/`maxDur`
    attributes on `<phase>` elements, so SUMO 1.25.0 holds them at fixed `duration`.
    This helper preserves exact phase states, sequence, offsets, and nominal `duration = D`,
    and adds symmetric actuation bounds (`minDur = max(5, round(0.4*D))`,
    `maxDur = max(D + 15, round(1.6*D))`, `max-gap = 3.0 s`) to every green phase (`D >= 10 s`).
    """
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


def lust_base_inputs(scen_dir: Path, signal_mode: str, tll_cache_dir: Path | None = None) -> tuple[Path, list[str], list[str]]:
    net_p = scen_dir / "lust.net.xml"
    routes = [
        str(scen_dir / "buslines.rou.xml"),
        str(scen_dir / "DUERoutes" / "local.actuated.0.rou.xml"),
        str(scen_dir / "DUERoutes" / "local.actuated.1.rou.xml"),
        str(scen_dir / "DUERoutes" / "local.actuated.2.rou.xml"),
        str(scen_dir / "transit.rou.xml"),
    ]
    adds = [
        str(scen_dir / "vtypes.add.xml"),
        str(scen_dir / "busstops.add.xml"),
    ]
    if signal_mode == "static":
        adds.append(str(scen_dir / "tll.static.xml"))
    elif signal_mode == "actuated_minmax":
        cdir = tll_cache_dir or scen_dir
        tll_p = build_actuated_minmax_tll(scen_dir, cdir / "tll.actuated_minmax.xml")
        adds.append(str(tll_p))
    elif signal_mode not in ("actuated", "native_fixed"):
        raise ValueError(f"signal_mode must be actuated, native_fixed, actuated_minmax, or static; got {signal_mode}")
    return net_p, routes, adds


def discover_lust_corridors(repo: Path, sumo_bin: str, out_reg: Path, target_n: int = 8) -> None:
    import sumolib
    scen_dir = repo / "04_simulation_assets/sumo/lust/LuSTScenario-master/scenario"
    net_p, routes, adds = lust_base_inputs(scen_dir, "actuated")
    work_dir = out_reg.parent / "lust_baseline_census"
    work_dir.mkdir(parents=True, exist_ok=True)
    ed_tr = work_dir / "lust_actuated_baseline_ed.xml"
    if not ed_tr.exists():
        ed_add = work_dir / "ed.add.xml"
        ed_add.write_text(
            "<additional>\n"
            f'  <edgeData id="ed_lust" file="{ed_tr}" begin="25200" end="28800" excludeEmpty="true"/>\n'
            "</additional>\n",
            encoding="utf-8",
        )
        cmd = [
            sumo_bin, "-n", str(net_p), "-r", ",".join(routes),
            "-a", ",".join(adds + [str(ed_add)]),
            "--begin", "23400", "--end", "28800", "--step-length", "1.0",
            "--route-steps", "300", "--seed", "1001",
            "--ignore-junction-blocker", "20", "--time-to-teleport", "600",
            "--max-depart-delay", "600", "--ignore-route-errors", "true",
            "--no-step-log", "true", "--no-warnings", "true",
            "--statistic-output", str(work_dir / "lust_base_stats.xml"),
        ]
        print("[LuST] Running uncontrolled actuated baseline census (06:30-08:00)...", flush=True)
        t0 = time.monotonic()
        subprocess.run(cmd, check=True)
        print(f"[LuST] Census finished in {time.monotonic()-t0:.1f}s", flush=True)

    # Parse TLS types & green ratios (check both lust.net.xml and tll.static.xml overlap!)
    static_tids = set()
    for _, el in ET.iterparse(str(scen_dir / "tll.static.xml"), events=("end",)):
        if el.tag == "tlLogic":
            static_tids.add(el.attrib["id"])
            el.clear()

    tls_type, tls_ph, edge_gc, edge_tid = {}, {}, {}, {}
    for _, el in ET.iterparse(str(net_p), events=("end",)):
        if el.tag == "tlLogic":
            tid = el.attrib["id"]
            tls_type[tid] = el.attrib.get("type", "static")
            ph = [(float(p.attrib["duration"]), p.attrib["state"]) for p in el.findall("phase")]
            if ph:
                tls_ph[tid] = ph
            el.clear()
        elif el.tag == "connection":
            tid = el.attrib.get("tl")
            frm = el.attrib.get("from", "")
            if tid and tid in tls_ph and not frm.startswith(":"):
                li = int(el.attrib.get("linkIndex", -1))
                ph = tls_ph[tid]
                cyc = sum(d for d, _ in ph)
                if cyc > 0 and li >= 0:
                    g = sum(d for d, s in ph if li < len(s) and s[li] in ("G", "g"))
                    gc = max(0.08, min(0.92, g / cyc))
                    if frm not in edge_gc or gc > edge_gc[frm]:
                        edge_gc[frm] = gc
                        edge_tid[frm] = tid
            el.clear()

    ed_stats = {}
    for _, el in ET.iterparse(str(ed_tr), events=("end",)):
        if el.tag == "edge":
            fl = max(
                float(el.attrib.get("entered", 0)) + float(el.attrib.get("departed", 0)),
                float(el.attrib.get("left", 0)) + float(el.attrib.get("arrived", 0)),
            )
            if fl >= 50:
                ed_stats[el.attrib["id"]] = {
                    "flow": fl,
                    "wait": float(el.attrib.get("waitingTime", 0)),
                    "tl": float(el.attrib.get("timeLoss", 0)),
                }
            el.clear()

    net = sumolib.net.readNet(str(net_p), withInternal=False)
    n_act_all = sum(1 for t, tp in tls_type.items() if tp == "actuated")
    print(f"[LuST] TLS total={len(tls_type)}, actuated={n_act_all}, with static override={len(static_tids)}", flush=True)

    seeds = []
    for eid, st in ed_stats.items():
        if eid not in edge_gc or not net.hasEdge(eid):
            continue
        tid = edge_tid[eid]
        if tls_type.get(tid) != "actuated":
            continue
        e = net.getEdge(eid)
        if not e.allows("passenger"):
            continue
        nl = max(1, sum(1 for ln in e.getLanes() if ln.allows("passenger")))
        rho0 = st["flow"] / (nl * 1800.0 * edge_gc[eid])
        if st["flow"] >= 180:
            seeds.append((rho0, st["wait"], eid))
    seeds.sort(reverse=True)
    print(f"[LuST] Actuated candidate seed edges (flow>=180): {len(seeds)}", flush=True)

    kept, used_tls, centers = [], set(), []
    for _rho, _w, seid in seeds:
        e0 = net.getEdge(seid)
        b0 = _bearing(e0)
        chain, seen = [e0], {seid}
        for fwd in (True, False):
            cur = e0
            while len(chain) < 18 and sum(x.getLength() for x in chain) < 2000.0:
                nbrs = cur.getOutgoing().keys() if fwd else cur.getIncoming().keys()
                opts = []
                for ce in nbrs:
                    cid = ce.getID()
                    if cid in seen or cid.startswith(":") or not ce.allows("passenger"):
                        continue
                    if _ang_diff(_bearing(ce), _bearing(cur)) > 40.0 or _ang_diff(_bearing(ce), b0) > 65.0:
                        continue
                    fl = ed_stats.get(cid, {}).get("flow", 0.0)
                    if fl >= 100.0:
                        opts.append((fl, ce))
                if not opts:
                    break
                opts.sort(key=lambda x: -x[0])
                nxt = opts[0][1]
                chain.append(nxt) if fwd else chain.insert(0, nxt)
                seen.add(nxt.getID())
                cur = nxt

        tids = {edge_tid[e.getID()] for e in chain if e.getID() in edge_tid}
        act_tids = {t for t in tids if tls_type.get(t) == "actuated"}
        if len(act_tids) < 2 or (tids & used_tls):
            continue
        xs = [p[0] for e in chain for p in e.getShape()]
        ys = [p[1] for e in chain for p in e.getShape()]
        ctr = (float(np.mean(xs)), float(np.mean(ys)))
        if centers and min(math.hypot(ctr[0]-x, ctr[1]-y) for x, y in centers) < 600.0:
            continue
        rhos, flows = [], []
        for e in chain:
            eid = e.getID()
            if eid in edge_gc and eid in ed_stats:
                nl = max(1, sum(1 for ln in e.getLanes() if ln.allows("passenger")))
                rhos.append(ed_stats[eid]["flow"] / (nl * 1800.0 * edge_gc[eid]))
                flows.append(ed_stats[eid]["flow"])
        kept.append({
            "controlled_edges": [e.getID() for e in chain],
            "n_edges": len(chain),
            "n_tls": len(tids),
            "n_actuated_tls": len(act_tids),
            "n_static_override_tls": sum(1 for t in act_tids if t in static_tids),
            "length_m": round(float(sum(e.getLength() for e in chain)), 1),
            "max_rho0": round(float(max(rhos)), 4),
            "mean_rho0": round(float(np.mean(rhos)), 4),
            "mean_flow_veh_h": round(float(np.mean(flows)), 1),
            "center_xy": [round(ctr[0], 1), round(ctr[1], 1)],
        })
        used_tls |= tids
        centers.append(ctr)
        if len(kept) >= target_n:
            break

    kept.sort(key=lambda c: -c["max_rho0"])
    for i, c in enumerate(kept, 1):
        c["corridor_id"] = f"lust_c{i:02d}"
        print(f"  {c['corridor_id']} max_rho0={c['max_rho0']:.3f} mean_rho0={c['mean_rho0']:.3f} act_tls={c['n_actuated_tls']}/{c['n_tls']} (static_ov={c['n_static_override_tls']}) len={c['length_m']:.0f}m flow={c['mean_flow_veh_h']:.0f}", flush=True)

    reg = {
        "stage": "stage7_w4_1a_lust_discovery",
        "city": "Luxembourg_LuST_MIT",
        "n_corridors": len(kept),
        "corridors": kept,
    }
    out_reg.parent.mkdir(parents=True, exist_ok=True)
    out_reg.write_text(json.dumps(reg, indent=2), encoding="utf-8")
    print(f"WROTE {out_reg}", flush=True)


def run_lust_case(job: dict[str, Any]) -> dict[str, Any]:
    import traci
    import traci.constants as tc_const

    repo = Path(job["repo_root"]).resolve()
    sumo_bin = str(job["sumo_bin"])
    s12 = s7.load_frozen_stage1_2(repo)
    out_dir = Path(job["output_dir"]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    sp = out_dir / "lust_run_summary.json"
    if sp.exists() and not job.get("force", False):
        try:
            d = json.loads(sp.read_text(encoding="utf-8"))
            if d.get("stage7_schema") == 1:
                return {"status": "cached", "result": d}
        except Exception:
            pass

    cid = str(job["corridor_id"])
    sig_mode = str(job["signal_mode"])
    behavior = str(job["behavior"])
    strategy = str(job["strategy"])
    seed = int(job["seed"])
    controlled_edges = set(job["controlled_edges"])
    scen_dir = repo / "04_simulation_assets/sumo/lust/LuSTScenario-master/scenario"
    tll_cache = repo / "05_experiment_runs/stage7_ns_hardcore_20261208/w4_1a_lust/_tll_cache"
    net_p, routes, adds = lust_base_inputs(scen_dir, sig_mode, tll_cache_dir=tll_cache)

    dt = 0.5
    begin_s, eval_begin, end_s = 23400.0, 25200.0, 28800.0
    lookahead_m = 350.0 if strategy.startswith("eco_glosa_") else 240.0

    ed_em = out_dir / "ed_em.xml"
    ed_tr = out_dir / "ed_tr.xml"
    ed_add = out_dir / "ed.add.xml"
    stat_xml = out_dir / "stats.xml"
    ed_add.write_text(
        "<additional>\n"
        f'  <edgeData id="ed_em" type="emissions" file="{ed_em}" begin="{eval_begin}" end="{end_s}" excludeEmpty="true"/>\n'
        f'  <edgeData id="ed_tr" file="{ed_tr}" begin="{eval_begin}" end="{end_s}" excludeEmpty="true"/>\n'
        "</additional>\n",
        encoding="utf-8",
    )
    cmd = [
        sumo_bin, "-n", str(net_p), "-r", ",".join(routes),
        "-a", ",".join(adds + [str(ed_add)]),
        "--begin", str(begin_s), "--end", str(end_s), "--step-length", str(dt),
        "--route-steps", "300", "--seed", str(seed),
        "--ignore-junction-blocker", "20", "--time-to-teleport", "600",
        "--max-depart-delay", "600", "--ignore-route-errors", "true",
        "--device.emissions.probability", "1.0",
        "--statistic-output", str(stat_xml),
        "--no-step-log", "true", "--no-warnings", "true",
    ]
    if behavior == "F":
        cmd.extend(["--device.rerouting.probability", "0.0"])
    else:
        cmd.extend([
            "--device.rerouting.probability", "1.0",
            "--device.rerouting.period", "60", "--device.rerouting.pre-period", "60",
        ])

    t0 = time.monotonic()
    label = f"lust_{os.getpid()}_{int(t0*1000)%1000000}"
    for att in range(8):
        port = s7.find_free_port()
        try:
            traci.start(cmd, port=port, label=label)
            conn = traci.getConnection(label)
            break
        except Exception:
            if att == 7:
                raise
            time.sleep(0.5 + 0.5 * att)

    tls_phases = {}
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

    # Track green durations on controlled TLS lanes to measure Delta G directly!
    ctrl_lanes = [l for l in conn.lane.getIDList() if conn.lane.getEdgeID(l) in controlled_edges]
    ctrl_lane_set = set(ctrl_lanes)
    tls_map = {}
    for tid in conn.trafficlight.getIDList():
        for idx, grp in enumerate(conn.trafficlight.getControlledLinks(tid)):
            for c_it in grp:
                if len(c_it) >= 2 and c_it[0] in ctrl_lane_set and c_it[0] not in tls_map:
                    tls_map[c_it[0]] = (tid, idx)
    green_start: dict[str, float] = {}
    green_durs: list[float] = []

    vcls_cache, commanded, equipped_seen = {}, set(), set()
    leakage = 0
    bus_co2_mg = 0.0
    sub_vars = [tc_const.VAR_CO2EMISSION]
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
                    conn.vehicle.subscribe(vid, sub_vars)
                elif vc == "delivery":
                    conn.vehicle.setEmissionClass(vid, "HBEFA4/LCV_diesel_N1-III_Euro-6ab")
                elif vc in ("truck", "trailer"):
                    conn.vehicle.setEmissionClass(vid, "HBEFA4/RT_gt14-20t_Euro-VI_A-C")

            if strategy != "no_eco":
                curr_in = set()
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
                    if vcls_cache.get(vid) != "passenger":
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
                    v_cmd, _ = s7.compute_eco_speed_stage7(s12, strategy, v_now, v_max, dt, sig, rem_s, next_red, lg, ls)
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
                for _v, sv in conn.vehicle.getAllSubscriptionResults().items():
                    cm = float(sv[tc_const.VAR_CO2EMISSION])
                    if cm > -1e8:
                        bus_co2_mg += cm * dt
                for lid, (tid, tidx) in tls_map.items():
                    ryg = conn.trafficlight.getRedYellowGreenState(tid)
                    ch = ryg[tidx] if tidx < len(ryg) else "r"
                    if ch in ("G", "g"):
                        if lid not in green_start:
                            green_start[lid] = st_t - dt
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
        stats = {t: dict(rt.find(t).attrib) for t in ("vehicles", "teleports", "safety") if rt.find(t) is not None}
    part = s12.parse_edgedata_partition(ed_em, ed_tr, controlled_edges)
    gpkm = (part["co2_whole_kg"] * 1000.0 / part["vkt_whole_km"]) if part["vkt_whole_km"] > 0 else None
    res = {
        "stage7_schema": 1,
        "city": "Luxembourg_LuST",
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
        "waiting_end": int(stats.get("vehicles", {}).get("waiting", -1)),
        "mean_green_s": round(float(np.mean(green_durs)), 4) if green_durs else None,
        "n_green_eps": len(green_durs),
        "co2_gpkm_whole": round(gpkm, 5) if gpkm is not None else None,
        "bus_co2_whole_kg": round(bus_co2_mg / 1e6, 5),
        "partition": part,
    }
    tmp = out_dir / "lust_run_summary.json.tmp"
    tmp.write_text(json.dumps(res, indent=2), encoding="utf-8")
    os.replace(tmp, sp)
    for xp in (ed_em, ed_tr, ed_add, stat_xml):
        try:
            if xp.exists():
                xp.unlink()
        except OSError:
            pass
    return {"status": "ok", "result": res}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--sumo-bin", required=True)
    ap.add_argument("--discover", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--target-n", type=int, default=8)
    ap.add_argument("--registry", default="05_experiment_runs/stage7_ns_hardcore_20261208/w4_1a_lust/lust_corridor_registry.json")
    ap.add_argument("--signal-modes", default="actuated,static")
    ap.add_argument("--behaviors", default="F,R")
    ap.add_argument("--strategies", default="no_eco,eco_ead,eco_2ch_pure_red,eco_3ch_protected,eco_glosa_opt")
    ap.add_argument("--seeds", default="1001,1002,1003")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--shard-index", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=1)
    ap.add_argument("--output-dir", default="05_experiment_runs/stage7_ns_hardcore_20261208/w4_1a_lust")
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    reg_p = (repo / args.registry).resolve()
    if args.discover:
        discover_lust_corridors(repo, args.sumo_bin, reg_p, target_n=args.target_n)
    if args.run:
        reg = json.loads(reg_p.read_text(encoding="utf-8"))
        out_root = (repo / args.output_dir).resolve()
        smodes = [x.strip() for x in args.signal_modes.split(",") if x.strip()]
        behs = [x.strip() for x in args.behaviors.split(",") if x.strip()]
        strats = [x.strip() for x in args.strategies.split(",") if x.strip()]
        seeds = [int(x.strip()) for x in args.seeds.split(",") if x.strip()]
        jobs = []
        for sm in smodes:
            for beh in behs:
                for sd in seeds:
                    if "no_eco" in strats:
                        jobs.append({
                            "repo_root": str(repo), "sumo_bin": args.sumo_bin,
                            "corridor_id": "ALL_BASELINE", "signal_mode": sm, "behavior": beh,
                            "strategy": "no_eco", "seed": sd,
                            "controlled_edges": reg["corridors"][0]["controlled_edges"],
                            "output_dir": str(out_root / "_shared_baseline" / sm / beh / "no_eco" / f"seed_{sd}"),
                        })
                    for c in reg["corridors"]:
                        for st in strats:
                            if st == "no_eco":
                                continue
                            jobs.append({
                                "repo_root": str(repo), "sumo_bin": args.sumo_bin,
                                "corridor_id": c["corridor_id"], "signal_mode": sm, "behavior": beh,
                                "strategy": st, "seed": sd, "controlled_edges": c["controlled_edges"],
                                "output_dir": str(out_root / c["corridor_id"] / sm / beh / st / f"seed_{sd}"),
                            })
        my_jobs = [j for i, j in enumerate(jobs) if i % args.num_shards == args.shard_index]
        print(f"[LuST DiD] shard {args.shard_index}/{args.num_shards}: {len(my_jobs)}/{len(jobs)} runs", flush=True)
        res = []
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            futs = [ex.submit(run_lust_case, j) for j in my_jobs]
            for i, f in enumerate(as_completed(futs), 1):
                r = f.result()["result"]
                res.append(r)
                print(
                    f"[{i:03d}/{len(my_jobs):03d}] {r['corridor_id']:12s} {r['signal_mode']:8s} {r['behavior']} "
                    f"{r['strategy']:17s} s={r['seed']} | w={r['wall_s']:5.1f}s co2={r['partition']['co2_whole_kg']:7.1f} "
                    f"gpkm={r['co2_gpkm_whole']:.2f} G={r['mean_green_s']} tp={r['teleports']} lk={r['leakage']}",
                    flush=True,
                )
        sp = out_root / f"lust_did_shard{args.shard_index:02d}_of_{args.num_shards:02d}.json"
        sp.write_text(json.dumps({"n_runs": len(res), "runs": res}, indent=2))
        print(f"DONE wrote {sp}", flush=True)


if __name__ == "__main__":
    main()
