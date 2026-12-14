#!/usr/bin/env python3
"""audit_raw.py -- inventory historical raw runs and classify completeness."""
import csv, glob, os
roots=[('5A','/root/cpu-quota-study-round5a/data/raw'),
       ('5B','/root/cpu-quota-study-round5b/data/raw'),
       ('6','/root/cpu-quota-study-round6/data/raw/c1')]
def rundirs(root):
    out=[]
    for d in sorted(glob.glob(os.path.join(root,'*'))):
        if not os.path.isdir(d): continue
        if os.path.exists(os.path.join(d,'load.bin')) or os.path.exists(os.path.join(d,'run.json')) or os.path.exists(os.path.join(d,'statmon.tsv')):
            out.append(d)
        else:
            for e in sorted(glob.glob(os.path.join(d,'*'))):
                if os.path.isdir(e): out.append(e)
    return out
rows=[]
for tag,root in roots:
    if not os.path.isdir(root): continue
    for d in rundirs(root):
        name=os.path.relpath(d,root)
        has=lambda f: os.path.exists(os.path.join(d,f))
        lb=has('load.bin'); st=has('statmon.tsv'); rj=has('run.json')
        if rj and lb: status='RAW_VERIFIED'
        elif lb or st: status='INCOMPLETE_METADATA'
        else: status='MISSING'
        rows.append({'round':tag,'run':name,'load_bin':int(lb),'statmon':int(st),'run_json':int(rj),'status':status})
out='/root/r7/data/historical_manifest.csv'
os.makedirs(os.path.dirname(out),exist_ok=True)
with open(out,'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['round','run','load_bin','statmon','run_json','status']); w.writeheader(); [w.writerow(r) for r in rows]
from collections import Counter
print(Counter((r['round'],r['status']) for r in rows))
print('incomplete:',[r['run'] for r in rows if r['status']=='INCOMPLETE_METADATA'][:12])
print('missing:',[r['run'] for r in rows if r['status']=='MISSING'][:12])
