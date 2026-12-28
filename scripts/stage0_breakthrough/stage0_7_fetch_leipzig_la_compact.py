#!/usr/bin/env python3
"""Stage 0.7: Resumable download of compact cross-city MATSim scenarios from VSP Public SVN:
  - Los Angeles WSC-reduced v1.1 (1pct car-dependent US city) + v1.1-1pct output modestats/config
  - Leipzig v1.3 (1pct medium European city + network-with-pt + transit)
"""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

REPO = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
OUT_DIR = REPO / "05_experiment_runs" / "stage0_breakthrough_20261204"


def download_resumable(url: str, dest: Path, timeout: int = 2400) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    p = subprocess.run(
        ["curl", "-fL", "-C", "-", "--retry", "5", "--connect-timeout", "20", "-o", str(dest), url],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    ok = (p.returncode == 0 and dest.exists() and dest.stat().st_size > 100)
    return {
        "file": dest.name,
        "status": "ok" if ok else "failed",
        "bytes": dest.stat().st_size if dest.exists() else 0,
        "elapsed_s": round(time.monotonic() - t0, 2),
        "rc": p.returncode,
    }


def main() -> None:
    t0 = time.monotonic()
    la_in = "https://svn.vsp.tu-berlin.de/repos/public-svn/matsim/scenarios/countries/us/los-angeles/los-angeles-v1.0/input/"
    la_out = "https://svn.vsp.tu-berlin.de/repos/public-svn/matsim/scenarios/countries/us/los-angeles/los-angeles-v1.0/output/los-angeles-v1.1-1pct/"
    lpz_in = "https://svn.vsp.tu-berlin.de/repos/public-svn/matsim/scenarios/countries/de/leipzig/leipzig-v1.3/input/"

    la_dir = REPO / "04_simulation_assets" / "matsim" / "los_angeles_v1"
    lpz_dir = REPO / "04_simulation_assets" / "matsim" / "leipzig_v1p3"

    targets = [
        # Compact LA Westside Corridor (WSC-reduced 1pct, fast download & fast MATSim!)
        (la_in + "WSC-reduced-v1.1-network_2020-05-07.xml.gz", la_dir / "input" / "WSC-reduced-v1.1-network_2020-05-07.xml.gz"),
        (la_in + "WSC-reduced-v1.1-population-1pct_2020-05-07.xml.gz", la_dir / "input" / "WSC-reduced-v1.1-population-1pct_2020-05-07.xml.gz"),
        (la_in + "los-angeles-v1.0-counts_2019-12-05.xml.gz", la_dir / "input" / "los-angeles-v1.0-counts_2019-12-05.xml.gz"),
        (la_in + "los-angeles-v1.0-mode-vehicle-types_2019-12-05.xml", la_dir / "input" / "los-angeles-v1.0-mode-vehicle-types_2019-12-05.xml"),
        (la_in + "los-angeles-v1.0-transitSchedule_2019-12-18.xml.gz", la_dir / "input" / "los-angeles-v1.0-transitSchedule_2019-12-18.xml.gz"),
        (la_in + "los-angeles-v1.0-transitVehicles_2019-11-19.xml.gz", la_dir / "input" / "los-angeles-v1.0-transitVehicles_2019-11-19.xml.gz"),
        # Compact Leipzig v1.3 1pct
        (lpz_in + "leipzig-v1.3-1pct.plans-initial.xml.gz", lpz_dir / "input" / "leipzig-v1.3-1pct.plans-initial.xml.gz"),
        (lpz_in + "leipzig-v1.3-network-with-pt.xml.gz", lpz_dir / "input" / "leipzig-v1.3-network-with-pt.xml.gz"),
        (lpz_in + "leipzig-v1.3-transitSchedule.xml.gz", lpz_dir / "input" / "leipzig-v1.3-transitSchedule.xml.gz"),
        (lpz_in + "leipzig-v1.3-transitVehicles.xml.gz", lpz_dir / "input" / "leipzig-v1.3-transitVehicles.xml.gz"),
        (lpz_in + "leipzig-v1.3-vehicle-types.xml", lpz_dir / "input" / "leipzig-v1.3-vehicle-types.xml"),
    ]
    results = []
    for url, dest in targets:
        print(f"Fetching {dest.name}...", flush=True)
        r = download_resumable(url, dest)
        print(f"  -> {r}", flush=True)
        results.append(r)

    summary = {
        "stage": "stage0_7_compact_cross_city_matsim",
        "elapsed_s": round(time.monotonic() - t0, 2),
        "n_ok": sum(1 for r in results if r["status"] == "ok"),
        "n_total": len(results),
        "downloads": results,
    }
    out = OUT_DIR / "stage0_7_compact_cross_city_matsim_summary.json"
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"WROTE {out}", flush=True)


if __name__ == "__main__":
    main()
