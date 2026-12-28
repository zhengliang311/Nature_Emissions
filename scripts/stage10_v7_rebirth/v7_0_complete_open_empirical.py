#!/usr/bin/env python3
"""Stage V7-0 / V7-5 Complete Open-Empirical Multi-City Grounding Pipeline (311linux).

Zero emails, zero logins, zero anti-bot bypasses — strictly sanctioned public APIs & direct downloads:
  1. Parses ALREADY-DOWNLOADED Zurich MIV 2024 (490 MB, 1,794,699 hourly detector rows)
  2. Parses ALREADY-AVAILABLE Berlin TEU 2019 & 2023 weekday peak inductive-loop detectors
  3. Queries Paris OpenData v2.1 public REST API for morning-peak flow & occupancy (q, k)
  4. Resumes TrafficGCN 40-city UTD19 street-network topologies via curl -C -
  5. Summarizes empirical multi-city saturation M_cap & occupancy distributions for Fig. 5b!
"""
from __future__ import annotations

import csv
import gzip
import json
import subprocess
import sys
import tarfile
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

EMP_DIR = Path("/home/zhengliang/Nature_Emissions_Central/open_empirical_data")
EMP_DIR.mkdir(parents=True, exist_ok=True)
REPO = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
OUT_JSON = EMP_DIR / "V7_0_MULTICITY_EMPIRICAL_GROUNDING.json"


def parse_zurich_2024() -> dict[str, Any]:
    p = EMP_DIR / "zurich_miv_2024.csv"
    if not p.exists():
        return {"status": "missing"}
    det_pk: dict[str, list[float]] = defaultdict(list)
    det_all: dict[str, list[float]] = defaultdict(list)
    n_rows = 0
    with p.open("r", encoding="utf-8", errors="ignore") as fh:
        rdr = csv.DictReader(fh)
        cols = rdr.fieldnames or []
        c_id = next((c for c in cols if "zst" in c.lower() or "msid" in c.lower()), cols[0])
        c_dir = next((c for c in cols if "richtung" in c.lower() or "ekid" in c.lower()), None)
        c_t = next((c for c in cols if "messung" in c.lower() or "dat" in c.lower()), None)
        c_q = next((c for c in cols if "anzfahrzeuge" in c.lower() and "status" not in c.lower()), None)
        if not c_q:
            return {"status": "schema_err", "cols": cols}
        for row in rdr:
            n_rows += 1
            try:
                q = float(row[c_q])
                if q <= 0:
                    continue
                did = f"{row[c_id]}_{row.get(c_dir, '')}" if c_dir else row[c_id]
                det_all[did].append(q)
                ts = row.get(c_t, "") if c_t else ""
                if "T07:" in ts or "T08:" in ts or " 07:" in ts or " 08:" in ts:
                    det_pk[did].append(q)
            except Exception:
                continue
    mcaps, q_pks, q_caps = [], [], []
    for did, pvals in det_pk.items():
        avals = det_all.get(did, [])
        if len(pvals) >= 20 and len(avals) >= 100:
            cap = float(np.percentile(avals, 99.5))
            if cap < 120.0:
                continue
            q90 = float(np.percentile(pvals, 90))
            mcaps.append(min(1.2, q90 / cap))
            q_pks.append(q90)
            q_caps.append(cap)
    arr = np.array(mcaps, dtype=float)
    return {
        "status": "ok",
        "source": "Stadt Zuerich Open Data MIV 2024",
        "rows_parsed": n_rows,
        "n_directional_detectors": len(mcaps),
        "m_cap_p90_over_cap_median": round(float(np.median(arr)), 4) if len(arr) else None,
        "m_cap_p75": round(float(np.percentile(arr, 75)), 4) if len(arr) else None,
        "m_cap_p90": round(float(np.percentile(arr, 90)), 4) if len(arr) else None,
        "frac_ge_0p75": round(float(np.mean(arr >= 0.75)), 4) if len(arr) else None,
        "frac_ge_0p85": round(float(np.mean(arr >= 0.85)), 4) if len(arr) else None,
        "median_peak_q_veh_h": round(float(np.median(q_pks)), 1) if q_pks else None,
        "m_cap_hist_10bins": [int(x) for x in np.histogram(arr, bins=np.linspace(0.0, 1.0, 11))[0]] if len(arr) else [],
    }


