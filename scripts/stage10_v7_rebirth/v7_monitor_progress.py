#!/usr/bin/env python3
"""Fast 1-second HPC Stage V7-2 / V7-3 Progress Dashboard (run on HPC via SSH)."""
from __future__ import annotations

import json
from pathlib import Path

OUT_ROOT = Path("/home/zhengliang01/scheduleurm_work/Nature_Emissions_stage7/05_experiment_runs/stage10_v7_rebirth")
MANI_DIR = OUT_ROOT / "manifests"

print("=== STAGE V7-2 / V7-4 COMPLETION PROGRESS ===")
tot_exp = 0
tot_done = 0
for mf in sorted(MANI_DIR.glob("*.jsonl")):
    jobs = [json.loads(ln) for ln in mf.read_text(encoding="utf-8").splitlines() if ln.strip()]
    done = sum(1 for j in jobs if Path(j["out_json"]).exists())
    tot_exp += len(jobs)
    tot_done += done
    pct = 100.0 * done / max(len(jobs), 1)
    print(f"  {mf.stem:32s}: {done:4d} / {len(jobs):4d} ({pct:5.1f}%)")
print(f"  {'TOTAL':32s}: {tot_done:4d} / {tot_exp:4d} ({100.0 * tot_done / max(tot_exp, 1):5.1f}%)")

print("\n=== STAGE V7-3 EX-ANTE PHYSICS FILES ===")
for nm in ("V7_3_BERLIN32_EXANTE_PHYSICS.json", "V7_3_CROSSCITY20_EXANTE_PHYSICS.json"):
    p = OUT_ROOT / nm
    if p.exists() and p.stat().st_size > 50:
        d = json.loads(p.read_text(encoding="utf-8"))
        print(f"  {nm:40s}: {len(d)} corridors READY ({p.stat().st_size/1024:.1f} KB)")
    else:
        print(f"  {nm:40s}: pending")
