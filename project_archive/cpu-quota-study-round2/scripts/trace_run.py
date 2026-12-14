#!/usr/bin/env python3
"""trace_run.py -- capture sched_switch/sched_wakeup for one workload run.

Uses a dedicated tracefs instance (no global tracing), filters on the
workload PID, and records the trace together with the raw samples and the
mono<->mono_raw clock offset.  With --no-trace it runs the same experiment
without any tracing, for the overhead comparison.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

TR = '/sys/kernel/tracing'
CGROOT = '/sys/fs/cgroup/cqstudy2'
BIN = '/root/cpu-quota-study-round2/src/cpu_load2.elf'


def w(path, val):
    with open(path, 'w') as f:
        f.write(val)


def clk(ns_clock):
    return time.clock_gettime_ns(ns_clock)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--id', required=True)
    ap.add_argument('--warmup-ms', type=int, default=3000)
    ap.add_argument('--measure-ms', type=int, default=5000)
    ap.add_argument('--parent-max', default='50000 100000')
    ap.add_argument('--child-max', default='25000 50000')
    ap.add_argument('--late-ms', type=int, default=-1, help='>0: write parent quota late (phase control)')
    ap.add_argument('--no-trace', action='store_true')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=False)
    base = os.path.join(CGROOT, args.id)
    parent = os.path.join(base, 'parent'); child = os.path.join(parent, 'child')
    os.makedirs(child, exist_ok=True)
    w(os.path.join(base, 'cgroup.subtree_control'), '+cpu')
    w(os.path.join(parent, 'cgroup.subtree_control'), '+cpu')
    w(os.path.join(parent, 'cpu.max'), 'max 100000' if args.late_ms >= 0 else args.parent_max)
    w(os.path.join(child, 'cpu.max'), args.child_max)

    inst = os.path.join(TR, 'instances', 'cq_' + args.id)
    tracing = not args.no_trace
    if tracing:
        if os.path.isdir(inst):
            shutil.rmtree(inst, ignore_errors=True)
        os.makedirs(inst)
        w(os.path.join(inst, 'trace_clock'), 'mono')
        w(os.path.join(inst, 'buffer_size_kb'), '16384')
        for ev in ('sched_switch', 'sched_wakeup', 'sched_migrate_task'):
            w(os.path.join(inst, 'events/sched', ev, 'enable'), '0')

    mono0 = clk(time.CLOCK_MONOTONIC); raw0 = clk(time.CLOCK_MONOTONIC_RAW)
    cmd = [BIN, '--cpu', '0', '--warmup-ms', str(args.warmup_ms), '--idle-ms', '0',
           '--measure-ms', str(args.measure_ms), '--cycles', '1', '--mode', 'direct',
           '--out-prefix', os.path.join(args.out, 'load'), '--label', 'trace',
           '--id', args.id, '--cgroup', child]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    meta = {'id': args.id, 'pid': proc.pid, 'tracing': tracing,
            'mono_minus_raw_start_ns': mono0 - raw0}
    if args.late_ms >= 0:
        time.sleep(args.late_ms / 1000.0)
        w(os.path.join(parent, 'cpu.max'), args.parent_max)
        meta['late_ms'] = args.late_ms
    if tracing:
        time.sleep(0.02)
        flt = 'prev_pid == %d || next_pid == %d' % (proc.pid, proc.pid)
        for ev in ('sched_switch', 'sched_wakeup', 'sched_migrate_task'):
            try:
                w(os.path.join(inst, 'events/sched', ev, 'filter'), flt)
            except OSError:
                pass
            w(os.path.join(inst, 'events/sched', ev, 'enable'), '1')
        w(os.path.join(inst, 'tracing_on'), '1')
    try:
        out, err = proc.communicate(timeout=(args.warmup_ms + args.measure_ms) / 1000.0 + 20)
    except subprocess.TimeoutExpired:
        proc.kill(); out, err = proc.communicate()
    mono1 = clk(time.CLOCK_MONOTONIC); raw1 = clk(time.CLOCK_MONOTONIC_RAW)
    meta.update({'mono_minus_raw_end_ns': mono1 - raw1, 'rc': proc.returncode,
                 'stdout': out.strip(), 'stderr': err.strip()})
    if tracing:
        w(os.path.join(inst, 'tracing_on'), '0')
        for ev in ('sched_switch', 'sched_wakeup', 'sched_migrate_task'):
            w(os.path.join(inst, 'events/sched', ev, 'enable'), '0')
        time.sleep(0.05)
        shutil.copyfile(os.path.join(inst, 'trace'), os.path.join(args.out, 'trace.txt'))
        for name in ('trace_stat',):
            src = os.path.join(inst, name)
            if os.path.exists(src):
                shutil.copyfile(src, os.path.join(args.out, name + '.txt'))
        shutil.rmtree(inst, ignore_errors=True)
    json.dump(meta, open(os.path.join(args.out, 'trace_run.json'), 'w'), indent=1)
    for d in (child, parent, base):
        try:
            os.rmdir(d)
        except OSError:
            pass
    print(json.dumps({k: v for k, v in meta.items() if k != 'stdout'}))


if __name__ == '__main__':
    main()
