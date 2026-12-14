"""Exploratory two periodic budgets, integer ns. No Linux-specific behavior."""
import csv
from pathlib import Path
from collections import Counter
base=Path(__file__).resolve().parent
def simulate(q,d,initial=0):
    # parent first refills at zero. child first refills at (-d) mod 50ms
    M=1000000
    next_p=0
    next_c=(-round(d*M))%(50*M)
    quota=round(q*M)
    c=quota*initial
    t=last=0
    gaps=[]
    while t<13000*M:
        if t==next_p:
            p=50*M
            next_p+=100*M
        if t==next_c:
            c=quota
            next_c+=50*M
        end=min(next_c,next_p,13000*M)
        work=min(end-t,p,c)
        if work:
            if t>last>=3000*M:gaps.append((t-last)/M)
            last=t+work
            c-=work
            p-=work
        t=end
    return sum(g>35 for g in gaps)/10,max(gaps,default=0)
import numpy as np,zipfile,glob,hashlib,io,json
r=zipfile.ZipFile('review.zip')
for line in r.read('SHA256SUMS_PRE.txt').decode().splitlines():
 h,n=line.split()
 if n not in r.namelist() or hashlib.sha256(r.read(n)).hexdigest()!=h: print('check',n)
ref={x['run_id']:x for x in csv.DictReader(io.StringIO(r.read('data/processed/r5a_reanalysis.csv').decode()))}
rows=[]
for f in glob.glob('raw*.zip'):
 z=zipfile.ZipFile(f)
 for n in z.namelist():
  if not n.endswith('/load.bin'):continue
  i=n.split('/')[-2]; b=ref[i];g=b['case'][0]
  read=lambda name:z.read(n[:-8]+name)
  meta=dict(l.split('=',1) for l in read('load.meta').decode().splitlines())
  t,c=np.frombuffer(read('load.bin'),'<i8').reshape(-1,2).T
  gap=np.diff(t-c)/1e6; dur=(t[-1]-t[0])/1e9;rate=sum(gap>35)/dur
  s=np.loadtxt(io.BytesIO(read('statmon.tsv')),skiprows=1)
  def phase(j,start,end):
   u=(s[:-1,j]+s[1:,j+1])[np.diff(s[:,3+3*j])==1]/2e6
   u=u[(u>=start)&(u<=end)]
   return np.angle(np.exp(2j*np.pi*u/50).mean())*50/(2*np.pi)
  d,e=[(phase(0,a,b1)-phase(1,a,b1))%50 for a,b1 in [(500,2800),(3100,12900)]]
  assert abs(d-float(b['delta_phase']))<.00006 and abs(rate-float(b['rate35']))<.00006 and abs(max(gap)-float(b['max_ms']))<.00051
  p=simulate(25 if g=='A' else 25.5,d)[0]
  counts=np.histogram((t[1:][gap>35]-t[0])/1e9,bins=np.arange(11))[0]
  rows.append([i,g,d,e,rate,max(gap),p,meta['got_cpu'],json.loads(read('run.json'))['started_wall'],*counts])
rows.sort()
assert len(set(x[0] for x in rows))==len(rows)==48
print(rows[0][8],rows[-1][8],Counter(x[7] for x in rows))
for g in 'AB':
 a=[x for x in rows if x[1]==g];print(g,Counter((x[6]>=6,x[4]>=6) for x in a),np.mean([abs(x[6]-x[4]) for x in a]))
for x in rows:
 if 25.5<x[2]<29 and x[1]=='B' or x[0]=='r017':print(x[0],round(x[2],3),round(x[3],3),*x[9:])
with open('audit.csv','w') as f:
 w=csv.writer(f);w.writerow('id group warm_phase measurement_phase rate35 max_ms M0_rate cpu start'.split()+[f's{i}' for i in range(10)]);w.writerows(rows)
