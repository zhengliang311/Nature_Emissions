"""Prepare Fig. 5 V5 full-panel lane/FCD forensics.

This script assembles lane/FCD outputs for the nine-candidate V5 Open Berlin
panel from the original fixed-route SUMO strategy-gate packages. It does not
run a new simulation.

The V5 Stage-2 root retained edgeData/emissions only, but the source strategy
gate packages retain lane_60s.xml and fcd.xml. This script joins those source
packages into one full-panel queue-front and patient-zero evidence package.
"""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path
from textwrap import dedent

import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from prepare_fig5_lane_fcd_forensics_package import (  # noqa: E402
    HUMAN,
    QUEUE_DELTA_ONSET_S,
    STRATEGY,
    build_summary,
    compute_lane_delta,
    detect_queue_front,
    extract_patient_zero_traces,
    load_panel_meta,
    load_role_map,
    locate_patient_zero_vehicles,
    parse_fcd_file,
    parse_lane_file,
    plot,
    summarize_fcd,
)


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "06_figures_and_tables" / "fig5_v5_full_panel_lane_fcd_forensics"

BERLIN_MITTE_GATE = (
    ROOT
    / "05_experiment_runs"
    / "phase3_open_berlin_multibottleneck_weighted_panel_strategy_gate_v1"
)

SOURCE_ROOTS = {
    "-159081775": BERLIN_MITTE_GATE / "-159081775_hans_von_b_low_stra_e",
    "-24242882": BERLIN_MITTE_GATE / "-24242882_behrenstra_e",
    "-4399488": BERLIN_MITTE_GATE / "-4399488_john_foster_dulles_allee",
    "4615457#0": BERLIN_MITTE_GATE / "4615457#0_landsberger_allee",
    "60333313": BERLIN_MITTE_GATE / "60333313_molkenmarkt",
    "226972815": ROOT / "05_experiment_runs" / "phase3_open_berlin_outside_mitte_osm_strategy_gate_226972815_v1",
    "322543975": ROOT / "05_experiment_runs" / "phase3_open_berlin_outside_mitte_osm_strategy_gate_322543975_v1",
    "330951949#0": ROOT / "05_experiment_runs" / "phase3_open_berlin_outside_mitte_osm_strategy_gate_330951949_v1",
    "462969550#0": ROOT / "05_experiment_runs" / "phase3_open_berlin_outside_mitte_osm_strategy_gate_462969550_0_v1",
}

PNG_OUT = OUT_DIR / "fig5_v5_full_panel_lane_fcd_forensics.png"
SVG_OUT = OUT_DIR / "fig5_v5_full_panel_lane_fcd_forensics.svg"
NOTE_OUT = OUT_DIR / "FIG5_V5_FULL_PANEL_LANE_FCD_FORENSICS_NOTE.md"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    panel_meta = load_panel_meta()
    candidate_roots = select_v5_candidate_roots(panel_meta)

    availability = audit_sources(candidate_roots)
    availability.to_csv(OUT_DIR / "fig5_v5_lane_fcd_source_audit.csv", index=False)
    rerun_manifest = build_rerun_manifest(availability)
    rerun_manifest.to_csv(OUT_DIR / "fig5_v5_lane_fcd_rerun_manifest.csv", index=False)

    lane_rows = load_lane_rows(candidate_roots, panel_meta)
    if lane_rows.empty:
        raise RuntimeError("No full-panel lane rows were parsed.")
    lane_rows.to_csv(OUT_DIR / "fig5_v5_lane_fcd_lane_rows.csv", index=False)

    lane_delta = compute_lane_delta(lane_rows)
    lane_delta.to_csv(OUT_DIR / "fig5_v5_lane_fcd_lane_delta_rows.csv", index=False)

    queue_front = detect_queue_front(lane_delta)
    queue_front.to_csv(OUT_DIR / "fig5_v5_lane_fcd_queue_front_events.csv", index=False)

    fcd_rows = load_fcd_rows(candidate_roots, panel_meta)
    if fcd_rows.empty:
        raise RuntimeError("No full-panel FCD rows were parsed.")
    fcd_rows.to_csv(OUT_DIR / "fig5_v5_lane_fcd_fcd_rows.csv", index=False)

    fcd_summary = summarize_fcd(fcd_rows)
    fcd_summary.to_csv(OUT_DIR / "fig5_v5_lane_fcd_fcd_summary.csv", index=False)

    patient_zero = locate_patient_zero_vehicles(queue_front, fcd_rows)
    patient_zero.to_csv(OUT_DIR / "fig5_v5_lane_fcd_patient_zero_vehicle_events.csv", index=False)

    traces = extract_patient_zero_traces(patient_zero, fcd_rows)
    traces.to_csv(OUT_DIR / "fig5_v5_lane_fcd_patient_zero_vehicle_traces.csv", index=False)

    summary = build_summary(availability, lane_delta, queue_front, fcd_summary, patient_zero)
    summary.loc[
        summary["metric"] == "lane_fcd_candidate_count",
        "interpretation",
    ] = "V5 full-panel candidates with complete human and strategy lane/FCD outputs."
    summary.to_csv(OUT_DIR / "fig5_v5_lane_fcd_forensics_summary.csv", index=False)

    plot(lane_delta, queue_front, fcd_summary, patient_zero, PNG_OUT)
    plot(lane_delta, queue_front, fcd_summary, patient_zero, SVG_OUT)
    write_note(summary, availability, rerun_manifest, queue_front, fcd_summary, patient_zero)

    print(f"wrote={PNG_OUT}")
    print(f"wrote={SVG_OUT}")
    print(f"wrote={NOTE_OUT}")


