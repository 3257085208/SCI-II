from pathlib import Path
import pandas as pd,numpy as np,json,zipfile
from window import schedule
rows=[]
for p in sorted(Path('../evidence/round8/raw/058').glob('raw_replication*.zip')):
 with zipfile.ZipFile(p) as z:
  for n in z.namelist():
   if not n.endswith('/requests.csv'):continue
   m=json.loads(z.read(n[:-12]+'client_meta.json'))
   x=pd.read_csv(z.open(n)).sort_values('rid')
   y=np.sort(x.done_ns.to_numpy()-m['t0_ns']-np.array([int(t*1e9) for t in schedule(m)]))
   rows.append([n.split('/')[-2],y[int(.99*len(y))]/1e6])
a=pd.DataFrame(rows,columns=['run','all_p99'])
a.to_csv('data/rep_all.csv',index=False)
w=a.assign(block=a.run.str[:-2],case=a.run.str[-2:]).pivot(index='block',columns='case',values='all_p99')
print((w.T6/w.T0).mean(),np.exp(np.log(w.T6/w.T0).mean()),sum(w.T6>w.T0))
