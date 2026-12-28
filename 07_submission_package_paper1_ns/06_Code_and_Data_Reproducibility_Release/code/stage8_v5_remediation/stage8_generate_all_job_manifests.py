#!/usr/bin/env python3
"""Stage 8 — Generate Portable, Relative-Path, Non-Overlapping Job Manifests for Panels R2.1..R2.5.

All `sumocfg` and `extra_additional_files` use relative `04_simulation_assets/...` paths so the
EXACT SAME manifest executes identically on 311linux, gpu1, gpu2, and HPC nodes!
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load_corridor_edges(cdir: Path, repo: Path | None = None) -> list[str]:
    mp = cdir / "corridor_manifest.json"
    if mp.exists():
        md = json.loads(mp.read_text(encoding="utf-8"))
        edges = md.get("controlled_edges") or (md.get("extraction") or {}).get("controlled_edges") or (md.get("corridor") or {}).get("controlled_edges")
        if edges:
            return list(edges)
    if repo is not None:
        reg_p = repo / "05_experiment_runs/stage8_v5_remediation_20261220/r2_5_midband/berlin_midband_registry.json"
        if reg_p.exists():
            reg = json.loads(reg_p.read_text(encoding="utf-8"))
            for c in reg.get("corridors", []):
                if c.get("corridor_id") == cdir.name:
                    edges = c.get("controlled_edges") or (c.get("extraction") or {}).get("controlled_edges")
                    if edges:
                        return list(edges)
    raise RuntimeError(f"No controlled_edges found for {cdir}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--out-dir", default="05_experiment_runs/stage8_v5_remediation_20261220/manifests")
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    out_dir = (repo / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    mitte_root = repo / "04_simulation_assets/sumo/berlin_mitte_corridors_100pct"
    sat_root = repo / "04_simulation_assets/sumo/berlin_sat_corridors_100pct"
    mid_root = repo / "04_simulation_assets/sumo/berlin_midband_corridors_100pct"
    stat5_root = repo / "04_simulation_assets/sumo/berlin_mitte_static_5seed_v5"

    mitte_cids = [f"berlin_mitte_c{i:02d}" for i in range(1, 15)]
    sat_cids = [f"berlin_sat_c{i:02d}" for i in range(1, 13)]
    mid_cids = sorted(p.name for p in mid_root.glob("berlin_mid_c*")) if mid_root.exists() else []

    def cfg_rel(cid: str) -> tuple[str, list[str]]:
        if cid.startswith("berlin_mitte_"):
            cdir = mitte_root / cid
            rel = f"04_simulation_assets/sumo/berlin_mitte_corridors_100pct/{cid}/{cid}.sumocfg"
        elif cid.startswith("berlin_sat_"):
            cdir = sat_root / cid
            rel = f"04_simulation_assets/sumo/berlin_sat_corridors_100pct/{cid}/{cid}.sumocfg"
        else:
            cdir = mid_root / cid
            rel = f"04_simulation_assets/sumo/berlin_midband_corridors_100pct/{cid}/{cid}.sumocfg"
        return rel, load_corridor_edges(cdir, repo=repo)

    # ------------------------------------------------------------------
    # R2.1: Berlin 26 Corridors Complete-Boundary + Split Ch.3 + Loop Telemetry
    # ------------------------------------------------------------------
    jobs_r21: list[dict[str, Any]] = []
    # M-01 n=20 x 8 arms (incl. pregreen_only, gapguard_only, glosa, glosa_3ch)
    cfg_c01, edges_c01 = cfg_rel("berlin_mitte_c01")
    for st in (
        "no_eco", "eco_ead", "eco_2ch_pure_red",
        "eco_3ch_pregreen_only", "eco_3ch_gapguard_only", "eco_3ch_protected",
        "eco_glosa_opt", "eco_glosa_opt_3ch",
    ):
        for sd in range(1001, 1021):
            jobs_r21.append({
                "job_id": f"r21_m01_{st}_s{sd}",
                "panel": "r2_1_berlin26_core",
                "corridor_id": "berlin_mitte_c01",
                "sumocfg": cfg_c01,
                "controlled_edges": edges_c01,
                "strategy": st,
                "seed": sd,
                "export_fig1_trace": (sd == 1001 and st in ("no_eco", "eco_ead", "eco_3ch_protected")),
                "output_dir": f"r2_1_berlin26_core/berlin_mitte_c01/{st}/seed_{sd}",
            })
    # Remaining 25 Berlin corridors x n=5 x 6 core arms (+ GLOSA on blind 13!)
    blind13 = {f"berlin_mitte_c{i:02d}" for i in (2, 4, 6, 8, 10, 12, 14)} | {f"berlin_sat_c{i:02d}" for i in (2, 4, 6, 8, 10, 12)}
    for cid in [c for c in mitte_cids if c != "berlin_mitte_c01"] + sat_cids:
        rel, edges = cfg_rel(cid)
        arms = ["no_eco", "eco_ead", "eco_2ch_pure_red", "eco_3ch_pregreen_only", "eco_3ch_gapguard_only", "eco_3ch_protected"]
        if cid in blind13 or cid.startswith("berlin_mitte_"):
            arms.extend(["eco_glosa_opt", "eco_glosa_opt_3ch"])
        for st in arms:
            for sd in range(1001, 1006):
                jobs_r21.append({
                    "job_id": f"r21_{cid}_{st}_s{sd}",
                    "panel": "r2_1_berlin26_core",
                    "corridor_id": cid,
                    "sumocfg": rel,
                    "controlled_edges": edges,
                    "strategy": st,
                    "seed": sd,
                    "output_dir": f"r2_1_berlin26_core/{cid}/{st}/seed_{sd}",
                })
    (out_dir / "jobs_r2_1_berlin26_core.json").write_text(json.dumps({"panel": "r2_1_berlin26_core", "n_jobs": len(jobs_r21), "jobs": jobs_r21}, indent=2))

    # ------------------------------------------------------------------
    # R2.2: Fair Matched-Scope Eco-MPC (`sig100` vs `orig` vs `green` vs `3ch`)
    # ------------------------------------------------------------------
    jobs_r22: list[dict[str, Any]] = []
    # M-01 n=10 x 4 MPC arms (reuses no_eco from R2.1!)
    for st in ("eco_mpc_kamal", "eco_mpc_kamal_sig100", "eco_mpc_kamal_green", "eco_mpc_kamal_3ch"):
        for sd in range(1001, 1011):
            jobs_r22.append({
                "job_id": f"r22_m01_{st}_s{sd}",
                "panel": "r2_2_mpc_matched",
                "corridor_id": "berlin_mitte_c01",
                "sumocfg": cfg_c01,
                "controlled_edges": edges_c01,
                "strategy": st,
                "seed": sd,
                "output_dir": f"r2_2_mpc_matched/berlin_mitte_c01/{st}/seed_{sd}",
            })
    # All 13 Blind Berlin corridors x n=3 x 4 MPC arms
    for cid in sorted(blind13):
        rel, edges = cfg_rel(cid)
        for st in ("eco_mpc_kamal", "eco_mpc_kamal_sig100", "eco_mpc_kamal_green", "eco_mpc_kamal_3ch"):
            for sd in (1001, 1002, 1003):
                jobs_r22.append({
                    "job_id": f"r22_{cid}_{st}_s{sd}",
                    "panel": "r2_2_mpc_matched",
                    "corridor_id": cid,
                    "sumocfg": rel,
                    "controlled_edges": edges,
                    "strategy": st,
                    "seed": sd,
                    "output_dir": f"r2_2_mpc_matched/{cid}/{st}/seed_{sd}",
                })
    (out_dir / "jobs_r2_2_mpc_matched.json").write_text(json.dumps({"panel": "r2_2_mpc_matched", "n_jobs": len(jobs_r22), "jobs": jobs_r22}, indent=2))

    # ------------------------------------------------------------------
    # R2.3: 5-Seed Baseline-Mean-Matched Static Clones (Berlin-Mitte 14)
    # ------------------------------------------------------------------
    jobs_r23: list[dict[str, Any]] = []
    if stat5_root.exists():
        for cid in mitte_cids:
            rel, edges = cfg_rel(cid)
            tll_rel = f"04_simulation_assets/sumo/berlin_mitte_static_5seed_v5/{cid}/tll.static_matched_5seed.xml"
            if not (repo / tll_rel).exists():
                continue
            seeds = list(range(1001, 1011)) if cid == "berlin_mitte_c01" else list(range(1001, 1006))
            for st in ("no_eco", "eco_ead", "eco_2ch_pure_red", "eco_3ch_protected", "eco_glosa_opt", "eco_glosa_opt_3ch"):
                for sd in seeds:
                    jobs_r23.append({
                        "job_id": f"r23_stat5_{cid}_{st}_s{sd}",
                        "panel": "r2_3_berlin_static5_did",
                        "signal_mode": "static_matched_5seed",
                        "corridor_id": cid,
                        "sumocfg": rel,
                        "extra_additional_files": [tll_rel],
                        "controlled_edges": edges,
                        "strategy": st,
                        "seed": sd,
                        "output_dir": f"r2_3_berlin_static5_did/{cid}/{st}/seed_{sd}",
                    })
    (out_dir / "jobs_r2_3_berlin_static5_did.json").write_text(json.dumps({"panel": "r2_3_berlin_static5_did", "n_jobs": len(jobs_r23), "jobs": jobs_r23}, indent=2))

    # ------------------------------------------------------------------
    # R2.4: Complete-Boundary BEV (0-100%) + 1-Hz EPA MOVES + Bus Finished/Unfinished Delay
    # ------------------------------------------------------------------
    jobs_r24: list[dict[str, Any]] = []
    for cid, n_sd in [("berlin_mitte_c01", 10), ("berlin_mitte_c08", 5)]:
        rel, edges = cfg_rel(cid)
        for flt in ("berlin_2022_official", "berlin_2030_bev25", "berlin_2035_bev50", "bev_only"):
            for st in ("no_eco", "eco_ead", "eco_3ch_protected"):
                for sd in range(1001, 1001 + n_sd):
                    jobs_r24.append({
                        "job_id": f"r24_{cid}_{flt}_{st}_s{sd}",
                        "panel": "r2_4_bev_moves_complete",
                        "corridor_id": cid,
                        "sumocfg": rel,
                        "controlled_edges": edges,
                        "fleet_profile": flt,
                        "strategy": st,
                        "seed": sd,
                        "score_movestar": (flt == "berlin_2022_official" or flt == "bev_only"),
                        "output_dir": f"r2_4_bev_moves_complete/{cid}/{flt}/{st}/seed_{sd}",
                    })
    (out_dir / "jobs_r2_4_bev_moves_complete.json").write_text(json.dumps({"panel": "r2_4_bev_moves_complete", "n_jobs": len(jobs_r24), "jobs": jobs_r24}, indent=2))

    # ------------------------------------------------------------------
    # R2.5: Prospective Mid-Saturation Band [0.485, 0.640] (Post-Lock-3.0!)
    # ------------------------------------------------------------------
    jobs_r25: list[dict[str, Any]] = []
    for cid in mid_cids:
        rel, edges = cfg_rel(cid)
        for st in ("no_eco", "eco_ead", "eco_2ch_pure_red", "eco_3ch_pregreen_only", "eco_3ch_gapguard_only", "eco_3ch_protected"):
            for sd in range(1001, 1006):
                jobs_r25.append({
                    "job_id": f"r25_{cid}_{st}_s{sd}",
                    "panel": "r2_5_midband",
                    "corridor_id": cid,
                    "sumocfg": rel,
                    "controlled_edges": edges,
                    "strategy": st,
                    "seed": sd,
                    "output_dir": f"r2_5_midband/{cid}/{st}/seed_{sd}",
                })
    (out_dir / "jobs_r2_5_midband.json").write_text(json.dumps({"panel": "r2_5_midband", "n_jobs": len(jobs_r25), "jobs": jobs_r25}, indent=2))

    print(
        f"GENERATED MANIFESTS -> {out_dir}:\n"
        f"  R2.1 Berlin 26 core + split Ch.3 : {len(jobs_r21)} jobs\n"
        f"  R2.2 Fair Matched-Scope Eco-MPC  : {len(jobs_r22)} jobs\n"
        f"  R2.3 5-Seed Static Clone DiD     : {len(jobs_r23)} jobs\n"
        f"  R2.4 Complete BEV + 1-Hz MOVES   : {len(jobs_r24)} jobs\n"
        f"  R2.5 Prospective Mid-Band        : {len(jobs_r25)} jobs\n"
        f"  TOTAL                            : {len(jobs_r21)+len(jobs_r22)+len(jobs_r23)+len(jobs_r24)+len(jobs_r25)} jobs"
    )


if __name__ == "__main__":
    main()
