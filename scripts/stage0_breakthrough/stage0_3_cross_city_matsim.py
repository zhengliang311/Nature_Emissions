#!/usr/bin/env python3
"""Stage 0.3: Acquire Open Berlin v6.4 10pct calibrated reference inputs from VSP public SVN
and clone open MATSim cross-city scenarios (Leipzig 25pct & Los Angeles) for multi-city validation."""
from __future__ import annotations

import json
import re
import subprocess
import time
import urllib.request
from pathlib import Path

REPO = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
OUT_DIR = REPO / "05_experiment_runs" / "stage0_breakthrough_20261204"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def run_cmd(cmd: list[str], timeout: int = 900) -> dict:
    t0 = time.monotonic()
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return {
        "cmd": cmd,
        "returncode": p.returncode,
        "elapsed_s": round(time.monotonic() - t0, 3),
        "stdout_tail": p.stdout[-1000:],
        "stderr_tail": p.stderr[-1000:],
    }


def git_clone_or_status(url: str, dest: Path) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if (dest / ".git").exists():
        rev = run_cmd(["git", "-C", str(dest), "rev-parse", "HEAD"])
        return {"status": "already_present", "path": str(dest), "head": rev["stdout_tail"].strip()}
    res = run_cmd(["git", "clone", "--depth", "1", url, str(dest)], timeout=900)
    head = ""
    if res["returncode"] == 0:
        head = run_cmd(["git", "-C", str(dest), "rev-parse", "HEAD"])["stdout_tail"].strip()
    return {"status": "cloned" if res["returncode"] == 0 else "failed", "path": str(dest), "head": head, "detail": res}


def list_svn_dir(url: str) -> list[str]:
    html = urllib.request.urlopen(url, timeout=20).read().decode("utf-8", errors="ignore")
    links = re.findall(r'href="([^"]+)"', html)
    return [l for l in links if l not in ("../",) and not l.startswith("http") and not l.startswith("/")]


def download_file(url: str, dest: Path) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return {"file": dest.name, "bytes": dest.stat().st_size, "status": "cached"}
    t0 = time.monotonic()
    try:
        # Use curl -fL for reliable large-file download with retries
        p = subprocess.run(
            ["curl", "-fL", "--retry", "3", "--connect-timeout", "20", "-o", str(dest), url],
            capture_output=True,
            text=True,
            timeout=1800,
        )
        if p.returncode == 0 and dest.exists():
            return {"file": dest.name, "bytes": dest.stat().st_size, "elapsed_s": round(time.monotonic() - t0, 2), "status": "downloaded"}
        return {"file": dest.name, "status": "failed", "stderr": p.stderr[-400:]}
    except Exception as exc:
        return {"file": dest.name, "status": "failed", "error": str(exc)}


def main() -> None:
    t0 = time.monotonic()
    result: dict = {
        "stage": "stage0_3_cross_city_matsim",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

    # 1. Inspect Berlin v6.4 10pct calibrated output directory on VSP public SVN
    base_10pct = "https://svn.vsp.tu-berlin.de/repos/public-svn/matsim/scenarios/countries/de/berlin/berlin-v6.4/output/berlin-v6.4-10pct/"
    base_input = "https://svn.vsp.tu-berlin.de/repos/public-svn/matsim/scenarios/countries/de/berlin/berlin-v6.4/input/"
    dest_10pct = REPO / "04_simulation_assets" / "matsim" / "open_berlin" / "v6p4_10pct"
    try:
        files_10pct = list_svn_dir(base_10pct)
        result["berlin_10pct_available"] = files_10pct
    except Exception as exc:
        files_10pct = []
        result["berlin_10pct_list_error"] = str(exc)

    # Download core calibrated 10pct config/plans/network/facilities/transit/vehicles/counts (skip massive events/trips if unneeded initially)
    want_suffixes = (
        "output_config.xml",
        "output_config_reduced.xml",
        "output_plans.xml.gz",
        "output_network.xml.gz",
        "output_facilities.xml.gz",
        "output_transitSchedule.xml.gz",
        "output_transitVehicles.xml.gz",
        "output_vehicles.xml.gz",
        "modestats.csv",
        "scorestats.csv",
    )
    downloads = []
    for f in files_10pct:
        if any(f.endswith(sfx) for sfx in want_suffixes):
            downloads.append(download_file(base_10pct + f, dest_10pct / f))
    # Also fetch 3pct plans + counts-vmz for fast medium-density intermediate sweeps
    downloads.append(download_file(base_input + "berlin-v6.4-counts-vmz.xml.gz", dest_10pct / "berlin-v6.4-counts-vmz.xml.gz"))
    downloads.append(download_file(base_input + "berlin-v6.4-3pct.plans.xml.gz", dest_10pct / "berlin-v6.4-3pct.plans.xml.gz"))
    result["berlin_10pct_downloads"] = downloads

    # 2. Clone Leipzig (25pct) & Los Angeles (car-dependent US city) MATSim scenarios
    leipzig_dir = REPO / "04_simulation_assets" / "matsim" / "matsim-leipzig"
    la_dir = REPO / "04_simulation_assets" / "matsim" / "matsim-los-angeles"
    result["leipzig_clone"] = git_clone_or_status("https://github.com/matsim-scenarios/matsim-leipzig.git", leipzig_dir)
    result["la_clone"] = git_clone_or_status("https://github.com/matsim-scenarios/matsim-los-angeles.git", la_dir)

    # Inspect public SVN directories for Leipzig and Los Angeles
    for name, svn_url in [
        ("leipzig_svn", "https://svn.vsp.tu-berlin.de/repos/public-svn/matsim/scenarios/countries/de/leipzig/"),
        ("la_svn", "https://svn.vsp.tu-berlin.de/repos/public-svn/matsim/scenarios/countries/us/los-angeles/"),
    ]:
        try:
            result[name] = list_svn_dir(svn_url)
        except Exception as exc:
            result[name] = {"error": str(exc)}

    result["total_elapsed_s"] = round(time.monotonic() - t0, 3)
    out_path = OUT_DIR / "stage0_3_cross_city_matsim_summary.json"
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"WROTE {out_path}")
    print(json.dumps({
        "berlin_10pct_ok": len([d for d in downloads if d.get("status") in ("downloaded", "cached")]),
        "berlin_10pct_fail": len([d for d in downloads if d.get("status") == "failed"]),
        "leipzig": result["leipzig_clone"].get("status"),
        "la": result["la_clone"].get("status"),
        "leipzig_svn": result.get("leipzig_svn"),
        "la_svn": result.get("la_svn"),
    }, indent=2))


if __name__ == "__main__":
    main()
