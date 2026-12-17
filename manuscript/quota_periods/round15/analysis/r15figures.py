#!/usr/bin/env python3
"""Round 15 vector figures. Usage: r15figures.py [outdir]. Reads processed tables from --data and raw windows from --raw."""
import argparse, csv, math, os, statistics, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from figlib import Fig

SERIF = '#222222'
INK = '#1a1a1a'
BLUE = '#0072B2'; VERM = '#D55E00'; ORANGE = '#E69F00'; GREEN = '#009E73'; GREY = '#8C8C8C'; DARK = '#333333'; PURPLE = '#CC79A7'


def txt(f, x, y, s, size=7.5, **kw):
    kw.setdefault('color', INK)
    f.text(x, y, s, size=size, **kw)


def fig08(out, data, raw):
    f = Fig(540, 336)
    txt(f, 14, 16, 'Figure 8. Live 350 ms controller oscillation and whole-stage tail latency (Experiment A).', 9.6, weight='bold')
    txt(f, 14, 28, 'CPU-bound Redis Lua, 3000 req/s mean, 40 ms bursts, 16 Unix-socket clients; 12 paired blocks per host, 60 s stages. (a) zooms on the first B350 stage of LEC-069 block 0.', 6.7, style='italic')
    # ---------------- panel (a): zoom windows 150..299 (first B350 stage, 0-60 s)
    x0, x1 = 42.0, 268.0
    wps = x1 - x0
    txt(f, x0, 42, '(a) Target per 400 ms window (high = H100, low = H5); ticks = rollbacks', 6.6, weight='bold')
    rows_all = win_rows(raw, 0, 'APC_orig')
    rows_sp = win_rows(raw, 0, 'APC_sparse')
    def zoom(rows):
        return sorted([r for r in rows if 150 <= int(r['win_global']) < 300], key=lambda r: int(r['win_global']))
    def whole(rows):
        rows = sorted(rows, key=lambda r: int(r['win_global']))
        sw = sum(1 for r in rows if r['switched'] == 'True'); rb = sum(1 for r in rows if r['rollback'] == 'True'); tg = sum(1 for r in rows if r['target'] == 'H100')
        return tg, len(rows), sw, rb
    bands = [('APC_orig', 72.0, 124.0, VERM, 'APC_orig (original combined, 1-window)', rows_all, (135.5, 142.0)), ('APC_sparse', 176.0, 228.0, BLUE, 'APC_sparse (Sparse-priority)', rows_sp, (153.0, 159.5))]
    for arm, ytop, ybot, col, label, allrows, ann in bands:
        f.rect(x0, ybot, wps, ytop - ybot, width=0.5, color='#888888')
        for tv in (10, 20, 30, 40, 50):
            xs = x0 + wps * tv / 60.0
            f.line(xs, ybot, xs, ytop, width=0.3, color='#e6e6e6', dash=[1.5, 2])
        txt(f, x0 - 3, ytop + 2.4, 'H100', 6.3, anchor='end', color=col)
        txt(f, x0 - 3, ybot + 2.4, 'H5', 6.3, anchor='end', color=col)
        txt(f, x0, ytop - 5.0, label, 6.7, weight='bold', color=col)
        prev = None
        for r in zoom(allrows):
            gw = int(r['win_global'])
            xa = x0 + wps * (gw - 150) * 0.4 / 60.0
            xb = x0 + wps * (gw - 150 + 1) * 0.4 / 60.0
            yv = ytop if r['target'] == 'H100' else ybot
            if prev is not None and prev != yv:
                f.line(xa, prev, xa, yv, width=0.7, color=col)
            f.line(xa, yv, xb, yv, width=0.7, color=col)
            if r['rollback'] == 'True':
                f.line(xa + 0.2, ybot + 1.2, xa + 0.2, ybot + 5.5, width=0.45, color=col)
            prev = yv
        z = zoom(allrows)
        tgz = sum(1 for r in z if r['target'] == 'H100'); swz = sum(1 for r in z if r['switched'] == 'True'); rbz = sum(1 for r in z if r['rollback'] == 'True')
        tg, nall, sw, rb = whole(allrows)
        txt(f, x0, ann[0], '%s: this B350 stage H100 target %d/150, writes %d, rollbacks %d' % (arm, tgz, swz, rbz), 6.2, color=col)
        txt(f, x0, ann[1], 'whole run (600 windows: 200-350-350-200 ms): H100 target %d/%d, writes %d, rollbacks %d' % (tg, nall, sw, rb), 6.2, color=col)
    for tv in (0, 10, 20, 30, 40, 50, 60):
        xs = x0 + wps * tv / 60.0
        f.line(xs, 228, xs, 231.5, width=0.5, color='#555555')
        txt(f, xs, 239.5, str(tv), 6.3, anchor='middle', color='#444444')
    txt(f, (x0 + x1) / 2, 249.5, 'Time within the first B350 stage (s), 60 s = 150 windows of 400 ms', 6.5, anchor='middle', style='italic')
    # ---------------- panel (b)
    bx0, bx1 = 316.0, 528.0
    by0, by1 = 64.0, 232.0
    vmin, vmax = 135.0, 300.0
    yy = lambda v: by1 - (v - vmin) / (vmax - vmin) * (by1 - by0)
    for tv in (140, 160, 180, 200, 220, 240, 260, 280, 300):
        yv = yy(tv)
        f.line(bx0 - 4, yv, bx1, yv, width=0.3, color='#e0e0e0')
        txt(f, bx0 - 6, yv + 2.2, str(tv), 6.3, anchor='end', color='#444444')
    f.line(bx0 - 4, by1, bx1, by1, width=0.6, color='#333333')
    f.line(bx0 - 4, by0, bx0 - 4, by1, width=0.6, color='#333333')
    txt(f, bx0 - 4, by0 - 6.0, 'Whole-stage p99 (ms)', 6.8, anchor='start', style='italic')
    txt(f, 296, 42, '(b) B350 whole-stage p99 per arm: dots = blocks, bar = median, whisker = range', 6.6, weight='bold')
    arm_order = [('H5', GREY, 'H5', 'H5'), ('H100', ORANGE, 'H100', 'H100'), ('APC_orig', VERM, 'APC_orig', 'Orig'), ('APC_sparse', BLUE, 'APC_sparse', 'Sparse'), ('APC_rate_only', GREEN, 'APC_rate_only', 'Rate')]
    jit = [-0.30, -0.18, -0.08, 0.02, 0.12, 0.24, -0.24, -0.12, 0.08, 0.18, 0.28, -0.02]
    groups = [('LEC-069', 322.0), ('LEC-058', 432.0)]
    for node, gx in groups:
        rows = [r for r in csv.DictReader(open(data / node / 'block_effects.csv')) if r['mode'] == 'B350']
        for ai, (arm, col, lab, short) in enumerate(arm_order):
            xc = gx + ai * 21.0
            vals = sorted(float(r['p99']) for r in rows if r['arm'] == arm)
            med = statistics.median(vals)
            q1 = vals[2]; q3 = vals[8]
            f.line(xc, yy(vals[0]), xc, yy(vals[-1]), width=0.55, color=col)
            f.line(xc - 2.0, yy(vals[0]), xc + 2.0, yy(vals[0]), width=0.55, color=col)
            f.line(xc - 2.0, yy(vals[-1]), xc + 2.0, yy(vals[-1]), width=0.55, color=col)
            f.rect(xc - 4.2, yy(q3), 8.4, yy(q1) - yy(q3), width=0.55, color=col)
            for k, v in enumerate(vals):
                f.circle(xc + jit[k] * 5.0, yy(v), 1.05, width=0.35, color=col, fill=col)
            f.line(xc - 5.5, yy(med), xc + 5.5, yy(med), width=1.7, color=DARK)
            txt(f, xc, by1 + 11.0, short, 6.2, anchor='middle', color=col)
        txt(f, gx + 42.0, by1 + 23.0, node, 7.2, anchor='middle', weight='bold')
    lx = 40.0
    for arm, col, lab, short in arm_order:
        f.rect(lx, 294, 5.5, 5.5, width=0.4, color=col, fill=col)
        txt(f, lx + 8, 299, lab, 6.6)
        lx += 8 + 6.6 * 0.48 * len(lab) + 12
    txt(f, 40, 313, 'Paired whole-stage p99 ratios (APC_sparse / APC_orig) at B350: 0.831 [0.783, 0.887] on LEC-069, 0.861 [0.805, 0.927] on LEC-058 (geometric mean, 95% block-bootstrap CI, n=12).', 6.5, style='italic')
    txt(f, 40, 324, 'The original targets H100 in only 53.2% / 53.1% of all B350 windows (12 blocks); Sparse-priority targets H100 in 100%. Dots are jittered horizontally only.', 6.5, style='italic')
    f.save(out / 'Page008')


