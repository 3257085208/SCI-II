#!/usr/bin/env python3
"""controller3.py -- round-3 controller: fresh cgroups, block-randomised runs,
per-millisecond parent/child cpu.stat sampling with read timestamps.
"""
import argparse
import json
import os
import subprocess
import sys
import threading
import time

CGROOT = '/sys/fs/cgroup/cqstudy3'
BIN = '/root/cpu-quota-study-round3/src/cpu_load2.elf'


def wfile(path, val):
    with open(path, 'w') as f:
        f.write(val)


def read_text(path):
    try:
        return open(path).read().strip()
    except OSError:
        return ''


def read_stat(path):
    d = {}
    try:
        for line in open(os.path.join(path, 'cpu.stat')):
            k, v = line.split()
            d[k] = int(v)
    except (OSError, ValueError):
        return None
    return d


def proc_stat():
    with open('/proc/stat') as f:
        lines = f.readlines()
    names = ['user', 'nice', 'system', 'idle', 'iowait', 'irq', 'softirq', 'steal', 'guest', 'guest_nice']
    vals = [int(x) for x in lines[0].split()[1:]] + [0] * 10
    d = dict(zip(names, vals))
    for line in lines[1:]:
        if line.startswith('ctxt'):
            d['ctxt'] = int(line.split()[1])
    return d


def monitor(parent, child, stop_evt, out_path, cpu=1, period=0.001):
    try:
        os.sched_setaffinity(0, {cpu})
    except OSError:
        pass
    head = ['t_before_ns', 't_parent_ns', 't_child_ns',
            'p_periods', 'p_throttled', 'p_throttled_usec',
            'c_periods', 'c_throttled', 'c_throttled_usec']
    lines = ['\t'.join(head)]
    t0 = time.monotonic_ns()
    while not stop_evt.is_set():
        tb = time.monotonic_ns() - t0
        ps = read_stat(parent) or {}
        ta = time.monotonic_ns() - t0
        cs = read_stat(child) or {}
        tc = time.monotonic_ns() - t0
        lines.append('%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d' % (
            tb, ta, tc, ps.get('nr_periods', -1), ps.get('nr_throttled', -1),
            ps.get('throttled_usec', -1), cs.get('nr_periods', -1),
            cs.get('nr_throttled', -1), cs.get('throttled_usec', -1)))
        time.sleep(period)
    with open(out_path, 'w') as f:
        f.write('\n'.join(lines) + '\n')


