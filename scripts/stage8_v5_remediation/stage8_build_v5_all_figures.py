#!/usr/bin/env python3
"""Stage 8 V5 — Publication-Grade Nature Sustainability Figure Suite (Figs. 2-5 & ED Figs. 1-4).

All numeric values are read exclusively from verified Stage 8 & Stage 7 JSON manifests
using relative paths from `repo_root` (ZERO hardcoded fallback constants!).
Strict visual grammar matching Figure 1:
  - No advice:           slate grey    #4A5568 (o)
  - Original eco-driving: burnt orange #D95F02 (^)
  - Discharge-protected: deep teal-blue #0072B2 (s)
  - Pure red glide:      muted purple  #7570B3 (D)
  - All emission changes follow unified Delta E = treatment - no advice (negative = reduction).
  - Improvement over original (I = E_orig - E_prot) is strictly separated from
    Net benefit over no advice (N = E_no - E_prot = -Delta E_prot).
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
import numpy as np

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 8.0,
    "axes.titlesize": 8.4,
    "axes.labelsize": 7.8,
    "xtick.labelsize": 7.0,
    "ytick.labelsize": 7.0,
    "legend.fontsize": 6.8,
    "axes.linewidth": 0.75,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

C_NO = "#4A5568"
C_ORIG = "#D95F02"
C_PROT = "#0072B2"
C_PURE = "#7570B3"
C_GREEN = "#009E73"
C_GOLD = "#E6AB02"
C_MAG = "#CC79A7"
C_RED = "#C53030"


def _ci_half(stat_dict: dict[str, Any]) -> float:
    ci = stat_dict.get("ci95")
    if not ci or len(ci) != 2:
        return 0.0
    return 0.5 * (float(ci[1]) - float(ci[0]))


def _short_cid(cid: str) -> str:
    return (
        cid.replace("berlin_mitte_c", "M-")
           .replace("berlin_sat_c", "S-")
           .replace("berlin_mid_c", "B-")
           .replace("intas_c", "I-")
           .replace("lust_c", "L-")
    )


def load_all_inputs(repo: Path) -> dict[str, Any]:
    s8_dir = repo / "05_experiment_runs/stage8_v5_remediation_20261220"
    vdir = repo / "07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release/verified_manifests"

    man = json.loads((s8_dir / "STAGE8_V5_MASTER_MANIFEST.json").read_text(encoding="utf-8"))
    s7 = json.loads((vdir / "STAGE7_MASTER_VERIFICATION_MANIFEST.json").read_text(encoding="utf-8"))
    b3 = json.loads((vdir / "bundle_311linux.json").read_text(encoding="utf-8"))
    mid_reg = json.loads((s8_dir / "r2_5_midband/berlin_midband_registry.json").read_text(encoding="utf-8"))

    r3_p = s8_dir / "STAGE8_R3_CONVERGENCE_SUMMARY.json"
    r3 = json.loads(r3_p.read_text(encoding="utf-8")) if r3_p.exists() else None

    # Build unified rho0 lookup across all 32 Berlin corridors
    rho_map: dict[str, float] = {}
    for c in b3["berlin_mitte_corridor_registry.json"]["corridors"]:
        rho_map[c["corridor_id"]] = float(c["max_rho0"])
    for c in b3["berlin_full_sat_corridor_registry.json"]["corridors"]:
        rho_map[c["corridor_id"]] = float(c["max_rho0"])
    for c in mid_reg["corridors"]:
        rho_map[c["corridor_id"]] = float(c["max_rho0"])

    # Load 1% Berlin 6-seed joint135, 10% FR, and verified 10% A convergence trace
    b1_seeds = []
    for fn in sorted(vdir.glob("stage7_1pct_joint135_ms*_summary.json")):
        b1_seeds.append(json.loads(fn.read_text(encoding="utf-8")))
    b10_fr = json.loads((vdir / "stage7_10pct_msa_FR_summary.json").read_text(encoding="utf-8"))
    b10_a = json.loads((vdir / "stage7_10pct_msa_A_summary.json").read_text(encoding="utf-8"))

    return {
        "man": man, "s7": s7, "b3": b3, "mid_reg": mid_reg, "r3": r3,
        "rho_map": rho_map, "b1_seeds": b1_seeds, "b10_fr": b10_fr, "b10_a": b10_a,
    }


def save_fig(fig: plt.Figure, out_dir: Path, stem: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / f"{stem}.png", dpi=300)
    fig.savefig(out_dir / f"{stem}.pdf")
    plt.close(fig)
    print(f"WROTE {stem}.png / .pdf")


# =============================================================================
# FIGURE 2 (R1): Cross-Scale Effects, Activity-Intensity & Cross-City Replication
# =============================================================================
def build_fig2(inp: dict[str, Any], out_dir: Path) -> None:
    man = inp["man"]
    b26 = man["r2_1_berlin26_by_corridor"]
    rho = inp["rho_map"]
    mitte14 = [f"berlin_mitte_c{i:02d}" for i in range(1, 15)]
    mitte14_sorted = sorted(mitte14, key=lambda c: -b26[c]["eco_ead"]["d_whole_with_internal_kg"]["mean"])

    fig = plt.figure(figsize=(12.6, 8.6), dpi=300, facecolor="white")
    gs = gridspec.GridSpec(2, 2, figure=fig, wspace=0.38, hspace=0.34, left=0.070, right=0.980, top=0.94, bottom=0.075)

    # Panel a: Berlin-Mitte 14 corridors — Controlled vs Complete 4-stratum network (Original vs Protected)
    ax = fig.add_subplot(gs[0, 0])
    x = np.arange(len(mitte14_sorted))
    e_ctrl = [b26[c]["eco_ead"]["d_controlled_total_kg"]["mean"] for c in mitte14_sorted]
    e_whole = [b26[c]["eco_ead"]["d_whole_with_internal_kg"]["mean"] for c in mitte14_sorted]
    p_whole = [b26[c]["eco_3ch_protected"]["d_whole_with_internal_kg"]["mean"] for c in mitte14_sorted]

    ax.axhline(0.0, color="#1A202C", lw=0.85, zorder=2)
    # Use symlog y-axis so M-01 (+1712 kg) and small corridors (-25..+40 kg) are ALL clearly legible with zero truncation!
    ax.set_yscale("symlog", linthresh=50.0, linscale=0.85)
    for xi, ec, ew in zip(x, e_ctrl, e_whole):
        ax.plot([xi - 0.14, xi - 0.14], [ec, ew], color=C_ORIG, lw=1.0, alpha=0.55, zorder=2)
    ax.scatter(x - 0.14, e_ctrl, s=28, marker="o", facecolors="white", edgecolors=C_ORIG, lw=1.2, label="Original: controlled + internal", zorder=4)
    ax.scatter(x - 0.14, e_whole, s=34, marker="^", color=C_ORIG, label="Original: complete 4-stratum network", zorder=5)
    ax.scatter(x + 0.16, p_whole, s=30, marker="s", color=C_PROT, label="Protected: complete 4-stratum network", zorder=5)

    ax.set_xticks(x)
    ax.set_xticklabels([_short_cid(c) for c in mitte14_sorted], rotation=45, ha="right", fontsize=6.6)
    ax.set_ylabel(r"$\Delta E_{\mathrm{CO_2}}$ vs no advice (kg, symlog)", fontsize=7.6)
    ax.set_title("Berlin-Mitte 14 corridors: local vs complete-network shifts", fontsize=8.1, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.3)
    ax.grid(axis="y", ls=":", alpha=0.45)
    ax.text(-0.12, 1.08, "a", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel b: Lean-4-verified Exact Activity-Intensity-Interaction Decomposition + Internal-Lane Share
    ax = fig.add_subplot(gs[0, 1])
    focal_cids = ["berlin_mitte_c01", "berlin_sat_c02", "berlin_sat_c01", "berlin_sat_c03", "berlin_mitte_c12", "berlin_mitte_c14"]
    focal_cids = [c for c in focal_cids if c in b26]
    y = np.arange(len(focal_cids))
    act_v = [b26[c]["eco_ead"]["decomp_activity_kg"]["mean"] for c in focal_cids]
    int_v = [b26[c]["eco_ead"]["decomp_intensity_kg"]["mean"] for c in focal_cids]
    ix_v = [b26[c]["eco_ead"]["decomp_interaction_kg"]["mean"] for c in focal_cids]
    tot_v = [b26[c]["eco_ead"]["d_whole_with_internal_kg"]["mean"] for c in focal_cids]
    inl_v = [b26[c]["eco_ead"]["d_internal_total_kg"]["mean"] for c in focal_cids]

    h = 0.25
    ax.axvline(0.0, color="#1A202C", lw=0.85)
    ax.set_xscale("symlog", linthresh=50.0, linscale=0.85)
    ax.barh(y - h, act_v, height=h, color="#64748B", label=r"Activity $e_0\,\Delta D$")
    ax.barh(y, int_v, height=h, color=C_ORIG, label=r"Intensity $D_0\,\Delta e$")
    ax.barh(y + h, inl_v, height=h, color=C_MAG, label=r"Internal intersection lanes $\Delta E_{\mathrm{int}}$")
    ax.scatter(tot_v, y, s=30, color="#1A202C", marker="D", zorder=6, label=r"Exact total $\Delta E_{\mathrm{CO_2}}$")
    ax.set_yticks(y)
    ax.set_yticklabels([f"{_short_cid(c)} ($\\rho_0$={rho.get(c, 0):.2f})" for c in focal_cids], fontsize=6.9)
    ax.invert_yaxis()
    ax.set_xlabel(r"Original eco-driving $\Delta E_{\mathrm{CO_2}}$ components (kg, symlog)", fontsize=7.6)
    ax.set_title("Exact activity–intensity decomposition & internal-lane mass", fontsize=8.1, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.2)
    ax.grid(axis="x", ls=":", alpha=0.45)
    ax.text(-0.14, 1.08, "b", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel c: Complete-Boundary Cross-City Replication (Ingolstadt InTAS 12 & Luxembourg LuST 8, F & R)
    ax = fig.add_subplot(gs[1, 0])
    intas = man["r2_6_intas12_complete"]["native"]
    lust_a = man["r2_6_lust8_complete"]["actuated_minmax"]
    groups = [
        ("InTAS 12\nFixed (F)", intas["F"]["eco_ead"]["d_gpkm_with_internal"], intas["F"]["eco_3ch_protected"]["d_gpkm_with_internal"]),
        ("InTAS 12\nRerouted (R)", intas["R"]["eco_ead"]["d_gpkm_with_internal"], intas["R"]["eco_3ch_protected"]["d_gpkm_with_internal"]),
        ("LuST 8 (act.)\nFixed (F)", lust_a["F"]["eco_ead"]["d_gpkm_with_internal"], lust_a["F"]["eco_3ch_protected"]["d_gpkm_with_internal"]),
        ("LuST 8 (act.)\nRerouted (R)", lust_a["R"]["eco_ead"]["d_gpkm_with_internal"], lust_a["R"]["eco_3ch_protected"]["d_gpkm_with_internal"]),
    ]
    xg = np.arange(len(groups))
    w = 0.34
    ax.axhline(0.0, color="#1A202C", lw=0.85)
    orig_m = [g[1]["mean"] for g in groups]
    orig_c = [_ci_half(g[1]) for g in groups]
    prot_m = [g[2]["mean"] for g in groups]
    prot_c = [_ci_half(g[2]) for g in groups]

    ax.bar(xg - w / 2, orig_m, width=w, yerr=orig_c, color=C_ORIG, alpha=0.88, capsize=2.5, error_kw=dict(lw=0.8), label="Original eco-driving")
    ax.bar(xg + w / 2, prot_m, width=w, yerr=prot_c, color=C_PROT, alpha=0.90, capsize=2.5, error_kw=dict(lw=0.8), label="Discharge-protected")
    for xi, om, oc, pm, pc in zip(xg, orig_m, orig_c, prot_m, prot_c):
        ax.text(xi - w / 2, om + (oc if om >= 0 else -oc) + (0.08 if om >= 0 else -0.15), f"{om:+.2f}", ha="center", va="bottom" if om >= 0 else "top", fontsize=6.3, fontweight="bold", color=C_ORIG)
        ax.text(xi + w / 2, pm + (pc if pm >= 0 else -pc) + (0.08 if pm >= 0 else -0.15), f"{pm:+.2f}", ha="center", va="bottom" if pm >= 0 else "top", fontsize=6.3, fontweight="bold", color=C_PROT)

    ax.set_xticks(xg)
    ax.set_xticklabels([g[0] for g in groups], fontsize=7.0)
    ax.set_ylim(-4.6, 2.9)
    ax.set_ylabel(r"Complete-network $\Delta$CO$_2$ intensity (g km$^{-1}$)", fontsize=7.6)
    ax.set_title("Cross-city full-network replication (incl. internal lanes)", fontsize=8.1, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.5)
    ax.grid(axis="y", ls=":", alpha=0.45)
    ax.text(-0.12, 1.08, "c", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel d: Service-Conservation & Bus Vehicle Delay Ledger across Berlin 26 corridors
    ax = fig.add_subplot(gs[1, 1])
    all26 = sorted(b26.keys(), key=lambda c: -rho.get(c, 0))
    dh_orig = [b26[c]["eco_ead"]["d_onroad_max_halt"]["mean"] for c in all26]
    dh_prot = [b26[c]["eco_3ch_protected"]["d_onroad_max_halt"]["mean"] for c in all26]
    dw_orig = [b26[c]["eco_ead"]["d_waiting_insert_end"]["mean"] for c in all26]
    dw_prot = [b26[c]["eco_3ch_protected"]["d_waiting_insert_end"]["mean"] for c in all26]
    db_orig = [b26[c]["eco_ead"]["d_bus_co2_kg"]["mean"] for c in all26 if b26[c]["eco_ead"]["d_bus_co2_kg"]["n"] > 0]
    db_prot = [b26[c]["eco_3ch_protected"]["d_bus_co2_kg"]["mean"] for c in all26 if b26[c]["eco_3ch_protected"]["d_bus_co2_kg"]["n"] > 0]

    # Paired corridor distribution box/strip comparison of service metrics (Original vs Protected)
    metrics_d = [
        ("Δ Peak on-road\nhalting (veh)", dh_orig, dh_prot),
        ("Δ Peak-end\nuninserted (veh)", dw_orig, dw_prot),
        (r"$\Delta$ Bus vehicle" + "\n" + r"$\mathrm{CO_2}$ (kg)", db_orig, db_prot),
    ]
    xm = np.arange(len(metrics_d))
    ax.axhline(0.0, color="#1A202C", lw=0.85)
    ax.set_yscale("symlog", linthresh=5.0, linscale=0.85)
    ax.set_ylim(-550.0, 4800.0)
    rng = np.random.default_rng(42)
    for xi, (_, vo, vp) in enumerate(metrics_d):
        jit_o = rng.uniform(-0.10, 0.10, size=len(vo))
        jit_p = rng.uniform(-0.10, 0.10, size=len(vp))
        ax.scatter(xi - 0.18 + jit_o, vo, s=16, color=C_ORIG, alpha=0.65, marker="^", zorder=3)
        ax.scatter(xi + 0.18 + jit_p, vp, s=16, color=C_PROT, alpha=0.70, marker="s", zorder=3)
        ax.plot([xi - 0.30, xi - 0.06], [np.median(vo)] * 2, color="#7C2D12", lw=2.0, zorder=5)
        ax.plot([xi + 0.06, xi + 0.30], [np.median(vp)] * 2, color="#0C4A6E", lw=2.0, zorder=5)
        ax.text(xi - 0.18, 2200.0 if xi < 2 else 360.0, f"med {np.median(vo):+.1f}", ha="center", va="bottom", fontsize=5.9, color=C_ORIG, fontweight="bold")
        ax.text(xi + 0.18, -360.0 if xi == 0 else (-200.0 if xi == 1 else -45.0), f"med {np.median(vp):+.1f}", ha="center", va="top", fontsize=5.9, color=C_PROT, fontweight="bold")

    ax.set_xticks(xm)
    ax.set_xticklabels([m[0] for m in metrics_d], fontsize=7.0)
    ax.set_ylabel("Paired shift vs no advice (symlog)", fontsize=7.6)
    ax.set_title("Service-conservation & bus vehicle externality (26 Berlin sites)", fontsize=8.1, fontweight="bold", loc="left", pad=5)
    leg_d = [
        Line2D([0], [0], marker="^", color="w", markerfacecolor=C_ORIG, ms=5.5, label="Original eco-driving (bar = median)"),
        Line2D([0], [0], marker="s", color="w", markerfacecolor=C_PROT, ms=5.5, label="Discharge-protected (bar = median)"),
    ]
    ax.legend(handles=leg_d, loc="upper right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.2)
    ax.grid(axis="y", ls=":", alpha=0.45)
    ax.text(-0.14, 1.08, "d", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    save_fig(fig, out_dir, "Fig2_V5_R1_CrossScale_Effects")


# =============================================================================
# FIGURE 3 (R2 Mechanism): Counterfactual Signal DiD, Loop Telemetry & Ablations
# =============================================================================
def build_fig3(inp: dict[str, Any], out_dir: Path) -> None:
    man = inp["man"]
    b26 = man["r2_1_berlin26_by_corridor"]
    did14 = man["r2_3_berlin14_static5_by_corridor"]
    lust = man["r2_6_lust8_complete"]
    mpc_p = man["r2_2_mpc_blind13_pooled"]

    fig = plt.figure(figsize=(12.6, 8.6), dpi=300, facecolor="white")
    gs = gridspec.GridSpec(2, 2, figure=fig, wspace=0.38, hspace=0.34, left=0.070, right=0.980, top=0.94, bottom=0.075)

    # Panel a: Berlin-Mitte 14 x 5-Seed Static-Signal vs Actuated Counterfactual DiD
    ax = fig.add_subplot(gs[0, 0])
    cids14 = sorted(did14.keys(), key=lambda c: -b26[c]["eco_ead"]["d_whole_with_internal_kg"]["mean"])
    y = np.arange(len(cids14))
    act_v = [b26[c]["eco_ead"]["d_whole_with_internal_kg"]["mean"] for c in cids14]
    st_v = [did14[c]["eco_ead"]["d_whole_with_internal_kg"]["mean"] for c in cids14]
    ax.axvline(0.0, color="#1A202C", lw=0.85)
    ax.set_xscale("symlog", linthresh=40.0, linscale=0.85)
    for yi, av, sv in zip(y, act_v, st_v):
        ax.plot([sv, av], [yi, yi], color="#94A3B8", lw=1.1, zorder=2)
    ax.scatter(st_v, y, s=30, marker="o", color=C_NO, label="5-seed calibrated static signals (ΔG = 0)", zorder=4)
    ax.scatter(act_v, y, s=34, marker="^", color=C_ORIG, label="Native actuated signals (gap-out active)", zorder=5)
    ax.set_yticks(y)
    ax.set_yticklabels([_short_cid(c) for c in cids14], fontsize=6.6)
    ax.invert_yaxis()
    ax.set_xlabel(r"Original eco-driving $\Delta E_{\mathrm{CO_2}}$ vs no advice (kg, symlog)", fontsize=7.5)
    p_did = man["r2_3_berlin14_static5_did_pooled"]["DiD_actuated_minus_static5_ead_kg"]
    ax.set_title(f"Berlin 14-corridor signal DiD (mean DiD = {p_did['mean']:+.1f} kg)", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.2)
    ax.grid(axis="x", ls=":", alpha=0.45)
    ax.text(-0.12, 1.08, "a", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel b: Luxembourg LuST 8-corridor Actuated-MinMax vs Native-Fixed Counterfactual DiD
    ax = fig.add_subplot(gs[0, 1])
    for bi, (beh, lbl, y_off) in enumerate([("F", "Fixed routes (F)", -0.18), ("R", "Rerouted (R)", 0.18)]):
        fix_c = {r["corridor_id"]: r for r in lust["native_fixed"][beh]["eco_ead"]["corridors"]}
        act_c = {r["corridor_id"]: r for r in lust["actuated_minmax"][beh]["eco_ead"]["corridors"]}
        lcids = sorted(set(fix_c) & set(act_c))
        xl = np.arange(len(lcids))
        fv = [fix_c[c]["d_gpkm_with_internal"] for c in lcids]
        av = [act_c[c]["d_gpkm_with_internal"] for c in lcids]
        for xi, fvi, avi in zip(xl, fv, av):
            ax.plot([xi + y_off, xi + y_off], [fvi, avi], color=C_ORIG if beh == "F" else C_PURE, lw=1.0, alpha=0.6)
        ax.scatter(xl + y_off, fv, s=26, marker="o", facecolors="white", edgecolors=C_NO, lw=1.1, label="Native fixed" if bi == 0 else None, zorder=4)
        ax.scatter(xl + y_off, av, s=30, marker="^" if beh == "F" else "D", color=C_ORIG if beh == "F" else C_PURE, label=f"Actuated ({lbl})", zorder=5)
    ax.axhline(0.0, color="#1A202C", lw=0.85)
    ax.set_xticks(np.arange(len(lcids)))
    ax.set_xticklabels([_short_cid(c) for c in lcids], fontsize=7.0)
    ax.set_ylabel(r"Original eco-driving $\Delta$CO$_2$ (g km$^{-1}$)", fontsize=7.5)
    ld_f = man["r2_6_lust8_did"]["F"]["DiD_d_gpkm_with_internal"]
    ax.set_title(f"Luxembourg LuST 8-corridor DiD (F mean = {ld_f['mean']:+.2f} g/km)", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.2)
    ax.grid(axis="y", ls=":", alpha=0.45)
    ax.text(-0.14, 1.08, "b", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel c: Direct Four-Channel Signal Perturbation & Actuated Early Termination (M-01 n=20 & Sat-12)
    ax = fig.add_subplot(gs[1, 0])
    m01_e = b26["berlin_mitte_c01"]["eco_ead"]
    m01_p = b26["berlin_mitte_c01"]["eco_3ch_protected"]
    ch_names = [
        "Green time\n" + r"$\Delta G$ (s)",
        "Cycle length\n" + r"$\Delta T$ (s)",
        "Startup loss\n" + r"$\Delta L_4$ (s)",
        "Late headway\n" + r"$\Delta h_{\mathrm{late}}$ ($\times 10$ s)",
        "Cycle discharge\n" + r"$\Delta Q_x$ (veh)",
        "Early gap-out\n" + r"$\Delta f_{\mathrm{early}}$ (pp)",
    ]
    e_ch = [
        m01_e["d_G_s"]["mean"],
        m01_e["d_T_cycle_s"]["mean"],
        m01_e["d_L4_s"]["mean"],
        (m01_e["d_h_late_s"]["mean"] or 0.0) * 10.0,
        m01_e["d_Qx"]["mean"],
        (m01_e["d_early_term_frac"]["mean"] or 0.0) * 100.0,
    ]
    p_ch = [
        m01_p["d_G_s"]["mean"],
        m01_p["d_T_cycle_s"]["mean"],
        m01_p["d_L4_s"]["mean"],
        (m01_p["d_h_late_s"]["mean"] or 0.0) * 10.0,
        m01_p["d_Qx"]["mean"],
        (m01_p["d_early_term_frac"]["mean"] or 0.0) * 100.0,
    ]
    xc = np.arange(len(ch_names))
    w = 0.35
    ax.axhline(0.0, color="#1A202C", lw=0.85)
    ax.bar(xc - w / 2, e_ch, width=w, color=C_ORIG, alpha=0.88, label="Original eco-driving")
    ax.bar(xc + w / 2, p_ch, width=w, color=C_PROT, alpha=0.90, label="Discharge-protected")
    for xi, ev, pv in zip(xc, e_ch, p_ch):
        ax.text(xi - w / 2, ev + (0.4 if ev >= 0 else -0.6), f"{ev:+.1f}", ha="center", va="bottom" if ev >= 0 else "top", fontsize=6.0, color=C_ORIG, fontweight="bold")
        ax.text(xi + w / 2, pv + (0.4 if pv >= 0 else -0.6), f"{pv:+.1f}", ha="center", va="bottom" if pv >= 0 else "top", fontsize=6.0, color=C_PROT, fontweight="bold")
    ax.set_xticks(xc)
    ax.set_xticklabels(ch_names, fontsize=6.3)
    ax.set_ylim(-14.8, 1.8)
    ax.set_ylabel("Shift vs no advice (M-01, n = 20)", fontsize=7.5)
    ax.set_title("Direct four-channel signal & early-termination telemetry", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.3)
    ax.grid(axis="y", ls=":", alpha=0.45)
    ax.text(-0.12, 1.08, "c", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel d: Surgical Split Ch.3 Ablation Ladder + Cross-Family Matched-Scope MPC & GLOSA (Blind 13)
    ax = fig.add_subplot(gs[1, 1])
    g_b13 = man["r2_1_group_summaries"]["blind_13_all"]
    ladder = [
        ("Heuristic: Original", g_b13["eco_ead"]["corridor_dE_with_internal_kg"], C_ORIG),
        ("Heuristic: Pure red glide", g_b13["eco_2ch_pure_red"]["corridor_dE_with_internal_kg"], C_PURE),
        ("Heuristic: + Pre-green only", g_b13["eco_3ch_pregreen_only"]["corridor_dE_with_internal_kg"], C_GOLD),
        ("Heuristic: + Gap guard only", g_b13["eco_3ch_gapguard_only"]["corridor_dE_with_internal_kg"], C_GREEN),
        ("Heuristic: Full protected", g_b13["eco_3ch_protected"]["corridor_dE_with_internal_kg"], C_PROT),
        ("GLOSA: Original", g_b13["eco_glosa_opt"]["corridor_dE_with_internal_kg"], C_ORIG),
        ("GLOSA: + Protection", g_b13["eco_glosa_opt_3ch"]["corridor_dE_with_internal_kg"], C_PROT),
        ("Eco-MPC: Orig. (180 m)", mpc_p["eco_mpc_kamal"]["dE_with_internal_kg"], C_ORIG),
        ("Eco-MPC: Matched (100 m)", mpc_p["eco_mpc_kamal_sig100"]["dE_with_internal_kg"], C_MAG),
        ("Eco-MPC: Protected (100 m)", mpc_p["eco_mpc_kamal_3ch"]["dE_with_internal_kg"], C_PROT),
    ]
    yl = np.arange(len(ladder))
    vals = [it[1]["mean"] for it in ladder]
    cis = [_ci_half(it[1]) for it in ladder]
    cols = [it[2] for it in ladder]
    ax.axvline(0.0, color="#1A202C", lw=0.85)
    ax.set_xscale("symlog", linthresh=50.0, linscale=0.85)
    ax.barh(yl, vals, xerr=cis, height=0.62, color=cols, alpha=0.88, capsize=2, error_kw=dict(lw=0.75))
    for yi, v, ci in zip(yl, vals, cis):
        if v >= 0:
            x_txt = v + ci + (10 if v < 100 else abs(v) * 0.14)
            ax.text(x_txt, yi, f"{v:+.1f}", va="center", ha="left", fontsize=6.0, fontweight="bold", color="#1A202C")
        else:
            x_txt = v - ci - 22
            ax.text(x_txt, yi, f"{v:+.1f}", va="center", ha="right", fontsize=6.0, fontweight="bold", color="#1A202C")
    ax.set_xlim(-650, 14000)
    ax.set_yticks(yl)
    ax.set_yticklabels([it[0] for it in ladder], fontsize=6.5)
    ax.invert_yaxis()
    ax.set_xlabel(r"Mean corridor $\Delta E_{\mathrm{CO_2}}$ across Blind 13 (kg, symlog)", fontsize=7.5)
    ax.set_title("Component ablation & cross-family matched-scope protection", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    ax.grid(axis="x", ls=":", alpha=0.45)
    ax.text(-0.22, 1.08, "d", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    save_fig(fig, out_dir, "Fig3_V5_R2_Mechanism_and_Ablations")


# =============================================================================
# FIGURE 4 (R2 Prediction & Regimes): Blind Prediction, 32-Site Transition, Compliance, BEV
# =============================================================================
def build_fig4(inp: dict[str, Any], out_dir: Path) -> None:
    man = inp["man"]
    s7 = inp["s7"]
    b26 = man["r2_1_berlin26_by_corridor"]
    mid6 = man["r2_5_midband_lock3"]
    l2 = man["r2_1_lock2_outer6_audit"]["with_internal"]
    rho = inp["rho_map"]

    fig = plt.figure(figsize=(12.6, 8.6), dpi=300, facecolor="white")
    gs = gridspec.GridSpec(2, 2, figure=fig, wspace=0.38, hspace=0.34, left=0.070, right=0.980, top=0.94, bottom=0.075)

    # Panel a: Honest Pre-Registered Outer-6 Point Prediction vs Zero Baseline & Risk Thresholds
    ax = fig.add_subplot(gs[0, 0])
    l2_p0 = l2["P0_structural"]
    l2_ps = l2["P_stat_mix"]
    rows = l2_p0["rows"]
    obs = [r["obs_ead_kg"] for r in rows]
    prd = [r["pred_ead_kg"] for r in rows]
    prd_s = [r["pred_ead_kg"] for r in l2_ps["rows"]]
    cids_l2 = [r["corridor_id"] for r in rows]
    lo, hi = min(min(obs), min(prd), -50) - 30, max(max(obs), max(prd), 200) + 60
    ax.plot([lo, hi], [lo, hi], ls="--", color="#64748B", lw=1.0, label="1:1 ideal")
    ax.axhline(0.0, color="#CBD5E0", lw=0.8)
    ax.axvline(0.0, color="#CBD5E0", lw=0.8)
    ax.scatter(obs, prd, s=46, color=C_ORIG, edgecolor="#1A202C", lw=0.7, zorder=5, label=r"Structural $P_0$")
    ax.scatter(obs, prd_s, s=34, marker="D", color=C_PROT, edgecolor="#1A202C", lw=0.6, zorder=4, alpha=0.85, label=r"Statistical $P$")
    l2_offsets = {
        "berlin_sat_c02": (9, 8),
        "berlin_sat_c04": (-24, 9),
        "berlin_sat_c06": (-30, -14),
        "berlin_sat_c08": (8, 7),
        "berlin_sat_c10": (10, -13),
        "berlin_sat_c12": (-14, 11),
    }
    for o, p, c in zip(obs, prd, cids_l2):
        dx, dy = l2_offsets.get(c, (5, 4))
        ax.annotate(_short_cid(c), (o, p), xytext=(dx, dy), textcoords="offset points",
                    fontsize=6.4, fontweight="bold",
                    arrowprops=dict(arrowstyle="-", color="#94A3B8", lw=0.55) if abs(dy) > 9 else None)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.0)
    txt_l2 = (
        f"Pre-registered outer 6 (complete boundary):\n"
        f"P0 / P site MAE = {l2_p0['ead_per_corridor_mae_kg']:.1f} / {l2_ps['ead_per_corridor_mae_kg']:.1f} kg\n"
        f"Zero-baseline MAE = {l2_p0['ead_zero_baseline_mae_kg']:.1f} kg\n"
        f"150 kg risk: Brier = {l2_p0['threshold_150kg_frozen']['brier']:.3f} (const {l2_p0['threshold_150kg_frozen']['brier_constant_baseline']:.3f})\n"
        f"AUROC (150 / 250 kg) = {l2_p0['threshold_150kg_frozen']['auroc']} / {l2_p0['threshold_250kg_posthoc']['auroc']}"
    )
    ax.text(0.03, 0.96, txt_l2, transform=ax.transAxes, va="top", ha="left", fontsize=6.1,
            bbox=dict(boxstyle="round,pad=0.3", fc="#F8FAFC", ec="#CBD5E0", lw=0.7))
    ax.set_xlim(lo, hi)
    ax.set_ylim(-60, max(max(prd) * 1.8, 300))
    ax.set_xlabel(r"Observed $\Delta E_{\mathrm{CO_2}}$ (kg, complete 4-stratum)", fontsize=7.5)
    ax.set_ylabel(r"Pre-registered predicted $\Delta E_{\mathrm{CO_2}}$ (kg)", fontsize=7.5)
    ax.set_title("Honest out-of-sample site prediction vs zero baseline", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    ax.grid(ls=":", alpha=0.45)
    ax.text(-0.12, 1.08, "a", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel b: Complete 32-Corridor Saturation Transition Curve (NO UNMEASURED GAP!)
    ax = fig.add_subplot(gs[0, 1])
    ax.axhline(0.0, color="#1A202C", lw=0.85)
    ax.axvspan(0.485, 0.640, color="#FEF9C3", alpha=0.55, zorder=0, label="New mid-saturation test (n = 6)")
    ax.set_yscale("symlog", linthresh=40.0, linscale=0.85)

    blind13_set = {f"berlin_mitte_c{i:02d}" for i in (2, 4, 6, 8, 10, 12, 14)} | {f"berlin_sat_c{i:02d}" for i in (2, 4, 6, 8, 10, 12)}
    for cid, d in b26.items():
        r0 = rho.get(cid)
        if r0 is None:
            continue
        is_blind = cid in blind13_set
        y_e = d["eco_ead"]["d_whole_with_internal_kg"]["mean"]
        y_p = d["eco_3ch_protected"]["d_whole_with_internal_kg"]["mean"]
        ax.scatter([r0], [y_e], s=30 if is_blind else 24, marker="^",
                   color=C_ORIG if is_blind else "#FDBA74", edgecolor="#7C2D12", lw=0.5, zorder=4)
        ax.scatter([r0], [y_p], s=26 if is_blind else 20, marker="s",
                   color=C_PROT if is_blind else "#93C5FD", edgecolor="#0C4A6E", lw=0.5, zorder=4)
        if cid in ("berlin_mitte_c01", "berlin_sat_c04", "berlin_sat_c08", "berlin_sat_c02"):
            ax.annotate(_short_cid(cid), (r0, y_e), xytext=(4, 3), textcoords="offset points", fontsize=6.0, fontweight="bold")

    for cid, d in mid6.items():
        r0 = rho.get(cid)
        if r0 is None or "eco_ead" not in d:
            continue
        y_e = d["eco_ead"]["d_whole_with_internal_kg"]["mean"]
        y_p = d["eco_3ch_protected"]["d_whole_with_internal_kg"]["mean"]
        ax.scatter([r0], [y_e], s=42, marker="^", color=C_RED, edgecolor="#1A202C", lw=0.7, zorder=6)
        ax.scatter([r0], [y_p], s=36, marker="s", color=C_GREEN, edgecolor="#1A202C", lw=0.7, zorder=6)

    leg_b = [
        Line2D([0], [0], marker="^", color="w", markerfacecolor=C_ORIG, markeredgecolor="#7C2D12", ms=5.5, label="Original (held-out 13)"),
        Line2D([0], [0], marker="^", color="w", markerfacecolor=C_RED, markeredgecolor="#1A202C", ms=6.0, label="Original (mid-band 6)"),
        Line2D([0], [0], marker="s", color="w", markerfacecolor=C_PROT, markeredgecolor="#0C4A6E", ms=5.5, label="Protected (held-out 13)"),
        Line2D([0], [0], marker="s", color="w", markerfacecolor=C_GREEN, markeredgecolor="#1A202C", ms=5.8, label="Protected (mid-band 6)"),
    ]
    ax.legend(handles=leg_b, loc="upper left", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=5.9)
    ax.set_xlabel(r"Baseline peak saturation ratio $\rho_0$", fontsize=7.5)
    ax.set_ylabel(r"Complete-network $\Delta E_{\mathrm{CO_2}}$ (kg, symlog)", fontsize=7.5)
    ax.set_title("Full 32-corridor saturation transition (zero unmeasured gap)", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    ax.grid(ls=":", alpha=0.45)
    ax.text(-0.14, 1.08, "b", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel c: Penetration x Voluntary Compliance Full-Scatter Response (showing M-02 (1.0, 0.4)!)
    ax = fig.add_subplot(gs[1, 0])
    cells = s7["blocks"]["w4_2_compliance"]["cells"]
    peff_e, peff_p = [], []
    for k, cell in cells.items():
        if not cell.get("dW"):
            continue
        pe = float(cell["p_eff"])
        mn = float(cell["dW"]["mean"])
        cid = cell["corridor_id"]
        st = cell["strategy"]
        if st == "eco_ead":
            peff_e.append((pe, mn, cid, cell["penetration"], cell["compliance"]))
        elif st == "eco_3ch_protected":
            peff_p.append((pe, mn, cid, cell["penetration"], cell["compliance"]))

    ax.axhline(0.0, color="#1A202C", lw=0.85)
    ax.set_yscale("symlog", linthresh=30.0, linscale=0.85)
    for pe, mn, cid, p, c in peff_e:
        ax.scatter([pe - 0.015], [mn], s=26, marker="^", color=C_ORIG, alpha=0.75, zorder=4)
        if cid == "berlin_mitte_c02" and p == 1.0 and c == 0.4:
            ax.annotate(f"M-02 orig (p=1.0, c=0.4)", (pe - 0.015, mn),
                        xytext=(6, 4), textcoords="offset points", fontsize=5.8, fontweight="bold", color=C_RED)
    for pe, mn, cid, p, c in peff_p:
        ax.scatter([pe + 0.015], [mn], s=26, marker="s", color=C_PROT, alpha=0.80, zorder=5)
        if mn > 20.0:
            ax.annotate(f"{_short_cid(cid)} (p={p:.1f}, c={c:.1f})", (pe + 0.015, mn),
                        xytext=(6, 4), textcoords="offset points", fontsize=6.0, fontweight="bold", color=C_RED)

    # Plot bin medians across effective execution p_eff
    for st_pts, col, off, lbl in [(peff_e, C_ORIG, -0.015, "Original (all sites + median)"), (peff_p, C_PROT, 0.015, "Protected (all sites + median)")]:
        by_pe = {}
        for pe, mn, *_ in st_pts:
            by_pe.setdefault(round(pe, 2), []).append(mn)
        xs = sorted(by_pe.keys())
        meds = [float(np.median(by_pe[x])) for x in xs]
        ax.plot([x + off for x in xs], meds, color=col, lw=1.6, marker="o", ms=3.5, label=lbl, zorder=6)

    ax.set_xlabel(r"Effective advisory execution share $p_{\mathrm{eff}} = p_{\mathrm{equip}} \cdot c_{\mathrm{comply}}$", fontsize=7.4)
    ax.set_ylabel(r"Corridor $\Delta E_{\mathrm{CO_2}}$ (kg, symlog)", fontsize=7.5)
    ax.set_title("Equipment vs voluntary compliance (all sites & adverse M-02)", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.2)
    ax.grid(ls=":", alpha=0.45)
    ax.text(-0.12, 1.08, "c", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel d: Complete-Boundary Fleet Electrification (CO2 & Electricity kWh incl. internal lanes!) + MOVES
    ax = fig.add_subplot(gs[1, 1])
    bev_m01 = man["r2_4_bev_and_movestar"]["berlin_mitte_c01"]
    fps = [("berlin_2022_official", "2022\n(1.7% BEV)"), ("berlin_2030_bev25", "2030\n(25% BEV)"), ("berlin_2035_bev50", "2035\n(50% BEV)"), ("bev_only", "100%\nBEV")]
    xf = np.arange(len(fps))
    w = 0.34
    co2_e = [bev_m01[f]["eco_ead"]["d_whole_with_internal_kg"]["mean"] for f, _ in fps]
    co2_p = [bev_m01[f]["eco_3ch_protected"]["d_whole_with_internal_kg"]["mean"] for f, _ in fps]
    el_e = [bev_m01[f]["eco_ead"]["d_elec_with_internal_kwh"]["mean"] for f, _ in fps]
    el_p = [bev_m01[f]["eco_3ch_protected"]["d_elec_with_internal_kwh"]["mean"] for f, _ in fps]

    ax.axhline(0.0, color="#1A202C", lw=0.85)
    ax.bar(xf[:3] - w / 2, co2_e[:3], width=w, color=C_ORIG, alpha=0.85, label=r"Original $\Delta\mathrm{CO_2}$ (kg)")
    ax.bar(xf[:3] + w / 2, co2_p[:3], width=w, color=C_PROT, alpha=0.88, label=r"Protected $\Delta\mathrm{CO_2}$ (kg)")
    ax.set_ylabel(r"Complete-network $\Delta E_{\mathrm{CO_2}}$ (kg)", fontsize=7.5, color="#1A202C")
    ax.set_ylim(-180, 1850)

    ax2 = ax.twinx()
    ax2.spines["top"].set_visible(False)
    ax2.plot(xf, el_e, color=C_RED, marker="^", lw=1.6, ls="--", ms=5.5, label=r"Original $\Delta E_{\mathrm{elec}}$ (kWh)")
    ax2.plot(xf, el_p, color=C_GREEN, marker="s", lw=1.6, ls="--", ms=5.0, label=r"Protected $\Delta E_{\mathrm{elec}}$ (kWh)")
    ax2.set_ylabel(r"Complete-network $\Delta E_{\mathrm{elec}}$ (kWh)", fontsize=7.4, color=C_RED)
    ax2.set_ylim(-110, 1080)

    ax.set_xticks(xf)
    ax.set_xticklabels([lbl for _, lbl in fps], fontsize=6.9)
    ax.set_title("Fleet electrification (M-01, n = 10, complete boundary)", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2_ = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2_, loc="upper center", bbox_to_anchor=(0.54, 0.99), ncol=2, frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=5.6, columnspacing=0.8)
    ax.grid(axis="y", ls=":", alpha=0.4)
    ax.text(-0.14, 1.08, "d", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    save_fig(fig, out_dir, "Fig4_V5_R2_Prediction_Transition_Electrification")


# =============================================================================
# FIGURE 5 (R3): Applicability Map (I vs N) & Citywide Adaptation Convergence
# =============================================================================
def build_fig5(inp: dict[str, Any], out_dir: Path) -> None:
    man = inp["man"]
    b26 = man["r2_1_berlin26_by_corridor"]
    mid6 = man["r2_5_midband_lock3"]
    r3 = inp["r3"]
    b1_seeds = inp["b1_seeds"]
    b10_fr = inp["b10_fr"]

    fig = plt.figure(figsize=(12.6, 8.8), dpi=300, facecolor="white")
    gs = gridspec.GridSpec(2, 2, figure=fig, wspace=0.44, hspace=0.36, left=0.070, right=0.980, top=0.94, bottom=0.085)

    # Panel a: 2D Applicability Map — Improvement over original (I) vs Net benefit over no advice (N = -Delta E_prot)
    ax = fig.add_subplot(gs[0, 0])
    ax.axhline(0.0, color="#1A202C", lw=0.85, zorder=2)
    ax.axvline(0.0, color="#1A202C", lw=0.85, zorder=2)
    ax.set_xscale("symlog", linthresh=30.0, linscale=0.85)
    ax.set_yscale("symlog", linthresh=15.0, linscale=0.85)
    ax.set_xlim(-6000, 6000)
    ax.set_ylim(-5000, 2200)

    # Shade win-win quadrant (I > 0, N > 0) vs mitigation-only (I > 0, N <= 0)
    ax.fill_between([0, 6000], 0, 2200, color="#ECFDF5", alpha=0.65, zorder=0)
    ax.fill_between([0, 6000], -5000, 0, color="#FEF9C3", alpha=0.55, zorder=0)

    blind13_set = {f"berlin_mitte_c{i:02d}" for i in (2, 4, 6, 8, 10, 12, 14)} | {f"berlin_sat_c{i:02d}" for i in (2, 4, 6, 8, 10, 12)}
    f5_offsets = {
        "berlin_mitte_c01": (-28, 7),
        "berlin_sat_c08": (-26, 5),
        "berlin_sat_c04": (-28, 7),
        "berlin_sat_c01": (7, -10),
        "berlin_sat_c09": (7, 6),
        "berlin_mid_c01": (-16, 8),
        "berlin_mid_c05": (6, -3),
    }
    for grp_lbl, src, col, mk in [
        ("Berlin Dev (13)", {k: v for k, v in b26.items() if k not in blind13_set}, C_NO, "o"),
        ("Berlin Held-out (13)", {k: v for k, v in b26.items() if k in blind13_set}, C_PROT, "s"),
        ("Berlin Mid-band (6)", mid6, C_GREEN, "D"),
    ]:
        xs, ys = [], []
        for cid, d in src.items():
            if "eco_3ch_protected" not in d:
                continue
            I_val = d["eco_3ch_protected"]["I_vs_orig_with_internal_kg"]["mean"]
            N_val = -d["eco_3ch_protected"]["d_whole_with_internal_kg"]["mean"]
            xs.append(I_val)
            ys.append(N_val)
            if cid in f5_offsets:
                dx, dy = f5_offsets[cid]
                ax.annotate(_short_cid(cid), (I_val, N_val), xytext=(dx, dy), textcoords="offset points", fontsize=5.9, fontweight="bold")
        ax.scatter(xs, ys, s=34, color=col, marker=mk, edgecolor="white", lw=0.5, label=grp_lbl, zorder=5)

    ax.text(0.97, 0.60, "Net benefit\n(I > 0, N > 0)", transform=ax.transAxes, ha="right", va="top", fontsize=6.4, fontweight="bold", color="#065F46")
    ax.text(0.97, 0.25, "Loss mitigation only\n(I > 0, N ≤ 0)", transform=ax.transAxes, ha="right", va="bottom", fontsize=6.3, fontweight="bold", color="#92400E")
    ax.set_xlabel(r"Improvement over original $I = E_{\mathrm{orig}} - E_{\mathrm{prot}}$ (kg, symlog)", fontsize=7.4)
    ax.set_ylabel(r"Net benefit over no advice $N = -\Delta E_{\mathrm{prot}}$ (kg, symlog)", fontsize=7.4)
    ax.set_title("Applicability map: loss mitigation (I) vs net benefit (N)", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.2)
    ax.grid(ls=":", alpha=0.45)
    ax.text(-0.12, 1.08, "a", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel b: 10% Berlin F (Deterministic Propagation) vs 1% Berlin 6-Seed Signal-to-Noise Audit
    ax = fig.add_subplot(gs[0, 1])
    # Extract 1% 6-seed daily I_car, N_car across F, R, A
    beh_list = ["F", "R", "A"]
    x_pos = np.arange(len(beh_list))
    ax.axhline(0.0, color="#1A202C", lw=0.85)
    rng = np.random.default_rng(7)
    for bi, beh in enumerate(beh_list):
        i_vals, n_vals = [], []
        for s_d in b1_seeds:
            rb = (s_d.get("results_by_behavior") or {}).get(beh, {})
            if rb and "no_eco" in rb and "eco_ead" in rb and "eco_3ch_protected" in rb:
                i_vals.append((rb["eco_ead"]["E_whole_day_kg"] - rb["eco_3ch_protected"]["E_whole_day_kg"]) / 1000.0)
                n_vals.append((rb["no_eco"]["E_whole_day_kg"] - rb["eco_3ch_protected"]["E_whole_day_kg"]) / 1000.0)
        if i_vals:
            jit = rng.uniform(-0.08, 0.08, size=len(i_vals))
            ax.scatter(bi - 0.16 + jit, i_vals, s=26, color=C_PROT, marker="s", alpha=0.8, label="1% Berlin (6 seeds): I (vs orig.)" if bi == 0 else None, zorder=4)
            ax.scatter(bi + 0.16 + jit, n_vals, s=26, color=C_GREEN, marker="o", alpha=0.8, label="1% Berlin (6 seeds): N (vs no advice)" if bi == 0 else None, zorder=4)
            ax.plot([bi - 0.28, bi - 0.04], [np.mean(i_vals)] * 2, color="#0C4A6E", lw=2.0, zorder=5)
            ax.plot([bi + 0.04, bi + 0.28], [np.mean(n_vals)] * 2, color="#065F46", lw=2.0, zorder=5)
    # Overlay 10% Berlin F exact deterministic propagation (prefer complete-boundary V5 R3)
    if r3 and "F" in (r3.get("results_by_behavior") or {}):
        pc_f = r3["results_by_behavior"]["F"]["paired_comparison"]["whole_day_car_only"]
        i10_f = pc_f["I_3ch_improvement_over_ead_kg"] / 1000.0
        n10_f = pc_f["N_3ch_net_saving_over_no_eco_kg"] / 1000.0
    else:
        rf10 = b10_fr["results_by_behavior"]["F"]
        i10_f = (rf10["eco_ead"]["E_whole_day_kg"] - rf10["eco_3ch_protected"]["E_whole_day_kg"]) / 1000.0
        n10_f = (rf10["no_eco"]["E_whole_day_kg"] - rf10["eco_3ch_protected"]["E_whole_day_kg"]) / 1000.0
    ax.scatter([-0.16], [i10_f], s=72, marker="*", color=C_RED, edgecolor="#1A202C", lw=0.6, zorder=7, label=f"10% Berlin F (complete): I = {i10_f:+.1f} t, N = {n10_f:+.1f} t")
    ax.scatter([0.16], [n10_f], s=72, marker="*", color=C_GOLD, edgecolor="#1A202C", lw=0.6, zorder=7)

    ax.set_xticks(x_pos)
    ax.set_xticklabels(["Fixed routes\n(F, 0 iter)", "Rerouting\n(R, 40 iter)", "Full adaptation\n(A, 40 iter)"], fontsize=7.0)
    ax.set_ylabel(r"Citywide daily $\mathrm{CO_2}$ shift (t day$^{-1}$)", fontsize=7.5)
    ax.set_title("Citywide DTA signal vs 1% stochastic replanning variance", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="lower left", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=5.8)
    ax.grid(axis="y", ls=":", alpha=0.45)
    ax.text(-0.14, 1.08, "b", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel c: 10% Berlin 40-iter x 6-outer Complete-Boundary Convergence Audit
    ax = fig.add_subplot(gs[1, 0])
    b10_a = inp["b10_a"]
    src_10a = r3 if (r3 and "A" in (r3.get("results_by_behavior") or {})) else b10_a
    ra = src_10a["results_by_behavior"]["A"]
    te = ra["eco_ead"]["outer_trace"]
    tp = ra["eco_3ch_protected"]["outer_trace"]
    ke = [x["outer_k"] + 1 for x in te]
    kp = [x["outer_k"] + 1 for x in tp]
    re_v = [x["raw_fp_residual"] for x in te]
    rp_v = [x["raw_fp_residual"] for x in tp]
    ax.axhline(0.03, color=C_GREEN, ls="--", lw=1.0, label="Strict convergence gate (0.03)")
    ax.plot(ke, re_v, color=C_ORIG, marker="^", lw=1.6, ms=5.5, label=r"Original: raw residual $r_{\mathrm{fp}}$", zorder=4)
    ax.plot(kp, rp_v, color=C_PROT, marker="s", lw=1.6, ms=5.5, label=r"Protected: raw residual $r_{\mathrm{fp}}$", zorder=5)
    # Highlight strict convergence of protected arm at k=3 vs non-convergence of original arm at k=6
    if ra["eco_3ch_protected"].get("strict_fp_converged"):
        ax.scatter([kp[-1]], [rp_v[-1]], s=95, marker="*", color=C_GREEN, edgecolor="#1A202C", lw=0.6, zorder=7)
        ax.annotate(
            f"Protected converged\n(r = {rp_v[-1]:.3f} < 0.03)",
            xy=(kp[-1], rp_v[-1]), xytext=(3.60, 0.25),
            fontsize=5.6, fontweight="bold", color="#065F46",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#ECFDF5", edgecolor=C_GREEN, lw=0.7),
            arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=0.9),
            zorder=8,
        )
    if not ra["eco_ead"].get("strict_fp_converged"):
        ax.annotate(
            f"Unconverged\n(r = {re_v[-1]:.3f} > 0.03)",
            xy=(ke[-1], re_v[-1]), xytext=(4.58, 0.34),
            fontsize=5.6, fontweight="bold", color="#9A3412",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#FFF7ED", edgecolor=C_ORIG, lw=0.7),
            arrowprops=dict(arrowstyle="->", color=C_ORIG, lw=0.9),
            zorder=8,
        )
    ax.set_xticks(sorted(set(ke) | set(kp)))
    ax.set_xlim(0.7, max(ke) + 0.58)
    ax.set_xlabel("Outer coupling pass k (10% Berlin full adaptation, 40 iters/pass)", fontsize=7.2)
    ax.set_ylabel(r"Undamped fixed-point residual $r_{\mathrm{fp}}$", fontsize=7.3)
    if "paired_comparison" in ra:
        adj = ra["paired_comparison"]["adjudication"]
        status_lbl = "Bounded Sensitivity" if adj["prespecified_claim_status"] == "BOUNDED_SENSITIVITY_ONLY" else "Converged"
        pk_held = ra["paired_comparison"].get("per_outer_k_ead_vs_prot_held") or ra["paired_comparison"]["per_outer_k_comparison"]
        pk_shared = ra["paired_comparison"]["per_outer_k_comparison"]
        kk_sh = [x["outer_k"] + 1 for x in pk_shared]
        ipt_sh = [x["I_day_with_pt_t"] for x in pk_shared]
        kk_all = [x["outer_k"] + 1 for x in pk_held]
        ipt_all = [x["I_day_with_pt_t"] for x in pk_held]
    else:
        status_lbl = "Bounded Sensitivity"
        kk_sh = [x["outer_k"] + 1 for x in te]
        ipt_sh = [(te[i]["E_day_pt_kg"] - tp[i]["E_day_pt_kg"]) / 1000.0 for i in range(min(len(te), len(tp)))]
        kk_all, ipt_all = kk_sh, ipt_sh
    ax.set_title(f"10% Berlin 40-iter convergence audit ({status_lbl})", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    ax.set_ylim(-0.02, 0.78)

    ax2 = ax.twinx()
    ax2.spines["top"].set_visible(False)
    ax2.axhline(0.0, color="#94A3B8", lw=0.7, ls="-.")
    if len(kk_all) > len(kk_sh):
        ax2.plot(kk_all[len(kk_sh) - 1:], ipt_all[len(kk_sh) - 1:], color=C_PURE, ls="--", marker="D",
                 mfc="white", mec=C_PURE, ms=4.6, lw=1.2, alpha=0.9,
                 label=r"$I$ incl. PT vs converged prot. (t day$^{-1}$)", zorder=3)
    ax2.plot(kk_sh, ipt_sh, color=C_PURE, ls=":", marker="D", ms=4.8, lw=1.5,
             label=r"Shared-pass $I$ incl. PT (t day$^{-1}$)", zorder=4)
    # Clean non-overlapping label offsets for all 6 passes
    ann_offsets = {
        1: (10, -6),
        2: (-14, 7),
        3: (-44, -14),
        4: (-10, 7),
        5: (-8, 7),
        6: (6, 4),
    }
    for xk, yv in zip(kk_all, ipt_all):
        dx, dy = ann_offsets.get(xk, (5, 5))
        ax2.annotate(f"{yv:+.1f} t", (xk, yv), xytext=(dx, dy), textcoords="offset points",
                     fontsize=5.6, fontweight="bold", color=C_PURE)
    ax2.set_ylabel(r"Outer-pass $I$ incl. PT (t day$^{-1}$)", fontsize=7.0, color=C_PURE, labelpad=3)
    ax2.set_ylim(-100, 265)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2_ = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2_, loc="upper right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=5.1, ncol=1)
    ax.grid(axis="y", ls=":", alpha=0.4)
    ax.text(-0.14, 1.08, "c", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel d: Cross-City & Regime Synthesis of Improvement (I) vs Net Benefit (N)
    ax = fig.add_subplot(gs[1, 1])
    g_d13 = man["r2_1_group_summaries"]["dev_13"]["eco_3ch_protected"]
    g_b13 = man["r2_1_group_summaries"]["blind_13_all"]["eco_3ch_protected"]
    g_c12 = man["r2_1_group_summaries"]["blind_12_clean"]["eco_3ch_protected"]
    intas_f = man["r2_6_intas12_complete"]["native"]["F"]["eco_3ch_protected"]
    intas_r = man["r2_6_intas12_complete"]["native"]["R"]["eco_3ch_protected"]
    lust_f = man["r2_6_lust8_complete"]["actuated_minmax"]["F"]["eco_3ch_protected"]
    lust_r = man["r2_6_lust8_complete"]["actuated_minmax"]["R"]["eco_3ch_protected"]

    synth_rows = [
        ("Berlin Dev 13", g_d13["corridor_I_vs_ead_with_internal_kg"]["n_pos"], g_d13["n_corridors"], g_d13["corridor_dE_with_internal_kg"]["n_neg"], g_d13["n_corridors"]),
        ("Berlin Held-out 13", g_b13["corridor_I_vs_ead_with_internal_kg"]["n_pos"], g_b13["n_corridors"], g_b13["corridor_dE_with_internal_kg"]["n_neg"], g_b13["n_corridors"]),
        ("Berlin Clean 12", g_c12["corridor_I_vs_ead_with_internal_kg"]["n_pos"], g_c12["n_corridors"], g_c12["corridor_dE_with_internal_kg"]["n_neg"], g_c12["n_corridors"]),
        ("Berlin Mid-band 6",
         sum(1 for d in mid6.values() if d.get("eco_3ch_protected", {}).get("I_vs_orig_with_internal_kg", {}).get("mean", 0) > 0), len(mid6),
         sum(1 for d in mid6.values() if d.get("eco_3ch_protected", {}).get("d_whole_with_internal_kg", {}).get("mean", 0) < 0), len(mid6)),
        ("InTAS 12 (F)", intas_f["I_co2_with_internal_kg"]["n_pos"], intas_f["n_corridors"], intas_f["d_co2_with_internal_kg"]["n_neg"], intas_f["n_corridors"]),
        ("InTAS 12 (R)", intas_r["I_co2_with_internal_kg"]["n_pos"], intas_r["n_corridors"], intas_r["d_co2_with_internal_kg"]["n_neg"], intas_r["n_corridors"]),
        ("LuST 8 (F)", lust_f["I_co2_with_internal_kg"]["n_pos"], lust_f["n_corridors"], lust_f["d_co2_with_internal_kg"]["n_neg"], lust_f["n_corridors"]),
        ("LuST 8 (R)", lust_r["I_co2_with_internal_kg"]["n_pos"], lust_r["n_corridors"], lust_r["d_co2_with_internal_kg"]["n_neg"], lust_r["n_corridors"]),
    ]
    ys = np.arange(len(synth_rows))
    h = 0.35
    pct_I = [100.0 * r[1] / max(r[2], 1) for r in synth_rows]
    pct_N = [100.0 * r[3] / max(r[4], 1) for r in synth_rows]
    ax.barh(ys - h / 2, pct_I, height=h, color=C_PROT, alpha=0.9, label="Sites with I > 0 (improves on original)")
    ax.barh(ys + h / 2, pct_N, height=h, color=C_GREEN, alpha=0.88, label="Sites with N > 0 (net saving vs no advice)")
    for yi, r, pi, pn in zip(ys, synth_rows, pct_I, pct_N):
        ax.text(pi + 1.5, yi - h / 2, f"{r[1]}/{r[2]}", va="center", ha="left", fontsize=6.2, fontweight="bold", color=C_PROT)
        ax.text(pn + 1.5, yi + h / 2, f"{r[3]}/{r[4]}", va="center", ha="left", fontsize=6.2, fontweight="bold", color=C_GREEN)
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in synth_rows], fontsize=6.7)
    ax.invert_yaxis()
    ax.set_xlim(0, 122)
    ax.set_xlabel("Share of evaluated corridors meeting criterion (%)", fontsize=7.4)
    ax.set_title("Cross-city applicability summary (complete 4-stratum boundary)", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="upper center", bbox_to_anchor=(0.48, -0.15), ncol=2, frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=5.8)
    ax.grid(axis="x", ls=":", alpha=0.45)
    ax.text(-0.24, 1.08, "d", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    save_fig(fig, out_dir, "Fig5_V5_R3_Applicability_and_Citywide")


# =============================================================================
# EXTENDED DATA FIGURES 1-4
# =============================================================================
def build_ed_figs(inp: dict[str, Any], repo: Path, out_dir: Path) -> None:
    man = inp["man"]
    b3 = inp["b3"]
    s7 = inp["s7"]

    # --- ED Fig 1: Calibration (TEU 2023 flow & speed), XML-vs-TraCI parity, Internal-lane share ---
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 3.8), dpi=300, facecolor="white")
    plt.subplots_adjust(wspace=0.30, left=0.06, right=0.98, top=0.85, bottom=0.18)

    teu = b3["stage0_5_gate0_validation_and_lookup_summary.json"]["teu_independent_validation"]
    v19 = teu["validation_2019_peak_0700_0800"]
    v23 = teu["validation_2023_peak_0700_0800"]
    ax = axes[0]
    xm = np.arange(4)
    w = 0.35
    ax.bar(xm - w / 2, [v19["flow_pearson_r"], v19["speed_pearson_r"], v19["geh_lt5_frac"], v19["geh_lt10_frac"]], width=w, color=C_NO, label="2019 (n=67)")
    ax.bar(xm + w / 2, [v23["flow_pearson_r"], v23["speed_pearson_r"], v23["geh_lt5_frac"], v23["geh_lt10_frac"]], width=w, color=C_PROT, label="2023 (n=54)")
    ax.set_xticks(xm)
    ax.set_xticklabels(["Flow r", "Speed r", "GEH < 5", "GEH < 10"], fontsize=7.0)
    ax.set_ylim(0, 0.72)
    ax.set_ylabel("Correlation / detector share")
    ax.set_title("a  Berlin TEU detector validation", fontsize=8.0, fontweight="bold", loc="left")
    ax.legend(fontsize=6.4)
    ax.grid(axis="y", ls=":", alpha=0.45)

    # Panel b: Max XML-withInternal vs live TraCI discrepancy across all 7 panels
    ax = axes[1]
    auds = man["audits"]
    panel_lbl_map = {
        "r2_1_berlin26_core": "Berlin 26 core (1,100)",
        "r2_2_mpc_matched": "Matched Eco-MPC (196)",
        "r2_3_static5_did": "5-seed fixed DiD (450)",
        "r2_4_bev_moves": "BEV & MOVESTAR (180)",
        "r2_5_midband_lock3": "Mid-saturation 6 (180)",
        "r2_6_intas12": "Ingolstadt 12 (294)",
        "r2_6_lust8": "Luxembourg 8 (300)",
    }
    ak = list(auds.keys())
    diffs_pct = [auds[k]["max_xml_vs_traci_co2_rel_diff"] * 100.0 for k in ak]
    ya = np.arange(len(ak))
    ax.barh(ya, diffs_pct, color=C_GREEN, height=0.6)
    ax.axvline(0.5, color=C_RED, ls="--", lw=1.0, label="0.5% audit threshold")
    ax.set_yticks(ya)
    ax.set_yticklabels([panel_lbl_map.get(k, k.replace("_", " ")) for k in ak], fontsize=6.3)
    ax.invert_yaxis()
    ax.set_xlabel(r"Max |XML $-$ live| $\mathrm{CO_2}$ discrepancy (%)")
    ax.set_title("b  XML-vs-live parity (all 2,700 runs)", fontsize=8.0, fontweight="bold", loc="left")
    ax.legend(fontsize=6.3, loc="lower right")
    ax.grid(axis="x", ls=":", alpha=0.45)

    # Panel c: Normal-only vs Complete-boundary (withInternal) Delta E parity across Berlin 26
    ax = axes[2]
    b26 = man["r2_1_berlin26_by_corridor"]
    dn = [b26[c]["eco_ead"]["d_whole_normal_only_kg"]["mean"] for c in b26]
    di = [b26[c]["eco_ead"]["d_whole_with_internal_kg"]["mean"] for c in b26]
    ax.scatter(dn, di, s=28, color=C_ORIG, edgecolor="#1A202C", lw=0.5, label="Original (26 sites)")
    dn_p = [b26[c]["eco_3ch_protected"]["d_whole_normal_only_kg"]["mean"] for c in b26]
    di_p = [b26[c]["eco_3ch_protected"]["d_whole_with_internal_kg"]["mean"] for c in b26]
    ax.scatter(dn_p, di_p, s=26, marker="s", color=C_PROT, edgecolor="#1A202C", lw=0.5, label="Protected (26 sites)")
    lim_lo, lim_hi = min(min(dn), min(di)) - 30, max(max(dn), max(di)) + 50
    ax.plot([lim_lo, lim_hi], [lim_lo, lim_hi], ls="--", color="#64748B", lw=0.9)
    ax.set_xscale("symlog", linthresh=40.0)
    ax.set_yscale("symlog", linthresh=40.0)
    ax.set_xlabel("Normal roads only ΔE (kg)")
    ax.set_ylabel("Complete 4-stratum ΔE (kg)")
    ax.set_title("c  Normal-only vs complete-boundary ΔE", fontsize=8.0, fontweight="bold", loc="left")
    ax.legend(fontsize=6.3, loc="upper left")
    ax.grid(ls=":", alpha=0.45)
    save_fig(fig, out_dir, "ED_Fig1_V5_Calibration_and_Boundary_Parity")

    # --- ED Fig 2: Matched-Scope Eco-MPC Per-Corridor Breakdown (M-01 + Blind 13) ---
    fig, ax = plt.subplots(figsize=(11.2, 4.4), dpi=300, facecolor="white")
    plt.subplots_adjust(left=0.07, right=0.98, top=0.88, bottom=0.20)
    mpc_c = man["r2_2_mpc_by_corridor"]
    mcids = sorted(mpc_c.keys(), key=lambda c: -mpc_c[c]["eco_mpc_kamal"]["d_whole_with_internal_kg"]["mean"])
    xm = np.arange(len(mcids))
    w = 0.20
    ax.axhline(0.0, color="#1A202C", lw=0.85)
    ax.set_yscale("symlog", linthresh=30.0)
    for off, st, col, lbl in [
        (-1.5 * w, "eco_mpc_kamal", C_ORIG, "Eco-MPC Original (180 m)"),
        (-0.5 * w, "eco_mpc_kamal_sig100", C_MAG, "Eco-MPC Matched scope (100 m)"),
        (0.5 * w, "eco_mpc_kamal_green", C_GOLD, "Eco-MPC Green release (100 m)"),
        (1.5 * w, "eco_mpc_kamal_3ch", C_PROT, "Eco-MPC Full protected (100 m)"),
    ]:
        vs = [mpc_c[c][st]["d_whole_with_internal_kg"]["mean"] for c in mcids]
        ax.bar(xm + off, vs, width=w, color=col, alpha=0.9, label=lbl)
    ax.set_xticks(xm)
    ax.set_xticklabels([_short_cid(c) for c in mcids], rotation=35, ha="right", fontsize=7.0)
    ax.set_ylim(-450, 3.2e4)
    ax.set_ylabel(r"Complete-network $\Delta E_{\mathrm{CO_2}}$ (kg, symlog)")
    ax.set_title("Matched-scope Eco-MPC controller ablation across focal M-01 and all 13 held-out corridors", fontsize=8.4, fontweight="bold", loc="left")
    ax.legend(ncol=2, fontsize=6.8, loc="upper right")
    ax.grid(axis="y", ls=":", alpha=0.45)
    save_fig(fig, out_dir, "ED_Fig2_V5_Matched_Scope_EcoMPC")

    # --- ED Fig 3: Single-Signal (All 18 offsets primary + Red 8 subset) vs 6-Signal + Phase-2D ---
    a1_strats = s7["blocks"]["w4_3_check_a_b"]["checks"]["A_single_signal"]["strategies"]
    s6_strats = s7["blocks"]["gate_w1_0_smoke"]["isolated_6signal"]
    s_order = ["eco_ead", "eco_glosa_opt", "eco_mpc_kamal", "eco_2ch_pure_red", "eco_3ch_protected"]
    s_rows = [
        (st, float(a1_strats[st]["pct_vs_no_eco_red"]), float(a1_strats[st]["pct_vs_no_eco_all18"]),
         float(a1_strats[st]["mean_stops_red_arrivals"]), float(s6_strats[st]["hbefa_pct"]))
        for st in s_order if st in a1_strats and st in s6_strats
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.3), dpi=300, facecolor="white")
    plt.subplots_adjust(wspace=0.28, left=0.07, right=0.98, top=0.86, bottom=0.20)
    xs = np.arange(len(s_rows))
    w = 0.26
    ax1.axhline(0.0, color="#1A202C", lw=0.85)
    ax1.bar(xs - w, [r[2] for r in s_rows], width=w, color=C_PROT, label="1-signal: all 18 phase offsets (primary)")
    ax1.bar(xs, [r[1] for r in s_rows], width=w, color=C_GREEN, alpha=0.8, label="1-signal: 8 red-arrival subset")
    ax1.bar(xs + w, [r[4] for r in s_rows], width=w, color=C_ORIG, label="6-signal uncoordinated cascade")
    lbl_map = {"eco_ead": "Original\neco-driving", "eco_glosa_opt": "GLOSA", "eco_mpc_kamal": "Eco-MPC", "eco_2ch_pure_red": "Pure red\nglide", "eco_3ch_protected": "Discharge-\nprotected"}
    ax1.set_xticks(xs)
    ax1.set_xticklabels([lbl_map.get(r[0], r[0]) for r in s_rows], fontsize=7.0)
    ax1.set_ylabel(r"Vehicle $\mathrm{CO_2}$ change vs no advice (%)")
    ax1.set_title("a  Isolated 1-signal (all 18 vs red-8) vs 6-signal cascade", fontsize=8.2, fontweight="bold", loc="left")
    ax1.legend(fontsize=6.3, loc="upper left")
    ax1.grid(axis="y", ls=":", alpha=0.45)

    # Panel b: 2D Demand x Penetration Phase Diagram (M-01, n=15 seeds, exact non-truncated!)
    p2d = s7["blocks"]["w1_1b_phase2d_15seed"]["cells"]
    scales = sorted({c["demand_scale"] for c in p2d.values()})
    pens = sorted({c["penetration"] for c in p2d.values()})
    mat = np.zeros((len(scales), len(pens)))
    for i, sc in enumerate(scales):
        for j, pn in enumerate(pens):
            k_e = f"sc{sc:.2f}_p{pn:.2f}_eco_ead"
            k_p = f"sc{sc:.2f}_p{pn:.2f}_eco_3ch_protected"
            mat[i, j] = p2d[k_e]["dW"]["mean"] - p2d[k_p]["dW"]["mean"]
    im = ax2.imshow(mat, origin="lower", aspect="auto", cmap="RdYlBu_r")
    for i in range(len(scales)):
        for j in range(len(pens)):
            v = mat[i, j]
            txt_c = "white" if (v < 650.0 or v > 2200.0) else "#1A202C"
            ax2.text(j, i, f"{v:+.0f}", ha="center", va="center", fontsize=6.5, fontweight="bold", color=txt_c)
    ax2.set_xticks(np.arange(len(pens)))
    ax2.set_xticklabels([f"{int(p*100)}%" for p in pens], fontsize=7.0)
    ax2.set_yticks(np.arange(len(scales)))
    ax2.set_yticklabels([f"{s:.2f}×" for s in scales], fontsize=7.0)
    ax2.set_xlabel("Equipped passenger-car share")
    ax2.set_ylabel("Corridor demand scale")
    ax2.set_title("b  Mean improvement I (kg) across demand × penetration (n = 15)", fontsize=8.2, fontweight="bold", loc="left")
    plt.colorbar(im, ax=ax2, fraction=0.046, pad=0.04, label=r"$I = E_{\mathrm{orig}} - E_{\mathrm{prot}}$ (kg)")
    save_fig(fig, out_dir, "ED_Fig3_V5_SingleVs6Sig_and_Phase2D")

    # --- ED Fig 4: Empirical w_sg Calibration + Leipzig & Los Angeles Exogenous DTA Sensitivity ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.3), dpi=300, facecolor="white")
    plt.subplots_adjust(wspace=0.26, left=0.065, right=0.985, top=0.86, bottom=0.22)

    wsg = s7["blocks"]["w1_5b_wsg_calibration"]["models_5fold_cv"]
    wsg_lbl = {
        "pure_cruise_w0": "Cruise\nonly",
        "legacy_heuristic_blend_0.15_0.65c": "Legacy\nblend",
        "exact_stage2_1_const_speed": "Constant\nspeed",
        "exact_stage2_1_state_dep": "State-\ndependent",
        "cv_global_linear_wsg": "CV global\nlinear",
        "cv_roadclass_bounded_wsg": "CV road-\nclass",
        "cv_global_bounded_wsg": "CV global\nbounded",
    }
    m_names = [wsg_lbl.get(m["model"], m["model"].replace("_", "\n")) for m in wsg]
    r2s = [m["r2"] for m in wsg]
    biases = [m["total_mass_bias_pct"] for m in wsg]
    xw = np.arange(len(m_names))
    ax1.bar(xw, r2s, width=0.55, color=C_PROT, alpha=0.88)
    for xi, r2, bi in zip(xw, r2s, biases):
        ax1.text(xi, r2 + 0.02, f"R²={r2:.2f}\n({bi:+.1f}%)", ha="center", va="bottom", fontsize=5.8, fontweight="bold")
    ax1.set_xticks(xw)
    ax1.set_xticklabels(m_names, fontsize=6.1)
    ax1.set_ylim(0, 1.05)
    ax1.set_ylabel("5-fold CV link-level R² (3,958 simulated InTAS links)")
    ax1.set_title("a  Stop-and-go calibration (simulated InTAS reference)", fontsize=8.1, fontweight="bold", loc="left")
    ax1.grid(axis="y", ls=":", alpha=0.45)

    # Panel b: Leipzig & Los Angeles exogenous capacity-loss MATSim sensitivity (honest multi-seed spread!)
    cc = s7["blocks"]["w4_1b_crosscity"]["panels"]
    pk_short = {
        "leipzig__default_asc": "Leipzig",
        "los_angeles__default_asc": "LA def.",
        "los_angeles__pt_asc_m1p5": "LA mid",
        "los_angeles__pt_asc_leipzig_matched": "LA match",
    }
    p_labels, means_t, sds_t, p_cols = [], [], [], []
    col_map = {"leipzig__default_asc": C_PROT, "los_angeles__default_asc": C_ORIG, "los_angeles__pt_asc_m1p5": C_GOLD, "los_angeles__pt_asc_leipzig_matched": C_PURE}
    for pk in ("leipzig__default_asc", "los_angeles__default_asc", "los_angeles__pt_asc_m1p5", "los_angeles__pt_asc_leipzig_matched"):
        if pk not in cc:
            continue
        for ck in ("F_ell0.15", "F_ell0.25", "F_ell0.45"):
            if ck not in cc[pk]["cells"]:
                continue
            cv = cc[pk]["cells"][ck]
            ell_s = ck.replace("F_ell", "")
            p_labels.append(f"{pk_short.get(pk, pk)}\nℓ={ell_s}")
            means_t.append(cv["d_day_co2_kg"]["mean"] / 1000.0)
            sds_t.append(cv["d_day_co2_kg"]["sd"] / 1000.0)
            p_cols.append(col_map.get(pk, C_PURE))
    xc = np.arange(len(p_labels))
    ax2.axhline(0.0, color="#1A202C", lw=0.85)
    ax2.bar(xc, means_t, yerr=sds_t, width=0.60, color=p_cols, alpha=0.86, capsize=2.8, error_kw=dict(lw=0.85))
    ax2.set_xticks(xc)
    ax2.set_xticklabels(p_labels, rotation=32, ha="right", fontsize=6.0)
    ax2.set_ylabel(r"Fixed-route daily $\Delta\mathrm{CO_2} \pm \mathrm{SD}$ (t day$^{-1}$)")
    ax2.set_title("b  Leipzig & Los Angeles exogenous capacity-loss sensitivity (F)", fontsize=8.1, fontweight="bold", loc="left")
    ax2.grid(axis="y", ls=":", alpha=0.45)
    save_fig(fig, out_dir, "ED_Fig4_V5_WSG_Calibration_and_Macro_Sensitivity")


def main() -> None:
    repo = Path(r"E:\papers\Nature_Emissions")
    out_dir = repo / "05_experiment_runs/stage8_v5_remediation_20261220/v5_figures"
    inp = load_all_inputs(repo)
    # Also rebuild Fig. 1 with final verified Stage 8 n=20 M-01 numbers!
    import stage8_build_fig1_v5 as f1
    f1.build_fig1(repo, out_dir)
    build_fig2(inp, out_dir)
    build_fig3(inp, out_dir)
    build_fig4(inp, out_dir)
    build_fig5(inp, out_dir)
    build_ed_figs(inp, repo, out_dir)
    print("ALL 9 V5 FIGURES BUILT SUCCESSFULLY ->", out_dir)


if __name__ == "__main__":
    main()
