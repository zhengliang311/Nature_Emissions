#!/usr/bin/env python3
"""Stage V7-5: Merge all 18 strictly converged 10% Open Berlin MATSim arms (F, R, A x 6 strategies)
and reconcile every arm against its exact code-path-matched TimeVariantNetwork identity (1.0x)
baseline (`TVN_ID1`) to eliminate the MATSim internal TimeVariantNetwork toggle offset (-130 t/day).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def main() -> None:
    base = Path(r"E:\papers\Nature_Emissions\05_experiment_runs\stage10_v7_rebirth")
    tvn = json.loads((base / "V7_5_CITYWIDE_MATSIM_TVN_ID1_BASELINES.json").read_text(encoding="utf-8"))["baselines"]
    f_all = json.loads((base / "V7_5_CITYWIDE_MATSIM_SUMMARY_F_all6.json").read_text(encoding="utf-8"))["result"]
    r_gp = json.loads((base / "V7_5_CITYWIDE_MATSIM_SUMMARY_R_gp.json").read_text(encoding="utf-8"))["result"]
    r_gq = json.loads((base / "V7_5_CITYWIDE_MATSIM_SUMMARY_R_gq.json").read_text(encoding="utf-8"))["result"]
    a_gp = json.loads((base / "V7_5_CITYWIDE_MATSIM_SUMMARY_A_gp.json").read_text(encoding="utf-8"))["result"]
    a_gq = json.loads((base / "V7_5_CITYWIDE_MATSIM_SUMMARY_A_gq.json").read_text(encoding="utf-8"))["result"]

    merged: dict[str, Any] = {
        "schema": "v7_5_citywide_matsim_unified_tvn_id1_v2",
        "matsim_sample": "10pct",
        "tol_raw": 0.01,
        "baseline_methodology": "Exact code-path-matched TimeVariantNetwork identity (scaleFactor=1.00000) baseline per behavioural regime (F, R, A)",
        "results": {},
    }

    raw_by_beh = {
        "F": (f_all["no_eco"], f_all["arterial_regime_counts"], f_all["strategies"]),
        "R": (r_gp["no_eco"], r_gp["arterial_regime_counts"], {**r_gp["strategies"], **r_gq["strategies"]}),
        "A": (a_gp["no_eco"], a_gp["arterial_regime_counts"], {**a_gp["strategies"], **a_gq["strategies"]}),
    }

    all_conv = True
    for beh in ("F", "R", "A"):
        ne_raw, reg_cnt, strats_raw = raw_by_beh[beh]
        b_id1 = tvn[beh]
        strats_out: dict[str, Any] = {}
        print(f"\n=== {beh} (TVN_ID1 E_peak={b_id1['E_peak_kg']/1000:.3f} t/h, E_day_pt={b_id1['E_day_with_pt_kg']/1000:.2f} t, car={b_id1['mode_legs'].get('car')}) ===")
        for st in ("glosa_std", "glidepath_ead", "queue_ead", "glosa_di", "glidepath_di", "queue_di"):
            sr = dict(strats_raw[st])
            if not sr.get("strict_fp_converged", False):
                all_conv = False
            # Compute exact artifact-free deltas vs matched TVN_ID1 baseline!
            d_peak_macro_kg = float(sr["E_peak_kg"]) - float(b_id1["E_peak_kg"])
            d_peak_macro_t = d_peak_macro_kg / 1000.0
            d_peak_micro_t = float(sr["micro_peak_residual_t"])
            d_peak_coupled_t = d_peak_macro_t + d_peak_micro_t
            d_day_car_macro_t = (float(sr["E_day_car_macro_kg"]) - float(b_id1["E_day_car_kg"])) / 1000.0
            d_day_pt_macro_t = (float(sr["E_day_with_pt_macro_kg"]) - float(b_id1["E_day_with_pt_kg"])) / 1000.0
            d_day_car_coupled_t = (float(sr["E_day_car_coupled_kg"]) - float(b_id1["E_day_car_kg"])) / 1000.0
            d_day_pt_coupled_t = (float(sr["E_day_with_pt_coupled_kg"]) - float(b_id1["E_day_with_pt_kg"])) / 1000.0
            d_car_legs = int(sr["mode_legs"].get("car", 0)) - int(b_id1["mode_legs"].get("car", 0))
            d_pt_legs = int(sr["mode_legs"].get("pt", 0)) - int(b_id1["mode_legs"].get("pt", 0))

            # Preserve legacy raw-no_eco deltas under `_raw_vs_no_tvn` and set primary fields to exact TVN_ID1!
            sr["delta_vs_no_tvn_legacy"] = {
                "peak_macro_kg": sr["link_delta_map_summary"]["total_delta_peak_co2_kg"],
                "day_pt_coupled_t": sr["delta_day_pt_coupled_vs_no_eco_t"],
            }
            sr["link_delta_map_summary"] = {
                "total_delta_peak_co2_kg": round(d_peak_macro_kg, 2),
                "total_delta_day_co2_kg": round(d_day_car_macro_t * 1000.0, 2),
            }
            sr["delta_peak_macro_t"] = round(d_peak_macro_t, 4)
            sr["delta_peak_coupled_t"] = round(d_peak_coupled_t, 4)
            sr["delta_day_car_macro_vs_no_eco_t"] = round(d_day_car_macro_t, 3)
            sr["delta_day_pt_macro_vs_no_eco_t"] = round(d_day_pt_macro_t, 3)
            sr["delta_day_car_coupled_vs_no_eco_t"] = round(d_day_car_coupled_t, 3)
            sr["delta_day_pt_coupled_vs_no_eco_t"] = round(d_day_pt_coupled_t, 3)
            sr["delta_car_legs_vs_tvn_id1"] = d_car_legs
            sr["delta_pt_legs_vs_tvn_id1"] = d_pt_legs
            strats_out[st] = sr
            print(
                f"  {st:14s}: conv={sr['strict_fp_converged']} res={sr['final_raw_fp_residual']:.5f} it={sr['outer_iters']} | "
                f"peak_mac={d_peak_macro_t:+.3f} peak_mic={d_peak_micro_t:+.3f} PEAK_COUPLED={d_peak_coupled_t:+.3f} t/h | "
                f"DAY_PT_COUPLED={d_day_pt_coupled_t:+.2f} t/day | dCar={d_car_legs:+d} dPT={d_pt_legs:+d}"
            )
        merged["results"][beh] = {
            "arterial_regime_counts": reg_cnt,
            "no_eco_tvn_id1": b_id1,
            "no_eco_raw_no_tvn": {
                "E_peak_kg": ne_raw["E_peak_kg"],
                "E_day_car_kg": ne_raw["E_day_car_kg"],
                "E_day_with_pt_kg": ne_raw["E_day_with_pt_kg"],
                "mode_legs": ne_raw["mode_legs"],
            },
            "strategies": strats_out,
            "all_arms_strictly_converged": all(s["strict_fp_converged"] for s in strats_out.values()),
        }

    merged["all_18_arms_strictly_converged"] = all_conv
    out_p = base / "V7_5_CITYWIDE_MATSIM_SUMMARY.json"
    out_p.write_text(json.dumps(merged, indent=2), encoding="utf-8")
    print(f"\nWROTE {out_p} (all_18_arms_strictly_converged={all_conv})")


if __name__ == "__main__":
    main()
