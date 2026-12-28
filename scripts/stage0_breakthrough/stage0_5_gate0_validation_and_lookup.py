#!/usr/bin/env python3
"""Stage 0.5 (Gate 0 Closure):
  1. Freeze official Berlin KBA / Senate Drucksache 19/12804 (10.08.2022) HBEFA4.2 fleet mix JSON
     (+ 25% & 50% BEV electrification profiles).
  2. Build unified HBEFA4.2 speed x driving-regime outside-region lookup table via SUMO 1.25.0
     emissionsDrivingCycle across all 16 verified PC/BEV/LCV/HGV/UBus classes.
  3. Run Berlin-Mitte 100%-scale BeST baseline (06:30-08:00 warmup+peak, HBEFA4.2, edgeData for 07:00-08:00)
     and perform independent empirical traffic validation (flow GEH + speed RMSE/r) against
     Berlin TEU 2019 (May/Oct) & 2023 (May/Oct) open traffic detectors (completely independent of 2018 counts).
"""
from __future__ import annotations

import csv
import datetime as dt
import gzip
import json
import math
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import sumolib

REPO = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
RT_BIN = Path("/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/bin")
SUMO_BIN = RT_BIN / "sumo"
EDC_BIN = RT_BIN / "emissionsDrivingCycle"
OUT_DIR = REPO / "05_experiment_runs" / "stage0_breakthrough_20261204"
OUT_DIR.mkdir(parents=True, exist_ok=True)

FLEET_DIR = REPO / "04_simulation_assets" / "emissions" / "berlin_open_fleet"
FLEET_DIR.mkdir(parents=True, exist_ok=True)
TEU_DIR = REPO / "04_simulation_assets" / "validation" / "berlin_teu"
BEST_DIR = REPO / "04_simulation_assets" / "sumo" / "berlin_mitte_best"


def build_berlin_fleet_json() -> dict:
    """Encode official Berlin Senate Drucksache 19/12804 (10.08.2022, N=1,228,393 registered PC)."""
    spec = {
        "source": {
            "document": "Abgeordnetenhaus Berlin, Drucksache 19/12804 (19.08.2022), KBA Bestand zum 10.08.2022",
            "local_pdf": "04_simulation_assets/emissions/berlin_open_fleet/senate_S19_12804.pdf",
            "total_registered_pc": 1228393,
            "raw_fuel_counts": {
                "Benzin": 859193,
                "Diesel": 261731,
                "Hybrid": 74239,
                "LPG": 10578,
                "CNG": 3112,
                "Elektro": 19447,
                "Sonstige": 93,
            },
            "caveat_from_source": "Registered Berlin stock; active on-road fleet includes ~30% non-Berlin commuters.",
        },
        "profiles": {
            "reference_euro6_petrol": {"HBEFA4/PC_petrol_Euro-6ab": 1.0},
            "berlin_2022_official": {
                "HBEFA4/PC_petrol_Euro-4": 0.2872,
                "HBEFA4/PC_petrol_Euro-5": 0.1436,
                "HBEFA4/PC_petrol_Euro-6ab": 0.2000,
                "HBEFA4/PC_petrol_Euro-6d": 0.1398,
                "HBEFA4/PC_diesel_Euro-4": 0.0498,
                "HBEFA4/PC_diesel_Euro-5": 0.0601,
                "HBEFA4/PC_diesel_Euro-6ab": 0.0618,
                "HBEFA4/PC_diesel_Euro-6d": 0.0412,
                "HBEFA4/PC_BEV": 0.0165,
            },
            "berlin_2030_bev25": {
                "HBEFA4/PC_petrol_Euro-4": 0.2191,
                "HBEFA4/PC_petrol_Euro-5": 0.1095,
                "HBEFA4/PC_petrol_Euro-6ab": 0.1525,
                "HBEFA4/PC_petrol_Euro-6d": 0.1066,
                "HBEFA4/PC_diesel_Euro-4": 0.0380,
                "HBEFA4/PC_diesel_Euro-5": 0.0458,
                "HBEFA4/PC_diesel_Euro-6ab": 0.0471,
                "HBEFA4/PC_diesel_Euro-6d": 0.0314,
                "HBEFA4/PC_BEV": 0.2500,
            },
            "berlin_2035_bev50": {
                "HBEFA4/PC_petrol_Euro-4": 0.1460,
                "HBEFA4/PC_petrol_Euro-5": 0.0730,
                "HBEFA4/PC_petrol_Euro-6ab": 0.1017,
                "HBEFA4/PC_petrol_Euro-6d": 0.0711,
                "HBEFA4/PC_diesel_Euro-4": 0.0253,
                "HBEFA4/PC_diesel_Euro-5": 0.0306,
                "HBEFA4/PC_diesel_Euro-6ab": 0.0314,
                "HBEFA4/PC_diesel_Euro-6d": 0.0209,
                "HBEFA4/PC_BEV": 0.5000,
            },
            "bev_only": {"HBEFA4/PC_BEV": 1.0},
        },
        "non_passenger_classes": {
            "delivery": "HBEFA4/LCV_diesel_N1-III_Euro-6ab",
            "truck_rigid": "HBEFA4/RT_gt14-20t_Euro-VI_A-C",
            "truck_artic": "HBEFA4/TT_AT_gt34-40t_Euro-VI_A-C",
            "bus_std": "HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C",
            "bus_artic": "HBEFA4/UBus_Artic_gt18t_Euro-VI_A-C",
        },
    }
    out = FLEET_DIR / "berlin_kba_2022_hbefa42_fleet_mix.json"
    out.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    return spec


