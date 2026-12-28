#!/usr/bin/env python3
"""Stage 0.2: Verify SUMO 1.25.0 built-in license-free HBEFA4 (v4.2) emission classes
across PC/LDV/HGV/UBus/BEV, build a verified prototype speed-accel-grade lookup benchmark,
and download independent Berlin TEU open detector counts+speeds (2019 & 2023)."""
from __future__ import annotations

import json
import subprocess
import tempfile
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
BIN_DIR = Path("/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/bin")
EDC_BIN = BIN_DIR / "emissionsDrivingCycle"
EMAP_BIN = BIN_DIR / "emissionsMap"
OUT_DIR = REPO / "05_experiment_runs" / "stage0_breakthrough_20261204"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CANDIDATE_HBEFA4_CLASSES = [
    "HBEFA4/PC_petrol_Euro-4",
    "HBEFA4/PC_petrol_Euro-5",
    "HBEFA4/PC_petrol_Euro-6ab",
    "HBEFA4/PC_petrol_Euro-6d",
    "HBEFA4/PC_diesel_Euro-4",
    "HBEFA4/PC_diesel_Euro-5",
    "HBEFA4/PC_diesel_Euro-6ab",
    "HBEFA4/PC_diesel_Euro-6d",
    "HBEFA4/PC_BEV",
    "HBEFA4/LCV_diesel_M1_N1-I_Euro-6ab",
    "HBEFA4/LCV_diesel_N1-III_Euro-6ab",
    "HBEFA4/HGV_RT_gt14-20t_Euro-VI_A-C",
    "HBEFA4/HGV_RT_gt26-28t_Euro-VI_A-C",
    "HBEFA4/UBus_Std_gt15-18t_Euro-VI_A-C",
    "HBEFA4/UBus_Artic_gt18t_Euro-VI_A-C",
    "HBEFA3/PC_G_EU4",
]


