#!/usr/bin/env python3
"""figures.py -- build the SVG figure set from measured data only."""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgchart import Chart, PALETTE, ecdf  # noqa: E402
from cqstudy import stall_events, load_meta, load_samples  # noqa: E402
from stats import bootstrap_ci  # noqa: E402

BASE_CASES = list("ABCDEFGHI")
CASE_COLOR = {c: PALETTE[i % len(PALETTE)] for i, c in enumerate(BASE_CASES)}


def load_csv(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return list(csv.DictReader(f))


def num(v, d=None):
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def mean(vs):
    vs = [v for v in vs if v is not None]
    return sum(vs) / len(vs) if vs else float("nan")


def sd(vs):
    vs = [v for v in vs if v is not None]
    if len(vs) < 2:
        return 0.0
    m = mean(vs)
    return (sum((v - m) ** 2 for v in vs) / (len(vs) - 1)) ** 0.5


def group_cases(rows):
    out = {}
    for r in rows:
        out.setdefault(r["case"], []).append(r)
    return out


def bar_panel(rows, outpath, title, subtitle, ylabel, key, scale=1.0,
              ylim=None, reflines=()):
    g = group_cases(rows)
    cases = [c for c in BASE_CASES if c in g] + [c for c in sorted(g) if c not in BASE_CASES]
    vals = {c: [num(r.get(key)) for r in g[c]] for c in cases}
    allv = [v for c in cases for v in vals[c] if v is not None]
    if not allv:
        return
    hi = ylim[1] if ylim else max(allv) * 1.15
    lo = ylim[0] if ylim else 0.0
    ch = Chart(title, "配额配置", ylabel, (-0.6, len(cases) - 0.4), (lo, hi),
               xticks=list(range(len(cases))), xticklabels=cases,
               subtitle=subtitle, h=560)
    ch.axes()
    for y in reflines:
        ch.line(ch.l, ch.y(y), ch.l + ch.pw, ch.y(y), "#999", 1.0, dash="5,4")
    bw = ch.pw / max(len(cases), 1) * 0.55
    for i, c in enumerate(cases):
        v = [x * scale for x in vals[c] if x is not None]
        if not v:
            continue
        m, s = mean(v), sd(v)
        cx = ch.x(i)
        ch.rect(cx - bw / 2, ch.y(m), bw, ch.y(lo) - ch.y(m),
                fill=CASE_COLOR.get(c, "#2f6fb3"), opacity=0.82)
        if len(v) > 1:
            ch.line(cx, ch.y(max(v)), cx, ch.y(min(v)), "#333", 1.1)
            for e in (max(v), min(v)):
                ch.line(cx - 6, ch.y(e), cx + 6, ch.y(e), "#333", 1.1)
        for j, vv in enumerate(v):
            jitter = (j - (len(v) - 1) / 2) * 7.0
            ch.circle(cx + jitter, ch.y(vv), 2.6, fill="#111", opacity=0.75)
        ch.text(cx, ch.y(m) - 8, "%.3f" % m if scale == 1.0 else "%.1f" % m,
                11, "middle", "#222")
    ch.save(outpath)


def page001(rows, out):
    bar_panel(rows, out, "图 1  各配额组合的实测 CPU 使用率",
              "每配置 5 轮 × 20 s；柱为均值，竖线为 5 轮极值，黑点为单轮结果",
              "CPU 使用率（线程 CPU 时间 / 墙钟时间）", "util", 1.0, (0, 1.1), (0.5, 1.0))


def page002(rows, out):
    bar_panel(rows, out, "图 2  各配额组合的计算吞吐量",
              "吞吐量 = 完成的计算块数 / 测量窗口墙钟时间（未按 CPU 频率归一化）",
              "吞吐量（百万计算单位/秒）", "work_per_s", 1e-6, None)


def collect_stalls(raw_dir):
    cache = {}
    for d in sorted(os.listdir(raw_dir)):
        rd = os.path.join(raw_dir, d)
        mp = os.path.join(rd, "load.meta")
        if not os.path.isdir(rd) or not os.path.exists(mp):
            continue
        m = load_meta(mp)
        cache.setdefault(m.get("label"), []).extend(stall_events(rd, m))
    return cache


def page003(rows, raw, out):
    st = collect_stalls(raw)
    if not st:
        return
    ch = Chart("图 3  各配置停顿持续时间的经验分布（ECDF）",
               "单次停顿持续时间（ms，对数轴）", "累计比例", (1, 100), (0, 1.02),
               logx=True, subtitle="停顿 = 相邻采样之间线程不在 CPU 上的时间 > 1 ms；每配置 5 轮合并",
               h=580)
    ch.axes()
    for x in (25, 50):
        ch.line(ch.x(x), ch.t, ch.x(x), ch.t + ch.ph, "#bbb", 1.0, dash="4,4")
        ch.text(ch.x(x), ch.t - 6, "%d ms" % x, 11, "middle", "#888")
    items = []
    for c in BASE_CASES:
        evs = st.get(c) or []
        if not evs:
            continue
        xs, ys = ecdf([e["dur_ms"] for e in evs])
        pts = [(ch.x(max(1.0, min(x, 100))), ch.y(y)) for x, y in zip(xs, ys)]
        ch.polyline(pts, CASE_COLOR.get(c, "#333"), 1.8)
        items.append((c, CASE_COLOR.get(c, "#333")))
    ch.legend(items, x=ch.l + ch.pw * 0.52, y=ch.t + ch.ph - 40, cols=4)
    ch.save(out)


def page004(rows, raw, out, cases=("A", "B", "C", "D", "E"), window_ms=300):
    ch = Chart("图 4  连续 CPU 服务时间线（测量开始后的前 300 ms）",
               "测量窗口内的时间（ms）", "配置", (0, window_ms), (0, len(cases)),
               xticks=[0, 50, 100, 150, 200, 250, 300],
               subtitle="蓝：线程在 CPU 上执行；灰：同一时刻线程不在 CPU 上（>1 ms 的停顿）",
               h=520)
    L, R, T, B = ch.l, ch.l + ch.pw, ch.t, ch.t + ch.ph
    ch.line(L, B, R, B, "#333", 1.2)
    ch.line(L, T, L, B, "#333", 1.2)
    for v in (0, 50, 100, 150, 200, 250, 300):
        ch.line(ch.x(v), T, ch.x(v), B, "#efefef", 1.0)
        ch.text(ch.x(v), B + 20, str(v), 12, "middle", "#444")
    ch.text(L + ch.pw / 2, ch.h - 26, "测量窗口内的时间（ms）", 13, "middle", "#222")
    row_h = ch.ph / len(cases)
    per = {}
    for d in sorted(os.listdir(raw)):
        rd = os.path.join(raw, d)
        mp = os.path.join(rd, "load.meta")
        if not os.path.isdir(rd) or not os.path.exists(mp):
            continue
        m = load_meta(mp)
        per.setdefault(m.get("label"), []).append(rd)
    for i, c in enumerate(cases):
        y0 = T + i * row_h + row_h * 0.18
        hh = row_h * 0.64
        ch.text(L - 12, y0 + hh * 0.72, c, 15, "end", "#222", "bold")
        ch.rect(L, y0, R - L, hh, fill="#cfe0f2", stroke="#9bb8d6", sw=0.8)
        runs = per.get(c) or []
        if not runs:
            continue
        rd = runs[0]  # one representative repetition
        for e in stall_events(rd):
            if e["start_ms"] > window_ms:
                break
            x1 = ch.x(max(0.0, e["start_ms"]))
            x2 = ch.x(min(window_ms, e["end_ms"]))
            if x2 > x1:
                ch.rect(x1, y0, x2 - x1, hh, fill="#6b6b6b", opacity=0.9)
    ch.save(out)




def page005(rows, out):
    g = group_cases(rows)
    pts = []
    for c, rs in g.items():
        if not c.startswith("idle"):
            continue
        r = rs[0]
        idle = num(r.get("idle_actual_ms"))
        if idle is None:
            continue
        pts.append((idle, num(r.get("first_stall_ms"), 0.0),
                    num(r.get("stall_max_ms"), 0.0)))
    if not pts:
        return
    pts.sort()
    ch = Chart("图 5  配置 D：测量前空闲时间与恢复后的停顿",
               "测量前的空闲时间（ms，实测值）", "时间（ms）",
               (0, max(210, pts[-1][0] * 1.05)), (0, 60),
               subtitle="蓝：恢复后第一次停顿的起点；红：该轮最大停顿；每档 1 轮、5 s 窗口",
               h=600)
    ch.axes()
    for y in (25, 50):
        ch.line(ch.l, ch.y(y), ch.l + ch.pw, ch.y(y), "#bbb", 1.0, dash="5,4")
        ch.text(ch.l + 6, ch.y(y) - 5, "%d ms" % y, 11, "start", "#888")
    for x, first, mx in pts:
        ch.circle(ch.x(x), ch.y(first), 4.2, fill="#2f6fb3", opacity=0.9)
        ch.circle(ch.x(x), ch.y(mx), 4.2, fill="#d1495b", opacity=0.9)
    ch.polyline([(ch.x(x), ch.y(f)) for x, f, _ in pts], "#2f6fb3", 1.2, opacity=0.5)
    ch.polyline([(ch.x(x), ch.y(m)) for x, _, m in pts], "#d1495b", 1.2, opacity=0.5)
    ch.legend([("首次停顿起点", "#2f6fb3"), ("最大停顿", "#d1495b")], x=ch.l + ch.pw * 0.62, y=ch.t + 16, cols=2)
    ch.save(out)


def page006(rows, out):
    g = {}
    for r in rows:
        g.setdefault(r["case"], []).append(r)
    pts = []
    for c, rs in g.items():
        parts = rs[0].get("child_max", "").split(" ")
        if len(parts) < 2:
            continue
        period = num(parts[1])
        if period is None:
            continue
        pts.append((period / 1000.0,
                    mean([num(r.get("stall_max_ms"), 0.0) for r in rs]),
                    mean([num(r.get("stall_mean_ms"), 0.0) for r in rs])))
    if not pts:
        return
    pts.sort()
    ch = Chart("图 6  子级配额周期与停顿（父级固定 50 ms/100 ms，子级恒为 50%）",
               "子级周期（ms，对数轴）", "时间（ms）", (10, 210), (0, 60), logx=True,
               xticks=[10, 20, 25, 30, 40, 50, 60, 75, 100, 125, 150, 200],
               xticklabels=["10", "20", "25", "30", "40", "50", "60", "75", "100", "125", "150", "200"],
               subtitle="红：最大停顿；绿：平均停顿；每档 3 轮、5 s 窗口；竖直虚线为 25/50/100 ms", h=600)
    ch.axes()
    for x in (25, 50, 100):
        ch.line(ch.x(x), ch.t, ch.x(x), ch.t + ch.ph, "#e2e2e2", 1.0, dash="3,3")
    ch.polyline([(ch.x(p), ch.y(v)) for p, v, _ in pts], "#d1495b", 2.0)
    for p, v, _ in pts:
        ch.circle(ch.x(p), ch.y(v), 3.6, fill="#d1495b")
    ch.polyline([(ch.x(p), ch.y(v)) for p, _, v in pts], "#2a9d8f", 1.8)
    for p, _, v in pts:
        ch.circle(ch.x(p), ch.y(v), 3.2, fill="#2a9d8f")
    ch.legend([("最大停顿", "#d1495b"), ("平均停顿", "#2a9d8f")], cols=2)
    ch.save(out)




def page008(base_rows, hist_rows, ver_rows, model_path, out):
    model = json.load(open(model_path)) if os.path.exists(model_path) else {}
    cats, vals, cols = [], [], []
    for key, label in (("stated_params_run_25ms", "理论·运行25"),
                       ("stated_params_idle_25ms", "理论·空闲25"),
                       ("reanchor_child_aligned", "理论·相位对齐")):
        m = model.get(key)
        if m:
            cats.append(label)
            vals.append(m["max_stall_ms"])
            cols.append("#9aa5b1")
    g = group_cases(base_rows) if base_rows else {}
    if "D" in g:
        cats.append("Linux·连续")
        vals.append(mean([num(r["stall_max_ms"], 0) for r in g["D"]]))
        cols.append("#2f6fb3")
    vg = group_cases(ver_rows) if ver_rows else {}
    for c, label in (("D_idle000", "Linux·空闲0"), ("D_idle025", "Linux·空闲25"),
                     ("D_idle050", "Linux·空闲50")):
        if c in vg:
            cats.append(label)
            vals.append(mean([num(r["stall_max_ms"], 0) for r in vg[c]]))
            cols.append("#2a9d8f")
    hg = group_cases(hist_rows) if hist_rows else {}
    for c, label in (("idle200", "Linux·空闲200"),):
        if c in hg:
            cats.append(label)
            vals.append(mean([num(r["stall_max_ms"], 0) for r in hg[c]]))
            cols.append("#2a9d8f")
    if not cats:
        return
    ch = Chart("图 8  理论离散模型与 Linux 实测的最大停顿对照",
               "条件", "稳态最大连续停顿（ms）", (-0.6, len(cats) - 0.4), (0, 60),
               xticks=list(range(len(cats))), xticklabels=cats,
               subtitle="灰：按题目参数重建的 1 ms 离散模型（三种相位/初值约定）；蓝：Linux 连续运行 5 轮；绿：Linux 前置空闲（0/25/50 ms 各 20 轮，200 ms 为 1 轮筛选）",
               h=600)
    ch.axes()
    for y in (25, 50):
        ch.line(ch.l, ch.y(y), ch.l + ch.pw, ch.y(y), "#ccc", 1.0, dash="5,4")
    bw = ch.pw / len(cats) * 0.5
    for i, (v, c) in enumerate(zip(vals, cols)):
        ch.rect(ch.x(i) - bw / 2, ch.y(v), bw, ch.y(0) - ch.y(v), fill=c, opacity=0.85)
        ch.text(ch.x(i), ch.y(v) - 6, "%.1f" % v, 12, "middle", "#222")
    ch.save(out)

def page009(rows, out):
    g = group_cases(rows)
    cats = [c for c in ("D_idle000", "D_idle025", "D_idle050", "B_direct") if c in g]
    if not cats:
        cats = sorted(g)
    if not cats:
        return
    allv = [num(r["stall_max_ms"], 0) for c in cats for r in g[c]]
    ch = Chart("图 9  复核批次：最大停顿的 20 轮独立重复",
               "条件", "最大停顿（ms）", (-0.6, len(cats) - 0.4),
               (0, max(allv) * 1.15 if allv else 60),
               xticks=list(range(len(cats))), xticklabels=cats,
               subtitle="每条件 20 轮、5 s 窗口、随机顺序；横线为均值，误差条为 bootstrap 95% 置信区间",
               h=600)
    ch.axes()
    for i, c in enumerate(cats):
        v = [num(r["stall_max_ms"], 0) for r in g[c]]
        m = mean(v)
        lo, hi = bootstrap_ci(v)
        ch.line(ch.x(i), ch.y(lo), ch.x(i), ch.y(hi), "#333", 2.0)
        ch.line(ch.x(i) - 9, ch.y(lo), ch.x(i) + 9, ch.y(lo), "#333", 1.2)
        ch.line(ch.x(i) - 9, ch.y(hi), ch.x(i) + 9, ch.y(hi), "#333", 1.2)
        ch.line(ch.x(i) - 18, ch.y(m), ch.x(i) + 18, ch.y(m), "#d1495b", 2.4)
        for j, vv in enumerate(v):
            ch.circle(ch.x(i) + ((j * 37) % 40 - 20) * 0.45, ch.y(vv), 2.8,
                      fill="#2f6fb3", opacity=0.55)
    ch.save(out)


def page010(base_rows, out):
    g = group_cases(base_rows)
    cats = [c for c in BASE_CASES if c in g]
    if not cats:
        return
    ch = Chart("图 10  每轮“首次停顿起点”的分布：补充相位并不由启动时刻决定",
               "配额配置", "测量窗口内第一次停顿的起点（ms）", (-0.6, len(cats) - 0.4), (0, 50),
               xticks=list(range(len(cats))), xticklabels=cats,
               subtitle="同一配置 5 轮、相同 warmup 3000 ms：D 的起点散布 0.3–31 ms、I 为 9–24 ms，配置内部即可变；说明相位不可由启动时刻推定",
               h=600)
    ch.axes()
    for i, c in enumerate(cats):
        vs = [num(r.get("first_stall_ms"), None) for r in g[c]]
        vs = [v for v in vs if v is not None]
        for j, v in enumerate(vs):
            ch.circle(ch.x(i) + (j - (len(vs) - 1) / 2) * 9, ch.y(v), 3.4,
                      fill=CASE_COLOR.get(c, "#333"), opacity=0.85)
    ch.save(out)




def heat_colour(t):
    t = max(0.0, min(1.0, t))
    # blue (low) -> pale -> red (high)
    if t < 0.5:
        u = t / 0.5
        r = int(232 + (255 - 232) * u)
        g = int(240 + (247 - 240) * u)
        b = int(251 + (236 - 251) * u)
    else:
        u = (t - 0.5) / 0.5
        r = int(255 + (176 - 255) * u)
        g = int(247 + (42 - 247) * u)
        b = int(236 + (55 - 236) * u)
    return "#%02x%02x%02x" % (r, g, b)


def page007(rows, out):
    g = {}
    for r in rows:
        g.setdefault(r["case"], []).append(r)
    metrics = [("util", "使用率", 1.0), ("gap_p50_us", "P50 µs", 1.0),
               ("gap_p99_us", "P99 µs", 1.0), ("gap_p999_us", "P99.9 µs", 1.0),
               ("stall_max_ms", "最大停顿 ms", 1.0), ("stall_episodes", "停顿/5s", 1.0)]
    data = []
    for c, rs in g.items():
        parts = rs[0].get("child_max", "").split(" ")
        if len(parts) < 2:
            continue
        per = num(parts[1]);
        if not per:
            continue
        row = [per / 1000.0]
        for key, _, _ in metrics:
            row.append(mean([num(r.get(key), 0.0) for r in rs]))
        data.append(row)
    if not data:
        return
    data.sort()
    ncol = len(metrics)
    norm = []
    for j in range(ncol):
        vals = [d[j + 1] for d in data]
        lo, hi = min(vals), max(vals)
        norm.append((lo, hi))
    # utilisation differs only by measurement noise: use a fixed +-0.005 band
    norm[0] = (0.495, 0.505)
    w, h = 1000, 720
    left, top = 140, 110
    cw = (w - left - 40) / ncol
    chh = (h - top - 70) / len(data)
    parts = ['<rect width="100%%" height="100%%" fill="#ffffff"/>']
    parts.append('<text x="24" y="34" font-size="19" font-weight="bold" fill="#111" font-family="PingFang SC, DejaVu Sans, sans-serif">图 7  子级周期组合的指标热力图（父级固定 50 ms/100 ms）</text>')
    parts.append('<text x="24" y="56" font-size="12.5" fill="#555" font-family="PingFang SC, DejaVu Sans, sans-serif">每个格子是该周期 3 轮的平均值，颜色按列归一化（蓝低红高）</text>')
    for j, (_, label, _) in enumerate(metrics):
        parts.append('<text x="%.1f" y="%.1f" font-size="12" fill="#333" text-anchor="middle" font-family="PingFang SC, DejaVu Sans, sans-serif">%s</text>'
                     % (left + cw * (j + 0.5), top - 14, label))
    for i, d in enumerate(data):
        y = top + i * chh
        parts.append('<text x="%.1f" y="%.1f" font-size="12" fill="#333" text-anchor="end" font-family="PingFang SC, DejaVu Sans, sans-serif">%g ms</text>'
                     % (left - 10, y + chh * 0.62, d[0]))
        for j in range(ncol):
            lo, hi = norm[j]
            v = d[j + 1]
            t = (v - lo) / (hi - lo) if hi > lo else 0.5
            parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" stroke="#ffffff" stroke-width="1"/>'
                         % (left + cw * j, y, cw, chh, heat_colour(t)))
            txt = "%.3f" % v if j == 0 else ("%.0f" % v if v >= 10 else "%.1f" % v)
            parts.append('<text x="%.1f" y="%.1f" font-size="10.5" fill="#222" text-anchor="middle" font-family="PingFang SC, DejaVu Sans, sans-serif">%s</text>'
                         % (left + cw * (j + 0.5), y + chh * 0.62, txt))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (w, h, w, h))
    svg += "".join(parts) + "</svg>\n"
    open(out, "w").write(svg)




