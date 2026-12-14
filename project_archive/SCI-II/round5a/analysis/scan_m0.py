import sys
sys.path.insert(0, 'models')
from ideal_budget import Sim, summarize

def scan(qc, lo=0.0, hi=50.0, step=0.1):
    out = []
    x = lo
    while x <= hi + 1e-9:
        s = Sim(qc=int(round(qc*1e6)), phi=int(round(x*1e6)))
        st = s.run()
        r = summarize(st, s.warmup, s.measure)
        out.append((x, r['max_ms'], r['rate35'], r['util'], r['n']))
        x += step
    return out

for qc in (25.0, 25.5):
    rows = scan(qc, 0, 50, 0.5)
    print('== Qc', qc)
    print(' '.join('%.1f:%.0f' % (p, m) for p, m, r35, u, n in rows))

rows = scan(25.5, 0, 50, 0.1)
hi = [p for p, m, r35, u, n in rows if r35 >= 6]
lo = [p for p, m, r35, u, n in rows if r35 < 6]
print('Qc25.5 HIGH phases: min %.1f max %.1f count %d' % (min(hi), max(hi), len(hi)))
print('LOW near boundary:', [ '%.1f' % p for p in lo if 20 <= p <= 32 ])