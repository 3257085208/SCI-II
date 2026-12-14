from zipfile import ZipFile
import numpy as np, csv,json,glob,hashlib,io
from scipy.stats import binomtest,fisher_exact
r=ZipFile('review.zip')
for line in r.read('SHA256SUMS_PRE.txt').decode().splitlines():
 h,f=line.split()
 if f not in r.namelist() or hashlib.sha256(r.read(f)).hexdigest()!=h:print('missing or changed',f)
ref={x['run_id']:x for x in csv.DictReader(io.StringIO(r.read('data/processed/runs4.csv').decode()))}
p={};h=hashlib.sha256()
for l in ZipFile('raw_predictions.zip').read('predictions/predictions.jsonl').splitlines(True):
 x=json.loads(l);assert x['prev_predictions_sha256']==(h.hexdigest() if p else '')
 h.update(l);p[x['run_id']]=x
rows=[]
for file in sorted(glob.glob('raw_p[123]_*.zip')):
 z=ZipFile(file)
 for name in z.namelist():
  if not name.endswith('/run.json'):continue
  read=lambda f:z.read(name[:-8]+f)
  a=json.loads(read('run.json'));i=a['run_id'];x=p[i];b=ref[i];g=x['case'][0]
  def stats(f):
   t,c=np.frombuffer(read(f+'.bin'),'<i8').reshape(-1,2).T
   return int((np.diff(t-c)>35000000).sum()),(t[-1]-t[0])/1e9
  n,s=stats('load');w,_=stats('warm');y=int(n/s>=6)
  assert n==int(b['n35']) and y==int(b['y']) and int(w>0)==int(b['b5_warm_stall'])
  lead=(a['beacon']['mono_meas_start_ns']-x['prediction_mono_ns'])/1e6
  assert x['data_cutoff_mono_ns']<x['prediction_mono_ns'] and lead>0
  d=pred=-1
  if g<'F':
   t=np.loadtxt(io.BytesIO(read('statmon.tsv')),skiprows=1)
   t=t[(t[:,0]>=5e8)&(t[:,2]<=2.8e9)]
   def phase(j):
    u=(t[:-1,j]+t[1:,j+1])[np.diff(t[:,3+3*j])==1]/2e6
    return np.angle(np.exp(2j*np.pi*u/50).mean())*50/(2*np.pi)
   d=(phase(0)-phase(1))%50;pred=int(10<=d<=30)
  rows.append([i,g,b['period'],lead,d,pred,int(x['prediction']=='HIGH_STALL'),n/s,y,int(w>0),int(b['b4_parent_dominance']),x['delta_phase_ms']])
assert len(set(v[0] for v in rows))==len(p)==260
with open('audit.csv','w') as f:
 out=csv.writer(f);out.writerow('id group period lead_ms phase pred logged rate35 truth warm b4_reported logged_phase'.split());out.writerows(sorted(rows))
print('lead',min(v[3] for v in rows),max(v[3] for v in rows))
print('phase discrepancies',sum(v[5]!=v[6] for v in rows if v[5]>=0),sum(abs(v[4]-v[-1])>.0001 for v in rows if v[5]>=0))
for g in 'ABCDEFG':
 a=[v for v in rows if v[1]==g];print(g,len(a),sum(v[8] for v in a),sum(v[5]==1 for v in a),sum(v[5]==1 and v[8] for v in a))
 if g=='B':
  for j in [9,10]:
   win=sum(v[6]==v[8]!=v[j] for v in a);loss=sum(v[6]!=v[8]==v[j] for v in a);print(win,loss,binomtest(win,win+loss).pvalue)
  print([(v[2],v[-1]) for v in a if v[6]!=v[8]])
print(fisher_exact([[72,19],[0,149]]))