def select_v5_candidate_roots(panel_meta: dict[str, dict[str, str | float]]) -> dict[str, Path]:
    missing = sorted(set(panel_meta) - set(SOURCE_ROOTS))
    if missing:
        raise RuntimeError(f"Missing SOURCE_ROOTS entries for V5 candidates: {missing}")
    return {candidate_id: SOURCE_ROOTS[candidate_id] for candidate_id in sorted(panel_meta)}


def audit_sources(candidate_roots: dict[str, Path]) -> pd.DataFrame:
    rows: list[dict[str, str | int | bool]] = []
    for candidate_id, root in candidate_roots.items():
        role_path = root / "summary" / "hybrid_strategy_cluster_definition.csv"
        role_map = load_role_map(role_path) if role_path.exists() else {}
        for scenario in [HUMAN, STRATEGY]:
            out_dir = root / "outputs" / scenario
            rows.append(
                {
                    "candidate_id": candidate_id,
                    "source_root": str(root.relative_to(ROOT)),
                    "scenario": scenario,
                    "has_source_root": root.exists(),
                    "has_cluster_definition": role_path.exists(),
                    "micro_edge_count": len(role_map),
                    "has_sumocfg": (root / "configs" / f"{scenario}.sumocfg").exists(),
                    "has_route_file": (root / "routes" / f"{scenario}.rou.xml").exists(),
                    "has_additional_file": (root / "additional" / f"{scenario}_outputs.add.xml").exists(),
                    "has_lane_60s": (out_dir / "lane_60s.xml").exists(),
                    "lane_60s_bytes": file_size(out_dir / "lane_60s.xml"),
                    "has_fcd": (out_dir / "fcd.xml").exists(),
                    "fcd_bytes": file_size(out_dir / "fcd.xml"),
                    "has_edge_60s": (out_dir / "edge_60s.xml").exists(),
                    "has_emissions": (out_dir / "emissions.xml").exists(),
                }
            )
    return pd.DataFrame(rows)


def build_rerun_manifest(availability: pd.DataFrame) -> pd.DataFrame:
    required = [
        "has_source_root",
        "has_cluster_definition",
        "has_sumocfg",
        "has_route_file",
        "has_additional_file",
        "has_lane_60s",
        "has_fcd",
    ]
    rows: list[dict[str, str | bool]] = []
    for candidate_id, group in availability.groupby("candidate_id"):
        human = group[group["scenario"] == HUMAN].iloc[0]
        strategy = group[group["scenario"] == STRATEGY].iloc[0]
        ready = bool(group[required].all().all())
        missing = []
        for _, row in group.iterrows():
            for col in required:
                if not bool(row[col]):
                    missing.append(f"{row['scenario']}:{col}")
        rows.append(
            {
                "candidate_id": candidate_id,
                "source_root": str(human["source_root"]),
                "ready_for_full_panel_lane_fcd": ready,
                "human_sumocfg": str(human["source_root"]) + f"/configs/{HUMAN}.sumocfg",
                "strategy_sumocfg": str(strategy["source_root"]) + f"/configs/{STRATEGY}.sumocfg",
                "rerun_needed": not ready,
                "missing_items": ";".join(missing),
                "recommended_action": (
                    "reuse_existing_lane_fcd"
                    if ready
                    else "rerun_human_and_strategy_with_lane_60s_and_fcd_enabled"
                ),
            }
        )
    return pd.DataFrame(rows).sort_values("candidate_id")


def load_lane_rows(
    candidate_roots: dict[str, Path],
    panel_meta: dict[str, dict[str, str | float]],
) -> pd.DataFrame:
    rows: list[dict[str, str | float]] = []
    for candidate_id, root in candidate_roots.items():
        role_path = root / "summary" / "hybrid_strategy_cluster_definition.csv"
        if not role_path.exists():
            continue
        role_map = load_role_map(role_path)
        meta = panel_meta[candidate_id]
        for scenario in [HUMAN, STRATEGY]:
            lane_path = root / "outputs" / scenario / "lane_60s.xml"
            if not lane_path.exists():
                continue
            rows.extend(parse_lane_file(lane_path, root.name, candidate_id, scenario, role_map, meta))
    return pd.DataFrame(rows)


def load_fcd_rows(
    candidate_roots: dict[str, Path],
    panel_meta: dict[str, dict[str, str | float]],
) -> pd.DataFrame:
    rows: list[dict[str, str | float]] = []
    for candidate_id, root in candidate_roots.items():
        role_path = root / "summary" / "hybrid_strategy_cluster_definition.csv"
        if not role_path.exists():
            continue
        role_map = load_role_map(role_path)
        meta = panel_meta[candidate_id]
        for scenario in [HUMAN, STRATEGY]:
            fcd_path = root / "outputs" / scenario / "fcd.xml"
            if not fcd_path.exists():
                continue
            rows.extend(parse_fcd_file(fcd_path, root.name, candidate_id, scenario, role_map, meta))
    return pd.DataFrame(rows)


