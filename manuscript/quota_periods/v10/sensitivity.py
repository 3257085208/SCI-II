"""Independent block bootstrap for descriptive guest contrasts."""
import numpy as np,pandas as pd
rng=np.random.default_rng(8612)
f=pd.read_csv('data/formal.csv')
out=[]
for metric in ['log_p99','reply_change']:
    samples=[]
    for guest,pre in [('f1',''),('f1r','rep_')]:
        if metric=='log_p99':
            a=f[f.run.str.startswith(guest+'_')].copy()
            a=a.assign(block=a.run.str[:-2],case=a.run.str[-2:]).pivot(index='block',columns='case',values='total_ms')
            x=np.log(a.T6/a.T0).values
        else:
            a=pd.read_csv('data/'+pre+'bursts.csv')
            a=a.groupby('run').done40.median()
            x=(a[a.index.str.endswith('T6')].values-a[a.index.str.endswith('T0')].values)
        assert len(x)==(40 if guest=='f1' else 20)
        samples.append(np.r_[x.mean(),rng.choice(x,(50000,len(x))).mean(axis=1)])
    for label,v in zip(['primary','second','contrast'],[*samples,samples[0]-samples[1]]):
        if metric=='log_p99':v=np.exp(v)
        out.append([metric,label,v[0],*np.percentile(v[1:],[2.5,97.5])])
o=pd.DataFrame(out,columns=['metric','target','estimate','lower','upper'])
print(o)
o.to_csv('data/guest.csv',index=False)
