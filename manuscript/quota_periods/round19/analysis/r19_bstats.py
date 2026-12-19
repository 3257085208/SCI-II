#!/usr/bin/env python3
"""Round19 B-phase block-bootstrap statistics (B1 A/A, B2 monitoring, B3 switch)."""
import argparse,json,math
from pathlib import Path
import numpy as np,pandas as pd
ND_CDF=lambda z: 0.5*(1+math.erf(z/math.sqrt(2)))
SEED=19100; B=20000; MARGIN=1.05
def boot(vals,seed=SEED,B=B):
    x=np.asarray(vals,float); x=x[np.isfinite(x)&(x>0)]; n=len(x)
    if n<2: return None
    lr=np.log(x); rng=np.random.default_rng(seed); ix=rng.integers(0,n,size=(B,n)); bs=np.exp(lr[ix].mean(1)); dif=lr.mean()
    # TOST/bootstrap percentile CI of log ratio & ratio
    return {"n":n,"ratio":float(np.exp(dif)),"log_ratio":float(dif),"ci95_lo":float(np.quantile(bs,.025)),"ci95_hi":float(np.quantile(bs,.975)),"ci90_lo":float(np.quantile(bs,.05)),"ci90_hi":float(np.quantile(bs,.95)),"upper95_one_sided":float(np.quantile(bs,.95)),"lower95_one_sided":float(np.quantile(bs,.05)),"median_ratio":float(np.median(bs)),"sd_log":float(lr.std(ddof=1)),"se_log":float(lr.std(ddof=1)/math.sqrt(n)),"min":float(x.min()),"max":float(x.max()),"improved_blocks":int((lr<0).sum()),"worsened_blocks":int((lr>0).sum())}
def tost_stats(r):
    n=r["n"]; d=math.log(MARGIN); est=r["log_ratio"]; se=r["se_log"]
    p_low_tail=1-ND_CDF((est+d)/se) if se>0 else 0.0; p_high_tail=1-ND_CDF((d-est)/se) if se>0 else 0.0
    # bootstrap one-sided p values using centered bootstrap distribution
    rng=np.random.default_rng(SEED); # approximate from CI? recompute p via normal and bootstrap fraction not stored; store normal primary plus CI criterion
    return {"tost_p_lower_normal":float(p_low_tail),"tost_p_upper_normal":float(p_high_tail),"tost_p_normal":float(max(p_low_tail,p_high_tail)),"ci90_within_ratio_limits":bool(r["ci90_lo"]>=1/MARGIN and r["ci90_hi"]<=MARGIN),"ci95_excludes_zero_diff":bool(r["ci95_hi"]<1 or r["ci95_lo"]>1),"equivalence_by_ci90":bool(r["ci90_lo"]>=1/MARGIN and r["ci90_hi"]<=MARGIN)}
def holm(pvals):
    m=len(pvals); order=np.argsort(pvals); adj=np.ones(m); prev=0.0
    for rank,idx in enumerate(order):
        val=min(1.0,(m-rank)*pvals[idx]); prev=max(prev,val); adj[idx]=prev
    return adj