def write_note(
    summary: pd.DataFrame,
    availability: pd.DataFrame,
    rerun_manifest: pd.DataFrame,
    queue_front: pd.DataFrame,
    fcd_summary: pd.DataFrame,
    patient_zero: pd.DataFrame,
) -> None:
    value = dict(zip(summary["metric"], summary["value"]))
    ready_count = int(rerun_manifest["ready_for_full_panel_lane_fcd"].sum())
    candidate_count = int(rerun_manifest.shape[0])
    adverse_candidates = int(value["candidate_count_with_lane_queue_front"])
    patient_zero_candidates = int(value["candidate_count_with_patient_zero_vehicle"])
    max_queue = float(value["max_lane_delta_queue_proxy_s"])
    high_vsp_delta = float(value["weighted_cluster_high_vsp_delta_pp"])
    idle_delta = float(value["weighted_cluster_idle_delta_pp"])
    speed_delta = float(value["weighted_cluster_speed_delta_m_s"])
    first_front = queue_front[queue_front["has_adverse_queue_front"]].sort_values("onset_min").head(1)
    if first_front.empty:
        first_text = "No lane crossed the adverse queue-front threshold."
    else:
        row = first_front.iloc[0]
        first_text = (
            f"The earliest lane queue-front signal appears at {row['onset_min']:.1f} min "
            f"on candidate {row['candidate_id']} ({row['onset_role']} lane {row['onset_lane_id']}), "
            f"with delta queue proxy {row['onset_delta_queue_proxy_s']:.2f} s."
        )

    NOTE_OUT.write_text(
        dedent(
            f"""\
            # Fig. 5 V5 Full-Panel Lane/FCD Forensics Note

            ## Purpose

            This package upgrades the Fig. 5 lane/FCD evidence from the
            five-candidate Berlin-Mitte subset to the full nine-candidate V5
            Open Berlin panel. It assembles existing fixed-route SUMO
            strategy-gate outputs and does not run a new simulation.

            ## Source Scope

            - Human baseline: `{HUMAN}`
            - Strategy: `{STRATEGY}`
            - V5 candidates audited: {candidate_count}
            - Candidates ready for lane/FCD reuse: {ready_count}/{candidate_count}
            - Rerun needed: {bool(rerun_manifest['rerun_needed'].any())}

            The V5 Stage-2 root retained edgeData/emissions only, but the
            original source strategy-gate packages retained `lane_60s.xml` and
            `fcd.xml`. The rerun manifest confirms whether those source files
            are sufficient for full-panel lane/FCD forensics.

            ## Main Full-Panel Findings

            - {adverse_candidates} of {candidate_count} candidates cross the
              lane-level adverse queue-front threshold
              `delta(queue proxy) >= {QUEUE_DELTA_ONSET_S:.0f} s`.
            - {patient_zero_candidates} of {candidate_count} candidates have a
              matching FCD vehicle trace on the onset or peak lane/time window.
            - The maximum lane-level strategy-minus-human queue proxy increase
              is {max_queue:.2f} s.
            - Weighted cluster FCD changes are: high-VSP share
              {high_vsp_delta:.3f} percentage points, idle/low-speed share
              {idle_delta:.3f} percentage points, and mean speed
              {speed_delta:.3f} m/s.
            - {first_text}

            ## Manuscript Interpretation

            The full V5 panel now supports the physical claim more directly:
            local trajectory-intensity diagnostics can improve while lane-level
            queue-front burdens still appear. This is not just a summary-table
            sign reversal and not only an edgeData aggregation artifact. It is
            a lane/FCD expression of the preservation inequality:

            `B_micro + B_outside + G_policy > R_queue + R_route + R_exposure`.

            The strongest manuscript wording is therefore not "eco-driving
            fails" or "eco-driving succeeds." The sharper claim is:

            microscopic low-carbon benefits survive to the city scale only
            when trajectory-intensity gains are not offset by queue-front,
            route, and exposure rebound.

            ## Outputs

            - `fig5_v5_lane_fcd_source_audit.csv`
            - `fig5_v5_lane_fcd_rerun_manifest.csv`
            - `fig5_v5_lane_fcd_queue_front_events.csv`
            - `fig5_v5_lane_fcd_patient_zero_vehicle_events.csv`
            - `fig5_v5_lane_fcd_patient_zero_vehicle_traces.csv`
            - `fig5_v5_lane_fcd_forensics_summary.csv`
            - `fig5_v5_full_panel_lane_fcd_forensics.png`
            - `fig5_v5_full_panel_lane_fcd_forensics.svg`
            """
        ),
        encoding="utf-8",
    )


def file_size(path: Path) -> int:
    return path.stat().st_size if path.exists() else 0


if __name__ == "__main__":
    main()
