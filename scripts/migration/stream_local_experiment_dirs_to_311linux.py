#!/usr/bin/env python3
"""Stream selected local experiment directories to the 311linux archive.

This is designed for large directories with many small files.  The older SFTP
per-file uploader is resume-friendly, but it can be slow and may drop the
connection after many round trips.  This script packs the selected directories
into a tar.gz stream directly on the remote SFTP handle, extracts the archive on
311linux, and then writes a compact local manifest.  It never deletes local
data.
"""

from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path
import posixpath
import shlex
import sys
import tarfile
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
    parser.add_argument(
        "--dirs",
        nargs="+",
        required=True,
        help="Experiment directory names under 05_experiment_runs.",
    )
    parser.add_argument(
        "--batch-label",
        default="remaining_local_raw",
        help="Short label used in remote archive and local manifest names.",
    )
    parser.add_argument("--keep-remote-archive", action="store_true")
    parser.add_argument("--progress-every", type=int, default=1000)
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
        compress=True,
    )
    transport = client.get_transport()
    if transport is not None:
        transport.set_keepalive(30)
    return client


def run_checked(client: paramiko.SSHClient, cmd: str, timeout: int = 3600) -> str:
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode(errors="replace")
    err = stderr.read().decode(errors="replace")
    rc = stdout.channel.recv_exit_status()
    if rc != 0:
        raise RuntimeError(
            f"remote command failed rc={rc}\nCMD={cmd}\nSTDOUT={out}\nSTDERR={err}"
        )
    if err.strip():
        print(f"remote stderr:\n{err}", file=sys.stderr)
    return out


def iter_files(root: Path):
    for path in root.rglob("*"):
        if path.is_file():
            yield path


def write_local_manifest(
    project_root: Path,
    rows: list[dict[str, object]],
    batch_label: str,
    remote_archive: str,
    remote_root: str,
) -> Path:
    stamp = time.strftime("%Y%m%d_%H%M%S")
    safe_label = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in batch_label)
    out_path = (
        project_root
        / "99_archive"
        / "migration_311linux"
        / f"local_raw_stream_manifest_{safe_label}_{stamp}.csv"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "experiment_dir",
                "relative_path",
                "bytes",
                "status",
                "remote_archive",
                "remote_extracted_path",
            ],
        )
        writer.writeheader()
        for row in rows:
            row = dict(row)
            row["remote_archive"] = remote_archive
            row["remote_extracted_path"] = posixpath.join(
                remote_root, str(row["experiment_dir"]), str(row["relative_path"])
            )
            writer.writerow(row)
    return out_path


def main() -> int:
    args = parse_args()
    project_root = Path(args.project_root).resolve()
    runs_root = project_root / "05_experiment_runs"
    if not runs_root.exists():
        raise SystemExit(f"Missing runs root: {runs_root}")

    selected_dirs: list[Path] = []
    for dirname in args.dirs:
        local_dir = runs_root / dirname
        if not local_dir.exists():
            raise SystemExit(f"Missing local experiment directory: {local_dir}")
        selected_dirs.append(local_dir)

    client = connect(args)
    sftp = client.open_sftp()
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    safe_label = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in args.batch_label)
    transfer_dir = posixpath.join(args.central_root, "transfer_logs")
    remote_root = posixpath.join(
        args.central_root, "raw_archive", "local", "05_experiment_runs"
    )
    remote_archive = posixpath.join(
        transfer_dir, f"{safe_label}_{timestamp}.tar.gz"
    )
    remote_part = remote_archive + ".part"

    rows: list[dict[str, object]] = []
    file_count = 0
    byte_count = 0
    started = time.time()

    try:
        run_checked(
            client,
            "mkdir -p "
            + shlex.quote(transfer_dir)
            + " "
            + shlex.quote(remote_root),
            timeout=300,
        )
        print(f"streaming {len(selected_dirs)} directories to {remote_archive}", flush=True)
        with sftp.open(remote_part, "wb") as remote_f:
            remote_f.set_pipelined(True)
            with tarfile.open(fileobj=remote_f, mode="w|gz") as tar:
                for local_dir in selected_dirs:
                    dirname = local_dir.name
                    print(f"BEGIN {dirname}", flush=True)
                    for local_file in iter_files(local_dir):
                        rel_under_dir = local_file.relative_to(local_dir).as_posix()
                        arcname = posixpath.join(dirname, rel_under_dir)
                        size = local_file.stat().st_size
                        tar.add(str(local_file), arcname=arcname, recursive=False)
                        rows.append(
                            {
                                "experiment_dir": dirname,
                                "relative_path": rel_under_dir,
                                "bytes": size,
                                "status": "packed",
                            }
                        )
                        file_count += 1
                        byte_count += size
                        if file_count % args.progress_every == 0:
                            elapsed = max(time.time() - started, 1e-6)
                            print(
                                "progress "
                                f"files={file_count} input_gib={byte_count/(1024**3):.3f} "
                                f"elapsed_min={elapsed/60:.1f}",
                                flush=True,
                            )
                    print(f"END {dirname}", flush=True)

        run_checked(
            client,
            "mv "
            + shlex.quote(remote_part)
            + " "
            + shlex.quote(remote_archive),
            timeout=300,
        )
        print("extracting remote archive", flush=True)
        out = run_checked(
            client,
            "tar -xzf "
            + shlex.quote(remote_archive)
            + " -C "
            + shlex.quote(remote_root)
            + " && du -sh "
            + shlex.quote(remote_root),
            timeout=7200,
        )
        print(out, flush=True)

        if not args.keep_remote_archive:
            run_checked(client, "rm -f " + shlex.quote(remote_archive), timeout=300)
            print(f"removed remote transfer archive {remote_archive}", flush=True)
        else:
            print(f"kept remote transfer archive {remote_archive}", flush=True)
    finally:
        sftp.close()
        client.close()

    manifest_path = write_local_manifest(
        project_root, rows, args.batch_label, remote_archive, remote_root
    )
    print("summary", flush=True)
    print(f"dirs={len(selected_dirs)}", flush=True)
    print(f"files={file_count}", flush=True)
    print(f"input_gib={byte_count/(1024**3):.6f}", flush=True)
    print(f"manifest={manifest_path}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
