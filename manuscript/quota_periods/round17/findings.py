from pathlib import Path
import pandas as pd,numpy as np,matplotlib.pyplot as plt
d=pd.read_csv('decisions.csv.gz')
assert len(d)==62720 and (d.guard==d.busy_only).all()
tr=pd.read_csv('traps.csv').query("rule=='guard'")
assert len(tr)==11 and (tr.first_h5_window==1).all()
assert (pd.read_csv('screen.csv').query("rule=='guard'").reference_match>=.95).all()
assert all((d[d.arm==k].target=='H100').eq(d[d.arm==k][k.lower()]).all() for k in ['Original','Sparse'])
plt.rcParams.update({'svg.fonttype':'none','font.family':'DejaVu Serif','pdf.fonttype':42})
fig,(ax,bx)=plt.subplots(1,2,figsize=(9,3.35),layout='constrained')
for i,(mode,col,desc) in enumerate([('B350','#155980','350 ms'),('B200','#c44d11','200 ms'),('Closed16','#197452','Closed')]):
 g=d[d['mode']==mode]
 x=np.sort(g.busy.values)
 ax.plot(x,np.arange(1,len(x)+1)/len(x),color=col,lw=2,label=desc)
 names=['Original','Sparse','Boundary','Guard']
 h=[g[k].mean() for k in ['original','sparse','boundary','guard']]
 bx.bar(np.arange(4)+(i-1)*.24,np.array(h if i<2 else [1-v for v in h])*100,.23,color=col,label=desc)
ax.axvline(.95,color='#555555',ls='--',lw=1)
ax.set(xlabel='Fraction of window with outstanding work',ylabel='Cumulative fraction',title='(a) Observed client activity',xlim=(0,1.02))
bx.set(xticks=range(4),xticklabels=names,ylim=(0,105),ylabel='Reference match (%)',title='(b) Decisions on fixed traces')
for a in [ax,bx]:
 a.legend(ncol=3,fontsize=8,loc='upper center',bbox_to_anchor=(.5,-.24),frameon=False)
 a.spines[['right','top']].set_visible(False)
for fmt in ['svg','pdf']:fig.savefig('Page010.'+fmt)
print(d.groupby(['node','mode']).busy.quantile([.05,.5,.95]).unstack())
