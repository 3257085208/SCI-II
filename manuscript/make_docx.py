#!/usr/bin/env python3
"""Build submission/JNSM_manuscript.docx from the EN manuscript sources.

Editable Word source: real Word tables, embedded figures, inline formatting,
LaTeX math prettified to readable Unicode (the PDF remains the typeset copy).
"""
import os
import re

from lxml import etree
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor

import make_reader_en as MRE

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "submission", "JNSM_manuscript.docx")
FIGDIR = os.path.join(HERE, "submission")

CJK = re.compile(r"[\u3000-\u9fff\uff00-\uffef]")

MATH_MAP = [
    (r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1)/(\2)"),
    (r"\\sqrt\{([^{}]*)\}", r"√(\1)"),
    (r"\\overline\s*\{?([^{}]*)\}?", lambda m: m.group(1)[0] + "\u0304" + m.group(1)[1:] if m.group(1) else ""),
    (r"\\bar\s*\{?([a-zA-Z])\}?", lambda m: m.group(1) + "\u0304"),
    (r"\\hat\s*\{?([a-zA-Z])\}?", lambda m: m.group(1) + "\u0302"),
    (r"\\text\{([^{}]*)\}", r"\1"),
    (r"\\mathrm\{([^{}]*)\}", r"\1"),
    (r"\\mathbf\{([^{}]*)\}", r"\1"),
    (r"\\left", ""), (r"\\right", ""),
    (r"\\big[lr]?\b", ""), (r"\\Big[lr]?\b", ""),
    (r"\\qquad", "  "), (r"\\quad", " "),
    (r"\\times", "×"), (r"\\cdot", "·"), (r"\\pm", "±"),
    (r"\\vee", "∨"), (r"\\wedge", "∧"),
    (r"\\leq", "≤"), (r"\\geq", "≥"), (r"\\le\b", "≤"), (r"\\ge\b", "≥"),
    (r"\\neq", "≠"), (r"\\approx", "≈"), (r"\\infty", "∞"),
    (r"\\lfloor", "⌊"), (r"\\rfloor", "⌋"), (r"\\lceil", "⌈"), (r"\\rceil", "⌉"),
    (r"\\rho", "ρ"), (r"\\varphi", "φ"), (r"\\phi", "φ"), (r"\\theta", "θ"),
    (r"\\epsilon", "ε"), (r"\\kappa", "κ"), (r"\\lambda", "λ"), (r"\\mu", "μ"),
    (r"\\sigma", "σ"), (r"\\Delta", "Δ"), (r"\\Sigma", "Σ"), (r"\\sum", "Σ"),
    (r"\\min", "min"), (r"\\max", "max"), (r"\\log", "log"), (r"\\ln", "ln"),
    (r"\\bmod", "mod"), (r"\\nu", "ν"), (r"\\in\b", "∈"), (r"\\equiv", "≡"),
    (r"\\square", "□"), (r"\\gg", "≫"),
    (r"\\\{", ""), (r"\\\}", ""),
    (r"\\_", "_"), (r"\\&", "&"), (r"\\#", "#"), (r"\\%", "%"),
    (r"\\,", " "), (r"\\;", " "), (r"\\!", ""), (r"\\ ", " "),
    (r"\^\{2\}", "²"), (r"\^\{3\}", "³"), (r"\^2", "²"), (r"\^3", "³"),
    (r"\^\{([^{}]*)\}", r"^\1"), (r"_\{([^{}]*)\}", r"_\1"),
]


def prettify_math(t):
    t = t.strip()
    t = t.strip("$")
    for pat, rep in MATH_MAP:
        if callable(rep):
            t = re.sub(pat, rep, t)
        else:
            t = re.sub(pat, rep, t)
    t = t.replace("\\\\", "\\").replace("{", "").replace("}", "")
    return t.strip()


def add_inner(par, text, bold=False, italic=False):
    """Split bold/italic content further on math spans so $...$ inside **...** is prettified."""
    for sub in re.split(r"(\$[^$]+?\$)", text):
        if not sub:
            continue
        if sub.startswith("$") and sub.endswith("$") and len(sub) > 2:
            try:
                par._p.append(etree.fromstring(latex_to_omml_inline(sub[1:-1])))
            except Exception:
                r = par.add_run(prettify_math(sub)); r.bold = bold; r.italic = True
        else:
            r = par.add_run(sub.replace("$", "")); r.bold = bold; r.italic = italic


