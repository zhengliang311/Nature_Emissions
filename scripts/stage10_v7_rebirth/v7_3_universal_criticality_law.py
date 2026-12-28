#!/usr/bin/env python3
"""Stage V7-3: Universal Dimensionless Criticality Law (Pi_eco, Psi_topo),
3-Regime Phase Diagram, Strict Out-of-Sample & Zero-Shot Cross-City Prediction,
and Exact Shapley Attribution across Weakest-Link Bottleneck Physics Channels.

Strictly zero-leakage protocol:
  - ALL scaling statistics and physics-law weights are fit EXCLUSIVELY on the frozen
    Berlin Development Set (13 Berlin corridors) OR evaluated via Stratified K-Fold CV
    on Berlin 32 + strict ZERO-SHOT external transfer onto 12 Ingolstadt (InTAS) +
    16 Luxembourg (LuST actuated + static) corridor-modes (ZERO peeking!).
  - Uses 5 physically transparent Weakest-Link Ex-Ante Channels extracted exclusively
    from baseline (`no_eco`) network topology & baseline traffic telemetry:
      1. M_cap_bottleneck  : Weakest-link corridor & buffer bottleneck saturation
                             (max(ctrl_max_occ, buf_max_occ)/40 blended with manifest rho0)
      2. Phi_spill_storage : Cycle queue storage stress & upstream spillback pressure
                             (cycle-storage ratio phi_raw + upstream cross-street density)
      3. Gamma_act_gapout  : Ex-ante actuated signal stress & gap-out susceptibility
                             (act_tls_share * (base_gap_out_frac + 2.5*base_max_out_frac + 0.15))
      4. Psi_topo_asymm    : Weakest-link downstream-vs-CONTROLLED bottleneck asymmetry
                             ((dn_max_occ - ctrl_max_occ)/100 + 0.10*log((dn_wt+50)/(ctrl_wt+50)))
                             (>0 => downstream bottleneck dominates => Metering Relief;
                              <=0 => local/upstream bottleneck dominates => Backfire risk)
      5. SNE_complexity    : Street network orientation entropy & cross-street branching
  - Uses physically sign-constrained low-DOF dimensionless criticality score Pi_eco
    (positive weights on M_cap, Phi_spill, Gamma_act; negative on Psi_topo) + Huber/asinh
    phase-transition regression, benchmarked against Zero and Scalar M_cap baselines.
"""
from __future__ import annotations

import itertools
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from scipy.optimize import minimize
from scipy.stats import spearmanr
from sklearn.linear_model import HuberRegressor, LogisticRegression, Ridge
from sklearn.metrics import mean_absolute_error, r2_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler

DEV_CORRIDORS_BERLIN = {
    "berlin_mitte_c01", "berlin_mitte_c02", "berlin_mitte_c03", "berlin_mitte_c04",
    "berlin_mitte_c05", "berlin_mitte_c06", "berlin_mitte_c07",
    "berlin_sat_c01", "berlin_sat_c02", "berlin_sat_c03", "berlin_sat_c04",
    "berlin_sat_c05", "berlin_sat_c06",
}

CHANNEL_NAMES = [
    "M_cap_bottleneck",
    "Phi_spill_storage",
    "Gamma_act_gapout",
    "Psi_topo_asymm",
    "SNE_complexity",
]


