#!/usr/bin/env python3
"""Stage V7-6: Nature Sustainability Publication Visual System & Figure Primitives.

Directly calibrated to three published Nature Sustainability benchmarks:
  - Wang & Liu et al. (Nat. Sustain. 2026)  : clean sans-serif, soft pastel fills, crisp outlines,
                                               SHAP beeswarm + variance donut, Fig. 5 policy schematic
  - Hu & Ratti et al. (Nat. Sustain. 2026)  : link-level urban spatial heatmaps, muted cartographic
                                               basemaps, diverging red/blue delta scales
  - Xia & Chen et al. (Nat. Sustain. 2023)  : multi-pathway 2025-2050 uncertainty ribbons,
                                               cross-city violin/ridge distributions
"""
from __future__ import annotations

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

# Nature Sustainability Typography & Geometry Constants
NS_SINGLE_COL_IN = 3.50   # 89 mm
NS_DOUBLE_COL_IN = 7.20   # 183 mm

# Okabe-Ito + Nature Magazine Harmonized Palette (Colorblind-Safe!)
PALETTE = {
    "no_eco":        "#4D5B6A",  # Neutral slate charcoal
    "glosa_std":     "#D55E00",  # Vermilion (naive GLOSA)
    "glidepath_ead": "#E69F00",  # Amber (FHWA GlidePath EAD)
    "queue_ead":     "#CC79A7",  # Muted magenta (Queue-aware EAD)
    "eco_mpc_opt":   "#8C2D19",  # Deep rust (Nonlinear Eco-MPC)
    "glosa_di":      "#0072B2",  # Deep Nature blue (DI-GLOSA)
    "glidepath_di":  "#009E73",  # Teal green (DI-GlidePath)
    "queue_di":      "#56B4E9",  # Sky cyan (DI-Queue)
    "eco_mpc_di":    "#2B5C8F",  # Steel navy (DI-Eco-MPC)
    "pure_red":      "#999999",  # Muted gray ablation
    "eco_2ch_pure_red": "#999999",  # Muted gray ablation alias
    # 3-Regime Phase Colors
    "regime_I":      "#1B9E77",  # Subcritical savings (emerald)
    "regime_II":     "#386CB0",  # Downstream metering relief (cobalt)
    "regime_III":    "#D95F02",  # Spillback / gap-out backfire (burnt orange-red)
    # Spatial Map Diverging Anchors
    "map_save":      "#2166AC",  # Cooling blue (CO2 reduction)
    "map_neutral":   "#E8ECEF",  # Light gray (near-zero change)
    "map_backfire":  "#B2182B",  # Deep crimson (CO2 increase)
    "bg_dark":       "#121821",  # Optional dark-mode urban basemap (Hu et al. 2026)
}


def apply_ns_rcparams() -> None:
    """Enforce Nature Sustainability print-ready rcParams globally."""
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "mathtext.fontset": "dejavusans",
        "mathtext.default": "regular",
        "font.size": 7.5,
        "axes.titlesize": 8.0,
        "axes.titleweight": "bold",
        "axes.labelsize": 7.5,
        "axes.labelcolor": "#1A1A1A",
        "xtick.labelsize": 6.8,
        "ytick.labelsize": 6.8,
        "legend.fontsize": 6.6,
        "legend.frameon": False,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.65,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "xtick.major.size": 3.0,
        "ytick.major.size": 3.0,
        "lines.linewidth": 1.35,
        "pdf.fonttype": 42,   # TrueType embedding (Nature vector standard!)
        "ps.fonttype": 42,
        "savefig.dpi": 600,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.04,
    })


def add_panel_label(ax: plt.Axes, letter: str, x: float = -0.11, y: float = 1.06) -> None:
    """Lowercase bold Nature panel tag ('a', 'b', 'c'...)."""
    ax.text(
        x, y, letter.lower(),
        transform=ax.transAxes,
        fontsize=9.5,
        fontweight="bold",
        va="bottom",
        ha="left",
        color="#111111",
    )


def save_ns_figure(fig: plt.Figure, out_stem: str) -> None:
    """Save synchronized vector PDF + 600-DPI PNG + editable SVG."""
    fig.savefig(f"{out_stem}.pdf", format="pdf")
    fig.savefig(f"{out_stem}.png", format="png", dpi=600)
    fig.savefig(f"{out_stem}.svg", format="svg")
    plt.close(fig)
