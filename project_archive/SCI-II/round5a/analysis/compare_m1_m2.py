import csv, sys
sys.path.insert(0, 'models')
from linux_budget import SimL, summarize
QC = {'A_50':25.0,'B_51':25.5,'C_50p5':25.25,'D_52':26.0,'E_55':27.5}
rows = [r for r in csv.DictReader(open('data/historical/round4_reanalysis.csv')) if r['delta_phase'] != '']
for r in rows: r['phi'] = float(r['delta_phase'])
print('group phase distribution:')
for c in QC:
    ps = sorted(r['phi'] for r in rows if r['case']==c)
    if not ps: continue
    import statistics
    print(' ', c, 'n', len(ps), 'min %.1f p25 %.1f med %.1f p75 %.1f max %.1f' % (ps[0], ps[len(ps)//4], statistics.median(ps), ps[3*len(ps)//4], ps[-1]))
cache = {}
def pred(case, phi, ret):
    qc = QC[case]
    key = (qc, ret)
    if key not in cache:
        tab = {}; x = 0.0
        while x <= 50.0001:
            s = SimL(qc=int(round(qc*1e6)), phi=int(round(x*1e6)), return_on_stall=ret)
            r = summarize(s.run(), s.warmup, s.measure)
            tab[round(x,1)] = r
            x += 0.1
        cache[key] = tab
    k = min(cache[key].keys(), key=lambda z: abs(z - phi))
    return cache[key][k]
def ev(sel, ret):
    tp=fp=fn=tn=0
    for r in sel:
        m = pred(r['case'], r['phi'], ret)
        p = 1 if m['rate35'] >= 6 else 0
        y = int(r['y'])
        if p and y: tp+=1
        elif p and not y: fp+=1
        elif (not p) and y: fn+=1
        else: tn+=1
    return tp,fp,fn,tn
for ret in (False, True):
    print('=== return_on_stall', ret)
    for c in QC:
        sel=[r for r in rows if r['case']==c]
        print(' ', c, ev(sel, ret))
    print('  ALL', ev(rows, ret))