#!/usr/bin/env python3
"""build_manifest.py -- raw_manifest.csv + MANIFEST.csv for round 7."""
import csv, glob, os
R7='/Users/marknkx/Desktop/论文/SCI-II/round7'
DIST='/Users/marknkx/Desktop/论文/SCI-II/round7_dist'
def dump(p, rows):
    with open(p,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); [w.writerow(r) for r in rows]
    print(p, len(rows))
raw=[]
for node in ('069','058','005','039','018'):
    d=os.path.join(DIST,'raw',node)
    for p in sorted(glob.glob(os.path.join(d,'*.zip'))):
        raw.append({'node':'LEC-'+node,'package':os.path.basename(p),'mb':round(os.path.getsize(p)/1e6,1)})
hist=list(csv.DictReader(open(os.path.join(R7,'data/historical_manifest.csv'))))
for h in hist:
    raw.append({'node':'LEC-005','package':'historical:'+h['run'],'mb':'', 'status':h['status']})
dump(os.path.join(R7,'data/raw_manifest.csv'), [{'node':r['node'],'package':r['package'],'mb':r.get('mb',''),'status':r.get('status','RAW_VERIFIED')} for r in raw])
man=[]
for p in sorted(glob.glob(os.path.join(DIST,'*.zip'))):
    man.append({'file':os.path.basename(p),'mb':round(os.path.getsize(p)/1e6,2)})
for p in sorted(glob.glob(os.path.join(DIST,'raw','*','*.zip'))):
    man.append({'file':'raw/'+os.path.relpath(p,os.path.join(DIST,'raw')),'mb':round(os.path.getsize(p)/1e6,2)})
dump(os.path.join(DIST,'MANIFEST.csv'), man)
