"""Run from v17 with the extracted Round 15 review directory as argument."""
import sys
from pathlib import Path
import numpy as np,pandas as pd,matplotlib.pyplot as plt
plt.rcParams.update({'svg.fonttype':'none','font.family':'DejaVu Serif','pdf.fonttype':42})
a=pd.read_csv('data/paired.csv')
blocks=[]
fig,(ax,bx)=plt.subplots(1,2,figsize=(9.1,3.35),layout='constrained',width_ratios=[1,1.16])
for j,host in enumerate(['LEC-069','LEC-058']):
 p=Path(sys.argv[1])/'results'/host/'tracks/A'
 s=pd.read_csv(p/'stages.csv')
 w=pd.read_csv(p/'windows.csv')
 assert len(s)==240 and s.n.sum()==43146000 and len(w)==36000
 if j==0:
  for arm,col,label in [('APC_orig','#155980','Original'),('APC_sparse','#c44d11','Sparse')]:
   v=w[(w.block==0)&(w.stage==1)&(w.arm==arm)].sort_values('win_global').iloc[:28]
   ax.stairs((v.previous=='H100').astype(int).values+(.045 if arm=='APC_sparse' else 0),np.arange(29)*.4,baseline=None,color=col,label=label,lw=1.7)
 for k,(m,ref) in enumerate([('B350','APC_orig'),('B200','APC_orig'),('B350','H100'),('both','APC_orig')]):
  d=s if m=='both' else s[s['mode']==m]
  x=np.log(d.pivot(index=['block','stage'],columns='arm',values='lat_p99')).groupby(level=0).mean()
  z=np.exp(x.APC_sparse-x[ref])
  q=a[(a.host==host)&(a['mode']==m)&(a.baseline==ref)].iloc[0]
  assert len(z)==12 and abs(np.exp(np.log(z).mean())-q.ratio)<1e-8
  blocks.extend((host,m,ref,i,v) for i,v in z.items())
  bx.errorbar(q.ratio,3-k+.12-j*.24,xerr=[[q.ratio-q.lo],[q.hi-q.ratio]],fmt=['o','s'][j],color=['#155980','#c44d11'][j],capsize=3,label=None if k else ['EPYC','Xeon'][j])
ax.set(yticks=[0,1],yticklabels=['5','100'],ylim=(-.18,1.25),xticks=[0,2.8,5.6,8.4,11.2],xlabel='Time into stage (s)',ylabel='Period (ms)',title='(a) 350 ms bursts on EPYC')
bx.axvline(1,color='0.4',ls='--')
bx.set(yticks=range(4),yticklabels=['Both / original','350 / H100','200 / original','350 / original'],xlabel='Sparse / reference p99',title='(b) Paired latency ratios',ylim=(-.45,3.5))
for x in (ax,bx):
 x.legend(loc='upper center',bbox_to_anchor=(.5,-.25),ncol=2,frameon=False)
 x.spines[['right','top']].set_visible(False)
for e in ('pdf','svg'):fig.savefig('figures/Page008.'+e)
pd.DataFrame(blocks,columns=['host','mode','reference','block','ratio']).to_csv('data/round15_blocks.csv',index=False)
