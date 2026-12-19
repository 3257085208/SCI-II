#!/usr/bin/env python3
"""Task D pre-screening: synthetic counterexamples and recorded-feature logic replay (NOT real latency evidence)."""
import argparse,json,math
from pathlib import Path
import numpy as np,pandas as pd
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"controllers"/"fast_harness"))
from policy import Policy
CANDS={"P0":{"rule":"original"},"P1":{"rule":"sparse"},"P2":{"rule":"busy_only","decision_ms":400,"window_ms":400,"threshold":.95},"P3":{"rule":"busy200","decision_ms":200,"window_ms":200,"threshold":.95},"P4":{"rule":"busy100","decision_ms":100,"window_ms":100,"threshold":.95},"P5":{"rule":"busy50","decision_ms":50,"window_ms":50,"threshold":.95},"P6":{"rule":"p6","decision_ms":100,"window_ms":100,"threshold":.95,"up_confirm":3,"up_threshold":.80,"down_threshold":.95,"min_rate":1500,"rollback_cooldown":3,"up_cooldown":1},"P7":{"rule":"p7","decision_ms":400,"window_ms":400,"threshold":.95,"up_confirm":5,"up_threshold":.65,"down_threshold":.95,"min_rate":1500,"rollback_cooldown":4,"up_cooldown":2}}
DT=0.05; T=60.0; N=int(T/DT); t=np.arange(N)*DT
def scenarios():
    S={}
    # fine 50ms traces defined by scenario intent, not from real latency measurements
    pulse=lambda period,width: ((t%period)<width).astype(float)
    S["sparse_open"]=dict(busy=0.85*pulse(.35,.05),rate=3000*np.ones(N),active=0.25+0.2*pulse(.35,.05),cv=1.2*np.ones(N))
    S["persistent_closed"]=dict(busy=np.ones(N),rate=4400*np.ones(N),active=np.ones(N),cv=np.zeros(N))
    S["closed_think"]=dict(busy=0.85+0.1*np.sin(t),rate=3800*np.ones(N),active=0.95*np.ones(N),cv=0.4*np.ones(N))
    S["overlapping_bursts"]=dict(busy=np.clip(0.7*pulse(.35,.22)+0.6*pulse(.5,.10),0,1),rate=3600*np.ones(N),active=0.8*pulse(.35,.22)+0.1,cv=0.8*np.ones(N))
    rng=np.random.default_rng(19019); states=rng.choice([0.15,0.85],N); S["random_bursts"]=dict(busy=np.array([states[i] for i in range(N)]),rate=3000*np.ones(N),active=0.5*np.ones(N),cv=1.0*np.ones(N))
    b=np.clip(rng.normal(.45,.15,N),0,1); S["poisson"]=dict(busy=b,rate=np.clip(rng.normal(3000,400,N),500,5000),active=np.clip(b*.8,0,1),cv=np.clip(rng.normal(.8,.15,N),.1,2))
    idle_b=np.zeros(N); idle_b[t<3]=1; idle_b[(t>=20)&(t<35)]=0.85*pulse(.35,.05)[(t>=20)&(t<35)]; S["long_idle"]=dict(busy=idle_b,rate=3000*np.ones(N)*((t>=20)&(t<35))+500*np.ones(N)*((t<3)|((t>=3)&(t<20))|(t>=35)),active=np.clip(idle_b,0.1,1),cv=1.0*np.ones(N))
    end_b=0.95*(t<5)+0.1*((t>=5)&(t<25))+1.0*((t>=25)&(t<35))+0.05*(t>=35); S["sudden_end"]=dict(busy=end_b,rate=3000*(t<5)+800*((t>=5)&(t<25))+4400*((t>=25)&(t<35))+500*(t>=35),active=np.clip(end_b*.8,0.1,1),cv=0.8*np.ones(N))
    alt=np.where((np.floor(t/0.2).astype(int)%2)==0,0.98,0.15); S["rapid_alternate"]=dict(busy=alt,rate=3000*np.ones(N),active=0.5*np.ones(N),cv=1.0*np.ones(N))
    S["light_load"]=dict(busy=0.05*np.ones(N),rate=300*np.ones(N),active=0.15*np.ones(N),cv=1.0*np.ones(N))
    return S
