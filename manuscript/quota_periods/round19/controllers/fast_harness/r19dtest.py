#!/usr/bin/env python3
"""Round 19 local unit/integration tests with synthetic socket and temp cgroup files (no measurement)."""
import asyncio as aio, tempfile, time
from pathlib import Path
import r19core as core
from policy import Policy

def test_schedules():
    s350,m350=core.build_stage_schedule({"kind":"burst","dur_s":56.0,"period_ms":350,"width_ms":40,"reqs":1050},150)
    s200,m200=core.build_stage_schedule({"kind":"burst","dur_s":56.0,"period_ms":200,"width_ms":40,"reqs":600},150)
    assert len(s350)==168000 and len(s200)==168000 and s350==sorted(s350) and s200==sorted(s200)
    s275,m=core.build_stage_schedule({"kind":"burst","dur_s":44.0,"period_ms":275,"width_ms":40,"reqs":1200},0)
    assert len(s275)==192000
    print("schedules ok")

def test_policy():
    p=Policy("p6",up_confirm=3,up_threshold=.80,down_threshold=.95,min_rate=1500,rollback_cooldown=3)
    for _ in range(2): assert p.step(2000,.5,.8,.5,False,extra={})[:2]==(False,False)
    a,sw,info=p.step(2000,.5,.8,.5,False,extra={}); assert (a,sw)==(True,True),(a,sw,info)
    assert p.step(2000,.5,.8,.99,True,extra={})[:2]==(False,True)
    q=Policy("p7",up_confirm=5,up_threshold=.65,down_threshold=.95,min_rate=1500)
    for _ in range(4): assert q.step(2000,.5,.8,.5,False,extra={})[:2]==(False,False)
    assert q.step(2000,.5,.8,.5,False,extra={})[:2]==(True,True)
    for r in ("busy_only","busy50","busy100","busy200"): assert isinstance(Policy(r).step(3000,.5,.8,.5,False,extra={})[0],bool)
    print("policy ok")

class FakeAdapter:
    async def prepare(self,sock): pass
    def build_request(self,idx): return b"x\n"
    async def read_reply(self,reader):
        line=await reader.readline()
        if line!=b"ok\n": raise RuntimeError("bad reply %r"%line)
async def fake_server(path):
    async def handle(r,w):
        try:
            while True:
                line=await r.readline()
                if not line: break
                w.write(b"ok\n"); await w.drain()
        finally:
            w.close()
    return await aio.start_unix_server(handle,path=str(path))

async def one(td,arm,cfg,tag,switch=False):
    sock=td/(tag+".sock"); srv=await fake_server(sock)
    parent=td/(tag+"_parent"); child=parent/"service"; child.mkdir(parents=True)
    (parent/"cpu.max").write_text("50000 100000\n")
    (child/"cpu.max").write_text((cfg.get("initial","H5")=="H100" and "51000 100000\n" or "2550 5000\n"))
    try:
        res=await core.run_sequence(sock,FakeAdapter(),cfg,{"parent":parent,"child":child},arm,n_conns=4)
    finally:
        srv.close(); await srv.wait_closed()
    return res,child

async def test_modes():
    with tempfile.TemporaryDirectory() as td0:
        td=Path(td0)
        stages=[{"label":"B200","kind":"burst","dur_s":0.8,"period_ms":200,"width_ms":40,"reqs":30},{"label":"Closed16","kind":"closed","dur_s":0.8}]
        for mon in ("M0","M1","M2","M3"):
            cfg={"stages":stages,"offset_ms":0,"warm_s":0.4,"initial":"H5","monitor":mon,"guard_shadow":mon=="M2","guard_rule":"busy_only" if mon=="M2" else "guard","forced_write_mode":"every_window" if mon=="M3" else "","seed":1}
            res,child=await one(td,"B2_"+mon,cfg,"mon"+mon)
            ws=res["windows"]; assert len(ws)==4, (mon,len(ws))
            ev=res["meter_stats"]["event_calls"]
            assert (ev==0)==(mon=="M0"), (mon,ev)
            assert child.joinpath("cpu.max").read_text().strip()=="2550 5000"
            if mon=="M2": assert all(int(w["guard_decision_cost_ns"])>0 for w in ws) and all(w["switched"] in (False,True) for w in ws)
            if mon=="M3": assert all(str(w["action"]).startswith("write_same_H5") for w in ws)
            print("monitor",mon,"event_calls",ev,"writes",sum(str(w["action"]).startswith("write") for w in ws),"advance_cost",res["meter_stats"]["meter_advance_cost_ns"])
        cfg={"stages":[{"label":"Pre12_B200","kind":"burst","dur_s":0.8,"period_ms":200,"width_ms":40,"reqs":30},{"label":"Closed16","kind":"closed","dur_s":1.2}],"offset_ms":0,"warm_s":0.4,"initial":"H100","monitor":"full","guard_shadow":True,"scheduled_switches":[{"stage":1,"at_ms":100,"target":"H5"}],"seed":2}
        res,child=await one(td,"S4_dummy",cfg,"s4")
        assert len(res["switch_events"])==1 and res["switch_events"][0]["target"]=="H5" and res["switch_events"][0]["readback_text"]=="2550 5000"
        ev=res["switch_events"][0]; assert abs(ev["due_rel_ns"]-800_000_000-100_000_000)<1e6
        assert res["final_setting"]=="H5" and len(res["windows"])==5
        print("scheduled switch ok wake late ms",round(ev["schedule_wake_late_ns"]/1e6,3))
        # closed_think quick check: count at least some requests and no error
        cfg2={"stages":[{"label":"ClosedThink","kind":"closed_think","dur_s":0.8,"think_ms":0.2}],"offset_ms":0,"warm_s":0.2,"initial":"H5","monitor":"M1","guard_shadow":False,"seed":3}
        res2,_=await one(td,"think_dummy",cfg2,"think")
        assert len(res2["windows"])==2 and sum(s["n"] for s in res2["stage_summaries"])>0
        print("closed_think ok n",sum(s["n"] for s in res2["stage_summaries"]))

if __name__=="__main__":
    test_schedules(); test_policy(); aio.run(test_modes()); print("ALL R19 SMOKE TESTS PASSED")