#!/usr/bin/env python3
"""Stage 0.4: Download full Berlin BeST v2 SUMO scenario (2.2M trips, 89% GTFS buses,
Mitte/Charlottenburg/Reinickendorf cutouts) directly to 311linux and verify Mitte morning-peak smoke."""
from __future__ import annotations

import json
import subprocess
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

REPO = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
SUMO_BIN = Path("/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/bin/sumo")
DEST_DIR = REPO / "04_simulation_assets" / "sumo" / "berlin_best_full"
OUT_DIR = REPO / "05_experiment_runs" / "stage0_breakthrough_20261204"
OUT_DIR.mkdir(parents=True, exist_ok=True)
DEST_DIR.mkdir(parents=True, exist_ok=True)

BEST_URL = "https://www.dcaiti.tu-berlin.de/research/simulation/downloads/get/best-scenario-v2.zip"


def main() -> None:
    t0 = time.monotonic()
    result: dict = {
        "stage": "stage0_4_best_full",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "url": BEST_URL,
    }

    berlin_rou = DEST_DIR / "berlin.rou.gz"
    if not berlin_rou.exists():
        # Check nested directory if zip extracts with subdir
        nested = list(DEST_DIR.rglob("berlin.rou.gz"))
        if nested:
            berlin_rou = nested[0]

    if berlin_rou.exists() and berlin_rou.stat().st_size > 100_000_000:
        result["download"] = {"status": "cached", "berlin_rou": str(berlin_rou), "bytes": berlin_rou.stat().st_size}
    else:
        zip_path = DEST_DIR / "best-scenario-v2.zip"
        p = subprocess.run(
            ["curl", "-fL", "--retry", "3", "--connect-timeout", "20", "-o", str(zip_path), BEST_URL],
            capture_output=True,
            text=True,
            timeout=1800,
        )
        if p.returncode == 0 and zip_path.exists():
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(DEST_DIR)
            zip_path.unlink(missing_ok=True)
            result["download"] = {"status": "downloaded_and_extracted", "elapsed_s": round(time.monotonic() - t0, 2)}
        else:
            result["download"] = {"status": "failed", "returncode": p.returncode, "stderr": p.stderr[-500:]}

    files = sorted(
        [(str(p.relative_to(DEST_DIR)), p.stat().st_size) for p in DEST_DIR.rglob("*") if p.is_file()],
        key=lambda x: -x[1],
    )
    result["files_top25"] = [{"path": p, "bytes": b} for p, b in files[:25]]

    # Quick 1-hour morning-peak smoke on Berlin-Mitte full 100%-scale BeST (already local in berlin_mitte_best too)
    mitte_dir = REPO / "04_simulation_assets" / "sumo" / "berlin_mitte_best"
    mitte_cfg = mitte_dir / "berlin-mitte.local.sumocfg"
    if mitte_cfg.exists():
        smoke_dir = OUT_DIR / "berlin_mitte_best_smoke_1h"
        smoke_dir.mkdir(parents=True, exist_ok=True)
        stat_file = smoke_dir / "statistics.xml"
        t1 = time.monotonic()
        p = subprocess.run(
            [
                str(SUMO_BIN),
                "-c", str(mitte_cfg),
                "--begin", "25200",
                "--end", "28800",
                "--statistic-output", str(stat_file),
                "--no-step-log", "true",
                "--seed", "1001",
            ],
            cwd=str(mitte_dir),
            capture_output=True,
            text=True,
            timeout=900,
        )
        smoke: dict = {"returncode": p.returncode, "elapsed_s": round(time.monotonic() - t1, 2)}
        if p.returncode == 0 and stat_file.exists():
            root = ET.parse(stat_file).getroot()
            for tag in ("vehicles", "teleports", "safety", "vehicleTripStatistics"):
                el = root.find(tag)
                if el is not None:
                    smoke[tag] = dict(el.attrib)
        else:
            smoke["stderr_tail"] = p.stderr[-1000:]
        result["mitte_100pct_smoke_1h"] = smoke

    result["total_elapsed_s"] = round(time.monotonic() - t0, 2)
    out_path = OUT_DIR / "stage0_4_best_full_summary.json"
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"WROTE {out_path}")
    print(json.dumps({"download": result["download"], "mitte_smoke_rc": result.get("mitte_100pct_smoke_1h", {}).get("returncode")}, indent=2))


if __name__ == "__main__":
    main()
