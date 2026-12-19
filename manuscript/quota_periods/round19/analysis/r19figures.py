#!/usr/bin/env python3
import argparse,json,math
from pathlib import Path
import numpy as np,pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8,"axes.titlesize":9,"axes.labelsize":8,"xtick.labelsize":7,"ytick.labelsize":7,"legend.fontsize":7,"axes.spines.top":False,"axes.spines.right":False,"figure.dpi":160,"savefig.bbox":"tight"})
C={"blue":"#2f5d8a","orange":"#c9782b","green":"#3b7d4f","red":"#a63d40","purple":"#6b5b95","gray":"#666666","teal":"#2a8c82","pink":"#b85c8a"}
PAL=[C["blue"],C["orange"],C["green"],C["red"],C["purple"],C["teal"],C["pink"],C["gray"]]
def save(fig,out,name):
    out.mkdir(parents=True,exist_ok=True)
    for ext in ("svg","pdf"): fig.savefig(out/(name+"."+ext),format=ext)
    plt.close(fig)
def hline(ax,x=1,label=None,ls="--"): ax.axhline(x,color="#444444",lw=.7,ls=ls,zorder=0)
def logfmt(x,pos):
    return f"{x:g}"
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--root",type=Path,required=True); ap.add_argument("--out",type=Path,required=True); a=ap.parse_args(); P=a.root/"processed"; O=a.out
    # Page001 R18 busy_only/H5 slices
    d=pd.read_csv(P/"round18_closed_slice_ratios.csv"); d=d[d.contrast=="busy_only/H5"]
    order=["0-50ms","0-100ms","0-200ms","0-400ms","0-1s","1-5s","5-14s","14-28s","28-56s","full56s"]
    fig,ax=plt.subplots(figsize=(6.8,3.7)); x=np.arange(len(order)); hline(ax); hline(ax,1.05,"+5%",":")
    for i,(node,col) in enumerate([("LEC-069",C["blue"]),("LEC-058",C["orange"])]):
        dd=d[d.node==node].set_index("slice").reindex(order); off=(i-.5)*.16
        ax.errorbar(x+off,dd.ratio,yerr=[dd.ratio-dd.ci95_lo,dd.ci95_hi-dd.ratio],fmt="o",ms=3.2,capsize=1.8,lw=1.1,color=col,label=node)
    ax.axvline(3.5,color="#999999",lw=.6,ls=":"); ax.text(3.6,ax.get_ylim()[1]*.95,"early slices",fontsize=6.5,color="#555555")
    ax.set_xticks(x); ax.set_xticklabels(order,rotation=38,ha="right"); ax.set_ylabel("p99 ratio vs H5 (95% CI)"); ax.set_title("Round18 closed loop: busy_only vs H5 by request-age slice"); ax.legend(frameon=False,ncol=2,loc="upper right"); ax.set_yscale("log"); ax.yaxis.set_major_formatter(FuncFormatter(logfmt)); save(fig,O,"Page001")
    # Page002 R18 pooled closed p99/p999 by arm
    d=pd.read_csv(P/"round18_closed_slice_pooled_summary.csv"); d=d[d.slice=="full56s"]
    arms=["H5","H100","Original","Sparse","busy_only"]
    fig,axs=plt.subplots(1,2,figsize=(6.8,3.2),sharey=False)
    for ax,metric,ttl in zip(axs,["p99_ms","p999_ms"],["Closed16 p99","Closed16 p999"]):
        w=.36; xx=np.arange(len(arms))
        for i,(node,col) in enumerate([("LEC-069",C["blue"]),("LEC-058",C["orange"])]):
            dd=d[d.node==node].set_index("arm").reindex(arms); ax.bar(xx+(i-.5)*w,dd[metric],w,color=col,label=node,alpha=.9)
        ax.set_xticks(xx); ax.set_xticklabels(arms,rotation=28,ha="right"); ax.set_ylabel(metric.replace("_"," ")); ax.set_title(ttl); ax.grid(axis="y",lw=.3,alpha=.4)
    axs[0].legend(frameon=False,fontsize=6.5); fig.suptitle("Round18 pooled Closed16 tail latency (20 blocks per host)",y=1.02,fontsize=9); save(fig,O,"Page002")
    # Page003 B1 A/A ratios and CI
    d=pd.read_csv(P/"b1_aa_block_metrics.csv"); r=pd.read_csv(P/"b1_aa_ratios.csv"); r=r[(r.metric=="Gc_closed_p99")]
    fig,axs=plt.subplots(1,2,figsize=(6.8,3.2),gridspec_kw={"width_ratios":[1.15,1]})
    ax=axs[0]; hline(ax); hline(ax,1.05,"+5%",":"); hline(ax,1/1.05,"-5%",":"); hline(ax,.95238,"TOST lo",":")
    for i,(node,col) in enumerate([("LEC-069",C["blue"]),("LEC-058",C["orange"])]):
        x=d[d.node==node]; p=x.pivot(index="block",columns="arm",values="Gc_closed_p99"); rr=(p["H5-A"]/p["H5-B"]).values; ax.plot(np.arange(len(rr))+(i-.5)*.12,rr,"o",ms=2.7,color=col,alpha=.8,label=node)
    ax.set_xlabel("paired block"); ax.set_ylabel("Gc p99 ratio H5-A / H5-B"); ax.set_title("A/A per-block ratios"); ax.legend(frameon=False); ax.set_ylim(.65,1.35)
    ax=axs[1]; hline(ax); hline(ax,1.05,"1.05",":"); hline(ax,.95238,"TOST low",":"); y=np.arange(len(r))
    for yi,(_,z) in enumerate(r.iterrows()):
        col=C["blue"] if z.node=="LEC-069" else C["orange"]; ax.errorbar(z.ratio,yi,xerr=[[z.ratio-z.ci90_lo],[z.ci90_hi-z.ratio]],fmt="o",color=col,ms=3,lw=1.2,capsize=2); ax.plot([z.ci95_lo,z.ci95_hi],[yi-.16,yi-.16],color=col,lw=.6,alpha=.6)
    ax.set_yticks(y); ax.set_yticklabels(r.node.tolist()); ax.set_xlabel("ratio (dot: 90% CI; thin: 95% CI)"); ax.set_title("A/A equivalence uncertainty"); ax.set_xlim(.82,1.12); save(fig,O,"Page003")
    # Page004 B2 monitoring ratios
    d=pd.read_csv(P/"b2_monitor_ratios.csv"); metrics=["Gc_closed_p99","G4_p99","Gc_closed_rate"]; labels=["Closed16 p99","G4 p99","Closed rate"]; cons=["M1/M0","M2/M0","M3/M0"]
    fig,axs=plt.subplots(1,2,figsize=(6.8,3.2),sharey=False)
    for ax,node in zip(axs,["LEC-069","LEC-058"]):
        xx=np.arange(len(cons)); hline(ax,1.0); hline(ax,1.05,"1.05",":"); w=.23
        for j,(met,lab) in enumerate(zip(metrics,labels)):
            dd=d[(d.node==node)&(d.metric==met)].set_index("contrast").reindex(cons); ax.errorbar(xx+(j-1)*w,dd.ratio,yerr=[dd.ratio-dd.ci95_lo,dd.ci95_hi-dd.ratio],fmt="o",ms=3,capsize=2,lw=1,color=PAL[j],label=lab)
        ax.set_xticks(xx); ax.set_xticklabels(cons); ax.set_title(node+(" (clean)" if node=="LEC-069" else " (host anomaly blocks9-14)")); ax.set_ylabel("ratio vs M0 (95% CI)"); ax.grid(axis="y",lw=.3,alpha=.4)
    axs[0].legend(frameon=False,fontsize=6.5,loc="upper left"); fig.suptitle("B2 monitoring overhead: exploratory paired-block ratios",y=1.02,fontsize=9); save(fig,O,"Page004")
    # Page005 B3 full switch ratios
    d=pd.read_csv(P/"b3_switch_ratios.csv"); d=d[d.metric=="Gc_closed_p99"]; cons=["S1/S0","S2/S0","S3/S0","S4/S0","S5/S0","S6/S0"]
    fig,ax=plt.subplots(figsize=(6.8,3.3)); xx=np.arange(len(cons)); hline(ax); hline(ax,1.05,"1.05",":"); w=.35
    for i,(node,col) in enumerate([("LEC-069",C["blue"]),("LEC-058",C["orange"])]):
        dd=d[d.node==node].set_index("contrast").reindex(cons); ax.errorbar(xx+(i-.5)*w,dd.ratio,yerr=[dd.ratio-dd.ci95_lo,dd.ci95_hi-dd.ratio],fmt="o",ms=3.4,capsize=2,lw=1.1,color=col,label=node)
    ax.set_yscale("log"); ax.yaxis.set_major_formatter(FuncFormatter(logfmt)); ax.set_xticks(xx); ax.set_xticklabels(cons); ax.set_ylabel("Closed16 p99 ratio vs S0 (95% CI)"); ax.set_title("B3 scheduled H100->H5 switch: full 56 s closed-loop tail"); ax.legend(frameon=False); save(fig,O,"Page005")
    # Page006 B3 early slices LEC-069
    d=pd.read_csv(P/"b3_switch_slice_ratios.csv"); d=d[d.node=="LEC-069"]; ss=["0-50ms","0-100ms","0-200ms","0-400ms","0-1s","1-5s"]; cs=["S2/S0","S3/S0","S4/S0","S5/S0","S6/S0"]; labels=["S2 0ms","S3 400ms","S4 100ms","S5 50ms","S6 H100 fixed"]
    fig,ax=plt.subplots(figsize=(6.8,3.3)); hline(ax); xx=np.arange(len(ss))
    for j,(c,lab) in enumerate(zip(cs,labels)):
        dd=d[d.contrast==c].set_index("slice").reindex(ss); ax.plot(xx,dd.ratio,"o-",ms=3,lw=1.1,color=PAL[j],label=lab)
    ax.axvline(3.5,color="#999999",lw=.6,ls=":"); ax.set_yscale("log"); ax.yaxis.set_major_formatter(FuncFormatter(logfmt)); ax.set_xticks(xx); ax.set_xticklabels(ss); ax.set_ylabel("early-slice p99 ratio vs S0"); ax.set_title("B3 LEC-069 early latency slices (raw recomputation)"); ax.legend(frameon=False,fontsize=6.5,ncol=2); save(fig,O,"Page006")
    # Page007 D gate outcomes
    d=pd.read_csv(P/"d_screen_gate.csv"); cands=[f"P{i}" for i in range(8)]
    fig,axs=plt.subplots(1,2,figsize=(6.8,3.4),sharey=True)
    for ax,node in zip(axs,["LEC-069","LEC-058"]):
        dd=d[d.node==node].set_index("candidate").reindex(cands); hline(ax); hline(ax,1.05,"1.05",":"); xx=np.arange(len(cands))
        ax.plot(xx,dd.closed_H5,"o-",ms=3.5,lw=1.1,color=C["blue"],label="Closed16 Gc / H5")
        ax.plot(xx,dd.burst_H5,"s-",ms=3.2,lw=1.1,color=C["green"],label="Burst p99 / H5")
        ax.plot(xx,dd.G4_P0,"^-",ms=3.2,lw=1.1,color=C["red"],label="G4 / Original")
        ax.set_xticks(xx); ax.set_xticklabels(cands); ax.set_title(node); ax.set_ylabel("ratio (gate needs <=1.05 or <1 for G4)"); ax.grid(axis="y",lw=.3,alpha=.4)
    axs[0].legend(frameon=False,fontsize=6.3); fig.suptitle("D exploratory screening: gate metrics (no candidate passed all criteria)",y=1.02,fontsize=9); save(fig,O,"Page007")
    # Page008 synthetic switches
    d=pd.read_csv(P/"replay_synthetic_summary.csv"); scen=list(dict.fromkeys(d.scenario)); cs=[f"P{i}" for i in range(8)]
    fig,ax=plt.subplots(figsize=(6.8,3.3)); w=.5/len(cs); xx=np.arange(len(scen))
    for j,c in enumerate(cs):
        dd=d[d.candidate==c].set_index("scenario").reindex(scen); ax.bar(xx+(j-3.5)*w,dd.switches+0.05,w,color=PAL[j],label=c,bottom=0)
    ax.set_yscale("log"); ax.set_xticks(xx); ax.set_xticklabels(scen,rotation=30,ha="right"); ax.set_ylabel("switches (log; +0.05 for zero)"); ax.set_title("Synthetic trajectory screening: controller switches by scenario"); ax.legend(frameon=False,ncol=8,fontsize=6,loc="upper center",bbox_to_anchor=(.5,1.0)); save(fig,O,"Page008")
    # Page009 D switch counts and decision costs
    b=pd.read_csv(P/"d_screen_block_metrics.csv"); g=pd.read_csv(P/"d_screen_gate.csv"); cands=["P2","P3","P4","P5","P6","P7"]
    fig,axs=plt.subplots(1,2,figsize=(6.8,3.2))
    ax=axs[0]; xx=np.arange(len(cands)); w=.35
    for i,(node,col) in enumerate([("LEC-069",C["blue"]),("LEC-058",C["orange"])]):
        dd=g[g.node==node].set_index("candidate").reindex(cands); ax.bar(xx+(i-.5)*w,np.maximum(dd.switch_median,0.3),w,color=col,label=node)
    ax.axhline(10,color="#444444",lw=.8,ls="--"); ax.text(0,10.6,"gate 10",fontsize=6); ax.set_yscale("log"); ax.set_xticks(xx); ax.set_xticklabels(cands); ax.set_ylabel("median switches per run (log)"); ax.set_title("Control churn (0 shown as 0.3)"); ax.legend(frameon=False,fontsize=6.5)
    ax=axs[1]
    for i,(node,col) in enumerate([("LEC-069",C["blue"]),("LEC-058",C["orange"])]):
        dd=g[g.node==node].set_index("candidate").reindex(cands); ax.bar(xx+(i-.5)*w,dd.decision_cost_mean_ns/1000,w,color=col,label=node)
    ax.axhline(5,color="#444444",lw=.8,ls="--"); ax.text(0,5.2,"gate 5 us",fontsize=6); ax.set_xticks(xx); ax.set_xticklabels(cands); ax.set_ylabel("decision cost mean (us)"); ax.set_title("Controller decision cost"); save(fig,O,"Page009")
    # Page010 power curves
    d=pd.read_csv(P/"power_sensitivity_aa_sigma.csv"); fig,ax=plt.subplots(figsize=(6.8,3.3)); hline(ax,80,"80% power",":"); hline(ax,90,"90% power",":")
    sel=[("B1 pooledsigma", d[d.sigma_case=="B1 pooled rms"], C["blue"],"B1 A/A pooled sigma"),("R18 AMD",d[d.sigma_case=="R18 closed LEC-069"],C["orange"],"R18 closed LEC-069 sigma"),("R18 Intel",d[d.sigma_case=="R18 closed LEC-058"],C["green"],"R18 closed LEC-058 sigma")]
    for _,dd,col,lab in sel:
        ax.plot(dd.true_ratio,dd.n80_analytic,"o-",ms=3,lw=1.1,color=col,label=lab+" (80%)"); ax.plot(dd.true_ratio,dd.n90_analytic,"s--",ms=2.5,lw=.8,color=col,alpha=.7)
    ax.set_yscale("log"); ax.set_xlabel("true worst-case ratio vs H5 (5% margin)"); ax.set_ylabel("required paired blocks per host (log)"); ax.set_title("Analytic power sensitivity: blocks required (solid 80%, dashed 90%)"); ax.legend(frameon=False,fontsize=6.2); save(fig,O,"Page010")
    print("FIGURES_DONE",len(list(O.glob("Page*.svg"))))
if __name__=="__main__": main()
