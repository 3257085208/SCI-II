from run import plan,schedule
from analyze import estimate
import numpy as np
assert len(plan)==120
rows=[]
for b in range(20):
    group=plan[6*b:6*b+6]
    assert {int(p['block']) for p in group}=={b}
    assert len({(p['schedule'],p['case']) for p in group})==6
    for p in group:
        t=np.array(schedule(p))
        assert len(t)==120000 and t[0]>0 and t[-1]<40000000000 and np.all(np.diff(t)>0)
        rows.append(dict(block=b,schedule=p['schedule'],case=p['case'],p99_ms=2 if p['schedule']=='sweep' and p['case']=='T6' else 1))
assert estimate(rows)['ci']==[2,2]
assert 'ci' not in estimate(rows[6:])
print('120 plans, 14400000 timestamps, known interaction and incomplete-pair guard passed')
