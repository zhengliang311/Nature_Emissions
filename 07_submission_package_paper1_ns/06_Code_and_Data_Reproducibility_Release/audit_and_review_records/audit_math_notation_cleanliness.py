#!/usr/bin/env python3
"""Verify ZERO code-style variable names appear in Main Manuscript, SI (outside Table S12),
Cover Letter, and Reporting Summary."""
from __future__ import annotations

import re
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent.parent
PATTERN = re.compile(
    r"\b(?:minDur|maxDur|rem_s|dist_m|ldr_gap_s|v_now|v_glide_min|a_fuel_cut|protect_dist|"
    r"peak_5min_kw|raw_fp_residual|damped_step|pt_asc|car_asc|col_s|use_pt|flow_cap_factor|"
    r"waiting_end|eco_ead|eco_3ch_protected|eco_3ch|eco_2ch_only|eco_2ch_pure_red|"
    r"eco_glosa_opt|eco_mpc_kamal|no_eco|cal_rc|alpha_bias_med|alpha_mae|alpha_rmse|"
    r"catch2km_co2_err_med|dVKT|ACT_MINMAX|NATIVE_FIX|p_1s|p_2s)\b|\bwe\s*[=≥]|\btp\s*="
)


def scan_file(path: Path, skip_table_s12: bool = False) -> list[tuple[int, list[str]]]:
    hits = []
    in_s12 = False
    for idx, ln in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if skip_table_s12:
            if ln.startswith("## Table S12"):
                in_s12 = True
                continue
            if in_s12 and ln.startswith("## Table S13"):
                in_s12 = False
            if in_s12:
                continue
        found = PATTERN.findall(ln)
        if found:
            hits.append((idx, found))
    return hits


def main() -> None:
    targets = [
        (PKG / "01_Main_Manuscript/NS_Main_Manuscript_Submission.md", False),
        (PKG / "02_Supplementary_Information/NS_Supplementary_Information.md", True),
        (PKG / "05_Editorial_Submission_Forms/Cover_Letter_Nature_Sustainability.md", False),
        (PKG / "05_Editorial_Submission_Forms/Nature_Portfolio_Reporting_Summary.md", False),
    ]
    total_hits = 0
    for fp, skip_s12 in targets:
        hits = scan_file(fp, skip_table_s12=skip_s12)
        print(f"{fp.name}: {len(hits)} offending lines" + (" (excl. dedicated Table S12)" if skip_s12 else ""))
        for ln_no, toks in hits:
            print(f"  L{ln_no}: {toks}")
        total_hits += len(hits)
    if total_hits > 0:
        sys.exit(1)
    print("=== ZERO-CODE-MATH HYGIENE AUDIT: 100% CLEAN (0 OFFENDERS) ===")


if __name__ == "__main__":
    main()
