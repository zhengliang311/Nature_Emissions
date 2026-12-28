#!/usr/bin/env python3
"""Build Panel E1: 14 Berlin-Mitte Static-Signal Twin Counterfactual Manifest (336 jobs)
using exact 5-seed cycle-matched tll.static_matched_5seed.xml overrides."""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
ASSETS = REPO / "04_simulation_assets/sumo"
SUMO_BIN = "/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/bin/sumo"
OUT_ROOT = REPO / "05_experiment_runs/stage10_v7_rebirth"
MANI_PATH = OUT_ROOT / "manifests/panelE1_berlin14_static_twin.jsonl"

FAST_STRATS = [
    "no_eco", "glosa_std", "glidepath_ead", "queue_ead",
    "glosa_di", "glidepath_di", "queue_di", "eco_2ch_pure_red",
]

rows = []
for cdir in sorted((ASSETS / "berlin_mitte_corridors_100pct").iterdir()):
    if not cdir.is_dir():
        continue
    cid = cdir.name
    tll = ASSETS / "berlin_mitte_static_5seed_v5" / cid / "tll.static_matched_5seed.xml"
    net_xml = cdir / f"{cid}.net.xml"
    sumocfg = cdir / f"{cid}.sumocfg"
    mani = cdir / "corridor_manifest.json"
    if not (tll.exists() and net_xml.exists() and sumocfg.exists() and mani.exists()):
        continue
    mj = json.loads(mani.read_text(encoding="utf-8"))
    sub_m = mj.get("corridor", mj.get("extraction", mj))
    edges = sub_m.get("controlled_edges", sub_m.get("edges", mj.get("controlled_edges", mj.get("edges", []))))
    for st in FAST_STRATS:
        for sd in (1001, 1002, 1003):
            rows.append({
                "job_id": f"panelE1_static_{cid}_{st}_s{sd}",
                "city": "berlin_static_twin",
                "corridor_id": cid,
                "sumo_bin": SUMO_BIN,
                "sumocfg": str(sumocfg),
                "net_xml": str(net_xml),
                "extra_additional_files": [str(tll)],
                "controlled_edges": edges,
                "strategy": st,
                "seed": sd,
                "step_length": 0.5,
                "begin_s": 23400.0,
                "score_start_s": 25200.0,
                "end_s": 28800.0,
                "fleet_profile": "berlin_2022_official",
                "time_to_teleport": "-1",
                "rerouting": False,
                "out_json": str(OUT_ROOT / "panelE_static_twin" / cid / st / f"seed_{sd}.json"),
            })

MANI_PATH.parent.mkdir(parents=True, exist_ok=True)
MANI_PATH.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
print(f"WROTE {MANI_PATH}: {len(rows)} jobs across {len(rows)//24} Berlin-Mitte static-twin corridors", flush=True)
