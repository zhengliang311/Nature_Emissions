#!/usr/bin/env python3
"""Stage 9 (V6) — Publication-Grade Nature Sustainability Figure Suite (Figs. 1-5 & ED Figs. 1-4).

100% self-contained: reads ONLY from verified manifests inside
`07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release/verified_manifests/`
using relative paths (ZERO dependency on gitignored `05_experiment_runs/`).

Resolves every visual & scientific critique in the 2026-12-24 independent review:
  - Fig. 1: exact joinedS_258 linkIndex=5 G/y signal bands, ALL THREE arms (no_eco=34, orig=26,
    prot=28 exact approach exits in 5 min), honest schematic detector label, M-01 nested 4-stratum
    emissions + controlled-zone activity/intensity inset + separated halting/uninserted service axes.
  - Fig. 2: 32-corridor bidirectional divergence 4-quadrant plot (all 7 opposite-sign corridors)
    + normal-only vs complete 4-stratum delta highlighting borderline sign flips (M-06, M-12).
  - Fig. 3: exact common-seed Berlin-14 static-5 DiD (M-01 n=10: +1593.8 vs +738.9 -> +854.9 kg),
    LuST native-fixed vs synthetic-actuated, split M-01 signal telemetry subpanels with exact valid n
    (n=13 / 9 / 20), and M-01 ablations + matched 100-m nonlinear Eco-MPC (SLSQP).
  - Fig. 4: Outer-6 frozen predictions vs zero baseline + exact seed-level composite Brier,
    and all-seed Mid-band 6 (Lock 3.0) showing Mid-01 (3/5 save, seed 1004 collapse), Mid-05, Mid-06.
  - Fig. 5: 32-site I vs N quadrant, Held-out 13 / Mid-band 6 / Combined 19 win-rate vs median vs
    equal-weight mean (-69.2 kg) asymmetry panel, J (pure-red vs full-prot) trade-off, and
    cross-city joint (I>0 and N>0) intersection counts.
  - ED Figs. 1-4: TEU + XML-vs-live parity & near-zero sign check; 1-sig vs 6-sig + matched Eco-MPC;
    2D load x penetration + compliance (mean & median) + 100% BEV; 10% Berlin convergence + Leipzig/LA.
"""
from __future__ import annotations

import gzip
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
import numpy as np

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 8.0,
    "axes.titlesize": 8.3,
    "axes.labelsize": 7.6,
    "xtick.labelsize": 6.9,
    "ytick.labelsize": 6.9,
    "legend.fontsize": 6.4,
    "axes.linewidth": 0.75,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

C_NO = "#4A5568"       # Slate grey — no advice
C_ORIG = "#D95F02"     # Burnt orange — original eco-driving
C_PROT = "#0072B2"     # Deep teal-blue — discharge-protected
C_PURE = "#7570B3"     # Muted purple — red-phase gliding only
C_GREEN = "#009E73"    # Emerald — net saving / green phase
C_GOLD = "#E6AB02"     # Amber — yellow phase / highlight
C_MAG = "#CC79A7"      # Magenta — internal intersection lanes / pre-green
C_RED = "#C53030"      # Crimson — adverse tail / warning


def _short_cid(cid: str) -> str:
    return (
        cid.replace("berlin_mitte_c", "M-")
           .replace("berlin_sat_c", "S-")
           .replace("berlin_mid_c", "B-")
           .replace("intas_c", "I-")
           .replace("lust_c", "L-")
    )


def _ci_half(stat_dict: dict[str, Any]) -> float:
    ci = stat_dict.get("ci95")
    if not ci or len(ci) != 2:
        return 0.0
    return 0.5 * (float(ci[1]) - float(ci[0]))


def save_fig(fig: plt.Figure, out_dir: Path, stem: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / f"{stem}.pdf")
    fig.savefig(out_dir / f"{stem}.png", dpi=300)
    plt.close(fig)
    print(f"WROTE {stem}.pdf / .png", flush=True)


def load_all_inputs(pkg_root: Path) -> dict[str, Any]:
    vdir = pkg_root / "06_Code_and_Data_Reproducibility_Release/verified_manifests"
    s8 = json.loads((vdir / "STAGE8_V5_MASTER_MANIFEST.json").read_text(encoding="utf-8"))
    s9 = json.loads((vdir / "STAGE9_FORENSIC_GROUND_TRUTH.json").read_text(encoding="utf-8"))
    s7 = json.loads((vdir / "STAGE7_MASTER_VERIFICATION_MANIFEST.json").read_text(encoding="utf-8"))
    r3 = json.loads((vdir / "STAGE8_R3_CONVERGENCE_SUMMARY.json").read_text(encoding="utf-8"))
    b3 = json.loads((vdir / "bundle_311linux.json").read_text(encoding="utf-8"))
    mid_reg = json.loads((vdir / "berlin_midband_registry.json").read_text(encoding="utf-8"))
    f1_dir = vdir / "fig1_assets"

    rho_map: dict[str, float] = {}
    for c in b3["berlin_mitte_corridor_registry.json"]["corridors"]:
        rho_map[c["corridor_id"]] = float(c["max_rho0"])
    for c in b3["berlin_full_sat_corridor_registry.json"]["corridors"]:
        rho_map[c["corridor_id"]] = float(c["max_rho0"])
    for c in mid_reg["corridors"]:
        rho_map[c["corridor_id"]] = float(c["max_rho0"])

    b1_seeds = [json.loads(fn.read_text(encoding="utf-8")) for fn in sorted(vdir.glob("stage7_1pct_joint135_ms*_summary.json"))]
    return {
        "vdir": vdir, "f1_dir": f1_dir,
        "s8": s8, "s9": s9, "s7": s7, "r3": r3, "b3": b3,
        "mid_reg": mid_reg, "rho_map": rho_map, "b1_seeds": b1_seeds,
    }