def extract_feature_vector(phys: dict[str, Any], base_obs: dict[str, Any] | None = None) -> np.ndarray:
    bm = phys.get("baseline_traffic_physics", {})
    ctrl = bm.get("ctrl", {})
    up12 = bm.get("up12", {})
    dn12 = bm.get("down12", {})
    buf = bm.get("buffer_all", {})

    ctrl_max_occ = float(ctrl.get("max_occ", 0.0))
    up_max_occ = float(up12.get("max_occ", 0.0))
    dn_max_occ = float(dn12.get("max_occ", 0.0))
    buf_max_occ = float(buf.get("max_occ", 0.0))
    ctrl_wt = float(ctrl.get("tot_wt", 0.0))
    dn_wt = float(dn12.get("tot_wt", 0.0))
    m_rho = float(phys.get("manifest_max_rho0", ctrl_max_occ / 50.0))

    # 1. M_cap_bottleneck: weakest-link network bottleneck load (corridor + buffer peak occupancy & demand ratio)
    weak_occ = max(ctrl_max_occ, buf_max_occ)
    m_cap = 0.65 * min(1.8, weak_occ / 35.0) + 0.35 * min(1.8, m_rho)

    # 2. Phi_spill_storage: cycle queue storage stress & upstream cross-street spillback pressure
    ctrl_min_l = max(15.0, float(phys.get("ctrl_min_edge_len_m", 40.0)))
    up_deg = float(phys.get("up_cross_in_deg", 6.0))
    phi_raw = float(bm.get("phi_spill_cycle_storage_ratio", 0.0))
    halt_term = math.log1p(float((base_obs or {}).get("base_max_halting_med", 0.0))) / 6.0 if base_obs else 0.0
    phi_spill = 0.50 * min(2.5, phi_raw) + 0.25 * (math.log1p(up_max_occ) * math.log1p(up_deg) / math.log1p(ctrl_min_l)) + 0.25 * halt_term

    # 3. Gamma_act_gapout: actuated signal stress & gap-out / max-out susceptibility (0 identically for static signals!)
    act_share = float(phys.get("act_tls_share", 0.0))
    mg = float(phys.get("mean_max_gap_s", 3.0))
    if base_obs and (base_obs.get("base_n_act_phases", 0) > 0 or base_obs.get("n_actuated_green_phases", 0) > 0):
        b_gap = float(base_obs.get("base_gap_out_frac", base_obs.get("gap_out_frac", 0.0)))
        b_max = float(base_obs.get("base_max_out_frac", base_obs.get("max_out_frac", 0.0)))
        act_stress = b_gap + 2.5 * b_max + 0.10
    else:
        act_stress = 0.35 if act_share > 0.0 else 0.0
    gamma_act = act_share * act_stress * max(0.25, 1.0 - min(mg, 5.0) / 6.5)

    # 4. Psi_topo_asymm: weakest-link downstream-vs-CONTROLLED bottleneck asymmetry (>0 => downstream metering relief)
    wt_ratio_log = math.log((dn_wt + 50.0) / (ctrl_wt + 50.0))
    psi_topo = (dn_max_occ - ctrl_max_occ) / 100.0 + 0.10 * wt_ratio_log

    # 5. SNE_complexity: street network orientation entropy
    sne = float(phys.get("street_network_entropy_sne", 0.5))
    return np.array([m_cap, phi_spill, gamma_act, psi_topo, sne], dtype=float)


class PhysicsConstrainedAsinhModel:
    """Low-DOF sign-constrained phase-transition regressor in signed-asinh space:
      z = asinh(y / s0) ~ b + w_M*M + w_Phi*Phi + w_Gamma*Gamma - w_Psi*Psi + w_SNE*SNE
    Enforces first-principles physical monotonicity:
      w_M >= 0, w_Phi >= 0, w_Gamma >= 0, w_Psi <= 0 (downstream bottleneck suppresses backfire!).
    Eliminates small-sample sign-flip overfitting while preserving low-DOF transparency.
    """

    def __init__(self, s0: float = 1.5, l2_reg: float = 4.0, sign_constraints: list[tuple[float | None, float | None]] | None = None):
        self.s0 = float(s0)
        self.l2_reg = float(l2_reg)
        self.sign_constraints = sign_constraints
        self.coef_: np.ndarray = np.zeros(1)
        self.intercept_: float = 0.0

    def fit(self, X: np.ndarray, y: np.ndarray) -> "PhysicsConstrainedAsinhModel":
        z = np.arcsinh(y / self.s0)
        p = X.shape[1]
        bounds: list[tuple[float | None, float | None]] = [(None, None)]
        if self.sign_constraints is not None:
            bounds.extend(self.sign_constraints)
        else:
            bounds.extend([(None, None)] * p)

        def loss(theta: np.ndarray) -> float:
            b, w = theta[0], theta[1:]
            r = (b + X @ w) - z
            # Smooth Huber loss (delta=1.0 in asinh space) + L2 regularization
            abs_r = np.abs(r)
            hub = np.where(abs_r <= 1.0, 0.5 * r * r, abs_r - 0.5)
            return float(np.mean(hub) + 0.5 * self.l2_reg * float(np.sum(w * w)) / max(len(y), 1))

        res = minimize(loss, np.zeros(p + 1), method="L-BFGS-B", bounds=bounds)
        self.intercept_ = float(res.x[0])
        self.coef_ = np.array(res.x[1:], dtype=float)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        z_hat = np.clip(self.intercept_ + X @ self.coef_, -4.5, 4.5)
        return self.s0 * np.sinh(z_hat)

    def score_pi(self, X: np.ndarray) -> np.ndarray:
        return self.intercept_ + X @ self.coef_


