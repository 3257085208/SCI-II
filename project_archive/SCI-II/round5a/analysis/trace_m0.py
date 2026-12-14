import sys
sys.path.insert(0, 'models')
from ideal_budget import Sim
for phi in (10, 20):
    s = Sim(qc=25_500_000, phi=phi*10**6, warmup=0, measure=400*10**6)
    st = s.run()
    print('phi', phi)
    for a,b in st[:10]:
        print('  start %7.2f dur %6.2f end %7.2f' % (a/1e6, (b or 0)/1e6, (a+(b or 0))/1e6))