import hashlib, json, os, subprocess, time
root=os.getcwd()
def h(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
files=[(p,h(p)) for p in ('preregistration.md','scripts/bench_burst.py','scripts/bench_closed.py','scripts/r7_redis.py','scripts/r7_driver.py','plans/d1_plan.json')]
out=subprocess.run(['ssh','-i',os.path.expanduser('~/.ssh/id_ed25519'),'-p','22','root@82.157.113.92',
 'cd /root/r7 && sha256sum scripts/bench_burst.py scripts/bench_closed.py scripts/r7_redis.py plans/d1_plan.json'],capture_output=True,text=True).stdout
srv={}
for line in out.strip().split('\n'):
    if line.strip():
        a,b=line.split(None,1); srv[b.strip()]=a
cfg={'round':'7','frozen_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'frozen_local':time.strftime('%Y-%m-%dT%H:%M:%S%z'),
     'monotonic_ns':time.monotonic_ns(),'local':dict(files),'server':srv,
     'c_ref_rps':4000,'lambda_avg':3000,'burst':'period 200ms active 40ms','workload':'lua10k',
     'note':'pilot in data/pilot excluded; D1 launches after this freeze'}
json.dump(cfg,open('frozen_config.json','w'),indent=1)
with open('SHA256SUMS_PRE.txt','w') as f:
    for p,v in files: f.write(v+'  '+p+'\n')
    for p,v in srv.items(): f.write(v+'  server:'+p+'\n')
print(json.dumps(cfg,indent=1)[:400])
