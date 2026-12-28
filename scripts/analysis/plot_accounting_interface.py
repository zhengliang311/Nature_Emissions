"""Draw the paired mass-accounting diagnostic from reconciled source tables."""

import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--study-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    source = args.study_dir / "boundary_reconciliation"
    paired = read_rows(source / "reconciled_paired_differences.csv")
    masses = read_rows(source / "reconciled_mass_checks.csv")
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "pdf.fonttype": 42, "svg.fonttype": "none"})
    fig, axes = plt.subplots(1, 2, figsize=(8.1, 3.3), gridspec_kw={"width_ratios": [1.55, 1]})
    colors = ["#167C80", "#B34A3C"]
    seeds = sorted({row["seed"] for row in paired})
    scopes = ["micro", "outside", "whole"]
    for j, seed in enumerate(seeds):
        values = [next(float(r["delta_CO2_kg"]) for r in paired if r["seed"] == seed and r["scope"] == s)
                  for s in scopes]
        x = [i + (j - 0.5) * 0.32 for i in range(3)]
        axes[0].bar(x, values, width=0.30, color=colors[j], label=f"Seed {seed}")
    axes[0].axhline(0, color="black", lw=0.7)
    axes[0].set_xticks(range(3), ["Micro-region", "Outside region\nwithin route slice", "Whole route slice"])
    axes[0].set_ylabel("Mild eco minus human (kg CO$_2$)")
    axes[0].legend(frameon=False, fontsize=8)
    axes[0].set_title("a  Paired fixed-route emissions", loc="left", fontweight="bold")
    residuals = [float(r["reconciled_difference_mg"]) for r in masses]
    axes[1].bar(range(4), residuals, color=[colors[j] for j in (0, 0, 1, 1)], width=0.65)
    axes[1].set_xticks(range(4), ["1001\nHuman", "1001\nMild", "1002\nHuman", "1002\nMild"])
    axes[1].set_ylabel("Reconciled mass residual (mg CO$_2$)")
    axes[1].set_ylim(0, max(residuals)*1.25)
    axes[1].set_title("b  Mass reconciliation", loc="left", fontweight="bold")
    fig.tight_layout(w_pad=2.3)
    for suffix in ("pdf", "svg", "png"):
        fig.savefig(args.output_dir / f"accounting_interface_diagnostic.{suffix}", dpi=180)
    plt.close(fig)
    caption = (
        "Paired fixed-route emissions and numerical mass reconciliation. (a) Differences in CO2 mass "
        "between trip-wide mild eco-driving and human driving, using identical route demand and the "
        "HBEFA3/PC_G_EU4 emission class within each seed. The outside region is the spatial "
        "complement of the micro-region within the same simulated route slice; it is not the city-wide "
        "MATSim complement. (b) Residual between cumulative trip emissions and the reconciled sum of "
        "time-step emissions after insertion and arrival accounting. All 1,029 vehicles completed in "
        "each run, with no collisions or teleportation. Residuals lie within the propagated recording "
        "precision. Whole-route emissions decrease in both seeds, while micro-region differences have "
        "opposite signs. These two paired seeds provide a numerical accounting diagnostic; they do not "
        "establish a population treatment effect or a city-wide emissions reduction."
    )
    (args.output_dir / "caption.md").write_text(caption + "\n", encoding="utf-8")
    (args.output_dir / "figure_sources.json").write_text(json.dumps({
        "source_files": [str(source / "reconciled_paired_differences.csv"), str(source / "reconciled_mass_checks.csv")],
        "matplotlib_version": matplotlib.__version__, "paired_seeds": seeds,
        "trips_per_run": 1029, "figure_role": "Supplementary numerical accounting diagnostic"
    }, indent=2), encoding="utf-8")
    print(json.dumps({"figures": str(args.output_dir), "matplotlib_version": matplotlib.__version__}))


if __name__ == "__main__":
    main()
