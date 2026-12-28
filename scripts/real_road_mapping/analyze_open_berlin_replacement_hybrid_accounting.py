from __future__ import annotations

import argparse
import csv
import gzip
import math
import re
from dataclasses import dataclass
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
OUTPUT_ROOT = REPO / "05_experiment_runs" / "phase3_real_road_b123_time_windowed_feedback_v1"
MICRO_ROOT = REPO / "05_experiment_runs" / "phase3_real_road_micro_emissions_calibration_v1"
ROBUSTNESS_CSV = OUTPUT_ROOT / "open_berlin_time_windowed_b3_20it_robustness.csv"
MICRO_SUMMARY_CSV = MICRO_ROOT / "real_road_micro_emissions_strategy_summary.csv"

CAR_CO2_G_PER_KM = 180.0
STOP_GO_EXCESS_CO2_G_PER_S = 0.12
DEFAULT_MODES = ("car",)
ATTR_RE = re.compile(r'(\w+)="([^"]*)"')


@dataclass(frozen=True)
class LinkInfo:
    link_id: str
    length_m: float
    freespeed_mps: float


@dataclass(frozen=True)
class MaskSpec:
    strategy_key: str
    source_city_proxy: str
    source_event_summary: Path
    source_mask_csv: Path | None
    mask_scope: str
    link_ids: tuple[str, ...]
    window_begin_s: float
    window_end_s: float


