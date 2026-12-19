#!/usr/bin/env python3
"""Task A2 strata diagnostics from independent Closed16 slice metrics (descriptive; confounding retained)."""
import argparse
from pathlib import Path
import numpy as np,pandas as pd
import math
BOTS=20000
def boot_ratio(x,seed=19100):
    x=np.asarray(x,float); ok=np.isfinite(x)&(x>0); x=x[ok]; n=len(x)
    if n<2: return None
    lr=np.log(x); rng=np.random.default_rng(seed); bs=np.exp(lr[rng.integers(0,n,size=(BOTS,n))].mean(1)); est=float(np.exp(lr.mean()))
    return {"n_blocks":n,"ratio":est,"ci95_lo":float(np.quantile(bs,.025)),"ci95_hi":float(np.quantile(bs,.975)),"upper95_one_sided":float(np.quantile(bs,.95)),"improved_blocks":int(np.sum(lr<0))}
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--processed",type=Path,required=True); a=ap.parse_args(); d=a.processed
    st=pd.read_csv(d/"round18_closed_stage_slice_metrics.csv"); f=st[st["slice"]=="full56s"].copy()
    f["prior_load"]=np.where(f.direction=="forward", np.where(f.stage==1,"B350","B200"), np.where(f.stage==0,"none","B200"))
    rows=[]; corr=[]
    for node in ("LEC-069","LEC-058"):
      g=f[f.node==node]; bo_all=g[g.arm=="busy_only"].copy(); h5_all=g[g.arm=="H5"].copy()
      bo_all["prior_load"]=np.where(bo_all.direction=="forward", np.where(bo_all.stage==1,"B350","B200"), np.where(bo_all.stage==0,"none","B200"))
      def paired_ratio(sub_bo):
        keys=sub_bo[["block","stage"]].drop_duplicates()
        bb=sub_bo.groupby("block")["p99"].apply(lambda x: float(np.exp(np.mean(np.log(x.dropna())))) if len(x.dropna()) else np.nan)
        hh=h5_all.merge(keys,on=["block","stage"],how="inner").groupby("block")["p99"].apply(lambda x: float(np.exp(np.mean(np.log(x.dropna())))) if len(x.dropna()) else np.nan)
        j=pd.concat([bb.rename("busy"),hh.rename("h5")],axis=1).dropna(); return boot_ratio((j["busy"]/j["h5"]).values)
      for col in ("entry_setting","direction","stage","prior_load","switched_any"):
       for val in sorted(bo_all[col].astype(str).unique()):
        sub=bo_all[bo_all[col].astype(str)==val]
        r=paired_ratio(sub)
        if r: rows.append({"node":node,"stratum":col,"value":str(val),**r})
      # paired block-level all-stage matrix for trend/order
      bm=bo_all.groupby("block")["p99"].apply(lambda x: float(np.exp(np.mean(np.log(x.dropna()))))).to_frame("busy")
      hm=h5_all.groupby("block")["p99"].apply(lambda x: float(np.exp(np.mean(np.log(x.dropna()))))).to_frame("h5")
      bm=bm.join(hm,how="inner")
      # block halves trend for busy/h5 (all closed)
      bm=g.groupby(["block","arm"])["p99"].apply(lambda x: float(np.exp(np.mean(np.log(x.dropna())))) if len(x.dropna()) else np.nan).unstack()
      for lab,blks in [("blocks_0_9",range(0,10)),("blocks_10_19",range(10,20))]:
       sub=bm.loc[[b for b in blks if b in bm.index]]; r=boot_ratio((sub["busy_only"]/sub["H5"]).values)
       rows.append({"node":node,"stratum":"block_half","value":lab,**r})
      # order of arm execution: early order0-1 vs late2-4 for busy/H5? Need arm order in stage metrics; order is within-block order of the run itself not arm position; merge runs order by block/order/arm to get order relative? order column is run order position; stage metrics order is arm order position. For paired block ratio can stratify blocks by busy_only_run_order < H5_run_order? use stage metrics order field: order is each arm's run execution position (0..4). classify busy after H5? calculate.
      bo=g[g.arm=="busy_only"].groupby("block")["order"].first(); h5=g[g.arm=="H5"].groupby("block")["order"].first(); after=(bo>h5)
      for lab,mask in [("busy_run_after_H5",after),("busy_run_before_H5",~after)]:
       sub=bm.loc[[b for b in bm.index if mask.get(b,False)]]; r=boot_ratio((sub["busy_only"]/sub["H5"]).values)
       if r: rows.append({"node":node,"stratum":"relative_run_order","value":lab,**r})
      # Correlations stage-level busy_only p99 vs wake/switched delay
      bo=g[(g.arm=="busy_only")&(g.slice=="full56s")]
      for c in ("wake_max_ms","wake_mean_ms","steal_pct","stage"):
       x=pd.to_numeric(bo[c],errors="coerce"); y=pd.to_numeric(bo["p99"],errors="coerce"); ok=x.notna()&y.notna()
       if ok.sum()>2 and x[ok].nunique()>1:
        xr=x[ok].rank(method="average").values; yr=y[ok].rank(method="average").values; rho=float(np.corrcoef(xr,yr)[0,1]); nn=int(ok.sum()); tstat=rho*math.sqrt((nn-2)/max(1e-12,1-rho*rho)) if abs(rho)<1 else 99.0; p=math.erfc(abs(tstat)/math.sqrt(2)) if nn>2 else float("nan"); corr.append({"node":node,"arm":"busy_only","x":c,"y":"p99","n_stages":nn,"spearman_rho":rho,"p_value":p})
       else: corr.append({"node":node,"arm":"busy_only","x":c,"y":"p99","n_stages":int(ok.sum()),"spearman_rho":"constant_or_insufficient","p_value":""})
      # entry-condition transitions: busy_only entry H100 p99 early slices vs H5-entry; paired ratio busy H5 for entries? already; add arm-level medians
    pd.DataFrame(rows).to_csv(d/"round18_strata_ratios.csv",index=False); pd.DataFrame(corr).to_csv(d/"round18_strata_correlations.csv",index=False)
    print("strata rows",len(rows),"corr",len(corr))
    print(pd.DataFrame(rows).round(3).to_string(index=False)); print(pd.DataFrame(corr).round(3).to_string(index=False))
if __name__=="__main__": main()