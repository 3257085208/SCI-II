from pathlib import Path
import zipfile,io,csv,numpy as np,hashlib,itertools
from collections import Counter
from os import chdir
chdir(Path(__file__).resolve().parent)
files={}
for l in Path('SHA256SUMS.txt').read_text().splitlines():
 h,n=l.split();assert hashlib.sha256(Path(n).read_bytes()).hexdigest()==h
 z=zipfile.ZipFile(n)
 for p in z.namelist():files[p]=z
def get(k):return files[k].read(k)
def rows(k):return list(csv.DictReader(io.StringIO(get(k).decode())))
out=[];app=[]
for k in sorted(files):
 if k.endswith('/load.bin'):
  a=np.frombuffer(get(k),'<i8').reshape(-1,2)
  if k.startswith('traces/'):
   print(k,round(max(np.diff(a[:,0]-a[:,1]))/1e6,2));continue
  b,r=k.split('/')[2:4]
  if "data/processed/"+b+".csv" not in files:continue
  m=next(x for x in rows('data/processed/'+b+'.csv') if x['run_id']==r)
  for line in get(k[:-3]+'marks').decode().splitlines():
   i,t,u,*_=map(int,line.split());s=a[(a[:,0]>=t)&(a[:,0]<=u)]
   d=np.diff(s[:,0]-s[:,1])/1e6
   idx=np.where(d>35)[0];gap=np.diff(s[idx,0])/1e6
   out.append([b,r,m['case'],i,round(d.max(),3),len(idx),round(np.median(gap),3) if len(gap) else '',m['n35']])
 elif k.endswith('/latency.csv'):
  a=rows(k);v=[float(x['done_ms'])-float(x['planned_ms']) for x in a if x['status']=='ok']
  app.append([*k.split('/')[2:4],len(a),len(v),round(np.percentile(v,99),3)])
for name,header,L in [('runs','batch run case cycle max_ms n35 median_interval_ms reported_n35',out),('apps','batch run n ok p99_ms',app)]:
 with open(name+'.csv','w') as f:
  w=csv.writer(f);w.writerow(header.split());w.writerows(L)
print(len(set(tuple(x[:2]) for x in out)),len(out),len(app))
print([x for x in out if x[5] and x[0] not in ['p10_layers']][:16])
print([x for x in app if '100_' in x[1] and '11b' in x[0]])
for cap in [1,2]:
 v=[]
 for phi in range(100):
  p=c=0;w=[]
  for t in range(-2000,2000):
   if (t-phi)%100==0:p=min(p+50,cap*50)
   if t%50==0:c=min(c+25,cap*25)
   z=int(p>0 and c>0);p-=z;c-=z
   if t>=0:w.append(z)
  v.append(max(len(list(g)) for z,g in itertools.groupby(w) if not z))
 print(cap,Counter(v))
