#!/usr/bin/env python3
"""metrics5b.py -- shared metrics for round-5B runs (raw load.bin based)."""
import json, math, os

ITERS = 65536  # iterations per recorded sample (cpu_load4 --iters-per-sample default)

def read_bin(path):
    out = []
    with open(path,'rb') as f: b = f.read()
    for i in range(len(b)//16):
        out.append((int.from_bytes(b[16*i:16*i+8],'little'), int.from_bytes(b[16*i+8:16*i+16],'little')))
    return out

def run_metrics(d):
    meas = read_bin(os.path.join(d,'load.bin'))
    if len(meas) < 100: return None
    iv = [((meas[i][0]-meas[i-1][0])-(meas[i][1]-meas[i-1][1]))/1e6 for i in range(1,len(meas))]
    wall = [(meas[i][0]-meas[i-1][0])/1e6 for i in range(1,len(meas))]
    dur = (meas[-1][0]-meas[0][0])/1e9
    cpu = (meas[-1][1]-meas[0][1])/1e9
    n = len(meas)
    work = n * ITERS
    # longest continuous execution: consecutive intervals with off_cpu < 1 ms
    best = cur = 0.0
    for x, w in zip(iv, wall):
        if x < 1.0:
            cur += w; best = max(best, cur)
        else:
            cur = 0.0
    meta = json.load(open(os.path.join(d,'run.json')))
    ps = meta.get('proc_stat') or {}
    ctxt = (ps.get('after',{}).get('ctxt',0) - ps.get('before',{}).get('ctxt',0)) if ps else None
    steal = (ps.get('after',{}).get('steal',0) - ps.get('before',{}).get('steal',0)) if ps else None
    return {'run_id': meta.get('run_id'), 'case': meta.get('spec',{}).get('case'),
            'block': meta.get('spec',{}).get('block'), 'child_max': meta.get('spec',{}).get('child_max'),
            'duration_s': dur, 'samples': n, 'util': cpu/dur, 'work': work,
            'work_per_s': work/dur, 'us_per_work': cpu*1e6/work,
            'rate30': sum(1 for x in iv if x > 30)/dur, 'rate35': sum(1 for x in iv if x > 35)/dur,
            'rate40': sum(1 for x in iv if x > 40)/dur, 'rate45': sum(1 for x in iv if x > 45)/dur,
            'max_ms': max(iv), 'mean_ms': sum(iv)/len(iv), 'longest_run_ms': best,
            'n35': sum(1 for x in iv if x > 35), 'phase': meta.get('phase'),
            'affinity': meta.get('affinity'), 'ctxt': ctxt, 'steal': steal,
            'migrations': meta.get('nr_migrations'), 'status': meta.get('status')}

def collect(root):
    rows = []
    if not os.path.isdir(root): return rows
    for rid in sorted(os.listdir(root)):
        d = os.path.join(root, rid)
        if not os.path.isdir(d): continue
        if not os.path.exists(os.path.join(d,'run.json')): continue
        if not os.path.exists(os.path.join(d,'load.bin')): continue
        m = run_metrics(d)
        if m is not None: rows.append(m)
    return rows

def dump_csv(rows, path, fields=None):
    import csv
    fields = fields or list(rows[0].keys())
    with open(path,'w',newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
        for r in rows: w.writerow({k:r.get(k) for k in fields})