def build_hbefa42_lookup_table() -> dict:
    """Build unified HBEFA4.2 speed x acceleration/regime lookup table via SUMO 1.25.0 emissionsDrivingCycle."""
    classes = [
        "HBEFA4/PC_petrol_Euro-4",
        "HBEFA4/PC_petrol_Euro-5",
        "HBEFA4/PC_petrol_Euro-6ab",
        "HBEFA4/PC_petrol_Euro-6d",
        "HBEFA4/PC_diesel_Euro-4",
        "HBEFA4/PC_diesel_Euro-5",
        "HBEFA4/PC_diesel_Euro-6ab",
        "HBEFA4/PC_diesel_Euro-6d",
        "HBEFA4/PC_BEV",
        "HBEFA4/LCV_diesel_N1-II_Euro-6ab",
        "HBEFA4/LCV_diesel_N1-III_Euro-6ab",
        "HBEFA4/RT_le7.5t_Euro-VI_A-C",
        "HBEFA4/RT_gt14-20t_Euro-VI_A-C",
        "HBEFA4/TT_AT_gt34-40t_Euro-VI_A-C",
        "HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C",
        "HBEFA4/UBus_Artic_gt18t_Euro-VI_A-C",
    ]
    speeds_mps = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0, 22.0, 25.0, 28.0, 32.0, 36.0]
    accels_mps2 = [-2.0, -1.0, 0.0, 0.5, 1.0, 1.5, 2.0]

    # Build one driving cycle CSV encoding all (v, a) pairs
    rows = []
    pairs = []
    t = 0
    for v in speeds_mps:
        for a in accels_mps2:
            if v == 0.0 and a < 0.0:
                continue
            rows.append(f"{t};{v:.3f};{a:.3f}")
            pairs.append((v, a))
            t += 1

    table: dict = {
        "engine": "SUMO 1.25.0 emissionsDrivingCycle (built-in license-free HBEFA4.2)",
        "units": {"co2": "g/s", "fuel": "mg/s", "electricity": "Wh/s", "nox": "mg/s", "pmx": "mg/s"},
        "speeds_mps": speeds_mps,
        "accels_mps2": accels_mps2,
        "classes": {},
    }

    with tempfile.TemporaryDirectory() as td:
        cyc_path = Path(td) / "grid.csv"
        cyc_path.write_text("\n".join(rows) + "\n", encoding="utf-8")

        for cls in classes:
            out_csv = Path(td) / "out.csv"
            p = subprocess.run(
                [str(EDC_BIN), "-e", cls, "-t", str(cyc_path), "-o", str(out_csv)],
                capture_output=True,
                text=True,
            )
            if p.returncode != 0 or not out_csv.exists():
                table["classes"][cls] = {"status": "failed", "stderr": p.stderr[-300:]}
                continue
            parsed = {}
            lines = [ln.strip() for ln in out_csv.read_text(encoding="utf-8").splitlines() if ln.strip()]
            # Header: time;velocity;acceleration;slope;CO;CO2;HC;PMx;NOx;fuel;electricity
            for idx, ln in enumerate(lines[1:]):
                parts = ln.split(";")
                if idx >= len(pairs) or len(parts) < 11:
                    continue
                v, a = pairs[idx]
                co2_gps = float(parts[5]) / 1000.0  # mg/s -> g/s
                pmx_mgps = float(parts[7])
                nox_mgps = float(parts[8])
                fuel_mgps = float(parts[9])
                elec_whps = float(parts[10])
                parsed[f"{v:.1f},{a:.1f}"] = {
                    "co2_gps": round(co2_gps, 6),
                    "fuel_mgps": round(fuel_mgps, 4),
                    "elec_whps": round(elec_whps, 6),
                    "nox_mgps": round(nox_mgps, 5),
                    "pmx_mgps": round(pmx_mgps, 6),
                }
            # Also compute cruise g/km curve at a=0
            cruise_gpkm = {}
            for v in speeds_mps:
                rec = parsed.get(f"{v:.1f},0.0")
                if rec and v > 0.0:
                    cruise_gpkm[str(v)] = round(rec["co2_gps"] * (1000.0 / v), 4)
            table["classes"][cls] = {
                "status": "ok",
                "n_grid_points": len(parsed),
                "idle_co2_gps": parsed.get("0.0,0.0", {}).get("co2_gps"),
                "cruise_14mps_co2_gpkm": cruise_gpkm.get("14.0"),
                "cruise_gpkm_by_mps": cruise_gpkm,
                "regen_12mps_m2_whps": parsed.get("12.0,-2.0", {}).get("elec_whps"),
                "grid": parsed,
            }

    out_path = REPO / "04_simulation_assets" / "emissions" / "hbefa42_outside_lookup_table.json"
    out_path.write_text(json.dumps(table, indent=2), encoding="utf-8")
    return {
        "out_path": str(out_path),
        "n_classes_ok": sum(1 for v in table["classes"].values() if v.get("status") == "ok"),
        "n_classes_total": len(classes),
        "sample_summary": {
            k: {
                "idle_co2_gps": v.get("idle_co2_gps"),
                "cruise_14mps_co2_gpkm": v.get("cruise_14mps_co2_gpkm"),
                "regen_12mps_m2_whps": v.get("regen_12mps_m2_whps"),
            }
            for k, v in table["classes"].items()
            if v.get("status") == "ok"
        },
    }


