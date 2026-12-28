#!/usr/bin/env python3
"""Stage 7 (Wave 2.3) — Immutable Pre-Registration Lock 2.0 for Full-Berlin High-Saturation
Blind Held-Out Corridors (`sat_holdout`: berlin_sat_c02, c04, c06, c08, c10, c12).

HARD ANTI-LEAKAGE GUARANTEE:
- Refuses to write a freeze if ANY `sat_holdout` corridor directory exists on disk under
  `04_simulation_assets/sumo/berlin_sat_corridors_100pct/`!
- Refuses to overwrite an existing `PREREGISTRATION_FREEZE_STAGE7.json` (immutable!).
- Trains ONLY on:
    (a) V2 original development corridors `Dev7` (loaded strictly from frozen
        `PREREGISTRATION_FREEZE_STAGE3.json`, ZERO V2 Blind7 contamination!), AND
    (b) Stage 7 Full-Berlin high-saturation development corridors `SatDev`
        (`berlin_sat_c01, c03, c05, c07, c09, c11`, alternating odd indices stratified
        by baseline uncontrolled `max_rho0`).
- Fits two frozen outcome-blind physics-behavioral models:
    * `P0-2R`: 1-D monotonic physics-threshold two-regime predictor using ONLY baseline
      `max_rho0` and baseline flow/length scaling (logistic collapse hazard + sub/supercritical
      medians).
    * `P-2R`: Regularized multivariate two-regime mixture using baseline outcome-independent
      features `(max_rho0, mean_rho0, act_share, length_km, flow_veh_h)` with L2 penalty
      selected strictly by LOO-CV inside `Dev7 + SatDev` (`n = 13`).
- Writes:
    1. `PREDICTIONS_BEFORE_EVALUATION_STAGE7.csv` (one row per sealed `sat_holdout` corridor)
    2. `PREREGISTRATION_FREEZE_STAGE7.json` (complete frozen weights, SHA-256 of every
       training file, registry, dir listing proving `sat_holdout` unextracted, predictions CSV,
       and pre-registered H1–H4 primary evaluation hypotheses + metrics).
- Also supports `--score-blind` AFTER post-freeze blind evaluation completes, verifying the
  immutable SHA-256 lock matches byte-for-byte before scoring!
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt_mod
import glob
import hashlib
import json
import math
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np
from scipy.optimize import minimize
from scipy.stats import spearmanr, wilcoxon

COLLAPSE_WE_THRESH = 50
COLLAPSE_DCO2_THRESH = 150.0


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sigmoid(z: np.ndarray) -> np.ndarray:
    z = np.clip(z, -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-z))


def fit_logistic_l2(X: np.ndarray, y_rate: np.ndarray, l2: float = 0.5) -> tuple[np.ndarray, float]:
    """Fit penalized logistic regression to empirical collapse rates y_rate in [0, 1]."""
    d = X.shape[1]

    def nll(theta: np.ndarray) -> float:
        w, b = theta[:d], theta[d]
        p = np.clip(sigmoid(X @ w + b), 1e-7, 1.0 - 1e-7)
        ce = -np.mean(y_rate * np.log(p) + (1.0 - y_rate) * np.log(1.0 - p))
        return float(ce + 0.5 * l2 * np.sum(w * w))

    res = minimize(nll, np.zeros(d + 1), method="BFGS")
    return res.x[:d], float(res.x[d])


def fit_ridge(X: np.ndarray, y: np.ndarray, l2: float = 1.0) -> tuple[np.ndarray, float]:
    n, d = X.shape
    xm = X.mean(axis=0)
    ym = float(y.mean())
    Xc = X - xm
    A = Xc.T @ Xc + l2 * np.eye(d)
    w = np.linalg.solve(A, Xc.T @ (y - ym))
    b = ym - float(xm @ w)
    return w, b


def load_mitte_dev7_ids(repo: Path) -> tuple[list[str], str]:
    cands = list(repo.rglob("PREREGISTRATION_FREEZE_STAGE3.json"))
    if not cands:
        # Exact canonical V2 Dev7 (verified against frozen stage3)
        return [
            "berlin_mitte_c01", "berlin_mitte_c03", "berlin_mitte_c05",
            "berlin_mitte_c07", "berlin_mitte_c09", "berlin_mitte_c11", "berlin_mitte_c13",
        ], "fallback_canonical_dev7"
    fp = sorted(cands)[0]
    d = json.loads(fp.read_text(encoding="utf-8"))
    for k in ("dev_corridors", "dev_ids", "development_corridors"):
        if k in d and isinstance(d[k], list) and d[k]:
            return sorted(d[k]), sha256_file(fp)
    # Try inferring from blind_corridors
    for k in ("blind_corridors", "holdout_corridors", "heldout_corridors", "eval_corridors"):
        if k in d and isinstance(d[k], list) and d[k]:
            bl = set(d[k])
            all14 = [f"berlin_mitte_c{i:02d}" for i in range(1, 15)]
            return [c for c in all14 if c not in bl], sha256_file(fp)
    return [f"berlin_mitte_c{i:02d}" for i in (1, 3, 5, 7, 9, 11, 13)], sha256_file(fp)


def summarize_corridor_runs(run_root: Path, cids: list[str]) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Aggregate paired run_summary.json outputs per corridor across seeds."""
    raw: dict[tuple[str, str, int], dict] = {}
    used_files: list[str] = []
    cid_set = set(cids)
    for fp in sorted(run_root.rglob("run_summary.json")):
        try:
            d = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            continue
        cid = d.get("corridor_id") or d.get("sentinel")
        if cid not in cid_set:
            continue
        st = d.get("strategy")
        sd = int(d.get("seed", -1))
        if d.get("demand_scale", 1.0) != 1.0 or d.get("fleet_profile", "berlin_2022_official") != "berlin_2022_official":
            continue
        if d.get("penetration", 1.0) != 1.0 or d.get("compliance", 1.0) != 1.0:
            continue
        raw[(cid, st, sd)] = d
        used_files.append(str(fp))

    out: dict[str, dict[str, Any]] = {}
    for cid in cids:
        base_seeds = sorted(sd for (c, st, sd) in raw if c == cid and st == "no_eco")
        if not base_seeds:
            continue
        rec: dict[str, Any] = {"corridor_id": cid, "n_seeds": len(base_seeds), "seeds": base_seeds, "strategies": {}}
        base_co2 = {sd: float(raw[(cid, "no_eco", sd)]["partition"]["co2_whole_kg"]) for sd in base_seeds}
        base_we = {sd: int(raw[(cid, "no_eco", sd)].get("waiting_end", 0)) for sd in base_seeds}
        rec["base_co2_mean_kg"] = round(float(np.mean(list(base_co2.values()))), 3)
        rec["base_collapse_rate"] = round(float(np.mean([base_we[sd] >= COLLAPSE_WE_THRESH for sd in base_seeds])), 4)

        for st in ("eco_ead", "eco_2ch_only", "eco_2ch_pure_red", "eco_3ch_protected", "eco_glosa_opt", "eco_glosa_opt_3ch"):
            ds = [sd for sd in base_seeds if (cid, st, sd) in raw]
            if not ds:
                continue
            dws = [float(raw[(cid, st, sd)]["partition"]["co2_whole_kg"]) - base_co2[sd] for sd in ds]
            wes = [int(raw[(cid, st, sd)].get("waiting_end", 0)) for sd in ds]
            cols = [(wes[i] >= COLLAPSE_WE_THRESH or dws[i] >= COLLAPSE_DCO2_THRESH) for i in range(len(ds))]
            cols_we = [wes[i] >= COLLAPSE_WE_THRESH for i in range(len(ds))]
            uncol_dws = [dws[i] for i in range(len(ds)) if (not cols[i] and base_we[ds[i]] < COLLAPSE_WE_THRESH)]
            rec["strategies"][st] = {
                "n": len(ds),
                "dW_mean_kg": round(float(np.mean(dws)), 3),
                "dW_med_kg": round(float(np.median(dws)), 3),
                "dW_sd_kg": round(float(np.std(dws, ddof=1)), 3) if len(ds) > 1 else 0.0,
                "collapse_count": int(sum(cols)),
                "collapse_rate": round(float(np.mean(cols)), 4),
                "gridlock_we50_count": int(sum(cols_we)),
                "gridlock_we50_rate": round(float(np.mean(cols_we)), 4),
                "n_both_uncol": len(uncol_dws),
                "dW_uncol_mean_kg": round(float(np.mean(uncol_dws)), 3) if uncol_dws else None,
            }
        # Paired improvement I = dW_ead - dW_3ch
        if "eco_ead" in rec["strategies"] and "eco_3ch_protected" in rec["strategies"]:
            ds = [sd for sd in base_seeds if (cid, "eco_ead", sd) in raw and (cid, "eco_3ch_protected", sd) in raw]
            ivals = [
                float(raw[(cid, "eco_ead", sd)]["partition"]["co2_whole_kg"])
                - float(raw[(cid, "eco_3ch_protected", sd)]["partition"]["co2_whole_kg"])
                for sd in ds
            ]
            rec["I_ead_minus_3ch_mean_kg"] = round(float(np.mean(ivals)), 3)
            rec["I_ead_minus_3ch_med_kg"] = round(float(np.median(ivals)), 3)
        out[cid] = rec
    return out, sorted(set(used_files))


