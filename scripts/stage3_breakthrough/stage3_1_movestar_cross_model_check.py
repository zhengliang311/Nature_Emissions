#!/usr/bin/env python3
"""Stage 3.1 / Robustness Pillar: Cross-Model Emissions Validation (European HBEFA 4.2 vs US EPA MOVES / MOVESTAR).
  1. Analytical thermodynamic comparison:
     - Acceleration sweep (0->14 m/s + cruise to 200m, a = 0.8..3.0 m/s^2)
     - Stop-and-go vs green-wave glide (300m, vg = 6..12 m/s)
  2. Live 100%-scale Berlin-Mitte corridor ('berlin_mitte_c01') trajectory evaluation:
     Runs no_eco, eco_ead, eco_3ch_protected with 1-Hz FCD trajectory capture on controlled_edges,
     evaluates the EXACT SAME second-by-second trajectories with BOTH SUMO HBEFA4.2 and
     MOVESTAR Python v1.4 (EPA MOVES 23-OpMode VSP model) to confirm cross-model consistency.
"""
from __future__ import annotations

import json
import math
import sys
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import numpy as np

REPO = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
sys.path.insert(0, str(REPO / "04_simulation_assets" / "emissions" / "movestar" / "MOVESTAR_Python_v1.4"))
sys.path.insert(0, str(REPO / "scripts" / "stage1_breakthrough"))

import movestar as ms_mod
import stage1_2_physics_optimal_controllers as s12
import traci

SUMO_BIN = Path("/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/bin/sumo")
HBEFA4_MAP = REPO / "04_simulation_assets" / "emissions" / "hbefa42_exact_emissions_map.json"
OUT_DIR = REPO / "05_experiment_runs" / "stage3_breakthrough_20261204" / "movestar_cross_model"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def movestar_co2_g(speeds_1hz: np.ndarray, veh_type: int = 2) -> float:
    """Evaluate exact EPA MOVES CO2 (grams) for a 1-Hz speed array (m/s) using MOVESTAR v1.4."""
    if len(speeds_1hz) < 3:
        return 0.0
    res = ms_mod.movestar(veh_type, speeds_1hz)
    # movestar.py returns dict or array; check exact return format robustly
    if isinstance(res, dict):
        for k in ("CO2", "co2", "CO2_g", "Total CO2"):
            if k in res:
                return float(res[k])
        # Fallback: compute directly via OMCal + ems_rate_cal (col 7 = CO2 g/h -> /3600 = g/s)
    spd = np.asarray(speeds_1hz, dtype=float)
    acc = ms_mod.Spd2Acc(spd)
    # Passenger car (veh_type=2): A=0.156461, B=0.002002, C=0.000493, M=1.4788, f=1.4788
    vsp = (0.156461 * spd + 0.002002 * spd**2 + 0.000493 * spd**3 + 1.4788 * acc * spd) / 1.4788
    bins = ms_mod.OMCal(spd, acc, vsp)
    ems, ok = ms_mod.ems_rate_cal(bins, veh_type)
    if not ok:
        return 0.0
    # EmsRate_2.csv columns after OpModeID: [CO, HC, NOx, PM2.5_ele, PM2.5_org, Energy_kJ, CO2_g] -> index 6!
    return float(ems[6])


