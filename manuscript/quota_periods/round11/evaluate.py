"""Run from the kit directory with Python 3, numpy and pandas."""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
from replay import plan,BASE,Selector,CANDIDATES

def check(ok):
    if not ok: raise ValueError("invalid or incomplete replay")

def q(x,p=.99):
    a=np.asarray(x)
    if not len(a):return None
    k=int(p*len(a))
    return np.partition(a,k)[k]/1e6

def evaluate(root):
    formal=root.name=='formal'
    seconds=60 if formal else 15
    duration=seconds*10**9
    stages=[];events=[];runs=[]
    last=0
    for cfg in plan():
        b=cfg['block'];arm=cfg['arm']
        if not formal and (b or arm not in (['APC'] if root.name=='local' else ['APC','H5'])):continue
        path=root/('%02d_%s'%(b,arm))
        m=json.loads((path/'meta.json').read_text())
        check(m['cfg']==cfg and m['seconds']==seconds and m['mode']==root.name and m['start']>last)
        last=m['start']+duration*4
        if root.name!='local':check(m['version']=='v=8.0.2' and m['kernel'].startswith('6.12.107'))
        data=pd.read_csv(path/'requests.csv.gz',dtype='int64')
        j,k,i,a,s,e=data.values.T
        check(set(j)==set(range(4)) and (i%16==k).all() and (a<=s).all() and (s<=e).all() and (a//duration==j).all())
        check(len(m['events'])==seconds*4//5)
        sel=Selector(BASE);current='H5' if arm=='APC' else arm
        modes=[cfg['first'],'closed' if cfg['first']=='burst' else 'burst']*2
        for stage,mode in enumerate(modes):
            mask=j==stage
            if mode=='burst':
                ids=np.sort(i[mask])
                check(np.array_equal(ids,np.arange(seconds*3000)))
                x=i[mask]
                check(np.array_equal(a[mask]-duration*stage,x//600*200000000+(2*(x%600)+1)*40000000//1200))
            else:check((a[mask]==s[mask]).all())
            for c in range(16):
                idx=mask&(k==c)
                check(idx.any() and np.array_equal(i[idx],c+16*np.arange(idx.sum())))
                if mode=='closed':check((s[idx][1:]>=e[idx][:-1]).all())
            end=(stage+1)*duration
            stages.append(dict(block=b,arm=arm,stage=stage,mode=mode,n=int(mask.sum()),p99=q((e-a)[mask]),
                p999=q((e-a)[mask],.999),dispatch=q((s-a)[mask]),response=q((e-s)[mask]),
                rps=(mask&(e<end)).sum()/seconds,late=int((mask&(e>=end)).sum())))
            low=slow=0
            for w in range(stage*seconds//5,(stage+1)*seconds//5):
                ev=m['events'][w]
                t=w*5000000000
                done=mask&(e>=t)&(e<t+5000000000)
                n=int(done.sum());lat=q((e-a)[done])
                ref=BASE['refs'][mode]
                low=low+1 if n/5<.9*ref['rps'] else 0
                slow=slow+1 if lat is None or lat>2*ref['p99'] else 0
                unsafe=max(low,slow)>=2
                target=sel.step(mode,unsafe) if arm=='APC' and w+1<len(m['events']) else current
                check((ev['window'],ev['label'],ev['n'],ev['q99'],ev['unsafe'],ev['previous'],ev['target'])==
                      (w,mode,n,lat,unsafe,current,target))
                check(ev['at_ns']>=t+5000000000 and ev['cost_ns']>=0)
                events.append(dict(block=b,arm=arm,stage=stage,**ev,switched=current!=target,
                    rollback=current!=target and unsafe,decision_delay_ns=ev['at_ns']-t-5000000000,
                    scheduled_p99=q((e-a)[mask&(a>=t)&(a<t+5000000000)])))
                current=target
        def counter(key):
            return int(dict(l.split() for l in m[key].splitlines())['usage_usec'])
        runs.append(dict(block=b,arm=arm,cpu_us_including_warmup=counter('final')-counter('prior') if m['prior'] else None))
    df=pd.DataFrame(stages)
    for name,table in [('stages',df),('windows',pd.DataFrame(events)),('runs',pd.DataFrame(runs))]:
        table.to_csv(root/(name+'.csv'),index=False)
    if formal:compare(df).to_csv(root/'comparison.csv',index=False)
    if root.name=='pilot':
        burst=df[df['mode']=='burst']
        check(burst.dispatch.max()<40 and burst.late.sum()==0 and any(x['switched'] for x in events))
        (root/'PASS').write_text('pilot only\n')

def compare(df):
    rows=[]
    idx=np.random.default_rng(11060).integers(10,size=(50000,10))
    keys=['block','stage','mode']
    x=df.pivot(index=keys,columns='arm',values='p99')
    check(x.shape==(40,6) and not x.isna().any().any())
    best=x[list(CANDIDATES)].idxmin(axis=1)
    for metric in ['p99','p999','rps']:
        table=df.pivot(index=keys,columns='arm',values=metric)
        table['posthoc']=[r[best.loc[i]] for i,r in table.iterrows()]
        check((table>0).all().all())
        for mode in ['both','burst','closed']:
            z=table if mode=='both' else table.xs(mode,level='mode')
            for arm in z:
                v=np.log(z[arm]/z.H5).groupby(level='block').mean().values
                check(len(v)==10)
                lo,hi=np.exp(np.quantile(v[idx].mean(axis=1),[.025,.975]))
                rows.append([metric,mode,arm,np.exp(v.mean()),lo,hi])
    return pd.DataFrame(rows,columns=['metric','mode','arm','ratio_to_H5','lo','hi'])

if __name__=='__main__':
    check(sys.argv[1] in ['local','pilot','formal'])
    evaluate(Path(sys.argv[1]))
