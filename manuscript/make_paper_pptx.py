#!/usr/bin/env python3
"""Paper-as-PPT: render the full manuscript (all chapters + references) into a
readable .pptx deck (论文_PPT版.pptx).

- 16:9; chapter divider slides; section headings become slide titles
- paragraphs / tables / lists flow into slides (~dense, 12pt, for reading)
- figures inserted as their own slides where first referenced
- markdown **bold** and $math$ flattened to readable Unicode; internal TODO
  blocks and 【待核】 notes removed

Run: python3 manuscript/make_paper_pptx.py
"""

from __future__ import annotations

import os
import re

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
FIGS = os.path.join(HERE, "figs")
OUT = os.path.join(HERE, "论文_PPT版.pptx")

ACCENT = RGBColor(0x12, 0x3A, 0x63)
INK = RGBColor(0x1C, 0x1C, 0x1E)
MUTED = RGBColor(0x5A, 0x64, 0x72)
LIGHT = RGBColor(0xF4, 0xF6, 0xF9)
ZH = "Microsoft YaHei"

W, H = Inches(13.333), Inches(7.5)
BODY_CHARS = 1050  # per slide budget

CHAPTERS = [
    "01_引言_初稿.md", "02_相关工作_初稿.md", "03_系统模型_初稿.md",
    "04_测量研究_初稿.md", "05_设计_初稿.md", "06_实现与测试床_初稿.md",
    "07_评估_初稿.md", "08_物理机验证与容量模型_初稿.md", "09_资源效率_初稿.md",
    "10_讨论与局限_初稿.md", "11_结论_初稿.md",
]

FIG_HOME = {
    **{n: "04_测量研究_初稿.md" for n in list(range(2, 10)) + [17, 18]},
    **{n: "07_评估_初稿.md" for n in [10, 11, 12, 13, 19, 20, 27]},
    **{n: "08_物理机验证与容量模型_初稿.md" for n in [14, 15, 16, 21, 28]},
    **{n: "09_资源效率_初稿.md" for n in range(22, 27)},
}

GREEK = {
    "\\varphi": "φ", "\\rho": "ρ", "\\kappa": "κ", "\\theta": "θ", "\\alpha": "α",
    "\\epsilon": "ε", "\\varepsilon": "ε", "\\Delta": "Δ", "\\delta": "δ",
    "\\mu": "μ", "\\lambda": "λ", "\\pi": "π", "\\sigma": "σ", "\\phi": "φ",
    "\\hat d": "d̂", "\\bar d": "d̄", "\\le": "≤", "\\ge": "≥", "\\approx": "≈",
    "\\times": "×", "\\cdot": "·", "\\in": "∈", "\\sum": "Σ", "\\max": "max",
    "\\min": "min", "\\text": "", "\\big/": "/", "\\;": " ", "\\,": " ", "\\ ": " ",
}


def flatten_math(text: str) -> str:
    for k, v in sorted(GREEK.items(), key=lambda x: -len(x[0])):
        text = text.replace(k, v)
    text = re.sub(r"\\[a-zA-Z]+", "", text)
    text = text.replace("$", "")
    text = text.replace("{", "").replace("}", "")
    text = re.sub(r"_\{([^}]*)\}", r"_\1", text)
    text = re.sub(r"\^\{([^}]*)\}", r"^\1", text)
    return text


def clean_inline(text: str) -> str:
    text = flatten_math(text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"\1", text)
    text = text.replace("`", "")
    return text


def strip_notes(lines):
    out, skip = [], False
    for ln in lines:
        if re.match(r"^#+\s*(本稿待办|Draft TODO)", ln.strip()):
            skip = True
            continue
        if skip:
            if ln.startswith("#"):
                skip = False
            else:
                continue
        if ln.strip().startswith("> 写作说明"):
            continue
        out.append(ln)
    return out


