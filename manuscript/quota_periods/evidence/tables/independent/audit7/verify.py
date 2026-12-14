from zipfile import ZipFile
from collections import Counter
import csv,io,random,hashlib
import numpy as np
z=ZipFile('review_round7.zip')
p=ZipFile('round7_preflight.zip')
for f in [z,p,ZipFile('review_round7plus.zip'),ZipFile('round7plus_extension_preflight.zip')]:assert f.testzip()==None
for line in p.read('SHA256SUMS_PRE.txt').decode().splitlines():
 h,k=line.split();n=k.split(':')[-1]
 if any(n not in f.namelist() or hashlib.sha256(f.read(n)).hexdigest()!=h for f in [p,z]): print('mismatch',k)
def read(n):return list(csv.DictReader(io.StringIO(z.read('data/'+n+'.csv').decode())))
for n,k in [('all_runs','experiment'),('historical_manifest','status')]:print(n,Counter(r[k] for r in read(n)))
pairs=[];draw=[]
for name in ['d1','d2']:
 rows=read(name+'_runs');d={r['run'][:5]+r['case']:r for r in rows}
 assert len(d)==len(rows)
 b=sorted({r['run'][:5] for r in rows if all(r['run'][:5]+k in d for k in ['T0','T6'])})
 print(name,len(rows),len(b))
 def x(k):return np.array([[float(d[i+t][k]) for i in b] for t in ['T0','T6']])
 a,c=x('p99');u,v=x('frac35')
 for i,j in enumerate(b):pairs.append([j,a[i],c[i],c[i]/a[i],100*(v[i]-u[i])])
 rng=random.Random(424242)
 idx=np.array([[rng.randrange(len(b)) for _ in b] for _ in range(30000)])
 def stats(k,y):
  boot=y[idx].mean(1)
  print(k, np.round([y.mean(),*np.quantile(boot,[.025,.05,.975])],6))
 stats('p99 ratio',c/a);stats('p99 delta',c-a);stats('frac35 pp',100*(v-u))
 print('medians',np.median(x('p99'),axis=1),'wall',x('wall').mean(1))
 if name=='d1':
  print('send delay p99 median',np.median(x('backlog_p99'),axis=1),'child_thr',x('child_thr').mean(1),'parent',x('parent_thr').mean(1))
 else:
  for k in ['rps','n']:
   s,t=x(k);stats(k,t/s)
 L=np.log(c/a);draw.append((L.mean(),L[np.random.default_rng(42+len(draw)).integers(len(b),size=(50000,len(b)))].mean(1)))
print('exploratory ratio of ratios',np.exp(draw[0][0]-draw[1][0]),np.exp(np.quantile(draw[0][1]-draw[1][1],[.025,.975])))
with open('pairs.csv','w') as f:
 w=csv.writer(f);w.writerow(['block','T0_p99_ms','T6_p99_ms','ratio','delta_frac35_pp']);w.writerows(pairs)
plus=ZipFile('review_round7plus.zip')
for suffix in ['','_039','_018']:
 e=list(csv.DictReader(io.StringIO(plus.read('data/e1'+suffix+'.csv').decode())))
 print('E1',suffix or '_005',len(e),{k:round(float(np.mean([float(r['rate35']) for r in e if r['case']==k])),4) for k in ['T0','T6','T7']})
e=read('e2/phase_cm')
print('E2',len(e),Counter((x['pred'],x['obs']) for x in e))
print('E1 IDs',Counter(x['node'] for x in read('all_runs') if x['experiment']=='E1'))
print('D1 missing',set(x['run_id'] for x in __import__('json').loads(p.read('plans/d1_plan.json'))['runs'])-set(x['run'] for x in read('d1_runs')))
print('D1 positive deltas',sum(x[2]>x[1] for x in pairs[:19]))
for n in ['d3k1','d3k2','d3k3','d4','e3b']:
 rows=read(n) if n!='e3b' else list(csv.DictReader(io.StringIO(plus.read('data/e3b.csv').decode())))
 print(n,{k:(len(v),round(float(np.mean(v)),3)) for k in sorted(set(x['case'] for x in rows)) for v in [[float(r['rate35']) for r in rows if r['case']==k]]})
 if n=='d4':
  for p in ['P40','P60']:
   w={r['run']:float(r['work']) for r in rows}
   rng=random.Random(424242);idx=np.array([[rng.randrange(15) for _ in range(15)] for _ in range(30000)])
   stats(p,np.array([w[k.replace('base','mit')]/w[k] for k in sorted(w) if k.startswith(p+'base')]))
