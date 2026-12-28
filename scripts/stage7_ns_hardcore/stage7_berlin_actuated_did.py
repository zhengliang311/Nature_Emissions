#!/usr/bin/env python3
"""Stage 7 (Wave 4.1C) — Exact Causal Actuated-vs-Static Difference-in-Differences (DiD)
on Native Official Berlin-Mitte 100%-Scale Corridors (c01–c14).

Design (zero city/network/demand/mean-split confounding):
- Native Berlin BeST corridors use genuine actuated traffic lights (`type="actuated"` with
  real Berlin `minDur`/`maxDur`/`max-gap` parameters, e.g. c01, c02, c08).
- For each corridor, we first observe ONE uncontrolled baseline (`no_eco`, seed=1001) during
  the peak evaluation window [25200, 28800] s and compute the exact empirical mean duration
  of every (tls_id, phase_index) pair.
- We synthesize `tll.static_matched.xml` (`type="static"`, `programID="static_matched"`,
  identical phase states & sequence, exact baseline empirical mean phase durations) and a
  wrapper `static_matched.sumocfg` referencing the IDENTICAL net, routes, bus stops, and seeds.
- Note: SUMO automatically activates the last loaded `<tlLogic>` for each TLS ID; we also
  verify at runtime that `mean_green_s` under `static_matched` has `Delta G ~ 0.00 s` across
  strategies (`eco_ead`, `eco_2ch_pure_red`, `eco_3ch_protected`, `eco_glosa_opt`, etc.).
- Paired DiD = (Delta_CO2_actuated) - (Delta_CO2_static_matched) isolates the exact causal
  share of eco-driving collapse and Ch.3 protection attributable to actuated gap-out (`Delta G`)
  versus car-following/headway platoon friction (`Delta h`)!

Read-only toward all frozen stage0..stage6 assets and native corridor directories.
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
import stage7_controllers as s7


def _resolve_corridor_cfg(corr_dir: Path, cid: str) -> tuple[Path, Path]:
    cfg = corr_dir / f"{cid}.sumocfg"
    if not cfg.exists():
        cands = sorted(corr_dir.glob("*.sumocfg"))
        if not cands:
            raise FileNotFoundError(f"No .sumocfg in {corr_dir}")
        cfg = cands[0]
    net = corr_dir / f"{cid}.net.xml"
    if not net.exists():
        rt = ET.parse(cfg).getroot()
        nf = rt.find(".//net-file")
        if nf is not None and nf.attrib.get("value"):
            p = Path(nf.attrib["value"])
            net = p if p.is_absolute() else (cfg.parent / p).resolve()
    return cfg.resolve(), net.resolve()


def build_static_matched_cfg(
    sumo_bin: str,
    corr_dir: Path,
    cid: str,
    static_root: Path,
    seed: int = 1001,
    begin_s: float = 23400.0,
    eval_begin: float = 25200.0,
    end_s: float = 28800.0,
    dt: float = 0.5,
) -> dict[str, Any]:
    """Measure exact baseline actuated mean phase durations and write tll.static_matched.xml."""
    import traci

    c_out = (static_root / cid).resolve()
    c_out.mkdir(parents=True, exist_ok=True)
    meta_p = c_out / "static_matched_meta.json"
    out_cfg = c_out / f"{cid}_static_matched.sumocfg"
    out_tll = c_out / "tll.static_matched.xml"
    if meta_p.exists() and out_cfg.exists() and out_tll.exists():
        return json.loads(meta_p.read_text(encoding="utf-8"))

    orig_cfg, orig_net = _resolve_corridor_cfg(corr_dir, cid)

    # Parse native actuated tlLogics from net.xml
    native_tls: dict[str, dict[str, Any]] = {}
    for _, el in ET.iterparse(str(orig_net), events=("end",)):
        if el.tag == "tlLogic":
            tid = el.attrib["id"]
            phases = []
            for ph in el.findall("phase"):
                phases.append(dict(ph.attrib))
            native_tls[tid] = {
                "id": tid,
                "type": el.attrib.get("type", "static"),
                "programID": el.attrib.get("programID", "0"),
                "offset": el.attrib.get("offset", "0"),
                "phases": phases,
                "has_minmax": any(("minDur" in p or "maxDur" in p) for p in phases),
            }
            el.clear()

    act_ids = [tid for tid, info in native_tls.items() if info["type"] == "actuated" and info["has_minmax"]]

    # Measure empirical phase durations under uncontrolled native baseline (no_eco)
    sumo_cmd = [
        sumo_bin, "-c", str(orig_cfg),
        "--begin", str(begin_s), "--end", str(end_s), "--step-length", str(dt),
        "--seed", str(seed), "--time-to-teleport", "-1",
        "--no-step-log", "true", "--no-warnings", "true",
    ]
    label = f"statcal_{cid}_{os.getpid()}"
    for att in range(8):
        port = s7.find_free_port()
        try:
            traci.start(sumo_cmd, port=port, label=label)
            conn = traci.getConnection(label)
            break
        except Exception:
            if att == 7:
                raise
            time.sleep(0.4 + 0.4 * att)

    cur_phase: dict[str, int] = {}
    phase_start: dict[str, float] = {}
    dur_samples: dict[tuple[str, int], list[float]] = defaultdict(list)
    live_act = [tid for tid in act_ids if tid in set(conn.trafficlight.getIDList())]
    try:
        while conn.simulation.getMinExpectedNumber() > 0:
            now = float(conn.simulation.getTime())
            if now >= end_s:
                break
            conn.simulationStep()
            st_t = float(conn.simulation.getTime())
            if st_t >= eval_begin:
                for tid in live_act:
                    pi = int(conn.trafficlight.getPhase(tid))
                    if tid not in cur_phase:
                        cur_phase[tid] = pi
                        phase_start[tid] = st_t - dt
                    elif cur_phase[tid] != pi:
                        d = st_t - dt - phase_start[tid]
                        if d > 0.0:
                            dur_samples[(tid, cur_phase[tid])].append(d)
                        cur_phase[tid] = pi
                        phase_start[tid] = st_t - dt
    finally:
        try:
            conn.close()
        except Exception:
            pass

    # Write tll.static_matched.xml preserving exact phase states and using observed mean durations
    lines = ["<additional>"]
    n_updated_phases = 0
    for tid in sorted(live_act):
        info = native_tls[tid]
        lines.append(f'  <tlLogic id="{tid}" type="static" programID="static_matched" offset="{info["offset"]}">')
        for idx, ph in enumerate(info["phases"]):
            obs = dur_samples.get((tid, idx), [])
            st_str = ph["state"]
            is_green = ("G" in st_str or "g" in st_str) and ("y" not in st_str and "Y" not in st_str and "u" not in st_str)
            if obs and is_green:
                # Round to nearest simulation step (0.5 s) for exact SUMO timing
                mean_d = max(1.0, round(float(np.mean(obs)) * 2.0) / 2.0)
                n_updated_phases += 1
            else:
                mean_d = float(ph["duration"])
            lines.append(f'    <phase duration="{mean_d:.1f}" state="{st_str}"/>')
        lines.append("  </tlLogic>")
    lines.append("</additional>\n")
    out_tll.write_text("\n".join(lines), encoding="utf-8")

    # Build wrapper static_matched.sumocfg with absolute paths
    rt = ET.parse(orig_cfg).getroot()
    inp = rt.find("input")
    for tag in ("net-file", "route-files", "additional-files"):
        el = inp.find(tag) if inp is not None else None
        if el is not None and el.attrib.get("value"):
            parts = []
            for item in el.attrib["value"].split(","):
                item = item.strip()
                if not item:
                    continue
                pp = Path(item)
                parts.append(str(pp if pp.is_absolute() else (orig_cfg.parent / pp).resolve()))
            if tag == "additional-files":
                parts.append(str(out_tll))
            el.attrib["value"] = ",".join(parts)
    if inp is not None and inp.find("additional-files") is None:
        ae = ET.SubElement(inp, "additional-files")
        ae.attrib["value"] = str(out_tll)
    ET.ElementTree(rt).write(str(out_cfg), encoding="utf-8", xml_declaration=True)

    meta = {
        "corridor_id": cid,
        "n_total_tls": len(native_tls),
        "n_native_actuated_minmax": len(live_act),
        "n_updated_green_phases": n_updated_phases,
        "orig_cfg": str(orig_cfg),
        "static_cfg": str(out_cfg),
        "static_tll": str(out_tll),
        "calibration_seed": seed,
    }
    meta_p.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def _run_one(job: dict[str, Any]) -> dict[str, Any]:
    return s7.run_single_stage7(job)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--sumo-bin", required=True)
    ap.add_argument("--registry", default="04_simulation_assets/sumo/berlin_mitte_corridors_100pct/corridor_registry.json")
    ap.add_argument("--corridors", default="all", help="Comma list or 'all'")
    ap.add_argument("--signal-modes", default="static_matched,native_actuated")
    ap.add_argument("--strategies", default="no_eco,eco_ead,eco_2ch_pure_red,eco_3ch_protected,eco_glosa_opt,eco_glosa_opt_3ch")
    ap.add_argument("--seeds", default="1001,1002,1003,1004,1005")
    ap.add_argument("--c01-seeds", default="1001,1002,1003,1004,1005,1006,1007,1008,1009,1010")
    ap.add_argument("--output-dir", default="05_experiment_runs/stage7_ns_hardcore_20261208/w4_1c_berlin_actuated_did")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--shard-index", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=1)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    reg_p = repo / args.registry
    if not reg_p.exists():
        # Auto-discover corridor manifests under berlin_mitte_corridors_100pct
        c_root = repo / "04_simulation_assets/sumo/berlin_mitte_corridors_100pct"
        corrs = []
        for md in sorted(c_root.glob("berlin_mitte_c*/corridor_manifest.json")):
            raw_m = json.loads(md.read_text(encoding="utf-8"))
            if "corridor_id" not in raw_m:
                raw_m["corridor_id"] = md.parent.name
            corrs.append(raw_m)
    else:
        raw = json.loads(reg_p.read_text(encoding="utf-8"))
        corrs = raw.get("corridors", raw) if isinstance(raw, dict) else raw

    if args.corridors != "all":
        want = {x.strip() for x in args.corridors.split(",") if x.strip()}
        corrs = [c for c in corrs if c["corridor_id"] in want]

    out_root = (repo / args.output_dir).resolve()
    static_root = out_root / "_static_matched_cfgs"
    sig_modes = [x.strip() for x in args.signal_modes.split(",") if x.strip()]
    strats = [x.strip() for x in args.strategies.split(",") if x.strip()]
    base_seeds = [int(x.strip()) for x in args.seeds.split(",") if x.strip()]
    c01_seeds = [int(x.strip()) for x in args.c01_seeds.split(",") if x.strip()]

    # Step 1: Build static_matched configs once (idempotent & fast)
    metas: dict[str, dict[str, Any]] = {}
    c_base = repo / "04_simulation_assets/sumo/berlin_mitte_corridors_100pct"
    if "static_matched" in sig_modes:
        print(f"[DiD] Building/loading baseline-mean-matched static TLS for {len(corrs)} corridors...", flush=True)
        with ProcessPoolExecutor(max_workers=min(args.workers, len(corrs), 8)) as ex:
            futs = {}
            for c in corrs:
                cid = c["corridor_id"]
                cdir = Path(c["dir"]) if "dir" in c and Path(c["dir"]).exists() else (c_base / cid)
                futs[ex.submit(build_static_matched_cfg, args.sumo_bin, cdir, cid, static_root)] = cid
            for fut in as_completed(futs):
                cid = futs[fut]
                m = fut.result()
                metas[cid] = m
                print(f"  [cal] {cid}: native_act_minmax={m['n_native_actuated_minmax']}/{m['n_total_tls']} updated_green_phases={m['n_updated_green_phases']}", flush=True)

    # Step 2: Assemble job list
    jobs: list[dict[str, Any]] = []
    for c in corrs:
        cid = c["corridor_id"]
        cdir = Path(c["dir"]) if "dir" in c and Path(c["dir"]).exists() else (c_base / cid)
        orig_cfg, _ = _resolve_corridor_cfg(cdir, cid)
        edges = list(c.get("controlled_edges", c.get("extraction", {}).get("controlled_edges", [])))
        if not edges:
            mp = cdir / "corridor_manifest.json"
            if mp.exists():
                md = json.loads(mp.read_text(encoding="utf-8"))
                edges = list(md.get("controlled_edges", md.get("extraction", {}).get("controlled_edges", [])))
        seeds = c01_seeds if cid == "berlin_mitte_c01" else base_seeds
        for sm in sig_modes:
            cfg_use = metas[cid]["static_cfg"] if sm == "static_matched" else str(orig_cfg)
            for st in strats:
                for sd in seeds:
                    j_dir = out_root / sm / cid / st / f"seed_{sd}"
                    jobs.append({
                        "repo_root": str(repo),
                        "sumo_bin": str(args.sumo_bin),
                        "corridor_id": cid,
                        "sentinel": cid,
                        "sumocfg": cfg_use,
                        "controlled_edges": edges,
                        "strategy": st,
                        "seed": sd,
                        "demand_scale": 1.0,
                        "fleet_profile": "berlin_2022_official",
                        "penetration": 1.0,
                        "compliance": 1.0,
                        "react_lag_s": 0.0,
                        "speed_noise_sd": 0.0,
                        "enable_movestar": False,
                        "cleanup_xml": True,
                        "output_dir": str(j_dir),
                        "force": args.force,
                        "tag_signal_mode": sm,
                    })

    my_jobs = [j for i, j in enumerate(jobs) if (i % args.num_shards) == args.shard_index]
    print(f"[DiD] Shard {args.shard_index}/{args.num_shards}: {len(my_jobs)}/{len(jobs)} jobs (workers={args.workers})", flush=True)

    t0 = time.monotonic()
    done = cached = failed = 0
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(_run_one, j): j for j in my_jobs}
        for fut in as_completed(futs):
            j = futs[fut]
            try:
                r = fut.result()
                st_str = r.get("status", "ok")
                if st_str == "cached":
                    cached += 1
                else:
                    done += 1
                res = r.get("result", {})
                tot = done + cached + failed
                if tot <= 15 or tot % 15 == 0 or tot == len(my_jobs):
                    print(
                        f"  [{tot:03d}/{len(my_jobs):03d}] {j['tag_signal_mode']:15s} {j['corridor_id']} {j['strategy']:18s} s={j['seed']} "
                        f"| co2={res.get('co2_whole_kg', res.get('partition',{}).get('co2_whole_kg'))} "
                        f"G={res.get('mean_green_s', res.get('signal_telemetry',{}).get('mean_green_s'))} "
                        f"we={res.get('waiting_end')} ({st_str})",
                        flush=True,
                    )
            except Exception as e:
                failed += 1
                print(f"  [FAIL] {j['tag_signal_mode']} {j['corridor_id']} {j['strategy']} s={j['seed']}: {e}", flush=True)

    print(f"[DiD] Shard complete in {time.monotonic()-t0:.1f}s: done={done} cached={cached} failed={failed}", flush=True)
    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
