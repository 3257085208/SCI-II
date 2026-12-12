#!/usr/bin/env python3
"""make_docx_jogc.py - Springer / Journal of Grid Computing (JoGC) Word manuscript builder.

Standalone companion to ../make_docx.py (the JNSM builder). The JNSM script is
never modified and never run from here: it is imported read-only for its
LaTeX-to-Unicode / OMML math renderer (that import only reads files, it does not
rebuild anything). All markdown parsing and page layout live in this file, so the
JoGC Word source can be rebuilt from a single merged markdown file with one command.

Layout (Springer Word-authoring conventions used for JoGC):
  title page : Title 16 pt bold centred; authors; affiliation;
               "Corresponding author: ... email: ..."; ORCID line;
               Abstract (150-250 words); Keywords
  body       : Heading 1 / 2 / 3; Times New Roman 12 pt; 1.15 line spacing; justified
  tables     : real Word tables; caption ABOVE ("Table N" bold); 9 pt table body
  figures    : image centred; caption BELOW ("Fig. N" bold); the markdown alt text is
               consumed by the caption and never repeated as body text
  references : numbered entries with a hanging indent
  page       : A4, 2.5 cm margins, centred page number in the footer

Usage:
  python3 make_docx_jogc.py
  python3 make_docx_jogc.py --md ../submission/JNSM_manuscript.md --out /tmp/test.docx --figdir ../submission
  JOGC_MD=in.md JOGC_DOCX=out.docx JOGC_FIGDIR=figs python3 make_docx_jogc.py

Precedence for every setting: command line > JOGC_* environment > markdown
front matter > built-in default.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import zipfile
from collections import Counter

from lxml import etree
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.image.image import Image as DocxImage
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)

# --------------------------------------------------------------------- settings
DEFAULTS = {
    "md": os.path.join(HERE, "JGOC_manuscript.md"),
    "out": os.path.join(HERE, "JGOC_manuscript.docx"),
    "figdir": HERE,
    "title": ("Identify, Predict, Actuate: Observation-Calibrated Safe Capacity for Small VPS Hosts "
              "under Censored Demand and Phase Structure"),
    "authors": "Kaixiang Nie",
    "affil": "Fujian Chuanzheng Communications College, Fuzhou, China",
    "email": "me@niekaixiang.com",
    "orcid": "0000-0000-0000-0000",
    "keywords": ("oversubscription; admission control; censored demand; phase structure; "
                 "tail latency; cloud resource management"),
}

ENV = {
    "md": "JOGC_MD", "out": "JOGC_DOCX", "figdir": "JOGC_FIGDIR",
    "title": "JOGC_TITLE", "authors": "JOGC_AUTHORS", "affil": "JOGC_AFFIL",
    "email": "JOGC_EMAIL", "orcid": "JOGC_ORCID", "keywords": "JOGC_KEYWORDS",
}

BODY_PT = 12.0          # body text
LINE_SPACING = 1.15
TABLE_PT = 9.0          # table body
CAP_PT = 9.5            # table / figure caption
REF_PT = 10.0           # reference list
TITLE_PT = 16.0
ABSTRACT_PT = 11.0
A4_W, A4_H = 21.0, 29.7
MARGIN = 2.5
TEXT_W = A4_W - 2 * MARGIN      # 16.0 cm
FIG_MAX_CM = TEXT_W - 0.4       # 15.6 cm
ABSTRACT_MIN, ABSTRACT_MAX = 150, 250

HEAD_RE = re.compile(r"^(#{1,6})\s+(.*)$")
IMG_RE = re.compile(r"^!\[(.*?)\]\((\S+?)\)$")
FIG_CAP_RE = re.compile(r"^[Ff]ig(?:ure)?\.?\s*(\d+)\b(.*)$")
BULLET_RE = re.compile(r"^[-*+]\s+(.*)$")
ORDERED_RE = re.compile(r"^(\d+)\.\s+(.*)$")
# Inline tokens. Every alternative is non-capturing: re.split keeps one group
# per match, so a capturing inner group would echo the token a second time.
TOKEN_PATTERNS = (
    r"\$\$(?:.+?)\$\$",
    r"!\[(?:.*?)\]\((?:[^\s)]+?)\)",
    r"\*\*(?:.+?)\*\*",
    r"\*(?:[^*]+?)\*",
    r"`(?:[^`]+?)`",
    r"\$(?:[^$]+?)\$",
)
TOKEN_RE = re.compile("(" + "|".join(TOKEN_PATTERNS) + ")")
COMMENT_RE = re.compile(r"<!--.{0,2000}?-->", re.S)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+")
ORCID_RE = re.compile(r"\d{4}-\d{4}-\d{4}-[\dXx]{4}")


# ------------------------------------------------------------------- math backend
_FB_SYMBOLS = {
    "times": "\u00d7", "cdot": "\u00b7", "le": "\u2264", "leq": "\u2264",
    "ge": "\u2265", "geq": "\u2265", "approx": "\u2248", "neq": "\u2260",
    "in": "\u2208", "sum": "\u03a3", "infty": "\u221e", "pm": "\u00b1",
    "left": "", "right": "", "frac": "", "text": "", "mathrm": "", "mathbf": "",
    "quad": " ", "qquad": "  ", "mu": "\u03bc", "sigma": "\u03c3", "rho": "\u03c1",
    "lambda": "\u03bb", "theta": "\u03b8", "varphi": "\u03c6", "phi": "\u03c6",
}


def _fallback_math(text):
    """Crude LaTeX-to-Unicode pass used only if ../make_docx.py cannot be imported."""
    out, i, n = [], 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n:
            j = i + 1
            while j < n and text[j].isalpha():
                j += 1
            if j > i + 1:
                name = text[i + 1:j]
                out.append(_FB_SYMBOLS.get(name, name))
                i = j
            else:
                out.append("" if text[i + 1] in "{}" else text[i + 1])
                i += 2
            continue
        if ch in "{}" or ch == "$":
            i += 1
            continue
        out.append(ch)
        i += 1
    return " ".join("".join(out).split())


def _load_math_backend():
    """Reuse the Unicode/OMML renderer of ../make_docx.py without modifying it."""
    if PARENT not in sys.path:
        sys.path.insert(0, PARENT)
    try:
        import make_docx as mdx
        return {"prettify": mdx.prettify_math,
                "omml": mdx.latex_to_omml,
                "inline": mdx.latex_to_omml_inline,
                "source": "../make_docx.py"}
    except Exception as exc:
        print("[jogc] WARNING: cannot import make_docx (%s); using built-in fallback math." % exc,
              file=sys.stderr)
        return {"prettify": _fallback_math, "omml": None, "inline": None,
                "source": "built-in fallback"}


# ------------------------------------------------------------------ text helpers
def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read().replace("\r\n", "\n").replace("\r", "\n")


def _is_cjk(ch):
    o = ord(ch)
    return 0x3000 <= o <= 0x9FFF or 0xFF00 <= o <= 0xFFEF


def smart_join(prev, cur):
    if not prev:
        return cur
    if _is_cjk(prev[-1]) or _is_cjk(cur[0]):
        return prev + cur
    return prev + " " + cur


def flat(text):
    """Collapse every run of whitespace (including newlines) to one space."""
    return " ".join((text or "").split())


def _section_title(line):
    st = line.strip()
    if not st.startswith("#"):
        return None
    return st.lstrip("#").strip().strip("*").strip().lower()


def _pull_section(text, names):
    """Remove one markdown section (heading + body) and return (body, remaining)."""
    lines = text.split("\n")
    start = None
    end = len(lines)
    for i, ln in enumerate(lines):
        title = _section_title(ln)
        if title is None:
            continue
        if start is None:
            if title in names:
                start = i + 1
            continue
        end = i
        break
    if start is None:
        return "", text
    body_lines = list(lines[start:end])
    while body_lines and (not body_lines[-1].strip()
                          or body_lines[-1].strip() in ("---", "***", "___")):
        body_lines.pop()
    body = "\n".join(body_lines).strip()
    kept = lines[:start - 1] + lines[end:]
    return body, "\n".join(kept)


def _take_title(text):
    """Take an unnumbered leading H1 as the paper title, if there is one."""
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        st = ln.strip()
        if not st or st in ("---", "***"):
            continue
        if st.startswith("# ") and not st.startswith("## "):
            cand = st[2:].strip()
            if cand and not cand[0].isdigit():
                return cand, "\n".join(lines[:i] + lines[i + 1:])
        return None, text
    return None, text


def _split_keywords_line(body):
    """Pull a trailing "**Keywords:** a; b; c" line out of the abstract body."""
    lines = body.split("\n")
    for i, ln in enumerate(lines):
        st = ln.strip().replace("**", "").replace("*", "").strip()
        if st.lower().startswith("keywords") and ":" in st:
            return st.split(":", 1)[1].strip(), "\n".join(lines[:i]).strip()
    return "", body


def _pull_front_block(text):
    """Consume the Springer title block (authors, affiliation, corresponding author)."""
    lines = text.split("\n")
    n = len(lines)
    info = {}
    i = 0
    while i < n and (not lines[i].strip() or lines[i].strip() in ("---", "***", "___")):
        i += 1
    if i >= n:
        return info, text
    first = lines[i].strip()
    bold_author = first.startswith("**") and first.endswith("**") and len(first) < 120
    if not bold_author and "corresponding author" not in first.lower():
        return info, text
    start = i
    last = start
    affil_done = False
    while i < n:
        st = lines[i].strip()
        if not st:
            i += 1
            continue
        if (st.startswith("#") or st.startswith("|") or st.startswith("![")
                or st.startswith("$$") or len(st) > 200 or i - start > 12):
            break
        plain = st.replace("**", "").replace("*", "").strip()
        low = plain.lower()
        if "corresponding author" in low:
            info["_corresp"] = plain
        elif low.startswith("keywords"):
            pass
        elif st.startswith("**") and st.endswith("**"):
            info["authors"] = plain
        elif "orcid" in low:
            info["_corresp"] = (info.get("_corresp", "") + " " + plain).strip()
        elif not affil_done:
            info["affil"] = plain
            affil_done = True
        else:
            break
        i += 1
        last = i
    corresp = info.pop("_corresp", "")
    if corresp:
        m = EMAIL_RE.search(corresp)
        if m:
            info["email"] = m.group(0)
        m = ORCID_RE.search(corresp)
        if m:
            info["orcid"] = m.group(0)
    kept = lines[:start] + lines[last:]
    return info, "\n".join(kept)


def split_front_matter(md):
    """Split (metadata, abstract, keywords, body) out of the merged markdown."""
    meta = {}
    text = COMMENT_RE.sub("", md)
    lines = text.split("\n")
    if lines and lines[0].strip() == "---":
        for idx in range(1, min(len(lines), 60)):
            if lines[idx].strip() != "---":
                continue
            for ln in lines[1:idx]:
                if ":" not in ln:
                    continue
                key, val = ln.split(":", 1)
                key = key.strip().lower()
                if key:
                    meta[key] = val.strip().strip(chr(34)).strip(chr(39))
            text = "\n".join(lines[idx + 1:])
            break
    abstract, text = _pull_section(text, ("abstract", "summary"))
    kw_inline, abstract = _split_keywords_line(abstract)
    keywords, text = _pull_section(text, ("keywords", "key words", "index terms"))
    if not keywords:
        keywords = kw_inline
    title, text = _take_title(text)
    front, text = _pull_front_block(text)
    for key in ("authors", "affil", "email", "orcid"):
        if front.get(key):
            meta.setdefault(key, front[key])
    if title:
        meta.setdefault("title", title)
    return meta, abstract, keywords, text


# ----------------------------------------------------------------------- builder
class JoGCBuilder:
    """Turn the merged markdown into a Springer-style Word manuscript."""

    def __init__(self, cfg, abstract, keywords, md_dir):
        self.cfg = cfg
        self.md_dir = md_dir
        self.abstract = (abstract or "").strip()
        self.keywords = (keywords or cfg["keywords"]).strip()
        self.math = _load_math_backend()
        self.doc = Document()
        self.missing = []
        self.n_tables = 0
        self.n_figs = 0
        self.n_eqs = 0
        self.n_refs = 0
        self.headings = Counter()
        self._pending_cap = None
        self._in_refs = False
        self._ref_buf = None
        self._item = None
        self._setup_page()
        self._setup_styles()
        self.build_title_page()

    # -- document skeleton -------------------------------------------------
    def _setup_page(self):
        sec = self.doc.sections[0]
        sec.page_width = Cm(A4_W)
        sec.page_height = Cm(A4_H)
        sec.top_margin = Cm(MARGIN)
        sec.bottom_margin = Cm(MARGIN)
        sec.left_margin = Cm(MARGIN)
        sec.right_margin = Cm(MARGIN)
        sec.header_distance = Cm(1.25)
        sec.footer_distance = Cm(1.25)
        upd = OxmlElement("w:updateFields")
        upd.set(qn("w:val"), "true")
        self.doc.settings.element.append(upd)
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fld = OxmlElement("w:fldSimple")
        fld.set(qn("w:instr"), " PAGE ")
        run = OxmlElement("w:r")
        txt = OxmlElement("w:t")
        txt.text = "1"
        run.append(txt)
        fld.append(run)
        fp._p.append(fld)

    @staticmethod
    def _set_font(style, name):
        style.font.name = name
        rpr = style.element.rPr
        if rpr is None:
            return
        rf = rpr.find(qn("w:rFonts"))
        if rf is not None:
            rf.set(qn("w:eastAsia"), name)

    def _setup_styles(self):
        normal = self.doc.styles["Normal"]
        self._set_font(normal, "Times New Roman")
        normal.font.size = Pt(BODY_PT)
        normal.paragraph_format.line_spacing = LINE_SPACING
        normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        normal.paragraph_format.space_before = Pt(0)
        normal.paragraph_format.space_after = Pt(6)
        specs = ((1, 14.0, True, False), (2, 12.5, True, False),
                 (3, 12.0, True, True), (4, 12.0, False, True))
        for lvl, pt, bold, italic in specs:
            st = self.doc.styles["Heading %d" % lvl]
            self._set_font(st, "Times New Roman")
            st.font.size = Pt(pt)
            st.font.bold = bold
            st.font.italic = italic
            st.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
            rpr = st.element.rPr
            if rpr is not None:
                for col in rpr.findall(qn("w:color")):
                    for attr in ("w:themeColor", "w:themeShade", "w:themeTint"):
                        col.attrib.pop(qn(attr), None)
            pf = st.paragraph_format
            pf.space_before = Pt(16 if lvl == 1 else 12)
            pf.space_after = Pt(6)
            pf.keep_with_next = True
            pf.line_spacing = LINE_SPACING

    def build_title_page(self):
        cfg = self.cfg
        p = self._centered(24, 20)
        r = p.add_run(flat(cfg["title"]))
        r.bold = True
        r.font.size = Pt(TITLE_PT)
        p = self._centered(0, 4)
        r = p.add_run(flat(cfg["authors"]))
        r.font.size = Pt(12.5)
        p = self._centered(0, 4)
        r = p.add_run(flat(cfg["affil"]))
        r.italic = True
        r.font.size = Pt(11)
        p = self._centered(0, 4)
        r = p.add_run("Corresponding author: %s \u00b7 email: %s"
                      % (flat(cfg["authors"]), flat(cfg["email"])))
        r.font.size = Pt(10.5)
        p = self._centered(0, 18 if self._orcid_text() else 6)
        if self._orcid_text():
            r = p.add_run("ORCID: %s" % self._orcid_text())
            r.font.size = Pt(10.5)
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        r = p.add_run("Abstract")
        r.bold = True
        r.font.size = Pt(ABSTRACT_PT)
        p = self.doc.add_paragraph()
        p.paragraph_format.line_spacing = LINE_SPACING
        if self.abstract:
            self.add_runs(p, self._join(self.abstract.split("\n")), size=Pt(ABSTRACT_PT))
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        r = p.add_run("Keywords: ")
        r.bold = True
        r.font.size = Pt(ABSTRACT_PT)
        r = p.add_run(flat(self.keywords))
        r.font.size = Pt(ABSTRACT_PT)
        if self.cfg.get("msc"):
            p = self.doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            r = p.add_run("Mathematics Subject Classification (MSC 2020): ")
            r.bold = True
            r.font.size = Pt(ABSTRACT_PT)
            r = p.add_run(self.cfg["msc"])
            r.font.size = Pt(ABSTRACT_PT)
        brk = self.doc.add_paragraph()
        brk.add_run().add_break(WD_BREAK.PAGE)

    def _orcid_text(self):
        orcid = self.cfg["orcid"].strip()
        if not orcid or orcid.replace("-", "").strip("0") == "":
            return ""  # placeholder or empty: emit no ORCID line at all
        if orcid.lower().startswith("http"):
            return orcid
        return "https://orcid.org/" + orcid

    def _centered(self, before=0, after=6):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing = LINE_SPACING
        return p

    # -- inline runs --------------------------------------------------------
    def _text(self, par, text, size=None, bold=False, italic=False):
        if not text:
            return
        r = par.add_run(text)
        if bold:
            r.bold = True
        if italic:
            r.italic = True
        if size is not None:
            r.font.size = size

    def _mono(self, par, text, size=None):
        r = par.add_run(text)
        r.font.name = "Consolas"
        rpr = r._element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is not None:
            rf.set(qn("w:eastAsia"), "Consolas")
        base = size.pt if size is not None else BODY_PT
        r.font.size = Pt(max(base - 1.5, 7.0))

    def _math(self, par, latex, size=None):
        try:
            if self.math["inline"] is None:
                raise RuntimeError("no OMML backend")
            par._p.append(etree.fromstring(self.math["inline"](latex)))
            return
        except Exception:
            pass
        r = par.add_run(self.math["prettify"](latex))
        r.italic = True
        if size is not None:
            r.font.size = size

    def add_runs(self, par, text, size=None, bold=False, italic=False):
        """Emit inline runs: **bold**, *italic*, `code`, $math$, ![alt](fig)."""
        for part in TOKEN_RE.split(text):
            if not part:
                continue
            if part.startswith("$$") and part.endswith("$$") and len(part) > 4:
                self._math(par, part[2:-2], size=size)
            elif part.startswith("**") and part.endswith("**") and len(part) > 4:
                self.add_runs(par, part[2:-2], size=size, bold=True, italic=italic)
            elif part.startswith("*") and part.endswith("*") and len(part) > 2:
                self.add_runs(par, part[1:-1], size=size, bold=bold, italic=True)
            elif part.startswith("`") and part.endswith("`") and len(part) > 2:
                self._mono(par, part[1:-1], size)
            elif part.startswith("![") and part.endswith(")"):
                m = IMG_RE.match(part)
                if m:
                    self._inline_pic(par, m.group(1), m.group(2))
                else:
                    self._text(par, part, size, bold, italic)
            elif part.startswith("$") and part.endswith("$") and len(part) > 2:
                self._math(par, part[1:-1], size=size)
            else:
                self._text(par, part.replace("$", ""), size, bold, italic)

    # -- block emitters -----------------------------------------------------
    def add_paragraph(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = LINE_SPACING
        p.paragraph_format.space_after = Pt(6)
        self.add_runs(p, text)
        return p

    def add_heading(self, level, text):
        p = self.doc.add_paragraph(style="Heading %d" % level)
        self.add_runs(p, text)
        self.headings["H%d" % level] += 1
        return p

    def add_quote(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(6)
        self.add_runs(p, text, italic=True)
        return p

    def add_bullet(self, text):
        try:
            p = self.doc.add_paragraph(style="List Bullet")
        except KeyError:
            p = self.doc.add_paragraph()
            p.add_run("\u2022 ")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = LINE_SPACING
        self.add_runs(p, text)
        return p

    def add_ordered(self, num, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.75)
        p.paragraph_format.first_line_indent = Cm(-0.75)
        p.paragraph_format.space_after = Pt(3)
        p.add_run("%d." % num)
        p.add_run("\t")
        self.add_runs(p, text)
        return p

    def add_reference(self, num, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.75)
        p.paragraph_format.first_line_indent = Cm(-0.75)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run("%d." % num)
        r.font.size = Pt(REF_PT)
        p.add_run("\t")
        self.add_runs(p, text, size=Pt(REF_PT))
        return p

    def add_code(self, lines):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Cm(0.5)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.0
        for idx, ln in enumerate(lines):
            r = p.add_run(ln)
            r.font.name = "Consolas"
            r.font.size = Pt(8.5)
            if idx < len(lines) - 1:
                r.add_break()
        return p

    def add_equation(self, latex):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(6)
        try:
            if self.math["omml"] is None:
                raise RuntimeError("no OMML backend")
            p._p.append(etree.fromstring(self.math["omml"](latex)))
        except Exception:
            r = p.add_run(self.math["prettify"](latex))
            r.italic = True
        self.n_eqs += 1
        return p
    def add_table(self, cap, rows):
        if cap is not None:
            num, rest = cap
            cp = self.doc.add_paragraph()
            cp.alignment = WD_ALIGN_PARAGRAPH.LEFT
            cp.paragraph_format.space_before = Pt(12)
            cp.paragraph_format.space_after = Pt(4)
            cp.paragraph_format.keep_with_next = True
            cp.paragraph_format.line_spacing = 1.0
            r = cp.add_run("Table %s." % num)
            r.bold = True
            r.font.size = Pt(CAP_PT)
            if rest:
                cp.add_run(" ")
                self.add_runs(cp, rest, size=Pt(CAP_PT))
        ncol = max(1, max(len(row) for row in rows))
        table = self.doc.add_table(rows=len(rows), cols=ncol)
        try:
            table.style = self.doc.styles["Table Grid"]
        except KeyError:
            pass
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = True
        tbl_w = table._tbl.tblPr.find(qn("w:tblW"))
        if tbl_w is not None:
            tbl_w.set(qn("w:type"), "pct")
            tbl_w.set(qn("w:w"), "5000")
        trpr = table.rows[0]._tr.get_or_add_trPr()
        hdr = OxmlElement("w:tblHeader")
        hdr.set(qn("w:val"), "true")
        trpr.append(hdr)
        for i, row in enumerate(rows):
            for j in range(ncol):
                self._fill_cell(table.rows[i].cells[j],
                                row[j] if j < len(row) else "", bold=(i == 0))
        self.n_tables += 1
        spacer = self.doc.add_paragraph()
        spacer.paragraph_format.space_after = Pt(4)
        spacer.paragraph_format.line_spacing = 1.0
        return table

    def _fill_cell(self, cell, text, bold=False):
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.0
        self.add_runs(p, text, size=Pt(TABLE_PT), bold=bold)

    def resolve_figure(self, ref):
        ref = ref.strip()
        base = os.path.basename(ref)
        cands = []
        if os.path.isabs(ref):
            cands.append(ref)
        else:
            cands.extend([os.path.join(self.cfg["figdir"], ref),
                          os.path.join(self.cfg["figdir"], "figures", base),
                          os.path.join(self.cfg["figdir"], "figs", base),
                          os.path.join(self.md_dir, ref),
                          os.path.join(self.md_dir, "figures", base),
                          os.path.join(self.md_dir, "figs", base)])
        for cand in cands:
            if os.path.isfile(cand):
                return os.path.abspath(cand)
        return None

    def add_figure(self, alt, ref):
        path = self.resolve_figure(ref)
        p = self._centered(10, 4)
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.line_spacing = 1.0
        if path:
            try:
                native = DocxImage.from_file(path).width
                width = Cm(FIG_MAX_CM)
                if native < width:
                    width = native
                p.add_run().add_picture(path, width=width)
                self.n_figs += 1
            except Exception as exc:
                self.missing.append((ref, str(exc)))
                r = p.add_run("[image could not be embedded: %s]" % ref)
                r.italic = True
                r.font.size = Pt(9)
        else:
            self.missing.append((ref, "not found"))
            r = p.add_run("[missing figure file: %s]" % ref)
            r.italic = True
            r.font.size = Pt(9)
            r.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
        num, rest = self._split_fig_caption(alt)
        cp = self._centered(0, 12)
        cp.paragraph_format.line_spacing = 1.0
        if num:
            r = cp.add_run("Fig. %s." % num)
            r.bold = True
            r.font.size = Pt(CAP_PT)
            if rest:
                cp.add_run(" ")
                self.add_runs(cp, rest, size=Pt(CAP_PT))
        else:
            self.add_runs(cp, alt, size=Pt(CAP_PT))

    @staticmethod
    def _split_fig_caption(alt):
        m = FIG_CAP_RE.match(alt.strip())
        if not m:
            return None, alt.strip()
        rest = m.group(2).strip()
        while rest[:1] and rest[0] in ".:;,) ":
            rest = rest[1:]
        return m.group(1), rest.strip()

    def _inline_pic(self, par, alt, ref):
        path = self.resolve_figure(ref)
        if not path:
            self.missing.append((ref, "not found"))
            r = par.add_run("[missing figure: %s]" % ref)
            r.italic = True
            return
        par.add_run().add_picture(path, width=Cm(min(FIG_MAX_CM, 10.0)))
        self.n_figs += 1

    # -- table caption bookkeeping -----------------------------------------
    @staticmethod
    def _as_table_caption(text):
        t = text.strip()
        if not t or len(t) > 600:
            return None
        s = t[2:] if t.startswith("**") else t
        if s[:5].lower() != "table":
            return None
        j = 5
        while j < len(s) and s[j] == " ":
            j += 1
        k = j
        while j < len(s) and s[j].isdigit():
            j += 1
        if j == k:
            return None
        if j < len(s) and s[j] not in " .:*":
            return None
        num = s[k:j]
        rest = s[j:].strip()
        while rest[:1] and rest[0] in ".*:,) ":
            rest = rest[1:]
        return num, rest.strip()

    def _drain(self):
        if self._pending_cap is None:
            return
        num, rest = self._pending_cap
        self._pending_cap = None
        if rest:
            self.add_paragraph("Table %s. %s" % (num, rest))
        else:
            self.add_paragraph("Table %s." % num)

    def _close_ref(self):
        if self._ref_buf is None:
            return
        num, text = self._ref_buf
        self._ref_buf = None
        self.add_reference(num, text)
        self.n_refs += 1

    def _flush_item(self):
        if self._item is None:
            return
        kind, num, buf = self._item
        self._item = None
        text = self._join(buf)
        if not text:
            return
        if kind == "bullet":
            self.add_bullet(text)
        else:
            self.add_ordered(num, text)

    # -- markdown walk ------------------------------------------------------
    def _join(self, buf):
        parts = [b.strip() for b in buf if b.strip()]
        if not parts:
            return ""
        out = parts[0]
        for part in parts[1:]:
            out = smart_join(out, part)
        return out

    def _flush(self, buf):
        if not buf:
            return
        text = self._join(buf)
        buf.clear()
        if not text:
            return
        cap = self._as_table_caption(text)
        if cap is not None:
            self._drain()
            self._pending_cap = cap
        else:
            self._drain()
            self.add_paragraph(text)

    @staticmethod
    def _split_row(line):
        s = line.strip()
        if s.startswith("|"):
            s = s[1:]
        if s.endswith("|"):
            s = s[:-1]
        s = s.replace("\\|", "\x00")
        return [c.strip().replace("\x00", "|") for c in s.split("|")]

    @staticmethod
    def _is_sep(cells):
        for c in cells:
            t = c.strip()
            if not t:
                return False
            core = t.strip(":")
            if len(core) < 2 or set(core) != {"-"}:
                return False
        return True

    def render(self, md):
        lines = md.split("\n")
        i, n = 0, len(lines)
        buf = []
        code = False
        codebuf = []
        ol = 0
        self._pending_cap = None
        self._in_refs = False
        self._ref_buf = None
        self._item = None

        while i < n:
            s = lines[i].rstrip()
            st = s.strip()

            if code:
                if st.startswith("```"):
                    self.add_code(codebuf)
                    codebuf = []
                    code = False
                else:
                    codebuf.append(s)
                i += 1
                continue

            if st.startswith("```"):
                self._flush(buf)
                buf = []
                self._flush_item()
                self._drain()
                code = True
                i += 1
                continue

            cont = (bool(st) and self._item is not None and s[:1] in (" ", "\t")
                    and not BULLET_RE.match(st) and not ORDERED_RE.match(st))
            if cont:
                self._item[2].append(st)
                i += 1
                continue
            self._flush_item()

            if st.startswith("$$"):
                self._flush(buf)
                buf = []
                self._drain()
                body = st[2:]
                if body.rstrip().endswith("$$"):
                    body = body.rstrip()[:-2]
                else:
                    i += 1
                    while i < n and "$$" not in lines[i]:
                        body += " " + lines[i].strip()
                        i += 1
                    if i < n:
                        body += " " + lines[i].split("$$")[0]
                self.add_equation(body)
                i += 1
                continue

            m = IMG_RE.match(st)
            if m:
                self._flush(buf)
                buf = []
                self._drain()
                self.add_figure(m.group(1), m.group(2))
                i += 1
                continue

            if st.startswith("|") and st.count("|") >= 2:
                self._flush(buf)
                buf = []
                rows = []
                while i < n and lines[i].strip().startswith("|"):
                    cells = self._split_row(lines[i])
                    if not self._is_sep(cells):
                        rows.append(cells)
                    i += 1
                if rows:
                    cap = self._pending_cap
                    self._pending_cap = None
                    self.add_table(cap, rows)
                continue

            m = HEAD_RE.match(s)
            if m:
                self._flush(buf)
                buf = []
                self._drain()
                self._close_ref()
                text = m.group(2).strip()
                plain = text.strip().strip("*").strip().lower()
                self._in_refs = plain in ("references", "bibliography", "reference list")
                self.add_heading(min(len(m.group(1)), 4), text)
                i += 1
                continue

            if st in ("---", "***", "___"):
                self._flush(buf)
                buf = []
                self._drain()
                ol = 0
                i += 1
                continue

            if st.startswith(">"):
                self._flush(buf)
                buf = []
                self._drain()
                qbuf = []
                while i < n and lines[i].strip().startswith(">"):
                    qbuf.append(lines[i].strip().lstrip(">").strip())
                    i += 1
                self.add_quote(self._join(qbuf))
                continue

            m = BULLET_RE.match(st)
            if m:
                self._flush(buf)
                buf = []
                self._drain()
                self._item = ["bullet", 0, [m.group(1)]]
                i += 1
                continue

            m = ORDERED_RE.match(st)
            if m:
                self._flush(buf)
                buf = []
                self._drain()
                if self._in_refs:
                    self._close_ref()
                    self._ref_buf = [int(m.group(1)), m.group(2)]
                else:
                    ol += 1
                    self._item = ["ordered", ol, [m.group(2)]]
                i += 1
                continue

            if not st:
                self._flush(buf)
                buf = []
                ol = 0
                i += 1
                continue

            if self._in_refs:
                if self._ref_buf is not None:
                    self._ref_buf[1] = (self._ref_buf[1] + " " + st).strip()
                i += 1
                continue

            ol = 0
            buf.append(s)
            i += 1

        self._flush(buf)
        self._flush_item()
        self._drain()
        self._close_ref()

    def save(self, path):
        folder = os.path.dirname(path)
        if folder and not os.path.isdir(folder):
            os.makedirs(folder, exist_ok=True)
        props = self.doc.core_properties
        props.title = self.cfg["title"].strip()
        props.author = self.cfg["authors"].strip()
        props.subject = "Journal of Grid Computing - Word manuscript source"
        props.comments = "Generated by make_docx_jogc.py from markdown."
        self.doc.save(path)


# ------------------------------------------------------------------------ stats
def verify(path):
    """Re-open the produced docx and count what a reviewer would count."""
    doc = Document(path)
    stats = {
        "paragraphs": len(doc.paragraphs),
        "tables": len(doc.tables),
        "table_rows": sum(len(t.rows) for t in doc.tables),
        "inline_shapes": len(doc.inline_shapes),
        "headings": dict(Counter(p.style.name for p in doc.paragraphs
                                 if p.style.name.startswith("Heading"))),
    }
    try:
        stats["drawings"] = sum(len(p._p.findall(".//" + qn("w:drawing")))
                               for p in doc.paragraphs)
    except Exception:
        stats["drawings"] = -1
    with zipfile.ZipFile(path) as zf:
        stats["media_parts"] = len([nm for nm in zf.namelist()
                                    if nm.startswith("word/media/")])
    return stats


def parse_args(argv):
    ap = argparse.ArgumentParser(
        description="Build the JoGC (Springer) Word manuscript from a merged markdown file.")
    ap.add_argument("--md", help="input markdown (default: jogc/JGOC_manuscript.md)")
    ap.add_argument("--out", help="output docx (default: jogc/JGOC_manuscript.docx)")
    ap.add_argument("--figdir", help="figure directory (default: this script folder)")
    ap.add_argument("--title", help="paper title")
    ap.add_argument("--authors", help="author line")
    ap.add_argument("--affil", help="affiliation line")
    ap.add_argument("--email", help="corresponding author e-mail")
    ap.add_argument("--orcid", help="ORCID (bare id or full URL)")
    ap.add_argument("--keywords", help="semicolon separated keywords")
    ap.add_argument("--json-out", help="write build statistics to this JSON file")
    ap.add_argument("--no-verify", action="store_true", help="skip the re-open check")
    ap.add_argument("--quiet", action="store_true", help="only report errors")
    return ap.parse_args(argv)


def resolve(ns):
    cfg = {}
    origin = {}
    given = {k: v for k, v in vars(ns).items() if v is not None and k in DEFAULTS}
    for key, default in DEFAULTS.items():
        if key in given:
            cfg[key] = given[key]
            origin[key] = "cli"
            continue
        env_name = ENV.get(key)
        if env_name and os.environ.get(env_name):
            cfg[key] = os.environ[env_name]
            origin[key] = "env"
            continue
        cfg[key] = default
        origin[key] = "default"
    return cfg, origin


def main(argv=None):
    ns = parse_args(argv)
    cfg, origin = resolve(ns)
    md_path = os.path.abspath(cfg["md"])
    out_path = os.path.abspath(cfg["out"])
    cfg["figdir"] = os.path.abspath(cfg["figdir"])

    if not os.path.isfile(md_path):
        print("[jogc] ERROR: input markdown not found: %s" % md_path, file=sys.stderr)
        return 2

    raw = read_text(md_path)
    meta, abstract, kw_section, body = split_front_matter(raw)
    msc_m = re.search(r"\*\*Mathematics Subject Classification \(MSC 2020\):\*\*\s*(.+)", raw)
    cfg["msc"] = msc_m.group(1).strip() if msc_m else ""
    fm = {
        "title": meta.get("title"),
        "authors": meta.get("authors") or meta.get("author"),
        "affil": meta.get("affil") or meta.get("affiliation"),
        "email": meta.get("email"),
        "orcid": meta.get("orcid"),
        "keywords": meta.get("keywords") or kw_section,
    }
    for field, value in fm.items():
        if origin.get(field) == "default" and value:
            cfg[field] = value
            origin[field] = "markdown"

    if not abstract:
        print("[jogc] ERROR: no Abstract section in %s" % md_path, file=sys.stderr)
        return 2

    builder = JoGCBuilder(cfg, abstract, cfg["keywords"], os.path.dirname(md_path))
    builder.render(body)
    # a paragraph that holds nothing but a page break renders as a stray glyph in some
    # viewers; put the break on the first body heading instead
    for p in list(builder.doc.paragraphs):
        if not p.text.strip() and any(
                "w:br" in r._element.xml for r in p.runs) and p.style.name == "Normal":
            p._element.getparent().remove(p._element)
            break
    for p in builder.doc.paragraphs:
        if p.style.name == "Heading 1":
            p.paragraph_format.page_break_before = True
            break
    builder.save(out_path)

    stats = {}
    if not ns.no_verify:
        stats = verify(out_path)

    words = len(abstract.split())
    size_mb = os.path.getsize(out_path) / (1024.0 * 1024.0)
    if not ns.quiet:
        print("[jogc] input md      : %s" % md_path)
        print("[jogc] output docx   : %s (%.1f MB)" % (out_path, size_mb))
        print("[jogc] math backend  : %s" % builder.math["source"])
        print("[jogc] abstract      : %d words (target %d-%d)"
              % (words, ABSTRACT_MIN, ABSTRACT_MAX))
        print("[jogc] built         : tables=%d figures=%d equations=%d references=%d"
              % (builder.n_tables, builder.n_figs, builder.n_eqs, builder.n_refs))
        print("[jogc] headings      : %s" % dict(sorted(builder.headings.items())))
        if stats:
            print("[jogc] reopened docx : paragraphs=%d tables=%d rows=%d inline_shapes=%d media=%d"
                  % (stats["paragraphs"], stats["tables"], stats["table_rows"],
                     stats["inline_shapes"], stats["media_parts"]))
            print("[jogc] heading styles: %s" % stats.get("headings"))
        if builder.missing:
            print("[jogc] WARNING: %d figure(s) not embedded" % len(builder.missing))
            for ref, why in builder.missing:
                print("[jogc]   - %s (%s)" % (ref, why))
        if not ABSTRACT_MIN <= words <= ABSTRACT_MAX:
            print("[jogc] WARNING: abstract outside %d-%d words" % (ABSTRACT_MIN, ABSTRACT_MAX))
        if cfg["orcid"].strip() in ("", "0000-0000-0000-0000"):
            print("[jogc] note: no ORCID supplied — the title page omits the ORCID line (optional field)")

    payload = {"md": md_path, "out": out_path, "stats": stats,
               "abstract_words": words,
               "built": {"tables": builder.n_tables, "figures": builder.n_figs,
                         "equations": builder.n_eqs, "references": builder.n_refs},
               "missing_figures": [list(m) for m in builder.missing]}
    if ns.json_out:
        with open(ns.json_out, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
        if not ns.quiet:
            print("[jogc] stats json    : %s" % os.path.abspath(ns.json_out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