def fig10(out, data):
    f = Fig(540, 238)
    txt(f, 14, 16, 'Figure 10. Paired block effects of Sparse-priority versus the original controller (Experiment A).', 9.6, weight='bold')
    txt(f, 14, 28, 'APC_sparse / APC_orig; whole-stage quantile ratios (geometric mean of two 60 s stages per block); 12 paired blocks per host; bars: 95% block-bootstrap CI (50,000 resamples).', 6.6, style='italic')
    rows = {}
    for node in ('LEC-069', 'LEC-058'):
        for r in csv.DictReader(open(data / node / 'paired_stats.csv')):
            if r['contrast'] == 'APC_sparse_vs_APC_orig':
                rows[(node, r['mode'], r['metric'])] = r
    xlo, xhi = 0.75, 1.45
    px0, px1 = 118.0, 522.0
    xx = lambda v: px0 + (math.log(v) - math.log(xlo)) / (math.log(xhi) - math.log(xlo)) * (px1 - px0)
    top = 62.0; step = 12.6
    metrics = [('p99', 'p99'), ('steady_p99', 'steady p99'), ('p999', 'p99.9')]
    modes = [('B350', '350 ms'), ('B200', '200 ms'), ('JOINT', 'joint')]
    yrow = top
    ticks = [0.75, 0.85, 0.95, 1.00, 1.10, 1.20, 1.30, 1.45]
    # vertical grid
    ylast = top + (len(modes) * len(metrics) - 1) * step + 10
    for tv in ticks:
        f.line(xx(tv), top - 8, xx(tv), ylast, width=0.3, color='#e2e2e2' if tv != 1.0 else '#888888', dash=None if tv == 1.0 else [2, 2])
        txt(f, xx(tv), ylast + 9, ('%.2f' % tv), 6.4, anchor='middle', color='#444444')
    txt(f, (px0 + px1) / 2, ylast + 19, 'Ratio of p99-type latency (candidate / original), log scale', 7.1, anchor='middle', style='italic')
    txt(f, xx(1.0) - 5, top - 12, 'candidate better', 6.5, anchor='end', color=BLUE)
    txt(f, xx(1.0) + 5, top - 12, 'original better (regression)', 6.5, color=VERM)
    for mi, (mode, mlab) in enumerate(modes):
        for ki, (met, klab) in enumerate(metrics):
            yc = top + (mi * len(metrics) + ki) * step
            txt(f, px0 - 8, yc + 2.3, ('%s   %s' % (mlab, klab)), 6.9, anchor='end', weight='bold' if (met == 'p99') else 'normal')
            for node, col, dy in (('LEC-069', BLUE, -2.3), ('LEC-058', VERM, 2.3)):
                r = rows[(node, mode, met)]
                g = float(r['geo_mean_ratio']); lo = float(r['ci95_lo']); hi = float(r['ci95_hi'])
                yv = yc + dy
                lo_c = max(xlo, lo); hi_c = min(xhi, hi)
                f.line(xx(lo_c), yv, xx(hi_c), yv, width=0.75, color=col)
                f.line(xx(lo_c), yv - 1.8, xx(lo_c), yv + 1.8, width=0.75, color=col)
                f.line(xx(hi_c), yv - 1.8, xx(hi_c), yv + 1.8, width=0.75, color=col)
                f.circle(xx(g), yv, 1.8, width=0.4, color=col, fill=col)
        if mi > 0:
            f.line(px0 - 52, top + mi * len(metrics) * step - step / 2.0, px1, top + mi * len(metrics) * step - step / 2.0, width=0.3, color='#cccccc')
    # legend
    ly = ylast + 29
    f.circle(126, ly - 2.2, 1.9, width=0.4, color=BLUE, fill=BLUE); txt(f, 131, ly, 'LEC-069 (AMD EPYC, EEVDF 6.12.107)', 6.7)
    f.circle(290, ly - 2.2, 1.9, width=0.4, color=VERM, fill=VERM); txt(f, 295, ly, 'LEC-058 (Intel Xeon, EEVDF 6.12.105)', 6.7)
    txt(f, 14, ly + 13, 'Bold rows: primary p99 endpoints. Exact sign-flip two-sided p: B350 p99 0.0010 (LEC-069), 0.0059 (LEC-058); B200 p99 0.0430 (LEC-069, regression), 0.9702 (LEC-058).', 6.3, style='italic')
    txt(f, 14, ly + 23, 'Holm within the 33-contrast family: B350 p99 0.029 / 0.170; B200 p99 0.859 / 1.000. Joint = equal-weight geometric mean of the 200 ms and 350 ms stages.', 6.3, style='italic')
    f.save(out / 'Page010')


