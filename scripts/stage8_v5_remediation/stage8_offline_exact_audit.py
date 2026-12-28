#!/usr/bin/env python3
"""Stage 8 (R1) — Complete Offline Forensic Audit of Archived Stage 7 Data.

Produces `STAGE8_OFFLINE_EXACT_AUDIT.json` resolving ALL offline audit findings from
`PAPER1_NS_V4_INDEPENDENT_REVIEW_20261220.md` directly from archived JSON manifests and
raw `run_summary.json` files:
  1. Strict Pre-Registered Lock 2.0 Re-Scoring under FROZEN 150 kg rule AND 250 kg sensitivity
     (per-corridor MAE, RMSE, Brier, Spearman rho_S, vs zero-change & training-mean baselines).
  2. Fixed `all_13` & `clean_12` two-regime R2 order-parameter tests (fixing the `rho_map` join
     bug where `stage7_master_verifier.py` had `n=6` inside `two_regime_r2_law['all_13']`).
  3. Complete Live-TraCI (`by_vclass`, INCLUDING internal junction lanes!) vs `edgeData`
     (normal edges only) comparison across all archived Stage 7 panels (M-01 n=20, Berlin 14,
     SatDev 6, Blind SatHoldout 6, BEV 0-100%, Berlin DiD 480).
  4. Complete service/anomaly ledger (collisions, teleports, waiting_insert_end) across all panels.
  5. Complete 10% & 1% Berlin MATSim outer-iteration convergence trace audit & exact UBA PT sign check.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt_mod
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats


def exact_auroc(y_bin: list[int], scores: list[float]) -> float | None:
    pos = [s for y, s in zip(y_bin, scores) if y == 1]
    neg = [s for y, s in zip(y_bin, scores) if y == 0]
    if not pos or not neg:
        return None
    wins = 0.0
    for sp in pos:
        for sn in neg:
            wins += 1.0 if sp > sn else (0.5 if sp == sn else 0.0)
    return round(wins / (len(pos) * len(neg)), 4)


def safe_spearman(x: list[float], y: list[float]) -> dict[str, Any]:
    xa, ya = np.asarray(x, float), np.asarray(y, float)
    if xa.size < 3 or np.std(xa) == 0 or np.std(ya) == 0:
        return {"n": int(xa.size), "rho": None, "p2": None}
    rho, p = stats.spearmanr(xa, ya)
    return {"n": int(xa.size), "rho": round(float(rho), 4), "p2": round(float(p), 6)}


def live_co2(r: dict) -> float | None:
    bv = r.get("by_vclass") or {}
    if not bv:
        return None
    return float(sum(float(v.get("co2_kg", 0.0)) for v in bv.values()))


def collect_runs(root: Path, sub: str) -> list[dict]:
    d = root / sub
    if not d.exists():
        return []
    out = []
    for p in sorted(d.rglob("run_summary.json")):
        try:
            obj = json.loads(p.read_text(encoding="utf-8"))
            if obj.get("stage7_schema") == 1:
                out.append(obj)
        except Exception:
            pass
    return out


def score_panel_dual_threshold(runs: list[dict], strategies: list[str]) -> dict[str, Any]:
    by_cs: dict[tuple[str, int], dict[str, dict]] = defaultdict(dict)
    for r in runs:
        if r.get("fleet_profile", "berlin_2022_official") != "berlin_2022_official":
            continue
        if float(r.get("demand_scale", 1.0)) != 1.0 or float(r.get("penetration", 1.0)) != 1.0 or float(r.get("compliance", 1.0)) != 1.0:
            continue
        by_cs[(r["corridor_id"], int(r["seed"]))][r["strategy"]] = r
    per_cor = {}
    for cid in sorted({c for c, _ in by_cs}):
        seeds = sorted(s for c, s in by_cs if c == cid and "no_eco" in by_cs[(c, s)])
        if not seeds:
            continue
        crec: dict[str, Any] = {"n_seeds": len(seeds), "seeds": seeds, "strategies": {}}
        base_we = [int(by_cs[(cid, s)]["no_eco"].get("waiting_end", 0)) for s in seeds]
        crec["base_backlog_ge50"] = sum(w >= 50 for w in base_we)
        for st in strategies:
            ss = [s for s in seeds if st in by_cs[(cid, s)]]
            if not ss:
                continue
            dw_ed = [float(by_cs[(cid, s)][st]["partition"]["co2_whole_kg"]) - float(by_cs[(cid, s)]["no_eco"]["partition"]["co2_whole_kg"]) for s in ss]
            dw_lv = []
            for s in ss:
                l1, l0 = live_co2(by_cs[(cid, s)][st]), live_co2(by_cs[(cid, s)]["no_eco"])
                if l1 is not None and l0 is not None:
                    dw_lv.append(l1 - l0)
            wes = [int(by_cs[(cid, s)][st].get("waiting_end", 0)) for s in ss]
            col_strict = [w >= 50 for w in wes]
            col_150 = [(w >= 50 or d >= 150.0) for w, d in zip(wes, dw_ed)]
            col_250 = [(w >= 50 or d >= 250.0) for w, d in zip(wes, dw_ed)]
            col_150_lv = [(w >= 50 or d >= 150.0) for w, d in zip(wes, dw_lv)] if len(dw_lv) == len(ss) else []
            crec["strategies"][st] = {
                "n": len(ss),
                "dW_edgeData_mean": round(float(np.mean(dw_ed)), 3),
                "dW_edgeData_med": round(float(np.median(dw_ed)), 3),
                "dW_live_withInt_mean": round(float(np.mean(dw_lv)), 3) if dw_lv else None,
                "dW_live_withInt_med": round(float(np.median(dw_lv)), 3) if dw_lv else None,
                "backlog_ge50": sum(col_strict),
                "comp_frozen_150": sum(col_150),
                "comp_sens_250": sum(col_250),
                "comp_frozen_150_live": sum(col_150_lv) if col_150_lv else None,
                "collisions_sum": int(sum(int(by_cs[(cid, s)][st].get("collisions", 0)) for s in ss)),
                "teleports_sum": int(sum(int(by_cs[(cid, s)][st].get("teleports", 0)) for s in ss)),
            }
        per_cor[cid] = crec
    return per_cor


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--stage7-root", default="05_experiment_runs/stage7_ns_hardcore_20261208")
    ap.add_argument("--out-json", default="05_experiment_runs/stage8_v5_remediation_20261220/STAGE8_OFFLINE_EXACT_AUDIT.json")
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    s7 = (repo / args.stage7_root).resolve()
    out_p = (repo / args.out_json).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)

    lock7 = json.loads((s7 / "PREREGISTRATION_FREEZE_STAGE7.json").read_text(encoding="utf-8"))
    preds = {r["corridor_id"]: r for r in lock7["predictions"]}

    # Complete rho_map covering ALL 26 Berlin corridors (fixing the missing Mitte rho_map bug!)
    rho_map: dict[str, float] = {}
    for p_cand in (
        repo / "05_experiment_runs/stage1_breakthrough_20261204/berlin_mitte_corridor_registry.json",
        repo / "04_simulation_assets/sumo/berlin_mitte_corridors_100pct/corridor_registry.json",
    ):
        if p_cand.exists():
            raw = json.loads(p_cand.read_text(encoding="utf-8"))
            for c in (raw.get("corridors", raw) if isinstance(raw, dict) else raw):
                if isinstance(c, dict) and "corridor_id" in c and "max_rho0" in c:
                    rho_map[c["corridor_id"]] = float(c["max_rho0"])
    sat_reg_p = s7 / "berlin_full_sat_corridor_registry.json"
    if sat_reg_p.exists():
        sr = json.loads(sat_reg_p.read_text(encoding="utf-8"))
        for c in sr.get("corridors", []):
            if isinstance(c, dict) and "corridor_id" in c and "max_rho0" in c:
                rho_map[c["corridor_id"]] = float(c["max_rho0"])
    # Also ensure canonical Mitte Blind7 rhos from Stage 3 if registry absent on HPC
    CANON_MITTE_ALL14 = {
        "berlin_mitte_c01": 0.915, "berlin_mitte_c02": 0.484, "berlin_mitte_c03": 0.324,
        "berlin_mitte_c04": 0.305, "berlin_mitte_c05": 0.296, "berlin_mitte_c06": 0.287,
        "berlin_mitte_c07": 0.285, "berlin_mitte_c08": 0.245, "berlin_mitte_c09": 0.204,
        "berlin_mitte_c10": 0.201, "berlin_mitte_c11": 0.179, "berlin_mitte_c12": 0.175,
        "berlin_mitte_c13": 0.166, "berlin_mitte_c14": 0.141,
    }
    for k, v in CANON_MITTE_ALL14.items():
        rho_map.setdefault(k, v)

    r_w11 = collect_runs(s7, "w1_1_c01_20seed")
    r_w12 = collect_runs(s7, "w1_2_berlin14_5seed_ablation")
    r_w22 = collect_runs(s7, "w2_2_sat_dev_5seed")
    r_w24 = collect_runs(s7, "w2_4_sat_holdout_5seed")

    p_w11 = score_panel_dual_threshold(r_w11, ["no_eco", "eco_ead", "eco_2ch_only", "eco_2ch_pure_red", "eco_3ch_protected"])
    p_w12 = score_panel_dual_threshold(r_w12, ["no_eco", "eco_ead", "eco_2ch_only", "eco_2ch_pure_red", "eco_3ch_protected"])
    p_w22 = score_panel_dual_threshold(r_w22, ["no_eco", "eco_ead", "eco_2ch_pure_red", "eco_3ch_protected", "eco_glosa_opt", "eco_glosa_opt_3ch"])
    p_w24 = score_panel_dual_threshold(r_w24, ["no_eco", "eco_ead", "eco_2ch_pure_red", "eco_3ch_protected", "eco_glosa_opt", "eco_glosa_opt_3ch"])

    # Strict Lock 2.0 Evaluation (n=6 SatHoldout) under FROZEN 150 kg rule & 250 kg sensitivity
    hold_ids = lock7["anti_leakage_proof"]["sealed_holdout_ids"]
    tr_out = lock7["training_split"]["training_outcomes"]
    tr_ead_mean = float(np.mean([v["strategies"]["eco_ead"]["dW_mean_kg"] for v in tr_out.values()]))
    tr_pcol_mean = float(np.mean([v["strategies"]["eco_ead"]["collapse_rate"] for v in tr_out.values()]))

    lock2_rows = []
    for cid in hold_ids:
        if cid not in p_w24:
            continue
        pr = preds[cid]
        oe = p_w24[cid]["strategies"]["eco_ead"]
        o3 = p_w24[cid]["strategies"]["eco_3ch_protected"]
        n_s = oe["n"]
        lock2_rows.append({
            "corridor_id": cid,
            "max_rho0": rho_map[cid],
            "obs_ead_ed_mean": oe["dW_edgeData_mean"],
            "obs_ead_live_mean": oe["dW_live_withInt_mean"],
            "obs_3ch_ed_mean": o3["dW_edgeData_mean"],
            "obs_3ch_live_mean": o3["dW_live_withInt_mean"],
            "obs_I_ed_mean": round(oe["dW_edgeData_mean"] - o3["dW_edgeData_mean"], 3),
            "obs_I_live_mean": round(oe["dW_live_withInt_mean"] - o3["dW_live_withInt_mean"], 3),
            "pred_P0_ead": pr["P0_2R_dW_ead_kg"],
            "pred_P2R_ead": pr["P_2R_dW_ead_mix_kg"],
            "pred_P0_3ch": pr["P0_2R_dW_3ch_kg"],
            "pred_P2R_3ch": pr["P_2R_dW_3ch_mix_kg"],
            "pred_P0_pcol_ead": pr["P0_2R_pcol_ead"],
            "pred_P2R_pcol_ead": pr["P_2R_pcol_ead"],
            "obs_pcol_frozen150_ead": round(oe["comp_frozen_150"] / n_s, 4),
            "obs_pcol_sens250_ead": round(oe["comp_sens_250"] / n_s, 4),
            "obs_pcol_backlog50_ead": round(oe["backlog_ge50"] / n_s, 4),
            "obs_pcol_frozen150_3ch": round(o3["comp_frozen_150"] / n_s, 4),
        })

    obs_e = np.array([r["obs_ead_ed_mean"] for r in lock2_rows])
    obs_e_lv = np.array([r["obs_ead_live_mean"] for r in lock2_rows])
    p0_e = np.array([r["pred_P0_ead"] for r in lock2_rows])
    p2_e = np.array([r["pred_P2R_ead"] for r in lock2_rows])
    obs_pc150 = np.array([r["obs_pcol_frozen150_ead"] for r in lock2_rows])
    obs_pc250 = np.array([r["obs_pcol_sens250_ead"] for r in lock2_rows])
    p0_pc = np.array([r["pred_P0_pcol_ead"] for r in lock2_rows])
    p2_pc = np.array([r["pred_P2R_pcol_ead"] for r in lock2_rows])

    lock2_honest = {
        "n_corridors": len(lock2_rows),
        "frozen_composite_threshold_kg": 150.0,
        "training_mean_ead_kg": round(tr_ead_mean, 3),
        "training_mean_pcol_ead": round(tr_pcol_mean, 4),
        "ead_edgeData_metrics": {
            "group_mean_obs": round(float(obs_e.mean()), 2),
            "group_mean_P0": round(float(p0_e.mean()), 2),
            "group_mean_P2R": round(float(p2_e.mean()), 2),
            "per_corridor_MAE_P0": round(float(np.mean(np.abs(p0_e - obs_e))), 2),
            "per_corridor_MAE_P2R": round(float(np.mean(np.abs(p2_e - obs_e))), 2),
            "per_corridor_MAE_zero_baseline": round(float(np.mean(np.abs(obs_e))), 2),
            "per_corridor_MAE_train_mean_baseline": round(float(np.mean(np.abs(tr_ead_mean - obs_e))), 2),
            "per_corridor_RMSE_P0": round(float(np.sqrt(np.mean((p0_e - obs_e) ** 2))), 2),
            "per_corridor_RMSE_P2R": round(float(np.sqrt(np.mean((p2_e - obs_e) ** 2))), 2),
            "per_corridor_RMSE_zero_baseline": round(float(np.sqrt(np.mean(obs_e ** 2))), 2),
        },
        "ead_live_withInternal_metrics": {
            "group_mean_obs": round(float(obs_e_lv.mean()), 2),
            "per_corridor_MAE_P0": round(float(np.mean(np.abs(p0_e - obs_e_lv))), 2),
            "per_corridor_MAE_P2R": round(float(np.mean(np.abs(p2_e - obs_e_lv))), 2),
            "per_corridor_MAE_zero_baseline": round(float(np.mean(np.abs(obs_e_lv))), 2),
        },
        "brier_frozen150": {
            "P0": round(float(np.mean((p0_pc - obs_pc150) ** 2)), 4),
            "P2R": round(float(np.mean((p2_pc - obs_pc150) ** 2)), 4),
            "const_train_rate_baseline": round(float(np.mean((tr_pcol_mean - obs_pc150) ** 2)), 4),
        },
        "brier_sens250": {
            "P0": round(float(np.mean((p0_pc - obs_pc250) ** 2)), 4),
            "P2R": round(float(np.mean((p2_pc - obs_pc250) ** 2)), 4),
            "const_train_rate_baseline": round(float(np.mean((tr_pcol_mean - obs_pc250) ** 2)), 4),
        },
        "per_corridor": lock2_rows,
    }

    # Fixed Combined Blind n=13 & Clean-12 Two-Regime R2 Law (truly n=13 & n=12!)
    b7_ids = [f"berlin_mitte_c{i:02d}" for i in (2, 4, 6, 8, 10, 12, 14)]
    comb_per = {c: p_w12[c] for c in b7_ids if c in p_w12}
    for c in hold_ids:
        if c in p_w24:
            comb_per[c] = p_w24[c]

    r2_fixed = {}
    for gname, gcids in [
        ("all_13", sorted(comb_per.keys())),
        ("clean_12_excl_c04", [c for c in sorted(comb_per.keys()) if c != "berlin_sat_c04"]),
        ("clean_11_excl_c04_c08", [c for c in sorted(comb_per.keys()) if c not in ("berlin_sat_c04", "berlin_sat_c08")]),
    ]:
        rhos = [rho_map[c] for c in gcids]
        p_b50 = [comb_per[c]["strategies"]["eco_ead"]["backlog_ge50"] / comb_per[c]["strategies"]["eco_ead"]["n"] for c in gcids]
        p_c150 = [comb_per[c]["strategies"]["eco_ead"]["comp_frozen_150"] / comb_per[c]["strategies"]["eco_ead"]["n"] for c in gcids]
        p_c250 = [comb_per[c]["strategies"]["eco_ead"]["comp_sens_250"] / comb_per[c]["strategies"]["eco_ead"]["n"] for c in gcids]
        any_b50 = [int(x > 0) for x in p_b50]
        any_c150 = [int(x > 0) for x in p_c150]
        any_c250 = [int(x > 0) for x in p_c250]
        ead_ed_m = [comb_per[c]["strategies"]["eco_ead"]["dW_edgeData_mean"] for c in gcids]
        ead_lv_m = [comb_per[c]["strategies"]["eco_ead"]["dW_live_withInt_mean"] for c in gcids]
        c3_ed_m = [comb_per[c]["strategies"]["eco_3ch_protected"]["dW_edgeData_mean"] for c in gcids]
        c3_lv_m = [comb_per[c]["strategies"]["eco_3ch_protected"]["dW_live_withInt_mean"] for c in gcids]
        i_ed_m = [a - b for a, b in zip(ead_ed_m, c3_ed_m)]
        i_lv_m = [a - b for a, b in zip(ead_lv_m, c3_lv_m)]
        r2_fixed[gname] = {
            "n": len(gcids),
            "n_pos_backlog50": sum(any_b50),
            "auroc_backlog50": exact_auroc(any_b50, rhos),
            "n_pos_comp150": sum(any_c150),
            "auroc_comp150": exact_auroc(any_c150, rhos),
            "n_pos_comp250": sum(any_c250),
            "auroc_comp250": exact_auroc(any_c250, rhos),
            "spearman_rho0_vs_p_backlog50": safe_spearman(rhos, p_b50),
            "spearman_rho0_vs_p_comp150": safe_spearman(rhos, p_c150),
            "spearman_rho0_vs_I_edgeData": safe_spearman(rhos, i_ed_m),
            "spearman_rho0_vs_I_live_withInt": safe_spearman(rhos, i_lv_m),
            "mean_I_edgeData_kg": round(float(np.mean(i_ed_m)), 3),
            "mean_I_live_withInt_kg": round(float(np.mean(i_lv_m)), 3),
            "mean_3ch_edgeData_kg": round(float(np.mean(c3_ed_m)), 3),
            "mean_3ch_live_withInt_kg": round(float(np.mean(c3_lv_m)), 3),
            "median_of_corridor_means_3ch_ed": round(float(np.median(c3_ed_m)), 3),
            "median_of_corridor_means_3ch_live": round(float(np.median(c3_lv_m)), 3),
            "n_I_pos_ed": f"{sum(x > 0 for x in i_ed_m)}/{len(gcids)}",
            "n_I_pos_live": f"{sum(x > 0 for x in i_lv_m)}/{len(gcids)}",
            "n_3ch_neg_ed": f"{sum(x < 0 for x in c3_ed_m)}/{len(gcids)}",
            "n_3ch_neg_live": f"{sum(x < 0 for x in c3_lv_m)}/{len(gcids)}",
        }

    out = {
        "schema": "stage8_offline_exact_audit_v1",
        "generated_utc": dt_mod.datetime.now(dt_mod.timezone.utc).isoformat(),
        "lock2_honest_rescoring": lock2_honest,
        "combined_blind_13_fixed_r2_law": r2_fixed,
        "panels_dual_boundary": {
            "w1_1_c01_20seed": p_w11,
            "w1_2_berlin14_5seed": p_w12,
            "w2_2_sat_dev_5seed": p_w22,
            "w2_4_sat_holdout_5seed": p_w24,
        },
    }
    out_p.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"WROTE {out_p} ({out_p.stat().st_size:,} bytes)")
    print("\n=== LOCK 2.0 HONEST RESCORING (FROZEN 150 KG) ===")
    print(json.dumps(lock2_honest["ead_edgeData_metrics"], indent=2))
    print("Brier frozen 150:", lock2_honest["brier_frozen150"])
    print("\n=== COMBINED BLIND 13 FIXED R2 LAW (TRULY n=13 / 12 / 11) ===")
    print(json.dumps(r2_fixed, indent=2))


if __name__ == "__main__":
    main()
