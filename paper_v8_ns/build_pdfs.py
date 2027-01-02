#!/usr/bin/env python3
"""Build publication PDFs with MiKTeX. Use --proofs for the reading copy and JPEGs."""
from __future__ import annotations

import argparse
import math
import os
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import fitz


HERE = Path(__file__).resolve().parent
FIGURES = Path("../workflow/03_diagnosis/batch_003_tier2_p0_closure_and_stage1b_1c_execution/stage4_figures")
MAIN = "MANUSCRIPT_NATURE_SUSTAINABILITY"
SI = "SUPPLEMENTARY_INFORMATION"
REVIEW = "MANUSCRIPT_REVIEW_150DPI.pdf"
PREVIEWS = HERE / "pdf_preview_jpg"

PREAMBLE = r"""
\documentclass[11pt,a4paper]{article}
\usepackage[left=22mm,right=22mm,top=22mm,bottom=23mm,headheight=15pt,headsep=12pt]{geometry}
\usepackage{fontspec,amsmath,unicode-math,graphicx,booktabs,array,longtable}
\usepackage{fancyhdr,needspace,titlesec,xcolor,xurl}
\usepackage[unicode,colorlinks,bookmarksopen]{hyperref}
\setmainfont[Ligatures=NoCommon]{Cambria}
\setmathfont{Latin Modern Math}
\setsansfont{Calibri}
\setmonofont[Scale=0.90]{Consolas}
\definecolor{wine}{HTML}{96243F}
\definecolor{ink}{HTML}{1C2836}
\definecolor{slate}{HTML}{41586A}
\definecolor{mist}{HTML}{BFCCD3}
\hypersetup{linkcolor=wine,urlcolor=wine,pdftitle={@TITLE@}}
\urlstyle{same}
% xurl usually allows breaks after every letter. Keep each path segment intact.
\def\UrlBreaks{\do\/}
\def\UrlBigBreaks{}
\def\UrlOrds{\do\:\do\-\do\.\do\_}
\Urlmuskip=0mu
\pagestyle{fancy}\fancyhf{}
\fancyhead[L]{\sffamily\bfseries\small\color{wine}Nature Sustainability}
\fancyhead[R]{\sffamily\footnotesize\color{slate}@SECTION@}
\fancyfoot[R]{\sffamily\bfseries\small\color{slate}\thepage}
\renewcommand{\headrule}{\color{mist}\hrule width\headwidth height .5pt}
\renewcommand{\footrulewidth}{.35pt}
\titleformat{\section}{\raggedright\sffamily\bfseries\color{wine}\fontsize{16}{18}\selectfont}{}{0pt}{}
\titleformat{\subsection}{\raggedright\sffamily\bfseries\color{ink}\fontsize{13}{15}\selectfont}{}{0pt}{}
\titlespacing*{\section}{0pt}{10pt}{3pt}
\titlespacing*{\subsection}{0pt}{8pt}{3pt}
\setlength{\parindent}{0pt}\setlength{\parskip}{5pt}
\tolerance=1600\setlength{\emergencystretch}{3em}
\clubpenalty=10000 \widowpenalty=10000 \displaywidowpenalty=10000
\raggedbottom\rightskip=0pt plus 1.5em
\newsavebox{\equationbox}
\newcommand{\equationfit}[2]{%
  \sbox{\equationbox}{$\displaystyle #2$}%
  \ifdim\wd\equationbox>#1\relax
    \resizebox{#1}{!}{\usebox{\equationbox}}%
  \else\usebox{\equationbox}\fi}
\newsavebox{\legendbox}
\newcommand{\plate}[3]{%
  \clearpage\pdfbookmark[0]{Figure #3}{fig#3}%
  \sbox{\legendbox}{\begin{minipage}{\linewidth}\sffamily\fontsize{9.4}{11.3}\selectfont
    \color{ink}#2\end{minipage}}%
  \vbox{\hbox to \linewidth{\hfil
    \includegraphics[width=\linewidth,height=\dimexpr\textheight-\ht\legendbox-\dp\legendbox-18pt\relax,keepaspectratio]{#1}%
    \hfil}\vskip7pt{\color{mist}\hrule height .6pt}\vskip6pt\nointerlineskip\usebox{\legendbox}}}
\begin{document}
\color{ink}\fontsize{11}{14}\selectfont
"""

