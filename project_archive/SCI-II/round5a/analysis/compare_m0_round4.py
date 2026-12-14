import csv, sys, json
sys.path.insert(0, 'models')
from ideal_budget import Sim, summarize

QC = {'A_50':25.0,'B_51':25.5,'C_50p5':25.25,'D_52':26.0,'E_55':27.5}
cache = {}
def m0(qc, phi_ms):
    if qc not in cache:
        tab = {}; x = 0.0
        while x <= 50.0001:
            s = Sim(qc=int(round(qc*1e6)), phi=int(round(x*1e6)))
            r = summarize(s.run(), s.warmup, s.measure)
            tab[round(x,2)] = (r['max_ms'], r['rate35'])
            x += 0.1
        cache[qc] = tab
    tab = cache[qc]
    k = min(tab.keys(), key=lambda z: abs(z - phi_ms))
    return tab[k]

rows = [r for r in csv.DictReader(open('data/historical/round4_reanalysis.csv')) if r['delta_phase'] != '']
print('with phase', len(rows))
def ev(sel):
    tp=fp=fn=tn=0; errs=[]
    for r in sel:
        mx, r35 = m0(QC[r['case']], float(r['delta_phase']))
        pred = 1 if r35 >= 6 else 0
        y = int(r['y'])
        errs.append(float(r['rate35']) - r35)
        if pred==1 and y==1: tp+=1
        elif pred==1 and y==0: fp+=1
        elif pred==0 and y==1: fn+=1
        else: tn+=1
    mae = sum(abs(e) for e in errs)/len(errs) if errs else 0
    return tp,fp,fn,tn,mae
for case in ('A_50','B_51','C_50p5','D_52','E_55'):
    sel=[r for r in rows if r['case']==case]
    print(case, 'n',len(sel), 'TP/FP/FN/TN', ev(sel)[:4], 'MAE rate35 %.2f' % ev(sel)[4])
print('ALL', ev(rows)[:4], 'MAE %.2f' % ev(rows)[4])
print('--- B group M0 misses')
for r in rows:
    if r['case']!='B_51': continue
    phi=float(r['delta_phase']); mx,r35 = m0(25.5, phi)
    pred = 1 if r35>=6 else 0
    if pred != int(r['y']):
        print(r['run_id'], r['period'], 'phi', r['delta_phase'], 'boot_sd', r['delta_boot_sd'], 'm0_max', round(mx,1), 'm0_rate', round(r35,1), 'obs_rate', r['rate35'], 'obs_max', r['max_ms'], 'y', r['y'])