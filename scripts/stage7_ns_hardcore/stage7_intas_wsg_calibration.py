#!/usr/bin/env python3
"""Stage 7 (Wave 1.5B) — Empirical Calibration & 5-Fold Cross-Validation of Macro
Stop-and-Go Emission Weight w_sg(c) Using 100%-Scale 0.5-s InTAS Trajectories.

Compares against true 0.5-s trajectory-integrated HBEFA 4.2 link CO2 across every
active link of Ingolstadt (InTAS morning peak 07:00-08:00):
  1. Legacy heuristic: w_sg(c) = clip(0.15 + 0.65 * c, 0, 0.75)
  2. Pure cruise mean-speed lookup: w_sg(c) = 0  (quantifies trajectory information loss!)
  3. Calibrated global linear: w_sg(c) = clip(a + b * c, 0, 1)
  4. Calibrated road-class linear: separate (a_k, b_k) by free-flow speed bin (<=35, 35-55, >55 km/h)
  5. Calibrated smooth sigmoid/polynomial w_sg(c, v_free)

Outputs exact out-of-fold 5-fold CV R^2, MAE, RMSE, and citywide total CO2 mass bias (%).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from scipy.optimize import minimize


def load_hbefa_map_blended(map_path: Path, fleet_weights: dict[str, float] | None = None):
    raw = json.loads(map_path.read_text(encoding="utf-8"))
    classes = raw["classes"]
    # Official KBA 2022 passenger-car weights matching stage1_2 / MATSim coupler
    if fleet_weights is None:
        fleet_weights = {
            "HBEFA4/PC_petrol_Euro-4": 0.2872,
            "HBEFA4/PC_petrol_Euro-5": 0.1436,
            "HBEFA4/PC_petrol_Euro-6ab": 0.2000,
            "HBEFA4/PC_petrol_Euro-6d": 0.1398,
            "HBEFA4/PC_diesel_Euro-4": 0.0498,
            "HBEFA4/PC_diesel_Euro-5": 0.0601,
            "HBEFA4/PC_diesel_Euro-6ab": 0.0618,
            "HBEFA4/PC_diesel_Euro-6d": 0.0412,
            "HBEFA4/PC_BEV": 0.0165,
        }
    avail = {k: w for k, w in fleet_weights.items() if k in classes}
    wsum = sum(avail.values())
    avail = {k: w / wsum for k, w in avail.items()}

    def rate_gpkm(v_mps: float, accel_profile: list[tuple[float, float]]) -> float:
        """Return blended g CO2 / km at speed v_mps over weighted accelerations [(w, a), ...]."""
        v = max(0.0, min(36.0, v_mps))
        v0 = int(v // 2) * 2
        v1 = min(36, v0 + 2)
        wv = (v - v0) / 2.0 if v1 > v0 else 0.0
        gps = 0.0
        for wa_prof, a in accel_profile:
            a_c = max(-3.0, min(3.0, a))
            a0 = math.floor(a_c * 2.0) / 2.0
            a1 = min(3.0, a0 + 0.5)
            wa = (a_c - a0) / 0.5 if a1 > a0 else 0.0
            r_cls = 0.0
            for cname, wc in avail.items():
                g = classes[cname]["grid"]
                c00 = g[f"{v0:.1f},{a0:.1f}"]["CO2"]
                c10 = g[f"{v1:.1f},{a0:.1f}"]["CO2"]
                c01 = g[f"{v0:.1f},{a1:.1f}"]["CO2"]
                c11 = g[f"{v1:.1f},{a1:.1f}"]["CO2"]
                mg_s = (1 - wv) * (1 - wa) * c00 + wv * (1 - wa) * c10 + (1 - wv) * wa * c01 + wv * wa * c11
                r_cls += wc * (mg_s / 1000.0)
            gps += wa_prof * r_cls
        v_eff = max(v_mps, 0.5)
        return gps * (1000.0 / v_eff)  # g / km

    return rate_gpkm


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--sumo-bin", required=True)
    ap.add_argument("--seed", type=int, default=1001)
    ap.add_argument("--output-dir", default="05_experiment_runs/stage7_ns_hardcore_20261208/w1_5b_wsg_calibration")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    out_dir = Path(args.output_dir)
    if not out_dir.is_absolute():
        out_dir = (repo / out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    ed_em = out_dir / "intas_pc_edgedata_em.xml"
    ed_tr = out_dir / "intas_pc_edgedata_tr.xml"
    ed_add = out_dir / "intas_ed.add.xml"

    # Locate InTAS scenario config & net
    intas_dir = repo / "04_simulation_assets" / "sumo" / "intas"
    cfg_hits = sorted(intas_dir.rglob("*.sumocfg"))
    if not cfg_hits:
        raise FileNotFoundError(f"No .sumocfg in {intas_dir}")
    # Prefer scenario InTAS_buildings / InTAS.sumocfg matching stage2_2
    cfg_path = next((p for p in cfg_hits if p.name.lower() == "intas.sumocfg"), cfg_hits[0])
    net_hits = sorted(intas_dir.rglob("*.net.xml*"))
    net_path = next((p for p in net_hits if "ingolstadt" in p.name.lower()), net_hits[0])
    print(f"Using InTAS cfg={cfg_path} net={net_path}", flush=True)

    if args.force or (not ed_em.exists()) or (not ed_tr.exists()):
        import traci
        sys.path.insert(0, str(repo / "scripts" / "stage1_breakthrough"))
        import stage1_2_physics_optimal_controllers as s12

        ed_add.write_text(
            "<additional>\n"
            f'  <edgeData id="ed_em_pc" type="emissions" writeAttributes="CO2_abs NOx_abs" file="{ed_em}" begin="25200" end="28800" excludeEmpty="true"/>\n'
            f'  <edgeData id="ed_tr_pc" file="{ed_tr}" begin="25200" end="28800" excludeEmpty="true"/>\n'
            "</additional>\n",
            encoding="utf-8",
        )
        # Run with passenger-only KBA 2022 emission classes (matching stage2_2) so comparison is exact!
        cfg_root = ET.parse(cfg_path).getroot()
        add_files = []
        af = cfg_root.find(".//additional-files")
        if af is not None and af.attrib.get("value"):
            for it in af.attrib["value"].split(","):
                it = it.strip()
                if it:
                    pp = Path(it)
                    add_files.append(str(pp if pp.is_absolute() else (cfg_path.parent / pp).resolve()))
        add_files.append(str(ed_add))
        cmd = [
            args.sumo_bin, "-c", str(cfg_path),
            "--begin", "23400", "--end", "28800", "--step-length", "0.5",
            "--seed", str(args.seed),
            "--additional-files", ",".join(add_files),
            "--device.emissions.probability", "1.0",
            "--no-step-log", "true", "--no-warnings", "true",
        ]
        traci.start(cmd)
        try:
            while traci.simulation.getMinExpectedNumber() > 0:
                t = float(traci.simulation.getTime())
                if t >= 28800.0:
                    break
                for vid in traci.simulation.getDepartedIDList():
                    vc = traci.vehicle.getVehicleClass(vid)
                    if vc == "passenger":
                        traci.vehicle.setEmissionClass(vid, s12.assign_passenger_emission_class(vid, "berlin_2022_official"))
                    else:
                        # Isolate pure passenger emission rate for exact passenger w_sg calibration
                        traci.vehicle.setEmissionClass(vid, "Zero/default")
                traci.simulationStep()
        finally:
            traci.close()

    # Parse edge free-flow speed from net.xml
    import sumolib
    net = sumolib.net.readNet(str(net_path), withInternal=False)
    vfree_map = {e.getID(): float(e.getSpeed()) for e in net.getEdges()}

    em_map = {}
    for _, el in ET.iterparse(ed_em, events=("end",)):
        if el.tag == "edge":
            em_map[el.attrib["id"]] = float(el.attrib.get("CO2_abs", 0.0)) / 1e6  # kg
            el.clear()

    rate_fn = load_hbefa_map_blended(repo / "04_simulation_assets/emissions/hbefa42_exact_emissions_map.json")
    # Exact profiles matching stage2_1_berlin_outer_loop_coupler.py
    cruise_prof = [(1.0, 0.0)]
    sg_prof = [(0.25, -1.5), (0.15, -0.5), (0.20, 0.0), (0.15, 0.5), (0.25, 1.5)]

    rows = []
    for _, el in ET.iterparse(ed_tr, events=("end",)):
        if el.tag == "edge":
            eid = el.attrib["id"]
            ss = float(el.attrib.get("sampledSeconds", 0.0))
            sp = float(el.attrib.get("speed", -1.0))
            vkt_km = ss * max(sp, 0.0) / 1000.0
            vf = vfree_map.get(eid, 13.89)
            co2_true = em_map.get(eid, 0.0)
            if vkt_km >= 0.5 and sp > 0.1 and co2_true > 0.0 and vf > 2.0:
                cong = max(0.0, min(1.0, 1.0 - sp / vf))
                e_cr = rate_fn(sp, cruise_prof) * vkt_km / 1000.0  # kg
                e_sg = rate_fn(sp, sg_prof) * vkt_km / 1000.0     # kg
                rows.append((eid, vkt_km, sp, vf, cong, co2_true, e_cr, e_sg))
            el.clear()

    arr = np.array([(r[1], r[2], r[3], r[4], r[5], r[6], r[7]) for r in rows], dtype=np.float64)
    vkt, sp, vf, cong, y_true, e_cr, e_sg = [arr[:, i] for i in range(7)]
    n = len(rows)
    print(f"Active passenger links (vkt >= 0.5 km): n = {n}, total true CO2 = {y_true.sum():.2f} kg", flush=True)

    # 5-fold deterministic CV
    rng = np.random.default_rng(20261208)
    folds = rng.integers(0, 5, size=n)

    def eval_pred(name: str, y_hat: np.ndarray) -> dict:
        resid = y_hat - y_true
        ss_res = float(np.sum(resid**2))
        ss_tot = float(np.sum((y_true - np.mean(y_true))**2))
        r2 = 1.0 - ss_res / max(ss_tot, 1e-12)
        mae = float(np.mean(np.abs(resid)))
        rmse = float(np.sqrt(np.mean(resid**2)))
        bias_pct = 100.0 * (float(y_hat.sum()) - float(y_true.sum())) / float(y_true.sum())
        w_mae_gpkm = float(np.sum(np.abs(resid) * 1000.0) / np.sum(vkt))
        return {
            "model": name,
            "r2": round(r2, 5),
            "mae_kg": round(mae, 4),
            "rmse_kg": round(rmse, 4),
            "vkt_weighted_mae_gpkm": round(w_mae_gpkm, 2),
            "total_pred_kg": round(float(y_hat.sum()), 2),
            "total_true_kg": round(float(y_true.sum()), 2),
            "total_mass_bias_pct": round(bias_pct, 2),
        }

    # 1. Pure cruise (w_sg = 0)
    res_list = [eval_pred("pure_cruise_w0", e_cr)]

    # 2. Legacy exact stage2_1 heuristic (v_move, v_dyn = 0.55*v_move, 0.40*idle + sg_dyn, w_sg = min(0.75, 0.15 + 0.65*c))
    w_leg = np.minimum(0.75, 0.15 + 0.65 * cong)
    res_list.append(eval_pred("legacy_heuristic_blend_0.15_0.65c", (1 - w_leg) * e_cr + w_leg * e_sg))

    # 2b. Exact import of stage2_1_berlin_outer_loop_coupler.HBEFA42StateAccountant
    try:
        sys.path.insert(0, str(repo / "scripts" / "stage1_breakthrough"))
        sys.path.insert(0, str(repo / "scripts" / "stage2_breakthrough"))
        import stage1_2_physics_optimal_controllers as s12
        import stage2_1_berlin_outer_loop_coupler as s21
        lkp = s21.HBEFA42StateAccountant(
            repo / "04_simulation_assets/emissions/hbefa42_exact_emissions_map.json",
            "berlin_2022_official",
            s12.FLEET_PROFILES,
        )
        yh_s21 = np.zeros(n)
        yh_s21_const = np.zeros(n)
        for i in range(n):
            length_m = 100.0
            sum_tt_s = (vkt[i] * 1000.0) / max(sp[i], 0.1)
            cnt = (vkt[i] * 1000.0) / length_m
            c_sd, c_cs, _ = lkp.link_emissions(cnt, length_m, sum_tt_s, vf[i], 1.0)
            yh_s21[i] = c_sd
            yh_s21_const[i] = c_cs
        res_list.append(eval_pred("exact_stage2_1_const_speed", yh_s21_const))
        res_list.append(eval_pred("exact_stage2_1_state_dep", yh_s21))
    except Exception as exc:
        print(f"  [note] skipped exact stage2_1 lookup check: {exc}", flush=True)

    # 3. 5-fold CV global linear w_sg = clip(a + b*c, 0, 1)
    yh_lin = np.zeros(n)
    lin_params = []
    for f in range(5):
        tr_m = folds != f
        te_m = folds == f
        def loss(th):
            w = np.clip(th[0] + th[1] * cong[tr_m], 0.0, 1.0)
            p = (1 - w) * e_cr[tr_m] + w * e_sg[tr_m]
            return float(np.mean((p - y_true[tr_m])**2))
        opt = minimize(loss, [0.2, 0.6], method="Nelder-Mead")
        lin_params.append(opt.x.tolist())
        wt = np.clip(opt.x[0] + opt.x[1] * cong[te_m], 0.0, 1.0)
        yh_lin[te_m] = (1 - wt) * e_cr[te_m] + wt * e_sg[te_m]
    res_list.append(eval_pred("cv_global_linear_wsg", yh_lin))

    # Full-sample global linear parameters
    opt_full = minimize(
        lambda th: float(np.mean(((1 - np.clip(th[0] + th[1]*cong, 0, 1))*e_cr + np.clip(th[0] + th[1]*cong, 0, 1)*e_sg - y_true)**2)),
        [0.2, 0.6], method="Nelder-Mead"
    )
    a_glob, b_glob = float(opt_full.x[0]), float(opt_full.x[1])

    # 4. 5-fold CV road-class stratified linear with physical bounds a in [0, 0.8], b in [0, 3.5]
    #    (eliminates unconstrained Nelder-Mead step collapse on clipped [0,1] for sparse local links!)
    vf_bin = np.where(vf <= 10.0, 0, np.where(vf <= 16.0, 1, 2))
    bounds_ab = [(0.0, 0.8), (0.0, 3.5)]
    yh_rc = np.zeros(n)
    for f in range(5):
        for bk in (0, 1, 2):
            tr_m = (folds != f) & (vf_bin == bk)
            te_m = (folds == f) & (vf_bin == bk)
            if tr_m.sum() < 10 or te_m.sum() == 0:
                wt = np.clip(a_glob + b_glob * cong[te_m], 0.0, 1.0)
            else:
                ob = minimize(
                    lambda th: float(np.mean(((1 - np.clip(th[0] + th[1]*cong[tr_m], 0, 1))*e_cr[tr_m] + np.clip(th[0] + th[1]*cong[tr_m], 0, 1)*e_sg[tr_m] - y_true[tr_m])**2)),
                    [0.15, 1.0], method="L-BFGS-B", bounds=bounds_ab
                )
                wt = np.clip(ob.x[0] + ob.x[1] * cong[te_m], 0.0, 1.0)
            yh_rc[te_m] = (1 - wt) * e_cr[te_m] + wt * e_sg[te_m]
    res_list.append(eval_pred("cv_roadclass_bounded_wsg", yh_rc))

    # Also bounded global fit for direct physical transparency
    opt_gb = minimize(
        lambda th: float(np.mean(((1 - np.clip(th[0] + th[1]*cong, 0, 1))*e_cr + np.clip(th[0] + th[1]*cong, 0, 1)*e_sg - y_true)**2)),
        [0.15, 1.0], method="L-BFGS-B", bounds=bounds_ab
    )
    a_gb, b_gb = float(opt_gb.x[0]), float(opt_gb.x[1])
    yh_gb = np.zeros(n)
    for f in range(5):
        tr_m = folds != f
        te_m = folds == f
        og = minimize(
            lambda th: float(np.mean(((1 - np.clip(th[0] + th[1]*cong[tr_m], 0, 1))*e_cr[tr_m] + np.clip(th[0] + th[1]*cong[tr_m], 0, 1)*e_sg[tr_m] - y_true[tr_m])**2)),
            [0.15, 1.0], method="L-BFGS-B", bounds=bounds_ab
        )
        wt = np.clip(og.x[0] + og.x[1] * cong[te_m], 0.0, 1.0)
        yh_gb[te_m] = (1 - wt) * e_cr[te_m] + wt * e_sg[te_m]
    res_list.append(eval_pred("cv_global_bounded_wsg", yh_gb))

    rc_full = {}
    for bk, bname in ((0, "local_le_36kmh"), (1, "arterial_36_58kmh"), (2, "highway_gt_58kmh")):
        m = vf_bin == bk
        if m.sum() >= 10:
            ob = minimize(
                lambda th: float(np.mean(((1 - np.clip(th[0] + th[1]*cong[m], 0, 1))*e_cr[m] + np.clip(th[0] + th[1]*cong[m], 0, 1)*e_sg[m] - y_true[m])**2)),
                [0.15, 1.0], method="L-BFGS-B", bounds=bounds_ab
            )
            rc_full[bname] = {"n_links": int(m.sum()), "a": round(float(ob.x[0]), 4), "b": round(float(ob.x[1]), 4)}

    for r in res_list:
        print(
            f"  {r['model']:28s} | R2={r['r2']:.5f} | MAE={r['mae_kg']:.4f}kg | "
            f"RMSE={r['rmse_kg']:.4f}kg | wMAE={r['vkt_weighted_mae_gpkm']:5.2f}g/km | "
            f"bias={r['total_mass_bias_pct']:+6.2f}%",
            flush=True,
        )
    print(f"  Global fit: a={a_glob:.4f}, b={b_glob:.4f} | Road-class: {rc_full}", flush=True)

    out = {
        "stage": "stage7_w1_5b_wsg_empirical_calibration",
        "city": "Ingolstadt_InTAS_100pct",
        "window_s": [25200, 28800],
        "seed": args.seed,
        "n_active_links": n,
        "total_vkt_km": round(float(vkt.sum()), 2),
        "total_true_co2_kg": round(float(y_true.sum()), 3),
        "models_5fold_cv": res_list,
        "fitted_global_linear": {"a": round(a_glob, 5), "b": round(b_glob, 5)},
        "fitted_global_bounded": {"a": round(a_gb, 5), "b": round(b_gb, 5), "bounds": bounds_ab},
        "fitted_roadclass_linear": rc_full,
        "fold_global_params": lin_params,
    }
    sp = out_dir / "wsg_empirical_calibration_summary.json"
    sp.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"WROTE {sp}", flush=True)


if __name__ == "__main__":
    main()
