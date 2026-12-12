#!/usr/bin/env python3
"""Build the merged English submission manuscript (JNSM).

Merges en/00 (title/abstract/keywords) + en/01..11 + Appendix A + references
into a single styled HTML (for textutil -> docx conversion) and a markdown copy.
Figures are embedded with English captions.
"""
from __future__ import annotations
import html as _html
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(HERE, "submission")
os.makedirs(OUTDIR, exist_ok=True)

# reuse the site renderer pieces
sys.path.insert(0, HERE)
import make_site as MS  # noqa: E402

EN_CAPS = MS.EN_CAPTIONS

TITLE = ("Identify, Predict, Actuate: Observation-Calibrated Safe Capacity for Small VPS Hosts "
         "under Censored Demand and Phase Structure")
AUTHORS = "Kaixiang Nie"
AFFIL = "Fujian Chuanzheng Communications College, Fuzhou, China"
KEYWORDS = ("oversubscription; admission control; censored demand; phase structure; tail latency; "
            "cloud resource management")

CHAPTERS = ["01_introduction.md", "02_related_work.md", "03_system_model.md", "04_measurement_study.md",
            "05_design.md", "06_implementation.md", "07_evaluation.md", "08_physical_host.md",
            "09_resource_efficiency.md", "10_discussion.md", "11_conclusion.md"]


def fig_insert(md, figs):
    blocks = md.split("\n\n")
    for num, cap, ffile in sorted(figs):
        pat = re.compile(r"[Ff]igure\s*%d(?!\d)" % num)
        idx = None
        for bi, b in enumerate(blocks):
            if b.lstrip().startswith("#") and pat.search(b):
                idx = bi
                break
        if idx is None:
            for bi, b in enumerate(blocks):
                t = b.lstrip()
                if pat.search(b) and not t.startswith("#") and not t.startswith(">"):
                    idx = bi
                    break
        if idx is None:
            for bi, b in enumerate(blocks):
                if pat.search(b):
                    idx = bi
                    break
        img = "![%s](figs/%s)" % (cap, ffile)
        if idx is None:
            blocks.append(img)
        else:
            blocks.insert(idx + 1, img)
    return "\n\n".join(blocks)


DECLARATIONS = """
## Statements and Declarations

**Funding.** Not applicable.

**Competing interests.** The author declares no competing interests.

**Data availability.** All code, raw traces and analysis scripts are released in the paper repository
(github.com/3257085208/Paper) under `artifacts/` (experiment drivers and analysis scripts,
raw JSONL and probe files, figure scripts, and REPRODUCTION.md). Production telemetry was collected
read-only on infrastructure we operate, anonymized (HMAC'd identifiers), and released only in
aggregate form.

**Author contributions.** Single-author work: conceptualization, methodology, software, experiments,
analysis, writing - Kaixiang Nie.

**Use of AI-assisted tools.** AI assistants were used for language editing, code review and manuscript
organization during preparation. All experiment design and execution, data verification and scientific
claims are the author's own; every reported number was checked against the archived raw logs.
"""


def assemble():
    """Return the full manuscript markdown (front + chapters + appendix + declarations + refs)."""
    en_dir = os.path.join(HERE, "en")
    zh_by_num = {z[:2]: z for z in MS.CHAPTERS}
    abs_raw = open(os.path.join(en_dir, "00_title_abstract.md"), encoding="utf-8").read()
    abstract = abs_raw.split("## Abstract", 1)[1] if "## Abstract" in abs_raw else abs_raw
    abstract = abstract.split("## What This Paper Solves", 1)[0].strip()
    front = ("## Abstract\n\n%s\n\n## Keywords\n\n%s\n" % (abstract, KEYWORDS))
    parts = [front]
    for fn in CHAPTERS:
        md = open(os.path.join(en_dir, fn), encoding="utf-8").read()
        num = fn[:2]
        figs = []
        for f, cap in EN_CAPS.items():
            m = re.match(r"fig(\d+)", f)
            if m and MS.FIG_HOME.get(int(m.group(1))) == zh_by_num.get(num):
                figs.append((int(m.group(1)), cap, f))
        if figs:
            md = fig_insert(md, figs)
        parts.append(md)
    appa = open(os.path.join(en_dir, "appendix_a.md"), encoding="utf-8").read()
    parts.append(appa)
    parts.append(DECLARATIONS.strip())
    refs = open(os.path.join(HERE, "references.md"), encoding="utf-8").read()
    refs = re.sub(r"^# .*$", "# References", refs, count=1, flags=re.M)
    refs = re.sub(r"^> .*$", "", refs, flags=re.M)
    parts.append(refs)
    return "\n\n---\n\n".join(parts)


def main():
    full_md = assemble()
    body_html = MS.convert(full_md).replace('src="figs/', 'src="figures/')
    CSS = '''
    @page { size: A4; margin: 2.2cm 2.0cm; }
    body { font: 11.5pt/1.45 "Times New Roman", Times, serif; color: #111; margin: 0; }
    h1 { font-size: 15pt; margin: 22pt 0 8pt; page-break-before: always; }
    h1:first-of-type { page-break-before: avoid; }
    h2 { font-size: 13pt; margin: 16pt 0 6pt; }
    h3 { font-size: 12pt; margin: 13pt 0 5pt; }
    h4 { font-size: 11.5pt; margin: 11pt 0 4pt; }
    p { margin: 6pt 0; text-align: justify; }
    .titlepage { text-align: center; margin: 60pt 0 30pt; }
    .titlepage .t { font-size: 17pt; font-weight: bold; line-height: 1.35; }
    .titlepage .a { font-size: 12.5pt; margin-top: 18pt; }
    .titlepage .f { font-size: 11pt; margin-top: 6pt; color: #333; }
    .titlepage .c { font-size: 10.5pt; margin-top: 14pt; color: #333; }
    .abstract { margin: 12pt 0 10pt; }
    .abstract h2 { text-align: center; }
    table { border-collapse: collapse; width: 100%; margin: 8pt 0; font-size: 9.5pt; }
    th, td { border: 0.6pt solid #444; padding: 3pt 5pt; text-align: left; vertical-align: top; }
    figure { margin: 12pt 0; text-align: center; page-break-inside: avoid; }
    figure img { max-width: 6.4in; }
    figcaption { font-size: 9.5pt; color: #333; margin-top: 4pt; }
    blockquote { margin: 8pt 18pt; font-size: 10.5pt; color: #333; }
    pre { font: 9pt/1.3 monospace; background: #f4f4f4; padding: 6pt; white-space: pre-wrap; }
    code { font-family: monospace; font-size: 92%; }
    hr { border: none; border-top: 0.5pt solid #999; margin: 14pt 0; }
    '''
    titlepage = (
        '<div class="titlepage"><div class="t">%s</div>'
        '<div class="a">%s</div>'
        '<div class="f">%s</div>'
        '<div class="c">Corresponding author: %s &middot; email: me@niekaixiang.com</div></div>'
        % (TITLE, AUTHORS, AFFIL, AUTHORS))
    full_html = ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
                 "<title>%s</title><style>%s</style>%s</head><body>%s%s</body></html>"
                 % (TITLE, CSS, MS.MATHJAX, titlepage, body_html))
    out_html = os.path.join(OUTDIR, "JNSM_manuscript.html")
    with open(out_html, "w", encoding="utf-8") as fh:
        fh.write(full_html)
    # markdown copy
    with open(os.path.join(OUTDIR, "JNSM_manuscript.md"), "w", encoding="utf-8") as fh:
        fh.write(full_md)
    print("submission manuscript:", out_html)


if __name__ == "__main__":
    main()
