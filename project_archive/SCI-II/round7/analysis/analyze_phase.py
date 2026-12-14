#!/usr/bin/env python3
"""analyze_phase.py -- confusion matrix of the frozen phase rule for a raw dir."""
import csv, glob, json, math, os, sys
ITERS=65536
def read_bin(p):
    b=open(p,'rb').read(); return [(int.from_bytes(b[16*i:16*i+8],'little'),int.from_bytes(b[16*i+8:16*i+16],'little')) for i in range(len(b)//16)]
def metrics(d):
    p=os.path.join(d,'load.bin')
    if not os.path.exists(p): return None
    m=read_bin(p)
    if len(m)<100: return None
    iv=[((m[i][0]-m[i-1][0])-(m[i][1]-m[i-1][1]))/1e6 for i in range(1,len(m))]
    dur=(m[-1][0]-m[0][0])/1e9
    return {'rate35':sum(1 for x in iv if x>35)/dur,'max':max(iv)}
root=sys.argv[1]
lo=float(sys.argv[2]) if len(sys.argv)>2 else 10.0
hi=float(sys.argv[3]) if len(sys.argv)>3 else 30.0
tp=fp=fn=tn=0; rows=[]
for d in sorted(glob.glob(os.path.join(root,'*'))):
    rj=os.path.join(d,'run.json')
    if not os.path.exists(rj): continue
    m=json.load(open(rj))
    if m.get('status')!='ok': continue
    ph=m.get('phase'); mm=metrics(d)
    if ph is None or not mm: continue
    pred=1 if lo<=ph<=hi else 0; obs=1 if mm['rate35']>=6 else 0
    if pred and obs: tp+=1
    elif pred and not obs: fp+=1
    elif not pred and obs: fn+=1
    else: tn+=1
    rows.append({'phase':round(ph,2),'rate35':round(mm['rate35'],2),'max':round(mm['max'],1),'pred':pred,'obs':obs})
n=tp+fp+fn+tn
acc=(tp+tn)/n if n else 0; rec=tp/(tp+fn) if tp+fn else 0; spec=tn/(tn+fp) if tn+fp else 0
den=math.sqrt((tp+fp)*(tp+fn)*(tn+fp)*(tn+fn)) if min(tp+fp,tp+fn,tn+fp,tn+fn)>0 else 0
print(json.dumps({'n':n,'TP':tp,'FP':fp,'FN':fn,'TN':tn,'accuracy':round(acc,4),'recall':round(rec,4),'specificity':round(spec,4),'mcc':round((tp*tn-fp*fn)/den if den else 0,4)},indent=1))
with open(os.path.splitext(sys.argv[0])[0]+'_'+os.path.basename(root)+'.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['phase','rate35','max','pred','obs']); w.writeheader(); [w.writerow(r) for r in rows]
print('FN phases:', [r['phase'] for r in rows if r['pred']==0 and r['obs']==1][:20])
print('FP phases:', [r['phase'] for r in rows if r['pred']==1 and r['obs']==0][:20])
