#!/usr/bin/env python3
"""figures.py -- round-2 SVG figures (English labels)."""
import csv
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from svgchart import Chart, PALETTE, ecdf  # noqa: E402
from patterns import load, window, stalls_of  # noqa: E402

ROOT = os.path.dirname(HERE)
R1 = '/Users/marknkx/Desktop/论文/cpu-quota-study'
FIG = os.path.join(ROOT, 'figures')
os.makedirs(FIG, exist_ok=True)

C_ANOM = '#d1495b'
C_NORM = '#2f6fb3'
C_GREY = '#8d99ae'


def out(name):
    return os.path.join(FIG, name)


def page001():
    w, h = 1000, 640
    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (w, h, w, h),
         '<rect width="100%" height="100%" fill="#ffffff"/>']
    F = 'font-family="DejaVu Sans, Helvetica, Arial, sans-serif"'
    def box(x, y, ww, hh, label, colour, sub=None, fs=13):
        s.append('<rect x="%d" y="%d" width="%d" height="%d" rx="6" fill="%s" stroke="#33415c" stroke-width="1.2"/>' % (x, y, ww, hh, colour))
        s.append('<text x="%d" y="%d" font-size="%d" %s text-anchor="middle" fill="#10233b">%s</text>' % (x + ww // 2, y + (22 if sub else hh // 2 + 5), fs, F, label))
        if sub:
            s.append('<text x="%d" y="%d" font-size="11" %s text-anchor="middle" fill="#3d5a80">%s</text>' % (x + ww // 2, y + 40, F, sub))
    s.append('<text x="24" y="34" font-size="19" font-weight="bold" %s fill="#111">Figure 1. Experiment system structure (round 2)</text>' % F)
    s.append('<text x="24" y="55" font-size="12" %s fill="#555">One workload thread pinned to vCPU0 inside a two-level cgroup; controller, stat monitor and tracing stay outside the limited cgroup.</text>' % F)
    box(40, 90, 250, 70, 'Host: KVM vCPU0', '#e8eef7', 'single thread, pinned')
    box(40, 200, 250, 80, 'cgroup v2  /cqstudy2', '#dbe7f3', 'parent: 50000 100000')
    box(40, 310, 250, 80, 'child cgroup', '#cfe0f2', '25000 50000')
    box(40, 420, 250, 80, 'cpu_load2 process', '#c3d9ee', 'warmup 3 s + measure 5 s')
    s.append('<line x1="165" y1="160" x2="165" y2="200" stroke="#33415c" stroke-width="1.4"/>');
    s.append('<line x1="165" y1="280" x2="165" y2="310" stroke="#33415c" stroke-width="1.4"/>');
    s.append('<line x1="165" y1="390" x2="165" y2="420" stroke="#33415c" stroke-width="1.4"/>');
    box(360, 90, 260, 90, 'controller2.py', '#fff3d6', 'creates cgroups, sets cpu.max', 13)
    box(360, 210, 260, 90, 'stat monitor (1 ms)', '#fff3d6', 'reads parent/child cpu.stat', 13)
    box(360, 330, 260, 90, 'tracefs instance', '#fff3d6', 'sched_switch / sched_wakeup', 13)
    box(360, 450, 260, 90, 'loadgen (Phase 11)', '#fff3d6', 'open-loop, runs on vCPU1', 13)
    box(680, 90, 270, 130, 'vCPU1', '#eef2f7', 'controller / monitor / generator', 13)
    box(680, 260, 270, 130, 'Sample record', '#eef2f7', 'CLOCK_MONOTONIC_RAW + thread CPU time', 12)
    box(680, 430, 270, 110, 'Phase timeline', '#eef2f7', 'warmup 3 s -> idle 0 ms -> measure 5 s', 12)
    s.append('<text x="40" y="560" font-size="12" %s fill="#333">Strategies A-F/G change how the two cgroups and the workload are (re)created; strategy G writes the parent quota late to shift the refill phase.</text>' % F)
    s.append('<text x="40" y="582" font-size="12" %s fill="#333">All limits are applied only to /sys/fs/cgroup/cqstudy2/*; no system-wide setting is modified.</text>' % F)
    s.append('</svg>')
    open(out('Page001.svg'), 'w').write('\n'.join(s))


def timeline_panel(rows, name, title, subtitle, window_ms, ylab='run', h=560):
    n = len(rows)
    ch = Chart(title, 'time in measurement window (ms)', '', (0, window_ms), (0, n),
               xticks=[int(v) for v in range(0, window_ms + 1, max(50, window_ms // 5))],
               subtitle=subtitle, h=h, legend=False, yticks=[])
    ch.axes()
    Lb, R, T = ch.l, ch.l + ch.pw, ch.t
    rh = ch.ph / n
    for i, (label, rd) in enumerate(rows):
        meta, tr, tc, marks = load(rd)
        tr, tc = window(tr, tc, marks)
        ev = stalls_of(tr, tc)
        y = T + i * rh + 18
        hh = rh - 26
        ch.text(Lb, y - 5, label, 12, 'start', '#222')
        ch.rect(Lb, y, R - Lb, hh, fill='#cfe0f2', stroke='#9bb8d6', sw=0.8)
        for e in ev:
            if e['start'] > window_ms:
                break
            x1 = ch.x(max(0.0, e['start']))
            x2 = ch.x(min(window_ms, e['end']))
            if x2 > x1:
                ch.rect(x1, y, max(x2 - x1, 1.0), hh, fill='#5b5b5b', opacity=0.92)
    ch.save(out(name))


def page002():
    a = ('anomaly 44/6 ms (phase4_h1/r0012)', os.path.join(R1, 'data/raw/phase4_h1/r0012'))
    b = ('normal 25/25 ms (phase6_verify/r0017)', os.path.join(R1, 'data/raw/phase6_verify/r0017'))
    timeline_panel([a, b], 'Page002.svg', 'Figure 2. Normal vs anomalous stall pattern (1 s window)',
                   'blue = thread on CPU, grey = off CPU (>1 ms)', 1000)


def page003():
    rows = [('phase4_h1/r0006  max 36.9 ms', os.path.join(R1, 'data/raw/phase4_h1/r0006')),
            ('phase4_h1/r0012  max 44.8 ms', os.path.join(R1, 'data/raw/phase4_h1/r0012')),
            ('phase6_verify/r0053  max 46.3 ms', os.path.join(R1, 'data/raw/phase6_verify/r0053'))]
    timeline_panel(rows, 'Page003.svg', 'Figure 3. The three round-1 anomalies over the full 5 s window',
                   'the asymmetric pattern persists for the whole measurement window', 5000, h=520)


def page004():
    rows = [('r0006  (short 14 + long 36)', os.path.join(R1, 'data/raw/phase4_h1/r0006')),
            ('r0012  (short 6 + long 44)', os.path.join(R1, 'data/raw/phase4_h1/r0012')),
            ('r0053  (short 4 + long 46)', os.path.join(R1, 'data/raw/phase6_verify/r0053')),
            ('normal 25/25', os.path.join(R1, 'data/raw/phase6_verify/r0017'))]
    timeline_panel(rows, 'Page004.svg', 'Figure 4. Zoom on the first 500 ms',
                   'one long stall and one short stall per 100 ms parent period', 500, h=560)


def page005():
    groups = {}
    for label, rd in (('anomalies', None), ('controls', None)):
        pass
    anom = [os.path.join(R1, 'data/raw/phase4_h1/r0006'), os.path.join(R1, 'data/raw/phase4_h1/r0012'),
            os.path.join(R1, 'data/raw/phase6_verify/r0053')]
    ctrl = [os.path.join(R1, 'data/raw/phase6_verify/r0017'), os.path.join(R1, 'data/raw/phase6_verify/r0029'),
            os.path.join(R1, 'data/raw/phase6_verify/r0079'), os.path.join(R1, 'data/raw/phase4_h1/r0013')]
    def collect(paths):
        v = []
        for rd in paths:
            m, tr, tc, mk = load(rd)
            tr, tc = window(tr, tc, mk)
            v += [e['dur'] for e in stalls_of(tr, tc)]
        return v
    va, vc = collect(anom), collect(ctrl)
    ch = Chart('Figure 5. Distribution of stall durations', 'stall duration (ms, log scale)',
               'ECDF', (1, 100), (0, 1.02), logx=True,
               subtitle='three anomaly runs vs four normal runs (round 1, 5 s each)', h=580)
    ch.axes()
    for v, col, lab in ((vc, C_NORM, 'normal (25/25)'), (va, C_ANOM, 'anomaly (14/36, 6/44, 4/46)')):
        xs, ys = ecdf(v)
        ch.polyline([(ch.x(max(1.0, min(x, 100))), ch.y(y)) for x, y in zip(xs, ys)], col, 2.0)
    ch.legend([('normal (25/25)', C_NORM), ('anomaly', C_ANOM)], x=ch.l + ch.pw * 0.55, y=ch.t + 18, cols=2)
    ch.save(out('Page005.svg'))


def page006():
    anom = [os.path.join(R1, 'data/raw/phase4_h1/r0006'), os.path.join(R1, 'data/raw/phase4_h1/r0012'),
            os.path.join(R1, 'data/raw/phase6_verify/r0053')]
    ctrl = [os.path.join(R1, 'data/raw/phase6_verify/r0017'), os.path.join(R1, 'data/raw/phase6_verify/r0029')]
    ch = Chart('Figure 6. Stall duration vs the next stall duration',
               'stall duration i (ms)', 'stall duration i+1 (ms)', (0, 50), (0, 50),
               subtitle='alternating long/short pairs are the signature of the anomalous pattern', h=580)
    ch.axes()
    for paths, col, lab in ((ctrl, C_NORM, 'normal'), (anom, C_ANOM, 'anomaly')):
        xs, ys = [], []
        for rd in paths:
            m, tr, tc, mk = load(rd)
            tr, tc = window(tr, tc, mk)
            d = [e['dur'] for e in stalls_of(tr, tc)]
            xs += d[:-1]; ys += d[1:]
        for x, y in zip(xs, ys):
            ch.circle(ch.x(min(x, 50)), ch.y(min(y, 50)), 2.4, fill=col, opacity=0.5)
    ch.legend([('normal', C_NORM), ('anomaly', C_ANOM)], x=ch.l + ch.pw * 0.62, y=ch.t + 18, cols=2)
    ch.save(out('Page006.svg'))




def loadcsv(name):
    p = os.path.join(ROOT, 'data', 'processed', name)
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []


def page008():
    model = loadcsv('model2_phase.csv')
    sweep = loadcsv('p9_sweep.csv')
    if not model:
        return
    ch = Chart('Figure 8. Relative refill phase vs maximum stall',
               'parent refill phase relative to child (ms)', 'maximum stall (ms)', (0, 100), (0, 60),
               subtitle='grey: 1 ms discrete model with runtime banking; blue: measured strategy G (late parent quota write)',
               h=600)
    ch.axes()
    ch.polyline([(ch.x(float(r['phi_ms'])), ch.y(float(r['max_stall_ms']))) for r in model], '#9aa5b1', 2.0)
    if sweep:
        grp = {}
        for r in sweep:
            if r['kind'] == 'error' or not r['late_ms']:
                continue
            grp.setdefault(float(r['late_ms']), []).append(float(r['max_ms']))
        for x in sorted(grp):
            v = grp[x]; m = sum(v) / len(v)
            ch.circle(ch.x(x), ch.y(m), 4.2, fill='#2f6fb3')
            ch.line(ch.x(x), ch.y(min(v)), ch.x(x), ch.y(max(v)), '#2f6fb3', 1.4)
    ch.legend([('model', '#9aa5b1'), ('measured', '#2f6fb3')], x=ch.l + ch.pw * 0.60, y=ch.t + 16, cols=2)
    ch.save(out('Page008.svg'))


def page009():
    rows = loadcsv('p8_screen.csv')
    if not rows:
        return
    grp = {}
    for r in rows:
        s = r['strategy']
        d = grp.setdefault(s, {'n': 0, 'long': 0, 'asym': 0, 'max': 0.0})
        d['n'] += 1
        if r['kind'] == 'long':
            d['long'] += 1
        if r['kind'] in ('asym', 'triple'):
            d['asym'] += 1
        d['max'] = max(d['max'], float(r['max_ms']))
    keys = sorted(grp)
    ch = Chart('Figure 9. Anomaly rate by initialization strategy',
               'strategy', 'fraction of runs', (0, len(keys)), (0, 1.05),
               xticks=[i + 0.5 for i in range(len(keys))], xticklabels=keys,
               subtitle='long = >35 ms in >=10 events per 5 s; orange = asymmetric or multi-stall structure without >35 ms', h=600)
    ch.axes()
    bw = ch.pw / len(keys) * 0.5
    for i, k in enumerate(keys):
        d = grp[k]
        cx = ch.x(i + 0.5)
        f_long = d['long'] / d['n']
        f_asym = d['asym'] / d['n']
        ch.rect(cx - bw / 2, ch.y(f_long), bw, ch.y(0) - ch.y(f_long), fill=C_ANOM, opacity=0.85)
        ch.rect(cx - bw / 2, ch.y(f_long + f_asym), bw, ch.y(f_long) - ch.y(f_long + f_asym), fill='#e9a13b', opacity=0.85)
        ch.text(cx, ch.y(f_long + f_asym) - 6, 'n=%d' % d['n'], 11, 'middle', '#333')
    ch.legend([('long-stall (>35 ms)', C_ANOM), ('asym / multi-stall', '#e9a13b')], x=ch.l + ch.pw * 0.45, y=ch.t + 16, cols=2)
    ch.save(out('Page009.svg'))


def page010():
    rows = loadcsv('p10_periods.csv')
    if not rows:
        return
    grp = {}
    for r in rows:
        parts = r['child_max'].split(' ')
        if len(parts) < 2:
            continue
        per = float(parts[1]) / 1000.0
        grp.setdefault(per, []).append(float(r['max_ms']))
    pts = sorted((p, sum(v) / len(v), min(v), max(v)) for p, v in grp.items())
    ch = Chart('Figure 10. Child period sensitivity (parent fixed 50 ms / 100 ms)',
               'child period (ms, log scale)', 'maximum stall (ms)', (40, 61), (0, 60), logx=True,
               xticks=[40, 45, 48, 50, 52, 55, 60], xticklabels=['40', '45', '48', '50', '52', '55', '60'],
               subtitle='mean of 3 runs, whiskers = min/max; 50 ms is the exact 2:1 ratio', h=600)
    ch.axes()
    ch.line(ch.x(50), ch.t, ch.x(50), ch.t + ch.ph, '#cccccc', 1.0, dash='4,4')
    ch.polyline([(ch.x(p), ch.y(m)) for p, m, _, _ in pts], '#d1495b', 2.0)
    for p, m, lo, hi in pts:
        ch.line(ch.x(p), ch.y(lo), ch.x(p), ch.y(hi), '#d1495b', 1.2)
        ch.circle(ch.x(p), ch.y(m), 3.4, fill='#d1495b')
    ch.save(out('Page010.svg'))


def page011():
    rows = loadcsv('p10_quotas.csv')
    if not rows:
        return
    child, parent = {}, {}
    for r in rows:
        c = r['case']
        if c.startswith('child'):
            pct = float(c[5:-3].replace('p', '.'))
            child.setdefault(pct, []).append(float(r['max_ms']))
        elif c.startswith('parent'):
            pct = float(c[6:-3].replace('p', '.'))
            parent.setdefault(pct, []).append(float(r['max_ms']))
    ch = Chart('Figure 11. Quota ratio sensitivity',
               'quota (% of one CPU)', 'maximum stall (ms)', (44, 101), (0, 60),
               subtitle='child quota varied with 50 ms period (red); parent quota varied with 100 ms period (blue)',
               h=600)
    ch.axes()
    for series, col, lab in ((child, '#d1495b', 'child quota'), (parent, '#2f6fb3', 'parent quota')):
        if not series:
            continue
        pts = sorted((k, sum(v) / len(v)) for k, v in series.items())
        ch.polyline([(ch.x(k), ch.y(v)) for k, v in pts], col, 2.0)
        for k, v in pts:
            ch.circle(ch.x(k), ch.y(v), 3.2, fill=col)
    ch.legend([('child quota', '#d1495b'), ('parent quota', '#2f6fb3')], x=ch.l + ch.pw * 0.60, y=ch.t + 16, cols=2)
    ch.save(out('Page011.svg'))


def page013():
    rows = loadcsv('p10_layers.csv')
    if not rows:
        return
    grp = {}
    for r in rows:
        grp.setdefault(r['case'], []).append(float(r['max_ms']))
    keys = sorted(grp)
    ch = Chart('Figure 13. Single-layer vs two-layer quotas',
               'configuration', 'maximum stall (ms)', (0, len(keys)), (0, 60),
               xticks=[i + 0.5 for i in range(len(keys))], xticklabels=keys,
               subtitle='same workload, same CPU, 5 runs each', h=600)
    ch.axes()
    bw = ch.pw / len(keys) * 0.55
    for i, k in enumerate(keys):
        v = grp[k]; m = sum(v) / len(v)
        col = '#2f6fb3' if k.startswith('single') else '#d1495b'
        ch.rect(ch.x(i + 0.5) - bw / 2, ch.y(m), bw, ch.y(0) - ch.y(m), fill=col, opacity=0.85)
        ch.text(ch.x(i + 0.5), ch.y(m) - 6, '%.1f' % m, 11, 'middle', '#222')
    ch.save(out('Page013.svg'))


def page007():
    rd = os.path.join(R1, 'data/raw/phase4_h1/r0006')
    mp = os.path.join(rd, 'statmon.tsv')
    if not os.path.exists(mp):
        return
    meta, tr, tc, mk = load(rd)
    ev = stalls_of(tr, tc)
    rows = [l.split('\t') for l in open(mp).read().strip().split('\n')[1:] if l.strip()]
    t = [int(r[0]) / 1e9 for r in rows]
    pt = [int(r[2]) for r in rows]
    ct = [int(r[5]) for r in rows]
    meas0 = (int(meta['raw_meas_start']) - int(meta['raw_start'])) / 1e9
    meas1 = (int(meta['raw_meas_end']) - int(meta['raw_start'])) / 1e9
    ch = Chart('Figure 7. Cumulative throttle events vs execution timeline (phase4_h1/r0006)',
               'elapsed time from workload start (s)', 'cumulative throttle events',
               (0, max(t)), (0, max(max(pt), max(ct)) * 1.1),
               subtitle='blue: parent nr_throttled; red: child nr_throttled; grey band: 5 s measurement window; ticks: stall starts (alignment +/-3 ms)',
               h=600)
    ch.axes()
    ch.rect(ch.x(meas0), ch.t, ch.x(meas1) - ch.x(meas0), ch.ph, fill='#eeeeee', opacity=0.6)
    ch.polyline([(ch.x(t[i]), ch.y(pt[i])) for i in range(len(t))], '#2f6fb3', 1.8)
    ch.polyline([(ch.x(t[i]), ch.y(ct[i])) for i in range(len(t))], '#d1495b', 1.8)
    for e in ev:
        x = ch.x(min(meas0 + e['start'] / 1000.0, max(t)))
        ch.line(x, ch.t + ch.ph - 14, x, ch.t + ch.ph, '#333', 0.8, opacity=0.5)
    ch.legend([('parent nr_throttled', '#2f6fb3'), ('child nr_throttled', '#d1495b')],
               x=ch.l + ch.pw * 0.30, y=ch.t + 16, cols=2)
    ch.save(out('Page007.svg'))

def page012():
    rows = loadcsv('p10_long_bins.csv')
    if not rows:
        return
    series = {}
    for r in rows:
        series.setdefault(r['run'], []).append((int(r['second']), float(r['max_ms'])))
    longest = max(s[-1][0] for s in series.values()) + 1
    ch = Chart('Figure 12. Long-window stability (max stall per second)',
               'elapsed time (s)', 'max stall in the 1 s bin (ms)', (0, longest), (0, 60),
               subtitle='30 s / 60 s / 120 s windows in one cgroup; no switch to the long-stall family was observed',
               h=600)
    ch.axes()
    for i, (rid, pts) in enumerate(sorted(series.items())):
        col = PALETTE[i % len(PALETTE)]
        ch.polyline([(ch.x(x), ch.y(y)) for x, y in pts], col, 1.5)
    ch.legend([(rid, PALETTE[i % len(PALETTE)]) for i, rid in enumerate(sorted(series))], cols=3)
    ch.save(out('Page012.svg'))


def page014():
    rows = loadcsv('p11_app.csv')
    if not rows:
        return
    grp = {}
    for r in rows:
        key = (float(r['rate']), 'shifted' if float(r['late_ms']) >= 0 else 'normal')
        grp.setdefault(key, []).append(r)
    rates = sorted(set(k[0] for k in grp))
    vals = [float(r['p99']) for r in rows] + [float(r['max']) for r in rows if r['max']]
    top = max(vals) * 1.15 if vals else 100
    ch = Chart('Figure 14. Application tail latency (loopback request service)',
               'offered load (requests/s)', 'response latency (ms)', (0, len(rates)), (0, top),
               xticks=[i + 0.5 for i in range(len(rates))], xticklabels=[str(int(r)) for r in rates],
               subtitle='bars: p99; dots: maximum; normal vs phase-shifted initialization', h=600)
    ch.axes()
    bw = ch.pw / len(rates) * 0.30
    for i, rate in enumerate(rates):
        for j, cond in enumerate(('normal', 'shifted')):
            v = grp.get((rate, cond), [])
            if not v:
                continue
            p99 = sum(float(x['p99']) for x in v) / len(v)
            mx = max(float(x['max']) for x in v if x['max'])
            cx = ch.x(i + 0.5) + (j - 0.5) * bw * 1.1
            col = '#2f6fb3' if cond == 'normal' else '#d1495b'
            ch.rect(cx - bw / 2, ch.y(p99), bw, ch.y(0) - ch.y(p99), fill=col, opacity=0.85)
            ch.circle(cx, ch.y(mx), 3.4, fill='#111')
            ch.text(cx, ch.y(p99) - 6, '%.0f' % p99, 10.5, 'middle', '#222')
    ch.legend([('normal init (p99)', '#2f6fb3'), ('phase-shifted init (p99)', '#d1495b')],
               x=ch.l + ch.pw * 0.40, y=ch.t + 16, cols=2)
    ch.save(out('Page014.svg'))

def page015():
    q = loadcsv('p10_quotas.csv')
    p = loadcsv('p10_periods.csv')
    if not q or not p:
        return
    def avg(rows, key):
        v = [float(r[key]) for r in rows if r[key]]
        return sum(v) / len(v) if v else 0.0
    groups = [
        ('baseline\nchild 50%', [r for r in q if r['case'] == 'child50pct']),
        ('over-demand\nchild 51%', [r for r in q if r['case'] == 'child51pct']),
        ('parent headroom\nparent 75%', [r for r in q if r['case'] == 'parent75pct']),
        ('short period\nchild 40 ms', [r for r in p if r['child_max'].split(' ')[1] == '40000']),
    ]
    ch = Chart('Figure 15. Tail stall before/after configuration changes',
               'configuration', 'maximum stall (ms, mean of 3 runs)', (0, len(groups)), (0, 60),
               xticks=[i + 0.5 for i in range(len(groups))], xticklabels=[g[0] for g in groups],
               subtitle='all configurations keep the same long-run CPU quota (50%); no capacity is added',
               h=600)
    ch.axes()
    bw = ch.pw / len(groups) * 0.5
    for i, (lab, rows) in enumerate(groups):
        if not rows:
            continue
        m = avg(rows, 'max_ms')
        col = '#d1495b' if 'over' in lab else '#2a9d8f'
        ch.rect(ch.x(i + 0.5) - bw / 2, ch.y(m), bw, ch.y(0) - ch.y(m), fill=col, opacity=0.85)
        ch.text(ch.x(i + 0.5), ch.y(m) - 6, '%.1f' % m, 11, 'middle', '#222')
    ch.save(out('Page015.svg'))

def main():
    page001(); page002(); page003(); page004(); page005(); page006()
    try:
        page007()
    except Exception as e:
        print('skip page007', repr(e))
    for f in (page008, page009, page010, page011, page012, page013, page014, page015):
        try:
            f()
        except Exception as e:
            print('skip', f.__name__, repr(e))
    print('figures done')



if __name__ == '__main__':
    main()