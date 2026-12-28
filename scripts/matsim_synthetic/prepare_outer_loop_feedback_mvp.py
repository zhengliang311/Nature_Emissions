"""Prepare the first synthetic outer-loop feedback MVP configs.

The MVP uses a static feedback table as a stand-in for SUMO output. It applies
localized travel-time and capacity penalties to the synthetic central
micro-region, then reuses the MATSim 2025 behavior variants to test whether
route/departure/mode feedback reacts.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from xml.etree import ElementTree as ET

import prepare_matsim2025_behavior_checks as behavior


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "04_simulation_assets" / "matsim" / "synthetic_high_density_grid_v1"
PHASE_ROOT = ROOT / "05_experiment_runs" / "phase3_outer_loop_feedback_mvp"
RUN_ROOT = PHASE_ROOT / "runs"
FEEDBACK_TABLE = PHASE_ROOT / "feedback_tables" / "synthetic_micro_region_penalty_v1.csv"


ROLE_FACTORS = {
    "bottleneck": {
        "freespeed_factor": 0.35,
        "capacity_factor": 0.35,
        "note": "Strong synthetic SUMO-like bottleneck feedback.",
    },
    "internal": {
        "freespeed_factor": 0.60,
        "capacity_factor": 0.65,
        "note": "Moderate internal micro-region travel-time feedback.",
    },
    "upstream_approach": {
        "freespeed_factor": 0.80,
        "capacity_factor": 0.85,
        "note": "Mild upstream queue-approach feedback.",
    },
    "downstream_exit": {
        "freespeed_factor": 1.00,
        "capacity_factor": 1.00,
        "note": "Listed for region completeness; no downstream penalty applied.",
    },
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--force", action="store_true")
    parser.add_argument(
        "--variant",
        choices=["B1", "B2", "B3", "all"],
        default="all",
        help="B1-B3 behavior variant to generate for the feedback MVP.",
    )
    args = parser.parse_args()

    network_root = ET.parse(SCENARIO / "inputs" / "network.xml").getroot()
    feedback_rows = build_feedback_rows(network_root)
    write_feedback_table(feedback_rows)

    selected = ["B1", "B2", "B3"] if args.variant == "all" else [args.variant]
    for key in selected:
        variant = behavior.build_variant(
            behavior.VARIANTS[key],
            args.iterations,
            "feedback_mvp_20it",
        )
        write_feedback_variant(network_root, feedback_rows, variant, args.force)


def build_feedback_rows(network_root: ET.Element) -> list[dict[str, str]]:
    links = {link.attrib["id"]: link for link in network_root.findall("./links/link")}
    rows: list[dict[str, str]] = []
    with (SCENARIO / "mapping" / "micro_region_links.csv").open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for source in reader:
            link = links[source["matsim_link_id"]]
            role = source["role"]
            factors = ROLE_FACTORS[role]
            base_length = float(link.attrib["length"])
            base_freespeed = float(link.attrib["freespeed"])
            base_capacity = float(link.attrib["capacity"])
            freespeed_factor = factors["freespeed_factor"]
            base_tt = base_length / base_freespeed
            penalized_tt = base_length / (base_freespeed * freespeed_factor)
            rows.append(
                {
                    "feedback_id": "synthetic_micro_region_penalty_v1",
                    "micro_region_id": source["micro_region_id"],
                    "matsim_link_id": source["matsim_link_id"],
                    "role": role,
                    "direction": source["direction"],
                    "source": "synthetic_stand_in_for_sumo_feedback",
                    "base_freespeed_mps": f"{base_freespeed:.6f}",
                    "base_capacity_veh_h": f"{base_capacity:.6f}",
                    "freespeed_factor": f"{freespeed_factor:.6f}",
                    "capacity_factor": f"{factors['capacity_factor']:.6f}",
                    "base_freeflow_travel_time_s": f"{base_tt:.6f}",
                    "penalized_freeflow_travel_time_s": f"{penalized_tt:.6f}",
                    "added_freeflow_penalty_s": f"{penalized_tt - base_tt:.6f}",
                    "note": factors["note"],
                }
            )
    return rows


def write_feedback_table(rows: list[dict[str, str]]) -> None:
    FEEDBACK_TABLE.parent.mkdir(parents=True, exist_ok=True)
    with FEEDBACK_TABLE.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Feedback table written to {FEEDBACK_TABLE}")


def write_feedback_variant(
    network_root: ET.Element,
    feedback_rows: list[dict[str, str]],
    variant: behavior.RuntimeVariant,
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
    write_penalized_network(network_root, feedback_rows, runtime / "network.xml")
    mode_counts = behavior.write_plans(runtime, variant)
    behavior.write_config(runtime, variant, RUN_ROOT)
    behavior.write_manifest(runtime, variant, RUN_ROOT, mode_counts)
    append_feedback_manifest(runtime, variant, feedback_rows)
    print(f"{variant.variant_id}: feedback MVP runtime files written to {runtime}")


def write_penalized_network(network_root: ET.Element, feedback_rows: list[dict[str, str]], output: Path) -> None:
    root = ET.fromstring(ET.tostring(network_root, encoding="unicode"))
    penalties = {
        row["matsim_link_id"]: row
        for row in feedback_rows
        if row["freespeed_factor"] != "1.000000" or row["capacity_factor"] != "1.000000"
    }
    for link in root.findall("./links/link"):
        row = penalties.get(link.attrib["id"])
        if not row:
            continue
        link.set("freespeed", f"{float(link.attrib['freespeed']) * float(row['freespeed_factor']):.6f}")
        link.set("capacity", f"{float(link.attrib['capacity']) * float(row['capacity_factor']):.6f}")

    behavior.write_xml(
        output,
        root,
        '<!DOCTYPE network SYSTEM "http://www.matsim.org/files/dtd/network_v2.dtd">',
    )


def append_feedback_manifest(
    runtime: Path,
    variant: behavior.RuntimeVariant,
    feedback_rows: list[dict[str, str]],
) -> None:
    penalized = [
        row
        for row in feedback_rows
        if row["freespeed_factor"] != "1.000000" or row["capacity_factor"] != "1.000000"
    ]
    manifest = runtime / "runtime_manifest.md"
    text = manifest.read_text(encoding="utf-8")
    text += "\nFeedback MVP:\n\n"
    text += f"- Feedback table: `{FEEDBACK_TABLE.relative_to(ROOT).as_posix()}`\n"
    text += f"- Penalized links: {len(penalized)} of {len(feedback_rows)} central micro-region links\n"
    text += "- Injection method: static network freespeed/capacity penalty as a stand-in for outer-loop SUMO feedback\n"
    text += f"- Output variant: `{variant.output_dir}`\n"
    manifest.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
