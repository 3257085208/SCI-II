import csv, sys, math
sys.path.insert(0, 'models')
from ideal_budget import Sim, summarize

QC = {'A_50':25.0,'B_51':25.5,'C_50p5':25.25,'D_52':26.0,'E_55':27.5}
cache = {}
def m0_high(qc, phi_ms):
    key = (qc,)
    if key not in cache:
        tab = {}
        x = 0.0
        while x <= 50.0001:
            s = Sim(qc=int(round(qc*1e6)), phi=int(round(x*1e6)))
            r = summarize(s.run(), s.warmup, s.measure)
            tab[round(x,2)] = (r['max_ms'], r['rate35'])
            x += 0.1
        cache[key] = tab
    tab = cache[key]
    k = min(tab.keys(), key=lambda z: abs(z - phi_ms))
    return tab[k], k

rows = [r for r in csv.DictReader(open('../cpu-quota-study-round4/data/processed/runs4.csv')) if r['status']=='ok' and r['pred_bin'] not in ('','None')]
print('rows', len(rows))
def ev(sel):
    tp=fp=fn=tn=0
    for r in sel:
        qc = QC[r['case']]
        phi = float(r['delta_phase_ms'])
        (mx, r35), k = m0_high(qc, phi)
        pred = 1 if r35 >= 6 else 0
        y = int(r['y'])
        if pred==1 and y==1: tp+=1
        elif pred==1 and y==0: fp+=1
        elif pred==0 and y==1: fn+=1
        else: tn+=1
    return tp,fp,fn,tn
for case in ('A_50','B_51','C_50p5','D_52','E_55'):
    sel=[r for r in rows if r['case']==case]
    print(case, 'n',len(sel), ev(sel))
print('ALL', ev(rows))
# B-group misses detail
print('--- B misses (M0)')
for r in rows:
    if r['case']!='B_51': continue
    phi=float(r['delta_phase_ms']); (mx,r35),k = m0_high(25.5, phi)
    pred = 1 if r35>=6 else 0
    if pred != int(r['y']):
        print(r['run_id'], r['period'], 'phi', r['delta_phase_ms'], 'm0_max', round(mx,1), 'obs_rate', r['rate35'], 'obs_y', r['y'])