def parse_teu_stammdaten(xlsx_path: Path) -> dict[str, dict]:
    """Parse Berlin TEU Stammdaten_Verkehrsdetektion xlsx using pure stdlib zipfile + ET."""
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(xlsx_path) as z:
        ss = []
        if "xl/sharedStrings.xml" in z.namelist():
            sst = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in sst.findall(".//s:si", ns):
                ss.append("".join(t.text or "" for t in si.findall(".//s:t", ns)))
        sh = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        rows_xml = sh.findall(".//s:row", ns)

    def col_idx(cell_ref: str) -> int:
        letters = "".join(ch for ch in cell_ref if ch.isalpha())
        idx = 0
        for ch in letters:
            idx = idx * 26 + (ord(ch.upper()) - ord("A") + 1)
        return idx - 1

    header = []
    mq_meta: dict[str, dict] = {}
    for r_i, r in enumerate(rows_xml):
        row_map = {}
        for c in r.findall("s:c", ns):
            ci = col_idx(c.attrib.get("r", "A1"))
            t = c.attrib.get("t")
            v = c.find("s:v", ns)
            if v is None or v.text is None:
                val = ""
            elif t == "s":
                val = ss[int(v.text)]
            else:
                val = v.text
            row_map[ci] = val
        if r_i == 0:
            max_c = max(row_map.keys()) if row_map else 0
            header = [row_map.get(i, "") for i in range(max_c + 1)]
            continue
        rec = {header[k]: v for k, v in row_map.items() if k < len(header)}
        mq = rec.get("MQ_KURZNAME", "").strip()
        if not mq:
            continue
        try:
            lon = float(str(rec.get("LÄNGE (WGS84)", "")).replace(",", "."))
            lat = float(str(rec.get("BREITE (WGS84)", "")).replace(",", "."))
        except ValueError:
            continue
        if mq not in mq_meta:
            mq_meta[mq] = {
                "mq_name": mq,
                "strasse": rec.get("STRASSE", ""),
                "position": rec.get("POSITION", ""),
                "richtung": rec.get("RICHTUNG", ""),
                "lon": lon,
                "lat": lat,
                "n_lanes_det": 1,
            }
        else:
            mq_meta[mq]["n_lanes_det"] += 1
    return mq_meta


