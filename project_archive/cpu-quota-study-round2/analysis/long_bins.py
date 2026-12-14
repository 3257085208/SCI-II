#!/usr/bin/env python3
"""long_bins.py -- per-second max stall for the long-window runs (small CSV)."""
import csv
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from patterns import load, stalls_of  # noqa: E402
ROOT = os.path.dirname(HERE)
raw = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'data', 'raw', 'p10_long')
rows = []
for d in sorted(os.listdir(raw)):
    rd = os.path.join(raw, d)
    if not os.path.exists(os.path.join(rd, 'load.meta')):
        continue
    meta, tr, tc, mk = load(rd)
    ev = stalls_of(tr, tc)
    bins = max(1, int((tr[-1] - tr[0]) / 1e9))
    mx = [0.0] * bins
    for e in ev:
        b = min(bins - 1, int(e['start'] / 1000.0))
        mx[b] = max(mx[b], e['dur'])
    for b, v in enumerate(mx):
        rows.append({'run': d, 'second': b, 'max_ms': round(v, 3)})
out = os.path.join(ROOT, 'data', 'processed', 'p10_long_bins.csv')
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['run', 'second', 'max_ms'])
    w.writeheader(); w.writerows(rows)
print('wrote', len(rows), 'rows')
