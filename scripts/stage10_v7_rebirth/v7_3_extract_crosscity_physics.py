#!/usr/bin/env python3
"""Stage V7-3 (Step B): Extract Strictly Ex-Ante Physical & Topological Features
across ALL 12 Ingolstadt (InTAS) corridors + ALL 8 Luxembourg (LuST actuated & static) corridors!

Runs 1 fast pure-SUMO baseline edgeData per city (~10-20s each) and applies the EXACT same
extract_corridor_physics() function used for Berlin 32 corridors -> zero-shot cross-city feature table!
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v7_3_extract_physics_features as v7p

BASE = Path("/home/zhengliang01/scheduleurm_work/Nature_Emissions_stage7")
SUMO_BIN = "/home/zhengliang01/scheduleurm_work/Nature_Emissions_runtime_20261015/python/bin/sumo"
ASSETS = BASE / "04_simulation_assets/sumo"
CACHE_DIR = BASE / "05_experiment_runs/stage10_v7_rebirth/v7_3_baseline_edgedata_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    out_rows: dict[str, Any] = {}

    # 1. Ingolstadt InTAS (12 corridors)
    intas_dir = ASSETS / "intas/scenario"
    intas_net = intas_dir / "ingolstadt.net.xml"
    intas_cfg = intas_dir / "InTAS_buildings.sumocfg"
    intas_reg_p = BASE / "05_experiment_runs/stage2_breakthrough_20261204/intas_corridor_registry.json"
    if intas_reg_p.exists() and intas_net.exists() and intas_cfg.exists():
        print("[InTAS] Running fast pure-SUMO baseline edgeData...", flush=True)
        ed_intas = v7p._run_fast_baseline_edgedata(SUMO_BIN, intas_cfg, CACHE_DIR / "intas_full_base_tr.xml", teleport_s="300", step_s="1.0")
        ireg = json.loads(intas_reg_p.read_text(encoding="utf-8"))
        for c in ireg.get("corridors", []):
            cid = c["corridor_id"]
            edges = c.get("controlled_edges", c.get("edges", []))
            if not edges:
                continue
            feat = v7p.extract_corridor_physics(cid, intas_net, edges, ed_intas)
            feat["city"] = "ingolstadt_intas"
            for k in ("mean_rho0", "max_rho0", "mean_gc", "mean_flow_veh_h", "speed_ratio"):
                if k in c:
                    feat[f"manifest_{k}"] = c[k]
            out_rows[f"intas::{cid}"] = feat
            bm = feat.get("baseline_traffic_physics", {})
            print(f"  EXTRACTED intas::{cid:12s} phi={bm.get('phi_spill_cycle_storage_ratio', 0):.3f} psi_occ={bm.get('psi_topo_occ_diff', 0):+.3f} gamma={bm.get('gamma_act_gapout_suscept', 0):.3f}", flush=True)

    # 2. Luxembourg LuST (8 corridors, native actuated & native static)
    lust_dir = ASSETS / "lust/LuSTScenario-master/scenario"
    lust_net = lust_dir / "lust.net.xml"
    lust_reg_p = BASE / "05_experiment_runs/stage7_ns_hardcore_20261208/w4_1a_lust/lust_corridor_registry.json"
    if lust_reg_p.exists() and lust_net.exists():
        lreg = json.loads(lust_reg_p.read_text(encoding="utf-8"))
        for mode_tag, cfg_name in (("actuated", "due.actuated.sumocfg"), ("static", "due.static.sumocfg")):
            lcfg = lust_dir / cfg_name
            if not lcfg.exists():
                continue
            print(f"[LuST {mode_tag}] Running fast pure-SUMO baseline edgeData...", flush=True)
            ed_lust = v7p._run_fast_baseline_edgedata(SUMO_BIN, lcfg, CACHE_DIR / f"lust_{mode_tag}_base_tr.xml", teleport_s="300", step_s="1.0")
            for c in lreg.get("corridors", []):
                cid = c["corridor_id"]
                edges = c.get("controlled_edges", c.get("edges", []))
                if not edges:
                    continue
                feat = v7p.extract_corridor_physics(f"{cid}_{mode_tag}", lust_net, edges, ed_lust)
                feat["city"] = f"luxembourg_lust_{mode_tag}"
                if mode_tag == "static":
                    feat["act_tls_share"] = 0.0
                    feat["n_act_tls"] = 0
                    if "baseline_traffic_physics" in feat:
                        feat["baseline_traffic_physics"]["gamma_act_gapout_suscept"] = 0.0
                for k in ("mean_rho0", "max_rho0", "mean_gc", "mean_flow_veh_h", "speed_ratio"):
                    if k in c:
                        feat[f"manifest_{k}"] = c[k]
                out_rows[f"lust_{mode_tag}::{cid}"] = feat
                bm = feat.get("baseline_traffic_physics", {})
                print(f"  EXTRACTED lust_{mode_tag}::{cid:10s} phi={bm.get('phi_spill_cycle_storage_ratio', 0):.3f} psi_occ={bm.get('psi_topo_occ_diff', 0):+.3f} gamma={bm.get('gamma_act_gapout_suscept', 0):.3f}", flush=True)

    out_p = BASE / "05_experiment_runs/stage10_v7_rebirth/V7_3_CROSSCITY20_EXANTE_PHYSICS.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(dict(sorted(out_rows.items())), indent=2), encoding="utf-8")
    print(f"WROTE {out_p} ({len(out_rows)} corridor-mode entries)", flush=True)


if __name__ == "__main__":
    main()
