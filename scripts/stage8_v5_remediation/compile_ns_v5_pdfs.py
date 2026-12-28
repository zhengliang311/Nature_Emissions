#!/usr/bin/env python3
"""Compile Nature Sustainability V5 Main Manuscript & SI Markdown into publication-grade PDFs
using Pandoc + XeLaTeX with clean typography, crisp math, booktabs tables, and embedded vector PDFs.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

TEX_HEADER = r"""\usepackage{amsmath,amssymb,mathtools}
\usepackage{booktabs,longtable,array}
\usepackage{etoolbox}
\AtBeginEnvironment{longtable}{\scriptsize\setlength{\tabcolsep}{3.0pt}}
\usepackage{graphicx}
\usepackage{float}
\usepackage{caption}
\usepackage{xcolor}
\usepackage{hyperref}
\usepackage{fancyhdr}
\usepackage{setspace}
\usepackage{microtype}
\usepackage{titlesec}
\usepackage{fontspec}
\IfFontExistsTF{Georgia}{\setmainfont{Georgia}}{\setmainfont{Times New Roman}}
\IfFontExistsTF{Arial}{\setsansfont{Arial}}{\setsansfont{Calibri}}
\IfFontExistsTF{Consolas}{\setmonofont[Scale=0.88]{Consolas}}{}
\definecolor{nsaccent}{HTML}{1B4F72}
\definecolor{nsmuted}{HTML}{4A5568}
\hypersetup{colorlinks=true,linkcolor=nsaccent,citecolor=nsaccent,urlcolor=nsaccent}
\captionsetup{font={small,sf},labelfont=bf,margin=4pt}
\titleformat{\section}{\large\sffamily\bfseries\color{nsaccent}}{\thesection}{0.5em}{}
\titleformat{\subsection}{\normalsize\sffamily\bfseries\color{black}}{\thesubsection}{0.5em}{}
\titleformat{\subsubsection}{\small\sffamily\bfseries\color{nsmuted}}{\thesubsubsection}{0.5em}{}
\titlespacing*{\section}{0pt}{12pt plus 3pt minus 2pt}{4pt}
\titlespacing*{\subsection}{0pt}{9pt plus 2pt minus 1pt}{3pt}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\footnotesize\sffamily\color{nsmuted}Nature Sustainability — Manuscript Submission (V5)}
\fancyhead[R]{\footnotesize\sffamily\color{nsmuted}\thepage}
\renewcommand{\headrulewidth}{0.3pt}
\setlength{\parindent}{0pt}
\setlength{\parskip}{5pt}
\setstretch{1.15}
\let\oldincludegraphics\includegraphics
\renewcommand{\includegraphics}[2][]{\oldincludegraphics[width=0.98\linewidth,height=0.82\textheight,keepaspectratio]{#2}}
\makeatletter
\def\fps@figure{htbp}
\def\fps@table{htbp}
\makeatother
"""

SUP_MAP = str.maketrans({
    "⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4",
    "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9",
    "⁻": "-", "˒": ",",
})
SUP_RE = re.compile(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁻˒]+")

UNICODE_SUBS = [
    ("−", "-"),
    ("×", "\\ensuremath{\\times}"),
    ("±", "\\ensuremath{\\pm}"),
    ("≤", "\\ensuremath{\\le}"),
    ("≥", "\\ensuremath{\\ge}"),
    ("≈", "\\ensuremath{\\approx}"),
    ("→", "\\ensuremath{\\rightarrow}"),
    ("↔", "\\ensuremath{\\leftrightarrow}"),
    ("≠", "\\ensuremath{\\ne}"),
    ("∞", "\\ensuremath{\\infty}"),
    ("Δ", "\\ensuremath{\\Delta}"),
    ("ρ", "\\ensuremath{\\rho}"),
    ("β", "\\ensuremath{\\beta}"),
    ("λ", "\\ensuremath{\\lambda}"),
    ("τ", "\\ensuremath{\\tau}"),
    ("σ", "\\ensuremath{\\sigma}"),
    ("ε", "\\ensuremath{\\varepsilon}"),
    ("η", "\\ensuremath{\\eta}"),
    ("α", "\\ensuremath{\\alpha}"),
    ("γ", "\\ensuremath{\\gamma}"),
    ("δ", "\\ensuremath{\\delta}"),
    ("ℓ", "\\ensuremath{\\ell}"),
    ("CO₂", "CO\\ensuremath{_2}"),
    ("NOₓ", "NO\\ensuremath{_x}"),
    ("₀", "\\ensuremath{_0}"),
    ("₁", "\\ensuremath{_1}"),
    ("₂", "\\ensuremath{_2}"),
    ("₄", "\\ensuremath{_4}"),
    ("–", "--"),
    ("—", "---"),
    ("†", "\\ensuremath{^\\dagger}"),
    ("‡", "\\ensuremath{^\\ddagger}"),
    ("§", "\\ensuremath{\\S}"),
    ("\u2009", " "),
]


def sanitize_outside_math(md_text: str) -> str:
    """Safely replace Unicode math glyphs outside $...$, $$...$$, and `...` code spans using \\ensuremath{...}."""
    parts = re.split(r"(\$\$[\s\S]*?\$\$|\$[^$\n]+?\$|`[^`\n]+?`)", md_text)
    out = []
    for idx, chunk in enumerate(parts):
        if idx % 2 == 1:
            if chunk.startswith("$"):
                # Inside LaTeX math: normalize minus/dash only
                out.append(chunk.replace("−", "-").replace("\u2009", "\\,"))
            else:
                # Inside inline code span: keep literal ASCII/Unicode (no \ensuremath injection!)
                out.append(chunk.replace("−", "-"))
        else:
            s = chunk
            # Convert contiguous Unicode superscript runs (e.g. ¹³⁻¹⁵, ¹,², ⁻¹) into \ensuremath{^{...}}
            s = SUP_RE.sub(lambda m: f"\\ensuremath{{^{{{m.group(0).translate(SUP_MAP)}}}}}", s)
            for k, v in UNICODE_SUBS:
                s = s.replace(k, v)
            out.append(s)
    return "".join(out)


def compile_md_to_pdf(md_path: Path, pdf_path: Path, header_label: str) -> None:
    work_dir = md_path.parent
    tmp_md = work_dir / f"._{md_path.stem}_pandoc.md"
    tmp_hdr = work_dir / f"._{md_path.stem}_header.tex"
    try:
        raw = md_path.read_text(encoding="utf-8")
        cleaned = sanitize_outside_math(raw)
        tmp_md.write_text(cleaned, encoding="utf-8")
        tmp_hdr.write_text(
            TEX_HEADER.replace("Nature Sustainability — Manuscript Submission (V5)", header_label),
            encoding="utf-8",
        )
        cmd = [
            "pandoc",
            str(tmp_md.name),
            "--from=markdown+tex_math_dollars+tex_math_single_backslash+pipe_tables+table_captions+superscript+subscript+raw_tex",
            "--pdf-engine=xelatex",
            "-V", "geometry:margin=1.9cm",
            "-V", "fontsize=10pt",
            "-H", str(tmp_hdr.name),
            "-o", str(pdf_path.resolve()),
        ]
        p = subprocess.run(cmd, cwd=str(work_dir), capture_output=True, text=True, timeout=180)
        if p.returncode != 0:
            print("PANDOC STDERR:\n", p.stderr[-2000:], file=sys.stderr)
            raise RuntimeError(f"Pandoc/XeLaTeX failed for {md_path} (rc={p.returncode})")
        print(f"COMPILED {pdf_path} ({pdf_path.stat().st_size:,} bytes)", flush=True)
    finally:
        for t in (tmp_md, tmp_hdr):
            if t.exists():
                t.unlink()


def compile_md_to_docx(md_path: Path, docx_path: Path) -> None:
    work_dir = md_path.parent
    tmp_md = work_dir / f"._{md_path.stem}_docx.md"
    try:
        raw = md_path.read_text(encoding="utf-8")
        # Word embeds PNG cleanly where PDF vector embeds can fail on some viewers
        raw_docx = re.sub(r"\(\.\./03_Figures_HighRes/([^)]+)\.pdf\)", r"(../03_Figures_HighRes/\1.png)", raw)
        tmp_md.write_text(raw_docx, encoding="utf-8")
        cmd = [
            "pandoc",
            str(tmp_md.name),
            "--from=markdown+tex_math_dollars+pipe_tables+table_captions+superscript+subscript",
            "-o", str(docx_path.resolve()),
        ]
        p = subprocess.run(cmd, cwd=str(work_dir), capture_output=True, text=True, timeout=180)
        if p.returncode != 0:
            print("PANDOC DOCX STDERR:\n", p.stderr[-2000:], file=sys.stderr)
            raise RuntimeError(f"Pandoc DOCX failed for {md_path} (rc={p.returncode})")
        print(f"COMPILED {docx_path} ({docx_path.stat().st_size:,} bytes)", flush=True)
    finally:
        if tmp_md.exists():
            tmp_md.unlink()


def compile_md_to_tex(md_path: Path, tex_path: Path, header_label: str) -> None:
    work_dir = md_path.parent
    tmp_md = work_dir / f"._{md_path.stem}_tex.md"
    tmp_hdr = work_dir / f"._{md_path.stem}_tex_hdr.tex"
    try:
        cleaned = sanitize_outside_math(md_path.read_text(encoding="utf-8"))
        tmp_md.write_text(cleaned, encoding="utf-8")
        tmp_hdr.write_text(
            TEX_HEADER.replace("Nature Sustainability — Manuscript Submission (V5)", header_label),
            encoding="utf-8",
        )
        cmd = [
            "pandoc",
            str(tmp_md.name),
            "--from=markdown+tex_math_dollars+tex_math_single_backslash+pipe_tables+table_captions+superscript+subscript+raw_tex",
            "--standalone",
            "-V", "geometry:margin=1.9cm",
            "-V", "fontsize=10pt",
            "-H", str(tmp_hdr.name),
            "-o", str(tex_path.resolve()),
        ]
        p = subprocess.run(cmd, cwd=str(work_dir), capture_output=True, text=True, timeout=120)
        if p.returncode != 0:
            print("PANDOC TEX STDERR:\n", p.stderr[-2000:], file=sys.stderr)
            raise RuntimeError(f"Pandoc TEX failed for {md_path} (rc={p.returncode})")
        print(f"COMPILED {tex_path} ({tex_path.stat().st_size:,} bytes)", flush=True)
    finally:
        for t in (tmp_md, tmp_hdr):
            if t.exists():
                t.unlink()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg-root", default=r"E:\papers\Nature_Emissions\07_submission_package_paper1_ns")
    ap.add_argument("--only", choices=["all", "main", "si", "forms"], default="all")
    args = ap.parse_args()
    root = Path(args.pkg_root)
    if args.only in ("all", "main"):
        md_main = root / "01_Main_Manuscript/NS_Main_Manuscript_Submission.md"
        compile_md_to_pdf(md_main, md_main.with_suffix(".pdf"), "Nature Sustainability — Article Submission (V5)")
        compile_md_to_docx(md_main, md_main.with_suffix(".docx"))
        compile_md_to_tex(md_main, md_main.with_suffix(".tex"), "Nature Sustainability — Article Submission (V5)")
    if args.only in ("all", "si"):
        md_si = root / "02_Supplementary_Information/NS_Supplementary_Information.md"
        compile_md_to_pdf(md_si, md_si.with_suffix(".pdf"), "Nature Sustainability — Supplementary Information (V5)")
        compile_md_to_docx(md_si, md_si.with_suffix(".docx"))
    if args.only in ("all", "forms"):
        for nm, lbl in [
            ("Cover_Letter_Nature_Sustainability", "Cover Letter — Nature Sustainability"),
            ("Nature_Portfolio_Reporting_Summary", "Nature Portfolio Reporting Summary"),
            ("Response_to_V4_Independent_Review", "Point-by-Point Response to V4 Review"),
        ]:
            md_f = root / f"05_Editorial_Submission_Forms/{nm}.md"
            if md_f.exists():
                compile_md_to_pdf(md_f, md_f.with_suffix(".pdf"), lbl)
                compile_md_to_docx(md_f, md_f.with_suffix(".docx"))


if __name__ == "__main__":
    main()
