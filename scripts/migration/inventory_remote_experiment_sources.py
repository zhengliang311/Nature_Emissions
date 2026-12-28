#!/usr/bin/env python3
"""Inventory remote Nature_Emissions experiment sources.

The script is intentionally read-only for source machines. It connects through
SSH, summarizes known project roots, writes local JSON/CSV manifests, and can
upload those manifests to the 311linux central archive.
"""

from __future__ import annotations

import argparse
import base64
import csv
import json
import os
from pathlib import Path
import posixpath
import shlex
import sys
import time
from dataclasses import dataclass
from typing import Any

import paramiko


@dataclass(frozen=True)
class Source:
    label: str
    host: str
    port: int
    user: str
    password_env: str
    os_type: str
    roots: tuple[str, ...]
    notes: str = ""


SOURCES: dict[str, Source] = {
    "cpu1": Source(
        label="cpu1",
        host="<REDACTED_INTERNAL_SSH_HOST>",
        port=22945,
        user="erzhu419",
        password_env="ERZHU_REMOTE_PASSWORD",
        os_type="windows",
        roots=(
            r"F:\migrated_from_C\Users\erzhu419\Nature_Emissions_cpu1_d159583_20260605_115807",
        ),
        notes="Traffic Building CPU1 / jtl110cpu. Old C: path is a junction; use F: migrated path to avoid double-counting.",
    ),
    "gpu1": Source(
        label="gpu1",
        host="<REDACTED_INTERNAL_SSH_HOST>",
        port=22916,
        user="erzhu419",
        password_env="ERZHU_REMOTE_PASSWORD",
        os_type="linux",
        roots=(
            "/home/erzhu419/Nature_Emissions_gpu1_balanced_p100_20260605_153448",
        ),
        notes="Traffic Building GPU1 / jtl110gpu. Path confirmed by project logs.",
    ),
}


UNCONFIRMED_SOURCES = [
    "gpu2",
    "cpu2",
    "node001",
    "node002",
    "node003",
    "node004",
    "node005",
    "node006",
    "node007",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", default=r"E:\papers\Nature_Emissions")
    parser.add_argument(
        "--sources",
        nargs="*",
        default=["cpu1", "gpu1"],
        help="Known sources to inventory. Defaults to cpu1 gpu1.",
    )
    parser.add_argument("--remote-timeout", type=int, default=1800)
    parser.add_argument("--top-limit", type=int, default=120)
    parser.add_argument("--upload-to-311linux", action="store_true")
    parser.add_argument("--central-host", default="<REDACTED_INTERNAL_SSH_HOST>")
    parser.add_argument("--central-port", type=int, default=24856)
    parser.add_argument("--central-user", default="zhengliang")
    parser.add_argument("--central-password-env", default="JTL311_PASSWORD")
    parser.add_argument(
        "--central-root",
        default="/home/zhengliang/Nature_Emissions_Central",
    )
    return parser.parse_args()


def connect(
    host: str, port: int, user: str, password_env: str, timeout: int = 30
) -> paramiko.SSHClient:
    password = os.environ.get(password_env)
    if not password:
        raise RuntimeError(f"Missing password env var: {password_env}")
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        host,
        port=port,
        username=user,
        password=password,
        timeout=timeout,
        banner_timeout=timeout,
        auth_timeout=timeout,
    )
    return client


def run_remote(client: paramiko.SSHClient, command: str, timeout: int) -> str:
    stdin, stdout, stderr = client.exec_command(command, timeout=timeout)
    out = stdout.read().decode(errors="replace")
    err = stderr.read().decode(errors="replace")
    rc = stdout.channel.recv_exit_status()
    if rc != 0:
        raise RuntimeError(
            f"remote command failed rc={rc}\nCOMMAND={command}\nSTDOUT={out}\nSTDERR={err}"
        )
    return out


