#!/usr/bin/env python3
"""figures.py -- round-3 SVG figures (English labels)."""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from svgchart import Chart, PALETTE, ecdf  # noqa: E402
from patterns import load, stalls_of  # noqa: E402

ROOT = os.path.dirname(HERE)
FIG = os.path.join(ROOT, 'figures')
os.makedirs(FIG, exist_ok=True)
R2 = '/Users/marknkx/Desktop/论文/cpu-quota-study-round2'

C_A = '#2f6fb3'
C_B = '#d1495b'
C_C = '#e9a13b'
C_D = '#2a9d8f'
CASE_COL = {'A_50': C_A, 'B_51': C_B, 'C_parent_only': C_C, 'D_child_only': C_D,
            'Q50': C_A, 'Q50p5': '#6a8fc7', 'Q51': C_B, 'Q52': '#b03a4a', 'Q55': '#e07a5f'}


def out(name):
    return os.path.join(FIG, name)


def loadcsv(name, sub='data/processed'):
    path = os.path.join(ROOT, sub, name)
    if not os.path.exists(path):
        return []
    return list(csv.DictReader(open(path)))


def page001():
    w, h = 1000, 560
    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (w, h, w, h),
         '<rect width="100%" height="100%" fill="#ffffff"/>']
    F = 'font-family="DejaVu Sans, Helvetica, Arial, sans-serif"'
    def box(x, y, ww, hh, label, colour, sub=None, fs=13):
        s.append('<rect x="%d" y="%d" width="%d" height="%d" rx="6" fill="%s" stroke="#33415c" stroke-width="1.2"/>' % (x, y, ww, hh, colour))
        s.append('<text x="%d" y="%d" font-size="%d" %s text-anchor="middle" fill="#10233b">%s</text>' % (x + ww // 2, y + (24 if sub else hh // 2 + 5), fs, F, label))
        if sub:
            s.append('<text x="%d" y="%d" font-size="11" %s text-anchor="middle" fill="#3d5a80">%s</text>' % (x + ww // 2, y + 42, F, sub))
    s.append('<text x="24" y="32" font-size="19" font-weight="bold" %s fill="#111">Figure 1. Round-3 design: four configurations, block-randomised, two periods</text>' % F)
    s.append('<text x="24" y="52" font-size="12" %s fill="#555">Each block contains all four configurations in random order; each run uses a fresh cgroup and process (3 s warm-up + 10 s measurement).</text>' % F)
    box(40, 80, 210, 64, 'parent 50/100', '#dbe7f3', 'cpu.max 50000 100000')
    box(40, 170, 210, 64, 'child 25/50', '#cfe0f2', 'A: 50% of one CPU')
    box(40, 260, 210, 64, 'child 25.5/50', '#cfe0f2', 'B: 51%, slight over-demand')
    box(40, 350, 210, 64, 'parent only', '#dbe7f3', 'C: child unbounded')
    box(40, 440, 210, 64, 'child only', '#cfe0f2', 'D: parent unbounded')
    box(330, 80, 250, 88, 'controller3.py', '#fff3d6', 'fresh cgroup + block order', 13)
    box(330, 190, 250, 88, 'statmon (~1.3 ms)', '#fff3d6', 'timestamps before/after each read', 13)
    box(330, 300, 250, 88, 'workload (CPU 0)', '#fff3d6', 'warm-up 3 s + measure 10 s', 13)
    box(330, 410, 250, 88, 'mono <-> raw offset', '#fff3d6', 'cross-check of both clocks', 13)
    box(650, 80, 300, 120, 'per-second table', '#eef2f7', 'parent/child throttled count and usec, stall count', 12)
    box(650, 230, 300, 120, 'per-run table', '#eef2f7', 'rate35, max stall, regime, throughput', 12)
    box(650, 380, 300, 118, 'analysis', '#eef2f7', 'regime taxonomy, transitions, paired A-B', 12)
    s.append('<text x="40" y="530" font-size="12" %s fill="#333">Two periods (P1 seed 3001, P2 seed 3002) are separated in time; each has 15 blocks x 4 configurations = 60 runs.</text>' % F)
    s.append('</svg>')
    open(out('Page001.svg'), 'w').write('\n'.join(s))


def page002():
    runs = [('r0018 (child 0/s)', 'r0018'), ('r0028 (child 10/s)', 'r0028'), ('r0044 (child 0-3/s)', 'r0044')]
    ch = Chart('Figure 2. Motivating observation: per-second throttle time in three identical runs',
               'elapsed time (s)', 'throttled time per second (ms)', (0, 8.2), (0, 1000),
               subtitle='solid = parent, dashed = child; same cpu.max (50000 100000 / 25500 50000), different regimes',
               h=620)
    ch.axes()
    for i, (label, rid) in enumerate(runs):
        path = os.path.join(ROOT, 'data/raw/motivating', rid, 'statmon.tsv')
        if not os.path.exists(path):
            continue
        rows = [l.split('\t') for l in open(path).read().strip().split('\n')[1:] if l.strip()]
        t = [int(r[0]) / 1e9 for r in rows]
        if len(rows[0]) >= 9:
            pu = [int(r[5]) for r in rows]; cu = [int(r[8]) for r in rows]
        else:
            pu = [int(r[3]) for r in rows]; cu = [int(r[6]) for r in rows]
        col = [C_A, C_B, C_C][i]
        for series, dash in ((pu, None), (cu, '5,4')):
            pts = []
            for s in range(min(8, int(t[-1]))):
                idx = [j for j in range(len(t)) if s <= t[j] < s + 1]
                if len(idx) < 2:
                    continue
                v = (series[idx[-1]] - series[idx[0]]) / 1000.0
                pts.append((ch.x(s + 0.5), ch.y(min(v, 1000))))
            if dash:
                for a, b in zip(pts, pts[1:]):
                    ch.line(a[0], a[1], b[0], b[1], col, 1.6, dash=dash)
            else:
                ch.polyline(pts, col, 1.8)
    ch.legend([('r0018 parent', C_A), ('r0028 parent', C_B), ('r0044 parent', C_C),
               ('r0018 child', C_A), ('r0028 child', C_B), ('r0044 child', C_C)],
               x=ch.l + ch.pw * 0.40, y=ch.t + 14, cols=3)
    ch.save(out('Page002.svg'))


def page003():
    rows = loadcsv('persecond3_all.csv')
    if not rows:
        rows = loadcsv('persecond3_p1.csv')
    if not rows:
        return
    picks = [('r0000', 'A 50%', C_A), ('r0010', 'B 51% child active', C_B),
             ('r0001', 'B 51% parent-dom.', '#7a1f2b'), ('r0003', 'C parent only', C_C)]
    ch = Chart('Figure 3. Child throttle time per second: the state is visible as a collapse',
               'elapsed time (s)', 'child throttled time per second (ms)', (0, 13), (0, 600),
               subtitle='same config (B, 51%) can keep the child active or let it collapse; warm-up is 0-3 s', h=620)
    ch.axes()
    for rid, label, col in picks:
        v = [r for r in rows if r['run_id'] == rid and r.get('period') == 'p2_p1']
        if not v:
            continue
        pts = [(ch.x(float(r['second']) + 0.5), ch.y(min(600.0, float(r['c_thr_ms'])))) for r in v]
        ch.polyline(pts, col, 2.0)
    ch.legend([(lab, col) for _, lab, col in picks], x=ch.l + ch.pw * 0.30, y=ch.t + 14, cols=2)
    ch.line(ch.x(3), ch.t, ch.x(3), ch.t + ch.ph, '#999', 1.2, dash='5,4')
    ch.save(out('Page003.svg'))


def page004():
    rows = loadcsv('regimes3.csv')
    if not rows:
        return
    ch = Chart('Figure 4. Dominant layer vs stall rate',
               'parent share of throttle time (last 3 measured seconds)', '>35 ms stalls per second',
               (0, 1), (0, 8), subtitle='each point is one run; colours are configurations', h=620)
    ch.axes()
    for r in rows:
        if r.get('period') != 'p2_p1':
            pass
        x = float(r['final_share']); y = float(r['rate35'])
        col = CASE_COL.get(r['case'], '#888')
        ch.circle(ch.x(x), ch.y(y), 3.4, fill=col, opacity=0.8)
    ch.legend([('A 50%', C_A), ('B 51%', C_B), ('C parent only', C_C), ('D child only', C_D)],
               x=ch.l + ch.pw * 0.30, y=ch.t + 14, cols=2)
    ch.save(out('Page004.svg'))


def page005():
    rows = loadcsv('regimes3.csv')
    if not rows:
        return
    ch = Chart('Figure 5. Paired difference B(51%) - A(50%) within each block',
               'block pair index', 'difference in >35 ms stalls per second', (0, 31), (-8, 8),
               subtitle='each pair is one block containing both configurations; P1 left, P2 right', h=600)
    ch.axes()
    blocks = {}
    for r in rows:
        key = (r['period'], int(r['block']))
        blocks.setdefault(key, {})[r['case']] = r
    x = 0
    for per in sorted(set(k[0] for k in blocks)):
        for b in range(15):
            d = blocks.get((per, b), {})
            if 'A_50' in d and 'B_51' in d:
                diff = float(d['B_51']['rate35']) - float(d['A_50']['rate35'])
                x += 1
                ch.line(ch.x(x), ch.y(0), ch.x(x), ch.y(diff), '#999', 1.0)
                ch.circle(ch.x(x), ch.y(diff), 3.2, fill=C_B if diff > 0 else C_A)
    ch.line(ch.x(0), ch.y(0), ch.x(x + 1), ch.y(0), '#333', 1.0)
    ch.save(out('Page005.svg'))


def page006():
    rows = loadcsv('regimes3.csv')
    if not rows:
        return
    ch = Chart('Figure 6. When does the regime settle?',
               'second at which the throttle-time share reaches its final value', 'runs', (0, 14), (0, 0),
               xticks=[0, 1, 2, 3, 5, 8, 12], subtitle='warm-up is 0-3 s, measurement is 3-13 s', h=560)
    vals = [int(r['switch_sec']) for r in rows if int(r['switch_sec']) >= 0]
    if not vals:
        return
    counts = [vals.count(k) for k in range(14)]
    ch.ylim = (0, max(counts) * 1.2)
    ch.axes()
    for k in range(14):
        if counts[k]:
            ch.rect(ch.x(k), ch.y(counts[k]), ch.pw / 14 * 0.7, ch.y(0) - ch.y(counts[k]), fill=C_A, opacity=0.85)
    ch.line(ch.x(3), ch.t, ch.x(3), ch.t + ch.ph, '#d1495b', 1.4, dash='5,4')
    ch.save(out('Page006.svg'))


def page007():
    rows = loadcsv('regimes3.csv')
    if not rows:
        return
    ch = Chart('Figure 7. Warm-up state vs measurement state',
               'parent share in the last warm-up second', 'parent share (last 3 measured seconds)',
               (0, 1), (0, 1), subtitle='points on the diagonal mean the regime was already fixed before measurement', h=600)
    ch.axes()
    for r in rows:
        w = r.get('warm_share', ''); f = r.get('final_share', '')
        if not w or not f:
            continue
        ch.circle(ch.x(float(w)), ch.y(float(f)), 3.2, fill=CASE_COL.get(r['case'], '#888'), opacity=0.8)
    ch.line(ch.x(0), ch.y(0), ch.x(1), ch.y(1), '#bbb', 1.0, dash='4,4')
    ch.save(out('Page007.svg'))


def page008():
    rows = loadcsv('regimes3.csv')
    if not rows:
        return
    ch = Chart('Figure 8. Stall duration distribution by regime',
               'stall duration (ms)', 'ECDF', (0, 60), (0, 1.02),
               subtitle='regimes defined by the parent share of throttle time', h=600)
    ch.axes()
    for reg, col in (('pure_parent', C_C), ('parent_leaning', C_B), ('child_leaning', C_A)):
        d = []
        for r in rows:
            if r['regime'] != reg:
                continue
            rd = os.path.join(ROOT, 'data/raw', r['period'], r['run_id'])
            if not os.path.exists(os.path.join(rd, 'load.meta')):
                continue
            m, tr, tc, mk = load(rd)
            warm = 3000
            d += [e['dur'] for e in stalls_of(tr, tc) if e['start'] >= warm]
        if d:
            xs, ys = ecdf(d)
            ch.polyline([(ch.x(min(x, 60)), ch.y(y)) for x, y in zip(xs, ys)], col, 2.0)
    ch.legend([('pure parent', C_C), ('parent-leaning', C_B), ('child-leaning', C_A)],
               x=ch.l + ch.pw * 0.55, y=ch.t + 14, cols=1)
    ch.save(out('Page008.svg'))




def page009():
    rows = loadcsv('runs3_all.csv')
    if not rows:
        return
    ch = Chart('Figure 9. Child throttle time is the discriminating variable',
               'child throttled time per second (ms/s)', '>35 ms stalls per second', (0, 600), (0, 8),
               subtitle='below ~200 ms/s the parent 50 ms windows are fully exposed; above ~300 ms/s the tail stays at 25 ms',
               h=600)
    ch.axes()
    for r in rows:
        if r.get('status') != 'ok':
            continue
        c = float(r['c_thr_ms']) / 10.0
        ch.circle(ch.x(min(c, 600)), ch.y(float(r['rate35'])), 3.2, fill=CASE_COL.get(r['case'], '#888'), opacity=0.8)
    ch.line(ch.x(200), ch.t, ch.x(200), ch.t + ch.ph, '#999', 1.0, dash='4,4')
    ch.line(ch.x(300), ch.t, ch.x(300), ch.t + ch.ph, '#999', 1.0, dash='4,4')
    ch.legend([('A 50%', C_A), ('B 51%', C_B), ('C parent only', C_C), ('D child only', C_D)],
               x=ch.l + ch.pw * 0.30, y=ch.t + 14, cols=2)
    ch.save(out('Page009.svg'))


def page010():
    rows = loadcsv('runs3_all.csv')
    if not rows:
        return
    cases = ['A_50', 'B_51', 'C_parent_only', 'D_child_only']
    labels = ['A 50%', 'B 51%', 'C parent only', 'D child only']
    means, los, his = [], [], []
    import statistics, math
    for c in cases:
        v = [float(r['iters_per_s']) / 1e6 for r in rows if r['case'] == c and r.get('status') == 'ok']
        m = statistics.mean(v); se = statistics.stdev(v) / math.sqrt(len(v))
        means.append(m); los.append(m - 1.96 * se); his.append(m + 1.96 * se)
    ch = Chart('Figure 10. Throughput at the same 50% average CPU',
               'configuration', 'iterations per second (millions)', (0, len(cases)), (160, 200),
               xticks=[i + 0.5 for i in range(len(cases))], xticklabels=labels,
               subtitle='bars: mean of 30 runs; whiskers: 95% CI', h=560)
    ch.axes()
    bw = ch.pw / len(cases) * 0.5
    for i, c in enumerate(cases):
        col = CASE_COL.get(c, '#888')
        ch.rect(ch.x(i + 0.5) - bw / 2, ch.y(means[i]), bw, ch.y(160) - ch.y(means[i]), fill=col, opacity=0.85)
        ch.line(ch.x(i + 0.5), ch.y(los[i]), ch.x(i + 0.5), ch.y(his[i]), '#222', 1.4)
        ch.text(ch.x(i + 0.5), ch.y(his[i]) - 6, '%.1f' % means[i], 11, 'middle', '#222')
    ch.save(out('Page010.svg'))



def page011():
    rows = loadcsv('runs4_quotas.csv')
    if not rows:
        return
    import statistics, math
    order = [('Q50', 50.0), ('Q50p5', 50.5), ('Q51', 51.0), ('Q52', 52.0), ('Q55', 55.0)]
    pts = []
    for case, q in order:
        v = [float(r['rate35']) for r in rows if r['case'] == case and r.get('status') == 'ok']
        if not v:
            continue
        m = statistics.mean(v); se = statistics.stdev(v) / math.sqrt(len(v))
        pts.append((q, m, m - 1.96 * se, m + 1.96 * se, sum(1 for x in v if x > 3), len(v)))
    ch = Chart('Figure 11. Child quota sweep (20 runs per point)',
               'child quota (% of one CPU, parent fixed at 50%)', '>35 ms stalls per second', (49.5, 55.5), (0, 6),
               subtitle='bars: mean with 95% CI; labels: runs entering the parent-dominated state', h=560)
    ch.axes()
    for q, m, lo, hi, sev, n in pts:
        ch.line(ch.x(q), ch.y(max(lo, 0)), ch.x(q), ch.y(max(min(hi, 6), 0)), CASE_COL.get('Q%d' % int(round(q)), C_A), 1.4)
        ch.circle(ch.x(q), ch.y(m), 4.0, fill=C_B)
        ch.text(ch.x(q), ch.y(min(hi, 6)) - 7, '%d/%d' % (sev, n), 11, 'middle', '#333')
    ch.polyline([(ch.x(q), ch.y(m)) for q, m, _, _, _, _ in pts], C_B, 1.8)
    ch.save(out('Page011.svg'))


def page012():
    rows = loadcsv('persecond4_periods.csv')
    if not rows:
        return
    ch = Chart('Figure 12. Period sweep: 120 s windows at 49.9 / 50 / 50.1 ms child period',
               'elapsed time (s)', 'child throttled time per second (ms)', (0, 130), (0, 600),
               subtitle='a flat line means the state is stable for the whole window', h=600)
    ch.axes()
    runs = sorted(set(r['run_id'] for r in rows if r.get('case') == 'T50'))
    for rid_i, rid in enumerate(sorted(set((r['case'], r['run_id']) for r in rows))):
        case, run = rid
        v = [r for r in rows if r['run_id'] == run and r['case'] == case]
        if not v:
            continue
        col = {'T49p9': C_A, 'T50': C_B, 'T50p1': C_C}.get(case, '#888')
        pts = [(ch.x(float(r['second'])), ch.y(min(600.0, float(r['c_thr_ms'])))) for r in v]
        ch.polyline(pts, col, 1.4)
    ch.legend([('49.9 ms', C_A), ('50 ms', C_B), ('50.1 ms', C_C)], x=ch.l + ch.pw * 0.40, y=ch.t + 14, cols=3)
    ch.save(out('Page012.svg'))

def main():
    page001(); page002()
    for f in (page003, page004, page005, page006, page007, page008, page009, page010, page011, page012):
        try:
            f()
        except Exception as e:
            print('skip', f.__name__, repr(e))
    print('figures done')


if __name__ == '__main__':
    main()