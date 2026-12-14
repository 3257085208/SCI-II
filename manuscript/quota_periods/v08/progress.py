from pathlib import Path
import numpy as np, pandas as pd, json
import matplotlib.pyplot as plt
plt.rcParams.update({'svg.fonttype':'none','pdf.fonttype':42,'font.family':'Liberation Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False})
d=pd.read_csv('data/bursts.csv')
d['block']=d.run.str.slice(3,5)
d['case']=d.run.str[-2:]
p=d.pivot(index=['block','burst'],columns='case',values=['finish_ms','done40','sent40'])
assert not p.isna().any().any()
v=p.groupby(level=0).median()
z=v.xs('T6',axis=1,level=1)-v.xs('T0',axis=1,level=1)
r=pd.read_csv('data/formal.csv')
r=r[r.run.str.startswith('f1_')].copy()
r['block']=r.run.str.slice(3,5)
r['case']=r.run.str[-2:]
q=r.pivot(index='block',columns='case',values='total_ms')
z['ratio']=q.T6/q.T0
plan=json.load(open('../v04/data/f1_async_burst.json'))['runs']
z['first']=[next(a['case'] for a in plan if a['block']==int(k) and a['pos']==0) for k in z.index]
assert len(z)==40 and z.notna().all().all()
z.to_csv('data/block.csv')
print('pairs',len(p),'max',d.finish_ms.max(),'late',sum(d.finish_ms>=200))
print(v.mean(),z.groupby('first').ratio.agg(['size','mean',lambda s:sum(s>1)]))
rng=np.random.default_rng(601)
for k in ['finish_ms','done40','sent40']:
 x=z[k].to_numpy()
 print(k,x.mean(),sum(x>0),sum(x<0),np.percentile(rng.choice(x,(50000,40)).mean(1),[2.5,97.5]))
print('loo',np.exp((np.log(z.ratio).sum()-np.log(z.ratio))/39).agg(['min','max']))
fig,axs=plt.subplots(1,3,figsize=(6.35,3.35),layout='constrained')
for ax,k,title in zip(axs,['sent40','done40','finish_ms'],['A   Sent by 40 ms','B   Replies by 40 ms','C   Last reply (ms)']):
 for a,b in v[k].values:ax.plot([0,1],[a,b],color='#206980',alpha=.36,lw=.9)
 ax.plot([0,1],v[k].mean(),color='#b54822',lw=2,marker='o',ms=4)
 ax.set_title(title,fontsize=10);ax.set_xticks([0,1],['50 ms','5 ms']);ax.set_xlim(-.16,1.16);ax.grid(axis='y',alpha=.2)
 if k!='finish_ms':ax.set_ylim(0,620)
for ext in ['pdf','svg']:fig.savefig('figures/Page003.'+ext)
rep=pd.read_csv('data/rep_bursts.csv')
rep['block']=rep.run.str.slice(4,6)
rep['case']=rep.run.str[-2:]
w=rep.pivot(index=['block','burst'],columns='case',values=['finish_ms','done40','sent40'])
assert not w.isna().any().any()
print('rep',len(w),rep.finish_ms.max(),(rep.finish_ms>=200).sum())
b=w.groupby(level=0).median()
print(b.mean(),(b.xs('T6',level=1,axis=1)-b.xs('T0',level=1,axis=1)).round(2))
fig,axes=plt.subplots(1,2,figsize=(6.35,2.95),layout='constrained',sharey=True)
for ax,pr,label in zip(axes,['','rep_'],['A   Primary guest','B   Second guest']):
 h=pd.read_csv('data/'+pr+'position.csv')
 for k,c,title in [('T0','#206980','50 ms'),('T6','#b54822','5 ms')]:
  a=h[h.run.str.endswith(k)].groupby('first_rank').over35.mean()*100
  print(label,k,a.iloc[[0,9,19]].round(1).tolist())
  ax.plot(a.index+14.5,a,color=c,label=title,marker='o',ms=3)
 ax.set_title(label,fontsize=10);ax.set_xlabel('Scheduled rank in batch');ax.set_xlim(0,600);ax.set_ylim(-2,102);ax.legend(frameon=False);ax.grid(alpha=.2)
axes[0].set_ylabel('Requests above 35 ms (%)')
for ext in ['pdf','svg']:fig.savefig('figures/Page004.'+ext)
for tag in ['f1','f4','f1r']:
 f=pd.read_csv('data/formal.csv')
 f=f[f.run.str.startswith(tag+'_')].copy()
 for k in ['response_ms','total_ms']:
  a=f.assign(id=f.run.str[:-2],case=f.run.str[-2:]).pivot(index='id',columns='case',values=k)
  y=np.log(a.T6/a.T0)
  print(tag,k,np.exp(y.mean()),np.exp((y.sum()-y)/(len(y)-1)).agg(['min','max']).tolist())
