#!/usr/bin/env python3
"""Fast count/byte verification for 311linux experiment archives.

The original verifier walks remote directories through SFTP, which is robust
but slow for many directories.  This variant computes remote file counts and
byte sums on 311linux with `find`, then compares them to local filesystem stats.
It is intended for post-transfer checks before replacing local raw outputs with
archive pointer files.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import posixpath
import shlex
import sys
import time

import paramiko


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", default=r"E:\papers\Nature_Emissions")
    parser.add_argument("--host", default="<REDACTED_INTERNAL_SSH_HOST>")
    parser.add_argument("--port", type=int, default=24856)
    parser.add_argument("--user", default="zhengliang")
    parser.add_argument("--password-env", default="JTL311_PASSWORD")
    parser.add_argument(
        "--central-root",
        default="/home/zhengliang/Nature_Emissions_Central",
    )
    parser.add_argument("--dirs", nargs="+", required=True)
    return parser.parse_args()


def connect(args: argparse.Namespace) -> paramiko.SSHClient:
    password = os.environ.get(args.password_env)
    if not password:
        raise SystemExit(
            f"Missing password. Set environment variable {args.password_env} before running."
        )
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        args.host,
        port=args.port,
        username=args.user,
        password=password,
        timeout=30,
        banner_timeout=30,
        auth_timeout=30,
    )
    transport = client.get_transport()
    if transport is not None:
        transport.set_keepalive(30)
    return client


def local_stats(root: Path) -> dict[str, int]:
    files = 0
    bytes_total = 0
    for path in root.rglob("*"):
        if path.is_file():
            files += 1
            bytes_total += path.stat().st_size
    return {"files": files, "bytes": bytes_total}


def remote_stats(client: paramiko.SSHClient, root: str) -> dict[str, int] | None:
    # Use null-delimited filenames and wc/du-like aggregation from find.  The
    # awk stage only sees file sizes, so it is insensitive to spaces in names.
    cmd = (
        "if [ ! -d "
        + shlex.quote(root)
        + " ]; then echo MISSING; exit 0; fi; "
        + "find "
        + shlex.quote(root)
        + " -type f -printf '%s\\n' | "
        + "awk 'BEGIN{c=0;s=0}{c+=1;s+=$1} END{printf \"%d %d\\n\", c, s}'"
    )
    stdin, stdout, stderr = client.exec_command(cmd, timeout=1800)
    out = stdout.read().decode(errors="replace").strip()
    err = stderr.read().decode(errors="replace").strip()
    rc = stdout.channel.recv_exit_status()
    if rc != 0:
        raise RuntimeError(f"remote stats failed rc={rc}\nCMD={cmd}\nSTDERR={err}")
    if out == "MISSING":
        return None
    parts = out.split()
    if len(parts) != 2:
        raise RuntimeError(f"unexpected remote stats output for {root}: {out!r} {err!r}")
    return {"files": int(parts[0]), "bytes": int(parts[1])}


def write_report(project_root: Path, report: dict[str, object]) -> Path:
    stamp = time.strftime("%Y%m%d_%H%M%S")
    out_path = (
        project_root
        / "99_archive"
        / "migration_311linux"
        / f"remote_archive_fast_verify_{stamp}.json"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return out_path


def main() -> int:
    args = parse_args()
    project_root = Path(args.project_root).resolve()
    runs_root = project_root / "05_experiment_runs"
    remote_root = posixpath.join(
        args.central_root,
        "raw_archive",
        "local",
        "05_experiment_runs",
    )
    client = connect(args)
    rows: list[dict[str, object]] = []
    ok = True
    try:
        for dirname in args.dirs:
            local_dir = runs_root / dirname
            remote_dir = posixpath.join(remote_root, dirname)
            if not local_dir.exists():
                rows.append({"experiment_dir": dirname, "status": "local_missing"})
                ok = False
                continue
            local = local_stats(local_dir)
            remote = remote_stats(client, remote_dir)
            if remote is None:
                rows.append(
                    {
                        "experiment_dir": dirname,
                        "status": "remote_missing",
                        "local": local,
                        "remote": None,
                        "remote_path": remote_dir,
                    }
                )
                ok = False
                continue
            match = local == remote
            rows.append(
                {
                    "experiment_dir": dirname,
                    "status": "match" if match else "mismatch",
                    "local": local,
                    "remote": remote,
                    "remote_path": remote_dir,
                }
            )
            ok = ok and match
    finally:
        client.close()

    report = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "host": args.host,
        "port": args.port,
        "user": args.user,
        "central_root": args.central_root,
        "all_match": ok,
        "rows": rows,
    }
    report_path = write_report(project_root, report)
    print(json.dumps(report, indent=2), flush=True)
    print(f"report_path={report_path}", flush=True)
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
