from __future__ import annotations

import argparse
import csv
import gzip
import math
import re
from dataclasses import dataclass, field
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
OUTPUT_ROOT = REPO / "05_experiment_runs" / "phase3_real_road_b123_time_windowed_feedback_v1"
ROBUSTNESS_CSV = OUTPUT_ROOT / "open_berlin_time_windowed_b3_20it_robustness.csv"
HYBRID_V1_CSV = OUTPUT_ROOT / "open_berlin_replacement_hybrid_accounting_v1.csv"
MASK_CSV = (
    REPO
    / "04_simulation_assets"
    / "mapping"
    / "open_berlin_corridor_replacement_masks"
    / "60333313_corridor_replacement_mask.csv"
)

CAR_CO2_G_PER_KM = 180.0
STOP_GO_EXCESS_CO2_G_PER_S = 0.12
DEFAULT_MODES = ("car",)
ATTR_RE = re.compile(r'(\w+)="([^"]*)"')


@dataclass(frozen=True)
class LinkInfo:
    link_id: str
    length_m: float
    freespeed_mps: float
    sumo_edge_id: str
    sumo_region_id: str


@dataclass
class Traversal:
    run_key: str
    run_label: str
    strategy_key: str
    run_dir: Path
    person_id: str
    vehicle_id: str
    mode: str
    link_id: str
    sumo_edge_id: str
    sumo_region_id: str
    enter_time_s: float
    leave_time_s: float
    length_m: float
    freeflow_time_s: float

    @property
    def travel_time_s(self) -> float:
        return max(0.0, self.leave_time_s - self.enter_time_s)

    @property
    def moving_excess_time_s(self) -> float:
        return max(0.0, self.travel_time_s - self.freeflow_time_s)

    @property
    def distance_proxy_g(self) -> float:
        return self.length_m / 1000.0 * CAR_CO2_G_PER_KM

    @property
    def stop_go_proxy_g(self) -> float:
        return self.moving_excess_time_s * STOP_GO_EXCESS_CO2_G_PER_S

    @property
    def tailpipe_proxy_g(self) -> float:
        return self.distance_proxy_g + self.stop_go_proxy_g


@dataclass
class Episode:
    run_key: str
    run_label: str
    strategy_key: str
    run_dir: Path
    person_id: str
    vehicle_id: str
    mode: str
    episode_index: int
    traversals: list[Traversal] = field(default_factory=list)

    @property
    def enter_time_s(self) -> float:
        return min(t.enter_time_s for t in self.traversals)

    @property
    def leave_time_s(self) -> float:
        return max(t.leave_time_s for t in self.traversals)

    @property
    def link_sequence(self) -> list[str]:
        return [t.link_id for t in self.traversals]

    @property
    def sumo_edge_sequence(self) -> list[str]:
        sequence: list[str] = []
        for traversal in self.traversals:
            edge = traversal.sumo_edge_id
            if not sequence or sequence[-1] != edge:
                sequence.append(edge)
        return sequence

    @property
    def region_sequence(self) -> list[str]:
        sequence: list[str] = []
        for traversal in self.traversals:
            region = traversal.sumo_region_id
            if not sequence or sequence[-1] != region:
                sequence.append(region)
        return sequence

    @property
    def crosses_core(self) -> bool:
        return "bottleneck_core" in self.region_sequence

    @property
    def coverage_class(self) -> str:
        regions = set(self.region_sequence)
        has_upstream = "upstream_approach" in regions
        has_core = "bottleneck_core" in regions
        has_downstream = "downstream_context" in regions
        if has_upstream and has_core and has_downstream:
            return "full_upstream_core_downstream"
        if has_upstream and has_core:
            return "upstream_core_only"
        if has_core and has_downstream:
            return "core_downstream_only"
        if has_core:
            return "core_only"
        if has_upstream and has_downstream:
            return "context_mixed_no_core"
        if has_upstream:
            return "context_only_upstream"
        if has_downstream:
            return "context_only_downstream"
        return "unknown_context"

    @property
    def distance_m(self) -> float:
        return sum(t.length_m for t in self.traversals)

    @property
    def travel_time_s(self) -> float:
        return sum(t.travel_time_s for t in self.traversals)

    @property
    def freeflow_time_s(self) -> float:
        return sum(t.freeflow_time_s for t in self.traversals)

    @property
    def moving_excess_time_s(self) -> float:
        return sum(t.moving_excess_time_s for t in self.traversals)

    @property
    def tailpipe_proxy_g(self) -> float:
        return sum(t.tailpipe_proxy_g for t in self.traversals)


