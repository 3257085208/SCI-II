from pathlib import Path
import pandas as pd,numpy as np,json
r=Path('../round19')
p=r/'processed'
rows=[];counts=[]
for f in sorted(r.glob('results/*/tracks/*/runs.csv')):
 x=pd.read_csv(f);node=x.node.iloc[0];t=x.track.iloc[0]
 a=json.loads((r/'audit'/f'{node}_{t}_verify.json').read_text())
 assert len(x)==a['runs'] and x.raw_records.sum()==a['raw_rows'] and a['mismatch_count']==0
 if not t.startswith('mechanism'):
  y=pd.read_csv(p/(t+'_block_metrics.csv')).query('node==@node')
  assert len(y)==len(x)==len(x.merge(y,on=['block','arm','order'],validate='1:1'))
 counts.append([node,t,len(x),a['raw_rows'],a['windows']])
def ratio(node,span,v,i,j):
 z=np.log(v[i]/v[j]).to_numpy()
 assert len(z)==20
 if not np.isfinite(z).all():
  rows.append([node,span,i+"/"+j,int(np.isfinite(z).sum()),*([np.nan]*5)])
  return
 b=np.random.default_rng(19100).choice(z,(20000,20)).mean(1)
 vals=np.exp([z.mean(),*np.quantile(b,[.025,.975,.05,.95])])
 rows.append([node,span,i+'/'+j,20,*vals])
for node in ['LEC-069','LEC-058']:
 aa=pd.read_csv(p/'b1_aa_block_metrics.csv').query('node==@node')
 ratio(node,'AA',aa.pivot(index='block',columns='arm',values='Gc_closed_p99'),'H5-A','H5-B')
 for span,g in pd.read_csv(p/'b3_switch_slice_stage_metrics.csv').query('node==@node').groupby('slice'):
  v=g.pivot(index='block',columns='arm',values='p99')
  for i in range(1,7):ratio(node,span,v,'S'+str(i),'S0')
  ratio(node,span,v,'S3','S2')
 m=pd.read_csv(p/'d_screen_block_metrics.csv').query('node==@node').pivot(index='block',columns='arm',values='Gc_closed_p99')
 assert m.shape==(4,10)
 for g in pd.read_csv(p/'d_screen_gate.csv').query('node==@node').itertuples():
  est=np.exp(np.log(m[g.candidate]/m.H5).mean())
  assert abs(est-g.closed_H5)<1e-8
  if g.candidate!='P0':assert est>1.05
pd.DataFrame(counts,columns='node track runs requests windows'.split()).to_csv('counts.csv',index=False)
s=pd.DataFrame(rows,columns='node span contrast pairs ratio lo95 hi95 lo90 hi90'.split())
s.to_csv('ratios.csv',index=False)
print(s.query("span=='AA' or (contrast=='S3/S2' and span in ['0-400ms','full56s','1-5s'])").round(4).to_string(index=False))