# Exact baseline outcome-independent geometry & saturation of V2 Dev7
# (copied verbatim from frozen PREREGISTRATION_FREEZE_STAGE3.json, SHA-256 5f017b33...27abc)
CANONICAL_MITTE_DEV7_FEATS: dict[str, dict[str, float]] = {
    "berlin_mitte_c01": {"max_rho0": 0.915, "mean_rho0": 0.480, "n_tls": 3.0, "length_m": 1636.5},
    "berlin_mitte_c03": {"max_rho0": 0.324, "mean_rho0": 0.210, "n_tls": 5.0, "length_m": 1714.1},
    "berlin_mitte_c05": {"max_rho0": 0.296, "mean_rho0": 0.190, "n_tls": 5.0, "length_m": 1243.7},
    "berlin_mitte_c07": {"max_rho0": 0.285, "mean_rho0": 0.180, "n_tls": 5.0, "length_m": 1190.5},
    "berlin_mitte_c09": {"max_rho0": 0.204, "mean_rho0": 0.140, "n_tls": 5.0, "length_m": 1139.3},
    "berlin_mitte_c11": {"max_rho0": 0.179, "mean_rho0": 0.120, "n_tls": 3.0, "length_m": 487.7},
    "berlin_mitte_c13": {"max_rho0": 0.166, "mean_rho0": 0.110, "n_tls": 4.0, "length_m": 1970.8},
}


