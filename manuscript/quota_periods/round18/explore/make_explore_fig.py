#!/usr/bin/env python3
"""Exploratory descriptive figure (separate from formal main figures)."""
import argparse
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"svg.fonttype":"none","font.family":"DejaVu Sans","pdf.fonttype":42,"font.size":8})
LN=["H5","H100","Original","Sparse","busy_only"]
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--root",type=Path,required=True); ap.add_argument("--out",type=Path,required=True); a=ap.parse_args()
    fig,axes=plt.subplots(2,2,figsize=(9.2,5.4),layout="constrained")
    for j,h in enumerate(["LEC-069","LEC-058"]):
        df=pd.read_csv(a.root/"data"/f"explore_stage_rows_{h}.csv")
        for i,mode in enumerate(["B275","ClosedThink"]):
            ax=axes[j,i]; g=df[df["mode"]==mode].groupby("arm")["p99_ms"].apply(lambda x: float(np.exp(np.mean(np.log(x))))).reindex(LN)
            ax.bar(np.arange(len(LN)),g.values,color=["#555555","#c44d11","#155980","#197452","#7a3e9d"])
            for k,v in enumerate(g.values): ax.text(k,v,("%.1f"%v),ha="center",va="bottom",fontsize=7)
            ax.set_xticks(np.arange(len(LN))); ax.set_xticklabels(LN,rotation=15); ax.set_ylabel("geometric mean stage p99 (ms)"); ax.set_title(f"{h} exploratory {mode} (4 blocks; not formal)"); ax.spines[["right","top"]].set_visible(False)
    a.out.mkdir(parents=True,exist_ok=True)
    for fmt in ("svg","pdf"): fig.savefig(a.out/f"R18_Fig7_exploration.{fmt}",bbox_inches="tight")
    print("wrote exploratory figure")
if __name__=="__main__": main()
