#!/usr/bin/env python3
"""Round 16 vector figures (SVG + PDF via figlib). Usage: r16figures.py --data data --results results --out figures"""
import argparse, csv, math, statistics
from pathlib import Path
HERE = Path(__file__).resolve().parent
import sys
sys.path.insert(0, str(HERE))
from figlib import Fig

INK = '#1a1a1a'; BLUE = '#0072B2'; VERM = '#D55E00'; ORANGE = '#E69F00'; GREEN = '#009E73'; GREY = '#8C8C8C'; SKY = '#56B4E9'; DARK = '#333333'
HOSTS = ["LEC-069", "LEC-058"]
ARM_COL = {"H5": GREY, "H100": ORANGE, "Original": VERM, "Sparse": BLUE, "off": GREY, "count": "#999999", "shadow_original": "#E6A47A", "shadow_sparse": "#99D5EF", "live_original": VERM, "live_sparse": BLUE}


def txt(f, x, y, s, size=7.2, **kw):
    kw.setdefault('color', INK)
    f.text(x, y, str(s), size=size, **kw)


def rd(p):
    with open(p) as fh:
        return list(csv.DictReader(fh))


def fig1_forest(data, out):
    rows = [("COMPOSITE", "p99", "Composite p99 (primary)"), ("COMPOSITE", "p999", "Composite p99.9"), ("COMPOSITE", "steady_p99", "Composite steady p99"),
            ("COMPOSITE", "first1s_p99", "Composite first-1s p99"), ("B350", "p99", "B350 p99"), ("B200", "p99", "B200 p99"), ("Closed16", "p99", "Closed16 p99")]
    contrasts = [("Sparse/H100", "(a) Sparse / H100 (primary comparator)"), ("Sparse/H5", "(b) Sparse / fixed H5"), ("Sparse/Original", "(c) Sparse / Original")]
    tab = {}
    for h in HOSTS:
        for r in rd(data / h / "paired_transition.csv"):
            tab[(h, r["contrast"], r["mode"], r["metric"])] = r
    lo_all, hi_all = 9, 0
    for c, _ in contrasts:
        for m, met, _ in rows:
            for h in HOSTS:
                r = tab[(h, c, m, met)]
                lo_all = min(lo_all, float(r["ci95_lo"])); hi_all = max(hi_all, float(r["ci95_hi"]))
    xlo = max(0.3, math.floor(lo_all * 20) / 20.0); xhi = min(2.5, math.ceil(hi_all * 20) / 20.0)
    f = Fig(540, 266)
    txt(f, 14, 15, 'Figure R16-1. Dynamic-transition experiment: paired latency ratios Sparse / baseline by endpoint.', 9.3, weight='bold')
    txt(f, 14, 26, 'Whole-stage p99-type ratios; 14 paired blocks per host; geometric mean, 95% block-bootstrap CI (50,000 resamples); <1 favours Sparse. Composite = equal-weight geometric mean of B350, B200, Closed16.', 6.1, style='italic')
    px = [124.0, 286.0, 448.0]; pw = 82.0
    top = 70.0; step = 17.0
    xf = lambda v, x0: x0 + (math.log(v) - math.log(xlo)) / (math.log(xhi) - math.log(xlo)) * pw
    cand = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.15, 1.3, 1.5, 1.75, 2.0, 2.25]
    ticks = []
    for tv in cand:
        if xlo <= tv <= xhi and (not ticks or math.log(tv) - math.log(ticks[-1]) >= 0.17):
            ticks.append(tv)
    for pi, (cont, title) in enumerate(contrasts):
        x0 = px[pi]
        txt(f, x0, 44, title, 6.8, weight='bold', color=BLUE if pi == 0 else INK)
        for ri, (m, met, lab) in enumerate(rows):
            yc = top + ri * step
            if ri == 0:
                f.rect(x0 - 3, yc - step / 2 + 1.2, pw + 6, step - 2.4, width=0.0, color='#eef4fa', fill='#eef4fa')
            if pi == 0:
                txt(f, x0 - 6, yc + 2.2, lab, 6.6, anchor='end', weight='bold' if ri == 0 or ri >= 4 else 'normal')
            for tv in ticks:
                f.line(xf(tv, x0), yc - step / 2 + 1.5, xf(tv, x0), yc + step / 2 - 1.5, width=0.25, color='#e4e4e4')
            if xlo <= 1.0 <= xhi:
                f.line(xf(1.0, x0), yc - step / 2 + 0.5, xf(1.0, x0), yc + step / 2 - 0.5, width=0.55, color='#777777')
            for hi, col, dy in (("LEC-069", BLUE, -2.3), ("LEC-058", VERM, 2.3)):
                r = tab[(hi, cont, m, met)]
                g = float(r["geo_mean_ratio"]); lo = float(r["ci95_lo"]); hi_ = float(r["ci95_hi"])
                yv = yc + dy
                f.line(xf(lo, x0), yv, xf(hi_, x0), yv, width=0.72, color=col)
                f.line(xf(lo, x0), yv - 1.6, xf(lo, x0), yv + 1.6, width=0.72, color=col)
                f.line(xf(hi_, x0), yv - 1.6, xf(hi_, x0), yv + 1.6, width=0.72, color=col)
                f.circle(xf(g, x0), yv, 1.75, width=0.4, color=col, fill=col)
        ybot = top + 6 * step + step / 2 - 1
        for tv in ticks:
            f.line(xf(tv, x0), ybot, xf(tv, x0), ybot + 2.5, width=0.4, color='#555555')
            txt(f, xf(tv, x0), ybot + 9, ('%g' % tv), 5.9, anchor='middle', color='#444444')
        txt(f, x0 + pw / 2, ybot + 18.5, 'ratio vs baseline (log scale)', 6.2, anchor='middle', style='italic')
    f.circle(150, 212, 2.0, width=0.4, color=BLUE, fill=BLUE); txt(f, 155, 214.5, 'LEC-069 (AMD EPYC, 6.12.107)', 6.5)
    f.circle(306, 212, 2.0, width=0.4, color=VERM, fill=VERM); txt(f, 311, 214.5, 'LEC-058 (Intel Xeon, 6.12.105)', 6.5)
    p69 = tab[("LEC-069", "Sparse/H100", "COMPOSITE", "p99")]; p58 = tab[("LEC-058", "Sparse/H100", "COMPOSITE", "p99")]
    txt(f, 14, 232, 'Primary Sparse/H100 composite p99: LEC-069 %.3f [%.3f, %.3f], exact sign-flip p=%.4f, improved %s/14; LEC-058 %.3f [%.3f, %.3f], p=%.4f, improved %s/14.' % (
        float(p69["geo_mean_ratio"]), float(p69["ci95_lo"]), float(p69["ci95_hi"]), float(p69["signflip_p_two_sided"]), p69["improved_blocks"],
        float(p58["geo_mean_ratio"]), float(p58["ci95_lo"]), float(p58["ci95_hi"]), float(p58["signflip_p_two_sided"]), p58["improved_blocks"]), 6.2, style='italic')
    txt(f, 14, 244, 'Block arm values: geometric mean over stages of each mode (B350/B200 one stage, Closed16 two) then equal-weight geometric mean of the three modes. First-1s and steady p99 are secondary.', 6.1, style='italic')
    txt(f, 14, 256, 'Full tables, per-block ratios and multiplicity notes: data/<host>/paired_transition.csv, reports/03_transition_main_results.md.', 6.1, style='italic')
    f.save(out / 'R16_Fig1_transition_forest')


