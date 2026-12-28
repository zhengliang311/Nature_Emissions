#!/usr/bin/env python3
"""Stage 7 (Wave 4.4 / Audit D6) — Exact Same-Engine Unbiasedness Verification of the
Dimensionless Micro-to-Macro Interface (`proxy_R` vs True 0.5-s Microscopic DTA `micro_R`).

Protocol (100%-scale full-city Ingolstadt InTAS, zero cross-engine confounding):
- For representative corridors spanning baseline saturation quartiles (e.g. c01, c04, c08, c12)
  and paired seeds (1001, 1002, 1003):
  1. Calibrate the exact fixed-route (`F`) speed-transfer ratio `f_v = v_micro_treat / v_micro_base`
     and effective corridor travel-time ratio `tau = tt_micro_treat / tt_micro_base` produced by
     `eco_ead` (and `eco_3ch_protected`) relative to `no_eco` under `F`.
  2. Under full-city Dynamic Traffic Assignment (`R`: `--device.rerouting.probability 1.0`,
     60 s rerouting period, 10 s edge-weight adaptation), compare THREE paired runs on the
     IDENTICAL network & demand:
       (a) `no_eco` (uncontrolled DTA baseline),
       (b) `micro_R` (explicit 0.5-s microscopic eco-driving inside corridor edges),
       (c) `proxy_R` (pure Krauss `no_eco` everywhere; controlled corridor edge maxSpeed scaled
           to reproduce the exact `F`-state corridor mean speed `v_micro_treat`, mimicking the
           dimensionless macro impedance interface transmitted to MATSim without micro control).
  3. Measure paired interface error on:
       - corridor demand retention ratio `alpha = vkt_micro / vkt_micro_base` (rerouting `1 - alpha`)
       - corridor throughput ratio `left_micro / left_micro_base`
       - local 2-km catchment (excluding corridor) CO2 & VKT spillover (free of distant teleport noise!)
       - whole-city outside-corridor CO2 & VKT spillover (plus teleport counts disclosed transparently).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage7_controllers as s7


def _find_intas_files(repo: Path) -> tuple[Path, Path, Path]:
    cfg_hits = sorted((repo / "04_simulation_assets/sumo/intas").rglob("*.sumocfg"))
    if not cfg_hits:
        raise FileNotFoundError("No InTAS .sumocfg found")
    cfg = next((p for p in cfg_hits if p.name.lower() == "intas.sumocfg"), cfg_hits[0])
    net_cands = sorted((repo / "04_simulation_assets/sumo/intas").rglob("ingolstadt.net.xml"))
    net = net_cands[0]
    reg_cands = [
        repo / "05_experiment_runs/stage2_breakthrough_20261204/intas_corridor_registry.json",
        repo / "05_experiment_runs/stage7_ns_hardcore_20261208/intas_corridor_registry.json",
        repo / "04_simulation_assets/sumo/intas/intas_corridor_registry.json",
    ] + list(repo.rglob("intas_corridor_registry.json"))
    reg = next(p for p in reg_cands if p.exists())
    return cfg, net, reg


def _build_catchment_edges(net_path: Path, ctrl_edges: set[str], radius_m: float = 2000.0) -> set[str]:
    import sumolib
    net = sumolib.net.readNet(str(net_path), withInternal=False)
    pts = []
    for eid in ctrl_edges:
        try:
            e = net.getEdge(eid)
            for x, y in e.getShape():
                pts.append((x, y))
        except Exception:
            pass
    if not pts:
        return set()
    pa = np.array(pts)
    cx, cy = float(pa[:, 0].mean()), float(pa[:, 1].mean())
    r2 = radius_m * radius_m
    catch = set()
    for e in net.getEdges():
        eid = e.getID()
        if eid in ctrl_edges:
            continue
        sh = e.getShape()
        mx, my = sh[len(sh) // 2]
        if (mx - cx) ** 2 + (my - cy) ** 2 <= r2:
            catch.add(eid)
    return catch


def _parse_extended_partition(ed_em: Path, ed_tr: Path, ctrl: set[str], catch: set[str]) -> dict[str, float]:
    co2_m = co2_c = co2_o = co2_w = 0.0
    for _, el in ET.iterparse(str(ed_em), events=("end",)):
        if el.tag == "edge":
            eid = el.attrib["id"]
            c = float(el.attrib.get("CO2_abs", 0.0)) / 1e6
            co2_w += c
            if eid in ctrl:
                co2_m += c
            else:
                co2_o += c
                if eid in catch:
                    co2_c += c
            el.clear()

    vkt_m = vkt_c = vkt_o = vkt_w = 0.0
    ss_m = tl_m = left_m = 0.0
    for _, el in ET.iterparse(str(ed_tr), events=("end",)):
        if el.tag == "edge":
            eid = el.attrib["id"]
            ss = float(el.attrib.get("sampledSeconds", 0.0))
            sp = max(0.0, float(el.attrib.get("speed", 0.0)))
            vkt = ss * sp / 1000.0
            vkt_w += vkt
            if eid in ctrl:
                vkt_m += vkt
                ss_m += ss
                tl_m += float(el.attrib.get("timeLoss", 0.0))
                left_m += float(el.attrib.get("left", 0.0))
            else:
                vkt_o += vkt
                if eid in catch:
                    vkt_c += vkt
            el.clear()
    v_mean_m = (vkt_m * 1000.0 / ss_m) if ss_m > 0 else 0.0
    return {
        "co2_micro_kg": round(co2_m, 4),
        "co2_catch2km_kg": round(co2_c, 4),
        "co2_outside_kg": round(co2_o, 4),
        "co2_whole_kg": round(co2_w, 4),
        "vkt_micro_km": round(vkt_m, 4),
        "vkt_catch2km_km": round(vkt_c, 4),
        "vkt_outside_km": round(vkt_o, 4),
        "vkt_whole_km": round(vkt_w, 4),
        "v_mean_micro_mps": round(v_mean_m, 4),
        "timeloss_micro_veh_s": round(tl_m, 2),
        "left_micro_veh": round(left_m, 1),
    }


def run_one_case(job: dict[str, Any]) -> dict[str, Any]:
    import traci

    out_dir = Path(job["output_dir"]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    sp = out_dir / "d6_summary.json"
    if sp.exists() and not job.get("force", False):
        return json.loads(sp.read_text(encoding="utf-8"))

    repo = Path(job["repo_root"]).resolve()
    s12 = s7.load_frozen_stage1_2(repo)
    cfg_path = Path(job["sumocfg"]).resolve()
    ctrl_edges = set(job["controlled_edges"])
    catch_edges = set(job["catchment_edges"])
    mode = str(job["mode"])  # "no_eco", "micro", "proxy"
    strategy = str(job["strategy"])
    behavior = str(job["behavior"])
    seed = int(job["seed"])
    proxy_speed_factor = float(job.get("proxy_speed_factor", 1.0))
    proxy_edge_speed_mps = job.get("proxy_edge_speed_mps")  # optional dict eid -> mps

    ed_em = out_dir / "ed_em.xml"
    ed_tr = out_dir / "ed_tr.xml"
    ed_add = out_dir / "ed.add.xml"
    stat_xml = out_dir / "stats.xml"
    ed_add.write_text(
        "<additional>\n"
        f'  <edgeData id="ed_em" type="emissions" file="{ed_em}" begin="25200" end="28800" excludeEmpty="true"/>\n'
        f'  <edgeData id="ed_tr" file="{ed_tr}" begin="25200" end="28800" excludeEmpty="true"/>\n'
        "</additional>\n",
        encoding="utf-8",
    )
    add_files = []
    rt = ET.parse(cfg_path).getroot()
    af = rt.find(".//additional-files")
    if af is not None and af.attrib.get("value"):
        for it in af.attrib["value"].split(","):
            it = it.strip()
            if it:
                pp = Path(it)
                add_files.append(str(pp if pp.is_absolute() else (cfg_path.parent / pp).resolve()))
    add_files.append(str(ed_add))

    cmd = [
        str(job["sumo_bin"]), "-c", str(cfg_path),
        "--begin", "23400", "--end", "28800", "--step-length", "0.5", "--seed", str(seed),
        "--additional-files", ",".join(add_files), "--device.emissions.probability", "1.0",
        "--statistic-output", str(stat_xml), "--no-step-log", "true", "--no-warnings", "true",
    ]
    if behavior == "F":
        cmd.extend(["--device.rerouting.probability", "0.0"])
    else:
        cmd.extend([
            "--device.rerouting.probability", "1.0",
            "--device.rerouting.period", "60",
            "--device.rerouting.pre-period", "60",
            "--device.rerouting.adaptation-interval", "10",
        ])

    t0 = time.monotonic()
    label = f"d6_{os.getpid()}_{int(t0*1000)%1000000}"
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
    if mode == "micro":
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
        cp = int(conn.trafficlight.getPhase(tid))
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

    # Save original free-flow speeds on controlled edges for proxy activation
    proxy_applied = False
    vcls_cache, commanded = {}, set()
    try:
        while conn.simulation.getMinExpectedNumber() > 0:
            now = float(conn.simulation.getTime())
            if now >= 28800.0:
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

            if mode == "proxy" and not proxy_applied and now >= 23400.0:
                for eid in ctrl_edges:
                    if proxy_edge_speed_mps and eid in proxy_edge_speed_mps:
                        conn.edge.setMaxSpeed(eid, max(1.5, float(proxy_edge_speed_mps[eid])))
                    else:
                        # Scale every lane max speed on eid by proxy_speed_factor
                        n_ln = conn.edge.getLaneNumber(eid)
                        for li in range(n_ln):
                            lid = f"{eid}_{li}"
                            v0 = conn.lane.getMaxSpeed(lid)
                            conn.lane.setMaxSpeed(lid, max(1.5, v0 * proxy_speed_factor))
                proxy_applied = True

            if mode == "micro":
                curr_in = set()
                for eid in ctrl_edges:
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
                    upc = conn.vehicle.getNextTLS(vid)
                    sig, rem_s, next_red = None, 0.0, 30.0
                    if upc:
                        cand = [x for x in upc if 0.0 <= x[2] <= 240.0]
                        if cand:
                            sig = min(cand, key=lambda x: x[2])
                            rem_s, next_red = est_timing(sig[0], sig[1], sig[3], now)
                    v_now = conn.vehicle.getSpeed(vid)
                    v_max = conn.vehicle.getAllowedSpeed(vid)
                    ldr = conn.vehicle.getLeader(vid, 120.0)
                    lg = float(ldr[1]) if (ldr and ldr[0]) else None
                    ls = float(conn.vehicle.getSpeed(ldr[0])) if (ldr and ldr[0]) else None
                    v_cmd, _ = s7.compute_eco_speed_stage7(s12, strategy, v_now, v_max, 0.5, sig, rem_s, next_red, lg, ls)
                    if v_cmd is not None:
                        conn.vehicle.setSpeed(vid, v_cmd)
                        commanded.add(vid)
                    elif vid in commanded:
                        conn.vehicle.setSpeed(vid, -1)
                        commanded.discard(vid)
            conn.simulationStep()
    finally:
        try:
            conn.close()
        except Exception:
            pass

    stats = {}
    if stat_xml.exists():
        st_rt = ET.parse(stat_xml).getroot()
        stats = {t: dict(st_rt.find(t).attrib) for t in ("vehicles", "teleports", "safety") if st_rt.find(t) is not None}
    part = _parse_extended_partition(ed_em, ed_tr, ctrl_edges, catch_edges)
    out = {
        "corridor_id": job["corridor_id"],
        "behavior": behavior,
        "mode": mode,
        "strategy": strategy,
        "seed": seed,
        "proxy_speed_factor": proxy_speed_factor,
        "wall_s": round(time.monotonic() - t0, 1),
        "teleports": int(stats.get("teleports", {}).get("total", -1)),
        "collisions": int(stats.get("safety", {}).get("collisions", -1)),
        "partition": part,
    }
    tmp = sp.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(out, indent=2), encoding="utf-8")
    os.replace(tmp, sp)
    for xp in (ed_em, ed_tr, ed_add, stat_xml):
        xp.unlink(missing_ok=True)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--sumo-bin", required=True)
    ap.add_argument("--corridors", default="intas_c01,intas_c04,intas_c08,intas_c12")
    ap.add_argument("--strategies", default="eco_ead,eco_3ch_protected")
    ap.add_argument("--seeds", default="1001,1002,1003")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--output-dir", default="05_experiment_runs/stage7_ns_hardcore_20261208/w4_4_intas_interface_unbiasedness")
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    cfg, net, reg_p = _find_intas_files(repo)
    raw = json.loads(reg_p.read_text(encoding="utf-8"))
    corr_map = {c["corridor_id"]: c for c in (raw.get("corridors", raw) if isinstance(raw, dict) else raw)}
    want_cids = [x.strip() for x in args.corridors.split(",") if x.strip()]
    strats = [x.strip() for x in args.strategies.split(",") if x.strip()]
    seeds = [int(x.strip()) for x in args.seeds.split(",") if x.strip()]
    out_root = (repo / args.output_dir).resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    def _cedges(c: dict) -> list[str]:
        return list(c.get("controlled_edges", c.get("edges", [])))

    catch_map = {cid: sorted(_build_catchment_edges(net, set(_cedges(corr_map[cid])), 2000.0)) for cid in want_cids}

    # Step 1: Run F calibration (no_eco + micro) to extract exact F-state f_v = v_treat / v_base
    f_jobs = []
    for cid in want_cids:
        for sd in seeds:
            f_jobs.append({
                "repo_root": str(repo), "sumo_bin": args.sumo_bin, "sumocfg": str(cfg),
                "corridor_id": cid, "controlled_edges": _cedges(corr_map[cid]),
                "catchment_edges": catch_map[cid], "behavior": "F", "mode": "no_eco",
                "strategy": "no_eco", "seed": sd,
                "output_dir": str(out_root / cid / "F" / "no_eco" / f"s{sd}"),
            })
            for st in strats:
                f_jobs.append({
                    "repo_root": str(repo), "sumo_bin": args.sumo_bin, "sumocfg": str(cfg),
                    "corridor_id": cid, "controlled_edges": _cedges(corr_map[cid]),
                    "catchment_edges": catch_map[cid], "behavior": "F", "mode": "micro",
                    "strategy": st, "seed": sd,
                    "output_dir": str(out_root / cid / "F" / f"micro_{st}" / f"s{sd}"),
                })
    print(f"[D6] Step 1: Calibrating F-state dimensionless f_v ({len(f_jobs)} runs)...", flush=True)
    f_res = {}
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(run_one_case, j): j for j in f_jobs}
        for fut in as_completed(futs):
            r = fut.result()
            f_res[(r["corridor_id"], r["strategy"], r["seed"])] = r

    fv_map = {}
    for cid in want_cids:
        for st in strats:
            ratios = []
            for sd in seeds:
                vb = f_res[(cid, "no_eco", sd)]["partition"]["v_mean_micro_mps"]
                vt = f_res[(cid, st, sd)]["partition"]["v_mean_micro_mps"]
                if vb > 0:
                    ratios.append(vt / vb)
            fv = float(np.median(ratios)) if ratios else 1.0
            fv_map[(cid, st)] = round(float(np.clip(fv, 0.25, 1.05)), 4)
            print(f"  [F-calib] {cid} {st:18s}: median f_v = {fv_map[(cid, st)]:.4f} (per-seed={[round(x,4) for x in ratios]})", flush=True)

    # Step 2: Run paired R (no_eco, micro_R, proxy_R)
    r_jobs = []
    for cid in want_cids:
        for sd in seeds:
            r_jobs.append({
                "repo_root": str(repo), "sumo_bin": args.sumo_bin, "sumocfg": str(cfg),
                "corridor_id": cid, "controlled_edges": _cedges(corr_map[cid]),
                "catchment_edges": catch_map[cid], "behavior": "R", "mode": "no_eco",
                "strategy": "no_eco", "seed": sd,
                "output_dir": str(out_root / cid / "R" / "no_eco" / f"s{sd}"),
            })
            for st in strats:
                r_jobs.append({
                    "repo_root": str(repo), "sumo_bin": args.sumo_bin, "sumocfg": str(cfg),
                    "corridor_id": cid, "controlled_edges": _cedges(corr_map[cid]),
                    "catchment_edges": catch_map[cid], "behavior": "R", "mode": "micro",
                    "strategy": st, "seed": sd,
                    "output_dir": str(out_root / cid / "R" / f"micro_{st}" / f"s{sd}"),
                })
                r_jobs.append({
                    "repo_root": str(repo), "sumo_bin": args.sumo_bin, "sumocfg": str(cfg),
                    "corridor_id": cid, "controlled_edges": _cedges(corr_map[cid]),
                    "catchment_edges": catch_map[cid], "behavior": "R", "mode": "proxy",
                    "strategy": st, "seed": sd, "proxy_speed_factor": fv_map[(cid, st)],
                    "output_dir": str(out_root / cid / "R" / f"proxy_{st}" / f"s{sd}"),
                })
    print(f"[D6] Step 2: Paired DTA R micro vs dimensionless f_v proxy ({len(r_jobs)} runs)...", flush=True)
    r_res = {}
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(run_one_case, j): j for j in r_jobs}
        done = 0
        for fut in as_completed(futs):
            r = fut.result()
            r_res[(r["corridor_id"], r["mode"], r["strategy"], r["seed"])] = r
            done += 1
            print(f"  [R {done:02d}/{len(r_jobs)}] {r['corridor_id']} {r['mode']:6s} {r['strategy']:18s} s={r['seed']} | vkt_m={r['partition']['vkt_micro_km']:.1f} co2_c2={r['partition']['co2_catch2km_kg']:.1f} tp={r['teleports']}", flush=True)

    # Compute exact paired interface errors
    pairs = []
    for cid in want_cids:
        for st in strats:
            for sd in seeds:
                rb = r_res[(cid, "no_eco", "no_eco", sd)]["partition"]
                rm = r_res[(cid, "micro", st, sd)]["partition"]
                rp = r_res[(cid, "proxy", st, sd)]["partition"]
                vb_k = max(rb["vkt_micro_km"], 1e-6)
                a_mic = rm["vkt_micro_km"] / vb_k
                a_prx = rp["vkt_micro_km"] / vb_k
                pairs.append({
                    "corridor_id": cid, "strategy": st, "seed": sd, "f_v_F": fv_map[(cid, st)],
                    "alpha_micro": round(a_mic, 5), "alpha_proxy": round(a_prx, 5),
                    "alpha_err_proxy_minus_micro": round(a_prx - a_mic, 5),
                    "d_catch2km_co2_micro_kg": round(rm["co2_catch2km_kg"] - rb["co2_catch2km_kg"], 2),
                    "d_catch2km_co2_proxy_kg": round(rp["co2_catch2km_kg"] - rb["co2_catch2km_kg"], 2),
                    "d_catch2km_vkt_micro_km": round(rm["vkt_catch2km_km"] - rb["vkt_catch2km_km"], 2),
                    "d_catch2km_vkt_proxy_km": round(rp["vkt_catch2km_km"] - rb["vkt_catch2km_km"], 2),
                    "d_out_co2_micro_kg": round(rm["co2_outside_kg"] - rb["co2_outside_kg"], 2),
                    "d_out_co2_proxy_kg": round(rp["co2_outside_kg"] - rb["co2_outside_kg"], 2),
                })

    a_err = np.array([p["alpha_err_proxy_minus_micro"] for p in pairs])
    c_err = np.array([p["d_catch2km_co2_proxy_kg"] - p["d_catch2km_co2_micro_kg"] for p in pairs])
    summary = {
        "stage": "stage7_w4_4_intas_interface_unbiasedness",
        "n_pairs": len(pairs),
        "alpha_bias_mean": round(float(np.mean(a_err)), 5),
        "alpha_bias_med": round(float(np.median(a_err)), 5),
        "alpha_mae": round(float(np.mean(np.abs(a_err))), 5),
        "alpha_rmse": round(float(np.sqrt(np.mean(a_err**2))), 5),
        "catch2km_co2_err_mean_kg": round(float(np.mean(c_err)), 2),
        "catch2km_co2_err_med_kg": round(float(np.median(c_err)), 2),
        "catch2km_co2_mae_kg": round(float(np.mean(np.abs(c_err))), 2),
        "fv_calibration": {f"{k[0]}|{k[1]}": v for k, v in fv_map.items()},
        "pairs": pairs,
    }
    sp = out_root / "D6_INTERFACE_UNBIASEDNESS_SUMMARY.json"
    sp.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n[D6] DONE -> {sp}")
    print(f"  alpha bias={summary['alpha_bias_mean']:+.4f} (med {summary['alpha_bias_med']:+.4f}), MAE={summary['alpha_mae']:.4f}, RMSE={summary['alpha_rmse']:.4f}")
    print(f"  catch2km dCO2 err={summary['catch2km_co2_err_mean_kg']:+.2f}kg (med {summary['catch2km_co2_err_med_kg']:+.2f}kg), MAE={summary['catch2km_co2_mae_kg']:.2f}kg")


if __name__ == "__main__":
    main()
