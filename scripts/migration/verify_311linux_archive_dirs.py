#!/usr/bin/env python3
"""Verify selected local experiment directories against the 311linux archive."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import posixpath
import stat
import sys
import time
from typing import Iterable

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
    parser.add_argument(
        "--dirs",
        nargs="+",
        help="Experiment directory names under 05_experiment_runs.",
    )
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
    return client


def local_stats(root: Path) -> dict[str, int]:
    files = 0
    bytes_total = 0
    for path in root.rglob("*"):
        if path.is_file():
            files += 1
            bytes_total += path.stat().st_size
    return {"files": files, "bytes": bytes_total}


def walk_remote_files(
    sftp: paramiko.SFTPClient, root: str
) -> Iterable[tuple[str, paramiko.SFTPAttributes]]:
    for attr in sftp.listdir_attr(root):
        path = posixpath.join(root, attr.filename)
        if stat.S_ISDIR(attr.st_mode):
            yield from walk_remote_files(sftp, path)
        elif stat.S_ISREG(attr.st_mode):
            yield path, attr


def remote_stats(sftp: paramiko.SFTPClient, root: str) -> dict[str, int]:
    files = 0
    bytes_total = 0
    for _, attr in walk_remote_files(sftp, root):
        files += 1
        bytes_total += attr.st_size
    return {"files": files, "bytes": bytes_total}


def write_report(project_root: Path, report: dict[str, object]) -> Path:
    stamp = time.strftime("%Y%m%d_%H%M%S")
    out_path = (
        project_root
        / "99_archive"
        / "migration_311linux"
        / f"remote_archive_verify_{stamp}.json"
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
    sftp = client.open_sftp()
    rows: list[dict[str, object]] = []
    ok = True
    try:
        for dirname in args.dirs:
            local_dir = runs_root / dirname
            remote_dir = posixpath.join(remote_root, dirname)
            if not local_dir.exists():
                rows.append(
                    {
                        "experiment_dir": dirname,
                        "status": "local_missing",
                        "local": None,
                        "remote": None,
                    }
                )
                ok = False
                continue
            try:
                remote = remote_stats(sftp, remote_dir)
            except IOError as exc:
                rows.append(
                    {
                        "experiment_dir": dirname,
                        "status": "remote_missing",
                        "local": local_stats(local_dir),
                        "remote": None,
                        "error": str(exc),
                    }
                )
                ok = False
                continue
            local = local_stats(local_dir)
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
        sftp.close()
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
