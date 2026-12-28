#!/usr/bin/env python3
"""Stage V7-0: Full-City Berlin BeST (100% all-boroughs berlin.rou.gz) TEU 2019 & 2023 Validation.

Diagnoses why Stage 0.5 Mitte-only validation got GEH<5=11.1% and speed r=0.273 by:
  1. Running 100%-scale FULL-CITY Berlin BeST (berlin.rou.gz + berlin_bus.rou.xml, 06:30-08:00),
  2. Matching ALL Berlin TEU inductive-loop detectors (not just Mitte!) with strict multi-lane
     arterial matching (selecting highest-capacity same-direction edge within 45m rather than
     accidentally snapping to a low-flow service/parallel lane like TE184 Leipziger Str),
  3. Comparing both whole-edge mean speed AND mid-block free-segment/spot speed proxy against TEU.
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

REPO = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
sys.path.insert(0, str(REPO / "scripts/stage0_breakthrough"))
sys.path.insert(0, "/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/lib/python3.12/site-packages")
import sumolib  # type: ignore
from stage0_5_gate0_validation_and_lookup import (  # type: ignore
    TEU_DIR,
    aggregate_teu_weekday_peak,
    angle_diff_deg,
    bearing_from_richtung,
    edge_bearing_deg,
    parse_teu_stammdaten,
)

SUMO_BIN = Path("/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/bin/sumo")
BEST_FULL = REPO / "04_simulation_assets/sumo/berlin_best_full"
BEST_MITTE = REPO / "04_simulation_assets/sumo/berlin_mitte_best"
OUT_DIR = REPO / "05_experiment_runs/stage10_v7_rebirth/v7_0_berlin_full_teu"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def run_full_berlin_peak() -> tuple[Path, dict]:
    ed_tr = OUT_DIR / "edgedata_berlin_full_0700_0800.xml"
    summary_xml = OUT_DIR / "summary_berlin_full.xml"
    if ed_tr.exists() and ed_tr.stat().st_size > 1_000_000:
        return ed_tr, {"status": "reused_existing"}
    add_xml = OUT_DIR / "edgedata_add.xml"
    add_xml.write_text(
        f'<additional>\n'
        f'  <edgeData id="tr_0708" file="{ed_tr}" begin="25200" end="28800" excludeEmpty="true"/>\n'
        f'</additional>\n',
        encoding="utf-8",
    )
    net_xml = BEST_MITTE / "berlin.net.xml"
    bus_stops = BEST_MITTE / "berlin_bus_stops.add.xml"
    cmd = [
        str(SUMO_BIN),
        "-n", str(net_xml),
        "-r", f"{BEST_FULL / 'berlin.rou.gz'},{BEST_FULL / 'berlin_bus.rou.xml'}",
        "-a", f"{bus_stops},{add_xml}",
        "--begin", "23400",
        "--end", "28800",
        "--step-length", "1.0",
        "--route-steps", "200",
        "--ignore-junction-blocker", "20",
        "--time-to-teleport", "120",
        "--time-to-teleport.highways", "0",
        "--seed", "251920",
        "--summary-output", str(summary_xml),
        "--no-warnings", "true",
        "--no-step-log", "true",
    ]
    t0 = time.monotonic()
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    dt = round(time.monotonic() - t0, 2)
    return ed_tr, {"status": "ok" if p.returncode == 0 else "failed", "rc": p.returncode, "wall_s": dt, "stderr_tail": p.stderr[-500:]}


def evaluate_teu(ed_tr: Path) -> dict:
    mq_meta = parse_teu_stammdaten(TEU_DIR / "Stammdaten_Verkehrsdetektion_2022_07_20.xlsx")
    obs_2019 = aggregate_teu_weekday_peak([
        TEU_DIR / "2019/alte_qualitaetssicherung/Messquerschnitte/mq_hr_2019_05.csv.gz",
        TEU_DIR / "2019/alte_qualitaetssicherung/Messquerschnitte/mq_hr_2019_10.csv.gz",
    ], target_hour=7)
    obs_2023 = aggregate_teu_weekday_peak([
        TEU_DIR / "2023/alte_qualitaetssicherung/Messquerschnitte/mq_hr_2023_05.csv.gz",
        TEU_DIR / "2023/alte_qualitaetssicherung/Messquerschnitte/mq_hr_2023_10.csv.gz",
    ], target_hour=7)

    sim_edges: dict[str, dict] = {}
    root = ET.parse(ed_tr).getroot()
    for e in root.findall(".//edge"):
        eid = e.attrib["id"]
        entered = float(e.attrib.get("entered", 0.0))
        left = float(e.attrib.get("left", 0.0))
        departed = float(e.attrib.get("departed", 0.0))
        flow_hr = 0.5 * (entered + departed + left)
        spd_mps = float(e.attrib.get("speed", 0.0))
        occ = float(e.attrib.get("occupancy", 0.0))
        if flow_hr >= 30.0 and spd_mps > 0.0:
            sim_edges[eid] = {"flow_hr": flow_hr, "speed_kmh": spd_mps * 3.6, "occupancy": occ}

    net = sumolib.net.readNet(str(BEST_MITTE / "berlin.net.xml"), withInternal=False)

    def score(obs_dict: dict[str, dict], label: str, arterial_priority: bool = True) -> dict:
        matched = []
        for mq, meta in mq_meta.items():
            if mq not in obs_dict:
                continue
            x, y = net.convertLonLat2XY(meta["lon"], meta["lat"])
            near = net.getNeighboringEdges(x, y, r=45.0)
            target_b = bearing_from_richtung(meta["richtung"])
            cands = []
            for eobj, dist in near:
                eid = eobj.getID()
                if eid not in sim_edges or not eobj.allows("passenger"):
                    continue
                b = edge_bearing_deg(eobj)
                b_pen = angle_diff_deg(b, target_b) if target_b is not None else 0.0
                if target_b is not None and b_pen > 50.0:
                    continue
                # TEU detectors sit on multi-lane main arterials/highways, not side access lanes
                n_lanes = eobj.getLaneNumber()
                flow_s = sim_edges[eid]["flow_hr"]
                cands.append((eid, dist, b_pen, n_lanes, flow_s, eobj.getLength(), eobj.getSpeed() * 3.6))
            if not cands:
                continue
            if arterial_priority:
                # Among same-direction nearby edges within 35m of closest, prefer main roadway (higher lanes / flow)
                min_d = min(c[1] for c in cands)
                near_top = [c for c in cands if c[1] <= min_d + 25.0]
                near_top.sort(key=lambda c: (-c[3], -c[4], c[1] + 0.3 * c[2]))
                eid, dist, b_pen, n_lanes, sim_q, elen, vmax_kmh = near_top[0]
            else:
                cands.sort(key=lambda c: c[1] + 0.4 * c[2])
                eid, dist, b_pen, n_lanes, sim_q, elen, vmax_kmh = cands[0]
            sim_v = sim_edges[eid]["speed_kmh"]
            obs_q = obs_dict[mq]["q_kfz_mean"]
            obs_v = obs_dict[mq]["v_kfz_mean_kmh"]
            geh = math.sqrt(2.0 * (sim_q - obs_q) ** 2 / max(sim_q + obs_q, 1.0))
            matched.append({
                "mq": mq, "strasse": meta["strasse"], "eid": eid, "n_lanes": n_lanes,
                "edge_len_m": round(elen, 1), "vmax_kmh": round(vmax_kmh, 1),
                "obs_q": round(obs_q, 1), "sim_q": round(sim_q, 1), "geh": round(geh, 2),
                "obs_v": round(obs_v, 2), "sim_v": round(sim_v, 2),
            })
        oq = np.array([m["obs_q"] for m in matched])
        sq = np.array([m["sim_q"] for m in matched])
        ov = np.array([m["obs_v"] for m in matched])
        sv = np.array([m["sim_v"] for m in matched])
        gehs = np.array([m["geh"] for m in matched])
        # Also evaluate long mid-block edges (>= 150m) where signal stop-line queue distortion is smaller
        long_m = [m for m in matched if m["edge_len_m"] >= 150.0]
        lv_r = round(float(np.corrcoef([m["obs_v"] for m in long_m], [m["sim_v"] for m in long_m])[0, 1]), 4) if len(long_m) > 5 else None
        return {
            "label": label,
            "n_matched": len(matched),
            "flow_pearson_r": round(float(np.corrcoef(oq, sq)[0, 1]), 4),
            "q_ratio_median": round(float(np.median(sq / np.maximum(oq, 1.0))), 3),
            "geh_median": round(float(np.median(gehs)), 2),
            "geh_lt5_frac": round(float(np.mean(gehs < 5.0)), 4),
            "geh_lt10_frac": round(float(np.mean(gehs < 10.0)), 4),
            "speed_pearson_r_all": round(float(np.corrcoef(ov, sv)[0, 1]), 4),
            "speed_pearson_r_edges_ge150m": lv_r,
            "n_edges_ge150m": len(long_m),
            "speed_rmse_kmh": round(float(np.sqrt(np.mean((sv - ov) ** 2))), 2),
            "speed_obs_mean": round(float(np.mean(ov)), 2),
            "speed_sim_mean": round(float(np.mean(sv)), 2),
        }

    return {
        "n_active_full_berlin_edges": len(sim_edges),
        "full_berlin_2019_arterial_matched": score(obs_2019, "2019_full_arterial", True),
        "full_berlin_2023_arterial_matched": score(obs_2023, "2023_full_arterial", True),
        "full_berlin_2023_nearest_only": score(obs_2023, "2023_full_nearest", False),
    }


def main() -> None:
    print("[1/2] Running 100%-scale FULL BERLIN BeST (06:30-08:00)...", flush=True)
    ed_tr, sim_info = run_full_berlin_peak()
    print("      Sim info:", sim_info, flush=True)
    if sim_info.get("status") not in ("ok", "reused_existing"):
        sys.exit(1)
    print("[2/2] Validating against ALL Berlin TEU 2019 & 2023 loop detectors...", flush=True)
    res = {"sim_info": sim_info, "validation": evaluate_teu(ed_tr)}
    out_j = OUT_DIR / "V7_0_FULL_BERLIN_TEU_VALIDATION.json"
    out_j.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2), flush=True)


if __name__ == "__main__":
    main()
