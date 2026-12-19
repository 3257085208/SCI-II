#!/usr/bin/env python3
"""Deterministic Round19 plans and random table (SEED=19019). No measurement here."""
import argparse,csv,hashlib,json,random,shutil
from pathlib import Path
SEED=19019
NODES=["LEC-069","LEC-058"]
FORWARD=["B350","Closed16","B200","Closed16"]
REVERSE=["Closed16","B200","Closed16","B350"]
STAGE_DEF={
    "B350":{"label":"B350","kind":"burst","dur_s":56.0,"period_ms":350,"width_ms":40,"reqs":1050},
    "B200":{"label":"B200","kind":"burst","dur_s":56.0,"period_ms":200,"width_ms":40,"reqs":600},
    "Closed16":{"label":"Closed16","kind":"closed","dur_s":56.0},
    "Pre12_B200":{"label":"Pre12_B200","kind":"burst","dur_s":12.0,"period_ms":200,"width_ms":40,"reqs":600},
}
def config_for(phase,arm):
    base={"initial":"H5","monitor":"full","guard_shadow":True,"guard_rule":"guard","controller":None,"seed_plan":SEED}
    if phase=="b1_aa":
        # H5-A and H5-B have byte-identical runtime config; only record label differs.
        base=dict(base); base.pop("seed_plan",None); return base
    if phase=="b2_monitor":
        base.pop("seed_plan",None)
        if arm=="M0": return {"initial":"H5","monitor":"M0","guard_shadow":False,"controller":None}
        if arm=="M1": return {"initial":"H5","monitor":"M1","guard_shadow":False,"controller":None}
        if arm=="M2": return {"initial":"H5","monitor":"M2","guard_shadow":True,"guard_rule":"busy_only","controller":None}
        if arm=="M3": return {"initial":"H5","monitor":"M3","guard_shadow":False,"controller":None,"forced_write_mode":"every_window"}
        raise ValueError(arm)
    if phase=="b3_switch":
        base.pop("seed_plan",None)
        if arm=="S0": return dict(base)
        if arm=="S1": return dict(base,forced_write_mode="every_window")
        if arm in ("S2","S3","S4","S5"):
            at={"S2":0,"S3":400,"S4":100,"S5":50}[arm]
            return dict(base,initial="H100",scheduled_switches=[{"stage":1,"at_ms":at,"target":"H5"}])
        if arm=="S6": return dict(base,initial="H100")
        raise ValueError(arm)
    raise ValueError(phase)
def build():
    rng=random.Random(SEED); rows=[]
    for node in NODES:
        # B1: 20 paired blocks, forward even / reverse odd; AB/BA balanced 5/5 within each direction
        for direction in ("forward","reverse"):
            blocks=[b for b in range(20) if ("forward" if b%2==0 else "reverse")==direction]
            first_idx=set(rng.sample(range(len(blocks)),len(blocks)//2))
            orders=[]
            for j,b in enumerate(blocks):
                orders.append(("H5-A","H5-B") if j in first_idx else ("H5-B","H5-A"))
            rng.shuffle(orders)
            for b,order in zip(blocks,orders):
                off=rng.randrange(0,13)*25; seed=rng.randrange(1<<30)
                for oi,arm in enumerate(order): rows.append({"phase":"b1_aa","node":node,"block":b,"order":oi,"arm":arm,"direction":direction,"offset_ms":off,"seed":seed,"warm_s":5.0,"stages":"|".join(FORWARD if direction=="forward" else REVERSE)})
        # B2: 15 paired blocks, forward even / reverse odd, arm order random
        for b in range(15):
            direction="forward" if b%2==0 else "reverse"; order=["M0","M1","M2","M3"]; rng.shuffle(order)
            off=rng.randrange(0,13)*25; seed=rng.randrange(1<<30)
            for oi,arm in enumerate(order): rows.append({"phase":"b2_monitor","node":node,"block":b,"order":oi,"arm":arm,"direction":direction,"offset_ms":off,"seed":seed,"warm_s":5.0,"stages":"|".join(FORWARD if direction=="forward" else REVERSE)})
        # B3: 20 paired blocks, 7 arms randomized, common 12s prelude then 56s closed16
        for b in range(20):
            order=["S0","S1","S2","S3","S4","S5","S6"]; rng.shuffle(order)
            off=rng.randrange(0,13)*25; seed=rng.randrange(1<<30)
            for oi,arm in enumerate(order): rows.append({"phase":"b3_switch","node":node,"block":b,"order":oi,"arm":arm,"direction":"fixed_prelude","offset_ms":off,"seed":seed,"warm_s":2.0,"stages":"Pre12_B200|Closed16"})
    return rows
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--out",type=Path,default=Path("freeze")); a=ap.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    rows=build(); cols=["phase","node","block","order","arm","direction","offset_ms","seed","warm_s","stages"]
    with open(a.out/"random_table.csv","w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(rows)
    for phase,track in (("b1_aa","b1_aa"),("b2_monitor","b2_monitor"),("b3_switch","b3_switch")):
        plan=[]
        for r in rows:
            if r["phase"]!=phase: continue
            stages=[dict(STAGE_DEF[x]) for x in r["stages"].split("|")]
            item={"phase":phase,"track":track,"node":r["node"],"block":int(r["block"]),"order":int(r["order"]),"arm":r["arm"],"direction":r["direction"],"offset_ms":int(r["offset_ms"]),"offset_us":int(r["offset_ms"])*1000,"seed":int(r["seed"]),"warm_s":float(r["warm_s"]),"stages":stages}
            item.update(config_for(phase,r["arm"])); plan.append(item)
        plan.sort(key=lambda x:(x["node"],x["block"],x["order"]))
        (a.out/(phase+"_plan.json")).write_text(json.dumps(plan,indent=2,sort_keys=True)+"\n")
        print(phase,len(plan))
    print("table rows",len(rows),"sha256",hashlib.sha256((a.out/"random_table.csv").read_bytes()).hexdigest())
if __name__=="__main__": main()
