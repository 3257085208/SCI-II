import csv, json, math, os, statistics
R = '/root/cpu-quota-study-round5b'
PERIOD = 50.0

def read_statmon(p):
    rows=[]
    for l in open(p).read().strip().split('\n')[1:]:
        if not l.strip(): continue
        f=l.split('\t')
        rows.append({'tb':int(f[0]),'tp':int(f[1]),'tc':int(f[2]),'p':int(f[3]),'pt':int(f[4]),'pu':int(f[5]),'c':int(f[6]),'ct':int(f[7]),'cu':int(f[8])})
    return rows

def circ(times):
    if not times: return None,0.0
    tw=2*math.pi
    s=sum(math.sin(tw*t/PERIOD) for t in times); c=sum(math.cos(tw*t/PERIOD) for t in times)
    r=math.hypot(s,c)/len(times); a=math.atan2(s,c)
    if a<0: a+=tw
    return a*PERIOD/tw, r

def phase(rows, t0=500, t1=2800):
    pe,ce,prev=[],[],None
    for s in rows:
        if prev is not None:
            if s['p']-prev['p']==1:
                t=(prev['tb']+s['tp'])/2/1e6
                if t0<=t<=t1: pe.append(t)
            if s['c']-prev['c']==1:
                t=(prev['tp']+s['tc'])/2/1e6
                if t0<=t<=t1: ce.append(t)
        prev=s
    pp,_=circ(pe); cp,_=circ(ce)
    return ((pp-cp)%PERIOD) if pp is not None and cp is not None else None

def load_metrics(d):
    b=open(os.path.join(d,'load.bin'),'rb').read()
    n=len(b)//16
    if n<100: return None
    iv=[]
    for i in range(1,n):
        t0=int.from_bytes(b[16*(i-1):16*(i-1)+8],'little'); c0=int.from_bytes(b[16*(i-1)+8:16*(i-1)+16],'little')
        t1=int.from_bytes(b[16*i:16*i+8],'little'); c1=int.from_bytes(b[16*i+8:16*i+16],'little')
        iv.append(((t1-t0)-(c1-c0))/1e6)
    dur=(int.from_bytes(b[16*(n-1):16*(n-1)+8],'little')-int.from_bytes(b[0:8],'little'))/1e9
    cpu=(int.from_bytes(b[16*(n-1)+8:16*(n-1)+16],'little')-int.from_bytes(b[8:16],'little'))/1e9
    return {'rate35':sum(1 for x in iv if x>35)/dur,'max':max(iv),'work_per_s':n*65536/dur,'util':cpu/dur,'n':n}

out={}
# B5 T1
t1=[]
for rid in sorted(os.listdir(os.path.join(R,'data/raw/b5'))):
    d=os.path.join(R,'data/raw/b5',rid)
    if not rid.endswith('T1'): continue
    m=load_metrics(d)
    if not m: continue
    ph=phase(read_statmon(os.path.join(d,'statmon.tsv')))
    t1.append({'run':rid,'phase':ph,**m})
out['b5_t1']={'n':len(t1),'mean_rate35':statistics.mean(x['rate35'] for x in t1),
  'high':sum(1 for x in t1 if x['rate35']>=6),
  'high_runs':[{'run':x['run'],'phase':round(x['phase'],2) if x['phase'] is not None else None,'rate35':round(x['rate35'],2),'max':round(x['max'],2)} for x in t1 if x['rate35']>=6],
  'max_overall':max(x['max'] for x in t1)}
# T0 throttle events in b4+b5
ev={'parent':0,'child':0,'runs':0}
t0=[]
for batch in ('b4','b5'):
    root=os.path.join(R,'data/raw',batch)
    for rid in sorted(os.listdir(root)):
        d=os.path.join(root,rid)
        if not os.path.isdir(d): continue
        spec=json.load(open(os.path.join(d,'run.json')))['spec']
        if spec['case'] not in ('T0','T0_B_51'): continue
        sm=read_statmon(os.path.join(d,'statmon.tsv'))
        dp=sm[-1]['pt']-sm[0]['pt']; dc=sm[-1]['ct']-sm[0]['ct']
        ev['parent']+=max(0,dp); ev['child']+=max(0,dc); ev['runs']+=1
        m=load_metrics(d); ph=phase(sm)
        t0.append({'run':rid,'batch':batch,'phase':ph,**m})
out['t0_throttle']=ev
out['t0_runs']=len(t0)
out['t0_phase_range']={'min':min(x['phase'] for x in t0 if x['phase'] is not None),'max':max(x['phase'] for x in t0 if x['phase'] is not None)}
out['t0_by_phase']=[{'run':x['run'],'batch':x['batch'],'phase':round(x['phase'],2),'rate35':round(x['rate35'],2),'max':round(x['max'],2)} for x in sorted(t0,key=lambda z:z['phase']) if x['phase'] is not None]
hi=[x for x in t0 if x['rate35']>=6]; lo=[x for x in t0 if x['rate35']<6]
out['t0_work']={'high_n':len(hi),'low_n':len(lo),'high_work':statistics.mean(x['work_per_s'] for x in hi) if hi else None,'low_work':statistics.mean(x['work_per_s'] for x in lo) if lo else None}
json.dump(out, open('/tmp/errata_check.json','w'), indent=1)
print(json.dumps({k:(v if k not in ('t0_by_phase',) else 'see file') for k,v in out.items()}, indent=1)[:1800])