def page011(entries, out, window_ms=1000):
    entries = [(lbl, d) for lbl, d in entries if os.path.exists(os.path.join(d, "load.meta"))]
    if not entries:
        return
    n = len(entries)
    ch = Chart("图 11  配置 D 的四种稳定停顿轨道（同一配置、同一 50% 使用率）",
               "测量窗口内的时间（ms）", "", (0, window_ms), (0, n * 1.0),
               xticks=[0, 200, 400, 600, 800, 1000],
               subtitle="每行是一轮独立实验；浅蓝=线程在 CPU 上，深灰=停顿；行首括号内为该轮最大停顿",
               h=620, legend=False, yticks=[])
    ch.axes()
    L, R, T = ch.l, ch.l + ch.pw, ch.t
    row_h = ch.ph / n
    for i, (label, rd) in enumerate(entries):
        m = load_meta(os.path.join(rd, "load.meta"))
        ev = stall_events(rd, m)
        mx = max([e["dur_ms"] for e in ev], default=0.0)
        y_top = T + i * row_h + 20
        hh = row_h - 30
        ch.text(L, y_top - 6, "%s（最大停顿 %.0f ms）" % (label, mx), 12, "start", "#333")
        ch.rect(L, y_top, R - L, hh, fill="#cfe0f2", stroke="#9bb8d6", sw=0.8)
        for e in ev:
            if e["start_ms"] > window_ms:
                break
            x1 = ch.x(max(0.0, e["start_ms"]))
            x2 = ch.x(min(window_ms, e["end_ms"]))
            if x2 > x1:
                ch.rect(x1, y_top, max(x2 - x1, 1.2), hh, fill="#5b5b5b", opacity=0.92)
    ch.save(out)

