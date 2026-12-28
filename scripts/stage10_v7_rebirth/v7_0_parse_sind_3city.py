#!/usr/bin/env python3
"""Parse all downloaded real 10-Hz SinD signalized intersection vehicle trajectories
across 3 Chinese cities (Tianjin, Changchun, Chongqing) on 311linux and compute empirical
stop-vs-rolling VSP-CO2 penalty, acceleration profiles, and signal-approach stop share."""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

BASE = Path("/home/zhengliang/Nature_Emissions_Central/open_empirical_data/SinD_real")
OUT_JSON = Path("/home/zhengliang/Nature_Emissions_Central/open_empirical_data/V7_0_SIND_3CITY_EMPIRICAL_BENCHMARK.json")


def _vsp_co2_g_per_s(v_mps: float, a_mps2: float) -> float:
    """Standard light-duty passenger car VSP (Jimenez-Palacios 1999) mapped to HBEFA/MOVES CO2 (g/s)."""
    v = max(0.0, v_mps)
    vsp = v * (1.1 * a_mps2 + 0.132) + 0.000302 * (v ** 3)
    if vsp < 0.0:
        return 0.45  # deceleration / fuel-cut idle floor
    return 0.95 + 0.195 * vsp


def analyze_city(city_dir: Path) -> dict[str, Any]:
    vcsv = next(city_dir.glob("Veh*.csv"), None)
    if not vcsv or not vcsv.exists():
        return {"status": "missing"}
    tracks: dict[str, list[tuple[float, float]]] = defaultdict(list)
    n_rows = 0
    with vcsv.open("r", encoding="utf-8", errors="ignore") as fh:
        rdr = csv.DictReader(fh)
        cols = rdr.fieldnames or []
        c_id = next((c for c in cols if "track" in c.lower() or c.lower() == "id"), cols[0])
        c_vx = next((c for c in cols if c.lower() in ("vx", "v_lon")), None)
        c_vy = next((c for c in cols if c.lower() in ("vy", "v_lat")), None)
        c_ax = next((c for c in cols if c.lower() in ("ax", "a_lon")), None)
        c_ay = next((c for c in cols if c.lower() in ("ay", "a_lat")), None)
        c_cls = next((c for c in cols if "agent" in c.lower() or "class" in c.lower() or "type" in c.lower()), None)
        for row in rdr:
            n_rows += 1
            if c_cls and (row.get(c_cls) or "").strip().lower() not in ("", "car", "vehicle", "passenger", "bus", "truck"):
                continue
            try:
                vx = float(row[c_vx]) if c_vx else 0.0
                vy = float(row[c_vy]) if c_vy else 0.0
                ax = float(row[c_ax]) if c_ax else 0.0
                ay = float(row[c_ay]) if c_ay else 0.0
                v = float(np.hypot(vx, vy))
                a = float(np.hypot(ax, ay)) * (1.0 if (vx * ax + vy * ay) >= 0.0 else -1.0)
                if v < 35.0 and abs(a) < 8.0:
                    tracks[row[c_id]].append((v, a))
            except Exception:
                continue

    stop_co2, roll_co2, all_v, all_a = [], [], [], []
    for tid, pts in tracks.items():
        if len(pts) < 10:
            continue
        vs = np.array([p[0] for p in pts])
        acs = np.array([p[1] for p in pts])
        all_v.extend(vs.tolist())
        all_a.extend(acs.tolist())
        dist_m = float(np.sum(vs) * 0.1)
        if dist_m < 8.0:
            continue
        co2_g = float(sum(_vsp_co2_g_per_s(float(v), float(a)) * 0.1 for v, a in pts))
        gpkm = (co2_g / dist_m) * 1000.0
        if float(np.min(vs)) < 0.8:
            stop_co2.append(gpkm)
        else:
            roll_co2.append(gpkm)

    s_med = float(np.median(stop_co2)) if stop_co2 else None
    r_med = float(np.median(roll_co2)) if roll_co2 else None
    pen_pct = round(((s_med / r_med) - 1.0) * 100.0, 2) if (s_med and r_med and r_med > 1.0) else None
    sav_pct = round((1.0 - (r_med / s_med)) * 100.0, 2) if (s_med and r_med and s_med > 1.0) else None
    return {
        "status": "ok",
        "csv_file": vcsv.name,
        "frames_parsed": n_rows,
        "n_valid_tracks": len(stop_co2) + len(roll_co2),
        "n_stopping_tracks": len(stop_co2),
        "n_rolling_tracks": len(roll_co2),
        "stop_fraction": round(len(stop_co2) / max(len(stop_co2) + len(roll_co2), 1), 4),
        "median_speed_mps": round(float(np.median(all_v)), 3) if all_v else None,
        "p95_accel_mps2": round(float(np.percentile(all_a, 95)), 3) if all_a else None,
        "p05_decel_mps2": round(float(np.percentile(all_a, 5)), 3) if all_a else None,
        "stopping_co2_median_gpkm": round(s_med, 2) if s_med else None,
        "rolling_co2_median_gpkm": round(r_med, 2) if r_med else None,
        "empirical_stop_penalty_pct": pen_pct,
        "theoretical_stop_avoidance_saving_pct": sav_pct,
    }


def main() -> None:
    res = {"schema": "v7_0_sind_3city_empirical_v1", "cities": {}}
    for cdir in sorted(BASE.iterdir()):
        if cdir.is_dir():
            res["cities"][cdir.name] = analyze_city(cdir)
            print(cdir.name, res["cities"][cdir.name], flush=True)
    OUT_JSON.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"WROTE {OUT_JSON}", flush=True)


if __name__ == "__main__":
    main()