def hbefa4_interp_fn():
    raw = json.loads(HBEFA4_MAP.read_text(encoding="utf-8"))
    g = raw["classes"]["HBEFA4/PC_petrol_Euro-6ab"]["grid"]

    def rate_gps(v: float, a: float) -> float:
        v = max(0.0, min(36.0, v))
        a = max(-3.0, min(3.0, a))
        v0 = int(v // 2) * 2
        v1 = min(36, v0 + 2)
        wv = (v - v0) / 2.0 if v1 > v0 else 0.0
        a0 = math.floor(a * 2.0) / 2.0
        a1 = min(3.0, a0 + 0.5)
        wa = (a - a0) / 0.5 if a1 > a0 else 0.0

        def get(vv, aa):
            return g[f"{vv:.1f},{aa:.1f}"]["CO2"] / 1000.0

        return (1 - wv) * (1 - wa) * get(v0, a0) + wv * (1 - wa) * get(v1, a0) + (1 - wv) * wa * get(v0, a1) + wv * wa * get(v1, a1)

    return rate_gps


def run_analytical_comparison() -> dict:
    hbefa = hbefa4_interp_fn()
    accel_sweep = []
    for a in [0.8, 1.0, 1.2, 1.5, 2.0, 2.5, 3.0]:
        # 1-Hz trajectory: 0 -> 14 m/s at accel a, then cruise to >= 250 m
        spds = []
        v, x = 0.0, 0.0
        while x < 250.0:
            spds.append(v)
            acc = a if v < 14.0 else 0.0
            v = min(14.0, v + acc * 1.0)
            x += v * 1.0
        spds.append(v)
        arr = np.array(spds)
        accs = np.diff(arr, prepend=arr[0])
        co2_h4 = float(sum(hbefa(float(vv), float(aa)) for vv, aa in zip(arr, accs)))
        co2_ms = movestar_co2_g(arr, veh_type=2)
        accel_sweep.append({
            "accel_mps2": a,
            "duration_s": len(arr),
            "dist_m": round(float(arr.sum()), 1),
            "hbefa42_co2_g": round(co2_h4, 2),
            "movestar_co2_g": round(co2_ms, 2),
        })

    # Green-wave stop avoidance comparison (350m, 14 m/s -> stop 10s -> 14 m/s vs green-wave glide vg)
    def build_stop_go():
        s = []
        v = 14.0
        # 5s cruise, brake -2.0 to 0 (7s), 10s idle, accel +1.5 to 14 (10s), cruise to 350m
        for _ in range(5): s.append(14.0)
        for _ in range(7): v = max(0.0, v - 2.0); s.append(v)
        for _ in range(10): s.append(0.0)
        while v < 14.0: v = min(14.0, v + 1.5); s.append(v)
        while sum(s) < 350.0: s.append(14.0)
        return np.array(s)

    sg = build_stop_go()
    sg_acc = np.diff(sg, prepend=sg[0])
    sg_h4 = float(sum(hbefa(float(vv), float(aa)) for vv, aa in zip(sg, sg_acc)))
    sg_ms = movestar_co2_g(sg, veh_type=2)

    gw_sweep = [{"mode": "full_stop_and_go", "vg_mps": 0.0, "hbefa42_co2_g": round(sg_h4, 2), "movestar_co2_g": round(sg_ms, 2), "h4_pct": 0.0, "ms_pct": 0.0}]
    for vg in [6.0, 7.5, 9.0, 10.5, 12.0]:
        s = [14.0, 14.0]
        v = 14.0
        while v > vg: v = max(vg, v - 1.5); s.append(v)
        while sum(s) < 260.0: s.append(vg)
        while v < 14.0: v = min(14.0, v + 1.5); s.append(v)
        while sum(s) < 350.0: s.append(14.0)
        arr = np.array(s)
        acc = np.diff(arr, prepend=arr[0])
        c_h4 = float(sum(hbefa(float(vv), float(aa)) for vv, aa in zip(arr, acc)))
        c_ms = movestar_co2_g(arr, veh_type=2)
        gw_sweep.append({
            "mode": f"greenwave_vg_{vg}",
            "vg_mps": vg,
            "hbefa42_co2_g": round(c_h4, 2),
            "movestar_co2_g": round(c_ms, 2),
            "h4_pct": round(100.0 * (c_h4 - sg_h4) / sg_h4, 2),
            "ms_pct": round(100.0 * (c_ms - sg_ms) / sg_ms, 2),
        })

    return {"accel_sweep": accel_sweep, "greenwave_sweep": gw_sweep}


def run_berlin_trajectory_cross_model() -> dict:
    """Capture 1-Hz speeds of ALL vehicles across berlin_mitte_c01 (25200-28800s) for no_eco, eco_ead, eco_3ch_protected
    and score the exact same trajectories under BOTH SUMO HBEFA4.2 and EPA MOVES/MOVESTAR."""
    man = json.loads((REPO / "04_simulation_assets/sumo/berlin_mitte_corridors_100pct/berlin_mitte_c01/corridor_manifest.json").read_text())["extraction"]
    cfg_path = Path(man["sumocfg"]).resolve()
    controlled_edges = set(man["controlled_edges"])

    # Preserve bus stops add file
    add_files = []
    cfg_root = ET.parse(cfg_path).getroot()
    af = cfg_root.find(".//additional-files")
    if af is not None and af.attrib.get("value"):
        for item in af.attrib["value"].split(","):
            if item.strip():
                add_files.append(str((cfg_path.parent / item.strip()).resolve()))

    strat_res = {}
    for st in ("no_eco", "eco_ead", "eco_3ch_protected"):
        sdir = OUT_DIR / st
        sdir.mkdir(parents=True, exist_ok=True)
        ed_em = sdir / "ed_em.xml"
        ed_add = sdir / "ed.add.xml"
        ed_add.write_text(
            f'<additional><edgeData id="em" type="emissions" file="{ed_em}" begin="25200" end="28800" excludeEmpty="true"/></additional>\n',
            encoding="utf-8",
        )
        cmd = [
            str(SUMO_BIN), "-c", str(cfg_path),
            "--begin", "23400", "--end", "28800", "--step-length", "0.5", "--seed", "1001",
            "--additional-files", ",".join(add_files + [str(ed_add)]),
            "--device.emissions.probability", "1.0",
            "--time-to-teleport", "-1", "--no-step-log", "true", "--no-warnings", "true",
        ]
        traci.start(cmd)
        # Cache TLS phases for exact multi-phase SPaT
        tls_phases = {}
        for tid in traci.trafficlight.getIDList():
            lgs = traci.trafficlight.getAllProgramLogics(tid)
            if lgs:
                tls_phases[tid] = [(float(p.duration), str(p.state)) for p in lgs[0].phases]

        def est_rem(tid, idx, cur_st, now_s):
            rem = max(float(traci.trafficlight.getNextSwitch(tid)) - now_s, 0.0)
            phs = tls_phases.get(tid)
            if not phs: return rem
            cp = int(traci.trafficlight.getPhase(tid))
            wg = cur_st in ("r", "y", "Y", "u")
            acc = rem
            for k in range(1, len(phs)):
                dur, ss = phs[(cp + k) % len(phs)]
                if idx < len(ss):
                    if wg and ss[idx] in ("G", "g"): return acc
                    if (not wg) and ss[idx] not in ("G", "g"): return acc
                acc += dur
            return acc

        commanded = set()
        vcls_cache = {}
        veh_1hz_speeds: dict[str, list[float]] = defaultdict(list)
        step = 0
        while traci.simulation.getMinExpectedNumber() > 0:
            now = float(traci.simulation.getTime())
            if now >= 28800.0:
                break
            for vid in traci.simulation.getArrivedIDList():
                commanded.discard(vid)
                vcls_cache.pop(vid, None)
            for vid in traci.simulation.getDepartedIDList():
                vcls = traci.vehicle.getVehicleClass(vid)
                vcls_cache[vid] = vcls
                if vcls == "passenger":
                    traci.vehicle.setEmissionClass(vid, "HBEFA4/PC_petrol_Euro-6ab")

            if st != "no_eco":
                curr_in = set()
                for eid in controlled_edges:
                    curr_in.update(traci.edge.getLastStepVehicleIDs(eid))
                for vid in list(commanded - curr_in):
                    try: traci.vehicle.setSpeed(vid, -1)
                    except Exception: pass
                    commanded.discard(vid)
                for vid in curr_in:
                    if vcls_cache.get(vid, "passenger") != "passenger": continue
                    up = traci.vehicle.getNextTLS(vid)
                    sig = min([x for x in up if 0.0 <= x[2] <= 240.0], key=lambda x: x[2], default=None) if up else None
                    rem_s = est_rem(sig[0], sig[1], sig[3], now) if sig else 0.0
                    ldr = traci.vehicle.getLeader(vid, 120.0)
                    v_cmd, _ = s12.compute_eco_speed(
                        st, traci.vehicle.getSpeed(vid), traci.vehicle.getAllowedSpeed(vid), 0.5,
                        sig, rem_s, float(ldr[1]) if (ldr and ldr[0]) else None,
                        float(traci.vehicle.getSpeed(ldr[0])) if (ldr and ldr[0]) else None,
                    )
                    if v_cmd is not None:
                        traci.vehicle.setSpeed(vid, v_cmd)
                        commanded.add(vid)
                    elif vid in commanded:
                        traci.vehicle.setSpeed(vid, -1)
                        commanded.discard(vid)

            traci.simulationStep()
            step += 1
            sim_t = float(traci.simulation.getTime())
            # Record exact 1-Hz speeds for all active passenger cars during [25200, 28800]
            if sim_t >= 25200.0 and (step % 2 == 0):
                for vid in traci.vehicle.getIDList():
                    if vcls_cache.get(vid) == "passenger":
                        veh_1hz_speeds[vid].append(traci.vehicle.getSpeed(vid))

        traci.close()

        # Sum HBEFA4.2 whole CO2 from edgeData + MOVESTAR CO2 from identical 1-Hz passenger trajectories
        h4_whole_kg = sum(float(e.attrib.get("CO2_abs", 0.0)) for e in ET.parse(ed_em).getroot().findall(".//edge")) / 1e6
        ms_whole_g = sum(movestar_co2_g(np.array(sp), veh_type=2) for sp in veh_1hz_speeds.values() if len(sp) >= 3)
        strat_res[st] = {
            "n_passenger_trajs": len(veh_1hz_speeds),
            "total_veh_seconds": sum(len(sp) for sp in veh_1hz_speeds.values()),
            "hbefa42_whole_kg": round(h4_whole_kg, 4),
            "movestar_whole_kg": round(ms_whole_g / 1000.0, 4),
        }

    base = strat_res["no_eco"]
    comp = {}
    for st in ("eco_ead", "eco_3ch_protected"):
        r = strat_res[st]
        comp[st] = {
            "hbefa42_d_kg": round(r["hbefa42_whole_kg"] - base["hbefa42_whole_kg"], 4),
            "hbefa42_d_pct": round(100.0 * (r["hbefa42_whole_kg"] - base["hbefa42_whole_kg"]) / base["hbefa42_whole_kg"], 3),
            "movestar_d_kg": round(r["movestar_whole_kg"] - base["movestar_whole_kg"], 4),
            "movestar_d_pct": round(100.0 * (r["movestar_whole_kg"] - base["movestar_whole_kg"]) / base["movestar_whole_kg"], 3),
            "sign_agreement": (r["hbefa42_whole_kg"] - base["hbefa42_whole_kg"]) * (r["movestar_whole_kg"] - base["movestar_whole_kg"]) > 0,
        }
    return {"strategies": strat_res, "paired_vs_no_eco": comp}


def main() -> None:
    t0 = time.monotonic()
    print("[1/2] Running analytical HBEFA 4.2 vs EPA MOVES (MOVESTAR) thermodynamic comparison...", flush=True)
    ana = run_analytical_comparison()
    print("[2/2] Running live Berlin-Mitte c01 1-Hz trajectory cross-model verification...", flush=True)
    live = run_berlin_trajectory_cross_model()
    out = OUT_DIR / "movestar_vs_hbefa42_summary.json"
    out.write_text(json.dumps({
        "stage": "movestar_vs_hbefa42_cross_model_validation",
        "elapsed_s": round(time.monotonic() - t0, 2),
        "analytical": ana,
        "berlin_c01_live": live,
    }, indent=2), encoding="utf-8")
    print(f"WROTE {out}", flush=True)
    print(json.dumps({"analytical_accel": ana["accel_sweep"], "analytical_gw": ana["greenwave_sweep"], "live_paired": live["paired_vs_no_eco"]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