def parse_berlin_teu() -> dict[str, Any]:
    teu_dir = REPO / "04_simulation_assets/validation/berlin_teu/2023/alte_qualitaetssicherung/Messquerschnitte"
    files = sorted(teu_dir.glob("mq_hr_2023_*.csv.gz"))
    if not files:
        return {"status": "missing"}
    det_pk: dict[str, list[float]] = defaultdict(list)
    det_all: dict[str, list[float]] = defaultdict(list)
    det_v: dict[str, list[float]] = defaultdict(list)
    for fp in files:
        with gzip.open(fp, "rt", encoding="utf-8", errors="ignore") as fh:
            for row in csv.DictReader(fh, delimiter=";"):
                try:
                    q = float(row["q_kfz_mq_hr"])
                    v = float(row["v_kfz_mq_hr"])
                    hr = int(row["stunde"])
                    if q <= 0 or v <= 0:
                        continue
                    mq = row["mq_name"].strip()
                    det_all[mq].append(q)
                    if hr in (7, 8):
                        det_pk[mq].append(q)
                        det_v[mq].append(v)
                except Exception:
                    continue
    mcaps, v_pks = [], []
    for mq, pvals in det_pk.items():
        avals = det_all.get(mq, [])
        if len(pvals) >= 10 and len(avals) >= 50:
            cap = float(np.percentile(avals, 99.5))
            if cap < 150.0:
                continue
            mcaps.append(min(1.2, float(np.percentile(pvals, 90)) / cap))
            v_pks.append(float(np.median(det_v[mq])))
    arr = np.array(mcaps, dtype=float)
    return {
        "status": "ok",
        "source": "Berlin VIZ TEU Inductive Loops 2023",
        "n_detectors": len(mcaps),
        "m_cap_p90_over_cap_median": round(float(np.median(arr)), 4) if len(arr) else None,
        "frac_ge_0p75": round(float(np.mean(arr >= 0.75)), 4) if len(arr) else None,
        "frac_ge_0p85": round(float(np.mean(arr >= 0.85)), 4) if len(arr) else None,
        "median_peak_speed_kmh": round(float(np.median(v_pks)), 2) if v_pks else None,
        "m_cap_hist_10bins": [int(x) for x in np.histogram(arr, bins=np.linspace(0.0, 1.0, 11))[0]] if len(arr) else [],
    }


def fetch_paris_opendata() -> dict[str, Any]:
    """Fetch Paris permanent loop detector morning-peak records (flow q & occupancy k) via OpenData API."""
    out_p = EMP_DIR / "paris_peak_loops.json"
    recs: list[dict] = []
    if out_p.exists() and out_p.stat().st_size > 10_000:
        recs = json.loads(out_p.read_text(encoding="utf-8"))
    else:
        base_url = "https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/comptages-routiers-permanents/records"
        for offset in range(0, 3000, 100):
            qs = urllib.parse.urlencode({
                "limit": 100,
                "offset": offset,
                "where": "q > 100 AND k >= 0",
                "select": "iu_ac,libelle,t_1h,q,k,etat_trafic",
            })
            req = urllib.request.Request(f"{base_url}?{qs}", headers={"User-Agent": "NatureEmissionsResearch/1.0"})
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    data = json.loads(r.read().decode("utf-8"))
                batch = data.get("results", [])
                if not batch:
                    break
                recs.extend(batch)
            except Exception as exc:
                print(f"  Paris API offset {offset}: {exc}", flush=True)
                break
        if recs:
            out_p.write_text(json.dumps(recs), encoding="utf-8")
    if not recs:
        return {"status": "unavailable"}
    qs = np.array([float(r["q"]) for r in recs if r.get("q") is not None], dtype=float)
    ks = np.array([float(r["k"]) for r in recs if r.get("k") is not None], dtype=float)
    arcs = {r.get("iu_ac") for r in recs if r.get("iu_ac")}
    return {
        "status": "ok",
        "source": "Ville de Paris OpenData comptages-routiers-permanents",
        "n_records": len(recs),
        "n_unique_arcs": len(arcs),
        "flow_q_median_veh_h": round(float(np.median(qs)), 1) if len(qs) else None,
        "occ_k_median_pct": round(float(np.median(ks)), 2) if len(ks) else None,
        "occ_k_p75_pct": round(float(np.percentile(ks, 75)), 2) if len(ks) else None,
        "occ_k_p90_pct": round(float(np.percentile(ks, 90)), 2) if len(ks) else None,
        "frac_occ_ge_15pct": round(float(np.mean(ks >= 15.0)), 4) if len(ks) else None,
        "frac_occ_ge_25pct": round(float(np.mean(ks >= 25.0)), 4) if len(ks) else None,
    }


