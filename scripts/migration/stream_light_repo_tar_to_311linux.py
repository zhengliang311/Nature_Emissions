#!/usr/bin/env python3
"""Stream the lightweight project layer to 311linux as a tar.gz archive.

The archive is created in memory/streaming mode and written directly to the
remote SFTP file handle, so no large local temporary tarball is created.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import posixpath
import sys
import tarfile
import time

import paramiko


DEFAULT_ITEMS = [
    ".git",
    ".gitignore",
    "README.md",
    "00_literature_sources",
    "01_research_package",
    "02_execution_plan",
    "03_experiment_design",
    "04_simulation_assets",
    "06_figures_and_tables",
    "07_manuscript_materials",
    "99_archive",
    "scripts",
    "tools",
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
    parser.add_argument("--include-root-pdfs", action="store_true")
    parser.add_argument("--keep-remote-archive", action="store_true")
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


def run_checked(client: paramiko.SSHClient, cmd: str, timeout: int = 600) -> str:
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode(errors="replace")
    err = stderr.read().decode(errors="replace")
    rc = stdout.channel.recv_exit_status()
    if rc != 0:
        raise RuntimeError(f"remote command failed rc={rc}\nCMD={cmd}\nSTDOUT={out}\nSTDERR={err}")
    if err.strip():
        print(f"remote stderr:\n{err}", file=sys.stderr)
    return out


def iter_archive_entries(
    root: Path, include_root_pdfs: bool
) -> list[tuple[Path, str, bool]]:
    entries: list[tuple[Path, str, bool]] = []
    items = [root / item for item in DEFAULT_ITEMS if (root / item).exists()]
    for item in items:
        entries.append((item, posixpath.join("Nature_Emissions", item.name), item.is_dir()))
    if include_root_pdfs:
        for item in sorted(root.glob("*.pdf")):
            entries.append((item, posixpath.join("Nature_Emissions", item.name), False))

    runs_root = root / "05_experiment_runs"
    if runs_root.exists():
        for pointer in sorted(runs_root.glob("*/README_ARCHIVED_TO_311LINUX.md")):
            rel = pointer.relative_to(root).as_posix()
            entries.append((pointer, posixpath.join("Nature_Emissions", rel), False))
    return entries


def main() -> int:
    args = parse_args()
    root = Path(args.project_root).resolve()
    if not root.exists():
        raise SystemExit(f"Project root does not exist: {root}")

    client = connect(args)
    sftp = client.open_sftp()
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    remote_archive = posixpath.join(
        args.central_root,
        "transfer_logs",
        f"local_light_repo_{timestamp}.tar.gz",
    )
    remote_repo_parent = posixpath.join(args.central_root, "repo")
    remote_repo = posixpath.join(remote_repo_parent, "Nature_Emissions")

    try:
        run_checked(
            client,
            "mkdir -p "
            + " ".join(
                [
                    repr(posixpath.join(args.central_root, "transfer_logs")),
                    repr(remote_repo_parent),
                ]
            ),
        )

        entries = iter_archive_entries(root, args.include_root_pdfs)
        total_files = 0
        total_bytes = 0
        print(f"streaming archive to {remote_archive}")
        with sftp.open(remote_archive, "wb") as remote_f:
            remote_f.set_pipelined(True)
            with tarfile.open(fileobj=remote_f, mode="w|gz") as tar:
                for item, arc_root, recursive in entries:
                    if item.is_file():
                        tar.add(str(item), arcname=arc_root, recursive=False)
                        total_files += 1
                        total_bytes += item.stat().st_size
                    elif recursive:
                        for path in item.rglob("*"):
                            if not path.is_file():
                                continue
                            rel = path.relative_to(item).as_posix()
                            arcname = posixpath.join(arc_root, rel)
                            tar.add(str(path), arcname=arcname, recursive=False)
                            total_files += 1
                            total_bytes += path.stat().st_size
                            if total_files % 1000 == 0:
                                print(
                                    f"packed {total_files} files, "
                                    f"{total_bytes / (1024**3):.3f} GiB"
                                )
        print(f"archive upload complete: files={total_files}, input_gib={total_bytes/(1024**3):.3f}")

        move_cmd = (
            f"set -euo pipefail; "
            f"mkdir -p {remote_repo_parent!r}; "
            f"if [ -e {remote_repo!r} ]; then "
            f"mv {remote_repo!r} {remote_repo + '_partial_' + timestamp!r}; "
            f"fi; "
            f"tar -xzf {remote_archive!r} -C {remote_repo_parent!r}; "
            f"du -sh {remote_repo!r}; "
            f"find {remote_repo!r} -type f | wc -l"
        )
        out = run_checked(client, move_cmd, timeout=1800)
        print(out)

        if not args.keep_remote_archive:
            run_checked(client, f"rm -f {remote_archive!r}", timeout=120)
            print(f"removed remote transfer archive {remote_archive}")
        else:
            print(f"kept remote transfer archive {remote_archive}")
    finally:
        sftp.close()
        client.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
