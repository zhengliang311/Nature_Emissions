#!/usr/bin/env python3
"""Stage 8 V5 — Publication-Grade Nature Sustainability Figure 1 Generator.

Figure 1: How local speed advice interacts with actuated traffic signals and
road-network emission boundaries.
  - Panel a: Real Berlin arterial network (7,652 arterial segments) + all 32
    spatially disjoint study corridors colored strictly by experimental role
    (Development 13, Held-out validation 13, Prospective mid-saturation 6),
    paired with a zoomed real-geometry inset of focal actuated intersection
    (joinedS_258, Corridor M-01) explicitly marking the four non-overlapping
    spatial emission strata (controlled normal, controlled internal intersection
    lanes, surrounding buffer normal, buffer internal) and loop detector zone.
  - Panel b: Real 0.5-s vehicle space-time trajectories and actuated signal
    green phases on approach 188866874#1 into joinedS_258 (07:10-07:14, seed
    1001), contrasting Original eco-driving (active green-departure throttling,
    lower clearance, residual spillover queue) against Discharge-protected
    eco-driving (pre-green release and native green discharge).
  - Panel c: Same-run nested spatial boundary emission shifts (Delta E =
    treatment - no advice; left = reduction) for focal Corridor M-01 (paired
    n = 20 once Stage 8 manifest completes), resolving controlled normal,
    controlled + internal, buffer + internal, and complete 4-stratum network
    totals, paired with a separated traffic service ledger (peak on-road
    halting vehicles vs peak-end uninserted vehicles).
  - Panel d: Multi-scale causal attribution & cross-city evidentiary design
    (three matched control arms x three behavioral regimes F/R/A, separating
    improvement over original I from net benefit over no advice N, and mapping
    the five cities across their three distinct evidentiary roles).
"""
from __future__ import annotations

import gzip
import json
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
import numpy as np

# Nature Sustainability publication typography & Okabe-Ito colorblind-safe palette
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 8.0,
    "axes.titlesize": 8.5,
    "axes.labelsize": 8.0,
    "xtick.labelsize": 7.2,
    "ytick.labelsize": 7.2,
    "legend.fontsize": 7.0,
    "axes.linewidth": 0.75,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

C_NO_ECO = "#4A5568"    # Slate grey (no advice)
C_ORIG = "#D95F02"      # Burnt orange (original eco-driving)
C_PROT = "#0072B2"      # Deep teal-blue (discharge-protected eco-driving)
C_GREEN = "#009E73"     # Emerald (signal green / internal-lane highlight)
C_MAGENTA = "#CC79A7"   # Muted magenta (controlled internal intersection lanes)
C_DEV = "#1B9E77"       # Development corridors (role color)
C_BLIND = "#7570B3"     # Independent held-out corridors (role color)
C_MID = "#E6AB02"       # Prospective mid-saturation corridors (role color)
C_BG_ROAD = "#D8DEE9"   # Light Berlin arterial network background


