#!/usr/bin/env python3
"""recalc_b5_fixed.py -- rerun B5 statistics with correct CI conventions.
Two-sided 95% (2.5/97.5) for differences; one-sided 95% lower bound (5%) for ratios.
"""
import json, os, random, sys
sys.path.insert(0, '/root/cpu-quota-study-round5b/analysis')
from metrics5b import collect
R = '/root/cpu-quota-study-round5b'
rows = collect(os.path.join(R, 'data/raw/b5'))
by = {}
for r in rows:
    by.setdefault(r['block'], {})[r['case']] = r
def mean(xs): return sum(xs)/len(xs) if xs else float('nan')
def boot(vals, n=10000, seed=424242, lo_pct=2.5, hi_pct=97.5):
    rnd = random.Random(seed); bs=[]
    for _ in range(n):
        s=[vals[rnd.randrange(len(vals))] for _ in range(len(vals))]; bs.append(mean(s))
    bs.sort()
    return bs[int(lo_pct/100*n)], bs[int(hi_pct/100*n)]
def perm_p(vals, n=10000, seed=424242):
    rnd=random.Random(seed); obs=abs(mean(vals)); cnt=0
    for _ in range(n):
        s=[v if rnd.random()<0.5 else -v for v in vals]
        if abs(mean(s))>=obs: cnt+=1
    return (cnt+1)/(n+1)
out={}
for c in ('CAND','T1'):
    d35=[]; ratios=[]
    for b,d in by.items():
        if c in d and 'T0' in d:
            d35.append(d[c]['rate35']-d['T0']['rate35'])
            if d['T0']['work_per_s']>0: ratios.append(d[c]['work_per_s']/d['T0']['work_per_s'])
    lo,hi = boot(d35, lo_pct=2.5, hi_pct=97.5)
    rlo,rhi = boot(ratios, lo_pct=5, hi_pct=95)
    out[c]={'blocks':len(d35),'d_rate35':mean(d35),'ci95_lo':lo,'ci95_hi':hi,'p_perm':perm_p(d35),
            'work_ratio':mean(ratios),'one_sided_lower':rlo,'ratio_upper90':rhi}
json.dump(out, open('/tmp/b5_fixed.json','w'), indent=1)
print(json.dumps(out, indent=1))
