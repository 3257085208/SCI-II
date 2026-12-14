#!/usr/bin/env python3
"""analyze_b4.py -- period-intervention experiment (T0..T7), block-paired vs T0."""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics5b import collect, dump_csv

R5 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B4 = os.path.join(R5, 'data/raw/b4')
OUT = os.path.join(R5, 'data/processed')
SEED = 424242
CASES = ['T0','T1','T2','T3','T4','T5','T6','T7']

rows = collect(B4)
print('runs', len(rows))
by_case = {}
for r in rows:
    by_case.setdefault(r['case'], []).append(r)

def mean(xs):
    return sum(xs)/len(xs) if xs else float('nan')

def cluster_boot(vals, n=10000, seed=SEED):
    rnd = random.Random(seed)
    m = mean(vals)
    bs = []
    for _ in range(n):
        s = [vals[rnd.randrange(len(vals))] for _ in range(len(vals))]
        bs.append(mean(s))
    bs.sort()
    return m, bs[int(0.025*n)], bs[int(0.975*n)]

def perm_p(vals, n=10000, seed=SEED):
    rnd = random.Random(seed)
    obs = abs(mean(vals))
    cnt = 0
    for _ in range(n):
        s = [v if rnd.random() < 0.5 else -v for v in vals]
        if abs(mean(s)) >= obs:
            cnt += 1
    return (cnt+1)/(n+1)

# per-case summary
summ = []
for c in CASES:
    rs = by_case.get(c, [])
    if not rs:
        continue
    summ.append({'case':c,'n':len(rs),
                 'util':mean([r['util'] for r in rs]),
                 'work_per_s':mean([r['work_per_s'] for r in rs]),
                 'us_per_work':mean([r['us_per_work'] for r in rs]),
                 'rate30':mean([r['rate30'] for r in rs]),
                 'rate35':mean([r['rate35'] for r in rs]),
                 'rate40':mean([r['rate40'] for r in rs]),
                 'rate45':mean([r['rate45'] for r in rs]),
                 'max_ms':mean([r['max_ms'] for r in rs]),
                 'longest_run_ms':mean([r['longest_run_ms'] for r in rs]),
                 'ctxt':mean([r['ctxt'] for r in rs if r['ctxt'] is not None]),
                 'migrations':mean([r['migrations'] for r in rs if r['migrations'] is not None]),
                 'steal':mean([r['steal'] for r in rs if r['steal'] is not None])})
dump_csv(summ, os.path.join(OUT,'b4_by_case.csv'))
for s in summ:
    print('%-3s n=%2d util=%.4f work/s=%9.0f us/work=%.3f rate35=%6.2f rate45=%5.2f max=%6.2f ctxt=%7.0f' % (
        s['case'], s['n'], s['util'], s['work_per_s'], s['us_per_work'], s['rate35'], s['rate45'], s['max_ms'], s['ctxt']))

# paired by block vs T0
by_block = {}
for r in rows:
    by_block.setdefault(r['block'], {})[r['case']] = r
pairs = []
for c in CASES:
    diffs35 = []; ratios = []; diffs45 = []
    for b, d in by_block.items():
        if 'T0' in d and c in d and c != 'T0':
            diffs35.append(d[c]['rate35'] - d['T0']['rate35'])
            diffs45.append(d[c]['rate45'] - d['T0']['rate45'])
            if d['T0']['work_per_s'] > 0:
                ratios.append(d[c]['work_per_s']/d['T0']['work_per_s'])
    if diffs35:
        m, lo, hi = cluster_boot(diffs35)
        p = perm_p(diffs35)
        pairs.append({'case':c,'n_blocks':len(diffs35),'d_rate35':m,'d_rate35_lo':lo,'d_rate35_hi':hi,
                      'p_perm':p,'ratio_work':mean(ratios),
                      'd_rate45':mean(diffs45)})
# Holm over T2..T6 on d_rate35 p-values
sub = [x for x in pairs if x['case'] in ('T2','T3','T4','T5','T6')]
sub.sort(key=lambda x: x['p_perm'])
m = len(sub)
for i, x in enumerate(sub):
    x['p_holm'] = min(1.0, x['p_perm']*(m-i))
dump_csv(pairs, os.path.join(OUT,'b4_paired.csv'))
print()
for x in pairs:
    print('%-3s blocks=%2d d_rate35=%+.2f [%+.2f,%+.2f] p=%.4f p_holm=%s work_ratio=%.4f d_rate45=%+.2f' % (
        x['case'], x['n_blocks'], x['d_rate35'], x['d_rate35_lo'], x['d_rate35_hi'], x['p_perm'],
        ('%.4f' % x['p_holm']) if 'p_holm' in x else '-', x['ratio_work'], x['d_rate45']))
