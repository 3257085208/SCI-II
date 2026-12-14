#!/usr/bin/env python3
"""app_analyze.py -- summarize Phase 11 latency files."""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def pct(v, q):
    if not v:
        return float('nan')
    s = sorted(v); k = min(len(s) - 1, int(q * len(s)))
    return s[k]


def main():
    raw = sys.argv[1]
    out_name = sys.argv[2] if len(sys.argv) > 2 else 'p11_app.csv'
    rows = []
    for d in sorted(os.listdir(raw)):
        lat = os.path.join(raw, d, 'latency.csv')
        meta = os.path.join(raw, d, 'meta.json')
        if not (os.path.exists(lat) and os.path.exists(meta)):
            continue
        m = json.load(open(meta))
        v, to = [], 0
        for r in csv.DictReader(open(lat)):
            if r['status'] == 'ok':
                v.append(float(r['latency_ms']))
            else:
                to += 1
        rows.append({'run': d, 'rate': m['rate'], 'late_ms': m.get('late_ms', -1),
                     'n': len(v) + to, 'ok': len(v), 'timeout': to,
                     'p50': round(pct(v, 0.5), 2), 'p90': round(pct(v, 0.9), 2),
                     'p99': round(pct(v, 0.99), 2), 'max': round(max(v), 2) if v else '',
                     'timeout_rate': round(to / (len(v) + to), 4) if (v or to) else 0,
                     'slo50_viol': round(sum(1 for x in v if x > 50) / len(v), 4) if v else 0})
    out = os.path.join(ROOT, 'data', 'processed', out_name)
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print('wrote p11_app.csv', len(rows), 'runs')


if __name__ == '__main__':
    main()
