#!/usr/bin/env python3
"""B1 order effect, variance and power sensitivity helper (reproducible)."""
import argparse,json,math
from pathlib import Path
import numpy as np,pandas as pd
from statistics import NormalDist
ND=NormalDist()
def main():
 ap=argparse.ArgumentParser(); ap.add_argument("--root",type=Path,required=True); ap.add_argument("--out",type=Path,required=True); a=ap.parse_args(); out={}
 for h in ("LEC-069","LEC-058"):
  bm=pd.read_csv(a.out/"b1_aa_block_metrics.csv"); x=bm[bm.node==h]
  p=x.pivot(index="block",columns="arm",values="Gc_closed_p99"); rr=(p["H5-A"]/p["H5-B"]).values; lr=np.log(rr)
  order0=x[x.order==0].set_index("block").arm; mask=(order0.reindex(p.index)=="H5-A").values; maskB=(order0.reindex(p.index)=="H5-B").values
  rA=float(np.exp(lr[mask].mean())); rB=float(np.exp(lr[maskB].mean()))
  Y=np.log(p[["H5-A","H5-B"]].values); gm=Y.mean(); bm_=Y.mean(1)-gm; res=Y-gm-bm_[:,None]
  g4=x.pivot(index="block",columns="arm",values="G4_p99"); g4r=(g4["H5-A"]/g4["H5-B"]).values
  out[h]={"H5A_first_ratio_Gc":rA,"H5B_first_ratio_Gc":rB,"AB":int(mask.sum()),"BA":int(maskB.sum()),"order_interaction_ratio_Afirst_vs_Bfirst":float(rA/rB),"sd_log_ratio_Gc":float(lr.std(ddof=1)),"var_between_block_log":float(bm_.var(ddof=1)),"var_within_block_residual_log":float((res**2).sum()/(len(Y)-1)),"icc_block":float(bm_.var(ddof=1)/(bm_.var(ddof=1)+(res**2).sum()/(len(Y)-1))),"G4_ratio_geo":float(np.exp(np.log(g4r).mean())),"G4_ratio_sd_log":float(np.log(g4r).std(ddof=1)),"G4_Improved":int((g4r<1).sum()),"Aarm_Gc_mean":float(p["H5-A"].mean()),"Barm_Gc_mean":float(p["H5-B"].mean())}
  for arm in ("H5-A","H5-B"):
   y=np.log(p[arm].values); blk=p.index.values; co=np.polyfit(blk,y,1); out[h][arm+"_slope_log_per_block"]=float(co[0]); out[h][arm+"_pct10"]=float((np.exp(co[0]*10)-1)*100)
 (a.out/"b1_aa_extra.json").write_text(json.dumps(out,indent=2)+"\n")
 rows=[]
 for h,sig in [("LEC-069",out["LEC-069"]["sd_log_ratio_Gc"]),("LEC-058",out["LEC-058"]["sd_log_ratio_Gc"]),("B1 pooled rms",math.sqrt((out["LEC-069"]["sd_log_ratio_Gc"]**2+out["LEC-058"]["sd_log_ratio_Gc"]**2)/2)),("R18 closed LEC-069",0.2547853640518964),("R18 closed LEC-058",0.22028438858131827)]:
  for th in (1.0,1.01,1.02,1.03,1.04):
   gap=math.log(1.05/th); n80=math.ceil(((ND.inv_cdf(.95)+ND.inv_cdf(.8))*sig/gap)**2); n90=math.ceil(((ND.inv_cdf(.95)+ND.inv_cdf(.9))*sig/gap)**2); p20=ND.cdf(gap*math.sqrt(20)/sig-ND.inv_cdf(.95))
   rows.append({"sigma_case":h,"sigma":sig,"true_ratio":th,"power_at_n20_analytic":p20,"n80_analytic":n80,"n90_analytic":n90})
 pd.DataFrame(rows).to_csv(a.out/"power_sensitivity_aa_sigma.csv",index=False)
 print(json.dumps({"b1":out,"power_rows":len(rows)},indent=1)[:800])
if __name__=="__main__": main()
