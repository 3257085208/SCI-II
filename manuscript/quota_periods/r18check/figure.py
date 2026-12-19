import pandas as pd, matplotlib.pyplot as plt
s=pd.read_csv('summary.csv').query("candidate_entry=='all'")
plt.rcParams.update({'svg.fonttype':'none','font.family':'DejaVu Serif','pdf.fonttype':42})
fig,ax=plt.subplots(figsize=(6.6,2.75),layout='constrained')
for j,(node,name,c) in enumerate([('LEC-069','EPYC','#155980'),('LEC-058','Xeon','#b94d10')]):
 d=s[s.node==node].set_index('period').loc[['initial','first','full','after','late']]
 ax.errorbar(d.ratio,[i+.18*j for i in range(5)],xerr=[d.ratio-d.lo,d.hi-d.ratio],fmt='os'[j],capsize=3,color=c,label=name,ms=4)
ax.axvline(1,color='gray',ls='--',lw=1)
ax.set_yticks([i+.09 for i in range(5)],['0–0.4 s','0–1 s','0–56 s','1–56 s','28–56 s'])
ax.set(xlim=(.65,4.3),ylim=(4.6,-.5),xlabel='Closed-loop p99 ratio relative to fixed H5')
ax.legend(frameon=False,loc='lower right')
ax.spines[['right','top']].set_visible(False)
for ext in ('svg','pdf'):fig.savefig('../v20/figures/Page011.'+ext)