def add_runs(par, text):
    """Emit inline runs: **bold**, *italic*, `code`, $math$ / $$display math$$."""
    token = re.compile(r"(\$\$[^$]+\$\$|\*\*.+?\*\*|\*[^*]+?\*|`[^`]+?`|\$[^$]+?\$)")
    for part in token.split(text):
        if not part:
            continue
        if part.startswith("$$") and part.endswith("$$"):
            r = par.add_run(prettify_math(part[2:-2])); r.italic = True
        elif part.startswith("**") and part.endswith("**"):
            add_inner(par, part[2:-2], bold=True)
        elif part.startswith("*") and part.endswith("*"):
            add_inner(par, part[1:-1], italic=True)
        elif part.startswith("`") and part.endswith("`"):
            r = par.add_run(part[1:-1]); r.font.name = "Consolas"; r.font.size = Pt(10)
        elif part.startswith("$") and part.endswith("$"):
            try:
                par._p.append(etree.fromstring(latex_to_omml_inline(part[1:-1])))
            except Exception:
                r = par.add_run(prettify_math(part)); r.italic = True
        else:
            par.add_run(part.replace("$", ""))


def smart_join(prev, cur):
    if not prev:
        return cur
    if CJK.search(prev[-1]) or CJK.search(cur[0]):
        return prev + cur
    return prev + " " + cur


def flush_par(doc, buf, style=None, italic=False, indent=None):
    if not buf:
        return
    text = buf[0]
    for line in buf[1:]:
        text = smart_join(text, line.strip())
    p = doc.add_paragraph(style=style)
    if indent is not None:
        p.paragraph_format.left_indent = Cm(indent)
    add_runs(p, text)
    if italic:
        for r in p.runs:
            r.italic = True
    return p


def add_table(doc, rows):
    header, body = rows[0], rows[1:]
    t = doc.add_table(rows=len(rows), cols=len(header))
    t.style = "Table Grid"
    for j, cell in enumerate(header):
        par = t.rows[0].cells[j].paragraphs[0]
        add_runs(par, cell)
        for r in par.runs:
            r.bold = True
            r.font.size = Pt(9.5)
    for i, row in enumerate(body, start=1):
        for j in range(len(header)):
            par = t.rows[i].cells[j].paragraphs[0]
            add_runs(par, row[j] if j < len(row) else "")
            for r in par.runs:
                r.font.size = Pt(9.5)
    doc.add_paragraph()


# ---------------- LaTeX -> OMML (display equations) ----------------
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
_OM_SYM = {"le": "\u2264", "leq": "\u2264", "ge": "\u2265", "geq": "\u2265", "approx": "\u2248",
           "times": "\u00d7", "cdot": "\u00b7", "pm": "\u00b1", "neq": "\u2260",
           "vee": "\u2228", "wedge": "\u2227", "epsilon": "\u03b5", "varepsilon": "\u03b5",
           "Delta": "\u0394", "varphi": "\u03c6", "phi": "\u03c6", "rho": "\u03c1",
           "theta": "\u03b8", "kappa": "\u03ba", "lambda": "\u03bb", "mu": "\u03bc",
           "sigma": "\u03c3", "nu": "\u03bd", "equiv": "\u2261", "in": "\u2208",
           "square": "\u25a1", "gg": "\u226b", "lfloor": "\u230a", "rfloor": "\u230b",
           "lceil": "\u2308", "rceil": "\u2309", "infty": "\u221e", "sum": "\u03a3",
           "Sigma": "\u03a3"}
_OM_UP = {"min": "min", "max": "max", "log": "log", "ln": "ln", "bmod": "mod"}
_OM_SP = {";": "\u2009", ",": "\u2009", ":": "\u2005", "!": "", "quad": "\u2003", "qquad": "\u2003\u2003"}
_OM_SKIP = {"left", "right", "big", "Big", "bigl", "bigr", "Bigl", "Bigr", "displaystyle"}