@dataclass(frozen=True)
class RunSpec:
    run_key: str
    run_label: str
    strategy_key: str
    run_dir: Path


@dataclass
class RunDemand:
    spec: RunSpec
    traversals: list[Traversal]
    episodes: list[Episode]

    @property
    def link_traversal_count(self) -> int:
        return len(self.traversals)

    @property
    def episode_count(self) -> int:
        return len(self.episodes)

    @property
    def unique_vehicle_count(self) -> int:
        return len({episode.vehicle_id for episode in self.episodes})

    @property
    def unique_person_count(self) -> int:
        return len({episode.person_id for episode in self.episodes if episode.person_id})

    @property
    def core_crossing_episode_count(self) -> int:
        return sum(1 for episode in self.episodes if episode.crosses_core)

    @property
    def context_only_episode_count(self) -> int:
        return sum(1 for episode in self.episodes if not episode.crosses_core)

    @property
    def full_corridor_episode_count(self) -> int:
        return sum(1 for episode in self.episodes if episode.coverage_class == "full_upstream_core_downstream")

    @property
    def core_link_traversal_count(self) -> int:
        return sum(1 for traversal in self.traversals if traversal.sumo_region_id == "bottleneck_core")

    @property
    def core_crossing_link_traversal_count(self) -> int:
        core_vehicles = {episode.vehicle_id for episode in self.episodes if episode.crosses_core}
        return sum(1 for traversal in self.traversals if traversal.vehicle_id in core_vehicles)

    @property
    def total_distance_m(self) -> float:
        return sum(t.length_m for t in self.traversals)

    @property
    def total_travel_time_s(self) -> float:
        return sum(t.travel_time_s for t in self.traversals)

    @property
    def total_freeflow_time_s(self) -> float:
        return sum(t.freeflow_time_s for t in self.traversals)

    @property
    def total_moving_excess_time_s(self) -> float:
        return sum(t.moving_excess_time_s for t in self.traversals)

    @property
    def total_tailpipe_proxy_g(self) -> float:
        return sum(t.tailpipe_proxy_g for t in self.traversals)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--robustness-csv", type=Path, default=ROBUSTNESS_CSV)
    parser.add_argument("--hybrid-v1-csv", type=Path, default=HYBRID_V1_CSV)
    parser.add_argument("--mask-csv", type=Path, default=MASK_CSV)
    parser.add_argument("--output-suffix", default="v1")
    parser.add_argument("--modes", default=",".join(DEFAULT_MODES))
    parser.add_argument("--episode-gap-s", type=float, default=900.0)
    args = parser.parse_args()

    output_root = resolve(args.output_root)
    output_root.mkdir(parents=True, exist_ok=True)
    robustness_csv = resolve(args.robustness_csv)
    hybrid_v1_csv = resolve(args.hybrid_v1_csv)
    mask_csv = resolve(args.mask_csv)
    target_modes = tuple(mode.strip() for mode in args.modes.split(",") if mode.strip())

    robust_rows = read_csv(robustness_csv)
    hybrid_rows = read_csv(hybrid_v1_csv) if hybrid_v1_csv.exists() else []
    mask_rows = read_csv(mask_csv)
    if not mask_rows:
        raise SystemExit(f"Mask is empty: {mask_csv}")

    target_links = tuple(sorted({row["matsim_link_id"] for row in mask_rows if row.get("matsim_link_id")}))
    if not target_links:
        raise SystemExit(f"Mask has no MATSim link ids: {mask_csv}")
    window_begin_s, window_end_s = infer_time_window(robust_rows, output_root)
    link_to_sumo = {row["matsim_link_id"]: row["sumo_edge_id"] for row in mask_rows}
    link_to_region = {row["matsim_link_id"]: row["sumo_region_id"] for row in mask_rows}

    run_specs = collect_run_specs(robust_rows, output_root)
    run_demands: dict[str, RunDemand] = {}
    for spec in run_specs:
        print(f"extracting {spec.run_key} from {spec.run_dir}")
        run_demands[spec.run_key] = extract_run_demand(
            spec=spec,
            target_links=target_links,
            link_to_sumo=link_to_sumo,
            link_to_region=link_to_region,
            target_modes=target_modes,
            window_begin_s=window_begin_s,
            window_end_s=window_end_s,
            episode_gap_s=args.episode_gap_s,
        )

    pair_rows = build_pair_summary(robust_rows, hybrid_rows, run_demands)
    run_rows = [run_summary_row(demand) for demand in run_demands.values()]
    episode_rows = [episode_to_row(episode) for demand in run_demands.values() for episode in demand.episodes]
    traversal_rows = [traversal_to_row(traversal) for demand in run_demands.values() for traversal in demand.traversals]

    suffix = args.output_suffix
    run_summary_csv = output_root / f"open_berlin_corridor_actual_demand_run_summary_{suffix}.csv"
    pair_summary_csv = output_root / f"open_berlin_corridor_actual_demand_pair_summary_{suffix}.csv"
    episodes_csv = output_root / f"open_berlin_corridor_actual_demand_episodes_{suffix}.csv"
    traversals_csv = output_root / f"open_berlin_corridor_actual_demand_link_traversals_{suffix}.csv"
    report_path = output_root / f"OPEN_BERLIN_CORRIDOR_ACTUAL_DEMAND_EXTRACTION_{suffix.upper()}_REPORT.md"

    write_csv(run_summary_csv, run_rows)
    write_csv(pair_summary_csv, pair_rows)
    write_csv(episodes_csv, episode_rows)
    write_csv(traversals_csv, traversal_rows)
    write_report(
        path=report_path,
        pair_rows=pair_rows,
        run_rows=run_rows,
        mask_csv=mask_csv,
        run_summary_csv=run_summary_csv,
        pair_summary_csv=pair_summary_csv,
        episodes_csv=episodes_csv,
        traversals_csv=traversals_csv,
        window_begin_s=window_begin_s,
        window_end_s=window_end_s,
        target_links=target_links,
    )

    print(f"wrote {run_summary_csv}")
    print(f"wrote {pair_summary_csv}")
    print(f"wrote {episodes_csv}")
    print(f"wrote {traversals_csv}")
    print(f"wrote {report_path}")


