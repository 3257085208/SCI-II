import matplotlib.pyplot as plt,numpy as np,pandas as pd
plt.rcParams.update({'svg.fonttype':'none','pdf.fonttype':42,'font.family':'Liberation Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False})
d=pd.read_csv('data/deadlines.csv')
fig,axs=plt.subplots(1,2,figsize=(6.35,3.05),layout='constrained',sharey=True)
out=[]
for (guest,g),ax in zip(d.groupby('guest'),axs):
 p=g.pivot(index=['ms','block'],columns='case',values='replies')
 assert p.notna().all().all()
 for k,c,label in [('T0','#206980','50 ms'),('T6','#b54822','5 ms')]:
  a=p[k].groupby(level=0).mean()
  ax.plot(a.index,a,color=c,label=label,marker='o',ms=3)
 ax.set_title(guest.capitalize()+' guest')
 ax.axvline(40,color='#7a8193',ls='--')
 ax.set_xlabel('Time from burst origin (ms)')
 ax.set_ylim(0,620);ax.grid(alpha=.15);ax.legend(frameon=False,loc='lower right')
 for t,b in p.groupby(level=0):
  delta=b.T6-b.T0
  out.append([guest,t,b.T0.mean(),b.T6.mean(),delta.mean(),(delta<0).sum(),(delta>0).sum()])
axs[0].set_ylabel('Replies per batch')
for ext in ['pdf','svg']:fig.savefig('figures/Page005.'+ext)
o=pd.DataFrame(out,columns='guest ms T0 T6 change fewer more'.split())
o.to_csv('data/profile.csv',index=False)
print(o[o.ms.isin([20,30,40,50,60,80,100,120,150])].round(2).to_string(index=False))
v=pd.read_csv('data/block.csv')
v=v[~v.block.isin([0,20])]
print(v[['finish_ms','done40','sent40']].mean(),np.exp(np.log(v.ratio).mean()),sum(v.ratio>1))
