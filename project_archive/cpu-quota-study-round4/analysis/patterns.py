#!/usr/bin/env python3
"""patterns.py -- stall-pattern metrics for one round-2 run directory.

If the run has multiple measurement cycles (load.marks), the LAST cycle is
used, because that is the window after an internal state change.
"""
import array
import json
import os
import sys


def load(rd):
    meta = {}
    for line in open(os.path.join(rd, 'load.meta')):
        line = line.strip()
        if '=' in line:
            k, v = line.split('=', 1); meta[k] = v
    a = array.array('Q')
    path = os.path.join(rd, 'load.bin')
    with open(path, 'rb') as f:
        a.fromfile(f, os.path.getsize(path) // 8)
    marks = []
    mp = os.path.join(rd, 'load.marks')
    if os.path.exists(mp):
        for line in open(mp):
            parts = line.split()
            if len(parts) == 5:
                marks.append([int(x) for x in parts[1:]]);
    return meta, a[0::2], a[1::2], marks


def window(tr, tc, marks):
    if len(marks) < 2:
        return tr, tc
    s0, s1 = marks[-1][0], marks[-1][1]
    idx = [i for i in range(len(tr)) if s0 <= tr[i] <= s1]
    if len(idx) < 10:
        return tr, tc
    return tr[idx[0]:idx[-1] + 1], tc[idx[0]:idx[-1] + 1]


def stalls_of(tr, tc, thr=1_000_000):
    ev = []
    for i in range(1, len(tr)):
        dw = tr[i] - tr[i - 1]; dc = tc[i] - tc[i - 1]
        o = dw - dc
        if o > thr:
            ev.append({'start': (tr[i - 1] - tr[0]) / 1e6, 'end': (tr[i] - tr[0]) / 1e6,
                       'dur': o / 1e6})
    return ev


def quant(v, q):
    if not v:
        return 0.0
    s = sorted(v); k = (len(s) - 1) * q
    lo = int(k); hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def classify(d, wall_ms=5000.0):
    if not d:
        return {'kind': 'none', 'n': 0, 'max': 0.0}
    mx = max(d); p10, p50, p90 = quant(d, 0.1), quant(d, 0.5), quant(d, 0.9)
    n35 = sum(1 for x in d if x > 35)
    rate = len(d) / (wall_ms / 1000.0) if wall_ms else 0
    if mx > 35 and n35 >= 10:
        kind = 'long'
    elif rate > 25:
        kind = 'triple'
    elif (p90 - p10) > 8 and mx > 15:
        kind = 'asym'
    else:
        kind = 'normal'
    return {'kind': kind, 'n': len(d), 'max': round(mx, 2), 'n35': n35,
            'p10': round(p10, 2), 'p50': round(p50, 2), 'p90': round(p90, 2)}


def main():
    rd = sys.argv[1]
    meta, tr, tc, marks = load(rd)
    tr, tc = window(tr, tc, marks)
    ev = stalls_of(tr, tc)
    wall = (tr[-1] - tr[0]) / 1e6 if len(tr) > 1 else 0
    p = classify([e['dur'] for e in ev], wall)
    cpu = (tc[-1] - tc[0]) / 1e6 if len(tc) > 1 else 0
    p['util'] = round(cpu / wall, 5) if wall else 0
    p['first'] = round(ev[0]['start'], 1) if ev else None
    p['case'] = meta.get('label');
    print(json.dumps(p))


if __name__ == '__main__':
    main()
