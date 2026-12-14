import matplotlib.pyplot as plt,numpy as np,pandas as pd
plt.rcParams.update({'font.family':'Liberation Sans','font.size':9,'axes.spines.right':False,'axes.spines.top':False,'svg.fonttype':'none','pdf.fonttype':42,'text.color':'#183044','axes.labelcolor':'#183044','axes.edgecolor':'#9caab2','xtick.color':'#415364','ytick.color':'#415364'})
navy,orange,teal='#254a72','#b84a22','#087870'
def save(i):
 for ext in ('pdf','svg'):plt.savefig('figures/Page%03d.%s'%(i,ext))
 plt.close()
d=pd.read_csv('data/cpu.csv');r=pd.read_csv('data/redis.csv');a=pd.read_csv('data/formal.csv')
fig,ax=plt.subplots(1,2,figsize=(6.25,2.65),layout='constrained')
for k,(b,title) in enumerate([('c1','A   LEC-005   /   30 blocks'),('c4b','B   LEC-069   /   20 blocks')]):
 u=d[d.batch==b].pivot(index='block',columns='case',values='rate35')[['T0','T3','T6']]
 p=ax[k];p.set_title(title,loc='left',fontsize=10,fontweight='bold');p.set_xticks(range(3),['50 ms','25 ms','5 ms']);p.set_xlabel('Child period');p.set_ylim(-.7,11.2);p.set_xlim(-.5,2.5);p.grid(axis='y',alpha=.2)
 for j,c in enumerate(u):
  v=u[c];p.scatter(j+np.linspace(-.14,.14,len(v)),v,s=10,color=navy,alpha=.7)
  p.plot([j-.23,j+.23],[v.mean()]*2,color=orange,lw=2)
  p.text(j,v.mean()+.6,'%.2f'%v.mean(),ha='center',color=orange)
ax[0].set_ylabel('Gaps over 35 ms per second');save(1)
fig,ax=plt.subplots(1,2,figsize=(6.25,2.8),layout='constrained')
for p,g,title in zip(ax,['F1','F4'],['A   Periodic bursts','B   Poisson arrivals']):
 u=r[r.experiment==g].copy();u['block']=u.run.str[:-2];u=u.pivot(index='block',columns='case',values='total_p99')
 p.set_title(title,loc='left',fontsize=10,fontweight='bold');p.set_xticks([0,1],['50 ms','5 ms']);p.set_xlim(-.22,1.22);p.set_xlabel('Child period');p.grid(axis='y',alpha=.2)
 for x,y in u.values:p.plot([0,1],[x,y],'.-',color=orange if y>x else teal,alpha=.61,lw=.8)
 print(g,u.median().tolist(),u.min().tolist(),u.max().tolist())
ax[0].set_ylabel('Scheduled-to-completion p99 (ms)');save(3)
fig,p=plt.subplots(figsize=(6.25,2.8),layout='constrained')
for y,(name,t) in enumerate(a.groupby(a.run.str[:-2],sort=False)):
 x,z=t.total_ms
 p.plot([x,z],[y,y],lw=2,color='#c8d5dd')
 for val,col,marker in [(x,navy,'o'),(z,orange,'D')]:p.scatter(val,y,color=col,marker=marker,s=25,label=('50 ms' if col==navy else '5 ms') if y==0 else None,zorder=3)
p.set_yticks(range(5),['Burst 00','Burst 20','Serial 00','Closed 16 / 00','Closed 16 / 20']);p.invert_yaxis();p.set_xlim(0,160);p.grid(axis='x',alpha=.25);p.set_xlabel('Trial p99 (ms)');p.legend(loc='lower right',frameon=False,ncol=2);save(2)
v=pd.read_csv('data/bounds.csv').sort_values('lower_pp')
fig,ax=plt.subplots(2,1,figsize=(6.25,4.25),layout='constrained')
for p,s,title in zip(ax,['','50'],['A   Above 35 ms','B   Above 50 ms']):
 lo=v['lower'+s+'_pp'];hi=v['upper'+s+'_pp'];x=np.arange(len(v))
 p.vlines(x,lo,hi,color=navy,lw=1.4);p.scatter(x,lo,color=orange,s=9,zorder=4);p.scatter(x,hi,color=navy,s=9)
 p.axhline(0,color='#657980',ls='--',lw=.9);p.set_title(title,loc='left',fontweight='bold',fontsize=10)
 p.set_xticks(x[::3],['%02d'%j for j in v.block.iloc[::3]]);p.set_xlim(-1,40);p.set_ylabel('Change (pp)');p.grid(axis='y',alpha=.15)
ax[1].set_xlabel('Block ID, ordered by the lower endpoint in panel A')
save(4)
pos=pd.read_csv('data/position.csv')
fig,axes=plt.subplots(1,2,figsize=(6.25,2.85),layout='constrained',sharey=True)
for p,b,title in zip(axes,['00','20'],['A   Block 00','B   Block 20']):
 for k,col,label in [('T0',navy,'50 ms'),('T6',orange,'5 ms')]:
  u=pos[pos.run=='f1_'+b+k];x=u.first_rank.values+14.5
  p.fill_between(x,u.p10.values,u.p90.values,alpha=.13,color=col)
  p.plot(x,u['median'],color=col,lw=1.6,label=label)
 p.axhline(35,color='#667680',linestyle='--',lw=.8)
 p.set_title(title,loc='left',fontweight='bold',fontsize=10)
 p.set_xlim(0,600);p.set_xticks([1,150,300,450,600]);p.set_xlabel('Scheduled position in the burst');p.grid(axis='y',alpha=.15)
axes[0].set_ylabel('Scheduled-to-completion time (ms)');axes[0].legend(frameon=False,loc='upper left')
save(5)
o=pd.read_csv('data/order.csv')
fig,ax=plt.subplots(1,2,figsize=(6.25,2.75),layout='constrained',sharey=True)
for p,g in zip(ax,['Burst','Poisson']):
 u=o[o.traffic==g]
 for k,col,lab in [(True,orange,'5 ms first'),(False,navy,'50 ms first')]:
  z=u[u.short_first==k];p.scatter(z.block,z.ratio,s=17,marker='o' if k else 'D',color=col,label=lab)
 p.axhline(1,color='#667680',lw=.8,ls='--');p.set_title(g,loc='left',fontsize=10,fontweight='bold')
 p.set_xlabel('Planned block number');p.grid(axis='y',alpha=.2)
ax[0].set_ylabel('Trial p99 ratio (5 ms / 50 ms)');ax[1].legend(frameon=False,loc='upper right')
save(6)
