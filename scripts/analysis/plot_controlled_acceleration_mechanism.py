"""Plot paired service effects and a separate source-boundary emissions sensitivity."""

import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


def read_rows(path):
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--study-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    source = args.study_dir / "controlled_acceleration_intervention_summary"
    rows = read_rows(source / "paired_seed_effects.csv")
    sensitivity = read_rows(source / "source_backlog_sensitivity.csv")
    conditions = ("acceleration_limited", "acceleration_limited_discharge_protected")
    colors = ("#286A80", "#A9533B")
    seeds, markers, styles = (1001, 1002, 1003), ("o", "s", "^"), ("-", "--", ":")
    metrics = (("delta_CO2_kg", "Simulated route CO$_2$ difference (kg)", "a  Emissions"),
               ("matched_mean_delta_full_window_mean_s", "Late front headway difference (s)", "b  Late discharge"),
               ("matched_mean_delta_front_entries_in_protected_green", "Entries per protected green: difference", "c  Delivered service"),
               ("matched_mean_delta_elapsed_to_startup_reference_s", "Time to 12th front passage: difference (s)", "d  Early discharge"),
               ("delta_mean_requested_to_arrival_s", "Requested-to-arrival time difference (s)", "e  Complete time accounting"))
    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                         "pdf.fonttype": 42, "svg.fonttype": "none"})
    fig, axes = plt.subplots(2, 3, figsize=(9.2, 5.4))
    for ax, (metric, label, title) in zip(axes.flat, metrics):
        ax.axhline(0, color="#777777", lw=0.6)
        for j, seed in enumerate(seeds):
            vals = [next(float(r[metric]) for r in rows if int(r["seed"]) == seed and r["condition"] == condition)
                    for condition in conditions]
            xs = [1 + (j-1)*0.055, 2 + (j-1)*0.055]
            ax.plot(xs, vals, color="#A9A9A9", lw=0.6, zorder=1)
            for x, value, color in zip(xs, vals, colors):
                ax.scatter(x, value, color=color, marker=markers[j], s=25, zorder=2)
        ax.set(xticks=[1, 2], xticklabels=["Acceleration\nlimited", "Discharge\nprotected"], ylabel=label, xlim=(0.7, 2.3))
        ax.set_title(title, loc="left", fontsize=9, fontweight="bold")
    ax = axes.flat[5]
    ax.axhline(0, color="#777777", lw=0.6)
    for j, condition in enumerate(conditions):
        for k, seed in enumerate(seeds):
            group = [r for r in sensitivity if int(r["seed"]) == seed and r["condition"] == condition]
            ax.plot([float(r["common_emitting_share"]) for r in group], [float(r["augmented_delta_CO2_kg"]) for r in group],
                    styles[k], color=colors[j], lw=1)
    ax.set(xlabel="Emitting share of source waiting", ylabel="Augmented CO$_2$ difference (kg)", xlim=(0, 1))
    ax.set_title("f  Source-boundary sensitivity", loc="left", fontsize=9, fontweight="bold")
    handles = [Line2D([], [], color="#555555", marker=m, linestyle=s, lw=0.8, label=f"Seed {seed}")
               for seed, m, s in zip(seeds, markers, styles)]
    fig.legend(handles=handles, frameon=False, ncol=3, loc="lower center", fontsize=8)
    fig.tight_layout(w_pad=1.3, h_pad=1.8, rect=(0, 0.075, 1, 1))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for suffix in ("pdf", "svg", "png"):
        fig.savefig(args.output_dir / f"controlled_acceleration_mechanism.{suffix}", dpi=180)
    plt.close(fig)
    caption = ("Controlled acceleration intervention with 1,600 completed passenger-car trips per condition and driver seed. "
               "Acceleration is limited to 1.30 m/s2; the protection condition restores 1.50 m/s2 during current protected "
               "green within 90 m before the stop line. Other driver parameters, requested departures, lanes, signal and "
               "downstream exit remain common. Panels a-e show differences from human driving. Service estimates use "
               "the same lane/green episodes with complete initial-cohort passages 13-28. Panel d reports elapsed time "
               "from the first green movement interval to initial passage 12. The source table additionally retains "
               "startup excess relative to twelve late-window headways; its change includes the reference-headway change. "
               "Requested-to-arrival time includes insertion delay. "
               "Each point is a seed-level estimate, with no vehicle-level confidence interval. Panel f adds only the "
               "previously unmodeled source waiting under a common emitting share and the same model's stationary rate. "
               "Teal and rust denote limited acceleration and discharge protection, respectively. The sensitivity is "
               "not an observed upstream inventory, an urban effect or a calibrated Berlin idle rate.")
    (args.output_dir / "caption.md").write_text(caption + "\n", encoding="utf-8")
    (args.output_dir / "figure_sources.json").write_text(json.dumps({"source_dir": str(source),
        "source_data": ["paired_seed_effects.csv", "matched_green_episode_effects.csv", "source_backlog_sensitivity.csv",
                        "source_backlog_break_even.csv", "source_backlog_definition.json"],
        "matplotlib_version": matplotlib.__version__}, indent=2), encoding="utf-8")
    print(str(args.output_dir), flush=True)


if __name__ == "__main__":
    main()