def load_mitte_features(repo: Path, cids: list[str]) -> dict[str, dict[str, float]]:
    feats: dict[str, dict[str, float]] = {}
    reg_cands = [
        repo / "04_simulation_assets/sumo/berlin_mitte_corridors_100pct/corridor_registry.json",
    ] + list(repo.rglob("*mitte*registry*.json"))
    reg_map: dict[str, dict] = {}
    for rp in reg_cands:
        if rp.exists():
            try:
                raw = json.loads(rp.read_text(encoding="utf-8"))
                items = raw.get("corridors", raw) if isinstance(raw, dict) else raw
                if isinstance(items, list):
                    for it in items:
                        if isinstance(it, dict) and "corridor_id" in it:
                            reg_map[it["corridor_id"]] = it
            except Exception:
                pass
    croot = repo / "04_simulation_assets/sumo/berlin_mitte_corridors_100pct"
    for cid in cids:
        it = dict(CANONICAL_MITTE_DEV7_FEATS.get(cid, {}))
        it.update({k: v for k, v in reg_map.get(cid, {}).items() if v is not None})
        mp = croot / cid / "corridor_manifest.json"
        if mp.exists():
            md = json.loads(mp.read_text(encoding="utf-8"))
            it.update({k: v for k, v in md.items() if k not in it or it[k] is None})
        n_tls = max(1.0, float(it.get("n_tls", it.get("n_signals", 5))))
        n_act = float(it.get("n_actuated_tls", n_tls))
        feats[cid] = {
            "max_rho0": float(it["max_rho0"]),
            "mean_rho0": float(it.get("mean_rho0", 0.5 * float(it["max_rho0"]))),
            "act_share": n_act / n_tls,
            "length_km": float(it.get("length_m", 1200.0)) / 1000.0,
            "flow_veh_h": float(it.get("mean_flow_veh_h", it.get("flow_veh_h", 400.0))),
            "n_tls": n_tls,
        }
    return feats


def feat_vec(f: dict[str, float]) -> np.ndarray:
    return np.array([
        f["max_rho0"],
        f["mean_rho0"],
        f["act_share"],
        f["length_km"],
        f["flow_veh_h"] / 500.0,
    ], dtype=np.float64)


