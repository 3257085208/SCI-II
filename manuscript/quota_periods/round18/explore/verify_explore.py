#!/usr/bin/env python3
"""Lightweight independent raw verification for exploratory calibration/explore tracks (not formal stats)."""
import argparse, csv, ctypes as ct, gzip, hashlib, json
from pathlib import Path
import numpy as np

def load_lib(so):
    lib=ct.CDLL(str(so)); lib.decode.argtypes=[ct.c_char_p,ct.c_size_t,ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_int64]; lib.decode.restype=ct.c_int; return lib
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--root",type=Path,required=True); ap.add_argument("--node",required=True); ap.add_argument("--track",choices=["calib","explore"],required=True); ap.add_argument("--out",type=Path); ap.add_argument("--lib",type=Path,default=Path("/tmp/r18decode.so")); a=ap.parse_args()
    lib=load_lib(a.lib); res=a.root/"results"/a.node/"tracks"/a.track; raw=a.root/"raw"/a.node/a.track
    runs=list(csv.DictReader(open(res/"runs.csv"))); stages=list(csv.DictReader(open(res/"stages.csv"))); wins=list(csv.DictReader(open(res/"windows.csv")))
    idx={r["file"]:r for r in csv.DictReader(open(a.root/"raw"/a.node/(a.track+"_raw_index.csv")))}
    bad=0; maxerr=0.0; total_rows=0; examples=[]
    def fail(msg):
        nonlocal bad; bad+=1
        if len(examples)<10: examples.append(msg)
    if len(idx)!=len(runs): fail("index rows mismatch")
    for run in runs:
        p=raw/Path(run["raw_file"]).name; blob=p.read_bytes(); data=gzip.decompress(blob)
        if hashlib.sha256(blob).hexdigest()!=run["raw_sha256"] or len(blob)!=int(run["raw_bytes"]): fail(run["raw_file"]+" sha/bytes")
        ir=idx.get(run["raw_file"])
        if ir is None or ir["sha256"]!=run["raw_sha256"] or int(ir["bytes"])!=len(blob) or int(ir["records"])!=int(run["raw_records"]): fail(run["raw_file"]+" index")
        magic,hdr_b,payload=data.split(b"\n",2)
        if magic!=b"R18RAW1": fail(run["raw_file"]+" magic")
        hdr=json.loads(hdr_b.decode()); ns=len(hdr["stages"]); N=int(run["raw_records"])
        counts=np.zeros(ns,dtype=np.int64); arr=np.empty((N,3),dtype=np.int64)
        rc=lib.decode(payload,len(payload),arr.ctypes.data,counts.ctypes.data,ns,N)
        if rc!=0: fail(run["raw_file"]+" decode rc%d"%rc); continue
        off=0
        sruns=[s for s in stages if int(s["block"])==int(run["block"]) and int(s["order"])==int(run["order"])]
        if len(sruns)!=ns: fail(run["raw_file"]+" stage rows")
        for si,sr in enumerate(sruns):
            g=arr[off:off+counts[si]]; off+=counts[si]; n=len(g); total_rows+=n
            if n!=int(sr["n"]): fail(run["raw_file"]+" n mismatch")
            if (g[:,1]<g[:,0]).any() or (g[:,2]<g[:,1]).any(): fail(run["raw_file"]+" ordering")
            lat=(g[:,2]-g[:,0])/1000.0; q=float(np.quantile(lat,.99)) if n else 0.0; err=abs(q-float(sr["lat_p99"])); maxerr=max(maxerr,err)
            if err>0.004: fail(run["raw_file"]+" p99 err %.4f"%err)
            if hdr["stages"][si].get("kind")=="burst":
                if int(sr["planned_n"])!=n or int(hdr["stages"][si]["planned_n"])!=n: fail(run["raw_file"]+" burst planned count")
                # exact schedule count formula for 275ms/44s/reqs
                if hdr["stages"][si].get("period_ms")==275:
                    dur_ns=int(round(float(hdr["stages"][si]["dur_s"])*1e9)); exp=(dur_ns//(275*1_000_000))*int(hdr["stages"][si]["reqs"])
                    if n != exp: fail(run["raw_file"]+" expected B275 count")
            if hdr["stages"][si].get("kind")=="closed_think":
                if not np.array_equal(g[:,0],g[:,1]): fail(run["raw_file"]+" think a!=s")
        if off!=N: fail(run["raw_file"]+" total records")
    wins_expected=sum(110 if r.mode=="B275" else 110 for r in pd_iter(stages)) if False else None
    out={"node":a.node,"track":a.track,"runs":len(runs),"raw_rows":total_rows,"windows_rows":len(wins),"mismatch_count":bad,"max_stage_p99_err_ms":maxerr,"examples":examples}
    a.out.parent.mkdir(parents=True,exist_ok=True); a.out.write_text(json.dumps(out,indent=2)+"\n"); print("EXPLORE_VERIFY",a.node,a.track,"runs",len(runs),"raw_rows",total_rows,"windows",len(wins),"mismatch",bad,"max_p99_err",maxerr)
    raise SystemExit(1 if bad else 0)
def pd_iter(_): return []
if __name__=="__main__": main()