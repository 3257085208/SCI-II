import numpy as np,csv,io,zipfile,hashlib,statistics as st,re
from pathlib import Path
from collections import defaultdict,Counter
files={p.name:p for p in Path('attachments').glob('*/*')}
raw={}
for l in files['SHA256SUMS.txt'].read_text().splitlines():
 h,n=l.split(); f=files[Path(n).name];assert hashlib.sha256(f.read_bytes()).hexdigest()==h
 z=zipfile.ZipFile(f)
 for p in z.namelist():
  if p.endswith('.bin'):raw[p]=z
print('hash ok',len(raw))
z=zipfile.ZipFile(files['review.zip'])
def off(p):
 a=np.frombuffer(raw[p].read(p),dtype='<i8').reshape(-1,2)
 return np.diff(a[:,0]-a[:,1])/1e6
data=[]
for p in z.namelist():
 if not p.endswith('_metrics.csv'):continue
 g=defaultdict(list); name=Path(p).name.split('_metrics')[0]
 for r in csv.DictReader(io.StringIO(z.read(p).decode())):
  k='data/raw/'+name+'/'+r['run_id']+'/load.bin'
  o=off(k);m=max(o);assert abs(m-float(r['off_max_ms']))<.001
  g[r['case']].append(m);data.append([name,r['case'],r['run_id'],round(m,4),sum(o>35),r['parent_throttled'],r['util']])
  if m>32 and r['child_max']=='25000 50000':print('long',data[-1],Counter(np.round(o[o>2])).most_common(5))
 print(name,sum(map(len,g.values())))
 for c,v in g.items():
  if len(v)>=5:print(c,len(v),np.round([min(v),st.median(v),max(v)],3))
with open('quota_review/check.csv','w') as f:
 w=csv.writer(f);w.writerow('batch case run max_off_ms count_over35 parent_throttled util'.split());w.writerows(data)
for p in raw:
 if 'ftrace' in p:
  t=raw[p].read(next(n for n in raw[p].namelist() if n.endswith('.txt'))).decode()
  d=[];a=None
  for l in t.splitlines():
   if 'sched_switch:' not in l:continue
   v=float(l.split(': sched_switch')[0].split()[-1])
   if 'prev_comm=cpu_load.elf ' in l:a=v
   if 'next_comm=cpu_load.elf ' in l and a:d.append((v-a)*1000);a=None
  print('trace',Counter(round(x) for x in d if x>10),max(d),max(off(p)))
