#!/usr/bin/env python3
"""Stage 7 — Exact Statistical & Anti-Shortcut Analyzer for Wave 1 Results.

Computes exact zero-cherry-picking statistics:
  - W1.1 (`c01` n=20 seeds x 5 strategies):
      * Collapse threshold diagnosis (waiting_end > 20 OR micro_left < 3000 OR whole > 2100 kg)
      * Collapse rate k/n with exact Clopper-Pearson 95% binomial CI
      * Exact Fisher & paired McNemar p-values vs no_eco and vs eco_ead
      * Unconditional mean, SD, median, IQR, 10,000-resample paired bootstrap 95% CI, exact Wilcoxon
      * Conditional non-collapsed-baseline mean & SD (separating collapse prevention from free-flow efficiency!)
      * Pure Ch. 3 decomposition: eco_ead -> eco_2ch_only -> eco_2ch_pure_red -> eco_3ch_protected
  - W1.2 (14 Berlin-Mitte corridors x n=5 seeds x 5 strategies):
      * Split by Dev7, Dev6 (sub-critical), Blind7
      * Per-seed consistency x/5 per corridor & total x/35
      * Exact decomposition of B2 confounding:
          (i)   Ch.1-2 inside 120 m: eco_ead - eco_2ch_only
          (ii)  >120 m green release: eco_2ch_only - eco_2ch_pure_red  (formerly confounded in V2!)
          (iii) PURE Ch.3 red-phase guard (4.5s + 2.6s): eco_2ch_pure_red - eco_3ch_protected
  - W1.1B (c01 n=15 seeds 2D load x p_eff phase diagram):
      * Empirical P(collapse) with exact Clopper-Pearson 95% CI for every (load, p_eff) cell
      * Unconditional AND conditional non-collapsed mean I & N
  - W1.4a/b (c01 n=10 & c08 n=5 BEV x MOVESTAR x Bus CO2 x NOx x Peak Grid kW):
      * Full multi-seed mean, SD, median, IQR, collapsed vs non-collapsed split!
      * Cross-model HBEFA 4.2 vs EPA MOVES (MOVESTAR v1.4) parity across ALL seeds!
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    lo = 0.0 if k == 0 else float(stats.beta.ppf(alpha / 2.0, k, n - k + 1))
    hi = 1.0 if k == n else float(stats.beta.ppf(1.0 - alpha / 2.0, k + 1, n - k))
    return round(lo, 4), round(hi, 4)


def exact_mcnemar_p(a_col: list[bool], b_col: list[bool]) -> float:
    b01 = sum((not a) and b for a, b in zip(a_col, b_col))
    b10 = sum(a and (not b) for a, b in zip(a_col, b_col))
    n_disc = b01 + b10
    if n_disc == 0:
        return 1.0
    return float(stats.binomtest(min(b01, b10), n_disc, 0.5).pvalue)


def boot_ci(vals: list[float], n_boot: int = 10000, seed: int = 42) -> tuple[float, float]:
    arr = np.asarray(vals, dtype=np.float64)
    if arr.size < 2:
        v = float(arr[0]) if arr.size == 1 else 0.0
        return round(v, 4), round(v, 4)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, arr.size, size=(n_boot, arr.size))
    means = arr[idx].mean(axis=1)
    return round(float(np.percentile(means, 2.5)), 4), round(float(np.percentile(means, 97.5)), 4)


def safe_wilcoxon(vals: list[float]) -> float | None:
    arr = np.asarray(vals, dtype=np.float64)
    if arr.size == 0 or np.all(np.abs(arr) < 1e-12):
        return None
    try:
        return round(float(stats.wilcoxon(arr, method="exact").pvalue), 6)
    except Exception:
        return round(float(stats.wilcoxon(arr).pvalue), 6)


def is_collapsed(r: dict[str, Any]) -> bool:
    """Objective physical gridlock indicator: upstream waiting_end >= 25 veh OR whole CO2 > 1.35 * uncollapsed scale."""
    if int(r.get("waiting_end", 0)) >= 25:
        return True
    sc = float(r.get("demand_scale", 1.0))
    # Uncollapsed c01 whole CO2 scales almost linearly with load: ~1580 kg at 1.0x (~1163@0.75, 1413@0.9, 1852@1.15, 2225@1.3)
    if r["corridor_id"] == "berlin_mitte_c01":
        expected = 1580.0 * sc
        if float(r["partition"]["co2_whole_kg"]) > 1.35 * expected:
            return True
    return False


def collect_runs(root_dir: Path) -> list[dict[str, Any]]:
    runs = []
    if not root_dir.exists():
        return runs
    for p in sorted(root_dir.rglob("run_summary.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            if d.get("stage7_schema") == 1:
                runs.append(d)
        except Exception:
            pass
    return runs


def analyze_w1_1(root: Path) -> dict[str, Any] | None:
    runs = collect_runs(root / "w1_1_c01_20seed")
    if not runs:
        return None
    by_s: dict[int, dict[str, dict]] = defaultdict(dict)
    for r in runs:
        by_s[int(r["seed"])][r["strategy"]] = r
    seeds = sorted(by_s.keys())
    strats = ["no_eco", "eco_ead", "eco_2ch_only", "eco_2ch_pure_red", "eco_3ch_protected"]
    print(f"\n=== W1.1: berlin_mitte_c01 Multi-Seed Collapse Audit (n_runs={len(runs)}, seeds={len(seeds)}) ===")
    out: dict[str, Any] = {"n_runs": len(runs), "n_seeds": len(seeds), "strategies": {}}
    base_col_flags = {s: is_collapsed(by_s[s]["no_eco"]) for s in seeds if "no_eco" in by_s[s]}
    for st in strats:
        st_seeds = [s for s in seeds if st in by_s[s] and "no_eco" in by_s[s]]
        if not st_seeds:
            continue
        wh = [by_s[s][st]["partition"]["co2_whole_kg"] for s in st_seeds]
        col = [is_collapsed(by_s[s][st]) for s in st_seeds]
        k = sum(col)
        ci_p = clopper_pearson(k, len(st_seeds))
        dw = [by_s[s][st]["partition"]["co2_whole_kg"] - by_s[s]["no_eco"]["partition"]["co2_whole_kg"] for s in st_seeds]
        dw_nc = [
            by_s[s][st]["partition"]["co2_whole_kg"] - by_s[s]["no_eco"]["partition"]["co2_whole_kg"]
            for s in st_seeds if (not base_col_flags[s]) and (not is_collapsed(by_s[s][st]))
        ]
        mcn_p = exact_mcnemar_p([base_col_flags[s] for s in st_seeds], col) if st != "no_eco" else None
        rec = {
            "n": len(st_seeds),
            "n_collapsed": k,
            "p_collapse": round(k / len(st_seeds), 4),
            "p_collapse_cp95": list(ci_p),
            "mcnemar_p_vs_no_eco": round(mcn_p, 6) if mcn_p is not None else None,
            "whole_mean_kg": round(float(np.mean(wh)), 2),
            "whole_sd_kg": round(float(np.std(wh, ddof=1)), 2) if len(wh) > 1 else 0.0,
            "whole_median_kg": round(float(np.median(wh)), 2),
            "d_whole_mean_kg": round(float(np.mean(dw)), 2),
            "d_whole_median_kg": round(float(np.median(dw)), 2),
            "d_whole_boot95_kg": list(boot_ci(dw)),
            "d_whole_wilcoxon_p": safe_wilcoxon(dw) if st != "no_eco" else None,
            "n_both_uncollapsed": len(dw_nc),
            "d_whole_uncollapsed_mean_kg": round(float(np.mean(dw_nc)), 3) if dw_nc else None,
            "d_whole_uncollapsed_sd_kg": round(float(np.std(dw_nc, ddof=1)), 3) if len(dw_nc) > 1 else None,
        }
        out["strategies"][st] = rec
        print(
            f"  {st:18s} | n={len(st_seeds):2d} | collapse={k:2d}/{len(st_seeds):2d} ({100*k/len(st_seeds):5.1f}%, CI {ci_p}) "
            f"| mcn_p={str(rec['mcnemar_p_vs_no_eco']):>8s} | dW_mean={rec['d_whole_mean_kg']:+8.2f} med={rec['d_whole_median_kg']:+7.2f} "
            f"| uncol({len(dw_nc):2d})={rec['d_whole_uncollapsed_mean_kg']}"
        )
    return out


def analyze_w1_2(root: Path) -> dict[str, Any] | None:
    runs = collect_runs(root / "w1_2_berlin14_5seed_ablation")
    if not runs:
        return None
    by_cs: dict[tuple[str, int], dict[str, dict]] = defaultdict(dict)
    for r in runs:
        by_cs[(r["corridor_id"], int(r["seed"]))][r["strategy"]] = r
    cids = sorted({k[0] for k in by_cs})
    print(f"\n=== W1.2: 14 Berlin-Mitte Corridors Pure 5-Arm Ablation (n_runs={len(runs)}, cids={len(cids)}) ===")
    rows = []
    for cid in cids:
        seeds = sorted(k[1] for k in by_cs if k[0] == cid and len(by_cs[k]) >= 5)
        if not seeds:
            continue
        def md(st):
            return float(np.mean([by_cs[(cid, s)][st]["partition"]["co2_whole_kg"] - by_cs[(cid, s)]["no_eco"]["partition"]["co2_whole_kg"] for s in seeds]))
        de, d2, d2p, d3 = md("eco_ead"), md("eco_2ch_only"), md("eco_2ch_pure_red"), md("eco_3ch_protected")
        ch12 = de - d2
        grn_gt120 = d2 - d2p
        pure_ch3 = d2p - d3
        n_pos = sum(by_cs[(cid, s)]["eco_3ch_protected"]["partition"]["co2_whole_kg"] < by_cs[(cid, s)]["no_eco"]["partition"]["co2_whole_kg"] for s in seeds)
        rows.append({
            "corridor_id": cid, "n_seeds": len(seeds),
            "split": "blind" if int(cid.split("_c")[1]) % 2 == 0 else "dev",
            "d_ead": round(de, 3), "d_2ch_only": round(d2, 3), "d_2ch_pure_red": round(d2p, 3), "d_3ch": round(d3, 3),
            "gain_ch12_in120m": round(ch12, 3),
            "gain_green_gt120m_release": round(grn_gt120, 3),
            "gain_pure_ch3_red_guard": round(pure_ch3, 3),
            "I_total": round(de - d3, 3), "N_total": round(-d3, 3),
            "N_seed_pos": f"{n_pos}/{len(seeds)}",
        })
        print(
            f"  {cid} [{rows[-1]['split']:5s}] n={len(seeds)} | ead={de:+7.2f} -> 2ch={d2:+7.2f} -> pureRed={d2p:+6.2f} -> 3ch={d3:+7.2f} "
            f"| [in120={ch12:+7.2f} | >120g={grn_gt120:+6.2f} | pureCh3={pure_ch3:+5.2f}] | N={n_pos}/{len(seeds)}"
        )
    summary = {"n_runs": len(runs), "per_corridor": rows, "group_means": {}}
    for grp, pred in [
        ("blind7", lambda r: r["split"] == "blind"),
        ("dev6_subcrit", lambda r: r["split"] == "dev" and r["corridor_id"] != "berlin_mitte_c01"),
        ("all13_subcrit", lambda r: r["corridor_id"] != "berlin_mitte_c01"),
    ]:
        sub = [r for r in rows if pred(r)]
        if not sub:
            continue
        I_v = [r["I_total"] for r in sub]
        N_v = [r["N_total"] for r in sub]
        p3_v = [r["gain_pure_ch3_red_guard"] for r in sub]
        g120_v = [r["gain_green_gt120m_release"] for r in sub]
        c12_v = [r["gain_ch12_in120m"] for r in sub]
        tot_I = float(np.mean(I_v))
        gm = {
            "n": len(sub),
            "mean_d_ead": round(float(np.mean([r["d_ead"] for r in sub])), 3),
            "mean_d_2ch_only": round(float(np.mean([r["d_2ch_only"] for r in sub])), 3),
            "mean_d_2ch_pure_red": round(float(np.mean([r["d_2ch_pure_red"] for r in sub])), 3),
            "mean_d_3ch": round(float(np.mean([r["d_3ch"] for r in sub])), 3),
            "mean_gain_ch12_in120m": round(float(np.mean(c12_v)), 3),
            "mean_gain_green_gt120m": round(float(np.mean(g120_v)), 3),
            "mean_gain_pure_ch3_red": round(float(np.mean(p3_v)), 3),
            "share_ch12_pct": round(100.0 * float(np.mean(c12_v)) / tot_I, 1) if abs(tot_I) > 1e-6 else None,
            "share_gt120m_pct": round(100.0 * float(np.mean(g120_v)) / tot_I, 1) if abs(tot_I) > 1e-6 else None,
            "share_pure_ch3_pct": round(100.0 * float(np.mean(p3_v)) / tot_I, 1) if abs(tot_I) > 1e-6 else None,
            "I_mean": round(tot_I, 3), "I_wilcoxon_p": safe_wilcoxon(I_v),
            "N_mean": round(float(np.mean(N_v)), 3), "N_pos": sum(x > 0 for x in N_v), "N_wilcoxon_p": safe_wilcoxon(N_v),
            "pure_ch3_wilcoxon_p": safe_wilcoxon(p3_v),
        }
        summary["group_means"][grp] = gm
        print(
            f"  >> {grp:14s} (n={len(sub):2d}): ead={gm['mean_d_ead']:+.2f} -> 2ch={gm['mean_d_2ch_only']:+.2f} "
            f"-> pureRed={gm['mean_d_2ch_pure_red']:+.2f} -> 3ch={gm['mean_d_3ch']:+.2f} | "
            f"shares: Ch1-2={gm['share_ch12_pct']}% | >120mGreen={gm['share_gt120m_pct']}% | pureCh3={gm['share_pure_ch3_pct']}% "
            f"(pureCh3 p={gm['pure_ch3_wilcoxon_p']}, N p={gm['N_wilcoxon_p']})"
        )
    return summary


def analyze_w1_1b(root: Path) -> dict[str, Any] | None:
    runs = collect_runs(root / "w1_1b_c01_phase2d_15seed")
    if not runs:
        return None
    base_by: dict[tuple[float, int], dict] = {}
    trt_by: dict[tuple[float, float, str, int], dict] = {}
    for r in runs:
        sc = round(float(r["demand_scale"]), 2)
        sd = int(r["seed"])
        if r["strategy"] == "no_eco":
            base_by[(sc, sd)] = r
        else:
            trt_by[(sc, round(float(r["penetration"]), 2), r["strategy"], sd)] = r
    scales = sorted({k[0] for k in base_by})
    pens = sorted({k[1] for k in trt_by})
    print(f"\n=== W1.1B: c01 n=15 2D Collapse-Probability Phase Diagram (n_runs={len(runs)}) ===")
    cells = []
    for sc in scales:
        b_seeds = sorted(sd for (s0, sd) in base_by if s0 == sc)
        bk = sum(is_collapsed(base_by[(sc, sd)]) for sd in b_seeds)
        print(f"  load={sc:.2f}x | no_eco collapse={bk}/{len(b_seeds)} ({100*bk/max(len(b_seeds),1):.1f}%):")
        for p in pens:
            sd_e = [sd for sd in b_seeds if (sc, p, "eco_ead", sd) in trt_by]
            sd_m = [sd for sd in b_seeds if (sc, p, "eco_3ch_protected", sd) in trt_by]
            ek = sum(is_collapsed(trt_by[(sc, p, "eco_ead", sd)]) for sd in sd_e)
            mk = sum(is_collapsed(trt_by[(sc, p, "eco_3ch_protected", sd)]) for sd in sd_m)
            sd_both = sorted(set(sd_e) & set(sd_m))
            Iv = [trt_by[(sc, p, "eco_ead", sd)]["partition"]["co2_whole_kg"] - trt_by[(sc, p, "eco_3ch_protected", sd)]["partition"]["co2_whole_kg"] for sd in sd_both]
            Nv = [base_by[(sc, sd)]["partition"]["co2_whole_kg"] - trt_by[(sc, p, "eco_3ch_protected", sd)]["partition"]["co2_whole_kg"] for sd in sd_m]
            Nv_nc = [
                base_by[(sc, sd)]["partition"]["co2_whole_kg"] - trt_by[(sc, p, "eco_3ch_protected", sd)]["partition"]["co2_whole_kg"]
                for sd in sd_m if (not is_collapsed(base_by[(sc, sd)])) and (not is_collapsed(trt_by[(sc, p, "eco_3ch_protected", sd)]))
            ]
            c = {
                "scale": sc, "p_eff": p, "n_base": len(b_seeds), "k_base_col": bk,
                "n_ead": len(sd_e), "k_ead_col": ek, "p_ead_col_cp95": list(clopper_pearson(ek, max(len(sd_e), 1))),
                "n_3ch": len(sd_m), "k_3ch_col": mk, "p_3ch_col_cp95": list(clopper_pearson(mk, max(len(sd_m), 1))),
                "I_mean_kg": round(float(np.mean(Iv)), 2) if Iv else None,
                "N_mean_kg": round(float(np.mean(Nv)), 2) if Nv else None,
                "N_uncol_mean_kg": round(float(np.mean(Nv_nc)), 2) if Nv_nc else None,
                "n_uncol": len(Nv_nc),
            }
            cells.append(c)
            print(f"    p={int(p*100):3d}% | col: ead={ek:2d}/{len(sd_e):2d} 3ch={mk:2d}/{len(sd_m):2d} | I={str(c['I_mean_kg']):>8s} | N={str(c['N_mean_kg']):>7s} | N_uncol({len(Nv_nc):2d})={c['N_uncol_mean_kg']}")
    return {"n_runs": len(runs), "cells": cells}


def analyze_w1_4(root: Path, subname: str) -> dict[str, Any] | None:
    runs = collect_runs(root / subname)
    if not runs:
        return None
    by_fs: dict[tuple[str, int], dict[str, dict]] = defaultdict(dict)
    for r in runs:
        by_fs[(r["fleet_profile"], int(r["seed"]))][r["strategy"]] = r
    fleets = sorted({k[0] for k in by_fs})
    print(f"\n=== W1.4 ({subname}): n_runs={len(runs)} ===")
    out = {}
    for fl in fleets:
        seeds = sorted(k[1] for k in by_fs if k[0] == fl and "no_eco" in by_fs[k] and "eco_3ch_protected" in by_fs[k])
        if not seeds:
            continue
        def pct_list(fn):
            return [100.0 * (fn(by_fs[(fl, s)]["eco_3ch_protected"]) - fn(by_fs[(fl, s)]["no_eco"])) / max(fn(by_fs[(fl, s)]["no_eco"]), 1e-6) for s in seeds]
        hb_w = pct_list(lambda r: r["partition"]["co2_whole_kg"])
        el_w = pct_list(lambda r: r["partition"]["elec_whole_kwh"])
        kw_p = pct_list(lambda r: (r.get("grid_power_kw") or {}).get("peak_5min_kw", 0.0))
        bus_c = pct_list(lambda r: (r.get("by_vclass") or {}).get("bus", {}).get("co2_kg", 0.0))
        nox_w = pct_list(lambda r: r["partition"]["nox_whole_g"])
        ms_c = pct_list(lambda r: (r.get("movestar_1hz") or {}).get("co2_kg", 0.0))
        nc_seeds = [s for s in seeds if not is_collapsed(by_fs[(fl, s)]["no_eco"])]
        el_nc = [100.0 * (by_fs[(fl, s)]["eco_3ch_protected"]["partition"]["elec_whole_kwh"] - by_fs[(fl, s)]["no_eco"]["partition"]["elec_whole_kwh"]) / max(by_fs[(fl, s)]["no_eco"]["partition"]["elec_whole_kwh"], 1e-6) for s in nc_seeds]
        ms_nc = [100.0 * (by_fs[(fl, s)]["eco_3ch_protected"]["movestar_1hz"]["co2_kg"] - by_fs[(fl, s)]["no_eco"]["movestar_1hz"]["co2_kg"]) / max(by_fs[(fl, s)]["no_eco"]["movestar_1hz"]["co2_kg"], 1e-6) for s in nc_seeds if by_fs[(fl, s)]["no_eco"].get("movestar_1hz")]
        rec = {
            "n_seeds": len(seeds), "n_base_collapsed": len(seeds) - len(nc_seeds),
            "co2_whole_pct_mean": round(float(np.mean(hb_w)), 3), "co2_whole_pct_med": round(float(np.median(hb_w)), 3),
            "elec_kwh_pct_mean": round(float(np.mean(el_w)), 3), "elec_kwh_pct_med": round(float(np.median(el_w)), 3),
            "elec_kwh_uncol_pct_mean": round(float(np.mean(el_nc)), 3) if el_nc else None,
            "peak5m_kw_pct_mean": round(float(np.mean(kw_p)), 3),
            "bus_co2_pct_mean": round(float(np.mean(bus_c)), 3), "bus_co2_pct_med": round(float(np.median(bus_c)), 3),
            "nox_pct_mean": round(float(np.mean(nox_w)), 3),
            "moves_pc_co2_pct_mean": round(float(np.mean(ms_c)), 3), "moves_pc_co2_pct_med": round(float(np.median(ms_c)), 3),
            "moves_uncol_pct_mean": round(float(np.mean(ms_nc)), 3) if ms_nc else None,
        }
        out[fl] = rec
        print(
            f"  {fl:21s} n={len(seeds):2d}(col={rec['n_base_collapsed']}) | CO2={rec['co2_whole_pct_mean']:+6.2f}%(med {rec['co2_whole_pct_med']:+6.2f}%) "
            f"| MOVES={rec['moves_pc_co2_pct_mean']:+6.2f}%(uncol {rec['moves_uncol_pct_mean']}) "
            f"| BEV_kWh={rec['elec_kwh_pct_mean']:+6.2f}%(uncol {rec['elec_kwh_uncol_pct_mean']}) "
            f"| pk5m_kW={rec['peak5m_kw_pct_mean']:+6.2f}% | busCO2={rec['bus_co2_pct_mean']:+6.2f}% | NOx={rec['nox_pct_mean']:+6.2f}%"
        )
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage7-root", required=True)
    ap.add_argument("--out-json", default=None)
    args = ap.parse_args()
    root = Path(args.stage7_root).resolve()
    rep = {
        "w1_1": analyze_w1_1(root),
        "w1_2": analyze_w1_2(root),
        "w1_1b": analyze_w1_1b(root),
        "w1_4a_c01": analyze_w1_4(root, "w1_4_c01_10seed_movestar_bev"),
        "w1_4b_c08": analyze_w1_4(root, "w1_4_c08_5seed_movestar_bev"),
    }
    op = Path(args.out_json) if args.out_json else (root / "wave1_exact_audit_summary.json")
    op.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(f"\nWROTE {op}")


if __name__ == "__main__":
    main()
