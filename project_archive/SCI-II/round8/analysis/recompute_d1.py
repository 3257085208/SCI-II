#!/usr/bin/env python3
"""recompute_d1.py -- corrected Round 7 D1 statistics (50000 bootstrap, p5 one-sided)."""
import csv, math, random, statistics
rows=list(csv.DictReader(open('/Users/marknkx/Desktop/论文/SCI-II/round7/data/d1_runs.csv')))
by={}
for r in rows:
    try: b=int(r['run'][3:5])
    except Exception: continue
    by.setdefault(b,{})[r['case']]=r
print('trials',len(rows),'blocks',len(by))
def boot(v,n=50000,seed=424242,lo=2.5,hi=97.5):
    rnd=random.Random(seed); b=[]
    for _ in range(n):
        s=[v[rnd.randrange(len(v))] for _ in range(len(v))]; b.append(sum(s)/len(s))
    b.sort(); return b[int(lo/100*n)], b[int(hi/100*n)], b[int(5/100*n)]
pairs=[(b,dd) for b,dd in by.items() if 'T0' in dd and 'T6' in dd]
print('complete pairs',len(pairs))
rat=[]; dl=[]; lr=[]; d35=[]; dback=[]; dresp=[]
for b,dd in pairs:
    t0,t6=dd['T0'],dd['T6']
    p99_0=float(t0['p99']); p99_6=float(t6['p99'])
    rat.append(p99_6/p99_0); dl.append(p99_6-p99_0); lr.append(math.log(p99_6/p99_0))
    d35.append(float(t6['frac35'])-float(t0['frac35']))
    dback.append(float(t6['backlog_p99'])-float(t0['backlog_p99']))
    dresp.append((float(t6['p99'])-float(t6['backlog_p99'])) - (float(t0['p99'])-float(t0['backlog_p99'])))
print('ratio mean %.4f median %.4f'%(statistics.mean(rat),statistics.median(rat)))
print('ratio CI', [round(x,4) for x in boot(rat)[:2]], 'p5', round(boot(rat)[2],4))
print('d_p99 mean %.2f CI %s'%(statistics.mean(dl), [round(x,2) for x in boot(dl)[:2]]))
print('log-ratio mean %.4f -> geom %.4f'%(statistics.mean(lr), math.exp(statistics.mean(lr))))
print('d_frac35 mean %.2f pp CI %s'%(statistics.mean(d35)*100, [round(x*100,2) for x in boot(d35)[:2]]))
print('d_backlog mean %.2f CI %s'%(statistics.mean(dback), [round(x,2) for x in boot(dback)[:2]]))
print('d_resp(approx) mean %.2f CI %s'%(statistics.mean(dresp), [round(x,2) for x in boot(dresp)[:2]]))
print('blocks with T6 p99 > T0:', sum(1 for b,dd in pairs if float(dd['T6']['p99'])>float(dd['T0']['p99'])), '/', len(pairs))
from collections import Counter
print('rows by experiment:', Counter(r['experiment'] for r in csv.DictReader(open('/Users/marknkx/Desktop/论文/SCI-II/round7/data/all_runs.csv'))))
