"""Prepare MATSim variants that use measured SUMO micro-region feedback."""

from __future__ import annotations

import argparse
import csv
import statistics
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

import prepare_matsim2025_behavior_checks as behavior


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
PHASE_ROOT = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
RUN_ROOT = PHASE_ROOT / "runs"
SUMO_FEEDBACK_TABLE = PHASE_ROOT / "feedback_tables" / "sumo_derived_micro_region_feedback_v1.csv"
NETWORK_CORRECTION_TABLE = PHASE_ROOT / "feedback_tables" / "sumo_derived_network_corrections_v1.csv"
SUMO_STRESS_FEEDBACK_TABLE = PHASE_ROOT / "feedback_tables" / "sumo_stress_derived_micro_region_feedback_v1.csv"
STRESS_CORRECTION_TABLE = PHASE_ROOT / "feedback_tables" / "sumo_stress_network_corrections_v1.csv"

RUNTIME_SUFFIX = "sumo_derived_feedback_v1_20it"
STRESS_RUNTIME_SUFFIX = "sumo_stress_feedback_v1_20it"

VARIANT_SOURCES = {
    "B1": "B1_baseline_20it",
    "B2": "B2_baseline_20it",
    "B3": "B3_baseline_20it",
}

STRESS_VARIANT_SOURCES = {
    "B1": "B1_baseline_20it_stress_d4_peak1h_tau2p5_gap8_bneck5",
    "B2": "B2_baseline_20it_stress_d4_peak1h_tau2p5_gap8_bneck5",
    "B3": "B3_baseline_20it_stress_d4_peak1h_tau2p5_gap8_bneck5",
}


@dataclass(frozen=True)
class FeedbackSettings:
    feedback_table: Path
    correction_table: Path
    runtime_suffix: str
    variant_sources: dict[str, str]
    feedback_id: str
    note: str


