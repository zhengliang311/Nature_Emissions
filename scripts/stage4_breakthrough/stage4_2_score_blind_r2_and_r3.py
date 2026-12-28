#!/usr/bin/env python3
"""Stage 4.2 (Gate 4): Blind Independent R2 Prediction Scoring (vs 2 Information-Matched Baselines),
Independent R3 Intervention Contrasts (I = E(e)-E(m), N = E(0)-E(m) with Paired Bootstrap Uncertainty),
and Exact 8-Combination R/D/M Shapley Attribution.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr, wilcoxon


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def exact_shapley_3player(v: dict[tuple[int, int, int], float]) -> dict:
    """Exact 3-player cooperative game Shapley attribution for (R, D, M) over all 8 subsets."""
    # v maps (r, d, m) in {0,1}^3 -> scalar outcome (e.g., E_whole - E_F)
    v0 = v[(0, 0, 0)]
    phi = {}
    players = [("R", 0), ("D", 1), ("M", 2)]
    for name, idx in players:
        total = 0.0
        for r in (0, 1):
            for d in (0, 1):
                for m in (0, 1):
                    state = [r, d, m]
                    if state[idx] == 1:
                        continue
                    s_size = sum(state)
                    # weight = |S|! (3 - |S| - 1)! / 3!
                    w = math.factorial(s_size) * math.factorial(2 - s_size) / 6.0
                    s_with = list(state)
                    s_with[idx] = 1
                    total += w * (v[tuple(s_with)] - v[tuple(state)])
        phi[name] = round(total, 4)

    # Pure main effects & pairwise/3-way interactions (Mobius decomposition)
    mR = v[(1, 0, 0)] - v0
    mD = v[(0, 1, 0)] - v0
    mM = v[(0, 0, 1)] - v0
    iRD = v[(1, 1, 0)] - v[(1, 0, 0)] - v[(0, 1, 0)] + v0
    iRM = v[(1, 0, 1)] - v[(1, 0, 0)] - v[(0, 0, 1)] + v0
    iDM = v[(0, 1, 1)] - v[(0, 1, 0)] - v[(0, 0, 1)] + v0
    iRDM = v[(1, 1, 1)] - (v0 + mR + mD + mM + iRD + iRM + iDM)
    return {
        "total_adaptation_A_minus_F": round(v[(1, 1, 1)] - v0, 4),
        "shapley": phi,
        "shapley_sum_check": round(sum(phi.values()), 4),
        "mobius": {
            "main_R": round(mR, 4), "main_D": round(mD, 4), "main_M": round(mM, 4),
            "inter_RD": round(iRD, 4), "inter_RM": round(iRM, 4), "inter_DM": round(iDM, 4),
            "inter_RDM": round(iRDM, 4),
        },
    }


def paired_bootstrap_ci(diffs: np.ndarray, n_boot: int = 10000, seed: int = 42) -> dict:
    rng = np.random.default_rng(seed)
    n = len(diffs)
    if n == 0:
        return {"n": 0, "mean": None, "ci95_lo": None, "ci95_hi": None}
    means = np.array([np.mean(rng.choice(diffs, size=n, replace=True)) for _ in range(n_boot)])
    p_wilcox = None
    if n >= 5 and np.any(diffs != 0):
        try:
            p_wilcox = round(float(wilcoxon(diffs).pvalue), 5)
        except Exception:
            p_wilcox = None
    return {
        "n": int(n),
        "mean": round(float(np.mean(diffs)), 4),
        "median": round(float(np.median(diffs)), 4),
        "sd": round(float(np.std(diffs, ddof=1)), 4) if n > 1 else 0.0,
        "ci95_lo": round(float(np.percentile(means, 2.5)), 4),
        "ci95_hi": round(float(np.percentile(means, 97.5)), 4),
        "n_positive": int(np.sum(diffs > 0)),
        "wilcoxon_p": p_wilcox,
    }


def ridge_fit_predict(X_tr: np.ndarray, y_tr: np.ndarray, X_te: np.ndarray, lam: float = 2.0) -> np.ndarray:
    mu = X_tr.mean(axis=0)
    sd = np.where(X_tr.std(axis=0) < 1e-9, 1.0, X_tr.std(axis=0))
    A_tr = np.column_stack([np.ones(len(X_tr)), (X_tr - mu) / sd])
    A_te = np.column_stack([np.ones(len(X_te)), (X_te - mu) / sd])
    P = np.eye(A_tr.shape[1]) * lam
    P[0, 0] = 0.0
    w = np.linalg.solve(A_tr.T @ A_tr + P, A_tr.T @ y_tr)
    return A_te @ w


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--freeze-json", required=True)
    ap.add_argument("--heldout-sumo-json", required=True)
    ap.add_argument("--heldout-coupled-dir", default="")
    ap.add_argument("--shapley-summaries", default="", help="Comma-separated paths to 8-combo t115_coupled_summary.json files")
    ap.add_argument("--out-json", required=True)
    args = ap.parse_args()

    freeze = json.loads(Path(args.freeze_json).read_text(encoding="utf-8"))
    pred_csv = Path(freeze["predictions_csv"])
    assert sha256_file(pred_csv) == freeze["predictions_csv_sha256"], "PREREGISTRATION SHA-256 MISMATCH!"

    ho_panel = json.loads(Path(args.heldout_sumo_json).read_text(encoding="utf-8"))
    runs_by_cs: dict[tuple[str, str], list[dict]] = {}
    for r in ho_panel["runs"]:
        runs_by_cs.setdefault((r["corridor_id"], r["strategy"]), []).append(r)

    # Reconstruct Dev training matrices for information-matched Baseline 2 (Ridge No-Physics) & Model P (with fixed micro)
    dev_rows = freeze["dev_training_table"]
    X_dev_phys = np.array([[r["dE_micro_kg"], r["ell_obs"] * r["queue_stress"], r["is_eco_ead"] * r["queue_stress"]] for r in dev_rows], dtype=float)
    X_dev_emp = np.array([[r["dE_micro_kg"], r["max_rho0"], r["n_tls"], r["length_m"], r["is_eco_ead"]] for r in dev_rows], dtype=float)
    y_dev = np.array([r["dE_sumo_whole_kg"] for r in dev_rows], dtype=float)

    w_phys = np.array(freeze["frozen_model_weights"]["physics_3ch_with_fixed_micro"], dtype=float)
    w_lin = np.array(freeze["frozen_model_weights"]["baseline_linear_micro"], dtype=float)

    # Evaluate blind predictions row-by-row from PREDICTIONS_BEFORE_EVALUATION.csv
    pre_rows = list(csv.DictReader(pred_csv.open("r", encoding="utf-8")))
    eval_rows = []
    for pr in pre_rows:
        cid = pr["corridor_id"]
        st = pr["strategy"]
        base_runs = sorted(runs_by_cs.get((cid, "no_eco"), []), key=lambda x: x["seed"])
        s_runs = sorted(runs_by_cs.get((cid, st), []), key=lambda x: x["seed"])
        if not base_runs or not s_runs:
            continue
        q0_vals = [r["three_channel"]["Qx"] for r in base_runs if r["three_channel"]["Qx"]]
        q0_mean = float(np.mean(q0_vals)) if q0_vals else None
        qs_vals = [r["three_channel"]["Qx"] for r in s_runs if r["three_channel"]["Qx"]]
        ell_obs = 0.0
        if q0_mean and qs_vals:
            ell_obs = max(-0.2, min(0.85, 1.0 - float(np.mean(qs_vals)) / q0_mean))
        elif q0_mean and not qs_vals:
            b_left = float(np.mean([r["partition"]["micro_left_veh"] for r in base_runs]))
            s_left = float(np.mean([r["partition"]["micro_left_veh"] for r in s_runs]))
            ell_obs = max(0.0, min(0.85, 1.0 - s_left / max(b_left, 1.0)))

        d_mic = float(np.mean([rs["partition"]["co2_micro_kg"] - r0["partition"]["co2_micro_kg"] for r0, rs in zip(base_runs, s_runs)]))
        d_who = float(np.mean([rs["partition"]["co2_whole_kg"] - r0["partition"]["co2_whole_kg"] for r0, rs in zip(base_runs, s_runs)]))

        is_e = 1.0 if st == "eco_ead" else 0.0
        qs = float(pr["baseline_queue_stress"])
        rho0 = float(pr["baseline_max_rho0"])
        n_tls = float(pr["baseline_n_tls"])
        len_m = float(pr["baseline_length_m"])

        pred_struct = float(pr["pred_dE_whole_kg_point"])
        lo90 = float(pr["pred_dE_whole_kg_lo90"])
        hi90 = float(pr["pred_dE_whole_kg_hi90"])
        pred_phys_micro = float(w_phys[0] + w_phys[1] * d_mic + w_phys[2] * (ell_obs * qs) + w_phys[3] * (is_e * qs))
        pred_lin = float(w_lin[0] + w_lin[1] * d_mic)
        pred_ridge = float(ridge_fit_predict(X_dev_emp, y_dev, np.array([[d_mic, rho0, n_tls, len_m, is_e]]))[0])

        eval_rows.append({
            "corridor_id": cid, "strategy": st, "max_rho0": rho0, "ell_obs": round(ell_obs, 4),
            "obs_dE_micro_kg": round(d_mic, 4), "obs_dE_whole_kg": round(d_who, 4),
            "pred_pre_sim_structural_kg": round(pred_struct, 3),
            "pred_physics_3ch_kg": round(pred_phys_micro, 3),
            "pred_baseline_linear_micro_kg": round(pred_lin, 3),
            "pred_baseline_ridge_nophysics_kg": round(pred_ridge, 3),
            "in_prereg_90pi": bool(lo90 <= d_who <= hi90),
        })

    obs_y = np.array([r["obs_dE_whole_kg"] for r in eval_rows], dtype=float)
    r2_scores = {}
    for key, label in [
        ("pred_physics_3ch_kg", "Model_P_Physics_3Ch"),
        ("pred_pre_sim_structural_kg", "Model_P0_PreSim_Structural"),
        ("pred_baseline_linear_micro_kg", "Baseline1_Linear_Micro"),
        ("pred_baseline_ridge_nophysics_kg", "Baseline2_Ridge_NoPhysics"),
    ]:
        py = np.array([r[key] for r in eval_rows], dtype=float)
        err = py - obs_y
        rho_sp = float(spearmanr(py, obs_y).statistic) if len(obs_y) >= 3 else None
        r2_scores[label] = {
            "n": len(obs_y),
            "mae_kg": round(float(np.mean(np.abs(err))), 3),
            "rmse_kg": round(float(np.sqrt(np.mean(err ** 2))), 3),
            "sign_accuracy": round(float(np.mean(np.sign(py) == np.sign(obs_y))), 4),
            "spearman_rho": round(rho_sp, 4) if rho_sp is not None and not math.isnan(rho_sp) else None,
        }
    r2_scores["prereg_90pi_coverage"] = round(float(np.mean([r["in_prereg_90pi"] for r in eval_rows])), 4) if eval_rows else None

    # Independent R3 Contrasts on the 7 Held-Out Corridors (SUMO whole-district & coupled F/R/A if provided)
    ho_cids = sorted({r["corridor_id"] for r in eval_rows})
    I_sumo_list, N_sumo_list, per_ho_r3 = [], [], []
    for cid in ho_cids:
        b0 = sorted(runs_by_cs[(cid, "no_eco")], key=lambda x: x["seed"])
        be = sorted(runs_by_cs[(cid, "eco_ead")], key=lambda x: x["seed"])
        bm = sorted(runs_by_cs[(cid, "eco_3ch_protected")], key=lambda x: x["seed"])
        i_val = float(np.mean([re["partition"]["co2_whole_kg"] - rm["partition"]["co2_whole_kg"] for re, rm in zip(be, bm)]))
        n_val = float(np.mean([r0["partition"]["co2_whole_kg"] - rm["partition"]["co2_whole_kg"] for r0, rm in zip(b0, bm)]))
        I_sumo_list.append(i_val)
        N_sumo_list.append(n_val)
        per_ho_r3.append({
            "corridor_id": cid,
            "I_sumo_whole_kg_Ee_minus_Em": round(i_val, 4),
            "N_sumo_whole_kg_E0_minus_Em": round(n_val, 4),
            "d_wait_e_vs_m_s": round(float(np.mean([re["partition"]["wait_whole_veh_s"] - rm["partition"]["wait_whole_veh_s"] for re, rm in zip(be, bm)])), 1),
        })

    r3_summary = {
        "sumo_whole_district_heldout7": {
            "I_improvement_over_e_kg": paired_bootstrap_ci(np.array(I_sumo_list)),
            "N_net_benefit_over_0_kg": paired_bootstrap_ci(np.array(N_sumo_list)),
            "per_corridor": per_ho_r3,
        }
    }

    # Optional coupled F/R/A held-out R3 scoring
    if args.heldout_coupled_dir:
        cdir = Path(args.heldout_coupled_dir)
        coupled_r3 = {beh: {"I_catch3km": [], "N_catch3km": [], "I_peak": [], "N_peak": [], "I_day": [], "N_day": [], "corridors": []} for beh in ("F", "R", "A")}
        for cid in ho_cids:
            sp = cdir / cid / "seed_1001" / "t115_coupled_summary.json"
            if not sp.exists():
                continue
            cs = json.loads(sp.read_text(encoding="utf-8"))
            for beh in ("F", "R", "A"):
                cb = cs["contrasts"].get(beh, {})
                if "R3_I_day_kg_Ee_minus_Em" in cb:
                    coupled_r3[beh]["I_catch3km"].append(cb["R3_I_catchment_3km_kg"])
                    coupled_r3[beh]["N_catch3km"].append(cb["R3_N_catchment_3km_kg"])
                    coupled_r3[beh]["I_peak"].append(cb["R3_I_peak_kg_Ee_minus_Em"])
                    coupled_r3[beh]["N_peak"].append(cb["R3_N_peak_kg_E0_minus_Em"])
                    coupled_r3[beh]["I_day"].append(cb["R3_I_day_kg_Ee_minus_Em"])
                    coupled_r3[beh]["N_day"].append(cb["R3_N_day_kg_E0_minus_Em"])
                    coupled_r3[beh]["corridors"].append({"corridor_id": cid, **cb})
        r3_summary["coupled_berlin_heldout"] = {
            beh: {
                "I_catch3km_kg": paired_bootstrap_ci(np.array(d["I_catch3km"])),
                "N_catch3km_kg": paired_bootstrap_ci(np.array(d["N_catch3km"])),
                "I_peak_kg": paired_bootstrap_ci(np.array(d["I_peak"])),
                "N_peak_kg": paired_bootstrap_ci(np.array(d["N_peak"])),
                "I_day_kg": paired_bootstrap_ci(np.array(d["I_day"])),
                "N_day_kg": paired_bootstrap_ci(np.array(d["N_day"])),
                "n_corridors": len(d["corridors"]),
            }
            for beh, d in coupled_r3.items()
        }

    # Optional 8-Combo Exact Shapley Attribution
    shapley_out = {}
    label_to_bits = {"F": (0, 0, 0), "R": (1, 0, 0), "D": (0, 1, 0), "M": (0, 0, 1), "RD": (1, 1, 0), "RM": (1, 0, 1), "DM": (0, 1, 1), "A": (1, 1, 1)}
    for sp_str in [x.strip() for x in args.shapley_summaries.split(",") if x.strip()]:
        sp = Path(sp_str)
        if not sp.exists():
            continue
        cs = json.loads(sp.read_text(encoding="utf-8"))
        uname = cs["unit_name"]
        shapley_out[uname] = {}
        for st in ("eco_ead", "eco_3ch_protected"):
            for metric_key, mlabel in [
                ("dE_catchment_3km_peak_kg", "catchment_3km_peak"),
                ("dE_whole_peak_kg", "whole_city_peak"),
                ("dE_whole_day_kg", "whole_city_24h"),
            ]:
                v = {}
                ok = True
                for blab, bits in label_to_bits.items():
                    val = cs["contrasts"].get(blab, {}).get(st, {}).get(metric_key)
                    if val is None:
                        ok = False
                        break
                    v[bits] = float(val)
                if ok:
                    shapley_out[uname].setdefault(st, {})[mlabel] = exact_shapley_3player(v)

    out_doc = {
        "stage": "stage4_2_blind_r2_r3_and_shapley_scoring",
        "freeze_sha256_verified": freeze["predictions_csv_sha256"],
        "r2_blind_prediction_scores": r2_scores,
        "r2_per_corridor_predictions": eval_rows,
        "r3_independent_contrasts": r3_summary,
        "shapley_8combo_attribution": shapley_out,
    }
    Path(args.out_json).write_text(json.dumps(out_doc, indent=2), encoding="utf-8")
    print(f"WROTE {args.out_json}", flush=True)
    print("R2 SCORES:", json.dumps(r2_scores, indent=2), flush=True)


if __name__ == "__main__":
    main()
