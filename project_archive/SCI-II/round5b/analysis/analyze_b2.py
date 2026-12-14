#!/usr/bin/env python3
"""analyze_b2.py -- phase measurement error and drift (B2)."""
import csv, json, math, os, sys
R5 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B1 = os.path.join(R5, 'data/raw/b1')
OUT = os.path.join(R5, 'data/processed')
PERIOD = 50.0

def load_statmon(p):
    rows = []
    for l in open(p).read().strip().split('\n')[1:]:
        if not l.strip(): continue
        f = l.split('\t')
        rows.append({'tb':int(f[0]),'tp':int(f[1]),'tc':int(f[2]),'p':int(f[3]),'c':int(f[6])})
    return rows

def circ(times):
    if not times: return None, 0.0
    tw = 2*math.pi
    s = sum(math.sin(tw*t/PERIOD) for t in times); c = sum(math.cos(tw*t/PERIOD) for t in times)
    r = math.hypot(s,c)/len(times)
    a = math.atan2(s,c)
    if a < 0: a += tw
    return a*PERIOD/tw, r

def phase(rows, t0, t1):
    pe, ce, prev = [], [], None
    for s in rows:
        if prev is not None:
            if s['p']-prev['p'] == 1:
                t = (prev['tb']+s['tp'])/2/1e6
                if t0 <= t <= t1: pe.append(t)
            if s['c']-prev['c'] == 1:
                t = (prev['tp']+s['tc'])/2/1e6
                if t0 <= t <= t1: ce.append(t)
        prev = s
    pp, rp = circ(pe); cp, rc = circ(ce)
    if pp is None or cp is None: return None, None, len(pe), len(ce)
    return ((pp-cp) % PERIOD), min(rp, rc), len(pe), len(ce)

runs = []
for rid in sorted(os.listdir(B1)):
    d = os.path.join(B1, rid)
    if not os.path.isfile(os.path.join(d,'statmon.tsv')): continue
    mj = json.load(open(os.path.join(d,'run.json')))
    if mj.get('status') != 'ok': continue
    rows = load_statmon(os.path.join(d,'statmon.tsv'))
    warm = phase(rows, 500, 2800)
    meas = phase(rows, 3000, 12700)
    secs = []
    for k in range(3, 12):
        ph = phase(rows, k*1000, (k+1)*1000)
        secs.append(ph[0])
    # read overhead: mean(tp-tb) and mean(tc-tp)
    ov1 = sum(s['tp']-s['tb'] for s in rows)/len(rows)/1e6
    ov2 = sum(s['tc']-s['tp'] for s in rows)/len(rows)/1e6
    iv = [(rows[i]['tb']-rows[i-1]['tb'])/1e6 for i in range(1,len(rows))]
    iv.sort()
    rec = {'run_id':rid,'phase_warm':warm[0],'phase_meas':meas[0],'R_warm':warm[1],'R_meas':meas[1],
           'n_p_warm':warm[2],'n_c_warm':warm[3],'n_p_meas':meas[2],'n_c_meas':meas[3],
           'drift':(meas[0]-warm[0]) if (meas[0] is not None and warm[0] is not None) else None,
           'read_parent_ms':ov1,'read_child_ms':ov2,'sample_interval_med_ms':iv[len(iv)//2],
           'sample_interval_p95_ms':iv[int(0.95*len(iv))],
           'sec_phases':';'.join('%.3f'%x if x is not None else '' for x in secs)}
    runs.append(rec)
with open(os.path.join(OUT,'b2_phase_drift.csv'),'w',newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(runs[0].keys())); w.writeheader(); w.writerows(runs)
import statistics
dr = [r['drift'] for r in runs if r['drift'] is not None]
print('runs', len(runs))
print('drift: mean %.3f median %.3f sd %.3f min %.3f max %.3f' % (
    sum(dr)/len(dr), statistics.median(dr),
    (sum((x-sum(dr)/len(dr))**2 for x in dr)/len(dr))**0.5, min(dr), max(dr)))
print('read overhead parent %.3f ms child %.3f ms; interval med %.3f p95 %.3f' % (
    runs[0]['read_parent_ms'], runs[0]['read_child_ms'], runs[0]['sample_interval_med_ms'], runs[0]['sample_interval_p95_ms']))
