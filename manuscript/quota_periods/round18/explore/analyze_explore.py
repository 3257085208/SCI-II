#!/usr/bin/env python3
"""Calibration load selection + descriptive exploratory analysis (never mixed into formal main stats)."""
import argparse, json
from pathlib import Path
import numpy as np, pandas as pd
BURST_CANDIDATES=[300,600,900,1200]; THINK_CANDIDATES=[0.2,1,2,5,10,20]; DEADLINE=250.0
ARMS=["H5","H100","Original","Sparse","busy_only"]
def gm(x): x=np.asarray(x,float); return float(np.exp(np.mean(np.log(x))))
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--root",type=Path,required=True); ap.add_argument("--mode",choices=["calib","explore"],required=True); ap.add_argument("--out",type=Path); a=ap.parse_args()
    root=a.root; data=root/"data"; data.mkdir(exist_ok=True); nodes=["LEC-069","LEC-058"]
    if a.mode=="calib":
        rows=[]; choice={}
        for node in nodes:
            st=pd.read_csv(root/"results"/node/"tracks"/"calib"/"stages.csv"); runs=pd.read_csv(root/"results"/node/"tracks"/"calib"/"runs.csv")
            assert len(runs)==len(st)==10 and (runs["error"].fillna("")=="").all()
            for r in st.itertuples():
                lab=r.mode
                if lab.startswith("B275_R"):
                    R=int(lab.split("_R")[1]); metric=f"burst275_R{R}"; val=float(R)
                else:
                    T=float(lab.split("_T")[1]); metric=f"closed_think_T{T:g}"; val=T
                rows.append({"node":node,"kind":"burst275" if lab.startswith("B275") else "closed_think","candidate":val,"label":lab,"n":r.n,"planned_n":r.planned_n if pd.notna(r.planned_n) else "", "p99_ms":r.lat_p99,"mean_ms":r.lat_mean,"late_replies":r.late_replies,"comp_rps":r.comp_rps,"sched_rps":r.sched_rps,"deadline_ok":bool(r.lat_p99<=DEADLINE)})
        c=pd.DataFrame(rows); c.to_csv(data/"calibration_summary.csv",index=False)
        for node in nodes:
            g=c[c.node==node]
            b=g[g.kind=="burst275"].sort_values("candidate"); ok=b[b.deadline_ok]; rsel=float(ok.candidate.max() if len(ok) else b.candidate.min())
            t=g[g.kind=="closed_think"].sort_values("candidate"); okt=t[t.deadline_ok]; tsel=float(okt.candidate.min() if len(okt) else t.candidate.max())
            choice[node]={"burst_reqs":int(rsel),"think_ms":tsel,"burst_offered_rps":float(rsel/0.275)}
        (data/"calib_choice.json").write_text(json.dumps(choice,indent=2)+"\n"); print(json.dumps(choice,indent=2)); print(c.round(2).to_string(index=False))
    else:
        allrows=[]; ratios=[]
        for node in nodes:
            runs=pd.read_csv(root/"results"/node/"tracks"/"explore"/"runs.csv"); st=pd.read_csv(root/"results"/node/"tracks"/"explore"/"stages.csv"); w=pd.read_csv(root/"results"/node/"tracks"/"explore"/"windows.csv")
            assert len(runs)==20 and len(st)==40
            for r in st.itertuples():
                allrows.append({"node":node,"block":r.block,"order":r.order,"arm":r.arm,"direction":r.direction,"stage":r.stage,"mode":r.mode,"n":r.n,"planned_n":r.planned_n if pd.notna(r.planned_n) else "","p99_ms":r.lat_p99,"mean_ms":r.lat_mean,"late_replies":r.late_replies,"comp_rps":r.comp_rps,"sched_rps":r.sched_rps})
            df=pd.DataFrame(allrows); df=df[df.node==node]
            # per block-arm geometric mean over both stages
            ba=df.groupby(["block","arm"]).p99_ms.apply(lambda x: gm(x)).reset_index(); ba.columns=["block","arm","G2_p99"]
            # arm/mode geomean across blocks
            for (arm,mode),g in df.groupby(["arm","mode"]):
                pass
            pr=ba.pivot(index="block",columns="arm",values="G2_p99")
            for base in ["H5","H100","Original","Sparse"]:
                rr=pr["busy_only"]/pr[base]
                ratios.append({"node":node,"contrast":"busy_only/"+base,"n_blocks":len(rr),"geo_mean_ratio":gm(rr),"min_ratio":float(rr.min()),"max_ratio":float(rr.max()),"per_block":";".join("%d:%.4f"%(i,v) for i,v in enumerate(rr.values))})
            # save summaries
            df.to_csv(data/f"explore_stage_rows_{node}.csv",index=False); ba.to_csv(data/f"explore_block_G2_{node}.csv",index=False)
        pd.DataFrame(ratios).to_csv(data/"explore_busy_ratios.csv",index=False)
        print(pd.DataFrame(ratios).round(3).to_string(index=False))
if __name__=="__main__": main()