def fig2_timeline(results, out):
    f = Fig(540, 331)
    txt(f, 14, 15, 'Figure R16-2. Real-time controller target state across four continuous stages (block 0, 400 ms windows).', 9.3, weight='bold')
    txt(f, 14, 26, 'Target setting chosen at each 400 ms window boundary (high = H100, low = H5); shaded bands alternate workloads. All stages are whole multiples of 400 ms; no first-second data are excluded.', 6.2, style='italic')
    for pi, host in enumerate(HOSTS):
        w = [r for r in rd(results / host / "tracks" / "transition" / "windows.csv") if r["block"] == "0" and r["arm"] in ("Original", "Sparse")]
        if not w:
            continue
        stages = []
        for r in w:
            if r["arm"] == "Original":
                key = (int(r["stage"]), r["mode"])
                if not stages or stages[-1][1] != key:
                    stages.append((int(r["win_global"]), key))
        # dedupe stage starts
        seq = []; seen = set()
        for gw, (si, mode) in stages:
            if si not in seen:
                seen.add(si); seq.append((si, mode, gw))
        nwin = 560
        x0, x1 = 47.0, 525.0
        top = 42.0 + pi * 140.0
        xf = lambda gw: x0 + (gw / nwin) * (x1 - x0)
        bands = ["#f4f4f4" if i % 2 == 1 else "#ffffff" for i in range(len(seq))]
        for i, (si, mode, gw) in enumerate(seq):
            xe = seq[i + 1][2] if i + 1 < len(seq) else nwin
            f.rect(xf(gw), top + 10, xf(xe) - xf(gw), 78, width=0.0, color=bands[i], fill=bands[i])
            f.line(xf(gw), top + 10, xf(gw), top + 88, width=0.3, color='#bbbbbb', dash=[2, 2])
            txt(f, (xf(gw) + xf(xe)) / 2, top + 8, mode, 6.5, anchor='middle', weight='bold')
        f.rect(x0, top + 10, x1 - x0, 78, width=0.5, color='#888888')
        txt(f, 14, top + 16, host + ' block 0', 7.0, weight='bold')
        for arm, ytop, ybot, col in (("Original", top + 24.0, top + 54.0, VERM), ("Sparse", top + 53.0, top + 83.0, BLUE)):
            rows = sorted([r for r in w if r["arm"] == arm], key=lambda r: int(r["win_global"]))
            txt(f, x0 - 3, ytop + 2.4, "H100", 5.9, anchor='end', color=col)
            txt(f, x0 - 3, ybot + 2.4, "H5", 5.9, anchor='end', color=col)
            txt(f, x0 + 3, (ytop + ybot) / 2 + 2.2, arm, 6.2, color=col, weight='bold')
            prev = None
            for r in rows:
                gw = int(r["win_global"]); yv = ytop if r["target"] == "H100" else ybot
                xa = xf(gw); xb = xf(gw + 1)
                if prev is not None and prev != yv:
                    f.line(xa, prev, xa, yv, width=0.65, color=col)
                f.line(xa, yv, xb, yv, width=0.65, color=col)
                if r["switched"] == "True" and r["shadow"] == "False":
                    f.line(xa, ybot + 1.0, xa, ybot + 5.0, width=0.4, color=col)
                    if r["rollback"] == "True":
                        f.circle(xa, ybot + 7.0, 0.8, width=0.3, color=col, fill=col)
                prev = yv
            sw = sum(1 for r in rows if r["switched"] == "True" and r["shadow"] == "False")
            rb = sum(1 for r in rows if r["rollback"] == "True")
            txt(f, x1 - 3, (ytop + ybot) / 2 + 2.2, '%s: %d writes, %d rollbacks' % (arm, sw, rb), 6.2, anchor='end', color=col)
        for tv in (0, 28, 56, 84, 112, 140, 168, 196, 224):
            f.line(xf(tv / 0.4), top + 88, xf(tv / 0.4), top + 91.5, width=0.4, color='#555555')
            txt(f, xf(tv / 0.4), top + 98, str(tv), 5.9, anchor='middle', color='#444444')
        txt(f, (x0 + x1) / 2, top + 108, 'Measured time from run origin (s)', 6.3, anchor='middle', style='italic')
    txt(f, 14, 314, 'Ticks below the H5 line mark actual cgroup writes (read back and verified); filled dots mark rollbacks. Fixed H5/H100 traces are not drawn.', 6.1, style='italic')
    txt(f, 14, 323, 'Per-switch readback timestamps and request exposure: data/<host>/switches.csv and switch_summary.csv.', 6.1, style='italic')
    f.save(out / 'R16_Fig2_transition_timeline')


