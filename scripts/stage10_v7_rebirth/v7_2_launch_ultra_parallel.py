#!/usr/bin/env python3
"""Local Scheduleurm Ultra-Parallel Shard Launcher for Stage V7-2 / V7-4 HPC Manifests.

Submits a manifest in many small, cluster-friendly 4-core (or configurable) shards across
all healthy Linux HPC nodes (node001,node002,node003,node004,node006,node007) with
--skip-launch-staging (NFS pre-provisioned) — NEVER touches cpu1/cpu2 and NEVER disturbs
existing tasks.
"""
from __future__ import annotations

import argparse
import subprocess
import sys

SCHED = r"C:\Users\Liang\Documents\Codex\tools\scheduleurm\scheduleurm.cmd"
HPC_PY = "/home/zhengliang01/scheduleurm_work/Nature_Emissions_runtime_20261015/python/bin/python"
HPC_RUNNER = "/home/zhengliang01/scheduleurm_work/Nature_Emissions_stage7/scripts/stage10_v7_rebirth/v7_2_complete_mfd_runner.py"
HPC_CWD = "/home/zhengliang01/scheduleurm_work/Nature_Emissions_stage7"
MANI_ROOT = "/home/zhengliang01/scheduleurm_work/Nature_Emissions_stage7/05_experiment_runs/stage10_v7_rebirth/manifests"
ALLOWED_NODES = ["node001", "node002", "node003", "node004", "node005", "node006", "node007"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True, help="Filename inside manifests/, e.g. panelA_berlin32_fast.jsonl")
    ap.add_argument("--tag", required=True, help="Short tag, e.g. panelA_fast")
    ap.add_argument("--total", type=int, required=True, help="Total lines in manifest")
    ap.add_argument("--chunk", type=int, default=40, help="Jobs per shard")
    ap.add_argument("--cpu", type=int, default=4, help="CPU cores per shard")
    ap.add_argument("--workers", type=int, default=4, help="Parallel workers inside shard")
    ap.add_argument("--ram-mb", type=int, default=8192)
    ap.add_argument("--priority", default="normal", choices=["low", "normal", "high"])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    mani_path = f"{MANI_ROOT}/{args.manifest}"
    shards = []
    for s in range(0, args.total, args.chunk):
        e = min(args.total, s + args.chunk)
        shards.append((s, e))

    print(f"Launching {args.manifest}: {args.total} jobs -> {len(shards)} shards (chunk={args.chunk}, cpu={args.cpu}, workers={args.workers})", flush=True)
    for idx, (s, e) in enumerate(shards):
        remote_cmd = f"{HPC_PY} {HPC_RUNNER} --manifest {mani_path} --start {s} --end {e} --workers {args.workers}"
        cmd = [
            SCHED, "submit",
            "--project", "Nature_Emissions_stage7",
            "--signature", f"NatureEmissions_V7/{args.tag}_sh{idx:03d}",
            "--description", f"V7-2 {args.tag} shard {idx+1:02d}/{len(shards):02d} [{s}:{e})",
            "--cwd", HPC_CWD,
            "--cpu", str(args.cpu),
            "--ram-mb", str(args.ram_mb),
            "--vram", "0",
            "--priority", args.priority,
            "--skip-launch-staging",
        ]
        for nd in ALLOWED_NODES:
            cmd.extend(["--allowed-node", nd])
        cmd.extend(["--cmd", remote_cmd])
        if args.dry_run:
            print(f"  [DRY] shard {idx+1}/{len(shards)} [{s}:{e})", flush=True)
            continue
        p = subprocess.run(cmd, capture_output=True, text=True)
        out_line = (p.stdout.strip() or p.stderr.strip()).splitlines()[0] if (p.stdout.strip() or p.stderr.strip()) else f"rc={p.returncode}"
        print(f"  [{idx+1:02d}/{len(shards):02d}] [{s:4d}:{e:4d}) -> {out_line}", flush=True)
        if p.returncode != 0:
            print("    STDERR:", p.stderr.strip(), file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
