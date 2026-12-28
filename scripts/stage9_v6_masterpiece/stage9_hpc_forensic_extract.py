#!/usr/bin/env python3
"""Stage 9 (V6) — Read-only HPC Forensic Extraction from all 2,700 verified Stage 8 runs
and M-01 network XML. Produces one compact canonical JSON (`STAGE9_FORENSIC_GROUND_TRUTH.json`)
resolving every statistical, service-ledger, pre-registration, denominator, Eco-MPC, and Fig. 1
signal-connection question raised in the 2026-12-24 V5 independent review.
"""
from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats


def _mcnemar_exact(b01: int, b10: int) -> dict[str, Any]:
    n_disc = b01 + b10
    p = float(stats.binomtest(min(b01, b10), n_disc, 0.5, alternative="two-sided").pvalue) if n_disc > 0 else 1.0
    return {"n_0_to_1": int(b01), "n_1_to_0": int(b10), "n_discordant": int(n_disc), "exact_p2": round(p, 6)}


def _auroc(y_true: list[int], scores: list[float]) -> float | None:
    pos = [s for y, s in zip(y_true, scores) if y == 1]
    neg = [s for y, s in zip(y_true, scores) if y == 0]
    if not pos or not neg:
        return None
    wins = 0.0
    for p in pos:
        for n in neg:
            if p > n:
                wins += 1.0
            elif p == n:
                wins += 0.5
    return round(wins / (len(pos) * len(neg)), 5)


def _load_manifest_runs(out_root: Path, manifest_path: Path) -> tuple[list[dict], list[str], list[str]]:
    jobs = json.loads(manifest_path.read_text(encoding="utf-8"))
    if isinstance(jobs, dict):
        jobs = jobs["jobs"]
    runs = []
    expected_keys = []
    actual_keys = []
    for j in jobs:
        k = f"{j.get('panel','')}|{j['corridor_id']}|{j.get('signal_mode','native')}|{j.get('behavior','F')}|{j.get('fleet_profile','berlin_2022_official')}|{j['strategy']}|{j['seed']}"
        expected_keys.append(k)
        od = Path(j["output_dir"])
        if not od.is_absolute():
            od = (out_root / od).resolve()
        sp = od / "run_summary_v5.json"
        if sp.exists():
            d = json.loads(sp.read_text(encoding="utf-8"))
            d["_job_key"] = k
            runs.append(d)
            actual_keys.append(k)
    return runs, expected_keys, actual_keys


def _agg_service_by_arm(runs: list[dict], is_city: bool = False) -> dict[str, Any]:
    by_arm: dict[str, list[dict]] = defaultdict(list)
    for r in runs:
        grp = f"{r.get('signal_mode','native')}|{r.get('behavior','F')}|{r.get('fleet_profile','default')}|{r['strategy']}"
        by_arm[grp].append(r)
    out = {}
    for grp, lst in sorted(by_arm.items()):
        if not is_city:
            sl = [x["service_ledger"] for x in lst]
            out[grp] = {
                "n_runs": len(lst),
                "loaded_mean": round(float(np.mean([s["loaded"] for s in sl])), 2),
                "inserted_mean": round(float(np.mean([s["inserted"] for s in sl])), 2),
                "arrived_mean": round(float(np.mean([s["arrived"] for s in sl])), 2),
                "running_end_mean": round(float(np.mean([s["running_end"] for s in sl])), 2),
                "waiting_insert_end_mean": round(float(np.mean([s["waiting_insert_end"] for s in sl])), 2),
                "waiting_insert_end_max": int(max(s["waiting_insert_end"] for s in sl)),
                "collisions_sum": int(sum(s["collisions"] for s in sl)),
                "collisions_runs_gt0": int(sum(1 for s in sl if s["collisions"] > 0)),
                "teleports_sum": int(sum(s["teleports"] for s in sl)),
                "teleports_runs_gt0": int(sum(1 for s in sl if s["teleports"] > 0)),
                "emergency_stops_sum": int(sum(s.get("emergency_stops", 0) for s in sl)),
                "onroad_max_halt_mean": round(float(np.mean([x["onroad_queue"]["whole_max_halting_veh"] for x in lst])), 2),
                "completed_vkt_km_mean": round(float(np.mean([s["completed_vkt_km"] for s in sl])), 2),
                "all_trips_vkt_km_mean": round(float(np.mean([s["all_trips_vkt_km"] for s in sl])), 2),
                "max_reconcile_rel_diff": round(float(max(x["reconciliation"]["co2_rel_diff"] for x in lst)), 6),
                "nonzero_anomaly_runs": [
                    {
                        "corridor_id": x["corridor_id"],
                        "seed": x["seed"],
                        "collisions": x["service_ledger"]["collisions"],
                        "teleports": x["service_ledger"]["teleports"],
                        "waiting_insert_end": x["service_ledger"]["waiting_insert_end"],
                    }
                    for x in lst
                    if x["service_ledger"]["collisions"] > 0 or x["service_ledger"]["teleports"] > 0
                ],
            }
        else:
            out[grp] = {
                "n_runs": len(lst),
                "inserted_mean": round(float(np.mean([x["inserted"] for x in lst])), 2),
                "finished_trips_mean": round(float(np.mean([x["trip_service"]["finished_trips"] for x in lst])), 2),
                "unfinished_trips_mean": round(float(np.mean([x["trip_service"]["unfinished_trips"] for x in lst])), 2),
                "waiting_insert_end_mean": round(float(np.mean([x["waiting_insert_end"] for x in lst])), 2),
                "waiting_insert_end_max": int(max(x["waiting_insert_end"] for x in lst)),
                "collisions_sum": int(sum(x["collisions"] for x in lst)),
                "collisions_runs_gt0": int(sum(1 for x in lst if x["collisions"] > 0)),
                "teleports_sum": int(sum(x["teleports"] for x in lst)),
                "teleports_mean": round(float(np.mean([x["teleports"] for x in lst])), 2),
                "teleports_max": int(max(x["teleports"] for x in lst)),
                "onroad_max_halt_mean": round(float(np.mean([x["onroad_queue"]["whole_max_halting_veh"] for x in lst])), 2),
                "max_reconcile_rel_diff": round(float(max(x["reconciliation"]["co2_rel_diff"] for x in lst)), 6),
            }
    return out