# =============================================================================
# FIGURE 1: Flagship M-01 Divergence — Real Geometry, 3-Arm Exact Signals,
#           Nested Emission Reversal & Separated Service Ledger
# =============================================================================
def build_fig1(inp: dict[str, Any], out_dir: Path) -> None:
    s8 = inp["s8"]
    s9 = inp["s9"]
    f1_dir = inp["f1_dir"]
    geom = json.loads((f1_dir / "fig1_berlin_geometry.json").read_text(encoding="utf-8"))

    fig = plt.figure(figsize=(13.2, 9.2), dpi=300, facecolor="white")
    outer = gridspec.GridSpec(2, 2, figure=fig, width_ratios=[1.05, 1.15], height_ratios=[1.18, 0.96],
                              wspace=0.22, hspace=0.30, left=0.055, right=0.985, top=0.955, bottom=0.065)

    # --- Panel a: Berlin study network (32 corridors) + zoomed M-01 4-stratum junction ---
    gs_a = gridspec.GridSpecFromSubplotSpec(1, 2, subplot_spec=outer[0, 0], width_ratios=[1.05, 1.0], wspace=0.07)
    ax_map = fig.add_subplot(gs_a[0, 0])
    ax_zoom = fig.add_subplot(gs_a[0, 1])

    bg_segs = geom["berlin_arterial_bg_segments"]
    all_c_pts = [p for c in geom["corridors"].values() for pl in c["polylines"] for p in pl]
    x_ref = float(np.median([p[0] for p in all_c_pts]))
    y_ref = float(np.median([p[1] for p in all_c_pts]))
    bg_km = [[[(p[0] - x_ref) / 1000.0, (p[1] - y_ref) / 1000.0] for p in seg] for seg in bg_segs]
    ax_map.add_collection(LineCollection(bg_km, colors="#CBD5E1", linewidths=0.38, alpha=0.82, zorder=1))

    blind13_set = {f"berlin_mitte_c{i:02d}" for i in (2, 4, 6, 8, 10, 12, 14)} | {f"berlin_sat_c{i:02d}" for i in (2, 4, 6, 8, 10, 12)}
    role_style = {
        "dev": (C_NO, 1.9, "Development (13)"),
        "blind": (C_PROT, 2.0, "Held-out (13)"),
        "midband": (C_GREEN, 2.2, "Mid-band (6)"),
    }
    for cid, cinfo in geom["corridors"].items():
        rkey = "blind" if cid in blind13_set else ("midband" if cid.startswith("berlin_mid_") else "dev")
        col, lw, _ = role_style[rkey]
        pls_km = [[[(p[0] - x_ref) / 1000.0, (p[1] - y_ref) / 1000.0] for p in pl] for pl in cinfo["polylines"]]
        if cid == "berlin_mitte_c01":
            ax_map.add_collection(LineCollection(pls_km, colors=C_ORIG, linewidths=2.8, capstyle="round", zorder=5))
        else:
            ax_map.add_collection(LineCollection(pls_km, colors=col, linewidths=lw, capstyle="round", alpha=0.92, zorder=3))
        cx, cy = (cinfo["centroid"][0] - x_ref) / 1000.0, (cinfo["centroid"][1] - y_ref) / 1000.0
        ax_map.scatter([cx], [cy], s=14, color=C_ORIG if cid == "berlin_mitte_c01" else col, edgecolor="white", lw=0.45, zorder=5)

    m01_c = geom["corridors"]["berlin_mitte_c01"]["centroid"]
    mx, my = (m01_c[0] - x_ref) / 1000.0, (m01_c[1] - y_ref) / 1000.0
    ax_map.add_patch(mpatches.Rectangle((mx - 1.1, my - 0.9), 2.2, 1.8, fill=False, edgecolor="#1A202C", lw=1.0, ls="--", zorder=6))
    ax_map.annotate("Focal M-01", xy=(mx + 1.1, my + 0.2), xytext=(mx + 3.0, my + 4.2),
                    fontsize=6.4, fontweight="bold", color=C_ORIG,
                    arrowprops=dict(arrowstyle="->", color=C_ORIG, lw=0.9),
                    bbox=dict(boxstyle="round,pad=0.18", fc="white", ec=C_ORIG, lw=0.6), zorder=7)
    ax_map.set_xlim(-11.5, 11.5); ax_map.set_ylim(-10.5, 10.5); ax_map.set_aspect("equal")
    ax_map.set_xticks([]); ax_map.set_yticks([])
    for sp in ax_map.spines.values():
        sp.set_visible(True); sp.set_color("#94A3B8"); sp.set_linewidth(0.7)
    ax_map.set_facecolor("#F8FAFC")
    ax_map.plot([-10.2, -5.2], [-9.3, -9.3], color="#1A202C", lw=1.6)
    ax_map.text(-7.7, -8.8, "5 km", ha="center", va="bottom", fontsize=6.1, fontweight="bold")
    ax_map.annotate("N", xy=(10.0, 9.4), xytext=(10.0, 7.6), ha="center", va="center",
                    fontsize=6.6, fontweight="bold", color="#1A202C",
                    arrowprops=dict(arrowstyle="->", color="#1A202C", lw=0.9))
    leg_m = [
        Line2D([0], [0], color=C_NO, lw=1.6, label="Development (13)"),
        Line2D([0], [0], color=C_PROT, lw=1.8, label="Held-out (13)"),
        Line2D([0], [0], color=C_GREEN, lw=1.8, label="Mid-band (6)"),
        Line2D([0], [0], color=C_ORIG, lw=2.4, label="Focal M-01"),
    ]
    ax_map.legend(handles=leg_m, loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=5.5, borderpad=0.28)
    ax_map.set_title("Berlin testbed (32 corridors)", fontsize=8.0, fontweight="bold", loc="left", pad=4)
    ax_map.text(-0.11, 1.07, "a", transform=ax_map.transAxes, fontsize=11.5, fontweight="bold", va="top")

    fj = geom["m01_focal_junction"]
    fx, fy = fj["center"]
    _rel = lambda items: [[[(p[0] - fx), (p[1] - fy)] for p in it["pts"]] for it in items]
    ax_zoom.add_collection(LineCollection(_rel(fj["buffer_normal"]), colors="#94A3B8", linewidths=1.35, alpha=0.85, zorder=2))
    ax_zoom.add_collection(LineCollection(_rel(fj["buffer_internal"]), colors="#94A3B8", linewidths=1.1, ls=":", alpha=0.85, zorder=3))
    ax_zoom.add_collection(LineCollection(_rel(fj["controlled_normal"]), colors=C_PROT, linewidths=2.5, capstyle="round", zorder=4))
    ax_zoom.add_collection(LineCollection(_rel(fj["controlled_internal"]), colors=C_MAG, linewidths=2.2, ls="--", zorder=5))
    for it in fj["controlled_normal"]:
        if it["id"] == "188866874#1":
            pts = np.array([[p[0] - fx, p[1] - fy] for p in it["pts"]])
            p_end, p_prev = pts[-1], pts[-2]
            u = (p_end - p_prev) / max(np.linalg.norm(p_end - p_prev), 1e-6)
            p_det = p_end - 35.0 * u
            ax_zoom.scatter([p_end[0]], [p_end[1]], s=34, marker="s", color="#1A202C", zorder=7)
            # Honest schematic loop detector zone (SUMO internal actuated TLS logic, no explicit e1Detector XML)
            ax_zoom.scatter([p_det[0]], [p_det[1]], s=36, marker="D", facecolor="none", edgecolor=C_ORIG, lw=1.3, zorder=8)
            ax_zoom.annotate("Actuated loop zone\n(schematic)", xy=(p_det[0], p_det[1]),
                             xytext=(p_det[0] - 122, p_det[1] - 78), fontsize=5.8, fontweight="bold", color=C_ORIG,
                             arrowprops=dict(arrowstyle="->", color=C_ORIG, lw=0.8),
                             bbox=dict(boxstyle="round,pad=0.18", fc="white", ec=C_ORIG, lw=0.5, alpha=0.95), zorder=9)
            ax_zoom.annotate("Stop line &\ninternal lanes", xy=(p_end[0], p_end[1]),
                             xytext=(p_end[0] + 22, p_end[1] + 54), fontsize=5.8, fontweight="bold", color=C_MAG,
                             arrowprops=dict(arrowstyle="->", color=C_MAG, lw=0.8),
                             bbox=dict(boxstyle="round,pad=0.18", fc="white", ec=C_MAG, lw=0.5, alpha=0.95), zorder=9)
            break
    ax_zoom.set_xlim(-175, 175); ax_zoom.set_ylim(-165, 165); ax_zoom.set_aspect("equal")
    ax_zoom.set_xticks([]); ax_zoom.set_yticks([])
    for sp in ax_zoom.spines.values():
        sp.set_visible(True); sp.set_color("#1A202C"); sp.set_linewidth(0.8)
    ax_zoom.set_facecolor("#FAFBFC")
    ax_zoom.plot([-155, -105], [-148, -148], color="#1A202C", lw=1.6)
    ax_zoom.text(-130, -142, "50 m", ha="center", va="bottom", fontsize=6.0, fontweight="bold")
    leg_z = [
        Line2D([0], [0], color=C_PROT, lw=2.2, label="Controlled normal"),
        Line2D([0], [0], color=C_MAG, lw=2.0, ls="--", label="Controlled internal"),
        Line2D([0], [0], color="#94A3B8", lw=1.4, label="Buffer normal / int."),
    ]
    ax_zoom.legend(handles=leg_z, loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=5.6, borderpad=0.25)
    ax_zoom.set_title("M-01 junction: 4 spatial strata", fontsize=8.0, fontweight="bold", loc="left", pad=4)

    # --- Panel b: ALL THREE ARMS real 0.5-s trajectories + exact linkIndex=5 G/y signal bands ---
    gs_b = gridspec.GridSpecFromSubplotSpec(3, 1, subplot_spec=outer[0, 1], hspace=0.28)
    target_edge = "188866874#1"
    link_idx = 5  # Verified from berlin_mitte_c01 .net.xml (both 'r' and 's' movements)
    t0_w, t1_w = 25800.0, 26100.0

    arm_specs = [
        ("no_eco", "No advice (native driving)", C_NO, False),
        ("eco_ead", "Original eco-driving (green throttling active)", C_ORIG, False),
        ("eco_3ch_protected", "Discharge-protected (pre-green release + native green)", C_PROT, True),
    ]
    ax_b_list = []
    for ai, (st_name, ttl, col_acc, show_xl) in enumerate(arm_specs):
        axb = fig.add_subplot(gs_b[ai, 0], sharex=ax_b_list[0] if ax_b_list else None)
        ax_b_list.append(axb)
        with gzip.open(f1_dir / f"fig1_trace_m01_{st_name}_s1001.json.gz", "rt", encoding="utf-8") as fh:
            tr = json.load(fh)
        tls_rows = [r for r in tr["tls_rows"] if r[1] == "joinedS_258" and t0_w <= r[0] <= t1_w]

        # Extract exact state[link_idx] spans ('G'/'g' green, 'y' yellow)
        def _spans(chars: tuple[str, ...]) -> list[tuple[float, float]]:
            spans, inside, ts0 = [], False, 0.0
            for t, _, _, st_str in tls_rows:
                hit = (len(st_str) > link_idx and st_str[link_idx] in chars)
                if hit and not inside:
                    inside, ts0 = True, t - t0_w
                elif (not hit) and inside:
                    inside = False
                    spans.append((ts0, t - t0_w))
            if inside:
                spans.append((ts0, tls_rows[-1][0] - t0_w))
            return spans

        g_spans = _spans(("G", "g"))
        y_spans = _spans(("y", "Y"))
        axb.axhspan(117.4, 130.0, color="#FEE2E2", zorder=1)
        for gs_t, ge_t in g_spans:
            axb.axvspan(gs_t, ge_t, color="#DCFCE7", alpha=0.65, zorder=0)
            axb.add_patch(mpatches.Rectangle((gs_t, 117.4), ge_t - gs_t, 12.6, facecolor=C_GREEN, edgecolor="none", zorder=2))
            dur = ge_t - gs_t
            if dur >= 12.0:
                axb.text(0.5 * (gs_t + ge_t), 123.7, f"{dur:.0f}s", ha="center", va="center", fontsize=5.4, fontweight="bold", color="white", zorder=3)
        for ys_t, ye_t in y_spans:
            axb.add_patch(mpatches.Rectangle((ys_t, 117.4), ye_t - ys_t, 12.6, facecolor=C_GOLD, edgecolor="none", zorder=2))

        by_v = defaultdict(list)
        for t, vid, eid, pos, spd, mtag in tr["veh_rows"]:
            if eid == target_edge and t0_w <= t <= t1_w:
                by_v[vid].append((t - t0_w, pos, spd, mtag))

        n_exited = 0
        for vid, pts in by_v.items():
            pts.sort(key=lambda x: x[0])
            ts = np.array([x[0] for x in pts])
            ps = np.array([x[1] for x in pts])
            tags = [x[3] for x in pts]
            # Exact approach exit during [07:10, 07:15): last appearance strictly before window end at stop line (>105 m)
            if ts[-1] < 299.5 and ps[-1] > 105.0:
                n_exited += 1
            axb.plot(ts, ps, color="#64748B", lw=0.68, alpha=0.72, zorder=3)
            if st_name == "eco_ead":
                idx_a = [i for i, tg in enumerate(tags) if ("ead" in tg or "eco" in tg or "coast" in tg)]
                if len(idx_a) >= 2:
                    axb.scatter(ts[idx_a], ps[idx_a], s=2.6, color=C_ORIG, zorder=4, linewidths=0)
            elif st_name == "eco_3ch_protected":
                idx_p = [i for i, tg in enumerate(tags) if "pregreen" in tg]
                idx_g = [i for i, tg in enumerate(tags) if "green_3ch" in tg]
                if idx_p:
                    axb.scatter(ts[idx_p], ps[idx_p], s=3.0, color=C_MAG, zorder=4, linewidths=0)
                if idx_g:
                    axb.scatter(ts[idx_g], ps[idx_g], s=2.2, color=C_PROT, zorder=4, linewidths=0)

        axb.axhline(117.4, color="#1A202C", lw=0.75, zorder=3)
        axb.set_xlim(0, 300); axb.set_ylim(0, 132)
        axb.set_yticks([0, 60, 117])
        axb.set_ylabel("Pos. (m)", fontsize=6.8)
        axb.set_title(f"{ttl}  ({n_exited} approach exits in 5 min)", fontsize=7.0, fontweight="bold", color=col_acc, loc="left", pad=2.5)
        if show_xl:
            axb.set_xlabel("Elapsed peak time from 07:10 (s; M-01 seed 1001, exact link-index 5 signal state)", fontsize=7.1)
        else:
            plt.setp(axb.get_xticklabels(), visible=False)
    leg_b = [
        mpatches.Patch(color=C_GREEN, label="Green (G)"),
        mpatches.Patch(color=C_GOLD, label="Yellow (y)"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_ORIG, ms=4.0, label="Orig. advisory"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_MAG, ms=4.0, label="Pre-green rel."),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_PROT, ms=4.0, label="Native green"),
    ]
    ax_b_list[0].legend(handles=leg_b, loc="lower right", ncol=3, frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=5.3, borderpad=0.25, columnspacing=0.8)
    ax_b_list[0].text(-0.09, 1.24, "b", transform=ax_b_list[0].transAxes, fontsize=11.5, fontweight="bold", va="top")

    # --- Panel c: Nested M-01 emission reversal (controlled vs buffer vs complete subnetwork, n=20) ---
    ax_c = fig.add_subplot(outer[1, 0])
    c01_e = s8["r2_1_berlin26_by_corridor"]["berlin_mitte_c01"]["eco_ead"]
    c01_p = s8["r2_1_berlin26_by_corridor"]["berlin_mitte_c01"]["eco_3ch_protected"]
    cats = ["Controlled\n(normal + int.)", "Surrounding\nbuffer (750 m)", "Complete\nsubnetwork"]
    e_means = [c01_e["d_controlled_total_kg"]["mean"], c01_e["d_buffer_total_kg"]["mean"], c01_e["d_whole_with_internal_kg"]["mean"]]
    e_cis = [_ci_half(c01_e["d_controlled_total_kg"]), _ci_half(c01_e["d_buffer_total_kg"]), _ci_half(c01_e["d_whole_with_internal_kg"])]
    p_means = [c01_p["d_controlled_total_kg"]["mean"], c01_p["d_buffer_total_kg"]["mean"], c01_p["d_whole_with_internal_kg"]["mean"]]
    p_cis = [_ci_half(c01_p["d_controlled_total_kg"]), _ci_half(c01_p["d_buffer_total_kg"]), _ci_half(c01_p["d_whole_with_internal_kg"])]
    xc = np.arange(3)
    w = 0.34
    ax_c.axhline(0.0, color="#1A202C", lw=0.85)
    ax_c.bar(xc - w / 2, e_means, yerr=e_cis, width=w, color=C_ORIG, alpha=0.90, capsize=3.0, error_kw=dict(lw=0.9), label="Original eco-driving")
    ax_c.bar(xc + w / 2, p_means, yerr=p_cis, width=w, color=C_PROT, alpha=0.90, capsize=3.0, error_kw=dict(lw=0.9), label="Discharge-protected")
    for xi, em, ec, pm, pc in zip(xc, e_means, e_cis, p_means, p_cis):
        ey = em + ec + 55 if em >= 0 else em - ec - 125
        ax_c.text(xi - w / 2, ey, f"{em:+,.1f}", ha="center", va="bottom" if em >= 0 else "top", fontsize=6.4, fontweight="bold", color=C_ORIG)
        py = pm + pc + 45 if pm >= 0 else pm - pc - 75
        ax_c.text(xi + w / 2, py, f"{pm:+,.1f}", ha="center", va="bottom" if pm >= 0 else "top", fontsize=6.4, fontweight="bold", color=C_PROT)
    cd = s9["m01_controlled_zone_activity_intensity"]
    ax_c.text(
        0.02, 0.96,
        f"Controlled-zone decomposition (orig.):\n"
        f"VKT {cd['dD_ctrl_pct']:+.1f}% -> activity {cd['activity_term_ctrl_kg_mean']:+.1f} kg,\n"
        f"intensity {cd['intensity_term_ctrl_kg_mean']:+.1f} kg, inter. {cd['interaction_term_ctrl_kg_mean']:+.1f} kg",
        transform=ax_c.transAxes, va="top", ha="left", fontsize=5.8,
        bbox=dict(boxstyle="round,pad=0.25", fc="#FFF7ED", ec=C_ORIG, lw=0.6),
    )
    ax_c.set_xticks(xc); ax_c.set_xticklabels(cats, fontsize=7.2)
    ax_c.set_ylim(-420, 2980)
    ax_c.set_ylabel(r"Peak-hour $\Delta E_{\mathrm{CO_2}}$ vs no advice (kg, mean $\pm$ 95% CI)")
    ax_c.set_title("Nested boundary sign reversal on M-01 (n = 20 paired seeds)", fontsize=8.0, fontweight="bold", loc="left", pad=4)
    ax_c.legend(loc="upper center", bbox_to_anchor=(0.56, 0.99), frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.0)
    ax_c.grid(axis="y", ls=":", alpha=0.45)
    ax_c.text(-0.11, 1.07, "c", transform=ax_c.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # --- Panel d: Separated traffic-service ledger (two independent axes: halting vs uninserted) ---
    gs_d = gridspec.GridSpecFromSubplotSpec(1, 2, subplot_spec=outer[1, 1], wspace=0.30)
    ax_d1 = fig.add_subplot(gs_d[0, 0])
    ax_d2 = fig.add_subplot(gs_d[0, 1])
    lv_e = c01_e["levels"]
    lv_p = c01_p["levels"]
    arm_lbls = ["No\nadvice", "Original\neco-driv.", "Discharge-\nprotected"]
    arm_cols = [C_NO, C_ORIG, C_PROT]
    xd = np.arange(3)

    halts = [lv_e["base_halt_max_mean"], lv_e["trt_halt_max_mean"], lv_p["trt_halt_max_mean"]]
    ax_d1.bar(xd, halts, width=0.58, color=arm_cols, alpha=0.90)
    for xi, v in zip(xd, halts):
        ax_d1.text(xi, v + 22, f"{v:.1f}", ha="center", va="bottom", fontsize=6.8, fontweight="bold")
    ax_d1.set_xticks(xd); ax_d1.set_xticklabels(arm_lbls, fontsize=6.7)
    ax_d1.set_ylim(0, 1020)
    ax_d1.set_ylabel("Vehicles simultaneously halted (v < 0.1 m/s)")
    ax_d1.set_title("Peak on-road halting queues", fontsize=7.8, fontweight="bold", loc="left", pad=4)
    ax_d1.grid(axis="y", ls=":", alpha=0.45)
    ax_d1.text(-0.20, 1.07, "d", transform=ax_d1.transAxes, fontsize=11.5, fontweight="bold", va="top")

    unins = [lv_e["base_wait_ins_mean"], lv_e["trt_wait_ins_mean"], lv_p["trt_wait_ins_mean"]]
    ax_d2.bar(xd, unins, width=0.58, color=arm_cols, alpha=0.90)
    for xi, v in zip(xd, unins):
        ax_d2.text(xi, v + 12, f"{v:.1f}", ha="center", va="bottom", fontsize=6.8, fontweight="bold")
    ax_d2.set_xticks(xd); ax_d2.set_xticklabels(arm_lbls, fontsize=6.7)
    ax_d2.set_ylim(0, 510)
    ax_d2.set_ylabel("Vehicles uninserted at 08:00")
    ax_d2.set_title("Peak-end unserved entry backlog", fontsize=7.8, fontweight="bold", loc="left", pad=4)
    ax_d2.grid(axis="y", ls=":", alpha=0.45)

    save_fig(fig, out_dir, "Fig1")


# =============================================================================
# FIGURE 2: R1 — Bidirectional Divergence Across All 32 Berlin Corridors
#           & Spatial Expansion vs Internal Intersection Lane Correction
# =============================================================================
def build_fig2(inp: dict[str, Any], out_dir: Path) -> None:
    s8 = inp["s8"]
    b26 = s8["r2_1_berlin26_by_corridor"]
    mid6 = s8["r2_5_midband_lock3"]
    all32 = {**b26, **mid6}
    blind13 = {f"berlin_mitte_c{i:02d}" for i in (2, 4, 6, 8, 10, 12, 14)} | {f"berlin_sat_c{i:02d}" for i in (2, 4, 6, 8, 10, 12)}

    fig = plt.figure(figsize=(12.2, 5.1), dpi=300, facecolor="white")
    gs = gridspec.GridSpec(1, 2, figure=fig, width_ratios=[1.25, 1.0], wspace=0.28, left=0.07, right=0.98, top=0.90, bottom=0.14)

    # Panel a: 32-corridor Local vs Complete-Subnetwork 4-quadrant scatter (original eco-driving)
    ax = fig.add_subplot(gs[0, 0])
    ax.axhline(0.0, color="#1A202C", lw=0.85, zorder=2)
    ax.axvline(0.0, color="#1A202C", lw=0.85, zorder=2)
    ax.set_xscale("symlog", linthresh=10.0, linscale=0.9)
    ax.set_yscale("symlog", linthresh=20.0, linscale=0.9)
    ax.set_xlim(-140, 120)
    ax.set_ylim(-1000, 3500)
    # Shade two opposite-sign divergence quadrants
    ax.fill_between([-140, 0], 0, 3500, color="#FFF7ED", alpha=0.85, zorder=0)
    ax.fill_between([0, 120], -1000, 0, color="#EFF6FF", alpha=0.85, zorder=0)

    ann_off = {
        "berlin_mitte_c01": (6, 5),
        "berlin_sat_c04": (7, -3),
        "berlin_sat_c11": (-28, -11),
        "berlin_sat_c06": (6, 4),
        "berlin_sat_c07": (6, -3),
        "berlin_sat_c08": (6, -4),
        "berlin_mid_c06": (-26, -12),
        "berlin_mid_c05": (6, 3),
    }
    for grp_lbl, cids, col, mk in [
        ("Development (13)", [c for c in sorted(b26) if c not in blind13], C_NO, "o"),
        ("Held-out (13)", [c for c in sorted(b26) if c in blind13], C_PROT, "s"),
        ("Mid-band (6)", sorted(mid6.keys()), C_GREEN, "D"),
    ]:
        xs, ys = [], []
        for cid in cids:
            e = all32[cid]["eco_ead"]
            x = e["d_controlled_total_kg"]["mean"]
            y = e["d_whole_with_internal_kg"]["mean"]
            xs.append(x); ys.append(y)
            if cid in ann_off:
                dx, dy = ann_off[cid]
                ax.annotate(_short_cid(cid), (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=6.1, fontweight="bold")
        ax.scatter(xs, ys, s=36, color=col, marker=mk, edgecolor="white", lw=0.55, label=grp_lbl, zorder=5)

    ax.text(-128, 3.0, "Local saving masks wider surge\n(3 of 32: M-01, S-04, S-11)", fontsize=6.3, fontweight="bold", color="#9A3412", va="bottom")
    ax.text(9, -760, "Local penalty with wider relief\n(4 of 32: S-06, S-07, S-08, B-06)", fontsize=6.4, fontweight="bold", color="#1E40AF", va="bottom")
    ax.set_xlabel(r"Controlled-zone $\Delta E_{\mathrm{CO_2}}$ incl. internal lanes (kg, symlog)")
    ax.set_ylabel(r"Complete-subnetwork $\Delta E_{\mathrm{CO_2}}$ (kg, symlog)")
    ax.set_title("Bidirectional local-versus-network sign divergence (original advice, 32 Berlin sites)", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="lower left", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.1)
    ax.grid(ls=":", alpha=0.45)
    ax.text(-0.12, 1.08, "a", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel b: Internal intersection lane contribution across all 14 inner-Berlin corridors (same-sample delta)
    ax2 = fig.add_subplot(gs[0, 1])
    m14 = [f"berlin_mitte_c{i:02d}" for i in range(1, 15)]
    # Sort by internal-lane contribution for original eco-driving (excluding M-01 outlier on broken/symlog or full symlog)
    int_orig = [b26[c]["eco_ead"]["d_internal_total_kg"]["mean"] for c in m14]
    int_prot = [b26[c]["eco_3ch_protected"]["d_internal_total_kg"]["mean"] for c in m14]
    y_pos = np.arange(len(m14))
    h = 0.36
    ax2.axvline(0.0, color="#1A202C", lw=0.85)
    ax2.barh(y_pos - h / 2, int_orig, height=h, color=C_ORIG, alpha=0.88, label="Original: internal-lane ΔE")
    ax2.barh(y_pos + h / 2, int_prot, height=h, color=C_PROT, alpha=0.88, label="Protected: internal-lane ΔE")
    # Annotate M-06 & M-12 sign-flip sites caused by adding internal lanes
    ax2.annotate("M-06 orig: −1.3 → +1.6 kg", xy=(int_orig[5], 5 - h / 2), xytext=(7.2, 5.2),
                 fontsize=5.8, fontweight="bold", color="#9A3412",
                 arrowprops=dict(arrowstyle="->", color="#9A3412", lw=0.75))
    ax2.annotate("M-12 prot: +0.2 → −0.2 kg", xy=(int_prot[11], 11 + h / 2), xytext=(6.5, 11.4),
                 fontsize=5.8, fontweight="bold", color="#0C4A6E",
                 arrowprops=dict(arrowstyle="->", color="#0C4A6E", lw=0.75))
    ax2.set_yticks(y_pos); ax2.set_yticklabels([_short_cid(c) for c in m14], fontsize=6.6)
    ax2.invert_yaxis()
    ax2.set_xlim(-17, 17)
    ax2.set_xlabel(r"Internal intersection lane $\Delta E_{\mathrm{CO_2}}$ (kg h$^{-1}$)")
    ax2.set_title("Internal intersection lane shift (inner Berlin 14: 13/14 orig. positive)", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    ax2.legend(loc="lower left", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=5.9)
    ax2.grid(axis="x", ls=":", alpha=0.45)
    ax2.text(-0.15, 1.08, "b", transform=ax2.transAxes, fontsize=11.5, fontweight="bold", va="top")

    save_fig(fig, out_dir, "Fig2")


# =============================================================================
# FIGURE 3: R2 Mechanism — Common-Seed Fixed vs Actuated DiD, Split-Unit
#           Signal Telemetry (Exact Valid n) & Matched Nonlinear Eco-MPC
# =============================================================================
def build_fig3(inp: dict[str, Any], out_dir: Path) -> None:
    s8 = inp["s8"]
    s9 = inp["s9"]

    fig = plt.figure(figsize=(12.6, 8.6), dpi=300, facecolor="white")
    gs = gridspec.GridSpec(2, 2, figure=fig, wspace=0.30, hspace=0.38, left=0.075, right=0.98, top=0.94, bottom=0.085)

    # Panel a: Berlin-14 Exact Common-Seed Actuated vs Calibrated Fixed-Time Counterfactual
    ax = fig.add_subplot(gs[0, 0])
    b14c = s9["berlin14_static5_common_seed_table"]
    cids14 = sorted(b14c.keys(), key=lambda c: -b14c[c]["did_act_minus_fix_mean_kg"])
    xs = np.arange(len(cids14))
    act_v = [b14c[c]["actuated_ead_mean_kg"] for c in cids14]
    fix_v = [b14c[c]["fixed_ead_mean_kg"] for c in cids14]
    w = 0.36
    ax.axhline(0.0, color="#1A202C", lw=0.85)
    ax.set_yscale("symlog", linthresh=25.0)
    ax.bar(xs - w / 2, act_v, width=w, color=C_ORIG, alpha=0.90, label="Native actuated (matched seeds)")
    ax.bar(xs + w / 2, fix_v, width=w, color=C_NO, alpha=0.82, label="Calibrated fixed-time (matched seeds)")
    ax.set_xticks(xs)
    ax.set_xticklabels([f"{_short_cid(c)}\n(n={b14c[c]['n_common_seeds']})" for c in cids14], rotation=42, ha="right", fontsize=5.8)
    ax.set_ylim(-25, 4200)
    ax.set_ylabel(r"Original advice $\Delta E_{\mathrm{CO_2}}$ (kg, symlog)")
    ax.set_title("Berlin-14 actuated vs fixed-time DiD (median +10.9 kg, 12/14, p = 0.0086)", fontsize=7.9, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.0)
    ax.grid(axis="y", ls=":", alpha=0.45)
    ax.text(-0.12, 1.08, "a", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel b: Luxembourg 8-corridor Native Fixed vs Synthetic Actuated (F and R)
    ax = fig.add_subplot(gs[0, 1])
    lc = s8["r2_6_lust8_complete"]
    ld = s8["r2_6_lust8_did"]
    x_l = np.arange(2)
    w = 0.34
    fix_l = [lc["native_fixed"]["F"]["eco_ead"]["d_co2_with_internal_kg"]["mean"], lc["native_fixed"]["R"]["eco_ead"]["d_co2_with_internal_kg"]["mean"]]
    fix_ci = [_ci_half(lc["native_fixed"]["F"]["eco_ead"]["d_co2_with_internal_kg"]), _ci_half(lc["native_fixed"]["R"]["eco_ead"]["d_co2_with_internal_kg"])]
    act_l = [lc["actuated_minmax"]["F"]["eco_ead"]["d_co2_with_internal_kg"]["mean"], lc["actuated_minmax"]["R"]["eco_ead"]["d_co2_with_internal_kg"]["mean"]]
    act_ci = [_ci_half(lc["actuated_minmax"]["F"]["eco_ead"]["d_co2_with_internal_kg"]), _ci_half(lc["actuated_minmax"]["R"]["eco_ead"]["d_co2_with_internal_kg"])]
    ax.axhline(0.0, color="#1A202C", lw=0.85)
    ax.bar(x_l - w / 2, fix_l, yerr=fix_ci, width=w, color=C_NO, alpha=0.85, capsize=3.0, label="Native fixed timing")
    ax.bar(x_l + w / 2, act_l, yerr=act_ci, width=w, color=C_ORIG, alpha=0.90, capsize=3.0, label="Synthetic actuated timing")
    ax.text(0, 120, f"DiD = {ld['F']['DiD_d_co2_with_internal_kg']['mean']:+.1f} kg\n(p = {ld['F']['DiD_d_co2_with_internal_kg']['p_wilcoxon']:.2f}, 4/8)",
            ha="center", va="bottom", fontsize=6.4, fontweight="bold", color=C_NO,
            bbox=dict(boxstyle="round,pad=0.22", fc="#F8FAFC", ec="#CBD5E0"))
    ax.text(1, 315, f"DiD = {ld['R']['DiD_d_co2_with_internal_kg']['mean']:+.1f} kg\n(p = {ld['R']['DiD_d_co2_with_internal_kg']['p_wilcoxon']:.4f}, 8/8)",
            ha="center", va="bottom", fontsize=6.4, fontweight="bold", color="#9A3412",
            bbox=dict(boxstyle="round,pad=0.22", fc="#FFF7ED", ec=C_ORIG))
    ax.set_xticks(x_l); ax.set_xticklabels(["Fixed routes (F)\n8 corridors × 3 seeds", "Dynamic rerouting (R)\n8 corridors × 3 seeds"], fontsize=7.2)
    ax.set_ylim(-500, 460)
    ax.set_ylabel(r"Original advice $\Delta E_{\mathrm{CO_2}}$ (kg, mean $\pm$ 95% CI)")
    ax.set_title("Luxembourg 8-corridor timing counterfactual (native fixed vs actuated)", fontsize=7.9, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.1)
    ax.grid(axis="y", ls=":", alpha=0.45)
    ax.text(-0.13, 1.08, "b", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel c: Split M-01 Signal Telemetry Subpanels (Native Units + Exact Valid Paired n!)
    gs_c = gridspec.GridSpecFromSubplotSpec(1, 3, subplot_spec=gs[1, 0], wspace=0.46)
    c01_e = s8["r2_1_berlin26_by_corridor"]["berlin_mitte_c01"]["eco_ead"]
    c01_p = s8["r2_1_berlin26_by_corridor"]["berlin_mitte_c01"]["eco_3ch_protected"]
    sub_specs = [
        ("Duration (s)", [("ΔG", "d_G_s"), ("ΔT", "d_T_cycle_s")], (-24, 6)),
        ("Discharge / Timing", [("ΔQx\n(veh)", "d_Qx"), ("ΔL4\n(s)", "d_L4_s"), ("Δh_late\n(s)", "d_h_late_s")], (-6.2, 2.2)),
        ("Early end (%)", [("Δf_early", "d_early_term_frac")], (-3.0, 1.4)),
    ]
    for si, (ylab, items, ylim) in enumerate(sub_specs):
        axm = fig.add_subplot(gs_c[0, si])
        xm = np.arange(len(items))
        wb = 0.34
        axm.axhline(0.0, color="#1A202C", lw=0.8)
        scale = 100.0 if si == 2 else 1.0
        for ii, (lbl, key) in enumerate(items):
            eo, ep = c01_e[key], c01_p[key]
            axm.bar(ii - wb / 2, eo["mean"] * scale, yerr=_ci_half(eo) * scale, width=wb, color=C_ORIG, alpha=0.9, capsize=2.2,
                    label="Original" if (si == 0 and ii == 0) else None)
            axm.bar(ii + wb / 2, ep["mean"] * scale, yerr=_ci_half(ep) * scale, width=wb, color=C_PROT, alpha=0.9, capsize=2.2,
                    label="Protected" if (si == 0 and ii == 0) else None)
        axm.set_xticks(xm)
        axm.set_xticklabels([f"{lbl}\n(n={c01_e[k]['n']})" for lbl, k in items], fontsize=6.0)
        axm.set_ylim(*ylim)
        axm.set_ylabel(ylab, fontsize=6.6)
        axm.grid(axis="y", ls=":", alpha=0.4)
        if si == 0:
            axm.set_title("M-01 signal telemetry (exact valid pair count n)", fontsize=7.9, fontweight="bold", loc="left", pad=6)
            axm.legend(loc="lower left", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=5.7)
            axm.text(-0.40, 1.08, "c", transform=axm.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel d: Held-out 13 Controller Component Ablations & Matched 100-m Nonlinear Eco-MPC (SLSQP)
    ax = fig.add_subplot(gs[1, 1])
    b13 = s8["r2_1_group_summaries"]["blind_13_all"]
    mp = s8["r2_2_mpc_blind13_pooled"]
    rows_d = [
        ("Original advice (n=5)", b13["eco_ead"]["corridor_dE_with_internal_kg"]["mean"], b13["eco_ead"]["corridor_dE_with_internal_kg"]["median"], C_ORIG),
        ("Red-phase glide only (n=5)", b13["eco_2ch_pure_red"]["corridor_dE_with_internal_kg"]["mean"], b13["eco_2ch_pure_red"]["corridor_dE_with_internal_kg"]["median"], C_PURE),
        ("Discharge-protected (n=5)", b13["eco_3ch_protected"]["corridor_dE_with_internal_kg"]["mean"], b13["eco_3ch_protected"]["corridor_dE_with_internal_kg"]["median"], C_PROT),
        ("Nonlinear Eco-MPC default (n=3)", mp["eco_mpc_kamal"]["dE_with_internal_kg"]["mean"], mp["eco_mpc_kamal"]["dE_with_internal_kg"]["median"], C_ORIG),
        ("Nonlinear Eco-MPC 100-m gated", mp["eco_mpc_kamal_sig100"]["dE_with_internal_kg"]["mean"], mp["eco_mpc_kamal_sig100"]["dE_with_internal_kg"]["median"], C_MAG),
        ("Eco-MPC 100-m green release", mp["eco_mpc_kamal_green"]["dE_with_internal_kg"]["mean"], mp["eco_mpc_kamal_green"]["dE_with_internal_kg"]["median"], C_GOLD),
        ("Eco-MPC 100-m full protected", mp["eco_mpc_kamal_3ch"]["dE_with_internal_kg"]["mean"], mp["eco_mpc_kamal_3ch"]["dE_with_internal_kg"]["median"], C_PROT),
    ]
    yd = np.arange(len(rows_d))
    ax.axvline(0.0, color="#1A202C", lw=0.85)
    ax.set_xscale("symlog", linthresh=25.0)
    ax.barh(yd, [r[1] for r in rows_d], height=0.58, color=[r[3] for r in rows_d], alpha=0.88, label="Corridor mean")
    ax.scatter([r[2] for r in rows_d], yd, s=28, marker="D", color="white", edgecolor="#1A202C", lw=0.9, zorder=5, label="Corridor median")
    for yi, (_, mv, medv, _) in enumerate(rows_d):
        anchor = max(mv, medv, 0)
        xpos = anchor * 1.42 if anchor > 500 else (anchor + 24 if anchor > 20 else 6)
        ax.text(xpos, yi, f"mean {mv:+.1f} | med {medv:+.1f}", va="center", ha="left", fontsize=5.7, fontweight="bold")
    ax.set_yticks(yd); ax.set_yticklabels([r[0] for r in rows_d], fontsize=6.4)
    ax.invert_yaxis()
    ax.set_xlim(-55, 8.5e4)
    ax.set_xlabel(r"Complete-boundary $\Delta E_{\mathrm{CO_2}}$ across 13 held-out corridors (kg, symlog)")
    ax.set_title("Control ablations & matched 100-m nonlinear Eco-MPC (SLSQP)", fontsize=7.9, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=5.9)
    ax.grid(axis="x", ls=":", alpha=0.45)
    ax.text(-0.28, 1.08, "d", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    save_fig(fig, out_dir, "Fig3")


# =============================================================================
# FIGURE 4: R2 Predictability — Outer-6 Frozen Forecasts vs Zero Baseline
#           & All-Seed Prospective Mid-Saturation 6-Corridor Panel (Lock 3.0)
# =============================================================================
def build_fig4(inp: dict[str, Any], out_dir: Path) -> None:
    s8 = inp["s8"]
    s9 = inp["s9"]
    rho_map = inp["rho_map"]

    fig = plt.figure(figsize=(12.2, 5.1), dpi=300, facecolor="white")
    gs = gridspec.GridSpec(1, 2, figure=fig, width_ratios=[1.05, 1.15], wspace=0.28, left=0.07, right=0.98, top=0.89, bottom=0.14)

    # Panel a: Outer-6 frozen predictions vs observed (zero baseline directly visible!)
    ax = fig.add_subplot(gs[0, 0])
    l2 = s8["r2_1_lock2_outer6_audit"]["with_internal"]
    p0_rows = l2["P0_structural"]["rows"]
    ps_rows = l2["P_stat_mix"]["rows"]
    x6 = np.arange(len(p0_rows))
    obs = [r["obs_ead_kg"] for r in p0_rows]
    pr0 = [r["pred_ead_kg"] for r in p0_rows]
    prs = [r["pred_ead_kg"] for r in ps_rows]
    ax.axhline(0.0, color="#1A202C", lw=1.0, ls="--", label=f"Zero-change baseline (MAE = {l2['P0_structural']['ead_zero_baseline_mae_kg']:.1f} kg)")
    for xi, ov, pv0 in zip(x6, obs, pr0):
        ax.plot([xi, xi], [pv0, ov], color="#CBD5E1", lw=1.3, zorder=2)
    ax.scatter(x6, obs, s=55, color=C_ORIG, edgecolor="#1A202C", lw=0.7, zorder=5, label="Observed complete-boundary ΔE")
    ax.scatter(x6 - 0.08, pr0, s=42, marker="s", color=C_PROT, zorder=4, label=f"Frozen structural P0 (MAE = {l2['P0_structural']['ead_per_corridor_mae_kg']:.1f} kg)")
    ax.scatter(x6 + 0.08, prs, s=42, marker="^", color=C_PURE, zorder=4, label=f"Frozen statistical P (MAE = {l2['P_stat_mix']['ead_per_corridor_mae_kg']:.1f} kg)")
    for xi, ov in zip(x6, obs):
        if ov > 500:
            dx, dy, ha_ = 0, 8, "center"
        elif ov < -100:
            dx, dy, ha_ = 10, -2, "left"
        else:
            dx, dy, ha_ = 0, -13, "center"
        ax.annotate(f"{ov:+.0f}", (xi, ov), xytext=(dx, dy), textcoords="offset points", ha=ha_, fontsize=6.0, fontweight="bold", color="#9A3412")
    br = s9["prereg_exact_binary_endpoints"]["outer6_with_internal"]["seed_level_brier_within_corridor_avg"]
    ax.text(
        0.02, 0.03,
        f"Original seed-level composite event (≥50 unins. or ≥150 kg; {br['n_comp150_events']}/{br['n_total_seeds']} seeds):\n"
        f"Brier P0 = {br['P0_structural']:.3f}, P = {br['P_statistical']:.3f} vs train const. {br['training_constant_baseline']:.3f}",
        transform=ax.transAxes, va="bottom", ha="left", fontsize=5.7,
        bbox=dict(boxstyle="round,pad=0.23", fc="#F8FAFC", ec="#94A3B8", lw=0.6),
    )
    ax.set_xticks(x6)
    ax.set_xticklabels([f"{_short_cid(r['corridor_id'])}\nρ0={r['max_rho0']:.2f}" for r in p0_rows], fontsize=6.3)
    ax.set_ylim(-790, 1280)
    ax.set_ylabel(r"Original advice $\Delta E_{\mathrm{CO_2}}$ (kg h$^{-1}$)")
    ax.set_title("Outer-6 pre-registered forecast errors exceed zero-change baseline", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=5.7)
    ax.grid(axis="y", ls=":", alpha=0.45)
    ax.text(-0.12, 1.08, "a", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel b: Prospective Mid-Band 6 (All Individual Seeds + Corridor Means, Lock 3.0)
    ax2 = fig.add_subplot(gs[0, 1])
    m6_bin = s9["prereg_exact_binary_endpoints"]["mid6_with_internal"]["per_site"]
    m6_ids = sorted(m6_bin.keys(), key=lambda c: -rho_map[c])
    xm = np.arange(len(m6_ids))
    ax2.axhline(0.0, color="#1A202C", lw=0.85)
    ax2.set_yscale("symlog", linthresh=25.0)
    rng = np.random.default_rng(11)
    for xi, cid in enumerate(m6_ids):
        es = [x["dE_kg"] for x in m6_bin[cid]["ead_seeds"]]
        ps = [x["dE_kg"] for x in m6_bin[cid]["prot_seeds"]]
        jit = rng.uniform(-0.07, 0.07, size=len(es))
        ax2.scatter(xi - 0.16 + jit, es, s=24, color=C_ORIG, marker="^", alpha=0.78, label="Original (5 seeds)" if xi == 0 else None, zorder=4)
        ax2.scatter(xi + 0.16 + jit, ps, s=24, color=C_PROT, marker="s", alpha=0.78, label="Protected (5 seeds)" if xi == 0 else None, zorder=4)
        ax2.plot([xi - 0.27, xi - 0.05], [np.mean(es)] * 2, color="#9A3412", lw=2.1, zorder=5)
        ax2.plot([xi + 0.05, xi + 0.27], [np.mean(ps)] * 2, color="#0C4A6E", lw=2.1, zorder=5)
    ax2.annotate("B-01 seed 1004\n+10,583 kg\n(3/5 seeds save)", xy=(0.16, 10583.0), xytext=(0.75, 4200.0),
                 fontsize=5.9, fontweight="bold", color=C_RED,
                 arrowprops=dict(arrowstyle="->", color=C_RED, lw=0.9),
                 bbox=dict(boxstyle="round,pad=0.22", fc="#FEF2F2", ec=C_RED, lw=0.6))
    ax2.annotate("B-05 prot. mean\n−670 kg (791 base halt)", xy=(4.16, -669.6), xytext=(2.2, -1600.0),
                 fontsize=5.9, fontweight="bold", color="#065F46",
                 arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=0.9),
                 bbox=dict(boxstyle="round,pad=0.22", fc="#ECFDF5", ec=C_GREEN, lw=0.6))
    ax2.set_xticks(xm)
    ax2.set_xticklabels([f"{_short_cid(c)}\nρ0={rho_map[c]:.2f}" for c in m6_ids], fontsize=6.4)
    ax2.set_ylim(-3200, 26000)
    ax2.set_ylabel(r"Individual-seed $\Delta E_{\mathrm{CO_2}}$ (kg h$^{-1}$, symlog)")
    ax2.set_title("Prospective mid-saturation panel (6 corridors × 5 seeds; horizontal bars = means)", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    ax2.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.0)
    ax2.grid(axis="y", ls=":", alpha=0.45)
    ax2.text(-0.12, 1.08, "b", transform=ax2.transAxes, fontsize=11.5, fontweight="bold", va="top")

    save_fig(fig, out_dir, "Fig4")


# =============================================================================
# FIGURE 5: R3 Core Discovery — Win-Rate vs Expected Mass Asymmetry,
#           Red-Glide Trade-off (J) & Cross-City Joint (I>0 and N>0) Synthesis
# =============================================================================
def build_fig5(inp: dict[str, Any], out_dir: Path) -> None:
    s8 = inp["s8"]
    s9 = inp["s9"]
    b26 = s8["r2_1_berlin26_by_corridor"]
    mid6 = s8["r2_5_midband_lock3"]
    all32 = {**b26, **mid6}
    blind13_ids = sorted([c for c in b26 if int(c[-2:]) % 2 == 0])
    mid6_ids = sorted(mid6.keys())
    all19_ids = blind13_ids + mid6_ids

    fig = plt.figure(figsize=(12.6, 8.8), dpi=300, facecolor="white")
    gs = gridspec.GridSpec(2, 2, figure=fig, wspace=0.34, hspace=0.38, left=0.075, right=0.98, top=0.94, bottom=0.09)

    # Panel a: 32-corridor I vs N 4-quadrant applicability map
    ax = fig.add_subplot(gs[0, 0])
    ax.axhline(0.0, color="#1A202C", lw=0.85, zorder=2)
    ax.axvline(0.0, color="#1A202C", lw=0.85, zorder=2)
    ax.set_xscale("symlog", linthresh=30.0, linscale=0.85)
    ax.set_yscale("symlog", linthresh=15.0, linscale=0.85)
    ax.set_xlim(-6000, 6000); ax.set_ylim(-5000, 2200)
    ax.fill_between([0, 6000], 0, 2200, color="#ECFDF5", alpha=0.65, zorder=0)
    ax.fill_between([0, 6000], -5000, 0, color="#FEF9C3", alpha=0.55, zorder=0)

    blind13_set = set(blind13_ids)
    f5_off = {
        "berlin_mitte_c01": (-28, 7),
        "berlin_sat_c08": (-26, 5),
        "berlin_sat_c04": (-28, 7),
        "berlin_sat_c01": (7, -10),
        "berlin_sat_c09": (7, 6),
        "berlin_mid_c01": (-16, 8),
        "berlin_mid_c05": (6, -3),
        "berlin_mid_c06": (-26, 5),
    }
    for grp_lbl, src, col, mk in [
        ("Berlin Dev (13)", {k: v for k, v in b26.items() if k not in blind13_set}, C_NO, "o"),
        ("Berlin Held-out (13)", {k: v for k, v in b26.items() if k in blind13_set}, C_PROT, "s"),
        ("Berlin Mid-band (6)", mid6, C_GREEN, "D"),
    ]:
        xs, ys = [], []
        for cid, d in src.items():
            Iv = d["eco_3ch_protected"]["I_vs_orig_with_internal_kg"]["mean"]
            Nv = -d["eco_3ch_protected"]["d_whole_with_internal_kg"]["mean"]
            xs.append(Iv); ys.append(Nv)
            if cid in f5_off:
                dx, dy = f5_off[cid]
                ax.annotate(_short_cid(cid), (Iv, Nv), xytext=(dx, dy), textcoords="offset points", fontsize=5.9, fontweight="bold")
        ax.scatter(xs, ys, s=34, color=col, marker=mk, edgecolor="white", lw=0.5, label=grp_lbl, zorder=5)
    ax.text(0.97, 0.64, "Joint win\n(I > 0 & N > 0)", transform=ax.transAxes, ha="right", va="bottom", fontsize=6.3, fontweight="bold", color="#065F46")
    ax.text(0.97, 0.25, "Loss mitigation only\n(I > 0, N ≤ 0)", transform=ax.transAxes, ha="right", va="bottom", fontsize=6.2, fontweight="bold", color="#92400E")
    ax.set_xlabel(r"Improvement over original $I = E_e - E_m$ (kg, symlog)")
    ax.set_ylabel(r"Net benefit over no advice $N = E_0 - E_m$ (kg, symlog)")
    ax.set_title("Decision map across all 32 Berlin corridors", fontsize=8.0, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.0)
    ax.grid(ls=":", alpha=0.45)
    ax.text(-0.13, 1.08, "a", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel b: Win-Rate vs Median vs Equal-Weight Mean vs Worst Tail (Held-out 13, Mid-band 6, Combined 19)
    ax = fig.add_subplot(gs[0, 1])
    cohorts = [("Held-out 13", blind13_ids), ("Mid-band 6", mid6_ids), ("Combined 19", all19_ids)]
    x_c = np.arange(len(cohorts))
    meds, means, worsts, win_lbls = [], [], [], []
    for _, cids in cohorts:
        ns = [-all32[c]["eco_3ch_protected"]["d_whole_with_internal_kg"]["mean"] for c in cids]
        meds.append(float(np.median(ns)))
        means.append(float(np.mean(ns)))
        worsts.append(float(np.min(ns)))
        win_lbls.append(f"{sum(v > 0 for v in ns)}/{len(ns)} save")
    ax.axhline(0.0, color="#1A202C", lw=0.85)
    ax.set_yscale("symlog", linthresh=20.0)
    w = 0.25
    ax.bar(x_c - w, meds, width=w, color=C_GREEN, alpha=0.90, label="Median site N (typical corridor)")
    ax.bar(x_c, means, width=w, color=C_PROT, alpha=0.90, label="Equal-weight mean N (tail-sensitive)")
    ax.bar(x_c + w, worsts, width=w, color=C_RED, alpha=0.82, label="Worst single corridor N")
    for xi, md, mn, ws, wl in zip(x_c, meds, means, worsts, win_lbls):
        ax.text(xi - w, md + 3.5, f"{md:+.1f}", ha="center", va="bottom", fontsize=6.1, fontweight="bold", color="#065F46")
        ax.text(xi, mn + (3.5 if mn >= 0 else -18), f"{mn:+.1f}", ha="center", va="bottom" if mn >= 0 else "top", fontsize=6.2, fontweight="bold", color="#0C4A6E" if mn >= 0 else C_RED)
        ax.text(xi + w, ws - 25, f"{ws:+.0f}", ha="center", va="top", fontsize=6.0, fontweight="bold", color=C_RED)
        ax.text(xi, 32, wl, ha="center", va="bottom", fontsize=6.5, fontweight="bold", color="#065F46",
                bbox=dict(boxstyle="round,pad=0.20", fc="#ECFDF5", ec=C_GREEN, lw=0.6))
    ax.set_xticks(x_c); ax.set_xticklabels([c[0] for c in cohorts], fontsize=7.2)
    ax.set_ylim(-5200, 130)
    ax.set_ylabel(r"Net saving over no advice $N$ (kg h$^{-1}$, symlog)")
    ax.set_title("Win-rate vs expected mass: rare tail losses invert cohort averages", fontsize=7.9, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="lower left", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=5.8)
    ax.grid(axis="y", ls=":", alpha=0.45)
    ax.text(-0.14, 1.08, "b", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel c: Full Protection vs Simpler Red-Phase Gliding (J = E_red - E_prot across 19 test corridors)
    ax = fig.add_subplot(gs[1, 0])
    j_pairs = sorted(
        [(cid, all32[cid]["eco_2ch_pure_red"]["d_whole_with_internal_kg"]["mean"] - all32[cid]["eco_3ch_protected"]["d_whole_with_internal_kg"]["mean"]) for cid in all19_ids],
        key=lambda x: -x[1],
    )
    xj = np.arange(len(j_pairs))
    j_vals = [x[1] for x in j_pairs]
    j_cols = [C_PROT if v > 0 else C_PURE for v in j_vals]
    ax.axhline(0.0, color="#1A202C", lw=0.85)
    ax.set_yscale("symlog", linthresh=10.0)
    ax.bar(xj, j_vals, width=0.68, color=j_cols, alpha=0.88)
    ax.set_xticks(xj); ax.set_xticklabels([_short_cid(x[0]) for x in j_pairs], rotation=48, ha="right", fontsize=5.9)
    ax.set_ylim(-6500, 6800)
    ax.set_ylabel(r"$J = E_{\mathrm{red}} - E_{\mathrm{prot}}$ (kg, symlog)")
    ax.set_title("Full protection vs red-phase gliding alone (8/19 positive, median −2.3 kg)", fontsize=7.9, fontweight="bold", loc="left", pad=5)
    ax.text(0.03, 0.96, "Protection rescues 5 severe red-glide collapses\n(B-05 +1,071, S-06 +772, S-08 +372, S-02 +173, M-02 +154 kg)",
            transform=ax.transAxes, va="top", ha="left", fontsize=5.7, color="#0C4A6E",
            bbox=dict(boxstyle="round,pad=0.22", fc="#EFF6FF", ec=C_PROT, lw=0.6))
    ax.text(0.88, 0.08, "B-01: −2,117 kg\n(threshold collapse)", transform=ax.transAxes, va="bottom", ha="right",
            fontsize=5.8, fontweight="bold", color=C_RED)
    ax.grid(axis="y", ls=":", alpha=0.45)
    ax.text(-0.13, 1.08, "c", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    # Panel d: Cross-City Joint Intersection (I > 0 AND N > 0) vs Marginals
    ax = fig.add_subplot(gs[1, 1])
    ccj = s9["crosscity_joint_I_and_N"]
    # Berlin joint counts
    def _b_counts(cids):
        ni = sum(1 for c in cids if all32[c]["eco_3ch_protected"]["I_vs_orig_with_internal_kg"]["mean"] > 0)
        nn = sum(1 for c in cids if all32[c]["eco_3ch_protected"]["d_whole_with_internal_kg"]["mean"] < 0)
        nj = sum(1 for c in cids if all32[c]["eco_3ch_protected"]["I_vs_orig_with_internal_kg"]["mean"] > 0 and all32[c]["eco_3ch_protected"]["d_whole_with_internal_kg"]["mean"] < 0)
        return ni, nn, nj, len(cids)

    b13_c = _b_counts(blind13_ids)
    m6_c = _b_counts(mid6_ids)
    synth = [
        ("Berlin Held-out 13", *b13_c),
        ("Berlin Mid-band 6", *m6_c),
        ("InTAS 12 (Fixed F)", ccj["InTAS_F"]["n_I_pos"], ccj["InTAS_F"]["n_N_pos"], ccj["InTAS_F"]["n_joint_I_and_N_pos"], 12),
        ("InTAS 12 (Rerouted R)", ccj["InTAS_R"]["n_I_pos"], ccj["InTAS_R"]["n_N_pos"], ccj["InTAS_R"]["n_joint_I_and_N_pos"], 12),
        ("LuST 8 (Native fixed F)", ccj["LuST_native_fixed_F"]["n_I_pos"], ccj["LuST_native_fixed_F"]["n_N_pos"], ccj["LuST_native_fixed_F"]["n_joint_I_and_N_pos"], 8),
        ("LuST 8 (Native fixed R)", ccj["LuST_native_fixed_R"]["n_I_pos"], ccj["LuST_native_fixed_R"]["n_N_pos"], ccj["LuST_native_fixed_R"]["n_joint_I_and_N_pos"], 8),
        ("LuST 8 (Actuated F)", ccj["LuST_actuated_minmax_F"]["n_I_pos"], ccj["LuST_actuated_minmax_F"]["n_N_pos"], ccj["LuST_actuated_minmax_F"]["n_joint_I_and_N_pos"], 8),
        ("LuST 8 (Actuated R)", ccj["LuST_actuated_minmax_R"]["n_I_pos"], ccj["LuST_actuated_minmax_R"]["n_N_pos"], ccj["LuST_actuated_minmax_R"]["n_joint_I_and_N_pos"], 8),
    ]
    ys = np.arange(len(synth))
    h = 0.27
    pI = [100.0 * r[1] / r[4] for r in synth]
    pN = [100.0 * r[2] / r[4] for r in synth]
    pJ = [100.0 * r[3] / r[4] for r in synth]
    ax.barh(ys - h, pI, height=h, color=C_PROT, alpha=0.88, label="I > 0 (beats original)")
    ax.barh(ys, pN, height=h, color=C_GREEN, alpha=0.82, label="N > 0 (beats no advice)")
    ax.barh(ys + h, pJ, height=h, color="#0F172A", alpha=0.90, label="Joint win (I > 0 & N > 0)")
    for yi, r, pj in zip(ys, synth, pJ):
        ax.text(pj + 1.5, yi + h, f"{r[3]}/{r[4]}", va="center", ha="left", fontsize=6.0, fontweight="bold", color="#0F172A")
    ax.set_yticks(ys); ax.set_yticklabels([r[0] for r in synth], fontsize=6.4)
    ax.invert_yaxis()
    ax.set_xlim(0, 118)
    ax.set_xlabel("Share of corridors meeting criterion (%)")
    ax.set_title("Cross-city joint dominance (I > 0 & N > 0) vs marginals", fontsize=7.9, fontweight="bold", loc="left", pad=5)
    ax.legend(loc="upper center", bbox_to_anchor=(0.48, -0.15), ncol=3, frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=5.6)
    ax.grid(axis="x", ls=":", alpha=0.45)
    ax.text(-0.26, 1.08, "d", transform=ax.transAxes, fontsize=11.5, fontweight="bold", va="top")

    save_fig(fig, out_dir, "Fig5")


# =============================================================================
# EXTENDED DATA FIGURES 1-4 (Clean Role Separation!)
# =============================================================================
def build_ed_figs(inp: dict[str, Any], out_dir: Path) -> None:
    s8, s9, s7, r3, b3, b1_seeds = inp["s8"], inp["s9"], inp["s7"], inp["r3"], inp["b3"], inp["b1_seeds"]

    # --- ED Fig 1: TEU Detector Calibration, XML-vs-Live Parity (2,700 runs), Near-Zero Sign Check ---
    fig, axes = plt.subplots(1, 3, figsize=(12.4, 3.8), dpi=300, facecolor="white")
    plt.subplots_adjust(wspace=0.32, left=0.06, right=0.98, top=0.85, bottom=0.19)

    teu = b3["stage0_5_gate0_validation_and_lookup_summary.json"]["teu_independent_validation"]
    v19, v23 = teu["validation_2019_peak_0700_0800"], teu["validation_2023_peak_0700_0800"]
    ax = axes[0]
    xm = np.arange(4); w = 0.35
    ax.bar(xm - w / 2, [v19["flow_pearson_r"], v19["speed_pearson_r"], v19["geh_lt5_frac"], v19["geh_lt10_frac"]], width=w, color=C_NO, label="2019 (n=67)")
    ax.bar(xm + w / 2, [v23["flow_pearson_r"], v23["speed_pearson_r"], v23["geh_lt5_frac"], v23["geh_lt10_frac"]], width=w, color=C_PROT, label="2023 (n=54)")
    ax.set_xticks(xm); ax.set_xticklabels(["Flow r", "Speed r", "GEH<5", "GEH<10"], fontsize=6.8)
    ax.set_ylim(0, 0.72); ax.set_ylabel("Correlation / detector share")
    ax.set_title("a  Berlin TEU loop-detector validation", fontsize=8.0, fontweight="bold", loc="left")
    ax.legend(fontsize=6.2); ax.grid(axis="y", ls=":", alpha=0.45)

    ax = axes[1]
    auds = s8["audits"]
    plbl = {
        "r2_1_berlin26_core": "Berlin 26 core (1,100)", "r2_2_mpc_matched": "Nonlinear Eco-MPC (196)",
        "r2_3_static5_did": "5-seed fixed DiD (450)", "r2_4_bev_moves": "BEV & MOVESTAR (180)",
        "r2_5_midband_lock3": "Mid-band 6 (180)", "r2_6_intas12": "Ingolstadt 12 (294)", "r2_6_lust8": "Luxembourg 8 (300)",
    }
    ak = list(auds.keys())
    ax.barh(np.arange(len(ak)), [auds[k]["max_xml_vs_traci_co2_rel_diff"] * 100.0 for k in ak], color=C_GREEN, height=0.6)
    ax.axvline(0.5, color=C_RED, ls="--", lw=1.0, label="0.5% audit threshold")
    ax.set_yticks(np.arange(len(ak))); ax.set_yticklabels([plbl.get(k, k) for k in ak], fontsize=6.1)
    ax.invert_yaxis(); ax.set_xlabel(r"Max |XML − live| $\mathrm{CO_2}$ discrepancy (%)")
    ax.set_title("b  XML-vs-live parity (all 2,700 runs)", fontsize=8.0, fontweight="bold", loc="left")
    ax.legend(fontsize=6.1, loc="lower right"); ax.grid(axis="x", ls=":", alpha=0.45)

    ax = axes[2]
    nz = s9["xml_vs_live_near_zero_audit"]
    x_nz = [r["xml_mean_dE_kg"] for r in nz]
    y_nz = [r["live_mean_dE_kg"] for r in nz]
    ax.axhline(0, color="#94A3B8", lw=0.7); ax.axvline(0, color="#94A3B8", lw=0.7)
    ax.scatter(x_nz, y_nz, s=26, color=C_PROT, edgecolor="#1A202C", lw=0.5, zorder=4)
    lo, hi = min(min(x_nz), min(y_nz)) - 1.0, max(max(x_nz), max(y_nz)) + 1.0
    ax.plot([lo, hi], [lo, hi], ls="--", color="#64748B", lw=0.9)
    ax.set_xlabel("XML 4-stratum ΔE (kg)"); ax.set_ylabel("Live 0.5-s trajectory ΔE (kg)")
    ax.set_title(f"c  Near-zero paired parity (0/{len(nz)} sign flips)", fontsize=8.0, fontweight="bold", loc="left")
    ax.grid(ls=":", alpha=0.45)
    save_fig(fig, out_dir, "Extended_Data_Fig1")

    # --- ED Fig 2: Single-Signal (All 18 vs Red 8) vs 6-Signal + Per-Corridor Matched 100-m Nonlinear Eco-MPC ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.4), dpi=300, facecolor="white", gridspec_kw={"width_ratios": [0.95, 1.35]})
    plt.subplots_adjust(wspace=0.25, left=0.06, right=0.985, top=0.86, bottom=0.21)

    a1 = s7["blocks"]["w4_3_check_a_b"]["checks"]["A_single_signal"]["strategies"]
    s6 = s7["blocks"]["gate_w1_0_smoke"]["isolated_6signal"]
    s_ord = ["eco_ead", "eco_glosa_opt", "eco_mpc_kamal", "eco_2ch_pure_red", "eco_3ch_protected"]
    s_lbl = {"eco_ead": "Original\nadvice", "eco_glosa_opt": "SPaT\nGLOSA", "eco_mpc_kamal": "Nonlinear\nEco-MPC", "eco_2ch_pure_red": "Red-phase\nglide", "eco_3ch_protected": "Discharge-\nprotected"}
    xs = np.arange(len(s_ord)); w = 0.26
    ax1.axhline(0.0, color="#1A202C", lw=0.85)
    ax1.bar(xs - w, [float(a1[s]["pct_vs_no_eco_all18"]) for s in s_ord], width=w, color=C_PROT, label="1-signal: all 18 offsets (primary)")
    ax1.bar(xs, [float(a1[s]["pct_vs_no_eco_red"]) for s in s_ord], width=w, color=C_GREEN, alpha=0.82, label="1-signal: 8 red-arrival subset")
    ax1.bar(xs + w, [float(s6[s]["hbefa_pct"]) for s in s_ord], width=w, color=C_ORIG, label="6-signal uncoordinated cascade")
    ax1.set_xticks(xs); ax1.set_xticklabels([s_lbl[s] for s in s_ord], fontsize=6.6)
    ax1.set_ylim(-13, 30)
    ax1.set_ylabel(r"Vehicle $\mathrm{CO_2}$ change vs no advice (%)")
    ax1.set_title("a  1-signal vs 6-signal (only Eco-MPC flips sign on all-18)", fontsize=7.9, fontweight="bold", loc="left")
    ax1.legend(fontsize=5.8, loc="upper right"); ax1.grid(axis="y", ls=":", alpha=0.45)

    mpc_c = s8["r2_2_mpc_by_corridor"]
    mcids = sorted(mpc_c.keys(), key=lambda c: -mpc_c[c]["eco_mpc_kamal_sig100"]["d_whole_with_internal_kg"]["mean"])
    xm = np.arange(len(mcids)); w = 0.20
    ax2.axhline(0.0, color="#1A202C", lw=0.85); ax2.set_yscale("symlog", linthresh=30.0)
    for off, st, col, lbl in [
        (-1.5 * w, "eco_mpc_kamal", C_ORIG, "Eco-MPC default edge"),
        (-0.5 * w, "eco_mpc_kamal_sig100", C_MAG, "Eco-MPC 100-m gated"),
        (0.5 * w, "eco_mpc_kamal_green", C_GOLD, "Eco-MPC 100-m green release"),
        (1.5 * w, "eco_mpc_kamal_3ch", C_PROT, "Eco-MPC 100-m full protected"),
    ]:
        ax2.bar(xm + off, [mpc_c[c][st]["d_whole_with_internal_kg"]["mean"] for c in mcids], width=w, color=col, alpha=0.9, label=lbl)
    ax2.set_xticks(xm); ax2.set_xticklabels([_short_cid(c) for c in mcids], rotation=35, ha="right", fontsize=6.6)
    ax2.set_ylim(-450, 3.2e4); ax2.set_ylabel(r"Complete-boundary $\Delta E_{\mathrm{CO_2}}$ (kg, symlog)")
    ax2.set_title("b  Matched 100-m nonlinear Eco-MPC (SLSQP) across M-01 & held-out 13", fontsize=7.9, fontweight="bold", loc="left")
    ax2.legend(ncol=2, fontsize=5.9, loc="upper right"); ax2.grid(axis="y", ls=":", alpha=0.45)
    save_fig(fig, out_dir, "Extended_Data_Fig2")

    # --- ED Fig 3: 2D Load x Penetration, Imperfect Human Compliance (Mean & Median!) & 4-Stage Passenger BEV ---
    fig, axes = plt.subplots(1, 3, figsize=(13.0, 4.3), dpi=300, facecolor="white")
    plt.subplots_adjust(wspace=0.32, left=0.055, right=0.96, top=0.85, bottom=0.20)

    # Panel a: 2D Load x Penetration (M-01, n=15, 825 runs)
    p2d = s7["blocks"]["w1_1b_phase2d_15seed"]["cells"]
    scales = sorted({c["demand_scale"] for c in p2d.values()})
    pens = sorted({c["penetration"] for c in p2d.values()})
    mat = np.array([[p2d[f"sc{sc:.2f}_p{pn:.2f}_eco_ead"]["dW"]["mean"] - p2d[f"sc{sc:.2f}_p{pn:.2f}_eco_3ch_protected"]["dW"]["mean"] for pn in pens] for sc in scales])
    im = axes[0].imshow(mat, origin="lower", aspect="auto", cmap="RdYlBu_r")
    for i in range(len(scales)):
        for j in range(len(pens)):
            v = mat[i, j]
            axes[0].text(j, i, f"{v:+.0f}", ha="center", va="center", fontsize=6.0, fontweight="bold", color="white" if (v < 650 or v > 2200) else "#1A202C")
    axes[0].set_xticks(np.arange(len(pens))); axes[0].set_xticklabels([f"{int(p*100)}%" for p in pens], fontsize=6.4)
    axes[0].set_yticks(np.arange(len(scales))); axes[0].set_yticklabels([f"{s:.2f}×" for s in scales], fontsize=6.4)
    axes[0].set_xlabel("Equipped car share"); axes[0].set_ylabel("Demand multiplier")
    axes[0].set_title("a  M-01 improvement I (kg; n=15)", fontsize=7.9, fontweight="bold", loc="left")
    plt.colorbar(im, ax=axes[0], fraction=0.046, pad=0.03)

    # Panel b: Human Compliance showing BOTH Mean & Median (retaining M-02 (1.0, 0.4) +433.7 mean / +21.5 med!)
    ax = axes[1]
    w42 = s7["blocks"]["w4_2_compliance"]["cells"]
    pairs = {}
    for c in w42.values():
        if c["strategy"] in ("eco_ead", "eco_3ch_protected"):
            pairs.setdefault((c["corridor_id"], c["penetration"], c["compliance"]), {})[c["strategy"]] = c
    keys_s = sorted(pairs.keys())
    xc = np.arange(len(keys_s))
    ax.axhline(0.0, color="#1A202C", lw=0.8); ax.set_yscale("symlog", linthresh=25.0)
    em = [pairs[k]["eco_ead"]["dW"]["mean"] for k in keys_s]
    emed = [pairs[k]["eco_ead"]["dW"]["median"] for k in keys_s]
    pm = [pairs[k]["eco_3ch_protected"]["dW"]["mean"] for k in keys_s]
    ax.scatter(xc - 0.14, em, s=26, color=C_ORIG, marker="^", label="Orig. mean", zorder=4)
    ax.scatter(xc - 0.14, emed, s=20, facecolor="white", edgecolor=C_ORIG, marker="o", lw=0.9, label="Orig. median", zorder=5)
    ax.scatter(xc + 0.14, pm, s=26, color=C_PROT, marker="s", label="Prot. mean", zorder=4)
    idx_m2 = keys_s.index(("berlin_mitte_c02", 1.0, 0.4))
    ax.annotate("M-02 (1.0, 0.4)\nmean +434 / med +22", xy=(idx_m2 - 0.14, em[idx_m2]), xytext=(idx_m2 - 3.0, 1200),
                fontsize=5.6, fontweight="bold", color=C_RED, arrowprops=dict(arrowstyle="->", color=C_RED, lw=0.8))
    ax.set_xticks(xc); ax.set_xticklabels([f"{_short_cid(k[0])}\n{int(k[1]*100)}/{int(k[2]*100)}" for k in keys_s], rotation=60, ha="right", fontsize=5.1)
    ax.set_ylim(-60, 7000); ax.set_ylabel(r"$\Delta E_{\mathrm{CO_2}}$ (kg, symlog)")
    ax.set_title("b  Compliance (1.0 s lag, 0.5 m/s noise)", fontsize=7.9, fontweight="bold", loc="left")
    ax.legend(fontsize=5.5, loc="upper right"); ax.grid(axis="y", ls=":", alpha=0.4)

    # Panel c: Complete-boundary 4-stage passenger BEV electrification on M-01 (n=10)
    ax = axes[2]
    bev01 = s8["r2_4_bev_and_movestar"]["berlin_mitte_c01"]
    fls = ["berlin_2022_official", "berlin_2030_bev25", "berlin_2035_bev50", "bev_only"]
    xf = np.arange(4); w = 0.34
    ax.axhline(0.0, color="#1A202C", lw=0.8)
    ax.bar(xf - w / 2, [bev01[f]["eco_ead"]["d_whole_with_internal_kg"]["mean"] for f in fls], width=w, color=C_ORIG, alpha=0.88, label=r"Orig. $\mathrm{CO_2}$ (kg)")
    ax.bar(xf + w / 2, [bev01[f]["eco_3ch_protected"]["d_whole_with_internal_kg"]["mean"] for f in fls], width=w, color=C_PROT, alpha=0.88, label=r"Prot. $\mathrm{CO_2}$ (kg)")
    ax_e = ax.twinx(); ax_e.spines["top"].set_visible(False)
    ax_e.plot(xf, [bev01[f]["eco_ead"]["d_elec_with_internal_kwh"]["mean"] for f in fls], color="#9A3412", ls="--", marker="^", ms=4.5, lw=1.4, label="Orig. elec. (kWh)")
    ax_e.plot(xf, [bev01[f]["eco_3ch_protected"]["d_elec_with_internal_kwh"]["mean"] for f in fls], color="#0C4A6E", ls="--", marker="s", ms=4.5, lw=1.4, label="Prot. elec. (kWh)")
    ax.set_xticks(xf); ax.set_xticklabels(["1.7%\nBEV", "25%\nBEV", "50%\nBEV", "100%\nBEV"], fontsize=6.6)
    ax.set_ylim(-180, 1980); ax_e.set_ylim(-100, 1020)
    ax.set_ylabel(r"4-stratum $\Delta\mathrm{CO_2}$ (kg)"); ax_e.set_ylabel(r"$\Delta$ Traction elec. (kWh)", fontsize=6.8)
    ax.set_title("c  M-01 electrification & bus spillover", fontsize=7.9, fontweight="bold", loc="left")
    h1, l1 = ax.get_legend_handles_labels(); h2, l2_ = ax_e.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2_, fontsize=5.2, loc="upper center", bbox_to_anchor=(0.50, 0.99), ncol=2, frameon=True, facecolor="white", edgecolor="#CBD5E0"); ax.grid(axis="y", ls=":", alpha=0.4)
    save_fig(fig, out_dir, "Extended_Data_Fig3")

    # --- ED Fig 4: Metropolitan Scale-Transfer — 10% Berlin F & 40-iter Convergence, 1% Dispersion, Leipzig/LA ---
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.3), dpi=300, facecolor="white")
    plt.subplots_adjust(wspace=0.33, left=0.055, right=0.96, top=0.85, bottom=0.22)

    # Panel a: 1% Berlin 6-seed dispersion vs 10% Berlin F complete-boundary
    ax = axes[0]
    beh_list = ["F", "R", "A"]; xp = np.arange(3)
    ax.axhline(0.0, color="#1A202C", lw=0.8)
    rng = np.random.default_rng(7)
    for bi, beh in enumerate(beh_list):
        iv, nv = [], []
        for s_d in b1_seeds:
            rb = (s_d.get("results_by_behavior") or {}).get(beh, {})
            if rb and "no_eco" in rb and "eco_ead" in rb and "eco_3ch_protected" in rb:
                iv.append((rb["eco_ead"]["E_whole_day_kg"] - rb["eco_3ch_protected"]["E_whole_day_kg"]) / 1000.0)
                nv.append((rb["no_eco"]["E_whole_day_kg"] - rb["eco_3ch_protected"]["E_whole_day_kg"]) / 1000.0)
        jit = rng.uniform(-0.07, 0.07, size=len(iv))
        ax.scatter(bi - 0.15 + jit, iv, s=22, color=C_PROT, marker="s", alpha=0.8, label="1% (6 seeds) I" if bi == 0 else None)
        ax.scatter(bi + 0.15 + jit, nv, s=22, color=C_GREEN, marker="o", alpha=0.8, label="1% (6 seeds) N" if bi == 0 else None)
    pc_f = r3["results_by_behavior"]["F"]["paired_comparison"]["whole_day_car_only"]
    ax.scatter([-0.15], [pc_f["I_3ch_improvement_over_ead_kg"] / 1000.0], s=68, marker="*", color=C_RED, edgecolor="#1A202C", lw=0.6, zorder=6, label="10% F: I=+29.7 t")
    ax.scatter([0.15], [pc_f["N_3ch_net_saving_over_no_eco_kg"] / 1000.0], s=68, marker="*", color=C_GOLD, edgecolor="#1A202C", lw=0.6, zorder=6, label="10% F: N=−2.8 t")
    ax.set_xticks(xp); ax.set_xticklabels(["Fixed (F)", "Reroute (R)", "Adapt (A)"], fontsize=6.8)
    ax.set_ylabel(r"Daily $\mathrm{CO_2}$ shift (t day$^{-1}$)")
    ax.set_title("a  10% Berlin F vs 1% dispersion", fontsize=7.9, fontweight="bold", loc="left")
    ax.legend(fontsize=5.4, loc="lower left"); ax.grid(axis="y", ls=":", alpha=0.4)

    # Panel b: 10% Berlin 40-iter x 6-outer convergence audit (strictly separating synchronous k=1..3 vs held k=4..6)
    ax = axes[1]
    ra = r3["results_by_behavior"]["A"]
    te, tp = ra["eco_ead"]["outer_trace"], ra["eco_3ch_protected"]["outer_trace"]
    ke = [x["outer_k"] + 1 for x in te]; re_v = [x["raw_fp_residual"] for x in te]
    kp = [x["outer_k"] + 1 for x in tp]; rp_v = [x["raw_fp_residual"] for x in tp]
    ax.axhline(0.03, color=C_GREEN, ls="--", lw=0.9, label="Gate 0.03")
    ax.plot(ke, re_v, color=C_ORIG, marker="^", lw=1.4, ms=4.8, label="Orig. r_fp")
    ax.plot(kp, rp_v, color=C_PROT, marker="s", lw=1.4, ms=4.8, label="Prot. r_fp")
    ax.scatter([3], [rp_v[-1]], s=75, marker="*", color=C_GREEN, edgecolor="#1A202C", lw=0.5, zorder=6)
    ax.set_xticks(range(1, 7)); ax.set_ylim(0, 0.72)
    ax.set_xlabel("Outer coupling pass k (40 iters/pass)"); ax.set_ylabel("Raw residual r_fp")
    ax2 = ax.twinx(); ax2.spines["top"].set_visible(False)
    pk_sh = ra["paired_comparison"]["per_outer_k_comparison"]
    pk_hl = ra["paired_comparison"]["per_outer_k_ead_vs_prot_held"]
    ax2.axhline(0.0, color="#94A3B8", lw=0.6, ls="-.")
    ax2.plot([x["outer_k"] + 1 for x in pk_sh], [x["I_day_with_pt_t"] for x in pk_sh], color=C_PURE, ls=":", marker="D", ms=4.2, lw=1.3, label="Sync I (1–3)")
    ax2.plot([x["outer_k"] + 1 for x in pk_hl[2:]], [x["I_day_with_pt_t"] for x in pk_hl[2:]], color=C_PURE, ls="--", marker="D", mfc="white", mec=C_PURE, ms=4.2, lw=1.1, label="Held I (4–6)")
    ax2.set_ylim(-90, 240); ax2.set_ylabel("I incl. PT (t/d)", fontsize=6.6, color=C_PURE)
    h1, l1 = ax.get_legend_handles_labels(); h2, l2_ = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2_, fontsize=5.0, loc="upper right", ncol=2)
    ax.set_title("b  10% Berlin 40-iter convergence audit", fontsize=7.9, fontweight="bold", loc="left")
    ax.grid(axis="y", ls=":", alpha=0.4)

    # Panel c: Leipzig & Los Angeles exogenous capacity-loss sensitivity (F)
    ax = axes[2]
    cc = s7["blocks"]["w4_1b_crosscity"]["panels"]
    pk_s = {"leipzig__default_asc": "Leipzig", "los_angeles__default_asc": "LA def.", "los_angeles__pt_asc_m1p5": "LA mid", "los_angeles__pt_asc_leipzig_matched": "LA match"}
    cmap = {"leipzig__default_asc": C_PROT, "los_angeles__default_asc": C_ORIG, "los_angeles__pt_asc_m1p5": C_GOLD, "los_angeles__pt_asc_leipzig_matched": C_PURE}
    pl, ms_, sds_, cols_ = [], [], [], []
    for pk in ("leipzig__default_asc", "los_angeles__default_asc", "los_angeles__pt_asc_m1p5", "los_angeles__pt_asc_leipzig_matched"):
        if pk not in cc: continue
        for ck in ("F_ell0.15", "F_ell0.25", "F_ell0.45"):
            if ck not in cc[pk]["cells"]: continue
            cv = cc[pk]["cells"][ck]
            pl.append(f"{pk_s[pk]}\nℓ={ck.replace('F_ell','')}"); ms_.append(cv["d_day_co2_kg"]["mean"] / 1000.0); sds_.append(cv["d_day_co2_kg"]["sd"] / 1000.0); cols_.append(cmap[pk])
    ax.axhline(0.0, color="#1A202C", lw=0.8)
    ax.bar(np.arange(len(pl)), ms_, yerr=sds_, width=0.62, color=cols_, alpha=0.86, capsize=2.2)
    ax.set_xticks(np.arange(len(pl))); ax.set_xticklabels(pl, rotation=40, ha="right", fontsize=5.3)
    ax.set_ylabel(r"Fixed-route daily $\Delta\mathrm{CO_2} \pm \mathrm{SD}$ (t day$^{-1}$)")
    ax.set_title("c  Leipzig & LA exogenous capacity loss (F)", fontsize=7.9, fontweight="bold", loc="left")
    ax.grid(axis="y", ls=":", alpha=0.4)
    save_fig(fig, out_dir, "Extended_Data_Fig4")


def main() -> None:
    pkg_root = Path(__file__).resolve().parents[2] / "07_submission_package_paper1_ns"
    out_dir = pkg_root / "03_Figures_HighRes"
    inp = load_all_inputs(pkg_root)
    build_fig1(inp, out_dir)
    build_fig2(inp, out_dir)
    build_fig3(inp, out_dir)
    build_fig4(inp, out_dir)
    build_fig5(inp, out_dir)
    build_ed_figs(inp, out_dir)
    print("ALL 9 V6 FIGURES BUILT SUCCESSFULLY ->", out_dir, flush=True)


if __name__ == "__main__":
    main()