@dataclass
class MaskProxy:
    run_label: str
    run_dir: Path
    strategy_key: str
    link_ids: str
    window_begin_s: float
    window_end_s: float
    modes: str
    traversal_count: int = 0
    distance_km: float = 0.0
    travel_time_s: float = 0.0
    freeflow_time_s: float = 0.0
    moving_excess_time_s: float = 0.0
    distance_proxy_g: float = 0.0
    stop_go_proxy_g: float = 0.0

    @property
    def tailpipe_proxy_g(self) -> float:
        return self.distance_proxy_g + self.stop_go_proxy_g

    @property
    def mean_travel_time_s(self) -> float:
        return self.travel_time_s / self.traversal_count if self.traversal_count else 0.0

    @property
    def mean_moving_excess_time_s(self) -> float:
        return self.moving_excess_time_s / self.traversal_count if self.traversal_count else 0.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--robustness-csv", type=Path, default=ROBUSTNESS_CSV)
    parser.add_argument("--micro-summary-csv", type=Path, default=MICRO_SUMMARY_CSV)
    parser.add_argument("--mask-csv", type=Path)
    parser.add_argument("--output-suffix", default="v0")
    parser.add_argument("--modes", default=",".join(DEFAULT_MODES))
    args = parser.parse_args()

    output_root = resolve(args.output_root)
    robustness_csv = resolve(args.robustness_csv)
    micro_summary_csv = resolve(args.micro_summary_csv)
    mask_csv_arg = resolve(args.mask_csv) if args.mask_csv else None
    target_modes = tuple(mode.strip() for mode in args.modes.split(",") if mode.strip())

    robust_rows = read_csv(robustness_csv)
    micro_rows = {row["strategy_key"]: row for row in read_csv(micro_summary_csv)}
    if "human" not in micro_rows:
        raise SystemExit(f"Missing human row in {micro_summary_csv}")

    mask_cache: dict[tuple[Path, str, str, float, float, tuple[str, ...]], MaskProxy] = {}
    accounting_rows: list[dict[str, str]] = []
    mask_rows: list[dict[str, str]] = []

    for robust in robust_rows:
        strategy_key = robust["strategy_key"]
        city_path = output_root / robust["source"]
        city_row = read_single_city_row(city_path)
        mask = read_mask_spec(strategy_key, robust["source"], output_root, mask_csv_arg)
        micro = micro_rows[strategy_key]
        human = micro_rows["human"]

        baseline_run_dir = resolve(Path(city_row["baseline_run_dir"]))
        corrected_run_dir = resolve(Path(city_row["corrected_run_dir"]))

        baseline_mask = get_mask_proxy(
            cache=mask_cache,
            run_label="baseline",
            run_dir=baseline_run_dir,
            mask=mask,
            target_modes=target_modes,
        )
        corrected_mask = get_mask_proxy(
            cache=mask_cache,
            run_label="corrected",
            run_dir=corrected_run_dir,
            mask=mask,
            target_modes=target_modes,
        )
        for proxy in (baseline_mask, corrected_mask):
            mask_rows.append(mask_proxy_to_row(proxy))

        baseline_city_proxy_g = fnum(city_row["baseline_tailpipe_proxy_g"])
        corrected_city_proxy_g = fnum(city_row["corrected_tailpipe_proxy_g"])
        baseline_matched_sumo_g = scaled_micro_region_co2(human, baseline_mask.traversal_count)
        corrected_matched_sumo_g = scaled_micro_region_co2(micro, corrected_mask.traversal_count)

        hybrid_baseline_g = baseline_city_proxy_g - baseline_mask.tailpipe_proxy_g + baseline_matched_sumo_g
        hybrid_corrected_g = corrected_city_proxy_g - corrected_mask.tailpipe_proxy_g + corrected_matched_sumo_g
        hybrid_delta_g = hybrid_corrected_g - hybrid_baseline_g
        hybrid_delta_pct = pct(hybrid_delta_g, hybrid_baseline_g)

        city_delta_g = corrected_city_proxy_g - baseline_city_proxy_g
        mask_delta_g = corrected_mask.tailpipe_proxy_g - baseline_mask.tailpipe_proxy_g
        sumo_delta_scaled_g = corrected_matched_sumo_g - baseline_matched_sumo_g
        micro_region_delta_pct = fnum(robust["micro_region_delta_CO2_pct"])
        route_slice_delta_pct = fnum(robust["micro_route_slice_delta_CO2_pct"])

        accounting_rows.append(
            {
                "strategy_key": strategy_key,
                "mask_scope": mask.mask_scope,
                "replacement_method": "exposure_scaled_sumo_micro_region_per_vehicle",
                "modes": ",".join(target_modes),
                "matsim_link_ids": ";".join(mask.link_ids),
                "time_window_begin_s": fmt(mask.window_begin_s),
                "time_window_end_s": fmt(mask.window_end_s),
                "baseline_city_tailpipe_proxy_g": fmt(baseline_city_proxy_g),
                "corrected_city_tailpipe_proxy_g": fmt(corrected_city_proxy_g),
                "delta_city_tailpipe_proxy_g": fmt(city_delta_g),
                "delta_city_tailpipe_proxy_pct": fmt(pct(city_delta_g, baseline_city_proxy_g)),
                "baseline_mask_matsim_proxy_g": fmt(baseline_mask.tailpipe_proxy_g),
                "corrected_mask_matsim_proxy_g": fmt(corrected_mask.tailpipe_proxy_g),
                "delta_mask_matsim_proxy_g": fmt(mask_delta_g),
                "baseline_mask_traversals": str(baseline_mask.traversal_count),
                "corrected_mask_traversals": str(corrected_mask.traversal_count),
                "delta_mask_traversals": str(corrected_mask.traversal_count - baseline_mask.traversal_count),
                "human_sumo_micro_region_CO2_g": fmt(fnum(human["micro_region_CO2_g"])),
                "strategy_sumo_micro_region_CO2_g": fmt(fnum(micro["micro_region_CO2_g"])),
                "sumo_human_vehicle_count": fmt(fnum(human["vehicle_count"])),
                "sumo_strategy_vehicle_count": fmt(fnum(micro["vehicle_count"])),
                "baseline_scaled_sumo_micro_region_CO2_g": fmt(baseline_matched_sumo_g),
                "corrected_scaled_sumo_micro_region_CO2_g": fmt(corrected_matched_sumo_g),
                "delta_scaled_sumo_micro_region_CO2_g": fmt(sumo_delta_scaled_g),
                "sumo_micro_region_delta_CO2_pct": fmt(micro_region_delta_pct),
                "sumo_route_slice_delta_CO2_pct": fmt(route_slice_delta_pct),
                "hybrid_baseline_tailpipe_proxy_g": fmt(hybrid_baseline_g),
                "hybrid_corrected_tailpipe_proxy_g": fmt(hybrid_corrected_g),
                "hybrid_delta_tailpipe_proxy_g": fmt(hybrid_delta_g),
                "hybrid_delta_tailpipe_proxy_pct": fmt(hybrid_delta_pct),
                "hybrid_amf_vs_sumo_micro_region_pct": fmt(hybrid_delta_pct / micro_region_delta_pct if micro_region_delta_pct else math.nan),
                "hybrid_cross_scale_direction": classify_direction(hybrid_delta_pct, micro_region_delta_pct),
                "decomposition_identity": "delta_city - delta_mask_matsim + delta_sumo_scaled",
                "decomposition_check_g": fmt(city_delta_g - mask_delta_g + sumo_delta_scaled_g),
            }
        )

    suffix = args.output_suffix
    accounting_csv = output_root / f"open_berlin_replacement_hybrid_accounting_{suffix}.csv"
    mask_csv = output_root / f"open_berlin_replacement_hybrid_mask_proxy_{suffix}.csv"
    report_path = output_root / f"OPEN_BERLIN_REPLACEMENT_HYBRID_ACCOUNTING_{suffix.upper()}_REPORT.md"
    write_csv(accounting_csv, accounting_rows)
    write_csv(mask_csv, dedupe_rows(mask_rows))
    write_report(report_path, accounting_rows, mask_csv, mask_csv_arg, suffix)
    print(f"wrote {accounting_csv}")
    print(f"wrote {mask_csv}")
    print(f"wrote {report_path}")


