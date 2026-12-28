#!/usr/bin/env python3
"""Merge the 3 completed gpu1 Stage 8 R3 (10% Berlin, 40 MATSim iters x 6 outer passes)
summary JSONs (t47151 F+A_base, t47152 A_eco_ead, t47153 A_eco_3ch_protected) into the
canonical unified STAGE8_R3_CONVERGENCE_SUMMARY.json using the exact paired_comparison
and prespecified adjudication rules from stage8_berlin_10pct_convergence.py.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


def main() -> None:
    repo = Path(r"E:\papers\Nature_Emissions")
    d = repo / "05_experiment_runs/stage8_v5_remediation_20261220"

    f_sum = json.loads((d / "STAGE8_R3_F_COMPLETE_SUMMARY.json").read_text(encoding="utf-8"))
    a_base = json.loads((d / "STAGE8_R3_CONVERGENCE_SUMMARY_A_base.json").read_text(encoding="utf-8"))
    a_ead = json.loads((d / "STAGE8_R3_CONVERGENCE_SUMMARY_arm_ead.json").read_text(encoding="utf-8"))
    a_prot = json.loads((d / "STAGE8_R3_CONVERGENCE_SUMMARY_arm_prot.json").read_text(encoding="utf-8"))

    # Verify identical experimental configuration across all 4 artifacts
    req_keys = [
        "unit_name", "corridor_ids", "matsim_sample", "matsim_iterations",
        "max_outer_iters", "tol_raw", "tol_step", "msa_gamma",
        "matsim_seed", "sumo_seeds", "fleet_profile",
    ]
    for name, obj in [("A_base", a_base), ("A_ead", a_ead), ("A_prot", a_prot)]:
        for k in req_keys:
            assert obj[k] == f_sum[k], f"Mismatch on {k} between F and {name}: {obj[k]} != {f_sum[k]}"
        print(f"Verified config parity: {name:6s} | elapsed_s={obj['elapsed_s']:9.2f} | behs={list(obj['results_by_behavior'].keys())}")

    beh_A: dict[str, Any] = {
        "no_eco": a_base["results_by_behavior"]["A"]["no_eco"],
        "eco_ead": a_ead["results_by_behavior"]["A"]["eco_ead"],
        "eco_3ch_protected": a_prot["results_by_behavior"]["A"]["eco_3ch_protected"],
    }

    b0 = beh_A["no_eco"]
    be = beh_A["eco_ead"]
    bp = beh_A["eco_3ch_protected"]
    comp: dict[str, Any] = {}
    for label, key in [
        ("micro_peak", "E_micro_with_internal_peak_kg"),
        ("catchment_3km_peak", "E_catchment_3km_peak_kg"),
        ("whole_peak", "E_whole_peak_kg"),
        ("whole_day_car_only", "E_whole_day_car_only_kg"),
        ("whole_day_with_uba_pt", "E_whole_day_with_uba_pt_kg"),
    ]:
        comp[label] = {
            "dE_ead_vs_no_eco_kg": round(be[key] - b0[key], 2),
            "dE_3ch_vs_no_eco_kg": round(bp[key] - b0[key], 2),
            "I_3ch_improvement_over_ead_kg": round(be[key] - bp[key], 2),
            "N_3ch_net_saving_over_no_eco_kg": round(b0[key] - bp[key], 2),
        }

    k_min = min(len(be["outer_trace"]), len(bp["outer_trace"]))
    per_k = []
    for kk in range(k_min):
        te = be["outer_trace"][kk]
        tp = bp["outer_trace"][kk]
        per_k.append({
            "outer_k": kk,
            "I_day_car_only_t": round((te["E_day_car_only_kg"] - tp["E_day_car_only_kg"]) / 1000.0, 3),
            "I_day_with_pt_t": round((te["E_day_with_uba_pt_kg"] - tp["E_day_with_uba_pt_kg"]) / 1000.0, 3),
            "N_day_car_only_t": round((b0["E_whole_day_car_only_kg"] - tp["E_day_car_only_kg"]) / 1000.0, 3),
            "N_day_with_pt_t": round((b0["E_whole_day_with_uba_pt_kg"] - tp["E_day_with_uba_pt_kg"]) / 1000.0, 3),
            "ead_raw_res": te["raw_fp_residual"],
            "p3ch_raw_res": tp["raw_fp_residual"],
        })
    comp["per_outer_k_comparison"] = per_k

    # Full 6-pass trace comparing eco_ead at k=0..5 against converged eco_3ch_protected (held at k=2 for k>=3)
    tp_conv = bp["outer_trace"][-1]
    per_k_held = []
    for te in be["outer_trace"]:
        kk = te["outer_k"]
        tp_ref = bp["outer_trace"][kk] if kk < len(bp["outer_trace"]) else tp_conv
        per_k_held.append({
            "outer_k": kk,
            "prot_outer_k_used": tp_ref["outer_k"],
            "I_day_car_only_t": round((te["E_day_car_only_kg"] - tp_ref["E_day_car_only_kg"]) / 1000.0, 3),
            "I_day_with_pt_t": round((te["E_day_with_uba_pt_kg"] - tp_ref["E_day_with_uba_pt_kg"]) / 1000.0, 3),
            "ead_raw_res": te["raw_fp_residual"],
            "p3ch_raw_res": tp_ref["raw_fp_residual"],
        })
    comp["per_outer_k_ead_vs_prot_held"] = per_k_held

    both_strict = bool(be["strict_fp_converged"] and bp["strict_fp_converged"])
    sign_stable_car = (len(per_k) >= 2 and (per_k[-1]["I_day_car_only_t"] * per_k[-2]["I_day_car_only_t"] > 0))
    sign_stable_pt = (len(per_k) >= 2 and (per_k[-1]["I_day_with_pt_t"] * per_k[-2]["I_day_with_pt_t"] > 0))
    comp["adjudication"] = {
        "both_arms_strict_fp_converged": both_strict,
        "ead_strict_fp_converged": bool(be["strict_fp_converged"]),
        "p3ch_strict_fp_converged": bool(bp["strict_fp_converged"]),
        "ead_outer_iters_executed": int(be["outer_iters_executed"]),
        "p3ch_outer_iters_executed": int(bp["outer_iters_executed"]),
        "ead_final_raw_fp_residual": be["final_raw_fp_residual"],
        "p3ch_final_raw_fp_residual": bp["final_raw_fp_residual"],
        "I_car_sign_stable_last2": sign_stable_car,
        "I_pt_sign_stable_last2": sign_stable_pt,
        "prespecified_claim_status": (
            "CONVERGED_EQUILIBRIUM"
            if (both_strict and sign_stable_car and sign_stable_pt)
            else "BOUNDED_SENSITIVITY_ONLY"
        ),
    }
    beh_A["paired_comparison"] = comp

    total_compute_s = round(
        f_sum["elapsed_s"] + a_base["elapsed_s"] + a_ead["elapsed_s"] + a_prot["elapsed_s"], 2
    )
    unified = {
        "stage": "stage8_r3_berlin_matsim_convergence",
        "schema_version": "v5_complete_boundary_20261220",
        "unit_name": f_sum["unit_name"],
        "corridor_ids": f_sum["corridor_ids"],
        "matsim_sample": f_sum["matsim_sample"],
        "matsim_iterations": f_sum["matsim_iterations"],
        "max_outer_iters": f_sum["max_outer_iters"],
        "tol_raw": f_sum["tol_raw"],
        "tol_step": f_sum["tol_step"],
        "msa_gamma": f_sum["msa_gamma"],
        "matsim_seed": f_sum["matsim_seed"],
        "sumo_seeds": f_sum["sumo_seeds"],
        "fleet_profile": f_sum["fleet_profile"],
        "provenance_tasks": {
            "F_complete_and_A_base": "t47151",
            "A_eco_ead_6outer": "t47152",
            "A_eco_3ch_protected_3outer_converged": "t47153",
            "F_elapsed_s": f_sum["elapsed_s"],
            "A_base_elapsed_s": a_base["elapsed_s"],
            "A_ead_elapsed_s": a_ead["elapsed_s"],
            "A_prot_elapsed_s": a_prot["elapsed_s"],
            "total_compute_s": total_compute_s,
            "total_compute_h": round(total_compute_s / 3600.0, 2),
        },
        "elapsed_s": total_compute_s,
        "results_by_behavior": {
            "F": f_sum["results_by_behavior"]["F"],
            "A": beh_A,
        },
    }

    txt = json.dumps(unified, indent=2)
    out1 = d / "STAGE8_R3_CONVERGENCE_SUMMARY.json"
    out2 = (
        repo
        / "07_submission_package_paper1_ns/06_Code_and_Data_Reproducibility_Release"
        / "verified_manifests/STAGE8_R3_CONVERGENCE_SUMMARY.json"
    )
    for out in (out1, out2):
        tmp = out.with_suffix(".json.tmp")
        tmp.write_text(txt, encoding="utf-8")
        os.replace(tmp, out)
        print("Wrote:", out)

    print("\n=== F PAIRED COMPARISON (10% Berlin, Complete Boundary) ===")
    print(json.dumps(unified["results_by_behavior"]["F"]["paired_comparison"], indent=2))

    print("\n=== F 4-MODEL OUTSIDE CALIBRATION SPREAD ===")
    f0, fe, fp = [unified["results_by_behavior"]["F"][st] for st in ["no_eco", "eco_ead", "eco_3ch_protected"]]
    for mname, fn in [
        ("state_dep", lambda s: s["E_whole_day_car_only_kg"]),
        ("const_speed", lambda s: s["E_whole_day_const_speed_kg"]),
        ("cv_global", lambda s: s["E_micro_with_internal_peak_kg"] + s["calibrated_outside"]["outside_day_co2_cal_glob_kg"]),
        ("cv_roadclass", lambda s: s["E_micro_with_internal_peak_kg"] + s["calibrated_outside"]["outside_day_co2_cal_rc_kg"]),
    ]:
        print(
            f"  F {mname:13s}: dE_ead={(fn(fe)-fn(f0))/1000:+.3f} t | "
            f"dE_prot={(fn(fp)-fn(f0))/1000:+.3f} t | "
            f"I={(fn(fe)-fn(fp))/1000:+.3f} t | N={(fn(f0)-fn(fp))/1000:+.3f} t"
        )

    print("\n=== A BASELINE (10% Berlin, 40 MATSim iters) ===")
    print(
        f"  no_eco A: E_car={b0['E_whole_day_car_only_kg']/1000:.3f} t, "
        f"E_pt={b0['E_whole_day_with_uba_pt_kg']/1000:.3f} t, "
        f"3km_peak={b0['E_catchment_3km_peak_kg']/1000:.3f} t, "
        f"mode_legs={b0['matsim_metrics']['mode_legs']}"
    )

    print("\n=== A PAIRED COMPARISON & ADJUDICATION ===")
    print(json.dumps(comp, indent=2))

    print("\n=== A OUTER TRACES ===")
    for st in ["eco_ead", "eco_3ch_protected"]:
        print(f"-- {st} (strict_conv={beh_A[st]['strict_fp_converged']}, outer_iters={beh_A[st]['outer_iters_executed']}) --")
        for tr in beh_A[st]["outer_trace"]:
            print(
                f"  k={tr['outer_k']+1}: raw_res={tr['raw_fp_residual']:.4f}, "
                f"step={tr['damped_step']:.4f}, "
                f"E_car={tr['E_day_car_only_kg']/1000:.2f}t, "
                f"E_pt={tr['E_day_with_uba_pt_kg']/1000:.2f}t, "
                f"fc={tr['fc_applied']}, a_raw={tr['alphas_raw_out']}"
            )
    print(f"\nTotal gpu1 compute: {total_compute_s:.1f} s ({total_compute_s/3600:.2f} h)")


if __name__ == "__main__":
    main()