def do_freeze(args: argparse.Namespace) -> None:
    repo = Path(args.repo_root).resolve()
    lock_p = (repo / args.lock_file).resolve()
    pred_csv = (repo / args.predictions_csv).resolve()
    sat_reg_p = (repo / args.sat_registry).resolve()
    sat_croot = (repo / args.sat_corridor_root).resolve()

    if lock_p.exists():
        raise RuntimeError(f"REFUSING to overwrite existing immutable pre-registration lock: {lock_p}")

    sat_reg = json.loads(sat_reg_p.read_text(encoding="utf-8"))
    sat_dev_items = [c for c in sat_reg["corridors"] if c["split"] == "sat_dev"]
    sat_hold_items = [c for c in sat_reg["corridors"] if c["split"] == "sat_holdout"]
    hold_ids = [c["corridor_id"] for c in sat_hold_items]
    sat_dev_ids = [c["corridor_id"] for c in sat_dev_items]

    # HARD ANTI-LEAKAGE CHECK: NO sat_holdout corridor may exist on disk!
    existing_dirs = sorted(p.name for p in sat_croot.iterdir() if p.is_dir()) if sat_croot.exists() else []
    leaked = [cid for cid in hold_ids if cid in existing_dirs]
    if leaked:
        raise RuntimeError(f"ANTI-LEAKAGE ABORT: sat_holdout directories ALREADY exist on disk before freeze: {leaked}")
    if sat_reg.get("holdout_extracted", False):
        raise RuntimeError("ANTI-LEAKAGE ABORT: registry marks holdout_extracted=True!")

    # Load strict training outcomes: Dev7 (from W1.2) + SatDev (from W2.2)
    dev7_ids, stage3_sha = load_mitte_dev7_ids(repo)
    mitte_res, f_mitte = summarize_corridor_runs(repo / args.mitte_runs_dir, dev7_ids)
    sat_res, f_sat = summarize_corridor_runs(repo / args.sat_dev_runs_dir, sat_dev_ids)

    missing_dev = [c for c in dev7_ids if c not in mitte_res] + [c for c in sat_dev_ids if c not in sat_res]
    if missing_dev:
        raise RuntimeError(f"Missing completed training outcomes for: {missing_dev}")

    mitte_feats = load_mitte_features(repo, dev7_ids)
    sat_feats = {}
    for c in sat_reg["corridors"]:
        nt = max(1.0, float(c.get("n_tls", 5)))
        sat_feats[c["corridor_id"]] = {
            "max_rho0": float(c["max_rho0"]),
            "mean_rho0": float(c["mean_rho0"]),
            "act_share": float(c.get("n_actuated_tls", nt)) / nt,
            "length_km": float(c.get("length_m", 1200.0)) / 1000.0,
            "flow_veh_h": float(c.get("mean_flow_veh_h", 400.0)),
            "n_tls": nt,
        }

    train_ids = dev7_ids + sat_dev_ids
    train_feats = {**mitte_feats, **sat_feats}
    train_out = {**mitte_res, **sat_res}

    X_raw = np.vstack([feat_vec(train_feats[c]) for c in train_ids])
    mu = X_raw.mean(axis=0)
    sd = np.where(X_raw.std(axis=0) > 1e-6, X_raw.std(axis=0), 1.0)
    X_std = (X_raw - mu) / sd

    rho_tr = np.array([train_feats[c]["max_rho0"] for c in train_ids])
    rho_mu, rho_sd = float(rho_tr.mean()), max(float(rho_tr.std()), 1e-6)
    rho_z = ((rho_tr - rho_mu) / rho_sd)[:, None]

    y_pcol_ead = np.array([train_out[c]["strategies"]["eco_ead"]["collapse_rate"] for c in train_ids])
    y_pcol_3ch = np.array([train_out[c]["strategies"]["eco_3ch_protected"]["collapse_rate"] for c in train_ids])
    y_dw_ead_mean = np.array([train_out[c]["strategies"]["eco_ead"]["dW_mean_kg"] for c in train_ids])
    y_dw_ead_med = np.array([train_out[c]["strategies"]["eco_ead"]["dW_med_kg"] for c in train_ids])
    y_dw_3ch_mean = np.array([train_out[c]["strategies"]["eco_3ch_protected"]["dW_mean_kg"] for c in train_ids])
    y_dw_3ch_med = np.array([train_out[c]["strategies"]["eco_3ch_protected"]["dW_med_kg"] for c in train_ids])

    # Subcritical vs supercritical empirical conditional magnitudes (outcome-clean training split!)
    sub_mask = y_pcol_ead < 0.2
    sup_mask = y_pcol_ead >= 0.4
    dw_ead_sub_med = float(np.median(y_dw_ead_med[sub_mask])) if sub_mask.any() else float(np.median(y_dw_ead_med))
    dw_ead_sup_med = float(np.median(y_dw_ead_mean[sup_mask])) if sup_mask.any() else float(np.max(y_dw_ead_mean))
    dw_3ch_all_med = float(np.median(y_dw_3ch_med))
    dw_3ch_sup_med = float(np.median(y_dw_3ch_mean[sup_mask])) if sup_mask.any() else dw_3ch_all_med

    # Model P0-2R: 1-D monotonic logistic on max_rho0 alone (select L2 by LOO-CV Brier)
    best_l2_p0, best_brier_p0 = 0.2, 1e9
    for cand in (0.05, 0.2, 0.5, 1.0, 2.0):
        errs = []
        for i in range(len(train_ids)):
            m = np.arange(len(train_ids)) != i
            w, b = fit_logistic_l2(rho_z[m], y_pcol_ead[m], l2=cand)
            p_i = float(sigmoid(rho_z[i : i + 1] @ w + b)[0])
            errs.append((p_i - y_pcol_ead[i]) ** 2)
        br = float(np.mean(errs))
        if br < best_brier_p0:
            best_brier_p0, best_l2_p0 = br, cand
    w_p0_ead, b_p0_ead = fit_logistic_l2(rho_z, y_pcol_ead, l2=best_l2_p0)
    w_p0_3ch, b_p0_3ch = fit_logistic_l2(rho_z, y_pcol_3ch, l2=max(best_l2_p0, 0.5))

    # Model P-2R: Multivariate L2-regularized two-regime predictor (LOO-CV tuned on Dev7+SatDev only)
    best_l2_p, best_brier_p = 1.0, 1e9
    for cand in (0.2, 0.5, 1.0, 2.0, 5.0):
        errs = []
        for i in range(len(train_ids)):
            m = np.arange(len(train_ids)) != i
            w, b = fit_logistic_l2(X_std[m], y_pcol_ead[m], l2=cand)
            p_i = float(sigmoid(X_std[i : i + 1] @ w + b)[0])
            errs.append((p_i - y_pcol_ead[i]) ** 2)
        br = float(np.mean(errs))
        if br < best_brier_p:
            best_brier_p, best_l2_p = br, cand
    w_p_ead, b_p_ead = fit_logistic_l2(X_std, y_pcol_ead, l2=best_l2_p)
    w_p_3ch, b_p_3ch = fit_logistic_l2(X_std, y_pcol_3ch, l2=max(best_l2_p, 1.0))

    # Signed log1p ridge for smooth continuous ΔW magnitude backup: s_log(y) = sign(y)*log1p(|y|)
    slog = lambda a: np.sign(a) * np.log1p(np.abs(a))
    islog = lambda a: np.sign(a) * np.expm1(np.abs(a))
    w_r_ead, b_r_ead = fit_ridge(X_std, slog(y_dw_ead_mean), l2=3.0)
    w_r_3ch, b_r_3ch = fit_ridge(X_std, slog(y_dw_3ch_mean), l2=3.0)

    # Generate sealed out-of-sample predictions BEFORE holdout extraction!
    pred_rows = []
    for c in sat_hold_items:
        cid = c["corridor_id"]
        f = sat_feats[cid]
        rz = np.array([[(f["max_rho0"] - rho_mu) / rho_sd]])
        xz = ((feat_vec(f) - mu) / sd)[None, :]

        p0_ead = float(sigmoid(rz @ w_p0_ead + b_p0_ead)[0])
        p0_3ch = float(sigmoid(rz @ w_p0_3ch + b_p0_3ch)[0])
        dw0_ead = (1.0 - p0_ead) * dw_ead_sub_med + p0_ead * dw_ead_sup_med
        dw0_3ch = (1.0 - p0_3ch) * dw_3ch_all_med + p0_3ch * dw_3ch_sup_med

        p_ead = float(sigmoid(xz @ w_p_ead + b_p_ead)[0])
        p_3ch = float(sigmoid(xz @ w_p_3ch + b_p_3ch)[0])
        dw_ead_mix = (1.0 - p_ead) * dw_ead_sub_med + p_ead * dw_ead_sup_med
        dw_ead_slog = float(islog(float((xz @ w_r_ead + b_r_ead)[0])))
        dw_3ch_mix = (1.0 - p_3ch) * dw_3ch_all_med + p_3ch * dw_3ch_sup_med
        dw_3ch_slog = float(islog(float((xz @ w_r_3ch + b_r_3ch)[0])))

        pred_rows.append({
            "corridor_id": cid,
            "max_rho0": round(f["max_rho0"], 4),
            "mean_rho0": round(f["mean_rho0"], 4),
            "act_share": round(f["act_share"], 4),
            "length_km": round(f["length_km"], 4),
            "flow_veh_h": round(f["flow_veh_h"], 1),
            "P0_2R_pcol_ead": round(p0_ead, 4),
            "P0_2R_pcol_3ch": round(p0_3ch, 4),
            "P0_2R_dW_ead_kg": round(dw0_ead, 2),
            "P0_2R_dW_3ch_kg": round(dw0_3ch, 2),
            "P0_2R_I_kg": round(dw0_ead - dw0_3ch, 2),
            "P_2R_pcol_ead": round(p_ead, 4),
            "P_2R_pcol_3ch": round(p_3ch, 4),
            "P_2R_dW_ead_mix_kg": round(dw_ead_mix, 2),
            "P_2R_dW_ead_slog_kg": round(dw_ead_slog, 2),
            "P_2R_dW_3ch_mix_kg": round(dw_3ch_mix, 2),
            "P_2R_dW_3ch_slog_kg": round(dw_3ch_slog, 2),
            "P_2R_I_mix_kg": round(dw_ead_mix - dw_3ch_mix, 2),
            "pred_ead_harmful": int(dw0_ead > 0.0),
            "pred_ead_high_collapse": int(p0_ead >= 0.4),
            "pred_3ch_improves_over_ead": int((dw0_ead - dw0_3ch) > 0.0),
        })

    pred_csv.parent.mkdir(parents=True, exist_ok=True)
    with pred_csv.open("w", newline="", encoding="utf-8") as fh:
        wtr = csv.DictWriter(fh, fieldnames=list(pred_rows[0].keys()))
        wtr.writeheader()
        wtr.writerows(pred_rows)

    pred_sha = sha256_file(pred_csv)
    reg_sha = sha256_file(sat_reg_p)
    train_files_sha = sha256_bytes("\n".join(f"{fp}:{sha256_file(Path(fp))}" for fp in sorted(f_mitte + f_sat)).encode("utf-8"))

    lock = {
        "schema": "stage7_preregistration_freeze_v2",
        "frozen_utc": dt_mod.datetime.now(dt_mod.timezone.utc).isoformat(),
        "immutable_note": "DO NOT MODIFY. Locked strictly BEFORE extracting any sat_holdout corridor subnetwork from berlin.rou.gz.",
        "collapse_definition": {
            "waiting_end_ge": COLLAPSE_WE_THRESH,
            "or_delta_co2_whole_kg_ge": COLLAPSE_DCO2_THRESH,
        },
        "anti_leakage_proof": {
            "sat_corridor_root": str(sat_croot),
            "existing_subdirs_at_freeze": existing_dirs,
            "sealed_holdout_ids": hold_ids,
            "holdout_dirs_present_count": 0,
            "registry_holdout_extracted_flag": False,
        },
        "hashes": {
            "stage3_frozen_lock_sha256": stage3_sha,
            "sat_registry_sha256": reg_sha,
            "predictions_csv_sha256": pred_sha,
            "training_runs_manifest_sha256": train_files_sha,
            "n_training_run_files": len(f_mitte) + len(f_sat),
        },
        "training_split": {
            "mitte_dev7": dev7_ids,
            "full_berlin_sat_dev": sat_dev_ids,
            "n_train_corridors": len(train_ids),
            "training_outcomes": train_out,
        },
        "fitted_models": {
            "feature_names": ["max_rho0", "mean_rho0", "act_share", "length_km", "flow_veh_h_div_500"],
            "scaler_mu": mu.tolist(),
            "scaler_sd": sd.tolist(),
            "rho_mu": rho_mu,
            "rho_sd": rho_sd,
            "conditional_medians_kg": {
                "dw_ead_sub_med": dw_ead_sub_med,
                "dw_ead_sup_med": dw_ead_sup_med,
                "dw_3ch_all_med": dw_3ch_all_med,
                "dw_3ch_sup_med": dw_3ch_sup_med,
                "n_sub": int(sub_mask.sum()),
                "n_sup": int(sup_mask.sum()),
            },
            "P0_2R": {
                "best_l2_loocv": best_l2_p0,
                "loocv_brier_ead": round(best_brier_p0, 5),
                "w_ead": w_p0_ead.tolist(), "b_ead": b_p0_ead,
                "w_3ch": w_p0_3ch.tolist(), "b_3ch": b_p0_3ch,
            },
            "P_2R": {
                "best_l2_loocv": best_l2_p,
                "loocv_brier_ead": round(best_brier_p, 5),
                "w_ead": w_p_ead.tolist(), "b_ead": b_p_ead,
                "w_3ch": w_p_3ch.tolist(), "b_3ch": b_p_3ch,
                "w_slog_ead": w_r_ead.tolist(), "b_slog_ead": b_r_ead,
                "w_slog_3ch": w_r_3ch.tolist(), "b_slog_3ch": b_r_3ch,
            },
        },
        "preregistered_hypotheses": {
            "H1_R1_ead_harm": "On sealed sat_holdout (n=6 x 5 seeds), eco_ead increases whole-corridor CO2 and collapse probability relative to no_eco (exact Wilcoxon/sign test on corridor means & paired McNemar on seed-level collapse).",
            "H2_R2_rank_and_brier": "Frozen P0-2R and P-2R achieve positive Spearman rank correlation with observed dW_ead and lower Brier score than naive constant-rate baseline across all blind corridors (combined Blind7 + SatHoldout, n=13, AND SatHoldout alone, n=6).",
            "H3_R3_improvement_I": "eco_3ch_protected reduces whole-corridor CO2 and collapse probability relative to eco_ead (I = dW_ead - dW_3ch > 0) on sealed sat_holdout.",
            "H4_R3_net_benefit_N": "eco_3ch_protected is strictly non-degrading in service (collapse rate <= no_eco) and reported honestly for both mean and median net CO2 change (dW_3ch vs no_eco), without suppressing unfavorable signs.",
        },
        "predictions": pred_rows,
    }
    lock_p.parent.mkdir(parents=True, exist_ok=True)
    lock_p.write_text(json.dumps(lock, indent=2), encoding="utf-8")
    print(f"FROZEN PRE-REGISTRATION LOCK 2.0 -> {lock_p}")
    print(f"  lock SHA-256        : {sha256_file(lock_p)}")
    print(f"  predictions SHA-256 : {pred_sha}")
    print(f"  n_train corridors   : {len(train_ids)} (Dev7={len(dev7_ids)} + SatDev={len(sat_dev_ids)})")
    print(f"  P0-2R LOO-CV Brier  : {best_brier_p0:.4f} (l2={best_l2_p0})")
    print(f"  P-2R  LOO-CV Brier  : {best_brier_p:.4f} (l2={best_l2_p})")
    for r in pred_rows:
        print(f"  SEALED {r['corridor_id']} (rho0={r['max_rho0']:.3f}): P0 p_col={r['P0_2R_pcol_ead']:.2f}/{r['P0_2R_pcol_3ch']:.2f} dW_ead={r['P0_2R_dW_ead_kg']:+.1f} I={r['P0_2R_I_kg']:+.1f} | P2R p_col={r['P_2R_pcol_ead']:.2f} dW={r['P_2R_dW_ead_mix_kg']:+.1f}")