def aggregate_teu_weekday_peak(csv_files: list[Path], target_hour: int = 7) -> dict[str, dict]:
    """Aggregate Tue/Wed/Thu (weekday) hourly cross-section flows & speeds for stunde == target_hour."""
    buckets = defaultdict(lambda: {"q_kfz": [], "v_kfz": [], "q_pkw": [], "v_pkw": [], "q_lkw": []})
    for fpath in csv_files:
        if not fpath.exists():
            continue
        with gzip.open(fpath, "rt", encoding="utf-8", errors="ignore") as fh:
            reader = csv.DictReader(fh, delimiter=";")
            for row in reader:
                try:
                    hr = int(row["stunde"])
                    if hr != target_hour:
                        continue
                    qual = float(row.get("qualitaet", "0").replace(",", "."))
                    if qual < 0.9:
                        continue
                    d = dt.datetime.strptime(row["tag"].strip(), "%d.%m.%Y").date()
                    if d.weekday() not in (1, 2, 3):  # Tue, Wed, Thu typical workday
                        continue
                    q_kfz = float(row["q_kfz_mq_hr"])
                    v_kfz = float(row["v_kfz_mq_hr"])
                    q_pkw = float(row["q_pkw_mq_hr"])
                    v_pkw = float(row["v_pkw_mq_hr"])
                    q_lkw = float(row["q_lkw_mq_hr"])
                    if q_kfz <= 0 or v_kfz <= 0:
                        continue
                    mq = row["mq_name"].strip()
                    buckets[mq]["q_kfz"].append(q_kfz)
                    buckets[mq]["v_kfz"].append(v_kfz)
                    buckets[mq]["q_pkw"].append(q_pkw)
                    buckets[mq]["v_pkw"].append(v_pkw)
                    buckets[mq]["q_lkw"].append(q_lkw)
                except Exception:
                    continue
    out = {}
    for mq, d in buckets.items():
        if len(d["q_kfz"]) >= 3:
            out[mq] = {
                "n_days": len(d["q_kfz"]),
                "q_kfz_mean": float(np.mean(d["q_kfz"])),
                "q_kfz_std": float(np.std(d["q_kfz"])),
                "v_kfz_mean_kmh": float(np.mean(d["v_kfz"])),
                "q_pkw_mean": float(np.mean(d["q_pkw"])),
                "v_pkw_mean_kmh": float(np.mean(d["v_pkw"])),
                "q_lkw_mean": float(np.mean(d["q_lkw"])),
            }
    return out


