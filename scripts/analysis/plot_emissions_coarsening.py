"""Draw same-model trajectory aggregation sensitivity for supplementary material."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from reconcile_emission_trip_boundaries import read_rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    runs = read_rows(args.source_dir / "run_mean_speed_comparison.csv")
    pairs = read_rows(args.source_dir / "paired_mean_speed_comparison.csv")
    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                         "pdf.fonttype": 42, "svg.fonttype": "none"})
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.1))
    methods = [("direct_CO2_kg", "Trajectory", "#296C85"),
               ("constant_speed_CO2_kg", "Mean speed, a = 0", "#AD704A")]
    for j, (key, label, color) in enumerate(methods):
        axes[0].bar([i+(j-0.5)*0.34 for i in range(len(runs))],
                    [float(r[key]) for r in runs], width=0.32, color=color, label=label)
        delta_key = "direct_delta_kg" if j == 0 else "constant_speed_delta_kg"
        axes[1].bar([i+(j-0.5)*0.34 for i in range(len(pairs))],
                    [float(r[delta_key]) for r in pairs], width=0.32, color=color)
    axes[0].set_xticks(range(len(runs)), [r["seed"]+"\n"+("Human" if r["strategy"] == "human_baseline" else "Mild") for r in runs])
    axes[0].set_ylabel("Whole route-slice CO$_2$ (kg)")
    axes[0].set_ylim(0, 2250)
    axes[0].legend(frameon=False, fontsize=7, loc="upper center", ncol=2)
    axes[0].set_title("a  Emissions estimates", loc="left", fontweight="bold")
    axes[1].set_xticks(range(len(pairs)), ["Seed "+r["seed"] for r in pairs])
    axes[1].set_ylabel("Mild minus human CO$_2$ (kg)")
    axes[1].axhline(0, color="black", lw=0.7)
    axes[1].set_ylim(-34, 4)
    axes[1].set_title("b  Paired strategy effects", loc="left", fontweight="bold")
    fig.tight_layout(w_pad=1.8)
    for suffix in ("pdf", "svg", "png"):
        fig.savefig(args.output_dir / f"emissions_coarsening.{suffix}", dpi=180)
    plt.close(fig)
    caption = (
        "Sensitivity of fixed-route emissions estimates to trajectory aggregation. (a) Cumulative "
        "trajectory CO2 compared with an approximation retaining each completed trip's distance "
        "and duration but replacing it with constant mean speed and zero acceleration. Both use "
        "the HBEFA3/PC_G_EU4 model on flat roads. (b) Mild eco-driving minus human emissions under "
        "the two methods. The approximation underestimates total emissions and exaggerates the "
        "paired reduction in both seeds. All 1,029 trips complete in each run. These are two "
        "development seed pairs from the same route slice, not independent urban treatment "
        "estimates. The comparison concerns this trip-level approximation, not all macroscopic "
        "emissions models; stopping and speed dynamics are not causally separated."
    )
    (args.output_dir / "caption.md").write_text(caption+"\n", encoding="utf-8")
    (args.output_dir / "figure_sources.json").write_text(json.dumps({
        "source_files": [str(args.source_dir / name) for name in
                         ("run_mean_speed_comparison.csv", "paired_mean_speed_comparison.csv")],
        "matplotlib_version": matplotlib.__version__,
        "figure_role": "Supplementary emissions-model aggregation diagnostic"
    }, indent=2), encoding="utf-8")
    print(json.dumps({"figures": str(args.output_dir)}), flush=True)


if __name__ == "__main__":
    main()
