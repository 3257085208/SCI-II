#!/usr/bin/env python3
"""Verify 100ms-scale quota switching actually takes effect (per-period delivered CPU)."""
import os, time
CG="/sys/fs/cgroup/avc002"
def w(p,v):
    open(os.path.join(CG,p),"w").write(v)
def usage():
    for l in open(os.path.join(CG,"cpu.stat")):
        if l.startswith("usage_usec"): return int(l.split()[1])
w("cpu.max","100000 100000"); time.sleep(0.2)
p=os.fork()
if p==0:
    t0=time.monotonic()
    while time.monotonic()-t0<3.0: pass
    os._exit(0)
open(os.path.join(CG,"cgroup.procs"),"w").write(str(p))
t0=time.monotonic(); u0=usage(); samples=[]
cur=None; last_u=u0; last_t=t0
while time.monotonic()-t0<2.4:
    el=time.monotonic()-t0
    q = 100 if (int(el/0.1)%2==0) else 50
    if q!=cur:
        w("cpu.max", f"{q*1000} 100000"); cur=q
    time.sleep(0.005)
    now=time.monotonic(); u=usage()
    if now-last_t>=0.1:
        samples.append((round(now-t0,3), round(100*(u-last_u)/1e6/(now-last_t),1)))
        last_u=u; last_t=now
os.waitpid(p,0)
print("t_s,delivered_cpu_pct")
for s in samples: print(f"{s[0]},{s[1]}")
w("cpu.max","100000 100000")
