#!/usr/bin/env python3
"""agg3.py -- per-case summaries and paired A/B block differences with 95% CIs."""
import csv
import json
import math
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def t_ci(v):
    if len(v) < 2:
        return (float('nan'), float('nan'))
    m = sum(v) / len(v)
    se = statistics.stdev(v) / math.sqrt(len(v))
    return (m - 1.96 * se, m + 1.96 * se)


def boot_ci(v, n=4000, seed=7):
    if len(v) < 2:
        return (float('nan'), float('nan'))
    rnd = random.Random(seed)
    ms = []
    for _ in range(n):
        s = [v[rnd.randrange(len(v))] for _ in range(len(v))]
        ms.append(sum(s) / len(s))
    ms.sort()
    return (ms[int(0.025 * n)], ms[int(0.975 * n)])


def main():
    paths = sys.argv[1:] or [os.path.join(ROOT, 'data/processed/runs3_p1.csv'),
                             os.path.join(ROOT, 'data/processed/runs3_p2.csv')]
    rows = []
    for path in paths:
        if os.path.exists(path):
            rows += [r for r in csv.DictReader(open(path)) if r.get('status') == 'ok']
    cases = sorted(set(r['case'] for r in rows))
    out = {}
    for per in ('P1', 'P2', 'ALL'):
        sub = [r for r in rows if per == 'ALL' or r['period'].lower().endswith(per.lower())]
        if not sub:
            continue
        d = {'n': len(sub), 'by_case': {}, 'paired_AB': {}}
        for c in cases:
            v = [r for r in sub if r['case'] == c]
            if not v:
                continue
            rate = [float(r['rate35']) for r in v]
            mx = [float(r['max_meas_ms']) for r in v]
            layers = {k: sum(1 for r in v if r['layer_last3'] == k) for k in ('parent', 'child', 'balanced', 'none')}
            d['by_case'][c] = {
                'n': len(v), 'rate35_mean': round(statistics.mean(rate), 3),
                'rate35_median': round(statistics.median(rate), 3),
                'rate35_ci': [round(x, 3) for x in t_ci(rate)],
                'frac_ge6': round(sum(1 for x in rate if x >= 6) / len(rate), 3),
                'max_mean': round(statistics.mean(mx), 2),
                'max_max': round(max(mx), 2),
                'layers': layers,
                'util_mean': round(statistics.mean([float(r['util']) for r in v]), 5),
                'nsi_mean': round(statistics.mean([float(r['ns_per_iter']) for r in v]), 3) if v[0].get('ns_per_iter') else None,
            }
        pairs = {}
        for r in sub:
            if r['case'] in ('A_50', 'B_51'):
                pairs.setdefault((r['period'], r['block']), {})[r['case']] = r
        dr, dm = [], []
        for b, dd in sorted(pairs.items()):
            if 'A_50' in dd and 'B_51' in dd:
                dr.append(float(dd['B_51']['rate35']) - float(dd['A_50']['rate35']))
                dm.append(float(dd['B_51']['max_meas_ms']) - float(dd['A_50']['max_meas_ms']))
        d['paired_AB'] = {
            'n_pairs': len(dr),
            'd_rate35_mean': round(statistics.mean(dr), 3) if dr else None,
            'd_rate35_ci_t': [round(x, 3) for x in t_ci(dr)] if dr else None,
            'd_rate35_ci_boot': [round(x, 3) for x in boot_ci(dr)] if dr else None,
            'd_rate35_positive': sum(1 for x in dr if x > 0),
            'd_rate35_zero': sum(1 for x in dr if x == 0),
            'd_max_mean': round(statistics.mean(dm), 2) if dm else None,
            'd_max_ci_t': [round(x, 2) for x in t_ci(dm)] if dm else None,
        }
        out[per] = d
    with open(os.path.join(ROOT, 'data/processed/agg3.json'), 'w') as f:
        json.dump(out, f, indent=1)
    for per in out:
        print('==', per, 'n=', out[per]['n'])
        for c, v in out[per]['by_case'].items():
            print('  %-14s n=%2d rate35 mean=%.2f med=%.2f CI=%s max=%.1f/%.1f layers=%s' % (
                c, v['n'], v['rate35_mean'], v['rate35_median'], v['rate35_ci'], v['max_mean'], v['max_max'], v['layers']))
        print('  paired', out[per]['paired_AB'])


if __name__ == '__main__':
    main()
