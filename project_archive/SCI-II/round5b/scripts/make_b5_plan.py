#!/usr/bin/env python3
"""make_b5_plan.py -- fill the B5 template with the selected candidate configuration."""
import json, os
R5 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sel = json.load(open(os.path.join(R5,'selected_config.json')))
tpl = json.load(open(os.path.join(R5,'plans/b5_plan_template.json')))
child = sel['child_max']
if not child:
    # fall back to the T-case table
    table = {'T2':'51000 100000','T3':'12750 25000','T4':'10200 20000','T5':'5100 10000','T6':'2550 5000'}
    child = table[sel['case']]
n = 0
for r in tpl['runs']:
    if r.get('candidate_slot'):
        r['child_max'] = child; n += 1
tpl['candidate'] = {'case': sel['case'], 'child_max': child, 'selection_status': sel.get('selection_status')}
json.dump(tpl, open(os.path.join(R5,'plans/b5_plan.json'),'w'), indent=1)
print('filled', n, 'candidate runs with', child, 'from', sel['case'])
