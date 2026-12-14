import csv, sys
sys.path.insert(0, 'models')
from ideal_budget import Sim, summarize
from linux_budget import SimL, summarize as sumL
QC = {'A_50':25.0,'B_51':25.5}
rows = list(csv.DictReader(open('data/processed/r5a_reanalysis.csv')))
rows = [r for r in rows if r['delta_phase'] != '']
cache = {}
def m0(qc, phi):
    if qc not in cache:
        tab = {}; x = 0.0
        while x <= 50.0001:
            s = Sim(qc=int(round(qc*1e6)), phi=int(round(x*1e6)))
            tab[round(x,1)] = summarize(s.run(), s.warmup, s.measure)
            x += 0.1
        cache[qc] = tab
    k = min(cache[qc].keys(), key=lambda z: abs(z - phi))
    return cache[qc][k]
cache2 = {}
def m2(qc, phi):
    if qc not in cache2:
        tab = {}; x = 0.0
        while x <= 50.0001:
            s = SimL(qc=int(round(qc*1e6)), phi=int(round(x*1e6)), return_on_stall=True)
            tab[round(x,1)] = sumL(s.run(), s.warmup, s.measure)
            x += 0.1
        cache2[qc] = tab
    k = min(cache2[qc].keys(), key=lambda z: abs(z - phi))
    return cache2[qc][k]
def ev(f, sel):
    tp=fp=fn=tn=0
    for r in sel:
        p = 1 if f(QC[r['case']], float(r['delta_phase']))['rate35'] >= 6 else 0
        y = int(r['y'])
        if p and y: tp+=1
        elif p and not y: fp+=1
        elif (not p) and y: fn+=1
        else: tn+=1
    return tp,fp,fn,tn
print('n with phase', len(rows), 'HIGH', sum(int(r['y']) for r in rows))
for c in ('A_50','B_51'):
    sel=[r for r in rows if r['case']==c]
    print(c, 'n', len(sel), 'M0', ev(m0, sel), 'M2', ev(m2, sel))
print()
for c in ('A_50','B_51'):
    print('==', c)
    for r in sorted([r for r in rows if r['case']==c], key=lambda r: float(r['delta_phase'])):
        ph=float(r['delta_phase']); a=m0(QC[c],ph); b=m2(QC[c],ph)
        print('  %s phi %6.2f obs %6.2f max %6.2f y %d | M0 max %5.1f rate %5.1f | M2 max %5.1f rate %5.1f' % (r['run_id'], ph, float(r['rate35']), float(r['max_ms']), int(r['y']), a['max_ms'], a['rate35'], b['max_ms'], b['rate35']))