def windows_inventory_command(roots: tuple[str, ...], top_limit: int) -> str:
    roots_literal = "@(" + ",".join(json.dumps(root) for root in roots) + ")"
    script = rf"""
$ErrorActionPreference = "SilentlyContinue"
$roots = {roots_literal}
$topLimit = {top_limit}

function Get-TreeStats($path) {{
    $measure = Get-ChildItem -LiteralPath $path -Recurse -File -Force -ErrorAction SilentlyContinue |
        Measure-Object -Property Length -Sum
    $bytes = 0
    if ($null -ne $measure.Sum) {{ $bytes = [Int64]$measure.Sum }}
    [PSCustomObject]@{{
        files = [Int64]$measure.Count
        bytes = [Int64]$bytes
    }}
}}

$rows = @()
foreach ($root in $roots) {{
    $exists = Test-Path -LiteralPath $root
    $rootStats = $null
    $runDirs = @()
    if ($exists) {{
        $rootStats = Get-TreeStats $root
        $runsRoot = Join-Path $root "05_experiment_runs"
        if (Test-Path -LiteralPath $runsRoot) {{
            $runDirs = Get-ChildItem -LiteralPath $runsRoot -Directory -Force -ErrorAction SilentlyContinue |
                ForEach-Object {{
                    $stats = Get-TreeStats $_.FullName
                    [PSCustomObject]@{{
                        name = $_.Name
                        path = $_.FullName
                        files = $stats.files
                        bytes = $stats.bytes
                    }}
                }} |
                Sort-Object -Property bytes -Descending |
                Select-Object -First $topLimit
        }}
    }}
    $rows += [PSCustomObject]@{{
        root_path = $root
        exists = [bool]$exists
        root_stats = $rootStats
        run_dirs = $runDirs
    }}
}}

$rows | ConvertTo-Json -Depth 8 -Compress
"""
    encoded = base64.b64encode(script.encode("utf-16le")).decode("ascii")
    return f"powershell -NoProfile -ExecutionPolicy Bypass -EncodedCommand {encoded}"


def linux_inventory_command(roots: tuple[str, ...], top_limit: int) -> str:
    payload = {
        "roots": roots,
        "top_limit": top_limit,
    }
    code = r"""
import json
import os
import sys

payload = json.loads(sys.argv[1])

def tree_stats(path):
    files = 0
    bytes_total = 0
    for base, dirs, names in os.walk(path):
        dirs[:] = [d for d in dirs if d not in {'.git'}]
        for name in names:
            p = os.path.join(base, name)
            try:
                st = os.stat(p)
            except OSError:
                continue
            if os.path.isfile(p):
                files += 1
                bytes_total += st.st_size
    return {"files": files, "bytes": bytes_total}

rows = []
for root in payload["roots"]:
    exists = os.path.exists(root)
    root_stats = tree_stats(root) if exists else None
    run_dirs = []
    runs_root = os.path.join(root, "05_experiment_runs")
    if os.path.isdir(runs_root):
        for name in os.listdir(runs_root):
            p = os.path.join(runs_root, name)
            if not os.path.isdir(p):
                continue
            stats = tree_stats(p)
            run_dirs.append({
                "name": name,
                "path": p,
                "files": stats["files"],
                "bytes": stats["bytes"],
            })
        run_dirs.sort(key=lambda row: row["bytes"], reverse=True)
        run_dirs = run_dirs[:payload["top_limit"]]
    rows.append({
        "root_path": root,
        "exists": bool(exists),
        "root_stats": root_stats,
        "run_dirs": run_dirs,
    })
print(json.dumps(rows, separators=(",", ":")))
"""
    return "python3 -c " + shlex.quote(code) + " " + shlex.quote(json.dumps(payload))


def inventory_source(source: Source, timeout: int, top_limit: int) -> dict[str, Any]:
    started = time.time()
    row: dict[str, Any] = {
        "label": source.label,
        "host": source.host,
        "port": source.port,
        "user": source.user,
        "os_type": source.os_type,
        "status": "unknown",
        "notes": source.notes,
        "roots": [],
    }
    try:
        client = connect(source.host, source.port, source.user, source.password_env)
        try:
            if source.os_type == "windows":
                command = windows_inventory_command(source.roots, top_limit)
            elif source.os_type == "linux":
                command = linux_inventory_command(source.roots, top_limit)
            else:
                raise ValueError(f"unsupported os_type: {source.os_type}")
            out = run_remote(client, command, timeout=timeout)
        finally:
            client.close()
        parsed = json.loads(out)
        if isinstance(parsed, dict):
            roots = [parsed]
        elif isinstance(parsed, list):
            roots = parsed
        else:
            raise TypeError(f"unexpected inventory JSON type: {type(parsed).__name__}")
        for root in roots:
            run_dirs = root.get("run_dirs") or []
            if isinstance(run_dirs, dict):
                root["run_dirs"] = [run_dirs]
        row["roots"] = roots
        row["status"] = "inventoried"
    except Exception as exc:  # keep all source statuses in one report
        row["status"] = "inventory_failed"
        row["error"] = str(exc)
    row["elapsed_sec"] = round(time.time() - started, 3)
    return row


