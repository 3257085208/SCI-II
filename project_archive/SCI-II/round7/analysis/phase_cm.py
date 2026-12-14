#!/usr/bin/env python3
"""phase_cm.py -- confusion matrix for a directory of runs (uses statmon-derived phase)."""
import csv, glob, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_cross_kernel as A
root=sys.argv[1]
tp=fp=fn=tn=0; fnp=[]; fpp=[]; rows=[]
for d in sorted(glob.glob(os.path.join(root,'*'))):
    rj=os.path.join(d,'run.json')
    if not os.path.exists(rj): continue
    m=json.load(open(rj))
    if m.get('status')!='ok': continue
    mm=A.metrics(d)
    ph=A.phase(d)
    if not mm or ph is None: continue
    pred=1 if 10<=ph<=30 else 0; obs=1 if mm['rate35']>=6 else 0
    if pred and obs: tp+=1
    elif pred and not obs: fp+=1; fpp.append(round(ph,2))
    elif not pred and obs: fn+=1; fnp.append(round(ph,2))
    else: tn+=1
    rows.append({'phase':round(ph,2),'rate35':round(mm['rate35'],2),'max':round(mm['max'],1),'pred':pred,'obs':obs})
n=tp+fp+fn+tn
acc=(tp+tn)/n if n else 0; rec=tp/(tp+fn) if tp+fn else 0; spec=tn/(tn+fp) if tn+fp else 0
den=math.sqrt((tp+fp)*(tp+fn)*(tn+fp)*(tn+fn)) if min(tp+fp,tp+fn,tn+fp,tn+fn)>0 else 0
print(json.dumps({'n':n,'TP':tp,'FP':fp,'FN':fn,'TN':tn,'accuracy':round(acc,3),'recall':round(rec,3),'specificity':round(spec,3),'mcc':round((tp*tn-fp*fn)/den if den else 0,3)},indent=1))
print('FN', sorted(fnp)[:20]); print('FP', sorted(fpp)[:20])
with open(os.path.join(root,'phase_cm.csv'),'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['phase','rate35','max','pred','obs']); w.writeheader(); [w.writerow(r) for r in rows]
