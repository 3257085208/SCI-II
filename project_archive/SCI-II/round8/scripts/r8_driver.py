#!/usr/bin/env python3
"""r8_driver.py -- run a plan of Redis trials (async/serial/closed clients)."""
import json, os, subprocess, sys
plan=json.load(open(sys.argv[1])); out=sys.argv[2]; root=sys.argv[3] if len(sys.argv)>3 else '/root/r8'
os.makedirs(out,exist_ok=True)
done=0; fail=0
for r in plan['runs']:
    d=os.path.join(out,r['run_id'])
    if os.path.exists(os.path.join(d,'trial.json')): continue
    cmd=['python3',root+'/scripts/r8_redis.py','--case',r['case'],'--parent',r['parent'],'--child',r['child'],
         '--client',root+'/'+r['client'],'--client-args',r['args'],'--warm','5','--duration','30','--out',d]
    p=subprocess.run(cmd,capture_output=True,text=True)
    ok = os.path.exists(os.path.join(d,'trial.json'))
    done += 1 if ok else 0; fail += 0 if ok else 1
    print(r['run_id'], r['case'], 'ok' if ok else 'FAIL', p.stderr.strip()[-100:], flush=True)
print('DONE ok=%d fail=%d'%(done,fail), flush=True)
