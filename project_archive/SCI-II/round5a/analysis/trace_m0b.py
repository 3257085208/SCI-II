import sys
from collections import Counter
sys.path.insert(0, 'models')
from ideal_budget import Sim
for phi in (10, 20, 25):
    s = Sim(qc=25_500_000, phi=phi*10**6)
    st = s.run()
    durs = [round((b or 0)/1e6, 2) for a, b in st if a >= s.warmup]
    c = Counter(durs)
    print('phi', phi, 'stalls', len(durs), 'top', c.most_common(6))
    big = [(round(a/1e6,1), round((b or 0)/1e6,2)) for a,b in st if a >= s.warmup and (b or 0) > 35e6][:6]
    print('   first big:', big)