def read_single_city_row(path: Path) -> dict[str, str]:
    rows = read_csv(path)
    if len(rows) != 1:
        raise SystemExit(f"Expected one city proxy row in {path}, found {len(rows)}")
    return rows[0]


def read_mask_spec(
    strategy_key: str,
    source_city_proxy: str,
    output_root: Path,
    mask_csv: Path | None,
) -> MaskSpec:
    event_summary = output_root / source_city_proxy.replace("_city_proxy.csv", "_event_summary.csv")
    rows = [row for row in read_csv(event_summary) if row.get("event_kind") == "time_bin"]
    if not rows:
        raise SystemExit(f"Missing time_bin rows in {event_summary}")
    mask_scope = "anchor_link_time_window"
    source_mask_csv = None
    if mask_csv:
        mask_rows = read_csv(mask_csv)
        link_ids = sorted({row["matsim_link_id"] for row in mask_rows if row.get("matsim_link_id")})
        mask_scope = mask_rows[0].get("mask_scope", "external_mask") if mask_rows else "external_mask"
        source_mask_csv = mask_csv
    else:
        link_ids = sorted({row["matsim_link_id"] for row in rows if row.get("matsim_link_id")})
    begins = [fnum(row["time_bin_begin_s"]) for row in rows]
    ends = [fnum(row["time_bin_end_s"]) for row in rows]
    return MaskSpec(
        strategy_key=strategy_key,
        source_city_proxy=source_city_proxy,
        source_event_summary=event_summary,
        source_mask_csv=source_mask_csv,
        mask_scope=mask_scope,
        link_ids=tuple(link_ids),
        window_begin_s=min(begins),
        window_end_s=max(ends),
    )


def get_mask_proxy(
    cache: dict[tuple[Path, str, str, float, float, tuple[str, ...]], MaskProxy],
    run_label: str,
    run_dir: Path,
    mask: MaskSpec,
    target_modes: tuple[str, ...],
) -> MaskProxy:
    key = (run_dir, ";".join(mask.link_ids), ",".join(target_modes), mask.window_begin_s, mask.window_end_s, target_modes)
    if key not in cache:
        cache[key] = compute_mask_proxy(run_label, run_dir, mask, target_modes)
    proxy = cache[key]
    return MaskProxy(
        run_label=run_label,
        run_dir=run_dir,
        strategy_key=mask.strategy_key,
        link_ids=proxy.link_ids,
        window_begin_s=proxy.window_begin_s,
        window_end_s=proxy.window_end_s,
        modes=proxy.modes,
        traversal_count=proxy.traversal_count,
        distance_km=proxy.distance_km,
        travel_time_s=proxy.travel_time_s,
        freeflow_time_s=proxy.freeflow_time_s,
        moving_excess_time_s=proxy.moving_excess_time_s,
        distance_proxy_g=proxy.distance_proxy_g,
        stop_go_proxy_g=proxy.stop_go_proxy_g,
    )


