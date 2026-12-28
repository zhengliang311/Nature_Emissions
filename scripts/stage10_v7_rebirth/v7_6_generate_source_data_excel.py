#!/usr/bin/env python3
"""Stage V7-6: Automated Nature Sustainability Source Data Excel Generator.

Exports every underlying dataset behind Figures 1-5 directly from verified Stage V7-0..V7-5
JSON summaries into clean, multi-sheet `Source_Data_Fig1.xlsx` .. `Source_Data_Fig5.xlsx`
files (100% programmatic, zero manual transcription).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import Font, PatternFill


def _write_sheet(wb: openpyxl.Workbook, title: str, headers: list[str], rows: list[list[Any]]) -> None:
    ws = wb.create_sheet(title=title[:31])
    ws.append(headers)
    hdr_font = Font(bold=True, color="FFFFFF")
    hdr_fill = PatternFill(start_color="004C78", end_color="004C78", fill_type="solid")
    for cell in ws[1]:
        cell.font = hdr_font
        cell.fill = hdr_fill
    for r in rows:
        ws.append(r)


def _save_wb(wb: openpyxl.Workbook, path: Path) -> None:
    if "Sheet" in wb.sheetnames and len(wb.sheetnames) > 1:
        del wb["Sheet"]
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    print(f"WROTE {path.name} ({len(wb.sheetnames)} sheets)")


def build_all_source_data(
    v71: dict[str, Any],
    v72: dict[str, Any],
    v73: dict[str, Any],
    v75_mat: dict[str, Any],
    v75_glob: dict[str, Any],
    out_dir: Path,
) -> None:
    pa = {**((v72.get("panels") or {}).get("panelA_berlin32_fast", {})),
          **((v72.get("panels") or {}).get("panelA_berlin32_mpc", {}))}
    pb = (v72.get("panels") or {}).get("panelB_berlin_mitte_dist", {})
    pc = (v72.get("panels") or {}).get("panelC_intas_full", {})
    pd = (v72.get("panels") or {}).get("panelD_lust_full", {})
    pe1 = (v72.get("panels") or {}).get("panelE1_berlin14_static_twin", {})
    pe = (v72.get("panels") or {}).get("panelE_curves_static_bev", {})

    # --- Source Data Fig 1 ---
    wb1 = openpyxl.Workbook()
    r1d = []
    for st in ("glosa_std", "glidepath_ead", "queue_ead", "eco_mpc_opt", "eco_2ch_pure_red",
               "glosa_di", "glidepath_di", "queue_di", "eco_mpc_di"):
        for c in (pa.get(st) or {}).get("corridors", []):
            r1d.append([st, c["corridor_id"], c["n_pairs"], c["base_whole_co2_kg"],
                        c["mean_d_ctrl_co2_pct"], c["mean_d_whole_co2_pct"],
                        c["mean_d_whole_co2_kg"], c["median_d_whole_co2_kg"]])
    _write_sheet(wb1, "Fig1d_Berlin32_4Families",
                 ["strategy", "corridor_id", "n_pairs", "base_whole_co2_kg",
                  "mean_d_ctrl_co2_pct", "mean_d_whole_co2_pct", "mean_d_whole_co2_kg", "median_d_whole_co2_kg"], r1d)
    r1e = []
    for pname, pdat in (("Berlin_Mitte", pb), ("Ingolstadt_InTAS", pc), ("Luxembourg_LuST", pd)):
        for st, sr in sorted(pdat.items()):
            for c in sr.get("corridors", []):
                r1e.append([pname, c["corridor_id"], st, c["n_pairs"], c["mean_d_whole_co2_kg"],
                            c["mean_d_whole_co2_pct"], c["mean_d_nox_pct"], c["mean_d_pm25_pct"],
                            c["mean_d_bus_timeloss_s"], c["mean_d_max_halting"]])
    _write_sheet(wb1, "Fig1e_3Cities_MultiPollutant",
                 ["city", "scenario_id", "strategy", "n_pairs", "mean_d_whole_co2_kg",
                  "mean_d_whole_co2_pct", "mean_d_nox_pct", "mean_d_pm25_pct",
                  "mean_d_bus_timeloss_s", "mean_d_max_halting"], r1e)
    _save_wb(wb1, out_dir / "Source_Data_Fig1.xlsx")

    # --- Source Data Fig 2 ---
    wb2 = openpyxl.Workbook()
    r2a = []
    for st in ("glosa_std", "glidepath_ead", "queue_ead", "eco_mpc_opt", "glosa_di", "glidepath_di", "queue_di", "eco_mpc_di"):
        for c in (pa.get(st) or {}).get("corridors", []):
            r2a.append([st, c["corridor_id"], c.get("mean_d_qx_exits"), c.get("mean_d_gapout_frac"),
                        c.get("mean_d_green_dur_s"), c["mean_d_whole_co2_kg"], c["mean_d_whole_co2_pct"]])
    _write_sheet(wb2, "Fig2a_Detector_Telemetry",
                 ["strategy", "corridor_id", "mean_d_qx_exits", "mean_d_gapout_frac",
                  "mean_d_green_dur_s", "mean_d_whole_co2_kg", "mean_d_whole_co2_pct"], r2a)
    r2b = []
    for st, sr in sorted(pe1.items()):
        for c in sr.get("corridors", []):
            r2b.append(["Berlin14_Static_Twin", st, c["corridor_id"], c["mean_d_whole_co2_kg"], c["mean_d_whole_co2_pct"]])
    _write_sheet(wb2, "Fig2b_Static_Twin_DiD",
                 ["panel", "strategy", "corridor_id", "mean_d_whole_co2_kg", "mean_d_whole_co2_pct"], r2b)
    r2c = [[k, v["n"], v["mean_d_whole_kg"], v["mean_d_whole_pct"], v["mean_d_halt"]]
           for k, v in sorted((pe.get("E2_penetration") or {}).items())]
    _write_sheet(wb2, "Fig2c_Penetration_Curve",
                 ["key", "n_seeds", "mean_d_whole_kg", "mean_d_whole_pct", "mean_d_halt"], r2c)
    r2d = [[k, v["n"], v["mean_d_whole_kg"], v["mean_d_whole_pct"], v["mean_d_halt"]]
           for k, v in sorted((pe.get("E3_human_compliance") or {}).items())]
    _write_sheet(wb2, "Fig2d_Human_Compliance",
                 ["key", "n_seeds", "mean_d_whole_kg", "mean_d_whole_pct", "mean_d_halt"], r2d)
    _save_wb(wb2, out_dir / "Source_Data_Fig2.xlsx")

    # --- Source Data Fig 3 ---
    wb3 = openpyxl.Workbook()
    r3a = []
    for split_k in ("berlin_dev_fit", "berlin_blind_holdout", "crosscity_zero_shot_from_berlin32"):
        sp = v73.get(split_k) or {}
        for r in sp.get("corridors", []):
            r3a.append([split_k, r["corridor_id"], r["Pi_eco"], r["Psi_topo"], r["M_cap"],
                        r["Phi_spill"], r["Gamma_act"], r["SNE"], r["actual_delta_co2_pct"],
                        r["pred_v7_delta_co2_pct"], r["pred_rho_delta_co2_pct"], r["backfire_label"]])
    _write_sheet(wb3, "Fig3ab_PhaseDiagram_Preds",
                 ["split", "corridor_id", "Pi_eco", "Psi_topo", "M_cap", "Phi_spill", "Gamma_act",
                  "SNE", "actual_delta_co2_pct", "pred_v7_delta_co2_pct", "pred_rho_delta_co2_pct", "backfire_label"], r3a)
    r3c = [[ch, v["shapley_mae_gain_pctpt"], v["normalized_share_pct"]]
           for ch, v in (v73.get("shapley_attribution_berlin_holdout") or {}).items()]
    _write_sheet(wb3, "Fig3c_Shapley_Attribution",
                 ["channel", "shapley_mae_gain_pctpt", "normalized_share_pct"], r3c)
    r3d = []
    for split_k in ("berlin_dev_fit", "berlin_blind_holdout", "crosscity_zero_shot_from_dev", "crosscity_zero_shot_from_berlin32"):
        sp = v73.get(split_k) or {}
        if sp:
            r3d.append([split_k, sp["n_corridors"], sp["n_backfire"], sp["mae_zero_pctpt"],
                        sp["mae_scalar_rho0_pctpt"], sp["mae_v7_physics_pctpt"],
                        sp["auroc_scalar_rho0"], sp["auroc_v7_physics"], sp["spearman_r"], sp["spearman_p"]])
    _write_sheet(wb3, "Fig3d_Benchmark_Metrics",
                 ["split", "n_corridors", "n_backfire", "mae_zero", "mae_scalar_Mcap", "mae_criticality_law",
                  "auroc_scalar_Mcap", "auroc_criticality_law", "spearman_r", "spearman_p"], r3d)
    _save_wb(wb3, out_dir / "Source_Data_Fig3.xlsx")

    # --- Source Data Fig 4 ---
    wb4 = openpyxl.Workbook()
    r4a = []
    for bench_k in ("isolated_18offset", "actuated_platoon_780vph", "actuated_platoon_1050vph"):
        bd = v71.get(bench_k) or {}
        for st, sv in bd.items():
            r4a.append([bench_k, st, sv.get("co2_red_stop_iz400_pct", sv.get("co2_pct_vs_no_eco")),
                        sv.get("total_co2_kg", sv.get("co2_all18_mean_g")), sv.get("collisions", 0)])
    _write_sheet(wb4, "Fig4a_Gate_V7_1_Certification",
                 ["benchmark", "strategy", "delta_co2_pct", "co2_value", "collisions"], r4a)
    r4b = []
    for st in ("glosa_std", "glidepath_ead", "queue_ead", "eco_mpc_opt", "eco_2ch_pure_red",
               "glosa_di", "glidepath_di", "queue_di", "eco_mpc_di"):
        sr = pa.get(st) or {}
        if sr:
            r4b.append([st, sr["n_corridors"], sr["equal_weight_mean_d_co2_kg"],
                        sr["equal_weight_ci95_d_co2_kg"][0], sr["equal_weight_ci95_d_co2_kg"][1],
                        sr["median_corridor_d_co2_kg"], sr["n_corridors_net_saving"],
                        sr["n_corridors_backfire_gt150kg"], sr["max_corridor_penalty_kg"], sr["wilcoxon_p_vs_zero"]])
    _write_sheet(wb4, "Fig4bd_Berlin32_Summary",
                 ["strategy", "n_corridors", "eq_mean_kg", "ci95_lo_kg", "ci95_hi_kg",
                  "median_corridor_kg", "n_saving", "n_gt150kg", "max_penalty_kg", "wilcoxon_p"], r4b)
    _save_wb(wb4, out_dir / "Source_Data_Fig4.xlsx")

    # --- Source Data Fig 5 ---
    wb5 = openpyxl.Workbook()
    r5a = []
    for beh in ("F", "R", "A"):
        bres = (v75_mat.get("results") or {}).get(beh) or {}
        base_id = bres.get("no_eco_tvn_id1") or {}
        for st in ("glosa_std", "glidepath_ead", "queue_ead", "glosa_di", "glidepath_di", "queue_di"):
            srec = (bres.get("strategies") or {}).get(st)
            if not srec:
                continue
            pk_mac = float((srec.get("link_delta_map_summary") or {}).get("total_delta_peak_co2_kg", 0.0)) / 1000.0
            pk_mic = float(srec.get("micro_peak_residual_t", 0.0))
            r5a.append([beh, st, round(float(base_id.get("E_peak_kg", 0.0)) / 1000.0, 3),
                        srec.get("strict_fp_converged"), srec.get("final_raw_fp_residual"),
                        srec.get("outer_iters"), round(pk_mac, 4), round(pk_mic, 4), round(pk_mac + pk_mic, 4),
                        srec.get("delta_day_pt_macro_vs_no_eco_t"), srec.get("delta_day_pt_coupled_vs_no_eco_t"),
                        srec.get("delta_car_legs_vs_tvn_id1", 0), srec.get("delta_pt_legs_vs_tvn_id1", 0)])
    _write_sheet(wb5, "Fig5a_OpenBerlin_MATSim_FRA",
                 ["behavior", "strategy", "tvn_id1_base_peak_t_h", "strict_fp_converged", "raw_fp_residual", "outer_iters",
                  "peak_macro_delta_t_h", "peak_micro_residual_t_h", "peak_coupled_delta_t_h",
                  "day_pt_macro_delta_t", "day_pt_coupled_delta_t", "delta_car_legs", "delta_pt_legs"], r5a)
    r5b = []
    for cname, cdat in sorted(((v75_glob.get("empirical_exposure") or {}).get("empirical_loop_cities") or {}).items()):
        r5b.append([cname, cdat.get("n_detectors"), cdat.get("m_cap_median", cdat.get("occ_median_pct")),
                    cdat.get("frac_critical_ge_0p75", cdat.get("frac_congested_occ_ge_15pct")),
                    cdat.get("frac_high_risk_ge_0p85", cdat.get("frac_severe_occ_ge_25pct"))])
    _write_sheet(wb5, "Fig5b_Empirical_Loop_Exposure",
                 ["city", "n_detectors", "median_metric", "frac_critical", "frac_high_risk"], r5b)
    r5c_bm = []
    e4 = (pe.get("E4_bev_electrification") or {})
    for ckey in ("berlin_mitte_full", "intas_full", "lust_actuated_full"):
        for yr, fp in ((2030, "berlin_2030_bev25"), (2035, "berlin_2035_bev50"), (2040, "berlin_2040_bev75"), (2050, "bev_only")):
            for st in ("glosa_std", "glidepath_ead", "glosa_di", "glidepath_di"):
                rec = e4.get(f"{ckey}::{fp}::{st}")
                if rec:
                    r5c_bm.append([ckey, yr, fp, st, rec["n"], rec["mean_d_whole_co2_pct"], rec["mean_d_elec_pct"],
                                   rec["mean_d_nox_pct"], rec["mean_d_pm25_pct"]])
    _write_sheet(wb5, "Fig5c_3City_BEV_Exact",
                 ["city", "year", "fleet_profile", "strategy", "n_seeds", "mean_d_co2_pct",
                  "mean_d_elec_pct", "mean_d_nox_pct", "mean_d_pm25_pct"], r5c_bm)
    r5c = []
    for st, rows in sorted(((v75_glob.get("electrification_2025_2050") or {}).get("pathways_2025_2050") or {}).items()):
        for r in rows:
            r5c.append([st, r["year"], r["bev_share"], r["n_city_samples"],
                        r["tailpipe_co2_pct"]["median"], r["tailpipe_co2_pct"]["p05"], r["tailpipe_co2_pct"]["p95"],
                        r["ev_energy_pct"]["median"], r["ev_energy_pct"]["p05"], r["ev_energy_pct"]["p95"],
                        r["nox_pct"]["median"], r["pm25_pct"]["median"]])
    _write_sheet(wb5, "Fig5c_3City_BEV_MC",
                 ["strategy", "year", "bev_share", "n_samples",
                  "co2_med_pct", "co2_p05_pct", "co2_p95_pct",
                  "ev_kwh_med_pct", "ev_kwh_p05_pct", "ev_kwh_p95_pct", "nox_med_pct", "pm25_med_pct"], r5c)
    _save_wb(wb5, out_dir / "Source_Data_Fig5.xlsx")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--v71-json", required=True)
    ap.add_argument("--v72-json", required=True)
    ap.add_argument("--v73-json", required=True)
    ap.add_argument("--v75-matsim-json", required=True)
    ap.add_argument("--v75-global-json", required=True)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()
    build_all_source_data(
        json.loads(Path(args.v71_json).read_text(encoding="utf-8")),
        json.loads(Path(args.v72_json).read_text(encoding="utf-8")),
        json.loads(Path(args.v73_json).read_text(encoding="utf-8")),
        json.loads(Path(args.v75_matsim_json).read_text(encoding="utf-8")),
        json.loads(Path(args.v75_global_json).read_text(encoding="utf-8")),
        Path(args.out_dir),
    )


if __name__ == "__main__":
    main()
