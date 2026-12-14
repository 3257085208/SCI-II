#!/usr/bin/env python3
"""controller2.py -- round-2 cgroup controller with initialization strategies.

Strategies:
  A fresh          new parent+child cgroup for every run
  B keep_parent    one long-lived parent; a new child per run
  C keep_all       long-lived parent+child; new workload process per run
  D cycles         long-lived parent+child+process; two measurement windows
  E parent_first   workload starts in the parent, is moved into the child after D ms
  F wait_start     wait W ms after cgroup creation before starting the workload
  G late_parent    parent quota is written L ms after the workload starts
"""
import argparse
import json
import os
import random
import signal
import subprocess
import sys
import threading
import time

CGROOT = '/sys/fs/cgroup/cqstudy2'
BIN = '/root/cpu-quota-study-round2/src/cpu_load2.elf'


def wfile(path, val):
    with open(path, 'w') as f:
        f.write(val)


def read_stat(path):
    d = {}
    try:
        with open(os.path.join(path, 'cpu.stat')) as f:
            for line in f:
                k, v = line.split()
                d[k] = int(v)
    except OSError:
        return None
    return d


def proc_stat():
    with open('/proc/stat') as f:
        lines = f.readlines()
    parts = lines[0].split()[1:]
    names = ['user', 'nice', 'system', 'idle', 'iowait', 'irq', 'softirq', 'steal', 'guest', 'guest_nice']
    vals = [int(x) for x in parts] + [0] * 10
    d = dict(zip(names, vals))
    for line in lines[1:]:
        if line.startswith('ctxt'):
            d['ctxt'] = int(line.split()[1])
    return d


def monitor(paths, stop_evt, out_path, period=0.001, cpu=1):
    try:
        os.sched_setaffinity(0, {cpu})
    except OSError:
        pass
    lines = ['t_mono_ns\tp_periods\tp_throttled\tp_throttled_usec\tc_periods\tc_throttled\tc_throttled_usec']
    t0 = time.monotonic_ns()
    while not stop_evt.is_set():
        row = [time.monotonic_ns() - t0]
        for sp in paths:
            d = read_stat(sp) or {}
            row += [d.get('nr_periods', -1), d.get('nr_throttled', -1), d.get('throttled_usec', -1)]
        lines.append('\t'.join(str(x) for x in row))
        time.sleep(period)
    with open(out_path, 'w') as f:
        f.write('\n'.join(lines) + '\n')


def ensure_root():
    os.makedirs(CGROOT, exist_ok=True)
    sub = os.path.join(CGROOT, 'cgroup.subtree_control')
    if 'cpu' not in open(sub).read().split():
        wfile(sub, '+cpu')


def new_pair(base, parent_max, child_max):
    parent = os.path.join(base, 'parent')
    child = os.path.join(parent, 'child')
    os.makedirs(child, exist_ok=True)
    wfile(os.path.join(base, 'cgroup.subtree_control'), '+cpu')
    wfile(os.path.join(parent, 'cgroup.subtree_control'), '+cpu')
    if parent_max:
        wfile(os.path.join(parent, 'cpu.max'), parent_max)
    if child_max:
        wfile(os.path.join(child, 'cpu.max'), child_max)
    return parent, child