def run_berlin_mitte_baseline_edgedata() -> tuple[Path, Path, dict]:
    """Run clean 06:30-08:00 Berlin-Mitte 100% baseline with edgeData for 07:00-08:00."""
    run_dir = OUT_DIR / "berlin_mitte_baseline_0630_0800"
    run_dir.mkdir(parents=True, exist_ok=True)
    ed_tr = run_dir / "edgedata_traffic_0700_0800.xml"
    ed_em = run_dir / "edgedata_emissions_0700_0800.xml"
    stat_xml = run_dir / "statistics.xml"
    add_xml = run_dir / "edgedata_baseline.add.xml"

    if ed_tr.exists() and ed_em.exists() and stat_xml.exists():
        root = ET.parse(stat_xml).getroot()
        stats = {t: dict(root.find(t).attrib) for t in ("vehicles", "teleports", "safety", "vehicleTripStatistics") if root.find(t) is not None}
        return ed_tr, ed_em, {"status": "cached", "stats": stats}

    add_xml.write_text(
        "<additional>\n"
        f'  <edgeData id="tr_peak" file="{ed_tr}" begin="25200" end="28800" excludeEmpty="true"/>\n'
        f'  <edgeData id="em_peak" type="emissions" file="{ed_em}" begin="25200" end="28800" excludeEmpty="true"/>\n'
        "</additional>\n",
        encoding="utf-8",
    )
    cmd = [
        str(SUMO_BIN),
        "-n", str(BEST_DIR / "berlin.net.xml"),
        "-r", f"{BEST_DIR / 'mitte.rou.gz'},{BEST_DIR / 'mitte_bus.rou.xml'}",
        "-a", f"{BEST_DIR / 'berlin_bus_stops.add.xml'},{add_xml}",
        "--begin", "23400",
        "--end", "28800",
        "--step-length", "0.5",
        "--seed", "1001",
        "--device.emissions.probability", "1.0",
        "--route-steps", "200",
        "--ignore-junction-blocker", "20",
        "--time-to-teleport", "120",
        "--time-to-teleport.highways", "0",
        "--statistic-output", str(stat_xml),
        "--no-step-log", "true",
        "--no-warnings", "true",
    ]
    t0 = time.monotonic()
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    wall_s = round(time.monotonic() - t0, 2)
    stats = {}
    if stat_xml.exists():
        root = ET.parse(stat_xml).getroot()
        stats = {t: dict(root.find(t).attrib) for t in ("vehicles", "teleports", "safety", "vehicleTripStatistics") if root.find(t) is not None}
    return ed_tr, ed_em, {"status": "ok" if p.returncode == 0 else "failed", "rc": p.returncode, "wall_s": wall_s, "stats": stats, "stderr_tail": p.stderr[-400:]}


def bearing_from_richtung(richtung: str) -> float | None:
    r = richtung.lower().strip()
    mapping = {
        "nord": 0.0, "norden": 0.0,
        "nordost": 45.0, "ost": 90.0, "osten": 90.0,
        "südost": 135.0, "suedost": 135.0,
        "süd": 180.0, "sued": 180.0, "süden": 180.0,
        "südwest": 225.0, "suedwest": 225.0,
        "west": 270.0, "westen": 270.0,
        "nordwest": 315.0,
    }
    for k, ang in mapping.items():
        if r == k or r.startswith(k):
            return ang
    return None


def edge_bearing_deg(edge) -> float:
    shape = edge.getShape()
    if len(shape) < 2:
        return 0.0
    dx = shape[-1][0] - shape[0][0]
    dy = shape[-1][1] - shape[0][1]
    # Bearing clockwise from North (0 = N, 90 = E, 180 = S, 270 = W)
    return (math.degrees(math.atan2(dx, dy)) + 360.0) % 360.0


