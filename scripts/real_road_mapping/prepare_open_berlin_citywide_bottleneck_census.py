from __future__ import annotations

import argparse
import csv
import gzip
import math
import re
import statistics
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path


DEFAULT_OPEN_BERLIN_RUN = Path(
    "05_experiment_runs/phase2_matsim_open_berlin_smoke/open_berlin_v6p4_1pct_0it"
)
DEFAULT_MAPPING_DIR = Path("04_simulation_assets/mapping/open_berlin_to_sumo_mitte")
DEFAULT_OUTPUT_DIR = Path("04_simulation_assets/mapping/open_berlin_citywide_bottleneck_census")
ROAD_MODES = {"car", "truck", "freight", "ride"}
WKT_NUMBER_RE = re.compile(r"[-+]?\d+(?:\.\d+)?")


@dataclass
class LinkInfo:
    link_id: str
    from_node: str
    to_node: str
    length_m: float
    freespeed_mps: float
    capacity_veh_h: float
    lanes: float
    modes: str
    vol_car: float
    vol_freight: float
    vol_truck: float
    road_type: str
    name: str
    geometry_wkt: str
    midpoint_x: float
    midpoint_y: float


@dataclass
class LinkEventStats:
    observed_count: int = 0
    travel_time_sum_s: float = 0.0
    travel_time_max_s: float = 0.0
    hourly_left_counts: Counter[int] = field(default_factory=Counter)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--open-berlin-run", type=Path, default=DEFAULT_OPEN_BERLIN_RUN)
    parser.add_argument("--mapping-dir", type=Path, default=DEFAULT_MAPPING_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--min-observed-count", type=int, default=20)
    parser.add_argument("--min-peak-hour-count", type=int, default=5)
    parser.add_argument("--sample-rate", type=float, default=0.01)
    parser.add_argument("--top-n", type=int, default=500)
    parser.add_argument("--panel-size", type=int, default=10)
    args = parser.parse_args()

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    paths = OpenBerlinPaths(args.open_berlin_run)
    links = read_links(paths.links_csv)
    activity_counts = read_activity_counts(paths.activities_csv)
    trip_endpoint_counts = read_trip_endpoint_counts(paths.trips_csv)
    mitte_link_ids = read_mitte_link_ids(args.mapping_dir / "matsim_links_inside_mitte.csv")
    current_primary_ids = read_current_primary_matsim_ids(args.mapping_dir / "selected_bottleneck.md")

    event_stats, event_counts = read_event_link_stats(paths.events_xml, links)
    candidates = build_candidates(
        links=links,
        event_stats=event_stats,
        activity_counts=activity_counts,
        trip_endpoint_counts=trip_endpoint_counts,
        mitte_link_ids=mitte_link_ids,
        current_primary_ids=current_primary_ids,
        min_observed_count=args.min_observed_count,
        min_peak_hour_count=args.min_peak_hour_count,
        sample_rate=args.sample_rate,
    )
    candidates = rank_candidates(candidates)
    top_candidates = candidates[: args.top_n]
    panel_rows = select_representative_panel(top_candidates, args.panel_size)

    write_csv(output_dir / "open_berlin_citywide_bottleneck_candidates.csv", top_candidates)
    write_csv(output_dir / "open_berlin_representative_bottleneck_panel.csv", panel_rows)
    write_method_note(output_dir / "OPEN_BERLIN_BOTTLENECK_CENSUS_METHOD.md", args, paths)
    write_report(
        output_dir / "OPEN_BERLIN_BOTTLENECK_CENSUS_REPORT.md",
        args,
        links,
        candidates,
        top_candidates,
        panel_rows,
        event_counts,
    )
    print(f"links={len(links)}")
    print(f"candidate_links={len(candidates)}")
    print(f"top_candidates={len(top_candidates)}")
    print(f"panel_candidates={len(panel_rows)}")
    print(f"output={output_dir}")


@dataclass(frozen=True)
class OpenBerlinPaths:
    run_dir: Path

    @property
    def links_csv(self) -> Path:
        return self.run_dir / "berlin-v6.4.output_links.csv.gz"

    @property
    def events_xml(self) -> Path:
        return self.run_dir / "berlin-v6.4.output_events.xml.gz"

    @property
    def activities_csv(self) -> Path:
        return self.run_dir / "berlin-v6.4.output_activities.csv.gz"

    @property
    def trips_csv(self) -> Path:
        return self.run_dir / "berlin-v6.4.output_trips.csv.gz"


def read_links(path: Path) -> dict[str, LinkInfo]:
    links: dict[str, LinkInfo] = {}
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        for raw in reader:
            row = normalize_row(raw)
            modes = row.get("modes", "")
            if not ROAD_MODES.intersection(parse_modes(modes)):
                continue
            geometry = row.get("geometry", "")
            midpoint_x, midpoint_y = midpoint_from_wkt(geometry)
            if not midpoint_x or not midpoint_y:
                continue
            link_id = row["link"]
            links[link_id] = LinkInfo(
                link_id=link_id,
                from_node=row.get("from_node", ""),
                to_node=row.get("to_node", ""),
                length_m=safe_float(row.get("length")),
                freespeed_mps=safe_float(row.get("freespeed")),
                capacity_veh_h=safe_float(row.get("capacity")),
                lanes=safe_float(row.get("lanes")),
                modes=modes,
                vol_car=safe_float(row.get("vol_car")),
                vol_freight=safe_float(row.get("vol_freight")),
                vol_truck=safe_float(row.get("vol_truck")),
                road_type=row.get("type", ""),
                name=row.get("name", ""),
                geometry_wkt=geometry,
                midpoint_x=midpoint_x,
                midpoint_y=midpoint_y,
            )
    return links


def read_activity_counts(path: Path) -> Counter[str]:
    counts: Counter[str] = Counter()
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        for raw in reader:
            row = normalize_row(raw)
            link_id = row.get("link_id", "")
            if link_id:
                counts[link_id] += 1
    return counts


def read_trip_endpoint_counts(path: Path) -> Counter[str]:
    counts: Counter[str] = Counter()
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        for raw in reader:
            row = normalize_row(raw)
            for key in ("start_link", "end_link"):
                link_id = row.get(key, "")
                if link_id and link_id != "null":
                    counts[link_id] += 1
    return counts


def read_mitte_link_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return {normalize_row(row).get("matsim_link_id", "") for row in csv.DictReader(handle)}


def read_current_primary_matsim_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    ids: set[str] = set()
    in_components = False
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            stripped = line.strip()
            if stripped.startswith("## Component Candidates"):
                in_components = True
                continue
            if in_components and stripped.startswith("## "):
                break
            if in_components and stripped.startswith("| `bn_000"):
                cells = [cell.strip().strip("`") for cell in stripped.strip("|").split("|")]
                if len(cells) >= 3:
                    ids.add(cells[2])
    return ids


def read_event_link_stats(
    path: Path,
    links: dict[str, LinkInfo],
) -> tuple[dict[str, LinkEventStats], Counter[str]]:
    stats: dict[str, LinkEventStats] = defaultdict(LinkEventStats)
    vehicle_state: dict[str, tuple[str, float, str]] = {}
    event_counts: Counter[str] = Counter()
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for _event, elem in ET.iterparse(handle, events=("end",)):
            if elem.tag != "event":
                elem.clear()
                continue
            event_type = elem.attrib.get("type", "")
            event_counts[event_type] += 1
            if event_type == "vehicle enters traffic":
                vehicle = elem.attrib.get("vehicle", "")
                link = elem.attrib.get("link", "")
                mode = elem.attrib.get("networkMode", "")
                if vehicle and link in links and mode in ROAD_MODES:
                    vehicle_state[vehicle] = (link, safe_float(elem.attrib.get("time")), mode)
            elif event_type == "entered link":
                vehicle = elem.attrib.get("vehicle", "")
                link = elem.attrib.get("link", "")
                if vehicle in vehicle_state:
                    _old_link, _old_time, mode = vehicle_state[vehicle]
                    if link in links and mode in ROAD_MODES:
                        vehicle_state[vehicle] = (link, safe_float(elem.attrib.get("time")), mode)
            elif event_type == "left link":
                vehicle = elem.attrib.get("vehicle", "")
                link = elem.attrib.get("link", "")
                if vehicle in vehicle_state:
                    state_link, enter_time, mode = vehicle_state[vehicle]
                    leave_time = safe_float(elem.attrib.get("time"))
                    if link == state_link and mode in ROAD_MODES:
                        add_link_traversal(stats[link], enter_time, leave_time)
            elif event_type == "vehicle leaves traffic":
                vehicle = elem.attrib.get("vehicle", "")
                link = elem.attrib.get("link", "")
                if vehicle in vehicle_state:
                    state_link, enter_time, mode = vehicle_state.pop(vehicle)
                    leave_time = safe_float(elem.attrib.get("time"))
                    if link == state_link and mode in ROAD_MODES:
                        add_link_traversal(stats[link], enter_time, leave_time)
            elem.clear()
    return stats, event_counts


def add_link_traversal(stat: LinkEventStats, enter_time: float, leave_time: float) -> None:
    travel_time = max(0.0, leave_time - enter_time)
    stat.observed_count += 1
    stat.travel_time_sum_s += travel_time
    stat.travel_time_max_s = max(stat.travel_time_max_s, travel_time)
    stat.hourly_left_counts[int(leave_time // 3600)] += 1


def build_candidates(
    links: dict[str, LinkInfo],
    event_stats: dict[str, LinkEventStats],
    activity_counts: Counter[str],
    trip_endpoint_counts: Counter[str],
    mitte_link_ids: set[str],
    current_primary_ids: set[str],
    min_observed_count: int,
    min_peak_hour_count: int,
    sample_rate: float,
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for link_id, info in links.items():
        stat = event_stats.get(link_id)
        if stat is None or stat.observed_count < min_observed_count:
            continue
        peak_hour, peak_count = peak_hour_count(stat.hourly_left_counts)
        if peak_count < min_peak_hour_count:
            continue
        freeflow_time = info.length_m / info.freespeed_mps if info.freespeed_mps > 0 else 0.0
        mean_tt = stat.travel_time_sum_s / stat.observed_count if stat.observed_count else 0.0
        delay = max(0.0, mean_tt - freeflow_time)
        sample_scale = 1.0 / sample_rate if sample_rate > 0 else 1.0
        full_scale_peak_count = peak_count * sample_scale
        full_scale_total_delay = delay * stat.observed_count * sample_scale
        peak_vc = full_scale_peak_count / info.capacity_veh_h if info.capacity_veh_h else 0.0
        activity_count = activity_counts[link_id]
        trip_count = trip_endpoint_counts[link_id]
        rows.append(
            {
                "candidate_id": "",
                "matsim_link_id": link_id,
                "from_node": info.from_node,
                "to_node": info.to_node,
                "bottleneck_type": classify_bottleneck_type(info),
                "road_type": info.road_type,
                "name": info.name,
                "length_m": fmt(info.length_m),
                "freespeed_mps": fmt(info.freespeed_mps),
                "capacity_veh_h": fmt(info.capacity_veh_h),
                "lanes": fmt(info.lanes),
                "modes": info.modes,
                "observed_road_vehicle_count": str(stat.observed_count),
                "link_table_volume_car_truck_freight": fmt(info.vol_car + info.vol_truck + info.vol_freight),
                "peak_hour": str(peak_hour),
                "peak_hour_count": str(peak_count),
                "full_scale_peak_hour_count_equiv": fmt(full_scale_peak_count),
                "peak_hour_vc_proxy": fmt(peak_vc),
                "freeflow_time_s": fmt(freeflow_time),
                "mean_travel_time_s": fmt(mean_tt),
                "mean_delay_s": fmt(delay),
                "max_travel_time_s": fmt(stat.travel_time_max_s),
                "travel_time_ratio": fmt(mean_tt / freeflow_time if freeflow_time else 0.0),
                "total_delay_s": fmt(delay * stat.observed_count),
                "full_scale_total_delay_s_equiv": fmt(full_scale_total_delay),
                "activity_link_count": str(activity_count),
                "trip_endpoint_count": str(trip_count),
                "activity_exposure_count": str(activity_count + trip_count),
                "inside_existing_berlin_mitte_sumo_cutout": str(link_id in mitte_link_ids).lower(),
                "current_single_bottleneck_related": str(link_id in current_primary_ids).lower(),
                "sumo_micro_region_status": (
                    "existing_berlin_mitte_cutout" if link_id in mitte_link_ids else "requires_new_sumo_cutout_or_expanded_coverage"
                ),
                "midpoint_x": fmt(info.midpoint_x),
                "midpoint_y": fmt(info.midpoint_y),
                "geometry_wkt": info.geometry_wkt,
                "screening_score": "",
                "score_flow_component": "",
                "score_delay_component": "",
                "score_vc_component": "",
                "score_activity_component": "",
                "score_sumo_overlap_component": "",
                "notes": "citywide census candidate from Open Berlin 1pct 0it events; sample-scaled ranking is preliminary",
            }
        )
    return rows


def rank_candidates(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    if not rows:
        return rows
    flow_values = [math.log1p(safe_float(row["full_scale_peak_hour_count_equiv"])) for row in rows]
    delay_values = [math.log1p(safe_float(row["full_scale_total_delay_s_equiv"])) for row in rows]
    vc_values = [safe_float(row["peak_hour_vc_proxy"]) for row in rows]
    activity_values = [math.log1p(safe_float(row["activity_exposure_count"])) for row in rows]
    max_flow = max(flow_values) or 1.0
    max_delay = max(delay_values) or 1.0
    max_vc = max(vc_values) or 1.0
    max_activity = max(activity_values) or 1.0

    for row in rows:
        flow = math.log1p(safe_float(row["full_scale_peak_hour_count_equiv"])) / max_flow
        delay = math.log1p(safe_float(row["full_scale_total_delay_s_equiv"])) / max_delay
        vc = min(1.0, safe_float(row["peak_hour_vc_proxy"]) / max_vc)
        activity = math.log1p(safe_float(row["activity_exposure_count"])) / max_activity
        sumo_overlap = 1.0 if row["inside_existing_berlin_mitte_sumo_cutout"] == "true" else 0.0
        score = 0.30 * flow + 0.35 * delay + 0.15 * vc + 0.10 * activity + 0.10 * sumo_overlap
        row["screening_score"] = fmt(score)
        row["score_flow_component"] = fmt(flow)
        row["score_delay_component"] = fmt(delay)
        row["score_vc_component"] = fmt(vc)
        row["score_activity_component"] = fmt(activity)
        row["score_sumo_overlap_component"] = fmt(sumo_overlap)

    rows.sort(
        key=lambda row: (
            safe_float(row["screening_score"]),
            safe_float(row["full_scale_total_delay_s_equiv"]),
            safe_float(row["full_scale_peak_hour_count_equiv"]),
        ),
        reverse=True,
    )
    for index, row in enumerate(rows, start=1):
        row["candidate_id"] = f"ob_bn_{index:04d}"
    return rows


def select_representative_panel(rows: list[dict[str, str]], panel_size: int) -> list[dict[str, str]]:
    panel: list[dict[str, str]] = []
    used_links: set[str] = set()
    wanted_types = [
        "signal_or_intersection_candidate",
        "arterial_corridor",
        "merge_or_ramp_candidate",
        "bridge_or_narrow_passage_candidate",
        "commercial_or_activity_center_corridor",
        "local_or_collector_corridor",
    ]
    for bottleneck_type in wanted_types:
        for row in rows:
            if row["matsim_link_id"] in used_links:
                continue
            if row["bottleneck_type"] == bottleneck_type:
                panel.append(with_panel_reason(row, f"top {bottleneck_type}"))
                used_links.add(row["matsim_link_id"])
                break
    for row in rows:
        if len(panel) >= panel_size:
            break
        if row["matsim_link_id"] in used_links:
            continue
        panel.append(with_panel_reason(row, "top remaining score"))
        used_links.add(row["matsim_link_id"])
    return panel[:panel_size]


def with_panel_reason(row: dict[str, str], reason: str) -> dict[str, str]:
    output = dict(row)
    output["panel_reason"] = reason
    output["panel_weight_basis"] = "candidate score; later replace with flow/delay/car-km exposure weights"
    return output


def classify_bottleneck_type(info: LinkInfo) -> str:
    road_type = info.road_type.lower()
    name = info.name.lower()
    if "motorway_link" in road_type or "trunk_link" in road_type or "primary_link" in road_type:
        return "merge_or_ramp_candidate"
    if "bridge" in name or info.lanes <= 1 and info.capacity_veh_h < 900 and info.length_m > 80:
        return "bridge_or_narrow_passage_candidate"
    if info.length_m <= 80 and ("primary" in road_type or "secondary" in road_type or "tertiary" in road_type):
        return "signal_or_intersection_candidate"
    if "primary" in road_type or "secondary" in road_type or "trunk" in road_type:
        return "arterial_corridor"
    if "tertiary" in road_type or "residential" in road_type or "unclassified" in road_type:
        return "local_or_collector_corridor"
    return "commercial_or_activity_center_corridor"


def write_method_note(path: Path, args: argparse.Namespace, paths: OpenBerlinPaths) -> None:
    lines = [
        "# Open Berlin Citywide Bottleneck Census Method",
        "",
        "Status: first citywide census generated from the Open Berlin `v6.4 / 1pct / 0it` smoke outputs.",
        "",
        "## Inputs",
        "",
        f"- links: `{paths.links_csv.as_posix()}`",
        f"- events: `{paths.events_xml.as_posix()}`",
        f"- activities: `{paths.activities_csv.as_posix()}`",
        f"- trips: `{paths.trips_csv.as_posix()}`",
        f"- existing SUMO overlap mapping: `{args.mapping_dir.as_posix()}`",
        f"- sample rate used for full-scale-equivalent proxies: `{args.sample_rate}`",
        f"- minimum observed link traversals: `{args.min_observed_count}`",
        f"- minimum peak-hour link traversals: `{args.min_peak_hour_count}`",
        "",
        "## Ranking Variables",
        "",
        "- `peak_hour_count`: observed road-mode link traversals from MATSim events in the 1% run.",
        "- `full_scale_peak_hour_count_equiv`: `peak_hour_count / sample_rate`; used only as a screening proxy.",
        "- `mean_delay_s`: observed mean link travel time minus free-flow link time.",
        "- `total_delay_s`: `mean_delay_s * observed_road_vehicle_count`.",
        "- `full_scale_total_delay_s_equiv`: `total_delay_s / sample_rate`; used only as a screening proxy.",
        "- `peak_hour_vc_proxy`: full-scale-equivalent peak-hour count divided by MATSim link capacity.",
        "- `activity_exposure_count`: activities plus trip endpoints assigned to the same link.",
        "- `inside_existing_berlin_mitte_sumo_cutout`: whether the link is inside the current mapped Berlin-Mitte SUMO coverage.",
        "",
        "## Score",
        "",
        "```text",
        "screening_score = 0.30 * normalized_log_peak_flow",
        "                + 0.35 * normalized_log_total_delay",
        "                + 0.15 * normalized_peak_vc",
        "                + 0.10 * normalized_log_activity_exposure",
        "                + 0.10 * existing_sumo_overlap",
        "```",
        "",
        "The log-scaled flow, delay, and activity terms reduce the chance that one sparse but pathological link dominates the parent population. The score is a first screening index, not a calibrated congestion truth. It is designed to create a ranked parent population for later representative bottleneck-panel selection.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_report(
    path: Path,
    args: argparse.Namespace,
    links: dict[str, LinkInfo],
    candidates: list[dict[str, str]],
    top_candidates: list[dict[str, str]],
    panel_rows: list[dict[str, str]],
    event_counts: Counter[str],
) -> None:
    type_counts = Counter(row["bottleneck_type"] for row in candidates)
    overlap_count = sum(1 for row in candidates if row["inside_existing_berlin_mitte_sumo_cutout"] == "true")
    lines = [
        "# Open Berlin Citywide Bottleneck Census Report",
        "",
        "Status: first ranked citywide candidate table generated from Open Berlin MATSim outputs.",
        "",
        "## Scope",
        "",
        "This is Layer 2 of the real-road validation route. It starts from Open Berlin full-network MATSim outputs, not from the Berlin-Mitte SUMO cutout. Berlin-Mitte overlap is marked only to identify candidates that can be simulated immediately with the existing SUMO asset.",
        "",
        "## Input Summary",
        "",
        f"- road-mode MATSim links parsed: `{len(links)}`",
        f"- candidate links after minimum observed-count filter (`{args.min_observed_count}`) and minimum peak-hour filter (`{args.min_peak_hour_count}`): `{len(candidates)}`",
        f"- sample rate used for full-scale-equivalent proxies: `{args.sample_rate}`",
        f"- top candidate table rows written: `{len(top_candidates)}`",
        f"- preliminary representative panel rows written: `{len(panel_rows)}`",
        f"- candidates inside existing Berlin-Mitte SUMO cutout: `{overlap_count}`",
        f"- event type counts used for QA: `{dict(event_counts.most_common(8))}`",
        "",
        "## Top 20 Candidates",
        "",
        "| rank | link | type | score | peak hour count | mean delay s | total delay s | v/c proxy | activity exposure | SUMO status |",
        "|---:|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in top_candidates[:20]:
        lines.append(
            "| {rank} | `{matsim_link_id}` | {bottleneck_type} | {screening_score} | "
            "{peak_hour_count} | {mean_delay_s} | {total_delay_s} | {peak_hour_vc_proxy} | "
            "{activity_exposure_count} | {sumo_micro_region_status} |".format(
                rank=row["candidate_id"].removeprefix("ob_bn_"),
                **row,
            )
        )

    lines.extend(
        [
            "",
            "## Preliminary Representative Panel",
            "",
            "| panel | link | type | score | reason | SUMO status |",
            "|---:|---|---|---:|---|---|",
        ]
    )
    for index, row in enumerate(panel_rows, start=1):
        lines.append(
            f"| {index} | `{row['matsim_link_id']}` | {row['bottleneck_type']} | "
            f"{row['screening_score']} | {row['panel_reason']} | {row['sumo_micro_region_status']} |"
        )

    lines.extend(
        [
            "",
            "## Candidate Type Counts",
            "",
            "| type | candidates |",
            "|---|---:|",
        ]
    )
    for bottleneck_type, count in type_counts.most_common():
        lines.append(f"| {bottleneck_type} | {count} |")

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- This census creates the citywide parent population for real-road external validity.",
            "- The current Berlin-Mitte four-edge smoke remains Layer 1; it should not be interpreted as the citywide bottleneck set.",
            "- Candidates outside the existing Berlin-Mitte SUMO cutout require new SUMO cutouts or expanded SUMO coverage before micro simulation.",
            "- The ranking now excludes very sparse peak-hour links and uses log-scaled flow/delay/exposure terms, so it is less likely to be dominated by isolated pathological travel-time observations.",
            "- The score is preliminary because it uses `v6.4 / 1pct / 0it` outputs. Later versions should rerun the census on converged Open Berlin iterations and, if available, calibrated counts/speeds.",
            "",
            "## Next Step",
            "",
            "Review the top ranked candidates and the preliminary panel, then decide which candidates can be converted into SUMO micro-regions for a multi-bottleneck validation panel.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def normalize_row(row: dict[str, str]) -> dict[str, str]:
    return {key.lstrip("\ufeff").strip('"'): value for key, value in row.items()}


def parse_modes(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def midpoint_from_wkt(wkt: str) -> tuple[float, float]:
    numbers = [float(value) for value in WKT_NUMBER_RE.findall(wkt)]
    if len(numbers) < 4:
        return 0.0, 0.0
    xs = numbers[0::2]
    ys = numbers[1::2]
    return statistics.fmean(xs), statistics.fmean(ys)


def peak_hour_count(counts: Counter[int]) -> tuple[int, int]:
    if not counts:
        return 0, 0
    return max(counts.items(), key=lambda item: (item[1], -item[0]))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def safe_float(value: str | None) -> float:
    if value in (None, ""):
        return 0.0
    try:
        return float(value)
    except ValueError:
        return 0.0


def fmt(value: float) -> str:
    if not math.isfinite(value):
        return "0.000000"
    return f"{value:.6f}"


if __name__ == "__main__":
    main()