def main():
    proc = sys.argv[1] if len(sys.argv) > 1 else "data/processed"
    raw = sys.argv[2] if len(sys.argv) > 2 else "data/raw/base_b1"
    figs = sys.argv[3] if len(sys.argv) > 3 else "figures"
    os.makedirs(figs, exist_ok=True)
    base = load_csv(os.path.join(proc, "base_b1_metrics.csv"))
    hist = load_csv(os.path.join(proc, "phase4_h1_metrics.csv"))
    cyc = load_csv(os.path.join(proc, "phase5_c1_metrics.csv"))
    ver = load_csv(os.path.join(proc, "phase6_verify_metrics.csv"))
    model = os.path.join(proc, "model_results.json")
    if base:
        page001(base, os.path.join(figs, "Page001.svg"))
        page002(base, os.path.join(figs, "Page002.svg"))
        if os.path.isdir(raw):
            page003(base, raw, os.path.join(figs, "Page003.svg"))
            page004(base, raw, os.path.join(figs, "Page004.svg"))
        page010(base, os.path.join(figs, "Page010.svg"))
    if hist:
        page005(hist, os.path.join(figs, "Page005.svg"))
        page011([("连续运行 · 25 ms 轨道", os.path.join(raw, "r0002")),
                 ("前置空闲 25 ms · 9/15/25 ms 轨道", "data/raw/phase4_h1/r0002"),
                 ("前置空闲 200 ms · 13/36 ms 轨道", "data/raw/phase4_h1/r0006"),
                 ("连续运行 · 6/44 ms 轨道", "data/raw/phase4_h1/r0012")],
                os.path.join(figs, "Page011.svg"))
    if cyc:
        page006(cyc, os.path.join(figs, "Page006.svg"))
        page007(cyc, os.path.join(figs, "Page007.svg"))
    if base or hist:
        page008(base, hist, ver, model, os.path.join(figs, "Page008.svg"))
    if ver:
        page009(ver, os.path.join(figs, "Page009.svg"))
    print("figures written to", figs)


if __name__ == "__main__":
    main()