def parse_blocks(md: str):
    """Yield ('h1'|'h2'|'h3'|'p'|'table'|'li'|'note', payload)."""
    lines = strip_notes(md.splitlines())
    i, n = 0, len(lines)
    while i < n:
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            lvl = len(m.group(1))
            t = re.sub(r"（初稿[^）]*）\s*$", "", m.group(2)).strip()
            yield ("h%d" % lvl, clean_inline(t))
            i += 1
            continue
        if s in ("---", "***", "___"):
            i += 1
            continue
        if s.startswith("|") and i + 1 < n and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append([clean_inline(c.strip()) for c in lines[i].strip().strip("|").split("|")])
                i += 1
            yield ("table", [rows[0]] + rows[2:])
            continue
        if s.startswith("> "):
            buf = []
            while i < n and lines[i].strip().startswith("> "):
                buf.append(clean_inline(lines[i].strip()[2:]))
                i += 1
            yield ("note", " ".join(buf))
            continue
        if re.match(r"^[-*]\s+", s):
            buf = []
            while i < n and re.match(r"^[-*]\s+", lines[i].strip()):
                buf.append(clean_inline(re.sub(r"^[-*]\s+", "", lines[i].strip())))
                i += 1
            yield ("li", buf)
            continue
        if re.match(r"^\d+[.、)]\s+", s):
            buf = []
            while i < n and re.match(r"^\d+[.、)]\s+", lines[i].strip()):
                buf.append(clean_inline(re.sub(r"^\d+[.、)]\s+", "", lines[i].strip())))
                i += 1
            yield ("li", buf)
            continue
        buf = [s]
        i += 1
        while i < n and lines[i].strip() and not re.match(
                r"^(#{1,4}\s|[-*]\s|\d+[.、)]\s|>\s|\||---)", lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        yield ("p", clean_inline("".join(buf)))


def add_blank(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(1, 0, 0, W, H)
    bg.fill.solid()
    bg.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    bg.line.fill.background()
    return s


def title_bar(slide, text, sub=None):
    bar = slide.shapes.add_shape(1, 0, 0, W, Inches(0.85) if sub else Inches(0.72))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT
    bar.line.fill.background()
    tf = bar.text_frame
    tf.margin_left = Inches(0.45)
    tf.margin_top = Inches(0.06)
    r = tf.paragraphs[0].add_run()
    r.text = text
    r.font.size = Pt(21)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    r.font.name = ZH
    if sub:
        p2 = tf.add_paragraph()
        r2 = p2.add_run()
        r2.text = sub
        r2.font.size = Pt(12)
        r2.font.color.rgb = RGBColor(0xD8, 0xE2, 0xF0)
        r2.font.name = ZH


def set_run(r, text, size, bold=False, color=INK):
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    r.font.name = ZH


def content_slide(prs, title, sub, items, top=Inches(1.0)):
    """items: list of ('p'|'li'|'note', text[, level])"""
    s = add_blank(prs)
    title_bar(s, title, sub)
    tf = s.shapes.add_textbox(Inches(0.55), top, Inches(12.2), H - top - Inches(0.5)).text_frame
    tf.word_wrap = True
    first = True
    for it in items:
        kind, text = it[0], it[1]
        lvl = it[2] if len(it) > 2 else 0
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(4)
        p.line_spacing = 1.08
        if kind == "li":
            p.level = 1 + lvl
            set_run(p.add_run(), "• " + text, 12, color=INK if lvl == 0 else MUTED)
        elif kind == "note":
            set_run(p.add_run(), "〔" + text + "〕", 11, color=MUTED)
        else:
            set_run(p.add_run(), text, 12.5)
    return s


def table_slide(prs, title, sub, rows):
    s = add_blank(prs)
    title_bar(s, title, sub)
    nrows, ncols = len(rows), max(len(r) for r in rows)
    top = Inches(1.05)
    height = min(H - top - Inches(0.4), Inches(0.4) * nrows)
    tshape = s.shapes.add_table(nrows, ncols, Inches(0.55), top, Inches(12.2), height)
    tbl = tshape.table
    for ri, row in enumerate(rows):
        for ci in range(ncols):
            cell = tbl.cell(ri, ci)
            cell.text = row[ci] if ci < len(row) else ""
            for p in cell.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(10 if ri else 10.5)
                    r.font.bold = (ri == 0)
                    r.font.name = ZH
                    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if ri == 0 else INK
            if ri == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = ACCENT
    return s


def figure_slide(prs, img, caption, sub=None):
    s = add_blank(prs)
    title_bar(s, "图", sub)
    path = os.path.join(FIGS, img)
    if not os.path.exists(path):
        return s
    pic = s.shapes.add_picture(path, Inches(1.9), Inches(1.05), width=Inches(9.5))
    cap = s.shapes.add_textbox(Inches(1.0), min(Inches(1.05) + pic.height + Emu(40000), H - Inches(0.75)),
                               Inches(11.3), Inches(0.6)).text_frame
    cap.paragraphs[0].alignment = PP_ALIGN.CENTER
    set_run(cap.paragraphs[0].add_run(), caption, 11, color=MUTED)
    return s


def main():
    # captions from make_reader
    CAPTIONS = {}
    for line in open(os.path.join(HERE, "make_reader.py"), encoding="utf-8"):
        m = re.match(r'\s*\("(fig\d+_[^"]+)",\s*"([^"]+)"\),', line)
        if m:
            CAPTIONS[m.group(1)] = m.group(2)

    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H

    # cover
    s = add_blank(prs)
    bg = s.shapes.add_shape(1, 0, 0, W, H)
    bg.fill.solid()
    bg.fill.fore_color.rgb = LIGHT
    bg.line.fill.background()
    tf = s.shapes.add_textbox(Inches(0.9), Inches(1.5), Inches(11.5), Inches(3.2)).text_frame
    p = tf.paragraphs[0]
    set_run(p.add_run(), "识别、预测、行动：截断需求、相位结构与分域无回归约束下的\nVPS 安全密度最大化", 30, bold=True, color=ACCENT)
    p2 = tf.add_paragraph()
    p2.space_before = Pt(16)
    set_run(p2.add_run(), "Kaixiang Nie · Fujian Chuanzheng Communications College", 16)
    p3 = tf.add_paragraph()
    set_run(p3.add_run(), "论文 PPT 通读版 · 初稿 v0.7.1 · 2026-10-13 · paper-eex.pages.dev", 13, color=MUTED)
    abst = open(os.path.join(HERE, "00_摘要_初稿.md"), encoding="utf-8").read()
    abs_txt = " ".join(clean_inline(re.sub(r"^>\s*", "", x)) for x in
                       [l.strip() for l in abst.splitlines() if l.strip() and not l.startswith("#")])
    tf2 = s.shapes.add_textbox(Inches(0.9), Inches(4.3), Inches(11.5), Inches(2.6)).text_frame
    tf2.word_wrap = True
    set_run(tf2.paragraphs[0].add_run(), abs_txt[:900] + "…", 11.5, color=MUTED)

    # chapters
    inserted = set()
    for fn in CHAPTERS:
        md = open(os.path.join(HERE, fn), encoding="utf-8").read()
        chapter_title, section = None, None
        buf, buf_chars = [], 0
        pending_figs = []

        def flush():
            nonlocal buf, buf_chars
            if buf:
                content_slide(prs, chapter_title or "", section, buf)
                buf, buf_chars = [], 0
            while pending_figs:
                img0 = pending_figs.pop(0)
                figure_slide(prs, img0, CAPTIONS[img0], section)

        for kind, payload in parse_blocks(md):
            if kind == "h1":
                flush()
                chapter_title = payload
                divider = add_blank(prs)
                bar = divider.shapes.add_shape(1, 0, Inches(2.9), W, Inches(1.5))
                bar.fill.solid()
                bar.fill.fore_color.rgb = ACCENT
                bar.line.fill.background()
                btf = bar.text_frame
                btf.margin_left = Inches(0.8)
                set_run(btf.paragraphs[0].add_run(), payload, 30, bold=True,
                        color=RGBColor(0xFF, 0xFF, 0xFF))
                section = None
                continue
            if kind in ("h2", "h3"):
                flush()
                section = payload
                fig = first_fig_in(payload, CAPTIONS, fn, inserted)
                if fig:
                    pending_figs.append(fig)
                continue
            if kind == "table":
                flush()
                table_slide(prs, chapter_title or "", section, payload)
                for row in payload:
                    fig = first_fig_in(" | ".join(row), CAPTIONS, fn, inserted)
                    if fig:
                        pending_figs.append(fig)
                continue
            # text-ish blocks
            if kind == "p" or kind == "note":
                text = payload
            else:
                text = "；".join(payload)
            fig = first_fig_in(text, CAPTIONS, fn, inserted)
            if buf_chars + len(text) > BODY_CHARS:
                flush()
            if kind == "p":
                buf.append(("p", text))
            elif kind == "note":
                if fig:
                    flush()
                    buf.append(("note", text))
                else:
                    buf.append(("note", text))
            else:
                for t in payload:
                    buf.append(("li", t))
            buf_chars += len(text)
            if fig:
                flush()
                figure_slide(prs, fig, CAPTIONS[fig], section)
        flush()
        for num, home in FIG_HOME.items():
            if home == fn and num not in inserted:
                for fname, cap in CAPTIONS.items():
                    if fname.startswith("fig%d_" % num) and os.path.exists(os.path.join(FIGS, fname)):
                        figure_slide(prs, fname, cap, section)
                        inserted.add(num)
                        break

    # references
    refs = open(os.path.join(HERE, "references.md"), encoding="utf-8").read()
    refs = re.sub(r"【待核[^】]*】", "（投稿前核对）", refs)
    items, chars = [], 0
    for kind, payload in parse_blocks(refs):
        if kind == "h1":
            continue
        if kind == "h2":
            continue
        text = payload if kind == "p" else "；".join(payload)
        if chars + len(text) > BODY_CHARS:
            content_slide(prs, "参考文献", None, items)
            items, chars = [], 0
        items.append(("p", text))
        chars += len(text)
    if items:
        content_slide(prs, "参考文献", None, items)

    prs.save(OUT)
    n = len(prs.slides._sldIdLst)
    print("wrote %s (%d slides)" % (OUT, n))


def first_fig_in(text: str, captions, chapter_fn: str, inserted: set):
    for m in re.finditer(r"图\s*(\d+)(?!\d)", text):
        num = int(m.group(1))
        if num in inserted:
            continue
        home = FIG_HOME.get(num)
        if home and home == chapter_fn:
            for fn, cap in captions.items():
                if fn.startswith("fig%d_" % num) and os.path.exists(os.path.join(FIGS, fn)):
                    inserted.add(num)
                    return fn
    return None


if __name__ == "__main__":
    main()