def compute_mask_proxy(
    run_label: str,
    run_dir: Path,
    mask: MaskSpec,
    target_modes: tuple[str, ...],
) -> MaskProxy:
    links = read_target_links(run_dir / "berlin-v6.4.output_links.csv.gz", set(mask.link_ids))
    missing = set(mask.link_ids) - set(links)
    if missing:
        raise SystemExit(f"Missing mask links in {run_dir}: {sorted(missing)}")

    proxy = MaskProxy(
        run_label=run_label,
        run_dir=run_dir,
        strategy_key=mask.strategy_key,
        link_ids=";".join(mask.link_ids),
        window_begin_s=mask.window_begin_s,
        window_end_s=mask.window_end_s,
        modes=",".join(target_modes),
    )
    target_modes_set = set(target_modes)
    target_links = set(mask.link_ids)
    mode_by_vehicle: dict[str, str] = {}
    target_enter_time_by_vehicle: dict[str, float] = {}
    events_path = run_dir / "berlin-v6.4.output_events.xml.gz"
    if not events_path.exists():
        raise SystemExit(f"Missing events file: {events_path}")

    with gzip.open(events_path, "rt", encoding="utf-8") as handle:
        for line in handle:
            if "<event " not in line:
                continue
            time_s = fast_attr_float(line, "time")
            if time_s > mask.window_end_s:
                break
            is_vehicle_enters = 'type="vehicle enters traffic"' in line
            touches_target = any(f'link="{link_id}"' in line for link_id in target_links)
            if not is_vehicle_enters and not touches_target:
                continue
            if is_vehicle_enters and not any(f'networkMode="{mode}"' in line for mode in target_modes_set):
                continue
            attrs = attrs_from_line(line)
            event_type = attrs.get("type", "")
            vehicle = attrs.get("vehicle", "")
            if event_type == "vehicle enters traffic":
                mode = attrs.get("networkMode", "")
                if vehicle and mode in target_modes_set:
                    mode_by_vehicle[vehicle] = mode
                    link_id = attrs.get("link", "")
                    if link_id in target_links:
                        target_enter_time_by_vehicle[vehicle] = time_s
            elif event_type == "entered link":
                if attrs.get("link", "") in target_links and mode_by_vehicle.get(vehicle) in target_modes_set:
                    target_enter_time_by_vehicle[vehicle] = time_s
            elif event_type == "left link":
                link_id = attrs.get("link", "")
                if link_id in target_links and mode_by_vehicle.get(vehicle) in target_modes_set:
                    enter_time = target_enter_time_by_vehicle.pop(vehicle, time_s)
                    add_traversal_if_in_mask(proxy, links, target_links, link_id, enter_time, time_s)
            elif event_type == "vehicle leaves traffic":
                link_id = attrs.get("link", "")
                if link_id in target_links and mode_by_vehicle.get(vehicle) in target_modes_set:
                    enter_time = target_enter_time_by_vehicle.pop(vehicle, time_s)
                    add_traversal_if_in_mask(proxy, links, target_links, link_id, enter_time, time_s)
                mode_by_vehicle.pop(vehicle, None)
    return proxy


def add_traversal_if_in_mask(
    proxy: MaskProxy,
    links: dict[str, LinkInfo],
    target_links: set[str],
    link_id: str,
    enter_time: float,
    leave_time: float,
) -> None:
    if link_id not in target_links:
        return
    if leave_time < proxy.window_begin_s or leave_time >= proxy.window_end_s:
        return
    link = links[link_id]
    travel_time_s = max(0.0, leave_time - enter_time)
    freeflow_time_s = link.length_m / link.freespeed_mps if link.freespeed_mps > 0 else 0.0
    moving_excess_s = max(0.0, travel_time_s - freeflow_time_s)
    distance_km = link.length_m / 1000.0
    proxy.traversal_count += 1
    proxy.distance_km += distance_km
    proxy.travel_time_s += travel_time_s
    proxy.freeflow_time_s += freeflow_time_s
    proxy.moving_excess_time_s += moving_excess_s
    proxy.distance_proxy_g += distance_km * CAR_CO2_G_PER_KM
    proxy.stop_go_proxy_g += moving_excess_s * STOP_GO_EXCESS_CO2_G_PER_S


def read_target_links(path: Path, target_links: set[str]) -> dict[str, LinkInfo]:
    links: dict[str, LinkInfo] = {}
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        for row in reader:
            link_id = row.get("link", "")
            if link_id in target_links:
                links[link_id] = LinkInfo(
                    link_id=link_id,
                    length_m=fnum(row.get("length")),
                    freespeed_mps=fnum(row.get("freespeed")),
                )
    return links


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


