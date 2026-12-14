#!/usr/bin/env python3
"""app_experiment.py -- run the loopback service inside cgroup D and measure tail latency."""
import argparse
import json
import os
import socket
import subprocess
import sys
import time

CGROOT = '/sys/fs/cgroup/cqstudy2'
SRV = '/root/cpu-quota-study-round2/src/app_server.elf'
GEN = '/root/cpu-quota-study-round2/scripts/loadgen.py'
PY = sys.executable


def w(p, v):
    open(p, 'w').write(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rate', type=float, required=True)
    ap.add_argument('--duration', type=float, default=20)
    ap.add_argument('--out', required=True)
    ap.add_argument('--iters', type=int, default=600000)
    ap.add_argument('--port', type=int, default=9101)
    ap.add_argument('--id', default='app')
    ap.add_argument('--late-ms', type=int, default=-1, help='>=0: write parent quota this many ms after server start')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=False)
    base = os.path.join(CGROOT, args.id)
    parent, child = os.path.join(base, 'parent'), os.path.join(base, 'parent', 'child')
    os.makedirs(child, exist_ok=True)
    w(os.path.join(base, 'cgroup.subtree_control'), '+cpu')
    w(os.path.join(parent, 'cgroup.subtree_control'), '+cpu')
    w(os.path.join(parent, 'cpu.max'), 'max 100000' if args.late_ms >= 0 else '50000 100000')
    w(os.path.join(child, 'cpu.max'), '25000 50000')
    meta = {'rate': args.rate, 'duration': args.duration, 'iters': args.iters, 'late_ms': args.late_ms}
    srv = subprocess.Popen([SRV, '--port', str(args.port), '--cpu', '0', '--iters', str(args.iters),
                            '--cgroup', child], stderr=subprocess.PIPE, text=True)
    for _ in range(200):
        try:
            s = socket.create_connection(('127.0.0.1', args.port), timeout=0.2); s.close(); break
        except OSError:
            time.sleep(0.02)
    if args.late_ms >= 0:
        time.sleep(args.late_ms / 1000.0)
        w(os.path.join(parent, 'cpu.max'), '50000 100000')
    t0 = time.monotonic()
    gen = subprocess.run([PY, GEN, '--port', str(args.port), '--rate', str(args.rate),
                          '--duration', str(args.duration), '--out', os.path.join(args.out, 'latency.csv'),
                          '--cpu', '1'], capture_output=True, text=True, timeout=args.duration + 60)
    wall = time.monotonic() - t0
    srv.terminate()
    try:
        err = srv.communicate(timeout=5)[1]
    except subprocess.TimeoutExpired:
        srv.kill(); err = ''
    meta['wall_s'] = round(wall, 2)
    meta['gen_stdout'] = gen.stdout.strip(); meta['gen_stderr'] = gen.stderr.strip()
    meta['server_stderr'] = (err or '').strip()
    meta['parent_stat'] = open(os.path.join(parent, 'cpu.stat')).read()
    meta['child_stat'] = open(os.path.join(child, 'cpu.stat')).read()
    json.dump(meta, open(os.path.join(args.out, 'meta.json'), 'w'), indent=1)
    for d in (child, parent, base):
        try: os.rmdir(d)
        except OSError: pass
    print(json.dumps({k: v for k, v in meta.items() if k not in ('parent_stat', 'child_stat')}))


if __name__ == '__main__':
    main()
