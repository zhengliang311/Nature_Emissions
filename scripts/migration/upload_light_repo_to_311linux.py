#!/usr/bin/env python3
"""Upload the lightweight Nature_Emissions project layer to 311linux.

This excludes 05_experiment_runs by design. Raw experiment outputs should be
archived separately under raw_archive/<source>/ with manifests.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import posixpath
import stat
import sys
from typing import Iterable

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
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--include-root-pdfs",
        action="store_true",
        help="Also upload root-level PDF files. They are useful for literature context but can be large.",
    )
    return parser.parse_args()


def remote_exists(sftp: paramiko.SFTPClient, path: str) -> bool:
    try:
        sftp.stat(path)
        return True
    except FileNotFoundError:
        return False
    except IOError:
        return False


def ensure_remote_dir(sftp: paramiko.SFTPClient, path: str, dry_run: bool) -> None:
    parts = [p for p in path.split("/") if p]
    current = "/" if path.startswith("/") else ""
    for part in parts:
        current = posixpath.join(current, part)
        if dry_run:
            continue
        if not remote_exists(sftp, current):
            sftp.mkdir(current)


def iter_files(path: Path) -> Iterable[Path]:
    if path.is_file():
        yield path
        return
    for child in path.rglob("*"):
        if child.is_file():
            yield child


def upload_file(
    sftp: paramiko.SFTPClient,
    local_file: Path,
    remote_file: str,
    dry_run: bool,
) -> tuple[int, bool]:
    size = local_file.stat().st_size
    parent = posixpath.dirname(remote_file)
    ensure_remote_dir(sftp, parent, dry_run=dry_run)
    if dry_run:
        print(f"DRY file {local_file} -> {remote_file} ({size} bytes)")
        return size, True
    try:
        st = sftp.stat(remote_file)
        if stat.S_ISREG(st.st_mode) and st.st_size == size:
            return size, False
    except IOError:
        pass
    sftp.put(str(local_file), remote_file)
    return size, True


def main() -> int:
    args = parse_args()
    root = Path(args.project_root).resolve()
    if not root.exists():
        raise SystemExit(f"Project root does not exist: {root}")

    password = os.environ.get(args.password_env)
    if not password and not args.dry_run:
        raise SystemExit(
            f"Missing password. Set environment variable {args.password_env} before running."
        )

    items = list(DEFAULT_ITEMS)
    if args.include_root_pdfs:
        items.extend(p.name for p in root.glob("*.pdf"))

    remote_repo = posixpath.join(args.central_root, "repo", "Nature_Emissions")

    client = None
    sftp = None
    if not args.dry_run:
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
        sftp = client.open_sftp()
    else:
        # type: ignore[assignment]
        sftp = None

    total_bytes = 0
    uploaded_bytes = 0
    file_count = 0
    uploaded_count = 0

    try:
        if not args.dry_run:
            assert sftp is not None
            ensure_remote_dir(sftp, remote_repo, dry_run=False)
        for item in items:
            local_item = root / item
            if not local_item.exists():
                print(f"SKIP missing {item}")
                continue
            for local_file in iter_files(local_item):
                rel = local_file.relative_to(root).as_posix()
                remote_file = posixpath.join(remote_repo, rel)
                assert sftp is not None or args.dry_run
                size, uploaded = upload_file(sftp, local_file, remote_file, args.dry_run)  # type: ignore[arg-type]
                total_bytes += size
                file_count += 1
                if uploaded:
                    uploaded_bytes += size
                    uploaded_count += 1
                if uploaded_count % 500 == 0 and uploaded_count:
                    print(
                        f"uploaded_or_planned={uploaded_count} files, "
                        f"{uploaded_bytes / (1024**3):.3f} GiB"
                    )
    finally:
        if sftp is not None:
            sftp.close()
        if client is not None:
            client.close()

    print("summary")
    print(f"remote_repo={remote_repo}")
    print(f"file_count={file_count}")
    print(f"total_gib={total_bytes / (1024**3):.6f}")
    print(f"uploaded_or_planned_count={uploaded_count}")
    print(f"uploaded_or_planned_gib={uploaded_bytes / (1024**3):.6f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
