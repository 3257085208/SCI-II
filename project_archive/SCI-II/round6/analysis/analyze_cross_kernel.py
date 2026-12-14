#!/usr/bin/env python3
"""analyze_cross_kernel.py -- node-local analysis for C4 (natural scan + blocks)."""
import glob, json, math, os, random, statistics, sys

ITERS = 65536
def read_bin(p):
    b = open(p,'rb').read(); out=[]
    for i in range(len(b)//16):
        out.append((int.from_bytes(b[16*i:16*i+8],'little'), int.from_bytes(b[16*i+8:16*i+16],'little')))
    return out
def metrics(d):
    p = os.path.join(d,'load.bin')
    if not os.path.exists(p): return None
    m = read_bin(p)
    if len(m) < 100: return None
    iv = [((m[i][0]-m[i-1][0])-(m[i][1]-m[i-1][1]))/1e6 for i in range(1,len(m))]
    dur = (m[-1][0]-m[0][0])/1e9; cpu = (m[-1][1]-m[0][1])/1e9
    return {'duration':dur,'rate35':sum(1 for x in iv if x>35)/dur,'rate45':sum(1 for x in iv if x>45)/dur,
            'max':max(iv),'util':cpu/dur,'work_per_s':len(m)*ITERS/dur,'n':len(m)}
def phase(d):
    p = os.path.join(d,'statmon.tsv')
    if not os.path.exists(p): return None
    rows=[]
    for l in open(p).read().strip().split('\n')[1:]:
        f=l.split('\t')
        if len(f)>=7: rows.append((int(f[0]),int(f[1]),int(f[2]),int(f[3]),int(f[6])))
    pe=[]; ce=[]; prev=None
    for tb,tp,tc,pp,cp in rows:
        if prev:
            if pp-prev[0]==1:
                t=(prev[1]+tp)/2/1e6
                if 500<=t<=2800: pe.append(t)
            if cp-prev[4]==1:
                t=(prev[2]+tc)/2/1e6
                if 500<=t<=2800: ce.append(t)
        prev=(pp,tb,tp,tc,cp)
    def circ(ts):
        if not ts: return None
        tw=2*math.pi
        s=sum(math.sin(tw*t/50) for t in ts); c=sum(math.cos(tw*t/50) for t in ts)
        a=math.atan2(s,c)
        if a<0: a+=tw
        return a*50/tw
    a=circ(pe); b=circ(ce)
    return ((a-b)%50) if a is not None and b is not None else None
def collect(root):
    out=[]
    for d in sorted(glob.glob(os.path.join(root,'*'))):
        if not os.path.isdir(d): continue
        rj=os.path.join(d,'run.json')
        if not os.path.exists(rj): continue
        m=json.load(open(rj))
        if m.get('status')!='ok': continue
        mm=metrics(d)
        if not mm: continue
        mm['run']=m['run_id']; mm['case']=m['spec']['case']; mm['block']=m['spec'].get('block')
        mm['phase']=phase(d)
        out.append(mm)
    return out

def boot(vals, n=2000, seed=7, lo=2.5, hi=97.5):
    rnd=random.Random(seed); bs=[]
    for _ in range(n):
        s=[vals[rnd.randrange(len(vals))] for _ in range(len(vals))]; bs.append(sum(s)/len(s))
    bs.sort(); return bs[int(lo/100*n)], bs[int(hi/100*n)]

if __name__=='__main__':
    root=sys.argv[1]; out=sys.argv[2]
    nat=collect(os.path.join(root,'c4')) if os.path.isdir(os.path.join(root,'c4')) else []
    blk=collect(os.path.join(root,'c4b')) if os.path.isdir(os.path.join(root,'c4b')) else []
    probe=collect(os.path.join(root,'probe')) if os.path.isdir(os.path.join(root,'probe')) else []
    res={'natural':nat,'blocks':blk,'probe':probe}
    # per-case means for blocks
    cases={}
    for r in blk: cases.setdefault(r['case'],[]).append(r)
    summ={c:{'n':len(v),'rate35':sum(x['rate35'] for x in v)/len(v),'max':sum(x['max'] for x in v)/len(v),
             'work':sum(x['work_per_s'] for x in v)/len(v)} for c,v in cases.items()}
    # paired T6/T3/T1 vs T0
    byblk={}
    for r in blk: byblk.setdefault(r['block'],{})[r['case']]=r
    paired={}
    if 'T0' in cases:
        for c in ('T6','T3','T1'):
            d35=[]; ratios=[]
            for b,d in byblk.items():
                if 'T0' in d and c in d:
                    d35.append(d[c]['rate35']-d['T0']['rate35'])
                    if d['T0']['work_per_s']>0: ratios.append(d[c]['work_per_s']/d['T0']['work_per_s'])
            if d35:
                lo,hi=boot(d35)
                paired[c]={'d_rate35':sum(d35)/len(d35),'ci':[lo,hi],'work_ratio':sum(ratios)/len(ratios),
                           'blocks':len(d35),'work_min':min(ratios)}
    res['summary']=summ; res['paired']=paired
    json.dump(res, open(out,'w'))
    print(json.dumps({'summary':summ,'paired':paired,'natural_n':len(nat)}, indent=1))