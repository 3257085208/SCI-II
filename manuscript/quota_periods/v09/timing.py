"""Recompute from the independently verified table."""
from pathlib import Path
import zipfile,json,sys
import pandas as pd,numpy as np
import matplotlib.pyplot as plt
root=Path('../round9/results/LEC-069')
with zipfile.ZipFile(next(root.glob('*meta.zip'))) as z:
    source=pd.read_csv(z.open('summary.csv'))
    expected=json.loads(z.read('interaction.json'))
keys=['block','schedule','case']
d=pd.read_csv('data/r9_runs.csv')
pd.testing.assert_frame_equal(d[source.columns].sort_values(keys).reset_index(drop=True),source.sort_values(keys).reset_index(drop=True),check_dtype=False,check_exact=True)
p=d.pivot(index='block',columns=['schedule','case'],values='p99_ms')
l=np.log(p)
schedules=['fixed','alternating','sweep']
r=pd.DataFrame({s:l[s].T6-l[s].T0 for s in schedules})
for c in ['T0','T6']:r[c]=l['sweep',c]-l['alternating',c]
r['interaction']=r.sweep-r.alternating
np.testing.assert_allclose(r.interaction,r.T6-r.T0)
b=r.groupby(r.index//2).mean()
idx=np.random.default_rng(923).integers(0,10,(50000,10))
out=[]
for k in r:
    x=b[k].to_numpy()
    ci=np.exp(np.percentile(x[idx].mean(axis=1),[2.5,97.5]))
    loo=np.exp((x.sum()-x)/9)
    out.append([k,np.exp(x.mean()),*ci,(r[k]>0).sum(),(x>0).sum(),loo.min(),loo.max()])
np.testing.assert_allclose(out[-1][1:4],[expected['ratio'],*expected['ci']],rtol=1e-10)
a=pd.DataFrame(out,columns='contrast ratio lower upper above1_blocks above1_double leave_min leave_max'.split())
print(a.round(5).to_string(index=False))
print('double',np.exp(b.interaction).round(3).tolist())
print(d.groupby(['schedule','case'])[['p99_ms','sent40','done40']].median())
print('max',d[['dispatch99_ms','backlog_cycles','late_end']].max().to_dict())
for s in schedules:
    t=d[d.schedule==s].pivot(index='block',columns='case',values='done40')
    print(s,(t.T6<t.T0).sum(),(t.T6-t.T0).mean())
assert (r.interaction<0).sum()==12 and (b.interaction<0).sum()==9
for sign in [1,-1]:
    subset=d[d.direction==sign].block.unique()
    np.testing.assert_allclose(np.exp(r.loc[subset,'interaction'].mean()),expected['direction_'+str(sign)])
resp=d.pivot(index='block',columns=['schedule','case'],values='response99_ms')
resp_i=np.log((resp.sweep.T6/resp.sweep.T0)/(resp.alternating.T6/resp.alternating.T0))
print("dispatch-clock contrast",np.exp(resp_i.mean()))
blocks=np.exp(r).copy()
blocks['dispatch_interaction']=np.exp(resp_i)
blocks['direction']=d.groupby('block').direction.first()
blocks['double']=blocks.index//2
blocks['double_ratio']=np.exp(b.interaction).to_numpy().repeat(2)
blocks.to_csv('data/r9_ratios.csv')
d.groupby(['schedule','case']).agg(
    p25=('p99_ms',lambda x:x.quantile(.25)),median=('p99_ms','median'),
    p75=('p99_ms',lambda x:x.quantile(.75)),sent40=('sent40','median'),done40=('done40','median'),
    median_throttles=('child_nr_throttled','median'),median_throttled_us=('child_throttled_usec','median')
).to_csv('data/r9_summary.csv')
a.to_csv('data/r9_estimates.csv',index=False)

plt.rcParams.update({'svg.fonttype':'none','pdf.fonttype':42,'font.family':'Liberation Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False})
fig,axs=plt.subplots(1,2,figsize=(6.4,3),layout='constrained')
for ax,c,title in zip(axs,['T0','T6'],['A   50 ms child period','B   5 ms child period']):
    y=p.loc[:,[('alternating',c),('sweep',c)]].values
    ax.plot([0,1],y.T,color='#286983',alpha=.42,lw=1)
    ax.plot([0,1],np.exp(np.log(y).mean(0)),color='#b54822',marker='o',lw=2)
    ax.set(xticks=[0,1],xticklabels=['Alternating','Sweep'],xlim=(-.12,1.12),ylim=(0,p.max().max()*1.05))
    ax.set_title(title,fontsize=10)
    ax.grid(axis='y',alpha=.25)
axs[0].set_ylabel('Scheduled p99 (ms)')
for ext in ['pdf','svg']:fig.savefig('figures/Page007.'+ext)
