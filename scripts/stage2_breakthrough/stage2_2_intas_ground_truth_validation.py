#!/usr/bin/env python3
"""Stage 2.2 (Gate 2 Second Pillar): 100%-Scale Full-City Pure-Microscopic InTAS (Ingolstadt)
Ground-Truth Validation of Cross-Scale F vs R Effects (Zero Meso-Micro Approximation!).

Applies strictly local control ('no_eco', 'eco_ead', 'eco_3ch_protected') ONLY inside
corridor 'intas_c01' (1,600m, 4 TLS, 846 veh/h) embedded in the FULL 100%-scale city of
Ingolstadt (22,571 morning-peak vehicles, 06:30-08:00, step-length 0.5s, unified HBEFA4.2):
  - F (Fixed-route):  --device.rerouting.probability 0.0
  - R (Dynamic citywide rerouting): --device.rerouting.probability 1.0 --device.rerouting.period 60
Measures exact citywide micro/outside/whole HBEFA4.2 CO2, rerouted corridor demand alpha_R = D_R/D_F,
and Three-Channel Capacity Decomposition in a completely independent second German city.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import traci

REPO = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
sys.path.insert(0, str(REPO / "scripts" / "stage1_breakthrough"))
import stage1_2_physics_optimal_controllers as s12

SUMO_BIN = Path("/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/bin/sumo")
INTAS_SCEN = REPO / "04_simulation_assets" / "sumo" / "intas" / "scenario"
STAGE2_OUT = REPO / "05_experiment_runs" / "stage2_breakthrough_20261204"
INTAS_REG_PATH = STAGE2_OUT / "intas_corridor_registry.json"


def run_intas_full_city_case(job: dict) -> dict:
    out_dir = Path(job["output_dir"]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    summary_path = out_dir / "intas_run_summary.json"
    if summary_path.exists() and not job.get("force", False):
        return {"job": job, "status": "cached", "result": json.loads(summary_path.read_text(encoding="utf-8"))}

    tripinfo_xml = out_dir / "tripinfo.xml"
    stat_xml = out_dir / "statistics.xml"
    ed_em_xml = out_dir / "edgedata_emissions.xml"
    ed_tr_xml = out_dir / "edgedata_traffic.xml"
    ed_add_xml = out_dir / "edgedata_outputs.add.xml"

    begin_s, eval_begin, end_s, dt = 23400.0, 25200.0, 28800.0, 0.5
    ed_add_xml.write_text(
        "<additional>\n"
        f'  <edgeData id="ed_em" type="emissions" file="{ed_em_xml}" begin="{eval_begin}" end="{end_s}" excludeEmpty="true"/>\n'
        f'  <edgeData id="ed_tr" file="{ed_tr_xml}" begin="{eval_begin}" end="{end_s}" excludeEmpty="true"/>\n'
        "</additional>\n",
        encoding="utf-8",
    )

    route_files = ["routes/BusRoutes.flow.xml"] + [f"routes/InTAS_{i:03d}.rou.xml" for i in range(1, 23)]
    route_files = [str(INTAS_SCEN / r) for r in route_files if (INTAS_SCEN / r).exists()]

    sumo_cmd = [
        str(SUMO_BIN),
        "-n", str(INTAS_SCEN / "ingolstadt.net.xml"),
        "-r", ",".join(route_files),
        "-a", f"{INTAS_SCEN / 'BusStations.add.xml'},{ed_add_xml}",
        "--begin", str(begin_s),
        "--end", str(end_s),
        "--step-length", str(dt),
        "--seed", str(job["seed"]),
        "--route-steps", "200",
        "--ignore-junction-blocker", "15",
        "--time-to-teleport", "300",
        "--tripinfo-output", str(tripinfo_xml),
        "--tripinfo-output.write-unfinished", "true",
        "--device.emissions.probability", "1.0",
        "--statistic-output", str(stat_xml),
        "--no-step-log", "true",
        "--no-warnings", "true",
    ]
    if job["behavior"] == "R":
        sumo_cmd.extend([
            "--device.rerouting.probability", "1.0",
            "--device.rerouting.period", "60",
            "--device.rerouting.adaptation-interval", "10",
            "--device.rerouting.adaptation-weight", "0.5",
        ])
    else:
        sumo_cmd.extend(["--device.rerouting.probability", "0.0"])

    controlled_edges = set(job["controlled_edges"])
    strategy = job["strategy"]
    fleet_profile = job["fleet_profile"]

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
    commanded: set[str] = set()
    vcls_cache: dict[str, str] = {}
    tls_logic_cache: dict[str, list[tuple[float, str]]] = {}
    mode_counts: dict[str, int] = defaultdict(int)
    equipped_seen: set[str] = set()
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
                traci.vehicle.setEmissionClass(vid, s12.assign_passenger_emission_class(vid, fleet_profile))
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
                if vcls != "passenger":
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
                v_cmd, mtag = s12.compute_eco_speed(strategy, v_now, v_max, dt, sig, rem_s, ldr_gap_m, ldr_spd)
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
            edge_vehs = {lane_to_edge[lid]: set(traci.edge.getLastStepVehicleIDs(lane_to_edge[lid])) for lid in tls_lane_map}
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
                        "green_s": round(ep.end_s - ep.start_s, 2), "init_n": ep.init_n,
                        "total_x": len(at), "t4": round(t4, 3) if t4 else None,
                        "h_late": round(hl, 4) if hl else None, "L4": round(l4, 4) if l4 else None,
                        "ds_blk": round(ep.ds_blocked / max(ep.steps, 1), 3),
                    })
                prev_on_lane[lid] = curr

    traci.close()
    wall = round(time.monotonic() - t0, 2)
    stats = {}
    if stat_xml.exists():
        root = ET.parse(stat_xml).getroot()
        stats = {t: dict(root.find(t).attrib) for t in ("vehicles", "teleports", "safety", "vehicleTripStatistics") if root.find(t) is not None}

    part = s12.parse_edgedata_partition(ed_em_xml, ed_tr_xml, controlled_edges)
    qeps = [e for e in finished_eps if e["init_n"] >= 4 and e["ds_blk"] < 0.1]
    def m_f(lst, k):
        vs = [e[k] for e in lst if e[k] is not None]
        return round(float(np.mean(vs)), 4) if vs else None

    res = {
        "city": "Ingolstadt_InTAS_100pct",
        "corridor_id": job["corridor_id"],
        "behavior": job["behavior"],
        "strategy": strategy,
        "seed": job["seed"],
        "wall_s": wall,
        "leakage": leakage,
        "equipped_seen": len(equipped_seen),
        "sumo_stats": stats,
        "partition": part,
        "three_channel": {
            "n_eps": len(finished_eps), "n_queued_open": len(qeps),
            "G_s": m_f(qeps, "green_s"), "t4_s": m_f(qeps, "t4"),
            "h_late_s": m_f(qeps, "h_late"), "L4_s": m_f(qeps, "L4"), "Qx": m_f(qeps, "total_x"),
        },
        "mode_counts": dict(mode_counts),
    }
    summary_path.write_text(json.dumps(res, indent=2), encoding="utf-8")
    return {"job": job, "status": "ok", "result": res}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corridor-id", default="intas_c01")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--seed", type=int, default=1001)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    t0 = time.monotonic()
    reg = json.loads(INTAS_REG_PATH.read_text(encoding="utf-8"))
    cinfo = next(c for c in reg["corridors"] if c["corridor_id"] == args.corridor_id)

    jobs = []
    for beh in ("F", "R"):
        for st in ("no_eco", "eco_ead", "eco_3ch_protected"):
            jobs.append({
                "corridor_id": args.corridor_id,
                "behavior": beh,
                "strategy": st,
                "seed": args.seed,
                "fleet_profile": "berlin_2022_official",
                "controlled_edges": cinfo["edges"],
                "output_dir": str(STAGE2_OUT / "intas_ground_truth" / args.corridor_id / beh / st / f"seed_{args.seed}"),
                "force": args.force,
            })

    print(f"Running {len(jobs)} 100%-scale full-city InTAS ground-truth runs ({args.corridor_id}, F vs R)...", flush=True)
    res_map = {}
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(run_intas_full_city_case, j): j for j in jobs}
        for i, fut in enumerate(as_completed(futs), 1):
            rec = fut.result()
            r = rec["result"]
            p = r["partition"]
            c = r["three_channel"]
            res_map[(r["behavior"], r["strategy"])] = r
            print(
                f"[{i}/{len(jobs)}] InTAS {r['corridor_id']} {r['behavior']} {r['strategy']:17s} | "
                f"wall={r['wall_s']}s micro={p['co2_micro_kg']:.2f}kg whole={p['co2_whole_kg']:.2f}kg "
                f"micro_left={p['micro_left_veh']} G={c['G_s']} Qx={c['Qx']} leak={r['leakage']}",
                flush=True,
            )

    contrasts = {}
    for beh in ("F", "R"):
        b0 = res_map[(beh, "no_eco")]
        contrasts[beh] = {}
        for st in ("eco_ead", "eco_3ch_protected"):
            bs = res_map[(beh, st)]
            bp, sp = b0["partition"], bs["partition"]
            contrasts[beh][st] = {
                "d_micro_kg": round(sp["co2_micro_kg"] - bp["co2_micro_kg"], 4),
                "d_micro_pct": round(100.0 * (sp["co2_micro_kg"] - bp["co2_micro_kg"]) / max(bp["co2_micro_kg"], 1e-6), 3),
                "d_whole_kg": round(sp["co2_whole_kg"] - bp["co2_whole_kg"], 4),
                "d_whole_pct": round(100.0 * (sp["co2_whole_kg"] - bp["co2_whole_kg"]) / max(bp["co2_whole_kg"], 1e-6), 3),
                "alpha_corridor_flow_ratio": round(sp["micro_left_veh"] / max(bp["micro_left_veh"], 1), 4),
                "d_wait_whole_veh_s": round(sp["wait_whole_veh_s"] - bp["wait_whole_veh_s"], 1),
                "d_Qx": round(bs["three_channel"]["Qx"] - b0["three_channel"]["Qx"], 3) if (bs["three_channel"]["Qx"] and b0["three_channel"]["Qx"]) else None,
                "d_G_s": round(bs["three_channel"]["G_s"] - b0["three_channel"]["G_s"], 3) if (bs["three_channel"]["G_s"] and b0["three_channel"]["G_s"]) else None,
            }
        contrasts[beh]["R3_I_whole_kg"] = round(res_map[(beh, "eco_ead")]["partition"]["co2_whole_kg"] - res_map[(beh, "eco_3ch_protected")]["partition"]["co2_whole_kg"], 4)
        contrasts[beh]["R3_N_whole_kg"] = round(b0["partition"]["co2_whole_kg"] - res_map[(beh, "eco_3ch_protected")]["partition"]["co2_whole_kg"], 4)

    out = STAGE2_OUT / f"intas_ground_truth_{args.corridor_id}_summary.json"
    out.write_text(json.dumps({
        "stage": "stage2_2_intas_full_city_ground_truth",
        "corridor_id": args.corridor_id,
        "elapsed_s": round(time.monotonic() - t0, 2),
        "contrasts": contrasts,
        "runs": {f"{k[0]}_{k[1]}": v for k, v in res_map.items()},
    }, indent=2), encoding="utf-8")
    print(f"WROTE {out}", flush=True)
    print(json.dumps(contrasts, indent=2), flush=True)


if __name__ == "__main__":
    main()
