#!/usr/bin/env python3
"""Stage V7-3 Frozen Single-Shot Blind Holdout & External Cross-City Zero-Shot Evaluation.

Strictly zero-leakage protocol:
  - Uses the frozen `v7_3_universal_criticality_law.py` (v3) weights fit EXCLUSIVELY on
    Berlin Dev (13 corridors) for Berlin Blind Holdout (19 corridors) AND fit on Berlin 32
    exclusively for strictly ZERO-SHOT external transfer onto 28 external cross-city
    corridor-modes (12 Ingolstadt InTAS + 16 Luxembourg LuST actuated & static).
  - Never tunes hyperparameters, thresholds, or channel weights on Holdout or external cities!
  - Evaluates BOTH the primary 4-family (3-fast + MPC on Berlin; 3-fast on InTAS/LuST)
    consensus target AND per-strategy robustness (GLOSA, GlidePath EAD, Queue-EAD, Eco-MPC).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np

from v7_3_universal_criticality_law import evaluate_physics_law


def _map_crosscity_key(panel_name: str, cid: str) -> str:
    if panel_name == "panelC2_intas12_corridors":
        return f"intas::{cid}"
    if cid.endswith("_actuated"):
        return f"lust_actuated::{cid[:-9]}"
    if cid.endswith("_static"):
        return f"lust_static::{cid[:-7]}"
    return cid


def _extract_berlin_targets(v72: dict[str, Any], strategies: list[str], use_collapse_150: bool = True) -> tuple[dict[str, float], dict[str, int]]:
    pa_fast = (v72.get("panels") or {}).get("panelA_berlin32_fast", {})
    pa_mpc = (v72.get("panels") or {}).get("panelA_berlin32_mpc", {})
    pa = {**pa_fast, **pa_mpc}
    by_cid_pct: dict[str, list[float]] = {}
    by_cid_bf150: dict[str, int] = {}
    for st in strategies:
        for cr in (pa.get(st) or {}).get("corridors", []):
            cid = cr["corridor_id"]
            by_cid_pct.setdefault(cid, []).append(float(cr["mean_d_whole_co2_pct"]))
            by_cid_bf150[cid] = max(by_cid_bf150.get(cid, 0), int(cr.get("n_backfire_gt150kg", 0) > 0))
    outcomes = {cid: float(np.mean(vals)) for cid, vals in by_cid_pct.items()}
    if use_collapse_150:
        labels = {cid: by_cid_bf150[cid] for cid in outcomes}
    else:
        labels = {cid: int(outcomes[cid] > 0.5) for cid in outcomes}
    return outcomes, labels


def _extract_crosscity_targets(v72: dict[str, Any], strategies: list[str], use_collapse_150: bool = True) -> tuple[dict[str, float], dict[str, int], dict[str, float]]:
    panels = v72.get("panels") or {}
    by_key_pct: dict[str, list[float]] = {}
    by_key_kg: dict[str, list[float]] = {}
    by_key_bf150: dict[str, int] = {}
    for pname in ("panelC2_intas12_corridors", "panelD2_lust8_corridors"):
        pdat = panels.get(pname, {})
        for st in strategies:
            for cr in (pdat.get(st) or {}).get("corridors", []):
                key = _map_crosscity_key(pname, cr["corridor_id"])
                by_key_pct.setdefault(key, []).append(float(cr["mean_d_whole_co2_pct"]))
                by_key_kg.setdefault(key, []).append(float(cr["mean_d_whole_co2_kg"]))
                by_key_bf150[key] = max(by_key_bf150.get(key, 0), int(cr.get("n_backfire_gt150kg", 0) > 0))
    outcomes_pct = {k: float(np.mean(v)) for k, v in by_key_pct.items()}
    outcomes_kg = {k: float(np.mean(v)) for k, v in by_key_kg.items()}
    if use_collapse_150:
        labels = {k: by_key_bf150[k] for k in outcomes_kg}
    else:
        labels = {k: int(outcomes_kg[k] > 0.0) for k in outcomes_kg}
    return outcomes_pct, labels, outcomes_kg


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--v72-json", required=True)
    ap.add_argument("--berlin-phys-json", required=True)
    ap.add_argument("--berlin-base-json", required=True)
    ap.add_argument("--crosscity-phys-json", required=True)
    ap.add_argument("--crosscity-base-json", required=True)
    ap.add_argument("--out-json", required=True)
    args = ap.parse_args()

    v72 = json.loads(Path(args.v72_json).read_text(encoding="utf-8"))
    b_phys = json.loads(Path(args.berlin_phys_json).read_text(encoding="utf-8"))
    b_base = json.loads(Path(args.berlin_base_json).read_text(encoding="utf-8"))
    c_phys = json.loads(Path(args.crosscity_phys_json).read_text(encoding="utf-8"))
    c_base = json.loads(Path(args.crosscity_base_json).read_text(encoding="utf-8"))

    # Primary consensus (4 literature families on Berlin; 3 fast families on InTAS & LuST — exact frozen >150kg event!)
    b_y, b_z = _extract_berlin_targets(v72, ["glosa_std", "glidepath_ead", "queue_ead", "eco_mpc_opt"], use_collapse_150=True)
    c_y, c_z, c_kg = _extract_crosscity_targets(v72, ["glosa_std", "glidepath_ead", "queue_ead"], use_collapse_150=True)

    primary = evaluate_physics_law(
        berlin_phys=b_phys,
        berlin_outcomes=b_y,
        berlin_base_obs=b_base,
        berlin_collapse_labels=b_z,
        crosscity_phys=c_phys,
        crosscity_outcomes=c_y,
        crosscity_base_obs=c_base,
        crosscity_collapse_labels=c_z,
        target_label="consensus_literature_families_delta_co2_pct",
        backfire_thresh_pct=0.5,
    )

    # Also compute exact per-strategy evaluations (strictly same frozen pipeline!)
    per_strategy: dict[str, Any] = {}
    for st in ("glosa_std", "glidepath_ead", "queue_ead", "eco_mpc_opt"):
        by_s, bz_s = _extract_berlin_targets(v72, [st], use_collapse_150=False)
        cy_s, cz_s, _ = _extract_crosscity_targets(v72, [st], use_collapse_150=True) if st != "eco_mpc_opt" else ({}, {}, {})
        per_strategy[st] = evaluate_physics_law(
            berlin_phys=b_phys,
            berlin_outcomes=by_s,
            berlin_base_obs=b_base,
            berlin_collapse_labels=bz_s,
            crosscity_phys=c_phys if cy_s else None,
            crosscity_outcomes=cy_s if cy_s else None,
            crosscity_base_obs=c_base if cy_s else None,
            crosscity_collapse_labels=cz_s if cy_s else None,
            target_label=f"{st}_delta_co2_pct",
            backfire_thresh_pct=0.5,
        )

    primary["per_strategy"] = per_strategy
    primary["crosscity_actual_delta_co2_kg"] = {k: round(v, 3) for k, v in sorted(c_kg.items())}

    out_p = Path(args.out_json)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(primary, indent=2), encoding="utf-8")
    print(f"WROTE {out_p}")
    for split_k in ("berlin_blind_holdout", "crosscity_zero_shot_from_dev", "crosscity_zero_shot_from_berlin32"):
        sp = primary.get(split_k)
        if sp:
            print(
                f"  PRIMARY {split_k:34s}: n={sp['n_corridors']} (bf={sp['n_backfire']}) "
                f"MAE={sp['mae_v7_physics_pctpt']:.4f} vs Zero={sp['mae_zero_pctpt']:.4f} vs M_cap={sp['mae_scalar_rho0_pctpt']:.4f} | "
                f"AUROC={sp['auroc_v7_physics']} (M_cap={sp['auroc_scalar_rho0']}) | Spearman r={sp['spearman_r']} (p={sp['spearman_p']})"
            )


if __name__ == "__main__":
    main()
