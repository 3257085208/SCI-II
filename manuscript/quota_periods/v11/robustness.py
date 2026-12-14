"""Alternative uncertainty summaries for ten complete reversed block pairs."""
import numpy as np,pandas as pd
from scipy.stats import t
runs=pd.read_csv('data/r9_runs.csv')
assert len(runs)==120 and (runs.requests==120000).all()
for k,g in runs.groupby(runs.block//2):
    arms=list(zip(g.schedule,g.case))
    assert len(arms)==12 and arms[:6]==arms[6:][::-1]
pivot=runs.pivot(index='block',columns=['case','schedule'],values='p99_ms')
dif=np.log(pivot.T6/pivot.T0)
x=(dif.sweep-dif.alternating).values.reshape(10,2).mean(1)
np.testing.assert_allclose(np.exp(x),pd.read_csv('data/r9_ratios.csv').double_ratio[::2])
lo,hi=t.interval(.95,9,loc=x.mean(),scale=x.std(ddof=1)/np.sqrt(10))
rows=[['Student t',np.exp(lo),np.exp(hi)]]
for n in [2,5]:
    idx=np.random.default_rng(805+n).integers(0,10,(50000,10//n))
    v=x[(idx[:,:,None]+np.arange(n))%10].mean(axis=(1,2))
    rows.append(['circular '+str(n),*np.exp(np.quantile(v,[.025,.975]))])
r=pd.DataFrame(rows,columns=['method','lower','upper'])
print(r);r.to_csv('data/r9_sensitivity.csv',index=False)
print('half estimates',np.exp(x.reshape(2,5).mean(1)))
