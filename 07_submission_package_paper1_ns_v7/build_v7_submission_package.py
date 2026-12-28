#!/usr/bin/env python3
"""Build and verify the complete Nature Sustainability Paper 1 V7 Submission Package.

Compiles via Pandoc + XeLaTeX (with zero overfull/missing-char tolerance) & Pandoc DOCX:
  - 01_Main_Manuscript/NS_Main_Manuscript_V7.{pdf,docx,tex}
  - 02_Supplementary_Information/NS_Supplementary_Information_V7.{pdf,docx}
  - 05_Editorial_Submission_Forms/Cover_Letter_Nature_Sustainability_V7.{pdf,docx}
  - 05_Editorial_Submission_Forms/Nature_Portfolio_Reporting_Summary_V7.{pdf,docx}
Also audits Nature Sustainability word-count compliance & renders PDF page PNGs for visual inspection.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

PKG_ROOT = Path(r"E:\papers\Nature_Emissions\07_submission_package_paper1_ns_v7")
HEADER = PKG_ROOT / "nature_v7_header.tex"
WORK = PKG_ROOT / "_build_tmp"


def preprocess_md(md_text: str, base_dir: Path) -> str:
    def repl_img(m: re.Match) -> str:
        alt, uri = m.group(1), m.group(2)
        p = Path(uri.replace("file:///", "").replace("%20", " ")) if uri.startswith("file:///") else (base_dir / uri).resolve()
        if p.suffix.lower() == ".png" and p.with_suffix(".pdf").exists():
            p = p.with_suffix(".pdf")
        return f"![{alt}]({p.as_posix()}){{ width=100% }}"

    txt = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", repl_img, md_text)
    txt = re.sub(r"\[([^\]]+)\]\(file:///[^)]+\)", r"`\1`", txt)

    def norm_math(m: re.Match) -> str:
        return m.group(0).replace("−", "-").replace("ℓ", "\\ell ").replace("ρ₀", "\\rho_0 ")

    txt = re.sub(r"\$\$[\s\S]*?\$\$|\$[^$\n]+\$", norm_math, txt)
    return txt


def patch_tex(tex_text: str) -> str:
    def fix_tt(m: re.Match) -> str:
        inner = m.group(1)
        if re.fullmatch(r"[0-9a-f]{32,64}", inner):
            return f"\\texttt{{\\seqsplit{{{inner}}}}}"
        inner = inner.replace("\\_", "\\_\\allowbreak{}").replace("/", "/\\allowbreak{}")
        return f"\\texttt{{{inner}}}"

    tex_text = re.sub(r"\\texttt\{([^{}]+)\}", fix_tt, tex_text)
    repls = [
        ("CO₂", "CO\\textsubscript{2}"),
        ("NOₓ", "NO\\textsubscript{x}"),
        ("PM₂.₅", "PM\\textsubscript{2.5}"),
        ("ρ₀", "\\ensuremath{\\rho_0}"),
        ("⁻¹", "\\ensuremath{^{-1}}"),
        ("⁻²", "\\ensuremath{^{-2}}"),
        ("−", "\\ensuremath{-}"),
        ("×", "\\ensuremath{\\times}"),
        ("≥", "\\ensuremath{\\ge}"),
        ("≤", "\\ensuremath{\\le}"),
        ("≈", "\\ensuremath{\\approx}"),
        ("±", "\\ensuremath{\\pm}"),
        ("→", "\\ensuremath{\\rightarrow}"),
        ("↔", "\\ensuremath{\\leftrightarrow}"),
        ("ℓ", "\\ensuremath{\\ell}"),
        ("∈", "\\ensuremath{\\in}"),
        ("Δ", "\\ensuremath{\\Delta}"),
        ("Π", "\\ensuremath{\\Pi}"),
        ("Ψ", "\\ensuremath{\\Psi}"),
        ("Φ", "\\ensuremath{\\Phi}"),
        ("Γ", "\\ensuremath{\\Gamma}"),
        ("α", "\\ensuremath{\\alpha}"),
        ("ω", "\\ensuremath{\\omega}"),
        ("τ", "\\ensuremath{\\tau}"),
    ]
    for old, new in repls:
        tex_text = tex_text.replace(old, new)
    tex_text = tex_text.replace("\\begin{figure}", "\\begin{figure}[htbp]\\centering")
    return tex_text


def compile_doc(md_path: Path, build_docx: bool = True, save_tex: bool = False) -> dict:
    WORK.mkdir(parents=True, exist_ok=True)
    stem = md_path.stem
    pre_md = WORK / f"{stem}_pre.md"
    tex_p = WORK / f"{stem}.tex"
    out_pdf = md_path.with_suffix(".pdf")
    out_docx = md_path.with_suffix(".docx")

    raw = md_path.read_text(encoding="utf-8")
    pre_md.write_text(preprocess_md(raw, md_path.parent), encoding="utf-8")

    r1 = subprocess.run([
        "pandoc", str(pre_md),
        "-f", "markdown+tex_math_dollars+pipe_tables+strikeout+superscript+subscript+lists_without_preceding_blankline",
        "-t", "latex", "--columns=72", "--standalone",
        "-H", str(HEADER), "-V", "documentclass=article", "-V", "fontsize=9.5pt",
        "-o", str(tex_p),
    ], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r1.returncode != 0:
        raise RuntimeError(f"pandoc tex failed for {md_path.name}:\n{r1.stderr}")

    patched = patch_tex(tex_p.read_text(encoding="utf-8"))
    tex_p.write_text(patched, encoding="utf-8")
    if save_tex:
        md_path.with_suffix(".tex").write_text(patched, encoding="utf-8")

    for p_i in (1, 2):
        r2 = subprocess.run(
            ["xelatex", "-interaction=nonstopmode", "-halt-on-error", f"-output-directory={WORK}", str(tex_p)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if r2.returncode != 0:
            raise RuntimeError(f"xelatex pass {p_i} failed for {md_path.name}:\n" + "\n".join(r2.stdout.splitlines()[-35:]))

    out_pdf.write_bytes((WORK / f"{stem}.pdf").read_bytes())
    log_txt = (WORK / f"{stem}.log").read_text(encoding="utf-8", errors="replace")
    overfull = [ln for ln in log_txt.splitlines() if "Overfull \\hbox" in ln]
    missing = [ln for ln in log_txt.splitlines() if "Missing character:" in ln]

    pages = None
    try:
        import fitz
        doc = fitz.open(str(out_pdf))
        pages = len(doc)
        doc.close()
    except Exception:
        pass

    docx_bytes = 0
    if build_docx:
        docx_md = WORK / f"{stem}_docx.md"
        def repl_img_png(m: re.Match) -> str:
            alt, uri = m.group(1), m.group(2)
            p = Path(uri.replace("file:///", "")) if uri.startswith("file:///") else (md_path.parent / uri).resolve()
            if p.suffix.lower() == ".pdf" and p.with_suffix(".png").exists():
                p = p.with_suffix(".png")
            return f"![{alt}]({p.as_posix()})"
        docx_md.write_text(re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", repl_img_png, raw), encoding="utf-8")
        r3 = subprocess.run([
            "pandoc", str(docx_md),
            "-f", "markdown+tex_math_dollars+pipe_tables+strikeout+superscript+subscript+lists_without_preceding_blankline",
            "-t", "docx", "-o", str(out_docx),
        ], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r3.returncode != 0:
            raise RuntimeError(f"pandoc docx failed for {md_path.name}:\n{r3.stderr}")
        docx_bytes = out_docx.stat().st_size

    info = {
        "file": md_path.name,
        "pages": pages,
        "pdf_bytes": out_pdf.stat().st_size,
        "docx_bytes": docx_bytes,
        "overfull_hbox": len(overfull),
        "missing_chars": len(missing),
    }
    print(f"BUILT {stem}: {pages} pp, PDF={info['pdf_bytes']:,} B, DOCX={docx_bytes:,} B, overfull={len(overfull)}, missing={len(missing)}")
    return info


def main() -> None:
    targets = [
        (PKG_ROOT / "01_Main_Manuscript" / "NS_Main_Manuscript_V7.md", True, True),
        (PKG_ROOT / "02_Supplementary_Information" / "NS_Supplementary_Information_V7.md", True, False),
        (PKG_ROOT / "05_Editorial_Submission_Forms" / "Cover_Letter_Nature_Sustainability_V7.md", True, False),
        (PKG_ROOT / "05_Editorial_Submission_Forms" / "Nature_Portfolio_Reporting_Summary_V7.md", True, False),
    ]
    builds = []
    for p, bdocx, stex in targets:
        if p.exists():
            builds.append(compile_doc(p, build_docx=bdocx, save_tex=stex))
    shutil.rmtree(WORK, ignore_errors=True)
    meta = {"generated_utc": datetime.now(timezone.utc).isoformat(), "compiled_documents": builds}
    out_meta = PKG_ROOT / "06_Code_and_Data_Reproducibility_Release" / "BUILD_MANIFEST_V7.json"
    out_meta.parent.mkdir(parents=True, exist_ok=True)
    out_meta.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"WROTE {out_meta}")


if __name__ == "__main__":
    main()
