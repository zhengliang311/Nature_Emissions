#!/usr/bin/env python3
"""Upload selected local 05_experiment_runs directories to 311linux.

This is intentionally resume-friendly: if the remote file exists with the same
byte size, it is skipped. It does not delete any local data.
"""

from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path
import posixpath
import stat
import sys
import time
from typing import Iterable

import paramiko


DEFAULT_DIRS = [
    "phase3_real_road_b123_primary_correction_v1",
    "phase3_real_road_b123_time_windowed_feedback_v1",
    "phase3_real_road_b123_wrapper_smoke_v1",
    "phase3_real_road_hybrid_strategy_gate_v1",
    "phase3_real_road_micro_emissions_calibration_v1",
]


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
        nargs="*",
        default=DEFAULT_DIRS,
        help="Experiment directory names under 05_experiment_runs.",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--progress-every", type=int, default=100)
    parser.add_argument(
        "--max-upload-files",
        type=int,
        default=0,
        help="Stop after uploading this many new files. 0 means no limit.",
    )
    parser.add_argument(
        "--max-upload-gib",
        type=float,
        default=0.0,
        help="Stop after uploading this many new GiB. 0 means no limit.",
    )
    return parser.parse_args()


def connect(args: argparse.Namespace) -> paramiko.SSHClient:
    password = os.environ.get(args.password_env)
    if not password and not args.dry_run:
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


def remote_exists_same_size(sftp: paramiko.SFTPClient, path: str, size: int) -> bool:
    try:
        st = sftp.stat(path)
    except IOError:
        return False
    return stat.S_ISREG(st.st_mode) and st.st_size == size


def remove_remote_if_exists(sftp: paramiko.SFTPClient, path: str) -> None:
    try:
        sftp.remove(path)
    except IOError:
        pass


def ensure_remote_dir(sftp: paramiko.SFTPClient, path: str) -> None:
    parts = [p for p in path.split("/") if p]
    current = "/" if path.startswith("/") else ""
    for part in parts:
        current = posixpath.join(current, part)
        try:
            sftp.stat(current)
        except IOError:
            sftp.mkdir(current)


def iter_files(root: Path) -> Iterable[Path]:
    for path in root.rglob("*"):
        if path.is_file():
            yield path


def write_local_manifest(rows: list[dict[str, object]], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "experiment_dir",
                "relative_path",
                "bytes",
                "status",
                "remote_path",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    args = parse_args()
    project_root = Path(args.project_root).resolve()
    runs_root = project_root / "05_experiment_runs"
    if not runs_root.exists():
        raise SystemExit(f"Missing runs root: {runs_root}")

    remote_root = posixpath.join(
        args.central_root,
        "raw_archive",
        "local",
        "05_experiment_runs",
    )

    client = None
    sftp = None
    if not args.dry_run:
        client = connect(args)
        sftp = client.open_sftp()
        ensure_remote_dir(sftp, remote_root)

    rows: list[dict[str, object]] = []
    files_seen = 0
    files_uploaded = 0
    files_skipped = 0
    bytes_seen = 0
    bytes_uploaded = 0
    started = time.time()

    stop_requested = False
    try:
        for dirname in args.dirs:
            if stop_requested:
                break
            local_dir = runs_root / dirname
            if not local_dir.exists():
                print(f"SKIP missing local directory: {dirname}", flush=True)
                continue
            print(f"BEGIN {dirname}", flush=True)
            for local_file in iter_files(local_dir):
                if stop_requested:
                    break
                rel_under_dir = local_file.relative_to(local_dir).as_posix()
                remote_file = posixpath.join(remote_root, dirname, rel_under_dir)
                size = local_file.stat().st_size
                files_seen += 1
                bytes_seen += size
                status = "planned"
                if args.dry_run:
                    pass
                else:
                    assert sftp is not None
                    if remote_exists_same_size(sftp, remote_file, size):
                        files_skipped += 1
                        status = "skipped_same_size"
                    else:
                        ensure_remote_dir(sftp, posixpath.dirname(remote_file))
                        tmp_remote_file = remote_file + ".part"
                        remove_remote_if_exists(sftp, tmp_remote_file)
                        sftp.put(str(local_file), tmp_remote_file)
                        tmp_size = sftp.stat(tmp_remote_file).st_size
                        if tmp_size != size:
                            raise IOError(
                                f"partial upload size mismatch for {remote_file}: "
                                f"expected {size}, got {tmp_size}"
                            )
                        remove_remote_if_exists(sftp, remote_file)
                        sftp.rename(tmp_remote_file, remote_file)
                        files_uploaded += 1
                        bytes_uploaded += size
                        status = "uploaded"
                        if args.max_upload_files and files_uploaded >= args.max_upload_files:
                            stop_requested = True
                        if args.max_upload_gib and bytes_uploaded >= args.max_upload_gib * (1024**3):
                            stop_requested = True
                rows.append(
                    {
                        "experiment_dir": dirname,
                        "relative_path": rel_under_dir,
                        "bytes": size,
                        "status": status,
                        "remote_path": remote_file,
                    }
                )
                if files_seen % args.progress_every == 0:
                    elapsed = max(time.time() - started, 1e-6)
                    print(
                        "progress "
                        f"seen={files_seen} uploaded={files_uploaded} skipped={files_skipped} "
                        f"seen_gib={bytes_seen/(1024**3):.3f} uploaded_gib={bytes_uploaded/(1024**3):.3f} "
                        f"elapsed_min={elapsed/60:.1f}",
                        flush=True,
                    )
                if stop_requested:
                    print(
                        "stopping after upload limit "
                        f"uploaded={files_uploaded} uploaded_gib={bytes_uploaded/(1024**3):.3f}",
                        flush=True,
                    )
            print(f"END {dirname}", flush=True)
    finally:
        if sftp is not None:
            sftp.close()
        if client is not None:
            client.close()

    stamp = time.strftime("%Y%m%d_%H%M%S")
    manifest_path = (
        project_root
        / "99_archive"
        / "migration_311linux"
        / f"local_raw_upload_manifest_{stamp}.csv"
    )
    write_local_manifest(rows, manifest_path)

    print("summary", flush=True)
    print(f"remote_root={remote_root}", flush=True)
    print(f"files_seen={files_seen}", flush=True)
    print(f"files_uploaded={files_uploaded}", flush=True)
    print(f"files_skipped={files_skipped}", flush=True)
    print(f"bytes_seen_gib={bytes_seen/(1024**3):.6f}", flush=True)
    print(f"bytes_uploaded_gib={bytes_uploaded/(1024**3):.6f}", flush=True)
    print(f"local_manifest={manifest_path}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
