#!/usr/bin/env python3
"""analyze_b1.py -- per-bin boundary profile from the stratified B1 experiment."""
import csv, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics5b import collect, dump_csv

R5 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B1 = os.path.join(R5, 'data/raw/b1')
OUT = os.path.join(R5, 'data/processed')
BINS = [('S1',8,10),('S2',10,12),('S3',20,23),('S4',23,25),('S5',25,25.5),('S6',25.5,26),
        ('S7',26,27),('S8',27,28),('S9',28,28.5),('S10',28.5,29),('S11',29,30),('S12',30,32)]

def cp_ci(k, n, alpha=0.05):
    """Exact Clopper-Pearson interval via bisection on the binomial CDF."""
    if n == 0:
        return (0.0, 1.0)
    def cdf(p, kk):
        return sum(math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(0, kk+1))
    def root(f):
        # f is decreasing in p (binomial CDF decreases with p)
        lo, hi = 1e-12, 1-1e-12
        if f(lo) < 0: return 1.0
        if f(hi) > 0: return 0.0
        for _ in range(100):
            mid = (lo+hi)/2
            if f(mid) > 0: lo = mid
            else: hi = mid
        return (lo+hi)/2
    lo = 0.0 if k == 0 else root(lambda p: cdf(p, k-1) - (1-alpha))
    hi = 1.0 if k == n else root(lambda p: cdf(p, k) - alpha)
    return (lo, hi)

rows = collect(B1)
cands = list(csv.DictReader(open(os.path.join(B1,'candidates.csv'))))
print('accepted', len(rows), 'candidates', len(cands))
out = []
for name, lo, hi in BINS:
    sel = [r for r in rows if r['phase'] is not None and lo <= r['phase'] < hi]
    n = len(sel); k = sum(1 for r in sel if r['rate35'] >= 6)
    ci = cp_ci(k, n)
    rec = {'bin':name,'lo':lo,'hi':hi,'n':n,'high':k,
           'high_frac':(k/n if n else ''),
           'ci_lo':round(ci[0],3),'ci_hi':round(ci[1],3),
           'rate35_mean':(sum(r['rate35'] for r in sel)/n if n else ''),
           'rate35_median':(sorted(r['rate35'] for r in sel)[n//2] if n else ''),
           'rate30_mean':(sum(r['rate30'] for r in sel)/n if n else ''),
           'rate40_mean':(sum(r['rate40'] for r in sel)/n if n else ''),
           'max_ms':(max(r['max_ms'] for r in sel) if n else ''),
           'util':(sum(r['util'] for r in sel)/n if n else ''),
           'phases':';'.join('%.3f' % r['phase'] for r in sorted(sel, key=lambda z: z['phase']))}
    out.append(rec)
    print('%-4s [%4.1f,%4.1f) n=%d HIGH=%d (%.0f%%) CI=[%.2f,%.2f] rate35mean=%.2f max=%.1f' % (
        name, lo, hi, n, k, (100*k/n if n else 0), ci[0], ci[1],
        (rec['rate35_mean'] if n else 0), (rec['max_ms'] if n else 0)))
dump_csv(out, os.path.join(OUT,'b1_bins.csv'))
dump_csv(rows, os.path.join(OUT,'b1_runs.csv'))
json.dump({'accepted':len(rows),'candidates':len(cands),'bins':out}, open(os.path.join(OUT,'b1_summary.json'),'w'), indent=1)