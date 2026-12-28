#!/usr/bin/env python3
"""Stage 0.1 (v2, zero-git): Acquire InTAS (100% calibrated SUMO city), MOVESTAR (EPA MOVES),
BeST repo, MATSim Leipzig (25pct) & MATSim Los Angeles via direct GitHub tarballs (no git needed),
and run InTAS 1-hour morning-peak SUMO 1.25.0 preflight verification."""
from __future__ import annotations

import json
import shutil
import subprocess
import tarfile
import tempfile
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
        "stdout_tail": p.stdout[-1200:],
        "stderr_tail": p.stderr[-1200:],
    }


def fetch_github_tarball(owner_repo: str, dest: Path) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True)
    marker = dest / ".github_tarball_provenance.json"
    if marker.exists():
        return {"status": "cached", "path": str(dest), "provenance": json.loads(marker.read_text(encoding="utf-8"))}

    url = f"https://api.github.com/repos/{owner_repo}/tarball"
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(dir=str(dest.parent)) as td:
        tgz = Path(td) / "repo.tar.gz"
        p = subprocess.run(
            ["curl", "-fL", "--retry", "3", "--connect-timeout", "20", "-H", "User-Agent: NatureEmissionsStage0", "-o", str(tgz), url],
            capture_output=True,
            text=True,
            timeout=900,
        )
        if p.returncode != 0 or not tgz.exists() or tgz.stat().st_size < 100:
            return {"status": "failed", "owner_repo": owner_repo, "rc": p.returncode, "stderr": p.stderr[-500:]}

        extract_root = Path(td) / "extracted"
        extract_root.mkdir()
        with tarfile.open(tgz, "r:gz") as tf:
            tf.extractall(extract_root)
        subdirs = [x for x in extract_root.iterdir() if x.is_dir()]
        if not subdirs:
            return {"status": "failed", "owner_repo": owner_repo, "error": "empty tarball"}
        top_dir = subdirs[0]
        commit_tag = top_dir.name  # GitHub names top dir <owner>-<repo>-<shortsha>
        if dest.exists():
            shutil.rmtree(dest)
        shutil.move(str(top_dir), str(dest))
        prov = {
            "owner_repo": owner_repo,
            "url": url,
            "tarball_root_name": commit_tag,
            "tarball_bytes": tgz.stat().st_size,
            "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "elapsed_s": round(time.monotonic() - t0, 2),
        }
        marker.write_text(json.dumps(prov, indent=2), encoding="utf-8")
        return {"status": "downloaded", "path": str(dest), "provenance": prov}


def verify_intas(intas_dir: Path) -> dict:
    info: dict = {"status": "not_checked"}
    if not intas_dir.exists():
        return {"status": "missing_dir"}
    cfgs = sorted(intas_dir.rglob("*.sumocfg"))
    nets = sorted(intas_dir.rglob("*.net.xml*"))
    info["sumocfgs"] = [str(p.relative_to(intas_dir)) for p in cfgs[:20]]
    info["nets"] = [str(p.relative_to(intas_dir)) for p in nets[:10]]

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
        root = ET.parse(stat_file).getroot()
        info["smoke_stats"] = {
            tag: dict(root.find(tag).attrib)
            for tag in ("vehicles", "teleports", "safety", "vehicleTripStatistics")
            if root.find(tag) is not None
        }
        info["status"] = "verified_sumo_1_25_0"
    else:
        info["status"] = "smoke_failed"
    return info


def main() -> None:
    t0 = time.monotonic()
    result: dict = {
        "stage": "stage0_1_github_assets_and_intas_v2",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

    repos = [
        ("intas", "silaslobo/InTAS", REPO / "04_simulation_assets" / "sumo" / "intas"),
        ("movestar", "ziranw/MOVESTAR-Fuel-and-Emission-Model", REPO / "04_simulation_assets" / "emissions" / "movestar"),
        ("best_repo", "mosaic-addons/best-scenario", REPO / "04_simulation_assets" / "sumo" / "best_scenario_repo"),
        ("matsim_leipzig", "matsim-scenarios/matsim-leipzig", REPO / "04_simulation_assets" / "matsim" / "matsim-leipzig"),
        ("matsim_la", "matsim-scenarios/matsim-los-angeles", REPO / "04_simulation_assets" / "matsim" / "matsim-los-angeles"),
    ]
    for key, owner_repo, dest in repos:
        print(f"Fetching {owner_repo} -> {dest}", flush=True)
        result[key] = fetch_github_tarball(owner_repo, dest)

    print("Running InTAS 1h morning-peak SUMO 1.25.0 verification...", flush=True)
    result["intas_verification"] = verify_intas(REPO / "04_simulation_assets" / "sumo" / "intas")

    ms_dir = REPO / "04_simulation_assets" / "emissions" / "movestar"
    if ms_dir.exists():
        result["movestar_files"] = sorted(str(p.relative_to(ms_dir)) for p in ms_dir.rglob("*") if p.is_file())[:40]

    result["total_elapsed_s"] = round(time.monotonic() - t0, 2)
    out_path = OUT_DIR / "stage0_1_github_assets_and_intas_v2_summary.json"
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"WROTE {out_path}", flush=True)
    print(json.dumps({
        k: result[k].get("status") for k, _, _ in repos
    } | {
        "intas_smoke": result["intas_verification"].get("status"),
        "intas_stats": result["intas_verification"].get("smoke_stats"),
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
