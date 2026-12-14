#!/usr/bin/env python3
"""d5_predict.py -- external validation of the frozen phase rule (10<=phi<=30 => HIGH)."""
import csv, json, os
R7='/Users/marknkx/Desktop/论文/SCI-II/round7'
SRC='/Users/marknkx/Desktop/论文/SCI-II/round6_unblocked/data'
def cm(rows, lo=10, hi=30, thr=6):
    tp=fp=fn=tn=0
    for r in rows:
        pred = 1 if (r['phase'] is not None and lo <= r['phase'] <= hi) else 0
        obs = 1 if r['rate35'] >= thr else 0
        if pred and obs: tp+=1
        elif pred and not obs: fp+=1
        elif (not pred) and obs: fn+=1
        else: tn+=1
    n=tp+fp+fn+tn
    acc=(tp+tn)/n if n else 0
    rec=tp/(tp+fn) if tp+fn else 0
    spec=tn/(tn+fp) if tn+fp else 0
    prec=tp/(tp+fp) if tp+fp else 0
    import math
    den=math.sqrt((tp+fp)*(tp+fn)*(tn+fp)*(tn+fn)) if min(tp+fp,tp+fn,tn+fp,tn+fn)>0 else 0
    mcc=(tp*tn-fp*fn)/den if den else 0
    return {'n':n,'TP':tp,'FP':fp,'FN':fn,'TN':tn,'accuracy':round(acc,4),'recall':round(rec,4),
            'specificity':round(spec,4),'precision':round(prec,4),'mcc':round(mcc,4)}
out=[]
for node in ('069','058'):
    p=os.path.join(SRC,'result_LEC-%s.json'%node)
    if not os.path.exists(p): continue
    d=json.load(open(p))
    nat=[r for r in d.get('natural',[]) if r.get('phase') is not None]
    blk=[r for r in d.get('blocks',[]) if r.get('case')=='T0' and r.get('phase') is not None]
    for label,rows in (('natural',nat),('natural+blocks',nat+blk)):
        if not rows: continue
        s=cm(rows); s['node']='LEC-'+node; s['set']=label; out.append(s)
        print(s)
with open(os.path.join(R7,'data/processed/d5_predictions.csv'),'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['node','set','n','TP','FP','FN','TN','accuracy','recall','specificity','precision','mcc'])
    w.writeheader(); [w.writerow(r) for r in out]
