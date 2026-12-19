#!/usr/bin/env python3
"""Read-only isolated-cgroup cpu.stat/cpu.pressure sampler for Task C; CLOCK_MONOTONIC ns."""
import argparse,csv,signal,sys,time
from pathlib import Path
FIELDS=["mono_ns","usage_usec","user_usec","system_usec","nr_periods","nr_throttled","throttled_usec","nr_bursts","burst_usec","some_avg10","some_total","full_avg10","full_total"]
def read_cpu_stat(p):
 d={}
 for ln in p.read_text().splitlines():
  a=ln.split()
  if len(a)==2: d[a[0]]=int(a[1])
 return d
def read_pressure(p):
 d={}
 try:
  for ln in p.read_text().splitlines():
   a=ln.split()
   if len(a)>=2 and a[0] in ("some","full"):
    d[a[0]+"_avg10"]=float(a[1].split("=")[1]); d[a[0]+"_total"]=int(a[2].split("=")[1])
 except Exception: pass
 return d
def main():
 ap=argparse.ArgumentParser(); ap.add_argument("--cgroup",type=Path,required=True); ap.add_argument("--out",type=Path,required=True); ap.add_argument("--interval-ms",type=float,default=5.0); a=ap.parse_args()
 state={"stop":False}
 def h(sig,frame): state["stop"]=True
 signal.signal(signal.SIGTERM,h); signal.signal(signal.SIGINT,h)
 with open(a.out,"w",newline="") as f:
  w=csv.DictWriter(f,fieldnames=FIELDS); w.writeheader()
  while not state["stop"]:
   t=time.monotonic_ns(); st=read_cpu_stat(a.cgroup/"cpu.stat"); pr=read_pressure(a.cgroup/"cpu.pressure")
   row={k:st.get(k,"") for k in FIELDS}; row["mono_ns"]=t
   for k in ("some_avg10","some_total","full_avg10","full_total"): row[k]=pr.get(k,"")
   w.writerow(row); f.flush(); time.sleep(a.interval_ms/1000.0)
 print("PROBE_DONE",file=sys.stderr)
if __name__=="__main__": main()
