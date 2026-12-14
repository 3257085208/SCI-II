#!/usr/bin/env python3
"""analyze_d1.py -- per-trial latency metrics + paired block statistics for D1/D2."""
import csv, glob, json, math, os, random, statistics, sys

def metrics(d):
    p=os.path.join(d,'requests.csv')
    if not os.path.exists(p): return None
    rows=list(csv.DictReader(open(p)))
    if not rows: return None
    lat=sorted((int(r['done_ns'])-int(r['scheduled_ns']))/1e6 for r in rows)
    n=len(lat)
    def q(x): return lat[min(n-1,int(x*n))]
    back=sorted((int(r['send_ns'])-int(r['scheduled_ns']))/1e6 for r in rows)
    m=json.load(open(os.path.join(d,'trial.json')))
    ch=m['child_after']; cb=m['child_before']
    pa=m['parent_after']; pb=m['parent_before']
    dur=(ch['usage_usec']-cb['usage_usec'])/1e6
    return {'n':n,'p50':q(.5),'p90':q(.9),'p99':q(.99),'p999':q(.999),'max':lat[-1],
            'frac10':sum(1 for x in lat if x>10)/n,'frac20':sum(1 for x in lat if x>20)/n,
            'frac35':sum(1 for x in lat if x>35)/n,'frac50':sum(1 for x in lat if x>50)/n,
            'rps':n/m['wall_s'],'backlog_p99':back[int(.99*n)],'backlog_max':back[-1],
            'child_thr':ch['nr_throttled']-cb['nr_throttled'],'child_thr_us':ch['throttled_usec']-cb['throttled_usec'],
            'parent_thr':pa['nr_throttled']-pb['nr_throttled'],'cpu_s':dur,'wall':m['wall_s']}
def boot(vals,n=30000,seed=424242,lo=2.5,hi=97.5):
    rnd=random.Random(seed); out=[]
    for _ in range(n):
        s=[vals[rnd.randrange(len(vals))] for _ in range(len(vals))]; out.append(sum(s)/len(s))
    out.sort(); return out[int(lo/100*n)], out[int(hi/100*n)]
if __name__=='__main__':
    root=sys.argv[1]; out=sys.argv[2]
    trials=[]
    for d in sorted(glob.glob(os.path.join(root,'*'))):
        rj=os.path.join(d,'trial.json')
        if not os.path.exists(rj): continue
        m=metrics(d)
        if not m: continue
        m['run']=os.path.basename(d); m['case']=json.load(open(rj))['case']
        trials.append(m)
    with open(out,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(trials[0].keys())); w.writeheader(); [w.writerow(t) for t in trials]
    # paired by block id encoded in run name (d1_BBCC)
    by={}
    for t in trials:
        rid=t['run']
        try: b=int(rid[3:5])
        except Exception: b=None
        if b is None: continue
        by.setdefault(b,{})[t['case']]=t
    res={}
    for c in ('T1','T3','T6'):
        d99=[]; ratios=[]; d35=[]
        for b,dd in by.items():
            if 'T0' in dd and c in dd:
                d99.append(dd[c]['p99']-dd['T0']['p99'])
                d35.append(dd[c]['frac35']-dd['T0']['frac35'])
                if dd['T0']['p99']>0: ratios.append(dd[c]['p99']/dd['T0']['p99'])
        if d99:
            lo,hi=boot(d99); rlo,rhi=boot(ratios)
            res[c]={'blocks':len(d99),'d_p99':sum(d99)/len(d99),'ci':[lo,hi],'ratio':sum(ratios)/len(ratios),'ratio_ci':[rlo,rhi],
                    'd_frac35':sum(d35)/len(d35)}
    print(json.dumps(res,indent=1))
    json.dump(res,open(out+'.summary.json','w'),indent=1)
