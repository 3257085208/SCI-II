#!/usr/bin/env python3
"""analyze_redis.py -- ECDF / tail metrics for one or more trials (block-aware)."""
import csv, glob, json, os, sys

def load(path):
    rows = list(csv.DictReader(open(path)))
    lat = sorted(int(r['latency_ns'])/1e6 for r in rows)
    n = len(lat)
    def q(p): return lat[min(n-1, int(p*n))]
    return {'n': n, 'p50': q(0.50), 'p90': q(0.90), 'p95': q(0.95), 'p99': q(0.99), 'p999': q(0.999),
            'max': lat[-1] if n else 0,
            'frac_gt35': sum(1 for x in lat if x > 35)/n if n else 0,
            'frac_gt50': sum(1 for x in lat if x > 50)/n if n else 0}

if __name__ == '__main__':
    d = sys.argv[1] if len(sys.argv) > 1 else '.'
    out = []
    for f in sorted(glob.glob(os.path.join(d, '*', 'requests.csv'))):
        r = load(f); r['trial'] = os.path.basename(os.path.dirname(f)); out.append(r); print(r)
    if out: json.dump(out, open(os.path.join(d, 'redis_trials.json'), 'w'), indent=1)