def fig3_stage_modes(stages, out):
    arms = ["H5", "H100", "Original", "Sparse"]
    modes = ["B350", "B200", "Closed16"]
    vals = {}
    for h in HOSTS:
        s = [r for r in stages if r["node"] == h and r["track"] == "transition" and r["arm"] in arms]
        for b in sorted(set(int(r["block"]) for r in s)):
            for a in arms:
                for m in modes:
                    rs = [r for r in s if int(r["block"]) == b and r["arm"] == a and r["mode"] == m]
                    if not rs:
                        continue
                    logs = [math.log(float(r["lat_p99"])) for r in rs]
                    vals[(h, m, a, b)] = math.exp(sum(logs) / len(logs))
    f = Fig(540, 335)
    txt(f, 14, 15, 'Figure R16-3. Whole-stage p99 by workload mode: every transition block as a dot, horizontal bar = median across blocks.', 9.3, weight='bold')
    txt(f, 14, 26, 'B350/B200: one 56 s stage per block; Closed16: geometric mean of two 56 s stages. Dots jittered horizontally only; shared linear y-axis within each mode column.', 6.2, style='italic')
    pw, ph = 145.0, 92.0
    colx = [58.0, 220.0, 382.0]
    rowy = [58.0, 190.0]
    for ci, m in enumerate(modes):
        allv = [v for (h, mm, a, b), v in vals.items() if mm == m]
        ymax = max(allv) * 1.12
        txt(f, colx[ci] + pw / 2, 42, m + ' whole-stage p99 (ms)', 6.9, anchor='middle', weight='bold')
        for ri, h in enumerate(HOSTS):
            x0 = colx[ci]; y0 = rowy[ri]
            f.rect(x0, y0, pw, ph, width=0.45, color='#888888')
            for tv in (0, ymax / 2, ymax):
                yy = y0 + ph - tv / ymax * ph
                f.line(x0, yy, x0 + pw, yy, width=0.25, color='#e3e3e3')
                txt(f, x0 - 3, yy + 2.1, '%.0f' % tv, 5.8, anchor='end', color='#444444')
            if ci == 0:
                txt(f, 44, y0 + ph / 2, h, 6.8, anchor='middle', rotate=90, weight='bold')
            else:
                txt(f, x0 + 3, y0 + 8, h, 6.2, color='#666666')
            jit = [-0.20, -0.12, -0.04, 0.04, 0.12, 0.20, -0.16, 0.16, -0.08, 0.08, -0.01, 0.13, -0.13, 0.0]
            for ai, a in enumerate(arms):
                xc = x0 + pw * (ai + 0.5) / 4.0
                col = ARM_COL[a]
                vs = sorted(v for (hh, mm, aa, b), v in vals.items() if hh == h and mm == m and aa == a)
                med = statistics.median(vs)
                for k, v in enumerate(vs):
                    f.circle(xc + jit[k % len(jit)] * 12, y0 + ph - v / ymax * ph, 1.25, width=0.35, color=col, fill=col)
                f.line(xc - 9, y0 + ph - med / ymax * ph, xc + 9, y0 + ph - med / ymax * ph, width=1.5, color=DARK)
                txt(f, xc, y0 + ph + 8, a, 5.8, anchor='middle', color=col)
    lx = 60.0
    for a in arms:
        f.rect(lx, 314, 5.5, 5.5, width=0.35, color=ARM_COL[a], fill=ARM_COL[a]); txt(f, lx + 8, 319, a, 6.4); lx += 72
    txt(f, 14, 331, 'Stage p99 includes first-second behaviour and end-of-stage drain. Paired block ratios with 95% CIs and exact p-values are in Figure R16-1 and data/<host>/paired_transition.csv.', 6.1, style='italic')
    f.save(out / 'R16_Fig3_stage_p99_by_mode')


