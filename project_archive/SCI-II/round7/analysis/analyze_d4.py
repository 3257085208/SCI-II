#!/usr/bin/env python3
"""analyze_d4.py -- paired mitigation analysis for P40/P60."""
import csv, random, statistics, sys
def boot(v,n=30000,seed=424242,lo=2.5,hi=97.5):
    r=random.Random(seed); b=[]
    for _ in range(n):
        s=[v[r.randrange(len(v))] for _ in range(len(v))]; b.append(sum(s)/len(s))
    b.sort(); return b[int(lo/100*n)],b[int(hi/100*n)]
rows=list(csv.DictReader(open(sys.argv[1])))
by={}
for x in rows:
    if x.get('block') in ('',None): continue
    by.setdefault(int(x['block']),{})[x['case']]=x
print('runs',len(rows),'blocks',len(by))
for grp,base,mit,per in (('P40','P40base','P40mit',100000),('P60','P60base','P60mit',100000)):
    d=[];rat=[];dmax=[];norm=[]
    for b,dd in by.items():
        if base in dd and mit in dd:
            d.append(float(dd[mit]['rate35'])-float(dd[base]['rate35']))
            rat.append(float(dd[mit]['work'])/float(dd[base]['work']))
            dmax.append(float(dd[mit]['max'])-float(dd[base]['max']))
            norm.append((float(dd[mit]['max'])-float(dd[base]['max']))/per)
    if not d: continue
    lo,hi=boot(d); rlo,rhi=boot(rat)
    base_r=[float(dd[base]['rate35']) for dd in by.values() if base in dd]
    mit_r=[float(dd[mit]['rate35']) for dd in by.values() if mit in dd]
    print(grp,'n',len(d),'base_rate35',round(statistics.mean(base_r),3),'mit_rate35',round(statistics.mean(mit_r),3),
          'd_rate35',round(statistics.mean(d),3),'ci',[round(lo,3),round(hi,3)],
          'work',round(statistics.mean(rat),4),'ci',[round(rlo,4),round(rhi,4)],
          'd_max_ms',round(statistics.mean(dmax),2),'d_max_norm',round(statistics.mean(norm),4))
