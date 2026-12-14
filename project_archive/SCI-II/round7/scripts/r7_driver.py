#!/usr/bin/env python3
"""r7_driver.py -- run a Redis trial plan sequentially."""
import json, os, subprocess, sys
plan=json.load(open(sys.argv[1])); out=sys.argv[2]
os.makedirs(out,exist_ok=True)
for r in plan['runs']:
    d=os.path.join(out,r['run_id'])
    if os.path.exists(os.path.join(d,'trial.json')): continue
    cmd=['python3','/root/r7/scripts/r7_redis.py','--case',r['case'],'--parent',r['parent'],'--child',r['child'],
         '--client','/root/r7/'+r['client'],'--client-args',r['args'],'--warm','5','--duration','30','--out',d]
    p=subprocess.run(cmd,capture_output=True,text=True)
    print(r['run_id'],r['case'],p.stdout.strip()[-80:],p.stderr.strip()[-120:],flush=True)