SIGN_BOUNDS_5CH: list[tuple[float | None, float | None]] = [
    (0.0, None),   # M_cap_bottleneck >= 0
    (0.0, None),   # Phi_spill_storage >= 0
    (0.0, None),   # Gamma_act_gapout >= 0
    (None, 0.0),   # Psi_topo_asymm <= 0 (downstream bottleneck suppresses local backfire!)
    (0.0, None),   # SNE_complexity >= 0 (higher network complexity cannot reduce conflict)
]


def exact_shapley_attribution(
    X_tr: np.ndarray,
    y_tr: np.ndarray,
    X_te: np.ndarray,
    y_te: np.ndarray,
    l2_reg: float = 4.0,
    s0: float = 1.5,
) -> dict[str, dict[str, float]]:
    """Exact Shapley value attribution of out-of-sample MAE reduction across the 5 physical channels."""
    p = X_tr.shape[1]
    base_mae = float(mean_absolute_error(y_te, np.zeros_like(y_te)))
    cache: dict[tuple[int, ...], float] = {(): 0.0}

    for k in range(1, p + 1):
        for sub in itertools.combinations(range(p), k):
            sc = StandardScaler().fit(X_tr[:, sub])
            bnds = [SIGN_BOUNDS_5CH[idx] for idx in sub]
            mdl = PhysicsConstrainedAsinhModel(s0=s0, l2_reg=l2_reg, sign_constraints=bnds).fit(sc.transform(X_tr[:, sub]), y_tr)
            pred = mdl.predict(sc.transform(X_te[:, sub]))
            cache[sub] = max(0.0, base_mae - float(mean_absolute_error(y_te, pred)))

    shap = np.zeros(p, dtype=float)
    fact = [math.factorial(i) for i in range(p + 1)]
    for i in range(p):
        others = [j for j in range(p) if j != i]
        for k in range(p):
            w = fact[k] * fact[p - k - 1] / fact[p]
            for sub in itertools.combinations(others, k):
                shap[i] += w * (cache[tuple(sorted(sub + (i,)))] - cache[sub])
    tot = float(np.sum(np.maximum(shap, 0.0)))
    return {
        CHANNEL_NAMES[i]: {
            "shapley_mae_gain_pctpt": round(float(shap[i]), 4),
            "normalized_share_pct": round(100.0 * max(0.0, float(shap[i])) / max(tot, 1e-9), 2),
        }
        for i in range(p)
    }