def flatten_rows(report: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for source in report["sources"]:
        if source["status"] != "inventoried":
            rows.append(
                {
                    "source_label": source["label"],
                    "status": source["status"],
                    "host": source.get("host", ""),
                    "port": source.get("port", ""),
                    "root_path": "",
                    "root_exists": "",
                    "root_files": "",
                    "root_bytes": "",
                    "run_dir": "",
                    "run_files": "",
                    "run_bytes": "",
                    "notes": source.get("error", source.get("notes", "")),
                }
            )
            continue
        for root in source["roots"]:
            stats = root.get("root_stats") or {}
            run_dirs = root.get("run_dirs") or []
            if not run_dirs:
                rows.append(
                    {
                        "source_label": source["label"],
                        "status": source["status"],
                        "host": source["host"],
                        "port": source["port"],
                        "root_path": root.get("root_path", ""),
                        "root_exists": root.get("exists", ""),
                        "root_files": stats.get("files", ""),
                        "root_bytes": stats.get("bytes", ""),
                        "run_dir": "",
                        "run_files": "",
                        "run_bytes": "",
                        "notes": source.get("notes", ""),
                    }
                )
            for run_dir in run_dirs:
                rows.append(
                    {
                        "source_label": source["label"],
                        "status": source["status"],
                        "host": source["host"],
                        "port": source["port"],
                        "root_path": root.get("root_path", ""),
                        "root_exists": root.get("exists", ""),
                        "root_files": stats.get("files", ""),
                        "root_bytes": stats.get("bytes", ""),
                        "run_dir": run_dir.get("name", ""),
                        "run_files": run_dir.get("files", ""),
                        "run_bytes": run_dir.get("bytes", ""),
                        "notes": source.get("notes", ""),
                    }
                )
    for label in report["unconfirmed_sources"]:
        rows.append(
            {
                "source_label": label,
                "status": "needs_connection_info",
                "host": "",
                "port": "",
                "root_path": "",
                "root_exists": "",
                "root_files": "",
                "root_bytes": "",
                "run_dir": "",
                "run_files": "",
                "run_bytes": "",
                "notes": "No confirmed host/port/path in current project records.",
            }
        )
    return rows


def write_reports(project_root: Path, report: dict[str, Any]) -> tuple[Path, Path]:
    out_dir = project_root / "99_archive" / "migration_311linux"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    json_path = out_dir / f"remote_source_inventory_{stamp}.json"
    csv_path = out_dir / f"remote_source_inventory_{stamp}.csv"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    rows = flatten_rows(report)
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "source_label",
                "status",
                "host",
                "port",
                "root_path",
                "root_exists",
                "root_files",
                "root_bytes",
                "run_dir",
                "run_files",
                "run_bytes",
                "notes",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
    return json_path, csv_path


def upload_to_311linux(args: argparse.Namespace, paths: tuple[Path, Path]) -> None:
    client = connect(
        args.central_host,
        args.central_port,
        args.central_user,
        args.central_password_env,
    )
    sftp = client.open_sftp()
    remote_dir = posixpath.join(args.central_root, "manifests", "remote_inventory")
    try:
        client.exec_command(f"mkdir -p {shlex.quote(remote_dir)}")[1].channel.recv_exit_status()
        for path in paths:
            sftp.put(str(path), posixpath.join(remote_dir, path.name))
    finally:
        sftp.close()
        client.close()


def main() -> int:
    args = parse_args()
    project_root = Path(args.project_root).resolve()
    selected = []
    for label in args.sources:
        if label not in SOURCES:
            raise SystemExit(f"Unknown configured source: {label}")
        selected.append(SOURCES[label])

    report = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "purpose": "Remote source inventory before pulling raw experiment outputs to 311linux.",
        "sources": [],
        "unconfirmed_sources": UNCONFIRMED_SOURCES,
    }
    for source in selected:
        print(f"inventorying {source.label} ({source.host}:{source.port})", flush=True)
        source_report = inventory_source(source, args.remote_timeout, args.top_limit)
        report["sources"].append(source_report)
        print(
            f"{source.label}: status={source_report['status']} "
            f"elapsed={source_report['elapsed_sec']}s",
            flush=True,
        )

    json_path, csv_path = write_reports(project_root, report)
    print(f"json_report={json_path}", flush=True)
    print(f"csv_report={csv_path}", flush=True)
    if args.upload_to_311linux:
        upload_to_311linux(args, (json_path, csv_path))
        print("uploaded_to_311linux=true", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
