from reconstruct import features,W
from policy import Policy
import numpy as np
for seed in range(15):
    rng=np.random.default_rng(seed)
    s=np.r_[0,W,W-1,rng.integers(0,2*W,50)]
    d=s+np.r_[0,20,2,rng.integers(0,W//8,50)]
    events=np.zeros(3*W+1,dtype=np.int64)
    np.add.at(events,s,1);np.add.at(events,d,-1)
    ref=events.cumsum()[:2*W].reshape(2,W)
    b,m,c=features(s,d,2)
    np.testing.assert_allclose(b,(ref>0).mean(axis=1))
    np.testing.assert_allclose(m,ref.mean(axis=1))
    np.testing.assert_array_equal(c,ref[:,-1])
p=Policy('guard')
assert p.step(5250,.3,2,.94,False)==(True,True)
assert p.step(5250,.3,2,.95,False)==(False,True)
for _ in range(3):assert p.step(3000,.3,2,.2,False)==(False,False)
assert p.step(3000,.3,2,.2,False)==(True,True)
print('15 discrete-clock comparisons and policy transition checks passed')
