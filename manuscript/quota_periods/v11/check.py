"""Assert manuscript denominators, effect directions and reported magnitudes."""
import numpy as np,pandas as pd
from pathlib import Path
def load(k):return pd.read_csv('data/'+k+'.csv')
r=load('formal')
assert len(r)==160 and r.run.is_unique
for tag,n,h,geo,pre,m,late in [('f1',40,36,1.333,'',5992,0),('f1r',20,15,1.237,'rep_',2994,103),('f4',20,13,.926,None,None,None)]:
    g=r[r.run.str.startswith(tag+'_')]
    q=g.assign(block=g.run.str[:-2],case=g.run.str[-2:]).pivot(index='block',columns='case',values='total_ms')
    assert len(q)==n and (q.T6>q.T0).sum()==h and round(np.exp(np.log(q.T6/q.T0).mean()),3)==geo
    if pre is None:continue
    a=load(pre+'bursts')
    assert len(a)==2*m and (a.finish_ms>=200).sum()==late
    v=a.groupby('run').done40.median()
    assert np.all(v[v.index.str.endswith('T6')].values<v[v.index.str.endswith('T0')].values)
u=load('r9_runs')
assert len(u)==120 and u.requests.sum()==14400000
assert not u[['backlog_cycles','late_end','max_outstanding']].to_numpy().any()
for name in ['fixed','alternating','sweep']:
    x=u[u.schedule==name].pivot(index='block',columns='case',values=['done40','p99_ms'])
    assert len(x)==20 and (x.done40.T6<x.done40.T0).all() and (x.p99_ms.T6>x.p99_ms.T0).all()
assert all((Path('figures')/f'Page{i:03d}.{ext}').exists() for i in range(1,8) for ext in ['svg','pdf'])
print('PASS: initial burst, Poisson, carry-over, per-block directions, timing totals, figures')