SUP = "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺"
SUB = "₀₁₂₃₄₅₆₇₈₉₋₊ₓ"
SCRIPTS = str.maketrans(SUP + SUB, "0123456789−+" + "0123456789−+x")
SPECIAL = {c: "\\" + c for c in "#$%&_{}"}
SPECIAL.update({"~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "\\": r"\textbackslash{}"})
SYMBOLS = dict(zip("×≥≤βΔωΠεαη→∈", r"\times \ge \le \beta \Delta \omega \Pi \epsilon \alpha \eta \to \in".split()))
TOKEN = re.compile(
    r"\$[^$]+\$|\x60[^\x60]+\x60|\*\*.+?\*\*|\*[^*]+?\*|\[([^\]]+)\]\((https?://[^)]+)\)|https?://[^\s)]+"
    rf"|[{SUP}]+(?:,[{SUP}]+)*|[{SUB}]+|\(branch \x60?main\x60?\)"
)


def escape(text: str) -> str:
    return "".join(r"\(" + SYMBOLS[c] + r"\)" if c in SYMBOLS else SPECIAL.get(c, c) for c in text)


def inline(text: str) -> str:
    parts, pos = [], 0
    for match in TOKEN.finditer(text):
        token = match[0]
        before = escape(text[pos:match.start()])
        if token.startswith("(branch ") and before.endswith(" "):
            before = before[:-1] + "~"
        parts.append(before)
        if token.startswith("$"):
            value = token
        elif token.startswith("**"):
            value = r"\textbf{" + inline(token[2:-2]) + "}"
        elif token.startswith("*"):
            value = r"\emph{" + inline(token[1:-1]) + "}"
        elif token.startswith("["):
            value = r"\href{" + match[2] + "}{" + inline(match[1]) + "}"
        elif token.startswith("(branch "):
            value = r"\mbox{(branch \texttt{main})}"
        elif token[0] in SUP + SUB:
            cmd = r"\textsuperscript" if token[0] in SUP else r"\textsubscript"
            value = cmd + "{" + token.translate(SCRIPTS) + "}"
        else:
            raw = token.strip("\x60")
            if raw.startswith(("http://", "https://")):
                url = raw.rstrip(",.")
                value = r"\url{" + url + "}"
                if url.startswith("https://doi.org/"):
                    value = r"\mbox{" + value + "}"
                value += raw[len(url):]
            else:
                code = escape(raw)
                if not raw.endswith(".xlsx"):
                    code = code.replace(r"\_", r"\_\allowbreak{}")
                value = r"\texttt{" + code + "}"
        parts.append(value)
        pos = match.end()
    return "".join(parts) + escape(text[pos:])


INTERVAL = re.compile(r"\[[+−\d., ]+\]")
ESTIMATE_CI = re.compile(rf"([+−\d.,]+) ({INTERVAL.pattern})")


def table_cell(cell: str) -> str:
    if match := ESTIMATE_CI.fullmatch(cell):
        # \newline adds stretch on the right, defeating \raggedleft on the estimate.
        return inline(match[1]) + r"\par\mbox{" + inline(match[2]) + "}"
    if ", Wilcoxon " in cell:
        limits, test = cell.rsplit(", ", 1)
        return inline(limits + ",") + r"\par " + inline(test)
    return re.sub(r"\((\d+) ramps\)", r"(\1~ramps)", inline(cell))


def table(lines: list[str]) -> str:
    # Keep absolute-value delimiters in mathematical statements inside their cell.
    rows = [[v.strip() for v in re.split(r"\|(?=(?:[^$]*\$[^$]*\$)*[^$]*$)", line[1:-1])]
            for line in lines]
    align = rows.pop(1)
    cols = list(zip(*rows, strict=True))
    n = len(cols)
    stacked = any(ESTIMATE_CI.fullmatch(cell) for row in rows[1:] for cell in row)
    size = 8 if n >= 10 else 8.5 if n >= 8 or (stacked and n >= 7) else 9
    # Reserve the longest word in each column and distribute the remaining
    # width by typical entry length. Long descriptions can wrap.
    font = fitz.Font(fontfile=str(Path(os.environ["WINDIR"]) / "Fonts/calibrib.ttf"))
    minima, weights = [], []
    for col in cols:
        values = [re.sub(r"\[([^\]]+)\]\(https?://[^)]+\)", r"\1", c) for c in col]
        values = [re.sub(r"\$[^$]+\$", "formula", c).strip("\x60*") for c in values]
        widths = [font.text_length(w, fontsize=size) for c in values
                  for w in c.replace("_", " ").split() + INTERVAL.findall(c)]
        minima.append(max(widths) + 3)
        weights.append(math.sqrt(sum(map(len, values)) / len(col)))
    for i, col in enumerate(cols):
        if all("$" in cell for cell in col[1:]):
            # Reserve a wider column for mathematical statements.
            minima[i] = 175
        if col[0] == "Value":
            # A single-number column needs only its longest entry.
            weights[i] = 0
    spare = 166 * 72.27 / 25.4 - 8 * (n - 1) - sum(minima) - 1
    widths = [minimum + spare * weight / sum(weights) for minimum, weight in zip(minima, weights)]
    spec = []
    for label, marker, width in zip(rows[0], align, widths):
        justify = "centering" if marker.startswith(":") and marker.endswith(":") else (
            "raggedleft" if marker.endswith(":") else "raggedright")
        if label in {"Observations", "Observed units", "95% CI / test statistic"}:
            justify = "raggedright"
        spec.append(">{\\" + justify + r"\arraybackslash}p{" + f"{width:.2f}pt" + "}")
    head = " & ".join(r"\bfseries\color{slate} " + inline(c).replace(r"\% CI", r"\%~CI")
                      for c in rows[0])
    body = [" & ".join(table_cell(c) for c in row) + r" \\" for row in rows[1:]]
    return "\n".join([
        r"\begingroup\sffamily\fontsize{" + str(size) + "}{" + str(size + 2) + r"}\selectfont",
        r"\renewcommand{\arraystretch}{" + ("1.5" if stacked else "1.28") + "}",
        r"\setlength{\LTpre}{5pt}\setlength{\LTpost}{5pt}",
        r"\begin{longtable}{@{}" + r"@{\hspace{8pt}}".join(spec) + "@{}}",
        r"\toprule", head + r" \\\midrule\endhead", r"\bottomrule\endfoot",
        *body, r"\end{longtable}\endgroup",
    ])


def render(source: str, main: bool) -> str:
    source = re.sub(r"<!--.*?-->", "", source, flags=re.S)
    lines = [line.strip() for line in source.splitlines()]
    title = lines.pop(0).removeprefix("# ")
    section = "ANALYSIS" if main else "SUPPLEMENTARY INFORMATION"
    # Balance the article title across two lines in both documents.
    prefix, _, article = title.rpartition(": ") if not main else ("", "", title)
    split = min((i for i, c in enumerate(article) if c == " "), key=lambda i: abs(i - len(article) * .55))
    typeset_title = inline(article[:split]) + r"\\" + inline(article[split+1:])
    if prefix:
        typeset_title = (r"{\color{wine}\fontsize{16}{20}\selectfont " + inline(prefix)
                         + r":\par}\vspace{2pt}" + typeset_title)
    out = [PREAMBLE.replace("@TITLE@", escape(title)).replace("@SECTION@", section),
           r"{\sffamily\bfseries\fontsize{23}{26}\selectfont\raggedright " + typeset_title + r"\par}",
           r"\vspace{5pt}{\color{wine}\hrule height 1.5pt}\vspace{4pt}"]
    abstract = legends = contents = False
    destinations = {line[3:].split(" | ")[0]: f"sec{i}.0" for i, line in enumerate(lines, 1)
                    if line.startswith("## Supplementary ")}
    plates = []
    table_number = None
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if abstract and (line == "---" or line.startswith("#")):
            out.append(r"\par\vspace{6pt}{\color{mist}\hrule}\endgroup")
            abstract = False
        if not line or line == "---":
            continue
        if line.startswith("#"):
            level, label = line.split(" ", 1)
            if heading := re.match(r"Supplementary Table (\d+) ", label):
                table_number = int(heading[1])
            legends = label.casefold() == "figure legends"
            contents = label == "Contents"
            if legends:
                continue
            if label.startswith(("References", "Supplementary Tables", "Supplementary Note 1 ")):
                out.append(r"\clearpage")
            elif re.match(r"Supplementary Table (?!1 )\d+ ", label):
                out.append(r"\clearpage")
            out.append(r"\Needspace{10\baselineskip}" if level == "##" else r"\Needspace{5\baselineskip}")
            out.append(r"\pdfbookmark[" + str(len(level) - 2) + "]{" + escape(label) + "}{sec" + str(i) + "}")
            out.append((r"\section*{" if level == "##" else r"\subsection*{") + inline(label) + "}")
            if label == "Abstract":
                abstract = True
                out.append(r"\begingroup\leftskip=10pt\rightskip=10pt\fontsize{10.8}{13.5}\selectfont")
            if label == "References":
                out.append(r"\fontsize{9.6}{11.8}\selectfont\setlength{\parskip}{3pt}")
        elif part := re.match(r"\*\*Part ([A-Z]) ", line):
            # Keep each tall panel with its legend and full column headings.
            if (table_number, part[1]) in {(2, "C"), (4, "B")}:
                out.append(r"\clearpage\subsection*{Supplementary Table "
                           + str(table_number) + " (continued)}")
            out.append(inline(line) + r"\par")
        elif line == "$$":
            end = lines.index("$$", i)
            eq = "\n".join(lines[i:end])
            if eq.count(r"\underbrace") == 4:
                first, second, *rest = eq.splitlines()
                eq = (r"\begin{aligned}" + first.replace("=", "&=", 1) + second
                      + r"\\ &\quad " + " ".join(rest) + r"\end{aligned}")
            if main:
                out.append(r"\begin{equation}\equationfit{\dimexpr\linewidth-4em\relax}{"
                           + eq + r"}\end{equation}")
            else:
                out.append(r"\[\equationfit{\linewidth}{" + eq + r"}\]")
            i = end + 1
        elif line.startswith("|"):
            start = i - 1
            while i < len(lines) and lines[i].startswith("|"):
                i += 1
            out.append(table(lines[start:i]))
        elif legends:
            number = re.match(r"\*\*Fig\. (\d+)", line)[1]
            figure, = (HERE / FIGURES).glob(f"Fig{number}_*.png")
            relative = (Path("..") / FIGURES / figure.name).as_posix()
            plates.append(r"\plate{" + relative + "}{" + inline(line) + "}{" + number + "}")
        elif item := re.match(r"^(-|\d+\.) (.*)", line):
            mark = r"\textbullet" if item[1] == "-" else item[1]
            if contents:
                entry, description = item[2].split(" | ", 1)
                dest = destinations[entry.strip("*")]
                out.append(r"\vspace{5pt}\hyperlink{" + dest + "}{" + inline(entry) + r"}\par"
                           + r"{\raggedright\sffamily " + inline(description) + r"\par}")
                continue
            entry = (r"\hangindent=2em\hangafter=1\makebox[2em][l]{\sffamily\bfseries\color{wine} "
                     + mark + "}" + inline(item[2]) + r"\par")
            out.append(r"{\raggedright " + entry + "}" if "://" in line else entry)
        elif "://" in line:
            out.append(r"{\raggedright " + inline(line) + r"\par}")
        else:
            out.append(inline(line) + r"\par")
    if main and len(plates) != 6:
        raise ValueError(f"Expected six figure legends, found {len(plates)}")
    return "\n".join([*out, *plates, r"\end{document}", ""])


def compile_pdf(work: Path, name: str) -> Path:
    source = (HERE / f"{name}.md").read_text(encoding="utf-8-sig")
    # Typeset the fresh generated tables even if the author copy still contains
    # the previous snapshot. Leave the source and its annotations untouched.
    if name == SI:
        slot = r"<!-- BEGIN_GENERATED_SI_TABLES -->.*?<!-- END_GENERATED_SI_TABLES -->"
        tables = (HERE / "SI_TABLES_GENERATED.md").read_text(encoding="utf-8-sig")
        source, replaced = re.subn(slot, lambda _: tables, source, flags=re.S)
        if replaced != 1:
            raise ValueError(f"Expected one SI table slot, found {replaced}")
        count = len(re.findall(r"(?m)^### Supplementary Table \d+ ", tables))
        source = re.sub(r"Supplementary Tables 1[–-]\d+", f"Supplementary Tables 1–{count}", source)
        print(f"SI: typesetting {count} tables from SI_TABLES_GENERATED.md")
    tex = work / f"{name}.tex"
    tex.write_text(render(source, name == MAIN), encoding="utf-8")
    # Keep the random staging directory out of the PDF identity and font names.
    command = ["xelatex", "-interaction=nonstopmode", "-halt-on-error", "-file-line-error", tex.name]
    env = os.environ.copy()
    env.setdefault("SOURCE_DATE_EPOCH", "0")
    for _ in range(2):
        run = subprocess.run(command, cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             encoding="utf-8", errors="replace")
        if run.returncode:
            raise RuntimeError(run.stdout[-3500:])
    log = tex.with_suffix(".log").read_text(encoding="utf-8", errors="replace")
    issues = re.findall(r"(?m)^.*(?:Missing character:|Overfull \\[hv]box|undefined references|"
                        r"Reference .* undefined|Rerun to get|Table widths have changed).*\n.*", log)
    if issues:
        raise RuntimeError(name + "\n" + "\n".join(issues))
    pdf = tex.with_suffix(".pdf")
    with fitz.open(pdf) as doc:
        # Disable PyMuPDF's CID fallback, which otherwise hides unmapped delimiters.
        replacements = sum(page.get_text(flags=0).count("\ufffd") for page in doc)
        if replacements:
            raise RuntimeError(f"{name}: {replacements} unmapped characters in PDF text")
        print(f"{name}: {len(doc)} pages, no overfull boxes, missing glyphs, "
              "undefined references or U+FFFD characters", flush=True)
    return pdf


def review_copy(manuscript: Path, target: Path) -> None:
    """Resample only embedded plates, preserving selectable text and hyperlinks."""
    with fitz.open(manuscript) as doc:
        for page in doc:
            images = page.get_image_info(xrefs=True)
            for image in images:
                box = fitz.Rect(image["bbox"])
                original = fitz.Pixmap(doc, image["xref"])
                scaled = fitz.Pixmap(original, round(box.width * 150 / 72), round(box.height * 150 / 72))
                scaled.set_dpi(150, 150)
                page.replace_image(image["xref"], stream=scaled.tobytes("jpeg", jpg_quality=99))
            if images:
                # replace_image adds an extra image resource that is never painted.
                page.clean_contents()
        doc.save(target, garbage=4, deflate=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proofs", action="store_true", help="also produce 150 dpi review PDF and 100 dpi proofs")
    args = parser.parse_args()
    with TemporaryDirectory(dir=HERE) as directory:
        work = Path(directory)
        manuscript = compile_pdf(work, MAIN)
        supplement = compile_pdf(work, SI)
        if not args.proofs:
            for file in (manuscript, supplement):
                file.replace(HERE / file.name)
            return
        review_copy(manuscript, work / REVIEW)
        PREVIEWS.mkdir(exist_ok=True)
        for pdf, prefix in [(manuscript, "ms"), (supplement, "si")]:
            with fitz.open(pdf) as doc:
                for page in doc:
                    image = page.get_pixmap(dpi=100)
                    image.save(PREVIEWS / f"{prefix}_p{page.number + 1:02d}.jpg", jpg_quality=75)
                for old in PREVIEWS.glob(f"{prefix}_p*.jpg"):
                    if old.stem[4:].isdigit() and int(old.stem[4:]) > len(doc):
                        old.unlink()
                print(f"{pdf.name}: {len(doc)} pages and {len(doc)} previews at 100 dpi")
        for file in (manuscript, supplement, work / REVIEW):
            file.replace(HERE / file.name)
        print(f"{REVIEW}: {(HERE / REVIEW).stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
