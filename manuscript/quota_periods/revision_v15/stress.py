"""Synthetic offered times only. Pass the original Round 14 harness directory."""
import sys,csv,statistics
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from clients import ApcRateLiveController
T=60000
def pulses(p,w,phase,rate=3):
    n=int(rate*p)
    t=np.arange(-p,T+p,p)[:,None]+phase+(np.arange(n)+.5)*w/n
    return np.histogram(t[(t>=0)&(t<T)],bins=np.arange(0,T+1,20))[0]
def run(x):
    c=ApcRateLiveController()
    n=changes=0
    for v in x.reshape(-1,20):
        v=v.tolist()
        cv=statistics.pstdev(v)/np.mean(v) if sum(v) else 0
        target,info=c.step(0,sum(v),sum(i>0 for i in v)/20,cv,0,.4)
        n+=target=='H100'
        changes+=info['switched']
    return n,changes
with open('stress.csv','w',newline='') as f:
    out=csv.writer(f)
    out.writerow(['period_or_control','width_ms','offset_ms_or_seed','offers','windows','H100_targets','switches'])
    def emit(p,w,o,x):
        out.writerow([p,w,o,x.sum(),len(x)//20,*run(x)])
    for p in (150,200,250,350):
        for w in (10,40,80):
            for o in range(0,p,5):
                x=pulses(p,w,o)
                emit(p,w,o,x)
    for seed in range(40):
        for r in (500,3000):
            emit('poisson'+str(r),0,seed,np.random.default_rng(seed+r).poisson(r*.02,T//20))
        emit('150+250',40,seed*5,pulses(150,40,0,1.5)+pulses(250,40,seed*5,1.5))
import pandas as pd
d=pd.read_csv('stress.csv')
d['fraction']=d.H100_targets/d.windows
print(d.groupby(['period_or_control','width_ms']).fraction.agg(['min','mean','max']).round(4))