def closed_rate(w):
    # w rows for one run, stage; completed / (nwin*0.4) per closed stage; average geometric across stages
    vals=[]
    for stg,g in w.groupby("stage"):
        vals.append(g["n_completed"].sum()/(len(g)*0.4))
    return float(np.exp(np.mean(np.log(vals)))) if vals else np.nan
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--root",type=Path,required=True); ap.add_argument("--track",required=True); ap.add_argument("--out",type=Path,required=True); a=ap.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    arms_map={"b1_aa":["H5-A","H5-B"],"b2_monitor":["M0","M1","M2","M3"],"b3_switch":["S0","S1","S2","S3","S4","S5","S6"],"d_screen":["H5","H100","P0","P1","P2","P3","P4","P5","P6","P7"]}; arms=arms_map[a.track]
    ref={"b1_aa":"H5-B","b2_monitor":"M0","b3_switch":"S0","d_screen":"H5"}[a.track]
    rows=[]; ratio_rows=[]; summary={}
    for node in ("LEC-069","LEC-058"):
        res=a.root/"results"/node/"tracks"/a.track; runs=pd.read_csv(res/"runs.csv"); st=pd.read_csv(res/"stages.csv"); w=pd.read_csv(res/"windows.csv")
        missing=[]; blocks=sorted(runs.block.unique())
        for b in blocks:
            for arm in arms:
                if len(runs[(runs.block==b)&(runs.arm==arm)])!=1: missing.append((b,arm))
        # quality checks
        q={"node":node,"track":a.track,"planned_arm_runs":len(blocks)*len(arms),"observed_runs":len(runs),"missing_cells":missing,"failures_file_exists":(res/"failures.csv").exists(),"errors_nonempty":int((runs["error"].fillna("").astype(str)!="").sum()),"warm_mismatch":int((runs.warm_replies!=runs.warm_expected).sum())}
        for r in runs.sort_values(["block","order"]).itertuples():
            sr=st[(st.block==r.block)&(st.order==r.order)&(st.arm==r.arm)].sort_values("stage"); wr=w[(w.block==r.block)&(w.order==r.order)&(w.arm==r.arm)]
            closed=sr[sr["mode"]=="Closed16"]; closedw=wr[wr["mode"]=="Closed16"]
            p99s=closed["lat_p99"].astype(float).values; g4=float(np.exp(np.mean(np.log(sr["lat_p99"].astype(float))))) if len(sr)==4 else np.nan; gc=float(np.exp(np.mean(np.log(p99s)))) if len(p99s) else np.nan
            # for b3 prelude+closed G2 and closed Gc same single closed
            rate_vals=[]
            for stg,g in closedw.groupby("stage"): rate_vals.append(g["n_completed"].sum()/(len(g)*0.4))
            gcrate=float(np.exp(np.mean(np.log(rate_vals)))) if rate_vals else np.nan
            # entry setting before first closed window decision
            first=closedw.sort_values("win_global").iloc[0] if len(closedw) else None; entry=str(first["previous"]) if first is not None else str(r.initial_setting)
            sw=wr[wr["switched"].astype(str).str.lower()=="true"] if "switched" in wr else wr.iloc[0:0]
            switches=int(len(wr[wr["action"].astype(str).str.startswith("write_H")]) if "action" in wr else 0); rollbacks=0
            # entry_actual from first closed window actual? previous is before decision at first window, good; for scheduled switch before first window previous may not reflect; use actual setting from last window of prelude
            rows.append({"node":node,"block":int(r.block),"order":int(r.order),"arm":r.arm,"direction":r.direction,"G4_p99":g4,"Gc_closed_p99":gc,"Gc_closed_rate":gcrate,"entry_setting":entry,"switched_windows":switches,"closed_n":int(closed["n"].sum()),"closed_late":int(closed["late_replies"].sum()),"closed_p999":float(closed["lat_p999"].max()),"closed_max":float(closed["lat_max"].max()),"closed_rates_sum":float(closed["comp_rps"].sum()),"thread_cpu_s":r.thread_cpu_ns/1e9,"process_cpu_s":r.process_cpu_ns/1e9,"redis_cpu_s":(r.redis_usr_ms+r.redis_sys_ms)/1000.0,"wall_s":r.measured_wall_s,"steal_pct":r.steal_pct,"n_writes":int(r.n_writes),"n_forced_same_writes":int(getattr(r,"n_forced_same_writes",0) or 0),"guard_switches":int(r.guard_switches),"vol_ctxt":r.voluntary_ctxt_switches,"nonvol_ctxt":r.nonvoluntary_ctxt_switches,"sched_wait_ms":r.sched_wait_sum_ms,"nr_periods":r.nr_periods,"nr_throttled":r.nr_throttled,"throttled_usec":r.throttled_usec,"nr_bursts":r.nr_bursts,"burst_usec":r.burst_usec,"max_driver_late_ms":r.max_driver_late_ns/1e6,"max_write_ms":r.max_write_ns/1e6,"max_readback_ms":r.max_readback_dur_ns/1e6,"meter_event_calls":r.meter_event_calls,"monitor_event_cost_ns":getattr(r,"monitor_event_cost_ns",np.nan),"monitor_advance_cost_ns":getattr(r,"monitor_advance_cost_ns",np.nan),"monitor_event_ns_per_call":getattr(r,"monitor_event_cost_ns_per_event",np.nan),"monitor_advance_ns_per_window":getattr(r,"monitor_advance_cost_ns_per_window",np.nan),"monitor_mode":getattr(r,"monitor_mode",np.nan)})
        df=pd.DataFrame(rows); df=df[df.node==node] if len(df) else df
        # window-level monitor stats
        wsum={}
        for arm in arms:
            ww=w[w.arm==arm]; wsum[arm]={"guard_decision_cost_mean_ns":float(pd.to_numeric(ww["guard_decision_cost_ns"],errors="coerce").replace(0,np.nan).mean()) if len(ww) else np.nan,"decision_cost_mean_ns":float(pd.to_numeric(ww["decision_cost_ns"],errors="coerce").replace(0,np.nan).mean()) if len(ww) else np.nan,"sample_cost_mean_ns":float(ww["sample_cost_ns"].mean()),"write_n_rows":int((ww["write_ns"]!="").sum()),"wake_max_ms":float(ww["driver_late_ns"].max()/1e6),"wake_gt1ms_windows":int((ww["driver_late_ns"]>1e6).sum())}
        q["window_monitor_stats"]=wsum; summary[node]={**q,"blocks":len(blocks)}
        for met in ("Gc_closed_p99","G4_p99","Gc_closed_rate","closed_p999","closed_max","closed_n","closed_late"):
            p=df.pivot(index="block",columns="arm",values=met)
            for arm in arms:
                if arm==ref: continue
                r=boot((p[arm]/p[ref]).values); 
                if r:
                    row={"node":node,"track":a.track,"metric":met,"contrast":arm+"/"+ref,**r}
                    if a.track=="b1_aa" and met=="Gc_closed_p99": row.update(tost_stats(r))
                    ratio_rows.append(row)
        if a.track=="b1_aa" and "H5-A" in df.arm.unique():
            p=df.pivot(index="block",columns="arm",values="Gc_closed_p99"); rr=(p["H5-A"]/p["H5-B"]).values; lr=np.log(rr)
            # order effect: blocks where H5-A ran first vs second
            firsts=df[df.order==0].set_index("block").arm; mask=(firsts=="H5-A").reindex(p.index).values
            q["order_effect"]={"H5A_first_ratio":float(np.exp(lr[mask].mean())) if mask.sum() else None,"H5B_first_ratio":float(np.exp(lr[~mask].mean())) if (~mask).sum() else None,"ratio_of_ratios":float(np.exp(lr[mask].mean()-lr[~mask].mean())) if mask.sum() and (~mask).sum() else None,"n_AB":int(mask.sum()),"n_BA":int((~mask).sum())}
            # within/between variance components log H5A/H5B Gc
            Y=np.log(p[["H5-A","H5-B"]].values); gm=Y.mean(); bm=Y.mean(1)-gm; resid=Y-gm-bm[:,None]; q["aa_variance"]={"sd_between_block_log":float(bm.std(ddof=1)),"sd_within_block_log":float(math.sqrt((resid**2).sum()/(len(Y)-1))),"sd_log_ratio":float(lr.std(ddof=1))}
            # actual power at n=20 for observed sd and candidate theta
            se=lr.std(ddof=1)/math.sqrt(len(lr)); q["observed_se_log_ratio"]=float(se); q["observed_95_upper_log"]=float(lr.mean()+1.6448536269514722*se)
        # arm means summary
        summary[node]["arm_means"]=df.groupby("arm")[["G4_p99","Gc_closed_p99","Gc_closed_rate","thread_cpu_s","redis_cpu_s","meter_event_calls","monitor_event_cost_ns"]].mean().round(3).to_dict(orient="index")
    pd.DataFrame(rows).to_csv(a.out/f"{a.track}_block_metrics.csv",index=False); rdf=pd.DataFrame(ratio_rows); rdf.to_csv(a.out/f"{a.track}_ratios.csv",index=False)
    # Holm within track/node/family of primary contrast arms vs ref on Gc_closed_p99 and G4
    if len(rdf):
        rdf["p_normal_two_sided"]=2*(1-np.array([ND_CDF(abs(math.log(x))/1) for x in rdf["ratio"]])) # placeholder overwritten below
        ps=[]
        for x in rdf.itertuples(): ps.append(2*(1-ND_CDF(abs(x.log_ratio)/x.se_log)) if x.se_log>0 else 1.0)
        rdf["p_normal_two_sided"]=ps; rdf["holm_p_within_node_metric"]=np.nan
        for (node,met),g in rdf.groupby(["node","metric"]): rdf.loc[g.index,"holm_p_within_node_metric"]=holm(g["p_normal_two_sided"].values)
        rdf.to_csv(a.out/f"{a.track}_ratios.csv",index=False)
    (a.out/f"{a.track}_summary.json").write_text(json.dumps(summary,indent=2)+"\n"); print(a.track,"rows",len(rows),"ratios",len(ratio_rows)); print(json.dumps(summary,indent=2)[:1200])
if __name__=="__main__": main()