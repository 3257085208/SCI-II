import hashlib, json, os, subprocess, time
root=os.getcwd()
def h(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
files=[(p,h(p)) for p in ('preregistration_extension.md','../round7/scripts/runner7.py','plans/e1_blocks.json','plans/e2_phase.json','plans/e3_matrix.json','plans/e4_intermittent.json')]
cfg={'ext':'round7plus','frozen_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'frozen_local':time.strftime('%Y-%m-%dT%H:%M:%S%z'),
     'monotonic_ns':time.monotonic_ns(),'local':dict(files),
     'note':'extension of round7; original frozen files untouched; launch after this freeze'}
json.dump(cfg,open('frozen_extension.json','w'),indent=1)
with open('SHA256SUMS_EXTENSION_PRE.txt','w') as f:
    for p,v in files: f.write(v+'  '+p+'\n')
print(cfg['frozen_utc'])
