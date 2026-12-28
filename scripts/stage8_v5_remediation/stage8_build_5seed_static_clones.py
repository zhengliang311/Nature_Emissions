#!/usr/bin/env python3
"""Stage 8 (R2.3) — 5-Seed Baseline-Mean-Matched Static Signal Clones for Berlin-Mitte (M-01..M-14).

Resolves independent review Section 07: replaces single-seed (1001) green-phase calibration with
5-seed (1001..1005) empirical mean phase durations across [25200, 28800] s, logging both mean and
across-cycle SD of every actuated green phase.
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

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage8_complete_micro_runner as s8


def _measure_one_seed(sumo_bin: str, orig_cfg: Path, act_ids: list[str], seed: int) -> dict[tuple[str, int], list[float]]:
    import traci
    cmd = [
        sumo_bin, "-c", str(orig_cfg),
        "--begin", "23400", "--end", "28800", "--step-length", "0.5",
        "--seed", str(seed), "--time-to-teleport", "-1",
        "--no-step-log", "true", "--no-warnings", "true",
    ]
    label = f"cal5_{orig_cfg.stem}_{seed}_{os.getpid()}"
    for att in range(8):
        port = s8.find_free_port()
        try:
            traci.start(cmd, port=port, label=label)
            conn = traci.getConnection(label)
            break
        except Exception:
            if att == 7:
                raise
            time.sleep(0.4 + 0.4 * att)

    cur_phase: dict[str, int] = {}
    phase_start: dict[str, float] = {}
    samples: dict[tuple[str, int], list[float]] = defaultdict(list)
    live_act = [tid for tid in act_ids if tid in set(conn.trafficlight.getIDList())]
    try:
        while conn.simulation.getMinExpectedNumber() > 0:
            now = float(conn.simulation.getTime())
            if now >= 28800.0:
                break
            conn.simulationStep()
            t_after = float(conn.simulation.getTime())
            if t_after >= 25200.0:
                for tid in live_act:
                    pi = int(conn.trafficlight.getPhase(tid))
                    if tid not in cur_phase:
                        cur_phase[tid] = pi
                        phase_start[tid] = t_after - 0.5
                    elif cur_phase[tid] != pi:
                        d = (t_after - 0.5) - phase_start[tid]
                        if d > 0.0:
                            samples[(tid, cur_phase[tid])].append(d)
                        cur_phase[tid] = pi
                        phase_start[tid] = t_after - 0.5
    finally:
        try:
            conn.close()
        except Exception:
            pass
    return dict(samples)


def build_5seed_static_clone(sumo_bin: str, corr_dir: Path, cid: str, out_root: Path, seeds: list[int]) -> dict[str, Any]:
    c_out = (out_root / cid).resolve()
    c_out.mkdir(parents=True, exist_ok=True)
    meta_p = c_out / "static_matched_5seed_meta.json"
    out_tll = c_out / "tll.static_matched_5seed.xml"
    if meta_p.exists() and out_tll.exists():
        return json.loads(meta_p.read_text(encoding="utf-8"))

    orig_cfg = corr_dir / f"{cid}.sumocfg"
    orig_net = corr_dir / f"{cid}.net.xml"
    native_tls: dict[str, dict[str, Any]] = {}
    for _, el in ET.iterparse(str(orig_net), events=("end",)):
        if el.tag == "tlLogic":
            tid = el.attrib["id"]
            phases = [dict(ph.attrib) for ph in el.findall("phase")]
            native_tls[tid] = {
                "id": tid,
                "type": el.attrib.get("type", "static"),
                "offset": el.attrib.get("offset", "0"),
                "phases": phases,
                "has_minmax": any(("minDur" in p or "maxDur" in p) for p in phases),
            }
            el.clear()
    act_ids = [tid for tid, info in native_tls.items() if info["type"] == "actuated" and info["has_minmax"]]

    merged: dict[tuple[str, int], list[float]] = defaultdict(list)
    for sd in seeds:
        s_map = _measure_one_seed(sumo_bin, orig_cfg, act_ids, sd)
        for k, vals in s_map.items():
            merged[k].extend(vals)

    lines = ["<additional>"]
    n_upd = 0
    phase_stats = []
    for tid in sorted(act_ids):
        info = native_tls[tid]
        lines.append(f'  <tlLogic id="{tid}" type="static" programID="static_matched_5seed" offset="{info["offset"]}">')
        for idx, ph in enumerate(info["phases"]):
            obs = merged.get((tid, idx), [])
            st_str = ph["state"]
            is_green = ("G" in st_str or "g" in st_str) and ("y" not in st_str and "Y" not in st_str and "u" not in st_str)
            if obs and is_green:
                raw_mean = float(np.mean(obs))
                raw_sd = float(np.std(obs, ddof=1)) if len(obs) > 1 else 0.0
                mean_d = max(1.0, round(raw_mean * 2.0) / 2.0)
                n_upd += 1
                phase_stats.append({
                    "tls_id": tid, "phase_idx": idx, "n_cycles": len(obs),
                    "obs_mean_s": round(raw_mean, 3), "obs_sd_s": round(raw_sd, 3),
                    "cloned_dur_s": mean_d,
                })
            else:
                mean_d = float(ph["duration"])
            lines.append(f'    <phase duration="{mean_d:.1f}" state="{st_str}"/>')
        lines.append("  </tlLogic>")
    lines.append("</additional>\n")
    out_tll.write_text("\n".join(lines), encoding="utf-8")

    meta = {
        "corridor_id": cid,
        "calibration_seeds": seeds,
        "n_total_tls": len(native_tls),
        "n_actuated_minmax": len(act_ids),
        "n_updated_green_phases": n_upd,
        "tll_xml_rel": f"04_simulation_assets/sumo/berlin_mitte_static_5seed_v5/{cid}/tll.static_matched_5seed.xml",
        "phase_stats": phase_stats,
    }
    meta_p.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--sumo-bin", required=True)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    c_base = repo / "04_simulation_assets/sumo/berlin_mitte_corridors_100pct"
    out_root = repo / "04_simulation_assets/sumo/berlin_mitte_static_5seed_v5"
    seeds = [1001, 1002, 1003, 1004, 1005]
    cids = [f"berlin_mitte_c{i:02d}" for i in range(1, 15)]
    print(f"[Cal5] Calibrating 5-seed baseline-mean-matched static TLS for {len(cids)} Berlin-Mitte corridors...", flush=True)
    t0 = time.monotonic()
    with ProcessPoolExecutor(max_workers=min(args.workers, len(cids))) as ex:
        futs = {ex.submit(build_5seed_static_clone, args.sumo_bin, c_base / cid, cid, out_root, seeds): cid for cid in cids}
        for fut in as_completed(futs):
            cid = futs[fut]
            m = fut.result()
            print(f"  [ok] {cid}: act_minmax={m['n_actuated_minmax']}/{m['n_total_tls']} updated_green={m['n_updated_green_phases']}", flush=True)
    print(f"[Cal5] Completed all 14 corridors in {time.monotonic()-t0:.1f}s -> {out_root}", flush=True)


if __name__ == "__main__":
    main()
