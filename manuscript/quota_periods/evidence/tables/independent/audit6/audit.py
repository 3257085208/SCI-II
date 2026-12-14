from pathlib import Path
import numpy as np,hashlib,json,csv,io,zipfile,collections
files=list(Path('.').glob('*_*.zip'))
def get(n):return next(f for f in files if f.name.split('_',1)[1]==n)
for m in Path('.').glob('*SHA*.txt'):
 for line in m.read_text().splitlines():
  h,n=line.split()
  for f in files:
   if f.name.split('_',1)[1]==n and hashlib.sha256(f.read_bytes()).hexdigest()!=h:print('bad',f)
  get(n)
print('CRC',all(zipfile.ZipFile(f).testzip()==None for f in files),len(files))
rows=[]
for f in sorted(files):
 if '_raw_' not in f.name:continue
 z=zipfile.ZipFile(f)
 for n in z.namelist():
  if not n.endswith('/load.bin'):continue
  read=lambda k:z.read(n[:-8]+k)
  if n[:-8]+"run.json" not in z.namelist():print("no run",n,z.getinfo(n).file_size);continue
  a=json.loads(read('run.json'));s=a['spec'];i=a['run_id'];b=n.split('/')[-3];g=s['case'].replace('CAND','T6')
  if b=='c4' and i.startswith('n'):b='scan'
  if i.startswith('c1b'):b='c1b'
  m=dict(k.split('=',1) for k in read('load.meta').decode().splitlines())
  t,c=np.frombuffer(read('load.bin'),'<i8').reshape(-1,2).T
  gaps=np.diff(t-c)/1e6;duration=(t[-1]-t[0])/1e9
  d=None
  if g.startswith('T0') and n[:-8]+'statmon.tsv' in z.namelist():
   u=np.loadtxt(io.BytesIO(read('statmon.tsv')),skiprows=1)
   def phase(j):
    v=(u[:-1,j]+u[1:,j+1])[np.diff(u[:,3+3*j])==1]/2e6
    v=v[(v>=500)&(v<=2800)]
    if len(v)<8:return np.nan
    return np.angle(np.exp(2j*np.pi*v/50).mean())*50/(2*np.pi)
   d=(phase(0)-phase(1))%50
  rows.append([b,i,s.get('block'),g,np.sum(gaps>35)/duration,max(gaps),len(t)*int(m['iters_per_sample'])/duration,d,m['got_cpu']])
z=zipfile.ZipFile(get('review_round6b.zip'))
print(collections.Counter(x[0] for x in rows),[(x[0],x[1]) for x in rows if x[1].startswith("n")][:2])
for tag in ['069','058']:
 a=json.loads(z.read('data/result_LEC-'+tag+'.json'))
 print(tag,collections.Counter(k['phase'] is None for k in a['natural']))
 for x in a['natural']+a['blocks']:
  if tag=='058':rows.append(['intel'+('scan' if x['block']==None else ''),x['run'],x['block'],x['case'],x['rate35'],x['max'],x['work_per_s'],x['phase'],None])
  else:
   r=next((r for r in rows if r[0] in ("scan","c4b") and r[1]==x["run"]),None)
   assert r is not None
   assert abs(r[4]-x['rate35'])<.001 and abs(r[6]/x['work_per_s']-1)<.001
with open('runs.csv','w') as f:
 w=csv.writer(f);w.writerow('batch id block case rate35 peak work_s phase cpu'.split());w.writerows(rows)
print(collections.Counter(x[0] for x in rows))
for b in sorted(set(x[0] for x in rows)):
 a=[x for x in rows if x[0]==b]
 if b=='b1' or 'scan' in b:
  print(b,sum(x[4]>=6 for x in a),max(x[5] for x in a))
  if b=='b1':print(sorted((round(x[7],2),round(x[4],1)) for x in a if 25.5<x[7]<30))
  if b=='scan':print(sorted((round(x[7],2),round(x[4],1)) for x in a if x[4]>=6))
  continue
 if not any(x[3]=='T0' for x in a):continue
 def mat(g):return np.array([x[4:7] for x in sorted(a,key=lambda r:r[2]) if x[3]==g])
 t=mat('T0');idx=np.random.default_rng(42).integers(len(t),size=(30000,len(t)))
 for g in sorted(set(x[3] for x in a)):
  u=mat(g);ratio=u[:,2]/t[:,2];print(b,g,*np.round([u[:,0].mean(),u[:,1].mean(),ratio.mean(),np.quantile(ratio[idx].mean(1),.05)],4))
for group in [('scan',),('c4b',),('scan','c4b'),('b4','b5','c1')]:
 a=[x for x in rows if x[0] in group and x[3]=='T0']
 print(group,len(a),sum(not np.isfinite(x[7]) for x in a))
 for l,h in [(10,30),(9.5,25.5)]:
  print(l,h,collections.Counter((int(l<=x[7]<=h),int(x[4]>=6)) for x in a))
 if group==('scan','c4b'):print([(x[1],round(float(x[7]),2),round(float(x[4]),1)) for x in a if (10<=x[7]<=30)!=(x[4]>=6)])
