"""Usage: python compare.py path/to/round14 path/to/public/data/round14_results"""
from pathlib import Path
import sys, csv, hashlib
import numpy as np
import pandas as pd
sys.path.insert(0,sys.argv[1])
from clients import ApcRateLiveController
class Sparse(ApcRateLiveController):
    def classify(self,r,f,cv):
        if f>=.85:return 'closed'
        if f<=.72:return 'burst'
        return super().classify(r,f,cv)
def sequence(counts):
    controls=[ApcRateLiveController(),Sparse()]
    outcomes=[[],[]]
    for row in counts:
        f=np.mean(row>0)
        cv=row.std()/row.mean() if row.sum() else 0
        for c,out in zip(controls,outcomes):
            out.append(c.step(0,row.sum(),f,cv,0,.4)[0]=='H100')
    return [v for seq in outcomes for v in (sum(seq),sum(np.diff([False]+seq)))]
def pulses(p,w,o,rate=3):
    n=int(rate*p)
    x=(np.arange(-p,60000+p,p)[:,None]+o+(np.arange(n)+.5)*w/n).ravel()
    return np.bincount((x[(x>=0)&(x<60000)]//20).astype(int),minlength=3000).reshape(-1,20)
rows=[]
for p in (150,200,250,350):
    for w in (10,40,80):
        for o in range(0,p,5):
            x=pulses(p,w,o)
            rows.append([p,w,o,*sequence(x)])
for seed in range(40):
    for r in (25,50,100,500,3000):
        rows.append(['uniform'+str(r),0,seed,*sequence(np.random.default_rng(seed+r).poisson(r*.02,(150,20)))])
    rows.append(['mixed',40,seed*5,*sequence(pulses(150,40,0,1.5)+pulses(250,40,seed*5,1.5))])
df=pd.DataFrame(rows,columns='period width offset_or_seed original changes sparse new_changes'.split())
df.to_csv('synthetic.csv',index=False)
print(df.groupby(['period','width'],sort=False).mean().round(2).to_string())
stats=[]
root=Path(sys.argv[2])
for file in sorted(root.glob('LEC-*/tracks/*/windows.csv')):
    w=pd.read_csv(file)
    s=pd.read_csv(file.with_name('stages.csv'))
    for (arm,b),g in w[w.arm.isin(['APC_rate_1w','APC_combined'])].groupby(['arm','block']):
        mode=s[(s.arm==arm)&(s.block==b)].set_index('stage')['mode']
        a=ApcRateLiveController();c=Sparse()
        for row in g.sort_values('win_global').itertuples():
            inputs=(row.n,row.n_offered,row.active_slot_frac,row.slot_cv,row.q99_ms,.4)
            old=a.step(*inputs)[0]
            new=c.step(*inputs)[0]
            t=row.win_global*400
            true=mode[t//45000] if t//45000==(t+399)//45000 else 'mixed'
            stats.append([file.parts[-4],arm,b,row.win_global,true,row.target,old,new])
r=pd.DataFrame(stats,columns='node arm block window mode logged replay sparse'.split())
r.to_csv('shadow.csv',index=False)
print('mismatches',sum(r.logged!=r.replay),'changed',sum(r.logged!=r['sparse']))
