#!/usr/bin/env python3
"""redis_trial.py -- one Redis trial on a 2-vCPU host (Redis CPU0 in cgroup, client CPU1)."""
import argparse, json, os, shutil, signal, subprocess, sys, time

CGROOT = '/sys/fs/cgroup/cqstudy6r'
def w(p, v): open(p, 'w').write(str(v))
def rd(p):
    d = {}
    try:
        for l in open(os.path.join(p, 'cpu.stat')):
            k, v = l.split(); d[k] = int(v)
    except OSError: return None
    return d

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--case', required=True); ap.add_argument('--parent', required=True)
    ap.add_argument('--child', required=True); ap.add_argument('--rate', type=float, required=True)
    ap.add_argument('--duration', type=float, default=30); ap.add_argument('--warm', type=float, default=5)
    ap.add_argument('--mode', default='get'); ap.add_argument('--lua-iters', type=int, default=200); ap.add_argument('--port', type=int, default=6399)
    ap.add_argument('--out', required=True); ap.add_argument('--client', required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    os.makedirs(CGROOT, exist_ok=True)
    try:
        if 'cpu' not in open(os.path.join(CGROOT,'cgroup.subtree_control')).read():
            w(os.path.join(CGROOT,'cgroup.subtree_control'), '+cpu')
    except OSError:
        pass
    base = os.path.join(CGROOT, 'r%d' % int(time.time()*1000)); parent = os.path.join(base,'parent'); child = os.path.join(parent,'child')
    os.makedirs(child, exist_ok=True)
    w(os.path.join(base,'cgroup.subtree_control'), '+cpu')
    w(os.path.join(parent,'cgroup.subtree_control'), '+cpu')
    w(os.path.join(parent,'cpu.max'), args.parent)
    w(os.path.join(child,'cpu.max'), args.child)
    redis = subprocess.Popen(['taskset','-c','0','redis-server','--port',str(args.port),'--save','','--appendonly','no'],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.7)
    w(os.path.join(child,'cgroup.procs'), redis.pid)
    p0 = rd(parent); c0 = rd(child)
    time.sleep(args.warm)
    p1 = rd(parent); c1 = rd(child)
    t0 = time.monotonic()
    client = subprocess.Popen(['taskset','-c','1','python3',args.client,'--port',str(args.port),'--rate',str(args.rate),
                               '--duration',str(args.duration),'--mode',args.mode,'--lua-iters',str(args.lua_iters),'--out',os.path.join(args.out,'requests.csv')],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    # 1ms statmon during the measurement
    rows = ['t_ns,p_periods,p_throttled,p_usec,c_periods,c_throttled,c_usec']
    while client.poll() is None:
        ps = rd(parent); cs = rd(child); t = int((time.monotonic()-t0)*1e9)
        if ps and cs:
            rows.append('%d,%d,%d,%d,%d,%d,%d' % (t, ps['nr_periods'], ps['nr_throttled'], ps['throttled_usec'], cs['nr_periods'], cs['nr_throttled'], cs['throttled_usec']))
        time.sleep(0.001)
    out, err = client.communicate()
    p2 = rd(parent); c2 = rd(child)
    redis.send_signal(signal.SIGTERM); redis.wait(timeout=5)
    open(os.path.join(args.out,'statmon.tsv'),'w').write('\n'.join(rows)+'\n')
    meta = {'case': args.case, 'parent': args.parent, 'child': args.child, 'rate': args.rate,
            'duration': args.duration, 'warm': args.warm, 'mode': args.mode,
            'parent_before': p1, 'parent_after': p2, 'child_before': c1, 'child_after': c2,
            'wall_s': time.monotonic()-t0, 'client_out': out[-200:], 'client_err': err[-200:]}
    json.dump(meta, open(os.path.join(args.out,'trial.json'),'w'), indent=1)
    for d in (child, parent, base):
        try: os.rmdir(d)
        except OSError: pass
    print(json.dumps({k: meta[k] for k in ('case','rate','wall_s')}))

if __name__ == '__main__':
    main()