def scaled_micro_region_co2(micro_row: dict[str, str], traversal_count: int) -> float:
    vehicle_count = fnum(micro_row["vehicle_count"])
    if vehicle_count <= 0:
        return math.nan
    return fnum(micro_row["micro_region_CO2_g"]) / vehicle_count * traversal_count


def classify_direction(city_delta_pct: float, micro_delta_pct: float) -> str:
    if micro_delta_pct < 0 and city_delta_pct < 0:
        return "benefit_preserved"
    if micro_delta_pct < 0 and city_delta_pct > 0:
        return "benefit_reversed"
    if micro_delta_pct < 0 and abs(city_delta_pct) < 1e-9:
        return "near_break_even"
    if micro_delta_pct > 0 and city_delta_pct > 0:
        return "harm_preserved"
    return "mixed_or_neutral"


def mask_proxy_to_row(proxy: MaskProxy) -> dict[str, str]:
    return {
        "strategy_key": proxy.strategy_key,
        "run_label": proxy.run_label,
        "run_dir": str(proxy.run_dir.relative_to(REPO) if proxy.run_dir.is_relative_to(REPO) else proxy.run_dir),
        "link_ids": proxy.link_ids,
        "time_window_begin_s": fmt(proxy.window_begin_s),
        "time_window_end_s": fmt(proxy.window_end_s),
        "modes": proxy.modes,
        "traversal_count": str(proxy.traversal_count),
        "distance_km": fmt(proxy.distance_km),
        "travel_time_s": fmt(proxy.travel_time_s),
        "freeflow_time_s": fmt(proxy.freeflow_time_s),
        "moving_excess_time_s": fmt(proxy.moving_excess_time_s),
        "mean_travel_time_s": fmt(proxy.mean_travel_time_s),
        "mean_moving_excess_time_s": fmt(proxy.mean_moving_excess_time_s),
        "distance_proxy_g": fmt(proxy.distance_proxy_g),
        "stop_go_proxy_g": fmt(proxy.stop_go_proxy_g),
        "tailpipe_proxy_g": fmt(proxy.tailpipe_proxy_g),
    }


