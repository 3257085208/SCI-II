import numpy as np,pandas as pd,sys,itertools
from pathlib import Path
root=Path(sys.argv[1])
rng=np.random.default_rng(1617)
out=[]; episodes=[]; totals=[]
for host in ['LEC-069','LEC-058']:
 def read(track,name):return pd.read_csv(root/'results'/host/'tracks'/track/(name+'.csv'))
 print(host)
 for track in ['transition','control200','overhead']:
  w,s,r=[read(track,n) for n in ['windows','stages','runs']]
  assert (w.window_class=='PURE').all() and w.win_global.notna().all()
  assert (s.groupby(['block','arm']).n.sum().sort_index()==r.set_index(['block','arm']).raw_records.sort_index()).all()
  totals.append([host,track,len(r),len(s),len(w),s.n.sum()])
  if track=='overhead':
   cpu=r.pivot(index='block',columns='arm',values='thread_cpu_ns')/1e6
   print('count-off ms', (cpu['count']-cpu['off']).mean())
   print('decision us',w.groupby('arm').decision_cost_ns.mean()/1e3)
   continue
  z=w[w['mode']=='B200'].pivot(index=['block','win_global'],columns='arm',values='target')
  print(track,'B200 differing targets',sum(z.Original!=z.Sparse),len(z))
  n=s.block.nunique()
  ids=rng.integers(n,size=(50000,n))
  signs=np.array(list(itertools.product([-1,1],repeat=n)))
  def calc(metric,a):
   for ref in ['H100','H5','Original']:
    if ref not in a:continue
    x=(a.Sparse-a[ref]).values
    bound=np.exp(np.quantile(x[ids].mean(1),[.025,.05,.975]))
    p=np.mean(abs(signs@x)>=abs(x.sum())-1e-10)
    out.append([host,track,metric,ref,len(x),np.exp(x.mean()),*bound,p,sum(x<0)])
  g=np.log(s.pivot(index=['block','mode','stage'],columns='arm',values='lat_p99')).groupby(level=[0,1]).mean()
  for m in s['mode'].unique():calc(m,g.xs(m,level='mode'))
  if track=='control200':continue
  calc('joint',g.groupby(level=0).mean())
  cl=w[w['mode']=='Closed16']
  calc('throughput',np.log(cl.groupby(['block','arm']).n_completed.sum().unstack()))
  for arm in ['Original','Sparse']:
   for (b,t),v in cl[cl.arm==arm].groupby(['block','stage']):
    v=v.sort_values('win_global')
    assert len(v)==140
    start=v.win_start_ns.iloc[0];end=start+56e9
    status=v.previous.iloc[0];initial=status
    prev=start; h=0; first=0 if status=='H5' else np.nan
    events=w[(w.block==b)&(w.arm==arm)&w.switched].sort_values('readback_ns')
    past=events[events.readback_ns<=start]
    status=past.target.iloc[-1] if len(past) else 'H5'
    initial=status; first=0 if status=='H5' else np.nan
    for row in events[(events.readback_ns>start)&(events.readback_ns<end)].itertuples():
     assert row.previous==status
     tm=min(end,row.readback_ns)
     if status=='H100':h+=tm-prev
     prev=tm;status=row.target
     if status=='H5' and np.isnan(first) and tm<end:first=(tm-start)/1e9
    if status=='H100':h+=end-prev
    val=s[(s.arm==arm)&(s.block==b)&(s.stage==t)].iloc[0]
    episodes.append([host,arm,b,t,initial,h/1e9,first,val.lat_p99,sum(v.target=='H100'),sum(v.previous=='H100'),sum((v.previous=='H100')&v.rollback)])
x=pd.DataFrame(out,columns='host track metric reference n ratio lo lower_one hi p below_one'.split())
x.to_csv('effects.csv',index=False)
e=pd.DataFrame(episodes,columns='host arm block stage initial seconds_H100 first_H5_s p99 target100 previous100 exits'.split())
e.to_csv('episodes.csv',index=False)
print(e.groupby(['host','arm']).agg({'seconds_H100':'mean','first_H5_s':'count','target100':'sum','previous100':'sum','exits':'sum'}).to_string())
print(e.groupby(['host','arm','initial']).seconds_H100.agg(['count','median','max']))
print(x[(x.metric.isin(['joint','throughput']))|(x.track=='control200')].round(5).to_string(index=False))
t=pd.DataFrame(totals,columns='host track runs stages windows requests'.split());t.to_csv('counts.csv',index=False);print(t.sum(numeric_only=True))