def rm_tree(base, parent, child):
    for d in (child, parent, base):
        try:
            os.rmdir(d)
        except OSError:
            pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plan', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--monitor', action='store_true')
    ap.add_argument('--max-runs', type=int, default=0)
    args = ap.parse_args()
    plan = json.load(open(args.plan))
    os.makedirs(args.out, exist_ok=False)
    logf = open(os.path.join(args.out, 'controller.log'), 'a')

    def log(msg):
        line = '%.3f %s' % (time.time(), msg)
        print(line, flush=True)
        logf.write(line + '\n'); logf.flush()

    ensure_root()
    runs = []
    for c in plan['cases']:
        for r in range(int(c.get('repeat', 1))):
            s = dict(c); s['rep'] = r; runs.append(s)
    random.Random(int(plan.get('seed', 1))).shuffle(runs)
    for i, s in enumerate(runs):
        s['order'] = i
    json.dump({'plan': plan, 'runs': runs}, open(os.path.join(args.out, 'plan_executed.json'), 'w'), indent=1)
    log('plan=%s seed=%s runs=%d' % (args.plan, plan.get('seed'), len(runs)))

    # persistent cgroups for strategies B and C/D
    persist = {}
    ok = fail = 0
    for i, spec in enumerate(runs):
        if args.max_runs and i >= args.max_runs:
            break
        run_id = 'r%04d' % i
        outdir = os.path.join(args.out, run_id)
        os.makedirs(outdir, exist_ok=False)
        strat = spec.get('strategy', 'A')
        base = parent = child = None
        meta = {'run_id': run_id, 'index': i, 'spec': spec, 'strategy': strat,
                'kernel': os.uname().release, 'started_wall': time.strftime('%Y-%m-%dT%H:%M:%S%z')}
        t0 = time.monotonic()
        proc = None; mon_stop = None; mon_thread = None; error = None
        try:
            if strat in ('B', 'C', 'D'):
                key = strat
                if key not in persist:
                    base = os.path.join(CGROOT, 'persist_' + key.lower())
                    os.makedirs(base, exist_ok=True)
                    parent, child = new_pair(base, spec.get('parent_max'), spec.get('child_max'))
                    persist[key] = (base, parent, child)
                base, parent, child = persist[key]
                meta['cgroup_reused'] = True
            else:
                base = os.path.join(CGROOT, run_id)
                os.makedirs(base, exist_ok=True)
                parent, child = new_pair(base, spec.get('parent_max') if strat != 'G' else 'max 100000',
                                         spec.get('child_max'))
                meta['cgroup_reused'] = False
            meta['effective'] = {
                'parent_cpu_max': open(os.path.join(parent, 'cpu.max')).read().strip(),
                'child_cpu_max': open(os.path.join(child, 'cpu.max')).read().strip()}
            if strat == 'F':
                time.sleep(float(spec.get('wait_ms', 10)) / 1000.0)
            ps0 = read_stat(parent); cs0 = read_stat(child); sys0 = proc_stat()
            cmd = [BIN, '--cpu', str(plan.get('cpu', 0)),
                   '--warmup-ms', str(spec.get('warmup_ms', 3000)),
                   '--idle-ms', str(spec.get('idle_ms', 0)),
                   '--measure-ms', str(spec.get('measure_ms', 5000)),
                   '--cycles', str(spec.get('cycles', 1)),
                   '--mode', spec.get('mode', 'direct'),
                   '--target-sample-us', str(spec.get('sample_us', 250)),
                   '--out-prefix', os.path.join(outdir, 'load'),
                   '--label', str(spec.get('case')), '--id', run_id,
                   '--cgroup', parent if strat == 'E' else child]
            if args.monitor:
                mon_stop = threading.Event()
                mon_thread = threading.Thread(target=monitor,
                    args=((parent, child), mon_stop, os.path.join(outdir, 'statmon.tsv'), 0.001,
                          plan.get('monitor_cpu', 1)), daemon=True)
                mon_thread.start()
            t_start = time.monotonic()
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            meta['pid'] = proc.pid
            if strat == 'E':
                time.sleep(float(spec.get('run_in_parent_ms', 130)) / 1000.0)
                wfile(os.path.join(child, 'cgroup.procs'), str(proc.pid))
                meta['moved_at_ms'] = round((time.monotonic() - t_start) * 1000, 1)
            elif strat == 'G':
                time.sleep(float(spec.get('late_ms', 30)) / 1000.0)
                wfile(os.path.join(parent, 'cpu.max'), spec.get('parent_max'))
                meta['quota_written_at_ms'] = round((time.monotonic() - t_start) * 1000, 1)
            budget = (int(spec.get('warmup_ms', 3000)) + int(spec.get('idle_ms', 0))
                      + int(spec.get('measure_ms', 5000)) * int(spec.get('cycles', 1))) / 1000.0 + 20.0
            out, err = proc.communicate(timeout=budget)
            meta['stdout'] = out.strip(); meta['stderr'] = err.strip(); meta['returncode'] = proc.returncode
            if proc.returncode != 0:
                raise RuntimeError('workload rc=%d %s' % (proc.returncode, err[:200]))
            time.sleep(0.05)
            meta['parent_stat'] = {'before': ps0, 'after': read_stat(parent)}
            meta['child_stat'] = {'before': cs0, 'after': read_stat(child)}
            meta['proc_stat'] = {'before': sys0, 'after': proc_stat()}
            meta['status'] = 'ok'
            ok += 1
        except Exception as e:
            error = repr(e); meta['status'] = 'error'; meta['error'] = error; fail += 1
            log('ERROR %s %s: %r' % (run_id, strat, e))
            if proc is not None and proc.poll() is None:
                proc.kill()
        finally:
            if mon_stop is not None:
                mon_stop.set()
                if mon_thread is not None:
                    mon_thread.join(timeout=2)
            if strat in ('A', 'E', 'F', 'G') and base:
                rm_tree(base, parent, child)
            meta['duration_s'] = round(time.monotonic() - t0, 2)
            json.dump(meta, open(os.path.join(outdir, 'run.json'), 'w'), indent=1)
            log('run %s strat=%s case=%s status=%s dur=%.1fs' % (run_id, strat, spec.get('case'), meta['status'], meta['duration_s']))
    for k, (b, pa, ch) in persist.items():
        rm_tree(b, pa, ch)
    json.dump({'ok': ok, 'fail': fail}, open(os.path.join(args.out, 'summary.json'), 'w'))
    log('DONE ok=%d fail=%d' % (ok, fail))
    return 0 if fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
