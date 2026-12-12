#!/usr/bin/env python3
"""Build the reader-facing full draft: 论文全文_v1.md + 论文全文_v1.html.

Mini markdown converter (headings, paragraphs, bold/em/code, GFM tables,
lists, blockquotes, hr, links) tuned for the chapter drafts in this folder.
Figures are appended as an image appendix (figs/fig2..fig19)."""

from __future__ import annotations

import html
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
def _ver():
    try:
        return open(os.path.join(HERE, "VERSION"), encoding="utf-8").read().strip()
    except OSError:
        return "dev"


CHAPTERS = [
    "01_引言_初稿.md", "02_相关工作_初稿.md", "03_系统模型_初稿.md",
    "04_测量研究_初稿.md", "05_设计_初稿.md", "06_实现与测试床_初稿.md",
    "07_评估_初稿.md", "08_物理机验证与容量模型_初稿.md", "09_资源效率_初稿.md",
    "10_讨论与局限_初稿.md", "11_结论_初稿.md",
]
TITLE = "识别、预测、行动：截断需求与相位结构下小型 VPS 的安全容量观测校准"
NOTE = ("本稿为论文初稿（" + _ver() + "，2026-10-13；修订记录见 CHANGELOG.md）。数字为当前已存档数据（BeroHost 测试床 pilot + v2 海量复测批次 + 物理机 "
        "批次 + 两台生产宿主匿名遥测）的统计口径；返工批次（v3knee/v3cen/v3syn：106 轮）与 Phase 2（53 轮）运行中，"
        "完成后将再次刷新样本量与置信区间。")
FIGURES = [
    ("fig1_pipeline.png", "图 1 研究主线：识别 → 预测 → 行动，与最小观测集"),
    ("fig2_knee.png", "图 2 膝点曲线：满载邻居数 vs 服务尾延迟（5 轮）"),
    ("fig3_sync_timeline.png", "图 3 同步突发时间线：每 60 s 准时尖峰"),
    ("fig4_packing.png", "图 4 混合客群打包：相位聚类 vs 随机"),
    ("fig5_censoring.png", "图 5 需求截断：naive vs 节流校正估计（左右面板各 n=7 cycle）"),
    ("fig6_shaping.png", "图 6 塑形对照：配额 / 绑核（隔离臂测至 5 台邻居、其余臂 4 台——不同负载强度的比较）"),
    ("fig7_memory.png", "图 7 内存双闸"),
    ("fig8_disk.png", "图 8 磁盘 io.max"),
    ("fig9_quotapulse.png", "图 9 配额脉冲"),
    ("fig10_synthesis.png", "图 10 三风暴综合验证（4 次）"),
    ("fig11_method.png", "图 11 方法评估：策略消融 + 冷启动"),
    ("fig12_bounds.png", "图 12 需求恢复验证（b2）"),
    ("fig13_joint.png", "图 13 准入＋塑形联合验证（j1）"),
    ("fig14_phys_knee.png", "图 14 物理机多规模膝点：隔离 vs 共享（16 核细扫 4 轮）"),
    ("fig15_phys_sync.png", "图 15 物理机 64 客户：同步 vs 随机（时间线 + 3 轮簇间隔复现）"),
    ("fig16_phys_sell.png", "图 16 物理机售卖容量：客户体验与服务侧"),
    ("fig17_knee_repeat.png", "图 17 膝点 50 轮复测（v2 重建口径）：4 台档逐轮 >20 ms；v3 返工见 图 29"),
    ("fig18_censor_repeat.png", "图 18 Censoring 90 cycle 复测：少报 2×、松绑 90/90 违约"),
    ("fig19_syn_repeat.png", "图 19 三风暴返工 26 轮：25/26 达标、1 轮降级状态违约 25.3 ms（如实报告）"),
    ("fig20_showdown.png", "图 20 在线准入对决：各策略停点 vs 实测安全容量断档（完整 14 局）"),
    ("fig21_density_law.png", "图 21 安全容量近似模型：混合相位验证（φ=0.25/0.50/0.75，3 轮合并）"),
    ("fig22_microperiod.png", "图 22 微周期配额自查更正：2 ms 与 1 s 交付完全相同（原 +35% 为窗口伪影，已撤回）"),
    ("fig23_ksm.png", "图 23 KSM 舰队去重：64 台同镜像共享 21.4 GiB（33.4%），ksmd ≈0.16 核"),
    ("fig24_fpr.png", "图 24 空闲页上报：300 MB 分配回收 303 MB，guest 可见内存不变"),
    ("fig25_zram.png", "图 25 swap 三臂：zram 吸收 176.8 GB 溢出（P99 平）vs disk swapfile 先耗尽中止"),
    ("fig26_ioctl.png", "图 26 租户 4K 随机风暴：~66k IOPS 不触服务（P99 0.74–0.76 ms）"),
    ("fig27_production.png", "图 27 生产负载画像：72% 近闲 / 4268 段短促突发 / 5.76× 超售实锚（170×60 s）"),
    ("fig28_ppc.png", "图 28 相位剖面卷积：iid 卷积全盲（同一预测）vs PPC 随相位变化（2/5 贴边、2/5 保守、1/5 乐观且被在线门禁拒止）"),
    ("fig29_knee_v3.png", "图 29 膝点 v3 返工（五台邻居全程在线）：L2 全净、L3 45/50 越线、L4 100% 坍塌"),
    ("fig30_capacity_risk.png", "图 30 容量—风险曲线（工作负载侧，经验风险口径：逐轮违约频率，n=各档轮数）：安全容量随风险预算单调上升；策略停点均落 ε=0 一侧"),
    ("fig31_light_window.png", "图 31 生产双态锚点：42 h 轻量窗（宿主忙 37.3%、峰 66%）vs 3 h 稠密夜间摘录"),
]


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


