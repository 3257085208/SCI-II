#!/usr/bin/env python3
"""Build the academic-style paper site for GitHub / Cloudflare Pages.

Outputs (into the repo working tree):
  index.html      — full paper: title page, abstract, TOC, chapters, inline figures
  changelog.html  — rendered CHANGELOG
  report.html     — the slide-style progress report (copied)
  figs/*.png      — referenced figures

Paper styling: LaTeX-like serif typesetting, justified CJK text, numbered
captions, booktabs tables, MathJax for $...$ / $$...$$.

Usage: python3 manuscript/make_site.py /path/to/repo
"""

from __future__ import annotations

import html
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

TITLE = "识别、预测、行动：截断需求与相位结构下小型 VPS 的安全容量观测校准"
def _ver():
    try:
        return open(os.path.join(HERE, "VERSION"), encoding="utf-8").read().strip()
    except OSError:
        return "dev"


VERSION = _ver()
SUBTITLE = "研究论文 · 初稿 %s" % VERSION
AUTHORS = "Kaixiang Nie"
AFFIL = "Fujian Chuanzheng Communications College"
DATE = "2026-10-13"
REPO = "https://github.com/3257085208/Paper"

CHAPTERS = [
    "01_引言_初稿.md", "02_相关工作_初稿.md", "03_系统模型_初稿.md",
    "04_测量研究_初稿.md", "05_设计_初稿.md", "06_实现与测试床_初稿.md",
    "07_评估_初稿.md", "08_物理机验证与容量模型_初稿.md", "09_资源效率_初稿.md",
    "10_讨论与局限_初稿.md", "11_结论_初稿.md",
]

FIG_HOME = {
    **{1: "01_引言_初稿.md"},
    **{n: "04_测量研究_初稿.md" for n in list(range(2, 10)) + [17, 18, 29]},
    **{n: "07_评估_初稿.md" for n in [10, 11, 12, 13, 19, 20, 27, 31]},
    **{n: "08_物理机验证与容量模型_初稿.md" for n in [14, 15, 16, 21, 28, 30]},
    **{n: "09_资源效率_初稿.md" for n in range(22, 27)},
}

EN_CAPTIONS = {
    "fig1_pipeline.png": "Figure 1 Study pipeline: Identify -> Predict -> Actuate with the minimal observation set",
    "fig2_knee.png": "Figure 2 Knee curve: service latency vs pegged co-tenants (nested bed)",
    "fig3_sync_timeline.png": "Figure 3 Synchronized burst timeline",
    "fig4_packing.png": "Figure 4 Phase-clustering experiment",
    "fig5_censoring.png": "Figure 5 Censoring: usage panel vs true demand (both panels n=7 cycles)",
    "fig6_shaping.png": "Figure 6 CPU quota vs the safe knee (isolated arm tested to 5 neighbors, others 4 - a different-load-intensity comparison)",
    "fig7_memory.png": "Figure 7 Memory double gate",
    "fig8_disk.png": "Figure 8 Block-IO cap (io.max)",
    "fig9_quotapulse.png": "Figure 9 Quota pulse: service P99",
    "fig10_synthesis.png": "Figure 10 Combined-stress validation (4 runs)",
    "fig11_method.png": "Figure 11 Method evaluation: policy ablation and cold start",
    "fig12_bounds.png": "Figure 12 Demand-recovery validation (b2)",
    "fig13_joint.png": "Figure 13 Joint admission + shaping validation (j1)",
    "fig14_phys_knee.png": "Figure 14 Physical host multi-scale knee: isolation vs shared (4 rounds)",
    "fig15_phys_sync.png": "Figure 15 64-tenant fleet: synchronized vs random (timeline + 3-round repeat)",
    "fig16_phys_sell.png": "Figure 16 Sell capacity on the physical host: customer experience and service side",
    "fig17_knee_repeat.png": "Figure 17 50-round knee repeat (v2 reconstruction); v3 rework in Figure 29",
    "fig18_censor_repeat.png": "Figure 18 Censoring 90-cycle repeat: 2x under-report, 90/90 release violations",
    "fig19_syn_repeat.png": "Figure 19 Combined-stress rework, 26 rounds: 25/26 pass, one degraded round at 25.3 ms",
    "fig20_showdown.png": "Figure 20 Online admission comparison: policy stops vs measured capacity brackets (14 rounds)",
    "fig21_density_law.png": "Figure 21 Safe-capacity approximation: mixed-phase validation (3 rounds)",
    "fig22_microperiod.png": "Figure 22 Micro-period self-audit: 2 ms and 1 s deliver identically (+35% withdrawn)",
    "fig23_ksm.png": "Figure 23 KSM fleet dedup: 21.4 GiB shared (33.4%), ksmd ~0.16 core",
    "fig24_fpr.png": "Figure 24 Free-page reporting: 300 MB allocated, 303 MB reclaimed, guest memory unchanged",
    "fig25_zram.png": "Figure 25 Swap arms: zram absorbs 176.8 GB (P99 flat) vs the disk swapfile exhausting",
    "fig26_ioctl.png": "Figure 26 Tenant 4K random storm: ~66k IOPS, service untouched (P99 0.74-0.76 ms)",
    "fig27_production.png": "Figure 27 Production portrait: 72% near-idle, 4268 short bursts, 5.76x oversubscription anchor",
    "fig28_ppc.png": "Figure 28 Phase-Profile Convolution: iid blind vs PPC varying with phase structure",
    "fig29_knee_v3.png": "Figure 29 Knee v3 rework (all neighbors online): L2 clean, L3 45/50, L4 100% collapse",
    "fig30_capacity_risk.png": "Figure 30 Capacity-risk curves (workload side; empirical risk: per-round violation frequency, n = rounds per level)",
    "fig31_light_window.png": "Figure 31 Production two-state anchor: 42-h light window vs the 3-h night excerpt",
}

