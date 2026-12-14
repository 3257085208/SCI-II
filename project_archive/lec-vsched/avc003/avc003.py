#!/usr/bin/env python3
"""Adaptive-vCAP-003: end-to-end latency under equal mean CPU supply, different time structure.
No cpu.max changes. Structure comes from a co-pinned competitor's duty cycle.
Latency measured from SCHEDULED arrival time. Fixed iteration count per request. No skipping.
"""
import os, sys, time, json, random, statistics, subprocess

CPU = 3                 # pin everything to one physical CPU
DUR = 10.0              # seconds per run
REPS = 3
ITER = 30000            # fixed iterations per request
TIMEOUT_MS = 100.0
GROUPS = {              # competitor period in ms; steady uses 1 ms (fine-grained => flat supply)
    "S_steady": 1.0,
    "P_100ms": 100.0,
    "P_200ms": 200.0,
    "P_500ms": 500.0,
    "P_1000ms": 1000.0,
    "P_5000ms": 5000.0,
}
RATES = {"r100": 0.010, "r200": 0.005}

COMPETITOR = r'''
import time, sys, os
cpu=int(sys.argv[1]); P=float(sys.argv[2])/1000.0; dur=float(sys.argv[3])
os.sched_setaffinity(0,{cpu})
t0=time.monotonic(); end=t0+dur
cyc=2*P
while True:
    now=time.monotonic()
    if now>=end: break
    ph=(now-t0)%cyc
    if ph<P:
        b=time.monotonic()+min(P-ph, end-now)
        while time.monotonic()<b: pass
    else:
        s=time.monotonic()+min(cyc-ph, end-now)
        while True:
            r=s-time.monotonic()
            if r<=0: break
            time.sleep(min(r,0.002))
'''

def cpu_time(pid):
    with open(f"/proc/{pid}/stat") as f: p=f.read().split()
    return (int(p[13])+int(p[14]))/os.sysconf("SC_CLK_TCK")

def run_one(group, rate, rep):
    P = GROUPS[group]; arr = RATES[rate]
    # pre-generate arrival schedule
    n = int(DUR/arr)
    sched = [i*arr for i in range(n)]
    comp = subprocess.Popen([sys.executable,"-c",COMPETITOR,str(CPU),str(P),str(DUR+1.0)])
    time.sleep(0.05)
    pid = os.getpid()
    c0 = cpu_time(pid); t0 = time.monotonic()
    recs = []; done = 0; to = 0; maxq = 0
    for i, st in enumerate(sched):
        now = time.monotonic()-t0
        if st > now: time.sleep(st-now)
        q = i - done
        if q > maxq: maxq = q
        # fixed iteration count, NOT wall-clock spin
        x = 0
        for _ in range(ITER): x += 1
        end = time.monotonic()-t0
        lat = (end - st)*1000.0
        done += 1
        if lat > TIMEOUT_MS: to += 1
        recs.append((i, round(st*1000,3), round(end*1000,3), round(lat,3)))
    wall = time.monotonic()-t0
    c1 = cpu_time(pid)
    comp.terminate(); comp.wait(timeout=5)
    lats = sorted(r[3] for r in recs)
    def pct(p):
        if not lats: return float('nan')
        return round(lats[min(len(lats)-1,int(round(p/100*(len(lats)-1))))],3)
    cpu_pct = 100*(c1-c0)/wall
    return dict(group=group, rate=rate, rep=rep, wall_s=round(wall,3),
                actual_cpu_pct=round(cpu_pct,2), completed=done, scheduled=n,
                throughput=round(done/wall,1), timeouts=to,
                timeout_rate=round(100*to/max(1,n),2), max_queue=maxq,
                p50=pct(50), p95=pct(95), p99=pct(99),
                lat_mean=round(statistics.mean(lats),3) if lats else float('nan')), recs

def main():
    jobs=[(g,r,k) for g in GROUPS for r in RATES for k in range(1,REPS+1)]
    random.Random(20261213).shuffle(jobs)
    rows=[]; per=[]
    for g,r,k in jobs:
        row,recs = run_one(g,r,k)
        rows.append(row); per.extend([(g,r,k)+x for x in recs])
        print(json.dumps(row), flush=True)
    with open("/root/exp/avc003_runs.csv","w") as f:
        ks=["group","rate","rep","wall_s","actual_cpu_pct","completed","scheduled","throughput",
            "timeouts","timeout_rate","max_queue","p50","p95","p99","lat_mean"]
        f.write(",".join(ks)+"\n")
        for r in rows: f.write(",".join(str(r[k]) for k in ks)+"\n")
    with open("/root/exp/avc003_requests.csv","w") as f:
        f.write("group,rate,rep,idx,sched_ms,end_ms,latency_ms\n")
        for t in per: f.write(",".join(str(x) for x in t)+"\n")
    print("DONE")

if __name__=="__main__": main()
