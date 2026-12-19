#!/usr/bin/env python3
"""Task A2: independent Round18 Closed16 per-request slice recomputation from archived R18 raw."""
import argparse,csv,gzip,hashlib,json,ctypes as ct,time
from pathlib import Path
import numpy as np, pandas as pd
ARMS=["H5","H100","Original","Sparse","busy_only"]
SLICES=[(0,50,"0-50ms"),(0,100,"0-100ms"),(0,200,"0-200ms"),(0,400,"0-400ms"),(0,1000,"0-1s"),(1000,5000,"1-5s"),(5000,14000,"5-14s"),(14000,28000,"14-28s"),(28000,56000,"28-56s"),(0,56000,"full56s")]
def load_lib(so):
    lib=ct.CDLL(str(so)); lib.decode.argtypes=[ct.c_char_p,ct.c_size_t,ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_int64]; lib.decode.restype=ct.c_int; return lib
def decode_raw(lib,path,expected):
    blob=path.read_bytes(); sha=hashlib.sha256(blob).hexdigest(); data=gzip.decompress(blob); magic,hdr_b,payload=data.split(b"\n",2)
    if magic!=b"R18RAW1": raise ValueError("magic")
    hdr=json.loads(hdr_b.decode()); nst=len(hdr["stages"]); counts=np.zeros(nst,dtype=np.int64); arr=np.empty((int(expected),3),dtype=np.int64)
    rc=lib.decode(payload,len(payload),arr.ctypes.data,counts.ctypes.data,nst,int(expected))
    if rc!=0: raise RuntimeError("decode rc%d"%rc)
    stages=[]; off=0
    for c in counts.tolist(): stages.append(arr[off:off+c]); off+=c
    assert off==expected; return hdr,stages,sha,len(blob)
def qs(x):
    if len(x)==0: return [np.nan]*6
    return [float(np.quantile(x,q)) for q in (.5,.9,.95,.99,.999)]+[float(x.max())]
