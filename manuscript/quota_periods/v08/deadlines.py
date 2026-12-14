"""Completion profiles for complete batches only. One median per run."""
from window import schedule
from pathlib import Path
import numpy as np,pandas as pd,zipfile,json
deadlines=np.arange(10,201,10)
rows=[]
for guest,pattern in [('primary','069/raw_async*.zip'),('second','058/raw_replication*.zip')]:
 for p in sorted(Path('../evidence/round8/raw').glob(pattern)):
  with zipfile.ZipFile(p) as z:
   for path in z.namelist():
    if not path.endswith('/requests.csv'): continue
    run=path.split('/')[-2]
    meta=json.loads(z.read(path[:-12]+'client_meta.json'))
    assert (meta['period_ms'],meta['active_ms'],meta['rate_avg'],meta['lua_iters'])==(200,40,3000,10000)
    x=pd.read_csv(z.open(path),usecols=['rid','done_ns']).sort_values('rid')
    assert np.array_equal(x.rid,np.arange(len(x)))
    times=np.array([int(t*1e9) for t in schedule(meta)])
    assert len(x)==len(times)
    starts=np.arange(0,len(x)-599,600)
    starts=starts[(times[starts]>=5e9)&(times[starts+599]<35e9)]
    latency=((x.done_ns.to_numpy()-meta['t0_ns'])[starts[:,None]+np.arange(600)]-times[starts,None]+40000000/1200)/1e6
    for t in deadlines:
     rows.append([guest,run,run[:-2],run[-2:],t,np.median((latency<=t).sum(axis=1))])
d=pd.DataFrame(rows,columns='guest run block case ms replies'.split())
d.to_csv('data/deadlines.csv',index=False)