def write_report(
    path: Path,
    rows: list[dict[str, str]],
    mask_proxy_csv: Path,
    source_mask_csv: Path | None,
    suffix: str,
) -> None:
    mask_scope = rows[0]["mask_scope"] if rows else "unknown"
    if source_mask_csv:
        scope_note = (
            f"Scope: external `{mask_scope}` MATSim mask from "
            f"`{source_mask_csv.relative_to(REPO)}`."
        )
    else:
        scope_note = "Scope: one anchor MATSim link/time-window mask from the current Berlin-Mitte bridge."
    lines = [
        f"# Open Berlin Replacement Hybrid Accounting {suffix}",
        "",
        "Status: passed as an accounting prototype.",
        "",
        "## Purpose",
        "",
        "This diagnostic turns the agreed replacement accounting identity into a runnable real-road prototype:",
        "",
        "`E_city = E_SUMO(micro regions, selected time bins) + E_MATSim(all links/time bins outside those micro regions)`.",
        "",
        "The current implementation is deliberately conservative. It uses the existing Open Berlin B3 20-iteration outputs, removes the MATSim proxy contribution on the selected replacement mask, and adds back the SUMO direct micro-region CO2 scaled by the number of MATSim car traversals observed in the same mask.",
        "",
        "## Scope And Caveats",
        "",
        f"- {scope_note}",
        "- Scaling: SUMO micro-region CO2 is converted to per-vehicle CO2 and multiplied by MATSim car traversals in the mask.",
        "- Emissions model: this combines the current MATSim tailpipe proxy with SUMO direct CO2, so it is a prototype hybrid proxy rather than the final HBEFA/PHEM/MOVES-consistent inventory.",
        "- Idle accounting: link-level MATSim event parsing captures distance and excess travel time, but not detailed within-link idling. This is acceptable for the accounting gate and must be tightened for final inventory figures.",
        "",
        "## Results",
        "",
        "| strategy | city proxy delta % | mask MATSim delta g | scaled SUMO micro delta g | hybrid delta % | hybrid direction |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append(
            "| {strategy_key} | {delta_city_tailpipe_proxy_pct} | {delta_mask_matsim_proxy_g} | "
            "{delta_scaled_sumo_micro_region_CO2_g} | {hybrid_delta_tailpipe_proxy_pct} | "
            "{hybrid_cross_scale_direction} |".format(**row)
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "The replacement identity is now executable for the selected mask, but this substitution does not by itself create a city-level preserved benefit. B3 feedback sends more vehicles through the treated mask in all three corrected runs. Therefore the per-vehicle SUMO micro-region benefit is outweighed by local exposure growth plus outside-network rebound, leaving the hybrid total benefit-reversed. This supports the exposure/signal-sufficiency interpretation: a mapped bottleneck can validate mechanism and accounting, but city-level preserved benefit requires enough covered bottleneck exposure, stronger or broader micro benefits, and controlled route/cost/demand side effects.",
            "",
            "Per-vehicle CO2 reduction is an emissions-intensity result, not automatically a capacity result. Capacity or traffic-cost improvement must be read from separate SUMO interface metrics such as outflow, discharge, time loss, queue proxy and speed. The tested strict-pass protected inputs are meaningful because lower per-vehicle CO2 is paired with discharge-preserving or discharge-positive traffic signals. MATSim receives this traffic-cost/capacity perturbation, while SUMO CO2 remains an evaluation and replacement-accounting term.",
            "",
            "Per-vehicle CO2 is used here only as the exposure-scaling bridge. It does not replace the previous metric family. Total route-slice CO2 and total micro-region CO2 remain the direct within-SUMO emissions tests; VSP/high-VSP, acceleration, idling, waiting and time loss remain micro-mechanism diagnostics; outflow/discharge/capacity/queue/travel time remain bottleneck-flow diagnostics; and city proxy, hybrid emissions, car trips, car-km, mode share and AMF remain city-response diagnostics.",
            "",
            "The local accounting mechanism is:",
            "",
            "```text",
            "E_micro = N_mask * e_per_vehicle",
            "Delta E_micro approx N0 * Delta e + e0 * Delta N + Delta N * Delta e",
            "```",
            "",
            "Therefore a negative per-vehicle intensity term can be outweighed by a positive exposure term. This makes the current replacement result useful as an accounting and exposure-sufficiency gate, but not yet a deployment-scale emissions claim.",
            "",
            "Outside-network rebound is the non-mask part of the city response. It includes route-distance changes, extra car-km, redistributed congestion, moving-excess/stop-go time, departure-time shifts and induced car demand. The current Open Berlin B3 robustness results show both induced-car and non-induced forms: some strategies reduce car trips but still increase car-km and moving-excess time.",
            "",
            "The final strict version should replace per-vehicle scaling with actual-demand SUMO reruns:",
            "",
            "```text",
            "MATSim B3 baseline/corrected equilibrium",
            "-> actual vehicles/time windows entering the corridor micro-region mask",
            "-> SUMO route-slice regeneration for that actual exposed demand",
            "-> SUMO direct micro-region CO2 rerun",
            "-> replacement of the corresponding MATSim micro-region/time-bin emissions",
            "-> MATSim outside-mask emissions retained",
            "```",
            "",
            "This final route should be used for manuscript-grade citywide emissions numbers. It should follow the corridor/micro-region mask upgrade; otherwise the actual-demand rerun would still be tied to a too-narrow anchor-link boundary.",
            "",
            f"Mask diagnostics are saved in `{mask_proxy_csv.relative_to(REPO)}`.",
            "",
            "## Next Step",
            "",
            "Use the corridor-mask result as the boundary for the next strict accounting step: extract actual MATSim-exposed vehicles and time windows, regenerate SUMO route slices, and rerun SUMO direct micro-region CO2 before making manuscript-grade citywide emissions claims.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def dedupe_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[tuple[tuple[str, str], ...]] = set()
    output: list[dict[str, str]] = []
    for row in rows:
        key = tuple(sorted(row.items()))
        if key in seen:
            continue
        seen.add(key)
        output.append(row)
    return output


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        raise SystemExit(f"No rows to write: {path}")
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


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


def pct(delta: float, baseline: float) -> float:
    return delta / baseline * 100.0 if baseline else math.nan


def fmt(value: float) -> str:
    if value is None or not math.isfinite(value):
        return ""
    return f"{value:.6f}"


def resolve(path: Path) -> Path:
    return path if path.is_absolute() else REPO / path


if __name__ == "__main__":
    main()