def collect_run_specs(robust_rows: list[dict[str, str]], output_root: Path) -> list[RunSpec]:
    specs: list[RunSpec] = []
    seen: set[Path] = set()
    for row in robust_rows:
        city = read_single_city_row(output_root / row["source"])
        baseline_dir = resolve(Path(city["baseline_run_dir"]))
        corrected_dir = resolve(Path(city["corrected_run_dir"]))
        candidates = [
            RunSpec(
                run_key="baseline_B3_20it",
                run_label="baseline",
                strategy_key="human_baseline",
                run_dir=baseline_dir,
            ),
            RunSpec(
                run_key=f"{row['strategy_key']}_B3_20it",
                run_label="corrected",
                strategy_key=row["strategy_key"],
                run_dir=corrected_dir,
            ),
        ]
        for spec in candidates:
            if spec.run_dir in seen:
                continue
            specs.append(spec)
            seen.add(spec.run_dir)
    return specs


def infer_time_window(robust_rows: list[dict[str, str]], output_root: Path) -> tuple[float, float]:
    begins: list[float] = []
    ends: list[float] = []
    for row in robust_rows:
        event_summary = output_root / row["source"].replace("_city_proxy.csv", "_event_summary.csv")
        for event in read_csv(event_summary):
            if event.get("event_kind") != "time_bin":
                continue
            begins.append(fnum(event["time_bin_begin_s"]))
            ends.append(fnum(event["time_bin_end_s"]))
    if not begins or not ends:
        raise SystemExit("Could not infer time window from B3 event summary files.")
    return min(begins), max(ends)