CAPTIONS = {}
for line in open(os.path.join(HERE, "make_reader.py"), encoding="utf-8"):
    m = re.match(r'\s*\("(fig\d+_[^"]+)",\s*"([^"]+)"\),', line)
    if m:
        CAPTIONS[m.group(1)] = m.group(2)


def inline(text: str) -> str:
    text = html.escape(text, quote=False)
    codes = []

    def stash(m):
        codes.append(m.group(1))
        return "\x00%d\x00" % (len(codes) - 1)

    text = re.sub(r"`([^`]+)`", stash, text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    for i, c in enumerate(codes):
        text = text.replace("\x00%d\x00" % i, "<code>%s</code>" % html.escape(c, quote=False))
    return text


def slug(text: str) -> str:
    return "s-" + re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]+", "-", text).strip("-")[:40]


def convert(md: str, first_h1_as_section: bool = True) -> str:
    out, i = [], 0
    lines = md.splitlines()
    n = len(lines)
    while i < n:
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1
            continue
        if s in ("---", "***", "___"):
            out.append("<hr>")
            i += 1
            continue
        if s.startswith("```"):
            code_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            out.append("<pre><code>%s</code></pre>" % html.escape("\n".join(code_lines)))
            continue
        m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", s)
        if m:
            cap, src = m.group(1), m.group(2)
            out.append('<figure><img src="%s" alt="%s"><figcaption>%s</figcaption></figure>'
                       % (src, html.escape(cap, quote=True), inline(cap)))
            i += 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            lvl = len(m.group(1))
            txt = re.sub(r"（初稿[^）]*）\s*$", "", m.group(2)).strip()
            aid = slug(txt)
            out.append('<h%d id="%s">%s</h%d>' % (lvl, aid, inline(txt), lvl))
            i += 1
            continue
        if s.startswith("|") and i + 1 < n and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            header = [c.strip() for c in rows[0].strip("|").split("|")]
            body = [[c.strip() for c in r.strip("|").split("|")] for r in rows[2:]]
            t = ['<table><thead><tr>']
            t += ["<th>%s</th>" % inline(c) for c in header]
            t.append("</tr></thead><tbody>")
            for r in body:
                t.append("<tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>")
            t.append("</tbody></table>")
            out.append("".join(t))
            continue
        if s.startswith("> "):
            buf = []
            while i < n and lines[i].strip().startswith("> "):
                buf.append(lines[i].strip()[2:])
                i += 1
            out.append('<blockquote>%s</blockquote>' % inline(" ".join(buf)))
            continue
        if re.match(r"^[-*]\s+", s):
            buf = []
            while i < n and re.match(r"^[-*]\s+", lines[i].strip()):
                buf.append(re.sub(r"^[-*]\s+", "", lines[i].strip()))
                i += 1
            out.append("<ul>" + "".join("<li>%s</li>" % inline(b) for b in buf) + "</ul>")
            continue
        if re.match(r"^\d+[.、)]\s+", s):
            buf = []
            while i < n and re.match(r"^\d+[.、)]\s+", lines[i].strip()):
                buf.append(re.sub(r"^\d+[.、)]\s+", "", lines[i].strip()))
                i += 1
            out.append("<ol>" + "".join("<li>%s</li>" % inline(b) for b in buf) + "</ol>")
            continue
        buf = [s]
        i += 1
        while i < n and lines[i].strip() and not re.match(
                r"^(#{1,4}\s|[-*]\s|\d+[.、)]\s|>\s|\||---|!\[)", lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        def _smart_join(parts):
            r = parts[0]
            for nxt in parts[1:]:
                if r and nxt and re.search(r"[A-Za-z0-9,;:.\\)\]]$", r) and re.match(r"[A-Za-z0-9(\[]", nxt):
                    r += " " + nxt
                else:
                    r += nxt
            return r
        out.append("<p>%s</p>" % inline(_smart_join(buf)))
    return "\n".join(out)


CSS = """
:root { --ink:#1a1a1c; --muted:#5a6472; --rule:#d8dde5; --link:#1d4e89; --accent:#123a63; }
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0; color: var(--ink);
  font: 17px/1.9 "Source Serif Pro", Georgia, "Songti SC", "Noto Serif SC", "Source Han Serif SC", serif;
  background: #fbfbfa;
}
.page { max-width: 860px; margin: 0 auto; padding: 48px 28px 96px; }
header.paper { text-align: center; margin-bottom: 8px; }
header.paper h1.title { font-size: 30px; line-height: 1.45; margin: 0 0 10px; color: var(--accent); }
header.paper .subtitle { color: var(--muted); font-size: 16px; margin-bottom: 6px; }
header.paper .authors { font-size: 16.5px; margin: 10px 0 2px; }
header.paper .affil { color: var(--muted); font-size: 14.5px; margin-bottom: 6px; }
header.paper .meta { color: var(--muted); font-size: 13.5px; }
.abstract { border-top: 2.5px solid var(--accent); border-bottom: 1px solid var(--rule);
  padding: 16px 4px; margin: 26px 0 10px; }
.abstract h2 { font-size: 17px; letter-spacing: .35em; text-align: center; color: var(--accent);
  margin: 2px 0 12px; }
.abstract p, .abstract li { font-size: 15.5px; line-height: 1.85; text-align: justify; }
.kw { color: var(--muted); font-size: 14px; margin-top: 10px; }
nav.toc { background: #f4f6f9; border: 1px solid var(--rule); border-radius: 8px;
  padding: 14px 20px; margin: 22px 0 30px; font-size: 14.5px; }
nav.toc h2 { font-size: 15px; margin: 0 0 8px; color: var(--accent); letter-spacing: .2em; }
nav.toc ol { margin: 0; padding-left: 22px; column-gap: 28px; }
nav.toc a { color: var(--link); text-decoration: none; }
main { text-align: justify; }
h1, h2, h3, h4 { font-family: "Source Serif Pro", Georgia, "Songti SC", serif; line-height: 1.45;
  color: var(--accent); }
main > h1 { font-size: 24px; border-bottom: 1.5px solid var(--accent); padding-bottom: 7px;
  margin: 54px 0 16px; }
h2 { font-size: 20px; margin: 34px 0 10px; }
h3 { font-size: 17.5px; margin: 26px 0 8px; }
h4 { font-size: 16.5px; margin: 20px 0 6px; }
p { margin: 10px 0; }
a { color: var(--link); }
code { font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace; font-size: 86%;
  background: #f1f3f6; padding: 1px 5px; border-radius: 4px; }
blockquote { border-left: 3px solid #9db2cc; background: #f6f8fb; color: #414b58;
  margin: 14px 0; padding: 9px 16px; font-size: 15.5px; text-align: left; }
figure { margin: 26px 0; text-align: center; }
figure img { max-width: 100%; border: 1px solid var(--rule); border-radius: 5px; background: #fff; }
figcaption { color: var(--muted); font-size: 14px; margin-top: 8px; line-height: 1.6; }
table { border-collapse: collapse; width: 100%; margin: 16px 0; font-size: 14.5px; }
th, td { padding: 6px 10px; text-align: left; vertical-align: top; }
thead th { border-top: 2px solid var(--ink); border-bottom: 1px solid var(--ink); }
tbody tr:last-child td { border-bottom: 2px solid var(--ink); }
tbody td { border-bottom: 1px solid #e8ebf0; }
hr { border: none; border-top: 1px solid var(--rule); margin: 34px 0; }
footer.site { margin-top: 60px; border-top: 1px solid var(--rule); padding-top: 14px;
  color: var(--muted); font-size: 13.5px; text-align: center; }
@media (max-width: 720px) { .page { padding: 26px 16px 60px; } header.paper h1.title { font-size: 23px; } }
@media print { body { background: #fff; } .page { max-width: 100%; } nav.toc { display: none; } }
"""

MATHJAX = """
<script>
window.MathJax = {
  tex: { inlineMath: [['$','$']], displayMath: [['$$','$$']], processEscapes: true },
  options: { skipHtmlTags: ['script','noscript','style','textarea','pre','code'] }
};
</script>
<script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>
"""


def page(title, abstract_html, toc_html, body_html, footer_extra="", lang="zh", nav_extra="") -> str:
    affil_html = ('<div class="affil">%s</div>' % html.escape(AFFIL)) if AFFIL else ""
    if lang == "zh":
        labels = dict(cl="修订记录", rep="汇报版", reppt="汇报 PPT", paperppt="论文 PPT 通读版",
                      snap="数据快照", foot="本文为持续修订的公开草稿；数字口径与异常记录见《修订记录》。",
                      h1=TITLE, sub=SUBTITLE)
    else:
        labels = dict(cl="Changelog", rep="Slides", reppt="Slides PPT", paperppt="Paper PPT (full read)",
                      snap="data snapshot", foot="A continuously revised public draft; numeric conventions and anomaly records are in the Changelog.",
                      h1="Identify, Predict, Actuate: Observation-Calibrated Safe Capacity for Small VPS Hosts under Censored Demand and Phase Structure",
                      sub="Research paper · draft %s" % VERSION)
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>{CSS}</style>{MATHJAX}</head><body>
<div class="page">
<header class="paper">
<h1 class="title">{html.escape(labels["h1"])}</h1>
<div class="subtitle">{html.escape(labels["sub"])}</div>
<div class="authors">{html.escape(AUTHORS)}</div>
{affil_html}
<div class="meta">{DATE} · <a href="{REPO}">GitHub</a> · {nav_extra} <a href="changelog.html">{labels["cl"]}</a> · <a href="report.html">{labels["rep"]}</a> · <a href="report.pptx">{labels["reppt"]}</a> · <a href="paper.pptx">{labels["paperppt"]}</a> · {labels["snap"]} {VERSION}</div>
</header>
{abstract_html}
{toc_html}
<main>
{body_html}
</main>
<footer class="site">{footer_extra}{labels["foot"]}</footer>
</div>
</body></html>"""


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "site")
    os.makedirs(os.path.join(outdir, "figs"), exist_ok=True)

    # chapters with inline figures
    by_home = {}
    for fn, cap in CAPTIONS.items():
        m = re.match(r"fig(\d+)", fn)
        if not m:
            continue
        src = os.path.join(HERE, "figs", fn)
        if not os.path.exists(src):
            continue
        num = int(m.group(1))
        home = FIG_HOME.get(num)
        if home:
            by_home.setdefault(home, []).append((num, cap, fn))
            shutil.copy(src, os.path.join(outdir, "figs", fn))

    def insert_figs(md, figs):
        blocks = md.split("\n\n")
        for num, cap, ffile in sorted(figs):
            pat = re.compile(r"图\s*%d(?!\d)" % num)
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

    toc, body = [], []
    for fn in CHAPTERS:
        md = open(os.path.join(HERE, fn), encoding="utf-8").read()
        if fn in by_home:
            md = insert_figs(md, by_home[fn])
        h1 = next(l for l in md.splitlines() if l.startswith("# "))
        t = re.sub(r"（初稿[^）]*）\s*$", "", h1[2:].strip())
        toc.append((slug(t), t))
        body.append(convert(md))
    refs = open(os.path.join(HERE, "references.md"), encoding="utf-8").read()
    appa = open(os.path.join(HERE, "附录A_不可能性证明.md"), encoding="utf-8").read()
    toc.append((slug("附录 A"), "附录 A 不可能性证明"))
    toc.append((slug("参考文献"), "参考文献"))

    toc_html = ('<nav class="toc"><h2>目 录</h2><ol>'
                + "".join('<li><a href="#%s">%s</a></li>' % (a, html.escape(t)) for a, t in toc)
                + "</ol></nav>")

    abstract_md = open(os.path.join(HERE, "00_摘要_初稿.md"), encoding="utf-8").read()
    abstract_md = re.sub(r"^# 摘要\s*$", "", abstract_md, flags=re.M)
    abstract_html = '<section class="abstract"><h2>摘 要</h2>%s</section>' % convert(abstract_md)

    body.append(convert("\n\n---\n\n" + appa))
    body.append(convert("\n\n---\n\n" + refs))
    with open(os.path.join(outdir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page(TITLE, abstract_html, toc_html, "\n".join(body),
                       nav_extra='<a href="index-en.html">English</a> ·'))

    # ---------- English edition ----------
    en_dir = os.path.join(HERE, "en")
    en_home = {}
    for fn, cap in EN_CAPTIONS.items():
        m = re.match(r"fig(\d+)", fn)
        if not m:
            continue
        num = int(m.group(1))
        home = FIG_HOME.get(num)
        if home:
            en_home.setdefault(home, []).append((num, cap, fn))

    def insert_figs_en(md, figs):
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

    en_chapters = ["01_introduction.md", "02_related_work.md", "03_system_model.md",
                   "04_measurement_study.md", "05_design.md", "06_implementation.md",
                   "07_evaluation.md", "08_physical_host.md", "09_resource_efficiency.md",
                   "10_discussion.md", "11_conclusion.md"]
    en_toc, en_body = [], []
    for fn in en_chapters:
        md = open(os.path.join(en_dir, fn), encoding="utf-8").read()
        zh_fn = next((z for z in CHAPTERS if z.startswith(fn[:2])), None)
        if zh_fn in en_home:
            md = insert_figs_en(md, en_home[zh_fn])
        h1 = next(l for l in md.splitlines() if l.startswith("# "))
        t = h1[2:].strip()
        en_toc.append((slug(t), t))
        en_body.append(convert(md))
    en_toc.append((slug("Appendix A"), "Appendix A - Formal Statements and Executable Checks"))
    en_toc.append((slug("References"), "References"))
    en_toc_html = ('<nav class="toc"><h2>Contents</h2><ol>'
                   + "".join('<li><a href="#%s">%s</a></li>' % (a, html.escape(t)) for a, t in en_toc)
                   + "</ol></nav>")
    en_abs = open(os.path.join(en_dir, "00_title_abstract.md"), encoding="utf-8").read()
    if "## Abstract" in en_abs:
        en_abs = en_abs.split("## Abstract", 1)[1]
    en_abs_html = '<section class="abstract"><h2>Abstract</h2>%s</section>' % convert(en_abs)
    en_appa = open(os.path.join(en_dir, "appendix_a.md"), encoding="utf-8").read()
    en_refs = open(os.path.join(HERE, "references.md"), encoding="utf-8").read()
    en_refs = re.sub(r"^# .*$", "# References", en_refs, count=1, flags=re.M)
    en_refs = re.sub(r"^> .*$", "", en_refs, flags=re.M)
    en_body.append(convert("\n\n---\n\n" + en_appa))
    en_body.append(convert("\n\n---\n\n" + en_refs))
    with open(os.path.join(outdir, "index-en.html"), "w", encoding="utf-8") as fh:
        fh.write(page("Identify, Predict, Actuate", en_abs_html, en_toc_html, "\n".join(en_body),
                      lang="en", nav_extra='<a href="index.html">中文</a> ·'))

    # changelog
    cl = open(os.path.join(HERE, "CHANGELOG.md"), encoding="utf-8").read()
    cl_html = page("修订记录", "", "", convert(re.sub(r"^# .*$", "", cl, flags=re.M)))
    with open(os.path.join(outdir, "changelog.html"), "w", encoding="utf-8") as fh:
        fh.write(cl_html)

    # slide-style report (already self-contained)
    rep = os.path.join(HERE, "汇报_初稿.html")
    if os.path.exists(rep):
        shutil.copy(rep, os.path.join(outdir, "report.html"))

    print("site written to", outdir)
    print("figures:", sum(len(v) for v in by_home.values()))


if __name__ == "__main__":
    main()
