#!/usr/bin/env python3
"""Stage 7 — Authoritative Master Verification & Statistical Audit Manifest Generator (v2).

Produces `STAGE7_MASTER_VERIFICATION_MANIFEST.json` with ZERO cherry-picking,
ZERO shortcuts, and ZERO manual numbers:
  1. Cryptographic SHA-256 verification of all frozen immutable artifacts
     (stage1_2, Stage 3 lock JSON & predictions CSV, Stage 7 Lock 2.0 & predictions CSV).
  2. AST/regex-extracted Code-to-Methods parameter table (Audit B1 closure).
  3. Exact multi-seed statistics (mean, SD, median, IQR, Clopper-Pearson 95% CI,
     10,000-resample paired bootstrap 95% CI, exact Wilcoxon two-sided/one-sided,
     exact McNemar, conditional non-collapsed mean/SD, and paired I = orig - corr) for:
       - W1.1   c01 n=20 seeds x 5 strategies (+ three_channel G_s/h_late_s/L4_s/Qx)
       - W1.1B  c01 n=15 2D (load x p_eff) phase diagram (825 runs)
       - W1.2   Berlin-Mitte 14 corridors x n=5 x 5 strategies (pure Ch.3 B2 decomp)
       - W1.3a  GLOSA 14 corridors x n=5 (210 runs)
       - W1.3b  c01 n=10 GLOSA + Kamal(2013) EcoMPC (60 runs)
       - W1.3c  Kamal(2013) EcoMPC 14 corridors x n=3 (126 runs)
       - W1.4a/b c01 n=10 & c08 n=5 BEV(0-100%) + 1-Hz MOVESTAR + peak kW + bus CO2 + NOx + car-vs-bus equity
       - W1.5A  InTAS 12/12 x n=3 (F & R, 294 runs, explicit F s=1001 tp=133 disclosure)
       - W1.5B  Bounded L-BFGS-B 5-fold CV w_sg(c) calibration
       - W2.2   Full-Berlin SatDev 6 corridors x n=5 (210 runs) + MPC (54 runs)
       - W2.4   BLIND SatHoldout 6 corridors x n=5 (210 runs) + MPC (54 runs)
                + COMBINED n=13 Independent Blind Berlin Panel (V2 Blind7 + SatHoldout,
                  ALL_13 and CLEAN_12 excl. baseline-jammed sat_c04, AUROC + Spearman)
       - W3     Berlin 1% Robbins-Monro MSA multi-seed equilibrium + dual residuals
       - W4.1A  Luxembourg LuST native_fixed vs actuated_minmax causal DiD (8 corridors x 3 seeds)
       - W4.1B  Leipzig + Los Angeles WSC n=5 + LA pt_asc causal sweep + Eq.(2) elasticity fits
       - W4.1C  Berlin 14-corridor native ACT vs baseline-mean-matched STAT causal DiD (+ 2-city n=21 sign test)
       - W4.2   Advisory compliance (p, c_exec, 1s lag, 0.5 m/s noise, 195 runs)
       - W4.3   Checks A (1-signal) & B (c08 internal-junction lane audit)
       - W4.4   Audit D6 same-engine InTAS pure-micro DTA R vs dimensionless f_v proxy R
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt_mod
import hashlib
import json
import math
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats

EXPECTED_HASHES = {
    "frozen_stage1_2": (
        "scripts/stage1_breakthrough/stage1_2_physics_optimal_controllers.py",
        "86509c486368dcc805b92964ee0f497b3fa8bae9c9c66a551ea6aa76737049d3",
    ),
    "frozen_stage3_lock_json": (
        "05_experiment_runs/stage3_breakthrough_20261204/preregistration_freeze_v1/PREREGISTRATION_FREEZE_STAGE3.json",
        "ad6c95da60ae71d19160e247cec55436cffd7472589f289ab5419ea34c7577c1",
    ),
    "frozen_stage3_predictions_csv": (
        "05_experiment_runs/stage3_breakthrough_20261204/preregistration_freeze_v1/PREDICTIONS_BEFORE_EVALUATION.csv",
        "5f017b33c5c8e156e24b73b41d532fcd6d7bd05381547c97df62a89922f27abc",
    ),
    "frozen_stage7_lock": (
        "05_experiment_runs/stage7_ns_hardcore_20261208/PREREGISTRATION_FREEZE_STAGE7.json",
        "66e67081dc706f107451d0cafdbcecdb84f02898c63124605f8b16db9ddeac9e",
    ),
    "frozen_stage7_predictions_csv": (
        "05_experiment_runs/stage7_ns_hardcore_20261208/PREDICTIONS_BEFORE_EVALUATION_STAGE7.csv",
        "86246b92ddef6ffd47786cc47d1fe59c19b041fb6f60418c776daf79057b5fd0",
    ),
}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> list[float]:
    if n <= 0:
        return [0.0, 1.0]
    lo = 0.0 if k == 0 else float(stats.beta.ppf(alpha / 2.0, k, n - k + 1))
    hi = 1.0 if k == n else float(stats.beta.ppf(1.0 - alpha / 2.0, k + 1, n - k))
    return [round(lo, 4), round(hi, 4)]


def exact_mcnemar_p(a: list[bool], b: list[bool]) -> float:
    b01 = sum((not x) and y for x, y in zip(a, b))
    b10 = sum(x and (not y) for x, y in zip(a, b))
    nd = b01 + b10
    if nd == 0:
        return 1.0
    return float(stats.binomtest(min(b01, b10), nd, 0.5).pvalue)


def exact_auroc(y_bin: list[int], scores: list[float]) -> float | None:
    pos = [s for y, s in zip(y_bin, scores) if y == 1]
    neg = [s for y, s in zip(y_bin, scores) if y == 0]
    if not pos or not neg:
        return None
    wins = 0.0
    for sp in pos:
        for sn in neg:
            if sp > sn:
                wins += 1.0
            elif sp == sn:
                wins += 0.5
    return round(wins / (len(pos) * len(neg)), 4)


def boot_ci(vals: list[float], n_boot: int = 10000, seed: int = 20261208) -> list[float]:
    arr = np.asarray(vals, dtype=np.float64)
    if arr.size == 0:
        return [math.nan, math.nan]
    if arr.size == 1:
        v = round(float(arr[0]), 4)
        return [v, v]
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, arr.size, size=(n_boot, arr.size))
    m = arr[idx].mean(axis=1)
    return [round(float(np.percentile(m, 2.5)), 4), round(float(np.percentile(m, 97.5)), 4)]


def safe_wilcoxon(vals: list[float], alt: str = "two-sided") -> float | None:
    arr = np.asarray(vals, dtype=np.float64)
    arr = arr[np.isfinite(arr)]
    if arr.size == 0 or np.all(np.abs(arr) < 1e-12):
        return None
    try:
        return round(float(stats.wilcoxon(arr, alternative=alt, method="exact").pvalue), 8)
    except Exception:
        try:
            return round(float(stats.wilcoxon(arr, alternative=alt).pvalue), 8)
        except Exception:
            return None


def safe_spearman(x: list[float], y: list[float]) -> dict[str, Any]:
    xa = np.asarray(x, dtype=np.float64)
    ya = np.asarray(y, dtype=np.float64)
    if xa.size < 3 or np.std(xa) == 0 or np.std(ya) == 0:
        return {"n": int(xa.size), "rho": None, "p2": None}
    rho, p = stats.spearmanr(xa, ya)
    return {
        "n": int(xa.size),
        "rho": round(float(rho), 4) if np.isfinite(rho) else None,
        "p2": round(float(p), 6) if np.isfinite(p) else None,
    }


def desc(vals: list[float], nd: int = 3) -> dict[str, Any]:
    arr = np.asarray([x for x in vals if x is not None and np.isfinite(x)], dtype=np.float64)
    if arr.size == 0:
        return {"n": 0}
    q25, q50, q75 = np.percentile(arr, [25, 50, 75])
    return {
        "n": int(arr.size),
        "mean": round(float(arr.mean()), nd),
        "sd": round(float(arr.std(ddof=1)), nd) if arr.size > 1 else 0.0,
        "median": round(float(q50), nd),
        "iqr": [round(float(q25), nd), round(float(q75), nd)],
        "min": round(float(arr.min()), nd),
        "max": round(float(arr.max()), nd),
        "boot95": boot_ci(arr.tolist()),
        "n_pos": int(np.sum(arr > 0)),
        "n_neg": int(np.sum(arr < 0)),
        "wilcoxon_p2": safe_wilcoxon(arr.tolist(), "two-sided"),
    }


def collect_json_runs(d: Path, pattern: str = "run_summary.json") -> list[dict[str, Any]]:
    out = []
    if not d.exists():
        return out
    for p in sorted(d.rglob(pattern)):
        try:
            obj = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(obj, dict) and obj.get("stage7_schema") == 1:
                obj["__relpath"] = str(p.relative_to(d))
                out.append(obj)
        except Exception:
            pass
    return out


def is_col_strict(r: dict[str, Any], thresh: int = 50) -> bool:
    return int(r.get("waiting_end", 0)) >= thresh


def is_col_comp(r: dict[str, Any], base_r: dict[str, Any] | None = None, we_th: int = 50, dco2_th: float = 250.0) -> bool:
    if int(r.get("waiting_end", 0)) >= we_th:
        return True
    if base_r is not None:
        dw = float(r["partition"]["co2_whole_kg"]) - float(base_r["partition"]["co2_whole_kg"])
        if dw >= dco2_th:
            return True
    return False


def verify_hashes(repo: Path) -> dict[str, Any]:
    res = {}
    for k, (rel, exp) in EXPECTED_HASHES.items():
        p = repo / rel
        if not p.exists():
            if k == "frozen_stage7_lock":
                alt = repo / "05_experiment_runs/stage7_ns_hardcore_20261208/preregistration_freeze_stage7/PREREGISTRATION_FREEZE_STAGE7.json"
                if alt.exists():
                    p = alt
        if p.exists():
            got = sha256_file(p)
            res[k] = {"path": str(p), "expected": exp, "actual": got, "match": got == exp}
        else:
            res[k] = {"path": str(p), "expected": exp, "actual": None, "match": False, "note": "not_found_on_this_host"}
    return res


def extract_code_params(repo: Path) -> dict[str, Any]:
    """Audit B1: extract key literal parameters directly from source code."""
    out: dict[str, Any] = {}
    s12 = repo / "scripts/stage1_breakthrough/stage1_2_physics_optimal_controllers.py"
    if s12.exists():
        txt = s12.read_text(encoding="utf-8", errors="replace")
        out["stage1_2_sha256"] = sha256_file(s12)
        out["stage1_2_key_lines"] = [
            f"L{i+1}: {ln.strip()}" for i, ln in enumerate(txt.splitlines())
            if re.search(r"v_glide_min|a_max|pre_green|gap_guard|headway|7\.0|7\.5|4\.5|2\.6|120\.0", ln)
        ][:50]
        em_hits = sorted(set(re.findall(r"HBEFA4/[A-Za-z0-9_\-/]+", txt)))
        out["stage1_2_hbefa_classes_count"] = len(em_hits)
        out["stage1_2_hbefa_classes"] = em_hits
    s21 = repo / "scripts/stage2_breakthrough/stage2_1_berlin_outer_loop_coupler.py"
    if s21.exists():
        txt = s21.read_text(encoding="utf-8", errors="replace")
        out["stage2_1_tol_lines"] = [
            f"L{i+1}: {ln.strip()}" for i, ln in enumerate(txt.splitlines())
            if re.search(r"\btol\b|0\.01|w_sg|0\.15|0\.65|0\.75|flow_cap", ln)
        ][:25]
    hmap = repo / "04_simulation_assets/emissions/hbefa42_exact_emissions_map.json"
    if hmap.exists():
        try:
            hm = json.loads(hmap.read_text(encoding="utf-8"))
            out["hbefa42_map_classes_count"] = len(hm.get("classes", {}))
            out["hbefa42_map_classes"] = sorted(hm.get("classes", {}).keys())
        except Exception as e:
            out["hbefa42_map_err"] = str(e)
    return out


def audit_panel_vs_base(
    runs: list[dict[str, Any]],
    strategies: list[str],
    we_th: int = 50,
    group_fn=None,
    pairs: list[tuple[str, str, str]] | None = None,
    include_three_channel: bool = False,
) -> dict[str, Any]:
    by_cs: dict[tuple[str, int], dict[str, dict]] = defaultdict(dict)
    for r in runs:
        by_cs[(r["corridor_id"], int(r["seed"]))][r["strategy"]] = r
    cids = sorted({c for c, _ in by_cs})
    per_cor = {}
    for cid in cids:
        seeds = sorted(s for c, s in by_cs if c == cid and "no_eco" in by_cs[(c, s)])
        if not seeds:
            continue
        crec: dict[str, Any] = {"n_seeds": len(seeds), "seeds": seeds, "strategies": {}, "contrasts": {}}
        base_runs = [by_cs[(cid, s)]["no_eco"] for s in seeds]
        base_col_s = [is_col_strict(r, we_th) for r in base_runs]
        crec["base_col_strict"] = sum(base_col_s)
        crec["base_we_max"] = max(int(r.get("waiting_end", 0)) for r in base_runs)
        crec["base_whole_mean_kg"] = round(float(np.mean([r["partition"]["co2_whole_kg"] for r in base_runs])), 3)
        crec["base_micro_mean_kg"] = round(float(np.mean([r["partition"]["co2_micro_kg"] for r in base_runs])), 3)
        for st in strategies:
            ss = [s for s in seeds if st in by_cs[(cid, s)]]
            if not ss:
                continue
            dw = [by_cs[(cid, s)][st]["partition"]["co2_whole_kg"] - by_cs[(cid, s)]["no_eco"]["partition"]["co2_whole_kg"] for s in ss]
            dm = [by_cs[(cid, s)][st]["partition"]["co2_micro_kg"] - by_cs[(cid, s)]["no_eco"]["partition"]["co2_micro_kg"] for s in ss]
            cs_flags = [is_col_strict(by_cs[(cid, s)][st], we_th) for s in ss]
            cc_flags = [is_col_comp(by_cs[(cid, s)][st], by_cs[(cid, s)]["no_eco"], we_th) for s in ss]
            b_flags = [is_col_strict(by_cs[(cid, s)]["no_eco"], we_th) for s in ss]
            dw_nc = [
                by_cs[(cid, s)][st]["partition"]["co2_whole_kg"] - by_cs[(cid, s)]["no_eco"]["partition"]["co2_whole_kg"]
                for s, bf, cf in zip(ss, b_flags, cc_flags) if (not bf) and (not cf)
            ]
            dtl = [
                (by_cs[(cid, s)][st].get("trips") or {}).get("timeloss_veh_s", math.nan)
                - (by_cs[(cid, s)]["no_eco"].get("trips") or {}).get("timeloss_veh_s", math.nan)
                for s in ss
            ]
            srec = {
                "n": len(ss),
                "col_strict": sum(cs_flags),
                "col_strict_cp95": clopper_pearson(sum(cs_flags), len(ss)),
                "col_comp": sum(cc_flags),
                "col_comp_cp95": clopper_pearson(sum(cc_flags), len(ss)),
                "mcnemar_strict_vs_base": round(exact_mcnemar_p(b_flags, cs_flags), 8) if st != "no_eco" else None,
                "dW": desc(dw, 3),
                "dM": desc(dm, 3),
                "dW_uncol": desc(dw_nc, 3),
                "d_timeloss_veh_s": desc(dtl, 1),
                "collisions_sum": int(sum(int(by_cs[(cid, s)][st].get("collisions", 0)) for s in ss)),
                "teleports_sum": int(sum(int(by_cs[(cid, s)][st].get("teleports", 0)) for s in ss)),
            }
            if include_three_channel:
                tc_out = {}
                for tk in ("G_s", "h_late_s", "L4_s", "Qx"):
                    tv = [(by_cs[(cid, s)][st].get("three_channel") or {}).get(tk) for s in ss]
                    bv = [(by_cs[(cid, s)]["no_eco"].get("three_channel") or {}).get(tk) for s in ss]
                    dv = [t - b for t, b in zip(tv, bv) if t is not None and b is not None]
                    if dv:
                        tc_out[f"d_{tk}_mean"] = round(float(np.mean(dv)), 4)
                        tc_out[f"d_{tk}_med"] = round(float(np.median(dv)), 4)
                srec["three_channel_delta"] = tc_out
            crec["strategies"][st] = srec

        if pairs:
            for pname, st_a, st_b in pairs:
                ss = [s for s in seeds if st_a in by_cs[(cid, s)] and st_b in by_cs[(cid, s)]]
                if ss:
                    diffs = [
                        by_cs[(cid, s)][st_a]["partition"]["co2_whole_kg"]
                        - by_cs[(cid, s)][st_b]["partition"]["co2_whole_kg"]
                        for s in ss
                    ]
                    crec["contrasts"][pname] = desc(diffs, 3)
        per_cor[cid] = crec

    groups: dict[str, Any] = {}
    if group_fn is not None:
        gmap = group_fn(cids, per_cor)
        for gname, gcids in gmap.items():
            grec: dict[str, Any] = {"n_corridors": len(gcids), "corridors": gcids, "strategies": {}, "contrasts": {}}
            for st in strategies:
                c_means = [per_cor[c]["strategies"][st]["dW"]["mean"] for c in gcids if c in per_cor and st in per_cor[c]["strategies"]]
                c_meds = [per_cor[c]["strategies"][st]["dW"]["median"] for c in gcids if c in per_cor and st in per_cor[c]["strategies"]]
                c_uncol = [per_cor[c]["strategies"][st]["dW_uncol"]["mean"] for c in gcids if c in per_cor and st in per_cor[c]["strategies"] and per_cor[c]["strategies"][st]["dW_uncol"]["n"] > 0]
                all_dw = []
                for c in gcids:
                    for s in per_cor.get(c, {}).get("seeds", []):
                        if st in by_cs[(c, s)]:
                            all_dw.append(by_cs[(c, s)][st]["partition"]["co2_whole_kg"] - by_cs[(c, s)]["no_eco"]["partition"]["co2_whole_kg"])
                tot_n = sum(per_cor[c]["strategies"][st]["n"] for c in gcids if c in per_cor and st in per_cor[c]["strategies"])
                tot_cs = sum(per_cor[c]["strategies"][st]["col_strict"] for c in gcids if c in per_cor and st in per_cor[c]["strategies"])
                tot_cc = sum(per_cor[c]["strategies"][st]["col_comp"] for c in gcids if c in per_cor and st in per_cor[c]["strategies"])
                if c_means:
                    grec["strategies"][st] = {
                        "corridor_mean_dW": desc(c_means, 3),
                        "corridor_median_dW": desc(c_meds, 3),
                        "corridor_uncol_dW": desc(c_uncol, 3),
                        "pooled_runs_dW": desc(all_dw, 3),
                        "n_save_corridors_mean": int(sum(x < 0 for x in c_means)),
                        "n_save_corridors_med": int(sum(x < 0 for x in c_meds)),
                        "runs_col_strict": f"{tot_cs}/{tot_n}",
                        "runs_col_strict_rate": round(tot_cs / max(tot_n, 1), 4),
                        "runs_col_strict_cp95": clopper_pearson(tot_cs, tot_n),
                        "runs_col_comp": f"{tot_cc}/{tot_n}",
                        "runs_col_comp_rate": round(tot_cc / max(tot_n, 1), 4),
                        "runs_col_comp_cp95": clopper_pearson(tot_cc, tot_n),
                    }
            if pairs:
                for pname, st_a, st_b in pairs:
                    cm = [per_cor[c]["contrasts"][pname]["mean"] for c in gcids if c in per_cor and pname in per_cor[c]["contrasts"]]
                    cmed = [per_cor[c]["contrasts"][pname]["median"] for c in gcids if c in per_cor and pname in per_cor[c]["contrasts"]]
                    ar = []
                    for c in gcids:
                        for s in per_cor.get(c, {}).get("seeds", []):
                            if st_a in by_cs[(c, s)] and st_b in by_cs[(c, s)]:
                                ar.append(by_cs[(c, s)][st_a]["partition"]["co2_whole_kg"] - by_cs[(c, s)][st_b]["partition"]["co2_whole_kg"])
                    if cm:
                        grec["contrasts"][pname] = {
                            "corridor_mean": desc(cm, 3),
                            "corridor_median": desc(cmed, 3),
                            "pooled_runs": desc(ar, 3),
                            "corridor_sign_p2": round(float(stats.binomtest(sum(x > 0 for x in cm), len(cm), 0.5).pvalue), 8),
                            "run_sign_p2": round(float(stats.binomtest(sum(x > 0 for x in ar), len(ar), 0.5).pvalue), 12),
                        }
            groups[gname] = grec
    return {"n_runs": len(runs), "n_corridors": len(cids), "per_corridor": per_cor, "groups": groups}


def audit_w1_1b_phase2d(root: Path) -> dict[str, Any] | None:
    runs = collect_json_runs(root / "w1_1b_c01_phase2d_15seed")
    if not runs:
        return None
    by_sc_base: dict[tuple[float, int], dict] = {}
    cells: dict[tuple[float, float, str], list[dict]] = defaultdict(list)
    for r in runs:
        sc = round(float(r["demand_scale"]), 3)
        pen = round(float(r["penetration"]), 3)
        st = r["strategy"]
        sd = int(r["seed"])
        if st == "no_eco":
            by_sc_base[(sc, sd)] = r
        cells[(sc, pen, st)].append(r)
    out_cells = {}
    totals = defaultdict(lambda: [0, 0])  # [col, n]
    for (sc, pen, st), lst in sorted(cells.items()):
        lst = sorted(lst, key=lambda x: int(x["seed"]))
        cols = [is_col_strict(r, 50) for r in lst]
        totals[st][0] += sum(cols)
        totals[st][1] += len(cols)
        dw = [
            r["partition"]["co2_whole_kg"] - by_sc_base[(sc, int(r["seed"]))]["partition"]["co2_whole_kg"]
            for r in lst if (sc, int(r["seed"])) in by_sc_base
        ]
        dw_nc = [
            r["partition"]["co2_whole_kg"] - by_sc_base[(sc, int(r["seed"]))]["partition"]["co2_whole_kg"]
            for r in lst
            if (sc, int(r["seed"])) in by_sc_base
            and (not is_col_strict(r, 50))
            and (not is_col_strict(by_sc_base[(sc, int(r["seed"]))], 50))
        ]
        key = f"sc{sc:.2f}_p{pen:.2f}_{st}"
        out_cells[key] = {
            "demand_scale": sc,
            "penetration": pen,
            "strategy": st,
            "n": len(lst),
            "col_strict": sum(cols),
            "col_rate": round(sum(cols) / max(len(cols), 1), 4),
            "col_cp95": clopper_pearson(sum(cols), len(cols)),
            "dW": desc(dw, 3) if st != "no_eco" else None,
            "dW_uncol": desc(dw_nc, 3) if st != "no_eco" else None,
        }
    return {
        "n_runs": len(runs),
        "totals_by_strategy": {
            st: {"col": c, "n": n, "rate": round(c / max(n, 1), 4), "cp95": clopper_pearson(c, n)}
            for st, (c, n) in sorted(totals.items())
        },
        "cells": out_cells,
    }


def audit_w1_4_equity(root: Path, sub: str) -> dict[str, Any] | None:
    runs = collect_json_runs(root / sub)
    if not runs:
        return None
    by_fs: dict[tuple[str, int], dict[str, dict]] = defaultdict(dict)
    for r in runs:
        by_fs[(r["fleet_profile"], int(r["seed"]))][r["strategy"]] = r
    out: dict[str, Any] = {"n_runs": len(runs), "fleets": {}}
    for fl in sorted({k[0] for k in by_fs}):
        seeds = sorted(s for f, s in by_fs if f == fl and "no_eco" in by_fs[(f, s)])
        frec: dict[str, Any] = {"n_seeds": len(seeds), "strategies": {}}
        base_cols = [is_col_strict(by_fs[(fl, s)]["no_eco"], 50) for s in seeds]
        frec["base_col_strict"] = f"{sum(base_cols)}/{len(seeds)}"
        for st in ["eco_ead", "eco_3ch_protected"]:
            ss = [s for s in seeds if st in by_fs[(fl, s)]]
            if not ss:
                continue
            def pct(fn):
                vals = []
                for s in ss:
                    b = fn(by_fs[(fl, s)]["no_eco"])
                    t = fn(by_fs[(fl, s)][st])
                    if b is not None and t is not None and abs(b) > 1e-9:
                        vals.append(100.0 * (t - b) / b)
                return desc(vals, 3)
            def diff(fn):
                vals = []
                for s in ss:
                    b = fn(by_fs[(fl, s)]["no_eco"])
                    t = fn(by_fs[(fl, s)][st])
                    if b is not None and t is not None:
                        vals.append(float(t) - float(b))
                return desc(vals, 3)
            cols = [is_col_strict(by_fs[(fl, s)][st], 50) for s in ss]
            frec["strategies"][st] = {
                "n": len(ss),
                "col_strict": f"{sum(cols)}/{len(ss)}",
                "col_strict_cp95": clopper_pearson(sum(cols), len(ss)),
                "co2_whole_pct": pct(lambda r: r["partition"].get("co2_whole_kg")),
                "co2_whole_dkg": diff(lambda r: r["partition"].get("co2_whole_kg")),
                "elec_whole_kwh_pct": pct(lambda r: r["partition"].get("elec_whole_kwh")),
                "peak_5min_kw_pct": pct(lambda r: (r.get("grid_power_kw") or {}).get("peak_5min_kw")),
                "peak_1min_kw_pct": pct(lambda r: (r.get("grid_power_kw") or {}).get("peak_1min_kw")),
                "bus_co2_pct": pct(lambda r: (r.get("by_vclass") or {}).get("bus", {}).get("co2_kg")),
                "bus_co2_dkg": diff(lambda r: (r.get("by_vclass") or {}).get("bus", {}).get("co2_kg")),
                "heavy_nox_pct": pct(lambda r: (
                    ((r.get("by_vclass") or {}).get("bus", {}).get("nox_g", 0.0))
                    + ((r.get("by_vclass") or {}).get("truck", {}).get("nox_g", 0.0))
                    + ((r.get("by_vclass") or {}).get("delivery", {}).get("nox_g", 0.0))
                )),
                "all_nox_pct": pct(lambda r: r["partition"].get("nox_whole_g")),
                "moves_pc_co2_pct": pct(lambda r: (r.get("movestar_1hz") or {}).get("co2_kg")),
                "pc_timeloss_pct": pct(lambda r: (r.get("trips") or {}).get("pc_timeloss_s")),
                "bus_timeloss_pct": pct(lambda r: (r.get("trips") or {}).get("bus_timeloss_s")),
                "pc_timeloss_per_trip_s": diff(lambda r: (
                    (r.get("trips") or {}).get("pc_timeloss_s", 0.0) / max((r.get("trips") or {}).get("pc_trips", 1), 1)
                )),
                "bus_timeloss_per_trip_s": diff(lambda r: (
                    (r.get("trips") or {}).get("bus_timeloss_s", 0.0) / max((r.get("trips") or {}).get("bus_trips", 1), 1)
                )),
            }
        out["fleets"][fl] = frec
    return out


def audit_w1_5a_intas(root: Path) -> dict[str, Any] | None:
    runs = collect_json_runs(root / "w1_5a_intas12_3seed", "intas_run_summary.json")
    if not runs:
        return None
    base_by_bs: dict[tuple[str, int], dict] = {}
    treat: dict[tuple[str, str, int], dict[str, dict]] = defaultdict(dict)
    for r in runs:
        beh = r["behavior"]
        sd = int(r["seed"])
        cid = r["corridor_id"]
        st = r["strategy"]
        if cid == "ALL_BASELINE" or st == "no_eco":
            if cid == "ALL_BASELINE":
                base_by_bs[(beh, sd)] = r
            else:
                treat[(beh, cid, sd)]["no_eco"] = r
        else:
            treat[(beh, cid, sd)][st] = r

    out: dict[str, Any] = {
        "n_runs": len(runs),
        "shared_baselines": {
            f"{beh}_s{sd}": {
                "co2_gpkm_whole": r.get("co2_gpkm_whole"),
                "co2_whole_kg": r["partition"].get("co2_whole_kg"),
                "teleports": r.get("teleports"),
                "waiting_end": r.get("waiting_end"),
            }
            for (beh, sd), r in sorted(base_by_bs.items())
        },
        "behaviors": {},
    }
    strats = ["eco_ead", "eco_glosa_opt", "eco_2ch_pure_red", "eco_3ch_protected"]
    for beh in ("F", "R"):
        cids = sorted({c for b, c, _ in treat if b == beh})
        per_c = {}
        for cid in cids:
            seeds = sorted(s for b, c, s in treat if b == beh and c == cid)
            crec: dict[str, Any] = {"seeds": seeds, "strategies": {}, "contrasts": {}}
            for st in strats:
                d_gpkm, d_whole, raw_micro = [], [], []
                for s in seeds:
                    if st in treat[(beh, cid, s)] and (beh, s) in base_by_bs:
                        tr = treat[(beh, cid, s)][st]
                        br = base_by_bs[(beh, s)]
                        d_gpkm.append(float(tr["co2_gpkm_whole"]) - float(br["co2_gpkm_whole"]))
                        d_whole.append(float(tr["partition"]["co2_whole_kg"]) - float(br["partition"]["co2_whole_kg"]))
                        raw_micro.append(float(tr["partition"]["co2_micro_kg"]))
                if d_gpkm:
                    crec["strategies"][st] = {
                        "d_gpkm_whole": desc(d_gpkm, 4),
                        "d_whole_kg": desc(d_whole, 2),
                        "raw_micro_kg_mean": round(float(np.mean(raw_micro)), 3),
                    }
            # Direct paired contrasts (no baseline micro offset needed!)
            for cname, sa, sb in [
                ("I_ead_minus_3ch", "eco_ead", "eco_3ch_protected"),
                ("I_pureRed_minus_3ch", "eco_2ch_pure_red", "eco_3ch_protected"),
                ("I_glosa_minus_3ch", "eco_glosa_opt", "eco_3ch_protected"),
            ]:
                dm, dg = [], []
                for s in seeds:
                    if sa in treat[(beh, cid, s)] and sb in treat[(beh, cid, s)]:
                        dm.append(float(treat[(beh, cid, s)][sa]["partition"]["co2_micro_kg"]) - float(treat[(beh, cid, s)][sb]["partition"]["co2_micro_kg"]))
                        dg.append(float(treat[(beh, cid, s)][sa]["co2_gpkm_whole"]) - float(treat[(beh, cid, s)][sb]["co2_gpkm_whole"]))
                if dm:
                    crec["contrasts"][cname] = {"d_micro_kg": desc(dm, 3), "d_gpkm_whole": desc(dg, 4)}
            per_c[cid] = crec

        grp_c = {}
        for cname, sa, sb in [
            ("I_ead_minus_3ch", "eco_ead", "eco_3ch_protected"),
            ("I_pureRed_minus_3ch", "eco_2ch_pure_red", "eco_3ch_protected"),
            ("I_glosa_minus_3ch", "eco_glosa_opt", "eco_3ch_protected"),
        ]:
            c_dm = [per_c[c]["contrasts"][cname]["d_micro_kg"]["mean"] for c in cids if cname in per_c[c]["contrasts"]]
            c_dg = [per_c[c]["contrasts"][cname]["d_gpkm_whole"]["mean"] for c in cids if cname in per_c[c]["contrasts"]]
            r_dm, r_dg = [], []
            for c in cids:
                for s in per_c[c]["seeds"]:
                    if sa in treat[(beh, c, s)] and sb in treat[(beh, c, s)]:
                        r_dm.append(float(treat[(beh, c, s)][sa]["partition"]["co2_micro_kg"]) - float(treat[(beh, c, s)][sb]["partition"]["co2_micro_kg"]))
                        r_dg.append(float(treat[(beh, c, s)][sa]["co2_gpkm_whole"]) - float(treat[(beh, c, s)][sb]["co2_gpkm_whole"]))
            grp_c[cname] = {
                "corridor_d_micro_kg": desc(c_dm, 3),
                "pooled_run_d_micro_kg": desc(r_dm, 3),
                "corridor_d_gpkm_whole": desc(c_dg, 4),
                "pooled_run_d_gpkm_whole": desc(r_dg, 4),
            }
        grp_s = {}
        for st in strats:
            c_dg = [per_c[c]["strategies"][st]["d_gpkm_whole"]["mean"] for c in cids if st in per_c[c]["strategies"]]
            r_dg = []
            for c in cids:
                for s in per_c[c]["seeds"]:
                    if st in treat[(beh, c, s)] and (beh, s) in base_by_bs:
                        r_dg.append(float(treat[(beh, c, s)][st]["co2_gpkm_whole"]) - float(base_by_bs[(beh, s)]["co2_gpkm_whole"]))
            if c_dg:
                grp_s[st] = {"corridor_d_gpkm_whole": desc(c_dg, 4), "pooled_run_d_gpkm_whole": desc(r_dg, 4)}
        out["behaviors"][beh] = {"n_corridors": len(cids), "per_corridor": per_c, "group_strategies": grp_s, "group_contrasts": grp_c}
    return out


def audit_w4_1a_lust(root: Path) -> dict[str, Any] | None:
    runs = collect_json_runs(root / "w4_1a_lust", "lust_run_summary.json")
    if not runs:
        return None
    modes = sorted({r.get("signal_mode", "") for r in runs})
    by_key: dict[tuple[str, str, str, int], dict[str, dict]] = defaultdict(dict)
    base_map: dict[tuple[str, str, int], dict] = {}
    for r in runs:
        sm = r.get("signal_mode", "")
        beh = r.get("behavior", "F")
        cid = r["corridor_id"]
        sd = int(r["seed"])
        st = r["strategy"]
        if cid == "ALL_BASELINE":
            base_map[(sm, beh, sd)] = r
        else:
            by_key[(sm, beh, cid, sd)][st] = r
    out: dict[str, Any] = {"n_files_total": len(runs), "signal_modes_found": modes, "modes": {}}
    for sm in ("actuated_minmax", "native_fixed"):
        cids = sorted({c for m, b, c, _ in by_key if m == sm and b == "F"})
        if not cids:
            continue
        per_c = {}
        r_dm, r_dg, r_dgreen = [], [], []
        for cid in cids:
            seeds = sorted(s for m, b, c, s in by_key if m == sm and b == "F" and c == cid)
            dm, dg, dgr = [], [], []
            for s in seeds:
                d = by_key[(sm, "F", cid, s)]
                if "eco_ead" in d and "eco_3ch_protected" in d:
                    dm.append(float(d["eco_ead"]["partition"]["co2_micro_kg"]) - float(d["eco_3ch_protected"]["partition"]["co2_micro_kg"]))
                    dg.append(float(d["eco_ead"]["co2_gpkm_whole"]) - float(d["eco_3ch_protected"]["co2_gpkm_whole"]))
                    ge = d["eco_ead"].get("mean_green_s")
                    g3 = d["eco_3ch_protected"].get("mean_green_s")
                    if ge is not None and g3 is not None:
                        dgr.append(float(ge) - float(g3))
            if dm:
                per_c[cid] = {
                    "n_seeds": len(dm),
                    "I_micro_kg": desc(dm, 3),
                    "I_gpkm_whole": desc(dg, 4),
                    "d_mean_green_s": desc(dgr, 4) if dgr else None,
                }
                r_dm.extend(dm)
                r_dg.extend(dg)
                r_dgreen.extend(dgr)
        cm = [per_c[c]["I_micro_kg"]["mean"] for c in sorted(per_c)]
        out["modes"][sm] = {
            "n_corridors": len(per_c),
            "per_corridor": per_c,
            "corridor_I_micro_kg": desc(cm, 3),
            "pooled_run_I_micro_kg": desc(r_dm, 3),
            "pooled_run_I_gpkm_whole": desc(r_dg, 4),
            "pooled_run_d_mean_green_s": desc(r_dgreen, 4) if r_dgreen else None,
        }
    if "actuated_minmax" in out["modes"] and "native_fixed" in out["modes"]:
        common = sorted(set(out["modes"]["actuated_minmax"]["per_corridor"]) & set(out["modes"]["native_fixed"]["per_corridor"]))
        dids = {}
        did_vals = []
        for c in common:
            va = out["modes"]["actuated_minmax"]["per_corridor"][c]["I_micro_kg"]["mean"]
            vf = out["modes"]["native_fixed"]["per_corridor"][c]["I_micro_kg"]["mean"]
            d = round(va - vf, 3)
            dids[c] = {"act_I_kg": va, "fix_I_kg": vf, "did_kg": d}
            did_vals.append(d)
        out["did_act_minus_fix"] = {"per_corridor": dids, "summary": desc(did_vals, 3)}
    return out


def audit_w4_1c_berlin_did(root: Path, r_w11: list[dict], r_w12: list[dict], r_gl: list[dict], r_w13b: list[dict], r_mpc: list[dict]) -> dict[str, Any] | None:
    st_runs = collect_json_runs(root / "w4_1c_berlin_actuated_did")
    if not st_runs:
        return None
    stat_map: dict[tuple[str, int], dict[str, dict]] = defaultdict(dict)
    for r in st_runs:
        stat_map[(r["corridor_id"], int(r["seed"]))][r["strategy"]] = r
    act_map: dict[tuple[str, int], dict[str, dict]] = defaultdict(dict)
    for src in (r_w11, r_w12, r_gl, r_w13b, r_mpc):
        for r in src:
            act_map[(r["corridor_id"], int(r["seed"]))][r["strategy"]] = r

    sub13 = sorted({c for c, _ in stat_map if c != "berlin_mitte_c01"})
    out: dict[str, Any] = {"n_static_runs": len(st_runs), "subcrit13": {}, "c01_n10": {}}
    for st in ("eco_ead", "eco_2ch_only", "eco_2ch_pure_red", "eco_3ch_protected", "eco_glosa_opt", "eco_glosa_opt_3ch", "eco_mpc_kamal", "eco_mpc_kamal_3ch"):
        per_c = {}
        act_cm, stat_cm, did_cm = [], [], []
        for c in sub13:
            seeds = sorted(
                s for (cc, s) in stat_map
                if cc == c and "no_eco" in stat_map[(c, s)] and st in stat_map[(c, s)]
                and "no_eco" in act_map[(c, s)] and st in act_map[(c, s)]
            )
            if not seeds:
                continue
            da = [act_map[(c, s)][st]["partition"]["co2_whole_kg"] - act_map[(c, s)]["no_eco"]["partition"]["co2_whole_kg"] for s in seeds]
            ds = [stat_map[(c, s)][st]["partition"]["co2_whole_kg"] - stat_map[(c, s)]["no_eco"]["partition"]["co2_whole_kg"] for s in seeds]
            dd = [a - b for a, b in zip(da, ds)]
            ma, ms, md = float(np.mean(da)), float(np.mean(ds)), float(np.mean(dd))
            per_c[c] = {
                "n": len(seeds),
                "act_mean": round(ma, 3),
                "stat_mean": round(ms, 3),
                "did_mean": round(md, 3),
                "act_col": sum(is_col_strict(act_map[(c, s)][st], 50) for s in seeds),
                "stat_col": sum(is_col_strict(stat_map[(c, s)][st], 50) for s in seeds),
            }
            act_cm.append(ma)
            stat_cm.append(ms)
            did_cm.append(md)
        if per_c:
            out["subcrit13"][st] = {
                "n_corridors": len(per_c),
                "act": desc(act_cm, 3),
                "stat": desc(stat_cm, 3),
                "did": desc(did_cm, 3),
                "ratio_act_over_stat": round(float(np.mean(act_cm)) / float(np.mean(stat_cm)), 3) if abs(float(np.mean(stat_cm))) > 1e-6 else None,
                "per_corridor": per_c,
            }
    # c01 n=10
    for st in ("no_eco", "eco_ead", "eco_2ch_pure_red", "eco_3ch_protected", "eco_glosa_opt", "eco_glosa_opt_3ch", "eco_mpc_kamal", "eco_mpc_kamal_3ch"):
        seeds = sorted(s for (cc, s) in stat_map if cc == "berlin_mitte_c01" and st in stat_map[(cc, s)] and st in act_map[(cc, s)])
        if seeds:
            ac = sum(is_col_strict(act_map[("berlin_mitte_c01", s)][st], 50) for s in seeds)
            sc = sum(is_col_strict(stat_map[("berlin_mitte_c01", s)][st], 50) for s in seeds)
            da = [act_map[("berlin_mitte_c01", s)][st]["partition"]["co2_whole_kg"] - act_map[("berlin_mitte_c01", s)]["no_eco"]["partition"]["co2_whole_kg"] for s in seeds]
            ds = [stat_map[("berlin_mitte_c01", s)][st]["partition"]["co2_whole_kg"] - stat_map[("berlin_mitte_c01", s)]["no_eco"]["partition"]["co2_whole_kg"] for s in seeds]
            out["c01_n10"][st] = {
                "n": len(seeds),
                "act_col": f"{ac}/{len(seeds)}",
                "stat_col": f"{sc}/{len(seeds)}",
                "act_dW": desc(da, 2) if st != "no_eco" else None,
                "stat_dW": desc(ds, 2) if st != "no_eco" else None,
            }
    return out


def audit_w4_2_compliance(root: Path, r_w11: list[dict], r_w12: list[dict]) -> dict[str, Any] | None:
    runs = collect_json_runs(root / "w4_2_advisory_compliance_lag1s")
    if not runs:
        return None
    base_map: dict[tuple[str, int], dict] = {}
    for src in (r_w11, r_w12, runs):
        for r in src:
            if r["strategy"] == "no_eco":
                base_map[(r["corridor_id"], int(r["seed"]))] = r
    cells: dict[tuple[str, float, float, str], list[dict]] = defaultdict(list)
    for r in runs:
        cells[(r["corridor_id"], round(float(r["penetration"]), 3), round(float(r["compliance"]), 3), r["strategy"])].append(r)
    out_cells = {}
    for (cid, pen, comp, st), lst in sorted(cells.items()):
        lst = sorted(lst, key=lambda x: int(x["seed"]))
        cols = [is_col_strict(r, 50) for r in lst]
        dw = [
            r["partition"]["co2_whole_kg"] - base_map[(cid, int(r["seed"]))]["partition"]["co2_whole_kg"]
            for r in lst if (cid, int(r["seed"])) in base_map
        ]
        key = f"{cid}|p{pen:.2f}|c{comp:.2f}|{st}"
        out_cells[key] = {
            "corridor_id": cid,
            "penetration": pen,
            "compliance": comp,
            "p_eff": round(pen * comp, 4),
            "react_lag_s": lst[0].get("react_lag_s"),
            "speed_noise_sd": lst[0].get("speed_noise_sd"),
            "strategy": st,
            "n": len(lst),
            "col_strict": sum(cols),
            "col_cp95": clopper_pearson(sum(cols), len(cols)),
            "dW": desc(dw, 3) if st != "no_eco" else None,
        }
    return {"n_runs": len(runs), "cells": out_cells}


def audit_w4_1b_crosscity(root: Path) -> dict[str, Any] | None:
    d = root / "w4_1b_crosscity_5seed"
    if not d.exists():
        return None
    files = sorted(d.rglob("crosscity_seed_summary.json"))
    if not files:
        return None
    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for f in files:
        try:
            obj = json.loads(f.read_text(encoding="utf-8"))
            grouped[(obj["city"], obj["asc_tag"])].append(obj)
        except Exception:
            pass
    out: dict[str, Any] = {"n_seed_summaries": len(files), "panels": {}}
    for (city, tag), items in sorted(grouped.items()):
        by_be: dict[tuple[str, float], list[dict]] = defaultdict(list)
        for it in items:
            for r in it.get("rows", []):
                by_be[(r["behavior"], round(float(r["ell"]), 3))].append(r)
        prec: dict[str, Any] = {
            "n_seeds": len(items),
            "seeds": sorted(int(x["seed"]) for x in items),
            "pt_asc": items[0].get("pt_asc"),
            "car_asc": items[0].get("car_asc"),
            "cells": {},
        }
        for (beh, ell), rows in sorted(by_be.items()):
            key = f"{beh}_ell{ell:.2f}"
            prec["cells"][key] = {
                "n": len(rows),
                "d_peak_co2_kg": desc([r.get("d_peak_co2_kg") for r in rows], 1),
                "d_day_co2_kg": desc([r.get("d_day_co2_kg") for r in rows], 1),
                "d_peak_co2_cal_kg": desc([r.get("d_peak_co2_cal_kg") for r in rows], 1),
                "d_day_co2_cal_kg": desc([r.get("d_day_co2_cal_kg") for r in rows], 1),
                "d_day_co2_const_kg": desc([r.get("d_day_co2_const_kg") for r in rows], 1),
                "d_car_legs": desc([r.get("d_car_legs") for r in rows if "d_car_legs" in r], 1),
                "d_pt_legs": desc([r.get("d_pt_legs") for r in rows if "d_pt_legs" in r], 1),
                "d_vkt_day_km": desc([r.get("d_vkt_day_km") for r in rows if "d_vkt_day_km" in r], 1),
                "eta_implied_vkt": desc([r.get("eta_implied_vkt") for r in rows if r.get("eta_implied_vkt") is not None], 4),
                "eta_implied_mode": desc([r.get("eta_implied_mode") for r in rows if r.get("eta_implied_mode") is not None], 4),
                "per_seed_d_day_kg": {int(it["seed"]): next((round(float(r["d_day_co2_kg"]), 1) for r in it.get("rows", []) if r["behavior"] == beh and round(float(r["ell"]), 3) == ell), None) for it in sorted(items, key=lambda x: int(x["seed"]))},
            }
        eq2 = {}
        for beh in ("F", "R", "A"):
            slopes_leg, slopes_cal = [], []
            for it in items:
                pts = [(float(r["ell"]), float(r["d_day_co2_kg"])) for r in it.get("rows", []) if r["behavior"] == beh]
                if pts:
                    xs = np.array([p[0] for p in pts])
                    ys = np.array([p[1] for p in pts])
                    slopes_leg.append(float(np.dot(xs, ys) / max(np.dot(xs, xs), 1e-12)))
                ptsc = [(float(r["ell"]), float(r["d_day_co2_cal_kg"])) for r in it.get("rows", []) if r["behavior"] == beh and r.get("d_day_co2_cal_kg") is not None]
                if ptsc:
                    xs = np.array([p[0] for p in ptsc])
                    ys = np.array([p[1] for p in ptsc])
                    slopes_cal.append(float(np.dot(xs, ys) / max(np.dot(xs, xs), 1e-12)))
            eq2[f"slope_dDay_per_ell_{beh}_kg"] = desc(slopes_leg, 1)
            if slopes_cal:
                eq2[f"slope_dDay_cal_per_ell_{beh}_kg"] = desc(slopes_cal, 1)
        prec["eq2_origin_slopes"] = eq2
        out["panels"][f"{city}__{tag}"] = prec
    # Welch t-test: LA default vs LA pt_asc_leipzig_matched at A ell=0.25
    la_def = out["panels"].get("los_angeles__default_asc", {}).get("cells", {}).get("A_ell0.25", {}).get("per_seed_d_day_kg", {})
    la_lm = out["panels"].get("los_angeles__pt_asc_leipzig_matched", {}).get("cells", {}).get("A_ell0.25", {}).get("per_seed_d_day_kg", {})
    if la_def and la_lm:
        v1 = [v for v in la_def.values() if v is not None]
        v2 = [v for v in la_lm.values() if v is not None]
        if len(v1) >= 2 and len(v2) >= 2:
            t_st, p_w = stats.ttest_ind(v1, v2, equal_var=False)
            out["welch_la_default_vs_leipzig_matched_A_ell025"] = {"t": round(float(t_st), 4), "p2": round(float(p_w), 6)}
    return out


def _extract_w3_beh(bres: dict, s1: str, s2: str) -> dict[str, Any]:
    b0 = bres["no_eco"]
    c0 = b0.get("calibrated_outside", {})
    e1, e2 = bres[s1], bres[s2]
    c1, c2 = e1.get("calibrated_outside", {}), e2.get("calibrated_outside", {})

    def dv(e: dict, c: dict) -> dict[str, float]:
        return {
            "leg_t": float(e["E_whole_day_kg"]) / 1000.0,
            "pt_t": float(e["E_whole_day_with_uba_pt_kg"]) / 1000.0,
            "cal_rc_t": (float(e["E_micro_peak_kg"]) + float(c.get("outside_day_co2_cal_rc_kg", 0.0))) / 1000.0,
            "cal_glob_t": (float(e["E_micro_peak_kg"]) + float(c.get("outside_day_co2_cal_glob_kg", 0.0))) / 1000.0,
            "const_t": float(e["E_whole_day_const_speed_kg"]) / 1000.0,
            "c3km_kg": float(e["E_catchment_3km_peak_kg"]),
            "micro_kg": float(e["E_micro_peak_kg"]),
        }

    v0, v1, v2 = dv(b0, c0), dv(e1, c1), dv(e2, c2)
    out: dict[str, Any] = {
        "orig_strategy": s1,
        "corr_strategy": s2,
        "orig_k": e1.get("outer_iters_executed"),
        "corr_k": e2.get("outer_iters_executed"),
        "orig_strict_fp": e1.get("strict_fp_converged"),
        "corr_strict_fp": e2.get("strict_fp_converged"),
        "orig_raw_fp_res": e1.get("final_raw_fp_residual"),
        "corr_raw_fp_res": e2.get("final_raw_fp_residual"),
        "orig_damped_step": e1.get("final_damped_step"),
        "corr_damped_step": e2.get("final_damped_step"),
        "orig_alphas_final": e1.get("alphas_final"),
        "corr_alphas_final": e2.get("alphas_final"),
        "orig_fc_final": e1["outer_trace"][-1]["fc_applied"] if e1.get("outer_trace") else None,
        "corr_fc_final": e2["outer_trace"][-1]["fc_applied"] if e2.get("outer_trace") else None,
    }
    for k in v0:
        out[f"d_orig_{k}"] = round(v1[k] - v0[k], 4)
        out[f"d_corr_{k}"] = round(v2[k] - v0[k], 4)
        out[f"I_{k}"] = round(v1[k] - v2[k], 4)
    return out


def audit_w3_msa(root: Path) -> dict[str, Any] | None:
    d = root / "w3_msa_coupled"
    if not d.exists():
        return None
    summaries = sorted(d.glob("*/*/*/stage7_msa_coupled_summary*.json"))
    per_file: dict[str, Any] = {}
    parsed: dict[str, dict] = {}
    for p in summaries:
        rel = str(p.relative_to(d))
        obj = json.loads(p.read_text(encoding="utf-8"))
        parsed[rel] = obj
        beh_out = {}
        for beh, bres in obj.get("results_by_behavior", {}).items():
            strats = [s for s in bres if s != "no_eco"]
            if len(strats) == 2:
                beh_out[beh] = _extract_w3_beh(bres, strats[0], strats[1])
        per_file[rel] = {
            "unit_name": obj.get("unit_name"),
            "corridor_ids": obj.get("corridor_ids"),
            "matsim_sample": obj.get("matsim_sample"),
            "matsim_iterations": obj.get("matsim_iterations"),
            "max_outer_iters": obj.get("max_outer_iters"),
            "msa_gamma": obj.get("msa_gamma"),
            "matsim_seed": obj.get("matsim_seed"),
            "behaviors": beh_out,
        }

    # Aggregate 1% joint_c01_c03_c05 multi-seed (ALL completed seeds + homogeneous HPC 6-thread sensitivity excl. 311linux ms1002)
    j_keys = sorted(k for k, v in per_file.items() if v["matsim_sample"] == "1pct" and v["unit_name"] == "joint_c01_c03_c05")
    def _agg_joint(keys: list[str]) -> dict[str, Any]:
        out_j: dict[str, Any] = {"n_seeds": len(keys), "seeds": [per_file[k]["matsim_seed"] for k in keys], "by_behavior": {}}
        for beh in ("F", "R", "A"):
            recs = [per_file[k]["behaviors"][beh] for k in keys if beh in per_file[k]["behaviors"]]
            if recs:
                out_j["by_behavior"][beh] = {
                    m: desc([r[m] for r in recs], 3)
                    for m in ("d_orig_leg_t", "d_corr_leg_t", "I_leg_t", "I_cal_glob_t", "I_cal_rc_t", "I_const_t", "I_pt_t", "I_c3km_kg", "I_micro_kg")
                }
        return out_j

    j_agg = _agg_joint(j_keys)
    j_hpc_keys = [k for k in j_keys if per_file[k]["matsim_seed"] != 1002]
    j_agg_hpc = _agg_joint(j_hpc_keys)

    # Aggregate 1% non-additivity suites (any seed having c01, c03, c05, joint_c01_c03_c05)
    nonadd: dict[str, Any] = {}
    for ms in sorted({v["matsim_seed"] for v in per_file.values() if v["matsim_sample"] == "1pct"}):
        sub_m = {v["unit_name"]: v for v in per_file.values() if v["matsim_sample"] == "1pct" and v["matsim_seed"] == ms}
        if all(u in sub_m for u in ("berlin_mitte_c01", "berlin_mitte_c03", "berlin_mitte_c05", "joint_c01_c03_c05")):
            s_out = {}
            for beh in ("F", "R", "A"):
                iso = [sub_m[u]["behaviors"][beh] for u in ("berlin_mitte_c01", "berlin_mitte_c03", "berlin_mitte_c05")]
                jnt = sub_m["joint_c01_c03_c05"]["behaviors"][beh]
                s_ead = sum(x["d_orig_leg_t"] for x in iso)
                s_3ch = sum(x["d_corr_leg_t"] for x in iso)
                s_I = sum(x["I_leg_t"] for x in iso)
                s_out[beh] = {
                    "sum_ead_t": round(s_ead, 3), "joint_ead_t": round(jnt["d_orig_leg_t"], 3), "swing_ead_t": round(jnt["d_orig_leg_t"] - s_ead, 3),
                    "sum_3ch_t": round(s_3ch, 3), "joint_3ch_t": round(jnt["d_corr_leg_t"], 3), "swing_3ch_t": round(jnt["d_corr_leg_t"] - s_3ch, 3),
                    "sum_I_t": round(s_I, 3), "joint_I_t": round(jnt["I_leg_t"], 3), "swing_I_t": round(jnt["I_leg_t"] - s_I, 3),
                }
            nonadd[f"ms{ms}"] = s_out

    return {
        "n_summary_files": len(summaries),
        "summary_files": list(per_file.keys()),
        "berlin_1pct_joint135_multiseed": j_agg,
        "berlin_1pct_joint135_hpc6t_sensitivity": j_agg_hpc,
        "berlin_1pct_nonadditivity_suites": nonadd,
        "per_file": per_file,
    }


def audit_combined_blind(root: Path, repo: Path, r_w12: list[dict]) -> dict[str, Any] | None:
    """SatHoldout (n=6) + Combined n=13 Independent Blind Berlin Panel (V2 Blind7 + SatHoldout)."""
    sh_dir = root / "w2_4_sat_holdout_5seed"
    pred_csv = root / "PREDICTIONS_BEFORE_EVALUATION_STAGE7.csv"
    if not sh_dir.exists() or not pred_csv.exists():
        return {"status": "pending_sat_holdout"}
    sh_runs = collect_json_runs(sh_dir)
    if not sh_runs:
        return {"status": "pending_sat_holdout", "n_runs": 0}
    preds = {}
    with pred_csv.open("r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            preds[row["corridor_id"]] = row

    pairs = [
        ("I_ead_minus_3ch", "eco_ead", "eco_3ch_protected"),
        ("I_pureRed_minus_3ch", "eco_2ch_pure_red", "eco_3ch_protected"),
        ("I_glosa_minus_3ch", "eco_glosa_opt", "eco_glosa_opt_3ch"),
    ]
    sh_audit = audit_panel_vs_base(
        sh_runs,
        ["no_eco", "eco_ead", "eco_2ch_pure_red", "eco_3ch_protected", "eco_glosa_opt", "eco_glosa_opt_3ch"],
        we_th=50,
        pairs=pairs,
        group_fn=lambda cids, pc: {
            "all_6": cids,
            "excl_c04_clean5": [c for c in cids if c != "berlin_sat_c04"],
        },
    )

    # Load max_rho0 for Mitte Blind7 + SatHoldout
    rho_map: dict[str, float] = {}
    mitte_reg = repo / "05_experiment_runs/stage1_breakthrough_20261204/berlin_mitte_corridor_registry.json"
    if mitte_reg.exists():
        for c in json.loads(mitte_reg.read_text(encoding="utf-8")).get("corridors", []):
            rho_map[c["corridor_id"]] = float(c["max_rho0"])
    sat_reg = root / "berlin_full_sat_corridor_registry.json"
    if sat_reg.exists():
        obj = json.loads(sat_reg.read_text(encoding="utf-8"))
        for key in ("corridors", "sat_dev", "sat_holdout"):
            for c in obj.get(key, []):
                if isinstance(c, dict) and "corridor_id" in c and "max_rho0" in c:
                    rho_map[c["corridor_id"]] = float(c["max_rho0"])
    for cid, row in preds.items():
        if "max_rho0" in row:
            rho_map[cid] = float(row["max_rho0"])

    # Score Lock 2.0 predictions on SatHoldout
    score_file = root / "BLIND_SATHOLDOUT_SCORE_STAGE7.json"
    official_lock2 = json.loads(score_file.read_text(encoding="utf-8")) if score_file.exists() else None

    # Combined n=13 independent blind Berlin panel (Mitte Blind7 + SatHoldout 6, zero overlap w/ Lock 2.0)
    b7_runs = [r for r in r_w12 if int(r["corridor_id"].split("_c")[1]) % 2 == 0]
    comb_runs = b7_runs + sh_runs
    comb_audit = audit_panel_vs_base(
        comb_runs,
        ["no_eco", "eco_ead", "eco_2ch_pure_red", "eco_3ch_protected"],
        we_th=50,
        pairs=[
            ("I_ead_minus_3ch", "eco_ead", "eco_3ch_protected"),
            ("I_pureRed_minus_3ch", "eco_2ch_pure_red", "eco_3ch_protected"),
        ],
        group_fn=lambda cids, _: {
            "all_13": cids,
            "clean_12_excl_c04": [c for c in cids if c != "berlin_sat_c04"],
        },
    )
    # Two-regime R2 order-parameter tests on n=13 and n=12
    r2_law = {}
    for gname in ("all_13", "clean_12_excl_c04"):
        gcids = [c for c in comb_audit["groups"][gname]["corridors"] if c in rho_map]
        rhos = [rho_map[c] for c in gcids]
        p_col_s = [comb_audit["per_corridor"][c]["strategies"]["eco_ead"]["col_strict"] / comb_audit["per_corridor"][c]["strategies"]["eco_ead"]["n"] for c in gcids]
        any_col = [1 if comb_audit["per_corridor"][c]["strategies"]["eco_ead"]["col_strict"] > 0 else 0 for c in gcids]
        ead_med = [comb_audit["per_corridor"][c]["strategies"]["eco_ead"]["dW"]["median"] for c in gcids]
        ead_mean = [comb_audit["per_corridor"][c]["strategies"]["eco_ead"]["dW"]["mean"] for c in gcids]
        i_mean = [comb_audit["per_corridor"][c]["contrasts"]["I_ead_minus_3ch"]["mean"] for c in gcids]
        r2_law[gname] = {
            "n": len(gcids),
            "auroc_any_ead_col": exact_auroc(any_col, rhos),
            "n_any_ead_col": sum(any_col),
            "spearman_rho0_vs_pcol_strict": safe_spearman(rhos, p_col_s),
            "spearman_rho0_vs_I_mean": safe_spearman(rhos, i_mean),
            "spearman_rho0_vs_ead_med": safe_spearman(rhos, ead_med),
            "spearman_rho0_vs_ead_mean": safe_spearman(rhos, ead_mean),
            "rows": [
                {
                    "corridor_id": c,
                    "panel": "mitte_blind7" if "mitte" in c else "sat_holdout6",
                    "max_rho0": round(rho_map[c], 4),
                    "base_col": comb_audit["per_corridor"][c]["base_col_strict"],
                    "ead_col": comb_audit["per_corridor"][c]["strategies"]["eco_ead"]["col_strict"],
                    "pure_red_col": comb_audit["per_corridor"][c]["strategies"]["eco_2ch_pure_red"]["col_strict"],
                    "three_ch_col": comb_audit["per_corridor"][c]["strategies"]["eco_3ch_protected"]["col_strict"],
                    "ead_mean": comb_audit["per_corridor"][c]["strategies"]["eco_ead"]["dW"]["mean"],
                    "ead_med": comb_audit["per_corridor"][c]["strategies"]["eco_ead"]["dW"]["median"],
                    "pure_red_mean": comb_audit["per_corridor"][c]["strategies"]["eco_2ch_pure_red"]["dW"]["mean"],
                    "pure_red_med": comb_audit["per_corridor"][c]["strategies"]["eco_2ch_pure_red"]["dW"]["median"],
                    "three_ch_mean": comb_audit["per_corridor"][c]["strategies"]["eco_3ch_protected"]["dW"]["mean"],
                    "three_ch_med": comb_audit["per_corridor"][c]["strategies"]["eco_3ch_protected"]["dW"]["median"],
                    "I_mean": comb_audit["per_corridor"][c]["contrasts"]["I_ead_minus_3ch"]["mean"],
                    "I_med": comb_audit["per_corridor"][c]["contrasts"]["I_ead_minus_3ch"]["median"],
                }
                for c in sorted(gcids, key=lambda x: rho_map[x], reverse=True)
            ],
        }

    return {
        "status": "scored",
        "predictions_csv_sha256": sha256_file(pred_csv),
        "official_lock2_score": official_lock2,
        "sat_holdout": sh_audit,
        "combined_blind_13": comb_audit,
        "two_regime_r2_law": r2_law,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--stage7-root", default=None)
    ap.add_argument("--out-json", default=None)
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    s7 = Path(args.stage7_root).resolve() if args.stage7_root else (repo / "05_experiment_runs/stage7_ns_hardcore_20261208")
    out_p = Path(args.out_json).resolve() if args.out_json else (s7 / "STAGE7_MASTER_VERIFICATION_MANIFEST.json")

    manifest: dict[str, Any] = {
        "schema": "stage7_master_verification_manifest_v2",
        "generated_utc": dt_mod.datetime.now(dt_mod.timezone.utc).isoformat(),
        "repo_root": str(repo),
        "stage7_root": str(s7),
        "cryptographic_locks": verify_hashes(repo),
        "code_to_methods_params": extract_code_params(repo),
        "blocks": {},
    }

    # W1.1 c01 n=20
    r_w11 = collect_json_runs(s7 / "w1_1_c01_20seed")
    if r_w11:
        manifest["blocks"]["w1_1_c01_20seed"] = audit_panel_vs_base(
            r_w11, ["no_eco", "eco_ead", "eco_2ch_only", "eco_2ch_pure_red", "eco_3ch_protected"],
            we_th=50,
            pairs=[("I_ead_minus_3ch", "eco_ead", "eco_3ch_protected"), ("I_pureRed_minus_3ch", "eco_2ch_pure_red", "eco_3ch_protected")],
            include_three_channel=True,
        )

    # W1.1B 2D phase diagram (825 runs)
    manifest["blocks"]["w1_1b_phase2d_15seed"] = audit_w1_1b_phase2d(s7)

    # W1.2 Berlin-Mitte 14 x 5
    r_w12 = collect_json_runs(s7 / "w1_2_berlin14_5seed_ablation")
    if r_w12:
        manifest["blocks"]["w1_2_berlin14_5seed"] = audit_panel_vs_base(
            r_w12, ["no_eco", "eco_ead", "eco_2ch_only", "eco_2ch_pure_red", "eco_3ch_protected"], we_th=50,
            pairs=[("I_ead_minus_3ch", "eco_ead", "eco_3ch_protected"), ("I_pureRed_minus_3ch", "eco_2ch_pure_red", "eco_3ch_protected")],
            group_fn=lambda cids, _: {
                "all14": cids,
                "subcrit13": [c for c in cids if c != "berlin_mitte_c01"],
                "dev6": [c for c in cids if int(c.split("_c")[1]) % 2 == 1 and c != "berlin_mitte_c01"],
                "blind7": [c for c in cids if int(c.split("_c")[1]) % 2 == 0],
            },
            include_three_channel=True,
        )

    # W1.3a GLOSA 14 x 5
    r_gl = collect_json_runs(s7 / "w1_3a_glosa14_5seed")
    if r_gl and r_w12:
        base_12 = [r for r in r_w12 if r["strategy"] == "no_eco"]
        manifest["blocks"]["w1_3a_glosa14_5seed"] = audit_panel_vs_base(
            base_12 + r_gl, ["no_eco", "eco_glosa_opt", "eco_glosa_75_unprot", "eco_glosa_opt_3ch"], we_th=50,
            pairs=[("I_glosa_minus_3ch", "eco_glosa_opt", "eco_glosa_opt_3ch")],
            group_fn=lambda cids, _: {"subcrit13": [c for c in cids if c != "berlin_mitte_c01"], "blind7": [c for c in cids if int(c.split("_c")[1]) % 2 == 0]},
        )

    # W1.3b c01 n=10 GLOSA + MPC
    r_w13b = collect_json_runs(s7 / "w1_3b_c01_glosa_mpc_10seed")
    if r_w13b and r_w11:
        base_11 = [r for r in r_w11 if r["strategy"] == "no_eco" and int(r["seed"]) <= 1010]
        manifest["blocks"]["w1_3b_c01_glosa_mpc_10seed"] = audit_panel_vs_base(
            base_11 + r_w13b,
            ["no_eco", "eco_glosa_opt", "eco_glosa_75_unprot", "eco_glosa_opt_3ch", "eco_mpc_kamal", "eco_mpc_kamal_green", "eco_mpc_kamal_3ch"],
            we_th=50,
            pairs=[
                ("I_glosa_minus_3ch", "eco_glosa_opt", "eco_glosa_opt_3ch"),
                ("I_mpc_minus_green", "eco_mpc_kamal", "eco_mpc_kamal_green"),
                ("I_mpc_minus_3ch", "eco_mpc_kamal", "eco_mpc_kamal_3ch"),
            ],
        )

    # W1.3c Kamal MPC 14 x 3
    r_mpc = collect_json_runs(s7 / "w1_3c_mpc14_3seed")
    if r_mpc and r_w12:
        base_12 = [r for r in r_w12 if r["strategy"] == "no_eco"]
        manifest["blocks"]["w1_3c_mpc14_3seed"] = audit_panel_vs_base(
            base_12 + r_mpc, ["no_eco", "eco_mpc_kamal", "eco_mpc_kamal_green", "eco_mpc_kamal_3ch"], we_th=50,
            pairs=[
                ("I_mpc_minus_green", "eco_mpc_kamal", "eco_mpc_kamal_green"),
                ("I_mpc_minus_3ch", "eco_mpc_kamal", "eco_mpc_kamal_3ch"),
            ],
            group_fn=lambda cids, _: {"subcrit13": [c for c in cids if c != "berlin_mitte_c01"], "blind7": [c for c in cids if int(c.split("_c")[1]) % 2 == 0]},
        )

    # W1.4a/b BEV + MOVESTAR + Peak kW + Bus/Car Equity
    manifest["blocks"]["w1_4a_c01"] = audit_w1_4_equity(s7, "w1_4_c01_10seed_movestar_bev")
    manifest["blocks"]["w1_4b_c08"] = audit_w1_4_equity(s7, "w1_4_c08_5seed_movestar_bev")

    # W1.5A InTAS 12/12 x 3
    manifest["blocks"]["w1_5a_intas12_3seed"] = audit_w1_5a_intas(s7)

    # W2.2 SatDev + MPC
    r_sd = collect_json_runs(s7 / "w2_2_sat_dev_5seed")
    if r_sd:
        manifest["blocks"]["w2_2_sat_dev_5seed"] = audit_panel_vs_base(
            r_sd, ["no_eco", "eco_ead", "eco_2ch_pure_red", "eco_3ch_protected", "eco_glosa_opt", "eco_glosa_opt_3ch"], we_th=50,
            pairs=[("I_ead_minus_3ch", "eco_ead", "eco_3ch_protected"), ("I_pureRed_minus_3ch", "eco_2ch_pure_red", "eco_3ch_protected")],
            group_fn=lambda cids, pc: {"all6": cids, "clean_base_5": [c for c in cids if pc[c]["base_col_strict"] == 0]},
        )
    r_sd_mpc = collect_json_runs(s7 / "w2_2_sat_dev_mpc_3seed")
    if r_sd_mpc and r_sd:
        base_sd = [r for r in r_sd if r["strategy"] == "no_eco"]
        manifest["blocks"]["w2_2_sat_dev_mpc_3seed"] = audit_panel_vs_base(
            base_sd + r_sd_mpc, ["no_eco", "eco_mpc_kamal", "eco_mpc_kamal_green", "eco_mpc_kamal_3ch"], we_th=50,
            pairs=[("I_mpc_minus_green", "eco_mpc_kamal", "eco_mpc_kamal_green"), ("I_mpc_minus_3ch", "eco_mpc_kamal", "eco_mpc_kamal_3ch")],
            group_fn=lambda cids, _: {"all6": cids, "clean_base_5": [c for c in cids if c != "berlin_sat_c07"]},
        )

    # W2.4 BLIND SatHoldout + MPC + Combined n=13 Blind Panel
    manifest["blocks"]["w2_4_blind_sat_holdout"] = audit_combined_blind(s7, repo, r_w12)
    r_sh = collect_json_runs(s7 / "w2_4_sat_holdout_5seed")
    r_sh_mpc = collect_json_runs(s7 / "w2_4_sat_holdout_mpc_3seed")
    if r_sh_mpc and r_sh:
        base_sh = [r for r in r_sh if r["strategy"] == "no_eco"]
        manifest["blocks"]["w2_4_sat_holdout_mpc_3seed"] = audit_panel_vs_base(
            base_sh + r_sh_mpc, ["no_eco", "eco_mpc_kamal", "eco_mpc_kamal_green", "eco_mpc_kamal_3ch"], we_th=50,
            pairs=[("I_mpc_minus_green", "eco_mpc_kamal", "eco_mpc_kamal_green"), ("I_mpc_minus_3ch", "eco_mpc_kamal", "eco_mpc_kamal_3ch")],
            group_fn=lambda cids, _: {"all6": cids, "excl_c04_clean5": [c for c in cids if c != "berlin_sat_c04"]},
        )

    # W3 MSA
    manifest["blocks"]["w3_msa"] = audit_w3_msa(s7)

    # W4.1A LuST + W4.1C Berlin DiD + Combined 2-city n=21 DiD
    lust_res = audit_w4_1a_lust(s7)
    manifest["blocks"]["w4_1a_lust"] = lust_res
    manifest["blocks"]["w4_1b_crosscity"] = audit_w4_1b_crosscity(s7)
    bdid_res = audit_w4_1c_berlin_did(s7, r_w11, r_w12, r_gl, r_w13b, r_mpc)
    manifest["blocks"]["w4_1c_berlin_did"] = bdid_res
    if lust_res and bdid_res and "did_act_minus_fix" in lust_res and "eco_ead" in bdid_res["subcrit13"]:
        b_pos = bdid_res["subcrit13"]["eco_ead"]["did"]["n_pos"]
        b_n = bdid_res["subcrit13"]["eco_ead"]["did"]["n"]
        l_pos = lust_res["did_act_minus_fix"]["summary"]["n_pos"]
        l_n = lust_res["did_act_minus_fix"]["summary"]["n"]
        manifest["blocks"]["w4_two_city_did_pooled"] = {
            "berlin_pos_of_n": f"{b_pos}/{b_n}",
            "lust_pos_of_n": f"{l_pos}/{l_n}",
            "total_pos": b_pos + l_pos,
            "total_n": b_n + l_n,
            "binom_p2": round(float(stats.binomtest(b_pos + l_pos, b_n + l_n, 0.5).pvalue), 6),
        }

    # W4.2 Advisory Compliance
    manifest["blocks"]["w4_2_compliance"] = audit_w4_2_compliance(s7, r_w11, r_w12)

    # Embed existing compact summary JSONs
    for label, rel in [
        ("gate_w1_0_smoke", "gate_w1_0_smoke/gate_w1_0_smoke_summary.json"),
        ("w1_5b_wsg_calibration", "w1_5b_wsg_calibration/wsg_empirical_calibration_summary.json"),
        ("w4_4_intas_d6", "w4_4_intas_interface_unbiasedness/D6_INTERFACE_UNBIASEDNESS_SUMMARY.json"),
        ("w4_3_check_a_b", "w4_3_micro_audit_checks/micro_audit_summary.json"),
    ]:
        p = s7 / rel
        if p.exists():
            try:
                manifest["blocks"][label] = json.loads(p.read_text(encoding="utf-8"))
            except Exception as e:
                manifest["blocks"][label] = {"err": str(e)}

    out_p.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"WROTE {out_p} ({out_p.stat().st_size:,} bytes)")
    for k, v in manifest["cryptographic_locks"].items():
        print(f"  LOCK {k}: match={v['match']} {v.get('note','')}")
    for k, v in manifest["blocks"].items():
        st = "None" if v is None else (f"n_runs={v.get('n_runs')}" if "n_runs" in v else v.get("status", f"keys={len(v)}"))
        print(f"  BLOCK {k}: {st}")


if __name__ == "__main__":
    main()