def convert(md: str) -> str:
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
            out.append("<h%d>%s</h%d>" % (lvl, inline(m.group(2)), lvl))
            i += 1
            continue
        if s.startswith("|") and i + 1 < n and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            header = [c.strip() for c in rows[0].strip("|").split("|")]
            body = [[c.strip() for c in r.strip("|").split("|")] for r in rows[2:]]
            t = ["<table><thead><tr>"]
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
            out.append("<blockquote>%s</blockquote>" % inline(" ".join(buf)))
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
                r"^(#{1,4}\s|[-*]\s|\d+[.、)]\s|>\s|\||---)", lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        out.append("<p>%s</p>" % inline("".join(buf)))
    return "\n".join(out)


FIG_HOME_RANGES = [
    ((1,), "01_引言_初稿.md"),
    (range(2, 10), "04_测量研究_初稿.md"),
    (range(17, 20), "04_测量研究_初稿.md"),      # 17, 18 in ch4; 19 placed in ch7 below
    ((19, 20, 27), "07_评估_初稿.md"),
    (range(10, 14), "07_评估_初稿.md"),
    ((14, 15, 16, 21, 28, 30), "08_物理机验证与容量模型_初稿.md"),
    (range(22, 27), "09_资源效率_初稿.md"),
    ((29,), "04_测量研究_初稿.md"),
    ((31,), "07_评估_初稿.md"),
]


def fig_home(num: int):
    if num == 19:
        return "07_评估_初稿.md"
    for rng, home in FIG_HOME_RANGES:
        if num in rng:
            return home
    return None


def insert_figures(md: str, figs) -> str:
    blocks = md.split("\n\n")
    for num, cap, ffile in sorted(figs):
        pat = re.compile(r"图\s*%d(?!\d)" % num)
        idx = None
        # pass 1: the section heading that names the figure
        for bi, b in enumerate(blocks):
            if b.lstrip().startswith("#") and pat.search(b):
                idx = bi
                break
        # pass 2: first body block mentioning it (skip chapter-intro quotes)
        if idx is None:
            for bi, b in enumerate(blocks):
                t = b.lstrip()
                if pat.search(b) and not t.startswith("#") and not t.startswith(">"):
                    idx = bi
                    break
        # pass 3: anywhere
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


def chapter_title(md: str) -> str:
    for line in md.splitlines():
        if line.startswith("#"):
            return line.lstrip("#").strip()
    return "（无标题）"


