#!/usr/bin/env python3
"""anomaly_timeline.py -- reconstruct the d1_01T0 ~1s stall."""
import csv, json, sys
base='/Users/marknkx/Desktop/论文/SCI-II/round8/data/historical/d1_01'
for case in ('t0','t6'):
    rows=list(csv.DictReader(open(base+'/'+case+'/requests.csv')))
    rows.sort(key=lambda r:int(r['scheduled_ns']))
    lat=[(int(r['done_ns'])-int(r['scheduled_ns']))/1e6 for r in rows]
    disp=[(int(r['send_ns'])-int(r['scheduled_ns']))/1e6 for r in rows]
    resp=[(int(r['done_ns'])-int(r['send_ns']))/1e6 for r in rows]
    i=max(range(len(lat)), key=lambda j: lat[j])
    n=len(rows)
    def p99(x): s=sorted(x); return s[int(.99*len(s))]
    print(case,'n',n,'p99_total',round(p99(lat),1),'p99_dispatch',round(p99(disp),1),'p99_resp',round(p99(resp),1),
          'max',round(max(lat),1),'max_at',i,'sched_s',round(int(rows[i]['scheduled_ns'])/1e9,3))
    print('   at max: dispatch',round(disp[i],1),'resp',round(resp[i],1))
    # window around the max
    t0=int(rows[i]['scheduled_ns'])
    win=[(round((int(r['scheduled_ns'])-t0)/1e6,1), round((int(r['send_ns'])-int(r['scheduled_ns']))/1e6,1), round((int(r['done_ns'])-int(r['send_ns']))/1e6,1)) for r in rows if abs(int(r['scheduled_ns'])-t0)<3e8]
    print('   window (ms rel, disp, resp):', win[:8], '...', len(win))
    # cumulative send vs scheduled around the stall
    for k in range(max(0,i-3), min(n,i+4)):
        print('   req',k,'sched',round(int(rows[k]['scheduled_ns'])/1e9,3),'disp',round((int(rows[k]['send_ns'])-int(rows[k]['scheduled_ns']))/1e6,1),'resp',round((int(rows[k]['done_ns'])-int(rows[k]['send_ns']))/1e6,1))
