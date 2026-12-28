"""Summarize initial-cohort headways by green episode, without IID vehicle intervals."""

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from reconcile_emission_trip_boundaries import read_rows
from run_emissions_interface_study import write_csv


def eligible(row):
    return all(row[key] == "True" for key in (
        "both_in_initial_stopped_queue", "continuous_protected_green", "receiving_space_proxy_clear"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--study-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--measurement-pattern", default="controlled_human_service_seed{seed}_long_drain")
    parser.add_argument("--startup-exclusions", default="4,6,8")
    parser.add_argument("--ordinal-limit", type=int, default=12)
    args = parser.parse_args()
    startups = [int(value) for value in args.startup_exclusions.split(",")]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    source, ordinal_groups, episode_groups = [], defaultdict(list), defaultdict(list)
    for seed in (1001, 1002):
        folder = args.study_dir / args.measurement_pattern.format(seed=seed)
        validation = json.loads((folder / "service_measurement_validation.json").read_text())
        if not validation["measurement_conditions_hold"]:
            raise ValueError("Incomplete loading cannot support the completed-cohort comparison")
        for row in read_rows(folder / "queued_service_headways.csv"):
            if not eligible(row):
                continue
            lane = int(row["approach_lane"].rsplit("_", 1)[1])
            episode = int(row["green_episode"])
            before = int(row["initial_queue_passes_before_current"])
            headway = float(row["front_headway_s"])
            source.append({"seed": seed, "lane": lane, "episode": episode,
                           "initial_cohort_passage_ordinal": before + 1, "headway_s": headway})
            ordinal_groups[(seed, lane, before + 1)].append(headway)
            for startup in startups:
                if before >= startup:
                    episode_groups[(seed, lane, startup, episode)].append(headway)
    ordinal_rows = [{"seed": seed, "lane": lane, "ordinal": ordinal, "headways": len(values),
                     "mean_headway_s": statistics.mean(values)}
                    for (seed, lane, ordinal), values in sorted(ordinal_groups.items())]
    episode_rows = [{"seed": seed, "lane": lane, "startup_excluded": startup, "episode": episode,
                     "headways": len(values), "episode_mean_headway_s": statistics.mean(values)}
                    for (seed, lane, startup, episode), values in sorted(episode_groups.items())]
    sensitivity, matched_sensitivity = [], []
    for seed in (1001, 1002):
        for lane in range(4):
            common_episodes = {r["episode"] for r in episode_rows
                               if (r["seed"], r["lane"], r["startup_excluded"]) == (seed, lane, max(startups))}
            for startup in startups:
                rows = [r for r in episode_rows if (r["seed"], r["lane"], r["startup_excluded"]) == (seed, lane, startup)]
                sensitivity.append({"seed": seed, "lane": lane, "startup_excluded": startup,
                                    "episodes": len(rows), "headways": sum(r["headways"] for r in rows),
                                    "equal_episode_mean_headway_s": statistics.mean(r["episode_mean_headway_s"] for r in rows)})
                matched = [r for r in rows if r["episode"] in common_episodes]
                matched_sensitivity.append({"seed": seed, "lane": lane, "startup_excluded": startup,
                                            "episodes": len(matched), "headways": sum(r["headways"] for r in matched),
                                            "equal_episode_mean_headway_s": statistics.mean(r["episode_mean_headway_s"] for r in matched)})
    for name, rows in (("source_headways", source), ("ordinal_means", ordinal_rows),
                       ("episode_means", episode_rows), ("startup_sensitivity", sensitivity),
                       ("matched_episode_sensitivity", matched_sensitivity)):
        write_csv(args.output_dir / f"{name}.csv", rows)
    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                         "pdf.fonttype": 42, "svg.fonttype": "none"})
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.6))
    colors = ["#296C85", "#A95138", "#56823B", "#8C648E"]
    for seed in (1001, 1002):
        style = "-" if seed == 1001 else "--"
        for lane, color in enumerate(colors):
            rows = [r for r in ordinal_rows if r["seed"] == seed and r["lane"] == lane and r["ordinal"] <= args.ordinal_limit]
            axes[0].plot([r["ordinal"] for r in rows], [r["mean_headway_s"] for r in rows],
                         style, color=color, lw=1, marker=".")
            rows = [r for r in matched_sensitivity if r["seed"] == seed and r["lane"] == lane]
            axes[1].plot([r["startup_excluded"] for r in rows], [r["equal_episode_mean_headway_s"] for r in rows],
                         style, color=color, lw=1, marker=".", label=f"Lane {lane}, seed {seed}")
    axes[0].set(xlabel="Passage order in initial stopped cohort", ylabel="Mean front headway (s)",
                xticks=list(range(4, args.ordinal_limit + 1, 4)))
    axes[1].set(xlabel="Initial stopped-cohort passages excluded", ylabel="Equal-episode mean headway (s)", xticks=startups)
    axes[0].set_title("a  Queue startup", loc="left", fontweight="bold")
    axes[1].set_title("b  Startup-exclusion sensitivity", loc="left", fontweight="bold")
    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=6.5, ncol=4, loc="lower center")
    fig.tight_layout(w_pad=1.8, rect=(0, 0.14, 1, 1))
    for suffix in ("pdf", "svg", "png"):
        fig.savefig(args.output_dir / f"queued_service_diagnostic.{suffix}", dpi=180)
    plt.close(fig)
    conditions = json.loads((folder / "controlled_loading_definition.json").read_text())
    caption = (f"Queued-discharge measurement under controlled human loading. Four lanes receive "
               f"{conditions['planned_vehicles'] // 4} requested passenger-car arrivals each, "
               f"with fixed lanes, a common signal history (minimum protected green "
               f"{conditions.get('minimum_protected_green_seconds', 0)} s; minimum red {conditions.get('minimum_red_seconds', 0)} s) "
               "and a transparent downstream exit. (a) Front-to-front headways by passage order among "
               "vehicles stopped at green onset. (b) Means of the episode-specific mean headways after "
               f"excluding {', '.join(str(value) for value in startups)} initial-cohort passages, using the same sufficiently long "
               "episodes for all exclusions within each lane and seed. The unrestricted episode "
               "comparison is also retained in the source data. This is a measurement sensitivity, not a "
               "causal contrast or an uncertainty interval. Solid and dashed lines denote driver seeds "
               "1001 and 1002. No moving receiving-platoon occupancy is classified as stopped-tail blockage. "
               "These controlled data do not estimate calibrated real-background urban capacity.")
    (args.output_dir / "caption.md").write_text(caption + "\n", encoding="utf-8")
    (args.output_dir / "figure_sources.json").write_text(json.dumps({
        "study_dir": str(args.study_dir), "matplotlib_version": matplotlib.__version__,
        "measurement_pattern": args.measurement_pattern, "startup_exclusions": startups,
        "ordinal_limit": args.ordinal_limit,
        "source_data": ["source_headways.csv", "ordinal_means.csv", "episode_means.csv",
                        "startup_sensitivity.csv", "matched_episode_sensitivity.csv"],
    }, indent=2))
    print(json.dumps({"matched_episode_sensitivity": matched_sensitivity}), flush=True)


if __name__ == "__main__":
    main()