def fig4_control(data, out):
    ctx = {}
    for h in HOSTS:
        for r in rd(data / h / "control200_context.csv"):
            if r["metric"] == "lat_p99":
                ctx[(h, r["context"], r["arm"])] = r
        dec_rows = rd(data / h / "control200_decisions.csv")
        acc = {}
        for r in dec_rows:
            k = (h, r["context"], "dec", r["subset"])
            n = int(r["n_windows"])
            a = acc.setdefault(k, {"n_windows": 0, "q99_orig_mean": 0.0, "q99_sparse_mean": 0.0})
            a["n_windows"] += n
            a["q99_orig_mean"] += float(r["q99_orig_mean"]) * n
            a["q99_sparse_mean"] += float(r["q99_sparse_mean"]) * n
        for k, a in acc.items():
            n = max(1, a["n_windows"])
            ctx[k] = {"n_windows": a["n_windows"], "q99_orig_mean": a["q99_orig_mean"] / n, "q99_sparse_mean": a["q99_sparse_mean"] / n}
    f = Fig(540, 300)
    txt(f, 14, 15, 'Figure R16-4. Control-200: cold-start B200 vs the B200 stage of the transition experiment, and decision agreement.', 9.2, weight='bold')
    txt(f, 14, 26, 'Left: whole-stage p99 geometric mean (cold n=8; main_even n=7, B350-first; main_odd n=7, Closed16-first), 95% bootstrap CI. Right: windows where Original and Sparse targets agree or differ.', 6.2, style='italic')
    contexts = ["cold", "main_even", "main_odd"]
    arms = ["H100", "Original", "Sparse"]
    x0, y0, pw, ph = 46.0, 58.0, 256.0, 142.0
    allhi = [float(ctx[(h, c, a)]["ci95_hi"]) for h in HOSTS for c in contexts for a in arms]
    ymax = max(allhi) * 1.08
    for tv in (0, ymax / 2, ymax):
        yy = y0 + ph - tv / ymax * ph
        f.line(x0, yy, x0 + pw, yy, width=0.25, color='#e3e3e3'); txt(f, x0 - 3, yy + 2.2, '%.0f' % tv, 6.0, anchor='end', color='#444444')
    f.line(x0, y0, x0, y0 + ph, width=0.5, color='#333333'); f.line(x0, y0 + ph, x0 + pw, y0 + ph, width=0.5, color='#333333')
    txt(f, 15, y0 + ph / 2, 'Whole-stage p99 (ms)', 6.8, anchor='middle', rotate=90, style='italic')
    groups = [(h, c) for h in HOSTS for c in contexts]
    for gi, (h, c) in enumerate(groups):
        gc = x0 + pw * (gi + 0.5) / 6.0
        for ai, a in enumerate(arms):
            r = ctx[(h, c, a)]
            g = float(r["geo_mean"]); lo = float(r["ci95_lo"]); hi_ = float(r["ci95_hi"])
            xc = gc + (ai - 1) * 10.5
            col = ARM_COL[a]
            f.line(xc, y0 + ph - lo / ymax * ph, xc, y0 + ph - hi_ / ymax * ph, width=0.7, color=col)
            f.circle(xc, y0 + ph - g / ymax * ph, 2.0, width=0.4, color=col, fill=col)
        txt(f, gc, y0 + ph + 10, {"cold": "cold", "main_even": "even", "main_odd": "odd"}[c], 6.1, anchor='middle')
    txt(f, x0 + pw * 0.25, y0 + ph + 21, 'LEC-069', 6.8, anchor='middle', weight='bold')
    txt(f, x0 + pw * 0.75, y0 + ph + 21, 'LEC-058', 6.8, anchor='middle', weight='bold')
    # arm legend
    lx = x0 + 6
    for a in arms:
        f.circle(lx, 244, 2.0, width=0.4, color=ARM_COL[a], fill=ARM_COL[a]); txt(f, lx + 4.5, 246.2, a, 6.2); lx += 58
    # right: stacked decision counts
    bx0, by0, bw, bh = 334.0, 64.0, 184.0, 136.0
    txt(f, bx0, 46, '(b) Original vs Sparse window decisions', 6.8, weight='bold')
    maxn = max(int(ctx[(h, c, "dec", "all")]["n_windows"]) for h, c in groups)
    for gi, (h, c) in enumerate(groups):
        gx = bx0 + 8 + gi * 29.5
        allr = ctx[(h, c, "dec", "all")]; sb = ctx.get((h, c, "dec", "same_both"), {"n_windows": 0}); dt = ctx.get((h, c, "dec", "diff_target"), {"n_windows": 0})
        n_all = int(allr["n_windows"]); n_sb = int(sb["n_windows"]); n_dt = int(dt["n_windows"]); n_other = n_all - n_sb - n_dt
        ybase = by0 + bh
        for cnt, col in ((n_sb, "#cfe6f5"), (n_dt, VERM), (n_other, "#cccccc")):
            hh = cnt / maxn * bh
            f.rect(gx, ybase - hh, 22, hh, width=0.35, color='#666666', fill=col)
            ybase -= hh
        txt(f, gx + 11, by0 + bh - n_all / maxn * bh - 3.2, 'diff %d' % n_dt, 5.8, anchor='middle', color=VERM, weight='bold')
        txt(f, gx + 11, by0 + bh + 10, {"cold": "cold", "main_even": "even", "main_odd": "odd"}[c], 5.8, anchor='middle')
        if gi % 3 == 1:
            txt(f, gx + 11, by0 + bh + 21, h, 6.3, anchor='middle', weight='bold')
    txt(f, bx0 + 2, by0 + bh + 32, 'windows per context: cold 8x140, main_even/main_odd 7x140', 5.8, color='#444444')
    # right legend
    rx = bx0 + 4
    for col, lab in (("#cfe6f5", 'both same'), (VERM, 'diff target'), ("#cccccc", 'same target, diff prev')):
        f.rect(rx, 241, 6, 6, width=0.3, color='#666666', fill=col); txt(f, rx + 8, 246.2, lab, 5.9); rx += 58 if lab != 'same target, diff prev' else 100
    txt(f, 14, 270, 'Grouping windows by decision agreement is observational, not a causal decomposition. Cold and main contexts are separate runs with different prior histories and are compared descriptively.', 6.1, style='italic')
    txt(f, 14, 282, 'Per-block agreement counts, q99 summaries and context tables: data/<host>/control200_decisions.csv, control200_decision_blocks.csv, control200_context.csv.', 6.1, style='italic')
    f.save(out / 'R16_Fig4_control200')


