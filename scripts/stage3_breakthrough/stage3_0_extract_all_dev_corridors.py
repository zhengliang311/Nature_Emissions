#!/usr/bin/env python3
"""Stage 3.0: Extract 100%-scale generous-buffer subnetworks for ALL 7 Berlin-Mitte
DEVELOPMENT corridors (c01, c03, c05, c07, c09, c11, c13) with zero-teleport preflight.
Held-out independent corridors (c02, c04, c06, c08, c10, c12, c14) remain strictly untouched
until Stage 4 (after R2 predictions and R3 correction rule m are formally frozen)."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

REPO = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
sys.path.insert(0, str(REPO / "scripts" / "stage1_breakthrough"))
import stage1_0_discover_and_extract_berlin_corridors as s10

STAGE1_OUT = REPO / "05_experiment_runs" / "stage1_breakthrough_20261204"
STAGE3_OUT = REPO / "05_experiment_runs" / "stage3_breakthrough_20261204"
STAGE3_OUT.mkdir(parents=True, exist_ok=True)
CORRIDORS_DIR = REPO / "04_simulation_assets" / "sumo" / "berlin_mitte_corridors_100pct"


def main() -> None:
    t0 = time.monotonic()
    reg = json.loads((STAGE1_OUT / "berlin_mitte_corridor_registry.json").read_text(encoding="utf-8"))
    dev_corrs = [c for c in reg["corridors"] if c["evidence_role"] == "development"]
    print(f"Checking/extracting all {len(dev_corrs)} Berlin-Mitte DEVELOPMENT corridors...", flush=True)

    results = {}
    for c in dev_corrs:
        cid = c["corridor_id"]
        man_path = CORRIDORS_DIR / cid / "corridor_manifest.json"
        if man_path.exists():
            m = json.loads(man_path.read_text(encoding="utf-8")).get("extraction", {})
            if m.get("status") == "verified":
                print(f"  [CACHED] {cid}: wall={m['preflight_sim_wall_s']}s col={m['collisions']} tp={m['teleports']} ins={m['inserted']}", flush=True)
                results[cid] = m
                continue
        print(f"  [EXTRACT] {cid} (n_tls={c['n_tls']}, len={c['total_length_m']}m, max_rho0={c['max_rho0']})...", flush=True)
        m = s10.extract_corridor_subnetwork(c, buffer_m=750.0)
        print(f"    -> status={m.get('status')} wall={m.get('preflight_sim_wall_s')}s col={m.get('collisions')} tp={m.get('teleports')} ins={m.get('inserted')} waitEnd={m.get('waiting_end')}", flush=True)
        results[cid] = m

    out = STAGE3_OUT / "berlin_dev7_extraction_manifest.json"
    out.write_text(json.dumps({
        "stage": "stage3_0_berlin_dev7_extraction",
        "elapsed_s": round(time.monotonic() - t0, 2),
        "n_dev_total": len(dev_corrs),
        "n_verified": sum(1 for v in results.values() if v.get("status") == "verified"),
        "held_out_touched": False,
        "corridors": results,
    }, indent=2), encoding="utf-8")
    print(f"WROTE {out}", flush=True)


if __name__ == "__main__":
    main()
