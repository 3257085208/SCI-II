from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd, numpy as np
plt.rcParams.update({'font.family':'DejaVu Serif','svg.fonttype':'none','pdf.fonttype':42})
a=pd.read_csv('data/effects.csv');d=pd.read_csv('data/episodes.csv')
fig,(ax,bx)=plt.subplots(1,2,figsize=(9,3.3),layout='constrained')
for i,(host,name,c,m) in enumerate([('LEC-069','EPYC','#155980','o'),('LEC-058','Xeon','#c44d11','s')]):
 for j,ref in enumerate(['H100','H5','Original']):
  q=a[(a.host==host)&(a.metric=='joint')&(a.reference==ref)].iloc[0]
  ax.errorbar(q.ratio,2-j+.12-i*.24,xerr=[[q.ratio-q.lo],[q.hi-q.ratio]],fmt=m,color=c,capsize=3,label=name if not j else None)
 for j,arm in enumerate(['Original','Sparse']):
  x=d[(d.host==host)&(d.arm==arm)].seconds_H100.sort_values().values
  assert len(x)==28
  bx.scatter(np.arange(28)+1,x,color=c,marker=m,s=23,facecolors=c if j else 'none',alpha=.85,label=name+' '+arm)
ax.axvline(1,color='0.5',ls='--',lw=1)
ax.set(title='(a) Three-mode comparison',yticks=[0,1,2],yticklabels=['Original','H5','H100'],xlabel='Sparse / reference p99 ratio',ylim=(-.45,2.45))
bx.set(title='(b) Closed-loop stages',ylabel='Time at H100 (s)',xlabel='Stage rank within each series',yticks=[0,14,28,42,56],ylim=(-3,60))
for x in (ax,bx):
 x.spines[['right','top']].set_visible(False)
 x.legend(loc='upper center',bbox_to_anchor=(.5,-.24),ncol=2,fontsize=8,frameon=False)
for ext in ['svg','pdf']:fig.savefig('figures/Page009.'+ext)
