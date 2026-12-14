#!/usr/bin/env python3
"""analyze_runs.py -- generic per-run analysis for D3/D4 (rate20..50, max, work)."""
import csv, glob, json, os, random, sys
ITERS=65536
def read_bin(p):
    b=open(p,'rb').read(); return [(int.from_bytes(b[16*i:16*i+8],'little'),int.from_bytes(b[16*i+8:16*i+16],'little')) for i in range(len(b)//16)]
def metrics(d):
    p=os.path.join(d,'load.bin')
    if not os.path.exists(p): return None
    m=read_bin(p)
    if len(m)<100: return None
    iv=[((m[i][0]-m[i-1][0])-(m[i][1]-m[i-1][1]))/1e6 for i in range(1,len(m))]
    dur=(m[-1][0]-m[0][0])/1e9; cpu=(m[-1][1]-m[0][1])/1e9
    def r(th): return sum(1 for x in iv if x>th)/dur
    return {'n':len(m),'rate20':r(20),'rate25':r(25),'rate30':r(30),'rate35':r(35),'rate40':r(40),'rate45':r(45),'rate50':r(50),
            'max':max(iv),'util':cpu/dur,'work':len(m)*ITERS/dur}
if __name__=='__main__':
    root=sys.argv[1]; out=sys.argv[2]
    rows=[]
    for d in sorted(glob.glob(os.path.join(root,'*'))):
        rj=os.path.join(d,'run.json')
        if not os.path.exists(rj): continue
        mm=json.load(open(rj))
        if mm.get('status')!='ok': continue
        met=metrics(d)
        if not met: continue
        met['run']=mm['run_id']; met['case']=mm['spec']['case']; met['block']=mm['spec'].get('block')
        met['parent_max']=mm['spec']['parent_max']; met['child_max']=mm['spec']['child_max']
        rows.append(met)
    with open(out,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); [w.writerow(r) for r in rows]
    print('runs',len(rows))
