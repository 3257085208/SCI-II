#!/usr/bin/env python3
"""Task C mechanism probe summary: cgroup cpu.stat increments + some_avg10 around scheduled H100->H5 switch."""
import argparse,os
from pathlib import Path
import numpy as np,pandas as pd
BINS=[(-2.0,0.0,"warm(-2..0)"),(0.0,12.0,"prelude(0-12s)"),(12.0,12.05,"closed 0-50ms"),(12.05,12.10,"50-100ms"),(12.10,12.20,"100-200ms"),(12.20,12.40,"200-400ms"),(12.40,12.50,"400-500ms"),(12.50,13.0,"0.5-1s"),(13.0,14.0,"1-2s"),(14.0,17.0,"2-5s"),(17.0,27.0,"5-15s"),(27.0,47.0,"15-35s"),(47.0,68.0,"35-56s")]
OFF={"S2":0.0,"S3":0.4,"S4":0.1}
def main():
 ap=argparse.ArgumentParser(); ap.add_argument("--mech-dir",type=Path,required=True); ap.add_argument("--out",type=Path,required=True); a=ap.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
 rows=[]; ev=[]; probe_rows=[]
 for h,tr in [("LEC-069","mechanism_probe_v2"),("LEC-058","mechanism_probe_v2b")]:
  tdir=a.mech_dir/h/"results"/h/"tracks"/tr; r=pd.read_csv(tdir/"runs.csv"); sw=pd.read_csv(tdir/"switches.csv") if (tdir/"switches.csv").exists() else pd.DataFrame()
  for z in r.itertuples():
   fn=tdir/os.path.basename(str(z.probe_file))
   if not fn.exists(): probe_rows.append({"node":h,"track":tr,"block":int(z.block),"order":int(z.order),"arm":z.arm,"probe_present":False}); continue
   d=pd.read_csv(fn); d["rel_s"]=(pd.to_numeric(d["mono_ns"])-int(z.absolute_ref_ns))/1e9; d=d.sort_values("rel_s").reset_index(drop=True)
   for c in ("nr_throttled","throttled_usec","usage_usec"): d[c]=pd.to_numeric(d[c],errors="coerce").ffill().fillna(0)
   d["dt"]=d.rel_s.diff().fillna(0); d["dnr"]=d.nr_throttled.diff().fillna(0); d["dthr"]=d.throttled_usec.diff().fillna(0); d["duse"]=d.usage_usec.diff().fillna(0)
   d["some_avg10"]=pd.to_numeric(d.get("some_avg10",np.nan),errors="coerce")
   for lo,hi,lab in BINS:
    x=d[(d.rel_s>=lo)&(d.rel_s<hi)&(d.dt>0)]; den=x.dt.sum()
    rows.append({"node":h,"track":tr,"block":int(z.block),"order":int(z.order),"arm":z.arm,"bin":lab,"n_samples":len(x),"duration_s":den,"throttle_us_per_s":float(x.dthr.sum()/den) if den>0 else np.nan,"throttles_per_s":float(x.dnr.sum()/den) if den>0 else np.nan,"usage_us_per_s":float(x.duse.sum()/den) if den>0 else np.nan,"pressure_some_avg10_mean":float(x.some_avg10.mean()) if len(x) and x.some_avg10.notna().any() else np.nan})
   if z.arm in OFF:
    ts=12.0+OFF[z.arm]; actual=ts
    if len(sw):
     q=sw[(sw.block==z.block)&(sw["order"]==z.order)&(sw.arm==z.arm)]
     if len(q): actual=float(pd.to_numeric(q.wake_rel_ns,errors="coerce").iloc[0])/1e9
    post=d[(d.rel_s>actual)&(d.dt>0)&((d.dnr>0)|(d.dthr>0))]
    first=float(post.rel_s.iloc[0]) if len(post) else np.nan; delay=(first-actual)*1000.0 if np.isfinite(first) else np.nan
    before=d[(d.rel_s>actual-0.3)&(d.rel_s<=actual)&(d.dt>0)]
    ev.append({"node":h,"track":tr,"block":int(z.block),"order":int(z.order),"arm":z.arm,"actual_write_rel_s":actual,"first_post_switch_throttle_increment_rel_s":first,"delay_ms":delay,"d_nr_before_300ms":float(before.dnr.sum()),"d_thr_us_before_300ms":float(before.dthr.sum()),"probe_present":True})
   probe_rows.append({"node":h,"track":tr,"block":int(z.block),"order":int(z.order),"arm":z.arm,"probe_present":True,"samples":len(d),"dt_med_ms":float(d.dt[d.dt>0].median()*1000) if (d.dt>0).any() else np.nan,"rel_min_s":float(d.rel_s.min()),"rel_max_s":float(d.rel_s.max())})
  if not (tdir/"probe_note.txt").exists(): pass
 D=pd.DataFrame(rows); D.to_csv(a.out/"mechanism_probe_binned_raw.csv",index=False)
 P=pd.DataFrame(probe_rows); P.to_csv(a.out/"mechanism_probe_file_audit.csv",index=False)
 E=pd.DataFrame(ev); E.to_csv(a.out/"mechanism_probe_switch_detection.csv",index=False)
 S=D.groupby(["node","arm","bin"]).agg(n_runs=("duration_s","size"),duration_s=("duration_s","sum"),throttle_us_per_s=("throttle_us_per_s","mean"),throttles_per_s=("throttles_per_s","mean"),usage_us_per_s=("usage_us_per_s","mean"),pressure_avg10=("pressure_some_avg10_mean","mean")).reset_index(); S.to_csv(a.out/"mechanism_probe_binned_summary.csv",index=False)
 print("probe files",int(P.probe_present.sum()),"/",len(P),"event rows",len(E)); print(P.groupby("node").agg(n=("probe_present","size"),present=("probe_present","sum"),dt_med_ms=("dt_med_ms","median")).round(2).to_string()); print(E.groupby(["node","arm"]).delay_ms.agg(["count","min","median","max"]).round(2).to_string())
if __name__=="__main__": main()