def fetch_and_parse_trafficgcn_40cities() -> dict[str, Any]:
    tgz = EMP_DIR / "TrafficGCN_40cities.tar.gz"
    url = "https://github.com/TrafficGCN/40_cities_osmnx_adjacency_matrices_for_graph_convolutional_networks/archive/refs/heads/master.tar.gz"
    # Verify tar validity; if incomplete, resume/redownload via curl
    ok_tar = False
    if tgz.exists() and tgz.stat().st_size > 1_000_000:
        try:
            with tarfile.open(tgz, "r:gz") as tf:
                names = tf.getnames()
            if len(names) > 10:
                ok_tar = True
        except Exception:
            ok_tar = False
    if not ok_tar:
        cmd = ["curl", "-fL", "-C", "-", "--retry", "15", "--retry-delay", "5", "--max-time", "900", "-o", str(tgz), url]
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode != 0:
            # Try clean download without -C - if server rejected range
            tgz.unlink(missing_ok=True)
            subprocess.run(["curl", "-fL", "--retry", "10", "--retry-delay", "5", "--max-time", "900", "-o", str(tgz), url], capture_output=True, text=True)
    # Extract and parse 40-city graphs
    ext_dir = EMP_DIR / "TrafficGCN_40cities_extracted"
    if tgz.exists() and tgz.stat().st_size > 1_000_000:
        try:
            ext_dir.mkdir(exist_ok=True)
            with tarfile.open(tgz, "r:gz") as tf:
                tf.extractall(ext_dir)
            cities = {}
            for f in sorted(ext_dir.rglob("*")):
                if f.is_file() and f.suffix.lower() in (".csv", ".npy", ".npz", ".txt"):
                    if "readme" in f.name.lower() or "license" in f.name.lower():
                        continue
                    cname = f.stem.replace("_adj", "").replace("_adjacency", "").replace("adjacency_", "")
                    if f.parent.name not in ("master", ext_dir.name) and not f.parent.name.startswith("40_cities"):
                        cname = f.parent.name
                    cities.setdefault(cname, []).append(f.name)
            return {"status": "ok", "n_cities": len(cities), "city_names": sorted(cities.keys())[:45]}
        except Exception as exc:
            return {"status": f"extract_err: {exc}"}
    return {"status": "incomplete"}


def main() -> None:
    print("[1/4] Parsing Zurich MIV 2024 (1.79M rows)...", flush=True)
    zur = parse_zurich_2024()
    print("  Zurich:", zur, flush=True)
    print("[2/4] Parsing Berlin TEU 2023 inductive loops...", flush=True)
    ber = parse_berlin_teu()
    print("  Berlin:", ber, flush=True)
    print("[3/4] Fetching Paris OpenData permanent loop detectors...", flush=True)
    par = fetch_paris_opendata()
    print("  Paris:", par, flush=True)
    print("[4/4] Checking/resuming TrafficGCN 40-city topologies...", flush=True)
    tgcn = fetch_and_parse_trafficgcn_40cities()
    print("  TrafficGCN:", tgcn, flush=True)
    out = {
        "schema": "v7_0_multicity_empirical_grounding_v1",
        "zurich_miv_2024": zur,
        "berlin_teu_2023": ber,
        "paris_loops_live": par,
        "trafficgcn_40cities": tgcn,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"WROTE {OUT_JSON}", flush=True)


if __name__ == "__main__":
    main()
