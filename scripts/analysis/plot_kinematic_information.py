"""Plot signed information-substitution contrasts, not additive causal sources."""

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
    pairs = read_rows(args.source_dir / "paired_kinematic_coarsening.csv")
    states = read_rows(args.source_dir / "acceleration_states/paired_acceleration_state_increments.csv")
    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                         "pdf.fonttype": 42, "svg.fonttype": "none"})
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.5))
    components = ["acceleration_associated_component_delta_kg",
                  "within_state_speed_distribution_component_delta_kg",
                  "slow_state_separation_component_delta_kg"]
    labels = ["Acceleration\nincrement", "Speed\nrepresentation", "Low-speed\nseparation", "Sum"]
    state_names = ["accelerating", "decelerating", "near_constant"]
    for i, row in enumerate(pairs):
        offset = (i - 0.5) * 0.34
        color = ("#296C85", "#A95138")[i]
        values = [float(row[key]) for key in components]
        axes[0].bar([x + offset for x in range(4)], values + [sum(values)], width=0.32,
                    color=color, label="Seed " + row["seed"])
        selected = {r["acceleration_state"]: r for r in states if r["seed"] == row["seed"]}
        axes[1].bar([x + offset for x in range(3)],
                    [float(selected[s]["associated_increment_delta_kg"]) for s in state_names],
                    width=0.32, color=color)
    for ax in axes:
        ax.axhline(0, color="black", lw=0.7)
        ax.set_ylabel("Change in model increment (kg CO$_2$)")
    axes[0].set_xticks(range(4), labels, fontsize=7)
    axes[1].set_xticks(range(3), ["Accelerating", "Decelerating", "Near-constant\nspeed"], fontsize=7)
    axes[0].set_title("a  Ordered information substitutions", loc="left", fontweight="bold")
    axes[1].set_title("b  Acceleration-state partition", loc="left", fontweight="bold")
    handles, legend_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, legend_labels, loc="lower center", ncol=2, frameon=False)
    fig.tight_layout(w_pad=1.8, rect=(0, 0.12, 1, 1))
    for suffix in ("pdf", "svg", "png"):
        fig.savefig(args.output_dir / f"kinematic_information.{suffix}", dpi=180)
    plt.close(fig)
    caption = ("Emissions information omitted by trajectory aggregation in two paired fixed-route "
               "comparisons. (a) Mild-minus-human changes in the ordered substitutions from trip-mean "
               "speed to separate low-speed/moving operation, to the complete speed distribution at "
               "zero queried acceleration, and to trajectory emissions. Their sum is the difference "
               "between the trajectory-based and mean-speed strategy effects. The speed-distribution "
               "term also includes sampled-speed integration versus recorded trip distance. "
               "(b) The acceleration-associated increment is partitioned by recorded acceleration "
               ">0.1, <-0.1, or within +/-0.1 m/s2. A positive deceleration-state change denotes a "
               "weaker negative increment relative to the zero-acceleration reference, not negative "
               "actual emissions. All terms use the same HBEFA3/PC_G_EU4 model on flat roads. These "
               "ordered information substitutions are not feasible zero-acceleration driving cycles "
               "or separate causal emissions sources. Neither panel estimates city emissions.")
    (args.output_dir / "caption.md").write_text(caption + "\n", encoding="utf-8")
    (args.output_dir / "figure_sources.json").write_text(json.dumps({
        "source_files": [str(args.source_dir / "paired_kinematic_coarsening.csv"),
                         str(args.source_dir / "acceleration_states/paired_acceleration_state_increments.csv")],
        "matplotlib_version": matplotlib.__version__,
    }, indent=2))
    print(json.dumps({"figures": str(args.output_dir)}), flush=True)


if __name__ == "__main__":
    main()
