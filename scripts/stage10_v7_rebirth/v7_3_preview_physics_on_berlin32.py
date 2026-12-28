#!/usr/bin/env python3
"""Immediate Zero-Leakage R2 Physics Discovery Test on ALL 32 Berlin Corridors!"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v7_3_universal_criticality_law as v7law

ROOT = Path(r"E:\papers\Nature_Emissions")
phys = json.loads((ROOT / "05_experiment_runs/stage10_v7_rebirth/V7_3_BERLIN32_EXANTE_PHYSICS.json").read_text(encoding="utf-8"))
m8 = json.loads((ROOT / "05_experiment_runs/stage8_v5_remediation_20261220/STAGE8_V5_MASTER_MANIFEST.json").read_text(encoding="utf-8"))

outcomes_pct: dict[str, float] = {}
outcomes_kg: dict[str, float] = {}
all_recs = {**m8["r2_1_berlin26_by_corridor"], **m8["r2_5_midband_lock3"]}
for cid, rec in all_recs.items():
    if cid not in phys or "eco_ead" not in rec:
        continue
    e = rec["eco_ead"]
    dkg = float(e["d_whole_with_internal_kg"]["mean"])
    base = float(e["levels"]["base_co2_int_mean"])
    outcomes_kg[cid] = dkg
    outcomes_pct[cid] = (dkg / max(base, 1.0)) * 100.0

print(f"Matched {len(outcomes_pct)} / 32 Berlin corridors!")
res = v7law.evaluate_physics_law(phys, outcomes_pct, target_label="stage8_eco_ead_delta_co2_pct")
print("Frozen Dev logistic weights:", res["frozen_dev_weights_logistic"])
for sp in ("berlin_dev_fit", "berlin_blind_holdout"):
    d = res[sp]
    print(f"\n=== {sp.upper()} (n={d['n_corridors']}, backfire={d['n_backfire_gt_0p5pct']}) ===")
    print(f"  MAE Zero       : {d['mae_zero_pctpt']:.3f} pct-pt")
    print(f"  MAE Scalar rho0: {d['mae_scalar_rho0_pctpt']:.3f} pct-pt (AUROC={d['auroc_scalar_rho0']})")
    print(f"  MAE V7 Physics : {d['mae_v7_physics_pctpt']:.3f} pct-pt (AUROC={d['auroc_v7_physics']}, vsZero={d['mae_reduction_vs_zero_pct']:+.1f}%, vsRho0={d['mae_reduction_vs_rho0_pct']:+.1f}%, R2={d['r2_v7_physics']})")

print("\n=== EXACT SHAPLEY ATTRIBUTION (BLIND HOLDOUT) ===")
for k, v in res["shapley_attribution_berlin_holdout"].items():
    print(f"  {k:24s}: gain={v['shapley_mae_gain_pctpt']:+.4f} pct-pt ({v['normalized_share_pct']:5.1f}%)")

print("\n=== PER-CORRIDOR DIAGNOSTIC TABLE (SORTED BY ACTUAL DELTA_CO2_PCT) ===")
all_c = res["berlin_dev_fit"]["corridors"] + res["berlin_blind_holdout"]["corridors"]
all_c.sort(key=lambda r: r["actual_delta_co2_pct"])
print(f"{'CID':17s} {'SPL':3s} {'ACT%':>7s} {'V7%':>7s} {'P_BF':>5s} {'Pi':>6s} {'Psi':>7s} {'M_cap':>6s} {'Phi':>6s} {'Gam':>6s} {'SNE':>6s}")
for r in all_c:
    sp = "DEV" if r["corridor_id"] in v7law.DEV_CORRIDORS_BERLIN else "HO "
    print(f"{r['corridor_id']:17s} {sp} {r['actual_delta_co2_pct']:+7.2f} {r['pred_v7_delta_co2_pct']:+7.2f} {r['prob_backfire_v7']:5.2f} {r['Pi_eco']:+6.2f} {r['Psi_topo']:+7.3f} {r['M_cap']:6.3f} {r['Phi_spill']:6.3f} {r['Gamma_act']:6.3f} {r['SNE']:6.3f}")
