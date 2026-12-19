import numpy as np,pandas as pd
from pathlib import Path
out=[]
for node in ['LEC-069','LEC-058']:
 root=Path('../round18')
 data=root/'data'/node
 stages=pd.read_csv(root/'results'/node/'tracks/main/stages.csv')
 assert len(stages)==400
 ref=pd.read_csv(data/'ratio_bootstrap.csv')
 metrics=pd.read_csv(data/'arm_block_metrics.csv')
 closed=stages[stages['mode']=='Closed16']
 assert len(closed)==200
 for name,d,k,base in [('G4_p99_primary',stages,'lat_p99','Original'),('Gc_closed_p99',closed,'lat_p99','H5'),('Gc_closed_rate',metrics,'Gc_closed_rate','H5')]:
  y=np.log(d.pivot(index=['block','stage'] if k=='lat_p99' else 'block',columns='arm',values=k)).groupby(level=0).mean()
  v=(y.busy_only-y[base]).values
  assert len(v)==20 and np.isfinite(v).all()
  bs=np.random.default_rng(17018).choice(v,(20000,20)).mean(axis=1)
  a=np.exp([v.mean(),*np.quantile(bs,[.025,.975,.95,.05])])
  r=ref[(ref.metric==name)&(ref.contrast=='busy_only/'+base)].iloc[0]
  np.testing.assert_allclose(a,[r.geo_mean_ratio,r.ci95_lo,r.ci95_hi,r.upper95_one_sided,r.lower95_one_sided],atol=1e-10,rtol=0)
  out.append([node,name,base,*a])
pd.DataFrame(out,columns='node endpoint baseline ratio lo hi upper95 lower95'.split()).to_csv('formal.csv',index=False)