def fig5_overhead(data, out):
    runs = {}
    INC = {}
    for h in HOSTS:
        for r in rd(data / h / "overhead_runs.csv"):
            runs[(h, int(r["block"]), r["arm"])] = r
        for r in rd(data / h / "overhead_increments.csv"):
            INC[(h, r["contrast"], r["metric"])] = r
    arms = ["off", "count", "shadow_original", "shadow_sparse", "live_original", "live_sparse"]
    short = ["off", "count", "shadow_orig", "shadow_sparse", "live_orig", "live_sparse"]
    f = Fig(540, 392)
    txt(f, 14, 15, 'Figure R16-5. Controller overhead decomposition (8 blocks per host; 84 s measured per run; off/count/shadows fixed H5).', 9.2, weight='bold')
    txt(f, 14, 26, 'Main-thread CPU of Python driver+supervisor over measured stages only (excludes warm-up, Redis CPU, archive compression). Dots = blocks; bar = mean; live_* includes service feedback.', 6.2, style='italic')
    for pi, h in enumerate(HOSTS):
        x0 = 56.0 + pi * 250.0; y0 = 52.0; pw, ph = 222.0, 92.0
        allv = [float(runs[(h, b, a)]["thread_ms"]) for b in range(8) for a in arms]
        ymax = max(allv) * 1.15
        txt(f, x0, 44, '(%s) %s thread CPU (ms over 84 s measured)' % ("ab"[pi], h), 6.7, weight='bold')
        for tv in (0, ymax / 2, ymax):
            yy = y0 + ph - tv / ymax * ph
            f.line(x0, yy, x0 + pw, yy, width=0.25, color='#e3e3e3'); txt(f, x0 - 3, yy + 2.1, '%.0f' % tv, 5.8, anchor='end', color='#444444')
        f.line(x0, y0 + ph, x0 + pw, y0 + ph, width=0.5, color='#333333'); f.line(x0, y0, x0, y0 + ph, width=0.5, color='#333333')
        for ai, a in enumerate(arms):
            xc = x0 + pw * (ai + 0.5) / len(arms)
            vs = [float(runs[(h, b, a)]["thread_ms"]) for b in range(8)]
            mean = sum(vs) / len(vs)
            col = ARM_COL[a]
            for k, v in enumerate(vs):
                jx = [-0.24, -0.16, -0.08, 0.0, 0.08, 0.16, 0.24, 0.12][k]
                f.circle(xc + jx * 12, y0 + ph - v / ymax * ph, 1.2, width=0.3, color=col, fill=col)
            f.line(xc - 10, y0 + ph - mean / ymax * ph, xc + 10, y0 + ph - mean / ymax * ph, width=1.6, color=DARK)
            txt(f, xc, y0 + ph + 8, short[ai], 5.6, anchor='middle', color=col)
            txt(f, xc, y0 + ph - mean / ymax * ph - 3.5, '%.0f' % mean, 5.5, anchor='middle', color='#333333')
    contrasts = [("count-off", "count - off (slot sampling)"), ("shadow_original-count", "shadow_orig - count (decision)"), ("shadow_sparse-count", "shadow_sparse - count (decision)"),
                 ("live_original-shadow_original", "live_orig - shadow_orig (+write/readback +feedback)"), ("live_sparse-shadow_sparse", "live_sparse - shadow_sparse (+write/readback +feedback)")]
    by0 = 204.0; bx0 = 204.0; bw = 318.0; step = 25.0
    txt(f, 14, 174, '(c) Paired block increments in measured thread CPU (candidate - baseline), mean with 95% block-bootstrap CI', 6.8, weight='bold')
    allvals = [float(INC[(h, c, "thread_ms")][k]) for h in HOSTS for c, _ in contrasts for k in ("ci95_lo_ms", "ci95_hi_ms", "mean_diff_ms")]
    xmin = min(allvals); xmax = max(allvals); pad = max(20.0, (xmax - xmin) * 0.12)
    lo = min(xmin - pad, -5.0); hi = max(xmax + pad, 5.0)
    xf = lambda v: bx0 + (v - lo) / (hi - lo) * bw
    cand_steps = [1, 2, 5, 10, 20, 25, 50, 100]
    stp = next((s for s in cand_steps if (hi - lo) / s <= 7), 100)
    tval = math.ceil(lo / stp) * stp
    while tval <= hi + 1e-9:
        f.line(xf(tval), by0 - 6, xf(tval), by0 + 5 * step + 4, width=0.25, color='#e3e3e3')
        tval += stp
    txt(f, bx0 + bw / 2, by0 - 16, 'thread CPU difference (ms over 84 s; positive = candidate uses more)', 6.2, anchor='middle', style='italic')
    f.line(xf(0), by0 - 4, xf(0), by0 + 5 * step + 6, width=0.65, color='#777777')
    for ci, (cname, label) in enumerate(contrasts):
        yc = by0 + 12 + ci * step
        txt(f, bx0 - 6, yc + 2.2, label, 6.2, anchor='end')
        for hi_, col, dy in (("LEC-069", BLUE, -3.0), ("LEC-058", VERM, 3.0)):
            r = INC[(hi_, cname, "thread_ms")]
            m = float(r["mean_diff_ms"]); cilo = float(r["ci95_lo_ms"]); cihi = float(r["ci95_hi_ms"])
            yv = yc + dy
            f.line(xf(cilo), yv, xf(cihi), yv, width=0.75, color=col)
            f.line(xf(cilo), yv - 1.8, xf(cilo), yv + 1.8, width=0.75, color=col)
            f.line(xf(cihi), yv - 1.8, xf(cihi), yv + 1.8, width=0.75, color=col)
            f.circle(xf(m), yv, 1.9, width=0.4, color=col, fill=col)
    yaxis = by0 + 5 * step + 12
    f.line(bx0, yaxis, bx0 + bw, yaxis, width=0.5, color='#333333')
    tval = math.ceil(lo / stp) * stp
    while tval <= hi + 1e-9:
        f.line(xf(tval), yaxis, xf(tval), yaxis + 2.5, width=0.4, color='#555555')
        txt(f, xf(tval), yaxis + 9, '%g' % tval, 5.9, anchor='middle', color='#444444')
        tval += stp
    txt(f, bx0 - 6, 376, '', 6)
    f.circle(120, 368, 2.0, width=0.4, color=BLUE, fill=BLUE); txt(f, 125, 370.5, 'LEC-069', 6.5)
    f.circle(190, 368, 2.0, width=0.4, color=VERM, fill=VERM); txt(f, 195, 370.5, 'LEC-058', 6.5)
    txt(f, 250, 370.5, 'Increments paired within block (same offset, seed, stages); live-shadow includes real service feedback.', 6.0, color='#333333')
    txt(f, 14, 384, 'Direct per-window timings (sample, decision, write, readback) and per-switch costs: data/<host>/overhead_timings.csv, overhead_increments.csv, overhead_runs.csv.', 6.0, style='italic')
    f.save(out / 'R16_Fig5_overhead')


