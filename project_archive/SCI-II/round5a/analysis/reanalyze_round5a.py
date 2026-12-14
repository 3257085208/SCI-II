#!/usr/bin/env python3
"""reanalyze_round5a.py -- recompute rate35 / max stall / phase for the A5 batch."""
import csv, json, math, os, random, sys

R5 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(R5, 'data/raw/r5a')
OUT = os.path.join(R5, 'data/processed/r5a_reanalysis.csv')
PERIOD = 50.0; W0, W1 = 500.0, 2800.0; STALL = 35.0; HIGH = 6.0

def read_bin(path):
    out = []
    with open(path, 'rb') as f:
        b = f.read()
    for i in range(len(b)//16):
        out.append((int.from_bytes(b[16*i:16*i+8],'little'), int.from_bytes(b[16*i+8:16*i+16],'little')))
    return out

def circ(times):
    if not times: return None
    tw = 2*math.pi
    s = sum(math.sin(tw*t/PERIOD) for t in times); c = sum(math.cos(tw*t/PERIOD) for t in times)
    a = math.atan2(s, c)
    if a < 0: a += tw
    return a*PERIOD/tw

rows = []
for rid in sorted(os.listdir(RAW)):
    d = os.path.join(RAW, rid)
    rp = os.path.join(d, 'run.json')
    if not os.path.isdir(d) or not os.path.exists(rp): continue
    meta = json.load(open(rp))
    if meta.get('status') != 'ok': continue
    spec = meta['spec']
    meas = read_bin(os.path.join(d, 'load.bin'))
    if len(meas) < 100: continue
    iv = [((meas[i][0]-meas[i-1][0])-(meas[i][1]-meas[i-1][1]))/1e6 for i in range(1,len(meas))]
    dur = (meas[-1][0]-meas[0][0])/1e9
    n35 = sum(1 for x in iv if x > STALL)
    rate = n35/dur
    lines = open(os.path.join(d,'statmon.tsv')).read().strip().split('\n')[1:]
    sm = []
    for l in lines:
        if not l.strip(): continue
        f = l.split('\t')
        sm.append({'tb':int(f[0]),'tp':int(f[1]),'tc':int(f[2]),'p':int(f[3]),'c':int(f[6])})
    pe, ce, prev = [], [], None
    for s in sm:
        if prev is not None:
            if s['p']-prev['p']==1:
                t=(prev['tb']+s['tp'])/2/1e6
                if W0<=t<=W1: pe.append(t)
            if s['c']-prev['c']==1:
                t=(prev['tp']+s['tc'])/2/1e6
                if W0<=t<=W1: ce.append(t)
        prev = s
    pp, cp = circ(pe), circ(ce)
    delta = ((pp-cp) % PERIOD) if pp is not None and cp is not None else None
    rows.append({'run_id':rid,'case':spec['case'],'child_max':spec['child_max'],
                 'duration_s':round(dur,4),'util':round((meas[-1][1]-meas[0][1])/1e9/dur,5),
                 'n35':n35,'rate35':round(rate,4),'y':1 if rate>=HIGH else 0,
                 'max_ms':round(max(iv),3),'delta_phase':round(delta,4) if delta is not None else '',
                 'steal':(meta['proc_stat']['after']['steal']-meta['proc_stat']['before']['steal']) if meta.get('proc_stat') else ''})
with open(OUT,'w',newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print('runs', len(rows), 'HIGH', sum(r['y'] for r in rows), 'with phase', sum(1 for r in rows if r['delta_phase']!=''))
for r in rows:
    print(' %s %s phi %6.2f rate %6.2f max %6.2f y %d' % (r['run_id'], r['case'], float(r['delta_phase']) if r['delta_phase']!='' else -1, r['rate35'], r['max_ms'], r['y']))