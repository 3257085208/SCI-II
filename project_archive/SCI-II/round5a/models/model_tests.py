import sys, json
sys.path.insert(0, 'models')
from ideal_budget import Sim, summarize

print('== initial conditions / convergence (Qc=25.5)')
for phi in (0, 10, 20, 25, 30, 40):
    row = []
    for ip, ic in (('full','full'),('zero','full'),('full','zero'),('zero','zero')):
        s = Sim(qc=25_500_000, phi=int(phi*1e6), init_parent=ip, init_child=ic)
        r = summarize(s.run(), s.warmup, s.measure)
        row.append('%s/%s max=%.1f rate=%.1f' % (ip, ic, r['max_ms'], r['rate35']))
    print(' phi=%2d  ' % phi + ' | '.join(row))

print()
print('== horizon convergence (Qc=25.5, phi=27)')
for w, m in ((3,10),(10,60),(30,300)):
    s = Sim(qc=25_500_000, phi=27_000_000, warmup=w*10**9, measure=m*10**9)
    r = summarize(s.run(), s.warmup, s.measure)
    print(' warm %ds measure %ds -> max %.2f rate %.2f util %.4f n %d' % (w, m, r['max_ms'], r['rate35'], r['util'], r['n']))

print()
print('== Qc scan: max stall at phi=0,10,20,25.5,30,40')
for qc in (25.0, 25.025, 25.05, 25.1, 25.25, 25.5, 26.0, 26.5, 27.0, 27.5, 28.0, 30.0):
    row = []
    for phi in (0, 10, 20, 25.5, 30, 40):
        s = Sim(qc=int(round(qc*1e6)), phi=int(phi*1e6))
        r = summarize(s.run(), s.warmup, s.measure)
        row.append('%.0f' % r['max_ms'])
    print(' Qc %.3f%%  ' % (qc/25.0*50) + ' '.join('%s:%s' % (p, v) for p, v in zip((0,10,20,25.5,30,40), row)))