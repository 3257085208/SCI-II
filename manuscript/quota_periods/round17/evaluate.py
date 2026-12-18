"""Retrospective policy screening. No latency counterfactuals."""
from pathlib import Path
import pandas as pd,numpy as np
from policy import Policy
z=pd.read_csv('features.csv.gz')
t=z[z.track=='transition'].copy().reset_index(drop=True)
keys=['node','block','arm']
t=t.sort_values(keys+['win_global']).reset_index(drop=True)
rules={r:(r,.95) for r in ('original','sparse','guard','busy_only','boundary')}
for th in [.8,.9,.99,1.]:
    rules['guard'+str(th)]=('guard',th)
for name in rules:
    decisions=[]; changes=[]
    for key,g in t.groupby(keys,sort=False):
        p=Policy(*rules[name])
        for r in g.itertuples():
            action,sw=p.step(r.n_offered/.4,r.f,r.cv,r.busy,r.end_count>0)
            decisions.append(action);changes.append(sw)
    t[name]=decisions;t[name+'_changed']=changes
for arm in ['Original','Sparse']:
    a=t[t.arm==arm]
    print('replay mismatches',arm,sum((a.target=='H100')!=a[arm.lower()]))
t.to_csv('decisions.csv.gz',index=False,compression={'method':'gzip','mtime':0})
rows=[]
for labels,g in t.groupby(['node','arm','mode']):
    for name in rules:
        rows.append([*labels,name,len(g),g[name].sum(),g[name].mean(),g[name+'_changed'].sum(),g.busy.mean(),g.busy.quantile(.05),g.busy.quantile(.95)])
pd.DataFrame(rows,columns='node arm mode rule n h100_n h100_fraction changes mean_busy p05_busy p95_busy'.split()).to_csv('by_arm.csv',index=False)
rows=[]
for (node,mode),g in t.groupby(['node','mode']):
    for name in rules:
        rows.append([node,mode,name,len(g),g[name].mean(),g[name+'_changed'].sum(),(1-g[name].mean()) if mode=='Closed16' else g[name].mean()])
m=pd.DataFrame(rows,columns='node mode rule windows h100_fraction switches reference_match'.split())
m.to_csv('screen.csv',index=False)
print(m.pivot(index=['node','mode'],columns='rule',values='reference_match').round(5).to_string())
ep=pd.read_csv('episodes.csv')
rows=[]
for e in ep[(ep.arm=='Sparse')&(ep.seconds_H100==56)].itertuples():
    g=t[(t.node==e.host)&(t.stage==e.stage)&(t.block==e.block)&(t.arm=='Sparse')]
    assert len(g)==140
    for name in rules:
        idx=np.flatnonzero(~g[name])
        rows.append([e.host,e.block,e.stage,e.p99,name,g.busy.iloc[0],g.busy.min(),g.busy.mean(),g[name].sum(),idx[0]+1 if len(idx) else 141])
tr=pd.DataFrame(rows,columns='node block stage measured_p99 rule first_busy min_busy mean_busy h100_targets first_h5_window'.split())
tr.to_csv('traps.csv',index=False)
print(tr[tr.rule=='guard'].to_string(index=False))
for name in rules:
    x=tr[tr.rule==name]
    assert len(x)==11
    print(name,'early H5',sum(x.first_h5_window<=2),'minimum reference agreement',m[m.rule==name].reference_match.min())
# Proxy matches for other tracks, kept separate.
for track in ['overhead','control200']:
    sub=z[z.track==track]
    print(track,sub.groupby(['node','mode']).busy.agg(['min','mean','max']))
