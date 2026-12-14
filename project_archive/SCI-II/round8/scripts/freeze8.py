import hashlib, json, os, subprocess, time
root=os.getcwd()
def h(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
files=['preregistration.md','scripts/bench_async.py','scripts/bench_burst_serial.py','scripts/bench_closed.py','scripts/r8_redis.py',
       'plans/f1_async_burst.json','plans/f2_serial.json','plans/f3_closed.json','plans/f4_poisson.json','plans/f5_sensitivity.json','plans/f6_native.json']
loc={p:h(p) for p in files}
out=subprocess.run(['ssh','-i',os.path.expanduser('~/.ssh/id_ed25519'),'-p','22','root@82.157.113.92',
 'cd /root/r8 && sha256sum scripts/bench_async.py scripts/bench_burst_serial.py scripts/r8_redis.py'],capture_output=True,text=True).stdout
srv={}
for line in out.strip().split('\n'):
    if line.strip():
        a,b=line.split(None,1); srv[b.strip()]=a
cfg={'round':'8','frozen_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'frozen_local':time.strftime('%Y-%m-%dT%H:%M:%S%z'),
     'monotonic_ns':time.monotonic_ns(),'local':loc,'server':srv,'note':'F1..F6 launch after this freeze; pilot TA/TB/TC/TD excluded'}
json.dump(cfg,open('frozen_config.json','w'),indent=1)
with open('SHA256SUMS_PRE.txt','w') as f:
    for p,v in loc.items(): f.write(v+'  '+p+'\n')
    for p,v in srv.items(): f.write(v+'  server:'+p+'\n')
print(cfg['frozen_utc'], len(loc), len(srv))