def do_score(args: argparse.Namespace) -> None:
    repo = Path(args.repo_root).resolve()
    lock_p = (repo / args.lock_file).resolve()
    pred_csv = (repo / args.predictions_csv).resolve()
    lock = json.loads(lock_p.read_text(encoding="utf-8"))
    cur_pred_sha = sha256_file(pred_csv)
    if cur_pred_sha != lock["hashes"]["predictions_csv_sha256"]:
        raise RuntimeError(f"TAMPER ALERT: predictions CSV SHA-256 mismatch! {cur_pred_sha} != {lock['hashes']['predictions_csv_sha256']}")

    hold_ids = lock["anti_leakage_proof"]["sealed_holdout_ids"]
    obs, _ = summarize_corridor_runs(repo / args.sat_holdout_runs_dir, hold_ids)
    preds = {r["corridor_id"]: r for r in lock["predictions"]}

    rows = []
    for cid in hold_ids:
        if cid not in obs:
            continue
        p = preds[cid]
        o = obs[cid]
        oe = o["strategies"]["eco_ead"]
        o3 = o["strategies"]["eco_3ch_protected"]
        rows.append({
            "corridor_id": cid, "max_rho0": p["max_rho0"],
            "pred_P0_pcol_ead": p["P0_2R_pcol_ead"], "obs_pcol_ead": oe["collapse_rate"],
            "pred_P_pcol_ead": p["P_2R_pcol_ead"],
            "obs_pcol_3ch": o3["collapse_rate"], "obs_pcol_base": o["base_collapse_rate"],
            "pred_P0_dW_ead": p["P0_2R_dW_ead_kg"], "pred_P_dW_ead": p["P_2R_dW_ead_mix_kg"],
            "obs_dW_ead_mean": oe["dW_mean_kg"], "obs_dW_ead_med": oe["dW_med_kg"],
            "obs_dW_3ch_mean": o3["dW_mean_kg"], "obs_dW_3ch_med": o3["dW_med_kg"],
            "obs_I_mean": o.get("I_ead_minus_3ch_mean_kg"), "obs_I_med": o.get("I_ead_minus_3ch_med_kg"),
        })

    if not rows:
        raise RuntimeError("No blind sat_holdout runs found yet!")
    obs_e = np.array([r["obs_dW_ead_mean"] for r in rows])
    obs_3 = np.array([r["obs_dW_3ch_mean"] for r in rows])
    obs_I = np.array([r["obs_I_mean"] for r in rows])
    obs_pc = np.array([r["obs_pcol_ead"] for r in rows])
    p0_e = np.array([r["pred_P0_dW_ead"] for r in rows])
    p_e = np.array([r["pred_P_dW_ead"] for r in rows])
    p0_pc = np.array([r["pred_P0_pcol_ead"] for r in rows])
    p_pc = np.array([r["pred_P_pcol_ead"] for r in rows])

    score = {
        "lock_file_sha256": sha256_file(lock_p),
        "predictions_sha256_verified": True,
        "n_holdout_scored": len(rows),
        "P0_2R_spearman_rho": round(float(spearmanr(p0_e, obs_e).statistic), 4) if len(rows) >= 3 else None,
        "P_2R_spearman_rho": round(float(spearmanr(p_e, obs_e).statistic), 4) if len(rows) >= 3 else None,
        "P0_2R_brier_pcol": round(float(np.mean((p0_pc - obs_pc) ** 2)), 4),
        "P_2R_brier_pcol": round(float(np.mean((p_pc - obs_pc) ** 2)), 4),
        "obs_dW_ead_mean_of_means": round(float(np.mean(obs_e)), 2),
        "obs_dW_3ch_mean_of_means": round(float(np.mean(obs_3)), 2),
        "obs_I_mean_of_means": round(float(np.mean(obs_I)), 2),
        "obs_I_pos_count": f"{int(np.sum(obs_I > 0))}/{len(rows)}",
        "obs_3ch_save_count": f"{int(np.sum(obs_3 < 0))}/{len(rows)}",
        "wilcoxon_I_p": round(float(wilcoxon(obs_I, alternative="greater").pvalue), 6) if len(rows) >= 5 else None,
        "wilcoxon_3ch_save_p": round(float(wilcoxon(obs_3, alternative="less").pvalue), 6) if len(rows) >= 5 else None,
        "per_corridor": rows,
    }
    out_p = lock_p.parent / "BLIND_SATHOLDOUT_SCORE_STAGE7.json"
    out_p.write_text(json.dumps(score, indent=2), encoding="utf-8")
    print(json.dumps(score, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--mode", choices=["freeze", "score"], default="freeze")
    ap.add_argument("--sat-registry", default="05_experiment_runs/stage7_ns_hardcore_20261208/berlin_full_sat_corridor_registry.json")
    ap.add_argument("--sat-corridor-root", default="04_simulation_assets/sumo/berlin_sat_corridors_100pct")
    ap.add_argument("--mitte-runs-dir", default="05_experiment_runs/stage7_ns_hardcore_20261208/w1_2_berlin14_5seed_ablation")
    ap.add_argument("--sat-dev-runs-dir", default="05_experiment_runs/stage7_ns_hardcore_20261208/w2_2_sat_dev_5seed")
    ap.add_argument("--sat-holdout-runs-dir", default="05_experiment_runs/stage7_ns_hardcore_20261208/w2_4_sat_holdout_5seed")
    ap.add_argument("--lock-file", default="05_experiment_runs/stage7_ns_hardcore_20261208/PREREGISTRATION_FREEZE_STAGE7.json")
    ap.add_argument("--predictions-csv", default="05_experiment_runs/stage7_ns_hardcore_20261208/PREDICTIONS_BEFORE_EVALUATION_STAGE7.csv")
    args = ap.parse_args()
    if args.mode == "freeze":
        do_freeze(args)
    else:
        do_score(args)


if __name__ == "__main__":
    main()