def run_trace(cfg,S):
    rule=cfg["rule"]; dec=cfg.get("decision_ms",400); win=cfg.get("window_ms",dec); kw={k:v for k,v in cfg.items() if k not in ("rule","decision_ms","window_ms")}; p=Policy(rule,**kw)
    h100=0; sw=0; roll=0; prom=0; n=0
    dec_s=dec/1000.0; win_s=win/1000.0
    for tms in np.arange(dec_s,T+1e-9,dec_s):
        i=int(round(tms/DT)); lo=max(0,int(round((tms-win_s)/DT)))
        busy=float(S["busy"][lo:i].mean()) if i>0 else 0.0; rate=float(S["rate"][lo:i].mean()) if i>0 else 0.0; active=float(S["active"][lo:i].mean()) if i>0 else 0.0; cv=float(S["cv"][lo:i].mean()) if i>0 else 0.0
        boundary=busy>=0.90; prev=p.h100
        if rule in ("p6","p7"): want,changed,_=p.step(rate,active,cv,busy,boundary,extra={"busy_window":busy,"pending":int(busy>0)})
        else: want,changed=p.step(rate,active,cv,busy,boundary,extra={"busy_window":busy})
        n+=1; h100+=int(p.h100); sw+=int(changed); roll+=int(prev and not p.h100); prom+=int((not prev) and p.h100)
    return {"ticks":n,"h100_frac":h100/n,"switches":sw,"promotions":prom,"rollbacks":roll}
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--root",type=Path,required=True); ap.add_argument("--out",type=Path,required=True); a=ap.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    rows=[]; S=scenarios()
    for sc,s in S.items():
        for cid,cfg in CANDS.items(): rows.append({"scenario":sc,"candidate":cid,"rule":cfg["rule"],**run_trace(cfg,s)})
    pd.DataFrame(rows).to_csv(a.out/"replay_synthetic_summary.csv",index=False)
    (a.out/"replay_synthetic_design.json").write_text(json.dumps({"note":"synthetic logic/counterexample simulation only; not real latency; fine trace 50ms,60s","candidates":CANDS,"scenarios":list(S)},indent=2)+"\n")
    # historical feature replay logic check for P0/P1/P2 on R18 windows (recorded 400ms features; NOT counterfactual latency)
    hist=[]
    for node in ("LEC-069","LEC-058"):
        w=pd.read_csv(a.root/"round18"/"results"/node/"tracks"/"main"/"windows.csv.gz")
        for arm in ("Original","Sparse","busy_only"):
            g=w[w.arm==arm]
            for cid in ("P0","P1","P2"):
                cfg=CANDS[cid]; p=Policy(cfg["rule"],threshold=.95); agree=0; sw=0; h=0; n=0
                for z in g.itertuples():
                    active=float(z.active_slot_frac); rate=float(z.sched_rps); cv=float(z.slot_cv); busy=float(z.busy); boundary=bool(z.boundary); prev=p.h100; want,ch=p.step(rate,active,cv,busy,boundary,extra={"busy_window":busy}); n+=1; agree+=int(want==bool(z.target=="H100") if z.target else False); sw+=int(ch); h+=int(want)
                hist.append({"node":node,"recorded_arm":arm,"candidate":cid,"windows":n,"target_agreement_fraction":agree/n if n else np.nan,"replayed_switches":sw,"h100_fraction":h/n if n else np.nan})
    pd.DataFrame(hist).to_csv(a.out/"replay_historical_features.csv",index=False)
    print("synthetic rows",len(rows),"historical",len(hist)); print(pd.DataFrame(rows).pivot(index="scenario",columns="candidate",values="switches").to_string())
if __name__=="__main__": main()