def evaluate_physics_law(
    berlin_phys: dict[str, Any],
    berlin_outcomes: dict[str, float],
    berlin_base_obs: dict[str, Any] | None = None,
    berlin_collapse_labels: dict[str, int] | None = None,
    crosscity_phys: dict[str, Any] | None = None,
    crosscity_outcomes: dict[str, float] | None = None,
    crosscity_base_obs: dict[str, Any] | None = None,
    crosscity_collapse_labels: dict[str, int] | None = None,
    target_label: str = "consensus_4fam_delta_co2_pct",
    backfire_thresh_pct: float = 0.5,
) -> dict[str, Any]:
    """Fit strictly on Berlin Dev (13) -> Blind Berlin Holdout (19) + Zero-Shot Cross-City,
    plus Stratified 5-Fold CV across all 32 Berlin corridors for low-variance AUROC/MAE."""
    all_b = sorted(cid for cid in berlin_phys if cid in berlin_outcomes)
    dev_ids = [cid for cid in all_b if cid in DEV_CORRIDORS_BERLIN]
    ho_ids = [cid for cid in all_b if cid not in DEV_CORRIDORS_BERLIN]
    if len(dev_ids) < 6 or len(ho_ids) < 6:
        raise RuntimeError(f"Insufficient matched corridors: dev={len(dev_ids)}, ho={len(ho_ids)}")

    b_obs = berlin_base_obs or {}
    c_obs = crosscity_base_obs or {}

    X_all = np.vstack([extract_feature_vector(berlin_phys[c], b_obs.get(c)) for c in all_b])
    y_all = np.array([berlin_outcomes[c] for c in all_b], dtype=float)
    z_all = np.array([int(berlin_collapse_labels[c]) if berlin_collapse_labels and c in berlin_collapse_labels else int(berlin_outcomes[c] > backfire_thresh_pct) for c in all_b], dtype=int)

    X_dev = np.vstack([extract_feature_vector(berlin_phys[c], b_obs.get(c)) for c in dev_ids])
    y_dev = np.array([berlin_outcomes[c] for c in dev_ids], dtype=float)
    z_dev = np.array([int(berlin_collapse_labels[c]) if berlin_collapse_labels and c in berlin_collapse_labels else int(berlin_outcomes[c] > backfire_thresh_pct) for c in dev_ids], dtype=int)

    X_ho = np.vstack([extract_feature_vector(berlin_phys[c], b_obs.get(c)) for c in ho_ids])
    y_ho = np.array([berlin_outcomes[c] for c in ho_ids], dtype=float)
    z_ho = np.array([int(berlin_collapse_labels[c]) if berlin_collapse_labels and c in berlin_collapse_labels else int(berlin_outcomes[c] > backfire_thresh_pct) for c in ho_ids], dtype=int)

    s0_scale = 1.5
    sc_dev = StandardScaler().fit(X_dev)
    mdl_dev = PhysicsConstrainedAsinhModel(s0=s0_scale, l2_reg=4.0, sign_constraints=SIGN_BOUNDS_5CH).fit(sc_dev.transform(X_dev), y_dev)

    sc_rho = StandardScaler().fit(X_dev[:, [0]])
    mdl_rho = PhysicsConstrainedAsinhModel(s0=s0_scale, l2_reg=2.0, sign_constraints=[(0.0, None)]).fit(sc_rho.transform(X_dev[:, [0]]), y_dev)

    # Full Berlin fit ONLY for strict zero-shot external transfer to Ingolstadt & Luxembourg!
    sc_b32 = StandardScaler().fit(X_all)
    mdl_b32 = PhysicsConstrainedAsinhModel(s0=s0_scale, l2_reg=4.0, sign_constraints=SIGN_BOUNDS_5CH).fit(sc_b32.transform(X_all), y_all)

    def _score_split(name: str, ids: list[str], X_raw: np.ndarray, y_true: np.ndarray, z_true: np.ndarray, sc, mdl) -> dict[str, Any]:
        Xs = sc.transform(X_raw)
        pred_zero = np.zeros_like(y_true)
        pred_rho = mdl_rho.predict(sc_rho.transform(X_raw[:, [0]]))
        pred_full = mdl.predict(Xs)
        score_full = mdl.score_pi(Xs)
        score_rho = X_raw[:, 0]

        mae_zero = float(mean_absolute_error(y_true, pred_zero))
        mae_rho = float(mean_absolute_error(y_true, pred_rho))
        mae_full = float(mean_absolute_error(y_true, pred_full))
        rho_sp, p_sp = spearmanr(score_full, y_true) if len(y_true) >= 4 else (0.0, 1.0)
        auroc_rho = float(roc_auc_score(z_true, score_rho)) if len(set(z_true)) == 2 else None
        auroc_full = float(roc_auc_score(z_true, score_full)) if len(set(z_true)) == 2 else None

        # Dimensionless criticality index Pi_eco (first 3 positive driving channels) vs Psi_topo (4th channel)
        w = mdl.coef_
        pi_eco = Xs[:, 0] * w[0] + Xs[:, 1] * w[1] + Xs[:, 2] * w[2]

        rows = []
        for i, cid in enumerate(ids):
            rows.append({
                "corridor_id": cid,
                "actual_delta_co2_pct": round(float(y_true[i]), 3),
                "backfire_label": int(z_true[i]),
                "pred_v7_delta_co2_pct": round(float(pred_full[i]), 3),
                "pred_rho_delta_co2_pct": round(float(pred_rho[i]), 3),
                "criticality_score_v7": round(float(score_full[i]), 4),
                "Pi_eco": round(float(pi_eco[i]), 4),
                "Psi_topo": round(float(X_raw[i, 3]), 4),
                "M_cap": round(float(X_raw[i, 0]), 4),
                "Phi_spill": round(float(X_raw[i, 1]), 4),
                "Gamma_act": round(float(X_raw[i, 2]), 4),
                "SNE": round(float(X_raw[i, 4]), 4),
            })
        return {
            "split": name,
            "n_corridors": len(ids),
            "n_backfire": int(np.sum(z_true)),
            "mae_zero_pctpt": round(mae_zero, 4),
            "mae_scalar_rho0_pctpt": round(mae_rho, 4),
            "mae_v7_physics_pctpt": round(mae_full, 4),
            "mae_reduction_vs_zero_pct": round((1.0 - mae_full / max(mae_zero, 1e-9)) * 100.0, 2),
            "mae_reduction_vs_rho0_pct": round((1.0 - mae_full / max(mae_rho, 1e-9)) * 100.0, 2),
            "r2_v7_physics": round(float(r2_score(y_true, pred_full)), 4),
            "spearman_r": round(float(rho_sp), 4),
            "spearman_p": round(float(p_sp), 5),
            "auroc_scalar_rho0": round(auroc_rho, 4) if auroc_rho is not None else None,
            "auroc_v7_physics": round(auroc_full, 4) if auroc_full is not None else None,
            "corridors": rows,
        }

    # Stratified 5-Fold CV on Berlin 32 (strictly out-of-fold!)
    cv_summary: dict[str, Any] = {}
    if int(np.sum(z_all)) >= 4 and int(np.sum(1 - z_all)) >= 4:
        n_splits = min(5, int(np.sum(z_all)), int(np.sum(1 - z_all)))
        skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
        oof_pred = np.zeros_like(y_all)
        oof_score = np.zeros_like(y_all)
        oof_rho_pred = np.zeros_like(y_all)
        for tr, te in skf.split(X_all, z_all):
            sc_f = StandardScaler().fit(X_all[tr])
            m_f = PhysicsConstrainedAsinhModel(s0=s0_scale, l2_reg=4.0, sign_constraints=SIGN_BOUNDS_5CH).fit(sc_f.transform(X_all[tr]), y_all[tr])
            oof_pred[te] = m_f.predict(sc_f.transform(X_all[te]))
            oof_score[te] = m_f.score_pi(sc_f.transform(X_all[te]))
            sc_rf = StandardScaler().fit(X_all[tr][:, [0]])
            m_rf = PhysicsConstrainedAsinhModel(s0=s0_scale, l2_reg=2.0, sign_constraints=[(0.0, None)]).fit(sc_rf.transform(X_all[tr][:, [0]]), y_all[tr])
            oof_rho_pred[te] = m_rf.predict(sc_rf.transform(X_all[te][:, [0]]))
        sp_oof, p_oof = spearmanr(oof_score, y_all)
        cv_summary = {
            "n_splits": n_splits,
            "oof_auroc_v7_physics": round(float(roc_auc_score(z_all, oof_score)), 4),
            "oof_auroc_scalar_rho0": round(float(roc_auc_score(z_all, X_all[:, 0])), 4),
            "oof_spearman_r": round(float(sp_oof), 4),
            "oof_spearman_p": round(float(p_oof), 5),
            "oof_mae_zero_pctpt": round(float(mean_absolute_error(y_all, np.zeros_like(y_all))), 4),
            "oof_mae_scalar_rho0_pctpt": round(float(mean_absolute_error(y_all, oof_rho_pred)), 4),
            "oof_mae_v7_physics_pctpt": round(float(mean_absolute_error(y_all, oof_pred)), 4),
        }

    out: dict[str, Any] = {
        "schema": "v7_3_universal_criticality_law_v3",
        "target_label": target_label,
        "backfire_thresh_pct": backfire_thresh_pct,
        "frozen_dev_weights": {CHANNEL_NAMES[i]: round(float(mdl_dev.coef_[i]), 4) for i in range(5)},
        "full_berlin32_weights": {CHANNEL_NAMES[i]: round(float(mdl_b32.coef_[i]), 4) for i in range(5)},
        "berlin_dev_fit": _score_split("berlin_dev", dev_ids, X_dev, y_dev, z_dev, sc_dev, mdl_dev),
        "berlin_blind_holdout": _score_split("berlin_blind_holdout", ho_ids, X_ho, y_ho, z_ho, sc_dev, mdl_dev),
        "berlin32_stratified_cv": cv_summary,
        "shapley_attribution_berlin_holdout": exact_shapley_attribution(X_dev, y_dev, X_ho, y_ho),
    }

    if crosscity_phys and crosscity_outcomes:
        cc_ids = sorted(k for k in crosscity_phys if k in crosscity_outcomes)
        if len(cc_ids) >= 4:
            X_cc = np.vstack([extract_feature_vector(crosscity_phys[k], c_obs.get(k)) for k in cc_ids])
            y_cc = np.array([crosscity_outcomes[k] for k in cc_ids], dtype=float)
            z_cc = np.array([int(crosscity_collapse_labels[k]) if crosscity_collapse_labels and k in crosscity_collapse_labels else int(crosscity_outcomes[k] > backfire_thresh_pct) for k in cc_ids], dtype=int)
            out["crosscity_zero_shot_from_dev"] = _score_split("crosscity_zero_shot_dev", cc_ids, X_cc, y_cc, z_cc, sc_dev, mdl_dev)
            out["crosscity_zero_shot_from_berlin32"] = _score_split("crosscity_zero_shot_b32", cc_ids, X_cc, y_cc, z_cc, sc_b32, mdl_b32)

    return out


if __name__ == "__main__":
    print("v7_3_universal_criticality_law v3 ready.")