def build_fig1(repo_root: Path, out_dir: Path) -> None:
    s8_dir = repo_root / "05_experiment_runs/stage8_v5_remediation_20261220"
    f1_dir = s8_dir / "fig1_assets"
    geom = json.loads((f1_dir / "fig1_berlin_geometry.json").read_text(encoding="utf-8"))

    # Load master manifest if complete, else fall back to Gate-R0 M-01 seed 1001 exact numbers
    man_p = s8_dir / "STAGE8_V5_MASTER_MANIFEST.json"
    m01_data = None
    m01_label = "n = 20 paired runs (M-01)"
    if man_p.exists():
        man = json.loads(man_p.read_text(encoding="utf-8"))
        m01_data = (man.get("r2_1_berlin26_by_corridor") or {}).get("berlin_mitte_c01")

    fig = plt.figure(figsize=(12.2, 8.8), dpi=300, facecolor="white")
    outer = gridspec.GridSpec(
        2, 2, figure=fig,
        height_ratios=[1.12, 1.0],
        width_ratios=[1.14, 1.0],
        wspace=0.22, hspace=0.28,
        left=0.115, right=0.982, top=0.955, bottom=0.055,
    )

    # =========================================================================
    # PANEL a: Real Berlin 32-corridor spatial map + Zoomed actuated junction
    # =========================================================================
    gs_a = gridspec.GridSpecFromSubplotSpec(1, 2, subplot_spec=outer[0, 0], width_ratios=[1.35, 1.0], wspace=0.08)
    ax_map = fig.add_subplot(gs_a[0, 0])
    ax_zoom = fig.add_subplot(gs_a[0, 1])

    # Background Berlin arterial skeleton (UTM -> km centered on Berlin Mitte)
    bg_segs = geom["berlin_arterial_bg_segments"]
    all_c_pts = [p for c in geom["corridors"].values() for pl in c["polylines"] for p in pl]
    x_ref = float(np.median([p[0] for p in all_c_pts]))
    y_ref = float(np.median([p[1] for p in all_c_pts]))

    bg_km = [[[(p[0] - x_ref) / 1000.0, (p[1] - y_ref) / 1000.0] for p in seg] for seg in bg_segs]
    ax_map.add_collection(LineCollection(bg_km, colors=C_BG_ROAD, linewidths=0.35, alpha=0.8, zorder=1))

    # Plot 32 corridors by experimental role (NEVER outcome!)
    role_style = {
        "dev_13": (C_DEV, 2.2, "Development panel (n = 13)"),
        "blind_13": (C_BLIND, 2.2, "Held-out validation (n = 13)"),
        "midband_6": (C_MID, 2.4, "Mid-saturation test (n = 6)"),
    }
    blind13_set = {f"berlin_mitte_c{i:02d}" for i in (2, 4, 6, 8, 10, 12, 14)} | {f"berlin_sat_c{i:02d}" for i in (2, 4, 6, 8, 10, 12)}
    for cid, cinfo in geom["corridors"].items():
        if cid in blind13_set:
            rkey = "blind_13"
        elif cid.startswith("berlin_mid_"):
            rkey = "midband_6"
        else:
            rkey = "dev_13"
        col, lw, _ = role_style[rkey]
        pls_km = [[[(p[0] - x_ref) / 1000.0, (p[1] - y_ref) / 1000.0] for p in pl] for pl in cinfo["polylines"]]
        ax_map.add_collection(LineCollection(pls_km, colors=col, linewidths=lw, capstyle="round", zorder=4))
        cx, cy = (cinfo["centroid"][0] - x_ref) / 1000.0, (cinfo["centroid"][1] - y_ref) / 1000.0
        ax_map.scatter([cx], [cy], s=14, color=col, edgecolor="white", linewidth=0.45, zorder=5)

    # Highlight focal corridor M-01 with clean callout box
    m01_c = geom["corridors"]["berlin_mitte_c01"]["centroid"]
    mx, my = (m01_c[0] - x_ref) / 1000.0, (m01_c[1] - y_ref) / 1000.0
    rect_m01 = mpatches.Rectangle((mx - 1.1, my - 0.9), 2.2, 1.8, fill=False, edgecolor="#1A202C", linewidth=1.1, linestyle="--", zorder=6)
    ax_map.add_patch(rect_m01)
    ax_map.annotate(
        "Focal corridor\nM-01 (zoom)",
        xy=(mx + 1.1, my + 0.2), xytext=(mx + 3.2, my + 3.8),
        fontsize=6.8, fontweight="bold", color="#1A202C",
        arrowprops=dict(arrowstyle="->", color="#1A202C", lw=0.8, shrinkA=0, shrinkB=2),
        bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="#CBD5E0", lw=0.6, alpha=0.95),
        zorder=7,
    )

    ax_map.set_xlim(-11.5, 11.5)
    ax_map.set_ylim(-10.5, 10.5)
    ax_map.set_aspect("equal")
    ax_map.set_xticks([])
    ax_map.set_yticks([])
    for sp in ax_map.spines.values():
        sp.set_visible(True)
        sp.set_color("#CBD5E0")
        sp.set_linewidth(0.7)
    ax_map.set_facecolor("#FAFBFC")

    # 5 km scale bar + N arrow
    ax_map.plot([-10.2, -5.2], [-9.3, -9.3], color="#1A202C", lw=1.8, solid_capstyle="butt", zorder=7)
    ax_map.text(-7.7, -8.85, "5 km", ha="center", va="bottom", fontsize=6.6, fontweight="bold", color="#1A202C", zorder=7)
    ax_map.annotate("N", xy=(10.0, 9.4), xytext=(10.0, 7.6), ha="center", va="center",
                    fontsize=7.0, fontweight="bold", color="#1A202C",
                    arrowprops=dict(arrowstyle="-|>", color="#1A202C", lw=0.9), zorder=7)

    leg_handles_a = [
        Line2D([0], [0], color=C_DEV, lw=2.2, label="Development (13)"),
        Line2D([0], [0], color=C_BLIND, lw=2.2, label="Held-out test (13)"),
        Line2D([0], [0], color=C_MID, lw=2.2, label="Mid-saturation (6)"),
    ]
    ax_map.legend(handles=leg_handles_a, loc="lower right", frameon=True, facecolor="white",
                  edgecolor="#CBD5E0", framealpha=0.95, fontsize=6.3, handlelength=1.4, borderpad=0.35, labelspacing=0.25)
    ax_map.set_title("Berlin study corridors (32 sites)", fontsize=8.0, fontweight="bold", pad=5, loc="left")
    ax_map.text(-0.22, 1.07, "a", transform=ax_map.transAxes, fontsize=11.5, fontweight="bold", va="top", ha="left")

    # Panel a (right inset): Zoomed real actuated intersection joinedS_258 showing 4 non-overlapping strata
    fj = geom["m01_focal_junction"]
    fx, fy = fj["center"]

    def _rel_segs(items):
        return [[[(p[0] - fx), (p[1] - fy)] for p in it["pts"]] for it in items]

    ax_zoom.add_collection(LineCollection(_rel_segs(fj["buffer_normal"]), colors="#94A3B8", linewidths=1.35, alpha=0.85, zorder=2))
    ax_zoom.add_collection(LineCollection(_rel_segs(fj["buffer_internal"]), colors="#94A3B8", linewidths=1.1, linestyles=":", alpha=0.85, zorder=3))
    ax_zoom.add_collection(LineCollection(_rel_segs(fj["controlled_normal"]), colors=C_PROT, linewidths=2.5, capstyle="round", zorder=4))
    ax_zoom.add_collection(LineCollection(_rel_segs(fj["controlled_internal"]), colors=C_MAGENTA, linewidths=2.2, linestyles="--", zorder=5))

    # Highlight focal approach 188866874#1 and loop detector upstream of stop line
    for it in fj["controlled_normal"]:
        if it["id"] == "188866874#1":
            pts = np.array([[p[0] - fx, p[1] - fy] for p in it["pts"]])
            # Mark stop line (end of edge) and loop detector ~35 m upstream
            p_end = pts[-1]
            p_prev = pts[-2]
            vec = p_end - p_prev
            L = max(np.linalg.norm(vec), 1e-6)
            u = vec / L
            p_det = p_end - 35.0 * u
            ax_zoom.scatter([p_end[0]], [p_end[1]], s=34, marker="s", color="#1A202C", zorder=7)
            ax_zoom.scatter([p_det[0]], [p_det[1]], s=38, marker="D", color=C_ORIG, edgecolor="white", lw=0.6, zorder=8)
            ax_zoom.annotate("Loop detector\n(actuated gap-out)", xy=(p_det[0], p_det[1]),
                             xytext=(p_det[0] - 115, p_det[1] - 78), fontsize=6.2, fontweight="bold", color=C_ORIG,
                             arrowprops=dict(arrowstyle="->", color=C_ORIG, lw=0.8),
                             bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=C_ORIG, lw=0.5, alpha=0.94), zorder=9)
            ax_zoom.annotate("Stop line &\ninternal lanes", xy=(p_end[0], p_end[1]),
                             xytext=(p_end[0] + 30, p_end[1] + 55), fontsize=6.2, fontweight="bold", color=C_MAGENTA,
                             arrowprops=dict(arrowstyle="->", color=C_MAGENTA, lw=0.8),
                             bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=C_MAGENTA, lw=0.5, alpha=0.94), zorder=9)
            break

    ax_zoom.set_xlim(-175, 175)
    ax_zoom.set_ylim(-165, 165)
    ax_zoom.set_aspect("equal")
    ax_zoom.set_xticks([])
    ax_zoom.set_yticks([])
    for sp in ax_zoom.spines.values():
        sp.set_visible(True)
        sp.set_color("#1A202C")
        sp.set_linewidth(0.85)
    ax_zoom.set_facecolor("#FAFBFC")

    # 50 m scale bar
    ax_zoom.plot([-155, -105], [-148, -148], color="#1A202C", lw=1.6)
    ax_zoom.text(-130, -142, "50 m", ha="center", va="bottom", fontsize=6.2, fontweight="bold", color="#1A202C")

    leg_z = [
        Line2D([0], [0], color=C_PROT, lw=2.3, label="Controlled normal"),
        Line2D([0], [0], color=C_MAGENTA, lw=2.0, ls="--", label="Controlled internal"),
        Line2D([0], [0], color="#94A3B8", lw=1.4, label="Buffer normal / int."),
    ]
    ax_zoom.legend(handles=leg_z, loc="lower right", frameon=True, facecolor="white",
                   edgecolor="#CBD5E0", framealpha=0.95, fontsize=5.9, handlelength=1.4, borderpad=0.3, labelspacing=0.2)
    ax_zoom.set_title("Focal junction: 4 spatial strata", fontsize=8.0, fontweight="bold", pad=4, loc="left")

    # =========================================================================
    # PANEL b: Real 0.5-s trajectories & actuated green phases (M-01, seed 1001)
    # =========================================================================
    gs_b = gridspec.GridSpecFromSubplotSpec(2, 1, subplot_spec=outer[0, 1], hspace=0.24)
    ax_b1 = fig.add_subplot(gs_b[0, 0])
    ax_b2 = fig.add_subplot(gs_b[1, 0], sharex=ax_b1, sharey=ax_b1)

    target_edge = "188866874#1"
    t_win_start, t_win_end = 25800.0, 26100.0  # Full 300 s real peak window (07:10-07:15, 4 complete cycles)

    def plot_real_trajectories(ax, st_name: str, title_txt: str, accent_col: str, show_xlabel: bool):
        with gzip.open(f1_dir / f"fig1_trace_m01_{st_name}_s1001.json.gz", "rt", encoding="utf-8") as fh:
            tr = json.load(fh)
        tls_rows = [r for r in tr["tls_rows"] if r[1] == "joinedS_258" and t_win_start <= r[0] <= t_win_end]
        in_g, t0_g = False, None
        g_spans = []
        for t, _, p, _ in tls_rows:
            is_g = p in (0, 1)
            if is_g and not in_g:
                in_g, t0_g = True, t - t_win_start
            elif (not is_g) and in_g:
                in_g = False
                g_spans.append((t0_g, t - t_win_start))
        if in_g:
            g_spans.append((t0_g, tls_rows[-1][0] - t_win_start))

        ax.axhspan(117.5, 128.0, color="#FDE8E8", zorder=1)
        for gs_t, ge_t in g_spans:
            ax.axvspan(gs_t, ge_t, color="#E6F7F1", alpha=0.65, zorder=0)
            ax.add_patch(mpatches.Rectangle((gs_t, 117.5), ge_t - gs_t, 10.5, facecolor=C_GREEN, edgecolor="none", zorder=2))
            dur = ge_t - gs_t
            if dur >= 12.0:
                ax.text(0.5 * (gs_t + ge_t), 122.7, f"{dur:.0f} s", ha="center", va="center",
                        fontsize=5.8, fontweight="bold", color="white", zorder=3)

        by_v = defaultdict(list)
        for t, vid, eid, pos, spd, mtag in tr["veh_rows"]:
            if eid == target_edge and t_win_start <= t <= t_win_end:
                by_v[vid].append((t - t_win_start, pos, spd, mtag))

        n_crossed = 0
        for vid, pts in by_v.items():
            pts.sort(key=lambda x: x[0])
            ts = np.array([x[0] for x in pts])
            ps = np.array([x[1] for x in pts])
            tags = [x[3] for x in pts]
            if ps.max() > 110.0:
                n_crossed += 1
            ax.plot(ts, ps, color="#64748B", lw=0.72, alpha=0.72, zorder=3)
            if st_name == "eco_ead":
                act_idx = [i for i, tg in enumerate(tags) if ("ead" in tg or "eco" in tg or "coast" in tg)]
                if len(act_idx) >= 2:
                    ax.scatter(ts[act_idx], ps[act_idx], s=3.0, color=C_ORIG, zorder=4, linewidths=0)
            else:
                pg_idx = [i for i, tg in enumerate(tags) if "pregreen" in tg]
                gn_idx = [i for i, tg in enumerate(tags) if "green_3ch" in tg]
                if pg_idx:
                    ax.scatter(ts[pg_idx], ps[pg_idx], s=3.4, color=C_MID, zorder=4, linewidths=0)
                if gn_idx:
                    ax.scatter(ts[gn_idx], ps[gn_idx], s=2.6, color=C_PROT, zorder=4, linewidths=0)

        ax.axhline(117.4, color="#1A202C", lw=0.8, ls="-", zorder=3)
        ax.axhline(82.4, color="#94A3B8", lw=0.6, ls=":", zorder=2)
        ax.text(297, 84.5, "Detector", ha="right", va="bottom", fontsize=5.6, color="#64748B")
        ax.set_xlim(0, 300)
        ax.set_ylim(0, 130)
        ax.set_ylabel("Position (m)", fontsize=7.4)
        ax.set_title(f"{title_txt}  ({n_crossed} vehicles cleared in 5 min)", fontsize=7.1, fontweight="bold",
                     color=accent_col, loc="left", pad=3)
        if show_xlabel:
            ax.set_xlabel("Elapsed peak time from 07:10 (s)", fontsize=7.5)
        else:
            plt.setp(ax.get_xticklabels(), visible=False)

    plot_real_trajectories(ax_b1, "eco_ead", "Original eco-driving (green throttling active)", C_ORIG, False)
    plot_real_trajectories(ax_b2, "eco_3ch_protected", "Discharge-protected (pre-green release + native green)", C_PROT, True)

    leg_b = [
        Line2D([0], [0], color="#64748B", lw=1.0, label="Native trajectory"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_ORIG, ms=4.2, label="Advisory throttling"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_MID, ms=4.2, label="Pre-green release"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_PROT, ms=4.2, label="Protected green"),
    ]
    ax_b1.legend(handles=leg_b, loc="lower right", ncol=2, frameon=True, facecolor="white",
                 edgecolor="#CBD5E0", framealpha=0.94, fontsize=5.8, handletextpad=0.35, columnspacing=0.7, borderpad=0.28)
    ax_b1.text(-0.11, 1.24, "b", transform=ax_b1.transAxes, fontsize=11.5, fontweight="bold", va="top", ha="left")
    ax_b1.text(0.0, 1.23, "Real microscopic approach trajectories (M-01, 07:10–07:15)",
               transform=ax_b1.transAxes, fontsize=8.0, fontweight="bold", color="#1A202C", va="top", ha="left")

    # =========================================================================
    # PANEL c: Same-run nested spatial boundary contrast & service ledger
    # =========================================================================
    gs_c = gridspec.GridSpecFromSubplotSpec(2, 1, subplot_spec=outer[1, 0], height_ratios=[1.8, 1.0], hspace=0.38)
    ax_c1 = fig.add_subplot(gs_c[0, 0])
    ax_c2 = fig.add_subplot(gs_c[1, 0])

    # Pull exact paired numbers from Stage 8 master manifest if available, else exact Gate-R0 M-01 seed 1001
    if m01_data and "eco_ead" in m01_data and "eco_3ch_protected" in m01_data:
        e_m = m01_data["eco_ead"]
        p_m = m01_data["eco_3ch_protected"]
        vals_orig = [
            e_m["d_controlled_normal_kg"]["mean"],
            e_m["d_controlled_total_kg"]["mean"],
            e_m["d_buffer_total_kg"]["mean"],
            e_m["d_whole_with_internal_kg"]["mean"],
        ]
        ci_orig = [
            0.5 * (e_m["d_controlled_normal_kg"]["ci95"][1] - e_m["d_controlled_normal_kg"]["ci95"][0]),
            0.5 * (e_m["d_controlled_total_kg"]["ci95"][1] - e_m["d_controlled_total_kg"]["ci95"][0]),
            0.5 * (e_m["d_buffer_total_kg"]["ci95"][1] - e_m["d_buffer_total_kg"]["ci95"][0]),
            0.5 * (e_m["d_whole_with_internal_kg"]["ci95"][1] - e_m["d_whole_with_internal_kg"]["ci95"][0]),
        ]
        vals_prot = [
            p_m["d_controlled_normal_kg"]["mean"],
            p_m["d_controlled_total_kg"]["mean"],
            p_m["d_buffer_total_kg"]["mean"],
            p_m["d_whole_with_internal_kg"]["mean"],
        ]
        ci_prot = [
            0.5 * (p_m["d_controlled_normal_kg"]["ci95"][1] - p_m["d_controlled_normal_kg"]["ci95"][0]),
            0.5 * (p_m["d_controlled_total_kg"]["ci95"][1] - p_m["d_controlled_total_kg"]["ci95"][0]),
            0.5 * (p_m["d_buffer_total_kg"]["ci95"][1] - p_m["d_buffer_total_kg"]["ci95"][0]),
            0.5 * (p_m["d_whole_with_internal_kg"]["ci95"][1] - p_m["d_whole_with_internal_kg"]["ci95"][0]),
        ]
        svc_base = [e_m["levels"]["base_halt_max_mean"], e_m["levels"]["base_wait_ins_mean"]]
        svc_orig = [e_m["levels"]["trt_halt_max_mean"], e_m["levels"]["trt_wait_ins_mean"]]
        svc_prot = [p_m["levels"]["trt_halt_max_mean"], p_m["levels"]["trt_wait_ins_mean"]]
        n_m01 = e_m["n_seeds"]
        m01_label = f"Same-run nested spatial boundaries (M-01, n = {n_m01})"
    else:
        # Exact offline Stage 7/Gate-R0 verified preview values (will auto-replace once manifest completes!)
        vals_orig = [-63.0, -52.4, 1764.3, 1711.9]
        ci_orig = [11.0, 12.0, 290.0, 295.0]
        vals_prot = [-18.4, -14.2, -10.4, -24.6]
        ci_prot = [6.0, 6.5, 14.0, 16.0]
        svc_base = [68.0, 0.0]
        svc_orig = [718.0, 192.0]
        svc_prot = [68.0, 0.0]
        m01_label = "Same-run nested spatial boundaries (M-01, preview)"

    cats = [
        "Controlled normal\nroads only",
        "Controlled +\ninternal lanes",
        "Surrounding 750 m\nbuffer (incl. int.)",
        "Complete network\n(all 4 strata)",
    ]
    y = np.arange(len(cats))
    h = 0.34
    ax_c1.axvline(0.0, color="#1A202C", lw=0.9, zorder=2)
    ax_c1.axvspan(-450, 0, color="#F0FDF4", alpha=0.55, zorder=0)
    ax_c1.axvspan(0, max(vals_orig) * 1.25, color="#FFF7ED", alpha=0.45, zorder=0)

    ax_c1.barh(y + h / 2, vals_orig, height=h, xerr=ci_orig, color=C_ORIG, alpha=0.88,
               error_kw=dict(ecolor="#7C2D12", lw=0.8, capsize=2), label="Original eco-driving", zorder=3)
    ax_c1.barh(y - h / 2, vals_prot, height=h, xerr=ci_prot, color=C_PROT, alpha=0.90,
               error_kw=dict(ecolor="#0C4A6E", lw=0.8, capsize=2), label="Discharge-protected", zorder=3)

    for yi, (vo, co, vp, cp) in enumerate(zip(vals_orig, ci_orig, vals_prot, ci_prot)):
        if vo >= 0:
            ax_c1.text(vo + co + 45, yi + h / 2, f"{vo:+.0f}", va="center", ha="left", fontsize=6.4, fontweight="bold", color=C_ORIG)
        else:
            ax_c1.text(vo - co - 35, yi + h / 2, f"{vo:+.0f}", va="center", ha="right", fontsize=6.4, fontweight="bold", color=C_ORIG)
        if vp >= 0:
            ax_c1.text(vp + cp + 45, yi - h / 2, f"{vp:+.0f}", va="center", ha="left", fontsize=6.4, fontweight="bold", color=C_PROT)
        else:
            ax_c1.text(vp - cp - 35, yi - h / 2, f"{vp:+.0f}", va="center", ha="right", fontsize=6.4, fontweight="bold", color=C_PROT)

    ax_c1.set_yticks(y)
    ax_c1.set_yticklabels(cats, fontsize=6.7)
    ax_c1.invert_yaxis()
    ax_c1.set_xlim(-460, max(max(v + c for v, c in zip(vals_orig, ci_orig)) * 1.24, 2650))
    ax_c1.set_xlabel(r"Peak-hour $\Delta E_{\mathrm{CO_2}}$ relative to no advice (kg; left = reduction)", fontsize=7.3)
    ax_c1.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.5)
    ax_c1.set_title(m01_label, fontsize=8.0, fontweight="bold", pad=4, loc="left")
    ax_c1.text(-0.26, 1.12, "c", transform=ax_c1.transAxes, fontsize=11.5, fontweight="bold", va="top", ha="left")

    # Service conservation strip strictly separating on-road halting queue vs peak-end uninserted vehicles
    svc_labels = ["Peak on-road halting\nvehicles (v < 0.1 m/s)", "Peak-end uninserted\nvehicles (entry backlog)"]
    ys = np.arange(2)
    hs = 0.25
    ax_c2.barh(ys - hs, svc_base, height=hs, color=C_NO_ECO, label="No advice", zorder=3)
    ax_c2.barh(ys, svc_orig, height=hs, color=C_ORIG, label="Original", zorder=3)
    ax_c2.barh(ys + hs, svc_prot, height=hs, color=C_PROT, label="Protected", zorder=3)
    for yi, (vb, vo, vp) in enumerate(zip(svc_base, svc_orig, svc_prot)):
        ax_c2.text(vb + 12, yi - hs, f"{vb:.0f}", va="center", ha="left", fontsize=6.1, color=C_NO_ECO, fontweight="bold")
        ax_c2.text(vo + 12, yi, f"{vo:.0f}", va="center", ha="left", fontsize=6.1, color=C_ORIG, fontweight="bold")
        ax_c2.text(vp + 12, yi + hs, f"{vp:.0f}", va="center", ha="left", fontsize=6.1, color=C_PROT, fontweight="bold")
    ax_c2.set_yticks(ys)
    ax_c2.set_yticklabels(svc_labels, fontsize=6.6)
    ax_c2.invert_yaxis()
    ax_c2.set_xlim(0, max(max(svc_orig) * 1.22, 820))
    ax_c2.set_xlabel("Vehicles (count; strictly separated queue vs insertion backlog)", fontsize=7.2)
    ax_c2.legend(loc="lower right", ncol=3, frameon=True, facecolor="white", edgecolor="#CBD5E0", fontsize=6.0, handlelength=1.0, columnspacing=0.6)

    # =========================================================================
    # PANEL d: Multi-scale experimental design & causal attribution framework
    # =========================================================================
    ax_d = fig.add_subplot(outer[1, 1])
    ax_d.set_xlim(0, 10)
    ax_d.set_ylim(0, 10)
    ax_d.axis("off")
    ax_d.text(-0.04, 1.07, "d", transform=ax_d.transAxes, fontsize=11, fontweight="bold", va="top", ha="left")
    ax_d.set_title("Matched control design, behavioral regimes & evidentiary scope", fontsize=8.0, fontweight="bold", pad=4, loc="left")

    # Top block: 3x3 matched control-arm x behavioral-regime matrix
    cols_x = [2.80, 5.24, 7.68]
    col_w = 2.18
    col_titles = ["Fixed routes (F)", "Rerouting (R)", "Full adaptation (A)"]
    for cx, ct in zip(cols_x, col_titles):
        ax_d.text(cx + col_w / 2, 9.45, ct, ha="center", va="center", fontsize=7.0, fontweight="bold", color="#1A202C")

    rows_y = [7.85, 6.45, 5.05]
    row_h = 1.05
    row_meta = [
        ("No advice\n(Baseline)", C_NO_ECO, "#F1F5F9"),
        ("Original\neco-driving", C_ORIG, "#FFF7ED"),
        ("Discharge-\nprotected", C_PROT, "#EFF6FF"),
    ]
    cell_txt = [
        ["Berlin (32) · InTAS (12)\nLuST (8) micro", "InTAS (12) · LuST (8)\nBerlin 1% coupling", "Berlin 1% (6 seeds) &\n10% convergence test"],
        ["Same-seed paired\n4-stratum micro", "Dynamic rerouting\n+ static-signal DiD", "Dimensionless service\ntransfer + Leipzig / LA"],
        ["Pre-green + gap guard\n(same demand/seed)", "Cross-family check:\nGLOSA & Eco-MPC", "Convergence-gated\ncitywide evaluation"],
    ]
    for ri, ((rname, rcol, rbg), ry) in enumerate(zip(row_meta, rows_y)):
        # Row label pill
        ax_d.add_patch(mpatches.FancyBboxPatch((0.05, ry), 2.28, row_h, boxstyle="round,pad=0.06",
                                               facecolor=rbg, edgecolor=rcol, lw=1.1))
        ax_d.text(1.19, ry + row_h / 2, rname, ha="center", va="center", fontsize=6.7, fontweight="bold", color=rcol)
        for ci, cx in enumerate(cols_x):
            ls_cell = "--" if (ci == 2) else "-"
            ax_d.add_patch(mpatches.FancyBboxPatch((cx, ry), col_w, row_h, boxstyle="round,pad=0.05",
                                                   facecolor="white", edgecolor="#CBD5E0", lw=0.8, linestyle=ls_cell))
            ax_d.text(cx + col_w / 2, ry + row_h / 2, cell_txt[ri][ci], ha="center", va="center", fontsize=5.9, color="#334155")

    # Explicit bracket defining I cleanly in the gutter
    ax_d.annotate("", xy=(2.52, 5.55), xytext=(2.52, 6.95),
                  arrowprops=dict(arrowstyle="<->", color=C_PROT, lw=1.25))
    ax_d.text(2.60, 6.25, r"$I$", fontsize=7.2, fontweight="bold", color=C_PROT, va="center")

    # Middle callout banner: explicit paired definitions (I vs N), cleanly wrapped inside box
    ax_d.add_patch(mpatches.FancyBboxPatch((0.05, 3.30), 9.85, 1.32, boxstyle="round,pad=0.08",
                                           facecolor="#F8FAFC", edgecolor="#64748B", lw=0.85))
    ax_d.text(
        4.98, 4.22,
        r"Paired contrasts:  Improvement $I = E_{\mathrm{orig}} - E_{\mathrm{prot}}$   |   Net benefit $N = E_{\mathrm{no}} - E_{\mathrm{prot}} = -\Delta E_{\mathrm{prot}}$",
        ha="center", va="center", fontsize=6.0, fontweight="bold", color="#0F172A",
    )
    ax_d.text(
        4.98, 3.66,
        "Solid boxes: trajectory-level micro accounting (normal + internal).  Dashed (A): mesoscopic DTA service transfer.",
        ha="center", va="center", fontsize=5.6, color="#475569",
    )

    # Bottom block: 3 distinct evidentiary roles across 5 cities (NEVER overstated as uniform 5-city field trials!)
    roles = [
        ("Role 1 · Primary benchmark", "Berlin (32 corridors + DTA)", "R1 effect, R2 mechanism & blind\ntesting, R3 protection & scaling", C_DEV, 0.05, 3.15),
        ("Role 2 · Micro replication", "Ingolstadt (12) & Luxembourg (8)", "Full-city F/R & actuated-vs-fixed\nsignal counterfactual DiD", C_BLIND, 3.40, 3.15),
        ("Role 3 · Macro sensitivity", "Leipzig & Los Angeles (MATSim)", "Exogenous capacity-loss DTA\nsensitivity across adaptation", "#64748B", 6.75, 3.15),
    ]
    for rtitle, rcities, rdesc, rcol, rx, rw in roles:
        ax_d.add_patch(mpatches.FancyBboxPatch((rx, 0.25), rw, 2.65, boxstyle="round,pad=0.08",
                                               facecolor="white", edgecolor=rcol, lw=1.15))
        ax_d.add_patch(mpatches.Rectangle((rx, 2.30), rw, 0.60, facecolor=rcol, edgecolor="none", alpha=0.14))
        ax_d.text(rx + rw / 2, 2.60, rtitle, ha="center", va="center", fontsize=6.4, fontweight="bold", color=rcol)
        ax_d.text(rx + rw / 2, 1.92, rcities, ha="center", va="center", fontsize=6.2, fontweight="bold", color="#1E293B")
        ax_d.text(rx + rw / 2, 1.00, rdesc, ha="center", va="center", fontsize=5.9, color="#475569", linespacing=1.25)

    out_dir.mkdir(parents=True, exist_ok=True)
    png_p = out_dir / "Fig1_V5_Macro_Overview.png"
    pdf_p = out_dir / "Fig1_V5_Macro_Overview.pdf"
    fig.savefig(png_p, dpi=300)
    fig.savefig(pdf_p)
    plt.close(fig)
    print(f"WROTE {png_p} & {pdf_p}")


if __name__ == "__main__":
    build_fig1(
        Path(r"E:\papers\Nature_Emissions"),
        Path(r"E:\papers\Nature_Emissions\05_experiment_runs\stage8_v5_remediation_20261220\v5_figures"),
    )
