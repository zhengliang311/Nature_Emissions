#!/usr/bin/env python3
"""Quick forensic audit of completed 311linux V7-2 runs (Panel A Key-10 & Panel B Berlin-Mitte)."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions/05_experiment_runs/stage10_v7_rebirth")
for pdir in ("panelB_berlin_mitte_district", "panelA_berlin32"):
    d = ROOT / pdir
    if not d.exists():
        continue
    files = sorted(d.rglob("seed_*.json"))
    print(f"\n=== {pdir} ({len(files)} completed) ===")
    print(f"{'CORRIDOR':20s} {'STRAT':17s} {'SD':4s} {'WHOLE':>8s} {'CTRL':>7s} {'BUF':>8s} {'REL%':>6s} {'HALT':>5s} {'WAIT':>5s} {'GAP%':>6s} {'G_s':>6s} {'Qx':>5s} {'WALL':>6s}")
    for fp in files:
        try:
            r = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            continue
        ex = r["emissions_xml"]
        el = r["emissions_live"]
        sl = r["service_ledger"]
        dt = r.get("detector_telemetry", {})
        print(
            f"{str(r['corridor_id']):20s} {str(r['strategy']):17s} {int(r['seed']):4d} "
            f"{ex['whole_co2_kg']:8.1f} {ex['ctrl_total_co2_kg']:7.1f} {ex['buf_total_co2_kg']:8.1f} "
            f"{el['reconcile_co2_rel_diff']*100:6.3f} {sl.get('max_halting_veh',0):5d} {sl.get('waiting',0):5d} "
            f"{(dt.get('gap_out_frac') or 0)*100:6.1f} {(dt.get('mean_green_dur_s') or 0):6.2f} "
            f"{(dt.get('mean_qx_exits') or 0):5.2f} {r.get('wall_s',0):6.1f}"
        )