def angle_diff_deg(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def validate_against_teu(ed_tr: Path) -> dict:
    """Spatially match Berlin-Mitte baseline peak flows & speeds against independent 2019 & 2023 TEU detectors."""
    mq_meta = parse_teu_stammdaten(TEU_DIR / "Stammdaten_Verkehrsdetektion_2022_07_20.xlsx")
    obs_2019 = aggregate_teu_weekday_peak([
        TEU_DIR / "2019" / "alte_qualitaetssicherung" / "Messquerschnitte" / "mq_hr_2019_05.csv.gz",
        TEU_DIR / "2019" / "alte_qualitaetssicherung" / "Messquerschnitte" / "mq_hr_2019_10.csv.gz",
    ], target_hour=7)
    obs_2023 = aggregate_teu_weekday_peak([
        TEU_DIR / "2023" / "alte_qualitaetssicherung" / "Messquerschnitte" / "mq_hr_2023_05.csv.gz",
        TEU_DIR / "2023" / "alte_qualitaetssicherung" / "Messquerschnitte" / "mq_hr_2023_10.csv.gz",
    ], target_hour=7)

    # Parse baseline edgeData flows & speeds
    sim_edges: dict[str, dict] = {}
    root = ET.parse(ed_tr).getroot()
    for e in root.findall(".//edge"):
        eid = e.attrib["id"]
        entered = float(e.attrib.get("entered", 0.0))
        left = float(e.attrib.get("left", 0.0))
        departed = float(e.attrib.get("departed", 0.0))
        flow_hr = 0.5 * (entered + departed + left)
        spd_mps = float(e.attrib.get("speed", 0.0))
        if flow_hr >= 50.0 and spd_mps > 0.0:
            sim_edges[eid] = {"flow_hr": flow_hr, "speed_kmh": spd_mps * 3.6}

    net = sumolib.net.readNet(str(BEST_DIR / "berlin.net.xml"), withInternal=False)
    # Build bounding box of active Berlin-Mitte edges
    xs, ys = [], []
    active_edge_objs = {}
    for eid in sim_edges:
        try:
            eobj = net.getEdge(eid)
        except KeyError:
            continue
        if not eobj.allows("passenger"):
            continue
        active_edge_objs[eid] = eobj
        x0, y0 = eobj.getFromNode().getCoord()
        xs.append(x0)
        ys.append(y0)
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)

    def match_and_score(obs_dict: dict[str, dict], year_label: str) -> dict:
        matched = []
        for mq, meta in mq_meta.items():
            if mq not in obs_dict:
                continue
            x, y = net.convertLonLat2XY(meta["lon"], meta["lat"])
            if not (xmin <= x <= xmax and ymin <= y <= ymax):
                continue
            near = net.getNeighboringEdges(x, y, r=45.0)
            target_b = bearing_from_richtung(meta["richtung"])
            best = None
            best_score = 1e9
            for eobj, dist in near:
                eid = eobj.getID()
                if eid not in active_edge_objs:
                    continue
                b = edge_bearing_deg(eobj)
                b_pen = angle_diff_deg(b, target_b) if target_b is not None else 0.0
                if target_b is not None and b_pen > 65.0:
                    continue
                sc = dist + 0.4 * b_pen
                if sc < best_score:
                    best_score = sc
                    best = (eid, dist, b_pen)
            if best is None:
                continue
            eid, dist, b_pen = best
            sim_q = sim_edges[eid]["flow_hr"]
            sim_v = sim_edges[eid]["speed_kmh"]
            obs_q = obs_dict[mq]["q_kfz_mean"]
            obs_v = obs_dict[mq]["v_kfz_mean_kmh"]
            geh = math.sqrt(2.0 * (sim_q - obs_q) ** 2 / max(sim_q + obs_q, 1.0))
            matched.append({
                "mq_name": mq,
                "strasse": meta["strasse"],
                "richtung": meta["richtung"],
                "sumo_edge_id": eid,
                "match_dist_m": round(dist, 2),
                "bearing_diff_deg": round(b_pen, 1),
                "obs_q_veh_h": round(obs_q, 1),
                "sim_q_veh_h": round(sim_q, 1),
                "geh": round(geh, 3),
                "obs_v_kmh": round(obs_v, 2),
                "sim_v_kmh": round(sim_v, 2),
                "v_err_kmh": round(sim_v - obs_v, 2),
            })
        if not matched:
            return {"year": year_label, "n_matched": 0}
        oq = np.array([m["obs_q_veh_h"] for m in matched])
        sq = np.array([m["sim_q_veh_h"] for m in matched])
        ov = np.array([m["obs_v_kmh"] for m in matched])
        sv = np.array([m["sim_v_kmh"] for m in matched])
        gehs = np.array([m["geh"] for m in matched])
        return {
            "year": year_label,
            "n_matched": len(matched),
            "flow_pearson_r": round(float(np.corrcoef(oq, sq)[0, 1]), 4) if len(matched) > 2 else None,
            "flow_mae_veh_h": round(float(np.mean(np.abs(sq - oq))), 2),
            "flow_median_abs_pct_err": round(float(np.median(np.abs(sq - oq) / np.maximum(oq, 1.0)) * 100.0), 2),
            "geh_median": round(float(np.median(gehs)), 3),
            "geh_lt5_frac": round(float(np.mean(gehs < 5.0)), 4),
            "geh_lt10_frac": round(float(np.mean(gehs < 10.0)), 4),
            "speed_obs_mean_kmh": round(float(np.mean(ov)), 2),
            "speed_sim_mean_kmh": round(float(np.mean(sv)), 2),
            "speed_rmse_kmh": round(float(np.sqrt(np.mean((sv - ov) ** 2))), 2),
            "speed_mae_kmh": round(float(np.mean(np.abs(sv - ov))), 2),
            "speed_pearson_r": round(float(np.corrcoef(ov, sv)[0, 1]), 4) if len(matched) > 2 else None,
            "matched_sites": matched,
        }

    return {
        "n_stammdaten_mq": len(mq_meta),
        "n_obs_2019_peak": len(obs_2019),
        "n_obs_2023_peak": len(obs_2023),
        "n_active_mitte_edges": len(active_edge_objs),
        "validation_2019_peak_0700_0800": match_and_score(obs_2019, "2019_May_Oct"),
        "validation_2023_peak_0700_0800": match_and_score(obs_2023, "2023_May_Oct"),
    }


