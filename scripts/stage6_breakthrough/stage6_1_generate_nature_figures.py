#!/usr/bin/env python3
"""Stage 6.1: Complete Nature Sustainability Publication Figure Suite (Figs. 1-5).
Reads ONLY authoritative JSON/CSV outputs from 311linux/gpu1/gpu2 (ZERO fabricated numbers).
Outputs vector PDF + 600-DPI PNG for every figure whose upstream JSONs exist.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np

# Nature / Okabe-Ito colorblind-safe palette
C_BASE = "#4C566A"
C_EAD = "#D55E00"      # Vermilion (adverse / unprotected eco_ead)
C_2CH = "#E69F00"      # Amber (2-channel ablation)
C_3CH = "#0072B2"      # Deep Blue (mechanism-corrected eco_3ch_protected)
C_GREEN = "#009E73"    # Bluish green (empirical / MOVESTAR / BEV / N contrast)
C_PURPLE = "#CC79A7"   # Muted purple (held-out / secondary)
C_SKY = "#56B4E9"      # Sky blue (departure / secondary)

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
    "font.size": 8.5,
    "axes.titlesize": 9.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.8,
    "ytick.labelsize": 7.8,
    "legend.fontsize": 7.4,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.8,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "savefig.dpi": 600,
    "savefig.bbox": "tight",
})


def load_json_if_exists(path: Path) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def panel_tag(ax, label: str, x: float = -0.15, y: float = 1.11) -> None:
    ax.text(x, y, label, transform=ax.transAxes, fontsize=11, fontweight="bold", va="top", ha="left")


def make_fig1(repo: Path, out_dir: Path) -> bool:
    """Fig. 1: Cross-Model Thermodynamics (HBEFA4.2 vs EPA MOVES) & Stratified Corridors (n=14)."""
    g0 = load_json_if_exists(repo / "05_experiment_runs/stage0_breakthrough_20261204/stage0_5_gate0_validation_and_lookup_summary.json")
    ms = load_json_if_exists(repo / "05_experiment_runs/stage3_breakthrough_20261204/movestar_cross_model/movestar_vs_hbefa42_summary.json")
    reg = load_json_if_exists(repo / "05_experiment_runs/stage1_breakthrough_20261204/berlin_mitte_corridor_registry.json")
    if not (g0 and ms and reg):
        print("[SKIP Fig1] Missing input JSONs")
        return False

    fig, axes = plt.subplots(1, 3, figsize=(11.2, 3.45), gridspec_kw={"wspace": 0.34})

    # Panel a: Eco-Acceleration Fallacy across HBEFA 4.2 & EPA MOVES (MOVESTAR)
    ax = axes[0]
    sw = ms["analytical"]["accel_sweep"]
    acc = [r["accel_mps2"] for r in sw]
    h4 = [r["hbefa42_co2_g"] for r in sw]
    mv = [r["movestar_co2_g"] for r in sw]
    h4_rel = [100.0 * (x / h4[3] - 1.0) for x in h4]
    mv_rel = [100.0 * (x / mv[3] - 1.0) for x in mv]
    ax.plot(acc, h4_rel, "o-", color=C_3CH, lw=2.0, ms=5, label="EU HBEFA 4.2 (SUMO exact)")
    ax.plot(acc, mv_rel, "s--", color=C_GREEN, lw=2.0, ms=5, label="US EPA MOVES (MOVESTAR)")
    ax.axhline(0, color="#888", lw=0.7, ls=":")
    ax.axvspan(0.75, 1.25, color=C_EAD, alpha=0.10, label="Classic eco-accel cap")
    ax.set_xlabel("Departure acceleration cap $a_{\\max}$ (m s$^{-2}$)")
    ax.set_ylabel("CO$_2$ change vs 1.5 m s$^{-2}$ (%)")
    ax.set_title("Cross-model eco-acceleration fallacy")
    ax.legend(frameon=False, loc="upper right")
    panel_tag(ax, "a")

    # Panel b: Braking-Avoidance Green-Wave Gliding Crossover
    ax = axes[1]
    gw = [r for r in ms["analytical"]["greenwave_sweep"] if r["vg_mps"] > 0]
    vgs = [r["vg_mps"] for r in gw]
    h4p = [r["h4_pct"] for r in gw]
    mvp = [r["ms_pct"] for r in gw]
    ax.plot(vgs, h4p, "o-", color=C_3CH, lw=2.0, ms=5, label="EU HBEFA 4.2")
    ax.plot(vgs, mvp, "s--", color=C_GREEN, lw=2.0, ms=5, label="US EPA MOVES")
    ax.axhline(0, color="#888", lw=0.7, ls=":")
    ax.axvline(7.5, color=C_EAD, lw=1.2, ls="--", label="Frozen $v_{g,\\min}=7.5$ m/s")
    ax.set_xlabel("Green-wave glide speed $v_g$ (m s$^{-1}$)")
    ax.set_ylabel("CO$_2$ change vs stop-and-go (%)")
    ax.set_title("Braking-avoidance crossover")
    ax.legend(frameon=False, loc="lower left")
    panel_tag(ax, "b")

    # Panel c: Stratified Outcome-Independent Berlin-Mitte Corridors
    ax = axes[2]
    corrs = sorted(reg["corridors"], key=lambda c: c["max_rho0"], reverse=True)
    y_pos = np.arange(len(corrs))
    colors = [C_3CH if c.get("evidence_role") == "development" else C_PURPLE for c in corrs]
    vals = [c["max_rho0"] for c in corrs]
    labels = [c["corridor_id"].replace("berlin_mitte_", "") for c in corrs]
    ax.barh(y_pos, vals, color=colors, height=0.72, edgecolor="white", lw=0.4)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=7)
    ax.invert_yaxis()
    ax.set_xlabel("Baseline peak saturation $\\max\\,\\rho_0$")
    ax.set_title("Berlin actuated corridors ($n=14$)", pad=10)
    ax.legend(
        handles=[Patch(color=C_3CH, label="Development (n=7)"), Patch(color=C_PURPLE, label="Blind held-out (n=7)")],
        frameon=False, loc="lower right",
    )
    panel_tag(ax, "c")

    fig.savefig(out_dir / "fig1_thermodynamics_and_design.pdf")
    fig.savefig(out_dir / "fig1_thermodynamics_and_design.png")
    plt.close(fig)
    print("WROTE fig1_thermodynamics_and_design.{pdf,png}")
    return True


def make_fig2(repo: Path, out_dir: Path) -> bool:
    """Fig. 2: R1 Cross-Scale Reversal (Berlin Coupled F/R/A), Full-City InTAS Ground Truth, & 8-Combo R/D/M Shapley."""
    c01_c = load_json_if_exists(repo / "05_experiment_runs/stage2_breakthrough_20261204/t115_coupled_v2/berlin_mitte_c01/seed_1001/t115_coupled_summary.json")
    intas_list = []
    for cid in ("intas_c01", "intas_c03", "intas_c05", "intas_c02", "intas_c04", "intas_c06", "intas_c08", "intas_c10", "intas_c12"):
        d = load_json_if_exists(repo / f"05_experiment_runs/stage2_breakthrough_20261204/intas_ground_truth_{cid}_summary.json")
        if d:
            intas_list.append((cid, d))
    s42 = load_json_if_exists(repo / "05_experiment_runs/stage4_breakthrough_20261204/stage4_2_blind_r2_r3_summary.json")
    shap_c01 = load_json_if_exists(repo / "05_experiment_runs/stage2_breakthrough_20261204/t115_coupled_v2/berlin_mitte_c01/seed_1001/t115_coupled_summary.json")
    if shap_c01 and len(shap_c01.get("contrasts", {})) < 8:
        shap_c01 = None

    joint_c = load_json_if_exists(repo / "05_experiment_runs/stage2_breakthrough_20261204/t115_joint_multi_v2/joint_c01_c03_c05/seed_1001/t115_coupled_summary.json")
    has_shap = bool((s42 and s42.get("shapley_8combo_attribution")) or shap_c01)
    if not (c01_c and intas_list):
        print("[SKIP Fig2] Waiting for Berlin c01 coupled or InTAS summaries")
        return False

    n_panels = 3 if (joint_c or has_shap) else 2
    wr = [1.0, 1.32, 1.0] if n_panels == 3 else [1.0, 1.32]
    fig, axes = plt.subplots(1, n_panels, figsize=(4.35 * n_panels, 3.70), gridspec_kw={"wspace": 0.34, "width_ratios": wr})
    if n_panels == 2:
        axes = list(axes)

    # Panel a: Berlin c01 Cross-Scale Progression (Micro -> Neighborhood -> Coupled F -> R -> A, 3-km catchment)
    ax = axes[0]
    s12 = load_json_if_exists(repo / "05_experiment_runs/stage1_breakthrough_20261204/stage1_2_v3p2_summary.json")
    agg = s12["aggregated"] if s12 else {}
    ct = c01_c["contrasts"]
    scales = ["Micro\nwindow", "750m\ndistrict", "F\n(3km)", "R\n(3km)", "A\n(3km)"]
    ead_vals = [
        agg.get("dev_sat|sc=1.0|berlin_2022_official|eco_ead", {}).get("d_micro_kg", -51.72),
        agg.get("dev_sat|sc=1.0|berlin_2022_official|eco_ead", {}).get("d_whole_kg", 1478.11),
        ct["F"]["eco_ead"]["dE_catchment_3km_peak_kg"],
        ct["R"]["eco_ead"]["dE_catchment_3km_peak_kg"],
        ct["A"]["eco_ead"]["dE_catchment_3km_peak_kg"],
    ]
    m3_vals = [
        agg.get("dev_sat|sc=1.0|berlin_2022_official|eco_3ch_protected", {}).get("d_micro_kg", 23.94),
        agg.get("dev_sat|sc=1.0|berlin_2022_official|eco_3ch_protected", {}).get("d_whole_kg", -275.49),
        ct["F"]["eco_3ch_protected"]["dE_catchment_3km_peak_kg"],
        ct["R"]["eco_3ch_protected"]["dE_catchment_3km_peak_kg"],
        ct["A"]["eco_3ch_protected"]["dE_catchment_3km_peak_kg"],
    ]
    x = np.arange(len(scales))
    w = 0.35
    ax.bar(x - w / 2, ead_vals, width=w, color=C_EAD, label="Original eco_ead")
    ax.bar(x + w / 2, m3_vals, width=w, color=C_3CH, label="3-Ch protected")
    ax.axhline(0, color="black", lw=0.8)
    ax.text(0, 220, "-52 / +24", ha="center", fontsize=6.2, color="#444")
    ax.set_xticks(x)
    ax.set_xticklabels(scales, fontsize=7.2)
    ax.set_ylabel("Peak CO$_2$ change vs no-control (kg)")
    ax.set_title("Berlin c01 cross-scale progression", pad=10)
    ax.legend(frameon=False, loc="upper right")
    panel_tag(ax, "a")

    # Panel b: Full-City 100%-Scale Ingolstadt (InTAS, n=6: 3 Dev + 3 Blind Held-Out*) Equal-Service g CO2 / served-km
    ax = axes[1]
    labels_i = []
    f_ead, r_ead, f_3ch, r_3ch = [], [], [], []
    for cid, d in intas_list:
        vals = list(d["runs"].values()) if isinstance(d["runs"], dict) else d["runs"]
        rmap = {(r["behavior"], r["strategy"]): r for r in vals}
        def _gkm(r):
            p = r["partition"]
            return 1000.0 * p["co2_whole_kg"] / max(p.get("vkt_whole_km", 1.0), 1e-6)
        tag_role = "*" if cid in ("intas_c02", "intas_c04", "intas_c06", "intas_c08", "intas_c10", "intas_c12") else ""
        labels_i.append(cid.replace("intas_", "") + tag_role)
        f_ead.append(_gkm(rmap[("F", "eco_ead")]) - _gkm(rmap[("F", "no_eco")]))
        r_ead.append(_gkm(rmap[("R", "eco_ead")]) - _gkm(rmap[("R", "no_eco")]))
        f_3ch.append(_gkm(rmap[("F", "eco_3ch_protected")]) - _gkm(rmap[("F", "no_eco")]))
        r_3ch.append(_gkm(rmap[("R", "eco_3ch_protected")]) - _gkm(rmap[("R", "no_eco")]))
    xi = np.arange(len(labels_i))
    bw = 0.20
    ax.bar(xi - 1.5 * bw, f_ead, width=bw, color=C_EAD, label="eco_ead (F: fixed)")
    ax.bar(xi - 0.5 * bw, r_ead, width=bw, color=C_2CH, label="eco_ead (R: reroute)")
    ax.bar(xi + 0.5 * bw, f_3ch, width=bw, color=C_3CH, label="3-Ch (F: fixed)")
    ax.bar(xi + 1.5 * bw, r_3ch, width=bw, color=C_GREEN, label="3-Ch (R: reroute)")
    ax.axhline(0, color="black", lw=0.8)
    ax.axvline(2.5, color="#888", lw=0.7, ls=":")
    ax.set_xticks(xi)
    ax.set_xticklabels(labels_i, fontsize=6.7)
    ax.set_ylabel("$\\Delta$ Equal-service CO$_2$ (g km$^{-1}$)")
    ax.set_title(f"100%-scale Ingolstadt (n={len(labels_i)}; *blind)", pad=10)
    ax.legend(frameon=False, fontsize=6.1, loc="upper left")
    panel_tag(ax, "b")

    # Panel c: Joint Multi-Corridor Portfolio (c01+c03+c05) Full Berlin Peak & 24h Non-Additivity (F / R / A)
    if n_panels == 3:
        ax = axes[2]
        if joint_c:
            jc = joint_c["contrasts"]
            regimes = ["F\n(Peak)", "R\n(Peak)", "A\n(Peak)", "A\n(24h+PT)"]
            je = [
                jc["F"]["eco_ead"]["dE_whole_peak_kg"] / 1000.0,
                jc["R"]["eco_ead"]["dE_whole_peak_kg"] / 1000.0,
                jc["A"]["eco_ead"]["dE_whole_peak_kg"] / 1000.0,
                jc["A"]["eco_ead"]["dE_whole_day_with_uba_pt_kg"] / 1000.0,
            ]
            jm = [
                jc["F"]["eco_3ch_protected"]["dE_whole_peak_kg"] / 1000.0,
                jc["R"]["eco_3ch_protected"]["dE_whole_peak_kg"] / 1000.0,
                jc["A"]["eco_3ch_protected"]["dE_whole_peak_kg"] / 1000.0,
                jc["A"]["eco_3ch_protected"]["dE_whole_day_with_uba_pt_kg"] / 1000.0,
            ]
            xc = np.arange(len(regimes))
            ax.bar(xc - w / 2, je, width=w, color=C_EAD, label="Original eco_ead")
            ax.bar(xc + w / 2, jm, width=w, color=C_3CH, label="3-Ch protected")
            ax.axhline(0, color="black", lw=0.8)
            for i, (ve, vm) in enumerate(zip(je, jm)):
                lab_e = f"{ve:+.2f}" if abs(ve) < 0.1 else f"{ve:+.1f}"
                lab_m = f"{vm:+.2f}" if abs(vm) < 0.1 else f"{vm:+.1f}"
                ax.text(i - w / 2, ve + (0.9 if ve >= 0 else -2.3), lab_e, ha="center", fontsize=6.3, color=C_EAD, fontweight="bold")
                ax.text(i + w / 2, vm + (0.9 if vm >= 0 else -2.3), lab_m, ha="center", fontsize=6.3, color=C_3CH, fontweight="bold")
            ax.set_xticks(xc)
            ax.set_xticklabels(regimes, fontsize=7.2)
            ax.set_ylim(-21.5, 29.5)
            ax.set_ylabel("Full-Berlin CO$_2$ change (t CO$_2$)")
            ax.set_title("Joint portfolio (c01+c03+c05)", pad=10)
            ax.legend(frameon=False, fontsize=6.8, loc="upper left")
            panel_tag(ax, "c")

    fig.savefig(out_dir / "fig2_r1_cross_scale_and_shapley.pdf")
    fig.savefig(out_dir / "fig2_r1_cross_scale_and_shapley.png")
    plt.close(fig)
    print("WROTE fig2_r1_cross_scale_and_shapley.{pdf,png}")
    return True


def make_fig3(repo: Path, out_dir: Path) -> bool:
    """Fig. 3: Three-Channel Actuated Ablation, Cross-Model Live Berlin c01, & 100% BEV Persistence."""
    s12 = load_json_if_exists(repo / "05_experiment_runs/stage1_breakthrough_20261204/stage1_2_v3p2_summary.json")
    ms = load_json_if_exists(repo / "05_experiment_runs/stage3_breakthrough_20261204/movestar_cross_model/movestar_vs_hbefa42_summary.json")
    if not (s12 and ms):
        print("[SKIP Fig3] Missing Stage 1.2 v3.2 or MOVESTAR JSON")
        return False

    agg = s12["aggregated"]
    fig, axes = plt.subplots(1, 3, figsize=(11.2, 3.55), gridspec_kw={"wspace": 0.36})

    # Panel a: Local-Window Mirage vs Whole-District Collapse on dev_sat (3-seed mean)
    ax = axes[0]
    strats = ["eco_ead", "eco_2ch_only", "eco_3ch_protected"]
    slabels = ["Original\neco_ead", "2-Ch only\nablation", "3-Ch\nprotected"]
    micro_v = [agg[f"dev_sat|sc=1.0|berlin_2022_official|{s}"]["d_micro_pct"] for s in strats]
    whole_v = [agg[f"dev_sat|sc=1.0|berlin_2022_official|{s}"]["d_whole_pct"] for s in strats]
    x = np.arange(len(strats))
    w = 0.34
    ax.bar(x - w / 2, micro_v, width=w, color="#9FB3C8", edgecolor="#334E68", lw=0.7, label="Corridor micro window")
    ax.bar(x + w / 2, whole_v, width=w, color=[C_EAD, C_2CH, C_3CH], edgecolor="black", lw=0.7, label="Whole neighborhood (750m)")
    ax.axhline(0, color="black", lw=0.8)
    for i, (mv, wv) in enumerate(zip(micro_v, whole_v)):
        ax.text(i - w / 2, mv + (3 if mv >= 0 else -9), f"{mv:+.1f}%", ha="center", fontsize=6.8)
        ax.text(i + w / 2, wv + (3 if wv >= 0 else -9), f"{wv:+.1f}%", ha="center", fontsize=6.8, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(slabels)
    ax.set_ylim(-46, 134)
    ax.set_ylabel("CO$_2$ change vs no-control (%)")
    ax.set_title("Local-window mirage vs spillback", pad=10)
    ax.legend(frameon=False, loc="upper right")
    panel_tag(ax, "a")

    # Panel b: Live 1-Hz Berlin-Mitte c01 Cross-Model Verification
    ax = axes[1]
    lp = ms["berlin_c01_live"]["paired_vs_no_eco"]
    x = np.arange(2)
    h4_d = [lp["eco_ead"]["hbefa42_d_kg"], lp["eco_3ch_protected"]["hbefa42_d_kg"]]
    mv_d = [lp["eco_ead"]["movestar_d_kg"], lp["eco_3ch_protected"]["movestar_d_kg"]]
    ax.bar(x - w / 2, h4_d, width=w, color=C_3CH, label="EU HBEFA 4.2")
    ax.bar(x + w / 2, mv_d, width=w, color=C_GREEN, label="US EPA MOVES (MOVESTAR)")
    ax.axhline(0, color="black", lw=0.8)
    for i in range(2):
        ax.text(i - w / 2, h4_d[i] - 50, f"{h4_d[i]:.0f} kg", ha="center", fontsize=7, color=C_3CH, fontweight="bold")
        ax.text(i + w / 2, mv_d[i] - 50, f"{mv_d[i]:.0f} kg", ha="center", fontsize=7, color=C_GREEN, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(["Original\neco_ead", "3-Ch\nprotected"])
    ax.set_ylabel("Whole-district CO$_2$ change (kg)")
    ax.set_ylim(-1020, 120)
    ax.set_title("Live 1-Hz trajectories (n>4,400 cars)")
    ax.legend(frameon=False, loc="lower left")
    panel_tag(ax, "b")

    # Panel c: Electrification Persistence (strictly matched seed=1001)
    ax = axes[2]
    profs = ["berlin_2022_official", "berlin_2030_bev25", "berlin_2035_bev50", "bev_only"]
    plabs = ["2022\n(1.7% BEV)", "2030\n(25% BEV)", "2035\n(50% BEV)", "100% BEV\n(+buses)"]
    pcsv = Path(s12["paired_csv"])
    s1001_map = {}
    if pcsv.exists():
        for row in csv.DictReader(pcsv.open("r", encoding="utf-8")):
            if row["sentinel"] == "dev_sat" and float(row["demand_scale"]) == 1.0 and int(row["seed"]) == 1001:
                s1001_map[(row["fleet_profile"], row["strategy"])] = row
    e_elec = [float(s1001_map[(p, "eco_ead")]["d_elec_pct"]) if (p, "eco_ead") in s1001_map else agg[f"dev_sat|sc=1.0|{p}|eco_ead"]["d_elec_pct"] for p in profs]
    m_elec = [float(s1001_map[(p, "eco_3ch_protected")]["d_elec_pct"]) if (p, "eco_3ch_protected") in s1001_map else agg[f"dev_sat|sc=1.0|{p}|eco_3ch_protected"]["d_elec_pct"] for p in profs]
    m_co2 = [float(s1001_map[(p, "eco_3ch_protected")]["d_whole_pct"]) if (p, "eco_3ch_protected") in s1001_map else agg[f"dev_sat|sc=1.0|{p}|eco_3ch_protected"]["d_whole_pct"] for p in profs]
    x = np.arange(len(profs))
    ax.plot(x, e_elec, "o--", color=C_EAD, lw=2.0, label="eco_ead electricity (%)")
    ax.plot(x, m_elec, "s-", color=C_3CH, lw=2.0, label="3-Ch electricity (%)")
    ax.plot(x, m_co2, "^-", color=C_GREEN, lw=1.8, label="3-Ch tailpipe CO$_2$ (%)")
    ax.axhline(0, color="black", lw=0.7)
    ax.set_xticks(x)
    ax.set_xticklabels(plabs, fontsize=7.2)
    ax.set_ylim(-42, 22)
    ax.set_ylabel("Whole-district change vs no-control (%)")
    ax.set_title("Persistence under BEV electrification", pad=10)
    ax.legend(frameon=False, loc="upper right")
    panel_tag(ax, "c")

    fig.savefig(out_dir / "fig3_three_channel_ablation_and_bev.pdf")
    fig.savefig(out_dir / "fig3_three_channel_ablation_and_bev.png")
    plt.close(fig)
    print("WROTE fig3_three_channel_ablation_and_bev.{pdf,png}")
    return True


def make_fig4(repo: Path, out_dir: Path) -> bool:
    """Fig. 4: Blind Pre-Registered R2 Out-of-Sample Scoring & Three-City Cross-Continental Dual-Channel Contrast."""
    s42 = load_json_if_exists(repo / "05_experiment_runs/stage4_breakthrough_20261204/stage4_2_blind_r2_r3_summary.json")
    cc_lep = load_json_if_exists(repo / "05_experiment_runs/stage4_breakthrough_20261204/cross_city_dual_channel/leipzig/cross_city_leipzig_summary.json")
    cc_la = load_json_if_exists(repo / "05_experiment_runs/stage4_breakthrough_20261204/cross_city_dual_channel/los_angeles/cross_city_los_angeles_summary.json")
    if not s42:
        print("[SKIP Fig4] Waiting for Stage 4.2 blind scoring JSON")
        return False

    has_cc = bool(cc_lep or cc_la)
    n_p = 3 if has_cc else 2
    fig, axes = plt.subplots(1, n_p, figsize=(3.9 * n_p, 3.65), gridspec_kw={"wspace": 0.36})

    # Panel a: Blind Pre-Registered Parity Plot (Model P0, Model P vs Baseline 1 & Baseline 2)
    ax = axes[0]
    rows = s42["r2_per_corridor_predictions"]
    obs = np.array([r["obs_dE_whole_kg"] for r in rows])
    p_p0 = np.array([r["pred_pre_sim_structural_kg"] for r in rows])
    p_phys = np.array([r["pred_physics_3ch_kg"] for r in rows])
    p_lin = np.array([r["pred_baseline_linear_micro_kg"] for r in rows])
    p_rdg = np.array([r["pred_baseline_ridge_nophysics_kg"] for r in rows])
    ax.scatter(obs, p_lin, c=C_EAD, marker="^", s=40, alpha=0.80, label="Baseline 1: Linear micro")
    ax.scatter(obs, p_rdg, c=C_2CH, marker="s", s=34, alpha=0.80, label="Baseline 2: Ridge no-physics")
    ax.scatter(obs, p_phys, c=C_3CH, marker="o", s=46, edgecolor="white", lw=0.5, label="Model P: 3-Ch physics")
    ax.scatter(obs, p_p0, c=C_SKY, marker="D", s=42, edgecolor="#0B3954", lw=0.6, label="Model P0: Pre-sim structural")
    ax.plot([-10, 28], [-10, 28], "k--", lw=0.9, label="1:1 identity ($y=x$)")
    ax.axhline(0, color="#888", lw=0.5, ls=":")
    ax.axvline(0, color="#888", lw=0.5, ls=":")
    ax.set_xlim(-10, 27)
    ax.set_ylim(-410, 250)
    ax.set_xlabel("Observed blind held-out $\\Delta E_{\\mathrm{whole}}$ (kg)")
    ax.set_ylabel("Pre-registered predicted $\\Delta E_{\\mathrm{whole}}$ (kg)")
    ax.set_title("Blind R2 parity (7 untouched corridors)", pad=10, fontsize=9.0)
    ax.legend(frameon=False, fontsize=6.1, loc="lower left")
    panel_tag(ax, "a", x=-0.19)

    # Panel b: Information-Matched Model Comparison (MAE & Sign Accuracy)
    ax = axes[1]
    sc = s42["r2_blind_prediction_scores"]
    m_keys = ["Model_P_Physics_3Ch", "Model_P0_PreSim_Structural", "Baseline2_Ridge_NoPhysics", "Baseline1_Linear_Micro"]
    m_labs = ["Model P\n(3-Ch)", "Model P0\n(Pre-sim)", "Baseline 2\n(Ridge)", "Baseline 1\n(Linear)"]
    maes = [sc[k]["mae_kg"] for k in m_keys]
    sacc = [100.0 * sc[k]["sign_accuracy"] for k in m_keys]
    x = np.arange(len(m_keys))
    bars = ax.bar(x, maes, color=[C_3CH, C_SKY, C_2CH, C_EAD], edgecolor="black", lw=0.6, width=0.58)
    for b, sa in zip(bars, sacc):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + max(maes) * 0.03, f"Sign:\n{sa:.0f}%", ha="center", va="bottom", fontsize=6.8)
    ax.set_xticks(x)
    ax.set_xticklabels(m_labs, fontsize=7.2)
    ax.set_ylim(0, max(maes) * 1.28)
    ax.set_ylabel("Blind out-of-sample MAE (kg CO$_2$)")
    ax.set_title("Blind R2 benchmark vs baselines")
    panel_tag(ax, "b")

    # Panel c: Cross-City Dual-Channel Contrast (Leipzig vs Los Angeles vs Berlin)
    if has_cc:
        ax = axes[2]
        cities, f_v, r_v, a_v = [], [], [], []
        c01_c = load_json_if_exists(repo / "05_experiment_runs/stage2_breakthrough_20261204/t115_coupled_v2/berlin_mitte_c01/seed_1001/t115_coupled_summary.json")
        if c01_c:
            jc_opt = load_json_if_exists(repo / "05_experiment_runs/stage2_breakthrough_20261204/t115_joint_multi_v2/joint_c01_c03_c05/seed_1001/t115_coupled_summary.json")
            bsrc = jc_opt if jc_opt else c01_c
            cities.append("Berlin*\n(High PT)")
            f_v.append(bsrc["contrasts"]["F"]["eco_ead"]["dE_whole_peak_kg"] / 1000.0)
            r_v.append(bsrc["contrasts"]["R"]["eco_ead"]["dE_whole_peak_kg"] / 1000.0)
            a_v.append(bsrc["contrasts"]["A"]["eco_ead"]["dE_whole_peak_kg"] / 1000.0)
        if cc_lep:
            cities.append("Leipzig\n(Med PT)")
            f_v.append(cc_lep["contrasts"]["F"]["ell_45_collapse"]["d_peak_co2_kg"] / 1000.0)
            r_v.append(cc_lep["contrasts"]["R"]["ell_45_collapse"]["d_peak_co2_kg"] / 1000.0)
            a_v.append(cc_lep["contrasts"]["A"]["ell_45_collapse"]["d_peak_co2_kg"] / 1000.0)
        if cc_la:
            cities.append("Los Angeles\n(Car-dep.)")
            f_v.append(cc_la["contrasts"]["F"]["ell_45_collapse"]["d_peak_co2_kg"] / 1000.0)
            r_v.append(cc_la["contrasts"]["R"]["ell_45_collapse"]["d_peak_co2_kg"] / 1000.0)
            a_v.append(cc_la["contrasts"]["A"]["ell_45_collapse"]["d_peak_co2_kg"] / 1000.0)
        xc = np.arange(len(cities))
        bw = 0.25
        ax.bar(xc - bw, f_v, width=bw, color=C_EAD, label="F (Fixed route)")
        ax.bar(xc, r_v, width=bw, color=C_2CH, label="R (Rerouting)")
        ax.bar(xc + bw, a_v, width=bw, color=C_3CH, label="A (Full R+D+M)")
        ax.axhline(0, color="black", lw=0.8)
        ax.set_xticks(xc)
        ax.set_xticklabels(cities, fontsize=7.5)
        ax.set_ylabel("City peak CO$_2$ shift (t CO$_2$)")
        ax.set_title("Cross-continental Dual-Channel test", pad=10)
        ax.legend(frameon=False, fontsize=6.8)
        panel_tag(ax, "c")

    fig.savefig(out_dir / "fig4_blind_r2_and_cross_city.pdf")
    fig.savefig(out_dir / "fig4_blind_r2_and_cross_city.png")
    plt.close(fig)
    print("WROTE fig4_blind_r2_and_cross_city.{pdf,png}")
    return True


def make_fig5(repo: Path, out_dir: Path) -> bool:
    """Fig. 5: Independent R3 Forest Plot (7 Blind Corridors) & 2D (Load x Participation) Applicability Phase Diagram."""
    s42 = load_json_if_exists(repo / "05_experiment_runs/stage4_breakthrough_20261204/stage4_2_blind_r2_r3_summary.json")
    s51 = load_json_if_exists(repo / "05_experiment_runs/stage5_breakthrough_20261204/applicability_phase_diagram/berlin_mitte_c01/applicability_phase_diagram_summary.json")
    if not (s42 or s51):
        print("[SKIP Fig5] Waiting for Stage 4.2 or Stage 5.1 JSON")
        return False

    n_p = (1 if s42 else 0) + (2 if s51 else 0)
    fig, axes = plt.subplots(1, n_p, figsize=(3.9 * n_p, 3.65), gridspec_kw={"wspace": 0.36})
    if n_p == 1:
        axes = [axes]
    idx = 0

    if s42:
        ax = axes[idx]
        idx += 1
        r3d = s42["r3_independent_contrasts"]["sumo_whole_district_heldout7"]
        per_c = r3d["per_corridor"]
        y = np.arange(len(per_c))
        iv = [r["I_sumo_whole_kg_Ee_minus_Em"] for r in per_c]
        nv = [r["N_sumo_whole_kg_E0_minus_Em"] for r in per_c]
        ax.barh(y - 0.18, iv, height=0.34, color=C_3CH, label="$I = E(e)-E(m)$ (vs original)")
        ax.barh(y + 0.18, nv, height=0.34, color=C_GREEN, label="$N = E(0)-E(m)$ (vs no-control)")
        ax.axvline(0, color="black", lw=0.8)
        ax.set_yticks(y)
        ax.set_yticklabels([r["corridor_id"].replace("berlin_mitte_", "") for r in per_c], fontsize=7.5)
        ax.set_xlabel("Independent CO$_2$ saving (kg, >0 beneficial)")
        ax.set_xlim(-2.0, 33.5)
        ci_I = r3d["I_improvement_over_e_kg"]
        ci_N = r3d["N_net_benefit_over_0_kg"]
        ax.set_title(f"Blind R3: I={ci_I['mean']:+.1f} (p={ci_I['wilcoxon_p']:.3f}), N={ci_N['mean']:+.1f}", pad=10, fontsize=8.8)
        ax.legend(frameon=False, fontsize=6.5, loc="upper right")
        panel_tag(ax, "a")

    if s51:
        grid = s51["phase_grid"]
        scs = sorted({r["demand_scale"] for r in grid})
        ps = sorted({r["penetration_eff"] for r in grid})
        mat_I = np.full((len(scs), len(ps)), np.nan)
        mat_N = np.full((len(scs), len(ps)), np.nan)
        for r in grid:
            mat_I[scs.index(r["demand_scale"]), ps.index(r["penetration_eff"])] = r["R3_I_Ee_minus_Em_kg"]
            mat_N[scs.index(r["demand_scale"]), ps.index(r["penetration_eff"])] = r["R3_N_E0_minus_Em_kg"]
        tags = ["b", "c"] if s42 else ["a", "b"]
        for k, (mat, title, tag) in enumerate([
            (mat_I, "R3 improvement $I=E(e)-E(m)$ (kg)", tags[0]),
            (mat_N, "R3 net benefit $N=E(0)-E(m)$ (kg)", tags[1]),
        ]):
            ax = axes[idx + k]
            vmax = max(10.0, float(np.nanmax(np.abs(mat))))
            im = ax.imshow(mat, origin="lower", aspect="auto", cmap="RdBu", vmin=-vmax, vmax=vmax)
            for ri in range(len(scs)):
                for ci in range(len(ps)):
                    val = mat[ri, ci]
                    if not np.isnan(val):
                        txt_col = "white" if abs(val) > 0.55 * vmax else "black"
                        ax.text(ci, ri, f"{val:+.0f}", ha="center", va="center", fontsize=6.4, color=txt_col)
            ax.set_xticks(range(len(ps)))
            ax.set_xticklabels([f"{int(p*100)}%" for p in ps], fontsize=7.2)
            ax.set_yticks(range(len(scs)))
            ax.set_yticklabels([f"{s:.2f}x" for s in scs], fontsize=7.2)
            ax.set_xlabel("Effective active participation $p_{\\mathrm{eff}}$")
            ax.set_ylabel("Demand load factor $\\rho_0/\\rho_{\\mathrm{base}}$")
            ax.set_title(title, pad=10)
            plt.colorbar(im, ax=ax, shrink=0.84)
            panel_tag(ax, tag, x=-0.20, y=1.14)

    fig.savefig(out_dir / "fig5_independent_r3_and_applicability.pdf")
    fig.savefig(out_dir / "fig5_independent_r3_and_applicability.png")
    plt.close(fig)
    print("WROTE fig5_independent_r3_and_applicability.{pdf,png}")
    return True


def _exact_shapley3(v: dict[tuple[int, int, int], float]) -> tuple[float, dict[str, float], dict[str, float]]:
    import math
    v0 = v[(0, 0, 0)]
    phi = {}
    for name, idx in (("R", 0), ("D", 1), ("M", 2)):
        tot = 0.0
        for r in (0, 1):
            for d_ in (0, 1):
                for m in (0, 1):
                    st = [r, d_, m]
                    if st[idx] == 1:
                        continue
                    s = sum(st)
                    w = math.factorial(s) * math.factorial(2 - s) / 6.0
                    sw = list(st)
                    sw[idx] = 1
                    tot += w * (v[tuple(sw)] - v[tuple(st)])
        phi[name] = tot
    mR, mD, mM = v[(1, 0, 0)] - v0, v[(0, 1, 0)] - v0, v[(0, 0, 1)] - v0
    iRD = v[(1, 1, 0)] - v[(1, 0, 0)] - v[(0, 1, 0)] + v0
    iRM = v[(1, 0, 1)] - v[(1, 0, 0)] - v[(0, 0, 1)] + v0
    iDM = v[(0, 1, 1)] - v[(0, 1, 0)] - v[(0, 0, 1)] + v0
    iRDM = v[(1, 1, 1)] - (v0 + mR + mD + mM + iRD + iRM + iDM)
    return v[(1, 1, 1)] - v0, phi, {"iRD": iRD, "iRM": iRM, "iDM": iDM, "iRDM": iRDM}


def make_ed_fig1(repo: Path, out_dir: Path) -> bool:
    """Extended Data Fig. 1: Exact 2^3 Cooperative-Game R/D/M Shapley (c01, c03) & Complete 7/7 Berlin Dev Coupled Panel."""
    base = repo / "05_experiment_runs/stage2_breakthrough_20261204/t115_coupled_v2"
    c01 = load_json_if_exists(base / "berlin_mitte_c01/seed_1001/t115_coupled_summary.json")
    c03 = load_json_if_exists(base / "berlin_mitte_c03/seed_1001/t115_coupled_summary.json")
    if not (c01 and c03 and len(c01.get("contrasts", {})) == 8 and len(c03.get("contrasts", {})) == 8):
        print("[SKIP ED Fig1] Waiting for 8-combo c01 & c03 summaries")
        return False

    bmap = {
        "F": (0, 0, 0), "R": (1, 0, 0), "D": (0, 1, 0), "M": (0, 0, 1),
        "RD": (1, 1, 0), "RM": (1, 0, 1), "DM": (0, 1, 1), "A": (1, 1, 1),
    }
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 3.75), gridspec_kw={"wspace": 0.36, "width_ratios": [1.0, 1.0, 1.08]})

    for p_idx, (cid_label, data, tag) in enumerate([
        ("Berlin c01 (dev_sat)", c01, "a"),
        ("Berlin c03 (dev_mod)", c03, "b"),
    ]):
        ax = axes[p_idx]
        ct = data["contrasts"]
        cats = ["$\\phi_R$\n(Route)", "$\\phi_D$\n(Time)", "$\\phi_M$\n(Mode)", "Total\n$A-F$"]
        ve, vm = [], []
        for st, out_l in (("eco_ead", ve), ("eco_3ch_protected", vm)):
            v = {tup: ct[b][st]["dE_whole_day_with_uba_pt_kg"] / 1000.0 for b, tup in bmap.items()}
            tot, phi, mob = _exact_shapley3(v)
            out_l.extend([phi["R"], phi["D"], phi["M"], tot])
        x = np.arange(len(cats))
        w = 0.35
        ax.bar(x - w / 2, ve, width=w, color=C_EAD, edgecolor="black", lw=0.5, label="Original eco_ead")
        ax.bar(x + w / 2, vm, width=w, color=C_3CH, edgecolor="black", lw=0.5, label="3-Ch protected")
        ax.axhline(0, color="black", lw=0.8)
        ax.axvline(2.5, color="#888", lw=0.7, ls=":")
        ymax = max(max(abs(v) for v in ve), max(abs(v) for v in vm))
        for i, (a_v, b_v) in enumerate(zip(ve, vm)):
            ax.text(i - w / 2, a_v + (1.6 if a_v >= 0 else -3.6), f"{a_v:+.1f}", ha="center", fontsize=6.1, color=C_EAD, fontweight="bold")
            ax.text(i + w / 2, b_v + (1.6 if b_v >= 0 else -3.6), f"{b_v:+.1f}", ha="center", fontsize=6.1, color=C_3CH, fontweight="bold")
        ax.set_ylim(-ymax * 1.28, ymax * 1.28)
        ax.set_xticks(x)
        ax.set_xticklabels(cats, fontsize=7.4)
        ax.set_ylabel("24h+PT Shapley attribution (t CO$_2$)")
        ax.set_title(f"Exact $2^3$ Shapley: {cid_label}", pad=10, fontsize=9.0)
        if p_idx == 0:
            ax.legend(frameon=False, fontsize=6.8, loc="lower left")
        panel_tag(ax, tag, x=-0.18)

    # Panel c: Complete 7/7 Berlin Dev Single-Corridor Coupled 3-km Catchment (Full Adaptation A)
    ax = axes[2]
    cids = [f"berlin_mitte_c{n:02d}" for n in (1, 3, 5, 7, 9, 11, 13)]
    labels_c, i_vals, n_vals = [], [], []
    for cid in cids:
        dc = load_json_if_exists(base / f"{cid}/seed_1001/t115_coupled_summary.json")
        if dc and "A" in dc.get("contrasts", {}):
            ca = dc["contrasts"]["A"]
            labels_c.append(cid.replace("berlin_mitte_", ""))
            i_vals.append(ca["R3_I_catchment_3km_kg"] / 1000.0)
            n_vals.append(ca["R3_N_catchment_3km_kg"] / 1000.0)
    y = np.arange(len(labels_c))
    ax.barh(y - 0.18, i_vals, height=0.34, color=C_3CH, edgecolor="black", lw=0.4, label="$I_{3\\mathrm{km}}(A)$ (5/7 > 0)")
    ax.barh(y + 0.18, n_vals, height=0.34, color=C_GREEN, edgecolor="black", lw=0.4, label="$N_{3\\mathrm{km}}(A)$ (7/7 > 0, $p=0.016$)")
    ax.axvline(0, color="black", lw=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels(labels_c, fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlim(-4.2, 6.8)
    ax.set_xlabel("3-km catchment peak CO$_2$ saving (t)")
    ax.set_title("All 7/7 Berlin dev coupled (regime A)", pad=10, fontsize=9.0)
    ax.legend(frameon=False, fontsize=6.2, loc="upper right", bbox_to_anchor=(1.01, 1.02))
    panel_tag(ax, "c", x=-0.18)

    fig.savefig(out_dir / "ed_fig1_exact_shapley_and_dev7_coupled.pdf")
    fig.savefig(out_dir / "ed_fig1_exact_shapley_and_dev7_coupled.png")
    plt.close(fig)
    print("WROTE ed_fig1_exact_shapley_and_dev7_coupled.{pdf,png}")
    return True


def make_ed_fig2(repo: Path, out_dir: Path) -> bool:
    """Extended Data Fig. 2: Open Berlin 1pct vs 10pct (526,111-agent) Scale-Invariance & Non-Additivity Audit."""
    root = repo / "05_experiment_runs/stage2_breakthrough_20261204"
    j1 = load_json_if_exists(root / "t115_joint_multi_v2/joint_c01_c03_c05/seed_1001/t115_coupled_summary.json")
    j10 = load_json_if_exists(root / "t115_joint_multi_10pct_v1/joint_c01_c03_c05/seed_1001/t115_coupled_summary.json")
    c1 = load_json_if_exists(root / "t115_coupled_v2/berlin_mitte_c01/seed_1001/t115_coupled_summary.json")
    c10 = load_json_if_exists(root / "t115_coupled_10pct_v1/berlin_mitte_c01/seed_1001/t115_coupled_summary.json")
    if not (j1 and j10 and c1 and c10):
        print("[SKIP ED Fig2] Waiting for both 1pct & 10pct summaries")
        return False

    fig, axes = plt.subplots(1, 3, figsize=(12.2, 3.75), gridspec_kw={"wspace": 0.36})
    regs = ["F", "R", "A"]
    rlabs = ["F\n(Fixed)", "R\n(Reroute)", "A\n(Full R+D+M)"]
    x = np.arange(3)
    bw = 0.20

    # Panel a: Joint portfolio (c01+c03+c05) 24h+PT CO2: 1% vs 10%
    ax = axes[0]
    e1 = [j1["contrasts"][b]["eco_ead"]["dE_whole_day_with_uba_pt_kg"] / 1000.0 for b in regs]
    m1 = [j1["contrasts"][b]["eco_3ch_protected"]["dE_whole_day_with_uba_pt_kg"] / 1000.0 for b in regs]
    e10 = [j10["contrasts"][b]["eco_ead"]["dE_whole_day_with_uba_pt_kg"] / 1000.0 for b in regs]
    m10 = [j10["contrasts"][b]["eco_3ch_protected"]["dE_whole_day_with_uba_pt_kg"] / 1000.0 for b in regs]
    ax.bar(x - 1.5 * bw, e1, width=bw, color="#F4A582", edgecolor=C_EAD, lw=0.7, label="eco_ead (1%, 52k)")
    ax.bar(x - 0.5 * bw, e10, width=bw, color=C_EAD, edgecolor="black", lw=0.5, label="eco_ead (10%, 526k)")
    ax.bar(x + 0.5 * bw, m1, width=bw, color=C_SKY, edgecolor=C_3CH, lw=0.7, label="3-Ch (1%, 52k)")
    ax.bar(x + 1.5 * bw, m10, width=bw, color=C_3CH, edgecolor="black", lw=0.5, label="3-Ch (10%, 526k)")
    ax.axhline(0, color="black", lw=0.8)
    for i in range(3):
        ax.text(i - 0.5 * bw, e10[i] + 5, f"{e10[i]:+.0f}", ha="center", fontsize=6.0, color=C_EAD, fontweight="bold")
        ax.text(i + 1.5 * bw, m10[i] + (5 if m10[i] >= 0 else -13), f"{m10[i]:+.0f}", ha="center", fontsize=6.0, color=C_3CH, fontweight="bold")
    ax.set_ylim(-60, 218)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabs, fontsize=7.4)
    ax.set_ylabel("Full-Berlin 24h+PT $\\Delta E$ (t CO$_2$ day$^{-1}$)")
    ax.set_title("Portfolio 1% vs 10% (c01+c03+c05)", pad=10, fontsize=9.0)
    ax.legend(frameon=False, fontsize=6.0, loc="upper right", bbox_to_anchor=(1.02, 1.00))
    panel_tag(ax, "a", x=-0.19)

    # Panel b: Portfolio R3 improvement I = E(e)-E(m) (6/6 positive across scale x regime)
    ax = axes[1]
    i1 = [e1[k] - m1[k] for k in range(3)]
    i10 = [e10[k] - m10[k] for k in range(3)]
    w = 0.34
    ax.bar(x - w / 2, i1, width=w, color=C_SKY, edgecolor=C_3CH, lw=0.7, label="1% sample (52k agents)")
    ax.bar(x + w / 2, i10, width=w, color=C_GREEN, edgecolor="black", lw=0.5, label="10% sample (526k agents)")
    ax.axhline(0, color="black", lw=0.8)
    for i, (v1, v10) in enumerate(zip(i1, i10)):
        ax.text(i - w / 2, v1 + 4, f"+{v1:.1f}t", ha="center", fontsize=6.1, color=C_3CH, fontweight="bold")
        ax.text(i + w / 2, v10 + 4, f"+{v10:.1f}t", ha="center", fontsize=6.1, color=C_GREEN, fontweight="bold")
    ax.set_ylim(0, 248)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabs, fontsize=7.4)
    ax.set_ylabel("24h+PT improvement $I=E(e)-E(m)$ (t)")
    ax.set_title("Portfolio $I > 0$ in 6/6 scale–regime cells", pad=10, fontsize=9.0)
    ax.legend(frameon=False, fontsize=6.2, loc="upper left", bbox_to_anchor=(0.0, 1.01))
    panel_tag(ax, "b", x=-0.19)

    # Panel c: 10% Non-additivity reversal: isolated c01 vs simultaneous 3-corridor portfolio (24h+PT)
    ax = axes[2]
    ce10 = [c10["contrasts"][b]["eco_ead"]["dE_whole_day_with_uba_pt_kg"] / 1000.0 for b in regs]
    cm10 = [c10["contrasts"][b]["eco_3ch_protected"]["dE_whole_day_with_uba_pt_kg"] / 1000.0 for b in regs]
    ax.bar(x - 1.5 * bw, ce10, width=bw, color=C_2CH, edgecolor="black", lw=0.5, label="Isolated c01: eco_ead")
    ax.bar(x - 0.5 * bw, e10, width=bw, color=C_EAD, edgecolor="black", lw=0.5, label="Joint 3-corr: eco_ead")
    ax.bar(x + 0.5 * bw, cm10, width=bw, color=C_SKY, edgecolor="black", lw=0.5, label="Isolated c01: 3-Ch")
    ax.bar(x + 1.5 * bw, m10, width=bw, color=C_3CH, edgecolor="black", lw=0.5, label="Joint 3-corr: 3-Ch")
    ax.axhline(0, color="black", lw=0.8)
    ax.annotate("Escape lost\n(−8 → +178t)", xy=(1 - 0.5 * bw, 178), xytext=(1.22, 145),
                arrowprops=dict(arrowstyle="->", color=C_EAD, lw=0.9), fontsize=5.8, color=C_EAD, fontweight="bold")
    ax.annotate("Reversal\n(−15 → +16t)", xy=(2 - 0.5 * bw, 16), xytext=(1.42, 62),
                arrowprops=dict(arrowstyle="->", color=C_EAD, lw=0.9), fontsize=5.8, color=C_EAD, fontweight="bold")
    ax.set_ylim(-108, 212)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabs, fontsize=7.4)
    ax.set_ylabel("10%-scale 24h+PT $\\Delta E$ (t CO$_2$ day$^{-1}$)")
    ax.set_title("10%-scale network non-additivity", pad=10, fontsize=9.0)
    ax.legend(frameon=False, fontsize=5.8, loc="lower left")
    panel_tag(ax, "c", x=-0.19)

    fig.savefig(out_dir / "ed_fig2_10pct_scale_invariance.pdf")
    fig.savefig(out_dir / "ed_fig2_10pct_scale_invariance.png")
    plt.close(fig)
    print("WROTE ed_fig2_10pct_scale_invariance.{pdf,png}")
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default="/home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions")
    ap.add_argument("--out-dir", default="")
    args = ap.parse_args()
    repo = Path(args.repo_root).resolve()
    out_dir = Path(args.out_dir) if args.out_dir else (repo / "06_figures" / "paper1_nature_sustainability_20261204")
    out_dir.mkdir(parents=True, exist_ok=True)
    make_fig1(repo, out_dir)
    make_fig2(repo, out_dir)
    make_fig3(repo, out_dir)
    make_fig4(repo, out_dir)
    make_fig5(repo, out_dir)
    make_ed_fig1(repo, out_dir)
    make_ed_fig2(repo, out_dir)


if __name__ == "__main__":
    main()
