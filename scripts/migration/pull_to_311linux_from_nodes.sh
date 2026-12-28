#!/usr/bin/env bash
set -euo pipefail

# Run this script on jtl311linux after the central root has been prepared.
# It is intentionally conservative: by default it prints commands only.
# Set DRY_RUN=0 to execute.

CENTRAL_ROOT="${CENTRAL_ROOT:-/home/zhengliang/Nature_Emissions_Central}"
DRY_RUN="${DRY_RUN:-1}"

run_cmd() {
  echo "+ $*"
  if [[ "$DRY_RUN" == "0" ]]; then
    "$@"
  fi
}

pull_linux_rsync() {
  local label="$1"
  local port="$2"
  local userhost="$3"
  local src="$4"
  local dst="$CENTRAL_ROOT/raw_archive/$label/"
  run_cmd mkdir -p "$dst"
  run_cmd rsync -avh --partial --info=progress2 -e "ssh -p $port" "$userhost:$src/" "$dst"
}

pull_scp_tree() {
  local label="$1"
  local port="$2"
  local userhost="$3"
  local src="$4"
  local dst="$CENTRAL_ROOT/raw_archive/$label/"
  run_cmd mkdir -p "$dst"
  run_cmd scp -rp -P "$port" "$userhost:$src" "$dst"
}

echo "CENTRAL_ROOT=$CENTRAL_ROOT"
echo "DRY_RUN=$DRY_RUN"

# Confirmed CPU1 path. This is a Windows OpenSSH target, so scp is the safer
# default than rsync.
pull_scp_tree \
  "cpu1" \
  "22945" \
  "erzhu419@<REDACTED_INTERNAL_SSH_HOST>" \
  "F:/migrated_from_C/Users/erzhu419/Nature_Emissions_cpu1_d159583_20260605_115807"

# Confirmed GPU1 project root from logs. Uncomment or run after GPU1 login is
# available from 311linux.
# pull_linux_rsync \
#   "gpu1" \
#   "22916" \
#   "erzhu419@<REDACTED_INTERNAL_SSH_HOST>" \
#   "/home/erzhu419/Nature_Emissions_gpu1_balanced_p100_20260605_153448"

# Candidate sources. Fill in host/port/path after inventory.
# pull_linux_rsync "gpu2"  "TBD_PORT" "TBD_USER@TBD_HOST" "/path/to/Nature_Emissions"
# pull_scp_tree    "cpu2"  "TBD_PORT" "TBD_USER@TBD_HOST" "D:/path/to/Nature_Emissions"
# pull_linux_rsync "node001" "22" "TBD_USER@node001" "/path/to/Nature_Emissions"
# pull_linux_rsync "node002" "22" "TBD_USER@node002" "/path/to/Nature_Emissions"
# pull_linux_rsync "node003" "22" "TBD_USER@node003" "/path/to/Nature_Emissions"
# pull_linux_rsync "node004" "22" "TBD_USER@node004" "/path/to/Nature_Emissions"
# pull_linux_rsync "node005" "22" "TBD_USER@node005" "/path/to/Nature_Emissions"
# pull_linux_rsync "node006" "22" "TBD_USER@node006" "/path/to/Nature_Emissions"
# pull_linux_rsync "node007" "22" "TBD_USER@node007" "/path/to/Nature_Emissions"

echo "Finished. If DRY_RUN=1, no files were copied."
