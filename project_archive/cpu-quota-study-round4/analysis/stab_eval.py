#!/usr/bin/env python3
"""stab_eval.py -- evaluate the phase-stability experiment (separate from the main set)."""
import csv
import json
import os
import sys
ROOT = '/root/cpu-quota-study-round4'
sys.path.insert(0, os.path.join(ROOT, 'analysis'))
from eval4 import read_bin, intervals  # noqa: E402

preds = {}
pp = os.path.join(ROOT, 'predictions/stability.jsonl')
if os.path.exists(pp):
    for line in open(pp):
        line = line.strip()
        if line:
            r = json.loads(line)
            preds[r['run_id']] = r
rows = []
for cond in ('keep_all', 'keep_parent', 'fresh'):
    d = os.path.join(ROOT, 'data/raw/stab_' + cond)
    if not os.path.isdir(d):
        continue
    for rid in sorted(os.listdir(d)):
        rd = os.path.join(d, rid)
        rp = os.path.join(rd, 'run.json')
        if not os.path.exists(rp):
            continue
        meta = json.load(open(rp))
        meas = read_bin(os.path.join(rd, 'load.bin'))
        if len(meas) < 100:
            continue
        dur = (meas[-1][0] - meas[0][0]) / 1e9
        iv = intervals(meas)
        n35 = sum(1 for x in iv if x > 35)
        pr = preds.get(rid, {})
        rows.append({'condition': cond, 'index': meta.get('index'), 'run_id': rid,
                     'delta_phase_ms': pr.get('delta_phase_ms'), 'prediction': pr.get('prediction'),
                     'rate35': round(n35 / dur, 3), 'n35': n35, 'max_ms': round(max(iv), 2),
                     'duration_s': round(dur, 3),
                     'p_thr': meta.get('parent_stat', {}).get('after', {}).get('nr_throttled'),
                     'c_thr': meta.get('child_stat', {}).get('after', {}).get('nr_throttled')})
out = os.path.join(ROOT, 'data/processed/stability.csv')
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
print('wrote', out, len(rows))
for r in rows:
    print(r['condition'], r['index'], r['delta_phase_ms'], r['prediction'], r['rate35'])