#!/usr/bin/env python3
"""analyze_runs.py -- summarize every run of a round-2 batch into a CSV."""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from patterns import load, window, stalls_of, classify, quant  # noqa: E402


def one(rd):
    meta, tr, tc, marks = load(os.path.join(rd, 'load.meta') and (rd))
    tr, tc = window(tr, tc, marks)
    ev = stalls_of(tr, tc)
    wall = (tr[-1] - tr[0]) / 1e6 if len(tr) > 1 else 0
    p = classify([e['dur'] for e in ev], wall)
    cpu = (tc[-1] - tc[0]) / 1e6 if len(tc) > 1 else 0
    rj = json.load(open(os.path.join(rd, 'run.json')))
    spec = rj.get('spec', {})
    rec = {'run_id': rj.get('run_id'), 'case': spec.get('case'),
           'strategy': rj.get('strategy'), 'order': spec.get('order'), 'rep': spec.get('rep'),
           'parent_max': rj.get('effective', {}).get('parent_cpu_max', spec.get('parent_max')),
           'child_max': rj.get('effective', {}).get('child_cpu_max', spec.get('child_max')),
           'late_ms': spec.get('late_ms', ''), 'wait_ms': spec.get('wait_ms', ''),
           'cycles': spec.get('cycles', 1),
           'n': p.get('n', 0), 'kind': p.get('kind'), 'max_ms': p.get('max', 0),
           'n35': p.get('n35', 0), 'p10': p.get('p10', 0), 'p50': p.get('p50', 0), 'p90': p.get('p90', 0),
           'util': round(cpu / wall, 5) if wall else 0, 'wall_ms': round(wall, 1),
           'first_ms': round(ev[0]['start'], 1) if ev else '',
           'status': rj.get('status')}
    ps = rj.get('parent_stat') or {}; cs = rj.get('child_stat') or {}
    def dl(s, k):
        b, a = s.get('before') or {}, s.get('after') or {}
        return (a.get(k, 0) - b.get(k, 0)) if (b and a) else ''
    rec['p_thr'] = dl(ps, 'nr_throttled'); rec['c_thr'] = dl(cs, 'nr_throttled')
    return rec


def main():
    raw, out = sys.argv[1], sys.argv[2]
    rows = []
    for d in sorted(os.listdir(raw)):
        rd = os.path.join(raw, d)
        if os.path.isdir(rd) and os.path.exists(os.path.join(rd, 'load.meta')):
            try:
                rows.append(one(rd))
            except Exception as e:
                print('ERR', d, repr(e), file=sys.stderr)
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    from collections import Counter
    c = Counter((r['strategy'], r['kind']) for r in rows)
    print('runs=%d' % len(rows))
    for k in sorted(c):
        print('  %s %s: %d' % (k[0], k[1], c[k]))


if __name__ == '__main__':
    main()
