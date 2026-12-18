"""Real-path consistency check for the incremental monitor."""
from reconstruct import load, features, W, np, pd, Path, sys
from online_meter import Meter
root=Path(sys.argv[1])
p=root/'results/LEC-069/tracks/transition'
def select(name):
    return pd.read_csv(p/(name+'.csv')).query("arm=='Sparse' and block==3")
row=next(select('runs').itertuples())
n=len(select('windows'))
_,s,d=load(root,row,np.ascontiguousarray(select('stages').sort_values('stage').n,dtype='int64')).T
busy,_,end=features(s,d,n)
m=Meter()
out=[]
for k in np.sort(np.concatenate([2*s,2*d+1])).tolist():
    out.extend(m.event(k//2,1-2*(k%2)))
out.extend(m.advance(max(m.last,n*W)))
assert m.pending==0
assert np.array_equal([x[2] for x in out[:n]],end)
np.testing.assert_allclose([x[1] for x in out[:n]],busy,rtol=0,atol=1e-12)
print('LEC-069 Sparse block 3:',len(s),'requests,',n,'windows match')