def fig11(out, data):
    f = Fig(540, 292)
    txt(f, 14, 16, 'Figure 11. Measured switching activity and per-window controller cost (Experiment A, 350 ms stages).', 9.6, weight='bold')
    txt(f, 14, 28, 'Switching counts over the 24 measured minutes of B350 stages (3,600 windows of 400 ms per arm and host); timing bars are means over all 7,200 windows of each adaptive arm.', 6.9, style='italic')
    cm = {}
    for node in ('LEC-069', 'LEC-058'):
        for r in csv.DictReader(open(data / node / 'controller_metrics.csv')):
            cm[(node, r['arm'], r['mode'])] = r
    # ---- panel a bars switches/min during B350
    ax0, ax1, ay0, ay1 = 48.0, 262.0, 62.0, 212.0
    vmax = 40.0
    yy = lambda v: ay1 - v / vmax * (ay1 - ay0)
    for tv in (0, 10, 20, 30, 40):
        f.line(ax0, yy(tv), ax1, yy(tv), width=0.3, color='#dddddd')
        txt(f, ax0 - 4, yy(tv) + 2.2, str(tv), 6.4, anchor='end', color='#444444')
    f.line(ax0, ay1, ax1, ay1, width=0.6, color='#333333'); f.line(ax0, ay0, ax0, ay1, width=0.6, color='#333333')
    txt(f, 33, (ay0 + ay1) / 2, 'Writes per minute (B350 stages)', 7.1, anchor='middle', rotate=90, style='italic')
    txt(f, ax0, 44, '(a) Write rate and rollbacks from logged decisions', 6.8, weight='bold')
    bars = []
    for gi, node in enumerate(('LEC-069', 'LEC-058')):
        gx = 78.0 + gi * 112.0
        for ai, (arm, col, lab) in enumerate((('APC_orig', VERM, 'APC_orig'), ('APC_sparse', BLUE, 'APC_sparse'))):
            r = cm[(node, arm, 'B350')]
            xc = gx + ai * 40.0
            v = float(r['switches_per_min'])
            f.rect(xc - 12, yy(v), 24, yy(0) - yy(v), width=0.5, color=col, fill=col)
            txt(f, xc, yy(v) - 3.0, ('%.2f' % v) if v > 0 else '0.25', 6.9, anchor='middle', weight='bold', color=col)
            txt(f, xc, ay1 + 9.5, lab, 6.8, anchor='middle', color=col)
        ro = cm[(node, 'APC_orig', 'B350')]; rs = cm[(node, 'APC_sparse', 'B350')]
        txt(f, gx + 20.0, ay1 + 19.0, 'rollbacks/min: Orig %.2f, Sparse %.2f' % (float(ro['rollbacks_per_min']), float(rs['rollbacks_per_min'])), 6.3, anchor='middle', color='#444444')
        txt(f, gx + 20.0, ay1 + 27.0, 'H100 target: Orig %s%%, Sparse %s%%' % (ro['pct_H100_target'], rs['pct_H100_target']), 6.3, anchor='middle', color='#444444')
        txt(f, gx + 20.0, ay1 + 39.0, node, 7.2, anchor='middle', weight='bold')
    # ---- panel b timings
    bx0, bx1, by0, by1 = 306.0, 526.0, 62.0, 212.0
    ylog = lambda v: by1 - (math.log10(v) - 0.0) / (math.log10(300.0) - 0.0) * (by1 - by0)
    for tv in (1, 10, 100):
        f.line(bx0, ylog(tv), bx1, ylog(tv), width=0.3, color='#dddddd')
        txt(f, bx0 - 4, ylog(tv) + 2.2, str(tv), 6.4, anchor='end', color='#444444')
    f.line(bx0, by1, bx1, by1, width=0.6, color='#333333'); f.line(bx0, by0, bx0, by1, width=0.6, color='#333333')
    txt(f, 294, (by0 + by1) / 2, 'Mean wall time per window (us), log scale', 7.1, anchor='middle', rotate=90, style='italic')
    txt(f, bx0 - 6, 44, '(b) Decision, cpu.max write and readback cost', 6.8, weight='bold')
    series = [('decision_cost_us_mean', 'decision', GREEN), ('write_us_mean', 'write', BLUE), ('readback_us_mean', 'readback', ORANGE)]
    gxs = [('LEC-069', 'APC_orig', 'Orig', 312.0), ('LEC-069', 'APC_sparse', 'Sparse', 366.0), ('LEC-058', 'APC_orig', 'Orig', 434.0), ('LEC-058', 'APC_sparse', 'Sparse', 488.0)]
    for node, arm, lab, gx in gxs:
        r = cm[(node, arm, 'ALL')]
        for si, (colname, sl, col) in enumerate(series):
            v = float(r[colname])
            xc = gx + si * 7.0
            f.rect(xc, ylog(v), 5.2, ylog(1.0) - ylog(v), width=0.35, color=col, fill=col)
            txt(f, xc + 2.6, ylog(v) - 2.4, ('%.1f' % v), 5.6, anchor='middle', color=col)
        txt(f, gx + 10.0, by1 + 9.5, lab, 6.8, anchor='middle')
    txt(f, 349.0, by1 + 20.0, 'LEC-069', 7.1, anchor='middle', weight='bold')
    txt(f, 471.0, by1 + 20.0, 'LEC-058', 7.1, anchor='middle', weight='bold')
    # legends
    lx = 312.0
    for colname, sl, col in series:
        f.rect(lx, 234, 5.2, 5.2, width=0.35, color=col, fill=col); txt(f, lx + 7.5, 238.8, sl, 6.5); lx += 8 + 6.5 * 0.48 * len(sl) + 12
    txt(f, 14, 256, 'Panel (b) values (LEC-069 Orig / Sparse, LEC-058 Orig / Sparse): decision 8.3 / 7.6 / 9.5 / 8.8 us; write 75.3 / 70.2 / 111.8 / 116.1 us; readback 43.1 / 45.3 / 57.3 / 58.3 us.', 6.4, style='italic')
    txt(f, 14, 267, 'Timings are measured inside the single Python driver thread; they exclude scheduling of the driver itself. A separate thread-CPU / D-series overhead decomposition (D0-D5) was not run in Round 15.', 6.4, style='italic')
    txt(f, 14, 280, 'Sparse-priority performs 12 writes in 48 measured minutes (one per run); the original performs 846-856 writes and 423-424 rollbacks. Write cost is about 0.07-0.12 ms per switch.', 6.4, style='italic')
    f.save(out / 'Page011')


def win_rows(raw, block, arm):
    # stream windows.csv for one node raw dir, block 0, single arm
    p = raw / 'tracks' / 'A' / 'windows.csv'
    out = []
    with open(p) as fh:
        for r in csv.DictReader(fh):
            if int(r['block']) == block and r['arm'] == arm:
                out.append(r)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', type=Path, default=Path('/tmp/r15_out/data'))
    ap.add_argument('--raw', type=Path, default=Path('/tmp/r15_results/LEC-069'))
    ap.add_argument('--out', type=Path, default=HERE.parent / 'figures')
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    fig08(a.out, a.data, a.raw)
    fig10(a.out, a.data)
    fig11(a.out, a.data)
    print('figures written to', a.out)


if __name__ == '__main__':
    main()