def boot_ratio(mat,seed=19100,B=20000):
    # mat columns arms, rows blocks; NaN rows excluded; paired complete blocks
    ok=np.isfinite(mat).all(axis=1); m=mat[ok]; nb=len(m)
    if nb<2: return None
    rng=np.random.default_rng(seed); idx=rng.integers(0,nb,size=(B,nb)); lr=np.log(m)
    out={}
    for i,a in enumerate(ARMS):
        for j,b in enumerate(ARMS):
            if a==b: continue
            est=float(np.exp(np.mean(lr[:,i]-lr[:,j]))); dif=lr[:,i]-lr[:,j]; bs=np.exp(dif[idx].mean(axis=1))
            lo=float(np.quantile(bs,.025)); hi=float(np.quantile(bs,.975)); up=float(np.quantile(bs,.95)); low=float(np.quantile(bs,.05))
            out[(a,b)]={"n_blocks":nb,"ratio":est,"ci95_lo":lo,"ci95_hi":hi,"upper95_one_sided":up,"lower95_one_sided":low,"improved_blocks":int(np.sum(dif<0)),"worsened_blocks":int(np.sum(dif>0))}
    return out
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--r18",type=Path,required=True); ap.add_argument("--out",type=Path,required=True); ap.add_argument("--lib",type=Path,default=Path("/tmp/r18decode.so")); ap.add_argument("--max-runs",type=int,default=0); a=ap.parse_args(); a.out.mkdir(parents=True,exist_ok=True); lib=load_lib(a.lib)
    stage_rows=[]; ratio_rows=[]; pooled_rows=[]; t0=time.time()
    for node in ("LEC-069","LEC-058"):
        res=a.r18/"results"/node/"tracks"/"main"; runs=pd.read_csv(res/"runs.csv"); stages=pd.read_csv(res/"stages.csv"); wf=res/"windows.csv.gz"; wf=wf if wf.exists() else res/"windows.csv"; wins=pd.read_csv(wf)
        runs=runs[runs.arm.isin(ARMS)].sort_values(["block","order"]);
        if a.max_runs: runs=runs.head(a.max_runs)
        # stage metadata from windows: entry setting, switches in stage, wake max, switch delay
        meta={}
        for (blk,ordi), g in wins.groupby(["block","order"]):
            for stg, gs in g.groupby("stage"):
                first=gs.sort_values("win_global").iloc[0]; sw=gs[gs["switched"].astype(str).str.lower()=="true"]
                delays=pd.to_numeric(gs.get("effective_proxy_delay_ns",pd.Series(dtype=float)),errors="coerce")[gs["switched"].astype(str).str.lower()=="true"] if len(sw) else pd.Series(dtype=float)
                meta[(int(blk),int(ordi),int(stg))]={"entry":str(first.get("previous","")),"switched_n":int(len(sw)),"switch_max_delay_ms":float(delays.max()/1e6) if len(delays) else np.nan,"wake_max_ms":float(pd.to_numeric(gs["driver_late_ns"],errors="coerce").max()/1e6),"wake_mean_ms":float(pd.to_numeric(gs["driver_late_ns"],errors="coerce").mean()/1e6)}
        pooled={arm:{sl[2]:[] for sl in SLICES} for arm in ARMS}; pooled_counts={arm:{sl[2]:0 for sl in SLICES} for arm in ARMS}
        for ri,r in enumerate(runs.itertuples()):
            if r.arm not in ARMS: continue
            rawp=a.r18/"raw"/node/r.raw_file
            hdr,stgarr,sha,bl=decode_raw(lib,rawp,r.raw_records)
            if sha!=r.raw_sha256 or bl!=r.raw_bytes: raise RuntimeError("raw sha mismatch "+str(rawp))
            sr=stages[(stages.block==r.block)&(stages.order==r.order)&(stages.arm==r.arm)]
            for z in sr.itertuples():
                if str(z.mode)!="Closed16": continue
                origin_us=int(z.stage_start_rel_ns)//1000; end_us=int(z.stage_end_rel_ns)//1000
                arr=stgarr[int(z.stage)]; a_rel_us=arr[:,0]; s_rel_us=arr[:,1]; d_rel_us=arr[:,2]
                lat=(d_rel_us-a_rel_us)/1000.0; send=(a_rel_us-origin_us)/1000.0; n_all=len(lat)
                if z.n != n_all: raise RuntimeError("stage n mismatch")
                m=meta.get((int(r.block),int(r.order),int(z.stage)),{"entry":"","switched_n":0,"switch_max_delay_ms":np.nan,"wake_max_ms":np.nan,"wake_mean_ms":np.nan})
                for lo,hi,lab in SLICES:
                    mask=(send>=lo)&(send<hi) if hi<56000 else (send>=lo)&(send<=hi); x=lat[mask]; n=len(x)
                    q50,q90,q95,q99,q999,qmax=qs(x)
                    row={"node":node,"block":int(r.block),"order":int(r.order),"arm":r.arm,"direction":r.direction,"stage":int(z.stage),"slice":lab,"lo_ms":lo,"hi_ms":hi,"n":int(n),"n_stage_total":n_all,"p50":q50,"p90":q90,"p95":q95,"p99":q99,"p999":q999,"max":qmax,"gt10_frac":float(np.mean(x>10)) if n else np.nan,"gt15_frac":float(np.mean(x>15)) if n else np.nan,"gt20_frac":float(np.mean(x>20)) if n else np.nan,"gt35_frac":float(np.mean(x>35)) if n else np.nan,"gt50_frac":float(np.mean(x>50)) if n else np.nan,"le250_frac":float(np.mean(x<=250)) if n else np.nan,"entry_setting":m["entry"],"switched_stage_n":m["switched_n"],"switched_any":m["switched_n"]>0,"switch_max_delay_ms":m["switch_max_delay_ms"],"wake_max_ms":m["wake_max_ms"],"wake_mean_ms":m["wake_mean_ms"],"steal_pct":r.steal_pct}
                    stage_rows.append(row)
                    if n>0: pooled[r.arm][lab].append(x.astype(np.float32)); pooled_counts[r.arm][lab]+=n
            if (ri+1)%20==0: print(node,"decoded",ri+1,"/",len(runs),"elapsed",round(time.time()-t0,1),flush=True)
        # pooled exact descriptive stats & block-level p99 matrices
        for arm in ARMS:
            for lo,hi,lab in SLICES:
                if pooled[arm][lab]:
                    x=np.concatenate([v for v in pooled[arm][lab]]) if len(pooled[arm][lab])>1 else pooled[arm][lab][0]
                    p50,p90,p95,p99,p999,pmax=qs(x)
                    pooled_rows.append({"node":node,"arm":arm,"slice":lab,"n_requests":int(len(x)),"p50_ms":p50,"p90_ms":p90,"p95_ms":p95,"p99_ms":p99,"p999_ms":p999,"max_ms":pmax,"gt10_frac":float(np.mean(x>10)),"gt15_frac":float(np.mean(x>15)),"gt20_frac":float(np.mean(x>20)),"gt35_frac":float(np.mean(x>35)),"gt50_frac":float(np.mean(x>50)),"le250_frac":float(np.mean(x<=250))})
                else: pooled_rows.append({"node":node,"arm":arm,"slice":lab,"n_requests":0})
        # ratios over paired block Gc per slice; matrix block x arm, average two Closed16 stage p99 via sqrt product
        sdf=pd.DataFrame([r for r in stage_rows if r["node"]==node and r["arm"] in ARMS])
        for lo,hi,lab in SLICES:
            sub=sdf[sdf["slice"]==lab]
            # per block arm: geometric mean of p99 across closed stages; use stage p99 available (2 stages)
            matdf=sub.groupby(["block","arm"])["p99"].apply(lambda x: float(np.exp(np.mean(np.log(x.dropna())))) if len(x.dropna()) else np.nan).unstack()
            matdf=matdf.reindex(columns=ARMS)
            res=boot_ratio(matdf.values,seed=19100,B=20000)
            if res:
                for (aa,bb),vals in res.items(): ratio_rows.append({"node":node,"slice":lab,"contrast":aa+"/"+bb,**vals})
        print(node,"done blocks",len(runs),"elapsed",round(time.time()-t0,1),flush=True)
    pd.DataFrame(stage_rows).to_csv(a.out/"round18_closed_stage_slice_metrics.csv",index=False)
    pd.DataFrame(pooled_rows).to_csv(a.out/"round18_closed_slice_pooled_summary.csv",index=False)
    pd.DataFrame(ratio_rows).to_csv(a.out/"round18_closed_slice_ratios.csv",index=False)
    print("WROTE",len(stage_rows),len(pooled_rows),len(ratio_rows),"elapsed",round(time.time()-t0,1))
if __name__=="__main__": main()