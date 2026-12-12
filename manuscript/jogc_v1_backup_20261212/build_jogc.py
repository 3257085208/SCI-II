#!/usr/bin/env python3
"""Build the Journal of Grid Computing submission from the frozen JNSM text.

Outputs (all in manuscript/jogc/):
  JGOC_manuscript.md   single-file markdown in JoGC house style (source for DOCX)
  main.tex             standalone LaTeX reproducing the same content
  build_report.txt     consistency statistics

Body text is inherited verbatim from ../submission/JNSM_manuscript.md: only
house style (Sect./Fig., -- ), heading depth, front matter, reference style
and the declarations block are changed.
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import md2tex

SRC = os.path.join(HERE, "..", "submission", "JNSM_manuscript.md")
SRC_BODY = os.path.join(HERE, "source", "body.md")
FM = os.path.join(HERE, "00_frontmatter.md")
REFSPR = os.path.join(HERE, "references_springer.md")
BIB = os.path.join(HERE, "references.bib")
OUT_MD = os.path.join(HERE, "JGOC_manuscript.md")
OUT_TEX = os.path.join(HERE, "main.tex")
REPORT = os.path.join(HERE, "build_report.txt")
MAXREF = 22

HEADING_FIX = [
    (r"^#{1,4}\s*4\.1b\s+.*$",
     "### 4.1.1 Repeat: 50-Round Amplification (Fig. 17)"),
    (r"^#{1,4}\s*4\.3b\s+.*$",
     "### 4.3.1 Repeat: 90 Cycles (Fig. 18)"),
    (r"^#{1,4}\s*7\.3\.1\s+.*$",
     "### 7.3.1 Method Ablation and Cold Start (Preliminary, Fig. 11)"),
    (r"^#{1,4}\s*7\.3\.2\s+.*$",
     "### 7.3.2 Empirical Validation of the Censoring-Corrected Estimator (b2, Fig. 12)"),
    (r"^#{1,4}\s*8\.8\s+.*$",
     "## 8.8 Data and Artifacts"),
    (r"^#{1,4}\s*Statements and Declarations\s*$", "# Statements and Declarations"),
    (r"^#{1,4}\s*Appendix A\s*[\u2014-]?\s*Formal Statements and Executable Checks\s*$",
     "# Appendix A Formal Statements and Executable Checks"),
    (r"^#{2,4}\s*A\.1\s+Proposition A \(censoring impossibility\)",
     "## A.1 Proposition A (Censoring Impossibility)"),
    (r"^#{2,4}\s*A\.2\s+Proposition B1 \(capacity is not determined by marginals\)",
     "## A.2 Proposition B1 (Capacity Is Not Determined by Marginals)"),
    (r"^#{2,4}\s*A\.3\s+Proposition B2 \(threshold impossibility; theorem, any window length\)",
     "## A.3 Proposition B2 (Threshold Impossibility; Theorem, Any Window Length)"),
    (r"^#{2,4}\s*A\.4\s+Proposition C \(sampling insufficiency\)",
     "## A.4 Proposition C (Sampling Insufficiency)"),
    (r"^#{2,4}\s*A\.5\s+Scope of the formal results",
     "## A.5 Scope of the Formal Results"),
]


DECLARATIONS = """# Statements and Declarations

**Funding.** Not applicable. This work received no external funding.

**Competing interests.** The author declares no competing interests.

**Ethics approval.** Not applicable. The study involved no human participants and no animals. The production telemetry was collected read-only on infrastructure operated by the author, with pseudonymized identifiers, and is reported only in aggregate form.

**Consent to participate.** Not applicable.

**Consent for publication.** Not applicable.

