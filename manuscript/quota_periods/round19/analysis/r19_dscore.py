#!/usr/bin/env python3
"""Task D predeclared exploratory gate evaluation (no p-hacking; exact Protocol D thresholds)."""
import argparse,json,math
from pathlib import Path
import numpy as np,pandas as pd
CANDS=["P0","P1","P2","P3","P4","P5","P6","P7"]; BASES=["H5","H100"]
def geo(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)&(x>0)]; return float(np.exp(np.mean(np.log(x)))) if len(x) else np.nan
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--root",type=Path,required=True); ap.add_argument("--out",type=Path,required=True); a=ap.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    bm=pd.read_csv(a.out/"d_screen_block_metrics.csv"); rows=[]
    for node in ("LEC-069","LEC-058"):
      nb=bm[bm.node==node]; arms=BASES+CANDS
      # burst metric from raw stages
      st=pd.read_csv(a.root/"results"/node/"tracks"/"d_screen"/"stages.csv")
      def bmetric(g):
       vals={m:float(g[g["mode"]==m].lat_p99.iloc[0]) for m in ("B350","B200")}; return math.sqrt(vals["B350"]*vals["B200"]) if len(vals)==2 else np.nan
      burst=st.groupby(["block","order","arm"]).apply(bmetric).rename("burst_p99").reset_index(); nb=nb.merge(burst,on=["block","order","arm"],how="left")
      w=pd.read_csv(a.root/"results"/node/"tracks"/"d_screen"/"windows.csv")
      wc=w[w["mode"]=="Closed16"].sort_values(["block","order","arm","win_global"])
      wc["rank"]=wc.groupby(["block","order","arm"]).cumcount(); after=wc[wc["rank"]>=1]
      hfrac=after.groupby(["block","order","arm"]).apply(lambda g: float(np.mean(g["actual_setting"].astype(str)=="H100"))).rename("closed_after400_h100_frac").reset_index()
      lastH=wc.groupby(["block","order","arm"]).last()["actual_setting"].astype(str).eq("H100").groupby(level=[0,1,2]).first().rename("closed_end_H100").reset_index()
      nb=nb.merge(hfrac,on=["block","order","arm"],how="left").merge(lastH,on=["block","order","arm"],how="left")
      ctrlp=a.root/"results"/node/"tracks"/"d_screen"/"controls.csv"; swp=a.root/"results"/node/"tracks"/"d_screen"/"switches.csv"
      sw_counts={}
      for arm in arms:
       cnt=nb[nb.arm==arm]
       for z in cnt[["block","order","arm"]].itertuples():
        key=(z.block,z.order,z.arm); n_sw=int(w[(w.block==z.block)&(w.order==z.order)&(w.arm==z.arm)&(w["switched"].astype(str).str.lower()=="true")].shape[0])
        if ctrlp.exists(): n_sw+=int(pd.read_csv(ctrlp).query("block==@z.block and order==@z.order and arm==@z.arm and switched==True").shape[0])
        if swp.exists(): n_sw+=int(pd.read_csv(swp).query("block==@z.block and order==@z.order and arm==@z.arm").shape[0])
        sw_counts[key]=n_sw
      nb["total_switches"]=[sw_counts.get((int(z.block),int(z.order),z.arm),0) for z in nb.itertuples()]
      # decision cost per arm-run: controls decision mean if present else windows decision mean >0
      dcost={}
      if ctrlp.exists():
       c=pd.read_csv(ctrlp); c=c[c["switched"].notna()]; g=c.groupby(["block","order","arm"])["decision_cost_ns"].mean()
       for k,v in g.items(): dcost[k]=float(v)
      for z in nb[["block","order","arm"]].itertuples():
       if (z.block,z.order,z.arm) not in dcost:
        ww=w[(w.block==z.block)&(w.order==z.order)&(w.arm==z.arm)]; v=pd.to_numeric(ww["decision_cost_ns"],errors="coerce").replace(0,np.nan).mean(); dcost[(z.block,z.order,z.arm)]=float(v) if np.isfinite(v) else 0.0
      nb["decision_cost_mean_ns"]=[dcost[(int(z.block),int(z.order),z.arm)] for z in nb.itertuples()]
      piv={m:nb.pivot(index="block",columns="arm",values=m) for m in ("Gc_closed_p99","G4_p99","Gc_closed_rate","burst_p99","closed_after400_h100_frac","closed_end_H100","total_switches","decision_cost_mean_ns","thread_cpu_s","closed_late","closed_n")}
      for cand in CANDS:
       r={}
       try:
        r["closed_H5"]=geo(piv["Gc_closed_p99"][cand]/piv["Gc_closed_p99"]["H5"]); r["closed_P0"]=geo(piv["Gc_closed_p99"][cand]/piv["Gc_closed_p99"]["P0"]); r["rate_H5"]=geo(piv["Gc_closed_rate"][cand]/piv["Gc_closed_rate"]["H5"]); r["burst_H5"]=geo(piv["burst_p99"][cand]/piv["burst_p99"]["H5"]); r["G4_P0"]=geo(piv["G4_p99"][cand]/piv["G4_p99"]["P0"])
       except Exception as e: pass
       sub=nb[nb.arm==cand]
       frac_med=float(sub["closed_after400_h100_frac"].median()) if "closed_after400_h100_frac" in sub else np.nan
       unrec=int(sub["closed_end_H100"].fillna(False).sum()) if "closed_end_H100" in sub else np.nan
       sw_med=float(sub["total_switches"].median()) if len(sub) else np.nan; sw_max=float(sub["total_switches"].max()) if len(sub) else np.nan
       dc=float(sub["decision_cost_mean_ns"].mean()) if len(sub) else np.nan; cpu=float(sub["thread_cpu_s"].mean()) if len(sub) else np.nan; h5cpu=float(nb[nb.arm=="H5"]["thread_cpu_s"].mean())
       h5_late=float((nb[nb.arm=="H5"]["closed_late"].sum())/max(1,nb[nb.arm=="H5"]["closed_n"].sum())); late=float(sub["closed_late"].sum()/max(1,sub["closed_n"].sum()))
       checks={"c_closed_H5_le_1.05":bool(r.get("closed_H5",9)<=1.05),"c_closed_P0_lt_1":bool(r.get("closed_P0",9)<1.0),"c_rate_H5_ge_.98":bool(r.get("rate_H5",0)>=0.98),"c_burst_H5_le_1.05":bool(r.get("burst_H5",9)<=1.05),"c_G4_P0_le_1":bool(r.get("G4_P0",9)<=1.0),"c_closed_H100_after400_le_.05":bool(frac_med<=0.05),"c_unrecovered_zero":bool(unrec==0),"c_late_diff_le_.001":bool(late-h5_late<=0.001),"c_switch_median_le_10":bool(sw_med<=10),"c_decision_cost_le_5000ns":bool(dc<=5000),"c_cpu_le_1.05H5":bool(cpu<=1.05*h5cpu),"c_data_complete":bool(len(sub)==4)}
       rows.append({"node":node,"candidate":cand,"n_runs":len(sub),"closed_H5":r.get("closed_H5"),"closed_P0":r.get("closed_P0"),"rate_H5":r.get("rate_H5"),"burst_H5":r.get("burst_H5"),"G4_P0":r.get("G4_P0"),"closed_after400_h100_frac_median":frac_med,"unrecovered_closed_runs":unrec,"late_frac":late,"late_frac_H5":h5_late,"switch_median":sw_med,"switch_max":sw_max,"decision_cost_mean_ns":dc,"thread_cpu_s_mean":cpu,"thread_cpu_s_H5":h5cpu,"all_checks_pass":all(checks.values()),**checks})
    df=pd.DataFrame(rows); df.to_csv(a.out/"d_screen_gate.csv",index=False)
    # aggregate both nodes: eligible if all checks pass on both
    agg=df.groupby("candidate").agg(nodes=("node","nunique"),all_nodes_pass=("all_checks_pass","all"),mean_closed_H5=("closed_H5","mean"),mean_closed_P0=("closed_P0","mean"),mean_burst_H5=("burst_H5","mean"),mean_G4_P0=("G4_P0","mean"),max_after400_H100=("closed_after400_h100_frac_median","max"),max_switches=("switch_median","max"),mean_decision_cost_ns=("decision_cost_mean_ns","mean"),mean_cpu=("thread_cpu_s_mean","mean")).reset_index()
    agg["composite_score"]=agg[["mean_closed_H5","mean_burst_H5","mean_G4_P0"]].max(axis=1)
    agg=agg.sort_values(["all_nodes_pass","composite_score"],ascending=[False,True]); agg["selected"]=False
    elig=agg[agg.all_nodes_pass]
    if len(elig): agg.loc[elig.index[0],"selected"]=True
    agg.to_csv(a.out/"d_screen_gate_summary.csv",index=False)
    out={"eligible_candidates":elig["candidate"].tolist(),"selected":elig["candidate"].iloc[0] if len(elig) else None,"rule":"Protocol D predeclared gate; n=4 exploratory; no formal validation if none eligible"}
    (a.out/"d_screen_decision.json").write_text(json.dumps(out,indent=2)+"\n"); print(json.dumps(out,indent=2)); print(agg.round(3).to_string(index=False))
if __name__=="__main__": main()
