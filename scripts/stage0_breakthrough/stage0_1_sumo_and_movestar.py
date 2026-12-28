#!/usr/bin/env python3
"""Stage 0.1: Acquire open-source InTAS (100% calibrated SUMO city), MOVESTAR (EPA MOVES),
and BeST full Berlin metadata/files; run InTAS SUMO 1.25.0 preflight verification."""
from __future__ import annotations

import json
import os
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
SUMO_BIN = Path("/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/bin/sumo")
OUT_DIR = REPO / "05_experiment_runs" / "stage0_breakthrough_20261204"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def run_cmd(cmd: list[str], cwd: Path | None = None, timeout: int = 1800) -> dict:
    t0 = time.monotonic()
    p = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return {
        "cmd": cmd,
        "returncode": p.returncode,
        "elapsed_s": round(time.monotonic() - t0, 3),
        "stdout_tail": p.stdout[-1500:],
        "stderr_tail": p.stderr[-1500:],
    }


def git_clone_or_status(url: str, dest: Path) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if (dest / ".git").exists():
        rev = run_cmd(["git", "-C", str(dest), "rev-parse", "HEAD"])
        return {"status": "already_present", "path": str(dest), "head": rev["stdout_tail"].strip()}
    res = run_cmd(["git", "clone", "--depth", "1", url, str(dest)], timeout=900)
    head = ""
    if res["returncode"] == 0:
        rev = run_cmd(["git", "-C", str(dest), "rev-parse", "HEAD"])
        head = rev["stdout_tail"].strip()
    return {"status": "cloned" if res["returncode"] == 0 else "failed", "path": str(dest), "head": head, "detail": res}


def verify_intas(intas_dir: Path) -> dict:
    info: dict = {"status": "not_checked"}
    if not intas_dir.exists():
        return {"status": "missing_dir"}
    cfgs = sorted(intas_dir.rglob("*.sumocfg"))
    nets = sorted(intas_dir.rglob("*.net.xml*"))
    info["sumocfgs"] = [str(p.relative_to(intas_dir)) for p in cfgs[:20]]
    info["nets"] = [str(p.relative_to(intas_dir)) for p in nets[:10]]

    # Find default/main InTAS sumocfg
    preferred = None
    for c in cfgs:
        if "default" in c.name.lower() or "intas" in c.name.lower():
            preferred = c
            break
    if preferred is None and cfgs:
        preferred = cfgs[0]
    if preferred is None:
        return {**info, "status": "no_sumocfg_found"}

    info["selected_cfg"] = str(preferred.relative_to(intas_dir))
    smoke_dir = OUT_DIR / "intas_smoke_1h"
    smoke_dir.mkdir(parents=True, exist_ok=True)
    stat_file = smoke_dir / "statistics.xml"
    summary_file = smoke_dir / "summary.xml"

    # Run a 1-hour morning-peak smoke (25200..28800 s = 07:00..08:00) without modifying source
    cmd = [
        str(SUMO_BIN),
        "-c", str(preferred),
        "--begin", "25200",
        "--end", "28800",
        "--statistic-output", str(stat_file),
        "--summary-output", str(summary_file),
        "--no-step-log", "true",
        "--seed", "1001",
    ]
    res = run_cmd(cmd, cwd=preferred.parent, timeout=900)
    info["smoke_run"] = res
    if res["returncode"] == 0 and stat_file.exists():
        try:
            root = ET.parse(stat_file).getroot()
            veh = root.find("vehicles")
            tele = root.find("teleports")
            safe = root.find("safety")
            vts = root.find("vehicleTripStatistics")
            info["smoke_stats"] = {
                "vehicles": dict(veh.attrib) if veh is not None else {},
                "teleports": dict(tele.attrib) if tele is not None else {},
                "safety": dict(safe.attrib) if safe is not None else {},
                "trip_stats": dict(vts.attrib) if vts is not None else {},
            }
            info["status"] = "verified_sumo_1_25_0"
        except Exception as exc:
            info["status"] = f"stats_parse_error: {exc}"
    else:
        info["status"] = "smoke_failed"
    return info


def verify_movestar(ms_dir: Path) -> dict:
    if not ms_dir.exists():
        return {"status": "missing_dir"}
    py_files = sorted(str(p.relative_to(ms_dir)) for p in ms_dir.rglob("*.py"))[:30]
    all_files = sorted(str(p.relative_to(ms_dir)) for p in ms_dir.iterdir())[:30]
    return {"status": "cloned", "top_level": all_files, "py_files": py_files}


def main() -> None:
    t0 = time.monotonic()
    result = {
        "stage": "stage0_1_sumo_and_movestar",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sumo_binary": str(SUMO_BIN),
    }

    intas_dir = REPO / "04_simulation_assets" / "sumo" / "intas"
    movestar_dir = REPO / "04_simulation_assets" / "emissions" / "movestar"
    best_repo_dir = REPO / "04_simulation_assets" / "sumo" / "best_scenario_repo"

    result["intas_clone"] = git_clone_or_status("https://github.com/silaslobo/InTAS.git", intas_dir)
    result["movestar_clone"] = git_clone_or_status("https://github.com/ziranw/MOVESTAR-Fuel-and-Emission-Model.git", movestar_dir)
    result["best_clone"] = git_clone_or_status("https://github.com/mosaic-addons/best-scenario.git", best_repo_dir)

    result["intas_verification"] = verify_intas(intas_dir)
    result["movestar_inspection"] = verify_movestar(movestar_dir)

    # Check if BeST downloader script exists and inspect its URLs without blindly overwriting
    dl_script = best_repo_dir / "download_best_scenario.py"
    if dl_script.exists():
        result["best_downloader_preview"] = dl_script.read_text(encoding="utf-8", errors="ignore")[:2500]

    result["total_elapsed_s"] = round(time.monotonic() - t0, 3)
    out_path = OUT_DIR / "stage0_1_sumo_movestar_summary.json"
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"WROTE {out_path}")
    print(json.dumps({
        "intas_status": result["intas_verification"].get("status"),
        "intas_elapsed_s": result["intas_verification"].get("smoke_run", {}).get("elapsed_s"),
        "movestar_py_count": len(result["movestar_inspection"].get("py_files", [])),
        "best_cloned": result["best_clone"].get("status"),
    }, indent=2))


if __name__ == "__main__":
    main()