**Data availability.** All code, raw traces and analysis scripts are released in the paper repository (github.com/3257085208/Paper) under artifacts/: experiment drivers and analysis scripts, raw JSONL and per-request probe files, figure-generation scripts, and REPRODUCTION.md. Production telemetry was collected read-only on infrastructure we operate, anonymized (HMAC'd identifiers), and is released only in aggregate form.

**Code availability.** The same repository holds every experiment driver and analysis script that produced the reported results, including the executable counterexample checks for the formal statements of Appendix A.

**Author contributions.** Single-author work: conceptualization, methodology, software, experiments, analysis, writing – Kaixiang Nie.

**Use of AI-assisted tools.** AI assistants were used for language editing, code review and manuscript organization during preparation. All experiment design and execution, data verification and scientific claims are the author's own; every reported number was checked against the archived raw logs.
"""


DEFINE = [
    ("70 vCPUs configured", "70 virtual CPUs (vCPUs) configured"),
    ("a **nested PVE bed** (4 vCPU", "a **nested Proxmox VE (PVE) bed** (4 vCPU"),
    ("verified against SMT/NUMA topology",
     "verified against simultaneous-multithreading (SMT) and non-uniform memory access (NUMA) topology"),
    ("Core isolation, KSM dedup, and free-page reporting are invisible",
     "Core isolation, Kernel Samepage Merging (KSM) deduplication, and free-page reporting (FPR) are invisible"),
    ("(P5 \u2265 70% bar", "(customer-side 5th percentile, P5 \u2265 70% bar"),
    ("and PSI [16-18]", "and Pressure Stall Information (PSI) [16-18]"),
    ("this metric expresses **where the cost lands**.",
     "this metric expresses **where the cost lands**; a fleet is summarised by the 5th percentile of this ratio across its tenants, written P5."),
]





MATHFIX = [
    (r'''mean rho N (rho = w/P)''', r'''mean $\rho N$ ($\rho = w/P$)'''),
    (r'''iff N <= C''', r'''iff $N \leq C$'''),
    (r'''bounded above by C/rho (mean-concurrency necessary condition rho*N <= C)''', r'''bounded above by $C/\rho$ (mean-concurrency necessary condition $\rho N \leq C$)'''),
    (r'''**capacity ratio of at most 1/rho = 5** at rho = 0.2 , i.e., random/aligned <= 5''', r'''**capacity ratio of at most $1/\rho = 5$** at $\rho = 0.2$, i.e., random/aligned $\leq 5$'''),
    (r'''**U(L) = [w*floor(L/P) + min(L mod P, w)] / L**''', r'''**$U(L) = [w\lfloor L/P \rfloor + \min(L \bmod P, w)] / L$**'''),
    (r'''at most w*floor(L/P) + min(L mod P, w)''', r'''at most $w\lfloor L/P \rfloor + \min(L \bmod P, w)$'''),
    (r'''for L <= P, U(L) = min(w,L)/L''', r'''for $L \leq P$, $U(L) = \min(w,L)/L$'''),
    (r'''for L an integer multiple of P, U = rho''', r'''for $L$ an integer multiple of $P$, $U = \rho$'''),
    (r'''for L = kP + r with r > 0, U can slightly exceed rho (e.g. L = 90 s: 24/90 = 26.7%)''', r'''for $L = kP + r$ with $r > 0$, $U$ can slightly exceed $\rho$ (e.g. $L = 90$ s: 24/90 = 26.7%)'''),
    (r'''"admit while windowed utilization < theta" with theta > U(L) admits unbounded N''', r'''"admit while windowed utilization $< \theta$" with $\theta > U(L)$ admits unbounded $N$'''),
    (r'''at fixed interval Delta with burst width w < Delta''', r'''at fixed interval $\Delta$ with burst width $w < \Delta$'''),
    (r'''N* = C/(phi + (1-phi) rho)''', r'''$N^* = C/(\varphi + (1-\varphi)\rho)$'''),
    (r'''"P5 >= 70%"''', r'''"P5 $\geq$ 70%"'''),
    (r'''service P99 <= 10 ms''', r'''service P99 $\leq$ 10 ms'''),
    (r'''N tenants each work w seconds per''', r'''$N$ tenants each work $w$ seconds per'''),
    (r'''period P (identical per-tenant marginals)''', r'''period $P$ (identical per-tenant marginals)'''),
    (r'''With pool capacity C, the aligned''', r'''With pool capacity $C$, the aligned'''),
    (r'''Let the monitoring window be L seconds''', r'''Let the monitoring window be $L$ seconds'''),
    (r'''util80 (L=30 s, theta=80% > 40%)''', r'''util80 ($L$=30 s, $\theta$=80% > 40%)'''),
    (r'''of an L-second window''', r'''of an $L$-second window'''),
    (r'''safe capacity is only C.''', r'''safe capacity is only $C$.'''),
]


def apply_mathfix(text):
    """Typeset inline mathematics that the draft left in ASCII (rho, phi, floor, <=)."""
    for old, new in MATHFIX:
        pat = r"\s+".join(re.escape(w) for w in old.split())
        text = re.sub(pat, lambda m: new, text)
    return text


def define_terms(text):
    """Insert the expansion of an abbreviation at its first mention.

    Patterns tolerate the hard line wrapping of the markdown source."""
    missing = []
    for old, new in DEFINE:
        pat = r"\s+".join(re.escape(w) for w in old.split())
        text, n = re.subn(pat, lambda m: new, text, count=1)
        if not n:
            missing.append(old[:40])
    return text, missing

def house_style(text):
    text = re.sub(r"\bChapters (\d+)[\u2013-](\d+)", r"Sects. \1-\2", text)
    text = re.sub(r"\bChapter (\d+)", r"Sect. \1", text)
    text = re.sub(r"\bCh\. (\d+)", r"Sect. \1", text)
    text = re.sub(r"\u00a7(\d)", r"Sect. \1", text)
    text = text.replace("this chapter", "this section").replace("This chapter", "This section")
    text = text.replace("the evaluation chapter", "the evaluation section")
    text = text.replace("chapter", "section").replace("Chapter", "Section")
    text = re.sub(r"\bFigures (\d+)[\u2013-](\d+)", r"Figs. \1-\2", text)
    text = re.sub(r"\bFigures (\d+) and (\d+)", r"Figs. \1 and \2", text)
    text = re.sub(r"\bFigures (\d+)", r"Figs. \1", text)
    text = re.sub(r"\bFigure (\d+)", r"Fig. \1", text)
    text = re.sub(r"^\*\*Table (\d+)\.\*\* ", r"**Table \1** ", text, flags=re.M)
    return text


def fix_figcaptions(text):
    def repl(m):
        alt, path = m.group(1), m.group(2)
        alt = alt.strip().rstrip(".")
        alt = re.sub(r"^Figure (\d+) ", r"Fig. \1 ", alt)
        n = re.search(r"fig(\d+)_", os.path.basename(path))
        if n:
            path = "figures/Fig%s.png" % n.group(1)
        return "![" + alt + "](" + path + ")"
    return re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", repl, text)


FIG_MENTION = re.compile(r"\b(Figs?\.)\s*(\d+)((?:\s*(?:[,\u2013-]|and)\s*\d+)*)")


def parse_nums(s):
    nums = []
    for part in re.split(r"\s*,\s*|\s+and\s+", s):
        m = re.match(r"^(\d+)\s*[-\u2013]\s*(\d+)$", part)
        if m:
            nums.extend(range(int(m.group(1)), int(m.group(2)) + 1))
        elif part.strip().isdigit():
            nums.append(int(part))
    return nums


def compress(nums):
    nums = sorted(set(nums))
    runs, run = [], [nums[0]]
    for n in nums[1:]:
        if n == run[-1] + 1:
            run.append(n)
        else:
            runs.append(run)
            run = [n]
    runs.append(run)
    out = []
    for r in runs:
        if len(r) >= 3:
            out.append("%d\u2013%d" % (r[0], r[-1]))
        else:
            out.extend(str(x) for x in r)
    if len(out) == 2:
        return {1: out[0], 2: out[1]}, 2
    return out, len(out)


def renumber_figures(body):
    """Renumber figures to their order of appearance (Springer: cited in order)."""
    imgs = []
    def grab(m):
        cap, path = m.group(1), m.group(2)
        old = int(re.search(r"Fig(\d+)\.png", path).group(1))
        cap = re.sub(r"^Fig\.?\s*\d+\s*", "", cap).strip()
        imgs.append((old, cap))
        return "%%IMG%d%%" % (len(imgs) - 1)
    body = re.sub(r"!\[([^\]]*)\]\((figures/Fig\d+\.png)\)", grab, body)
    order = []
    for old, _ in imgs:
        if old not in order:
            order.append(old)
    mapping = {old: i + 1 for i, old in enumerate(order)}

    def remap_caption(t):
        def rep(m):
            nums = [mapping.get(n, n) for n in parse_nums(m.group(2) + m.group(3))]
            if len(nums) == 1:
                return "Fig. %d" % nums[0]
            items, k = compress(nums)
            if isinstance(items, dict):
                return "Figs. %s and %s" % (items[1], items[2])
            return "Figs. " + ", ".join(items)
        return FIG_MENTION.sub(rep, t)

    body = remap_caption(body)
    for i, (old, cap) in enumerate(imgs):
        new = mapping[old]
        cap = remap_caption(cap)
        body = body.replace("%%IMG%d%%" % i,
                            "![Fig. %d %s](figures/Fig%d.png)" % (new, cap, new))
    return body, mapping


def promote_deep_headings(body):
    """## 7.4.1 -> ### 7.4.1 so that LaTeX numbering matches the decimal labels."""
    def rep(m):
        depth = m.group(2).count(".") + 1
        return "#" * max(m.group(1).__len__(), depth) + " " + m.group(2) + " " + m.group(3)
    return re.sub(r"^(#{1,4}) (\d+(?:\.\d+)+) (.+)$", rep, body, flags=re.M)


def read_keys():
    """number -> bib key, taken from the mapping table of references_springer.md"""
    keys = {}
    if os.path.exists(REFSPR):
        for line in open(REFSPR, encoding="utf-8"):
            m = re.match(r"^\|\s*(\d+)\s*\|\s*([A-Za-z0-9_:.-]+)\s*\|", line)
            if m:
                keys[int(m.group(1))] = m.group(2)
    if len(keys) < MAXREF and os.path.exists(BIB):
        order = re.findall(r"@\w+\{([^,]+),", open(BIB, encoding="utf-8").read())
        for i, k in enumerate(order[:MAXREF], 1):
            keys.setdefault(i, k)
    return keys


def read_bib_items():
    """numbered Springer-formatted reference list"""
    items = {}
    if os.path.exists(REFSPR):
        for line in open(REFSPR, encoding="utf-8"):
            m = re.match(r"^(\d+)\.\s+(.*\S)\s*$", line)
            if m:
                items[int(m.group(1))] = m.group(2)
    return items


PREAMBLE = r"""%% ---------------------------------------------------------------------------
%%  Journal of Grid Computing (Springer) -- manuscript source
%%  Single-column A4 layout, Springer caption/label conventions.
%%  Compile:  tectonic -X compile main.tex      (or pdflatex main.tex twice)
%%  If the editors ask for the official Springer Nature template, keep this
%%  body and swap the preamble for \documentclass[sn-basic]{sn-jnl}.
%% ---------------------------------------------------------------------------
\documentclass[11pt,a4paper]{article}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{textcomp}
\usepackage{newtxtext,newtxmath}
\usepackage[a4paper,left=18mm,right=18mm,top=20mm,bottom=22mm,headheight=14pt]{geometry}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{tabularx}
\usepackage{array}
\usepackage{amsmath}
\usepackage{listings}
\usepackage[font=small,labelfont=bf,labelsep=quad,justification=raggedright,singlelinecheck=false]{caption}
\usepackage{float}
\usepackage{url}
\usepackage[hidelinks]{hyperref}
\captionsetup[figure]{name=Fig.}
\setlength{\emergencystretch}{3em}
\tolerance=1500
\lstset{basicstyle=\ttfamily\footnotesize,breaklines=true,breakatwhitespace=false,
        columns=fullflexible,keepspaces=true,frame=single,framesep=2pt,
        xleftmargin=4pt,xrightmargin=4pt,aboveskip=6pt,belowskip=6pt}
\renewcommand{\arraystretch}{1.08}
\makeatletter
\renewcommand{\@biblabel}[1]{#1.}
\makeatother
\begin{document}
"""


def tex_escape_bib(s):
    for a, b in [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"),
                 ("#", r"\#"), ("_", r"\_"), ("~", r"\textasciitilde{}")]:
        s = s.replace(a, b)
    s = re.sub(r"(https?://[^\s]+?)([.,;]?)(\s|$)",
               lambda m: r"\url{" + m.group(1).rstrip(".") + "}" + m.group(2) + m.group(3), s)
    return s


def load_body():
    """Body text.  Once the manuscript has its own edited source (source/body.md) that file
    is authoritative; otherwise the frozen JNSM text is restyled on the fly."""
    if os.path.exists(SRC_BODY):
        body = open(SRC_BODY, encoding="utf-8").read()
        body = re.sub(r"\n---\n\s*\n---\n", "\n---\n", body)
        return body.rstrip(), {}, []
    src = open(SRC, encoding="utf-8").read()
    body = src[src.index("# 1 Introduction"):]
    for pat, rep in HEADING_FIX:
        body = re.sub(pat, rep, body, flags=re.M)
    body = house_style(body)
    body = apply_mathfix(body)
    body, missing_terms = define_terms(body)
    body = fix_figcaptions(body)
    body, figmap = renumber_figures(body)
    body = promote_deep_headings(body)
    body = re.sub(r"\n---\n\s*\n---\n", "\n---\n", body)
    body = body[:body.index("# References")].rstrip()
    return body, figmap, missing_terms


def build():
    fm = open(FM, encoding="utf-8").read().rstrip() + "\n\n"
    # ORCID has exactly one source of truth: 00_frontmatter.md.
    # A placeholder is never emitted: a dummy 16-digit id on a published title page is
    # worse than no ORCID line at all. Fill the front matter and both DOCX and TeX follow.
    m_orcid = re.search(r"ORCID:\s*([0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9Xx]{4})", fm)
    orcid = m_orcid.group(1).strip() if m_orcid else ""
    orcid_ok = bool(orcid) and orcid != "0000-0000-0000-0000"
    if orcid_ok:
        fm = fm.replace("0000-0000-0000-0000", orcid)
    else:
        fm = re.sub(r",?\s*ORCID:\s*0000-0000-0000-0000\s*\(to be completed at submission\)", "", fm)
        fm = re.sub(r",?\s*ORCID:\s*0000-0000-0000-0000", "", fm)
    body, figmap, missing_terms = load_body()
    if "# Statements and Declarations" in body:
        body = body[:body.index("# Statements and Declarations")].rstrip() + "\n\n" + DECLARATIONS
    else:
        body = body.rstrip() + "\n\n" + DECLARATIONS
    md_no_refs = fm + body + "\n"
    md = md_no_refs
    keys = read_keys()
    items = read_bib_items()
    if items:
        refmd = ["# References", ""]
        for n in range(1, MAXREF + 1):
            if n in items:
                refmd.append("%d. %s" % (n, items[n]))
                refmd.append("")
        md = md + "\n".join(refmd) + "\n"
    open(OUT_MD, "w", encoding="utf-8").write(md)

    # ---------------- LaTeX ------------------------------------------------
    rnd = md2tex.Renderer(keys)
    marker = "# Appendix A Formal Statements and Executable Checks"
    declmark = "# Statements and Declarations"
    src_md = md_no_refs
    main_part, rest = src_md.split(marker, 1) if marker in src_md else (src_md, "")
    app_part, decl_part = rest.split(declmark, 1) if declmark in rest else (rest, "")
    # front matter is re-emitted by hand, so render only from "# 1 Introduction"
    main_part = main_part[main_part.index("# 1 Introduction"):]
    # strip manual numbers: LaTeX numbers headings itself
    def strip_numbers(chunk):
        return re.sub(r"^(#{1,3}) (\d+(?:\.\d+)*|[A-Z]\.\d+) ",
                      lambda m: m.group(1) + " ", chunk, flags=re.M)
    main_tex, ntab1, nfig1 = md2tex.parse(strip_numbers(main_part), rnd)
    app_tex, ntab2, nfig2 = md2tex.parse(strip_numbers(app_part), rnd)
    decl_tex, _, _ = md2tex.parse(decl_part, rnd)

    title = re.search(r"^# (.+)$", fm, re.M).group(1).strip()
    abstract = re.search(r"## Abstract\n\n(.+?)\n\n", fm, re.S).group(1).strip()
    kw = re.search(r"\*\*Keywords:\*\* (.+)", fm).group(1).strip()
    msc = re.search(r"\*\*Mathematics Subject Classification \(MSC 2020\):\*\* (.+)", fm).group(1).strip()

    head = [PREAMBLE, r"\begin{center}",
            r"{\LARGE\bfseries " + rnd.inline(title) + r"\par}",
            r"\vspace{12pt}",
            r"{\large Kaixiang Nie\par}",
            r"\vspace{6pt}",
            r"Fujian Chuanzheng Communications College, Fuzhou, Fujian, China\par",
            r"\vspace{4pt}",
            r"{\small Corresponding author: Kaixiang Nie, \url{me@niekaixiang.com}\par}"]
    if orcid_ok:
        head.append(r"{\small ORCID: \href{https://orcid.org/%s}{%s}\par}" % (orcid, orcid))
    head += [
            r"\end{center}",
            r"\vspace{10pt}",
            r"\begin{center}\bfseries Abstract\end{center}",
            r"\noindent " + rnd.paragraph([abstract]),
            "",
            r"{\raggedright\noindent{\bfseries Keywords}\quad " + rnd.inline(kw) + r"\par}",
            "",
            r"{\raggedright\noindent{\bfseries Mathematics Subject Classification (MSC 2020)}\quad " + rnd.inline(msc) + r"\par}",
            "",
            r"\vspace{10pt}",
            ""]

    refs = [r"\begin{thebibliography}{" + str(MAXREF) + "}"]
    for n in range(1, MAXREF + 1):
        entry = items.get(n, "")
        refs.append(r"\bibitem{" + keys.get(n, "ref%d" % n) + "} " + tex_escape_bib(entry))
    refs.append(r"\end{thebibliography}")
    refs.append(r"\end{document}")

    tex = ("\n".join(head) + "\n" + main_tex + "\n\n\\appendix\n\\section{Formal Statements and Executable Checks}\n" + app_tex +
           "\n\n\\section*{Statements and Declarations}\n" + decl_tex + "\n\n" +
           "\n".join(refs) + "\n")
    # declarations / references markers inside the rendered text
    open(OUT_TEX, "w", encoding="utf-8").write(tex)

    cited = sorted(rnd.cited)
    rep = []
    rep.append("JoGC build report")
    rep.append("=================")
    rep.append("markdown      : %s (%d bytes)" % (os.path.basename(OUT_MD), os.path.getsize(OUT_MD)))
    rep.append("latex         : %s (%d bytes)" % (os.path.basename(OUT_TEX), os.path.getsize(OUT_TEX)))
    rep.append("tables        : %d (main %d / appendix %d)" % (ntab1 + ntab2, ntab1, ntab2))
    rep.append("figures       : %d (main %d / appendix %d)" % (nfig1 + nfig2, nfig1, nfig2))
    rep.append("citations seen: %s" % (cited,))
    rep.append("unused refs   : %s" % ([n for n in range(1, MAXREF + 1) if n not in cited],))
    rep.append("abstract words: %d" % len(abstract.split()))
    rep.append("keywords      : %d" % len([k for k in kw.split(";") if k.strip()]))
    rep.append("bib keys      : %d" % len(keys))
    rep.append("undefined terms left: %s" % (missing_terms or "none"))
    rep.append("figure map    : " + ", ".join("%d->%d" % (o, n) for o, n in sorted(figmap.items())))
    heads = re.findall(r"^(#{1,3}) ", md, re.M)
    rep.append("heading depth : max %d" % max(len(h) for h in heads))
    open(REPORT, "w", encoding="utf-8").write("\n".join(rep) + "\n")
    print("\n".join(rep))
    return 0


if __name__ == "__main__":
    sys.exit(build())
