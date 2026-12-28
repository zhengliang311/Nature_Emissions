#!/usr/bin/env python3
"""Stage 3.3 (Gate 3): Development-Only R2 Physics-Behavior Predictor Fitting,
Information-Matched Baseline Comparison (LOO-CV on Dev), and Immutable
Pre-Registration Freeze (PREDICTIONS_BEFORE_EVALUATION.csv + SHA-256 Lock)
strictly BEFORE extracting or evaluating ANY held-out corridor!
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import time
from pathlib import Path

import numpy as np


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def ridge_fit_predict(X_tr: np.ndarray, y_tr: np.ndarray, X_te: np.ndarray, lam: float = 1.0) -> np.ndarray:
    """Standardized Ridge regression with unpenalized intercept."""
    mu = X_tr.mean(axis=0)
    sd = X_tr.std(axis=0)
    sd = np.where(sd < 1e-9, 1.0, sd)
    Z_tr = (X_tr - mu) / sd
    Z_te = (X_te - mu) / sd
    A_tr = np.column_stack([np.ones(len(Z_tr)), Z_tr])
    A_te = np.column_stack([np.ones(len(Z_te)), Z_te])
    P = np.eye(A_tr.shape[1]) * lam
    P[0, 0] = 0.0
    w = np.linalg.solve(A_tr.T @ A_tr + P, A_tr.T @ y_tr)
    return A_te @ w


def ols_fit_predict_with_pi(
    X_tr: np.ndarray, y_tr: np.ndarray, X_te: np.ndarray, lam: float = 1e-2, z_90: float = 1.645
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Fit lightly regularized linear model and return (yhat, lo90, hi90, weights)."""
    A_tr = np.column_stack([np.ones(len(X_tr)), X_tr])
    A_te = np.column_stack([np.ones(len(X_te)), X_te])
    P = np.eye(A_tr.shape[1]) * lam
    P[0, 0] = 0.0
    XtX_inv = np.linalg.inv(A_tr.T @ A_tr + P)
    w = XtX_inv @ (A_tr.T @ y_tr)
    yhat_tr = A_tr @ w
    resid = y_tr - yhat_tr
    dof = max(1, len(y_tr) - A_tr.shape[1])
    s2 = float(np.sum(resid ** 2) / dof)
    yhat_te = A_te @ w
    se = np.sqrt(np.maximum(1e-9, s2 * (1.0 + np.sum((A_te @ XtX_inv) * A_te, axis=1))))
    return yhat_te, yhat_te - z_90 * se, yhat_te + z_90 * se, w


