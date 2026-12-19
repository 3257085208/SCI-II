#!/usr/bin/env python3
"""Task B3 raw slice recomputation for scheduled-switch Closed16 stages (descriptive early slices; full56 primary)."""
import argparse,json,ctypes as ct,gzip,hashlib,math,time
from pathlib import Path
import numpy as np,pandas as pd
ARMS=["S0","S1","S2","S3","S4","S5","S6"]
SLICES=[(0,50,"0-50ms"),(0,100,"0-100ms"),(0,200,"0-200ms"),(0,400,"0-400ms"),(0,1000,"0-1s"),(1000,5000,"1-5s"),(5000,14000,"5-14s"),(14000,28000,"14-28s"),(28000,56000,"28-56s"),(0,56000,"full56s")]
def load_lib(so):
    lib=ct.CDLL(str(so)); lib.decode.argtypes=[ct.c_char_p,ct.c_size_t,ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_int64]; lib.decode.restype=ct.c_int; return lib
def qs(x):
    if len(x)==0: return [np.nan]*6
    return [float(np.quantile(x,q)) for q in (.5,.9,.95,.99,.999)]+[float(x.max())]
def boot_ratio(vals,seed=19100,B=20000):
    x=np.asarray(vals,float); x=x[np.isfinite(x)&(x>0)]; n=len(x)
    if n<2: return None
    lr=np.log(x); rng=np.random.default_rng(seed); bs=np.exp(lr[rng.integers(0,n,size=(B,n))].mean(1))
    return {"n_blocks":n,"ratio":float(np.exp(lr.mean())),"ci95_lo":float(np.quantile(bs,.025)),"ci95_hi":float(np.quantile(bs,.975)),"upper95_one_sided":float(np.quantile(bs,.95)),"improved_blocks":int((lr<0).sum())}
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--root",type=Path,required=True); ap.add_argument("--out",type=Path,required=True); ap.add_argument("--lib",type=Path,default=Path("/tmp/r19decode.so")); a=ap.parse_args(); a.out.mkdir(parents=True,exist_ok=True); lib=load_lib(a.lib); rows=[]; t0=time.time()
    for node in ("LEC-069","LEC-058"):
        res=a.root/"results"/node/"tracks"/"b3_switch"; runs=pd.read_csv(res/"runs.csv"); st=pd.read_csv(res/"stages.csv")
        for r in runs.itertuples():
            p=a.root/"raw"/node/r.raw_file; blob=p.read_bytes(); sha=hashlib.sha256(blob).hexdigest()
            if sha!=r.raw_sha256 or len(blob)!=int(r.raw_bytes): raise RuntimeError("raw sha/bytes "+str(p))
            data=gzip.decompress(blob); magic,hdrb,payload=data.split(b"\n",2); assert magic==b"R19RAW1"
            hdr=json.loads(hdrb.decode()); nst=len(hdr["stages"]); N=int(r.raw_records); counts=np.zeros(nst,dtype=np.int64); arr=np.empty((N,3),dtype=np.int64)
            rc=lib.decode(payload,len(payload),arr.ctypes.data,counts.ctypes.data,nst,N); assert rc==0
            sr=st[(st.block==r.block)&(st.order==r.order)&(st.arm==r.arm)].sort_values("stage"); closed=sr[sr["mode"]=="Closed16"]
            if len(closed)!=1: raise RuntimeError("expected one Closed16 stage row")
            z=closed.iloc[0]; si=int(z.stage); off=int(np.sum(counts[:si])); g=arr[off:off+counts[si]]; a_us=g[:,0]; s_us=g[:,1]; d_us=g[:,2]; origin=int(z.stage_start_rel_ns)//1000; lat=(d_us-a_us)/1000.0; send=(a_us-origin)/1000.0
            for lo,hi,lab in SLICES:
                mask=(send>=lo)&(send<hi) if hi<56000 else (send>=lo)&(send<=hi); x=lat[mask]; n=len(x); q50,q90,q95,q99,q999,qmax=qs(x)
                rows.append({"node":node,"block":int(r.block),"order":int(r.order),"arm":r.arm,"slice":lab,"n":int(n),"n_stage":len(x),"p50":q50,"p90":q90,"p95":q95,"p99":q99,"p999":q999,"max":qmax,"gt10_frac":float(np.mean(x>10)) if n else np.nan,"gt15_frac":float(np.mean(x>15)) if n else np.nan,"gt20_frac":float(np.mean(x>20)) if n else np.nan,"gt35_frac":float(np.mean(x>35)) if n else np.nan,"gt50_frac":float(np.mean(x>50)) if n else np.nan,"le250_frac":float(np.mean(x<=250)) if n else np.nan})
        print(node,"done",round(time.time()-t0,1),flush=True)
    df=pd.DataFrame(rows); df.to_csv(a.out/"b3_switch_slice_stage_metrics.csv",index=False)
    ratios=[]; pooled=[]
    for node in ("LEC-069","LEC-058"):
        sub=df[df.node==node]
        for slice_lab in [s[2] for s in SLICES]:
            ss=sub[sub.slice==slice_lab]; mat=ss.pivot(index="block",columns="arm",values="p99")
            for arm in ARMS[1:]:
                if "S0" in mat and arm in mat:
                    r=boot_ratio((mat[arm]/mat["S0"]).values)
                    if r: ratios.append({"node":node,"slice":slice_lab,"contrast":arm+"/S0",**r})
            for arm in ARMS:
                x=ss[ss.arm==arm]["n"]; p99med=ss[ss.arm==arm]["p99"].median(); pooled.append({"node":node,"slice":slice_lab,"arm":arm,"n_stage_median":float(x.median()) if len(x) else np.nan,"n_stage_min":int(x.min()) if len(x) else 0,"stage_p99_median":float(p99med) if len(x) else np.nan})
    pd.DataFrame(ratios).to_csv(a.out/"b3_switch_slice_ratios.csv",index=False); pd.DataFrame(pooled).to_csv(a.out/"b3_switch_slice_pooled_summary.csv",index=False); print("WROTE slices",len(df),"ratios",len(ratios))
if __name__=="__main__": main()