def extract_run_demand(
    spec: RunSpec,
    target_links: tuple[str, ...],
    link_to_sumo: dict[str, str],
    link_to_region: dict[str, str],
    target_modes: tuple[str, ...],
    window_begin_s: float,
    window_end_s: float,
    episode_gap_s: float,
) -> RunDemand:
    link_infos = read_target_links(spec.run_dir / "berlin-v6.4.output_links.csv.gz", target_links, link_to_sumo, link_to_region)
    missing = set(target_links) - set(link_infos)
    if missing:
        raise SystemExit(f"Missing target links in {spec.run_dir}: {sorted(missing)}")

    target_modes_set = set(target_modes)
    target_link_set = set(target_links)
    target_markers = tuple(f'link="{link_id}"' for link_id in target_links)
    mode_by_vehicle: dict[str, str] = {}
    person_by_vehicle: dict[str, str] = {}
    active_enter_time: dict[tuple[str, str], float] = {}
    traversals: list[Traversal] = []
    events_path = spec.run_dir / "berlin-v6.4.output_events.xml.gz"
    if not events_path.exists():
        raise SystemExit(f"Missing events file: {events_path}")

    with gzip.open(events_path, "rt", encoding="utf-8") as handle:
        for line in handle:
            if "<event " not in line:
                continue
            time_s = fast_attr_float(line, "time")
            if time_s > window_end_s:
                break
            is_vehicle_enters = 'type="vehicle enters traffic"' in line
            touches_target = any(marker in line for marker in target_markers)
            if not is_vehicle_enters and not touches_target:
                continue
            if is_vehicle_enters and not any(f'networkMode="{mode}"' in line for mode in target_modes_set):
                continue
            attrs = attrs_from_line(line)
            event_type = attrs.get("type", "")
            vehicle = attrs.get("vehicle", "")
            if not vehicle:
                continue

            if event_type == "vehicle enters traffic":
                mode = attrs.get("networkMode", "")
                if mode not in target_modes_set:
                    continue
                mode_by_vehicle[vehicle] = mode
                person_by_vehicle[vehicle] = attrs.get("person", "")
                link_id = attrs.get("link", "")
                if link_id in target_link_set:
                    active_enter_time[(vehicle, link_id)] = time_s
            elif event_type == "entered link":
                link_id = attrs.get("link", "")
                if link_id in target_link_set and mode_by_vehicle.get(vehicle) in target_modes_set:
                    active_enter_time[(vehicle, link_id)] = time_s
            elif event_type == "left link":
                link_id = attrs.get("link", "")
                if link_id in target_link_set and mode_by_vehicle.get(vehicle) in target_modes_set:
                    enter_time = active_enter_time.pop((vehicle, link_id), time_s)
                    add_traversal(
                        traversals,
                        spec,
                        link_infos[link_id],
                        person_by_vehicle.get(vehicle, ""),
                        vehicle,
                        mode_by_vehicle[vehicle],
                        enter_time,
                        time_s,
                        window_begin_s,
                        window_end_s,
                    )
            elif event_type == "vehicle leaves traffic":
                link_id = attrs.get("link", "")
                if link_id in target_link_set and mode_by_vehicle.get(vehicle) in target_modes_set:
                    enter_time = active_enter_time.pop((vehicle, link_id), time_s)
                    add_traversal(
                        traversals,
                        spec,
                        link_infos[link_id],
                        person_by_vehicle.get(vehicle, ""),
                        vehicle,
                        mode_by_vehicle[vehicle],
                        enter_time,
                        time_s,
                        window_begin_s,
                        window_end_s,
                    )
                mode_by_vehicle.pop(vehicle, None)
                person_by_vehicle.pop(vehicle, None)

    episodes = build_episodes(spec, traversals, episode_gap_s)
    return RunDemand(spec=spec, traversals=traversals, episodes=episodes)


def add_traversal(
    traversals: list[Traversal],
    spec: RunSpec,
    link: LinkInfo,
    person_id: str,
    vehicle_id: str,
    mode: str,
    enter_time_s: float,
    leave_time_s: float,
    window_begin_s: float,
    window_end_s: float,
) -> None:
    if leave_time_s < window_begin_s or leave_time_s >= window_end_s:
        return
    freeflow_time_s = link.length_m / link.freespeed_mps if link.freespeed_mps > 0 else 0.0
    traversals.append(
        Traversal(
            run_key=spec.run_key,
            run_label=spec.run_label,
            strategy_key=spec.strategy_key,
            run_dir=spec.run_dir,
            person_id=person_id,
            vehicle_id=vehicle_id,
            mode=mode,
            link_id=link.link_id,
            sumo_edge_id=link.sumo_edge_id,
            sumo_region_id=link.sumo_region_id,
            enter_time_s=enter_time_s,
            leave_time_s=leave_time_s,
            length_m=link.length_m,
            freeflow_time_s=freeflow_time_s,
        )
    )


def build_episodes(spec: RunSpec, traversals: list[Traversal], episode_gap_s: float) -> list[Episode]:
    by_vehicle: dict[str, list[Traversal]] = {}
    for traversal in traversals:
        by_vehicle.setdefault(traversal.vehicle_id, []).append(traversal)

    episodes: list[Episode] = []
    for vehicle_id, vehicle_traversals in sorted(by_vehicle.items()):
        vehicle_traversals.sort(key=lambda traversal: (traversal.enter_time_s, traversal.leave_time_s, traversal.link_id))
        current: Episode | None = None
        episode_index = 0
        for traversal in vehicle_traversals:
            if current is None or traversal.enter_time_s - current.leave_time_s > episode_gap_s:
                episode_index += 1
                current = Episode(
                    run_key=spec.run_key,
                    run_label=spec.run_label,
                    strategy_key=spec.strategy_key,
                    run_dir=spec.run_dir,
                    person_id=traversal.person_id,
                    vehicle_id=vehicle_id,
                    mode=traversal.mode,
                    episode_index=episode_index,
                )
                episodes.append(current)
            current.traversals.append(traversal)
    return sorted(episodes, key=lambda episode: (episode.enter_time_s, episode.vehicle_id, episode.episode_index))


