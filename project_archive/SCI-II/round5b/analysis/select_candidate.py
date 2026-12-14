#!/usr/bin/env python3
"""select_candidate.py -- frozen candidate selection rule (preregistration section 6)."""
import csv, json, os, sys

R5 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(R5, 'data/processed')

by_case = {r['case']: r for r in csv.DictReader(open(os.path.join(OUT,'b4_by_case.csv')))}
paired = {r['case']: r for r in csv.DictReader(open(os.path.join(OUT,'b4_paired.csv')))}
t0 = by_case['T0']
cands = []
for c in ('T2','T3','T4','T5','T6'):
    r = by_case[c]; p = paired[c]
    loss = 1.0 - float(r['work_per_s'])/float(t0['work_per_s'])
    cands.append({'case':c,'child_max':r.get('child_max',''),'throughput_loss':loss,
                  'rate35':float(r['rate35']),'rate45':float(r['rate45']),
                  'd_rate35':float(p['d_rate35']),'d_rate35_lo':float(p['d_rate35_lo']),
                  'd_rate35_hi':float(p['d_rate35_hi']),'p_holm':float(p.get('p_holm') or 1.0),
                  'work_ratio':float(r['work_per_s'])/float(t0['work_per_s'])})
ok = [c for c in cands if c['throughput_loss'] <= 0.02]
if not ok:
    print('SELECTION FAILED: no candidate within 2% throughput loss')
    best = sorted(cands, key=lambda c: (c['rate35'], c['rate45']))[0]
    best['selection_status'] = 'exploratory_failed_noninferiority'
    json.dump(best, open(os.path.join(R5,'selected_config.json'),'w'), indent=1)
    sys.exit(0)
ok.sort(key=lambda c: (c['rate35'], c['rate45'], -int(c['case'][1:])))
best = ok[0]
best['selection_status'] = 'ok'
json.dump(best, open(os.path.join(R5,'selected_config.json'),'w'), indent=1)
print('selected', best)
# evidence csv
with open(os.path.join(R5,'selection_evidence.csv'),'w',newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(cands[0].keys()))
    w.writeheader(); w.writerows(cands)
