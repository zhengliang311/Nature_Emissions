#!/usr/bin/env python3
"""Build a lightweight manuscript/figure audit package.

This script is designed to run on the 311linux lightweight repository. It does
not read large raw experiment directories and does not launch simulations.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
import textwrap
import time


@dataclass(frozen=True)
class FigureSpec:
    figure_id: str
    path: str
    title: str
    evidence_chain: str
    manuscript_role: str
    status_note: str


FIGURE_SPECS = [
    FigureSpec(
        "Fig.1",
        "06_figures_and_tables/Figure1_mechanism_sketch.md",
        "Cross-scale problem and three-layer feedback loop",
        "all five evidence chains",
        "opening conceptual frame",
        "Conceptual sketch exists; next step is to convert it into a polished figure.",
    ),
    FigureSpec(
        "Fig.5A",
        "06_figures_and_tables/fig5_preservation_inequality_decomposition",
        "Preservation inequality and city feedback waterfall",
        "effective domain and phase boundary; behavior feedback source",
        "main theory-to-results bridge",
        "Ready as lightweight manuscript input; uses V5 weighted terms and policy boundary summary.",
    ),
    FigureSpec(
        "Fig.5B",
        "06_figures_and_tables/fig5_temporal_forensics",
        "MFD-style temporal forensics",
        "traffic-flow physical mechanism",
        "physical forensic evidence",
        "Use careful language: production-accumulation proxy, not calibrated citywide MFD.",
    ),
    FigureSpec(
        "Fig.5C",
        "06_figures_and_tables/fig5_v5_full_panel_lane_fcd_forensics",
        "Lane/FCD full-panel queue-front and patient-zero forensics",
        "traffic-flow physical mechanism",
        "trajectory-level mechanism hardening",
        "Ready as V5-scope hardening package if manuscript scope is stated explicitly.",
    ),
    FigureSpec(
        "Fig.6A",
        "06_figures_and_tables/fig6_real_road_policy_cost_boundary",
        "Real-road policy-cost seed boundary",
        "effective domain and phase boundary; discharge-protected deployment boundary",
        "main deployment-boundary result",
        "Ready: seed-unstable band and first all-tested-seed preserved offset are already encoded.",
    ),
    FigureSpec(
        "Fig.6B",
        "06_figures_and_tables/fig6_deployment_boundary_panel",
        "Synthetic deployment-boundary panel",
        "effective domain and phase boundary",
        "supplementary/mechanism support",
        "Use as synthetic mechanism support, not as the final real-road deployment claim.",
    ),
    FigureSpec(
        "Supplementary",
        "06_figures_and_tables/fig5_physical_forensics",
        "Summary-level physical-forensics register",
        "traffic-flow physical mechanism; behavior feedback source",
        "supplementary synthesis table",
        "Useful as a register feeding Fig.5, but not a direct physical proof by itself.",
    ),
]


def count_files(path: Path) -> dict[str, object]:
    if not path.exists():
        return {
            "exists": False,
            "file_count": 0,
            "csv_count": 0,
            "png_count": 0,
            "svg_count": 0,
            "md_count": 0,
            "logical_bytes": 0,
        }
    files = [p for p in (path.rglob("*") if path.is_dir() else [path]) if p.is_file()]
    suffixes = [p.suffix.lower() for p in files]
    return {
        "exists": True,
        "file_count": len(files),
        "csv_count": suffixes.count(".csv"),
        "png_count": suffixes.count(".png"),
        "svg_count": suffixes.count(".svg"),
        "md_count": suffixes.count(".md"),
        "logical_bytes": sum(p.stat().st_size for p in files),
    }


def readiness(stats: dict[str, object], spec: FigureSpec) -> str:
    if not stats["exists"]:
        return "missing"
    if spec.figure_id == "Fig.1":
        return "conceptual_draft"
    if stats["csv_count"] and (stats["png_count"] or stats["svg_count"]) and stats["md_count"]:
        return "paper_input_ready"
    if stats["csv_count"] and stats["md_count"]:
        return "data_and_note_ready_no_render"
    return "partial"


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_inventory(root: Path) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for spec in FIGURE_SPECS:
        p = root / spec.path
        stats = count_files(p)
        rows.append(
            {
                "figure_id": spec.figure_id,
                "path": spec.path,
                "title": spec.title,
                "evidence_chain": spec.evidence_chain,
                "manuscript_role": spec.manuscript_role,
                "readiness": readiness(stats, spec),
                "exists": stats["exists"],
                "file_count": stats["file_count"],
                "csv_count": stats["csv_count"],
                "png_count": stats["png_count"],
                "svg_count": stats["svg_count"],
                "md_count": stats["md_count"],
                "logical_bytes": stats["logical_bytes"],
                "status_note": spec.status_note,
            }
        )
    return rows


def build_evidence_map(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    evidence_names = [
        "coupling framework changes conclusions",
        "effective domain and phase boundary",
        "behavior feedback source",
        "traffic-flow physical mechanism",
        "discharge-protected / policy-supported deployment boundary",
    ]
    mapped: list[dict[str, object]] = []
    for evidence in evidence_names:
        figs = []
        roles = []
        for row in rows:
            chain = str(row["evidence_chain"]).lower()
            if (
                evidence.split()[0] in chain
                or "all five" in chain
                or ("policy" in evidence and "deployment" in chain)
                or ("discharge" in evidence and "deployment" in chain)
                or ("traffic-flow" in evidence and "traffic-flow" in chain)
                or ("behavior" in evidence and "behavior" in chain)
                or ("effective" in evidence and "effective" in chain)
            ):
                figs.append(str(row["figure_id"]))
                roles.append(str(row["manuscript_role"]))
        mapped.append(
            {
                "evidence_chain": evidence,
                "primary_figures": "; ".join(sorted(set(figs))),
                "manuscript_roles": "; ".join(sorted(set(roles))),
                "audit_status": "mapped" if figs else "needs_explicit_figure_mapping",
            }
        )
    return mapped


def manuscript_package_text(rows: list[dict[str, object]], evidence_rows: list[dict[str, object]]) -> str:
    ready = [r for r in rows if r["readiness"] == "paper_input_ready"]
    conceptual = [r for r in rows if r["readiness"] == "conceptual_draft"]
    return textwrap.dedent(
        f"""\
        # 311linux Lightweight Manuscript Work Package

        Generated: {time.strftime("%Y-%m-%d %H:%M:%S %z")}

        ## Purpose

        This package records the first lightweight manuscript/figure audit run
        after moving the project workflow to 311linux. It intentionally avoids
        large raw-data pulls from CPU1/GPU1 and uses only the synchronized
        lightweight repository, figure inputs, manuscript notes and execution
        manuals.

        ## Current Manuscript Spine

        The paper is now sharp enough to be written around one central claim:

        ```text
        microscopic low-carbon driving benefits cannot be linearly extrapolated
        to city-scale emissions benefits.

        City-scale benefit is preserved only when:

        B_micro + B_outside + G_policy > R_queue + R_route + R_exposure
        ```

        The strongest current contribution is not a universal positive result.
        It is a boundary theory: the same microscopic eco-driving signal can be
        preserved, attenuated, or reversed by discharge physics, route
        redistribution, exposure rebound and mode-choice feedback.

        ## Figure Readiness Snapshot

        - Paper-input-ready figure packages: {len(ready)}
        - Conceptual drafts: {len(conceptual)}
        - Audited figure packages: {len(rows)}

        Main ready packages:

        """
    ) + "\n".join(
        f"- `{r['figure_id']}`: {r['title']} ({r['manuscript_role']})."
        for r in ready
    ) + textwrap.dedent(
        """

        ## Evidence Chain Map

        """
    ) + "\n".join(
        f"- {r['evidence_chain']}: {r['primary_figures']}."
        for r in evidence_rows
    ) + textwrap.dedent(
        """

        ## Immediate Lightweight Work On 311linux

        1. Write a main-text Results skeleton around Fig.5 and Fig.6:
           first the preservation inequality and feedback waterfall, then
           physical forensics, then deployment boundary.
        2. Convert `Figure1_mechanism_sketch.md` into a polished figure spec:
           vehicle layer, bottleneck layer, city behavior layer, measured
           variables, and falsifiable predictions.
        3. Keep the MFD language conservative:
           use "MFD-style temporal forensic proxy" until a calibrated full-city
           MFD is computed.
        4. Do not continue random-seed boundary sweeps now. The current result
           is already manuscript-useful as a seed-sensitive transition band.
        5. Do not pull CPU1/GPU1 raw data unless final reproducibility packaging
           or reviewer-facing raw regeneration requires it.

        ## Manuscript Risk Flags

        - Avoid claiming all city bottlenecks have been micro-simulated.
          The current citywide plan is tiered: single bottleneck, V5 weighted
          panel, high-coverage census panel, then optional all-major-bottleneck
          sensitivity.
        - Avoid calling the current temporal loop a calibrated classical MFD.
        - Avoid presenting policy-cost offsets as literal policy prices until
          translated into parking/access/pricing/generalized-cost units.
        - Keep CPU1/GPU1 inventories as deferred reproducibility sources, not
          as data already resident on 311linux.
        """
    )


def execution_handoff_text() -> str:
    return textwrap.dedent(
        f"""\
        # 311linux Lightweight Execution Handoff

        Generated: {time.strftime("%Y-%m-%d %H:%M:%S %z")}

        ## Current Mode

        Work should proceed on 311linux using the lightweight synchronized repo:

        ```text
        /home/zhengliang/Nature_Emissions_Central/repo/Nature_Emissions
        ```

        Do not pull CPU1/GPU1 raw outputs in the next step. They are inventoried
        and explicitly deferred.

        ## Next Scientific Tasks Without New Simulation

        1. Build the main text Results scaffold:
           - cross-scale preservation inequality;
           - V5 weighted-panel micro benefit and B1/B2/B3 attenuation;
           - physical forensics;
           - policy-cost stochastic boundary.
        2. Build a clean Fig.1 production specification from the three-layer
           mechanism sketch.
        3. Audit Fig.5/Fig.6 captions so each claim says whether it is:
           - fixed-route SUMO micro evidence;
           - MATSim behavior feedback evidence;
           - replacement/accounting evidence;
           - conceptual traffic-flow theory;
           - policy-cost boundary evidence.
        4. Prepare a high-coverage census-panel design note, but do not run it
           until the manuscript skeleton shows exactly what additional coverage
           is needed.

        ## Deferred Data Sources

        - CPU1: inventoried, deferred, not pulled.
        - GPU1: inventoried, deferred, not pulled.
        - GPU2/CPU2/node001-node007: needs connection information before any
          copy action.
        """
    )


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    out_dir = root / "06_figures_and_tables" / "lightweight_manuscript_audit"
    rows = build_inventory(root)
    evidence_rows = build_evidence_map(rows)

    write_csv(
        out_dir / "figure_readiness_inventory.csv",
        rows,
        [
            "figure_id",
            "path",
            "title",
            "evidence_chain",
            "manuscript_role",
            "readiness",
            "exists",
            "file_count",
            "csv_count",
            "png_count",
            "svg_count",
            "md_count",
            "logical_bytes",
            "status_note",
        ],
    )
    write_csv(
        out_dir / "evidence_chain_to_figure_map.csv",
        evidence_rows,
        ["evidence_chain", "primary_figures", "manuscript_roles", "audit_status"],
    )
    (out_dir / "README.md").write_text(
        "# Lightweight Manuscript Audit\n\n"
        "Generated by `scripts/analysis/build_311linux_lightweight_audit.py`.\n"
        "This folder contains figure-readiness and evidence-chain mapping tables.\n",
        encoding="utf-8",
    )
    (root / "07_manuscript_materials" / "LIGHTWEIGHT_311LINUX_MANUSCRIPT_WORK_PACKAGE.md").write_text(
        manuscript_package_text(rows, evidence_rows),
        encoding="utf-8",
    )
    (root / "02_execution_plan" / "311LINUX_LIGHTWEIGHT_EXECUTION_HANDOFF.md").write_text(
        execution_handoff_text(),
        encoding="utf-8",
    )
    print(f"wrote {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
