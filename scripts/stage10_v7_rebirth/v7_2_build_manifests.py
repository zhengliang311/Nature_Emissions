#!/usr/bin/env python3
"""Stage V7-2 / V7-4 Manifest Builder for Ultra-Parallel HPC Execution (node001-node007).

Builds clean JSONL manifests under:
  /home/zhengliang01/scheduleurm_work/Nature_Emissions_stage7/05_experiment_runs/stage10_v7_rebirth/manifests/

Manifests created:
  1. panelA_berlin32_fast.jsonl       : 32 Berlin corridors x 8 closed-form strategies x 5 seeds (10 on M-01)
  2. panelA_berlin32_mpc.jsonl        : 32 Berlin corridors x 2 SLSQP Eco-MPC strategies (eco_mpc_opt, eco_mpc_di) x 5 seeds
  3. panelB_berlin_mitte_dist.jsonl   : Full-district berlin_mitte_best (ALL_SIGNALIZED, link_map=True) x 8 fast x 5 seeds
  4. panelC_intas_full.jsonl          : Full-city Ingolstadt InTAS (ALL_SIGNALIZED, F & R, link_map=True) x 8 fast x 3 seeds
  5. panelD_lust_full.jsonl           : Full-city Luxembourg LuST (native actuated & static, F & R, link_map=True) x 8 fast x 3 seeds
  6. panelE_curves_static_bev.jsonl   : Berlin-Mitte static-signal twin (14 corridors) + Penetration (10%-100%) +
                                        Human compliance/lag/noise + 2025-2050 BEV electrification (25/50/75/100%)
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

BASE = Path("/home/zhengliang01/scheduleurm_work/Nature_Emissions_stage7")
SUMO_BIN = "/home/zhengliang01/scheduleurm_work/Nature_Emissions_runtime_20261015/python/bin/sumo"
ASSETS = BASE / "04_simulation_assets/sumo"
OUT_ROOT = BASE / "05_experiment_runs/stage10_v7_rebirth"
MANI_DIR = OUT_ROOT / "manifests"
MANI_DIR.mkdir(parents=True, exist_ok=True)

FAST_STRATS = [
    "no_eco",
    "glosa_std",
    "glidepath_ead",
    "queue_ead",
    "glosa_di",
    "glidepath_di",
    "queue_di",
    "eco_2ch_pure_red",
]
MPC_STRATS = ["eco_mpc_opt", "eco_mpc_di"]


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text("\n".join(json.dumps(r) for r in rows) + ("\n" if rows else ""), encoding="utf-8")
    print(f"WROTE {path.name:36s} : {len(rows):5d} jobs", flush=True)


def _discover_berlin_corridors(subdir: str) -> list[tuple[str, Path, Path, list[str]]]:
    root = ASSETS / subdir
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
    # ------------------------------------------------------------------
    # Panel A: All 32 Berlin Corridors (14 Mitte + 12 Sat + 6 Midband)
    # ------------------------------------------------------------------
    berlin32 = (
        _discover_berlin_corridors("berlin_mitte_corridors_100pct")
        + _discover_berlin_corridors("berlin_sat_corridors_100pct")
        + _discover_berlin_corridors("berlin_midband_corridors_100pct")
    )
    panel_a_fast: list[dict[str, Any]] = []
    panel_a_mpc: list[dict[str, Any]] = []
    for cid, net_xml, sumocfg, edges in berlin32:
        seeds = list(range(1001, 1011)) if cid == "berlin_mitte_c01" else list(range(1001, 1006))
        for st in FAST_STRATS:
            for sd in seeds:
                panel_a_fast.append({
                    "job_id": f"panelA_{cid}_{st}_s{sd}",
                    "city": "berlin",
                    "corridor_id": cid,
                    "sumo_bin": SUMO_BIN,
                    "sumocfg": str(sumocfg),
                    "net_xml": str(net_xml),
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
                    "save_link_map": (sd == 1001 and cid in ("berlin_mitte_c01", "berlin_sat_c04", "berlin_sat_c06", "berlin_mid_c01")),
                    "out_json": str(OUT_ROOT / "panelA_berlin32" / cid / st / f"seed_{sd}.json"),
                })
        for st in MPC_STRATS:
            for sd in range(1001, 1006):
                panel_a_mpc.append({
                    "job_id": f"panelA_{cid}_{st}_s{sd}",
                    "city": "berlin",
                    "corridor_id": cid,
                    "sumo_bin": SUMO_BIN,
                    "sumocfg": str(sumocfg),
                    "net_xml": str(net_xml),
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
                    "save_link_map": (sd == 1001 and cid == "berlin_mitte_c01"),
                    "out_json": str(OUT_ROOT / "panelA_berlin32" / cid / st / f"seed_{sd}.json"),
                })
    _write_jsonl(MANI_DIR / "panelA_berlin32_fast.jsonl", panel_a_fast)
    _write_jsonl(MANI_DIR / "panelA_berlin32_mpc.jsonl", panel_a_mpc)

    # ------------------------------------------------------------------
    # Panel B: Full-District Berlin-Mitte (ALL_SIGNALIZED, link_map=True)
    # ------------------------------------------------------------------
    mitte_dir = ASSETS / "berlin_mitte_best"
    mitte_cfg = mitte_dir / "berlin-mitte.local.sumocfg"
    if not mitte_cfg.exists():
        mitte_cfg = mitte_dir / "berlin-mitte.original.sumocfg"
    mitte_net = mitte_dir / "berlin.net.xml"
    panel_b: list[dict[str, Any]] = []
    if mitte_cfg.exists() and mitte_net.exists():
        for rer in (False, True):
            rtag = "R" if rer else "F"
            seeds = [1001, 1002, 1003, 1004, 1005] if not rer else [1001, 1002, 1003]
            for st in FAST_STRATS:
                for sd in seeds:
                    panel_b.append({
                        "job_id": f"panelB_berlin_mitte_{rtag}_{st}_s{sd}",
                        "city": "berlin_mitte_district",
                        "corridor_id": f"berlin_mitte_full_{rtag}",
                        "sumo_bin": SUMO_BIN,
                        "sumocfg": str(mitte_cfg),
                        "net_xml": str(mitte_net),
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
    _write_jsonl(MANI_DIR / "panelB_berlin_mitte_dist.jsonl", panel_b)

    # ------------------------------------------------------------------
    # Panel C: Full-City Ingolstadt (InTAS, ALL_SIGNALIZED, F & R)
    # ------------------------------------------------------------------
    intas_dir = ASSETS / "intas/scenario"
    intas_cfg = intas_dir / "InTAS_buildings.sumocfg"
    intas_net = intas_dir / "ingolstadt.net.xml"
    panel_c: list[dict[str, Any]] = []
    if intas_cfg.exists() and intas_net.exists():
        for rer in (False, True):
            rtag = "R" if rer else "F"
            for st in FAST_STRATS:
                for sd in (1001, 1002, 1003):
                    panel_c.append({
                        "job_id": f"panelC_intas_{rtag}_{st}_s{sd}",
                        "city": "ingolstadt_intas",
                        "corridor_id": f"intas_full_{rtag}",
                        "sumo_bin": SUMO_BIN,
                        "sumocfg": str(intas_cfg),
                        "net_xml": str(intas_net),
                        "controlled_edges": "ALL_SIGNALIZED",
                        "strategy": st,
                        "seed": sd,
                        "step_length": 0.5,
                        "begin_s": 23400.0,
                        "score_start_s": 25200.0,
                        "end_s": 28800.0,
                        "fleet_profile": "berlin_2022_official",
                        "time_to_teleport": "300",
                        "rerouting": rer,
                        "save_link_map": (sd == 1001),
                        "out_json": str(OUT_ROOT / "panelC_intas_full" / rtag / st / f"seed_{sd}.json"),
                    })
    _write_jsonl(MANI_DIR / "panelC_intas_full.jsonl", panel_c)

    # ------------------------------------------------------------------
    # Panel D: Full-City Luxembourg (LuST, Native Actuated & Static, F & R)
    # ------------------------------------------------------------------
    lust_dir = ASSETS / "lust/LuSTScenario-master/scenario"
    lust_net = lust_dir / "lust.net.xml"
    panel_d: list[dict[str, Any]] = []
    for mode_tag, cfg_name in (("actuated", "due.actuated.sumocfg"), ("static", "due.static.sumocfg")):
        lcfg = lust_dir / cfg_name
        if not (lcfg.exists() and lust_net.exists()):
            continue
        for rer in (False, True):
            rtag = "R" if rer else "F"
            for st in FAST_STRATS:
                for sd in (1001, 1002, 1003):
                    panel_d.append({
                        "job_id": f"panelD_lust_{mode_tag}_{rtag}_{st}_s{sd}",
                        "city": "luxembourg_lust",
                        "corridor_id": f"lust_{mode_tag}_{rtag}",
                        "sumo_bin": SUMO_BIN,
                        "sumocfg": str(lcfg),
                        "net_xml": str(lust_net),
                        "controlled_edges": "ALL_SIGNALIZED",
                        "strategy": st,
                        "seed": sd,
                        "step_length": 0.5,
                        "begin_s": 23400.0,
                        "score_start_s": 25200.0,
                        "end_s": 28800.0,
                        "fleet_profile": "berlin_2022_official",
                        "time_to_teleport": "300",
                        "rerouting": rer,
                        "save_link_map": (sd == 1001),
                        "out_json": str(OUT_ROOT / "panelD_lust_full" / f"{mode_tag}_{rtag}" / st / f"seed_{sd}.json"),
                    })
    _write_jsonl(MANI_DIR / "panelD_lust_full.jsonl", panel_d)

    # ------------------------------------------------------------------
    # Panel C2 & D2: 12 InTAS Corridors & 8 LuST Corridors (Zero-Shot Cross-City Transfer!)
    # ------------------------------------------------------------------
    panel_c2: list[dict[str, Any]] = []
    intas_reg_p = BASE / "05_experiment_runs/stage2_breakthrough_20261204/intas_corridor_registry.json"
    if intas_reg_p.exists() and intas_cfg.exists() and intas_net.exists():
        ireg = json.loads(intas_reg_p.read_text(encoding="utf-8"))
        for c in ireg.get("corridors", []):
            cid = c["corridor_id"]
            edges = c.get("controlled_edges", c.get("edges", []))
            if not edges:
                continue
            for st in FAST_STRATS:
                if st == "no_eco":
                    continue  # shared full-city no_eco baseline already in panelC_intas_full!
                for sd in (1001, 1002, 1003):
                    panel_c2.append({
                        "job_id": f"panelC2_intas_{cid}_{st}_s{sd}",
                        "city": "ingolstadt_intas",
                        "corridor_id": cid,
                        "sumo_bin": SUMO_BIN,
                        "sumocfg": str(intas_cfg),
                        "net_xml": str(intas_net),
                        "controlled_edges": edges,
                        "strategy": st,
                        "seed": sd,
                        "step_length": 0.5,
                        "begin_s": 23400.0,
                        "score_start_s": 25200.0,
                        "end_s": 28800.0,
                        "fleet_profile": "berlin_2022_official",
                        "time_to_teleport": "300",
                        "rerouting": False,
                        "out_json": str(OUT_ROOT / "panelC2_intas12_corridors" / cid / st / f"seed_{sd}.json"),
                    })
    _write_jsonl(MANI_DIR / "panelC2_intas12_corridors.jsonl", panel_c2)

    panel_d2: list[dict[str, Any]] = []
    lust_reg_p = BASE / "05_experiment_runs/stage7_ns_hardcore_20261208/w4_1a_lust/lust_corridor_registry.json"
    if lust_reg_p.exists() and lust_net.exists():
        lreg = json.loads(lust_reg_p.read_text(encoding="utf-8"))
        for mode_tag, cfg_name in (("actuated", "due.actuated.sumocfg"), ("static", "due.static.sumocfg")):
            lcfg = lust_dir / cfg_name
            if not lcfg.exists():
                continue
            for c in lreg.get("corridors", []):
                cid = c["corridor_id"]
                edges = c.get("controlled_edges", c.get("edges", []))
                if not edges:
                    continue
                for st in FAST_STRATS:
                    if st == "no_eco":
                        continue  # shared baseline already in panelD_lust_full!
                    for sd in (1001, 1002, 1003):
                        panel_d2.append({
                            "job_id": f"panelD2_lust_{mode_tag}_{cid}_{st}_s{sd}",
                            "city": "luxembourg_lust",
                            "corridor_id": f"{cid}_{mode_tag}",
                            "sumo_bin": SUMO_BIN,
                            "sumocfg": str(lcfg),
                            "net_xml": str(lust_net),
                            "controlled_edges": edges,
                            "strategy": st,
                            "seed": sd,
                            "step_length": 0.5,
                            "begin_s": 23400.0,
                            "score_start_s": 25200.0,
                            "end_s": 28800.0,
                            "fleet_profile": "berlin_2022_official",
                            "time_to_teleport": "300",
                            "rerouting": False,
                            "out_json": str(OUT_ROOT / "panelD2_lust8_corridors" / mode_tag / cid / st / f"seed_{sd}.json"),
                        })
    _write_jsonl(MANI_DIR / "panelD2_lust8_corridors.jsonl", panel_d2)

    # ------------------------------------------------------------------
    # Panel E: Static-Signal Twin (14 Mitte) + Penetration + Compliance + BEV
    # ------------------------------------------------------------------
    panel_e: list[dict[str, Any]] = []
    # E1: Berlin-Mitte 14 corridors STATIC-SIGNAL twin (causal actuated vs static isolation!)
    static_dir = ASSETS / "berlin_mitte_static_5seed_v5"
    mitte_corrs = _discover_berlin_corridors("berlin_mitte_corridors_100pct")
    for cid, _n, _c, edges in mitte_corrs:
        s_net = static_dir / cid / f"{cid}.net.xml"
        s_cfg = static_dir / cid / f"{cid}.sumocfg"
        if not (s_net.exists() and s_cfg.exists()):
            # Check alternative naming inside static_dir
            cands_n = list((static_dir / cid).glob("*.net.xml")) if (static_dir / cid).exists() else []
            cands_c = list((static_dir / cid).glob("*.sumocfg")) if (static_dir / cid).exists() else []
            if cands_n and cands_c:
                s_net, s_cfg = cands_n[0], cands_c[0]
            else:
                continue
        for st in FAST_STRATS:
            for sd in (1001, 1002, 1003):
                panel_e.append({
                    "job_id": f"panelE_static_{cid}_{st}_s{sd}",
                    "city": "berlin_static_twin",
                    "corridor_id": cid,
                    "sumo_bin": SUMO_BIN,
                    "sumocfg": str(s_cfg),
                    "net_xml": str(s_net),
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

    # E2: Penetration curve (10%..90% in 10% steps; 0% & 100% are in Panels A/B)
    pen_targets = []
    if mitte_cfg.exists() and mitte_net.exists():
        pen_targets.append(("berlin_mitte_full", mitte_net, mitte_cfg, "ALL_SIGNALIZED", "120"))
    for cid, net_xml, sumocfg, edges in mitte_corrs:
        if cid in ("berlin_mitte_c01", "berlin_mitte_c08"):
            pen_targets.append((cid, net_xml, sumocfg, edges, "-1"))
    for tid, tnet, tcfg, tedges, ttele in pen_targets:
        for pen in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
            for st in ("glosa_std", "glidepath_ead", "glosa_di", "glidepath_di"):
                for sd in (1001, 1002, 1003):
                    panel_e.append({
                        "job_id": f"panelE_pen_{tid}_{st}_p{int(pen*100)}_s{sd}",
                        "city": "berlin_penetration",
                        "corridor_id": tid,
                        "sumo_bin": SUMO_BIN,
                        "sumocfg": str(tcfg),
                        "net_xml": str(tnet),
                        "controlled_edges": tedges,
                        "strategy": st,
                        "seed": sd,
                        "penetration": pen,
                        "step_length": 0.5,
                        "begin_s": 23400.0,
                        "score_start_s": 25200.0,
                        "end_s": 28800.0,
                        "fleet_profile": "berlin_2022_official",
                        "time_to_teleport": ttele,
                        "rerouting": False,
                        "out_json": str(OUT_ROOT / "panelE_penetration" / tid / st / f"p{int(pen*100)}_s{sd}.json"),
                    })

    # E3: Imperfect human compliance / execution lag / speed tracking noise
    comp_grid = [
        ("comp50", 0.50, 0.0, 0.0),
        ("comp75", 0.75, 0.0, 0.0),
        ("lag1s", 1.0, 1.0, 0.0),
        ("lag2s", 1.0, 2.0, 0.0),
        ("noise05", 1.0, 0.0, 0.5),
        ("noise10", 1.0, 0.0, 1.0),
        ("realistic_human", 0.75, 1.0, 0.5),
    ]
    for tid, tnet, tcfg, tedges, ttele in pen_targets[:2]:  # berlin_mitte_full + berlin_mitte_c01
        for ctag, comp, lag, nse in comp_grid:
            for st in ("glosa_std", "glidepath_ead", "glosa_di", "glidepath_di"):
                for sd in (1001, 1002, 1003):
                    panel_e.append({
                        "job_id": f"panelE_human_{tid}_{st}_{ctag}_s{sd}",
                        "city": "berlin_human_compliance",
                        "corridor_id": tid,
                        "sumo_bin": SUMO_BIN,
                        "sumocfg": str(tcfg),
                        "net_xml": str(tnet),
                        "controlled_edges": tedges,
                        "strategy": st,
                        "seed": sd,
                        "compliance": comp,
                        "lag_s": lag,
                        "noise_mps": nse,
                        "step_length": 0.5,
                        "begin_s": 23400.0,
                        "score_start_s": 25200.0,
                        "end_s": 28800.0,
                        "fleet_profile": "berlin_2022_official",
                        "time_to_teleport": ttele,
                        "rerouting": False,
                        "out_json": str(OUT_ROOT / "panelE_human" / tid / st / f"{ctag}_s{sd}.json"),
                    })

    # E4: 2025-2050 BEV Electrification Pathway (25%, 50%, 75%, 100% BEV) across all 3 cities!
    bev_targets = []
    if mitte_cfg.exists() and mitte_net.exists():
        bev_targets.append(("berlin_mitte_full", mitte_net, mitte_cfg, "120"))
    if intas_cfg.exists() and intas_net.exists():
        bev_targets.append(("intas_full", intas_net, intas_cfg, "300"))
    if (lust_dir / "due.actuated.sumocfg").exists() and lust_net.exists():
        bev_targets.append(("lust_actuated_full", lust_net, lust_dir / "due.actuated.sumocfg", "300"))
    for tid, tnet, tcfg, ttele in bev_targets:
        for fp in ("berlin_2030_bev25", "berlin_2035_bev50", "berlin_2040_bev75", "bev_only"):
            for st in ("no_eco", "glosa_std", "glidepath_ead", "glosa_di", "glidepath_di"):
                for sd in (1001, 1002, 1003):
                    panel_e.append({
                        "job_id": f"panelE_bev_{tid}_{fp}_{st}_s{sd}",
                        "city": "multi_city_electrification",
                        "corridor_id": tid,
                        "sumo_bin": SUMO_BIN,
                        "sumocfg": str(tcfg),
                        "net_xml": str(tnet),
                        "controlled_edges": "ALL_SIGNALIZED",
                        "strategy": st,
                        "seed": sd,
                        "step_length": 0.5,
                        "begin_s": 23400.0,
                        "score_start_s": 25200.0,
                        "end_s": 28800.0,
                        "fleet_profile": fp,
                        "time_to_teleport": ttele,
                        "rerouting": False,
                        "out_json": str(OUT_ROOT / "panelE_bev" / tid / fp / st / f"seed_{sd}.json"),
                    })
    _write_jsonl(MANI_DIR / "panelE_curves_static_bev.jsonl", panel_e)


if __name__ == "__main__":
    main()