def main() -> None:
    repo = Path("/home/zhengliang01/scheduleurm_work/Nature_Emissions_stage7")
    s8 = repo / "05_experiment_runs/stage8_v5_remediation_20261220"
    mdir = s8 / "manifests"

    # 1. Load all 5 Berlin panels via manifests + verify exact identity parity
    panels_cfg = [
        ("r2_1_berlin26_core", "jobs_r2_1_berlin26_core.json"),
        ("r2_2_mpc_matched", "jobs_r2_2_mpc_matched.json"),
        ("r2_3_static5_did", "jobs_r2_3_berlin_static5_did.json"),
        ("r2_4_bev_moves", "jobs_r2_4_bev_moves_complete.json"),
        ("r2_5_midband_lock3", "jobs_r2_5_midband.json"),
    ]
    panel_runs: dict[str, list[dict]] = {}
    identity_audit: dict[str, Any] = {}
    service_by_panel: dict[str, Any] = {}

    for pname, mname in panels_cfg:
        runs, exp_k, act_k = _load_manifest_runs(s8, mdir / mname)
        panel_runs[pname] = runs
        missing_k = sorted(set(exp_k) - set(act_k))
        extra_k = sorted(set(act_k) - set(exp_k))
        identity_audit[pname] = {
            "n_expected": len(exp_k),
            "n_unique_expected": len(set(exp_k)),
            "n_actual": len(act_k),
            "missing_keys": missing_k,
            "extra_keys": extra_k,
            "exact_identity_match": (len(missing_k) == 0 and len(extra_k) == 0 and len(exp_k) == len(act_k)),
        }
        service_by_panel[pname] = _agg_service_by_arm(runs, is_city=False)

    # 2. Load InTAS 12 and LuST 8 directly from city_run_summary_v5.json + verify exact expected identity keys
    cc_root = s8 / "r2_6_crosscity"
    intas_reg = json.loads((repo / "05_experiment_runs/stage2_breakthrough_20261204/intas_corridor_registry.json").read_text(encoding="utf-8"))
    lust_reg = json.loads((repo / "05_experiment_runs/stage7_ns_hardcore_20261208/w4_1a_lust/lust_corridor_registry.json").read_text(encoding="utf-8"))

    intas_cids = sorted(c["corridor_id"] for c in intas_reg["corridors"])
    lust_cids = sorted(c["corridor_id"] for c in lust_reg["corridors"])

    def load_city(city_dir: Path, exp_tuples: list[tuple[str, str, str, str, int]]) -> tuple[list[dict], dict]:
        found = {}
        for sp in city_dir.rglob("city_run_summary_v5.json"):
            d = json.loads(sp.read_text(encoding="utf-8"))
            t = (d["corridor_id"], d["signal_mode"], d["behavior"], d["strategy"], int(d["seed"]))
            found[t] = d
        exp_set = set(exp_tuples)
        act_set = set(found.keys())
        return list(found.values()), {
            "n_expected": len(exp_set),
            "n_actual": len(act_set),
            "missing_keys": [list(x) for x in sorted(exp_set - act_set)],
            "extra_keys": [list(x) for x in sorted(act_set - exp_set)],
            "exact_identity_match": (exp_set == act_set),
        }

    intas_exp = []
    for beh in ("F", "R"):
        for sd in (1001, 1002, 1003):
            intas_exp.append(("ALL_BASELINE", "native", beh, "no_eco", sd))
            for cid in intas_cids:
                for st in ("eco_ead", "eco_2ch_pure_red", "eco_3ch_protected", "eco_glosa_opt"):
                    intas_exp.append((cid, "native", beh, st, sd))
    intas_runs, identity_audit["r2_6_intas12"] = load_city(cc_root / "intas", intas_exp)
    service_by_panel["r2_6_intas12"] = _agg_service_by_arm(intas_runs, is_city=True)

    lust_exp = []
    for sm in ("native_fixed", "actuated_minmax"):
        for beh in ("F", "R"):
            for sd in (1001, 1002, 1003):
                lust_exp.append(("ALL_BASELINE", sm, beh, "no_eco", sd))
                for cid in lust_cids:
                    for st in ("eco_ead", "eco_2ch_pure_red", "eco_3ch_protected", "eco_glosa_opt"):
                        lust_exp.append((cid, sm, beh, st, sd))
    lust_runs, identity_audit["r2_6_lust8"] = load_city(cc_root / "lust", lust_exp)
    service_by_panel["r2_6_lust8"] = _agg_service_by_arm(lust_runs, is_city=True)

    # 3. Exact Lock 2.0 (Outer-6) & Lock 3.0 (Mid-band-6) Original Per-Seed Binary Composite Endpoints
    pred_csv = Path(__file__).resolve().parent / "PREDICTIONS_BEFORE_EVALUATION_STAGE7.csv"
    pred_rows = {}
    if pred_csv.exists():
        import csv
        with pred_csv.open("r", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                pred_rows[row["corridor_id"]] = row

    idx_r21: dict[tuple[str, str, int], dict] = {
        (r["corridor_id"], r["strategy"], int(r["seed"])): r for r in panel_runs["r2_1_berlin26_core"]
    }
    idx_r25: dict[tuple[str, str, int], dict] = {
        (r["corridor_id"], r["strategy"], int(r["seed"])): r for r in panel_runs["r2_5_midband_lock3"]
    }
    idx_all32 = {**idx_r21, **idx_r25}

    # Compute training-set (13 dev corridors) constant composite collapse rate under normal-only & 4-stratum
    dev13_cids = sorted(
        [f"berlin_mitte_c{i:02d}" for i in range(1, 14, 2)]
        + [f"berlin_sat_c{i:02d}" for i in range(1, 12, 2)]
    )
    outer6_cids = [f"berlin_sat_c{i:02d}" for i in (2, 4, 6, 8, 10, 12)]
    mid6_cids = [f"berlin_mid_c{i:02d}" for i in range(1, 7)]

    def _seed_composite(cid: str, st: str, sd: int, boundary: str = "with_internal") -> dict[str, Any]:
        r0 = idx_all32[(cid, "no_eco", sd)]
        r1 = idx_all32[(cid, st, sd)]
        k_co2 = "co2_whole_with_internal_kg" if boundary == "with_internal" else "co2_whole_normal_only_kg"
        dE = r1["partition_4way"][k_co2] - r0["partition_4way"][k_co2]
        we0 = r0["waiting_insert_end"]
        we1 = r1["waiting_insert_end"]
        y_base = int(we0 >= 50)
        y_trt_strict = int(we1 >= 50)
        y_trt_comp150 = int((we1 >= 50) or (dE >= 150.0))
        y_trt_comp250 = int((we1 >= 50) or (dE >= 250.0))
        return {
            "seed": sd, "dE_kg": round(dE, 4), "we_base": we0, "we_trt": we1,
            "halt_max_base": r0["onroad_queue"]["whole_max_halting_veh"],
            "halt_max_trt": r1["onroad_queue"]["whole_max_halting_veh"],
            "y_base_strict": y_base, "y_strict50": y_trt_strict,
            "y_comp150": y_trt_comp150, "y_comp250": y_trt_comp250,
            "collisions_trt": r1["collisions"], "teleports_trt": r1["teleports"],
        }

    # Training-set constant rate across 13 dev corridors (each corridor equal-weight, using 5 common seeds 1001..1005 for parity)
    train_rates = {}
    for bnd in ("normal_only", "with_internal"):
        c_rates = []
        for cid in dev13_cids:
            sds = [1001, 1002, 1003, 1004, 1005]
            ys = [_seed_composite(cid, "eco_ead", sd, bnd)["y_comp150"] for sd in sds]
            c_rates.append(float(np.mean(ys)))
        train_rates[bnd] = round(float(np.mean(c_rates)), 6)

    def _eval_binary_wave(cids: list[str], bnd: str) -> dict[str, Any]:
        per_site = {}
        # Paired McNemar counts across all seeds (H1: ead vs no_eco; H3: prot vs ead; H4: prot vs no_eco)
        mc_h1_01 = mc_h1_10 = 0
        mc_h3_01 = mc_h3_10 = 0
        mc_h4_01 = mc_h4_10 = 0
        mc_strict_h1_01 = mc_strict_h1_10 = 0
        mc_strict_h3_01 = mc_strict_h3_10 = 0
        mc_strict_h4_01 = mc_strict_h4_10 = 0
        brier_p0_list, brier_pstat_list, brier_const_list = [], [], []
        all_y, all_p0, all_pstat = [], [], []
        for cid in cids:
            sds = sorted(sd for (c, st, sd) in idx_all32 if c == cid and st == "no_eco")
            ead_rows = [_seed_composite(cid, "eco_ead", sd, bnd) for sd in sds]
            prot_rows = [_seed_composite(cid, "eco_3ch_protected", sd, bnd) for sd in sds]
            red_rows = [_seed_composite(cid, "eco_2ch_pure_red", sd, bnd) for sd in sds]
            for re_r, rp_r in zip(ead_rows, prot_rows):
                yb, ye, yp = re_r["y_base_strict"], re_r["y_comp150"], rp_r["y_comp150"]
                if yb == 0 and ye == 1: mc_h1_01 += 1
                elif yb == 1 and ye == 0: mc_h1_10 += 1
                if ye == 0 and yp == 1: mc_h3_01 += 1
                elif ye == 1 and yp == 0: mc_h3_10 += 1
                if yb == 0 and yp == 1: mc_h4_01 += 1
                elif yb == 1 and yp == 0: mc_h4_10 += 1
                sb, se, sp = re_r["y_base_strict"], re_r["y_strict50"], rp_r["y_strict50"]
                if sb == 0 and se == 1: mc_strict_h1_01 += 1
                elif sb == 1 and se == 0: mc_strict_h1_10 += 1
                if se == 0 and sp == 1: mc_strict_h3_01 += 1
                elif se == 1 and sp == 0: mc_strict_h3_10 += 1
                if sb == 0 and sp == 1: mc_strict_h4_01 += 1
                elif sb == 1 and sp == 0: mc_strict_h4_10 += 1
            pr = pred_rows.get(cid)
            if pr:
                p0_prob = float(pr["P0_2R_pcol_ead"])
                ps_prob = float(pr["P_2R_pcol_ead"])
                ys = [x["y_comp150"] for x in ead_rows]
                brier_p0_list.append(float(np.mean([(p0_prob - y) ** 2 for y in ys])))
                brier_pstat_list.append(float(np.mean([(ps_prob - y) ** 2 for y in ys])))
                brier_const_list.append(float(np.mean([(train_rates[bnd] - y) ** 2 for y in ys])))
                all_y.extend(ys)
                all_p0.extend([p0_prob] * len(ys))
                all_pstat.extend([ps_prob] * len(ys))
            per_site[cid] = {
                "n_seeds": len(sds),
                "ead_comp150_rate": round(float(np.mean([x["y_comp150"] for x in ead_rows])), 4),
                "ead_strict50_rate": round(float(np.mean([x["y_strict50"] for x in ead_rows])), 4),
                "prot_comp150_rate": round(float(np.mean([x["y_comp150"] for x in prot_rows])), 4),
                "prot_strict50_rate": round(float(np.mean([x["y_strict50"] for x in prot_rows])), 4),
                "base_strict50_rate": round(float(np.mean([x["y_base_strict"] for x in ead_rows])), 4),
                "prot_n_neg_dE": int(sum(1 for x in prot_rows if x["dE_kg"] < 0)),
                "prot_n_pos_I": int(sum(1 for re_r, rp_r in zip(ead_rows, prot_rows) if (re_r["dE_kg"] - rp_r["dE_kg"]) > 0)),
                "ead_seeds": ead_rows,
                "prot_seeds": prot_rows,
                "red_seeds": red_rows,
            }
        return {
            "boundary": bnd,
            "training_constant_rate": train_rates[bnd],
            "seed_level_brier_within_corridor_avg": {
                "P0_structural": round(float(np.mean(brier_p0_list)), 6) if brier_p0_list else None,
                "P_statistical": round(float(np.mean(brier_pstat_list)), 6) if brier_pstat_list else None,
                "training_constant_baseline": round(float(np.mean(brier_const_list)), 6) if brier_const_list else None,
                "seed_level_auroc_P0": _auroc(all_y, all_p0) if all_y else None,
                "seed_level_auroc_Pstat": _auroc(all_y, all_pstat) if all_y else None,
                "n_total_seeds": len(all_y),
                "n_comp150_events": int(sum(all_y)),
            },
            "mcnemar_comp150": {
                "H1_ead_vs_base": _mcnemar_exact(mc_h1_01, mc_h1_10),
                "H3_prot_vs_ead": _mcnemar_exact(mc_h3_01, mc_h3_10),
                "H4_prot_vs_base": _mcnemar_exact(mc_h4_01, mc_h4_10),
            },
            "mcnemar_strict50": {
                "H1_ead_vs_base": _mcnemar_exact(mc_strict_h1_01, mc_strict_h1_10),
                "H3_prot_vs_ead": _mcnemar_exact(mc_strict_h3_01, mc_strict_h3_10),
                "H4_prot_vs_base": _mcnemar_exact(mc_strict_h4_01, mc_strict_h4_10),
            },
            "per_site": per_site,
        }

    prereg_exact = {
        "pred_csv_cols": list(next(iter(pred_rows.values())).keys()) if pred_rows else [],
        "outer6_normal_only": _eval_binary_wave(outer6_cids, "normal_only"),
        "outer6_with_internal": _eval_binary_wave(outer6_cids, "with_internal"),
        "mid6_with_internal": _eval_binary_wave(mid6_cids, "with_internal"),
    }

    # 4. Exact XML-vs-Live-TraCI paired-difference sign-flip audit across all 32 Berlin corridors
    xml_vs_live_flips = []
    all32_cids = sorted({c for (c, _, _) in idx_all32})
    for cid in all32_cids:
        sds = sorted(sd for (c, st, sd) in idx_all32 if c == cid and st == "no_eco")
        for st in ("eco_ead", "eco_3ch_protected"):
            d_xml = [
                idx_all32[(cid, st, sd)]["partition_4way"]["co2_whole_with_internal_kg"]
                - idx_all32[(cid, "no_eco", sd)]["partition_4way"]["co2_whole_with_internal_kg"]
                for sd in sds
            ]
            d_live = [
                idx_all32[(cid, st, sd)]["reconciliation"]["live_traci_co2_kg"]
                - idx_all32[(cid, "no_eco", sd)]["reconciliation"]["live_traci_co2_kg"]
                for sd in sds
            ]
            mx, ml = float(np.mean(d_xml)), float(np.mean(d_live))
            if (mx * ml <= 0) or abs(mx) < 10.0:
                xml_vs_live_flips.append({
                    "corridor_id": cid, "strategy": st, "n_seeds": len(sds),
                    "xml_mean_dE_kg": round(mx, 4), "live_mean_dE_kg": round(ml, 4),
                    "diff_kg": round(mx - ml, 4), "sign_flipped": bool(mx * ml < 0),
                })

    # 5. Exact Berlin 14 Static-5 DiD common-seed table (fixing M-01 n=10 vs n=20 mismatch!)
    idx_stat = {(r["corridor_id"], r["strategy"], int(r["seed"])): r for r in panel_runs["r2_3_static5_did"]}
    berlin14_did_common = {}
    for i in range(1, 15):
        cid = f"berlin_mitte_c{i:02d}"
        stat_sds = sorted(sd for (c, st, sd) in idx_stat if c == cid and st == "no_eco")
        act_dE_ead, fix_dE_ead, did_ead, fix_dE_prot = [], [], [], []
        act_dG, fix_dG = [], []
        for sd in stat_sds:
            ae0 = idx_r21[(cid, "no_eco", sd)]
            ae1 = idx_r21[(cid, "eco_ead", sd)]
            fe0 = idx_stat[(cid, "no_eco", sd)]
            fe1 = idx_stat[(cid, "eco_ead", sd)]
            fp1 = idx_stat[(cid, "eco_3ch_protected", sd)]
            da = ae1["partition_4way"]["co2_whole_with_internal_kg"] - ae0["partition_4way"]["co2_whole_with_internal_kg"]
            df = fe1["partition_4way"]["co2_whole_with_internal_kg"] - fe0["partition_4way"]["co2_whole_with_internal_kg"]
            dp = fp1["partition_4way"]["co2_whole_with_internal_kg"] - fe0["partition_4way"]["co2_whole_with_internal_kg"]
            act_dE_ead.append(da)
            fix_dE_ead.append(df)
            did_ead.append(da - df)
            fix_dE_prot.append(dp)
            ga0, ga1 = ae0["four_channel_signal"]["G_s"], ae1["four_channel_signal"]["G_s"]
            gf0, gf1 = fe0["four_channel_signal"]["G_s"], fe1["four_channel_signal"]["G_s"]
            if ga0 is not None and ga1 is not None: act_dG.append(ga1 - ga0)
            if gf0 is not None and gf1 is not None: fix_dG.append(gf1 - gf0)
        berlin14_did_common[cid] = {
            "n_common_seeds": len(stat_sds),
            "common_seeds": stat_sds,
            "actuated_ead_mean_kg": round(float(np.mean(act_dE_ead)), 4),
            "fixed_ead_mean_kg": round(float(np.mean(fix_dE_ead)), 4),
            "did_act_minus_fix_mean_kg": round(float(np.mean(did_ead)), 4),
            "did_act_minus_fix_median_kg": round(float(np.median(did_ead)), 4),
            "fixed_prot_mean_kg": round(float(np.mean(fix_dE_prot)), 4),
            "actuated_dG_mean_s": round(float(np.mean(act_dG)), 4) if act_dG else None,
            "fixed_dG_mean_s": round(float(np.mean(fix_dG)), 4) if fix_dG else None,
        }

    # 6. Exact M-01 Controlled-Zone vs Whole-Subnetwork Activity-Intensity Decomposition (n=20)
    m01_ctrl_decomp = {"n_seeds": 20, "activity_kg": [], "intensity_kg": [], "interaction_kg": [], "dE_ctrl_kg": [], "D0_ctrl_km": [], "D1_ctrl_km": []}
    for sd in sorted(sd for (c, st, sd) in idx_r21 if c == "berlin_mitte_c01" and st == "no_eco"):
        r0 = idx_r21[("berlin_mitte_c01", "no_eco", sd)]["partition_4way"]
        r1 = idx_r21[("berlin_mitte_c01", "eco_ead", sd)]["partition_4way"]
        e0 = r0["co2_controlled_total_kg"]
        e1 = r1["co2_controlled_total_kg"]
        d0 = r0["regions"]["controlled_normal"]["vkt_km"] + r0["regions"]["controlled_internal"]["vkt_km"]
        d1 = r1["regions"]["controlled_normal"]["vkt_km"] + r1["regions"]["controlled_internal"]["vkt_km"]
        i0, i1 = e0 / d0, e1 / d1
        m01_ctrl_decomp["D0_ctrl_km"].append(d0)
        m01_ctrl_decomp["D1_ctrl_km"].append(d1)
        m01_ctrl_decomp["dE_ctrl_kg"].append(e1 - e0)
        m01_ctrl_decomp["activity_kg"].append((d1 - d0) * i0)
        m01_ctrl_decomp["intensity_kg"].append(d0 * (i1 - i0))
        m01_ctrl_decomp["interaction_kg"].append((d1 - d0) * (i1 - i0))
    m01_ctrl_summary = {
        "n_seeds": 20,
        "D0_ctrl_km_mean": round(float(np.mean(m01_ctrl_decomp["D0_ctrl_km"])), 3),
        "D1_ctrl_km_mean": round(float(np.mean(m01_ctrl_decomp["D1_ctrl_km"])), 3),
        "dD_ctrl_pct": round(100.0 * (float(np.mean(m01_ctrl_decomp["D1_ctrl_km"])) - float(np.mean(m01_ctrl_decomp["D0_ctrl_km"]))) / float(np.mean(m01_ctrl_decomp["D0_ctrl_km"])), 2),
        "dE_ctrl_kg_mean": round(float(np.mean(m01_ctrl_decomp["dE_ctrl_kg"])), 4),
        "activity_term_ctrl_kg_mean": round(float(np.mean(m01_ctrl_decomp["activity_kg"])), 4),
        "intensity_term_ctrl_kg_mean": round(float(np.mean(m01_ctrl_decomp["intensity_kg"])), 4),
        "interaction_term_ctrl_kg_mean": round(float(np.mean(m01_ctrl_decomp["interaction_kg"])), 4),
    }

    # 7. Exact Eco-MPC solver statistics across R2.2 (196 runs)
    mpc_tot = {"n_runs": len(panel_runs["r2_2_mpc_matched"]), "n_solves": 0, "n_cache_hits": 0, "n_failures": 0, "n_native_yield": 0}
    for r in panel_runs["r2_2_mpc_matched"]:
        ms = r.get("mpc_stats") or {}
        for k in ("n_solves", "n_cache_hits", "n_failures", "n_native_yield"):
            mpc_tot[k] += int(ms.get(k, 0))
    tot_attempts = mpc_tot["n_solves"] + mpc_tot["n_failures"]
    mpc_tot["solve_success_rate_pct"] = round(100.0 * mpc_tot["n_solves"] / tot_attempts, 5) if tot_attempts > 0 else None

    # 8. Exact InTAS 12 & LuST 8 joint (I > 0 AND N > 0) per-corridor summary
    def _city_joint(runs: list[dict], cids: list[str], sm: str, beh: str) -> dict[str, Any]:
        base = {int(r["seed"]): r for r in runs if r["corridor_id"] == "ALL_BASELINE" and r["signal_mode"] == sm and r["behavior"] == beh}
        by_cs = {(r["corridor_id"], r["strategy"], int(r["seed"])): r for r in runs if r["signal_mode"] == sm and r["behavior"] == beh}
        rows = []
        for cid in cids:
            sds = sorted(base.keys())
            d_ead = [by_cs[(cid, "eco_ead", s)]["partition_4way"]["co2_whole_with_internal_kg"] - base[s]["partition_4way"]["co2_whole_with_internal_kg"] for s in sds]
            d_red = [by_cs[(cid, "eco_2ch_pure_red", s)]["partition_4way"]["co2_whole_with_internal_kg"] - base[s]["partition_4way"]["co2_whole_with_internal_kg"] for s in sds]
            d_prot = [by_cs[(cid, "eco_3ch_protected", s)]["partition_4way"]["co2_whole_with_internal_kg"] - base[s]["partition_4way"]["co2_whole_with_internal_kg"] for s in sds]
            I_v = float(np.mean([a - b for a, b in zip(d_ead, d_prot)]))
            N_v = float(np.mean([-b for b in d_prot]))
            rows.append({"cid": cid, "dE_ead": round(float(np.mean(d_ead)), 2), "dE_red": round(float(np.mean(d_red)), 2), "dE_prot": round(float(np.mean(d_prot)), 2), "I": round(I_v, 2), "N": round(N_v, 2)})
        return {
            "n_corridors": len(cids),
            "mean_dE_ead": round(float(np.mean([r["dE_ead"] for r in rows])), 2),
            "mean_dE_red": round(float(np.mean([r["dE_red"] for r in rows])), 2),
            "mean_dE_prot": round(float(np.mean([r["dE_prot"] for r in rows])), 2),
            "n_I_pos": int(sum(1 for r in rows if r["I"] > 0)),
            "n_N_pos": int(sum(1 for r in rows if r["N"] > 0)),
            "n_joint_I_and_N_pos": int(sum(1 for r in rows if r["I"] > 0 and r["N"] > 0)),
            "corridors": rows,
        }

    crosscity_joint = {
        "InTAS_F": _city_joint(intas_runs, intas_cids, "native", "F"),
        "InTAS_R": _city_joint(intas_runs, intas_cids, "native", "R"),
        "LuST_native_fixed_F": _city_joint(lust_runs, lust_cids, "native_fixed", "F"),
        "LuST_native_fixed_R": _city_joint(lust_runs, lust_cids, "native_fixed", "R"),
        "LuST_actuated_minmax_F": _city_joint(lust_runs, lust_cids, "actuated_minmax", "F"),
        "LuST_actuated_minmax_R": _city_joint(lust_runs, lust_cids, "actuated_minmax", "R"),
    }

    # 9. Parse M-01 .net.xml for exact joinedS_258 connections, linkIndex, phase states, and any explicit detectors
    m01_net_info: dict[str, Any] = {}
    net_hits = sorted(repo.glob("04_simulation_assets/**/*mitte_c01*/*.net.xml*"))
    if net_hits:
        np_path = net_hits[0]
        m01_net_info["net_xml"] = str(np_path)
        import gzip as gz
        fh = gz.open(np_path, "rt", encoding="utf-8") if np_path.suffix == ".gz" else np_path.open("r", encoding="utf-8")
        with fh:
            tree = ET.parse(fh)
        root_xml = tree.getroot()
        conns = []
        for el in root_xml.findall(".//connection"):
            if el.attrib.get("from") == "188866874#1":
                conns.append(dict(el.attrib))
        tl_phases = []
        tl_params = {}
        for tl in root_xml.findall(".//tlLogic"):
            if tl.attrib.get("id") == "joinedS_258":
                tl_params = dict(tl.attrib)
                for ch in tl:
                    if ch.tag == "phase":
                        tl_phases.append(dict(ch.attrib))
                    elif ch.tag == "param":
                        tl_params[f"param:{ch.attrib.get('key')}"] = ch.attrib.get("value")
        edge_len = None
        for ed in root_xml.findall(".//edge"):
            if ed.attrib.get("id") == "188866874#1":
                lanes = [dict(ln.attrib) for ln in ed.findall("lane")]
                edge_len = lanes
                break
        # Check for any additional files / e1Detector / inductionLoop in corridor dir
        add_detectors = []
        for ap in np_path.parent.glob("*.xml"):
            if ap == np_path:
                continue
            txt = ap.read_text(encoding="utf-8", errors="ignore")
            if "Detector" in txt or "inductionLoop" in txt or "e1Detector" in txt:
                add_detectors.append(ap.name)
        m01_net_info["edge_188866874_1_lanes"] = edge_len
        m01_net_info["connections_from_188866874_1"] = conns
        m01_net_info["joinedS_258_tlLogic"] = tl_params
        m01_net_info["joinedS_258_phases"] = tl_phases
        m01_net_info["explicit_detector_files"] = add_detectors

    out = {
        "schema": "stage9_v6_forensic_ground_truth_v1",
        "identity_audit": identity_audit,
        "service_and_anomaly_ledger_by_panel": service_by_panel,
        "prereg_exact_binary_endpoints": prereg_exact,
        "xml_vs_live_near_zero_audit": xml_vs_live_flips,
        "berlin14_static5_common_seed_table": berlin14_did_common,
        "m01_controlled_zone_activity_intensity": m01_ctrl_summary,
        "eco_mpc_solver_totals_r22": mpc_tot,
        "crosscity_joint_I_and_N": crosscity_joint,
        "m01_net_xml_joinedS_258": m01_net_info,
    }
    out_p = s8 / "STAGE9_FORENSIC_GROUND_TRUTH.json"
    out_p.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("WROTE:", out_p, f"({out_p.stat().st_size:,} bytes)")
    print("Identity all exact:", all(v["exact_identity_match"] for v in identity_audit.values()))
    print("Outer6 comp150 (with_internal) brier:", prereg_exact["outer6_with_internal"]["seed_level_brier_within_corridor_avg"])
    print("Outer6 comp150 mcnemar:", prereg_exact["outer6_with_internal"]["mcnemar_comp150"])
    print("Outer6 strict50 mcnemar:", prereg_exact["outer6_with_internal"]["mcnemar_strict50"])
    print("Mid6 comp150 mcnemar:", prereg_exact["mid6_with_internal"]["mcnemar_comp150"])
    print("XML vs live sign flips:", [x for x in xml_vs_live_flips if x["sign_flipped"]])
    print("M-01 common-10 static DiD:", berlin14_did_common["berlin_mitte_c01"])
    print("M-01 ctrl decomp:", m01_ctrl_summary)
    print("Eco-MPC solver totals:", mpc_tot)
    print("M-01 joinedS_258 conns:", m01_net_info.get("connections_from_188866874_1"))
    print("M-01 joinedS_258 tlLogic:", m01_net_info.get("joinedS_258_tlLogic"))


if __name__ == "__main__":
    main()
