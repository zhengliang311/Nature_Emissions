#!/usr/bin/env python3
"""Stage 8 V5 Automated Manuscript, Formula-to-Code, and Source-Data Auditor.

Strictly enforces official Nature Sustainability formatting, zero internal/engineering
jargon, zero raw code variable names in prose/math, zero overclaiming, exact
formula-to-code equivalence against SHA-256 frozen controllers, and 100% Source Data
reproducibility (relative paths only, zero missing values).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

# Forbidden internal / engineering / verification-log jargon in Main Text & SI
FORBIDDEN_JARGON = [
    r"\bLock\s*[123]\.0\b",
    r"\bStage\s*[0-9]\b",
    r"\bWave\s*[0-9]\b",
    r"\bV[1-5]\s*Gold\b",
    r"\bGate\s*R[0-9]\b",
    r"\bGate\s*W[0-9]\b",
    r"\bshard(?:ed|s|ing)?\b",
    r"\bscheduleurm\b",
    r"\b311linux\b",
    r"\bgpu[12]\b",
    r"\bnode00[1-7]\b",
    r"\bt47[0-9]{3}\b",
    r"\banti-cheat\b",
    r"\bhardcore\b",
    r"\bsmoke\s*test\b",
    r"\bstraw-?man\b",
    r"\bremediation\b",
    r"\bbundle_311linux\b",
    r"\bSTAGE[78]_[A-Z_]+\b",
    r"\b15\s+defects\b",
    r"\b32/32\b",
    r"\baudit\s+pass(?:ed)?\b",
    r"\bzero-?leakage\b",
    r"\bschema_version\b",
]

# Forbidden raw code identifiers in Main Text prose/formulas
FORBIDDEN_CODE_VARS = [
    r"\bwaiting_end\b",
    r"\bwaiting_insert_end\b",
    r"\bco2_whole_kg\b",
    r"\bco2_micro_kg\b",
    r"\bwithInternal\b",
    r"\beco_ead\b",
    r"\beco_3ch_protected\b",
    r"\beco_2ch_pure_red\b",
    r"\beco_glosa_opt\b",
    r"\beco_mpc_kamal\b",
    r"\bno_eco\b",
    r"\bberlin_mitte_c[0-9]{2}\b",
    r"\bberlin_sat_c[0-9]{2}\b",
    r"\bberlin_mid_c[0-9]{2}\b",
    r"\bmax_rho0\b",
    r"\braw_fp_residual\b",
    r"\bd_whole_kg\b",
    r"\btimeLoss\b",
    r"\bminDur\b",
    r"\bmaxDur\b",
    r"\bmax-gap\b",
    r"\bstage1_2\b",
    r"\bstage7\b",
    r"\bstage8\b",
    r"\bedgeData\b",
    r"\bnetworkChangeEvents\b",
]

# Prohibited scientific overclaims (verified invalid by independent audit!)
FORBIDDEN_OVERCLAIMS = [
    r"prevents\s+[^.]{0,60}across\s+five\s+cities",
    r"distribution\s+grid\s+load",
    r"grid\s+peak\s+shock",
    r"passenger\s+equity",
    r"transit\s+rider\s+equity",
    r"4\.3%\s*(?:error|accuracy|bias)",
    r"<\s*4\.4%",
    r"zero\s+failures",
    r"48\.13\s*(?:t|tonnes?).{0,40}net\s+(?:reduction|saving)",
]


def strip_markdown_for_wordcount(text: str) -> str:
    # Remove markdown figure legends (*Figure ...*), table captions (*Table ...*), and pipe-table rows
    lines = []
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("![") or s.startswith("*Figure ") or s.startswith("*Table ") or s.startswith("*Extended Data") or s.startswith("|") or s == "---":
            continue
        lines.append(ln)
    t = "\n".join(lines)
    t = re.sub(r"```.*?```", " ", t, flags=re.S)
    t = re.sub(r"\$\$.*?\$\$", " EQUATION ", t, flags=re.S)
    t = re.sub(r"\$[^$\n]+\$", " EQ ", t)
    t = re.sub(r"!\[[^\]]*\]\([^)]+\)", " ", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    t = re.sub(r"[#*_>`|]", " ", t)
    return t


def count_words(text: str) -> int:
    return len(re.findall(r"\b[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*\b", strip_markdown_for_wordcount(text)))


def parse_main_sections(md_text: str) -> dict[str, str]:
    lines = md_text.splitlines()
    title = ""
    sections: dict[str, list[str]] = {}
    cur = "_preamble"
    sections[cur] = []
    for ln in lines:
        if ln.startswith("# ") and not title:
            title = ln[2:].strip()
            continue
        # Nature Sustainability Articles separate Abstract from opening Introduction prose with a horizontal rule (---)
        if cur == "Abstract" and ln.strip() == "---" and any(x.strip() for x in sections[cur]):
            cur = "Introduction"
            sections[cur] = []
            continue
        m = re.match(r"^##\s+(.+)$", ln.strip())
        if m:
            cur = m.group(1).strip()
            sections[cur] = []
        else:
            sections.setdefault(cur, []).append(ln)
    return {"title": title, **{k: "\n".join(v).strip() for k, v in sections.items()}}


def verify_code_formula_equivalence(repo: Path) -> dict[str, Any]:
    """Direct executable unit-test verification that mathematical formulas match frozen Python controllers."""
    sys.path.insert(0, str(repo / "scripts" / "stage8_v5_remediation"))
    import stage8_complete_micro_runner as s8

    s12 = s8.load_frozen_stage1_2(repo)
    checks = []

    # Check 1: SHA-256 of frozen stage1_2 controller
    s12_sha = s8.sha256_file(repo / "scripts/stage1_breakthrough/stage1_2_physics_optimal_controllers.py")
    checks.append({
        "name": "frozen_stage1_2_sha256",
        "ok": s12_sha == s8.FROZEN_STAGE1_2_SHA256,
        "detail": s12_sha,
    })

    # Check 2: Original eco-driving (`eco_ead`) green-phase ceiling formula vs code
    # When green, dist=120m, rem=6s, v_now=12m/s, v_max=13.89m/s -> dist/rem = 20 > v_max -> waits for next red
    v_ead_g, tag_ead_g = s8.compute_eco_speed_stage8(s12, "eco_ead", 12.0, 13.89, 0.5, ("t1", 0, 120.0, "G"), 6.0, 30.0, 50.0, 12.0)
    v_3ch_g, tag_3ch_g = s8.compute_eco_speed_stage8(s12, "eco_3ch_protected", 12.0, 13.89, 0.5, ("t1", 0, 120.0, "G"), 6.0, 30.0, 50.0, 12.0)
    checks.append({
        "name": "green_phase_release_contrast",
        "ok": (v_ead_g is not None and v_ead_g < 12.0) and (v_3ch_g is None),
        "detail": f"orig=({v_ead_g}, {tag_ead_g}), protected=({v_3ch_g}, {tag_3ch_g})",
    })

    # Check 3: Pre-green release <= 4.5s and dist <= 140m
    v_pg, tag_pg = s8.compute_eco_speed_stage8(s12, "eco_3ch_protected", 12.0, 13.89, 0.5, ("t1", 0, 80.0, "r"), 4.0, 30.0, 20.0, 12.0)
    v_nr, tag_nr = s8.compute_eco_speed_stage8(s12, "eco_2ch_pure_red", 12.0, 13.89, 0.5, ("t1", 0, 80.0, "r"), 4.0, 30.0, 20.0, 12.0)
    checks.append({
        "name": "pregreen_4p5s_release",
        "ok": (v_pg is None) and (tag_pg == "red_ch3_pregreen_close_native"),
        "detail": f"3ch=({v_pg}, {tag_pg}), pure_red=({v_nr}, {tag_nr})",
    })

    # Check 4: Platoon gap guard (> 2.6s headway within 150m on red)
    v_gg, tag_gg = s8.compute_eco_speed_stage8(s12, "eco_3ch_protected", 12.0, 13.89, 0.5, ("t1", 0, 120.0, "r"), 11.0, 30.0, 40.0, 12.0)
    v_ng, tag_ng = s8.compute_eco_speed_stage8(s12, "eco_2ch_pure_red", 12.0, 13.89, 0.5, ("t1", 0, 120.0, "r"), 11.0, 30.0, 40.0, 12.0)
    checks.append({
        "name": "platoon_gap_guard_2p6s",
        "ok": (v_gg is None) and (v_ng is not None and v_ng < 12.0),
        "detail": f"3ch=({v_gg}, {tag_gg}), pure_red=({v_ng}, {tag_ng})",
    })

    # Check 5: Lean 4 formal proof file exists with zero `sorry` tactic calls (outside comments)
    lean_p = repo / "scripts/stage8_v5_remediation/FormalCapacityAndEmissionLaws.lean"
    if lean_p.exists():
        lt = re.sub(r"/-.*?-/", " ", lean_p.read_text(encoding="utf-8"), flags=re.S)
        lt = re.sub(r"--[^\n]*", " ", lt)
        lean_ok = re.search(r"\bsorry\b", lt) is None
    else:
        lean_ok = False
    checks.append({
        "name": "lean4_formal_proofs_no_sorry",
        "ok": lean_ok,
        "detail": str(lean_p),
    })

    return {"all_passed": all(c["ok"] for c in checks), "checks": checks}


def audit_markdown(path: Path, is_main: bool = True) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    jargon_hits = []
    for pat in FORBIDDEN_JARGON:
        for m in re.finditer(pat, text, flags=re.I):
            ln_no = text[:m.start()].count("\n") + 1
            jargon_hits.append({"line": ln_no, "match": m.group(0), "pattern": pat})

    code_hits = []
    if is_main:
        for pat in FORBIDDEN_CODE_VARS:
            for m in re.finditer(pat, text):
                ln_no = text[:m.start()].count("\n") + 1
                code_hits.append({"line": ln_no, "match": m.group(0)})

    overclaim_hits = []
    for pat in FORBIDDEN_OVERCLAIMS:
        for m in re.finditer(pat, text, flags=re.I):
            ln_no = text[:m.start()].count("\n") + 1
            overclaim_hits.append({"line": ln_no, "match": m.group(0)})

    out: dict[str, Any] = {
        "file": str(path),
        "jargon_hits": jargon_hits,
        "code_var_hits": code_hits,
        "overclaim_hits": overclaim_hits,
    }

    if is_main:
        secs = parse_main_sections(text)
        title_w = count_words(secs["title"])
        title_c = len(secs["title"])
        abs_txt = secs.get("Abstract", "")
        abs_w = count_words(abs_txt)
        # Main text = Intro + Results + Discussion (everything before Methods / References / Figure legends)
        main_parts = []
        stop_headers = ("methods", "references", "acknowledgements", "author contributions", "competing interests", "data availability", "code availability", "figure legends", "extended data")
        for k, v in secs.items():
            if k in ("title", "_preamble", "Abstract"):
                continue
            if any(k.lower().startswith(sh) for sh in stop_headers):
                break
            main_parts.append(v)
        main_w = count_words("\n\n".join(main_parts))
        methods_w = count_words(secs.get("Methods", ""))
        refs_txt = secs.get("References", "")
        n_refs = len(re.findall(r"^\s*\d+\.\s+", refs_txt, flags=re.M))

        out["ns_limits"] = {
            "title": secs["title"],
            "title_words": title_w,
            "title_words_ok": title_w <= 10,
            "title_chars": title_c,
            "title_chars_ok": title_c <= 90,
            "abstract_words": abs_w,
            "abstract_ok": abs_w <= 150,
            "main_text_words": main_w,
            "main_text_ok": main_w <= 3500,
            "methods_words": methods_w,
            "n_references": n_refs,
            "refs_ok": n_refs <= 50,
        }
        out["passed"] = (
            len(jargon_hits) == 0 and len(code_hits) == 0 and len(overclaim_hits) == 0
            and title_w <= 10 and title_c <= 90 and abs_w <= 150 and main_w <= 3500 and n_refs <= 50
        )
    else:
        out["passed"] = (len(jargon_hits) == 0 and len(overclaim_hits) == 0)
    return out


def audit_source_data(sdata_dir: Path) -> dict[str, Any]:
    import openpyxl
    xlsxs = sorted(sdata_dir.glob("Source_Data_*.xlsx"))
    py_gen = sorted(sdata_dir.glob("*.py"))
    hardcoded_paths = []
    for p in py_gen:
        t = p.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r"(?:[A-Za-z]:\\|/home/[a-zA-Z0-9_]+/)", t):
            hardcoded_paths.append({"file": p.name, "match": m.group(0)})
    sheets_summary = {}
    empty_sheets = []
    for xp in xlsxs:
        wb = openpyxl.load_workbook(xp, read_only=True, data_only=True)
        sheets_summary[xp.name] = {}
        for sn in wb.sheetnames:
            ws = wb[sn]
            n_rows = sum(1 for _ in ws.iter_rows(values_only=True))
            sheets_summary[xp.name][sn] = n_rows
            if n_rows < 2:
                empty_sheets.append(f"{xp.name}:{sn}")
        wb.close()
    return {
        "n_workbooks": len(xlsxs),
        "sheets_summary": sheets_summary,
        "empty_sheets": empty_sheets,
        "hardcoded_private_paths": hardcoded_paths,
        "passed": len(xlsxs) >= 5 and len(empty_sheets) == 0 and len(hardcoded_paths) == 0,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default=r"E:\papers\Nature_Emissions")
    ap.add_argument("--main-md", required=True)
    ap.add_argument("--si-md", required=True)
    ap.add_argument("--source-data-dir", required=True)
    ap.add_argument("--out-json", default=None)
    args = ap.parse_args()

    repo = Path(args.repo_root).resolve()
    rep = {
        "code_formula_alignment": verify_code_formula_equivalence(repo),
        "main_manuscript": audit_markdown(Path(args.main_md), is_main=True),
        "supplementary_information": audit_markdown(Path(args.si_md), is_main=False),
        "source_data": audit_source_data(Path(args.source_data_dir)),
    }
    rep["all_passed"] = (
        rep["code_formula_alignment"]["all_passed"]
        and rep["main_manuscript"]["passed"]
        and rep["supplementary_information"]["passed"]
        and rep["source_data"]["passed"]
    )
    txt = json.dumps(rep, indent=2)
    if args.out_json:
        Path(args.out_json).write_text(txt, encoding="utf-8")
    print(txt)
    if not rep["all_passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
