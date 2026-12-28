#!/usr/bin/env python3
"""Stage 8 (Gate R2) — Server-Side Zero-Confusion Multi-Shard Reducer & Scientific Auditor.

Runs directly on HPC NFS (`/home/zhengliang01/scheduleurm_work/Nature_Emissions_stage7`)
after Panels R2.1..R2.6 complete. Enforces strict completeness, deduplication,
zero-leakage, 4-way spatial conservation, and <0.5% XML-vs-TraCI reconciliation
across all 2,700 V5 complete-boundary runs, and emits ONE compact verified manifest:
  `05_experiment_runs/stage8_v5_remediation_20261220/STAGE8_V5_MASTER_MANIFEST.json`
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats


def paired_summary(vals: list[float], n_boot: int = 2000, seed: int = 42) -> dict[str, Any]:
    arr = np.asarray([v for v in vals if v is not None and math.isfinite(v)], dtype=np.float64)
    n = int(arr.size)
    if n == 0:
        return {"n": 0}
    mean = float(np.mean(arr))
    sd = float(np.std(arr, ddof=1)) if n > 1 else 0.0
    med = float(np.median(arr))
    q25, q75 = (float(np.percentile(arr, 25)), float(np.percentile(arr, 75)))
    if n > 1 and sd > 0:
        t_crit = float(stats.t.ppf(0.975, df=n - 1))
        se = sd / math.sqrt(n)
        ci_lo, ci_hi = mean - t_crit * se, mean + t_crit * se
        dz = mean / sd
        try:
            w_stat, p_w = stats.wilcoxon(arr, zero_method="wilcox")
            p_wilcox = float(p_w)
        except Exception:
            p_wilcox = None
        _, p_t = stats.ttest_1samp(arr, 0.0)
        p_ttest = float(p_t)
    else:
        ci_lo, ci_hi, dz, p_wilcox, p_ttest = mean, mean, None, None, None
    return {
        "n": n,
        "mean": round(mean, 4),
        "sd": round(sd, 4),
        "median": round(med, 4),
        "iqr": [round(q25, 4), round(q75, 4)],
        "ci95": [round(ci_lo, 4), round(ci_hi, 4)],
        "cohen_dz": round(dz, 4) if dz is not None else None,
        "p_wilcoxon": round(p_wilcox, 6) if p_wilcox is not None else None,
        "p_ttest": round(p_ttest, 6) if p_ttest is not None else None,
        "n_pos": int(np.sum(arr > 0)),
        "n_neg": int(np.sum(arr < 0)),
    }


def activity_intensity_decomp(e0: float, a0: float, e1: float, a1: float) -> dict[str, float]:
    """Exact Lean-4-verified identity: dE = dA*i0 + A0*di + dA*di (zero singularities)."""
    if a0 <= 0 or a1 <= 0:
        return {"dE": round(e1 - e0, 4), "activity_term": None, "intensity_term": None, "interaction_term": None, "err": None}
    i0 = e0 / a0
    i1 = e1 / a1
    dA = a1 - a0
    di = i1 - i0
    t_act = dA * i0
    t_int = a0 * di
    t_ix = dA * di
    err = abs((e1 - e0) - (t_act + t_int + t_ix))
    return {
        "dE": round(e1 - e0, 4),
        "activity_term": round(t_act, 4),
        "intensity_term": round(t_int, 4),
        "interaction_term": round(t_ix, 4),
        "residual_abs": round(err, 9),
    }


def load_manifest_panel(out_root: Path, manifest_path: Path, expected_shards: int, receipt_dir: Path) -> tuple[list[dict], dict]:
    jobs = json.loads(manifest_path.read_text(encoding="utf-8"))
    if isinstance(jobs, dict):
        jobs = jobs["jobs"]

    receipt_files = sorted(receipt_dir.glob("receipt_shard_*.json")) if receipt_dir.exists() else []
    receipts_ok = 0
    receipt_failed = 0
    for rf in receipt_files:
        rc = json.loads(rf.read_text(encoding="utf-8"))
        if rc.get("failed", 0) == 0:
            receipts_ok += 1
        else:
            receipt_failed += rc.get("failed", 0)

    records = []
    missing = []
    bad_schema = []
    bad_reconcile = []
    bad_leakage = []
    bad_conservation = []
    seen_dirs = set()
    dups = 0
    max_rd = 0.0

    for j in jobs:
        od = Path(j["output_dir"])
        if not od.is_absolute():
            od = (out_root / od).resolve()
        key = str(od)
        if key in seen_dirs:
            dups += 1
            continue
        seen_dirs.add(key)
        sp = od / "run_summary_v5.json"
        if not sp.exists():
            missing.append(j.get("job_id", str(j["output_dir"])))
            continue
        try:
            r = json.loads(sp.read_text(encoding="utf-8"))
        except Exception:
            bad_schema.append(str(sp))
            continue
        if r.get("stage8_schema") != 1:
            bad_schema.append(str(sp))
            continue
        if int(r.get("leakage", -1)) != 0:
            bad_leakage.append(str(sp))
        rd = float((r.get("reconciliation") or {}).get("co2_rel_diff", 1.0))
        max_rd = max(max_rd, rd)
        if rd >= 0.005:
            bad_reconcile.append({"path": str(sp), "co2_rel_diff": rd})
        p4 = r["partition_4way"]
        reg_sum = sum(p4["regions"][k]["co2_kg"] for k in ("controlled_normal", "controlled_internal", "buffer_normal", "buffer_internal"))
        if abs(reg_sum - p4["co2_whole_with_internal_kg"]) > 1e-3:
            bad_conservation.append({"path": str(sp), "diff": abs(reg_sum - p4["co2_whole_with_internal_kg"])})
        r["_job"] = j
        records.append(r)

    audit = {
        "manifest": manifest_path.name,
        "expected_jobs": len(jobs),
        "loaded_jobs": len(records),
        "missing_count": len(missing),
        "missing_sample": missing[:10],
        "duplicate_count": dups,
        "bad_schema_count": len(bad_schema),
        "bad_leakage_count": len(bad_leakage),
        "bad_reconcile_ge_0p5pct_count": len(bad_reconcile),
        "bad_reconcile_sample": bad_reconcile[:5],
        "bad_conservation_count": len(bad_conservation),
        "max_xml_vs_traci_co2_rel_diff": round(max_rd, 6),
        "receipts_found": len(receipt_files),
        "receipts_expected": expected_shards,
        "receipts_ok": receipts_ok,
        "receipt_failed_jobs": receipt_failed,
        "passed": (
            len(missing) == 0 and dups == 0 and len(bad_schema) == 0
            and len(bad_leakage) == 0 and len(bad_conservation) == 0
            and len(bad_reconcile) == 0 and receipts_ok == expected_shards
        ),
    }
    return records, audit


def load_crosscity_panel(city_root: Path, city_name: str, expected_shards: int) -> tuple[list[dict], dict]:
    rdir = city_root / "_shard_receipts"
    rfiles = sorted(rdir.glob(f"{city_name}_shard_*.json")) if rdir.exists() else []
    runs = []
    seen = set()
    dups = 0
    bad_rec = 0
    bad_lk = 0
    max_rd = 0.0
    failed_total = 0
    receipts_ok = 0

    for rf in rfiles:
        d = json.loads(rf.read_text(encoding="utf-8"))
        if d.get("failed", 0) == 0:
            receipts_ok += 1
        else:
            failed_total += int(d.get("failed", 0))
        for r in d.get("runs", []):
            k = (r["city"], r["corridor_id"], r["signal_mode"], r["behavior"], r["strategy"], r["seed"])
            if k in seen:
                dups += 1
                continue
            seen.add(k)
            if int(r.get("leakage", -1)) != 0:
                bad_lk += 1
            rd = float((r.get("reconciliation") or {}).get("co2_rel_diff", 1.0))
            max_rd = max(max_rd, rd)
            if rd >= 0.005:
                bad_rec += 1
            runs.append(r)

    audit = {
        "city": city_name,
        "receipts_found": len(rfiles),
        "receipts_expected": expected_shards,
        "receipts_ok": receipts_ok,
        "failed_total": failed_total,
        "loaded_runs": len(runs),
        "duplicate_count": dups,
        "bad_leakage_count": bad_lk,
        "bad_reconcile_ge_0p5pct_count": bad_rec,
        "max_xml_vs_traci_co2_rel_diff": round(max_rd, 6),
        "passed": (receipts_ok == expected_shards and failed_total == 0 and dups == 0 and bad_lk == 0 and bad_rec == 0),
    }
    return runs, audit


def extract_pair_metrics(b: dict, t: dict) -> dict[str, Any]:
    pb, pt = b["partition_4way"], t["partition_4way"]
    fb, ft = b["four_channel_signal"], t["four_channel_signal"]
    qb, qt = b["onroad_queue"], t["onroad_queue"]
    tb, tt = b.get("trips") or {}, t.get("trips") or {}

    d_whole_int = pt["co2_whole_with_internal_kg"] - pb["co2_whole_with_internal_kg"]
    d_whole_nrm = pt["co2_whole_normal_only_kg"] - pb["co2_whole_normal_only_kg"]
    d_ctrl_tot = pt["co2_controlled_total_kg"] - pb["co2_controlled_total_kg"]
    d_ctrl_nrm = pt["co2_micro_normal_kg"] - pb["co2_micro_normal_kg"]
    d_buf_tot = pt["co2_buffer_total_kg"] - pb["co2_buffer_total_kg"]
    d_int_tot = pt["co2_internal_total_kg"] - pb["co2_internal_total_kg"]
    d_elec_int = pt["elec_whole_with_internal_kwh"] - pb["elec_whole_with_internal_kwh"]
    d_elec_nrm = pt["elec_whole_normal_only_kwh"] - pb["elec_whole_normal_only_kwh"]
    d_nox_g = pt["nox_whole_with_internal_g"] - pb["nox_whole_with_internal_g"]

    decomp = activity_intensity_decomp(
        pb["co2_whole_with_internal_kg"], pb["vkt_whole_with_internal_km"],
        pt["co2_whole_with_internal_kg"], pt["vkt_whole_with_internal_km"],
    )

    bus_b = (b.get("by_vclass") or {}).get("bus", {})
    bus_t = (t.get("by_vclass") or {}).get("bus", {})

    def _diff(x, y):
        return (y - x) if (x is not None and y is not None) else None

    return {
        "d_whole_with_internal_kg": d_whole_int,
        "d_whole_normal_only_kg": d_whole_nrm,
        "d_controlled_total_kg": d_ctrl_tot,
        "d_controlled_normal_kg": d_ctrl_nrm,
        "d_buffer_total_kg": d_buf_tot,
        "d_internal_total_kg": d_int_tot,
        "d_elec_with_internal_kwh": d_elec_int,
        "d_elec_normal_only_kwh": d_elec_nrm,
        "d_nox_with_internal_g": d_nox_g,
        "decomp_activity_kg": decomp["activity_term"],
        "decomp_intensity_kg": decomp["intensity_term"],
        "decomp_interaction_kg": decomp["interaction_term"],
        "decomp_residual_abs": decomp["residual_abs"],
        "d_bus_co2_kg": _diff(bus_b.get("co2_kg"), bus_t.get("co2_kg")),
        "d_bus_fin_tl_s": _diff(tb.get("bus_timeloss_per_fin_trip_s"), tt.get("bus_timeloss_per_fin_trip_s")),
        "d_bus_tot_tl_veh_s": _diff(tb.get("bus_timeloss_all_s"), tt.get("bus_timeloss_all_s")),
        "d_onroad_mean_halt": qt["whole_mean_halting_veh"] - qb["whole_mean_halting_veh"],
        "d_onroad_max_halt": qt["whole_max_halting_veh"] - qb["whole_max_halting_veh"],
        "d_waiting_insert_end": t["waiting_insert_end"] - b["waiting_insert_end"],
        "d_teleports": t["teleports"] - b["teleports"],
        "d_G_s": _diff(fb.get("G_s"), ft.get("G_s")),
        "d_T_cycle_s": _diff(fb.get("T_cycle_s"), ft.get("T_cycle_s")),
        "d_L4_s": _diff(fb.get("L4_s"), ft.get("L4_s")),
        "d_h_late_s": _diff(fb.get("h_late_s"), ft.get("h_late_s")),
        "d_Qx": _diff(fb.get("Qx"), ft.get("Qx")),
        "d_early_term_frac": _diff(fb.get("act_early_termination_frac"), ft.get("act_early_termination_frac")),
        "base_whole_with_internal_kg": pb["co2_whole_with_internal_kg"],
        "trt_whole_with_internal_kg": pt["co2_whole_with_internal_kg"],
        "base_halt_max": qb["whole_max_halting_veh"],
        "trt_halt_max": qt["whole_max_halting_veh"],
        "base_waiting_insert_end": b["waiting_insert_end"],
        "trt_waiting_insert_end": t["waiting_insert_end"],
        "base_G_s": fb.get("G_s"),
        "trt_G_s": ft.get("G_s"),
        "base_T_s": fb.get("T_cycle_s"),
        "trt_T_s": ft.get("T_cycle_s"),
        "base_ego": fb.get("act_early_termination_frac"),
        "trt_ego": ft.get("act_early_termination_frac"),
    }


def summarize_corridor_arm(base_by_seed: dict[int, dict], trt_by_seed: dict[int, dict], orig_by_seed: dict[int, dict] | None = None) -> dict[str, Any]:
    seeds = sorted(set(base_by_seed) & set(trt_by_seed))
    pairs = [extract_pair_metrics(base_by_seed[s], trt_by_seed[s]) for s in seeds]
    out: dict[str, Any] = {"n_seeds": len(seeds), "seeds": seeds}
    for k in (
        "d_whole_with_internal_kg", "d_whole_normal_only_kg",
        "d_controlled_total_kg", "d_controlled_normal_kg", "d_buffer_total_kg", "d_internal_total_kg",
        "d_elec_with_internal_kwh", "d_elec_normal_only_kwh", "d_nox_with_internal_g",
        "decomp_activity_kg", "decomp_intensity_kg", "decomp_interaction_kg",
        "d_bus_co2_kg", "d_bus_fin_tl_s", "d_bus_tot_tl_veh_s",
        "d_onroad_mean_halt", "d_onroad_max_halt", "d_waiting_insert_end", "d_teleports",
        "d_G_s", "d_T_cycle_s", "d_L4_s", "d_h_late_s", "d_Qx", "d_early_term_frac",
    ):
        out[k] = paired_summary([p[k] for p in pairs])

    out["levels"] = {
        "base_co2_int_mean": round(float(np.mean([p["base_whole_with_internal_kg"] for p in pairs])), 3),
        "trt_co2_int_mean": round(float(np.mean([p["trt_whole_with_internal_kg"] for p in pairs])), 3),
        "base_halt_max_mean": round(float(np.mean([p["base_halt_max"] for p in pairs])), 2),
        "trt_halt_max_mean": round(float(np.mean([p["trt_halt_max"] for p in pairs])), 2),
        "base_wait_ins_mean": round(float(np.mean([p["base_waiting_insert_end"] for p in pairs])), 2),
        "trt_wait_ins_mean": round(float(np.mean([p["trt_waiting_insert_end"] for p in pairs])), 2),
        "base_G_mean": round(float(np.mean([p["base_G_s"] for p in pairs if p["base_G_s"] is not None])), 3) if any(p["base_G_s"] is not None for p in pairs) else None,
        "trt_G_mean": round(float(np.mean([p["trt_G_s"] for p in pairs if p["trt_G_s"] is not None])), 3) if any(p["trt_G_s"] is not None for p in pairs) else None,
        "base_T_mean": round(float(np.mean([p["base_T_s"] for p in pairs if p["base_T_s"] is not None])), 3) if any(p["base_T_s"] is not None for p in pairs) else None,
        "trt_T_mean": round(float(np.mean([p["trt_T_s"] for p in pairs if p["trt_T_s"] is not None])), 3) if any(p["trt_T_s"] is not None for p in pairs) else None,
        "base_ego_mean": round(float(np.mean([p["base_ego"] for p in pairs if p["base_ego"] is not None])), 4) if any(p["base_ego"] is not None for p in pairs) else None,
        "trt_ego_mean": round(float(np.mean([p["trt_ego"] for p in pairs if p["trt_ego"] is not None])), 4) if any(p["trt_ego"] is not None for p in pairs) else None,
    }
    # Explicit I = E_orig - E_trt (Lean-4 verified: dE_orig - dE_trt == E_orig - E_trt)
    if orig_by_seed is not None:
        oseeds = sorted(set(orig_by_seed) & set(trt_by_seed))
        i_int = [orig_by_seed[s]["partition_4way"]["co2_whole_with_internal_kg"] - trt_by_seed[s]["partition_4way"]["co2_whole_with_internal_kg"] for s in oseeds]
        i_nrm = [orig_by_seed[s]["partition_4way"]["co2_whole_normal_only_kg"] - trt_by_seed[s]["partition_4way"]["co2_whole_normal_only_kg"] for s in oseeds]
        i_el = [orig_by_seed[s]["partition_4way"]["elec_whole_with_internal_kwh"] - trt_by_seed[s]["partition_4way"]["elec_whole_with_internal_kwh"] for s in oseeds]
        out["I_vs_orig_with_internal_kg"] = paired_summary(i_int)
        out["I_vs_orig_normal_only_kg"] = paired_summary(i_nrm)
        out["I_vs_orig_elec_with_internal_kwh"] = paired_summary(i_el)
    return out


def compute_brier_auroc(y_true: list[int], y_prob: list[float]) -> dict[str, Any]:
    yt = np.asarray(y_true, dtype=np.float64)
    yp = np.asarray(y_prob, dtype=np.float64)
    brier = float(np.mean((yp - yt) ** 2))
    base_rate = float(np.mean(yt))
    brier_const = float(np.mean((base_rate - yt) ** 2))
    pos = yp[yt == 1]
    neg = yp[yt == 0]
    if pos.size > 0 and neg.size > 0:
        u = sum(1.0 if p > n else (0.5 if p == n else 0.0) for p in pos for n in neg)
        auroc = float(u / (pos.size * neg.size))
    else:
        auroc = None
    return {
        "n": int(yt.size),
        "n_events": int(np.sum(yt)),
        "brier": round(brier, 5),
        "brier_constant_baseline": round(brier_const, 5),
        "auroc": round(auroc, 4) if auroc is not None else None,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 8 Gate R2 zero-confusion server-side reducer & verifier")
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--stage8-dir", default="05_experiment_runs/stage8_v5_remediation_20261220")
    ap.add_argument("--allow-partial", action="store_true", help="Allow emitting diagnostic report even if some shards pending")
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    s8_dir = (repo / args.stage8_dir).resolve()
    mdir = s8_dir / "manifests"

    # 1. Load & audit all 5 Berlin panels + 2 cross-city panels
    r21_recs, aud_r21 = load_manifest_panel(s8_dir, mdir / "jobs_r2_1_berlin26_core.json", 24, s8_dir / "receipts_r2_1")
    r22_recs, aud_r22 = load_manifest_panel(s8_dir, mdir / "jobs_r2_2_mpc_matched.json", 8, s8_dir / "receipts_r2_2")
    r23_recs, aud_r23 = load_manifest_panel(s8_dir, mdir / "jobs_r2_3_berlin_static5_did.json", 12, s8_dir / "receipts_r2_3")
    r24_recs, aud_r24 = load_manifest_panel(s8_dir, mdir / "jobs_r2_4_bev_moves_complete.json", 6, s8_dir / "receipts_r2_4")
    r25_recs, aud_r25 = load_manifest_panel(s8_dir, mdir / "jobs_r2_5_midband.json", 6, s8_dir / "receipts_r2_5")
    intas_recs, aud_intas = load_crosscity_panel(s8_dir / "r2_6_crosscity" / "intas", "intas", 12)
    lust_recs, aud_lust = load_crosscity_panel(s8_dir / "r2_6_crosscity" / "lust", "lust", 12)

    audits = {
        "r2_1_berlin26_core": aud_r21,
        "r2_2_mpc_matched": aud_r22,
        "r2_3_static5_did": aud_r23,
        "r2_4_bev_moves": aud_r24,
        "r2_5_midband_lock3": aud_r25,
        "r2_6_intas12": aud_intas,
        "r2_6_lust8": aud_lust,
    }
    all_passed = all(a["passed"] for a in audits.values())
    print("=== STAGE 8 MULTI-SHARD COMPLETENESS AUDIT ===", flush=True)
    for k, a in audits.items():
        print(f"  {k:22s}: passed={a['passed']} loaded={a.get('loaded_jobs', a.get('loaded_runs'))} receipts={a['receipts_ok']}/{a['receipts_expected']} max_diff={a['max_xml_vs_traci_co2_rel_diff']*100:.4f}%", flush=True)

    # 2. Index R2.1 Berlin 26 corridors
    idx_r21: dict[tuple[str, str], dict[int, dict]] = defaultdict(dict)
    for r in r21_recs:
        idx_r21[(r["corridor_id"], r["strategy"])][int(r["seed"])] = r

    berlin26_summary: dict[str, Any] = {}
    all_cids_26 = sorted({r["corridor_id"] for r in r21_recs})
    for cid in all_cids_26:
        base = idx_r21.get((cid, "no_eco"), {})
        orig = idx_r21.get((cid, "eco_ead"), {})
        c_res = {}
        for st in sorted({s for (c, s) in idx_r21 if c == cid and s != "no_eco"}):
            c_res[st] = summarize_corridor_arm(base, idx_r21[(cid, st)], orig_by_seed=orig if st != "eco_ead" else None)
        berlin26_summary[cid] = c_res

    # Pooled Berlin group summaries matching exact cryptographic odd=dev / even=blind split!
    mitte14 = [f"berlin_mitte_c{i:02d}" for i in range(1, 15)]
    sat12 = [f"berlin_sat_c{i:02d}" for i in range(1, 13)]
    mitte_dev7 = [f"berlin_mitte_c{i:02d}" for i in (1, 3, 5, 7, 9, 11, 13)]
    mitte_blind7 = [f"berlin_mitte_c{i:02d}" for i in (2, 4, 6, 8, 10, 12, 14)]
    sat_dev6 = [f"berlin_sat_c{i:02d}" for i in (1, 3, 5, 7, 9, 11)]
    outer6 = [f"berlin_sat_c{i:02d}" for i in (2, 4, 6, 8, 10, 12)]
    dev13 = mitte_dev7 + sat_dev6
    blind13 = mitte_blind7 + outer6
    clean12 = [c for c in blind13 if c != "berlin_sat_c04"]
    clean11 = [c for c in blind13 if c not in ("berlin_sat_c04", "berlin_sat_c08")]

    def pool_group(cids: list[str], st: str) -> dict[str, Any]:
        c_d_int, c_d_nrm, c_I_int, c_I_nrm, c_ctrl, c_buf, c_int = [], [], [], [], [], [], []
        run_I_pos = run_I_tot = run_N_pos = run_N_tot = run_ead_pos = run_ead_tot = 0
        for c in cids:
            cs = berlin26_summary.get(c, {}).get(st)
            if not cs or cs["n_seeds"] == 0:
                continue
            c_d_int.append(cs["d_whole_with_internal_kg"]["mean"])
            c_d_nrm.append(cs["d_whole_normal_only_kg"]["mean"])
            c_ctrl.append(cs["d_controlled_total_kg"]["mean"])
            c_buf.append(cs["d_buffer_total_kg"]["mean"])
            c_int.append(cs["d_internal_total_kg"]["mean"])
            if st == "eco_ead":
                run_ead_pos += cs["d_whole_with_internal_kg"]["n_pos"]
                run_ead_tot += cs["d_whole_with_internal_kg"]["n"]
            else:
                run_N_pos += cs["d_whole_with_internal_kg"]["n_neg"]
                run_N_tot += cs["d_whole_with_internal_kg"]["n"]
                if "I_vs_orig_with_internal_kg" in cs:
                    c_I_int.append(cs["I_vs_orig_with_internal_kg"]["mean"])
                    c_I_nrm.append(cs["I_vs_orig_normal_only_kg"]["mean"])
                    run_I_pos += cs["I_vs_orig_with_internal_kg"]["n_pos"]
                    run_I_tot += cs["I_vs_orig_with_internal_kg"]["n"]
        return {
            "n_corridors": len(c_d_int),
            "corridor_dE_with_internal_kg": paired_summary(c_d_int),
            "corridor_dE_normal_only_kg": paired_summary(c_d_nrm),
            "corridor_dE_controlled_total_kg": paired_summary(c_ctrl),
            "corridor_dE_buffer_total_kg": paired_summary(c_buf),
            "corridor_dE_internal_total_kg": paired_summary(c_int),
            "corridor_I_vs_ead_with_internal_kg": paired_summary(c_I_int) if c_I_int else None,
            "corridor_I_vs_ead_normal_only_kg": paired_summary(c_I_nrm) if c_I_nrm else None,
            "run_level_counts": {
                "ead_adverse_runs": [run_ead_pos, run_ead_tot] if st == "eco_ead" else None,
                "I_pos_runs": [run_I_pos, run_I_tot] if run_I_tot else None,
                "N_net_saving_runs": [run_N_pos, run_N_tot] if run_N_tot else None,
            },
        }

    group_summaries = {}
    for gname, gcids in [
        ("mitte_14", mitte14), ("sat_12", sat12), ("dev_13", dev13),
        ("mitte_blind_7", mitte_blind7), ("outer_6_lock2", outer6),
        ("blind_13_all", blind13), ("blind_12_clean", clean12), ("blind_11_clean", clean11),
        ("berlin_26_all", mitte14 + sat12),
    ]:
        group_summaries[gname] = {
            st: pool_group(gcids, st)
            for st in ("eco_ead", "eco_2ch_pure_red", "eco_3ch_pregreen_only", "eco_3ch_gapguard_only", "eco_3ch_protected", "eco_glosa_opt", "eco_glosa_opt_3ch")
            if any(st in berlin26_summary.get(c, {}) for c in gcids)
        }

    # 3. Lock 2.0 Pre-Registered Scoring (6 Outer Blind Corridors: BOTH 150 kg frozen & 250 kg)
    lock2_report = {}
    pred_csv_candidates = [
        repo / "05_experiment_runs/stage8_v5_remediation_20261220/preregistration_locks/PREDICTIONS_BEFORE_EVALUATION_STAGE7.csv",
        repo / "07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release/preregistration_locks/PREDICTIONS_BEFORE_EVALUATION_STAGE7.csv",
        repo / "05_experiment_runs/stage7_ns_hardcore_20261208/w2_prereg_r2/PREDICTIONS_BEFORE_EVALUATION_STAGE7.csv",
    ]
    pred_csv = next((p for p in pred_csv_candidates if p.exists()), pred_csv_candidates[0])
    if pred_csv.exists():
        import csv as _csv
        preds = {}
        with pred_csv.open("r", encoding="utf-8") as fh:
            for row in _csv.DictReader(fh):
                preds[row["corridor_id"]] = row
        for mode_label, fld, i_fld in [
            ("with_internal", "d_whole_with_internal_kg", "I_vs_orig_with_internal_kg"),
            ("normal_only", "d_whole_normal_only_kg", "I_vs_orig_normal_only_kg"),
        ]:
            avail = [c for c in outer6 if c in preds and c in berlin26_summary and "eco_ead" in berlin26_summary[c]]
            if not avail:
                continue
            obs_ead = np.array([berlin26_summary[c]["eco_ead"][fld]["mean"] for c in avail])
            obs_3ch = np.array([berlin26_summary[c]["eco_3ch_protected"][fld]["mean"] for c in avail])
            obs_I = np.array([berlin26_summary[c]["eco_3ch_protected"][i_fld]["mean"] for c in avail])
            mode_out: dict[str, Any] = {"n": len(avail), "corridors": avail}
            for mdl, col_e, col_p, col_3, col_I in [
                ("P0_structural", "P0_2R_dW_ead_kg", "P0_2R_pcol_ead", "P0_2R_dW_3ch_kg", "P0_2R_I_kg"),
                ("P_stat_mix", "P_2R_dW_ead_mix_kg", "P_2R_pcol_ead", "P_2R_dW_3ch_mix_kg", "P_2R_I_mix_kg"),
            ]:
                prd_e = np.array([float(preds[c][col_e]) for c in avail])
                prb_e = [float(preds[c][col_p]) for c in avail]
                prd_3 = np.array([float(preds[c][col_3]) for c in avail])
                prd_I = np.array([float(preds[c][col_I]) for c in avail])
                rows_l2 = [
                    {
                        "corridor_id": avail[i],
                        "max_rho0": float(preds[avail[i]]["max_rho0"]),
                        "obs_ead_kg": round(float(obs_ead[i]), 3),
                        "pred_ead_kg": round(float(prd_e[i]), 3),
                        "obs_3ch_kg": round(float(obs_3ch[i]), 3),
                        "pred_3ch_kg": round(float(prd_3[i]), 3),
                        "obs_I_kg": round(float(obs_I[i]), 3),
                        "pred_I_kg": round(float(prd_I[i]), 3),
                        "pred_p_collapse": round(float(prb_e[i]), 5),
                    }
                    for i in range(len(avail))
                ]
                mode_out[mdl] = {
                    "rows": rows_l2,
                    "obs_ead_mean_kg": round(float(np.mean(obs_ead)), 3),
                    "pred_ead_mean_kg": round(float(np.mean(prd_e)), 3),
                    "ead_mean_rel_bias_pct": round(float((np.mean(prd_e) - np.mean(obs_ead)) / max(abs(np.mean(obs_ead)), 1e-6) * 100.0), 3),
                    "ead_per_corridor_mae_kg": round(float(np.mean(np.abs(prd_e - obs_ead))), 3),
                    "ead_per_corridor_rmse_kg": round(float(np.sqrt(np.mean((prd_e - obs_ead) ** 2))), 3),
                    "ead_zero_baseline_mae_kg": round(float(np.mean(np.abs(obs_ead))), 3),
                    "ead_mean_baseline_mae_kg": round(float(np.mean(np.abs(obs_ead - np.mean(obs_ead)))), 3),
                    "ead_spearman_r": round(float(stats.spearmanr(obs_ead, prd_e).statistic), 4) if len(avail) >= 3 else None,
                    "I_obs_mean_kg": round(float(np.mean(obs_I)), 3),
                    "I_pred_mean_kg": round(float(np.mean(prd_I)), 3),
                    "I_per_corridor_mae_kg": round(float(np.mean(np.abs(prd_I - obs_I))), 3),
                    "I_zero_baseline_mae_kg": round(float(np.mean(np.abs(obs_I))), 3),
                    "dW_3ch_mae_kg": round(float(np.mean(np.abs(prd_3 - obs_3ch))), 3),
                    "threshold_150kg_frozen": compute_brier_auroc([1 if x >= 150.0 else 0 for x in obs_ead], prb_e),
                    "threshold_250kg_posthoc": compute_brier_auroc([1 if x >= 250.0 else 0 for x in obs_ead], prb_e),
                }
            lock2_report[mode_label] = mode_out

    # 4. Panel R2.2 — Fair Matched-Scope Eco-MPC
    idx_r22: dict[tuple[str, str], dict[int, dict]] = defaultdict(dict)
    for r in r22_recs:
        idx_r22[(r["corridor_id"], r["strategy"])][int(r["seed"])] = r
    # Reuse no_eco baselines from R2.1!
    mpc_by_corr: dict[str, Any] = {}
    mpc_cids = sorted({r["corridor_id"] for r in r22_recs})
    for cid in mpc_cids:
        base = idx_r21.get((cid, "no_eco"), {})
        orig_mpc = idx_r22.get((cid, "eco_mpc_kamal"), {})
        sig100 = idx_r22.get((cid, "eco_mpc_kamal_sig100"), {})
        c_m = {}
        for st in ("eco_mpc_kamal", "eco_mpc_kamal_sig100", "eco_mpc_kamal_green", "eco_mpc_kamal_3ch"):
            if (cid, st) in idx_r22:
                s_sum = summarize_corridor_arm(base, idx_r22[(cid, st)], orig_by_seed=orig_mpc if st != "eco_mpc_kamal" else None)
                if st in ("eco_mpc_kamal_green", "eco_mpc_kamal_3ch") and sig100:
                    sh_s = sorted(set(sig100) & set(idx_r22[(cid, st)]))
                    i_fair = [sig100[s]["partition_4way"]["co2_whole_with_internal_kg"] - idx_r22[(cid, st)][s]["partition_4way"]["co2_whole_with_internal_kg"] for s in sh_s]
                    s_sum["I_vs_sig100_matched_scope_kg"] = paired_summary(i_fair)
                c_m[st] = s_sum
        mpc_by_corr[cid] = c_m

    mpc_blind13_pool = {}
    for st in ("eco_mpc_kamal", "eco_mpc_kamal_sig100", "eco_mpc_kamal_green", "eco_mpc_kamal_3ch"):
        vals_d = [mpc_by_corr[c][st]["d_whole_with_internal_kg"]["mean"] for c in blind13 if c in mpc_by_corr and st in mpc_by_corr[c] and "mean" in mpc_by_corr[c][st].get("d_whole_with_internal_kg", {})]
        vals_i_orig = [mpc_by_corr[c][st]["I_vs_orig_with_internal_kg"]["mean"] for c in blind13 if c in mpc_by_corr and st in mpc_by_corr[c] and "mean" in mpc_by_corr[c][st].get("I_vs_orig_with_internal_kg", {})]
        vals_i_fair = [mpc_by_corr[c][st]["I_vs_sig100_matched_scope_kg"]["mean"] for c in blind13 if c in mpc_by_corr and st in mpc_by_corr[c] and "mean" in mpc_by_corr[c][st].get("I_vs_sig100_matched_scope_kg", {})]
        mpc_blind13_pool[st] = {
            "dE_with_internal_kg": paired_summary(vals_d),
            "I_vs_orig_180m_kg": paired_summary(vals_i_orig) if vals_i_orig else None,
            "I_vs_sig100_matched_kg": paired_summary(vals_i_fair) if vals_i_fair else None,
        }

    # 5. Panel R2.3 — Berlin-Mitte 14 x 5-Seed Static-Signal Counterfactual DiD
    idx_r23: dict[tuple[str, str], dict[int, dict]] = defaultdict(dict)
    for r in r23_recs:
        idx_r23[(r["corridor_id"], r["strategy"])][int(r["seed"])] = r
    did_by_corr = {}
    did_ead_vals, did_3ch_vals, stat_dG_vals, act_dG_vals = [], [], [], []
    for cid in mitte14:
        b_st = idx_r23.get((cid, "no_eco"), {})
        if not b_st:
            continue
        c_d = {}
        for st in ("eco_ead", "eco_2ch_pure_red", "eco_3ch_protected"):
            if (cid, st) in idx_r23:
                c_d[st] = summarize_corridor_arm(b_st, idx_r23[(cid, st)], orig_by_seed=idx_r23.get((cid, "eco_ead")) if st != "eco_ead" else None)
        if "eco_ead" in c_d and "eco_ead" in berlin26_summary.get(cid, {}):
            # Exact paired DiD on overlapping 5 seeds (1001..1005)
            act_b = idx_r21.get((cid, "no_eco"), {})
            act_e = idx_r21.get((cid, "eco_ead"), {})
            st_e = idx_r23.get((cid, "eco_ead"), {})
            sh_s = sorted(set(act_b) & set(act_e) & set(b_st) & set(st_e))
            did_s = [
                (act_e[s]["partition_4way"]["co2_whole_with_internal_kg"] - act_b[s]["partition_4way"]["co2_whole_with_internal_kg"])
                - (st_e[s]["partition_4way"]["co2_whole_with_internal_kg"] - b_st[s]["partition_4way"]["co2_whole_with_internal_kg"])
                for s in sh_s
            ]
            c_d["DiD_actuated_minus_static5_ead_kg"] = paired_summary(did_s)
            if did_s:
                did_ead_vals.append(float(np.mean(did_s)))
            if c_d["eco_ead"]["d_G_s"]["n"] > 0:
                stat_dG_vals.append(c_d["eco_ead"]["d_G_s"]["mean"])
            if berlin26_summary[cid]["eco_ead"]["d_G_s"]["n"] > 0:
                act_dG_vals.append(berlin26_summary[cid]["eco_ead"]["d_G_s"]["mean"])
        did_by_corr[cid] = c_d

    # 6. Panel R2.4 — Complete-Boundary BEV + 1-Hz EPA MOVES/MOVESTAR
    idx_r24: dict[tuple[str, str, str], dict[int, dict]] = defaultdict(dict)
    for r in r24_recs:
        idx_r24[(r["corridor_id"], r["fleet_profile"], r["strategy"])][int(r["seed"])] = r
    bev_summary: dict[str, Any] = {}
    for cid in sorted({r["corridor_id"] for r in r24_recs}):
        bev_summary[cid] = {}
        for fp in ("berlin_2022_official", "berlin_2030_bev25", "berlin_2035_bev50", "bev_only"):
            b = idx_r24.get((cid, fp, "no_eco"), {})
            e = idx_r24.get((cid, fp, "eco_ead"), {})
            p = idx_r24.get((cid, fp, "eco_3ch_protected"), {})
            if not b:
                continue
            fp_res = {}
            for st, td in [("eco_ead", e), ("eco_3ch_protected", p)]:
                if not td:
                    continue
                s_obj = summarize_corridor_arm(b, td, orig_by_seed=e if st != "eco_ead" else None)
                sh = sorted(set(b) & set(td))
                # Vehicle on-board electrical power (strictly vehicle-side kW, NOT grid load!)
                s_obj["onboard_veh_power_kw"] = {
                    "base_peak_kw": round(float(np.mean([(b[s].get("onboard_fleet_power_kw") or {}).get("max_kw", 0.0) for s in sh])), 3),
                    "trt_peak_kw": round(float(np.mean([(td[s].get("onboard_fleet_power_kw") or {}).get("max_kw", 0.0) for s in sh])), 3),
                    "base_peak_5min_kw": round(float(np.mean([(b[s].get("onboard_fleet_power_kw") or {}).get("peak_5min_kw", 0.0) for s in sh])), 3),
                    "trt_peak_5min_kw": round(float(np.mean([(td[s].get("onboard_fleet_power_kw") or {}).get("peak_5min_kw", 0.0) for s in sh])), 3),
                    "base_p95_kw": round(float(np.mean([(b[s].get("onboard_fleet_power_kw") or {}).get("p95_kw", 0.0) for s in sh])), 3),
                    "trt_p95_kw": round(float(np.mean([(td[s].get("onboard_fleet_power_kw") or {}).get("p95_kw", 0.0) for s in sh])), 3),
                    "d_peak_kw": paired_summary([(td[s].get("onboard_fleet_power_kw") or {}).get("max_kw", 0.0) - (b[s].get("onboard_fleet_power_kw") or {}).get("max_kw", 0.0) for s in sh]),
                    "d_peak_5min_kw": paired_summary([(td[s].get("onboard_fleet_power_kw") or {}).get("peak_5min_kw", 0.0) - (b[s].get("onboard_fleet_power_kw") or {}).get("peak_5min_kw", 0.0) for s in sh]),
                    "d_p95_kw": paired_summary([(td[s].get("onboard_fleet_power_kw") or {}).get("p95_kw", 0.0) - (b[s].get("onboard_fleet_power_kw") or {}).get("p95_kw", 0.0) for s in sh]),
                }
                # 1-Hz EPA MOVESTAR passenger validation
                ms_co2 = [(td[s].get("movestar_1hz") or {}).get("co2_kg") - (b[s].get("movestar_1hz") or {}).get("co2_kg") for s in sh if b[s].get("movestar_1hz") and td[s].get("movestar_1hz")]
                ms_nox = [(td[s].get("movestar_1hz") or {}).get("nox_g") - (b[s].get("movestar_1hz") or {}).get("nox_g") for s in sh if b[s].get("movestar_1hz") and td[s].get("movestar_1hz")]
                if ms_co2:
                    s_obj["movestar_1hz_passenger"] = {
                        "d_co2_kg": paired_summary(ms_co2),
                        "d_nox_g": paired_summary(ms_nox),
                    }
                fp_res[st] = s_obj
            bev_summary[cid][fp] = fp_res

    # 7. Panel R2.5 — Prospective Lock 3.0 Mid-Saturation Band (berlin_mid_c01..c06)
    idx_r25: dict[tuple[str, str], dict[int, dict]] = defaultdict(dict)
    for r in r25_recs:
        idx_r25[(r["corridor_id"], r["strategy"])][int(r["seed"])] = r
    mid_cids = sorted({r["corridor_id"] for r in r25_recs})
    mid_reg_p = s8_dir / "r2_5_midband" / "berlin_midband_registry.json"
    mid_meta = {}
    if mid_reg_p.exists():
        for c in json.loads(mid_reg_p.read_text(encoding="utf-8")).get("corridors", []):
            mid_meta[c["corridor_id"]] = c
    mid_by_corr = {}
    for cid in mid_cids:
        b = idx_r25.get((cid, "no_eco"), {})
        e = idx_r25.get((cid, "eco_ead"), {})
        cm = {"meta": {k: mid_meta.get(cid, {}).get(k) for k in ("max_rho0", "mean_rho0", "n_actuated_tls", "length_m")}}
        for st in sorted({s for (c, s) in idx_r25 if c == cid and s != "no_eco"}):
            cm[st] = summarize_corridor_arm(b, idx_r25[(cid, st)], orig_by_seed=e if st != "eco_ead" else None)
        mid_by_corr[cid] = cm

    # 8. Panel R2.6 — Cross-City InTAS 12/12 & LuST 8/8 Complete-Boundary
    def summarize_city(recs: list[dict], modes: list[str], behs: list[str], strats: list[str]) -> dict[str, Any]:
        base_map: dict[tuple[str, str, int], dict] = {}
        trt_map: dict[tuple[str, str, str, str, int], dict] = {}
        cids_set = set()
        for r in recs:
            if r["strategy"] == "no_eco":
                base_map[(r["signal_mode"], r["behavior"], int(r["seed"]))] = r
            else:
                trt_map[(r["corridor_id"], r["signal_mode"], r["behavior"], r["strategy"], int(r["seed"]))] = r
                cids_set.add(r["corridor_id"])
        cids = sorted(cids_set)
        out_c: dict[str, Any] = {}
        for sm in modes:
            out_c[sm] = {}
            for beh in behs:
                out_c[sm][beh] = {}
                for st in strats:
                    if st == "no_eco":
                        continue
                    corr_rows = []
                    for cid in cids:
                        d_int, d_nrm, d_gpkm, i_int, i_gpkm, d_tp, d_hm, d_g = [], [], [], [], [], [], [], []
                        for sd in (1001, 1002, 1003):
                            b = base_map.get((sm, beh, sd))
                            t = trt_map.get((cid, sm, beh, st, sd))
                            e = trt_map.get((cid, sm, beh, "eco_ead", sd))
                            if b and t:
                                d_int.append(t["partition_4way"]["co2_whole_with_internal_kg"] - b["partition_4way"]["co2_whole_with_internal_kg"])
                                d_nrm.append(t["partition_4way"]["co2_whole_normal_only_kg"] - b["partition_4way"]["co2_whole_normal_only_kg"])
                                if t["co2_gpkm_with_internal"] is not None and b["co2_gpkm_with_internal"] is not None:
                                    d_gpkm.append(t["co2_gpkm_with_internal"] - b["co2_gpkm_with_internal"])
                                d_tp.append(t["teleports"] - b["teleports"])
                                d_hm.append(t["onroad_queue"]["whole_max_halting_veh"] - b["onroad_queue"]["whole_max_halting_veh"])
                                if t["signal_metrics"]["mean_green_s"] is not None and b["signal_metrics"]["mean_green_s"] is not None:
                                    d_g.append(t["signal_metrics"]["mean_green_s"] - b["signal_metrics"]["mean_green_s"])
                            if e and t and st != "eco_ead":
                                i_int.append(e["partition_4way"]["co2_whole_with_internal_kg"] - t["partition_4way"]["co2_whole_with_internal_kg"])
                                if e["co2_gpkm_with_internal"] is not None and t["co2_gpkm_with_internal"] is not None:
                                    i_gpkm.append(e["co2_gpkm_with_internal"] - t["co2_gpkm_with_internal"])
                        if d_int:
                            corr_rows.append({
                                "corridor_id": cid,
                                "d_co2_with_internal_kg": round(float(np.mean(d_int)), 3),
                                "d_co2_normal_only_kg": round(float(np.mean(d_nrm)), 3),
                                "d_gpkm_with_internal": round(float(np.mean(d_gpkm)), 4) if d_gpkm else None,
                                "I_co2_with_internal_kg": round(float(np.mean(i_int)), 3) if i_int else None,
                                "I_gpkm_with_internal": round(float(np.mean(i_gpkm)), 4) if i_gpkm else None,
                                "d_teleports": round(float(np.mean(d_tp)), 2),
                                "d_halt_max": round(float(np.mean(d_hm)), 2),
                                "d_green_s": round(float(np.mean(d_g)), 4) if d_g else None,
                            })
                    out_c[sm][beh][st] = {
                        "n_corridors": len(corr_rows),
                        "d_co2_with_internal_kg": paired_summary([x["d_co2_with_internal_kg"] for x in corr_rows]),
                        "d_co2_normal_only_kg": paired_summary([x["d_co2_normal_only_kg"] for x in corr_rows]),
                        "d_gpkm_with_internal": paired_summary([x["d_gpkm_with_internal"] for x in corr_rows]),
                        "I_co2_with_internal_kg": paired_summary([x["I_co2_with_internal_kg"] for x in corr_rows]) if st != "eco_ead" else None,
                        "I_gpkm_with_internal": paired_summary([x["I_gpkm_with_internal"] for x in corr_rows]) if st != "eco_ead" else None,
                        "d_teleports": paired_summary([x["d_teleports"] for x in corr_rows]),
                        "d_halt_max": paired_summary([x["d_halt_max"] for x in corr_rows]),
                        "d_green_s": paired_summary([x["d_green_s"] for x in corr_rows]),
                        "corridors": corr_rows,
                    }
        return out_c

    intas_summary = summarize_city(intas_recs, ["native"], ["F", "R"], ["eco_ead", "eco_2ch_pure_red", "eco_3ch_protected", "eco_glosa_opt"])
    lust_summary = summarize_city(lust_recs, ["native_fixed", "actuated_minmax"], ["F", "R"], ["eco_ead", "eco_2ch_pure_red", "eco_3ch_protected"])

    # LuST direct DiD (actuated_minmax - native_fixed)
    lust_did = {}
    for beh in ("F", "R"):
        act_c = {x["corridor_id"]: x for x in lust_summary.get("actuated_minmax", {}).get(beh, {}).get("eco_ead", {}).get("corridors", [])}
        fix_c = {x["corridor_id"]: x for x in lust_summary.get("native_fixed", {}).get(beh, {}).get("eco_ead", {}).get("corridors", [])}
        sh_c = sorted(set(act_c) & set(fix_c))
        lust_did[beh] = {
            "n_corridors": len(sh_c),
            "DiD_d_co2_with_internal_kg": paired_summary([act_c[c]["d_co2_with_internal_kg"] - fix_c[c]["d_co2_with_internal_kg"] for c in sh_c]),
            "DiD_d_gpkm_with_internal": paired_summary([act_c[c]["d_gpkm_with_internal"] - fix_c[c]["d_gpkm_with_internal"] for c in sh_c]),
            "DiD_d_green_s": paired_summary([act_c[c]["d_green_s"] - fix_c[c]["d_green_s"] for c in sh_c if act_c[c]["d_green_s"] is not None and fix_c[c]["d_green_s"] is not None]),
        }

    manifest = {
        "stage": "stage8_v5_master_manifest",
        "schema_version": "v5_complete_boundary_20261220",
        "all_audits_passed": all_passed,
        "audits": audits,
        "r2_1_group_summaries": group_summaries,
        "r2_1_berlin26_by_corridor": berlin26_summary,
        "r2_1_lock2_outer6_audit": lock2_report,
        "r2_2_mpc_blind13_pooled": mpc_blind13_pool,
        "r2_2_mpc_by_corridor": mpc_by_corr,
        "r2_3_berlin14_static5_did_pooled": {
            "DiD_actuated_minus_static5_ead_kg": paired_summary(did_ead_vals),
            "static5_d_G_s": paired_summary(stat_dG_vals),
            "actuated_d_G_s": paired_summary(act_dG_vals),
        },
        "r2_3_berlin14_static5_by_corridor": did_by_corr,
        "r2_4_bev_and_movestar": bev_summary,
        "r2_5_midband_lock3": mid_by_corr,
        "r2_6_intas12_complete": intas_summary,
        "r2_6_lust8_complete": lust_summary,
        "r2_6_lust8_did": lust_did,
    }

    out_p = s8_dir / "STAGE8_V5_MASTER_MANIFEST.json"
    tmp = out_p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    os.replace(tmp, out_p)
    print(f"WROTE {out_p} ({out_p.stat().st_size:,} bytes) | all_audits_passed={all_passed}", flush=True)
    if not all_passed and not args.allow_partial:
        sys.exit(2)


if __name__ == "__main__":
    main()
