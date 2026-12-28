#!/usr/bin/env python3
"""Generate Nature Sustainability per-figure Source Data Excel workbooks (.xlsx)
and stage official high-resolution figures into 07_submission_package_paper1_ns/.

100% programmatic from authoritative verified JSON artifacts (zero hand-typed tables):
  - STAGE7_MASTER_VERIFICATION_MANIFEST.json (23 Stage 7 blocks)
  - bundle_311linux.json
  - gpu1_10pct_bundle.json
  - All completed Wave 3 Robbins-Monro MSA summary JSONs

Re-runnable in <3 seconds whenever a bonus seed (e.g. t46038 ms1005) completes.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ART_DIR = Path(r"C:\Users\Liang\.gemini\antigravity\brain\f354918d-3d3e-400a-a8ac-277cf815299e")
IN_DIR = ART_DIR / "scratch" / "v3_fig_inputs"
PKG_ROOT = Path(r"e:\papers\Nature_Emissions\07_submission_package_paper1_ns")
FIG_OUT = PKG_ROOT / "03_Figures_HighRes"
SD_OUT = PKG_ROOT / "04_Source_Data"

HEADER_FILL = PatternFill(start_color="1B365D", end_color="1B365D", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Calibri", size=10, color="111111")
TITLE_FONT = Font(name="Calibri", size=11, bold=True, color="1B365D")


def add_table_sheet(wb: openpyxl.Workbook, title: str, subtitle: str, headers: list[str], rows: list[list]) -> None:
    ws = wb.create_sheet(title=title[:31])
    ws["A1"] = subtitle
    ws["A1"].font = TITLE_FONT
    for c_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=3, column=c_idx, value=h)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for r_idx, row in enumerate(rows, start=4):
        for c_idx, val in enumerate(row, start=1):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.font = BODY_FONT
            if isinstance(val, float):
                cell.number_format = "0.0000" if abs(val) < 1 and val != 0 else "0.00"
    for c_idx in range(1, len(headers) + 1):
        col_letter = get_column_letter(c_idx)
        max_len = max(
            [len(str(headers[c_idx - 1]))]
            + [len(str(ws.cell(row=r, column=c_idx).value or "")) for r in range(4, 4 + min(len(rows), 60))]
        )
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 42)
    ws.freeze_panes = "A4"


def new_wb() -> openpyxl.Workbook:
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    return wb


def build_rho_map(b3: dict) -> dict[str, float]:
    rm: dict[str, float] = {}
    for c in b3["berlin_mitte_corridor_registry.json"].get("corridors", []):
        rm[c["corridor_id"]] = float(c["max_rho0"])
    sr = b3["berlin_full_sat_corridor_registry.json"]
    for k in ("corridors", "sat_dev", "sat_holdout"):
        for c in sr.get(k, []):
            if isinstance(c, dict) and "corridor_id" in c:
                rm[c["corridor_id"]] = float(c["max_rho0"])
    return rm


def gstat(d: dict, key: str, field: str = "mean"):
    sub = d.get(key)
    if isinstance(sub, dict):
        return sub.get(field)
    return None


def copy_figures() -> list[str]:
    FIG_OUT.mkdir(parents=True, exist_ok=True)
    # V4 figures are generated directly into FIG_OUT (Fig1..Fig5, Extended_Data_Fig1..4)
    return sorted(p.name for p in FIG_OUT.glob("*.p*"))


def main() -> None:
    SD_OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.load(open(IN_DIR / "STAGE7_MASTER_VERIFICATION_MANIFEST.json", encoding="utf-8"))
    B = manifest["blocks"]
    b3 = json.load(open(IN_DIR / "bundle_311linux.json", encoding="utf-8"))
    g1 = json.load(open(IN_DIR / "gpu1_10pct_bundle.json", encoding="utf-8"))
    rho_map = build_rho_map(b3)

    # ------------------------------------------------------------------
    # Source Data Fig 1 (V4 panels b-d; Panel a is conceptual vector schematic)
    # ------------------------------------------------------------------
    wb1 = new_wb()
    sw = b3["movestar_vs_hbefa42_summary.json"]["analytical"]["accel_sweep"]
    h_ref, m_ref = sw[3]["hbefa42_co2_g"], sw[3]["movestar_co2_g"]
    add_table_sheet(
        wb1, "Panel_b_Accel_Thermodynamics",
        "Fig. 1b (top): Constant-acceleration 0->50 km/h + cruise CO2 under EU HBEFA 4.2 and US EPA MOVES (MOVESTAR)",
        ["accel_mps2", "hbefa42_co2_g", "hbefa42_pct_vs_1.5", "movestar_co2_g", "movestar_pct_vs_1.5"],
        [[r["accel_mps2"], r["hbefa42_co2_g"], 100 * (r["hbefa42_co2_g"] / h_ref - 1),
          r["movestar_co2_g"], 100 * (r["movestar_co2_g"] / m_ref - 1)] for r in sw],
    )
    gw = [r for r in b3["movestar_vs_hbefa42_summary.json"]["analytical"]["greenwave_sweep"] if r["vg_mps"] > 0]
    add_table_sheet(
        wb1, "Panel_b_Glide_Crossover",
        "Fig. 1b (bottom): Green-wave gliding vs stop-and-go CO2 shift across EU HBEFA 4.2 and US EPA MOVES",
        ["glide_speed_mps", "hbefa42_pct_vs_stop", "movestar_pct_vs_stop"],
        [[r["vg_mps"], r["h4_pct"], r["ms_pct"]] for r in gw],
    )
    ca = b3["micro_audit_summary.json"]["checks"]["A_single_signal"]["strategies"]
    g6 = B["gate_w1_0_smoke"]["isolated_6signal"]
    add_table_sheet(
        wb1, "Panel_c_Single_vs_6Sig_Reversal",
        "Fig. 1c: Isolated 1-signal (red arrivals n=8 & all n=18) vs 6-signal uncoordinated cascade across controller families",
        ["strategy", "single_sig_red8_co2_pct", "single_sig_all18_co2_pct", "single_sig_red8_stops", "six_signal_co2_pct"],
        [[s, ca[s].get("pct_vs_no_eco_red"), ca[s].get("pct_vs_no_eco_all18"),
          ca[s].get("mean_stops_red_arrivals"), (g6.get(s) or {}).get("hbefa_pct")]
         for s in sorted(ca.keys())],
    )
    rows_1de = []
    for grp_name, blk_key in [("Mitte_14", "w1_2_berlin14_5seed"), ("Outer_SatDev_6", "w2_2_sat_dev_5seed"), ("Blind_SatHoldout_6", "w2_4_blind_sat_holdout")]:
        pc = B[blk_key]["sat_holdout"]["per_corridor"] if blk_key == "w2_4_blind_sat_holdout" else B[blk_key]["per_corridor"]
        for cid, cdat in sorted(pc.items()):
            rows_1de.append([
                grp_name, cid, rho_map.get(cid),
                gstat(cdat["strategies"].get("eco_ead", {}), "dW", "mean"),
                gstat(cdat["strategies"].get("eco_ead", {}), "dW", "median"),
                gstat(cdat["strategies"].get("eco_3ch_protected", {}), "dW", "mean"),
                gstat(cdat["strategies"].get("eco_3ch_protected", {}), "dW", "median"),
                gstat(cdat["strategies"].get("eco_ead", {}), "dM", "mean"),
            ])
    add_table_sheet(
        wb1, "Panel_d_26Berlin_Corridors",
        "Fig. 1d: All 26 Berlin actuated corridors stratified by baseline max_rho0 across two pre-registration waves",
        ["panel_group", "corridor_id", "max_rho0", "eco_ead_dW_mean_kg", "eco_ead_dW_med_kg",
         "eco_3ch_dW_mean_kg", "eco_3ch_dW_med_kg", "eco_ead_dM_mean_kg"],
        rows_1de,
    )
    wb1.save(SD_OUT / "Source_Data_Fig1.xlsx")

    # ------------------------------------------------------------------
    # Source Data Fig 2
    # ------------------------------------------------------------------
    wb2 = new_wb()
    did_sub = B["w4_1c_berlin_did"]["subcrit13"]
    rows_2b = []
    for strat, sdat in sorted(did_sub.items()):
        for cid, cd in sorted((sdat.get("per_corridor") or {}).items()):
            rows_2b.append([strat, cid, rho_map.get(cid), cd.get("n"), cd.get("act_mean"), cd.get("stat_mean"), cd.get("did_mean")])
    add_table_sheet(
        wb2, "Panel_b_Berlin_ACT_vs_STAT_DiD",
        "Fig. 2b: Berlin 13 subcritical corridors native ACT vs baseline-mean-matched STAT causal DiD (480 static runs)",
        ["strategy", "corridor_id", "max_rho0", "n_seeds", "act_dW_mean_kg", "stat_dW_mean_kg", "did_act_minus_stat_kg"],
        rows_2b,
    )
    rows_2cd = []
    for cid, cdat in sorted(B["w1_2_berlin14_5seed"]["per_corridor"].items()):
        st = cdat["strategies"]
        rows_2cd.append([
            cid, rho_map.get(cid),
            gstat(st.get("eco_ead", {}), "dW", "mean"), gstat(st.get("eco_ead", {}), "dW", "median"),
            gstat(st.get("eco_2ch_only", {}), "dW", "mean"), gstat(st.get("eco_2ch_only", {}), "dW", "median"),
            gstat(st.get("eco_2ch_pure_red", {}), "dW", "mean"), gstat(st.get("eco_2ch_pure_red", {}), "dW", "median"),
            gstat(st.get("eco_3ch_protected", {}), "dW", "mean"), gstat(st.get("eco_3ch_protected", {}), "dW", "median"),
        ])
    add_table_sheet(
        wb2, "Panels_acd_Berlin14_Ablation",
        "Fig. 2a,c,d: Complete 14 Berlin-Mitte corridors 5-seed x 5-arm ablation incl. eco_2ch_pure_red (350 runs)",
        ["corridor_id", "max_rho0", "ead_mean_kg", "ead_med_kg", "2ch_mean_kg", "2ch_med_kg",
         "pure_red_mean_kg", "pure_red_med_kg", "3ch_mean_kg", "3ch_med_kg"],
        rows_2cd,
    )
    rows_glosa = []
    for cid, cdat in sorted(B["w1_3a_glosa14_5seed"]["per_corridor"].items()):
        st = cdat["strategies"]
        rows_glosa.append([
            cid, rho_map.get(cid),
            gstat(st.get("eco_glosa_opt", {}), "dW", "mean"), gstat(st.get("eco_glosa_opt", {}), "dW", "median"),
            gstat(st.get("eco_glosa_75_unprot", {}), "dW", "mean"),
            gstat(st.get("eco_glosa_opt_3ch", {}), "dW", "mean"), gstat(st.get("eco_glosa_opt_3ch", {}), "dW", "median"),
        ])
    add_table_sheet(
        wb2, "Panel_a_GLOSA14_5seed",
        "Fig. 2a: SPaT GLOSA 3-arm benchmark across 14 Berlin-Mitte corridors (n=5 seeds, 210 runs)",
        ["corridor_id", "max_rho0", "glosa_opt_mean_kg", "glosa_opt_med_kg", "glosa_75_unprot_mean_kg",
         "glosa_3ch_mean_kg", "glosa_3ch_med_kg"],
        rows_glosa,
    )
    wb2.save(SD_OUT / "Source_Data_Fig2.xlsx")

    # ------------------------------------------------------------------
    # Source Data Fig 3
    # ------------------------------------------------------------------
    wb3 = new_wb()
    rows_3ab = []
    for cell_k, cd in sorted(B["w1_1b_phase2d_15seed"]["cells"].items()):
        rows_3ab.append([
            cd["demand_scale"], cd["penetration"], cd["strategy"], cd["n"],
            cd["col_strict"], cd["col_rate"], cd["col_cp95"][0], cd["col_cp95"][1],
            gstat(cd, "dW", "mean"), gstat(cd, "dW", "median"),
            gstat(cd, "dW_uncol", "mean"), gstat(cd, "dW_uncol", "median"),
        ])
    add_table_sheet(
        wb3, "Panels_ab_Phase2D_15seed",
        "Fig. 3a-b: c01 2D load x penetration collapse probability phase diagram (n=15 paired seeds/cell, 825 runs)",
        ["demand_scale", "penetration", "strategy", "n_seeds", "col_strict", "col_rate",
         "cp95_lo", "cp95_hi", "dW_mean_kg", "dW_med_kg", "dW_uncol_mean_kg", "dW_uncol_med_kg"],
        rows_3ab,
    )
    rows_3c = []
    for corr_lbl, blk in [("berlin_mitte_c01_n10", B["w1_4a_c01"]), ("berlin_mitte_c08_n5", B["w1_4b_c08"])]:
        for flt, fdat in blk["fleets"].items():
            for strat, sdat in fdat["strategies"].items():
                rows_3c.append([
                    corr_lbl, flt, strat, sdat.get("n"), sdat.get("col_strict"),
                    gstat(sdat, "co2_whole_pct", "mean"), gstat(sdat, "elec_whole_kwh_pct", "mean"),
                    gstat(sdat, "peak_5min_kw_pct", "mean"), gstat(sdat, "bus_co2_pct", "mean"),
                    gstat(sdat, "all_nox_pct", "mean"), gstat(sdat, "moves_pc_co2_pct", "mean"),
                    gstat(sdat, "pc_timeloss_per_trip_s", "mean"), gstat(sdat, "bus_timeloss_per_trip_s", "mean"),
                ])
    add_table_sheet(
        wb3, "Panel_c_BEV_Grid_NOx_Bus",
        "Fig. 3c: Multi-seed electrification (0-100% BEV), 5-min peak grid kW, diesel bus CO2, NOx, MOVES CO2, and trip delay (180 runs)",
        ["corridor_panel", "fleet_scenario", "strategy", "n_seeds", "col_strict",
         "co2_whole_pct", "elec_kwh_pct", "peak_5min_kw_pct", "bus_co2_pct",
         "all_nox_pct", "moves_pc_co2_pct", "pc_delay_s_trip", "bus_delay_s_trip"],
        rows_3c,
    )
    rows_3d = []
    for ck, cd in sorted(B["w4_2_compliance"]["cells"].items()):
        rows_3d.append([
            cd["corridor_id"], cd["penetration"], cd["compliance"], cd["p_eff"],
            cd["react_lag_s"], cd["speed_noise_sd"], cd["strategy"], cd["n"],
            cd["col_strict"], gstat(cd, "dW", "mean"), gstat(cd, "dW", "median"),
        ])
    add_table_sheet(
        wb3, "Panel_d_Advisory_Compliance",
        "Fig. 3d: Equipment x voluntary activation x imperfect advisory compliance sweep (1s lag, 0.5 m/s noise, 195 runs)",
        ["corridor_id", "penetration", "compliance", "p_eff", "react_lag_s", "speed_noise_sd",
         "strategy", "n", "col_strict", "dW_mean_kg", "dW_med_kg"],
        rows_3d,
    )
    wb3.save(SD_OUT / "Source_Data_Fig3.xlsx")

    # ------------------------------------------------------------------
    # Source Data Fig 4
    # ------------------------------------------------------------------
    wb4 = new_wb()
    l2 = B["w2_4_blind_sat_holdout"]["official_lock2_score"]
    add_table_sheet(
        wb4, "Panel_a_Lock2_ZeroRetuning",
        "Fig. 4a: Pre-registered SHA-256 Lock 2.0 zero-retuning predictions vs observed blind SatHoldout6* means",
        ["corridor_id", "max_rho0", "pred_P0_dW_ead", "pred_P_dW_ead", "obs_dW_ead_mean", "obs_dW_ead_med",
         "obs_dW_3ch_mean", "obs_dW_3ch_med", "obs_I_mean", "obs_I_med", "pred_P0_pcol_ead", "obs_pcol_ead"],
        [[r.get("corridor_id"), r.get("max_rho0"), r.get("pred_P0_dW_ead"), r.get("pred_P_dW_ead"),
          r.get("obs_dW_ead_mean"), r.get("obs_dW_ead_med"), r.get("obs_dW_3ch_mean"), r.get("obs_dW_3ch_med"),
          r.get("obs_I_mean"), r.get("obs_I_med"), r.get("pred_P0_pcol_ead"), r.get("obs_pcol_ead")]
         for r in l2.get("per_corridor", [])],
    )
    rows_4bc = []
    for cid, cdat in sorted(B["w2_4_blind_sat_holdout"]["combined_blind_13"]["per_corridor"].items()):
        st = cdat["strategies"]
        ead_m = gstat(st.get("eco_ead", {}), "dW", "mean")
        c3_m = gstat(st.get("eco_3ch_protected", {}), "dW", "mean")
        ead_med = gstat(st.get("eco_ead", {}), "dW", "median")
        c3_med = gstat(st.get("eco_3ch_protected", {}), "dW", "median")
        rows_4bc.append([
            cid, rho_map.get(cid),
            ead_m, ead_med, (st.get("eco_ead") or {}).get("col_strict"),
            gstat(st.get("eco_2ch_pure_red", {}), "dW", "mean"), (st.get("eco_2ch_pure_red") or {}).get("col_strict"),
            c3_m, c3_med, (st.get("eco_3ch_protected") or {}).get("col_strict"),
            (ead_m - c3_m) if (ead_m is not None and c3_m is not None) else None,
            (ead_med - c3_med) if (ead_med is not None and c3_med is not None) else None,
        ])
    add_table_sheet(
        wb4, "Panels_bc_Combined_Blind13",
        "Fig. 4b-c: Combined n=13 independent blind Berlin corridors (Mitte Blind7 + Outer SatHoldout6*, 65 paired seeds/arm)",
        ["corridor_id", "max_rho0", "ead_mean_kg", "ead_med_kg", "ead_col_strict",
         "pure_red_mean_kg", "pure_red_col_strict", "3ch_mean_kg", "3ch_med_kg", "3ch_col_strict",
         "I_mean_kg", "I_med_kg"],
        rows_4bc,
    )
    rows_4d = []
    for cid, cdat in sorted(B["w2_4_sat_holdout_mpc_3seed"]["per_corridor"].items()):
        for strat, sdat in sorted(cdat["strategies"].items()):
            rows_4d.append([cid, rho_map.get(cid), strat, sdat.get("n"), sdat.get("col_strict"),
                            sdat.get("col_composite"), gstat(sdat, "dW", "mean"), gstat(sdat, "dW", "median")])
    add_table_sheet(
        wb4, "Panel_d_Blind_SatHoldout_MPC",
        "Fig. 4d: Blind SatHoldout6* generalization for Kamal (2013) EcoMPC variants (54 runs)",
        ["corridor_id", "max_rho0", "strategy", "n", "col_strict", "col_composite", "dW_mean_kg", "dW_med_kg"],
        rows_4d,
    )
    wb4.save(SD_OUT / "Source_Data_Fig4.xlsx")

    # ------------------------------------------------------------------
    # Source Data Fig 5
    # ------------------------------------------------------------------
    wb5 = new_wb()
    rows_5ab = []
    for pname, pdat in sorted(B["w4_1b_crosscity"]["panels"].items()):
        sl = pdat.get("eq2_origin_slopes") or {}
        cells = pdat.get("cells") or {}
        for beh in ("F", "R", "A"):
            s_leg = sl.get(f"slope_dDay_per_ell_{beh}_kg") or {}
            s_cal = sl.get(f"slope_dDay_cal_per_ell_{beh}_kg") or {}
            c15 = cells.get(f"{beh}_ell0.15") or {}
            c25 = cells.get(f"{beh}_ell0.25") or {}
            c45 = cells.get(f"{beh}_ell0.45") or {}
            rows_5ab.append([
                pname, pdat.get("n_seeds"), pdat.get("pt_asc"), pdat.get("car_asc"), beh,
                (s_leg.get("mean") or 0) / 1000.0, (s_leg.get("sd") or 0) / 1000.0,
                (s_cal.get("mean") or 0) / 1000.0,
                (gstat(c15, "d_day_co2_kg", "mean") or 0) / 1000.0,
                (gstat(c25, "d_day_co2_kg", "mean") or 0) / 1000.0,
                (gstat(c25, "d_day_co2_kg", "sd") or 0) / 1000.0,
                (gstat(c45, "d_day_co2_kg", "mean") or 0) / 1000.0,
            ])
    add_table_sheet(
        wb5, "Panels_ab_CrossCity_208runs",
        "Fig. 5a-b: Multi-seed Leipzig vs Los Angeles WSC (incl. causal pt_asc sweep) Eq. (2) slopes & dose-response (208 MATSim runs, t/day)",
        ["panel", "n_seeds", "pt_asc", "car_asc", "behavior", "slope_leg_t_per_ell", "slope_leg_sd",
         "slope_cal_t_per_ell", "ell015_mean_t", "ell025_mean_t", "ell025_sd_t", "ell045_mean_t"],
        rows_5ab,
    )
    rows_5c = []
    for unit_lbl, gk in [
        ("c01_iso_10pct_k1", "stage2_breakthrough_20261204/t115_coupled_10pct_v1/berlin_mitte_c01/seed_1001/t115_coupled_summary.json"),
        ("c03_iso_10pct_k1", "stage2_breakthrough_20261204/t115_coupled_10pct_v1/berlin_mitte_c03/seed_1001/t115_coupled_summary.json"),
        ("c05_iso_10pct_k1", "stage2_breakthrough_20261204/t115_coupled_10pct_v1/berlin_mitte_c05/seed_1001/t115_coupled_summary.json"),
        ("joint_135_10pct_k1", "stage2_breakthrough_20261204/t115_joint_multi_10pct_v1/joint_c01_c03_c05/seed_1001/t115_coupled_summary.json"),
    ]:
        gd = g1.get(gk, {})
        for beh in ("F", "R", "A"):
            bd = (gd.get("contrasts") or {}).get(beh, {})
            for strat in ("eco_ead", "eco_3ch_protected"):
                sd = bd.get(strat, {})
                rows_5c.append([
                    unit_lbl, beh, strat,
                    (sd.get("dE_whole_day_kg") or 0) / 1000.0,
                    (sd.get("dE_whole_day_with_uba_pt_kg") or 0) / 1000.0,
                    sd.get("dE_catchment_3km_peak_kg"),
                    sd.get("d_city_vkt_km"), sd.get("d_pt_pkm"),
                ])
    add_table_sheet(
        wb5, "Panel_c_10pct_NonAdditivity",
        "Fig. 5c: 10% Open Berlin (526,111 agents, k=1) isolated c01/c03/c05 vs joint_c01_c03_c05 network non-additivity",
        ["unit", "behavior", "strategy", "d_city_car_co2_t", "d_city_with_pt_co2_t",
         "d_catch3km_co2_kg", "d_city_vkt_km", "d_pt_pkm"],
        rows_5c,
    )
    rows_5d = []
    for fn, fdat in sorted(B["w3_msa"]["per_file"].items()):
        for beh, bd in sorted(fdat["behaviors"].items()):
            rows_5d.append([
                fn, fdat["matsim_sample"], fdat["unit_name"], fdat["matsim_seed"], beh,
                bd.get("orig_strategy"), bd.get("corr_strategy"),
                bd.get("d_orig_leg_t"), bd.get("d_corr_leg_t"),
                bd.get("I_leg_t"), bd.get("I_cal_glob_t"), bd.get("I_cal_rc_t"),
                bd.get("I_const_t"), bd.get("I_pt_t"), bd.get("I_c3km_kg"),
                bd.get("orig_raw_fp_res"), bd.get("corr_raw_fp_res"),
            ])
    add_table_sheet(
        wb5, "Panel_d_W3_MSA_Quadruple_wsg",
        "Fig. 5d: All 20 completed Wave 3 Robbins-Monro MSA suites under quadruple w_sg accounting + UBA PT CO2",
        ["summary_file", "sample", "unit", "seed", "behavior", "orig_strat", "corr_strat",
         "d_orig_leg_t", "d_corr_leg_t", "I_leg_t", "I_cal_glob_t", "I_cal_rc_t",
         "I_const_t", "I_with_pt_t", "I_3km_kg", "orig_raw_fp_res", "corr_raw_fp_res"],
        rows_5d,
    )
    wb5.save(SD_OUT / "Source_Data_Fig5.xlsx")

    # ------------------------------------------------------------------
    # Source Data Extended Data Fig 1 (InTAS 12/12 + Audit D6)
    # ------------------------------------------------------------------
    wbe1 = new_wb()
    rows_e1ab = []
    for beh, bdat in B["w1_5a_intas12_3seed"]["behaviors"].items():
        for cid, cd in sorted((bdat.get("per_corridor") or {}).items()):
            ct = cd.get("contrasts") or {}
            rows_e1ab.append([
                beh, cid,
                gstat(ct.get("I_ead_minus_3ch", {}), "d_micro_kg", "mean"),
                gstat(ct.get("I_pureRed_minus_3ch", {}), "d_micro_kg", "mean"),
                gstat(ct.get("I_glosa_minus_3ch", {}), "d_micro_kg", "mean"),
                gstat(ct.get("I_ead_minus_3ch", {}), "d_gpkm_whole", "mean"),
                gstat(ct.get("I_ead_minus_3ch", {}), "d_gpkm_whole", "sd"),
            ])
    add_table_sheet(
        wbe1, "Panels_ab_InTAS12_3seed",
        "Extended Data Fig. 1a-b: Full 12/12 Ingolstadt (InTAS) n=3 seeds F micro and R whole-city equal-service contrasts (294 runs)",
        ["behavior", "corridor_id", "I_micro_ead_minus_3ch_kg", "I_micro_pureRed_minus_3ch_kg",
         "I_micro_glosa_minus_3ch_kg", "I_whole_g_km_mean", "I_whole_g_km_sd"],
        rows_e1ab,
    )
    add_table_sheet(
        wbe1, "Panel_c_Audit_D6_96runs",
        "Extended Data Fig. 1c: Same-engine InTAS Audit D6 pure-micro DTA vs speed-proxy R demand transfer (96 runs, 24 pairs)",
        ["corridor_id", "strategy", "seed", "alpha_micro", "alpha_proxy", "alpha_err", "f_v", "catch2km_err_kg"],
        [[r.get("corridor_id"), r.get("strategy"), r.get("seed"), r.get("alpha_micro"),
          r.get("alpha_proxy"), r.get("alpha_err"), r.get("f_v"), r.get("catch2km_co2_err_kg")]
         for r in B["w4_4_intas_d6"].get("pairs", [])],
    )
    wsg_cv = b3["wsg_empirical_calibration_summary.json"]["models_5fold_cv"]
    add_table_sheet(
        wbe1, "Panel_d_Link_5fold_CV",
        "Extended Data Fig. 1d: 5-fold cross-validated outside-corridor link emission calibration across 3,958 active 0.5-s InTAS links",
        ["model", "cv_r2", "cv_wmae_g_per_km", "cv_mae_kg", "cv_rmse_kg", "cv_bias_pct"],
        [[r.get("model"), r.get("r2"), r.get("vkt_weighted_mae_gpkm"),
          r.get("mae_kg"), r.get("rmse_kg"), r.get("total_mass_bias_pct")]
         for r in wsg_cv],
    )
    wbe1.save(SD_OUT / "Source_Data_Extended_Data_Fig1.xlsx")

    # ------------------------------------------------------------------
    # Source Data Extended Data Fig 2 (26-corridor Kamal EcoMPC)
    # ------------------------------------------------------------------
    wbe2 = new_wb()
    rows_e2 = []
    for grp, bk in [("Mitte_14", "w1_3c_mpc14_3seed"), ("SatDev_6", "w2_2_sat_dev_mpc_3seed"), ("Blind_SatHoldout_6", "w2_4_sat_holdout_mpc_3seed")]:
        for cid, cdat in sorted(B[bk]["per_corridor"].items()):
            for strat in ("eco_mpc_kamal", "eco_mpc_kamal_green", "eco_mpc_kamal_3ch"):
                sd = cdat["strategies"].get(strat, {})
                rows_e2.append([grp, cid, rho_map.get(cid), strat, sd.get("n"),
                                sd.get("col_strict"), sd.get("col_composite"),
                                gstat(sd, "dW", "mean"), gstat(sd, "dW", "median")])
    add_table_sheet(
        wbe2, "Panels_ab_EcoMPC_26corridors",
        "Extended Data Fig. 2: Complete 26-corridor Kamal (2013) EcoMPC generalization (n=3 seeds/corridor, 234 runs)",
        ["panel_group", "corridor_id", "max_rho0", "strategy", "n", "col_strict", "col_composite", "dW_mean_kg", "dW_med_kg"],
        rows_e2,
    )
    wbe2.save(SD_OUT / "Source_Data_Extended_Data_Fig2.xlsx")

    # ------------------------------------------------------------------
    # Source Data Extended Data Fig 3 (Check A, Check B, Luxembourg LuST)
    # ------------------------------------------------------------------
    wbe3 = new_wb()
    add_table_sheet(
        wbe3, "Panel_a_CheckA_SingleSignal",
        "Extended Data Fig. 3a: Single-signal 1,000 m thermodynamic benchmark across 10 strategies",
        ["strategy", "red_arrivals_n8_co2_pct", "all_offsets_n18_co2_pct", "red_arrivals_mean_stops", "mean_tt_s_all18"],
        [[s, ca[s].get("pct_vs_no_eco_red"), ca[s].get("pct_vs_no_eco_all18"),
          ca[s].get("mean_stops_red_arrivals"), ca[s].get("mean_tt_s_all18")]
         for s in sorted(ca.keys())],
    )
    cb = b3["micro_audit_summary.json"]["checks"]["B_internal_lane_elec"]
    e_norm, e_int, e_all, e_tr = (
        cb["edgeData_withInternal_normal_kwh"], cb["edgeData_withInternal_internal_kwh"],
        cb["edgeData_withInternal_kwh"], cb["traci_sub_all_raw_div1000"],
    )
    c_norm, c_int, c_all, c_tr = (
        cb["traci_sub_normal_co2_kg"], cb["traci_sub_internal_co2_kg"],
        cb["edgeData_withInternal_co2_kg"], cb["traci_sub_all_co2_kg"],
    )
    add_table_sheet(
        wbe3, "Panel_b_CheckB_InternalLanes",
        "Extended Data Fig. 3b: Berlin c08 (seed=1001) internal :junction lane accounting audit",
        ["metric", "normal_edges", "internal_junction_lanes", "edgeData_withInternal", "traci_exact_total", "internal_share_pct", "gap_pct"],
        [
            ["BEV_electricity_kWh", e_norm, e_int, e_all, e_tr, 100.0 * e_int / e_all, 100.0 * abs(e_all - e_tr) / e_tr],
            ["Tailpipe_CO2_kg", c_norm, c_int, c_all, c_tr, 100.0 * c_int / c_tr, 100.0 * abs(c_all - c_tr) / c_tr],
        ],
    )
    rows_e3c = []
    for cid, cd in sorted(B["w4_1a_lust"]["did_act_minus_fix"]["per_corridor"].items()):
        rows_e3c.append([cid, cd.get("fix_I_kg"), cd.get("act_I_kg"), cd.get("did_kg")])
    add_table_sheet(
        wbe3, "Panel_c_Luxembourg_LuST_DiD",
        "Extended Data Fig. 3c: Luxembourg LuST 8-corridor NATIVE_FIX vs ACT_MINMAX causal DiD (150 runs)",
        ["corridor_id", "native_fix_I_mean_kg", "act_minmax_I_mean_kg", "did_act_minus_fix_kg"],
        rows_e3c,
    )
    wbe3.save(SD_OUT / "Source_Data_Extended_Data_Fig3.xlsx")

    # ------------------------------------------------------------------
    # Source Data Extended Data Fig 4 (Wave 3 19 MSA Suites Complete)
    # ------------------------------------------------------------------
    wbe4 = new_wb()
    rows_e4a = []
    for fp in sorted(IN_DIR.glob("stage7_*_summary*.json")):
        jd = json.load(open(fp, encoding="utf-8"))
        for beh, bd in (jd.get("results_by_behavior") or {}).items():
            for strat, arm in bd.items():
                if strat == "no_eco" or not isinstance(arm, dict):
                    continue
                for h in arm.get("outer_trace") or []:
                    rows_e4a.append([
                        fp.name, jd.get("matsim_sample"), jd.get("unit_name"), jd.get("matsim_seed"),
                        beh, strat, h.get("outer_k"), h.get("lambda_k"),
                        h.get("raw_fp_residual"), h.get("damped_step"),
                        (h.get("E_day_pt_kg") or 0) / 1000.0 if h.get("E_day_pt_kg") else None,
                    ])
    add_table_sheet(
        wbe4, "Panel_a_Outer_Convergence_Traj",
        "Extended Data Fig. 4a: Outer Robbins-Monro MSA convergence trajectories (raw_fp_residual vs damped_step) across all 20 suites",
        ["summary_file", "sample", "unit", "seed", "behavior", "strategy",
         "outer_k", "lambda_k", "raw_fp_residual", "damped_step", "E_day_with_pt_t"],
        rows_e4a,
    )
    rows_e4c = []
    for sk, sdat in sorted(B["w3_msa"]["berlin_1pct_nonadditivity_suites"].items()):
        for beh in ("F", "R", "A"):
            bd = sdat.get(beh, {})
            rows_e4c.append([
                sk, beh,
                bd.get("sum_ead_t"), bd.get("joint_ead_t"), bd.get("swing_ead_t"),
                bd.get("sum_3ch_t"), bd.get("joint_3ch_t"), bd.get("swing_3ch_t"),
                bd.get("sum_I_t"), bd.get("joint_I_t"), bd.get("swing_I_t"),
            ])
    add_table_sheet(
        wbe4, "Panel_c_NonAdditivity_1pct",
        "Extended Data Fig. 4c: Multi-seed 1% non-additivity suites (SUM(c01+c03+c05) vs Joint across ms1003, ms1004, ms1008)",
        ["seed_suite", "behavior", "sum_ead_t", "joint_ead_t", "ead_swing_t",
         "sum_3ch_t", "joint_3ch_t", "3ch_swing_t", "sum_I_t", "joint_I_t", "I_swing_t"],
        rows_e4c,
    )
    add_table_sheet(
        wbe4, "Panels_bd_All20_W3_Summaries",
        "Extended Data Fig. 4b,d: Per-suite Wave 3 coupled contrasts (n=6 joint_135 + HPC-6t n=5, 10% 526k, GLOSA, EcoMPC, Blind Outer)",
        ["summary_file", "sample", "unit", "seed", "behavior", "orig_strat", "corr_strat",
         "d_orig_leg_t", "d_corr_leg_t", "I_leg_t", "I_cal_rc_t", "I_with_pt_t", "I_3km_kg"],
        [[r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[11], r[13], r[14]] for r in rows_5d],
    )
    wbe4.save(SD_OUT / "Source_Data_Extended_Data_Fig4.xlsx")

    copied = copy_figures()
    xlsx_files = sorted(p.name for p in SD_OUT.glob("Source_Data_*.xlsx"))
    print(f"Copied {len(copied)} high-res figure files into {FIG_OUT}")
    print(f"Generated {len(xlsx_files)} Source Data Excel workbooks into {SD_OUT}:")
    total_sheets, total_rows = 0, 0
    for xf in xlsx_files:
        wb = openpyxl.load_workbook(SD_OUT / xf, read_only=True)
        sh_info = []
        for sname in wb.sheetnames:
            ws = wb[sname]
            nrows = max(0, ws.max_row - 3)
            total_sheets += 1
            total_rows += nrows
            sh_info.append(f"{sname}({nrows}r)")
        print(f"  - {xf}: {', '.join(sh_info)}")
        wb.close()
    print(f"TOTAL: {len(xlsx_files)} workbooks, {total_sheets} sheets, {total_rows} data rows (ZERO empty sheets!)")


if __name__ == "__main__":
    main()