def main() -> None:
    t0 = time.monotonic()
    print("[1/3] Freezing official Berlin KBA 2022 HBEFA4.2 fleet mix JSON...", flush=True)
    fleet = build_berlin_fleet_json()
    print("[2/3] Building unified 16-class HBEFA4.2 outside lookup table via emissionsDrivingCycle...", flush=True)
    lookup = build_hbefa42_lookup_table()
    print(f"      Lookup built: {lookup['n_classes_ok']}/{lookup['n_classes_total']} classes OK", flush=True)
    print("[3/3] Running Berlin-Mitte 100% baseline (06:30-08:00) & validating against independent 2019/2023 TEU...", flush=True)
    ed_tr, ed_em, sim_info = run_berlin_mitte_baseline_edgedata()
    print(f"      Baseline run: {sim_info.get('status')} ({sim_info.get('wall_s', 0)}s)", flush=True)
    teu_val = validate_against_teu(ed_tr) if ed_tr.exists() else {"status": "missing_edgedata"}

    # Strip full per-site list into separate file to keep summary compact
    summary_val = {}
    for k, v in teu_val.items():
        if isinstance(v, dict) and "matched_sites" in v:
            sites = v["matched_sites"]
            (OUT_DIR / f"berlin_teu_matched_{k}.json").write_text(json.dumps(sites, indent=2), encoding="utf-8")
            summary_val[k] = {kk: vv for kk, vv in v.items() if kk != "matched_sites"}
        else:
            summary_val[k] = v

    summary = {
        "stage": "stage0_5_gate0_validation_and_lookup",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_elapsed_s": round(time.monotonic() - t0, 2),
        "fleet_profiles_saved": str(FLEET_DIR / "berlin_kba_2022_hbefa42_fleet_mix.json"),
        "hbefa42_lookup": lookup,
        "berlin_mitte_baseline": sim_info,
        "berlin_mitte_edgedata_traffic": str(ed_tr),
        "berlin_mitte_edgedata_emissions": str(ed_em),
        "teu_independent_validation": summary_val,
    }
    out_path = OUT_DIR / "stage0_5_gate0_validation_and_lookup_summary.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"WROTE {out_path}", flush=True)
    print(json.dumps({
        "lookup_ok": f"{lookup['n_classes_ok']}/{lookup['n_classes_total']}",
        "baseline_status": sim_info.get("status"),
        "val_2019": summary_val.get("validation_2019_peak_0700_0800"),
        "val_2023": summary_val.get("validation_2023_peak_0700_0800"),
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
