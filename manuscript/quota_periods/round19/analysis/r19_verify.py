#!/usr/bin/env python3
"""Independent R19RAW1 archive verifier: SHA, record counts, send-time order, stage p99 vs stages.csv, planned counts. No harness imports."""
import argparse,csv,gzip,hashlib,json,ctypes as ct,math
from pathlib import Path
import numpy as np,pandas as pd
def load_lib(so):
    lib=ct.CDLL(str(so)); lib.decode.argtypes=[ct.c_char_p,ct.c_size_t,ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_int64]; lib.decode.restype=ct.c_int; return lib
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--root",type=Path,required=True); ap.add_argument("--node",required=True); ap.add_argument("--track",required=True); ap.add_argument("--out",type=Path,required=True); ap.add_argument("--lib",type=Path,default=Path("/tmp/r19decode.so")); a=ap.parse_args(); lib=load_lib(a.lib)
    res=a.root/"results"/a.node/"tracks"/a.track; runs=list(csv.DictReader(open(res/"runs.csv"))); stages=pd.read_csv(res/"stages.csv"); wins=pd.read_csv(res/"windows.csv")
    idxp=a.root/"raw"/a.node/"raw_index.csv"; allidx=list(csv.DictReader(open(idxp))); idx={r["file"]:r for r in allidx if r.get("track")==a.track and r.get("node")==a.node}
    if len(idx)==0:
        # archive per-track index fallback
        alt=a.root/"raw"/a.node/(a.track+"_raw_index.csv")
        if alt.exists(): idx={r["file"]:r for r in csv.DictReader(open(alt))}
    bad=0; examples=[]; total=0; max_p99_err=0.0; max_order_err=0.0
    def fail(msg):
        nonlocal bad; bad+=1
        if len(examples)<20: examples.append(msg)
    if len(idx)!=len(runs): fail(f"index rows {len(idx)} != runs {len(runs)}")
    for r in runs:
        rf=r["raw_file"]; p=a.root/"raw"/a.node/rf
        if not p.exists(): fail("missing raw "+rf); continue
        blob=p.read_bytes(); sha=hashlib.sha256(blob).hexdigest(); data=gzip.decompress(blob)
        if sha!=r["raw_sha256"] or len(blob)!=int(r["raw_bytes"]): fail(rf+" sha/bytes")
        ir=idx.get(rf)
        if ir is None or ir["sha256"]!=sha or int(ir["bytes"])!=len(blob) or int(ir["records"])!=int(r["raw_records"]): fail(rf+" index mismatch")
        magic,hdrb,payload=data.split(b"\n",2)
        if magic!=b"R19RAW1": fail(rf+" magic "+repr(magic)); continue
        hdr=json.loads(hdrb.decode()); nst=len(hdr["stages"]); N=int(r["raw_records"]); counts=np.zeros(nst,dtype=np.int64); arr=np.empty((N,3),dtype=np.int64)
        rc=lib.decode(payload,len(payload),arr.ctypes.data,counts.ctypes.data,nst,N)
        if rc!=0: fail(rf+" decode rc%d"%rc); continue
        sr=stages[(stages.block==int(r["block"]))&(stages.order==int(r["order"]))&(stages.arm==r["arm"])].sort_values("stage")
        if len(sr)!=nst: fail(rf+" stage rows"); continue
        off=0; total+=N
        for si,row in enumerate(sr.itertuples()):
            g=arr[off:off+counts[si]]; off+=counts[si]; n=len(g)
            if n!=int(row.n): fail(rf+f" stage{si} n {n}!={row.n}")
            if n and ((g[:,1]<g[:,0]).any() or (g[:,2]<g[:,1]).any()): fail(rf+f" stage{si} ordering")
            if n and (np.diff(g[:,0])<0).any(): fail(rf+f" stage{si} send unsorted")
            lat=(g[:,2]-g[:,0])/1000.0; q=float(np.quantile(lat,.99)) if n else 0.0; err=abs(q-float(row.lat_p99)); max_p99_err=max(max_p99_err,err)
            if err>0.004: fail(rf+f" stage{si} p99 err {err:.5f}")
            hdrst=hdr["stages"][si]; dur_s=float(hdrst["dur_s"])
            if hdrst["kind"]=="burst":
                dur_ns=int(round(dur_s*1e9)); period=int(hdrst["period_ms"]); exp=(dur_ns//(period*1_000_000))*int(hdrst["reqs"])
                if n!=exp or int(row.planned_n)!=exp: fail(rf+f" stage{si} planned count {n}/{exp}")
            if hdrst["kind"]=="closed_think":
                if n and not np.array_equal(g[:,0],g[:,1]): fail(rf+f" stage{si} think a!=s")
        if off!=N: fail(rf+" total records")
    # window structural checks
    win_expected=sum(int(round(float(x)/0.4)) for x in stages.dur_s)
    if len(wins)!=win_expected: fail(f"windows {len(wins)} != {win_expected}")
    out={"node":a.node,"track":a.track,"runs":len(runs),"raw_rows":total,"windows":len(wins),"mismatch_count":bad,"max_stage_p99_err_ms":max_p99_err,"examples":examples}
    a.out.parent.mkdir(parents=True,exist_ok=True); a.out.write_text(json.dumps(out,indent=2)+"\n"); print("R19_VERIFY",a.node,a.track,"runs",len(runs),"raw_rows",total,"windows",len(wins),"mismatch",bad,"max_p99_err",max_p99_err); raise SystemExit(1 if bad else 0)
if __name__=="__main__": main()
