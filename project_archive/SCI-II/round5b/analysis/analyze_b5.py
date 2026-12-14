#!/usr/bin/env python3
"""analyze_b5.py -- independent validation: candidate vs T0 vs T1."""
import json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics5b import collect, dump_csv

R5 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B5 = os.path.join(R5, 'data/raw/b5')
OUT = os.path.join(R5, 'data/processed')
SEED = 424242

rows = collect(B5)
print('runs', len(rows))
by_block = {}
for r in rows:
    by_block.setdefault(r['block'], {})[r['case']] = r

def mean(xs):
    return sum(xs)/len(xs) if xs else float('nan')

def boot(vals, n=10000, seed=SEED, one_sided=False):
    rnd = random.Random(seed)
    bs = []
    for _ in range(n):
        s = [vals[rnd.randrange(len(vals))] for _ in range(len(vals))]
        bs.append(mean(s))
    bs.sort()
    return bs[int(0.05*n)], bs[int(0.95*n)]

def perm_p(vals, n=10000, seed=SEED):
    rnd = random.Random(seed)
    obs = abs(mean(vals)); cnt = 0
    for _ in range(n):
        s = [v if rnd.random() < 0.5 else -v for v in vals]
        if abs(mean(s)) >= obs: cnt += 1
    return (cnt+1)/(n+1)

res = {}
for c in ('CAND','T1'):
    d35, d40, d45, ratios, dmax, dut = [], [], [], [], [], []
    for b, d in by_block.items():
        if c in d and 'T0' in d:
            d35.append(d[c]['rate35']-d['T0']['rate35'])
            d40.append(d[c]['rate40']-d['T0']['rate40'])
            d45.append(d[c]['rate45']-d['T0']['rate45'])
            dmax.append(d[c]['max_ms']-d['T0']['max_ms'])
            dut.append(d[c]['util']-d['T0']['util'])
            if d['T0']['work_per_s'] > 0:
                ratios.append(d[c]['work_per_s']/d['T0']['work_per_s'])
    if not d35:
        continue
    m35 = mean(d35); lo35, hi35 = boot(d35)
    mr = mean(ratios); lo_r, hi_r = boot(ratios)
    res[c] = {'blocks':len(d35),'d_rate35':m35,'d_rate35_lo':lo35,'d_rate35_hi':hi35,'p_perm':perm_p(d35),
              'd_rate40':mean(d40),'d_rate45':mean(d45),'d_max':mean(dmax),'d_util':mean(dut),
              'work_ratio':mr,'ratio_lo90':lo_r,'ratio_hi90':hi_r}
    print('%-4s blocks=%d d_rate35=%+.2f [%+.2f,%+.2f] p=%.4f d_rate45=%+.2f work_ratio=%.4f [%.4f,%.4f]' % (
        c, len(d35), m35, lo35, hi35, res[c]['p_perm'], res[c]['d_rate45'], mr, lo_r, hi_r))
json.dump(res, open(os.path.join(OUT,'b5_summary.json'),'w'), indent=1)
