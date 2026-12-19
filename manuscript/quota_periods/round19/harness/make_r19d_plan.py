#!/usr/bin/env python3
"""Deterministic exploratory screening plan for Task D (seed19020); frozen before any D measurement."""
import json,random,hashlib,argparse
from pathlib import Path
SEED=19020
NODES=["LEC-069","LEC-058"]
ARMS=["H5","H100","P0","P1","P2","P3","P4","P5","P6","P7"]
FWD=["B350","Closed16","B200","Closed16"]; REV=["Closed16","B200","Closed16","B350"]
STAGE_DEF={"B350":{"label":"B350","kind":"burst","dur_s":56.0,"period_ms":350,"width_ms":40,"reqs":1050},"B200":{"label":"B200","kind":"burst","dur_s":56.0,"period_ms":200,"width_ms":40,"reqs":600},"Closed16":{"label":"Closed16","kind":"closed","dur_s":56.0}}
def cfg(arm):
    base={"initial":"H5","monitor":"full","guard_shadow":True,"guard_rule":"guard","threshold":0.95,"decision_ms":400,"window_ms":400}
    if arm=="H5": return dict(base,controller=None)
    if arm=="H100": return dict(base,initial="H100",controller=None)
    if arm=="P0": return dict(base,controller="original")
    if arm=="P1": return dict(base,controller="sparse")
    if arm=="P2": return dict(base,controller="busy_only")
    if arm=="P3": return dict(base,controller="busy200",decision_ms=200,window_ms=200)
    if arm=="P4": return dict(base,controller="busy100",decision_ms=100,window_ms=100)
    if arm=="P5": return dict(base,controller="busy50",decision_ms=50,window_ms=50)
    if arm=="P6": return dict(base,controller="p6",decision_ms=100,window_ms=100,controller_args={"up_confirm":3,"up_threshold":0.80,"down_threshold":0.95,"min_rate":1500,"rollback_cooldown":3,"up_cooldown":1})
    if arm=="P7": return dict(base,controller="p7",decision_ms=400,window_ms=400,controller_args={"up_confirm":5,"up_threshold":0.65,"down_threshold":0.95,"min_rate":1500,"rollback_cooldown":4,"up_cooldown":2})
    raise ValueError(arm)
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--out",type=Path,required=True); a=ap.parse_args(); a.out.parent.mkdir(parents=True,exist_ok=True); rng=random.Random(SEED); plan=[]
    for node in NODES:
        for b in range(4):
            direction="forward" if b%2==0 else "reverse"; order=list(ARMS); rng.shuffle(order); off=rng.randrange(0,13)*25; seed=rng.randrange(1<<30)
            for oi,arm in enumerate(order):
                item={"phase":"d_screen","track":"d_screen","node":node,"block":b,"order":oi,"arm":arm,"direction":direction,"offset_ms":off,"offset_us":off*1000,"seed":seed,"warm_s":5.0,"stages":[dict(STAGE_DEF[x]) for x in (FWD if direction=="forward" else REV)]}
                item.update(cfg(arm)); plan.append(item)
    plan.sort(key=lambda x:(x["node"],x["block"],x["order"])); a.out.write_text(json.dumps(plan,indent=2,sort_keys=True)+"\n"); print("d_screen items",len(plan)); print(collections.Counter(x["node"] for x in plan) if False else "")
if __name__=="__main__": main()
# Note: import collections avoided; no measurement in this script.