def fig6_throughput(data, out):
    rows = []
    for h in HOSTS:
        for r in rd(data / h / "throughput_transition.csv"):
            rows.append((h, r))
    contrasts = ["Sparse/H100", "Sparse/H5", "Sparse/Original"]
    f = Fig(540, 244)
    txt(f, 14, 15, 'Figure R16-6. Closed-loop window throughput ratio and 2% non-inferiority test (Closed16 stages, transition experiment).', 9.2, weight='bold')
    txt(f, 14, 26, 'Per block: closed-window completions / closed window time; 14 paired blocks per host. Point = geometric mean ratio, bars = 95% two-sided CI, triangles = one-sided 95% lower bound.', 6.1, style='italic')
    tab = {(h, r["contrast"]): r for h, r in rows}
    lo_all = min(float(tab[(h, c)]["ci95_lo"]) for h in HOSTS for c in contrasts); hi_all = max(float(tab[(h, c)]["ci95_hi"]) for h in HOSTS for c in contrasts)
    lo = min(0.9, math.floor(lo_all * 100) / 100.0); hi = max(1.1, math.ceil(hi_all * 100) / 100.0)
    x0, w = 118.0, 394.0
    xf = lambda v: x0 + (math.log(v) - math.log(lo)) / (math.log(hi) - math.log(lo)) * w
    ticks = [1.0, 0.98] + [t for t in (0.85, 0.9, 0.95, 1.05, 1.1, 1.15, 1.2, 1.3) if lo <= t <= hi]
    for ci, c in enumerate(contrasts):
        yc = 60.0 + ci * 48.0
        txt(f, x0 - 8, yc - 4, {'Sparse/H100': 'Sparse / H100', 'Sparse/H5': 'Sparse / H5', 'Sparse/Original': 'Sparse / Original'}[c], 6.9, anchor='end', weight='bold' if ci == 0 else 'normal')
        for tv in ticks:
            f.line(xf(tv), yc - 12, xf(tv), yc + 18, width=0.3 if tv not in (0.98, 1.0) else 0.6, color='#dddddd' if tv not in (0.98, 1.0) else ('#2c7a2c' if tv == 0.98 else '#777777'), dash=[2, 2] if tv == 0.98 else None)
        for hi_, col, dy in (("LEC-069", BLUE, -4.5), ("LEC-058", VERM, 4.5)):
            r = tab[(hi_, c)]
            g = float(r["geo_mean_ratio"]); cl = float(r["ci95_lo"]); ch = float(r["ci95_hi"]); l1 = float(r["ci90_one_sided_lo"])
            yv = yc + dy
            f.line(xf(cl), yv, xf(ch), yv, width=0.75, color=col)
            f.line(xf(cl), yv - 1.8, xf(cl), yv + 1.8, width=0.75, color=col)
            f.line(xf(ch), yv - 1.8, xf(ch), yv + 1.8, width=0.75, color=col)
            f.circle(xf(g), yv, 1.9, width=0.4, color=col, fill=col)
            tri = [(xf(l1), yv - 2.2), (xf(l1) - 2.0, yv + 1.6), (xf(l1) + 2.0, yv + 1.6)]
            f.polyline(tri, width=0.4, color=col, fill=col, close=True)
        txt(f, x0 - 8, yc + 24, 'LEC-069: %.4f [%.4f, %.4f], lower %.4f (%s)   |   LEC-058: %.4f [%.4f, %.4f], lower %.4f (%s)' % (
            float(tab[("LEC-069", c)]["geo_mean_ratio"]), float(tab[("LEC-069", c)]["ci95_lo"]), float(tab[("LEC-069", c)]["ci95_hi"]), float(tab[("LEC-069", c)]["ci90_one_sided_lo"]), "PASS" if tab[("LEC-069", c)]["noninf_pass"] == "True" else "FAIL",
            float(tab[("LEC-058", c)]["geo_mean_ratio"]), float(tab[("LEC-058", c)]["ci95_lo"]), float(tab[("LEC-058", c)]["ci95_hi"]), float(tab[("LEC-058", c)]["ci90_one_sided_lo"]), "PASS" if tab[("LEC-058", c)]["noninf_pass"] == "True" else "FAIL"), 5.9, color='#333333')
    yaxis = 194.0
    f.line(x0, yaxis, x0 + w, yaxis, width=0.5, color='#333333')
    for tv in ticks:
        f.line(xf(tv), yaxis, xf(tv), yaxis + 2.5, width=0.4, color='#555555')
        txt(f, xf(tv), yaxis + 9, '%g' % tv, 6.0, anchor='middle', color='#444444')
    txt(f, x0 + w / 2, yaxis + 19, 'Sparse / baseline closed-loop window throughput ratio (log scale); dashed line = 0.98 non-inferiority margin', 6.2, anchor='middle', style='italic')
    txt(f, 14, 230, 'Non-inferiority per protocol: one-sided 95% lower bound >= 0.98. Fixed-arm closed-loop latency is shown in Figure R16-3; raw rows: data/<host>/throughput_transition.csv.', 6.0, style='italic')
    f.save(out / 'R16_Fig6_throughput_noninf')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    stages = []
    for h in HOSTS:
        stages += rd(a.results / h / "tracks" / "transition" / "stages.csv")
    fig1_forest(a.data, a.out)
    fig2_timeline(a.results, a.out)
    fig3_stage_modes(stages, a.out)
    fig4_control(a.data, a.out)
    fig5_overhead(a.data, a.out)
    fig6_throughput(a.data, a.out)
    print("figures written to", a.out)


if __name__ == "__main__":
    main()