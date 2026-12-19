import pandas as pd,matplotlib.pyplot as plt
s=pd.read_csv('ratios.csv').query("node=='LEC-069' and contrast=='S3/S2'").set_index('span')
s=s.loc[['0-400ms','0-1s','1-5s','5-14s','14-28s','28-56s','full56s']]
plt.rcParams.update({'font.family':'DejaVu Serif','svg.fonttype':'none','pdf.fonttype':42})
fig,ax=plt.subplots(figsize=(6.6,3.2),layout='constrained')
ax.axvline(1,color='gray',ls='--',lw=1)
for y,v in enumerate(s.itertuples()):
 ax.errorbar(v.ratio,y,xerr=[[v.ratio-v.lo95],[v.hi95-v.ratio]],fmt='o',color='#b94d10' if y<2 else '#155980',capsize=3)
 ax.text(6.6,y,f'{v.ratio:.2f}',ha='right',va='center')
ax.set_yticks(range(7),['0–400 ms','0–1 s','1–5 s','5–14 s','14–28 s','28–56 s','Full 56 s'])
ax.set(xlim=(.5,6.8),ylim=(6.5,-.5),xlabel='Closed-loop p99 ratio (400 ms delay / immediate switch)',title='Scheduled return to H5 on LEC-069')
ax.spines[['right','top']].set_visible(False)
for ext in ('svg','pdf'):fig.savefig('Page012.'+ext)
