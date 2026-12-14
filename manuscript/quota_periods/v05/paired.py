import matplotlib.pyplot as plt,numpy as np,pandas as pd
plt.rcParams.update({'font.family':'Liberation Sans','font.size':9,'axes.spines.right':False,'axes.spines.top':False,'svg.fonttype':'none','pdf.fonttype':42,'text.color':'#183044','axes.labelcolor':'#183044','axes.edgecolor':'#9caab2','xtick.color':'#415364','ytick.color':'#415364'})
navy,orange,teal='#254a72','#b84a22','#087870'
def save(i):
 for ext in ('pdf','svg'):plt.savefig('figures/Page%03d.%s'%(i,ext))
 plt.close()
x=pd.read_csv('extra.csv')
assert len(x)==200 and x.run.is_unique
get=x[x.run.str.startswith('f6')]
print('GET',get.bulk_headers.sum(),get.n.sum())
print(x[x.invalid>0][['run','invalid']])
d=pd.concat([pd.read_csv('../formal/requests_summary.csv'),x[x.invalid==0]])
rng=np.random.default_rng(712)
rows=[]
boot=[]
fig,ax=plt.subplots(figsize=(6.25,3.3),layout='constrained')
for i,g in enumerate(['f1','f4','f1r','f2','f3c1','f3c4','f3c16','f3c32']):
 a=d[d.run.str.startswith(g+'_')].copy()
 a['block']=a.run.str[:-2]
 a['case']=a.run.str[-2:]
 b=a.pivot(index='block',columns='case',values='total_ms')
 print(g,b[b.isna().any(axis=1)].index.tolist())
 b=b.dropna()
 v=np.log(b.T6/b.T0).values
 z=rng.choice(v,(50000,len(v))).mean(axis=1)
 boot.append(z)
 lo,hi=np.exp(np.percentile(z,[2.5,97.5]))
 r=np.exp(v.mean())
 rows.append([g,len(v),b.T0.median(),b.T6.median(),r,lo,hi,(v>0).sum()])
 ax.plot([lo,hi],[-i,-i],color=navy,lw=2)
 ax.scatter(r,-i,color=orange,zorder=4)
ax.set_xscale('log')
ax.set_xticks([.5,1,2,4,6],['0.5','1','2','4','6'])
ax.minorticks_off()
ax.axvline(1,ls='--',color=teal)
ax.set_yticks(-np.arange(8),['Burst','Poisson','Burst, second guest','Serial burst','Closed, 1','Closed, 4','Closed, 16','Closed, 32'])
ax.set_xlabel('Geometric mean of paired p99 ratios (5 ms / 50 ms)')
ax.set_ylim(-7.6,.6)
save(2)
o=pd.DataFrame(rows,columns='group pairs median0 median6 ratio low high higher'.split())
o.to_csv('results.csv',index=False)
print(o.round(4).to_string(index=False))
print('interaction',rows[0][4]/rows[1][4],np.exp(np.percentile(boot[0]-boot[1],[2.5,97.5])))
