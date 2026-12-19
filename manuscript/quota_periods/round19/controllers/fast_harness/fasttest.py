import asyncio as aio,tempfile
from pathlib import Path
import r19dcore as core
class A:
 async def prepare(self,s): pass
 def build_request(self,i): return b"x\n"
 async def read_reply(self,r): await r.readline()
async def srv(p):
 async def h(r,w):
  try:
   while True:
    l=await r.readline()
    if not l: break
    w.write(b"ok\n"); await w.drain()
  finally: w.close()
 return await aio.start_unix_server(h,path=str(p))
async def main():
 with tempfile.TemporaryDirectory() as td:
  td=Path(td); sock=td/"s.sock"; s=await srv(sock)
  par=td/"par"; ch=par/"svc"; ch.mkdir(parents=True); (par/"cpu.max").write_text("50000 100000\n"); (ch/"cpu.max").write_text("2550 5000\n")
  stages=[{"label":"B350","kind":"burst","dur_s":0.8,"period_ms":200,"width_ms":40,"reqs":30},{"label":"Closed16","kind":"closed","dur_s":0.8}]
  cfg={"stages":stages,"offset_ms":0,"warm_s":0.2,"initial":"H5","monitor":"full","guard_shadow":False,"controller":"p6","decision_ms":50,"window_ms":50,"up_confirm":3,"up_threshold":0.8,"min_rate":100,"controller_args":{"up_confirm":3,"up_threshold":0.8,"min_rate":100},"seed":1}
  res=await core.run_sequence(sock,A(),cfg,{"parent":par,"child":ch},"P6",n_conns=8)
  s.close(); await s.wait_closed()
  ce=res["control_events"]; print("controls",len(ce),"switch events",len(res["switch_events"]),"final",res["final_setting"])
  assert len(ce)>2 and any(e.get("kind")=="fast_control" for e in res["switch_events"])
aio.run(main())
