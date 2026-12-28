#!/usr/bin/env python3
"""Deep Physics Discovery Diagnostic on Berlin 32 Corridors:
Inspect weakest-link bottleneck metrics (ctrl max_occ, down12 max_occ, up12 max_occ,
buffer max_occ, base_halt_max, base_wait_ins, ctrl min_sr, down12 min_sr) strictly EX-ANTE!
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

ROOT = Path(r"E:\papers\Nature_Emissions")
phys = json.loads((ROOT / "05_experiment_runs/stage10_v7_rebirth/V7_3_BERLIN32_EXANTE_PHYSICS.json").read_text(encoding="utf-8"))
m8 = json.loads((ROOT / "05_experiment_runs/stage8_v5_remediation_20261220/STAGE8_V5_MASTER_MANIFEST.json").read_text(encoding="utf-8"))
all_recs = {**m8["r2_1_berlin26_by_corridor"], **m8["r2_5_midband_lock3"]}

rows = []
for cid in sorted(phys):
    if cid not in all_recs or "eco_ead" not in all_recs[cid]:
        continue
    p = phys[cid]
    bm = p["baseline_traffic_physics"]
    e = all_recs[cid]["eco_ead"]
    dkg = float(e["d_whole_with_internal_kg"]["mean"])
    base_co2 = float(e["levels"]["base_co2_int_mean"])
    dpct = 100.0 * dkg / max(base_co2, 1.0)
    b_halt = float(e["levels"].get("base_halt_max_mean", 0.0))
    b_wins = float(e["levels"].get("base_wait_ins_mean", 0.0))
    rows.append({
        "cid": cid,
        "dpct": dpct,
        "dkg": dkg,
        "base_co2": base_co2,
        "base_halt": b_halt,
        "base_wins": b_wins,
        "m_rho": float(p.get("manifest_max_rho0", 0.0)),
        "ctrl_max_occ": float(bm["ctrl"]["max_occ"]),
        "ctrl_min_sr": float(bm["ctrl"]["min_sr"]),
        "ctrl_tot_wt": float(bm["ctrl"]["tot_wt"]),
        "up_max_occ": float(bm["up12"]["max_occ"]),
        "up_tot_wt": float(bm["up12"]["tot_wt"]),
        "dn_max_occ": float(bm["down12"]["max_occ"]),
        "dn_min_sr": float(bm["down12"]["min_sr"]),
        "dn_tot_wt": float(bm["down12"]["tot_wt"]),
        "buf_max_occ": float(bm["buffer_all"]["max_occ"]),
        "buf_tot_wt": float(bm["buffer_all"]["tot_wt"]),
        "ctrl_min_len": float(p["ctrl_min_edge_len_m"]),
        "up1_min_len": float(p["up1_min_len_m"]),
        "up_cross_deg": float(p["up_cross_in_deg"]),
        "act_share": float(p["act_tls_share"]),
        "g_slack": float(p["mean_green_slack"]),
        "sne": float(p["street_network_entropy_sne"]),
    })

rows.sort(key=lambda r: r["dpct"])
print(f"{'CID':16s} {'dCO2%':>7s} {'dCO2kg':>7s} {'bHalt':>6s} {'cMaxO':>6s} {'uMaxO':>6s} {'dMaxO':>6s} {'bMaxO':>6s} {'cWT':>7s} {'dWT':>7s} {'cMinL':>6s} {'uMinL':>6s} {'mRho':>5s}")
for r in rows:
    print(f"{r['cid']:16s} {r['dpct']:+7.2f} {r['dkg']:+7.1f} {r['base_halt']:6.1f} {r['ctrl_max_occ']:6.1f} {r['up_max_occ']:6.1f} {r['dn_max_occ']:6.1f} {r['buf_max_occ']:6.1f} {r['ctrl_tot_wt']:7.0f} {r['dn_tot_wt']:7.0f} {r['ctrl_min_len']:6.1f} {r['up1_min_len']:6.1f} {r['m_rho']:5.2f}")

ys = np.array([r["dpct"] for r in rows])
print("\n=== SPEARMAN CORRELATIONS WITH dCO2% (ALL 32) AND WITH |BACKFIRE| (dCO2% > 1.5%) ===")
for k in ("base_halt", "base_wins", "m_rho", "ctrl_max_occ", "ctrl_min_sr", "ctrl_tot_wt", "up_max_occ", "dn_max_occ", "dn_tot_wt", "buf_max_occ", "buf_tot_wt", "ctrl_min_len", "up1_min_len", "up_cross_deg", "act_share", "g_slack", "sne"):
    xs = np.array([r[k] for r in rows])
    rc, pc = spearmanr(xs, ys)
    print(f"  {k:16s}: rho_s={rc:+.4f} (p={pc:.4f})")
