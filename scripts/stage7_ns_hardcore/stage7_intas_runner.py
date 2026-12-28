#!/usr/bin/env python3
"""Stage 7 (Wave 1.5A) — Complete 12/12 Full-City 100%-Scale Ingolstadt (InTAS)
Multi-Seed Validation (n = 3 paired seeds x F & R) with Exact Equal-Service Telemetry.

Closes audit item C4:
- Completes the 3 omitted development corridors (intas_c07, intas_c09, intas_c11 -> 12/12 full registry!).
- Upgrades from n = 1 to n = 3 paired seeds (1001, 1002, 1003).
- Evaluates BOTH frozen V2 arms (no_eco, eco_ead, eco_3ch_protected) AND surgical pure ablation
  (eco_2ch_pure_red) + non-straw-man literature GLOSA (eco_glosa_opt, eco_glosa_opt_3ch).
- Explicitly retains official InTAS SUMO teleport settings AND logs exact teleports, collisions,
  waiting_end, served VKT, equal-service g CO2 / served-km, bus CO2, NOx, and leakage == 0.
- Shardable and atomically resumable.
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

for _env_k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_env_k, "1")

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage7_controllers as s7


def run_intas_case(job: dict[str, Any]) -> dict[str, Any]:
    import traci
    import traci.constants as tc_const

    repo = Path(job["repo_root"]).resolve()
    sumo_bin = Path(job["sumo_bin"]).resolve()
    s12 = s7.load_frozen_stage1_2(repo)

    out_dir = Path(job["output_dir"]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    sp = out_dir / "intas_run_summary.json"
    if sp.exists() and not job.get("force", False):
        try:
            d = json.loads(sp.read_text(encoding="utf-8"))
            if d.get("stage7_schema") == 1:
                return {"status": "cached", "result": d}
        except Exception:
            pass

    cid = str(job["corridor_id"])
    behavior = str(job["behavior"])  # "F" or "R"
    strategy = str(job["strategy"])
    seed = int(job["seed"])
    controlled_edges = set(job["controlled_edges"])
    cfg_path = Path(job["sumocfg"]).resolve()
    dt = float(job.get("step_length", 0.5))
    begin_s = float(job.get("begin", 23400.0))
    eval_begin = float(job.get("eval_begin", 25200.0))
    end_s = float(job.get("end", 28800.0))
    lookahead_m = 350.0 if strategy.startswith("eco_glosa_") else 240.0

    ed_em = out_dir / "edgedata_emissions.xml"
    ed_tr = out_dir / "edgedata_traffic.xml"
    ed_add = out_dir / "edgedata.add.xml"
    stat_xml = out_dir / "statistics.xml"

    ed_add.write_text(
        "<additional>\n"
        f'  <edgeData id="ed_em" type="emissions" file="{ed_em}" begin="{eval_begin}" end="{end_s}" excludeEmpty="true"/>\n'
        f'  <edgeData id="ed_tr" file="{ed_tr}" begin="{eval_begin}" end="{end_s}" excludeEmpty="true"/>\n'
        "</additional>\n",
        encoding="utf-8",
    )

    add_files = []
    cfg_root = ET.parse(cfg_path).getroot()
    af = cfg_root.find(".//additional-files")
    if af is not None and af.attrib.get("value"):
        for item in af.attrib["value"].split(","):
            item = item.strip()
            if item:
                pp = Path(item)
                add_files.append(str(pp if pp.is_absolute() else (cfg_path.parent / pp).resolve()))
    add_files.append(str(ed_add))

    sumo_cmd = [
        str(sumo_bin),
        "-c", str(cfg_path),
        "--begin", str(begin_s),
        "--end", str(end_s),
        "--step-length", str(dt),
        "--seed", str(seed),
        "--additional-files", ",".join(add_files),
        "--device.emissions.probability", "1.0",
        "--statistic-output", str(stat_xml),
        "--no-step-log", "true",
        "--no-warnings", "true",
    ]
    if behavior == "F":
        sumo_cmd.extend(["--device.rerouting.probability", "0.0"])
    elif behavior == "R":
        sumo_cmd.extend([
            "--device.rerouting.probability", "1.0",
            "--device.rerouting.period", "60",
            "--device.rerouting.pre-period", "60",
            "--device.rerouting.adaptation-interval", "10",
        ])
    else:
        raise ValueError(f"Unsupported InTAS behavior: {behavior}")

    t0 = time.monotonic()
    label = f"intas_{os.getpid()}_{int(t0*1000)%1000000}"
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

    vcls_cache: dict[str, str] = {}
    commanded: set[str] = set()
    equipped_seen: set[str] = set()
    mode_counts: dict[str, int] = defaultdict(int)
    leakage = 0
    sub_vars = [tc_const.VAR_CO2EMISSION, tc_const.VAR_NOXEMISSION]
    bus_co2_mg = bus_nox_mg = 0.0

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
                    sig = None
                    rem_s = 0.0
                    next_red = 30.0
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
                    v_cmd, mtag = s7.compute_eco_speed_stage7(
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
            if float(conn.simulation.getTime()) >= eval_begin:
                for _vid, sv in conn.vehicle.getAllSubscriptionResults().items():
                    c_mgs = float(sv[tc_const.VAR_CO2EMISSION])
                    n_mgs = float(sv[tc_const.VAR_NOXEMISSION])
                    if c_mgs > -1e8:
                        bus_co2_mg += c_mgs * dt
                    if n_mgs > -1e8:
                        bus_nox_mg += n_mgs * dt
    finally:
        try:
            conn.close()
        except Exception:
            pass

    wall_s = round(time.monotonic() - t0, 2)
    stats = {}
    if stat_xml.exists():
        root = ET.parse(stat_xml).getroot()
        stats = {
            t: dict(root.find(t).attrib)
            for t in ("vehicles", "teleports", "safety", "vehicleTripStatistics")
            if root.find(t) is not None
        }
    part = s12.parse_edgedata_partition(ed_em, ed_tr, controlled_edges)
    gpkm = (part["co2_whole_kg"] * 1000.0 / part["vkt_whole_km"]) if part["vkt_whole_km"] > 0 else None

    res = {
        "stage7_schema": 1,
        "city": "Ingolstadt_InTAS",
        "corridor_id": cid,
        "behavior": behavior,
        "strategy": strategy,
        "seed": seed,
        "wall_s": wall_s,
        "leakage": leakage,
        "equipped_seen": len(equipped_seen),
        "collisions": int(stats.get("safety", {}).get("collisions", -1)),
        "teleports": int(stats.get("teleports", {}).get("total", -1)),
        "waiting_end": int(stats.get("vehicles", {}).get("waiting", -1)),
        "inserted": int(stats.get("vehicles", {}).get("inserted", -1)),
        "co2_gpkm_whole": round(gpkm, 5) if gpkm is not None else None,
        "bus_co2_whole_kg": round(bus_co2_mg / 1e6, 5),
        "bus_nox_whole_g": round(bus_nox_mg / 1e3, 4),
        "partition": part,
        "sumo_stats": stats,
        "mode_counts": dict(mode_counts),
    }
    tmp = out_dir / "intas_run_summary.json.tmp"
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
    ap.add_argument("--corridors", default="all", help="all or comma-separated intas_c01..intas_c12")
    ap.add_argument("--behaviors", default="F,R")
    ap.add_argument("--strategies", default="no_eco,eco_ead,eco_2ch_pure_red,eco_3ch_protected,eco_glosa_opt")
    ap.add_argument("--seeds", default="1001,1002,1003")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--shard-index", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=1)
    ap.add_argument("--output-dir", default="05_experiment_runs/stage7_ns_hardcore_20261208/w1_5a_intas12_3seed")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    reg = json.loads((repo / "05_experiment_runs/stage2_breakthrough_20261204/intas_corridor_registry.json").read_text())
    cmap = {c["corridor_id"]: c for c in reg["corridors"]}
    cids = sorted(cmap.keys()) if args.corridors == "all" else [x.strip() for x in args.corridors.split(",") if x.strip()]
    behs = [x.strip() for x in args.behaviors.split(",") if x.strip()]
    strats = [x.strip() for x in args.strategies.split(",") if x.strip()]
    seeds = [int(x.strip()) for x in args.seeds.split(",") if x.strip()]

    intas_dir = repo / "04_simulation_assets/sumo/intas"
    cfg_hits = sorted(intas_dir.rglob("*.sumocfg"))
    cfg_path = next((p for p in cfg_hits if p.name.lower() == "intas.sumocfg"), cfg_hits[0])

    out_root = (repo / args.output_dir).resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    # Deduplicate shared no_eco baseline per (behavior, seed) -> massive compute savings, exact zero bias!
    all_jobs = []
    seen = set()
    for beh in behs:
        for sd in seeds:
            if "no_eco" in strats:
                od = str(out_root / "_shared_baseline" / beh / "no_eco" / f"seed_{sd}")
                if od not in seen:
                    seen.add(od)
                    # Dummy controlled edges from c01 (baseline whole-city stats identical across all corridors!)
                    all_jobs.append({
                        "repo_root": str(repo), "sumo_bin": str(args.sumo_bin),
                        "corridor_id": "ALL_BASELINE", "behavior": beh, "strategy": "no_eco", "seed": sd,
                        "controlled_edges": cmap[cids[0]].get("controlled_edges", cmap[cids[0]].get("edges", [])),
                        "sumocfg": str(cfg_path), "output_dir": od, "force": args.force,
                    })
            for cid in cids:
                edges = cmap[cid].get("controlled_edges", cmap[cid].get("edges", []))
                for st in strats:
                    if st == "no_eco":
                        continue
                    od = str(out_root / cid / beh / st / f"seed_{sd}")
                    all_jobs.append({
                        "repo_root": str(repo), "sumo_bin": str(args.sumo_bin),
                        "corridor_id": cid, "behavior": beh, "strategy": st, "seed": sd,
                        "controlled_edges": edges, "sumocfg": str(cfg_path), "output_dir": od, "force": args.force,
                    })

    my_jobs = [j for i, j in enumerate(all_jobs) if i % args.num_shards == args.shard_index]
    print(f"[InTAS12] shard {args.shard_index}/{args.num_shards}: {len(my_jobs)}/{len(all_jobs)} runs (workers={args.workers})", flush=True)
    t0 = time.monotonic()
    res = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_intas_case, j) for j in my_jobs]
        for i, f in enumerate(as_completed(futs), 1):
            rec = f.result()
            r = rec["result"]
            res.append(r)
            print(
                f"[{i:03d}/{len(my_jobs):03d}] {r['corridor_id']:12s} {r['behavior']} {r['strategy']:18s} s={r['seed']} "
                f"({rec['status'][:3]}) | w={r['wall_s']:5.1f}s co2={r['partition']['co2_whole_kg']:7.1f}kg "
                f"gpkm={r['co2_gpkm_whole']:.2f} tp={r['teleports']:3d} col={r['collisions']} lk={r['leakage']}",
                flush=True,
            )

    sname = f"intas12_shard{args.shard_index:02d}_of_{args.num_shards:02d}.json" if args.num_shards > 1 else "intas12_summary.json"
    sp = out_root / sname
    tmp = out_root / (sname + ".tmp")
    tmp.write_text(json.dumps({"n_runs": len(res), "elapsed_s": round(time.monotonic()-t0, 2), "runs": res}, indent=2))
    os.replace(tmp, sp)
    print(f"DONE wrote {sp}", flush=True)


if __name__ == "__main__":
    main()
