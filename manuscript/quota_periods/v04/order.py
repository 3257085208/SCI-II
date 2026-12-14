"""Post hoc sensitivity to planned ordering. No claims about actual order."""
import json
import numpy as np
import pandas as pd
r=pd.read_csv('data/redis.csv').set_index('run',verify_integrity=True)
frames=[]
for tag,plan in [('Burst','f1_async_burst'),('Poisson','f4_poisson')]:
 d=pd.DataFrame(json.load(open('data/'+plan+'.json'))['runs']).set_index('run_id',verify_integrity=True)
 assert (d.case==r.loc[d.index,'case']).all()
 d=d.join(r[['total_p99','child_thr','child_thr_us','parent_thr']]);d['traffic']=tag
 frames.append(d)
d=pd.concat(frames)
p=d.pivot(index=['traffic','block'],columns='case',values=['pos','total_p99'])
assert (p.pos.T0+p.pos.T6==1).all()
v=pd.DataFrame({'short_first':p.pos.T6==0,'ratio':p.total_p99.T6/p.total_p99.T0}).reset_index()
v.to_csv('data/order.csv',index=False)
for (g,k),u in v.groupby(['traffic','short_first']):
 x=u.ratio.to_numpy();j=np.random.default_rng(8800+int(k)).integers(len(x),size=(50000,len(x)))
 print(g,k,len(x),sum(x>1),x.mean(),np.quantile(x[j].mean(1),[.025,.975]))
m=d.groupby(['traffic','case'])[['child_thr','child_thr_us','parent_thr']].mean()
m['pooled_ms']=m.child_thr_us/m.child_thr/1000
m.to_csv('data/counters.csv');print(m)
