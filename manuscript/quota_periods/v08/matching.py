"""Count strict losses at 40 ms under three within-block matchings."""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

def max_pairs(a,b,strict):
    # Maximum number of disjoint a < b (or a <= b) pairs.
    a=np.sort(a)
    i=0
    for value in np.sort(b):
        if i==len(a): break
        if a[i]<value or (not strict and a[i]==value): i+=1
    return i

def bounds(a,b):
    return len(a)-max_pairs(b,a,False),max_pairs(a,b,True)

def check():
    from itertools import product,permutations
    for a in product(range(3),repeat=3):
        for b in product(range(3),repeat=3):
            v=[sum(x<y for x,y in zip(a,p)) for p in permutations(b)]
            assert bounds(a,b)==(min(v),max(v))

check()
rows=[]
for guest,prefix in [('Primary',''),('Second','rep_')]:
    d=pd.read_csv('data/'+prefix+'bursts.csv')
    for key,g in d.groupby(d.run.str[:-2]):
        x=g.assign(case=g.run.str[-2:]).pivot(index='burst',columns='case',values='done40')
        assert x.notna().all().all() and len(x) in (149,150)
        a,b=x.T6.to_numpy(),x.T0.to_numpy()
        lo,hi=bounds(a,b)
        losses=sum(a<b)
        assert lo<=losses<=hi
        rotations=[int(sum(a<np.roll(b,j))) for j in range(len(a))]
        expected=(a[:,None]<b).sum()/len(a)
        rows.append([guest,key,len(a),lo,losses,hi,sum(a==b),sum(a>b),np.median(a)-np.median(b),np.median(a-b),min(rotations),max(rotations),expected])
r=pd.DataFrame(rows,columns='guest block n minimum aligned maximum ties higher delta_medians median_delta rotation_min rotation_max expected'.split())
r.to_csv('data/matching.csv',index=False)
assert len(r)==60 and (r.delta_medians<0).all()
fig,axs=plt.subplots(1,2,figsize=(6.35,3.05),layout='constrained',sharey=True)
plt.rcParams.update({'svg.fonttype':'none','pdf.fonttype':42})
for ax,(guest,g) in zip(axs,r.groupby('guest')):
    print(guest,g.iloc[:,2:8].sum().to_dict())
    print('majorities',[(2*g[c]>g.n).sum() for c in ['minimum','aligned','maximum']], 'range',(g.aligned/g.n).agg(['min','max']).tolist())
    print(g.nsmallest(1,'aligned').to_string(index=False))
    print('rotation',g.rotation_min.sum(),g.rotation_max.sum(),g.expected.sum()/g.n.sum(),sum(g.rotation_min*2>g.n))
    xx=np.arange(len(g))
    ax.vlines(xx,100*g.minimum/g.n,100*g.maximum/g.n,color='#448596',lw=1.5)
    ax.scatter(xx,100*g.aligned/g.n,color='#b54822',s=9,zorder=3)
    ax.axhline(50,color='#596574',ls='--',lw=.9)
    ax.set(ylim=(0,104),xlabel='Block number',xticks=xx[::len(g)//5])
    ax.set_title(guest+' guest',fontsize=10)
    ax.tick_params(labelsize=8)
    ax.spines[['top','right']].set_visible(False)
axs[0].set_ylabel('Bursts with fewer replies (%)',fontsize=9)
for ext in ['pdf','svg']:fig.savefig('figures/Page006.'+ext)
