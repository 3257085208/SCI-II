from pathlib import Path
import numpy as np,pandas as pd,sys,itertools
root=Path(sys.argv[1])
sys.path.insert(0,sys.argv[2])
from clients import ApcRateLiveController
rng=np.random.default_rng(1515)
idx=rng.integers(12,size=(50000,12))
signs=np.array(list(itertools.product([-1,1],repeat=12)))
out=[]
for host in ['LEC-069','LEC-058']:
 p=root/'results'/host/'tracks/A'
 s=pd.read_csv(p/'stages.csv')
 w=pd.read_csv(p/'windows.csv')
 r=pd.read_csv(p/'runs.csv')
 print(host,len(r),len(s),s.n.sum(),len(w))
 key=['block','arm','stage']
 assert (s.n==s.sched_n).all() and (s.stage_end_ns-s.stage_start_ns==60e9).all()
 assert not s.duplicated(key).any() and (w.groupby(key).size()==150).all()
 w=w.merge(s[key+['mode','stage_start_ns']],on=key,validate='many_to_one')
 assert (w.win_start_ns==w.stage_start_ns+w.win_global.mod(150)*400000000).all()
 print(s.groupby('mode').sched_rps.unique())
 for mode in ['B200','B350']:
  sub=w[w['mode']==mode]
  n=sub.groupby(['block','arm']).n_completed.sum().unstack()
  log=np.log(n.APC_sparse/n.APC_orig).values
  print(mode,'completion ratio, one-sided 95% lower',np.exp(log.mean()),np.exp(np.quantile(log[idx].mean(1),.05)))
  print('stage p99 geometric means',np.exp(np.log(s[s['mode']==mode].lat_p99).groupby(s.arm).mean()).round(2).to_dict())
 for mode in ['B350','B200','both']:
  g=s if mode=='both' else s[s['mode']==mode]
  a=np.log(g.pivot(index=['block','stage'],columns='arm',values='lat_p99')).groupby(level=0).mean()
  for base in ['APC_orig','H100']:
   x=(a.APC_sparse-a[base]).values
   lo,hi=np.exp(np.quantile(x[idx].mean(1),[.025,.975]))
   pv=np.mean(abs(signs@x)>=abs(x.sum())-1e-10)
   print(mode,base,*np.array([np.exp(x.mean()),lo,hi,pv]).round(5),sum(x<0))
   out.append([host,mode,base,np.exp(x.mean()),lo,hi,pv,sum(x<0)])
 for mode in ['B200','B350']:
  sub=w[w['mode']==mode]
  a=sub.pivot(index=['block','win_global'],columns='arm',values='target')
  b=sub.pivot(index=['block','win_global'],columns='arm',values='previous')
  print(mode,'mismatch target,previous',sum(a.APC_orig!=a.APC_sparse),sum(b.APC_orig!=b.APC_sparse))
  print(sub.groupby('arm').switched.sum().to_dict())
  if mode=='B200':
   z=s[s['mode']==mode].pivot(index=['block','stage'],columns='arm',values='lat_p99')
   print('B200 stage-specific ratios',np.exp(np.log(z.APC_sparse/z.APC_orig).groupby(level=1).mean()).round(3).to_dict())
 # Matched planned offers. Same controller state across all four stages.
 orig=w[w.arm=='APC_orig'].sort_values(['block','win_global'])
 pred=[]
 for row in r[r.arm=='APC_orig'].itertuples():
  ctrl=ApcRateLiveController()
  for st in s[(s.arm=='APC_orig')&(s.block==row.block)].sort_values('stage').itertuples():
   period=int(st.mode[1:])
   width=40
   frames=round(60000/period)
   start=np.arange(frames)*period
   offset=row.offset_us/1000%period
   starts=start+np.where(start+offset+width>60000,0,offset)
   times=starts[:,None]+(np.arange(3*period)+.5)*width/(3*period)
   counts=np.bincount((times.ravel()//20).astype(int),minlength=3000).reshape(-1,20)
   for i,c in enumerate(counts):
    t,info=ctrl.step(0,c.sum(),(c>0).mean(),c.std()/c.mean() if c.sum() else 0,0,.4)
    pred.append([row.block,150*st.stage+i,t,info['switched']])
 a=orig.merge(pd.DataFrame(pred,columns=['block','win_global','pred','change']),on=['block','win_global'],validate='one_to_one')
 a=a[a['mode']=='B350']
 print('matched B350 planned vs live',a.change.sum()/24,a.switched.sum()/24,(a.pred=='H100').mean(),(a.target=='H100').mean(),sum(a.pred!=a.target))
pd.DataFrame(out,columns='host mode baseline ratio lo hi signflip wins'.split()).to_csv('paired.csv',index=False)