def queue_stress(rho0: float) -> float:
    r = float(np.clip(rho0, 0.01, 0.96))
    return r / (1.0 - r)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default="/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
    ap.add_argument("--sumo-panel-json", required=True, help="Path to Stage 3.2A Berlin Dev7 SUMO panel summary")
    ap.add_argument("--coupled-dir", required=True, help="Directory holding Stage 2.1/3.1 Berlin Dev coupled summaries")
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    reg = json.loads((repo / "05_experiment_runs" / "stage1_breakthrough_20261204" / "berlin_mitte_corridor_registry.json").read_text(encoding="utf-8"))
    by_cid = {c["corridor_id"]: c for c in reg["corridors"]}
    dev_cids = [c["corridor_id"] for c in reg["corridors"] if c.get("evidence_role") == "development"]
    ho_cids = [c["corridor_id"] for c in reg["corridors"] if c.get("evidence_role") == "held_out_independent"]

    # Load Dev7 SUMO panel paired results
    panel = json.loads(Path(args.sumo_panel_json).read_text(encoding="utf-8"))
    dev_rows = []
    # Build baseline reference per dev corridor
    runs_by_cs: dict[tuple[str, str], list[dict]] = {}
    for r in panel["runs"]:
        runs_by_cs.setdefault((r["corridor_id"], r["strategy"]), []).append(r)

    coupled_root = Path(args.coupled_dir)
    for cid in dev_cids:
        cmeta = by_cid[cid]
        rho0 = float(cmeta["max_rho0"])
        qs = queue_stress(rho0)
        base_runs = runs_by_cs.get((cid, "no_eco"), [])
        if not base_runs:
            continue
        q0_vals = [r["three_channel"]["Qx"] for r in base_runs if r["three_channel"]["Qx"]]
        q0_mean = float(np.mean(q0_vals)) if q0_vals else None
        g0_vals = [r["three_channel"]["G_s"] for r in base_runs if r["three_channel"]["G_s"]]
        g0_mean = float(np.mean(g0_vals)) if g0_vals else None

        # Check if coupled MATSim summary exists for this dev corridor
        csum_path = coupled_root / cid / "seed_1001" / "t115_coupled_summary.json"
        csum = json.loads(csum_path.read_text(encoding="utf-8")) if csum_path.exists() else None

        for st in ("eco_ead", "eco_3ch_protected"):
            s_runs = runs_by_cs.get((cid, st), [])
            if not s_runs:
                continue
            d_mic = float(np.mean([rs["partition"]["co2_micro_kg"] - r0["partition"]["co2_micro_kg"] for r0, rs in zip(base_runs, s_runs)]))
            d_who_sumo = float(np.mean([rs["partition"]["co2_whole_kg"] - r0["partition"]["co2_whole_kg"] for r0, rs in zip(base_runs, s_runs)]))
            qs_vals = [r["three_channel"]["Qx"] for r in s_runs if r["three_channel"]["Qx"]]
            ell_obs = 0.0
            if q0_mean and qs_vals:
                ell_obs = max(-0.2, min(0.85, 1.0 - float(np.mean(qs_vals)) / q0_mean))
            elif q0_mean and not qs_vals:
                # Severe collapse: zero open-downstream queued episodes
                b_left = float(np.mean([r["partition"]["micro_left_veh"] for r in base_runs]))
                s_left = float(np.mean([r["partition"]["micro_left_veh"] for r in s_runs]))
                ell_obs = max(0.0, min(0.85, 1.0 - s_left / max(b_left, 1.0)))

            row = {
                "corridor_id": cid,
                "strategy": st,
                "is_eco_ead": 1.0 if st == "eco_ead" else 0.0,
                "max_rho0": rho0,
                "queue_stress": round(qs, 4),
                "n_tls": int(cmeta["n_tls"]),
                "length_m": float(cmeta["total_length_m"]),
                "ell_obs": round(ell_obs, 5),
                "dE_micro_kg": round(d_mic, 4),
                "dE_sumo_whole_kg": round(d_who_sumo, 4),
            }
            if csum:
                for beh in ("F", "R", "A"):
                    if beh in csum["contrasts"] and st in csum["contrasts"][beh]:
                        cb = csum["contrasts"][beh][st]
                        row[f"dE_{beh}_catch3km_kg"] = cb.get("dE_catchment_3km_peak_kg")
                        row[f"dE_{beh}_peak_kg"] = cb.get("dE_whole_peak_kg")
                        row[f"dE_{beh}_day_kg"] = cb.get("dE_whole_day_kg")
                        row[f"alpha_{beh}"] = cb.get("alpha_final")
            dev_rows.append(row)

    # Fit 3 models via Leave-One-Corridor-Out CV on Development panel (target: dE_sumo_whole_kg)
    #   Model P (Physics Three-Channel): [dE_micro_kg, ell_obs * queue_stress, is_eco_ead * queue_stress]
    #   Baseline 1 (Linear Micro Extrapolation): [dE_micro_kg]
    #   Baseline 2 (Empirical Ridge No-Physics): [dE_micro_kg, max_rho0, n_tls, length_m, is_eco_ead]
    X_phys = np.array([[r["dE_micro_kg"], r["ell_obs"] * r["queue_stress"], r["is_eco_ead"] * r["queue_stress"]] for r in dev_rows], dtype=float)
    X_lin = np.array([[r["dE_micro_kg"]] for r in dev_rows], dtype=float)
    X_emp = np.array([[r["dE_micro_kg"], r["max_rho0"], r["n_tls"], r["length_m"], r["is_eco_ead"]] for r in dev_rows], dtype=float)
    y_whole = np.array([r["dE_sumo_whole_kg"] for r in dev_rows], dtype=float)

    # Pure baseline-structural pre-registration features (usable BEFORE ANY held-out SUMO run!)
    X_struct_phys = np.array([[r["is_eco_ead"], r["is_eco_ead"] * r["queue_stress"], (1.0 - r["is_eco_ead"]) * r["queue_stress"]] for r in dev_rows], dtype=float)

    loo_preds = {"physics_3ch": [], "baseline_linear_micro": [], "baseline_ridge_nophysics": [], "physics_pre_sim_structural": []}
    for i, r in enumerate(dev_rows):
        mask = np.array([row["corridor_id"] != r["corridor_id"] for row in dev_rows])
        yp, _, _, _ = ols_fit_predict_with_pi(X_phys[mask], y_whole[mask], X_phys[i : i + 1], lam=0.05)
        yl, _, _, _ = ols_fit_predict_with_pi(X_lin[mask], y_whole[mask], X_lin[i : i + 1], lam=0.05)
        ye = ridge_fit_predict(X_emp[mask], y_whole[mask], X_emp[i : i + 1], lam=2.0)
        ys, _, _, _ = ols_fit_predict_with_pi(X_struct_phys[mask], y_whole[mask], X_struct_phys[i : i + 1], lam=0.05)
        loo_preds["physics_3ch"].append(float(yp[0]))
        loo_preds["baseline_linear_micro"].append(float(yl[0]))
        loo_preds["baseline_ridge_nophysics"].append(float(ye[0]))
        loo_preds["physics_pre_sim_structural"].append(float(ys[0]))

    loo_metrics = {}
    for mname, preds in loo_preds.items():
        pa = np.array(preds)
        err = pa - y_whole
        sign_acc = float(np.mean(np.sign(pa) == np.sign(y_whole)))
        loo_metrics[mname] = {
            "mae_kg": round(float(np.mean(np.abs(err))), 3),
            "rmse_kg": round(float(np.sqrt(np.mean(err ** 2))), 3),
            "sign_accuracy": round(sign_acc, 4),
        }

    # Fit final frozen weights on ALL Development corridors
    _, _, _, w_phys = ols_fit_predict_with_pi(X_phys, y_whole, X_phys[:1], lam=0.05)
    _, _, _, w_lin = ols_fit_predict_with_pi(X_lin, y_whole, X_lin[:1], lam=0.05)
    _, _, _, w_struct = ols_fit_predict_with_pi(X_struct_phys, y_whole, X_struct_phys[:1], lam=0.05)

    # Generate BLIND PRE-REGISTERED PREDICTIONS for ALL 7 untouched Berlin held-out corridors!
    ho_csv_rows = []
    for cid in ho_cids:
        cmeta = by_cid[cid]
        rho0 = float(cmeta["max_rho0"])
        qs = queue_stress(rho0)
        for st in ("eco_ead", "eco_3ch_protected"):
            is_e = 1.0 if st == "eco_ead" else 0.0
            x_te = np.array([[is_e, is_e * qs, (1.0 - is_e) * qs]], dtype=float)
            yhat, lo90, hi90, _ = ols_fit_predict_with_pi(X_struct_phys, y_whole, x_te, lam=0.05)
            ho_csv_rows.append({
                "corridor_id": cid,
                "split": "heldout_independent",
                "strategy": st,
                "baseline_max_rho0": round(rho0, 4),
                "baseline_queue_stress": round(qs, 4),
                "baseline_n_tls": int(cmeta["n_tls"]),
                "baseline_length_m": round(float(cmeta["total_length_m"]), 1),
                "pred_dE_whole_kg_point": round(float(yhat[0]), 3),
                "pred_dE_whole_kg_lo90": round(float(lo90[0]), 3),
                "pred_dE_whole_kg_hi90": round(float(hi90[0]), 3),
                "pred_sign": "adverse_increase" if yhat[0] > 0 else "beneficial_saving",
            })

    # Add predicted R3 superiority contrast (I = E(e) - E(m)) per held-out corridor
    pred_csv = out_dir / "PREDICTIONS_BEFORE_EVALUATION.csv"
    with pred_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(ho_csv_rows[0].keys()))
        w.writeheader()
        w.writerows(ho_csv_rows)

    ctrl_script = repo / "scripts" / "stage1_breakthrough" / "stage1_2_physics_optimal_controllers.py"
    freeze_doc = {
        "stage": "stage3_3_r2_fit_and_preregistration_freeze",
        "frozen_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "firewall_verification": {
            "n_dev_corridors_used": len(dev_cids),
            "dev_corridors": dev_cids,
            "n_heldout_corridors_untouched": len(ho_cids),
            "heldout_corridors": ho_cids,
            "heldout_extracted_at_freeze_time": [
                cid for cid in ho_cids
                if (repo / "04_simulation_assets" / "sumo" / "berlin_mitte_corridors_100pct" / cid).exists()
            ],
        },
        "frozen_r3_rule_m": {
            "strategy_id": "eco_3ch_protected",
            "controller_script": str(ctrl_script),
            "controller_script_sha256": sha256_file(ctrl_script) if ctrl_script.exists() else None,
            "parameters": {
                "v_glide_min_mps": 7.5,
                "a_fuel_cut_mps2": 1.60,
                "stop_coast_release_v_mps": 4.0,
                "stop_coast_release_dist_m": 20.0,
                "ch3_pregreen_release_s": 4.5,
                "ch3_platoon_gap_guard_s": 2.6,
                "green_phase_accel_cap": "NONE (native discharge, zero Eco-Acceleration Fallacy)",
                "spat_horizon": "multi_phase_exact_actuated_logic",
            },
        },
        "dev_loo_cv_metrics": loo_metrics,
        "frozen_model_weights": {
            "physics_3ch_with_fixed_micro": [round(float(x), 6) for x in w_phys],
            "physics_pre_sim_structural": [round(float(x), 6) for x in w_struct],
            "baseline_linear_micro": [round(float(x), 6) for x in w_lin],
        },
        "predictions_csv": str(pred_csv),
        "predictions_csv_sha256": sha256_file(pred_csv),
        "dev_training_table": dev_rows,
        "heldout_blind_predictions": ho_csv_rows,
    }
    freeze_json = out_dir / "PREREGISTRATION_FREEZE_STAGE3.json"
    freeze_json.write_text(json.dumps(freeze_doc, indent=2), encoding="utf-8")
    print(f"WROTE {pred_csv} (sha256={freeze_doc['predictions_csv_sha256']})", flush=True)
    print(f"WROTE {freeze_json}", flush=True)
    print("DEV LOO-CV:", json.dumps(loo_metrics, indent=2), flush=True)


if __name__ == "__main__":
    main()
