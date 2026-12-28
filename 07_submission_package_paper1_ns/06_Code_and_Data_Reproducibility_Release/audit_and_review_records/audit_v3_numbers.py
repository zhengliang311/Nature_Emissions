#!/usr/bin/env python3
"""Automated number-consistency audit: verifies V3 Main & SI text against authoritative Stage 7 manifests."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
INP = HERE.parent / "verified_manifests"
PKG = HERE.parent.parent


def main() -> None:
    main_md_p = Path(sys.argv[1]) if len(sys.argv) > 1 else (PKG / "01_Main_Manuscript" / "NS_Main_Manuscript_Submission.md")
    si_md_p = Path(sys.argv[2]) if len(sys.argv) > 2 else (PKG / "02_Supplementary_Information" / "NS_Supplementary_Information.md")

    main_txt = main_md_p.read_text(encoding="utf-8")
    si_txt = si_md_p.read_text(encoding="utf-8")
    both = main_txt + "\n" + si_txt

    m = json.loads((INP / "STAGE7_MASTER_VERIFICATION_MANIFEST.json").read_text(encoding="utf-8"))
    b3 = json.loads((INP / "bundle_311linux.json").read_text(encoding="utf-8"))
    B = m["blocks"]

    checks: list[tuple[str, str, bool]] = []

    def expect_in(label: str, needle: str, haystack: str = both):
        checks.append((label, needle, needle in haystack))

    def forbid_in(label: str, needle: str, haystack: str = both):
        checks.append((f"FORBID {label}", needle, needle not in haystack))

    # 0. Zero pending placeholders!
    forbid_in("pending placeholder", "PENDING WAVE 3", both)
    forbid_in("TBD placeholder", "TBD", both)

    # 1. Cryptographic hashes (short & full in SI)
    for lk, lval in m["cryptographic_locks"].items():
        if lval.get("expected"):
            expect_in(f"lock {lk} prefix", lval["expected"][:8], si_txt)

    # 2. Core W1.1 c01 n=20
    c01 = B["w1_1_c01_20seed"]["per_corridor"]["berlin_mitte_c01"]["strategies"]
    expect_in("W1.1 ead strict col", f"{c01['eco_ead']['col_strict']}/20", main_txt)
    expect_in("W1.1 ead mean dW", f"{c01['eco_ead']['dW']['mean']:,.1f}", main_txt)
    expect_in("W1.1 3ch strict col", f"{c01['eco_3ch_protected']['col_strict']}/20", main_txt)

    # 3. W4.1C Berlin ACT vs STAT DiD
    did_e = B["w4_1c_berlin_did"]["subcrit13"]["eco_ead"]
    expect_in("W4.1C ACT/STAT ratio", f"{did_e['ratio_act_over_stat']:.2f}", main_txt)

    # 4. W1.4a 100% BEV + peak grid kW + bus/car equity
    f100 = B["w1_4a_c01"]["fleets"]["bev_only"]["strategies"]["eco_ead"]
    expect_in("W1.4a peak 5min kW %", f"{f100['peak_5min_kw_pct']['mean']:.1f}%", main_txt)
    expect_in("W1.4a all NOx %", f"{f100['all_nox_pct']['mean']:.1f}%", main_txt)
    expect_in("W1.4a heavy NOx %", f"{f100['heavy_nox_pct']['mean']:.1f}%", main_txt)
    expect_in("W1.4a bus CO2 %", f"{f100['bus_co2_pct']['mean']:.1f}%", main_txt)

    # 5. Lock 2.0 Blind SatHoldout & Combined n=13
    l2 = B["w2_4_blind_sat_holdout"]["official_lock2_score"]
    expect_in("Lock2 obs dW ead", f"{l2['obs_dW_ead_mean_of_means']:.2f}", main_txt)
    expect_in("Lock2 obs I", f"{l2['obs_I_mean_of_means']:.2f}", main_txt)
    r2_13 = B["w2_4_blind_sat_holdout"]["two_regime_r2_law"]["all_13"]
    expect_in("n=13 blind AUROC", f"{r2_13['auroc_any_ead_col']:.3f}", main_txt)

    # 6. Check B internal lanes & W1.5B w_sg CV
    cb = b3["micro_audit_summary.json"]["checks"]["B_internal_lane_elec"]
    int_pct = 100.0 * cb["edgeData_withInternal_internal_kwh"] / cb["edgeData_withInternal_kwh"]
    expect_in("Check B internal BEV %", f"{int_pct:.1f}%", main_txt)
    wsg_list = b3["wsg_empirical_calibration_summary.json"]["models_5fold_cv"]
    wsg = {r["model"]: r for r in wsg_list} if isinstance(wsg_list, list) else wsg_list
    expect_in("w_sg V2 R2", f"{wsg['exact_stage2_1_state_dep']['r2']:.3f}", main_txt)
    expect_in("w_sg roadclass R2", f"{wsg['cv_roadclass_bounded_wsg']['r2']:.3f}", main_txt)

    # 7. Wave 3 10% (526k) F & A exact figures
    d10fr = json.loads((INP / "stage7_10pct_msa_FR_summary.json").read_text(encoding="utf-8"))
    d10a = json.loads((INP / "stage7_10pct_msa_A_summary.json").read_text(encoding="utf-8"))
    i10f = (d10fr["results_by_behavior"]["F"]["eco_ead"]["E_whole_day_kg"] - d10fr["results_by_behavior"]["F"]["eco_3ch_protected"]["E_whole_day_kg"]) / 1000.0
    i10a = (d10a["results_by_behavior"]["A"]["eco_ead"]["E_whole_day_kg"] - d10a["results_by_behavior"]["A"]["eco_3ch_protected"]["E_whole_day_kg"]) / 1000.0
    expect_in("10% MSA I(F)", f"{i10f:.1f}", main_txt)
    expect_in("10% MSA I(A)", f"{i10a:.1f}", main_txt)

    # 8. Wave 3 1% multi-seed joint_135 (n=6 all-seed + HPC-6t n=5 sensitivity)
    j_files = sorted(INP.glob("stage7_1pct_joint135_ms*_summary.json"))
    expect_in("1% joint_135 n=6", "n = 6", both.replace("*n*", "n"))
    if len(j_files) == 6:
        import numpy as np
        i_a_vals, i_r_vals = [], []
        for fp in j_files:
            dd = json.loads(fp.read_text(encoding="utf-8"))["results_by_behavior"]
            i_a_vals.append((dd["A"]["eco_ead"]["E_whole_day_kg"] - dd["A"]["eco_3ch_protected"]["E_whole_day_kg"]) / 1000.0)
            i_r_vals.append((dd["R"]["eco_ead"]["E_whole_day_kg"] - dd["R"]["eco_3ch_protected"]["E_whole_day_kg"]) / 1000.0)
        expect_in("1% n=6 I(A) mean", f"{np.mean(i_a_vals):.2f}", main_txt)
        expect_in("1% n=6 I(R) mean", f"{np.mean(i_r_vals):.2f}", main_txt)

    # 9. Honest negative/null disclosures MUST be present
    for tag, tok in [
        ("sat_c04 base jammed", "berlin_sat_c04"),
        ("LuST p=0.641 NS", "0.641"),
        ("LA Welch p=0.778", "0.778"),
        ("InTAS F s=1001 tp=133", "133"),
        ("10% R tie disclosure", "1.29"),
        ("EcoMPC A honest disclosure", "62.3"),
    ]:
        expect_in(f"honest disclosure {tag}", tok, both)

    n_pass = sum(ok for _, _, ok in checks)
    n_tot = len(checks)
    print(f"=== V3 NUMBER CONSISTENCY AUDIT: {n_pass}/{n_tot} PASSED ===")
    for lbl, ndl, ok in checks:
        if not ok:
            print(f"  [FAIL] {lbl}: expected token {ndl!r}")
    if n_pass != n_tot:
        sys.exit(1)


if __name__ == "__main__":
    main()
