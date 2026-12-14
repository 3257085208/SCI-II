import hashlib, json, os, time, subprocess
root = os.getcwd()
def h(p):
    return hashlib.sha256(open(p,'rb').read()).hexdigest()
files = []
for d in ('preregistration.md','scripts/runner5b.py','plans/b1_plan.json','plans/b1_stratify.json','plans/b4_plan.json','plans/b5_plan_template.json','models/ideal_budget.py','models/linux_budget.py'):
    files.append((d, h(d)))
out = subprocess.run(['ssh','-i',os.path.expanduser('~/.ssh/id_ed25519'),'-p','2828','root@107.150.7.198',
  'cd /root/cpu-quota-study-round5b && sha256sum src/cpu_load4.elf scripts/runner5b.py plans/b1_plan.json plans/b1_stratify.json'],capture_output=True,text=True).stdout
srv = {}
for line in out.strip().split('\n'):
    if line.strip():
        a,b = line.split(None,1); srv[b.strip()] = a
cfg = {'round':'5B','frozen_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
       'frozen_local': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'frozen_monotonic_ns': time.monotonic_ns(),
       'kernel': os.uname().release, 'local': dict(files), 'server': srv,
       'note':'pilot data (data/raw/pilot*) excluded; formal runs start after this freeze'}
json.dump(cfg, open('frozen_config.json','w'), indent=1)
with open('SHA256SUMS_PRE.txt','w') as f:
    for p,v in files: f.write(v+'  '+p+'\n')
    for p,v in srv.items(): f.write(v+'  server:'+p+'\n')
print(json.dumps(cfg, indent=1)[:700])