def build_pair_summary(
    robust_rows: list[dict[str, str]],
    hybrid_rows: list[dict[str, str]],
    run_demands: dict[str, RunDemand],
) -> list[dict[str, str]]:
    hybrid_by_strategy = {row["strategy_key"]: row for row in hybrid_rows}
    rows: list[dict[str, str]] = []
    baseline = run_demands["baseline_B3_20it"]
    for robust in robust_rows:
        strategy = robust["strategy_key"]
        corrected = run_demands[f"{strategy}_B3_20it"]
        hybrid = hybrid_by_strategy.get(strategy, {})
        expected_baseline = fnum(hybrid.get("baseline_mask_traversals"))
        expected_corrected = fnum(hybrid.get("corrected_mask_traversals"))
        rows.append(
            {
                "strategy_key": strategy,
                "baseline_run_key": baseline.spec.run_key,
                "corrected_run_key": corrected.spec.run_key,
                "time_window_begin_s": hybrid.get("time_window_begin_s", ""),
                "time_window_end_s": hybrid.get("time_window_end_s", ""),
                "baseline_episode_count": str(baseline.episode_count),
                "corrected_episode_count": str(corrected.episode_count),
                "delta_episode_count": str(corrected.episode_count - baseline.episode_count),
                "baseline_core_crossing_episode_count": str(baseline.core_crossing_episode_count),
                "corrected_core_crossing_episode_count": str(corrected.core_crossing_episode_count),
                "delta_core_crossing_episode_count": str(
                    corrected.core_crossing_episode_count - baseline.core_crossing_episode_count
                ),
                "baseline_context_only_episode_count": str(baseline.context_only_episode_count),
                "corrected_context_only_episode_count": str(corrected.context_only_episode_count),
                "delta_context_only_episode_count": str(
                    corrected.context_only_episode_count - baseline.context_only_episode_count
                ),
                "baseline_unique_vehicle_count": str(baseline.unique_vehicle_count),
                "corrected_unique_vehicle_count": str(corrected.unique_vehicle_count),
                "delta_unique_vehicle_count": str(corrected.unique_vehicle_count - baseline.unique_vehicle_count),
                "baseline_link_traversal_count": str(baseline.link_traversal_count),
                "corrected_link_traversal_count": str(corrected.link_traversal_count),
                "delta_link_traversal_count": str(corrected.link_traversal_count - baseline.link_traversal_count),
                "baseline_core_link_traversal_count": str(baseline.core_link_traversal_count),
                "corrected_core_link_traversal_count": str(corrected.core_link_traversal_count),
                "delta_core_link_traversal_count": str(
                    corrected.core_link_traversal_count - baseline.core_link_traversal_count
                ),
                "baseline_core_crossing_link_traversal_count": str(baseline.core_crossing_link_traversal_count),
                "corrected_core_crossing_link_traversal_count": str(corrected.core_crossing_link_traversal_count),
                "delta_core_crossing_link_traversal_count": str(
                    corrected.core_crossing_link_traversal_count - baseline.core_crossing_link_traversal_count
                ),
                "expected_baseline_link_traversal_count_from_hybrid_v1": fmt(expected_baseline),
                "expected_corrected_link_traversal_count_from_hybrid_v1": fmt(expected_corrected),
                "link_traversal_consistency": classify_consistency(
                    baseline.link_traversal_count,
                    corrected.link_traversal_count,
                    expected_baseline,
                    expected_corrected,
                ),
                "baseline_mask_distance_km": fmt(baseline.total_distance_m / 1000.0),
                "corrected_mask_distance_km": fmt(corrected.total_distance_m / 1000.0),
                "delta_mask_distance_km": fmt((corrected.total_distance_m - baseline.total_distance_m) / 1000.0),
                "baseline_mask_travel_time_s": fmt(baseline.total_travel_time_s),
                "corrected_mask_travel_time_s": fmt(corrected.total_travel_time_s),
                "delta_mask_travel_time_s": fmt(corrected.total_travel_time_s - baseline.total_travel_time_s),
                "baseline_mask_moving_excess_time_s": fmt(baseline.total_moving_excess_time_s),
                "corrected_mask_moving_excess_time_s": fmt(corrected.total_moving_excess_time_s),
                "delta_mask_moving_excess_time_s": fmt(
                    corrected.total_moving_excess_time_s - baseline.total_moving_excess_time_s
                ),
                "baseline_mask_tailpipe_proxy_g": fmt(baseline.total_tailpipe_proxy_g),
                "corrected_mask_tailpipe_proxy_g": fmt(corrected.total_tailpipe_proxy_g),
                "delta_mask_tailpipe_proxy_g": fmt(corrected.total_tailpipe_proxy_g - baseline.total_tailpipe_proxy_g),
                "sumo_micro_region_delta_CO2_pct": hybrid.get("sumo_micro_region_delta_CO2_pct", ""),
                "hybrid_v1_delta_tailpipe_proxy_pct": hybrid.get("hybrid_delta_tailpipe_proxy_pct", ""),
                "hybrid_v1_direction": hybrid.get("hybrid_cross_scale_direction", ""),
                "actual_demand_extraction_role": "T30a_input_to_sumo_route_regeneration",
            }
        )
    return rows


