#!/usr/bin/env python3
"""Universal Node-Portable Stage V7-2 / V7-4 Manifest Builder (for gpu1, gpu2, 311linux, or HPC).

Generates identical JSONL schemas & identical relative output paths under <out-root>:
  - panelA_berlin32/<cid>/<strat>/seed_<sd>.json
  - panelB_berlin_mitte_district/<F|R>/<strat>/seed_<sd>.json
  - panelC_intas_full/<F|R>/<strat>/seed_<sd>.json
  - panelC2_intas12_corridors/<cid>/<strat>/seed_<sd>.json
  - panelD_lust_full/<actuated|static>_<F|R>/<strat>/seed_<sd>.json
  - panelD2_lust8_corridors/<actuated|static>/<cid>/<strat>/seed_<sd>.json
  - panelE_static_twin/<cid>/<strat>/seed_<sd>.json
  - panelE_penetration/<tid>/<strat>/p<pct>_s<sd>.json
  - panelE_human/<tid>/<strat>/<ctag>_s<sd>.json
  - panelE_bev/<tid>/<fp>/<strat>/seed_<sd>.json

Because libsumo/SUMO 1.25.0 is verified bit-for-bit deterministic to 0.0001 kg across nodes,
JSONs generated on gpu1/gpu2/311linux merge cleanly into HPC NFS with zero collisions!
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

FAST_STRATS = [
    "no_eco",
    "glosa_std", "glidepath_ead", "queue_ead",
    "glosa_di", "glidepath_di", "queue_di",
    "eco_2ch_pure_red",
]
MPC_STRATS = ["eco_mpc_opt", "eco_mpc_di"]


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in rows) + ("\n" if rows else ""), encoding="utf-8")
    print(f"WROTE {path.name:34s} : {len(rows):5d} jobs", flush=True)


def _discover_berlin(assets: Path, sub: str) -> list[tuple[str, Path, Path, list[str]]]:
    root = assets / sub
    out = []
    if not root.exists():
        return out
    for cdir in sorted(root.iterdir()):
        if not cdir.is_dir():
            continue
        cid = cdir.name
        net_xml = cdir / f"{cid}.net.xml"
        sumocfg = cdir / f"{cid}.sumocfg"
        mani = cdir / "corridor_manifest.json"
        if not (net_xml.exists() and sumocfg.exists() and mani.exists()):
            continue
        mj = json.loads(mani.read_text(encoding="utf-8"))
        sub_m = mj.get("corridor", mj.get("extraction", mj))
        edges = sub_m.get("controlled_edges", sub_m.get("edges", mj.get("controlled_edges", mj.get("edges", []))))
        if edges:
            out.append((cid, net_xml, sumocfg, edges))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", required=True, help="Path to 04_simulation_assets/sumo")
    ap.add_argument("--sumo-bin", required=True)
    ap.add_argument("--out-root", required=True, help="Path to 05_experiment_runs/stage10_v7_rebirth")
    ap.add_argument("--reg-dir", default="", help="Directory holding intas_corridor_registry.json & lust_corridor_registry.json")
    args = ap.parse_args()

    assets = Path(args.assets)
    out_root = Path(args.out_root)
    mani_dir = out_root / "manifests"
    mani_dir.mkdir(parents=True, exist_ok=True)
    reg_dir = Path(args.reg_dir) if args.reg_dir else out_root / "registries"
    sumo_bin = args.sumo_bin

    # Panel A: Berlin 32 corridors (fast + MPC)
    berlin32 = (
        _discover_berlin(assets, "berlin_mitte_corridors_100pct")
        + _discover_berlin(assets, "berlin_sat_corridors_100pct")
        + _discover_berlin(assets, "berlin_midband_corridors_100pct")
    )
    pa_fast, pa_mpc = [], []
    for cid, net_xml, sumocfg, edges in berlin32:
        seeds = list(range(1001, 1011)) if cid == "berlin_mitte_c01" else list(range(1001, 1006))
        for st in FAST_STRATS:
            for sd in seeds:
                pa_fast.append({
                    "job_id": f"panelA_{cid}_{st}_s{sd}", "city": "berlin", "corridor_id": cid,
                    "sumo_bin": sumo_bin, "sumocfg": str(sumocfg), "net_xml": str(net_xml),
                    "controlled_edges": edges, "strategy": st, "seed": sd,
                    "step_length": 0.5, "begin_s": 23400.0, "score_start_s": 25200.0, "end_s": 28800.0,
                    "fleet_profile": "berlin_2022_official", "time_to_teleport": "-1", "rerouting": False,
                    "save_link_map": (sd == 1001 and cid in ("berlin_mitte_c01", "berlin_sat_c04", "berlin_sat_c06", "berlin_mid_c01")),
                    "out_json": str(out_root / "panelA_berlin32" / cid / st / f"seed_{sd}.json"),
                })
        for st in MPC_STRATS:
            for sd in range(1001, 1006):
                pa_mpc.append({
                    "job_id": f"panelA_{cid}_{st}_s{sd}", "city": "berlin", "corridor_id": cid,
                    "sumo_bin": sumo_bin, "sumocfg": str(sumocfg), "net_xml": str(net_xml),
                    "controlled_edges": edges, "strategy": st, "seed": sd,
                    "step_length": 0.5, "begin_s": 23400.0, "score_start_s": 25200.0, "end_s": 28800.0,
                    "fleet_profile": "berlin_2022_official", "time_to_teleport": "-1", "rerouting": False,
                    "save_link_map": (sd == 1001 and cid == "berlin_mitte_c01"),
                    "out_json": str(out_root / "panelA_berlin32" / cid / st / f"seed_{sd}.json"),
                })
    _write_jsonl(mani_dir / "panelA_berlin32_fast.jsonl", pa_fast)
    _write_jsonl(mani_dir / "panelA_berlin32_mpc.jsonl", pa_mpc)

    # Panel B: Full-District Berlin-Mitte
    mdir = assets / "berlin_mitte_best"
    mcfg = mdir / "berlin-mitte.local.sumocfg"
    if not mcfg.exists():
        mcfg = mdir / "berlin-mitte.original.sumocfg"
    mnet = mdir / "berlin.net.xml"
    pb = []
    if mcfg.exists() and mnet.exists():
        for rer in (False, True):
            rtag = "R" if rer else "F"
            seeds = [1001, 1002, 1003, 1004, 1005] if not rer else [1001, 1002, 1003]
            for st in FAST_STRATS:
                for sd in seeds:
                    pb.append({
                        "job_id": f"panelB_berlin_mitte_{rtag}_{st}_s{sd}",
                        "city": "berlin_mitte_district", "corridor_id": f"berlin_mitte_full_{rtag}",
                        "sumo_bin": sumo_bin, "sumocfg": str(mcfg), "net_xml": str(mnet),
                        "controlled_edges": "ALL_SIGNALIZED", "strategy": st, "seed": sd,
                        "step_length": 0.5, "begin_s": 23400.0, "score_start_s": 25200.0, "end_s": 28800.0,
                        "fleet_profile": "berlin_2022_official", "time_to_teleport": "120", "rerouting": rer,
                        "save_link_map": (sd == 1001),
                        "out_json": str(out_root / "panelB_berlin_mitte_district" / rtag / st / f"seed_{sd}.json"),
                    })
    _write_jsonl(mani_dir / "panelB_berlin_mitte_dist.jsonl", pb)

    # Panel C & C2: Ingolstadt InTAS
    idir = assets / "intas/scenario"
    icfg = idir / "InTAS_buildings.sumocfg"
    if not icfg.exists():
        icands = list(idir.glob("*.sumocfg")) if idir.exists() else []
        icfg = icands[0] if icands else icfg
    inet = idir / "ingolstadt.net.xml"
    pc, pc2 = [], []
    if icfg.exists() and inet.exists():
        for rer in (False, True):
            rtag = "R" if rer else "F"
            for st in FAST_STRATS:
                for sd in (1001, 1002, 1003):
                    pc.append({
                        "job_id": f"panelC_intas_{rtag}_{st}_s{sd}", "city": "ingolstadt_intas",
                        "corridor_id": f"intas_full_{rtag}", "sumo_bin": sumo_bin,
                        "sumocfg": str(icfg), "net_xml": str(inet), "controlled_edges": "ALL_SIGNALIZED",
                        "strategy": st, "seed": sd, "step_length": 0.5,
                        "begin_s": 23400.0, "score_start_s": 25200.0, "end_s": 28800.0,
                        "fleet_profile": "berlin_2022_official", "time_to_teleport": "300", "rerouting": rer,
                        "save_link_map": (sd == 1001 and not rer),
                        "out_json": str(out_root / "panelC_intas_full" / rtag / st / f"seed_{sd}.json"),
                    })
        ireg_p = reg_dir / "intas_corridor_registry.json"
        if ireg_p.exists():
            ireg = json.loads(ireg_p.read_text(encoding="utf-8"))
            for c in ireg.get("corridors", []):
                cid = c["corridor_id"]
                edges = c.get("controlled_edges", c.get("edges", []))
                if not edges:
                    continue
                for st in FAST_STRATS:
                    if st == "no_eco":
                        continue
                    for sd in (1001, 1002, 1003):
                        pc2.append({
                            "job_id": f"panelC2_intas_{cid}_{st}_s{sd}", "city": "ingolstadt_intas",
                            "corridor_id": cid, "sumo_bin": sumo_bin, "sumocfg": str(icfg), "net_xml": str(inet),
                            "controlled_edges": edges, "strategy": st, "seed": sd, "step_length": 0.5,
                            "begin_s": 23400.0, "score_start_s": 25200.0, "end_s": 28800.0,
                            "fleet_profile": "berlin_2022_official", "time_to_teleport": "300", "rerouting": False,
                            "out_json": str(out_root / "panelC2_intas12_corridors" / cid / st / f"seed_{sd}.json"),
                        })
    _write_jsonl(mani_dir / "panelC_intas_full.jsonl", pc)
    _write_jsonl(mani_dir / "panelC2_intas12_corridors.jsonl", pc2)

    # Panel D & D2: Luxembourg LuST
    ldir = assets / "lust/LuSTScenario-master/scenario"
    if not ldir.exists():
        ldir = assets / "lust/scenario"
    lnet = ldir / "lust.net.xml"
    pd, pd2 = [], []
    if lnet.exists():
        for mode_tag, cfg_name in (("actuated", "due.actuated.sumocfg"), ("static", "due.static.sumocfg")):
            lcfg = ldir / cfg_name
            if not lcfg.exists():
                continue
            for rer in (False, True):
                rtag = "R" if rer else "F"
                for st in FAST_STRATS:
                    for sd in (1001, 1002, 1003):
                        pd.append({
                            "job_id": f"panelD_lust_{mode_tag}_{rtag}_{st}_s{sd}", "city": "luxembourg_lust",
                            "corridor_id": f"lust_{mode_tag}_{rtag}", "sumo_bin": sumo_bin,
                            "sumocfg": str(lcfg), "net_xml": str(lnet), "controlled_edges": "ALL_SIGNALIZED",
                            "strategy": st, "seed": sd, "step_length": 0.5,
                            "begin_s": 23400.0, "score_start_s": 25200.0, "end_s": 28800.0,
                            "fleet_profile": "berlin_2022_official", "time_to_teleport": "300", "rerouting": rer,
                            "save_link_map": (sd == 1001 and not rer),
                            "out_json": str(out_root / "panelD_lust_full" / f"{mode_tag}_{rtag}" / st / f"seed_{sd}.json"),
                        })
        lreg_p = reg_dir / "lust_corridor_registry.json"
        if lreg_p.exists():
            lreg = json.loads(lreg_p.read_text(encoding="utf-8"))
            for mode_tag, cfg_name in (("actuated", "due.actuated.sumocfg"), ("static", "due.static.sumocfg")):
                lcfg = ldir / cfg_name
                if not lcfg.exists():
                    continue
                for c in lreg.get("corridors", []):
                    cid = c["corridor_id"]
                    edges = c.get("controlled_edges", c.get("edges", []))
                    if not edges:
                        continue
                    for st in FAST_STRATS:
                        if st == "no_eco":
                            continue
                        for sd in (1001, 1002, 1003):
                            pd2.append({
                                "job_id": f"panelD2_lust_{mode_tag}_{cid}_{st}_s{sd}", "city": "luxembourg_lust",
                                "corridor_id": f"{cid}_{mode_tag}", "sumo_bin": sumo_bin,
                                "sumocfg": str(lcfg), "net_xml": str(lnet), "controlled_edges": edges,
                                "strategy": st, "seed": sd, "step_length": 0.5,
                                "begin_s": 23400.0, "score_start_s": 25200.0, "end_s": 28800.0,
                                "fleet_profile": "berlin_2022_official", "time_to_teleport": "300", "rerouting": False,
                                "out_json": str(out_root / "panelD2_lust8_corridors" / mode_tag / cid / st / f"seed_{sd}.json"),
                            })
    _write_jsonl(mani_dir / "panelD_lust_full.jsonl", pd)
    _write_jsonl(mani_dir / "panelD2_lust8_corridors.jsonl", pd2)

    # Panel E: Static twin + Penetration + Human compliance + 2025-2050 BEV
    pe = []
    sdir = assets / "berlin_mitte_static_5seed_v5"
    mcorrs = _discover_berlin(assets, "berlin_mitte_corridors_100pct")
    for cid, _n, _c, edges in mcorrs:
        cands_n = list((sdir / cid).glob("*.net.xml")) if (sdir / cid).exists() else []
        cands_c = list((sdir / cid).glob("*.sumocfg")) if (sdir / cid).exists() else []
        if not (cands_n and cands_c):
            continue
        for st in FAST_STRATS:
            for sd in (1001, 1002, 1003):
                pe.append({
                    "job_id": f"panelE_static_{cid}_{st}_s{sd}", "city": "berlin_static_twin",
                    "corridor_id": cid, "sumo_bin": sumo_bin, "sumocfg": str(cands_c[0]), "net_xml": str(cands_n[0]),
                    "controlled_edges": edges, "strategy": st, "seed": sd, "step_length": 0.5,
                    "begin_s": 23400.0, "score_start_s": 25200.0, "end_s": 28800.0,
                    "fleet_profile": "berlin_2022_official", "time_to_teleport": "-1", "rerouting": False,
                    "out_json": str(out_root / "panelE_static_twin" / cid / st / f"seed_{sd}.json"),
                })
    pen_targets = []
    if mcfg.exists() and mnet.exists():
        pen_targets.append(("berlin_mitte_full", mnet, mcfg, "ALL_SIGNALIZED", "120"))
    for cid, net_xml, sumocfg, edges in mcorrs:
        if cid in ("berlin_mitte_c01", "berlin_mitte_c08"):
            pen_targets.append((cid, net_xml, sumocfg, edges, "-1"))
    for tid, tnet, tcfg, tedges, ttele in pen_targets:
        for pen in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
            for st in ("glosa_std", "glidepath_ead", "glosa_di", "glidepath_di"):
                for sd in (1001, 1002, 1003):
                    pe.append({
                        "job_id": f"panelE_pen_{tid}_{st}_p{int(pen*100)}_s{sd}", "city": "berlin_penetration",
                        "corridor_id": tid, "sumo_bin": sumo_bin, "sumocfg": str(tcfg), "net_xml": str(tnet),
                        "controlled_edges": tedges, "strategy": st, "seed": sd, "penetration": pen,
                        "step_length": 0.5, "begin_s": 23400.0, "score_start_s": 25200.0, "end_s": 28800.0,
                        "fleet_profile": "berlin_2022_official", "time_to_teleport": ttele, "rerouting": False,
                        "out_json": str(out_root / "panelE_penetration" / tid / st / f"p{int(pen*100)}_s{sd}.json"),
                    })
    comp_grid = [
        ("comp50", 0.50, 0.0, 0.0), ("comp75", 0.75, 0.0, 0.0),
        ("lag1s", 1.0, 1.0, 0.0), ("lag2s", 1.0, 2.0, 0.0),
        ("noise05", 1.0, 0.0, 0.5), ("noise10", 1.0, 0.0, 1.0),
        ("realistic_human", 0.75, 1.0, 0.5),
    ]
    for tid, tnet, tcfg, tedges, ttele in pen_targets[:2]:
        for ctag, comp, lag, nse in comp_grid:
            for st in ("glosa_std", "glidepath_ead", "glosa_di", "glidepath_di"):
                for sd in (1001, 1002, 1003):
                    pe.append({
                        "job_id": f"panelE_human_{tid}_{st}_{ctag}_s{sd}", "city": "berlin_human_compliance",
                        "corridor_id": tid, "sumo_bin": sumo_bin, "sumocfg": str(tcfg), "net_xml": str(tnet),
                        "controlled_edges": tedges, "strategy": st, "seed": sd,
                        "compliance": comp, "lag_s": lag, "noise_mps": nse,
                        "step_length": 0.5, "begin_s": 23400.0, "score_start_s": 25200.0, "end_s": 28800.0,
                        "fleet_profile": "berlin_2022_official", "time_to_teleport": ttele, "rerouting": False,
                        "out_json": str(out_root / "panelE_human" / tid / st / f"{ctag}_s{sd}.json"),
                    })
    bev_targets = []
    if mcfg.exists() and mnet.exists():
        bev_targets.append(("berlin_mitte_full", mnet, mcfg, "120"))
    if icfg.exists() and inet.exists():
        bev_targets.append(("intas_full", inet, icfg, "300"))
    if (ldir / "due.actuated.sumocfg").exists() and lnet.exists():
        bev_targets.append(("lust_actuated_full", lnet, ldir / "due.actuated.sumocfg", "300"))
    for tid, tnet, tcfg, ttele in bev_targets:
        for fp in ("berlin_2030_bev25", "berlin_2035_bev50", "berlin_2040_bev75", "bev_only"):
            for st in ("no_eco", "glosa_std", "glidepath_ead", "glosa_di", "glidepath_di"):
                for sd in (1001, 1002, 1003):
                    pe.append({
                        "job_id": f"panelE_bev_{tid}_{fp}_{st}_s{sd}", "city": "multi_city_electrification",
                        "corridor_id": tid, "sumo_bin": sumo_bin, "sumocfg": str(tcfg), "net_xml": str(tnet),
                        "controlled_edges": "ALL_SIGNALIZED", "strategy": st, "seed": sd,
                        "step_length": 0.5, "begin_s": 23400.0, "score_start_s": 25200.0, "end_s": 28800.0,
                        "fleet_profile": fp, "time_to_teleport": ttele, "rerouting": False,
                        "out_json": str(out_root / "panelE_bev" / tid / fp / st / f"seed_{sd}.json"),
                    })
    _write_jsonl(mani_dir / "panelE_curves_static_bev.jsonl", pe)


if __name__ == "__main__":
    main()