def main():
    all_md = []
    toc = []
    chapter_texts = []
    for fn in CHAPTERS:
        md = open(os.path.join(HERE, fn), encoding="utf-8").read()
        for line in md.splitlines():
            if line.startswith("# "):
                toc.append(re.sub(r"（初稿[^）]*）\s*$", "", line[2:].strip()))
        chapter_texts.append((fn, md.rstrip() + "\n"))

    # inline figures: assign each existing figure to its home chapter and place
    # it right after the first paragraph that references it
    by_home = {}
    for fn, cap in FIGURES:
        m = re.match(r"fig(\d+)", fn)
        if not m:
            continue
        num = int(m.group(1))
        if not os.path.exists(os.path.join(HERE, "figs", fn)):
            continue
        home = fig_home(num)
        if home:
            by_home.setdefault(home, []).append((num, cap, fn))
    for i, (fn, md) in enumerate(chapter_texts):
        if fn in by_home:
            chapter_texts[i] = (fn, insert_figures(md, by_home[fn]))
    all_md = [md for _, md in chapter_texts]

    refs = open(os.path.join(HERE, "references.md"), encoding="utf-8").read()
    appa = open(os.path.join(HERE, "附录A_不可能性证明.md"), encoding="utf-8").read()
    merged = ["# %s\n" % TITLE, "> %s\n" % NOTE, "## 目录\n"]
    merged += ["%d. %s" % (i + 1, t) for i, t in enumerate(toc)]
    merged.append("附录 A")
    merged.append("参考文献")
    merged.append("\n---\n")
    merged += all_md
    merged.append("\n---\n" + appa)
    merged.append("\n---\n" + refs)
    with open(os.path.join(HERE, "论文全文_v1.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(merged))

    body = [convert("\n".join(all_md) + "\n\n---\n\n" + appa + "\n\n---\n\n" + refs), ""]
    doc = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>%s</title><style>
body{max-width:860px;margin:40px auto;padding:0 24px;font:16px/1.9 "Songti SC","Noto Serif SC",serif;color:#222}
h1{font-size:26px;line-height:1.4;border-bottom:2px solid #333;padding-bottom:10px}
h2{font-size:21px;margin-top:2em;color:#123a63}h3{font-size:18px;color:#1a4a7a}h4{font-size:16px}
table{border-collapse:collapse;width:100%%;margin:14px 0;font-size:14px}
th,td{border:1px solid #bbb;padding:6px 9px;text-align:left}th{background:#f0f4f8}
code{background:#f4f4f4;padding:1px 5px;border-radius:3px;font-family:ui-monospace,Menlo,monospace;font-size:14px}
blockquote{border-left:4px solid #8899aa;background:#f7f9fb;margin:12px 0;padding:8px 14px;color:#445}
figure{margin:26px 0;text-align:center}figure img{max-width:100%%;border:1px solid #ddd;border-radius:4px}
figcaption{color:#556;font-size:14px;margin-top:8px}
.note{background:#fff8e6;border:1px solid #e5c96b;padding:10px 14px;border-radius:6px}
@media print{body{max-width:100%%}}
</style></head><body>
<h1>%s</h1><p class="note">%s</p>
%s
%s
</body></html>""" % (TITLE, TITLE, NOTE, body[0], body[1])
    with open(os.path.join(HERE, "论文全文_v1.html"), "w", encoding="utf-8") as fh:
        fh.write(doc)

    # self-contained single-file copy (figures embedded as base64)
    import base64

    def _embed(m):
        fn = m.group(1)
        path = os.path.join(HERE, "figs", fn)
        if os.path.exists(path):
            b64 = base64.b64encode(open(path, "rb").read()).decode()
            return 'src="data:image/png;base64,%s"' % b64
        return m.group(0)

    doc_single = re.sub(r'src="figs/([^"]+)"', _embed, doc)
    with open(os.path.join(HERE, "论文全文_v1_单文件.html"), "w", encoding="utf-8") as fh:
        fh.write(doc_single)
    print("wrote 论文全文_v1.md / .html / _单文件.html")
    print("toc entries:", len(toc))


if __name__ == "__main__":
    main()
