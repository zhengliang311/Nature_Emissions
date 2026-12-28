#!/usr/bin/env python3
"""Build fast-track manifests for idle 311linux cores (5-6 free cores, 39 GB free RAM):
  1. panelB_311_mitte_full.jsonl : Full-District Berlin-Mitte (ALL_SIGNALIZED, F & R, link_map=True)
                                   x 8 fast strategies x 3 seeds = 48 runs
  2. panelA_311_key10.jsonl      : 10 key Berlin corridors spanning all 3 regimes x 8 fast x 3 seeds = 240 runs
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path("/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
SUMO_BIN = "/home/zhengliang/Nature_Emissions_Central/runtime/analysis_20261015/bin/sumo"
ASSETS = REPO / "04_simulation_assets/sumo"
OUT_ROOT = REPO / "05_experiment_runs/stage10_v7_rebirth"
MANI_DIR = OUT_ROOT / "manifests_311"
MANI_DIR.mkdir(parents=True, exist_ok=True)

FAST_STRATS = [
    "no_eco",
    "glosa_std", "glidepath_ead", "queue_ead",
    "glosa_di", "glidepath_di", "queue_di",
    "eco_2ch_pure_red",
]


def _write(p: Path, rows: list[dict]) -> None:
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    print(f"WROTE {p.name:30s}: {len(rows):4d} jobs", flush=True)


def main() -> None:
    # 1. Full-District Berlin-Mitte (Panel B)
    mdir = ASSETS / "berlin_mitte_best"
    mcfg = mdir / "berlin-mitte.local.sumocfg"
    mnet = mdir / "berlin.net.xml"
    rows_b = []
    for rer in (False, True):
        rtag = "R" if rer else "F"
        for sd in (1001, 1002, 1003):
            for st in FAST_STRATS:
                rows_b.append({
                    "job_id": f"panelB311_mitte_{rtag}_{st}_s{sd}",
                    "city": "berlin_mitte_district",
                    "corridor_id": f"berlin_mitte_full_{rtag}",
                    "sumo_bin": SUMO_BIN,
                    "sumocfg": str(mcfg),
                    "net_xml": str(mnet),
                    "controlled_edges": "ALL_SIGNALIZED",
                    "strategy": st,
                    "seed": sd,
                    "step_length": 0.5,
                    "begin_s": 23400.0,
                    "score_start_s": 25200.0,
                    "end_s": 28800.0,
                    "fleet_profile": "berlin_2022_official",
                    "time_to_teleport": "120",
                    "rerouting": rer,
                    "save_link_map": (sd == 1001),
                    "out_json": str(OUT_ROOT / "panelB_berlin_mitte_district" / rtag / st / f"seed_{sd}.json"),
                })
    _write(MANI_DIR / "panelB_311_mitte_full.jsonl", rows_b)

    # 2. Key 10 Berlin corridors spanning Regimes I, II, III
    key10 = [
        ("berlin_mitte_corridors_100pct", "berlin_mitte_c01"),
        ("berlin_mitte_corridors_100pct", "berlin_mitte_c04"),
        ("berlin_mitte_corridors_100pct", "berlin_mitte_c08"),
        ("berlin_sat_corridors_100pct", "berlin_sat_c04"),
        ("berlin_sat_corridors_100pct", "berlin_sat_c06"),
        ("berlin_sat_corridors_100pct", "berlin_sat_c07"),
        ("berlin_sat_corridors_100pct", "berlin_sat_c08"),
        ("berlin_sat_corridors_100pct", "berlin_sat_c11"),
        ("berlin_midband_corridors_100pct", "berlin_mid_c05"),
        ("berlin_midband_corridors_100pct", "berlin_mid_c06"),
    ]
    rows_a = []
    for sub, cid in key10:
        cdir = ASSETS / sub / cid
        mj = json.loads((cdir / "corridor_manifest.json").read_text(encoding="utf-8"))
        sub_m = mj.get("corridor", mj.get("extraction", mj))
        edges = sub_m.get("controlled_edges", sub_m.get("edges", mj.get("controlled_edges", mj.get("edges", []))))
        for sd in (1001, 1002, 1003):
            for st in FAST_STRATS:
                rows_a.append({
                    "job_id": f"panelA311_{cid}_{st}_s{sd}",
                    "city": "berlin",
                    "corridor_id": cid,
                    "sumo_bin": SUMO_BIN,
                    "sumocfg": str(cdir / f"{cid}.sumocfg"),
                    "net_xml": str(cdir / f"{cid}.net.xml"),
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
                    "save_link_map": (sd == 1001),
                    "out_json": str(OUT_ROOT / "panelA_berlin32" / cid / st / f"seed_{sd}.json"),
                })
    _write(MANI_DIR / "panelA_311_key10.jsonl", rows_a)


if __name__ == "__main__":
    main()