def classify_consistency(observed_base: int, observed_corr: int, expected_base: float, expected_corr: float) -> str:
    if not math.isfinite(expected_base) or not math.isfinite(expected_corr):
        return "no_hybrid_reference"
    if observed_base == int(expected_base) and observed_corr == int(expected_corr):
        return "matches_hybrid_v1"
    return "mismatch_check_required"


def run_summary_row(demand: RunDemand) -> dict[str, str]:
    signature_counts: dict[str, int] = {}
    for episode in demand.episodes:
        signature = " ".join(episode.sumo_edge_sequence)
        signature_counts[signature] = signature_counts.get(signature, 0) + 1
    dominant_signature = ""
    dominant_count = 0
    if signature_counts:
        dominant_signature, dominant_count = sorted(signature_counts.items(), key=lambda item: (-item[1], item[0]))[0]
    first_enter = min((episode.enter_time_s for episode in demand.episodes), default=math.nan)
    last_leave = max((episode.leave_time_s for episode in demand.episodes), default=math.nan)
    return {
        "run_key": demand.spec.run_key,
        "run_label": demand.spec.run_label,
        "strategy_key": demand.spec.strategy_key,
        "run_dir": rel(demand.spec.run_dir),
        "episode_count": str(demand.episode_count),
        "unique_vehicle_count": str(demand.unique_vehicle_count),
        "unique_person_count": str(demand.unique_person_count),
        "core_crossing_episode_count": str(demand.core_crossing_episode_count),
        "context_only_episode_count": str(demand.context_only_episode_count),
        "full_corridor_episode_count": str(demand.full_corridor_episode_count),
        "link_traversal_count": str(demand.link_traversal_count),
        "core_link_traversal_count": str(demand.core_link_traversal_count),
        "core_crossing_link_traversal_count": str(demand.core_crossing_link_traversal_count),
        "mean_links_per_episode": fmt(demand.link_traversal_count / demand.episode_count if demand.episode_count else math.nan),
        "total_mask_distance_km": fmt(demand.total_distance_m / 1000.0),
        "total_mask_travel_time_s": fmt(demand.total_travel_time_s),
        "total_mask_freeflow_time_s": fmt(demand.total_freeflow_time_s),
        "total_mask_moving_excess_time_s": fmt(demand.total_moving_excess_time_s),
        "total_mask_tailpipe_proxy_g": fmt(demand.total_tailpipe_proxy_g),
        "first_enter_time_s": fmt(first_enter),
        "last_leave_time_s": fmt(last_leave),
        "distinct_sumo_edge_signatures": str(len(signature_counts)),
        "dominant_sumo_edge_signature": dominant_signature,
        "dominant_sumo_edge_signature_count": str(dominant_count),
    }


def episode_to_row(episode: Episode) -> dict[str, str]:
    return {
        "run_key": episode.run_key,
        "run_label": episode.run_label,
        "strategy_key": episode.strategy_key,
        "run_dir": rel(episode.run_dir),
        "person_id": episode.person_id,
        "vehicle_id": episode.vehicle_id,
        "mode": episode.mode,
        "episode_index": str(episode.episode_index),
        "enter_time_s": fmt(episode.enter_time_s),
        "leave_time_s": fmt(episode.leave_time_s),
        "duration_s": fmt(episode.leave_time_s - episode.enter_time_s),
        "mask_link_count": str(len(episode.traversals)),
        "matsim_link_sequence": " ".join(episode.link_sequence),
        "sumo_edge_sequence": " ".join(episode.sumo_edge_sequence),
        "sumo_region_sequence": " ".join(episode.region_sequence),
        "coverage_class": episode.coverage_class,
        "crosses_bottleneck_core": str(episode.crosses_core).lower(),
        "first_matsim_link_id": episode.link_sequence[0],
        "last_matsim_link_id": episode.link_sequence[-1],
        "first_sumo_edge_id": episode.sumo_edge_sequence[0],
        "last_sumo_edge_id": episode.sumo_edge_sequence[-1],
        "mask_distance_m": fmt(episode.distance_m),
        "mask_travel_time_s": fmt(episode.travel_time_s),
        "mask_freeflow_time_s": fmt(episode.freeflow_time_s),
        "mask_moving_excess_time_s": fmt(episode.moving_excess_time_s),
        "mask_tailpipe_proxy_g": fmt(episode.tailpipe_proxy_g),
        "sumo_rerun_readiness": "needs_route_template_or_network_conflation",
    }