def discover_hbefa4_classes() -> dict:
    # Probe emissionsMap -i to list all built-in classes if supported, and test each candidate via emissionsDrivingCycle
    listed = []
    if EMAP_BIN.exists():
        p = subprocess.run([str(EMAP_BIN), "-i"], capture_output=True, text=True, timeout=30)
        lines = [ln.strip() for ln in (p.stdout + "\n" + p.stderr).splitlines() if "HBEFA4/" in ln]
        listed = lines

    # Create a 5-step test timeline: idle, accel, cruise 10 m/s, cruise 15 m/s, decel
    timeline = "0;0.0;0.0\n1;2.0;2.0\n2;10.0;0.0\n3;15.0;0.0\n4;12.0;-3.0\n"
    verified = {}
    failed = {}
    with tempfile.TemporaryDirectory() as td:
        tpath = Path(td) / "cycle.csv"
        tpath.write_text(timeline, encoding="utf-8")
        for cls in CANDIDATE_HBEFA4_CLASSES:
            out_csv = Path(td) / "out.csv"
            p = subprocess.run(
                [str(EDC_BIN), "-e", cls, "-t", str(tpath), "-o", str(out_csv), "--no-warnings"],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if p.returncode == 0 and out_csv.exists():
                rows = out_csv.read_text(encoding="utf-8").strip().splitlines()
                verified[cls] = {"n_rows": len(rows), "sample_rows": rows[:6]}
            else:
                failed[cls] = (p.stderr or p.stdout).strip()[:300]

    # Also discover all HBEFA4 classes by scanning emissionsMap -i or fallback
    return {
        "total_listed_hbefa4_lines": len(listed),
        "listed_sample": listed[:40],
        "verified_classes": verified,
        "failed_classes": failed,
    }


def fetch_berlin_teu_independent() -> dict:
    teu_dir = REPO / "04_simulation_assets" / "validation" / "berlin_teu"
    teu_dir.mkdir(parents=True, exist_ok=True)
    base = "https://mdhopendata.blob.core.windows.net/verkehrsdetektion"
    report: dict = {"base_url": base, "years_checked": {}, "downloaded": []}

    # List container blobs for 2019, 2023, 2024 and root metadata
    for prefix in ["", "2019/", "2023/", "2024/"]:
        url = f"{base}/?restype=container&comp=list&prefix={prefix}"
        if prefix == "":
            url = f"{base}/?restype=container&comp=list&delimiter=/"
        try:
            xml_bytes = urllib.request.urlopen(url, timeout=20).read()
            root = ET.fromstring(xml_bytes)
            names = [el.text for el in root.findall(".//Blob/Name") if el.text]
            prefixes = [el.text for el in root.findall(".//BlobPrefix/Name") if el.text]
            report["years_checked"][prefix or "root"] = {
                "n_blobs": len(names),
                "blobs_sample": names[:25],
                "prefixes": prefixes[:25],
            }
        except Exception as exc:
            report["years_checked"][prefix or "root"] = {"error": str(exc)}

    # Download ReadMe, Stammdaten, and typical non-holiday weekday months (May & Oct) for 2019 and 2023
    targets: list[str] = []
    root_blobs = report["years_checked"].get("root", {}).get("blobs_sample", [])
    for b in root_blobs:
        bl = b.lower()
        if "readme" in bl or "stammdaten" in bl:
            targets.append(b)
    for yr in ["2019/", "2023/"]:
        for b in report["years_checked"].get(yr, {}).get("blobs_sample", []):
            bl = b.lower()
            if ("_05." in bl or "_10." in bl or "2019_05" in bl or "2019_10" in bl or "2023_05" in bl or "2023_10" in bl or "stammdaten" in bl):
                targets.append(b)

    for blob_name in sorted(set(targets)):
        dest = teu_dir / blob_name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists() and dest.stat().st_size > 0:
            report["downloaded"].append({"blob": blob_name, "bytes": dest.stat().st_size, "status": "cached"})
            continue
        try:
            url = f"{base}/{blob_name}"
            urllib.request.urlretrieve(url, dest)
            report["downloaded"].append({"blob": blob_name, "bytes": dest.stat().st_size, "status": "downloaded"})
        except Exception as exc:
            report["downloaded"].append({"blob": blob_name, "error": str(exc), "status": "failed"})

    return report


def fetch_open_fleet_reference() -> dict:
    fleet_dir = REPO / "04_simulation_assets" / "emissions" / "berlin_open_fleet"
    fleet_dir.mkdir(parents=True, exist_ok=True)
    # Download public Berlin Senate parliamentary open answer S19-12804 (2022 registered PC fuel x Euro table)
    # which was already documented in EMISSION_RESOURCE_ACQUISITION.md, plus check KBA FZ13 URLs
    sources = [
        ("senate_S19_12804.pdf", "https://pardok.parlament-berlin.de/starweb/adis/citat/VT/19/SchrAnfr/S19-12804.pdf"),
    ]
    out = []
    for fname, url in sources:
        dest = fleet_dir / fname
        if dest.exists() and dest.stat().st_size > 0:
            out.append({"file": fname, "url": url, "bytes": dest.stat().st_size, "status": "cached"})
            continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            data = urllib.request.urlopen(req, timeout=20).read()
            dest.write_bytes(data)
            out.append({"file": fname, "url": url, "bytes": len(data), "status": "downloaded"})
        except Exception as exc:
            out.append({"file": fname, "url": url, "error": str(exc), "status": "failed"})
    return {"sources": out}


def main() -> None:
    t0 = time.monotonic()
    result = {
        "stage": "stage0_2_hbefa42_and_berlin_open_data",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "hbefa4_check": discover_hbefa4_classes(),
        "berlin_teu": fetch_berlin_teu_independent(),
        "berlin_fleet": fetch_open_fleet_reference(),
    }
    result["total_elapsed_s"] = round(time.monotonic() - t0, 3)
    out_path = OUT_DIR / "stage0_2_hbefa42_berlin_validation_summary.json"
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"WROTE {out_path}")
    print(json.dumps({
        "hbefa4_verified_count": len(result["hbefa4_check"]["verified_classes"]),
        "hbefa4_failed_count": len(result["hbefa4_check"]["failed_classes"]),
        "teu_downloaded": len([x for x in result["berlin_teu"]["downloaded"] if x.get("status") in ("downloaded", "cached")]),
        "fleet_downloaded": result["berlin_fleet"]["sources"],
    }, indent=2))


if __name__ == "__main__":
    main()
