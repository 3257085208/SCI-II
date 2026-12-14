#!/usr/bin/env python3
"""selection_record.py -- document candidate selection (actual vs rule-intended)."""
import csv, json, os
R5 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(R5, 'data/processed')
by = {r['case']: r for r in csv.DictReader(open(os.path.join(OUT,'b4_by_case.csv')))}
t0 = float(by['T0']['work_per_s'])
rows = []
for c in ('T2','T3','T4','T5','T6'):
    r = by[c]
    loss = 1 - float(r['work_per_s'])/t0
    rows.append({'case': c, 'child_max': {'T2':'51000 100000','T3':'12750 25000','T4':'10200 20000','T5':'5100 10000','T6':'2550 5000'}[c],
                 'throughput_loss': round(loss, 4), 'rate35': round(float(r['rate35']), 3), 'rate45': round(float(r['rate45']), 3),
                 'eligible_2pct': loss <= 0.02})
elig = [r for r in rows if r['eligible_2pct']]
elig.sort(key=lambda r: (r['rate35'], r['rate45'], int(r['case'][1:])))    # intended: longer period first (smaller case index)
rule_pick = elig[0]['case'] if elig else None
actual = json.load(open(os.path.join(R5,'selected_config.json')))
for r in rows:
    r['rule_order'] = (elig.index(r)+1) if r in elig else ''
    r['selected_actual'] = 'yes' if r['case'] == actual['case'] else ''
    r['selected_rule_intended'] = 'yes' if r['case'] == rule_pick else ''
with open(os.path.join(R5,'selection_evidence.csv'),'w',newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
json.dump({'rule_intended': rule_pick, 'actual_selected': actual['case'],
           'note': 'tie-break implemented as -int(case) selected the shortest period instead of the longest'},
          open(os.path.join(R5,'selection_record.json'),'w'), indent=1)
print('rule intended', rule_pick, 'actual', actual['case'])
for r in rows: print(r)