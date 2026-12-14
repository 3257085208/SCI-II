#!/usr/bin/env python3
"""figures4.py -- round-4 SVG figures (English labels)."""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from svgchart import Chart, PALETTE  # noqa: E402

ROOT = os.path.dirname(HERE)
FIG = os.path.join(ROOT, 'figures')
os.makedirs(FIG, exist_ok=True)
CASE_COL = {'A_50': '#2f6fb3', 'B_51': '#d1495b', 'C_50p5': '#e9a13b', 'D_52': '#7a1f2b',
            'E_55': '#2a9d8f', 'F_parent_only': '#8d99ae', 'G_child_only': '#5e548e'}


def out(n):
    return os.path.join(FIG, n)


def loadcsv(name, sub='data/processed'):
    path = os.path.join(ROOT, sub, name)
    return list(csv.DictReader(open(path))) if os.path.exists(path) else []


def ok(rows):
    return [r for r in rows if r.get('status') == 'ok' and r.get('pred_bin') not in ('', None)]


def page001():
    w, h = 1000, 460
    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (w, h, w, h),
         '<rect width="100%" height="100%" fill="#ffffff"/>']
    F = 'font-family="DejaVu Sans, Helvetica, Arial, sans-serif"'
    def box(x, y, ww, hh, label, col, sub=None):
        s.append('<rect x="%d" y="%d" width="%d" height="%d" rx="6" fill="%s" stroke="#33415c" stroke-width="1.2"/>' % (x, y, ww, hh, col))
        s.append('<text x="%d" y="%d" font-size="13" %s text-anchor="middle" fill="#10233b">%s</text>' % (x + ww // 2, y + (24 if sub else hh // 2 + 5), F, label))
        if sub:
            s.append('<text x="%d" y="%d" font-size="11" %s text-anchor="middle" fill="#3d5a80">%s</text>' % (x + ww // 2, y + 42, F, sub))
    s.append('<text x="24" y="32" font-size="19" font-weight="bold" %s fill="#111">Figure 1. Prospective (blind) prediction pipeline</text>' % F)
    s.append('<text x="24" y="52" font-size="12" %s fill="#555">Predictions are written before the measurement starts and are never revised; evaluation happens after the whole batch.</text>' % F)
    box(30, 90, 180, 80, 'warm-up 0-3 s', '#dbe7f3', 'counters sampled ~1 ms')
    box(240, 90, 180, 80, 'predictor @2.8 s', '#fff3d6', 'events 500-2800 ms')
    box(450, 90, 180, 80, 'predictions.jsonl', '#fff3d6', 'append + fsync')
    box(660, 90, 180, 80, 'measurement 3-13 s', '#cfe0f2', 'load.bin only')
    box(870, 90, 110, 80, 'evaluate', '#e8eef7', 'after batch')
    box(240, 230, 180, 80, 'circular phase', '#eef2f7', '50 ms, parent/child')
    box(450, 230, 180, 80, 'delta (mod 50)', '#eef2f7', '10-30 ms -> HIGH')
    box(660, 230, 180, 80, 'true label', '#eef2f7', 'rate35 >= 6 -> HIGH')
    s.append('<line x1="220" y1="130" x2="240" y2="130" stroke="#33415c" stroke-width="1.4"/>')
    s.append('<line x1="420" y1="130" x2="450" y2="130" stroke="#33415c" stroke-width="1.4"/>')
    s.append('<line x1="630" y1="130" x2="660" y2="130" stroke="#33415c" stroke-width="1.4"/>')
    s.append('<line x1="840" y1="130" x2="870" y2="130" stroke="#33415c" stroke-width="1.4"/>')
    s.append('<line x1="330" y1="170" x2="330" y2="230" stroke="#33415c" stroke-width="1.4"/>')
    s.append('<line x1="420" y1="270" x2="450" y2="270" stroke="#33415c" stroke-width="1.4"/>')
    s.append('<line x1="630" y1="270" x2="660" y2="270" stroke="#33415c" stroke-width="1.4"/>')
    s.append('<text x="30" y="360" font-size="12" %s fill="#333">The predictor never opens load.bin; the controller verifies prediction_mono_ns &lt; mono_meas_start_ns and marks late predictions.</text>' % F)
    s.append('</svg>')
    open(out('Page001.svg'), 'w').write('\n'.join(s))


def page002():
    rows = ok(loadcsv('runs4.csv'))
    if not rows:
        return
    ch = Chart('Figure 2. Relative phase vs stall rate (all valid runs)',
               'delta phase (ms, mod 50)', '>35 ms stalls per second', (0, 50), (0, 12),
               subtitle='shaded band: frozen 10-30 ms rule; dashed line: HIGH threshold rate35 = 6', h=600)
    ch.axes()
    ch.rect(ch.x(10), ch.t, ch.x(30) - ch.x(10), ch.ph, fill='#f2e6d9', opacity=0.6)
    ch.line(ch.x(0), ch.y(6), ch.x(50), ch.y(6), '#999', 1.0, dash='5,4')
    for r in rows:
        d = r.get('delta_phase_ms')
        if not d:
            continue
        ch.circle(ch.x(min(50.0, float(d))), ch.y(min(12.0, float(r['rate35']))), 3.0,
                  fill=CASE_COL.get(r['case'], '#888'), opacity=0.75)
    ch.legend([(c, CASE_COL[c]) for c in ('A_50', 'B_51', 'C_50p5', 'D_52', 'E_55')],
               x=ch.l + 10, y=ch.t + 10, cols=3)
    ch.save(out('Page002.svg'))


def page003():
    rows = ok(loadcsv('runs4.csv'))
    if not rows:
        return
    ch = Chart('Figure 3. Relative phase vs maximum stall',
               'delta phase (ms, mod 50)', 'maximum stall (ms)', (0, 50), (0, 70),
               subtitle='all valid runs; the rule predicts HIGH inside the shaded band', h=600)
    ch.axes()
    ch.rect(ch.x(10), ch.t, ch.x(30) - ch.x(10), ch.ph, fill='#f2e6d9', opacity=0.6)
    for r in rows:
        d = r.get('delta_phase_ms')
        if not d:
            continue
        ch.circle(ch.x(min(50.0, float(d))), ch.y(min(70.0, float(r['max_ms']))), 3.0,
                  fill=CASE_COL.get(r['case'], '#888'), opacity=0.75)
    ch.save(out('Page003.svg'))


def page004():
    m = json.load(open(os.path.join(ROOT, 'data/processed/metrics4.json')))
    b = (m.get('proposed') or {}).get('B_51')
    if not b:
        return
    ch = Chart('Figure 4. Confusion matrix, proposed rule (B group, 51%%)',
               '', '', (0, 2), (0, 2), xticks=[0.5, 1.5], xticklabels=['pred LOW', 'pred HIGH'],
               yticks=[0.5, 1.5],
               subtitle='TP %d  FP %d  FN %d  TN %d  (n=%d)' % (b['tp'], b['fp'], b['fn'], b['tn'], b['n']), h=520)
    ch.axes()
    ch.text(ch.l - 8, ch.y(0.5) + 4, 'true LOW', 11, 'end', '#222')
    ch.text(ch.l - 8, ch.y(1.5) + 4, 'true HIGH', 11, 'end', '#222')
    cells = [('TN', b['tn'], 0, 0), ('FP', b['fp'], 1, 0), ('FN', b['fn'], 0, 1), ('TP', b['tp'], 1, 1)]
    for name, v, i, j in cells:
        col = '#cfe0f2' if name in ('TP', 'TN') else '#f3c9c9'
        ch.rect(ch.x(i), ch.y(j + 1), ch.pw / 2, ch.ph / 2, fill=col, stroke='#33415c', sw=1.0)
        ch.text(ch.x(i + 0.5), ch.y(j + 0.5) + 8, '%s = %d' % (name, v), 16, 'middle', '#111')
    ch.save(out('Page004.svg'))


def page005():
    m = json.load(open(os.path.join(ROOT, 'data/processed/metrics4.json')))
    names = [('proposed', 'phase rule'), ('b1_always_low', 'always LOW'), ('b2_always_high', 'always HIGH'),
             ('b3_quota_ratio', 'quota ratio'), ('b4_parent_dominance', 'warm parent dom.'),
             ('b5_warm_stall', 'warm long stall'), ('b6_child_throttle', 'warm child thr.')]
    vals = []
    for k, lab in names:
        v = (m.get(k) or {}).get('B_51')
        if v:
            bal = v['balanced_accuracy'] if v['balanced_accuracy'] is not None else v['accuracy']
            vals.append((lab, bal, v['accuracy']))
    if not vals:
        return
    ch = Chart('Figure 5. Predictor comparison (B group)', 'method', 'score', (0, len(vals)), (0, 1.05),
               xticks=[i + 0.5 for i in range(len(vals))], xticklabels=[v[0] for v in vals],
               subtitle='blue: balanced accuracy; grey: accuracy', h=600)
    ch.axes()
    bw = ch.pw / len(vals) * 0.55
    for i, (lab, bal, acc) in enumerate(vals):
        ch.rect(ch.x(i + 0.5) - bw / 2, ch.y(acc), bw, ch.y(0) - ch.y(acc), fill='#cccccc', opacity=0.8)
        ch.rect(ch.x(i + 0.5) - bw / 4, ch.y(bal), bw / 2, ch.y(0) - ch.y(bal), fill='#2f6fb3', opacity=0.9)
    ch.save(out('Page005.svg'))


def page006():
    rows = ok(loadcsv('runs4.csv'))
    if not rows:
        return
    cases = sorted(set(r['case'] for r in rows))
    ch = Chart('Figure 6. Accuracy by configuration', 'configuration', 'accuracy', (0, len(cases)), (0, 1.05),
               xticks=[i + 0.5 for i in range(len(cases))], xticklabels=cases,
               subtitle='labels: HIGH count / total', h=600)
    ch.axes()
    bw = ch.pw / len(cases) * 0.5
    for i, c in enumerate(cases):
        v = [r for r in rows if r['case'] == c]
        acc = sum(1 for r in v if int(r['y']) == int(r['pred_bin'])) / len(v) if v else 0
        hi = sum(1 for r in v if int(r['y']) == 1)
        ch.rect(ch.x(i + 0.5) - bw / 2, ch.y(acc), bw, ch.y(0) - ch.y(acc), fill=CASE_COL.get(c, '#888'), opacity=0.85)
        ch.text(ch.x(i + 0.5), ch.y(acc) - 6, '%d/%d' % (hi, len(v)), 10, 'middle', '#222')
    ch.save(out('Page006.svg'))


def page007():
    rows = ok(loadcsv('runs4.csv'))
    if not rows:
        return
    pers = sorted(set((r.get('period') or '') for r in rows)); pers = [x for x in pers if x]
    ch = Chart('Figure 7. Accuracy by time period (B group)', 'period', 'accuracy', (0, len(pers)), (0, 1.05),
               xticks=[i + 0.5 for i in range(len(pers))], xticklabels=pers,
               subtitle='each period is a separate execution block', h=560)
    ch.axes()
    bw = ch.pw / max(1, len(pers)) * 0.5
    for i, p in enumerate(pers):
        v = [r for r in rows if r.get('period') == p and r['case'] == 'B_51']
        acc = sum(1 for r in v if int(r['y']) == int(r['pred_bin'])) / len(v) if v else 0
        ch.rect(ch.x(i + 0.5) - bw / 2, ch.y(acc), bw, ch.y(0) - ch.y(acc), fill='#d1495b', opacity=0.85)
        ch.text(ch.x(i + 0.5), ch.y(acc) - 6, 'n=%d' % len(v), 10, 'middle', '#222')
    ch.save(out('Page007.svg'))


def page008():
    rows = loadcsv('stability.csv')
    if not rows:
        return
    ch = Chart('Figure 8. Phase stability across the three initialisation conditions',
               'run index within the condition', 'delta phase (ms)', (0, 10), (0, 50),
               subtitle='B configuration, 10 runs per condition', h=600)
    ch.axes()
    for i, cond in enumerate(('keep_all', 'keep_parent', 'fresh')):
        v = [r for r in rows if r['condition'] == cond]
        col = [CASE_COL['A_50'], CASE_COL['B_51'], CASE_COL['E_55']][i]
        pts = [(ch.x(float(r['index']) + 0.5), ch.y(min(50.0, float(r['delta_phase_ms'])))) for r in v if r.get('delta_phase_ms')]
        if pts:
            ch.polyline(pts, col, 1.8)
            for x, y in pts:
                ch.circle(x, y, 3.0, fill=col)
    ch.legend([('keep all', CASE_COL['A_50']), ('keep parent', CASE_COL['B_51']), ('fresh', CASE_COL['E_55'])],
               x=ch.l + ch.pw * 0.40, y=ch.t + 14, cols=3)
    ch.save(out('Page008.svg'))


def page009():
    rows = loadcsv('stability.csv')
    if not rows:
        return
    conds = ['keep_all', 'keep_parent', 'fresh']
    ch = Chart('Figure 9. Initialisation strategy: stall rate', 'condition', 'rate35', (0, 3), (0, 12),
               xticks=[i + 0.5 for i in range(3)], xticklabels=conds,
               subtitle='bars: mean rate35 per condition; labels: n', h=560)
    ch.axes()
    bw = ch.pw / 3 * 0.45
    for i, c in enumerate(conds):
        v = [r for r in rows if r['condition'] == c]
        if not v:
            continue
        rate = sum(float(r['rate35']) for r in v) / len(v)
        ch.rect(ch.x(i + 0.5) - bw / 2, ch.y(min(12.0, rate)), bw, ch.y(0) - ch.y(min(12.0, rate)), fill=CASE_COL['B_51'], opacity=0.85)
        ch.text(ch.x(i + 0.5), ch.y(min(12.0, rate)) - 6, 'n=%d' % len(v), 10, 'middle', '#222')
    ch.save(out('Page009.svg'))


def page010():
    rows = ok(loadcsv('runs4.csv'))
    if not rows:
        return
    bad = [r for r in rows if int(r['y']) != int(r['pred_bin'])]
    ch = Chart('Figure 10. Failure cases (all misclassified runs)',
               'delta phase (ms, mod 50)', 'rate35', (0, 50), (0, 12),
               subtitle='red: predicted HIGH but true LOW; blue: predicted LOW but true HIGH; n=%d' % len(bad), h=560)
    ch.axes()
    for r in bad:
        d = r.get('delta_phase_ms')
        if not d:
            continue
        col = '#d1495b' if int(r['pred_bin']) == 1 else '#2f6fb3'
        ch.circle(ch.x(min(50.0, float(d))), ch.y(min(12.0, float(r['rate35']))), 4.0, fill=col, opacity=0.85)
    ch.save(out('Page010.svg'))


def main():
    page001()
    for f in (page002, page003, page004, page005, page006, page007, page008, page009, page010):
        try:
            f()
        except Exception as e:
            print('skip', f.__name__, repr(e))
    print('figures done')


if __name__ == '__main__':
    main()