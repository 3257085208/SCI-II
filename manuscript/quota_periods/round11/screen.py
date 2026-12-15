from pathlib import Path
import numpy as np,pandas as pd,json,zipfile
with zipfile.ZipFile(next(Path('../round10/results/LEC-069').glob('*meta.zip'))) as z:
    d=pd.read_csv(z.open('summary.csv'))
    expected=json.loads(z.read('analysis.json'))
assert len(d)==400
t=d.pivot(index='block',columns=['work','case'],values='p99')
candidates=['H5','H10','H25','H50','H100']
modes=['burst','closed']
def interval(x):
    a=np.asarray(x).reshape(-1,2).mean(1)
    ids=np.random.default_rng(10077).integers(0,len(a),(50000,len(a)))
    return np.exp([a.mean(),*np.percentile(a[ids].mean(1),[2.5,97.5])])
out={}
for w in modes+['nginx','get']:out[w]=np.log(t[w].H5/t[w].H50)
out['equal_hierarchy']=np.log(t.burst.E5/t.burst.E50)
out['single']=np.log(t.burst.S5/t.burst.S50)
out['parent_interaction']=out['equal_hierarchy']-out['single']
out['headroom_interaction']=out['burst']-out['equal_hierarchy']
for key,v in out.items():np.testing.assert_allclose(interval(v),expected[key])
train=np.log(t.iloc[:10]).mean().unstack().loc[modes,candidates]
fixed=train.mean().idxmin()
choice=train.idxmin(axis=1).to_dict()
assert choice==expected['screen']['by_mode'] and fixed==expected['screen']['fixed']
test=np.log(t.iloc[10:])
def score(w,c):return test[w,choice[w]]-test[w,c]
for c in candidates:
    out['selector_vs_'+c]=(score('burst',c)+score('closed',c))/2
for w in modes:
    v=score(w,fixed)
    np.testing.assert_allclose(interval(v),expected['screen']['by_mode_ratio'][w])
    a=d[d.work==w].pivot(index='block',columns='case',values='rps').iloc[10:]
    np.testing.assert_allclose(interval(np.log(a[choice[w]]/a[fixed])),expected['screen']['rps'][w])
np.testing.assert_allclose(interval(out['selector_vs_'+fixed]),expected['screen']['heldout_ratio'])
table=pd.DataFrame({k:interval(v) for k,v in out.items()},index=['ratio','lower','upper']).T
print(table)
table.to_csv('contrasts.csv')
refs={}
for w in modes:
    a=d[(d.split=='train')&(d.work==w)&(d.case==fixed)]
    refs[w]={k:float(np.exp(np.log(a[k]).mean())) for k in ['p99','rps']}
Path('baseline.json').write_text(json.dumps(dict(fixed=fixed,by_mode=choice,advance=expected['screen']['advance'],refs=refs),indent=2))
print(refs)