def ancestors(path):
    out = []
    while path and path != '/':
        out.append({'path': path, 'cpu_max': read_text(os.path.join(path, 'cpu.max')),
                    'subtree': read_text(os.path.join(path, 'cgroup.subtree_control'))})
        path = os.path.dirname(path)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plan', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--monitor', action='store_true')
    args = ap.parse_args()
    plan = json.load(open(args.plan))
    os.makedirs(args.out, exist_ok=False)
    logf = open(os.path.join(args.out, 'controller.log'), 'a')

    def log(msg):
        line = '%.3f %s' % (time.time(), msg)
        print(line, flush=True)
        logf.write(line + '\n'); logf.flush()

    os.makedirs(CGROOT, exist_ok=True)
    if 'cpu' not in read_text(os.path.join(CGROOT, 'cgroup.subtree_control')).split():
        wfile(os.path.join(CGROOT, 'cgroup.subtree_control'), '+cpu')

    runs = plan['runs']
    json.dump(plan, open(os.path.join(args.out, 'plan_executed.json'), 'w'), indent=1)
    log('plan=%s runs=%d period=%s' % (args.plan, len(runs), plan.get('period')))
    ok = fail = 0
    for i, spec in enumerate(runs):
        run_id = 'r%04d' % i
        outdir = os.path.join(args.out, run_id)
        os.makedirs(outdir, exist_ok=False)
        base = os.path.join(CGROOT, run_id)
        parent = os.path.join(base, 'parent')
        child = os.path.join(parent, 'child')
        meta = {'run_id': run_id, 'index': i, 'spec': spec, 'kernel': os.uname().release,
                'started_wall': time.strftime('%Y-%m-%dT%H:%M:%S%z')}
        t0 = time.monotonic()
        proc = None; mon_stop = None; mon_thread = None
        try:
            os.makedirs(child, exist_ok=True)
            wfile(os.path.join(base, 'cgroup.subtree_control'), '+cpu')
            wfile(os.path.join(parent, 'cgroup.subtree_control'), '+cpu')
            wfile(os.path.join(parent, 'cpu.max'), spec['parent_max'])
            wfile(os.path.join(child, 'cpu.max'), spec['child_max'])
            meta['effective'] = {'parent_cpu_max': read_text(os.path.join(parent, 'cpu.max')),
                                 'child_cpu_max': read_text(os.path.join(child, 'cpu.max')),
                                 'parent_burst': read_text(os.path.join(parent, 'cpu.max.burst')),
                                 'child_burst': read_text(os.path.join(child, 'cpu.max.burst'))}
            meta['ancestors'] = ancestors(child)
            ps0 = read_stat(parent); cs0 = read_stat(child); sys0 = proc_stat()
            meta['mono_raw_offset_start_ns'] = time.clock_gettime_ns(time.CLOCK_MONOTONIC) - time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
            if args.monitor:
                mon_stop = threading.Event()
                mon_thread = threading.Thread(target=monitor, args=(parent, child, mon_stop,
                    os.path.join(outdir, 'statmon.tsv'), plan.get('monitor_cpu', 1)), daemon=True)
                mon_thread.start()
            cmd = [BIN, '--cpu', '0', '--warmup-ms', str(spec.get('warmup_ms', 3000)),
                   '--idle-ms', '0', '--measure-ms', str(spec.get('measure_ms', 10000)),
                   '--cycles', '1', '--mode', 'direct', '--out-prefix', os.path.join(outdir, 'load'),
                   '--label', spec['case'], '--id', run_id, '--cgroup', child]
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            meta['pid'] = proc.pid
            time.sleep(0.02)
            meta['affinity'] = read_text('/proc/%d/status' % proc.pid).split('Cpus_allowed_list:')[-1].split('\n')[0].strip() if proc.poll() is None else ''
            out, err = proc.communicate(timeout=(spec.get('warmup_ms', 3000) + spec.get('measure_ms', 10000)) / 1000.0 + 30)
            meta['stdout'] = out.strip(); meta['stderr'] = err.strip(); meta['returncode'] = proc.returncode
            if proc.returncode != 0:
                raise RuntimeError('workload rc=%d %s' % (proc.returncode, err[:200]))
            time.sleep(0.05)
            meta['mono_raw_offset_end_ns'] = time.clock_gettime_ns(time.CLOCK_MONOTONIC) - time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
            meta['parent_stat'] = {'before': ps0, 'after': read_stat(parent)}
            meta['child_stat'] = {'before': cs0, 'after': read_stat(child)}
            meta['proc_stat'] = {'before': sys0, 'after': proc_stat()}
            meta['status'] = 'ok'
            ok += 1
        except Exception as e:
            meta['status'] = 'error'; meta['error'] = repr(e); fail += 1
            log('ERROR %s: %r' % (run_id, e))
            if proc is not None and proc.poll() is None:
                proc.kill()
        finally:
            if mon_stop is not None:
                mon_stop.set()
                if mon_thread is not None:
                    mon_thread.join(timeout=2)
            for d in (child, parent, base):
                try: os.rmdir(d)
                except OSError: pass
            meta['duration_s'] = round(time.monotonic() - t0, 2)
            json.dump(meta, open(os.path.join(outdir, 'run.json'), 'w'), indent=1)
            log('run %s case=%s block=%s pos=%s status=%s dur=%.1fs' % (run_id, spec.get('case'),
                spec.get('block'), spec.get('pos'), meta['status'], meta['duration_s']))
    json.dump({'ok': ok, 'fail': fail}, open(os.path.join(args.out, 'summary.json'), 'w'))
    log('DONE ok=%d fail=%d' % (ok, fail))
    return 0 if fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