def _om_r(t, style="math"):
    esc = (t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
    if style == "normal":
        return '<m:r><m:rPr><m:nor/></m:rPr><m:t xml:space="preserve">%s</m:t></m:r>' % esc
    if style == "bold":
        return '<m:r><m:rPr><m:sty m:val="b"/></m:rPr><m:t>%s</m:t></m:r>' % esc
    return '<m:r><m:t xml:space="preserve">%s</m:t></m:r>' % esc


def _om_render(node):
    k = node[0]
    if k == "r":
        return _om_r(node[1], node[2])
    if k == "seq":
        return "".join(_om_render(c) for c in node[1])
    if k == "f":
        return "<m:f><m:num>%s</m:num><m:den>%s</m:den></m:f>" % (_om_render(node[1]), _om_render(node[2]))
    if k == "acc":
        return '<m:acc><m:accPr><m:chr m:val="%s"/></m:accPr><m:e>%s</m:e></m:acc>' % (node[1], _om_render(node[2]))
    if k == "sub":
        return "<m:sSub><m:e>%s</m:e><m:sub>%s</m:sub></m:sSub>" % (_om_render(node[1]), _om_render(node[2]))
    if k == "sup":
        return "<m:sSup><m:e>%s</m:e><m:sup>%s</m:sup></m:sSup>" % (_om_render(node[1]), _om_render(node[2]))
    if k == "subsup":
        return "<m:sSubSup><m:e>%s</m:e><m:sub>%s</m:sub><m:sup>%s</m:sup></m:sSubSup>" % (
            _om_render(node[1]), _om_render(node[2]), _om_render(node[3]))
    raise ValueError(k)


def _om_group(s, i):
    """s[i] == '{': return (inner_string, index_after_close)."""
    depth, j = 1, i + 1
    while j < len(s) and depth:
        if s[j] == "{":
            depth += 1
        elif s[j] == "}":
            depth -= 1
        j += 1
    return s[i + 1:j - 1], j


def _om_atom(s, i):
    """Parse one atom; return (node, next_index)."""
    if i >= len(s):
        return ("r", "", "math"), i
    if s[i] == "{":
        inner, j = _om_group(s, i)
        return ("seq", _om_parse(inner)), j
    if s[i] == "\\":
        j = i + 1
        while j < len(s) and s[j].isalpha():
            j += 1
        cmd = s[i + 1:j]
        if cmd in _OM_SKIP:
            return _om_atom(s, j)
        if cmd in _OM_SP:
            return ("r", _OM_SP[cmd], "math"), j
        if cmd in _OM_UP:
            return ("r", _OM_UP[cmd], "normal"), j
        if cmd in _OM_SYM:
            return ("r", _OM_SYM[cmd], "math"), j
        if cmd == "frac":
            a, j2 = _om_atom(s, j)
            b, j3 = _om_atom(s, j2)
            return ("f", a, b), j3
        if cmd in ("hat", "bar", "overline"):
            base, j2 = _om_atom(s, j)
            chr_ = "0302" if cmd == "hat" else "0305"
            return ("acc", chr_, base), j2
        if cmd in ("text", "mathrm", "mathbf"):
            inner, j2 = _om_group(s, j) if j < len(s) and s[j] == "{" else ("", j)
            style = "bold" if cmd == "mathbf" else "normal"
            return ("r", inner.replace("\\_", "_").replace("\\%", "%"), style), j2
        return ("r", cmd, "normal"), j
    # plain character
    return ("r", s[i], "math"), i + 1


def _om_parse(s):
    nodes, i = [], 0
    while i < len(s):
        c = s[i]
        if c == " ":
            i += 1
            continue
        if c in "_^":
            arg, j = _om_atom(s, i + 1)
            if nodes:
                base = nodes.pop()
                if c == "_" and base[0] == "sup":
                    nodes.append(("subsup", base[1], arg, base[2]))
                elif c == "^" and base[0] == "sub":
                    nodes.append(("subsup", base[1], base[2], arg))
                elif c == "_":
                    nodes.append(("sub", base, arg))
                else:
                    nodes.append(("sup", base, arg))
            else:
                nodes.append(("sub" if c == "_" else "sup", ("r", "", "math"), arg))
            i = j
            continue
        if c == "\\":
            node, j = _om_atom(s, i)
            nodes.append(node)
            i = j
            continue
        if c == "{":
            node, j = _om_atom(s, i)
            nodes.append(node)
            i = j
            continue
        # merge consecutive plain chars into one run
        j = i
        buf = []
        while j < len(s) and s[j] not in "_^{} \\":
            buf.append(s[j])
            j += 1
        nodes.append(("r", "".join(buf), "math"))
        i = j
    return nodes


def latex_to_omml(latex):
    body = _om_render(("seq", _om_parse(latex)))
    return ('<m:oMathPara xmlns:m="%s"><m:oMath>%s</m:oMath></m:oMathPara>' % (M_NS, body))


def latex_to_omml_inline(latex):
    body = _om_render(("seq", _om_parse(latex)))
    return '<m:oMath xmlns:m="%s">%s</m:oMath>' % (M_NS, body)


def build():
    md = MRE.assemble()

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(11.5)
    for sec in doc.sections:
        sec.top_margin = Cm(2.2)
        sec.bottom_margin = Cm(2.2)
        sec.left_margin = Cm(2.0)
        sec.right_margin = Cm(2.0)

    # force Word to refresh fields (page numbers) on open
    upd = OxmlElement("w:updateFields"); upd.set(qn("w:val"), "true")
    doc.settings.element.append(upd)

    # footer page number
    footer = doc.sections[0].footer
    fp = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld = OxmlElement("w:fldSimple"); fld.set(qn("w:instr"), " PAGE ")
    fr = OxmlElement("w:r"); ft = OxmlElement("w:t"); ft.text = "1"
    fr.append(ft); fld.append(fr)
    fp._p.append(fld)

    # title page
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(MRE.TITLE); r.bold = True; r.font.size = Pt(16)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(MRE.AUTHORS); r.font.size = Pt(12.5)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(MRE.AFFIL)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("Corresponding author: %s · email: me@niekaixiang.com" % MRE.AUTHORS)

    lines = md.split("\n")
    i = 0
    first_h1 = True
    buf = []
    code = False
    codebuf = []
    ol = 0

    def flush():
        nonlocal buf
        flush_par(doc, buf)
        buf = []

    while i < len(lines):
        ln = lines[i]
        s = ln.rstrip()

        if code:
            if s.strip().startswith("```"):
                p = doc.add_paragraph()
                r = p.add_run("\n".join(codebuf))
                r.font.name = "Consolas"; r.font.size = Pt(9)
                code = False
                codebuf = []
            else:
                codebuf.append(s)
            i += 1
            continue

        if s.strip().startswith("```"):
            flush()
            ol = 0
            code = True
            i += 1
            continue

        m = re.match(r"^\$\$(.+)\$\$\s*$", s.strip())
        if m:
            flush()
            try:
                el = etree.fromstring(latex_to_omml(m.group(1)))
                p = doc.add_paragraph()
                p._p.append(el)
            except Exception:
                p = doc.add_paragraph()
                r = p.add_run(prettify_math(m.group(1))); r.italic = True
            i += 1
            continue

        m = re.match(r"^!\[(.*?)\]\(figs/(.*?)\)\s*$", s.strip())
        if m:
            flush()
            path = os.path.join(FIGDIR, "figures", m.group(2))
            if os.path.exists(path):
                doc.add_picture(path, width=Cm(16))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            cap = doc.add_paragraph()
            cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = cap.add_run(m.group(1)); r.italic = True; r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
            i += 1
            continue

        if s.strip().startswith("|") and "|" in s.strip()[1:]:
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            if rows:
                add_table(doc, rows)
            continue

        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            flush()
            lvl, text = len(m.group(1)), m.group(2)
            p = doc.add_heading(level=min(lvl, 4))
            if lvl == 1 and not first_h1:
                p.paragraph_format.page_break_before = True
            first_h1 = False
            add_runs(p, text)
            i += 1
            continue

        if s.strip() in ("---", "***"):
            flush()
            ol = 0
            i += 1
            continue

        if s.strip().startswith(">"):
            flush()
            ol = 0
            flush_par(doc, [s.strip().lstrip(">").strip()], italic=True, indent=0.8)
            i += 1
            continue

        m = re.match(r"^\s*[-*]\s+(.*)$", s)
        if m:
            flush()
            flush_par(doc, [m.group(1)], style="List Bullet")
            i += 1
            continue

        m = re.match(r"^\s*\d+\.\s+(.*)$", s)
        if m:
            flush()
            ol += 1
            p = flush_par(doc, ["%d. %s" % (ol, m.group(1))])
            p.paragraph_format.left_indent = Cm(0.8)
            p.paragraph_format.first_line_indent = Cm(-0.5)
            i += 1
            continue

        if not s.strip():
            flush()
            ol = 0
            i += 1
            continue

        ol = 0
        buf.append(s)
        i += 1

    flush()
    doc.save(OUT)
    print("docx:", OUT)


if __name__ == "__main__":
    build()
