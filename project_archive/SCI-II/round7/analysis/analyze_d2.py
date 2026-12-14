#!/usr/bin/env python3
"""analyze_d2.py -- closed-loop trial metrics + paired comparison."""
import csv, glob, json, os, random, statistics, sys
def metrics(d):
    p=os.path.join(d,'requests.csv')
    if not os.path.exists(p): return None
    rows=list(csv.DictReader(open(p)))
    if not rows: return None
    lat=sorted((int(r['done_ns'])-int(r['send_ns']))/1e6 for r in rows)
    n=len(lat)
    def q(x): return lat[min(n-1,int(x*n))]
    m=json.load(open(os.path.join(d,'trial.json')))
    ch=m['child_after']; cb=m['child_before']
    return {'n':n,'p50':q(.5),'p90':q(.9),'p95':q(.95),'p99':q(.99),'p999':q(.999),'max':lat[-1],
            'frac10':sum(1 for x in lat if x>10)/n,'frac20':sum(1 for x in lat if x>20)/n,
            'frac35':sum(1 for x in lat if x>35)/n,'frac50':sum(1 for x in lat if x>50)/n,
            'rps':n/m['wall_s'],'thr':ch['nr_throttled']-cb['nr_throttled'],
            'thr_us':ch['throttled_usec']-cb['throttled_usec'],'wall':m['wall_s']}
def boot(v,n=30000,seed=424242,lo=2.5,hi=97.5):
    r=random.Random(seed); b=[]
    for _ in range(n):
        s=[v[r.randrange(len(v))] for _ in range(len(v))]; b.append(sum(s)/len(s))
    b.sort(); return b[int(lo/100*n)],b[int(hi/100*n)]
if __name__=='__main__':
    root=sys.argv[1]; out=sys.argv[2]
    trials=[]
    for d in sorted(glob.glob(os.path.join(root,'*'))):
        rj=os.path.join(d,'trial.json')
        if not os.path.exists(rj): continue
        m=metrics(d)
        if not m: continue
        m['run']=os.path.basename(d); m['case']=json.load(open(rj))['case']; trials.append(m)
    with open(out,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(trials[0].keys())); w.writeheader(); [w.writerow(t) for t in trials]
    by={}
    for t in trials:
        try: b=int(t['run'][3:5])
        except Exception: continue
        by.setdefault(b,{})[t['case']]=t
    d99=[];rat=[];thr=[]
    for b,dd in by.items():
        if 'T0' in dd and 'T6' in dd:
            d99.append(dd['T6']['p99']-dd['T0']['p99']); rat.append(dd['T6']['rps']/dd['T0']['rps'])
            thr.append(dd['T6']['frac35']-dd['T0']['frac35'])
    if d99:
        lo,hi=boot(d99); rlo,rhi=boot(rat)
        print(json.dumps({'blocks':len(d99),'d_p99':statistics.mean(d99),'ci':[lo,hi],
                          'rps_ratio':statistics.mean(rat),'rps_ci':[rlo,rhi],'d_frac35':statistics.mean(thr)},indent=1))
    for c in ('T0','T6'):
        v=[t for t in trials if t['case']==c]
        print(c,'n',len(v),'p99_med',round(statistics.median(x['p99'] for x in v),2),'p999',round(statistics.mean(x['p999'] for x in v),2),'rps',round(statistics.mean(x['rps'] for x in v)),'frac35',round(statistics.mean(x['frac35'] for x in v),3))
