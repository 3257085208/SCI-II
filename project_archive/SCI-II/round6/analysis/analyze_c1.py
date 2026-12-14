#!/usr/bin/env python3
"""analyze_c1.py -- C1-a (T3/T6 vs T0) and C1-b (P40/P60 mitigation) analysis."""
import csv, json, os, random, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics5b import collect, dump_csv
R6 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(R6,'data/raw/c1'); OUT = os.path.join(R6,'data/processed')
os.makedirs(OUT, exist_ok=True)
rows = collect(RAW)
print('runs', len(rows))
by_block = {}
for r in rows: by_block.setdefault(int(r['block']), {})[r['case']] = r
def mean(xs): return sum(xs)/len(xs) if xs else float('nan')
def boot(vals, n=10000, seed=424242, lo=2.5, hi=97.5):
    rnd=random.Random(seed); bs=[]
    for _ in range(n):
        s=[vals[rnd.randrange(len(vals))] for _ in range(len(vals))]; bs.append(mean(s))
    bs.sort(); return bs[int(lo/100*n)], bs[int(hi/100*n)]
def perm(vals, n=10000, seed=424242):
    rnd=random.Random(seed); obs=abs(mean(vals)); c=0
    for _ in range(n):
        s=[v if rnd.random()<0.5 else -v for v in vals]
        if abs(mean(s))>=obs: c+=1
    return (c+1)/(n+1)
def summary(cases, blocks, label):
    out=[]
    for c in cases:
        rs=[by_block[b][c] for b in blocks if c in by_block.get(b,{})]
        if not rs: continue
        out.append({'case':c,'n':len(rs),'util':round(mean([r['util'] for r in rs]),4),
                    'rate35':round(mean([r['rate35'] for r in rs]),3),'rate45':round(mean([r['rate45'] for r in rs]),3),
                    'max_ms':round(mean([r['max_ms'] for r in rs]),2),'work_per_s':round(mean([r['work_per_s'] for r in rs])),
                    'ctxt':round(mean([r['ctxt'] for r in rs if r['ctxt'] is not None])),
                    'us_per_work':round(mean([r['us_per_work'] for r in rs]),4)})
    print('==', label)
    for r in out: print(' ', r)
    return out
def paired(cases, blocks, label):
    res=[]
    for c in cases:
        d35=[]; d45=[]; ratios=[]; dmax=[]
        for b in blocks:
            d=by_block.get(b,{})
            if 'T0' in d and c in d:
                d35.append(d[c]['rate35']-d['T0']['rate35'])
                d45.append(d[c]['rate45']-d['T0']['rate45'])
                dmax.append(d[c]['max_ms']-d['T0']['max_ms'])
                if d['T0']['work_per_s']>0: ratios.append(d[c]['work_per_s']/d['T0']['work_per_s'])
        if not d35: continue
        lo,hi=boot(d35, lo=2.5, hi=97.5); rlo,_=boot(ratios, lo=5, hi=95)
        res.append({'case':c,'blocks':len(d35),'d_rate35':round(mean(d35),3),'ci_lo':round(lo,3),'ci_hi':round(hi,3),
                    'p_perm':round(perm(d35),5),'d_rate45':round(mean(d45),3),'d_max':round(mean(dmax),2),
                    'work_ratio':round(mean(ratios),4),'work_lower':round(rlo,4)})
    # Holm over the tested cases
    res.sort(key=lambda x:x['p_perm']); m=len(res)
    for i,x in enumerate(res): x['p_holm']=round(min(1.0,x['p_perm']*(m-i)),5)
    print('==', label, 'paired vs T0')
    for x in res: print(' ', x)
    return res
a_blocks=[b for b in by_block if b<100]; b_blocks=[b for b in by_block if b>=100]
summ_a=summary(['T0','T3','T6'], a_blocks, 'C1-a')
pair_a=paired(['T3','T6'], a_blocks, 'C1-a')
summ_b=summary(['P40base','P40mit','P60base','P60mit'], b_blocks, 'C1-b')
# C1-b paired: mit vs base within each parent group
res_b=[]
for grp,(base,mit) in {'P40':('P40base','P40mit'),'P60':('P60base','P60mit')}.items():
    d=[]
    for b in b_blocks:
        x=by_block.get(b,{})
        if base in x and mit in x: d.append(x[mit]['rate35']-x[base]['rate35'])
    if d:
        lo,hi=boot(d); res_b.append({'group':grp,'blocks':len(d),'d_rate35':round(mean(d),3),'ci_lo':round(lo,3),'ci_hi':round(hi,3),'p_perm':round(perm(d),5)})
print('== C1-b mit vs base'); [print(' ',x) for x in res_b]
dump_csv(rows, os.path.join(OUT,'c1_runs.csv'))
dump_csv(summ_a+summ_b, os.path.join(OUT,'c1_by_case.csv'))
dump_csv(pair_a+res_b, os.path.join(OUT,'c1_paired.csv'))
json.dump({'a':summ_a,'a_paired':pair_a,'b':summ_b,'b_paired':res_b}, open(os.path.join(OUT,'c1_summary.json'),'w'), indent=1)
