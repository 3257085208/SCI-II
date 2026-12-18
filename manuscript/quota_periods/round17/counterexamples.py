"""Purpose-built synthetic counterexamples. These do not model service performance."""
import numpy as np
from online_meter import Meter
from policy import Policy
from reconstruct import features,W
import csv
def check(s,d):
    meter=Meter();out=[]
    for t,v in sorted([(int(x),1) for x in s]+[(int(x),-1) for x in d],key=lambda x:x[0]):
        out.extend(meter.event(t,v))
    out.extend(meter.advance(max(4*W,meter.last)))
    b,m,e=features(s,d,4)
    np.testing.assert_allclose(b,[r[1] for r in out[:4]])
    np.testing.assert_array_equal(e,[r[2] for r in out[:4]])
    offers=np.bincount(s//20000,minlength=80)[:80].reshape(-1,20)
    for u,c in enumerate(offers):
        f=(c>0).mean()
        cv=c.std()/c.mean() if c.sum() else 0
        yield c.sum()/0.4,f,cv,b[u],e[u]
with open('counterexamples.csv','w') as stream:
    writer=csv.writer(stream)
    writer.writerow(['scenario','window','rate','f','cv','busy','pending','guard_target'])
    pulses=(np.arange(8)[:,None]*200000+np.arange(600)*66).ravel()
    for case,s,lag in [
        ('light_open',np.arange(0,4*W,40000),500),
        ('overlapping_open_pulses',pulses,220000),
        ('closed_think_time',np.repeat(np.arange(0,4*W,40000),16),2000),
        ('no_offers',np.array([],dtype=int),0)]:
        p=Policy('guard')
        for u,obs in enumerate(check(s,s+lag)):
            a,_=p.step(*obs)
            writer.writerow([case,u,*obs,'H100' if a else 'H5'])
for seed in range(20):
    rng=np.random.default_rng(seed)
    s=rng.integers(0,4*W,size=500)
    list(check(s,s+rng.integers(0,30000,size=500)))
print('event meter matches batch method on 24 synthetic traces')
