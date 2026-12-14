import hashlib, json, os, subprocess, time
root = os.getcwd()
def h(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
files = [(p, h(p)) for p in ('preregistration.md','scripts/runner6.py','plans/c1_plan.json','plans/pilot.json')]
out = subprocess.run(['ssh','-i',os.path.expanduser('~/.ssh/id_ed25519'),'-p','2828','root@107.150.7.198',
 'cd /root/cpu-quota-study-round6 && sha256sum src/cpu_load4.elf scripts/runner6.py plans/c1_plan.json'],
 capture_output=True, text=True).stdout
srv = {}
for line in out.strip().split('\n'):
    if line.strip():
        a, b = line.split(None, 1); srv[b.strip()] = a
cfg = {'round':'6','frozen_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
       'frozen_local':time.strftime('%Y-%m-%dT%H:%M:%S%z'),'monotonic_ns':time.monotonic_ns(),
       'kernel_target':'6.18.37-x64v3-xanmod1','local':dict(files),'server':srv,
       'note':'pilot (2 runs) excluded; C1 launches after this freeze'}
json.dump(cfg, open('frozen_config.json','w'), indent=1)
with open('SHA256SUMS_PRE.txt','w') as f:
    for p, v in files: f.write(v+'  '+p+'\n')
    for p, v in srv.items(): f.write(v+'  server:'+p+'\n')
print(json.dumps(cfg, indent=1)[:500])