SETTINGS = {
    "measured": FeedbackSettings(
        feedback_table=SUMO_FEEDBACK_TABLE,
        correction_table=NETWORK_CORRECTION_TABLE,
        runtime_suffix=RUNTIME_SUFFIX,
        variant_sources=VARIANT_SOURCES,
        feedback_id="sumo_derived_network_corrections_v1",
        note="Measured SUMO edgeData travel-time correction; capacity unchanged in first reinjection.",
    ),
    "stress": FeedbackSettings(
        feedback_table=SUMO_STRESS_FEEDBACK_TABLE,
        correction_table=STRESS_CORRECTION_TABLE,
        runtime_suffix=STRESS_RUNTIME_SUFFIX,
        variant_sources=STRESS_VARIANT_SOURCES,
        feedback_id="sumo_stress_network_corrections_v1",
        note="Measured SUMO stress edgeData travel-time correction; capacity unchanged in first stress reinjection.",
    ),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--force", action="store_true")
    parser.add_argument(
        "--feedback-source",
        choices=SETTINGS.keys(),
        default="measured",
        help="Use the mild measured-feedback table or the stress-test feedback table.",
    )
    parser.add_argument(
        "--variant",
        choices=[*VARIANT_SOURCES.keys(), "all"],
        default="all",
        help="B1-B3 behavior variant to generate with measured SUMO feedback.",
    )
    parser.add_argument(
        "--min-freespeed-factor",
        type=float,
        default=None,
        help="Lower clamp for SUMO-derived freespeed corrections.",
    )
    args = parser.parse_args()

    settings = SETTINGS[args.feedback_source]
    min_freespeed_factor = args.min_freespeed_factor
    if min_freespeed_factor is None:
        min_freespeed_factor = 0.50 if args.feedback_source == "measured" else 0.10

    network_root = ET.parse(SCENARIO / "inputs" / "network.xml").getroot()
    mapping = load_micro_region_mapping()
    selected = list(settings.variant_sources) if args.variant == "all" else [args.variant]

    correction_rows: list[dict[str, str]] = []
    rows_by_variant: dict[str, list[dict[str, str]]] = {}
    for key in selected:
        rows = build_correction_rows(
            network_root=network_root,
            mapping=mapping,
            settings=settings,
            target_variant=key,
            source_run_id=settings.variant_sources[key],
            min_freespeed_factor=min_freespeed_factor,
        )
        rows_by_variant[key] = rows
        correction_rows.extend(rows)

    write_correction_table(settings.correction_table, correction_rows)

    for key in selected:
        variant = behavior.build_variant(
            behavior.VARIANTS[key],
            args.iterations,
            settings.runtime_suffix,
        )
        write_sumo_derived_variant(network_root, rows_by_variant[key], variant, settings, args.force)


def load_micro_region_mapping() -> dict[str, dict[str, str]]:
    mapping: dict[str, dict[str, str]] = {}
    with (SCENARIO / "mapping" / "micro_region_links.csv").open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            mapping[row["matsim_link_id"]] = row
    return mapping


def build_correction_rows(
    network_root: ET.Element,
    mapping: dict[str, dict[str, str]],
    settings: FeedbackSettings,
    target_variant: str,
    source_run_id: str,
    min_freespeed_factor: float,
) -> list[dict[str, str]]:
    links = {link.attrib["id"]: link for link in network_root.findall("./links/link")}
    rows: list[dict[str, str]] = []
    with settings.feedback_table.open(newline="", encoding="utf-8") as handle:
        for source in csv.DictReader(handle):
            if source["source_run_id"] != source_run_id:
                continue
            if source["candidate_for_matsim_feedback"] != "true":
                continue
            link = links.get(source["matsim_link_id"])
            if link is None:
                continue
            base_freespeed = float(link.attrib["freespeed"])
            base_capacity = float(link.attrib["capacity"])
            base_length = float(link.attrib["length"])
            raw_freespeed_factor = float(source["suggested_freespeed_factor"])
            freespeed_factor = min(1.0, max(min_freespeed_factor, raw_freespeed_factor))
            capacity_factor = 1.0
            base_tt = base_length / base_freespeed
            corrected_tt = base_length / (base_freespeed * freespeed_factor)
            link_mapping = mapping.get(source["matsim_link_id"], {})
            rows.append(
                {
                    "feedback_id": settings.feedback_id,
                    "target_variant": target_variant,
                    "target_runtime_suffix": settings.runtime_suffix,
                    "source_run_id": source_run_id,
                    "micro_region_id": source["micro_region_id"],
                    "matsim_link_id": source["matsim_link_id"],
                    "role": source["role"],
                    "direction": link_mapping.get("direction", ""),
                    "source": source["source"],
                    "entered": source["entered"],
                    "left": source["left"],
                    "sampled_seconds": source["sampled_seconds"],
                    "base_freespeed_mps": fmt(base_freespeed),
                    "base_capacity_veh_h": fmt(base_capacity),
                    "freespeed_factor": fmt(freespeed_factor),
                    "capacity_factor": fmt(capacity_factor),
                    "base_freeflow_travel_time_s": fmt(base_tt),
                    "sumo_mean_traveltime_s": source["sumo_mean_traveltime_s"],
                    "sumo_mean_time_loss_s": source["sumo_mean_time_loss_s"],
                    "traveltime_ratio_vs_matsim_freeflow": source["traveltime_ratio_vs_matsim_freeflow"],
                    "corrected_freeflow_travel_time_s": fmt(corrected_tt),
                    "added_freeflow_penalty_s": fmt(corrected_tt - base_tt),
                    "note": settings.note,
                }
            )
    if not rows:
        raise SystemExit(f"No SUMO-derived correction rows found for {target_variant} from {source_run_id}")
    return rows


def write_correction_table(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"SUMO-derived network correction table written to {path}")


def write_sumo_derived_variant(
    network_root: ET.Element,
    correction_rows: list[dict[str, str]],
    variant: behavior.RuntimeVariant,
    settings: FeedbackSettings,
    force: bool,
) -> None:
    runtime = SCENARIO / "runtime" / variant.runtime_dir
    expected_outputs = [
        runtime / "network.xml",
        runtime / "plans.xml",
        runtime / "config.xml",
        runtime / "runtime_manifest.md",
    ]
    existing = [path for path in expected_outputs if path.exists()]
    if existing and not force:
        formatted = "\n".join(f"  {path}" for path in existing)
        raise SystemExit(
            f"Runtime files already exist for {variant.variant_id}. Use --force to overwrite:\n"
            + formatted
        )

    runtime.mkdir(parents=True, exist_ok=True)
    write_corrected_network(network_root, correction_rows, runtime / "network.xml")
    mode_counts = behavior.write_plans(runtime, variant)
    behavior.write_config(runtime, variant, RUN_ROOT)
    behavior.write_manifest(runtime, variant, RUN_ROOT, mode_counts)
    append_sumo_feedback_manifest(runtime, variant, correction_rows, settings)
    print(f"{variant.variant_id}: SUMO-derived feedback runtime files written to {runtime}")


def write_corrected_network(network_root: ET.Element, correction_rows: list[dict[str, str]], output: Path) -> None:
    root = ET.fromstring(ET.tostring(network_root, encoding="unicode"))
    corrections = {row["matsim_link_id"]: row for row in correction_rows}
    for link in root.findall("./links/link"):
        row = corrections.get(link.attrib["id"])
        if not row:
            continue
        link.set("freespeed", fmt(float(link.attrib["freespeed"]) * float(row["freespeed_factor"])))
        link.set("capacity", fmt(float(link.attrib["capacity"]) * float(row["capacity_factor"])))

    behavior.write_xml(
        output,
        root,
        '<!DOCTYPE network SYSTEM "http://www.matsim.org/files/dtd/network_v2.dtd">',
    )


def append_sumo_feedback_manifest(
    runtime: Path,
    variant: behavior.RuntimeVariant,
    correction_rows: list[dict[str, str]],
    settings: FeedbackSettings,
) -> None:
    factors = [float(row["freespeed_factor"]) for row in correction_rows]
    manifest = runtime / "runtime_manifest.md"
    text = manifest.read_text(encoding="utf-8")
    text += "\nSUMO-derived feedback:\n\n"
    text += f"- Source measured table: `{settings.feedback_table.relative_to(ROOT).as_posix()}`\n"
    text += f"- Network correction table: `{settings.correction_table.relative_to(ROOT).as_posix()}`\n"
    text += f"- Source SUMO run: `{correction_rows[0]['source_run_id']}`\n"
    text += f"- Corrected links: {len(correction_rows)}\n"
    text += f"- Freespeed factor min/mean/max: {min(factors):.3f}/{statistics.fmean(factors):.3f}/{max(factors):.3f}\n"
    text += "- Injection method: static network freespeed correction from measured SUMO edgeData; capacity unchanged\n"
    text += f"- Output variant: `{variant.output_dir}`\n"
    manifest.write_text(text, encoding="utf-8")


def fmt(value: float) -> str:
    return f"{value:.6f}"


if __name__ == "__main__":
    main()