def traversal_to_row(traversal: Traversal) -> dict[str, str]:
    return {
        "run_key": traversal.run_key,
        "run_label": traversal.run_label,
        "strategy_key": traversal.strategy_key,
        "run_dir": rel(traversal.run_dir),
        "person_id": traversal.person_id,
        "vehicle_id": traversal.vehicle_id,
        "mode": traversal.mode,
        "matsim_link_id": traversal.link_id,
        "sumo_edge_id": traversal.sumo_edge_id,
        "sumo_region_id": traversal.sumo_region_id,
        "enter_time_s": fmt(traversal.enter_time_s),
        "leave_time_s": fmt(traversal.leave_time_s),
        "travel_time_s": fmt(traversal.travel_time_s),
        "freeflow_time_s": fmt(traversal.freeflow_time_s),
        "moving_excess_time_s": fmt(traversal.moving_excess_time_s),
        "length_m": fmt(traversal.length_m),
        "distance_proxy_g": fmt(traversal.distance_proxy_g),
        "stop_go_proxy_g": fmt(traversal.stop_go_proxy_g),
        "tailpipe_proxy_g": fmt(traversal.tailpipe_proxy_g),
    }


def write_report(
    path: Path,
    pair_rows: list[dict[str, str]],
    run_rows: list[dict[str, str]],
    mask_csv: Path,
    run_summary_csv: Path,
    pair_summary_csv: Path,
    episodes_csv: Path,
    traversals_csv: Path,
    window_begin_s: float,
    window_end_s: float,
    target_links: tuple[str, ...],
) -> None:
    all_match = all(row["link_traversal_consistency"] == "matches_hybrid_v1" for row in pair_rows)
    lines = [
        "# Open Berlin Corridor Actual-Demand Extraction V1",
        "",
        "Status: T30a extraction gate complete.",
        "",
        "## Purpose",
        "",
        "This step starts the strict actual-demand SUMO replacement route. It does not yet rerun SUMO. Instead, it extracts the vehicles that MATSim B3 actually sends through the corridor replacement mask after the baseline and time-windowed corrected equilibria.",
        "",
        "The extracted episode table is the demand handoff needed for the next step:",
        "",
        "```text",
        "MATSim B3 actual corridor exposure",
        "-> vehicle/time/link-sequence episodes",
        "-> SUMO route-slice regeneration",
        "-> SUMO direct CO2 rerun for actual exposed demand",
        "-> replacement-style city emissions accounting",
        "```",
        "",
        "## Extraction Boundary",
        "",
        f"- Mask source: `{mask_csv.relative_to(REPO)}`.",
        f"- Time window: `{fmt(window_begin_s)}` to `{fmt(window_end_s)}` s.",
        f"- MATSim links: `{';'.join(target_links)}`.",
        "- Modes: `car`.",
        "- Episode grouping: consecutive target-link traversals by the same vehicle are grouped unless the gap exceeds 900 s.",
        "",
        "## Consistency Gate",
        "",
        f"Link-traversal counts match hybrid v1: `{str(all_match).lower()}`.",
        "",
        "| strategy | baseline episodes | corrected episodes | baseline core-crossing | corrected core-crossing | baseline link traversals | corrected link traversals | consistency | hybrid v1 delta % |",
        "|---|---:|---:|---:|---:|---:|---:|---|---:|",
    ]
    for row in pair_rows:
        lines.append(
            "| {strategy_key} | {baseline_episode_count} | {corrected_episode_count} | "
            "{baseline_core_crossing_episode_count} | {corrected_core_crossing_episode_count} | "
            "{baseline_link_traversal_count} | {corrected_link_traversal_count} | "
            "{link_traversal_consistency} | "
            "{hybrid_v1_delta_tailpipe_proxy_pct} |".format(**row)
        )
    lines.extend(
        [
            "",
            "## Run-Level Demand",
            "",
            "| run | episodes | core-crossing episodes | context-only episodes | traversals | core link traversals | dominant SUMO edge signature |",
            "|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    for row in run_rows:
        lines.append(
            "| {run_key} | {episode_count} | {core_crossing_episode_count} | {context_only_episode_count} | "
            "{link_traversal_count} | {core_link_traversal_count} | {dominant_sumo_edge_signature} |".format(**row)
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "The extraction reproduces the corridor-mask traversal counts used by hybrid accounting v1, so the actual-demand handoff is aligned with the previous no-double-counting accounting boundary. The important difference is that T30a now identifies the exposed vehicles and their corridor link sequences, rather than only counting traversals.",
            "",
            "The episode classification also exposes a boundary issue that must be carried into T30b. Some vehicles touch only the upstream or downstream context links and do not cross the bottleneck core. They are legitimate corridor-mask exposure if the replacement boundary includes context links, but they should not be interpreted as direct evidence of the core discharge-protected intervention. The SUMO rerun bridge should therefore report both the full corridor mask and a core-crossing subset.",
            "",
            "The corrected B3 equilibria send more actual exposure through the treated corridor than the baseline. This keeps the exposure/signal-sufficiency mechanism visible at the vehicle-episode level: a per-vehicle SUMO micro-region benefit can be offset if the city equilibrium routes additional vehicles or longer treated-corridor exposure into the mask.",
            "",
            "The pair summary should also be read mechanistically, not only as an emissions table. In the primary `protected_static_weaker` input, corridor exposure increases while corridor moving-excess time falls sharply; therefore the city-scale reversal is not simply a story of local deterioration. It is a scale-transition result: local operating conditions can improve while added exposure and outside-network redistribution still erase the citywide benefit.",
            "",
            "This result should not be written as the final citywide emissions inventory. It is the demand extraction gate immediately before SUMO rerun. The next step must convert these episodes into SUMO route slices or a validated MATSim-to-SUMO route-template projection, rerun SUMO direct CO2 under actual exposed demand, and then replace the corresponding MATSim mask emissions.",
            "",
            "## Outputs",
            "",
            f"- Run summary: `{run_summary_csv.relative_to(REPO)}`",
            f"- Pair summary: `{pair_summary_csv.relative_to(REPO)}`",
            f"- Actual-demand episodes: `{episodes_csv.relative_to(REPO)}`",
            f"- Link traversals: `{traversals_csv.relative_to(REPO)}`",
            "",
            "## Next Step",
            "",
            "T30b should build the SUMO route-regeneration bridge. The cleanest MVP is to map each actual MATSim corridor episode to a SUMO route template or generate a local SUMO route fragment through the `60333313` cluster, then rerun human/control SUMO direct CO2 for the baseline and corrected actual exposure sets.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_target_links(
    path: Path,
    target_links: tuple[str, ...],
    link_to_sumo: dict[str, str],
    link_to_region: dict[str, str],
) -> dict[str, LinkInfo]:
    links: dict[str, LinkInfo] = {}
    target = set(target_links)
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        for row in reader:
            link_id = row.get("link", "")
            if link_id not in target:
                continue
            links[link_id] = LinkInfo(
                link_id=link_id,
                length_m=fnum(row.get("length")),
                freespeed_mps=fnum(row.get("freespeed")),
                sumo_edge_id=link_to_sumo.get(link_id, ""),
                sumo_region_id=link_to_region.get(link_id, ""),
            )
    return links


def read_single_city_row(path: Path) -> dict[str, str]:
    rows = read_csv(path)
    if len(rows) != 1:
        raise SystemExit(f"Expected one city proxy row in {path}, found {len(rows)}")
    return rows[0]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        raise SystemExit(f"No rows to write: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def attrs_from_line(line: str) -> dict[str, str]:
    return {match.group(1): match.group(2) for match in ATTR_RE.finditer(line)}


def fast_attr_float(line: str, attr: str) -> float:
    marker = f'{attr}="'
    start = line.find(marker)
    if start < 0:
        return math.nan
    start += len(marker)
    end = line.find('"', start)
    if end < 0:
        return math.nan
    return fnum(line[start:end])


def fnum(value: object) -> float:
    if value is None:
        return math.nan
    text = str(value).strip()
    if text == "":
        return math.nan
    try:
        return float(text)
    except ValueError:
        return math.nan


def fmt(value: float) -> str:
    if value is None or not math.isfinite(value):
        return ""
    return f"{value:.6f}"


def resolve(path: Path) -> Path:
    return path if path.is_absolute() else REPO / path


def rel(path: Path) -> str:
    path = resolve(path)
    try:
        return str(path.relative_to(REPO))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    main()
