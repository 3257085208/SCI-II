#!/usr/bin/env python3
"""redis_driver.py -- run a list of Redis trials sequentially."""
import json, os, subprocess, sys
ap_plan, ap_out, ap_client = sys.argv[1], sys.argv[2], sys.argv[3]
plan = json.load(open(ap_plan))
os.makedirs(ap_out, exist_ok=True)
for i, r in enumerate(plan['runs']):
    d = os.path.join(ap_out, r['run_id'])
    os.makedirs(d, exist_ok=True)
    cmd = ['python3', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'redis_trial.py'),
           '--case', r['case'], '--parent', r['parent'], '--child', r['child'],
           '--rate', str(r['rate']), '--duration', str(r['duration']), '--mode', r.get('mode','get'), '--lua-iters', str(r.get('lua_iters', 200)), '--out', d, '--client', ap_client]
    p = subprocess.run(cmd, capture_output=True, text=True)
    print(r['run_id'], r['case'], r['rate'], p.stdout.strip()[-120:], p.stderr.strip()[-120:], flush=True)
    if p.returncode != 0:
        print('FAILED', r['run_id'], file=sys.stderr)