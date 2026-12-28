#!/usr/bin/env python3
"""Stage V7-0 (Server-side on 311linux): Acquire and schema-verify open-access empirical
traffic datasets (zero emails, zero registration walls):
  1. SinD (4 real Chinese cities signalized intersection vehicle trajectories + Traffic_Lights.csv)
  2. TrafficGCN 40-city UTD19 sensor metadata & OSMnx graph topologies
  3. Figshare IUTFD / UTD19 multi-city urban loop-detector archive (ID 30022807)
  4. Direct municipal open-data loop detectors: Zurich (MIV 2024) & Paris (comptages-routiers)
Outputs compact verified summary JSON: open_empirical_data/V7_0_EMPIRICAL_INVENTORY.json.
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import os
import tarfile
import time
import urllib.request
import zipfile
from pathlib import Path

BASE = Path("/home/zhengliang/Nature_Emissions_Central/open_empirical_data")
BASE.mkdir(parents=True, exist_ok=True)


def download_file(url: str, dst: Path, timeout: int = 120) -> int:
    if dst.exists() and dst.stat().st_size > 1000:
        return dst.stat().st_size
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r, dst.open("wb") as f:
        while True:
            chunk = r.read(1024 * 1024)
            if not chunk:
                break
            f.write(chunk)
    return dst.stat().st_size


def main() -> None:
    t0 = time.monotonic()
    inv: dict = {"timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "datasets": {}}

    # 1. SinD signalized intersection trajectories + Traffic_Lights.csv
    print("[1/4] Fetching SinD GitHub archive...", flush=True)
    sind_tgz = BASE / "SinD_main.tar.gz"
    try:
        sz = download_file("https://github.com/SOTIF-AVLab/SinD/archive/refs/heads/main.tar.gz", sind_tgz, timeout=180)
        sind_dir = BASE / "SinD"
        if not sind_dir.exists():
            with tarfile.open(sind_tgz, "r:gz") as tf:
                tf.extractall(BASE)
            extracted = BASE / "SinD-main"
            if extracted.exists():
                extracted.rename(sind_dir)
        csvs = sorted(str(p.relative_to(sind_dir)) for p in (sind_dir / "Data").rglob("*.csv"))
        # Inspect one vehicle track CSV and one Traffic_Lights.csv
        veh_files = [p for p in (sind_dir / "Data").rglob("*Veh*.csv")]
        tl_files = [p for p in (sind_dir / "Data").rglob("*Traffic_Lights*.csv")]
        veh_sample = {}
        if veh_files:
            with veh_files[0].open("r", encoding="utf-8", errors="replace") as f:
                rdr = csv.reader(f)
                hdr = next(rdr, [])
                n_rows = sum(1 for _ in rdr)
            veh_sample = {"file": str(veh_files[0].relative_to(sind_dir)), "cols": hdr, "rows": n_rows}
        tl_sample = {}
        if tl_files:
            with tl_files[0].open("r", encoding="utf-8", errors="replace") as f:
                rdr = csv.reader(f)
                hdr = next(rdr, [])
                n_rows = sum(1 for _ in rdr)
            tl_sample = {"file": str(tl_files[0].relative_to(sind_dir)), "cols": hdr, "rows": n_rows}
        inv["datasets"]["SinD"] = {
            "status": "ok",
            "archive_bytes": sz,
            "n_csvs": len(csvs),
            "csv_list": csvs[:30],
            "veh_sample": veh_sample,
            "tl_sample": tl_sample,
        }
        print(f"   SinD OK: {len(csvs)} CSVs, veh_sample={veh_sample.get('rows')}, tl_sample={tl_sample.get('rows')}", flush=True)
    except Exception as exc:
        inv["datasets"]["SinD"] = {"status": "error", "error": str(exc)}
        print("   SinD ERR:", exc, flush=True)

    # 2. TrafficGCN 40-city UTD19 sensor topologies
    print("[2/4] Fetching TrafficGCN 40-city UTD19 archive...", flush=True)
    tgcn_tgz = BASE / "TrafficGCN_40cities.tar.gz"
    try:
        sz = download_file(
            "https://github.com/TrafficGCN/40_cities_osmnx_adjacency_matrices_for_graph_convolutional_networks/archive/refs/heads/master.tar.gz",
            tgcn_tgz,
            timeout=180,
        )
        tgcn_dir = BASE / "TrafficGCN_40cities"
        if not tgcn_dir.exists():
            with tarfile.open(tgcn_tgz, "r:gz") as tf:
                tf.extractall(BASE)
            for cand in BASE.glob("40_cities_osmnx*"):
                if cand.is_dir():
                    cand.rename(tgcn_dir)
                    break
        files = sorted(str(p.relative_to(tgcn_dir)) for p in tgcn_dir.rglob("*") if p.is_file())
        inv["datasets"]["TrafficGCN_40cities"] = {
            "status": "ok",
            "archive_bytes": sz,
            "n_files": len(files),
            "sample_files": files[:25],
        }
        print(f"   TrafficGCN OK: {len(files)} files", flush=True)
    except Exception as exc:
        inv["datasets"]["TrafficGCN_40cities"] = {"status": "error", "error": str(exc)}
        print("   TrafficGCN ERR:", exc, flush=True)

    # 3. Zurich 2024 MIV loop detectors + Paris comptages-routiers sample (07:00-09:00 weekday)
    print("[3/4] Fetching Zurich 2024 MIV loop CSV & Paris peak sample...", flush=True)
    zh_csv = BASE / "zurich_miv_2024.csv"
    try:
        sz = download_file(
            "https://data.stadt-zuerich.ch/dataset/sid_dav_verkehrszaehlung_miv_od2031/download/sid_dav_verkehrszaehlung_miv_OD2031_2024.csv",
            zh_csv,
            timeout=180,
        )
        with zh_csv.open("r", encoding="utf-8", errors="replace") as f:
            hdr = f.readline().strip()
            n_lines = sum(1 for _ in f)
        inv["datasets"]["Zurich_MIV_2024"] = {"status": "ok", "bytes": sz, "header": hdr, "rows": n_lines}
        print(f"   Zurich 2024 OK: {sz/1e6:.1f} MB, {n_lines:,} rows", flush=True)
    except Exception as exc:
        inv["datasets"]["Zurich_MIV_2024"] = {"status": "error", "error": str(exc)}
        print("   Zurich ERR:", exc, flush=True)

    # 4. Figshare IUTFD (UTD19 multi-city enhanced zip, ID 30022807 -> 1.28 GB)
    print("[4/4] Fetching Figshare IUTFD/UTD19 zip (1.28 GB)...", flush=True)
    iutf_zip = BASE / "IUTFD_utd19.zip"
    try:
        sz = download_file("https://ndownloader.figshare.com/files/57559768", iutf_zip, timeout=600)
        with zipfile.ZipFile(iutf_zip, "r") as zf:
            names = zf.namelist()
        inv["datasets"]["Figshare_IUTFD_UTD19"] = {
            "status": "ok",
            "bytes": sz,
            "n_entries": len(names),
            "sample_entries": names[:40],
        }
        print(f"   IUTFD/UTD19 OK: {sz/1e6:.1f} MB, {len(names)} entries", flush=True)
    except Exception as exc:
        inv["datasets"]["Figshare_IUTFD_UTD19"] = {"status": "error", "error": str(exc)}
        print("   IUTFD ERR:", exc, flush=True)

    inv["elapsed_s"] = round(time.monotonic() - t0, 1)
    out_p = BASE / "V7_0_EMPIRICAL_INVENTORY.json"
    out_p.write_text(json.dumps(inv, indent=2), encoding="utf-8")
    print(f"DONE -> {out_p} in {inv['elapsed_s']}s", flush=True)


if __name__ == "__main__":
    main()
