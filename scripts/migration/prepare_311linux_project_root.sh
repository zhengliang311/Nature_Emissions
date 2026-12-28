#!/usr/bin/env bash
set -euo pipefail

CENTRAL_ROOT="${CENTRAL_ROOT:-/home/zhengliang/Nature_Emissions_Central}"

mkdir -p "$CENTRAL_ROOT"/{repo,raw_archive,pulled_results/incoming,pulled_results/curated,manuscript_workspace/{tex,pdf,figures,supplementary,references},manifests,transfer_logs,final_delivery_to_local}

for source in local cpu1 gpu1 gpu2 cpu2 node001 node002 node003 node004 node005 node006 node007; do
  mkdir -p "$CENTRAL_ROOT/raw_archive/$source"
  mkdir -p "$CENTRAL_ROOT/manifests/$source"
done

cat > "$CENTRAL_ROOT/README_Nature_Emissions_Central.txt" <<'EOF'
Nature_Emissions central project archive and analysis workspace.

Policy:
- Raw data from local and compute nodes is collected here.
- Future node results should be pulled to this host first, not to the local workstation.
- Manuscript, figures, references, supplementary material, and final PDF/TeX builds should be produced here.
- The local workstation receives only the final submission bundle and lightweight archive pointers.
EOF

echo "Prepared central project root:"
echo "$CENTRAL_ROOT"
find "$CENTRAL_ROOT" -maxdepth 2 -type d | sort
