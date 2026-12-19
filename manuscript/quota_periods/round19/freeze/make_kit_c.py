import hashlib,json,datetime
from pathlib import Path
files=[Path("protocols/PROTOCOL_C_MECHANISM.md"),Path("freeze/mechanism_plan.json"),Path("controllers/probe_cgroup.py"),Path("controllers/fast_harness/mechanism_runner.py"),Path("controllers/fast_harness/r19dcore.py")]
rows=[]
for p in files:
 b=p.read_bytes(); rows.append({"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()})
with open("KIT_C.sha256","w") as f:
 for r in rows: f.write(r["sha256"]+"  "+r["path"]+"\n")
Path("FREEZE_C.json").write_text(json.dumps({"phase":"C_mechanism_observation","utc":datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),"plan":"freeze/mechanism_plan.json","rows":len(json.load(open("freeze/mechanism_plan.json"))),"files":rows,"note":"read-only cgroup counters/pressure; global tracepoints disabled for safety; separate from performance"},indent=2)+"\n")
