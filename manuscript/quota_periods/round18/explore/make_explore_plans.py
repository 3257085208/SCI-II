#!/usr/bin/env python3
"""Generate frozen exploratory calibration and exploration plans (separate from formal main)."""
import argparse, csv, json, random
from pathlib import Path
NODES=["LEC-069","LEC-058"]; ARMS=["H5","H100","Original","Sparse","busy_only"]
BURST_CANDIDATES=[300,600,900,1200]  # req/frame at 275 ms period -> 1091,2182,3273,4364 req/s
THINK_CANDIDATES=[0.2,1,2,5,10,20]  # ms after observed reply before next send
def calib_plan():
    plan=[]
    for node in NODES:
        ori=0
        for R in BURST_CANDIDATES:
            plan.append({"track":"calib","node":node,"block":0,"order":ori,"arm":"H5","direction":"burst_calib","offset_ms":75,"offset_us":75000,"seed":17018,"warm_s":2.0,
                         "stages":[{"label":"B275_R%d"%R,"kind":"burst","dur_s":22.0,"period_ms":275,"width_ms":40,"reqs":R}]}); ori+=1
        for T in THINK_CANDIDATES:
            plan.append({"track":"calib","node":node,"block":0,"order":ori,"arm":"H5","direction":"think_calib","offset_ms":0,"offset_us":0,"seed":17018,"warm_s":2.0,
                         "stages":[{"label":"ClosedThink_T%g"%T,"kind":"closed_think","dur_s":22.0,"think_ms":T}]}); ori+=1
    return plan
def explore_plan(choice):
    plan=[]
    for node in NODES:
        R=float(choice[node]["burst_reqs"]); T=float(choice[node]["think_ms"])
        rng=random.Random(17018)
        for b in range(4):
            order=list(ARMS); rng.shuffle(order); off=rng.randrange(0,13)*25; seed=rng.randrange(1<<30)
            stages=[{"label":"B275","kind":"burst","dur_s":44.0,"period_ms":275,"width_ms":40,"reqs":int(R)},
                    {"label":"ClosedThink","kind":"closed_think","dur_s":44.0,"think_ms":T}]
            if b%2: stages=list(reversed(stages))
            for oi,arm in enumerate(order):
                plan.append({"track":"explore","node":node,"block":b,"order":oi,"arm":arm,"direction":"forward" if b%2==0 else "reverse","offset_ms":off,"offset_us":off*1000,"seed":seed,"warm_s":2.0,"stages":stages})
    plan.sort(key=lambda x:(x["node"],x["block"],x["order"]))
    return plan
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--mode",choices=["calib","explore"],required=True); ap.add_argument("--out",type=Path,required=True); ap.add_argument("--choice",type=Path); a=ap.parse_args()
    if a.mode=="calib": p=calib_plan()
    else: p=explore_plan(json.loads(a.choice.read_text()))
    a.out.parent.mkdir(parents=True,exist_ok=True); a.out.write_text(json.dumps(p,indent=2,sort_keys=True)+"\n"); print(a.mode,"items",len(p))
if __name__=="__main__": main()
