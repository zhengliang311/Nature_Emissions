#!/usr/bin/env python3
"""Stage V7-5 Helper: Extract Verified Regime-Stratified Capacity, Speed & Pure Kinematic
Micro-Residual Transfer Factors Directly from Stage V7-2 Panel A JSONs.

Physical definitions (zero double counting with macroscopic MATSim):
  - Saturation regimes match v7_5_citywide_matsim_coupler.py identically:
      * regime_I_subcritical    : M_cap < 0.45 and ctrl_occ < 10%
      * regime_II_transitional  : 0.45 <= M_cap < 0.72 (or 10% <= ctrl_occ < 20%)
      * regime_III_critical     : M_cap >= 0.72 or ctrl_occ >= 20%
  - Capacity factor fc = (Q_x / g_dur)_trt / (Q_x / g_dur)_base (true discharge rate per second
    of green, clipped to [0.65, 1.05]), using median across paired seeds for robustness against
    single-seed gridlock bifurcations while also recording IQR & mean.
  - Speed factor fv = v_ctrl_trt / v_ctrl_base (controlled-corridor space-mean speed ratio).
  - Pure kinematic stop-avoidance residual micro_co2_mult:
      ratio of SUMO controlled CO2/km change divided by the speed-only HBEFA4.2 expectation,
      isolating the sub-link acceleration-smoothing effect that macro MATSim cannot resolve
      (avoiding any double counting of queuing delay already captured by fc, fv).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

BASE = Path("/home/zhengliang01/scheduleurm_work/Nature_Emissions_stage7")
OUT_ROOT = BASE / "05_experiment_runs/stage10_v7_rebirth"
PHYS_PATH = OUT_ROOT / "V7_3_BERLIN32_EXANTE_PHYSICS.json"
MANI_PATH = OUT_ROOT / "manifests/panelA_berlin32_fast.jsonl"
OUT_XFER = OUT_ROOT / "summaries/V7_5_EMPIRICAL_TRANSFER_FACTORS.json"


def classify_corridor_regime(phys: dict[str, Any]) -> str:
    bm = phys.get("baseline_traffic_physics", {})
    ctrl_occ = float(bm.get("ctrl", {}).get("max_occ", 0.0))
    m_rho = float(phys.get("manifest_max_rho0", ctrl_occ / 50.0))
    if m_rho >= 0.72 or ctrl_occ >= 20.0:
        return "regime_III_critical"
    if m_rho >= 0.45 or ctrl_occ >= 10.0:
        return "regime_II_transitional"
    return "regime_I_subcritical"


def _discharge_rate(d: dict[str, Any]) -> float | None:
    dt = d.get("detector_telemetry", {})
    qx = dt.get("mean_qx_exits")
    gd = dt.get("mean_green_dur_s")
    if qx is not None and gd is not None and float(qx) > 0.1 and float(gd) > 2.0:
        return float(qx) / float(gd)
    return None


def _ctrl_mean_speed_mps(d: dict[str, Any]) -> float:
    ex = d.get("emissions_xml", {})
    vkt_m = float(ex.get("ctrl_vkt_km", 0.0)) * 1000.0
    # Use MFD space-mean speed during scoring window [25200, 28800)
    mfd = [r for r in d.get("mfd_30s_series", []) if r.get("t_s", 0.0) >= 25200.0 and r.get("N_running", 0) > 0]
    if mfd:
        v_kmh = float(np.mean([r["P_veh_km_h"] / max(r["N_running"], 1.0) for r in mfd]))
        return max(1.0, v_kmh / 3.6)
    return max(1.0, vkt_m / 3600.0)


def main() -> None:
    sys.path.insert(0, str(BASE / "scripts/stage7_ns_hardcore"))
    sys.path.insert(0, str(BASE / "scripts/stage2_breakthrough"))
    import stage7_controllers as s7
    import stage2_1_berlin_outer_loop_coupler as s21

    s12 = s7.load_frozen_stage1_2(BASE)
    hbefa_map = BASE / "04_simulation_assets/emissions/hbefa42_exact_emissions_map.json"
    acc = s21.HBEFA42StateAccountant(hbefa_map, "berlin_2022_official", s12.FLEET_PROFILES)

    phys_all = json.loads(PHYS_PATH.read_text(encoding="utf-8"))
    jobs = [json.loads(ln) for ln in MANI_PATH.read_text(encoding="utf-8").splitlines() if ln.strip()]
    by_key: dict[tuple[str, str, int], dict[str, Any]] = {}
    for j in jobs:
        p = Path(j["out_json"])
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            by_key[(d["corridor_id"], d["strategy"], int(d["seed"]))] = d

    strats = ["glosa_std", "glidepath_ead", "queue_ead", "glosa_di", "glidepath_di", "queue_di", "eco_2ch_pure_red"]
    regimes = ["regime_I_subcritical", "regime_II_transitional", "regime_III_critical"]
    regime_corrs = {rk: [c for c, p in sorted(phys_all.items()) if classify_corridor_regime(p) == rk] for rk in regimes}
    print("Regime corridor counts:", {rk: len(v) for rk, v in regime_corrs.items()}, flush=True)

    out: dict[str, Any] = {
        "schema": "v7_5_empirical_transfer_factors_v2",
        "regime_corridors": regime_corrs,
        "strategies": {},
    }

    for st in strats:
        st_rec: dict[str, Any] = {}
        for rk in regimes:
            fcs, fvs, micro_res_mults, raw_co2_ratios = [], [], [], []
            for cid in regime_corrs[rk]:
                c_fcs, c_fvs, c_mres, c_raw = [], [], [], []
                for sd in range(1001, 1011):
                    b = by_key.get((cid, "no_eco", sd))
                    t = by_key.get((cid, st, sd))
                    if not b or not t:
                        continue
                    # 1. True green discharge rate ratio q_sat = Qx / g_dur
                    bq = _discharge_rate(b)
                    tq = _discharge_rate(t)
                    if bq is not None and tq is not None:
                        fc = float(np.clip(tq / bq, 0.65, 1.05))
                    else:
                        bg = np.mean([r["G_outflow_veh_h"] for r in b.get("mfd_30s_series", []) if r["t_s"] >= 25200.0] or [1.0])
                        tg = np.mean([r["G_outflow_veh_h"] for r in t.get("mfd_30s_series", []) if r["t_s"] >= 25200.0] or [1.0])
                        fc = float(np.clip(tg / max(bg, 1.0), 0.65, 1.05))
                    # 2. Space-mean speed ratio fv
                    bv = _ctrl_mean_speed_mps(b)
                    tv = _ctrl_mean_speed_mps(t)
                    fv = float(np.clip(tv / max(bv, 0.5), 0.75, 1.05))
                    # 3. Raw SUMO controlled CO2/km ratio vs HBEFA4.2 macro speed-only ratio -> pure kinematic residual!
                    bc_km = float(b["emissions_xml"]["ctrl_total_co2_kg"]) / max(float(b["emissions_xml"]["ctrl_vkt_km"]), 1.0)
                    tc_km = float(t["emissions_xml"]["ctrl_total_co2_kg"]) / max(float(t["emissions_xml"]["ctrl_vkt_km"]), 1.0)
                    raw_ratio = float(np.clip(tc_km / max(bc_km, 1e-6), 0.85, 1.25))
                    # Macro HBEFA4.2 prediction for 1 km at bv vs tv (vf=13.89 m/s urban arterial)
                    mb, _, _ = acc.link_emissions(1.0, 1000.0, 1000.0 / bv, 13.89, 1.0)
                    mt, _, _ = acc.link_emissions(1.0, 1000.0, 1000.0 / tv, 13.89, 1.0)
                    macro_ratio = max(0.5, mt / max(mb, 1e-6))
                    pure_kin = float(np.clip(raw_ratio / macro_ratio, 0.90, 1.08))
                    c_fcs.append(fc)
                    c_fvs.append(fv)
                    c_mres.append(pure_kin)
                    c_raw.append(raw_ratio)
                if c_fcs:
                    # Corridor-level seed median prevents single-seed gridlock noise from dominating
                    fcs.append(float(np.median(c_fcs)))
                    fvs.append(float(np.median(c_fvs)))
                    micro_res_mults.append(float(np.median(c_mres)))
                    raw_co2_ratios.append(float(np.median(c_raw)))
            fc_val = float(np.mean(fcs)) if fcs else 1.0
            fv_val = float(np.mean(fvs)) if fvs else 1.0
            mk_val = float(np.mean(micro_res_mults)) if micro_res_mults else 1.0
            st_rec[rk] = {
                "n_corridors": len(fcs),
                "fc": round(fc_val, 4),
                "fc_iqr": [round(float(np.percentile(fcs, 25)), 4), round(float(np.percentile(fcs, 75)), 4)] if fcs else [1.0, 1.0],
                "fv": round(fv_val, 4),
                "micro_co2_mult": round(mk_val, 4),
                "raw_ctrl_co2_per_km_ratio": round(float(np.mean(raw_co2_ratios)), 4) if raw_co2_ratios else 1.0,
                "fc_alpha_slope": round(-0.20 * max(0.0, 1.0 - fc_val), 4) if rk == "regime_III_critical" else 0.0,
            }
        out["strategies"][st] = st_rec
        out[st] = st_rec

    OUT_XFER.parent.mkdir(parents=True, exist_ok=True)
    OUT_XFER.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"WROTE {OUT_XFER}", flush=True)
    for st in strats:
        print(f"  {st:16s}:", {rk: (out[st][rk]["n_corridors"], out[st][rk]["fc"], out[st][rk]["fv"], out[st][rk]["micro_co2_mult"]) for rk in regimes}, flush=True)


if __name__ == "__main__":
    main()
